"""Dựng index.html (HyperFrames + GSAP) cho preset bds-review-sales từ storyboard.json + geo.json + timing.json."""
import html
import json
import math
import os
import wave

import bds_geo as G
import bds_styles as ST
from icons import TYPE_ICON, poi_svg, benefit_svg
from bds_input import speakable

W, H, SX, SY = G.W, G.H, G.SX, G.SY
PANELS = ("lot-card", "spec-card", "photos", "media-tour", "benefits", "media-hook")
TYPE_DEF = {
    "hook": {"zoom": 17.0},
    "split-hook": {"zoom": 17.4},
    "minimal-hook": {"zoom": 16.8, "dim": 0.48},
    "site": {"zoom": 19.2, "plan": False},
    "area": {"zoom": 13.5, "fit": True, "maxz": 15.0},
    "region": {"zoom": 10.5, "fit": True, "maxz": 12.0},
    "road": {"zoom": 18.0, "plan": False},
    "connect": {"zoom": 14.0, "fit": True, "maxz": 16.5},
    "nearby": {"zoom": 17.0, "fit": True, "maxz": 17.6},
    "quote": {"zoom": 14.3, "dim": 0.35},
    "travel": {"zoom": 13.0, "fit": True, "maxz": 15.0},
    "overview": {"zoom": 13.0, "fit": True, "maxz": 15.0},
    "cta": {"zoom": 18.8, "plan": False},
    "map": {"zoom": 16.0},
}
COLORS = {"green": "#16d38a", "purple": "#8b3dff", "red": "#ff2448", "blue": "#3d4bff", "yellow": "#ffd21a",
          "orange": "#ff9f1a", "cyan": "#2fd7ff"}
LINE_STYLE = {
    "yellow": {"core": "#ffc928", "w": 9, "glow": "#ffb000", "gw": 26, "dash": None},
    "magenta": {"core": "#ff3df2", "w": 7, "glow": "#ff3df2", "gw": 22, "dash": "16 12"},
    "cyan": {"core": "#3ee6ff", "w": 7, "glow": "#25c8ff", "gw": 22, "dash": "16 12"},
    "orange": {"core": "#ffc21a", "w": 8, "glow": "#ff9f1a", "gw": 20, "dash": "18 12", "under": "#1b1b1b"},
    "road": {"core": "#2b2c30", "w": 26, "glow": "#000000", "gw": 34, "dash": None, "center": True},
    "river": {"core": "url(#riverGrad)", "w": 16, "glow": "#36f2d0", "gw": 50, "dash": None},
}
esc = lambda s: html.escape(str(s or ""), quote=True)
r1 = lambda v: round(float(v), 1)


# ---------------------------------------------------------------- lời đọc & thời gian

def flatten(sb):
    out = []
    for si, sc in enumerate(sb.get("scenes", [])):
        says = sc.get("say") or []
        if isinstance(says, str):
            says = [says]
        for j, s in enumerate(says):
            out.append({"scene": si, "text": s, "last": j == len(says) - 1})
    return out


def export_script(sb, voice=""):
    items = []
    for f in flatten(sb):
        t = speakable(f["text"])
        kind = "question" if t.endswith("?") else ("scene" if f["last"] else "sentence")
        items.append({"text": t, "pause": kind})
    return {"voice": sb.get("voice") or voice or None, "pauses": {"sentence": 0.62, "scene": 0.95, "question": 1.2},
            "lead": 0.4, "tail": 1.4, "sentences": items}


def load_timing(proj, sb):
    flat = flatten(sb)
    p = os.path.join(proj, "assets", "timing.json")
    if os.path.isfile(p):
        tj = json.load(open(p, encoding="utf-8"))
        ss = tj.get("sentences", [])
        if len(ss) == len(flat):
            return [(s["start"], s["end"]) for s in ss], float(tj["total"]), True
        print(f"  [CẢNH BÁO] timing.json có {len(ss)} câu, storyboard có {len(flat)} câu → ước lượng lại. Chạy lại giọng đọc!")
    t, out = 0.4, []
    for f in flat:
        d = max(1.2, len(speakable(f["text"]).split()) / 3.6)
        out.append((round(t, 3), round(t + d, 3)))
        t += d + (0.95 if f["last"] else 0.62)
    return out, round(t + 0.8, 3), False


def scene_windows(sb, times, total):
    flat = flatten(sb)
    n = len(sb["scenes"])
    sents = [[] for _ in range(n)]
    for f, tt in zip(flat, times):
        sents[f["scene"]].append(tt)
    starts = []
    for k in range(n):
        if k == 0:
            starts.append(0.0)
        else:
            prev = [s for j in range(k) for s in sents[j]]
            starts.append(round(prev[-1][1] + 0.12, 3) if prev else 0.0)
    ends = starts[1:] + [total]
    return [{"start": starts[k], "end": ends[k], "sents": sents[k]} for k in range(n)]


# ---------------------------------------------------------------- góc nhìn camera

def _scene_points(sc, sb, geo, with_polys):
    pts = [geo["site"]]
    refs = list(sc.get("pois") or []) + list(sc.get("callouts") or [])
    for ln in sc.get("lines") or []:
        refs += [ln.get("to"), ln.get("from")]
        shp = geo["shapes"].get(G.shape_id(ln))
        if shp and ln.get("mode") == "drive":
            pts += [p for line in shp["lines"] for p in line[:: max(1, len(line) // 30)]]
    for a in sc.get("areas") or []:
        shp = geo["shapes"].get(G.shape_id(a))
        if shp:
            # bỏ phần ranh giới ở xa (vd. Côn Đảo của TP.HCM) để khung không bị kéo ra biển
            ring = [p for poly in shp["polys"] for p in poly]
            ds = sorted(G.dist_m(p, geo["site"]) for p in ring)
            lim = ds[int(len(ds) * 0.95)] * 1.1 if len(ds) > 20 else float("inf")
            ring = [p for p in ring if G.dist_m(p, geo["site"]) <= lim] or ring
            if with_polys:
                pts += ring
            else:
                pts.append([sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)])
        if a.get("place"):
            refs.append(a["place"])
    for r in refs:
        if r and r != "site":
            ll = G.resolve_point(r, sb, geo)
            if ll:
                pts.append(ll)
    return pts


def scene_views(sb, geo):
    views = []
    for sc in sb.get("scenes", []):
        if sc.get("type") in PANELS:
            views.append(None)
            continue
        d = TYPE_DEF.get(sc.get("type"), TYPE_DEF["map"])
        c = G.resolve_point(sc.get("center"), sb, geo) if sc.get("center") else None
        z = sc.get("zoom")
        fit = sc.get("fit")
        if fit:
            pts = [G.resolve_point(r, sb, geo) for r in fit]
            pts = [p for p in pts if p]
        elif d.get("fit"):
            pts = _scene_points(sc, sb, geo, sc.get("type") in ("area", "region"))
        else:
            pts = []
        if z is None and len(pts) > 1:
            fc, fz = G.fit_view(pts)
            z = min(fz, d.get("maxz", 19.6))
            c = c or fc
        views.append({"c": c or geo["site"], "z": float(z if z is not None else d["zoom"])})
    return views


def all_views(sb, geo):
    vs = [v for v in scene_views(sb, geo) if v]
    if sb.get("scenes") and sb["scenes"][0].get("type") in ("hook", "split-hook") and vs:
        dz = 3.2 if sb["scenes"][0].get("type") == "hook" else 2.2
        vs.append({"c": vs[0]["c"], "z": vs[0]["z"] - dz})
    return vs


# ---------------------------------------------------------------- camera keyframes

def _smooth_inv(f):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        if 3 * m * m - 2 * m ** 3 < f:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def layer_state(l, view):
    s = 2 ** (view["z"] - l["L"])
    cx, cy = G.to_norm(*view["c"])
    n = 2 ** l["L"]
    k = 256 * 2 ** view["z"]
    x = SX + (l["x0"] / n - cx) * k
    y = SY + (l["y0"] / n - cy) * k
    return x, y, s


def needed(layers, view):
    rects = []
    for l in layers:
        x, y, s = layer_state(l, view)
        w, h = l["cols"] * 256 * s, l["rows"] * 256 * s
        rects.append((l, x, y, w, h))
    best = None
    for l, x, y, w, h in rects:
        ix, iy = w * 0.05, h * 0.05
        if x + ix <= 0 and y + iy <= 0 and x + w - ix >= W and y + h - iy >= H:
            if best is None or l["L"] > best["L"]:
                best = l
    # Chỉ hiện duy nhất tầng nét nhất phủ kín khung hình, tránh chồng tầng nhỏ tạo mảng vuông
    if best is not None:
        return {best["id"]}
    out = set()
    z_cap = math.ceil(view["z"])
    for l, x, y, w, h in rects:
        if l["L"] > z_cap:
            continue
        if x > W or y > H or x + w < 0 or y + h < 0:
            continue
        out.add(l["id"])
    return out


def move_duration(a, b):
    dz = abs(a["z"] - b["z"])
    zmin = min(a["z"], b["z"])
    pa, pb = G.to_norm(*a["c"]), G.to_norm(*b["c"])
    pan = math.hypot(pa[0] - pb[0], pa[1] - pb[1]) * 256 * 2 ** zmin
    if dz < 0.05 and pan < 3:
        return 0.0
    return round(max(0.8, min(2.4, 0.8 + 0.2 * dz + min(pan / 1500, 0.6))), 2)


def camera(layers, sb, views, wins):
    """Trả (cam_events, vis_events, arrivals). cam_event = [t, dur, ease, [[id,x,y,s],...]]"""
    cam, vis, arrivals = [], [], {}
    path = []  # (t, view) keyframes; dur 0 => set
    scenes = sb["scenes"]
    map_idx = [i for i, v in enumerate(views) if v]
    if not map_idx:
        return cam, vis, arrivals
    first = views[map_idx[0]]
    cur = dict(first)
    if scenes[0].get("type") == "hook":
        cur = {"c": first["c"], "z": first["z"] - 3.2}
    elif scenes[0].get("type") == "split-hook":
        cur = {"c": first["c"], "z": first["z"] - 2.2}
    path.append((0.0, 0.0, cur, cur))
    after_panel = None
    for k, sc in enumerate(scenes):
        v = views[k]
        if v is None:
            if after_panel is None:
                after_panel = wins[k]["start"] + 0.6
            continue
        st = wins[k]["start"]
        if k == 0 and sc.get("type") in ("hook", "split-hook"):
            path.append((0.15, 1.8, cur, v))
            arrivals[k] = 1.95
        elif after_panel is not None:
            path.append((after_panel, 0.0, cur, v))
            arrivals[k] = st + 0.35
        else:
            d = move_duration(cur, v)
            cam_prof = sb.get("camera", "cinematic-zoom")
            if d and cam_prof in ("smooth-drift", "dynamic-pan"):
                d = round(max(0.6, d * 0.78), 2)
            if d:
                # cảnh ngắn: camera không được chiếm hết thời gian của cảnh
                d = round(min(d, max(0.6, (wins[k]["end"] - st) * 0.45)), 2)
                path.append((st, d, cur, v))
            arrivals[k] = st + (d or 0.3)
        after_panel = None
        cur = v

    state_cache = lambda view: [[l["id"], r1(x), r1(y), round(s, 7)] for l in layers for x, y, s in [layer_state(l, view)]]
    prev_vis = None
    for t0, dur, a, b in path:
        if dur <= 0:
            cam.append([round(t0, 3), 0, "none", state_cache(b)])
            nv = needed(layers, b)
            vis.append([round(t0, 3), sorted(nv)])
            prev_vis = nv
            continue
        n = max(1, math.ceil(abs(b["z"] - a["z"]) / 0.75))
        ca, cb = G.to_norm(*a["c"]), G.to_norm(*b["c"])
        kf = []
        for i in range(n + 1):
            f = i / n
            cn = (ca[0] + (cb[0] - ca[0]) * f, ca[1] + (cb[1] - ca[1]) * f)
            lon = cn[0] * 360 - 180
            lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * cn[1]))))
            kf.append((t0 + dur * (_smooth_inv(f) if n > 1 else f), {"c": [lat, lon], "z": a["z"] + (b["z"] - a["z"]) * f}))
        for i in range(n):
            (ta, va), (tb, vb) = kf[i], kf[i + 1]
            nv = needed(layers, va) | needed(layers, vb)
            vis.append([round(ta, 3), sorted(nv)])
            cam.append([round(ta, 3), round(tb - ta, 3), "sine.inOut" if n == 1 else "none", state_cache(vb)])
        nv = needed(layers, b)
        vis.append([round(t0 + dur, 3), sorted(nv)])
        prev_vis = nv
    return cam, vis, arrivals


def stage_motion(sb, views, wins, arrivals):
    """Sinh chuyển động sân khấu bản đồ theo camera profile (smooth-drift / angled-25d / dynamic-pan).
    Áp lên #mapstage (chứa cả #map và .ov) để ảnh vệ tinh & lớp phủ luôn khớp tuyệt đối."""
    prof = sb.get("camera", "cinematic-zoom")
    if prof == "cinematic-zoom":
        return []
    evs = []
    close_types = {"hook", "site", "road", "nearby", "quote"}
    for k, sc in enumerate(sb.get("scenes") or []):
        if views[k] is None:
            continue
        st = round(wins[k]["start"], 3)
        en = round(wins[k]["end"], 3)
        arr = round(arrivals.get(k, st + 0.3), 3)
        hold = round(max(0.4, en - arr - 0.15), 3)
        typ = sc.get("type", "map")
        if prof == "smooth-drift":
            evs.append([st, 0.35, 1.0, 0.0, 0.0])
            evs.append([arr, hold, 1.055, 0.0, 0.0])
        elif prof == "angled-25d":
            if typ in close_types:
                evs.append([st, 0.7, 1.11, 13.0, 0.0])
                evs.append([arr, hold, 1.145, 13.0, 0.0])
            else:
                evs.append([st, 0.7, 1.0, 0.0, 0.0])
                evs.append([arr, hold, 1.03, 0.0, 0.0])
        elif prof == "dynamic-pan":
            s0 = 1.0 if k % 2 == 0 else 1.06
            s1 = 1.065 if k % 2 == 0 else 1.01
            rot = (0.9 if k % 2 == 0 else -0.9) if typ in close_types else 0.0
            evs.append([st, 0.3, s0, 0.0, 0.0])
            evs.append([arr, hold, s1, 0.0, rot])
    return evs


# ---------------------------------------------------------------- vẽ sơ đồ phân lô

def plan_svg(plan, uid):
    if not plan or (not plan.get("lots") and not plan.get("frontage_m")):
        return "", 0, 0
    n = int(plan.get("lots", 0) or 0)
    if n <= 0:
        return "", 0, 0
    rows = max(1, int(plan.get("rows", 1 if n == 1 else 2)))
    per = math.ceil(n / rows)
    f = float(plan.get("frontage_m", 5))
    dep = float(plan.get("depth_m", 20))
    road = float(plan.get("road_m", 8))
    inner = float(plan.get("inner_road_m", 6))
    side = plan.get("road_side", "left")
    if n == 1:
        tw, hh = f, dep
        x0, y0 = -tw / 2, -hh / 2
        fs = max(1.2, min(f * 0.24, dep * 0.12))
        f_lbl = f"{f:g}m"
        d_lbl = f"{dep:g}m"
        parts = [
            f'<g class="pb"><rect x="{x0:.2f}" y="{y0:.2f}" width="{tw:.2f}" height="{hh:.2f}" fill="rgba(46,168,255,.24)" '
            f'stroke="#2ea8ff" stroke-width="9" opacity=".55" filter="url(#glow6)" vector-effect="non-scaling-stroke"/>'
            f'<rect x="{x0:.2f}" y="{y0:.2f}" width="{tw:.2f}" height="{hh:.2f}" fill="rgba(255,210,26,.22)" '
            f'stroke="#fff" stroke-width="3" stroke-dasharray="8 5" vector-effect="non-scaling-stroke"/></g>',
            f'<g class="lot"><text x="0" y="{y0 - fs * 0.55:.2f}" font-size="{fs:.2f}" fill="#fff" text-anchor="middle" '
            f'font-family="Inter" font-weight="800">{f_lbl}</text>'
            f'<text x="{x0 + tw + fs * 0.65:.2f}" y="0" font-size="{fs:.2f}" fill="#fff" text-anchor="start" '
            f'dominant-baseline="middle" font-family="Inter" font-weight="800">{d_lbl}</text></g>',
        ]
        return "".join(parts), tw, hh
    lw = per * f
    hh = rows * dep + (rows - 1) * inner
    tw = lw + (road if side in ("left", "right") else 0)
    if n <= 0:
        return "", tw, hh
    x0, y0 = -tw / 2, -hh / 2
    lx = x0 + (road if side == "left" else 0)
    p = []
    if side in ("left", "right"):
        rx = x0 if side == "left" else x0 + lw
        ext = hh * 0.35
        p.append(f'<rect x="{rx:.2f}" y="{y0-ext:.2f}" width="{road:.2f}" height="{hh+2*ext:.2f}" fill="#26272b"/>')
        p.append(f'<line x1="{rx+road/2:.2f}" y1="{y0-ext:.2f}" x2="{rx+road/2:.2f}" y2="{y0+hh+ext:.2f}" stroke="#fff" '
                 f'stroke-width="1.6" stroke-dasharray="6 5" vector-effect="non-scaling-stroke"/>')
        for ex in (rx, rx + road):
            p.append(f'<line x1="{ex:.2f}" y1="{y0-ext:.2f}" x2="{ex:.2f}" y2="{y0+hh+ext:.2f}" stroke="#d9d9d9" stroke-width="1.4" vector-effect="non-scaling-stroke"/>')
    for r in range(rows - 1):
        iy = y0 + (r + 1) * dep + r * inner
        p.append(f'<rect x="{lx:.2f}" y="{iy:.2f}" width="{lw:.2f}" height="{inner:.2f}" fill="#e9e4dc"/>')
        p.append(f'<line x1="{lx:.2f}" y1="{iy+inner/2:.2f}" x2="{lx+lw:.2f}" y2="{iy+inner/2:.2f}" stroke="#f2c200" stroke-width="2" vector-effect="non-scaling-stroke"/>')
    idx = 0
    for r in range(rows):
        yy = y0 + r * (dep + inner)
        for c in range(per):
            if idx >= n:
                break
            idx += 1
            xx = lx + c * f
            fs = min(f * 0.42, dep * 0.16)
            p.append(f'<g class="lot"><rect x="{xx:.2f}" y="{yy:.2f}" width="{f:.2f}" height="{dep:.2f}" fill="#f7b4cb" '
                     f'stroke="#ffffff" stroke-width="1.3" vector-effect="non-scaling-stroke"/>'
                     f'<text x="{xx+f/2:.2f}" y="{yy+dep/2:.2f}" font-size="{fs:.2f}" fill="#8a2d4e" text-anchor="middle" '
                     f'dominant-baseline="middle" font-family="Inter" font-weight="700">{idx}</text></g>')
    pad = 1.6
    bx, by, bw, bh = lx - pad, y0 - pad, lw + 2 * pad, hh + 2 * pad
    if side == "left":
        bx, bw = x0 - pad, tw + 2 * pad
    elif side == "right":
        bw = tw + 2 * pad
    border = (f'<rect x="{bx:.2f}" y="{by:.2f}" width="{bw:.2f}" height="{bh:.2f}" fill="none" stroke="#2ea8ff" stroke-width="10" '
              f'opacity=".45" filter="url(#glow6)" vector-effect="non-scaling-stroke"/>'
              f'<rect x="{bx:.2f}" y="{by:.2f}" width="{bw:.2f}" height="{bh:.2f}" fill="none" stroke="#bfe8ff" stroke-width="3.2" '
              f'stroke-dasharray="9 6" vector-effect="non-scaling-stroke"/>')
    return f'<g class="pb">{border}</g>' + "".join(p), tw, hh


# ---------------------------------------------------------------- tiện ích vẽ lớp phủ

def _project_lines(view, lines):
    out = []
    for line in lines:
        pts = []
        for ll in line:
            x, y = G.to_screen(view, ll)
            if pts and math.hypot(x - pts[-1][0], y - pts[-1][1]) < 1.5:
                continue
            pts.append((x, y))
        if len(pts) > 1 and any(-400 < x < W + 400 and -400 < y < H + 400 for x, y in pts):
            out.append(pts)
    return out


def _d(pts, close=False):
    s = "M" + " L".join(f"{r1(x)},{r1(y)}" for x, y in pts)
    return s + (" Z" if close else "")


def _plen(pts):
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def _midpoint(pts, frac=0.5):
    L = _plen(pts) * frac
    acc = 0
    for i in range(len(pts) - 1):
        seg = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        if acc + seg >= L and seg > 0:
            u = (L - acc) / seg
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u
            y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u
            ang = math.degrees(math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]))
            if ang > 90:
                ang -= 180
            if ang < -90:
                ang += 180
            return x, y, ang
        acc += seg
    return pts[-1][0], pts[-1][1], 0


def _clamp(x, y, mx=90, top=230, bottom=1660):
    return max(mx, min(W - mx, x)), max(top, min(bottom, y))


def _on_screen(x, y, m=40):
    return m < x < W - m and 150 < y < H - 200


class Ov:
    """Gom phần tử của một cảnh bản đồ."""

    def __init__(self, sid):
        self.sid = sid
        self.svg, self.html, self.n = [], [], 0

    def uid(self):
        self.n += 1
        return f"{self.sid}e{self.n}"


def _times(n_items, arrival, end, sents, ats):
    span_end = max(arrival + 0.6, end - 1.1)
    out = []
    for i in range(n_items):
        a = ats[i]
        if a is not None and sents:
            j = max(0, min(len(sents) - 1, int(a) - 1))
            out.append(max(arrival, sents[j][0]))
        else:
            out.append(arrival + (span_end - arrival) * (i / max(1, n_items)))
    return [round(t, 3) for t in out]


def _overlaps(a, b, pad=8):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def _media_tag(item, st, dur, track_fn, proj, cls="", kb=True):
    """Render <video> (HyperFrames chuẩn có data-start/duration/track-index) hoặc <img>."""
    if not item:
        return ""
    src = item.get("src") if isinstance(item, dict) else str(item)
    if not src or not os.path.isfile(os.path.join(proj, src)):
        return ""
    kind = item.get("kind") if isinstance(item, dict) else ("video" if os.path.splitext(src.lower())[1] in (".mp4", ".mov", ".webm", ".mkv", ".m4v") else "image")
    if kind == "video":
        trim = float(item.get("trim", 0.0)) if isinstance(item, dict) else 0.0
        vdur = float(item.get("dur", 0.0)) if isinstance(item, dict) else 0.0
        play_dur = max(0.2, float(dur))
        if vdur > 0:
            if trim >= vdur - 0.25:
                trim = 0.0
            if trim + play_dur > vdur - 0.05:
                trim = max(0.0, vdur - play_dur - 0.05)
            play_dur = min(play_dur, max(0.2, vdur - trim - 0.02))
        tr = track_fn()
        return (f'<video id="vid{tr}" class="mvid {cls}" src="{esc(src)}" data-start="{round(st, 3)}" '
                f'data-duration="{round(play_dur, 3)}" data-media-start="{round(trim, 2)}" '
                f'data-track-index="{tr}" muted playsinline></video>')
    fx = f' data-fx="kenburns" data-t="{round(st, 3)}" data-d="{round(max(0.5, dur), 3)}"' if kb else ""
    return f'<img class="mimg {cls}" src="{esc(src)}" alt=""{fx}>'


def map_overlay(k, sc, sb, geo, view, win, arrival, proj, track_fn=None):
    track_fn = track_fn or (lambda: 10 + k)
    st_cfg = ST.get_style(sb.get("style"))
    o = Ov(f"s{k}")
    typ = sc.get("type", "map")
    d = TYPE_DEF.get(typ, TYPE_DEF["map"])

    if typ == "split-hook":
        st, en = win["start"], win["end"]
        dur = max(0.3, en - st)
        pr = sc.get("price") or {}
        m_html = _media_tag(sc.get("media"), st, dur, track_fn, proj, cls="split-media-el", kb=True)
        badge = f'<span class="badge-pill">{esc(sc.get("badge"))}</span>' if sc.get("badge") else ""
        sub = f'<div class="split-sub">{esc(pr.get("sub") or sc.get("subtitle"))}</div>' if (pr.get("sub") or sc.get("subtitle")) else ""
        pre = f'<div class="split-pre">{esc(pr.get("pre"))}</div>' if pr.get("pre") else ""
        sx, sy = G.to_screen(view, geo["site"])
        if _on_screen(sx, sy, -100):
            pin = (f'<svg class="pinsvg" viewBox="0 0 60 80"><path d="M30 78C30 78 4 46 4 28a26 26 0 0 1 52 0c0 18-26 50-26 50z" '
                   f'fill="{st_cfg["pin_fill"]}" stroke="{st_cfg["pin_stroke"]}" stroke-width="2"/>'
                   f'<circle cx="30" cy="28" r="10" fill="{st_cfg["pin_inner"]}"/></svg>')
            pin_y = min(sy, 760)
            o.html.append(f'<div class="at" style="left:{r1(sx)}px;top:{r1(pin_y)}px"><div class="ring" data-fx="pulse" '
                          f'data-t="{round(arrival, 3)}" data-until="{en}"></div><div class="pin" data-fx="drop" '
                          f'data-t="{round(arrival, 3)}">{pin}</div></div>')
        o.html.append(f'<div class="split-bottom" data-fx="up" data-t="{round(st + 0.15, 3)}">{m_html}</div>')
        o.html.append(f'<div class="split-bar" data-fx="up" data-t="{round(st + 0.35, 3)}">{badge}{pre}'
                      f'<div class="split-price">{esc(pr.get("value"))}</div>{sub}</div>')
        return "".join(o.html), [(st + 0.35, "hit")]

    if typ == "minimal-hook":
        st, en = win["start"], win["end"]
        pr = sc.get("price") or {}
        badge = f'<div class="badge-pill" data-fx="fade" data-t="{round(st + 0.15, 3)}">{esc(sc.get("badge"))}</div>' if sc.get("badge") else ""
        sub_addr = f'<div class="min-addr" data-fx="up" data-t="{round(st + 0.7, 3)}">{esc(sc.get("subtitle"))}</div>' if sc.get("subtitle") else ""
        pre = f'<div class="pre" data-fx="up" data-t="{round(st + 0.2, 3)}">{esc(pr.get("pre"))}</div>' if pr.get("pre") else ""
        sub = f'<div class="sub" data-fx="type" data-t="{round(st + 0.55, 3)}">{_chars(pr.get("sub"))}</div>' if pr.get("sub") else ""
        pval = str(pr.get("value") or "")
        pfs = min(148, max(72, int(860 / max(1, len(pval) * 0.6))))
        o.html.append(f'<div class="min-card" data-fx="up" data-t="{round(st + 0.1, 3)}">{badge}{pre}'
                      f'<div class="price" data-fx="zoomtext" data-t="{round(st + 0.3, 3)}" style="font-size:{pfs}px">{esc(pval)}</div>'
                      f'{sub}{sub_addr}</div>')
        return "".join(o.html), [(st + 0.3, "hit")]

    items = []  # (kind, spec)
    if sc.get("price"):
        items.append(("price", sc["price"]))
    if sc.get("big_text"):
        items.append(("big", sc["big_text"]))
    for a in sc.get("areas") or []:
        items.append(("area", a))
    for ln in sc.get("lines") or []:
        items.append(("line", ln))
    if sc.get("pois"):
        items.append(("pois", sc["pois"]))
    for c in sc.get("callouts") or []:
        items.append(("callout", c))
    if sc.get("media"):
        items.append(("media", sc["media"]))
    elif sc.get("photo"):
        items.append(("photo", sc["photo"]))
    for q in sc.get("quotes") or []:
        items.append(("quote", q if isinstance(q, dict) else {"text": q}))
    if sc.get("cta"):
        items.append(("cta", sc["cta"]))
    ats = [(s.get("at") if isinstance(s, dict) else None) for _, s in items]
    times = _times(len(items), arrival + 0.15, win["end"], win["sents"], ats)
    # chữ lớn bay vào trong lúc camera còn đang lùi ra
    times = [max(win["start"] + 0.2, arrival - 0.6) if kind == "big" else t for (kind, _), t in zip(items, times)]
    sfx = []
    boxes = []
    has_photo = bool(sc.get("media") or (sc.get("photo") and os.path.isfile(os.path.join(proj, sc["photo"]))))
    top_q_y = 220
    bot_q_y = 1320

    # sơ đồ phân lô + ghim lô đất
    plan = sb.get("plan") or {}
    has_plan = bool(plan.get("image") or plan.get("lots"))
    show_plan = has_plan and sc.get("plan", d.get("plan", False)) and view["z"] >= 17.4
    sx, sy = G.to_screen(view, geo["site"])
    tag_y = sy - 118
    if show_plan and _on_screen(sx, sy, -200):
        ppm = 1 / G.m_per_px(geo["site"][0], view["z"])
        inner, tw, hh = plan_svg(plan, o.sid)
        img = plan.get("image")
        if img and os.path.isfile(os.path.join(proj, img)):
            iw = float(plan.get("width_m", tw or 30))
            ihh = float(plan.get("height_m", hh or 30))
            inner = (f'<image href="{esc(img)}" x="{-iw/2:.1f}" y="{-ihh/2:.1f}" width="{iw:.1f}" height="{ihh:.1f}" '
                     f'preserveAspectRatio="none"/><g class="pb"><rect x="{-iw/2:.1f}" y="{-ihh/2:.1f}" width="{iw:.1f}" '
                     f'height="{ihh:.1f}" fill="none" stroke="#bfe8ff" stroke-width="3" stroke-dasharray="9 6" vector-effect="non-scaling-stroke"/></g>')
            tw, hh = iw, ihh
        if inner:
            o.svg.append(f'<g data-fx="plan" data-t="{round(arrival + 0.05, 3)}" transform="translate({r1(sx)},{r1(sy)}) '
                         f'rotate({float(plan.get("angle", 0)):.1f}) scale({ppm:.4f})">{inner}</g>')
            tag_y = sy - max(tw, hh) * ppm * 0.55 - 40
    if _on_screen(sx, sy, -100) and not sc.get("hide_site"):
        pin = (f'<svg class="pinsvg" viewBox="0 0 60 80"><path d="M30 78C30 78 4 46 4 28a26 26 0 0 1 52 0c0 18-26 50-26 50z" '
               f'fill="{st_cfg["pin_fill"]}" stroke="{st_cfg["pin_stroke"]}" stroke-width="2"/>'
               f'<circle cx="30" cy="28" r="10" fill="{st_cfg["pin_inner"]}"/></svg>')
        o.html.append(f'<div class="at" style="left:{r1(sx)}px;top:{r1(sy)}px"><div class="ring" data-fx="pulse" '
                      f'data-t="{round(arrival, 3)}" data-until="{win["end"]}"></div><div class="pin" data-fx="drop" '
                      f'data-t="{round(arrival, 3)}">{pin}</div></div>')
        ty = max(180, min(1440, tag_y if show_plan else sy - 118))
        site_lbl = str(sb.get("site_label", "VỊ TRÍ BẤT ĐỘNG SẢN"))
        tw_est = min(460, max(180, len(site_lbl) * 16 + 44))
        tx = max(tw_est / 2 + 30, min(W - tw_est / 2 - 30, sx))
        o.html.append(f'<div class="at" style="left:{r1(sx)}px;top:{r1(ty)}px"><div class="cw"><div class="tag" data-fx="pop" '
                      f'data-t="{round(arrival + 0.1, 3)}" style="transform:translateX({r1(tx - sx)}px)">{esc(site_lbl)}</div></div></div>')
        boxes.append((tx - tw_est / 2, ty - 56, tx + tw_est / 2, sy + 16))

    for (kind, spec), t in zip(items, times):
        if kind == "price":
            pval = str(spec.get("value") or "")
            pfs = min(168, max(78, int(900 / max(1, len(pval) * 0.62))))
            o.html.append(f'<div class="priceb"><div class="pre" data-fx="up" data-t="{t}">{esc(spec.get("pre"))}</div>'
                          f'<div class="price" data-fx="zoomtext" data-t="{round(t+0.25,3)}" style="font-size:{pfs}px">{esc(pval)}</div>'
                          f'<div class="sub" data-fx="type" data-t="{round(t+0.8,3)}">{_chars(spec.get("sub"))}</div></div>')
            sfx.append((t + 0.25, "hit"))
        elif kind == "big":
            ys = 760
            shp = [geo["shapes"].get(G.shape_id(a)) for a in sc.get("areas") or []]
            shp = [s for s in shp if s]
            if shp:
                ring = [p for poly in shp[0]["polys"] for p in poly]
                _, ys = G.to_screen(view, [sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)])
            if _on_screen(sx, sy, -100) and not sc.get("hide_site") and abs(ys - sy) < 210:
                ys = sy + 225 if sy < 1020 else sy - 240
            ys = max(480, min(1260, ys))
            big_lines = [str(x) for x in spec[:3]]
            max_len = max((len(x) for x in big_lines), default=6)
            bfs = min(140, max(62, int(920 / max(1, max_len * 0.68))))
            lines_html = "".join(f'<div class="big{1 + i % 2}" style="font-size:{bfs}px">{esc(x)}</div>' for i, x in enumerate(big_lines))
            o.html.append(f'<div class="bigt" style="top:{r1(ys)}px"><div data-fx="zoomtext" data-t="{t}">{lines_html}</div></div>')
            sfx.append((t, "whoosh"))
        elif kind == "area":
            shp = geo["shapes"].get(G.shape_id(spec))
            if not shp:
                continue
            col = COLORS.get(spec.get("color", "green"), spec.get("color", "#16d38a"))
            rings = [_project_lines(view, [poly + poly[:1]]) for poly in shp["polys"]]
            rings = [r[0] for r in rings if r]
            if not rings:
                continue
            dd = " ".join(_d(r, True) for r in rings)
            L = int(sum(_plen(r) for r in rings)) + 10
            o.svg.append(f'<path d="{dd}" fill="{col}" fill-opacity="0" fill-rule="evenodd" stroke="#ffffff" stroke-width="4" '
                         f'stroke-linejoin="round" stroke-dasharray="{L}" stroke-dashoffset="{L}" data-fx="area" data-t="{t}" '
                         f'data-len="{L}" data-op="{spec.get("opacity", 0.58)}"/>')
            if spec.get("label"):
                big = max(rings, key=_plen)
                cx, cy = _clamp(sum(p[0] for p in big) / len(big), sum(p[1] for p in big) / len(big), 220, 280, 1440)
                lab = spec["label"] if isinstance(spec["label"], list) else [spec["label"]]
                inner = "".join(f'<div class="al{1 + i % 2}">{esc(x)}</div>' for i, x in enumerate(lab))
                o.html.append(f'<div class="at" style="left:{r1(cx)}px;top:{r1(cy)}px"><div class="cm"><div class="alab" data-fx="pop" '
                              f'data-t="{round(t+0.6,3)}">{inner}</div></div></div>')
                boxes.append((cx - 220, cy - 60, cx + 220, cy + 60))
        elif kind == "line":
            shp = geo["shapes"].get(G.shape_id(spec))
            segs = _project_lines(view, shp["lines"]) if shp else []
            if not segs:
                # không có hình đường (OSM thiếu tên): vẫn hiện nhãn đường cạnh lô đất
                if spec.get("label") or spec.get("tag"):
                    lx, ly = _clamp(sx, sy + 160, 220, 260, 1460)
                    o.html.append(f'<div class="at" style="left:{r1(lx)}px;top:{r1(ly)}px"><div class="cm">'
                                  f'<div class="llab" data-fx="pop" data-t="{t}">{esc(spec.get("label") or spec.get("tag"))}</div></div></div>')
                continue
            st = LINE_STYLE.get(spec.get("style", "yellow"), LINE_STYLE["yellow"])
            uid = o.uid()
            dur = 1.6 if spec.get("style") in ("river", "road") else 1.2
            mk = "".join(f'<path class="mk" d="{_d(s)}" stroke="#fff" stroke-width="{st["gw"] + 24}" fill="none" '
                         f'stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{int(_plen(s)) + 30}" '
                         f'stroke-dashoffset="{int(_plen(s)) + 30}" data-len="{int(_plen(s)) + 30}"/>' for s in segs)
            dd = " ".join(_d(s) for s in segs)
            body = [f'<path d="{dd}" fill="none" stroke="{st["glow"]}" stroke-width="{st["gw"]}" opacity=".5" '
                    f'stroke-linecap="round" stroke-linejoin="round" filter="url(#glow10)"/>']
            if st.get("under"):
                body.append(f'<path d="{dd}" fill="none" stroke="{st["under"]}" stroke-width="{st["w"] + 5}" stroke-linecap="round" stroke-linejoin="round"/>')
            dash = f' stroke-dasharray="{st["dash"]}"' if st.get("dash") else ""
            body.append(f'<path d="{dd}" fill="none" stroke="{st["core"]}" stroke-width="{st["w"]}"{dash} '
                        f'stroke-linecap="round" stroke-linejoin="round"/>')
            if st.get("center"):
                body.append(f'<path d="{dd}" fill="none" stroke="#f5f5f5" stroke-width="3" stroke-dasharray="14 14"/>')
            o.svg.append(f'<g data-fx="line" data-t="{t}" data-d="{dur}"><mask id="{uid}" maskUnits="userSpaceOnUse" '
                         f'x="-500" y="-500" width="2080" height="2920">{mk}</mask><g mask="url(#{uid})">{"".join(body)}</g></g>')
            sfx.append((t, "whoosh"))
            label = spec.get("label") or spec.get("tag")
            if label:
                longest = max(segs, key=_plen)
                mx, my, ang = _midpoint(longest, spec.get("label_at", 0.5))
                if math.hypot(mx - sx, my - sy) < 115:
                    cands = [_midpoint(longest, f) for f in (0.72, 0.28, 0.82, 0.18)]
                    mx, my, ang = max(cands, key=lambda c: math.hypot(c[0] - sx, c[1] - sy))
                mx, my = _clamp(mx, my, 200, 240, 1460)
                cls = "ltag" if spec.get("tag") and not spec.get("label") else "llab"
                o.html.append(f'<div class="at" style="left:{r1(mx)}px;top:{r1(my)}px;transform:rotate({ang:.1f}deg)">'
                              f'<div class="cm"><div class="{cls}" data-fx="pop" data-t="{round(t + dur * 0.7, 3)}">{esc(label)}</div></div></div>')
                boxes.append((mx - 170, my - 36, mx + 170, my + 36))
        elif kind == "pois":
            for j, key in enumerate(spec):
                ll = G.resolve_point(key, sb, geo)
                if not ll:
                    continue
                x, y = G.to_screen(view, ll)
                if not _on_screen(x, y):
                    continue
                x = max(48, min(W - 48, x))
                y = max(210, min(1490, y))
                p = sb.get("places", {}).get(key, {})
                name = str(p.get("name", key))
                icon = p.get("icon") or TYPE_ICON.get(p.get("type", ""), "pin")
                avail_r = max(140, W - x - 78)
                avail_l = max(140, x - 78)
                raw_w = max(120, len(name) * 18 + 30)
                side = "l" if (x + 62 + min(raw_w, 360) > W - 32 and avail_l >= avail_r) else "r"
                if side == "r" and avail_r < 220 and avail_l > avail_r:
                    side = "l"

                def _poi_box(px, py, sd):
                    mw = min(360, avail_l if sd == "l" else avail_r)
                    lw = min(raw_w, mw)
                    lh = 60 if raw_w <= mw else 92
                    if sd == "r":
                        return (px - 28, py - 28, px + 66 + lw, py - 28 + lh), mw, lh
                    return (px - 66 - lw, py - 28, px + 28, py - 28 + lh), mw, lh

                alt = "l" if side == "r" else "r"
                sides_try = [side] + ([alt] if (avail_l if alt == "l" else avail_r) >= 180 else [])
                chosen = None
                for step in range(0, 14):
                    dys = [0] if step == 0 else [step * 74, -step * 74]
                    for dy in dys:
                        yc = y + dy
                        if not (210 <= yc <= 1480):
                            continue
                        for sd in sides_try:
                            cand_box, cand_mw, cand_lh = _poi_box(x, yc, sd)
                            if not any(_overlaps(cand_box, b, pad=12) for b in boxes):
                                chosen = (yc, sd, cand_box, cand_mw)
                                break
                        if chosen:
                            break
                    if chosen:
                        break
                if chosen:
                    y, side, box, mw = chosen
                else:
                    box, mw, _ = _poi_box(x, y, side)
                boxes.append(box)
                o.html.append(f'<div class="at" style="left:{r1(x)}px;top:{r1(y)}px"><div class="poi {side}" data-fx="pop" '
                              f'data-t="{round(t + j * 0.3, 3)}"><div class="pi">{poi_svg(icon, st_cfg["poi_icon_color"])}</div>'
                              f'<div class="pl" style="max-width:{int(mw)}px">{esc(name)}</div></div></div>')
            sfx.append((t, "ping"))
        elif kind == "callout":
            ll = G.resolve_point(spec, sb, geo)
            if not ll:
                continue
            x, y = G.to_screen(view, ll)
            if not _on_screen(x, y):
                continue
            p = sb.get("places", {}).get(spec, {})
            src = p.get("photo") or geo.get("thumbs", {}).get(spec)
            bw, bh = 250, 165
            # đặt khung ảnh về phía xa lô đất để không che tuyến đường từ lô tới điểm
            bx = x - bw - 70 if x <= sx else x + 70
            by = y - bh - 150 if y <= sy else y + 90
            bx, by = max(50, min(W - bw - 50, bx)), max(220, min(1340, by))
            cbox = (bx, by, bx + bw, by + bh + 52)
            for _ in range(6):
                if not any(_overlaps(cbox, b) for b in boxes):
                    break
                by = by - 220 if by > 650 else by + 220
                by = max(220, min(1340, by))
                cbox = (bx, by, bx + bw, by + bh + 52)
            boxes.append(cbox)
            lx2, ly2 = bx + bw / 2, (by + bh + 46) if by < y else by
            o.svg.append(f'<path d="M{r1(x)},{r1(y)} L{r1(lx2)},{r1(ly2)}" stroke="#fff" stroke-width="3" '
                         f'data-fx="fade" data-t="{t}"/>')
            o.svg.append(f'<circle cx="{r1(x)}" cy="{r1(y)}" r="9" fill="#fff" stroke="#111" stroke-width="3" data-fx="fade" data-t="{t}"/>')
            img = f'<img src="{esc(src)}" alt="">' if src else ""
            o.html.append(f'<div class="callout" style="left:{r1(bx)}px;top:{r1(by)}px;width:{bw}px" data-fx="pop" '
                          f'data-t="{round(t + 0.15, 3)}">{img}<div class="cl">{esc(p.get("name", spec))}</div></div>')
            sfx.append((t, "ping"))
        elif kind == "media":
            dur_m = max(0.3, win["end"] - t)
            m_tag = _media_tag(spec, t, dur_m, track_fn, proj, kb=True)
            if m_tag:
                if st_cfg.get("map_media_mode") == "split":
                    cap = f'<div class="minset-cap">{esc(spec.get("caption"))}</div>' if spec.get("caption") else ""
                    o.html.append(f'<div class="map-card" data-fx="up" data-t="{t}">{m_tag}{cap}</div>')
                else:
                    o.html.append(f'<div class="inset" data-fx="slide" data-from="-700,0,-8" data-t="{t}">{m_tag}</div>')
        elif kind == "photo":
            if os.path.isfile(os.path.join(proj, spec)):
                o.html.append(f'<div class="inset" data-fx="slide" data-from="-700,0,-8" data-t="{t}"><img src="{esc(spec)}" alt=""></div>')
        elif kind == "quote":
            pos = spec.get("pos", "bottom")
            col = {"yellow": "#ffe14a", "red": "#ff2b3a"}.get(spec.get("color"), "#ffffff")
            if pos == "top" or has_photo:
                top = top_q_y
                top_q_y += 150
            else:
                top = bot_q_y
                bot_q_y -= 150
            o.html.append(f'<div class="quote" style="top:{top}px;color:{col}" data-fx="words" data-t="{t}">{_words(spec["text"])}</div>')
            boxes.append((55, top, W - 55, top + 130))
        elif kind == "cta":
            o.html.append(f'<div class="cta"><div class="c1" data-fx="pop" data-t="{t}">{esc(spec.get("line1"))}</div>'
                          + (f'<div class="c2" data-fx="pop" data-t="{round(t+0.45,3)}">{esc(spec.get("line2"))}</div>' if spec.get("line2") else "")
                          + (f'<div class="c3" data-fx="pop" data-t="{round(t+0.9,3)}">☎ {esc(spec.get("phone"))}</div>' if spec.get("phone") else "")
                          + "</div>")
            sfx.append((t, "hit"))
    svg = f'<svg class="ovsvg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{"".join(o.svg)}</svg>'
    return svg + "".join(o.html), sfx


def _chars(s):
    # khoảng trắng để ngoài span để dòng dài còn xuống dòng được
    return "".join(f'<span class="ch">{esc(c)}</span>' if c != " " else " " for c in str(s or ""))


def _words(s):
    return " ".join(f'<span class="w">{esc(w)}</span>' for w in str(s or "").split())


# ---------------------------------------------------------------- màn hình nền lưới tối

def panel_html(k, sc, sb, win, proj, track_fn=None):
    track_fn = track_fn or (lambda: 10 + k)
    typ = sc["type"]
    st, en = win["start"], win["end"]
    sents = win["sents"] or [(st + 0.3, en - 0.5)]
    sfx = [(st + 0.05, "whoosh")]
    ok = lambda p: p and os.path.isfile(os.path.join(proj, p))
    out = []
    if typ == "media-hook":
        dur = max(0.3, en - st)
        m_html = _media_tag(sc.get("media"), st, dur, track_fn, proj, cls="hero-media-el", kb=True)
        pr = sc.get("price") or {}
        badge = f'<div class="badge-pill" data-fx="fade" data-t="{round(st + 0.15, 3)}">{esc(sc.get("badge"))}</div>' if sc.get("badge") else ""
        pre = f'<div class="pre" data-fx="up" data-t="{round(st + 0.25, 3)}">{esc(pr.get("pre"))}</div>' if pr.get("pre") else ""
        pval = str(pr.get("value") or "")
        pfs = min(156, max(72, int(880 / max(1, len(pval) * 0.6))))
        sub = f'<div class="sub" data-fx="type" data-t="{round(st + 0.65, 3)}">{_chars(pr.get("sub"))}</div>' if pr.get("sub") else ""
        addr = f'<div class="hero-addr" data-fx="up" data-t="{round(st + 0.85, 3)}">{esc(sc.get("subtitle"))}</div>' if sc.get("subtitle") else ""
        return (f'<div class="hero-media">{m_html}</div>'
                f'<div class="hero-card">{badge}{pre}'
                f'<div class="price" data-fx="zoomtext" data-t="{round(st + 0.35, 3)}" style="font-size:{pfs}px">{esc(pval)}</div>'
                f'{sub}{addr}</div>'), [(st + 0.35, "hit")]

    if typ in ("lot-card", "spec-card"):
        plan = sb.get("plan") or {}
        show_plan = sc.get("show_plan", typ == "lot-card") and bool(plan.get("lots") or plan.get("image"))
        hero_img = sc.get("hero_image") if ok(sc.get("hero_image")) else ""
        kpis = sc.get("kpis") or []
        card_top = 750
        if show_plan:
            if plan.get("image") and ok(plan.get("image")):
                out.append(f'<div class="pplan-img" data-fx="up" data-t="{round(st + 0.2, 3)}"><img src="{esc(plan["image"])}" alt=""></div>')
            else:
                inner, tw, hh = plan_svg(plan, f"p{k}")
                if inner and tw > 0 and hh > 0:
                    pad = 4
                    out.append(f'<svg class="pplan" viewBox="{-tw/2-pad:.1f} {-hh/2-pad - hh*0.18:.1f} {tw+2*pad:.1f} {hh*1.36+2*pad:.1f}" '
                               f'data-fx="plan" data-t="{round(st + 0.25, 3)}"><g data-fx="none">{inner}</g></svg>')
        elif hero_img:
            out.append(f'<div class="spec-hero" data-fx="up" data-t="{round(st + 0.15, 3)}"><img src="{esc(hero_img)}" alt="" data-fx="kenburns" data-t="{round(st, 3)}" data-d="{round(max(0.5, en - st), 3)}"></div>')
            card_top = 690
        elif kpis:
            boxes_html = "".join(
                f'<div class="kpi-box" data-fx="pop" data-t="{round(st + 0.2 + i * 0.18, 3)}">'
                f'<div class="kpi-lbl">{esc(lbl)}</div><div class="kpi-val">{esc(val)}</div></div>'
                for i, (lbl, val) in enumerate(kpis[:3])
            )
            out.append(f'<div class="kpi-row">{boxes_html}</div>')
            card_top = 470
        else:
            card_top = 340

        t0 = st + 0.55
        rows = sc.get("rows") or []
        notes = sc.get("notes") or []
        n = 1 + len(rows) + len(notes)
        anchors = [s[0] for s in sents]
        tt = lambda i: round(max(t0, anchors[min(len(anchors) - 1, i * len(anchors) // max(1, n))] if i else t0), 3)
        body = [f'<div class="lt" data-fx="type" data-t="{tt(0)}">{_chars(sc.get("title"))}</div>']
        for i, (a, b) in enumerate(rows):
            ti = max(tt(i + 1), t0 + 0.55 * (i + 1))
            body.append(f'<div class="ll" data-fx="type" data-t="{round(ti,3)}">{_chars(a)}</div>'
                        f'<div class="lv" data-fx="type" data-t="{round(ti + 0.35,3)}">{_chars(b)}</div>')
        for j, note in enumerate(notes):
            ti = max(tt(len(rows) + 1 + j), t0 + 0.55 * (len(rows) + 1 + j))
            body.append(f'<div class="ln" data-fx="type" data-t="{round(ti,3)}">{_chars(note)}</div>')
        out.append(f'<div class="lcard" style="top:{card_top}px" data-fx="up" data-t="{round(t0 - 0.25, 3)}">{"".join(body)}</div>')
        sfx.append((t0, "click"))
    elif typ == "media-tour":
        items_raw = sc.get("items") or sc.get("photos") or []
        items = [p if isinstance(p, dict) else {"src": p, "kind": "image"} for p in items_raw]
        items = [p for p in items if ok(p.get("src"))]
        layout = sc.get("layout", "full-bleed")
        if layout == "collage" and len(items) <= 3 and all(p.get("kind") != "video" for p in items):
            layouts = {
                1: [(70, 300, 940, 680, "0,-900,-1.5", "")],
                2: [(70, 130, 940, 560, "0,-900,-1.5", ""), (70, 840, 940, 560, "900,0,1.5", "")],
                3: [(70, 120, 940, 520, "0,-900,-1.5", ""),
                    (50, 790, 470, 500, "-800,0,-2", " compact"),
                    (560, 790, 470, 500, "800,0,2", " compact")],
            }
            slots = layouts.get(len(items), layouts[3])
            for i, p in enumerate(items):
                x, y, w, h, fr, extra = slots[i]
                t = round(st + 0.3 + i * max(0.85, (en - st - 1.3) / max(1, len(items))), 3)
                cap = f'<div class="pcap">{esc(p.get("caption"))}</div>' if p.get("caption") else ""
                out.append(f'<div class="pframe{extra}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px" data-fx="slide" '
                           f'data-from="{fr}" data-t="{t}"><img src="{esc(p["src"])}" alt="">{cap}</div>')
                sfx.append((t, "whoosh"))
        else:
            n = max(1, len(items))
            starts = [s[0] for s in sents]
            bounds = [st] + ([max(st + 0.2, starts[i] - 0.15) for i in range(1, n)] if len(starts) == n
                             else [st + (en - st) * i / n for i in range(1, n)]) + [en]
            slides = []
            for i, p in enumerate(items):
                a, b = round(bounds[i], 3), round(bounds[i + 1], 3)
                d_slot = round(max(0.3, b - a), 3)
                m_tag = _media_tag(p, a, d_slot, track_fn, proj, cls="tour-media-el", kb=True)
                cap = f'<div class="tour-cap" data-fx="up" data-t="{round(a + 0.15, 3)}">{esc(p.get("caption"))}</div>' if p.get("caption") else ""
                idx_pill = f'<div class="tour-idx">{i + 1:02d} / {n:02d}</div>' if n > 1 else ""
                ex = f' data-exit="{round(b - 0.2, 3)}"' if i < n - 1 else ""
                slides.append(f'<div class="tour-slide" data-fx="fade" data-t="{a}"{ex}>{m_tag}<div class="tour-scrim"></div>{idx_pill}{cap}</div>')
                if i > 0:
                    sfx.append((a, "whoosh"))
            return "".join(slides), sfx
    elif typ == "photos":
        ph = [p for p in sc.get("photos") or [] if ok(p.get("src") if isinstance(p, dict) else p)][:3]
        layouts = {
            1: [(70, 300, 940, 680, "0,-900,-1.5", "")],
            2: [(70, 130, 940, 560, "0,-900,-1.5", ""), (70, 840, 940, 560, "900,0,1.5", "")],
            3: [(70, 120, 940, 520, "0,-900,-1.5", ""),
                (50, 790, 470, 500, "-800,0,-2", " compact"),
                (560, 790, 470, 500, "800,0,2", " compact")],
        }
        slots = layouts.get(len(ph), layouts[3])
        for i, p in enumerate(ph):
            p = p if isinstance(p, dict) else {"src": p}
            x, y, w, h, fr, extra = slots[i]
            t = round(st + 0.3 + i * max(0.9, (en - st - 1.5) / max(1, len(ph))), 3)
            cap = f'<div class="pcap">{esc(p.get("caption"))}</div>' if p.get("caption") else ""
            out.append(f'<div class="pframe{extra}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px" data-fx="slide" '
                       f'data-from="{fr}" data-t="{t}"><img src="{esc(p["src"])}" alt="">{cap}</div>')
            sfx.append((t, "whoosh"))
    elif typ == "benefits":
        items = sc.get("items") or []
        n = max(1, len(items))
        starts = [s[0] for s in sents]
        bounds = [st + 0.25] + ([max(st + 0.25, starts[i] - 0.2) for i in range(1, n)] if len(starts) == n
                                else [st + (en - st) * i / n for i in range(1, n)]) + [en]
        for i, it in enumerate(items):
            a, b = round(bounds[i], 3), round(bounds[i + 1], 3)
            ph = [p for p in it.get("photos") or [] if ok(p.get("src"))][:2]
            imgs = ""
            if len(ph) == 1:
                m0 = _media_tag(ph[0], a + 0.65, max(0.3, b - a - 0.65), track_fn, proj, kb=False)
                imgs = f'<div class="bph one" data-fx="slide" data-from="0,700,6" data-t="{round(a+0.7,3)}">{m0}{_bcap(ph[0])}</div>'
            elif len(ph) == 2:
                imgs = "".join(
                    f'<div class="bph two t{j}" data-fx="slide" data-from="{"-800" if j == 0 else "800"},0,{-4 if j == 0 else 4}" '
                    f'data-t="{round(a+0.7+j*0.6,3)}">{_media_tag(p, a+0.7+j*0.6, max(0.3, b - (a+0.7+j*0.6)), track_fn, proj, kb=False)}{_bcap(p)}</div>'
                    for j, p in enumerate(ph))
            cls = "bitem" + ("" if ph else " solo")
            out.append(f'<div class="{cls}" data-fx="fade" data-t="{a}" data-exit="{round(b - 0.25, 3) if i < n - 1 else ""}">'
                       f'<div class="bicon" data-fx="pop" data-t="{a}">{benefit_svg(it.get("icon", "house"), f"g{k}_{i}")}</div>'
                       f'<div class="btit" data-fx="words" data-t="{round(a+0.25,3)}">{_words(it.get("title"))}</div>{imgs}</div>')
            sfx.append((a, "ping"))
    return f'<div class="grid" data-fx="griddrift" data-t="{st}" data-until="{en}"></div>' + "".join(out), sfx


def _bcap(p):
    return f'<div class="bcap">{esc(p.get("caption"))}</div>' if p.get("caption") else ""


# ---------------------------------------------------------------- âm thanh

def wav_dur(path):
    try:
        with wave.open(path, "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 1.0


def sfx_tags(proj, events, total):
    names = {"whoosh": "sfx_whoosh.wav", "hit": "sfx_hit.wav", "ping": "sfx_ping.wav", "click": "sfx_click.wav"}
    vol = {"whoosh": 0.45, "hit": 0.55, "ping": 0.4, "click": 0.4}
    pri = {"hit": 0, "whoosh": 1, "ping": 2, "click": 3}
    chosen = []
    for t, kind in sorted(events, key=lambda e: (pri[e[1]], e[0])):
        if t < 0.05 or t > total - 0.5 or any(abs(t - c[0]) < 1.6 for c in chosen):
            continue
        chosen.append((t, kind))
    out = []
    for i, (t, kind) in enumerate(sorted(chosen)):
        f = os.path.join(proj, "assets", names[kind])
        if not os.path.isfile(f):
            continue
        d = round(min(wav_dur(f), total - t), 3)
        out.append(f'<audio id="sfx{i+1}" src="assets/{names[kind]}" data-start="{round(t,3)}" data-duration="{d}" '
                   f'data-track-index="{40 + i}" data-volume="{vol[kind]}"></audio>')
    return "\n".join(out)
