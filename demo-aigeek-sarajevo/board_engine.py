"""AI Geek Documentary — Evidence-Board Renderer (PIL + NumPy, 1080p @ 30fps).
Demo: Sarajevo 1914 — Cú Rẽ Định Mệnh (26.37s).
"""
import math, os, sys, subprocess, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = r"d:\Downloads\git\vidskill\demo-aigeek-sarajevo"
ASSETS = os.path.join(BASE, "assets")
IMG = {
    "map": os.path.join(ASSETS, "map_balkans.jpg"),
    "archduke": os.path.join(ASSETS, "photo_archduke.jpg"),
    "car": os.path.join(ASSETS, "photo_car.jpg"),
    "news": os.path.join(ASSETS, "photo_newspaper.jpg"),
}

W, H, FPS = 1920, 1080, 30
DUR = 26.37
MONO = r"d:\Downloads\git\vidskill\skills-v2\_shared\fonts\IBMPlexMono-Bold.ttf"
SERIF = r"C:\Windows\Fonts\timesbd.ttf"
RED = (208, 49, 45)
WW, WH = 5000, 4100
R = 2.0  # card pixels per world unit

_FONT_CACHE = {}
def font(p, s):
    key = (p, int(s))
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(p, int(s))
    return _FONT_CACHE[key]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ss(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease(x): x = clamp(x); return 4*x*x*x if x < .5 else 1 - (-2*x+2)**3/2
def backout(x, s=1.7): x = clamp(x) - 1; return 1 + (s+1)*x**3 + s*x**2

rng = np.random.default_rng(1)

# ---------- background world (RGB, dark teal #16282A) ----------
MAP_X0, MAP_Y0, MAP_SCALE = 850, 1100, 2.4
def MAP(x, y): return (MAP_X0 + x * MAP_SCALE, MAP_Y0 + y * MAP_SCALE)

def build_bg():
    # Dark teal BGR (42,40,22) -> RGB (22, 40, 42)
    bg = np.zeros((WH, WW, 3), np.float32) + np.array([22, 40, 42], np.float32)
    small_n = Image.fromarray((rng.random((WH//40, WW//40)) * 255).astype(np.uint8)).resize((WW, WH), Image.Resampling.BICUBIC)
    bg += (np.array(small_n, dtype=np.float32)[..., None] / 255.0 - 0.5) * 14.0

    m_im = Image.open(IMG["map"]).convert("L")
    mw, mh = int(m_im.width * MAP_SCALE), int(m_im.height * MAP_SCALE)
    m_im = m_im.resize((mw, mh), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(1.0))
    m = np.array(m_im, dtype=np.float32) / 255.0

    # Teal map tint RGB: dark (20, 38, 40) to light (112, 150, 150)
    dark = np.array([20, 38, 40], np.float32)
    light = np.array([112, 150, 150], np.float32)
    tint = dark + (light - dark) * m[..., None]

    fy = np.minimum(np.arange(mh), np.arange(mh)[::-1]) / 260.0
    fx = np.minimum(np.arange(mw), np.arange(mw)[::-1]) / 260.0
    f = np.clip(np.minimum(fy[:, None], fx[None, :]), 0, 1)[..., None] * 0.82
    reg = bg[MAP_Y0:MAP_Y0+mh, MAP_X0:MAP_X0+mw]
    bg[MAP_Y0:MAP_Y0+mh, MAP_X0:MAP_X0+mw] = reg * (1 - f) + tint * f

    for g in range(0, WW, 250): bg[:, g:g+2] += 6
    for g in range(0, WH, 250): bg[g:g+2, :] += 6
    return Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGB")

# ---------- cards (RGBA PIL Images) ----------
def make_card(path, wworld, border=14, gray=False):
    im = Image.open(path).convert("RGB")
    if gray: im = im.convert("L").convert("RGB")
    pw = int(wworld * R); ph = int(im.height * pw / im.width)
    im = im.resize((pw, ph), Image.Resampling.LANCZOS)
    b = int(border * R); pad = int(50 * R)
    cw, ch = pw + 2*b, ph + 2*b
    c = Image.new("RGBA", (cw + 2*pad, ch + 2*pad), (0, 0, 0, 0))
    sh = Image.new("L", c.size, 0)
    ImageDraw.Draw(sh).rectangle([pad, pad + int(16*R), pad + cw, pad + ch + int(16*R)], fill=135)
    sh = sh.filter(ImageFilter.GaussianBlur(14*R))
    c.paste((0, 0, 0, 255), (0, 0), sh)
    paper = Image.new("RGBA", (cw, ch), (234, 227, 210, 255))
    paper.paste(im, (b, b))
    c.alpha_composite(paper, (pad, pad))
    return c, dict(pw=cw, ph=ch, pad=pad, border=b, img_w=pw, img_h=ph)

def make_paper_tracked(lines, wworld, hworld):
    pw, ph = int(wworld*R), int(hworld*R); pad = int(50*R)
    c = Image.new("RGBA", (pw + 2*pad, ph + 2*pad), (0, 0, 0, 0))
    sh = Image.new("L", c.size, 0)
    ImageDraw.Draw(sh).rectangle([pad, pad + int(16*R), pad + pw, pad + ph + int(16*R)], fill=135)
    c.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(14*R)))
    p = Image.new("RGBA", (pw, ph), (228, 218, 196, 255))
    d = ImageDraw.Draw(p)
    for i in range(0, ph, int(26*R)):
        d.line([(0, i), (pw, i)], fill=(205, 196, 176), width=2)
    y = 44 * R
    line_boxes = []
    for txt, sz in lines:
        f = font(MONO, sz * R)
        x0 = 36 * R
        if txt:
            d.text((x0, y), txt, font=f, fill=(38, 34, 30))
            bb = f.getbbox(txt)
            line_boxes.append((x0 + bb[0], y + bb[1], x0 + bb[2], y + bb[3]))
        else:
            line_boxes.append((x0, y, x0, y + sz*R))
        y += sz * R * 1.72
    c.alpha_composite(p, (pad, pad))
    meta = dict(pw=pw, ph=ph, pad=pad, lines=line_boxes)
    return c, meta

def make_stamp(text):
    f = font(SERIF, 108 * R)
    bb = f.getbbox(text)
    tw = int((bb[2] - bb[0]) + 72 * R)
    th = int(165 * R)
    c = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.rectangle([6*R, 6*R, tw-6*R, th-6*R], outline=RED+(235,), width=int(9*R))
    d.text((36*R - bb[0], 20*R - bb[1]), text, font=f, fill=RED+(235,))
    a = np.array(c)
    noise = rng.random(a.shape[:2]) > 0.20
    a[..., 3] = (a[..., 3] * noise).astype(np.uint8)
    return Image.fromarray(a, mode="RGBA")

# ---------- precision geometry helpers (zero-drift strings, underlines & text circles) ----------
def card_local_to_world(cd, lx_world, ly_world):
    rr = math.radians(cd["rot"])
    c, s = math.cos(rr), math.sin(rr)
    return (cd["c"][0] + c * lx_world - s * ly_world,
            cd["c"][1] + s * lx_world + c * ly_world)

def card_anchor(cd, u=0.0, v=0.0, pad_world=50.0):
    w_px, h_px = cd["img"].size
    bw = w_px / R - 2 * pad_world
    bh = h_px / R - 2 * pad_world
    return card_local_to_world(cd, u * bw, v * bh)

def text_underline_world(cd, meta, line_idx, y_pad=6.0):
    x0, y0, x1, y1 = meta["lines"][line_idx]
    pw, ph = meta["pw"], meta["ph"]
    lx0, lx1 = (x0 - pw/2) / R, (x1 - pw/2) / R
    ly = (y1 - ph/2) / R + y_pad
    return card_local_to_world(cd, lx0, ly), card_local_to_world(cd, lx1, ly)

def text_circle_world(cd, meta, line_idx, pad_x=22.0, pad_y=14.0):
    x0, y0, x1, y1 = meta["lines"][line_idx]
    pw, ph = meta["pw"], meta["ph"]
    cx, cy = card_local_to_world(cd, ((x0+x1)/2 - pw/2) / R, ((y0+y1)/2 - ph/2) / R)
    return (cx, cy), (x1 - x0) / (2*R) + pad_x, (y1 - y0) / (2*R) + pad_y

# ---------- scene setup ----------
VIE = MAP(622, 260)
SAR = MAP(740, 560)
BEL = MAP(854, 505)
BOS = MAP(695, 535)

CARDS = []
def add_card(img, cx, cy, rot, t0, meta=None):
    cd = dict(img=img, c=(cx, cy), rot=rot, t0=t0, meta=meta)
    CARDS.append(cd)
    return cd

# Camera keyframes: (t, cx, cy, zoom, rot)
K = [
    (0.0,  2626, 2444, 0.72, -1.0), (3.1,  2626, 2444, 0.84, -0.5),   # Year card over Balkans map
    (3.7,  1760, 1620, 1.05,  1.2), (6.0,  1820, 1660, 1.16,  1.2),   # Archduke portrait + tag
    (6.6,  2300, 2120, 0.90,  0.0), (7.9,  2480, 2320, 0.98,  0.0),   # String to Sarajevo on map
    (8.4,  1660, 2660, 1.18, -1.2), (10.1, 1690, 2680, 1.28, -1.0),   # Touring car + THẤT BẠI stamp
    (10.6, 2360, 3140, 1.22,  1.0), (13.3, 2380, 3150, 1.36,  1.0),   # Dossier paper + underline + circle
    # [13.40 - 18.60s: Vintage 2D Silent-Film Insert spliced over this range]
    (18.2, 3620, 2120, 1.15, -1.0), (20.2, 3620, 2120, 1.28, -0.8),   # 1914 Newspaper headline
    (20.8, 2600, 2350, 0.50,  0.0), (22.6, 2600, 2350, 0.46,  0.0),   # NETWORK_REVEAL pull-out
    (23.0, 2600, 2350, 0.44,  0.0), (DUR,  2600, 2350, 0.42,  0.0),   # TITLE_GLITCH + fade
]

def cam(t):
    for i in range(len(K) - 1):
        a, b = K[i], K[i+1]
        if a[0] <= t <= b[0]:
            u = ease((t - a[0]) / max(1e-6, b[0] - a[0]))
            z = math.exp(math.log(a[3]) + (math.log(b[3]) - math.log(a[3])) * u)
            return (a[1] + (b[1]-a[1])*u, a[2] + (b[2]-a[2])*u, z, a[4] + (b[4]-a[4])*u)
    return K[-1][1:]

def to_screen(p, C):
    cx, cy, z, r = C; a = math.radians(-r)
    x, y = (p[0] - cx) * z, (p[1] - cy) * z
    return (x*math.cos(a) - y*math.sin(a) + W/2, x*math.sin(a) + y*math.cos(a) + H/2)

def world_M3(C):
    cx, cy, z, r = C; a = math.radians(-r); c, s = math.cos(a)*z, math.sin(a)*z
    return np.array([[c, -s, W/2 - c*cx + s*cy],
                     [s,  c, H/2 - s*cx - c*cy],
                     [0,  0, 1.0]], dtype=np.float64)

def pil_affine_coeffs(M3):
    inv = np.linalg.inv(M3)
    return (inv[0, 0], inv[0, 1], inv[0, 2], inv[1, 0], inv[1, 1], inv[1, 2])

def card_M3(cd, C, extra_scale=1.0, dy=0.0):
    w, h = cd["img"].size
    rr = math.radians(cd["rot"]); k = extra_scale / R
    c, s = math.cos(rr)*k, math.sin(rr)*k
    L = np.array([[c, -s, cd["c"][0] - (c*w/2 - s*h/2)],
                  [s,  c, cd["c"][1] + dy - (s*w/2 + c*h/2)],
                  [0,  0, 1.0]], dtype=np.float64)
    return world_M3(C) @ L

def wobble_ellipse(c, rx, ry, frac, C, seed=0):
    n = int(90 * frac) + 2
    pts = []
    for i in range(n):
        th = -2.3 + 2 * math.pi * 1.07 * (i / 89.0)
        jit = 1.0 + 0.035 * math.sin(i * 0.7 + seed)
        pts.append(to_screen((c[0] + rx*jit*math.cos(th), c[1] + ry*jit*math.sin(th)), C))
    return pts

def text_center(d, y, s, f, fill):
    bb = f.getbbox(s)
    w = bb[2] - bb[0]
    d.text(((W - w)/2 - bb[0], y), s, font=f, fill=fill)

def load_cameo_quotes():
    tp = os.path.join(ASSETS, "timing.json")
    if os.path.exists(tp):
        try:
            return json.load(open(tp, encoding="utf-8")).get("cameo_quotes", [])
        except Exception:
            return []
    return []

def draw_cameo_overlay(pil_img, t, quotes):
    if not quotes:
        return pil_img
    d = ImageDraw.Draw(pil_img, "RGBA")
    f_sp = font(MONO, 24)
    f_qt = font(SERIF, 36)
    for q in quotes:
        t0, t1 = q["start"], q["end"]
        if not (t0 - 0.15 <= t <= t1 + 0.35):
            continue
        a = ss((t - (t0 - 0.15)) / 0.22) * (1.0 - ss((t - (t1 + 0.08)) / 0.25))
        if a <= 0.01:
            continue
        al = int(242 * a)
        sp_txt = q.get("speaker", "CAMEO").upper()
        qt_full = q.get("quote", "")
        n = min(len(qt_full), int(max(0.0, t - t0) * 32) + 4)
        qt_txt = qt_full[:n]
        bw = min(W - 220, max(f_sp.getbbox(sp_txt)[2] + 150, f_qt.getbbox(qt_full)[2] + 96))
        bh = 114
        bx0 = int((W - bw) / 2)
        by0 = H - bh - 54
        d.rectangle([bx0, by0, bx0 + bw, by0 + bh], fill=(14, 14, 14, int(224 * a)))
        d.rectangle([bx0, by0, bx0 + 8, by0 + bh], fill=RED + (al,))
        for bi in range(4):
            bar_h = int(6 + 14 * abs(math.sin(t * 14.0 + bi * 1.35)))
            bx = bx0 + 26 + bi * 9
            d.rectangle([bx, by0 + 36 - bar_h, bx + 5, by0 + 36], fill=RED + (al,))
        d.text((bx0 + 70, by0 + 16), sp_txt, font=f_sp, fill=RED + (al,))
        d.text((bx0 + 28, by0 + 54), qt_txt, font=f_qt, fill=(238, 234, 224, al))
    return pil_img

def build_scene():
    im_arch, m_arch = make_card(IMG["archduke"], 520)
    im_car,  m_car  = make_card(IMG["car"], 620)
    im_pap,  m_pap  = make_paper_tracked([
        ("HỒ SƠ LỘ TRÌNH · 28/06/1914", 23),
        ("", 12),
        ("10:10  BOM NỔ — TRƯỢT MỤC TIÊU", 21),
        ("10:30  ĐỔI TUYẾN TỚI BỆNH VIỆN", 21),
        ("10:45  TÀI XẾ KHÔNG ĐƯỢC BÁO", 22),
        ("", 12),
        ("GHI CHÚ: RẼ NHẦM TẠI CẦU LATIN", 20),
    ], 560, 440)
    im_news, m_news = make_card(IMG["news"], 760)

    cd_arch = add_card(im_arch, 1540, 1460, -4.0, 3.4, m_arch)
    cd_car  = add_card(im_car,  1580, 2660,  3.0, 7.9, m_car)
    cd_pap  = add_card(im_pap,  2380, 3140, -2.5, 10.2, m_pap)
    cd_news = add_card(im_news, 3620, 2120,  2.5, 18.0, m_news)

    # Zero-drift computed annotations
    ul_pap = text_underline_world(cd_pap, m_pap, 4, y_pad=7.0)
    ci_pap = text_circle_world(cd_pap, m_pap, 4, pad_x=22.0, pad_y=12.0)

    # Exact headline 2 underline on newspaper card (normalized within image body)
    # headline2_bbox_norm from make_newspaper.py: let's read exact image ratios
    # Image occupies [border .. cw-border] inside paper body
    nw_body_w = m_news["img_w"] / R
    nw_body_h = m_news["img_h"] / R
    # h2 is centered horizontally (~0.09..0.91 of image width) and baseline at y=0.365 of image height
    ul_news_a = card_local_to_world(cd_news, (-0.365) * nw_body_w, (0.374 - 0.5) * nw_body_h)
    ul_news_b = card_local_to_world(cd_news, ( 0.365) * nw_body_w, (0.374 - 0.5) * nw_body_h)

    lines = [
        (card_anchor(cd_arch, 0.47, 0.12), SAR, 5.2, 0.75),
        (card_anchor(cd_car,  0.47, 0.10), card_anchor(cd_pap, -0.47, -0.10), 10.5, 0.65),
        (card_anchor(cd_pap,  0.00, -0.46), SAR, 12.1, 0.65),
        (VIE, SAR, 20.5, 0.65),
        (SAR, BEL, 20.8, 0.65),
        (BEL, card_anchor(cd_news, -0.47, 0.05), 21.0, 0.65),
    ]
    underlines = [
        (ul_pap[0], ul_pap[1], 11.2, 0.55),
        (ul_news_a, ul_news_b, 19.0, 0.60),
    ]
    ells = [
        (SAR, 95, 72, 6.2, 0.50),
        (ci_pap[0], ci_pap[1], ci_pap[2], 11.8, 0.55),
        (BEL, 82, 62, 21.1, 0.45),
    ]
    tags = [
        (card_anchor(cd_arch, 0.0, -0.46), "THÁI TỬ FRANZ FERDINAND", 4.1, (-220, -76)),
        (SAR, "SARAJEVO · BOSNIA", 6.1, (55, 42)),
        (card_anchor(cd_car, 0.0, -0.46), "ĐOÀN XE HỘ TỐNG · 1914", 8.5, (-210, -72)),
        (VIE, "VIÊN · ÁO-HUNG", 20.9, (-180, -70)),
        (BEL, "BELGRADE · SERBIA", 21.2, (-140, -108)),
    ]
    stamp = make_stamp("THẤT BẠI")
    return dict(stamp=stamp, lines=lines, underlines=underlines, ells=ells, tags=tags)

def draw_overlays(pil_img, t, C, sc):
    d = ImageDraw.Draw(pil_img, "RGBA")
    z = C[2]
    # Wobble circles
    for c, rx, ry, t0, du in sc["ells"]:
        if t < t0: continue
        pts = wobble_ellipse(c, rx, ry, clamp((t - t0) / du), C, seed=t0)
        d.line(pts, fill=RED + (240,), width=max(3, int(5 * z)), joint="curve")
    # Red strings with pins
    for A_, B_, t0, du in sc["lines"]:
        if t < t0: continue
        u = ease((t - t0) / du)
        a = to_screen(A_, C); b0 = to_screen(B_, C)
        b = (a[0] + (b0[0] - a[0])*u, a[1] + (b0[1] - a[1])*u + math.sin(u * math.pi) * 22 * z)
        d.line([a, b], fill=RED + (232,), width=max(2, int(4 * z)))
        for p in (a, b):
            d.ellipse([p[0]-7, p[1]-7, p[0]+7, p[1]+7], fill=RED + (255,))
    # Precision underlines
    for A_, B_, t0, du in sc["underlines"]:
        if t < t0: continue
        u = ease((t - t0) / du)
        a = to_screen(A_, C); b0 = to_screen(B_, C)
        b = (a[0] + (b0[0] - a[0])*u, a[1] + (b0[1] - a[1])*u)
        d.line([a, b], fill=RED + (242,), width=max(4, int(6 * z)))
    # Typed mono tags (fade at t0+6, all return during NETWORK_REVEAL at t>20.7)
    fm = font(MONO, 28)
    for anchor, txt, t0, off in sc["tags"]:
        if t < t0: continue
        life = 1.0 - ss((t - t0 - 6.0) / 0.5)
        if t > 20.7: life = max(life, ss((t - 20.7) / 0.5))
        if life <= 0.01: continue
        LA = int(235 * life)
        n = min(len(txt), int((t - t0) * 24))
        s = txt[:n]
        if n < len(txt) or (int(t * 2.5) % 2 == 0 and t - t0 < 2.6): s += "_"
        p = to_screen(anchor, C)
        q = (p[0] + off[0], p[1] + off[1])
        if not (-450 < q[0] < W + 100 and -120 < q[1] < H + 120): continue
        tw = fm.getbbox(txt + "_")[2]
        d.line([p, (q[0], q[1] + 22)], fill=RED + (LA,), width=2)
        d.ellipse([p[0]-6, p[1]-6, p[0]+6, p[1]+6], fill=RED + (LA,))
        d.rectangle([q[0]-10, q[1]-4, q[0]+tw+12, q[1]+44], fill=(14, 14, 14, LA))
        d.text((q[0], q[1]+3), s, font=fm, fill=(238, 236, 228, LA))
    return pil_img

def screen_overlays(arr, t):
    out = arr.astype(np.float32)
    # YEAR_CARD: 0.35 - 3.35s
    if 0.35 < t < 3.40:
        a = ss((t - 0.35) / 0.30) * (1.0 - ss((t - 2.95) / 0.42))
        out *= 1.0 - 0.48 * a
        fl = math.exp(-(t - 0.35) * 4.5) * a
        yy, xx = np.ogrid[:H, :W]
        g = np.exp(-(((xx - W/2)/700.0)**2 + ((yy - H/2)/400.0)**2))
        out += (g * fl * 115.0)[..., None] * np.array([230, 145, 55], np.float32) / 230.0
        pil = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")
        d = ImageDraw.Draw(pil, "RGBA")
        roll = int(clamp((t - 0.50) / 0.70) * 14)
        yr = "191" + str(min(4, roll % 10 if roll < 10 else 4)) if roll < 14 else "1914"
        al = int(255 * a)
        text_center(d, 330, "28 THÁNG 6", font(MONO, 44), (225, 222, 212, al))
        text_center(d, 410, yr, font(SERIF, 195), (242, 238, 228, al))
        d.line([(500, 520), (800, 520)], fill=(205, 200, 188, al), width=2)
        d.line([(1120, 520), (1420, 520)], fill=(205, 200, 188, al), width=2)
        return np.array(pil)

    # TITLE_GLITCH: 22.70 - 26.37s
    if t > 22.65:
        a = ss((t - 22.70) / 0.45)
        fade = 1.0 - ss((t - 25.55) / 0.75)
        out *= (1.0 - 0.86 * a)
        pil = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")
        d = ImageDraw.Draw(pil, "RGBA")
        text_center(d, 405, "SARAJEVO, 1914", font(SERIF, 136), RED + (int(255 * a),))
        text_center(d, 590, "CÚ RẼ ĐỊNH MỆNH", font(MONO, 42), (226, 224, 214, int(255 * a)))
        o = np.array(pil)
        if 22.75 < t < 23.25:
            gr = np.random.default_rng(int(t * 60))
            for _ in range(7):
                y = int(gr.integers(380, 650))
                hh = int(gr.integers(8, 28))
                sh = int(gr.integers(-65, 65))
                o[y:y+hh] = np.roll(o[y:y+hh], sh, axis=1)
        return np.clip(o.astype(np.float32) * fade, 0, 255).astype(np.uint8)

    return np.clip(out, 0, 255).astype(np.uint8)

def render_frames(frames, out_path, save_stills_dir=None):
    bg = build_bg()
    sc = build_scene()
    cameo_quotes = load_cameo_quotes()
    yy, xx = np.ogrid[:H, :W]
    vig = (1.0 - 0.44 * np.clip(((xx - W/2)/(W*0.62))**2 + ((yy - H/2)/(H*0.62))**2, 0, 1))[..., None].astype(np.float32)
    grains = [rng.normal(0, 6.5, (H, W, 1)).astype(np.float32) for _ in range(6)]

    ff = None
    if out_path:
        ff = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out_path],
            stdin=subprocess.PIPE
        )

    for idx, fi in enumerate(frames):
        t = fi / FPS
        C = list(cam(t))
        # Camera shake on stamp slam (9.55s)
        if 9.55 < t < 9.90:
            k = (1.0 - (t - 9.55) / 0.35) * 16.0
            C[0] += k * math.sin(t * 92) / C[2]
            C[1] += k * math.cos(t * 78) / C[2]

        # Background warp
        frame_im = bg.transform((W, H), Image.Transform.AFFINE, pil_affine_coeffs(world_M3(C)), resample=Image.Resampling.BILINEAR)

        # Cards composite
        for cd in CARDS:
            if t < cd["t0"]: continue
            u = (t - cd["t0"]) / 0.45
            sc_f = 1.12 - 0.12 * backout(u)
            dy = -55.0 * (1.0 - ease(u))
            p = to_screen(cd["c"], C)
            rad = max(cd["img"].size) / R * C[2]
            if p[0] + rad < 0 or p[0] - rad > W or p[1] + rad < 0 or p[1] - rad > H:
                continue
            M3 = card_M3(cd, C, sc_f, dy)
            warped = cd["img"].transform((W, H), Image.Transform.AFFINE, pil_affine_coeffs(M3), resample=Image.Resampling.BILINEAR)
            if u < 1.0:
                wa = warped.getchannel("A")
                alpha_scale = ss(u * 1.6)
                wa = wa.point(lambda v: int(v * alpha_scale))
                warped.putalpha(wa)
            frame_im.paste(warped, (0, 0), warped)

        # THẤT BẠI stamp slam at 9.55s
        if t >= 9.55:
            u = (t - 9.55) / 0.22
            sc_s = 1.65 - 0.65 * backout(u, 2.2)
            sd = dict(img=sc["stamp"], c=(1740, 2810), rot=-13.0)
            M3 = card_M3(sd, C, sc_s)
            warped = sc["stamp"].transform((W, H), Image.Transform.AFFINE, pil_affine_coeffs(M3), resample=Image.Resampling.BILINEAR)
            frame_im.paste(warped, (0, 0), warped)

        frame_im = draw_overlays(frame_im, t, C, sc)
        frame_im = draw_cameo_overlay(frame_im, t, cameo_quotes)
        arr = screen_overlays(np.array(frame_im), t)
        f = arr.astype(np.float32)

        # RGB split on stamp slam
        if 9.55 < t < 9.78:
            k = 1.0 - (t - 9.55) / 0.23
            sh = max(1, int(11 * k))
            f[..., 0] = np.roll(f[..., 0], sh, axis=1)
            f[..., 2] = np.roll(f[..., 2], -sh, axis=1)

        f = f * vig + grains[fi % 6]
        if t < 0.35: f *= (t / 0.35)
        out_u8 = np.clip(f, 0, 255).astype(np.uint8)

        if save_stills_dir:
            Image.fromarray(out_u8, mode="RGB").save(os.path.join(save_stills_dir, f"board_{t:05.2f}.jpg"), quality=90)
        if ff:
            ff.stdin.write(out_u8.tobytes())

    if ff:
        ff.stdin.close(); ff.wait()

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        ts = [float(x) for x in sys.argv[2].split(",")]
        stills_dir = os.path.join(BASE, "qc_stills")
        os.makedirs(stills_dir, exist_ok=True)
        render_frames([int(round(t * FPS)) for t in ts], None, save_stills_dir=stills_dir)
        print("Saved board stills to", stills_dir)
    elif mode == "full":
        f0, f1, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        render_frames(range(f0, f1), out)
