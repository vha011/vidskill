#!/usr/bin/env python3
"""AI Geek Blueprint — data-driven blueprint/radar documentary renderer.

The whole video is described by one storyboard.json (items, camera beats, marks,
overlays). Nothing in this file needs editing per video.

Usage:
  python blueprint_engine.py <storyboard.json> stills 1.5,8,20   [--out qa_dir]
  python blueprint_engine.py <storyboard.json> grid               [--out world_grid.jpg]
  python blueprint_engine.py <storyboard.json> cues               [--out cues.json]
  python blueprint_engine.py <storyboard.json> full               [--out video.mp4] [--jobs N]

Time references (anywhere a time is expected):
  12.5          absolute seconds
  "b3"          start of line b3 in timing.json      "b3.end"  end of line b3
  "b3@0.4"      40 % through line b3                 "b3~radar" estimated time the word "radar" is spoken
  any of the above + "+0.3" / "-0.2" offset, e.g. "b3.end+0.4"
"""
import json, math, os, re, subprocess, sys, tempfile, shutil
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "_shared", "fonts"))
FONTS = {"mono": "IBMPlexMono-Bold.ttf", "mono_l": "IBMPlexMono-Regular.ttf",
         "cond": "BarlowCondensed-ExtraBold.ttf", "body": "BeVietnamPro-Bold.ttf"}
FPS = 30
R = 2.0  # sprite pixels per world unit

PALETTES = {
    # bg/bg2: sheet tones · ink: line work · dim: grid & secondary lines · accent: meaning only
    "cyanotype": dict(bg=(20, 56, 104), bg2=(13, 40, 80), ink=(228, 238, 247), dim=(120, 160, 205),
                      accent=(255, 166, 43), panel=(9, 27, 55), text=(238, 244, 250)),
    "graphite": dict(bg=(32, 35, 40), bg2=(22, 24, 28), ink=(224, 228, 232), dim=(98, 106, 116),
                     accent=(255, 106, 19), panel=(12, 13, 16), text=(238, 240, 242)),
    "diazo": dict(bg=(232, 233, 223), bg2=(216, 218, 206), ink=(36, 56, 140), dim=(150, 160, 196),
                  accent=(212, 38, 38), panel=(28, 34, 66), text=(246, 246, 240)),
}
PHOSPHOR = {"green": (90, 255, 150), "amber": (255, 180, 60), "cyan": (110, 230, 255)}
ICON_ASPECT = dict(ship=3.2, jet=1.0, tictac=2.6, radar=0.8, building=0.8, person=0.45, satellite=2.2,
                   chip=1.0, globe=1.0, document=0.77, camera=1.5, point=1.0)

_fc = {}
def font(kind, size):
    key = (kind, int(size))
    if key not in _fc:
        _fc[key] = ImageFont.truetype(os.path.join(FONT_DIR, FONTS[kind]), max(6, int(size)))
    return _fc[key]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ss(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def backout(x, s=1.7): x = clamp(x) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def rgb(v): return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(v, str) else tuple(int(c) for c in v)
def tw(f, s): return f.getbbox(s)[2] if s else 0
def fit(kind, size, s, maxw):
    """Largest font <= size whose rendering of s fits maxw (keeps 9:16 titles inside the frame)."""
    f = font(kind, size)
    while size > 12 and tw(f, s) > maxw: size *= .92; f = font(kind, size)
    return f
def num_vi(v): return f"{int(round(v)):,}".replace(",", ".")


# ---------------------------------------------------------------- timing
class Clock:
    def __init__(self, timing):
        self.lines = {str(b["id"]): b for b in (timing or {}).get("beats", [])}

    def _line(self, lid):
        if lid not in self.lines:
            sys.exit(f"[blueprint] time ref '{lid}' not in timing.json (have: {', '.join(self.lines) or 'none'})")
        return self.lines[lid]

    def __call__(self, ref, default=None):
        if ref is None: return default
        if isinstance(ref, (int, float)): return float(ref)
        s = str(ref).strip()
        if re.fullmatch(r"-?\d+(\.\d+)?", s): return float(s)
        off = 0.0
        m = re.search(r"([+-]\d+(?:\.\d+)?)$", s)  # trailing signed offset (so trigger words must not end in "-<digits>")
        if m: off = float(m.group(1)); s = s[:m.start()]
        if "~" in s:
            lid, word = s.split("~", 1); b = self._line(lid); txt = b["text"]
            i = txt.lower().find(word.lower())
            if i < 0: sys.exit(f"[blueprint] word '{word}' not found in line {lid}: {txt}")
            return b["start"] + (b["end"] - b["start"]) * i / max(1, len(txt)) + off
        if "@" in s:
            lid, fr = s.split("@", 1); b = self._line(lid)
            return b["start"] + (b["end"] - b["start"]) * float(fr) + off
        if s.endswith(".end"): return self._line(s[:-4])["end"] + off
        return self._line(s)["start"] + off


# ---------------------------------------------------------------- sprite helpers
def premult(rgba):
    a = rgba[..., 3:4].astype(np.float32) / 255
    out = rgba.astype(np.float32); out[..., :3] *= a
    return out.astype(np.uint8)

def pyramid(img):
    lv = [img]
    while min(lv[-1].shape[:2]) > 64 and len(lv) < 5:
        lv.append(cv2.pyrDown(lv[-1]))
    return lv

def place(dst, src_pm, M):
    """Composite premultiplied RGBA src into float dst through 2x3 affine M (ROI only)."""
    h, w = src_pm.shape[:2]; H, W = dst.shape[:2]
    pts = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ M.T
    x0, y0 = max(0, int(pts[:, 0].min()) - 2), max(0, int(pts[:, 1].min()) - 2)
    x1, y1 = min(W, int(pts[:, 0].max()) + 3), min(H, int(pts[:, 1].max()) + 3)
    if x1 <= x0 or y1 <= y0: return
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    wpd = cv2.warpAffine(src_pm, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    a = wpd[..., 3:4].astype(np.float32) / 255
    roi = dst[y0:y1, x0:x1]
    roi *= (1 - a); roi += wpd[..., :3]

def body_canvas(pw, ph, padx, pady):
    return Image.new("RGBA", (int(pw + 2 * padx), int(ph + 2 * pady)), (0, 0, 0, 0))


# ---------------------------------------------------------------- icon library (line art)
def draw_icon(d, kind, ox, oy, w, h, ink, dim, sw):
    P = lambda x, y: (ox + x * w, oy + y * h)
    def pl(pts, close=False, c=ink, wd=sw):
        q = [P(*p) for p in pts]; d.line(q + ([q[0]] if close else []), fill=c, width=wd, joint="curve")
    def mir(pts): return [(1 - x, y) for x, y in pts]
    def dash(a, b, c=dim, n=None):
        A, B = P(*a), P(*b); L = math.dist(A, B); n = n or max(2, int(L / (9 * sw)))
        for k in range(0, n, 2):
            u0, u1 = k / n, (k + 1) / n
            d.line([(A[0] + (B[0] - A[0]) * u0, A[1] + (B[1] - A[1]) * u0),
                    (A[0] + (B[0] - A[0]) * u1, A[1] + (B[1] - A[1]) * u1)], fill=c, width=max(1, sw // 2))
    def rect(x0, y0, x1, y1, c=ink, wd=sw): d.rectangle([P(x0, y0), P(x1, y1)], outline=c, width=wd)
    def circ(x, y, rpx, c=ink, wd=sw):
        cx, cy = P(x, y); d.ellipse([cx - rpx, cy - rpx, cx + rpx, cy + rpx], outline=c, width=wd)

    if kind == "ship":
        pl([(.01, .56), (.99, .56), (.93, .84), (.09, .84)], True)
        dash((.04, .63), (.96, .63)); dash((-.02, .76), (1.02, .76))
        rect(.33, .30, .58, .56); rect(.60, .40, .74, .56); rect(.16, .48, .22, .56)
        pl([(.19, .50), (.07, .46)]); pl([(.46, .30), (.46, .04)]); pl([(.42, .12), (.50, .12)])
        pl([(.67, .40), (.67, .18)]); rect(.36, .34, .42, .46)
        for k in range(3): pl([(.36, .37 + k * .03), (.42, .35 + k * .03)], c=dim, wd=max(1, sw // 2))
        for k in range(9): circ(.2 + k * .075, .70, sw * 1.6, c=dim, wd=max(1, sw // 2))
    elif kind == "jet":
        pl([(.5, .02), (.545, .14), (.555, .86), (.53, .97), (.47, .97), (.445, .86), (.455, .14)], True)
        wing = [(.455, .40), (.08, .62), (.08, .68), (.452, .62)]; pl(wing); pl(mir(wing))
        tail = [(.452, .80), (.26, .93), (.26, .97), (.45, .92)]; pl(tail); pl(mir(tail))
        pl([(.47, .74), (.42, .86)]); pl([(.53, .74), (.58, .86)])
        rect(.415, .30, .452, .40); rect(.548, .30, .585, .40)
        cx, cy = P(.5, .2); d.ellipse([cx - .022 * w, cy - .05 * h, cx + .022 * w, cy + .05 * h], outline=ink, width=sw)
        dash((.5, -.02), (.5, 1.02))
    elif kind == "tictac":
        x0, y0 = P(0, 0); x1, y1 = P(1, 1); r = (y1 - y0) / 2
        d.rounded_rectangle([x0 + sw, y0 + sw, x1 - sw, y1 - sw], radius=r - sw, outline=ink, width=sw)
        i = .14 * (y1 - y0)
        d.rounded_rectangle([x0 + i, y0 + i, x1 - i, y1 - i], radius=r - i, outline=dim, width=max(1, sw // 2))
        dash((-.03, .5), (1.03, .5))
        for k in range(5): pl([(.62 + k * .05, .22), (.58 + k * .05, .78)], c=dim, wd=max(1, sw // 2))
    elif kind == "radar":
        pl([(.25, 1), (.75, 1), (.6, .55), (.4, .55)], True); pl([(.29, .92), (.6, .58)], c=dim); pl([(.71, .92), (.4, .58)], c=dim)
        rect(.46, .3, .54, .55)
        d.arc([P(.12, -.04), P(.88, .4)], 0, 180, fill=ink, width=sw); pl([(.12, .18), (.88, .18)])
        pl([(.5, .18), (.5, .02)])
        for k, rr in enumerate((.12, .2, .28)):
            d.arc([P(.5 - rr, -rr * .8), P(.5 + rr, rr * .8)], 300, 350, fill=dim, width=max(1, sw // 2))
    elif kind == "building":
        rect(.1, .12, .9, 1); pl([(.04, .12), (.96, .12)])
        for r_ in range(6):
            for c_ in range(4):
                x = .18 + c_ * .17; y = .2 + r_ * .11; rect(x, y, x + .1, y + .06, c=dim, wd=max(1, sw // 2))
        rect(.42, .88, .58, 1)
    elif kind == "person":
        cx, cy = P(.5, .14); rr = .3 * w; d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ink, width=sw)
        pl([(.06, 1), (.1, .5), (.3, .33), (.7, .33), (.9, .5), (.94, 1)])
    elif kind == "satellite":
        rect(.4, .25, .6, .75); rect(.02, .35, .36, .65); rect(.64, .35, .98, .65)
        for k in range(1, 4):
            pl([(.02 + k * .085, .35), (.02 + k * .085, .65)], c=dim); pl([(.64 + k * .085, .35), (.64 + k * .085, .65)], c=dim)
        pl([(.36, .5), (.4, .5)]); pl([(.6, .5), (.64, .5)]); pl([(.5, .25), (.5, .1)])
        cx, cy = P(.5, .08); d.ellipse([cx - .04 * w, cy - .05 * h, cx + .04 * w, cy + .05 * h], outline=ink, width=sw)
    elif kind == "chip":
        rect(.15, .15, .85, .85); rect(.32, .32, .68, .68, c=dim)
        for k in range(6):
            u = .22 + k * .112
            pl([(u, .03), (u, .15)]); pl([(u, .85), (u, .97)]); pl([(.03, u), (.15, u)]); pl([(.85, u), (.97, u)])
    elif kind == "globe":
        cx, cy = P(.5, .5); rr = .47 * w
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ink, width=sw)
        for f in (.33, .66): d.ellipse([cx - rr * f, cy - rr, cx + rr * f, cy + rr], outline=dim, width=max(1, sw // 2))
        for y in (.28, .5, .72):
            dx = .47 * math.sqrt(max(0, 1 - ((y - .5) / .47) ** 2)); pl([(.5 - dx, y), (.5 + dx, y)], c=dim, wd=max(1, sw // 2))
    elif kind == "document":
        pl([(.05, .02), (.72, .02), (.95, .22), (.95, .98), (.05, .98)], True); pl([(.72, .02), (.72, .22), (.95, .22)])
        for k in range(8): pl([(.15, .32 + k * .08), (.85 - (k % 3) * .12, .32 + k * .08)], c=dim, wd=max(1, sw // 2))
    elif kind == "camera":
        rect(.05, .25, .75, .9); rect(.75, .4, .95, .75); rect(.25, .1, .55, .25)
        cx, cy = P(.4, .575)
        for f in (.28, .19, .1): rr = f * h; d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ink if f > .2 else dim, width=sw)
    elif kind == "point":
        cx, cy = P(.5, .5); rr = .3 * w
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=ink, width=sw)
        pl([(.5, 0), (.5, .38)]); pl([(.5, .62), (.5, 1)]); pl([(0, .5), (.38, .5)]); pl([(.62, .5), (1, .5)])
        d.ellipse([cx - sw * 1.5, cy - sw * 1.5, cx + sw * 1.5, cy + sw * 1.5], fill=ink)
    else:
        sys.exit(f"[blueprint] unknown icon '{kind}' (have: {', '.join(ICON_ASPECT)})")


# ---------------------------------------------------------------- per-frame line layer (AA, alpha)
class Layer:
    def __init__(self, H, W):
        self.col = np.zeros((H, W, 3), np.uint8); self.a = np.zeros((H, W), np.uint8); self.used = False

    @staticmethod
    def _p(p): return (int(round(p[0] * 4)), int(round(p[1] * 4)))

    def line(self, p, q, color, width, alpha=1.0):
        if alpha <= 0.01: return
        self.used = True; P, Q = self._p(p), self._p(q); width = max(1, int(width))
        cv2.line(self.col, P, Q, color, width + 2, cv2.LINE_8, 2)
        cv2.line(self.a, P, Q, int(255 * alpha), width, cv2.LINE_AA, 2)

    def poly(self, pts, color, width, alpha=1.0, closed=False):
        for i in range(len(pts) - 1): self.line(pts[i], pts[i + 1], color, width, alpha)
        if closed and len(pts) > 2: self.line(pts[-1], pts[0], color, width, alpha)

    def fill(self, pts, color, alpha=1.0):
        if alpha <= 0.01: return
        self.used = True; arr = np.array([self._p(p) for p in pts], np.int32)
        cv2.fillPoly(self.col, [arr], color, cv2.LINE_8, 2); cv2.fillPoly(self.a, [arr], int(255 * alpha), cv2.LINE_AA, 2)

    def dot(self, p, r, color, alpha=1.0):
        if alpha <= 0.01: return
        self.used = True; P = self._p(p)
        cv2.circle(self.col, P, int(r * 4) + 4, color, -1, cv2.LINE_8, 2); cv2.circle(self.a, P, int(r * 4), int(255 * alpha), -1, cv2.LINE_AA, 2)

    def composite(self, f):
        if not self.used: return
        a = self.a[..., None].astype(np.float32) / 255
        f *= (1 - a); f += self.col.astype(np.float32) * a


def partial(pts, u):
    """Polyline truncated to fraction u of its length."""
    if u >= 1: return pts
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    L = sum(seg) * max(0.0, u); out = [pts[0]]
    for i, s in enumerate(seg):
        if L >= s: out.append(pts[i + 1]); L -= s
        else:
            f = L / s if s else 0; a, b = pts[i], pts[i + 1]
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)); break
    return out

def dashed(layer, pts, color, width, alpha, dash=18, gap=12):
    acc = 0.0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; L = math.dist(a, b)
        if L < 1e-6: continue
        s = 0.0
        while s < L:
            ph = (acc + s) % (dash + gap)
            if ph < dash:
                e = min(L, s + dash - ph)
                layer.line((a[0] + (b[0] - a[0]) * s / L, a[1] + (b[1] - a[1]) * s / L),
                           (a[0] + (b[0] - a[0]) * e / L, a[1] + (b[1] - a[1]) * e / L), color, width, alpha)
                s = e
            else: s += dash + gap - ph
        acc += L

def arrowhead(layer, tip, frm, color, size, alpha):
    ang = math.atan2(tip[1] - frm[1], tip[0] - frm[0])
    p1 = (tip[0] - size * math.cos(ang - .42), tip[1] - size * math.sin(ang - .42))
    p2 = (tip[0] - size * math.cos(ang + .42), tip[1] - size * math.sin(ang + .42))
    layer.fill([tip, p1, p2], color, alpha)


# ---------------------------------------------------------------- scene
class Scene:
    def __init__(self, sb_path):
        self.path = os.path.abspath(sb_path); self.dir = os.path.dirname(self.path)
        with open(self.path, encoding="utf-8") as f: sb = json.load(f)
        self.sb = sb
        self.W, self.H = (1080, 1920) if sb.get("format", "16:9") == "9:16" else (1920, 1080)
        pal = dict(PALETTES[sb.get("palette", "cyanotype")])
        for k, v in sb.get("colors", {}).items(): pal[k] = rgb(v)
        self.pal = pal
        tpath = self.rel(sb.get("timing", "assets/timing.json"))
        self.timing = json.load(open(tpath, encoding="utf-8")) if os.path.exists(tpath) else None
        self.clock = Clock(self.timing)
        wd = sb.get("world", {}); self.WW, self.WH = int(wd.get("w", 5200)), int(wd.get("h", 3600))
        self.grid = int(wd.get("grid", 100))
        self.seed = int(sb.get("seed", 7))
        self.cameos = (self.timing or {}).get("cameo_quotes", []) if sb.get("cameo_bar", True) else []
        self.build_items()
        self.build_marks()
        self.build_overlays()
        self.DUR = self.clock(sb.get("duration")) or (self.timing or {}).get("total_dur") or \
            max([o["t1"] for o in self.overlays] + [10.0])
        self.build_camera()
        self.build_bg()
        Y, X = np.ogrid[:self.H, :self.W]
        v = 1 - .38 * np.clip(((X - self.W / 2) / (self.W * .62)) ** 2 + ((Y - self.H / 2) / (self.H * .62)) ** 2, 0, 1)
        self.vig = v[..., None].astype(np.float32)
        g = np.random.default_rng(self.seed + 1)
        self.grains = [g.normal(0, 4.5, (self.H, self.W, 1)).astype(np.float32) for _ in range(6)]
        self._radar_cache = {}

    def rel(self, p): return p if os.path.isabs(p) else os.path.join(self.dir, p)
    def T(self, ref, default=None): return self.clock(ref, default)

    # ---------- background sheet
    def build_bg(self):
        P = self.pal; g = np.random.default_rng(self.seed)
        WW, WH = self.WW, self.WH
        bg = np.zeros((WH, WW, 3), np.float32) + np.array(P["bg"], np.float32)
        blot = cv2.resize(g.random((WH // 300 + 2, WW // 300 + 2)).astype(np.float32), (WW, WH), interpolation=cv2.INTER_CUBIC)
        bg += (blot[..., None] - .5) * (np.array(P["bg"], np.float32) - np.array(P["bg2"], np.float32)) * 2.2
        fib = cv2.resize(g.random((WH // 3, WW // 3)).astype(np.float32), (WW, WH), interpolation=cv2.INTER_LINEAR)
        bg += (fib[..., None] - .5) * 9
        for m in self.sb.get("maps", []):  # raster maps/plans tinted into the sheet
            im = cv2.imread(self.rel(m["src"]), cv2.IMREAD_GRAYSCALE)
            if im is None: sys.exit(f"[blueprint] cannot read map {m['src']}")
            w = int(m["w"]); h = int(im.shape[0] * w / im.shape[1]); im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
            if m.get("edges", True): im = np.clip(cv2.Canny((im * 255).astype(np.uint8), 40, 120).astype(np.float32) / 255 + im * .25, 0, 1)
            x0, y0 = int(m["at"][0] - w / 2), int(m["at"][1] - h / 2)
            fy = np.minimum(np.arange(h), np.arange(h)[::-1]) / 160; fx = np.minimum(np.arange(w), np.arange(w)[::-1]) / 160
            fe = np.clip(np.minimum(fy[:, None], fx[None, :]), 0, 1)[..., None] * float(m.get("strength", .7))
            xs, ys = slice(max(0, x0), min(WW, x0 + w)), slice(max(0, y0), min(WH, y0 + h))
            sub = (slice(ys.start - y0, ys.stop - y0), slice(xs.start - x0, xs.stop - x0))
            tint = np.array(P["bg"], np.float32) + (np.array(P["ink"], np.float32) - np.array(P["bg"], np.float32)) * im[sub][..., None]
            bg[ys, xs] = bg[ys, xs] * (1 - fe[sub]) + tint * fe[sub]
        dimc = np.array(P["dim"], np.float32)
        def vline(x, a, w): bg[:, x:x + w] = bg[:, x:x + w] * (1 - a) + dimc * a
        def hline(y, a, w): bg[y:y + w, :] = bg[y:y + w, :] * (1 - a) + dimc * a
        G = self.grid
        for x in range(0, WW, G): vline(x, .32 if x % (G * 5) == 0 else .13, 2 if x % (G * 5) == 0 else 1)
        for y in range(0, WH, G): hline(y, .32 if y % (G * 5) == 0 else .13, 2 if y % (G * 5) == 0 else 1)
        img = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
        m = 60; d.rectangle([m, m, WW - m, WH - m], outline=P["ink"], width=5); d.rectangle([m + 18, m + 18, WW - m - 18, WH - m - 18], outline=P["dim"], width=2)
        fm = font("mono", 30)
        for x in range(G * 5, WW - m, G * 5):
            d.text((x + 6, m + 24), str(x // (G * 5)), font=fm, fill=P["dim"]); d.text((x + 6, WH - m - 58), str(x // (G * 5)), font=fm, fill=P["dim"])
        for i, y in enumerate(range(G * 5, WH - m, G * 5)):
            ch = chr(65 + i % 26); d.text((m + 26, y + 4), ch, font=fm, fill=P["dim"]); d.text((WW - m - 50, y + 4), ch, font=fm, fill=P["dim"])
        tb = self.sb.get("sheet", {})  # title block in the sheet corner, visible in wide shots
        if tb:
            bw, bh = 1100, 300; x1, y1 = WW - m - 18, WH - m - 18; x0, y0 = x1 - bw, y1 - bh
            d.rectangle([x0, y0, x1, y1], outline=P["ink"], width=4); d.line([(x0, y0 + 120), (x1, y0 + 120)], fill=P["ink"], width=3)
            d.text((x0 + 30, y0 + 22), tb.get("title", ""), font=font("cond", 84), fill=P["ink"])
            cells = tb.get("fields", []); cw = bw / max(1, len(cells))
            for i, c in enumerate(cells):
                if i: d.line([(x0 + cw * i, y0 + 120), (x0 + cw * i, y1)], fill=P["ink"], width=2)
                k, _, v = c.partition(":")
                d.text((x0 + cw * i + 20, y0 + 140), k.strip(), font=font("mono_l", 26), fill=P["dim"])
                d.text((x0 + cw * i + 20, y0 + 190), v.strip(), font=font("mono", 44), fill=P["ink"])
        self.bg_pyr = pyramid(np.array(img))

    # ---------- items
    def build_items(self):
        P = self.pal; self.items = {}; self.order = []
        for n, it in enumerate(self.sb.get("items", [])):
            kind = it.get("type", "icon"); sw = int(it.get("stroke", 3) * R)
            meta = None
            if kind in ("icon", "point"):
                icon = it.get("icon", "point") if kind == "icon" else "point"
                bw = float(it.get("size", 120 if icon == "point" else 500)); bh = float(it.get("h", bw / ICON_ASPECT.get(icon, 1)))
                pw, ph = bw * R, bh * R; padx = pady = 30 * R
                c = body_canvas(pw, ph, padx, pady); d = ImageDraw.Draw(c)
                draw_icon(d, icon, padx, pady, pw, ph, P["ink"] + (255,), P["dim"] + (255,), sw)
                draw_t = 1.0 if kind == "icon" else .4
            elif kind == "photo":
                im = Image.open(self.rel(it["src"])).convert("L")
                if it.get("crop"): im = im.crop(tuple(it["crop"]))
                bw = float(it.get("w", 600)); pw = int(bw * R); ph = int(im.height * pw / im.width); im = im.resize((pw, ph), Image.LANCZOS)
                g = np.asarray(im).astype(np.float32) / 255; g = np.clip((g - .06) / .88, 0, 1) ** 1.1
                duo = np.array(P["bg2"], np.float32) + (np.array(P["ink"], np.float32) - np.array(P["bg2"], np.float32)) * g[..., None]
                b = int(12 * R); cap = it.get("caption", ""); fc = font("mono", 22 * R); caph = int(46 * R) if cap else 0
                pad = 30 * R; c = body_canvas(pw + 2 * b, ph + 2 * b + caph, pad, pad); d = ImageDraw.Draw(c)
                d.rectangle([pad, pad, pad + pw + 2 * b, pad + ph + 2 * b + caph], fill=P["ink"] + (255,))
                c.paste(Image.fromarray(duo.astype(np.uint8)).convert("RGBA"), (int(pad + b), int(pad + b)))
                if cap:
                    d.rectangle([pad, pad + ph + 2 * b, pad + pw + 2 * b, pad + ph + 2 * b + caph], fill=P["panel"] + (255,))
                    d.text((pad + b, pad + ph + 2 * b + 8 * R), cap, font=fc, fill=P["ink"] + (255,))
                for (cx, cy, sx, sy) in ((pad, pad, 1, 1), (pad + pw + 2 * b, pad, -1, 1), (pad, pad + ph + 2 * b + caph, 1, -1), (pad + pw + 2 * b, pad + ph + 2 * b + caph, -1, -1)):
                    L = 34 * R; d.polygon([(cx, cy), (cx + sx * L, cy), (cx, cy + sy * L)], fill=P["dim"] + (255,))
                bw = (pw + 2 * b) / R; bh = (ph + 2 * b + caph) / R; padx = pady = pad; draw_t = .8
            elif kind == "note":
                bw, bh = float(it.get("w", 560)), float(it.get("h", 0)) or None
                lines = it["lines"]; sz = float(it.get("size", 30)); pw = bw * R
                if bh is None: bh = 70 + sz * 1.25 * 1.6 + (len(lines) - 1) * sz * 1.7
                ph = bh * R; pad = 30 * R; c = body_canvas(pw, ph, pad, pad); d = ImageDraw.Draw(c)
                d.rectangle([pad, pad, pad + pw, pad + ph], fill=P["panel"] + (235,), outline=P["ink"] + (255,), width=int(2.5 * R))
                d.rectangle([pad + 10 * R, pad + 10 * R, pad + pw - 10 * R, pad + ph - 10 * R], outline=P["dim"] + (255,), width=int(R))
                y = 34 * R; boxes = []
                for i, txt in enumerate(lines):
                    f = font("cond", sz * 1.25 * R) if i == 0 else font("mono", sz * R)
                    x0 = 36 * R; d.text((pad + x0, pad + y), txt, font=f, fill=(P["accent"] if i == 0 else P["ink"]) + (255,))
                    bb = f.getbbox(txt) if txt else (0, 0, 0, int(sz * R))
                    boxes.append((x0 + bb[0], y + bb[1], x0 + bb[2], y + bb[3]))
                    y += (sz * 1.25 * 1.6 if i == 0 else sz * 1.7) * R
                    if i == 0: d.line([(pad + 30 * R, pad + y - 14 * R), (pad + pw - 30 * R, pad + y - 14 * R)], fill=P["dim"] + (255,), width=int(R))
                meta = dict(pw=pw, ph=ph, lines=boxes); padx = pady = pad; draw_t = .7
            elif kind == "label":
                lines = it["lines"] if isinstance(it.get("lines"), list) else [it.get("text", "")]
                sizes = it.get("sizes") or [150] + [48] * (len(lines) - 1)
                fs = [font("cond" if i == 0 else "mono", sizes[i] * R) for i in range(len(lines))]
                pw = max(tw(f, s) for f, s in zip(fs, lines)) + 10 * R; ph = sum(s * R * 1.15 for s in sizes)
                pad = 20 * R; c = body_canvas(pw, ph, pad, pad); d = ImageDraw.Draw(c); y = 0
                for i, (f, s) in enumerate(zip(fs, lines)):
                    col = P["accent"] if (i == 0 and it.get("accent")) else P["ink"]
                    d.text((pad, pad + y - f.getbbox(s or "A")[1] * .3), s, font=f, fill=col + (255,)); y += sizes[i] * R * 1.15
                bw, bh = pw / R, ph / R; padx = pady = pad; draw_t = .8
            else:
                sys.exit(f"[blueprint] unknown item type '{kind}'")
            img = premult(np.array(c))
            rec = dict(id=it.get("id", f"item{n}"), kind=kind, img=img, pyr=pyramid(img), c=tuple(it["at"]),
                       rot=float(it.get("rot", 0)), body=(bw, bh), padx=padx / R, pady=pady / R,
                       t0=self.T(it.get("show"), 0.0), t1=self.T(it.get("hide"), 1e9),
                       draw=float(it.get("draw", draw_t)), meta=meta, icon=it.get("icon"), lab=None)
            lab = it.get("label", "") if kind in ("icon", "point") else ""
            if lab:  # caption stays horizontal under the rotated body, so it is always readable
                fl = font("mono", it.get("label_size", 26) * R); lw_, lh_ = tw(fl, lab) + 8 * R, 40 * R
                lc = Image.new("RGBA", (int(lw_), int(lh_)), (0, 0, 0, 0))
                ImageDraw.Draw(lc).text((4 * R, 2 * R), lab, font=fl, fill=P["ink"] + (255,))
                limg = premult(np.array(lc)); by = max(p[1] for p in self.corners(rec))
                rec["lab"] = dict(img=limg, pyr=pyramid(limg), rot=0.0, c=(rec["c"][0], by + 24 + lh_ / R / 2),
                                  body=(lw_ / R, lh_ / R), kind="label")
            self.items[rec["id"]] = rec; self.order.append(rec)

    def local(self, it, lx, ly):
        r = math.radians(it["rot"]); c, s = math.cos(r), math.sin(r)
        return (it["c"][0] + c * lx - s * ly, it["c"][1] + s * lx + c * ly)

    ANCH = dict(center=(0, 0), top=(0, -.5), bottom=(0, .5), left=(-.5, 0), right=(.5, 0),
                tl=(-.5, -.5), tr=(.5, -.5), bl=(-.5, .5), br=(.5, .5))

    def anchor(self, ref):
        """'id' | 'id:right' | 'id:0.2,-0.4' | [x, y] -> world point."""
        if isinstance(ref, (list, tuple)): return (float(ref[0]), float(ref[1]))
        iid, _, a = str(ref).partition(":")
        if iid not in self.items: sys.exit(f"[blueprint] unknown item '{iid}'")
        it = self.items[iid]
        u, v = self.ANCH[a] if a in self.ANCH else ((tuple(float(x) for x in a.split(","))) if a else (0, 0))
        return self.local(it, u * it["body"][0], v * it["body"][1])

    def corners(self, it, pad=0):
        bw, bh = it["body"]; return [self.local(it, sx * (bw / 2 + pad), sy * (bh / 2 + pad)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    def line_box_world(self, it, idx):
        m = it["meta"]; x0, y0, x1, y1 = m["lines"][idx]
        f = lambda x, y: self.local(it, (x - m["pw"] / 2) / R, (y - m["ph"] / 2) / R)
        return f(x0, y0), f(x1, y0), f(x1, y1), f(x0, y1)

    # ---------- marks / overlays
    def build_marks(self):
        self.marks = []
        for m in self.sb.get("marks", []):
            m = dict(m); m["t0"] = self.T(m.get("at"), 0.0); m["t1"] = self.T(m.get("until"), None)
            if (m["type"] in ("underline", "box") or "line" in m) and self.items.get(m.get("target"), {}).get("meta") is None:
                sys.exit(f"[blueprint] mark {m['type']} with a line index needs a note item as target (got {m.get('target')!r})")
            if m["type"] == "stamp":
                f = font("cond", m.get("size", 96) * R); s = m["text"]; w_ = tw(f, s) + 70 * R; h_ = m.get("size", 96) * R * 1.45
                c = Image.new("RGBA", (int(w_ + 20), int(h_ + 20)), (0, 0, 0, 0)); d = ImageDraw.Draw(c); A = self.pal["accent"] + (245,)
                d.rounded_rectangle([10, 10, w_ + 10, h_ + 10], radius=14 * R, outline=A, width=int(7 * R))
                d.rounded_rectangle([10 + 14 * R, 10 + 14 * R, w_ + 10 - 14 * R, h_ + 10 - 14 * R], radius=8 * R, outline=A, width=int(2.5 * R))
                bb = f.getbbox(s); d.text((10 + (w_ - bb[2]) / 2, 10 + (h_ - bb[3] - bb[1]) / 2), s, font=f, fill=A)
                a = np.array(c); g = np.random.default_rng(len(s) + self.seed)
                a[..., 3] = (a[..., 3] * (g.random(a.shape[:2]) > .2)).astype(np.uint8)
                img = premult(a); m["sprite"] = dict(img=img, pyr=pyramid(img), rot=float(m.get("rot", -8)), body=(w_ / R, h_ / R), padx=10 / R, pady=10 / R)
                m["pos"] = self.anchor(m.get("target", m.get("pos", [0, 0])))
                m["sprite"]["c"] = m["pos"]
            self.marks.append(m)
        rc = self.sb.get("recall"); self.recall = self.T(rc, None) if rc is not None else None

    def build_overlays(self):
        self.overlays = []
        for o in self.sb.get("overlays", []):
            o = dict(o); o["t0"] = self.T(o.get("at"), 0.0)
            o["t1"] = self.T(o.get("until"), None) or o["t0"] + float(o.get("dur", 4))
            if o["type"] == "radar":
                for b in o.get("blips", []):
                    b["_keys"] = [(self.T(k[0]), float(k[1]), float(k[2])) for k in b["keys"]]
                if "altitude" in o:
                    a = o["altitude"]; a["_t0"] = self.T(a.get("at"), o["t0"] + .8); a["_t1"] = a["_t0"] + float(a.get("dur", 2.0))
            self.overlays.append(o)

    # ---------- camera
    def bbox_of(self, focus, t):
        pts = []
        if focus == "all":
            for it in self.order:
                if it["t0"] <= t + .01 and it["t1"] > t: pts += self.corners(it, 40)
        else:
            refs = focus if isinstance(focus, list) and focus and not isinstance(focus[0], (int, float)) else [focus]
            for f in refs:
                if isinstance(f, (list, tuple)): pts.append((float(f[0]), float(f[1])))
                elif str(f) in self.items: pts += self.corners(self.items[str(f)], 40)
                else: pts.append(self.anchor(f))
        if not pts: pts = [(self.WW / 2, self.WH / 2)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    def build_camera(self):
        beats = sorted([dict(b, _t=self.T(b.get("at"), 0.0)) for b in self.sb.get("camera", [])], key=lambda b: b["_t"])
        if not beats: beats = [dict(focus="all", _t=0.0)]
        targets = []
        for i, b in enumerate(beats):
            x0, y0, x1, y1 = self.bbox_of(b.get("focus", "all"), b["_t"] + float(b.get("move", .9)))
            fill = float(b.get("fill", .62))
            z = float(b["zoom"]) if "zoom" in b else clamp(min(self.W * fill / max(1, x1 - x0), self.H * fill / max(1, y1 - y0)), .22, 2.6)
            off = b.get("offset", [0, 0])
            z = max(z, self.W / (self.WW - 40), self.H / (self.WH - 40)); hx, hy = self.W / 2 / z, self.H / 2 / z  # keep the view on the sheet
            mx_, my_ = clamp((x0 + x1) / 2 + off[0], hx + 20, self.WW - hx - 20), clamp((y0 + y1) / 2 + off[1], hy + 20, self.WH - hy - 20)
            targets.append((b["_t"], (mx_, my_, z, float(b.get("rot", (1.0 if i % 2 else -1.0) * .9))),
                            float(b.get("move", .9)), float(b.get("drift", 1.07))))
        K = []
        for i, (t, C, mv, dr) in enumerate(targets):
            tn = targets[i + 1][0] if i + 1 < len(targets) else max(self.DUR, t + mv + .1)
            if i == 0: K.append((min(0.0, t), C))
            else: K.append((t, K[-1][1]))
            Cd = (C[0], C[1], C[2] * dr, C[3] + (.35 if i % 2 else -.35))
            K.append((t + min(mv, max(.05, tn - t - .05)), C)); K.append((tn, Cd))
        self.K = K
        self.shakes = [(self.T(b.get("at")), float(b.get("shake", 14))) for b in self.sb.get("camera", []) if b.get("shake")]
        self.shakes += [(m["t0"], 16.0) for m in self.marks if m["type"] == "stamp"]
        self.flashes = [self.T(b.get("at")) for b in self.sb.get("camera", []) if b.get("flash")]

    def cam(self, t):
        K = self.K
        for i in range(len(K) - 1):
            (ta, A), (tb, B) = K[i], K[i + 1]
            if ta <= t <= tb:
                u = ease((t - ta) / (tb - ta)) if tb > ta else 1
                z = math.exp(math.log(A[2]) + (math.log(B[2]) - math.log(A[2])) * u)
                return [A[0] + (B[0] - A[0]) * u, A[1] + (B[1] - A[1]) * u, z, A[3] + (B[3] - A[3]) * u]
        return list(K[-1][1] if t > K[-1][0] else K[0][1])

    def world_M(self, C):
        cx, cy, z, r = C; a = math.radians(-r); c, s = math.cos(a) * z, math.sin(a) * z
        return np.array([[c, -s, self.W / 2 - c * cx + s * cy], [s, c, self.H / 2 - s * cx - c * cy]], np.float32)

    def scr(self, p, C):
        cx, cy, z, r = C; a = math.radians(-r); x, y = (p[0] - cx) * z, (p[1] - cy) * z
        return (x * math.cos(a) - y * math.sin(a) + self.W / 2, x * math.sin(a) + y * math.cos(a) + self.H / 2)

    def sprite_M(self, sp, C, img, Reff, scale=1.0, dy=0.0):
        h, w = img.shape[:2]; rr = math.radians(sp["rot"]); k = scale / Reff
        c, s = math.cos(rr) * k, math.sin(rr) * k
        L = np.array([[c, -s, sp["c"][0] - (c * w / 2 - s * h / 2)], [s, c, sp["c"][1] + dy - (s * w / 2 + c * h / 2)], [0, 0, 1]])
        return (np.vstack([self.world_M(C), [0, 0, 1]]) @ L)[:2].astype(np.float32)

    def draw_sprite(self, f, sp, C, scale=1.0, dy=0.0, mod=None):
        z = C[2] * scale; lvl = 0
        while lvl + 1 < len(sp["pyr"]) and z / R * 2 ** (lvl + 1) <= .8: lvl += 1
        img = sp["pyr"][lvl]
        if mod: img = mod(img)
        place(f, img, self.sprite_M(sp, C, img, R / 2 ** lvl, scale, dy))

    # ---------- frame
    def render_frame(self, fi):
        t = fi / FPS
        for o in self.overlays:
            if o["type"] == "radar":
                if o["t0"] <= t < o["t1"]:
                    img = self.radar(o, t); k = ease((t - o["t0"]) / .3) if t < o["t0"] + .3 else (1 - ease((t - (o["t1"] - .25)) / .25) if t > o["t1"] - .25 else 1)
                    return self.post(self.crt(img, k), t, fi, radar=True)
        f = self.board(t, fi)
        for o in self.overlays:
            if o["type"] == "radar":
                if o["t0"] - .25 <= t < o["t0"]: f = self.crt(f, 1 - ease((t - (o["t0"] - .25)) / .25))
                elif o["t1"] <= t < o["t1"] + .3: f = self.crt(f, ease((t - o["t1"]) / .3))
        return self.post(f, t, fi)

    def board(self, t, fi):
        P = self.pal; C = self.cam(t)
        for st, amp in self.shakes:
            if st < t < st + .35:
                k = (1 - (t - st) / .35) * amp; C[0] += k * math.sin(t * 90) / C[2]; C[1] += k * math.cos(t * 77) / C[2]
        lvl = 0
        while lvl + 1 < len(self.bg_pyr) and C[2] * 2 ** (lvl + 1) <= .9: lvl += 1
        M = self.world_M(C).astype(np.float64); M[:, :2] *= 2 ** lvl
        f = cv2.warpAffine(self.bg_pyr[lvl], M.astype(np.float32), (self.W, self.H), flags=cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=P["bg2"]).astype(np.float32)
        for it in self.order:
            if t < it["t0"] or t > it["t1"] + .4: continue
            u = (t - it["t0"]) / max(.01, it["draw"]); fade = 1 - ss((t - it["t1"]) / .4)
            mod = None
            if u < 1 or fade < 1: mod = self.reveal_mod(it, u, fade)
            self.draw_sprite(f, it, C, 1.0 if it["kind"] != "photo" else 1.06 - .06 * backout(clamp(u)), 0, mod)
            if it["lab"]:
                ul = (t - it["t0"] - it["draw"] * .6) / .5
                if ul > 0: self.draw_sprite(f, it["lab"], C, 1.0, 0, self.reveal_mod(it["lab"], ul, fade) if ul < 1 or fade < 1 else None)
        for m in self.marks:
            if m["type"] == "stamp" and t >= m["t0"]:
                u = (t - m["t0"]) / .22; self.draw_sprite(f, m["sprite"], C, 1.7 - .7 * backout(u, 2.2))
        lay = Layer(self.H, self.W); texts = []
        for m in self.marks: self.mark(m, t, C, lay, texts)
        lay.composite(f)
        img = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img, "RGBA")
        for fn in texts: fn(d)
        self.cameo(d, t)
        f = np.asarray(img).astype(np.float32)
        for o in self.overlays:
            if o["type"] != "radar" and o["t0"] <= t < o["t1"] + .01: f = self.overlay(o, t, f, fi)
        for st in self.flashes:
            if st < t < st + .3:
                k = 1 - (t - st) / .3; f = f + 150 * k
                f[..., 0] = np.roll(f[..., 0], int(12 * k), axis=1); f[..., 2] = np.roll(f[..., 2], -int(12 * k), axis=1)
        for m in self.marks:
            if m["type"] == "stamp" and m["t0"] < t < m["t0"] + .18:
                f[..., 0] = np.roll(f[..., 0], 9, axis=1); f[..., 2] = np.roll(f[..., 2], -9, axis=1)
        return f

    def reveal_mod(self, it, u, fade):
        P = self.pal
        def mod(img):
            im = img.astype(np.float32); h, w = im.shape[:2]
            if u < 1:
                if it["kind"] == "photo":  # cyanotype "develop": over-exposed ink fades into the print
                    e = ss(u * 1.2); a = im[..., 3:4] / 255
                    im[..., :3] = im[..., :3] * e + np.array(P["ink"], np.float32) * a * (1 - e)
                    im *= ss(u * 2.5)
                else:  # plotter wipe with a hot pen edge
                    x = int(w * ease(u)); im[:, x:] = 0
                    e0 = max(0, x - max(3, w // 60)); a = im[:, e0:x, 3:4] / 255
                    im[:, e0:x, :3] = np.array(P["accent"], np.float32) * a
            if fade < 1: im *= fade
            return im.astype(np.uint8)
        return mod

    # ---------- marks
    def mark(self, m, t, C, L, texts):
        P = self.pal; ty = m["type"]; t0 = m["t0"]
        if t < t0: return
        alpha = 1.0
        if m.get("t1") is not None: alpha = 1 - ss((t - m["t1"]) / .4)
        life = m.get("life", 7 if ty == "callout" else (4 if ty == "lock" else None))
        if life is not None and m.get("t1") is None: alpha = 1 - ss((t - t0 - life) / .5)
        if self.recall is not None and t >= self.recall and ty in ("callout", "dimension", "route", "cloud", "underline", "box"):
            alpha = max(alpha, ss((t - self.recall) / .6))
        if alpha <= .01: return
        z = C[2]; A = P["accent"]; I = P["ink"]; lw = max(2, int(3.2 * min(z, 1.6)))
        dur = float(m.get("dur", .7)); u = ease((t - t0) / dur)
        if ty == "dimension":
            a, b = self.scr(self.anchor(m["from"]), C), self.scr(self.anchor(m["to"]), C)
            L_ = math.dist(a, b) or 1; nx, ny = -(b[1] - a[1]) / L_, (b[0] - a[0]) / L_
            o = float(m.get("offset", -60)) * z; sg = 1 if o >= 0 else -1
            a2, b2 = (a[0] + nx * o, a[1] + ny * o), (b[0] + nx * o, b[1] + ny * o)
            for p, q in ((a, a2), (b, b2)):
                L.line((p[0] + nx * sg * 8, p[1] + ny * sg * 8), (q[0] + nx * sg * 14, q[1] + ny * sg * 14), A, max(1, lw - 1), alpha * .9)
            mid = ((a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2)
            pa = (mid[0] + (a2[0] - mid[0]) * u, mid[1] + (a2[1] - mid[1]) * u); pb = (mid[0] + (b2[0] - mid[0]) * u, mid[1] + (b2[1] - mid[1]) * u)
            L.line(pa, pb, A, lw, alpha)
            if u > .95: arrowhead(L, a2, mid, A, 9 + 3 * lw, alpha); arrowhead(L, b2, mid, A, 9 + 3 * lw, alpha)
            if m.get("label") and u > .5: texts.append(self.tag_box(mid, m["label"], A, alpha * ss((u - .5) * 2), center=True))
        elif ty == "callout":
            p = self.scr(self.anchor(m["target"]), C); off = m.get("off", [110, -110])
            need = tw(font("mono", 27), m["text"] + "_") + 120
            if (off[0] >= 0 and p[0] + off[0] + need > self.W - 16) or (off[0] < 0 and p[0] + off[0] - need < 16): off = [-off[0], off[1]]  # flip side instead of clipping
            e = (p[0] + off[0], p[1] + off[1]); sg = 1 if off[0] >= 0 else -1; q = (e[0] + sg * 26, e[1])
            L.dot(p, 6, A, alpha); L.poly(partial([p, e, q], ss((t - t0) / .35)), I, 2, alpha)
            if t - t0 > .3:
                txt = m["text"]; n = min(len(txt), int((t - t0 - .3) * 24) + 1); num = str(m.get("n", ""))
                texts.append(self.callout_text(q, sg, num, txt[:n], txt, alpha, cursor=n < len(txt)))
        elif ty == "lock":
            it = self.items[m["target"]]; cs = [self.scr(p, C) for p in self.corners(it, 10)]
            x0, x1 = min(p[0] for p in cs), max(p[0] for p in cs); y0, y1 = min(p[1] for p in cs), max(p[1] for p in cs)
            k = 1.9 - .85 * ease((t - t0) / .45); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; hw, hh = (x1 - x0) / 2 * k, (y1 - y0) / 2 * k
            blink = alpha * (1 if t - t0 > .5 or int((t - t0) * 14) % 2 == 0 else .25); arm = .28 * min(hw, hh) + 10
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                c0 = (cx + sx * hw, cy + sy * hh); L.poly([(c0[0], c0[1] - sy * arm), c0, (c0[0] - sx * arm, c0[1])], A, lw + 1, blink)
            g = .55
            for sx in (-1, 1):
                L.line((cx + sx * hw * g, cy), (cx + sx * (hw + 40), cy), A, max(1, lw - 1), blink)
                L.line((cx, cy + sx * hh * g), (cx, cy + sx * (hh + 40)), A, max(1, lw - 1), blink)
            texts.append(self.tag_box((cx - hw, cy - hh - 46), m.get("label", "TARGET LOCK"), A, blink, center=False))
        elif ty == "route":
            pts = [self.scr(self.anchor(p), C) for p in m["points"]]
            if m.get("bulge") and len(pts) == 2:
                a, b = pts; bl = float(m["bulge"]); mx, my = (a[0] + b[0]) / 2 - (b[1] - a[1]) * bl, (a[1] + b[1]) / 2 + (b[0] - a[0]) * bl
                pts = [((1 - s) ** 2 * a[0] + 2 * (1 - s) * s * mx + s * s * b[0], (1 - s) ** 2 * a[1] + 2 * (1 - s) * s * my + s * s * b[1]) for s in np.linspace(0, 1, 40)]
            dur = float(m.get("dur", 1.2)); u = ease((t - t0) / dur); pp = partial(pts, u)
            dashed(L, pp, A, lw, alpha)
            if len(pp) > 1: arrowhead(L, pp[-1], pp[-2] if math.dist(pp[-1], pp[-2]) > 2 else pts[0], A, 12 + 3 * lw, alpha)
            L.dot(pts[0], 5 + lw, A, alpha)
            if m.get("label") and u > .9: mp = pts[min(len(pts) - 1, int(len(pts) * float(m.get("label_at", .5))))]; texts.append(self.tag_box((mp[0], mp[1] - 40), m["label"], A, alpha, center=True))
        elif ty == "cloud":
            it = self.items[m["target"]]
            if "line" in m:
                q = self.line_box_world(it, m["line"]); cx_, cy_ = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
                m0 = it["meta"]["lines"][m["line"]]; rx, ry = (m0[2] - m0[0]) / (2 * R) + 26, (m0[3] - m0[1]) / (2 * R) + 22
                lc = ((cx_ - it["c"][0]), (cy_ - it["c"][1])); r_ = math.radians(-it["rot"])
                lx, ly = lc[0] * math.cos(r_) - lc[1] * math.sin(r_), lc[0] * math.sin(r_) + lc[1] * math.cos(r_)
            else:
                rx, ry = it["body"][0] / 2 * 1.18 + 30, it["body"][1] / 2 * 1.25 + 30; lx = ly = 0
            nb = int(m.get("bumps", 18)); n = nb * 8; pts = []
            for i in range(int(n * u) + 1):
                th = -math.pi / 2 + 2 * math.pi * i / n; s = 1 + .08 * abs(math.sin(th * nb / 2))  # scalloped revision cloud
                pts.append(self.scr(self.local(it, lx + rx * s * math.cos(th), ly + ry * s * math.sin(th)), C))
            if len(pts) > 1: L.poly(pts, A, lw, alpha)
        elif ty in ("underline", "box"):
            it = self.items[m["target"]]; q = self.line_box_world(it, m["line"])
            if ty == "underline":
                pad = 8; r_ = math.radians(it["rot"]); dx, dy = -math.sin(r_) * pad, math.cos(r_) * pad
                a, b = self.scr((q[3][0] + dx, q[3][1] + dy), C), self.scr((q[2][0] + dx, q[2][1] + dy), C)
                L.line(a, (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), A, lw + 2, alpha)
            else:
                cs = [self.scr(p, C) for p in self._grow(it, q, 12)]
                L.poly(partial(cs + [cs[0]], u), A, lw, alpha)
        elif ty == "counter":
            p = self.scr(self.anchor(m["target"]), C); off = m.get("off", [0, -90]); q = (p[0] + off[0], p[1] + off[1])
            v = float(m["from"]) + (float(m["to"]) - float(m["from"])) * ease((t - t0) / float(m.get("dur", 1.6)))
            s = f"{m.get('label', '')} {num_vi(v)} {m.get('unit', '')}".strip()
            texts.append(self.tag_box(q, s, A, alpha, center=True, big=True))

    def _inv(self, it, p):
        r = math.radians(-it["rot"]); dx, dy = p[0] - it["c"][0], p[1] - it["c"][1]
        return (dx * math.cos(r) - dy * math.sin(r), dx * math.sin(r) + dy * math.cos(r))

    def _grow(self, it, q, ex):
        loc = [self._inv(it, p) for p in q]; cx = sum(p[0] for p in loc) / 4; cy = sum(p[1] for p in loc) / 4
        return [self.local(it, p[0] + (ex if p[0] > cx else -ex), p[1] + (ex if p[1] > cy else -ex)) for p in loc]

    def tag_box(self, p, s, col, alpha, center=False, big=False):
        P = self.pal
        def fn(d):
            f = font("mono", 34 if big else 26); w_ = tw(f, s); x = p[0] - w_ / 2 if center else p[0]; y = p[1] - (26 if center else 0)
            al = int(240 * alpha)
            d.rectangle([x - 12, y - 6, x + w_ + 12, y + (50 if big else 40)], fill=P["panel"] + (int(225 * alpha),), outline=col + (al,), width=2)
            d.text((x, y), s, font=f, fill=col + (al,))
        return fn

    def callout_text(self, q, sg, num, s, full, alpha, cursor):
        P = self.pal
        def fn(d):
            al = int(245 * alpha); f = font("mono", 27); fb = font("mono", 24); r = 22
            cx = q[0] + sg * r; cy = q[1]
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=P["panel"] + (al,), outline=P["accent"] + (al,), width=3)
            if num: d.text((cx - tw(fb, num) / 2, cy - 17), num, font=fb, fill=P["accent"] + (al,))
            wfull = tw(f, full + "_"); x = cx + r + 12 if sg > 0 else cx - r - 12 - wfull - 24
            d.rectangle([x, cy - 24, x + wfull + 24, cy + 24], fill=P["panel"] + (int(225 * alpha),), outline=P["ink"] + (al,), width=2)
            d.text((x + 12, cy - 19), s + ("_" if cursor else ""), font=f, fill=P["text"] + (al,))
        return fn

    def cameo(self, d, t):
        P = self.pal; W, H = self.W, self.H
        for q in self.cameos:
            t0, t1 = q["start"], q["end"]
            if not (t0 - .2 <= t <= t1 + .4): continue
            a = ss((t - (t0 - .2)) / .25) * (1 - ss((t - (t1 + .1)) / .3))
            if a <= .01: continue
            al = int(245 * a); fs = font("mono", 24); fq = font("body", 34 if W > H else 30)
            full = q.get("quote", ""); n = min(len(full), int(max(0, t - t0) * 30) + 3)
            bw = min(W - 160, max(tw(fs, q.get("speaker", "")) + 260, tw(fq, full) + 300)); bh = 120
            x0 = (W - bw) / 2; y0 = H - bh - 60 if W > H else H * .70
            d.rectangle([x0, y0, x0 + bw, y0 + bh], fill=P["panel"] + (int(232 * a),), outline=P["dim"] + (al,), width=2)
            d.rectangle([x0, y0, x0 + 10, y0 + bh], fill=P["accent"] + (al,))
            d.text((x0 + 34, y0 + 14), "TX  ·  " + q.get("speaker", "").upper(), font=fs, fill=P["accent"] + (al,))
            d.text((x0 + 34, y0 + 54), full[:n], font=fq, fill=P["text"] + (al,))
            wx0, wx1, wy = x0 + bw - 190, x0 + bw - 30, y0 + 34   # oscilloscope trace
            pts = [(x, wy + 13 * math.sin((x - wx0) * .09 + t * 22) * math.sin((x - wx0) * .021 + t * 3)) for x in np.linspace(wx0, wx1, 60)]
            d.line(pts, fill=P["accent"] + (al,), width=2)

    # ---------- overlays
    def overlay(self, o, t, f, fi):
        P = self.pal; W, H = self.W, self.H; ty = o["type"]; t0, t1 = o["t0"], o["t1"]
        a = ss((t - t0) / .4) * (1 - ss((t - (t1 - .35)) / .35)) if ty != "end" else ss((t - t0) / .6)
        f = f * (1 - (.82 if ty == "end" else .78 if ty == "title_block" else .6) * a)
        img = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img, "RGBA"); al = int(255 * a)
        I, A = P["ink"], P["accent"]; big = min(W, H)
        if ty == "title_block":
            bw, bh = (W * .62, H * .48) if W > H else (W * .84, H * .3); x0, y0 = (W - bw) / 2, (H - bh) / 2
            pts = [(x0, y0), (x0 + bw, y0), (x0 + bw, y0 + bh), (x0, y0 + bh), (x0, y0)]
            d.line(partial(pts, ease((t - t0) / .7)), fill=I + (al,), width=4)
            d.text((x0 + 40, y0 + 30), o.get("kicker", ""), font=font("mono", big * .04), fill=I + (al,))
            fb = font("cond", big * .24); th_ = big * .27; gb = fb.getbbox("0"); s = str(o.get("big", "")); cw = tw(fb, "0") * 1.18; sx = W / 2 - cw * len(s) / 2
            g = np.random.default_rng(fi)
            for i, ch in enumerate(s):
                settle = t0 + .35 + i * .16; shown = ch if t >= settle or not ch.isdigit() else str(int(g.integers(0, 10)))
                cx = sx + i * cw; ty0 = y0 + big * .1
                d.rectangle([cx + 6, ty0, cx + cw - 6, ty0 + th_], fill=P["panel"] + (int(220 * a),), outline=P["dim"] + (al,), width=2)
                d.line([(cx + 6, ty0 + th_ / 2), (cx + cw - 6, ty0 + th_ / 2)], fill=P["bg2"] + (al,), width=3)
                d.text((cx + (cw - tw(fb, shown)) / 2, ty0 + (th_ - gb[3] - gb[1]) / 2), shown, font=fb, fill=(A if t >= settle else I) + (al,))
            fl = o.get("fields", []); fy = y0 + bh - big * .075
            d.line([(x0, fy), (x0 + bw, fy)], fill=I + (al,), width=2); cw2 = bw / max(1, len(fl))
            for i, s2 in enumerate(fl):
                if i: d.line([(x0 + cw2 * i, fy), (x0 + cw2 * i, y0 + bh)], fill=I + (al,), width=2)
                d.text((x0 + cw2 * i + 22, fy + big * .02), s2, font=font("mono", big * .022), fill=I + (al,))
        elif ty == "thesis":
            s1 = o.get("old", ""); f1 = fit("mono", big * .05, s1, W * .9); w1 = tw(f1, s1); x1 = (W - w1) / 2; y1 = H * .34
            n = min(len(s1), int(max(0, t - t0 - .3) * 18)); d.text((x1, y1), s1[:n], font=f1, fill=I + (al,))
            ts_ = t0 + .3 + len(s1) / 18 + .4
            if t > ts_:
                u = ease((t - ts_) / .4); yy = y1 + big * .034; d.line([(x1 - 14, yy), (x1 - 14 + (w1 + 28) * u, yy)], fill=A + (al,), width=7)
            tn = ts_ + .7
            if t > tn:
                s2 = o.get("new", ""); mk = o.get("mark", "."); f2 = fit("cond", big * .15, s2 + mk, W * .9); n2 = min(len(s2), int((t - tn) * 14))
                w2 = tw(f2, s2 + mk); x2 = (W - w2) / 2; d.text((x2, H * .44), s2[:n2], font=f2, fill=P["text"] + (al,))
                if n2 == len(s2): d.text((x2 + tw(f2, s2), H * .44), mk, font=f2, fill=A + (al,))
        elif ty == "end":
            m = big * .07; pts = [(m, m), (W - m, m), (W - m, H - m), (m, H - m), (m, m)]
            d.line(partial(pts, ease((t - t0) / 1.2)), fill=I + (al,), width=3)
            for (cx, cy) in ((m, m), (W - m, m), (W - m, H - m), (m, H - m)):
                d.line([(cx - 22, cy), (cx + 22, cy)], fill=A + (al,), width=3); d.line([(cx, cy - 22), (cx, cy + 22)], fill=A + (al,), width=3)
            s = o.get("title", ""); f1 = fit("cond", big * .2, s, W * .88); n = min(len(s), int(max(0, t - t0 - .3) * 16))
            d.text(((W - tw(f1, s)) / 2, H * .34), s[:n], font=f1, fill=A + (al,))
            if t > t0 + .3 + len(s) / 16:
                f2 = font("mono", big * .04); s2 = o.get("sub", ""); d.text(((W - tw(f2, s2)) / 2, H * .6), s2, font=f2, fill=I + (al,))
            out = np.asarray(img).astype(np.float32)
            tg = t0 + .3 + len(s) / 16
            if tg < t < tg + .35:
                g = np.random.default_rng(fi)
                for _ in range(6):
                    y = int(g.integers(int(H * .3), int(H * .6))); hh = int(g.integers(8, 30)); out[y:y + hh] = np.roll(out[y:y + hh], int(g.integers(-60, 60)), axis=1)
            return out
        return np.asarray(img).astype(np.float32)

    # ---------- radar insert
    def radar_static(self, o):
        key = id(o)
        if key in self._radar_cache: return self._radar_cache[key]
        W, H = self.W, self.H
        cx, cy, R0 = (W * .4, H * .5, H * .42) if W > H else (W * .42, H * .42, W * .34)
        Y, X = np.mgrid[:H, :W].astype(np.float32)
        ang = (np.degrees(np.arctan2(X - cx, -(Y - cy))) + 360) % 360; rr = np.hypot(X - cx, Y - cy) / R0
        st = Image.new("L", (W, H), 0); d = ImageDraw.Draw(st)
        for k in range(1, 5): r = R0 * k / 4; d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=70 if k < 4 else 150, width=2 if k < 4 else 3)
        d.line([(cx - R0, cy), (cx + R0, cy)], fill=55, width=1); d.line([(cx, cy - R0), (cx, cy + R0)], fill=55, width=1)
        fm = font("mono", int(min(W, H) * .022))
        for a in range(0, 360, 5):
            r1 = R0 * (1.04 if a % 30 == 0 else 1.02 if a % 10 == 0 else 1.01); s, c = math.sin(math.radians(a)), -math.cos(math.radians(a))
            d.line([(cx + s * R0, cy + c * R0), (cx + s * r1, cy + c * r1)], fill=140, width=2)
            if a % 30 == 0:
                lb = f"{a:03d}"; r2 = R0 * 1.09; d.text((cx + s * r2 - tw(fm, lb) / 2, cy + c * r2 - H * .013), lb, font=fm, fill=150)
        rng_nm = o.get("range")
        if rng_nm:
            for k in range(1, 5): d.text((cx + 6, cy - R0 * k / 4 + 4), f"{int(rng_nm * k / 4)}", font=fm, fill=110)
        res = dict(cx=cx, cy=cy, R0=R0, ang=ang, rr=rr, st=np.asarray(st).astype(np.float32) / 255)
        self._radar_cache[key] = res; return res

    def blip_at(self, b, t):
        ks = b["_keys"]
        if t < ks[0][0] or (b.get("until") and t > self.T(b["until"])): return None
        for i in range(len(ks) - 1):
            (ta, ra, aa), (tb, rb, ab) = ks[i], ks[i + 1]
            if ta <= t <= tb:
                u = (t - ta) / (tb - ta) if tb > ta else 1
                if b.get("jump") and tb - ta < .2: u = 1.0 if u > .5 else 0.0
                da = ((ab - aa + 540) % 360) - 180; return ra + (rb - ra) * u, (aa + da * u) % 360
        return ks[-1][1], ks[-1][2]

    def radar(self, o, t):
        W, H = self.W, self.H; S = self.radar_static(o); ph = np.array(PHOSPHOR.get(o.get("phosphor", "green"), (90, 255, 150)), np.float32)
        lt = t - o["t0"]; per = float(o.get("period", 2.4)); sweep = (lt / per * 360 + float(o.get("start_deg", 300))) % 360
        diff = (sweep - S["ang"]) % 360; inside = S["rr"] <= 1
        I = np.exp(-diff / 34.0) * .5 * inside + S["st"] * .75 + .035 * inside
        sweep_line = (diff < 1.1) & inside; I[sweep_line] += .55
        labels = []
        for b in o.get("blips", []):
            for back, wgt in ((1.2, .18), (.8, .25), (.4, .35), (0, 1.0)):
                pos = self.blip_at(b, t - back)
                if pos is None or (back and b.get("no_trail")): continue
                r, a = pos; x = S["cx"] + math.sin(math.radians(a)) * r * S["R0"]; y = S["cy"] - math.cos(math.radians(a)) * r * S["R0"]
                br = (.3 + .7 * math.exp(-((sweep - a) % 360) / 140)) * wgt
                cv2.circle(I, (int(x), int(y)), int(H * (.009 if back == 0 else .005)), float(br * 1.6), -1, cv2.LINE_AA)
                if back == 0: labels.append((x, y, b.get("label", ""), br))
        alt = o.get("altitude")
        tx0 = W * .80 if W > H else W * .84; ty0, ty1 = (H * .14, H * .86) if W > H else (H * .15, H * .74)
        if alt:
            cv2.line(I, (int(tx0), int(ty0)), (int(tx0), int(ty1)), .6, 2, cv2.LINE_AA)
            for k in range(11):
                y = ty0 + (ty1 - ty0) * k / 10; cv2.line(I, (int(tx0), int(y)), (int(tx0 + (26 if k % 5 == 0 else 14)), int(y)), .6, 2, cv2.LINE_AA)
            v = float(alt["from"]) + (float(alt["to"]) - float(alt["from"])) * ease((t - alt["_t0"]) / (alt["_t1"] - alt["_t0"]))
            ym = ty1 - (ty1 - ty0) * v / float(alt.get("max", alt["from"]))
            tri = np.array([[tx0 - 6, ym], [tx0 - 34, ym - 14], [tx0 - 34, ym + 14]], np.int32); cv2.fillPoly(I, [tri], 1.2, cv2.LINE_AA)
        bloom = cv2.GaussianBlur(I, (0, 0), H * .008)
        img = np.clip(I + bloom * .7, 0, 2.2)[..., None] * ph[None, None, :] * .62
        img[::3] *= .78
        img = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img, "RGBA"); C = tuple(int(c) for c in ph)
        fm = font("mono", int(min(W, H) * .026)); fs = font("mono", int(min(W, H) * .021)); m = min(W, H) * .05
        d.text((m, m), o.get("title", "RADAR"), font=fm, fill=C + (235,))
        tc = f"T+{int(lt // 60):02d}:{lt % 60:04.1f}"; d.text((W - m - tw(fm, tc), m), tc, font=fm, fill=C + (235,))
        if o.get("range"): s = f"RNG {o['range']} NM"; d.text((W - m - tw(fs, s), m + min(W, H) * .045), s, font=fs, fill=C + (200,))
        for x, y, s, br in labels:
            if s: d.text((x + 16, y - 30), s, font=fs, fill=C + (int(255 * clamp(.4 + br)),))
        if alt:
            d.text((tx0 - 40, ty0 - min(W, H) * .06), alt.get("label", "ALT · FT"), font=fs, fill=C + (220,))
            for k in (0, 5, 10):
                y = ty0 + (ty1 - ty0) * k / 10; d.text((tx0 + 36, y - 14), num_vi(float(alt.get("max", alt["from"])) * (1 - k / 10)), font=fs, fill=C + (190,))
            s = num_vi(v) + " FT"; d.rectangle([tx0 - 40 - tw(fm, s) - 30, ym - 26, tx0 - 40, ym + 26], outline=C + (240,), width=2, fill=(0, 0, 0, 160))
            d.text((tx0 - 40 - tw(fm, s) - 15, ym - 20), s, font=fm, fill=C + (255,))
        cap = o.get("caption", "")
        if cap:
            n = min(len(cap), int(max(0, lt - .5) * 26)); d.text((m, self.H - m - min(W, H) * .05), "> " + cap[:n] + ("_" if int(t * 3) % 2 else ""), font=fm, fill=C + (240,))
        f = np.asarray(img).astype(np.float32)
        Y, X = np.ogrid[:H, :W]; barrel = 1 - .55 * np.clip(((X - W / 2) / (W * .58)) ** 2 + ((Y - H / 2) / (H * .58)) ** 2, 0, 1) ** 1.4
        return f * barrel[..., None] * (1 + .03 * math.sin(t * 61))

    def crt(self, f, k):
        if k >= .999: return f
        W, H = self.W, self.H; hh = max(2, int(H * k)); out = np.zeros_like(f)
        sm = cv2.resize(f, (W, hh), interpolation=cv2.INTER_AREA) * (1 + (1 - k) * 1.8); y0 = (H - hh) // 2
        out[y0:y0 + hh] = sm
        if k < .12: out[H // 2 - 2:H // 2 + 2] += 220 * (1 - k / .12)
        return out

    def post(self, f, t, fi, radar=False):
        if not radar: f = f * self.vig
        f = f + self.grains[fi % 6]
        if t < .5: f *= t / .5
        if t > self.DUR - .8: f *= clamp((self.DUR - t) / .8)
        return np.clip(f, 0, 255).astype(np.uint8)

    # ---------- sound cues derived from the storyboard
    def cues(self):
        cs = []; add = lambda t, k, **kw: cs.append(dict(t=round(float(t), 3), kind=k, **kw))
        for it in self.order:
            if it["t0"] > .05: add(it["t0"], "plot", dur=it["draw"])
        for b in self.sb.get("camera", [])[1:]: add(self.T(b.get("at")), "whoosh")
        for t in self.flashes: add(t, "hit")
        for m in self.marks:
            ty = m["type"]; t0 = m["t0"]
            if ty == "callout": add(t0 + .3, "type", n=len(m["text"]))
            elif ty in ("dimension", "underline", "box", "cloud", "route"): add(t0, "scratch", dur=float(m.get("dur", .7)))
            elif ty == "lock": add(t0, "lock")
            elif ty == "stamp": add(t0, "thud")
            elif ty == "counter": add(t0, "flap", dur=float(m.get("dur", 1.6)))
        for o in self.overlays:
            t0, t1 = o["t0"], o["t1"]
            if o["type"] == "title_block": add(t0, "whoosh"); add(t0 + .35, "flap", dur=.2 + .16 * len(str(o.get("big", ""))))
            elif o["type"] == "thesis":
                s1 = o.get("old", ""); add(t0 + .3, "type", n=len(s1)); ts_ = t0 + .3 + len(s1) / 18 + .4; add(ts_, "swipe"); add(ts_ + .7, "thud")
            elif o["type"] == "end": add(t0, "boom")
            elif o["type"] == "radar":
                add(t0 - .25, "crt"); add(t0, "hum", dur=t1 - t0); add(t1, "crt")
                per = float(o.get("period", 2.4)); st = float(o.get("start_deg", 300))
                for k in range(int((t1 - t0) / per) + 2):
                    for b in o.get("blips", []):
                        pt = t0 + (k + (((self.blip_at(b, t0 + k * per) or (0, st))[1] - st) % 360) / 360) * per
                        if t0 < pt < t1 and self.blip_at(b, pt) is not None: add(pt, "ping")
                if "altitude" in o: add(o["altitude"]["_t0"], "flap", dur=o["altitude"]["_t1"] - o["altitude"]["_t0"])
        for q in self.cameos: add(q["start"] - .2, "crackle")
        return dict(duration=self.DUR, bed=self.sb.get("bed", {}), cues=sorted(cs, key=lambda c: c["t"]))

    # ---------- world grid for authoring coordinates
    def world_grid(self, out, scale=.3):
        WW, WH = int(self.WW * scale), int(self.WH * scale)
        base = cv2.resize(self.bg_pyr[0], (WW, WH), interpolation=cv2.INTER_AREA).astype(np.float32)
        C = [self.WW / 2, self.WH / 2, scale, 0]; Wb, Hb = self.W, self.H; self.W, self.H = WW, WH
        for it in self.order:
            self.draw_sprite(base, it, C)
            if it["lab"]: self.draw_sprite(base, it["lab"], C)
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img); f = font("mono", 14)
        for x in range(0, self.WW, 200):
            d.line([(x * scale, 0), (x * scale, WH)], fill=(255, 80, 80) if x % 1000 == 0 else (255, 160, 160), width=1); d.text((x * scale + 2, 2), str(x), font=f, fill=(255, 220, 0))
        for y in range(0, self.WH, 200):
            d.line([(0, y * scale), (WW, y * scale)], fill=(255, 80, 80) if y % 1000 == 0 else (255, 160, 160), width=1); d.text((2, y * scale + 2), str(y), font=f, fill=(255, 220, 0))
        for it in self.order: x, y = it["c"]; d.text((x * scale + 4, y * scale + 4), it["id"], font=font("mono", 16), fill=(255, 255, 0))
        self.W, self.H = Wb, Hb; img.save(out, quality=90); print(f"[blueprint] world grid -> {out}")


# ---------------------------------------------------------------- render drivers
def encode(scene, frames, out, crf):
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{scene.W}x{scene.H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", out],
                          stdin=subprocess.PIPE)
    for fi in frames: ff.stdin.write(scene.render_frame(fi).tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: sys.exit(f"[blueprint] ffmpeg failed for {out}")

def _chunk(args):
    sb, a, b, out, crf = args; encode(Scene(sb), range(a, b), out, crf); return out

def full(sb_path, out, jobs, crf):
    import multiprocessing as mp
    sc = Scene(sb_path); n = int(round(sc.DUR * FPS)); jobs = max(1, min(jobs, n // 30))
    tmp = tempfile.mkdtemp(prefix="blueprint_"); edges = np.linspace(0, n, jobs + 1).astype(int)
    parts = [(sb_path, int(edges[i]), int(edges[i + 1]), os.path.join(tmp, f"p{i:02d}.mp4"), crf) for i in range(jobs)]
    print(f"[blueprint] {n} frames ({sc.DUR:.1f}s) on {jobs} workers ...")
    if jobs == 1: _chunk(parts[0])
    else:
        with mp.get_context("spawn").Pool(jobs) as pool: pool.map(_chunk, parts)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as fh: fh.writelines(f"file '{p[3]}'\n" for p in parts)
    vid = os.path.join(tmp, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid], check=True)
    sys.path.insert(0, HERE); import sound_bed
    bed = os.path.join(tmp, "bed.wav"); sound_bed.render(sc.cues(), bed)
    vo = sc.rel(sc.sb.get("voice", "assets/vo.wav"))
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    if os.path.exists(vo):
        fc = ("[1:a]aresample=48000,asplit=2[v1][v2];[2:a]volume=1.0[b];[b][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[bd];"
              "[bd][v2]amix=inputs=2:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", vo, "-i", bed, "-filter_complex", fc]
    else:
        print("[blueprint] no voiceover found -> sound bed only")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", bed, "-filter_complex", "[1:a]loudnorm=I=-16:TP=-1.5[a]"]
    subprocess.run(cmd + ["-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{sc.DUR:.3f}",
                          "-movflags", "+faststart", out], check=True)
    shutil.rmtree(tmp, ignore_errors=True); print(f"[blueprint] done -> {out}")

def stills(sb_path, ts, outdir):
    sc = Scene(sb_path); os.makedirs(outdir, exist_ok=True); thumbs = []
    for t in ts:
        fr = sc.render_frame(int(round(t * FPS))); p = os.path.join(outdir, f"still_{t:06.2f}.jpg")
        Image.fromarray(fr).save(p, quality=90); th = Image.fromarray(fr).resize((640, int(640 * sc.H / sc.W)))
        ImageDraw.Draw(th).text((10, 8), f"{t:.2f}s", font=font("mono", 22), fill=(255, 230, 0)); thumbs.append(th)
    cols = 3; rows = (len(thumbs) + cols - 1) // cols; tw_, th_ = thumbs[0].size
    sheet = Image.new("RGB", (cols * tw_ + (cols + 1) * 6, rows * th_ + (rows + 1) * 6), (0, 0, 0))
    for i, th in enumerate(thumbs): sheet.paste(th, (6 + (i % cols) * (tw_ + 6), 6 + (i // cols) * (th_ + 6)))
    sp = os.path.join(outdir, "contact_sheet.jpg"); sheet.save(sp, quality=88); print(f"[blueprint] {len(ts)} stills + {sp}")


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    sb, mode = sys.argv[1], sys.argv[2]; args = sys.argv[3:]
    opt = lambda k, d: args[args.index(k) + 1] if k in args else d
    base = os.path.dirname(os.path.abspath(sb))
    if mode == "stills":
        stills(sb, [float(x) for x in args[0].split(",")], opt("--out", os.path.join(base, "qa")))
    elif mode == "grid":
        Scene(sb).world_grid(opt("--out", os.path.join(base, "world_grid.jpg")))
    elif mode == "cues":
        out = opt("--out", os.path.join(base, "cues.json"))
        json.dump(Scene(sb).cues(), open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(f"[blueprint] cues -> {out}")
    elif mode == "full":
        full(sb, opt("--out", os.path.join(base, "out", "video.mp4")), int(opt("--jobs", os.cpu_count() or 2)), int(opt("--crf", 23)))
    else: sys.exit(__doc__)

if __name__ == "__main__":
    main()
