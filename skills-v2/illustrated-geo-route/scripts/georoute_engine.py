#!/usr/bin/env python3
"""Illustrated Geo Route — 9:16 continuous-camera stylized map storyteller & QA checker.

CLI:
  python3 georoute_engine.py check  <storyboard.json>
  python3 georoute_engine.py stills <storyboard.json> [--out qa_contact_sheet.jpg]
  python3 georoute_engine.py full   <storyboard.json> [--out output.mp4] [--voice voice.wav] [--fps 30]
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
SHARED_FONTS = SKILL_DIR.parent / "_shared" / "fonts"

sys.path.insert(0, str(SCRIPT_DIR))
from georoute_style import CARTO_PALETTES, apply_plan_to_storyboard, plan_style
from georoute_art import (
    MAP_H, MAP_W, build_map_canvas, hex_rgb,
    make_mascot_sticker, make_sticker_icon, make_vehicle_sticker,
)
from sound_bed import build_sound_bed

OUT_W, OUT_H = 1080, 1920


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for p in [
        SHARED_FONTS / name,
        SHARED_FONTS / "BeVietnamPro-ExtraBold.ttf",
        SHARED_FONTS / "BarlowCondensed-ExtraBold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]:
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except OSError:
                continue
    return ImageFont.load_default()


def ease_in_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2


def ease_out_back(x: float) -> float:
    x = max(0.0, min(1.0, x))
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * ((x - 1) ** 3) + c1 * ((x - 1) ** 2)


def ensure_planned(sb: dict) -> dict:
    if "style_plan" not in sb:
        plan = plan_style(sb, [], seed=sb.get("seed", 42))
        return apply_plan_to_storyboard(sb, plan)
    return sb


def build_timeline(sb: dict) -> tuple[list[dict], float]:
    beats = sb.get("beats", [])
    out, t = [], 0.0
    for i, b in enumerate(beats):
        dur = float(b.get("duration", max(2.8, len(b.get("text", "").split()) * 0.42 + 0.8)))
        rec = dict(b)
        rec["index"] = i
        rec["t0"] = t
        rec["t1"] = t + dur
        rec["duration"] = dur
        out.append(rec)
        t += dur
    return out, t


def sample_polyline(pts: list[tuple[float, float]], frac: float) -> tuple[list[tuple[float, float]], tuple[float, float]]:
    """Return partial polyline up to frac in [0,1] and the head point."""
    if len(pts) < 2:
        return pts, (pts[0] if pts else (0.0, 0.0))
    segs = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    total = sum(segs) or 1.0
    target = max(0.0, min(1.0, frac)) * total
    acc = 0.0
    out = [pts[0]]
    for i, L in enumerate(segs):
        if acc + L >= target:
            u = (target - acc) / max(1e-6, L)
            px = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u
            py = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u
            out.append((px, py))
            return out, (px, py)
        out.append(pts[i + 1])
        acc += L
    return out, pts[-1]


def smooth_route(raw_pts: list[tuple[float, float]], steps: int = 12) -> list[tuple[float, float]]:
    """Subdivide polyline with smooth Catmull-Rom curves so routes look hand-drawn."""
    if len(raw_pts) < 3:
        return raw_pts
    ext = [raw_pts[0]] + list(raw_pts) + [raw_pts[-1]]
    res = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(steps):
            t = s / float(steps)
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            res.append((x, y))
    res.append(raw_pts[-1])
    return res


def get_camera_target(beat: dict, hubs_px: dict, cam_style: str, local_u: float, route_pts: list) -> tuple[float, float, float]:
    """Compute map-space (cx, cy, zoom) target for a beat using the planned camera style."""
    focus = beat.get("focus", "overview")
    if focus == "vehicle" and route_pts:
        _, (vx, vy) = sample_polyline(route_pts, local_u)
        z = 1.65 if cam_style == "chase_vehicle_tight" else 1.38
        return vx, vy, z
    if focus in hubs_px:
        hx, hy, _ = hubs_px[focus]
        z_base = float(beat.get("zoom", 1.55))
        if cam_style == "zoom_pulse_callout":
            z_base += 0.16 * math.sin(math.pi * local_u)
        elif cam_style == "diagonal_sweep":
            hx += (local_u - 0.5) * 140
            hy -= (local_u - 0.5) * 90
        elif cam_style == "low_horizon_lead":
            hy -= 90
            z_base *= 1.08
        elif cam_style == "wide_corridor_drift":
            z_base *= 0.86
        return float(hx), float(hy), z_base
    # Overview framing across all hubs
    xs = [v[0] for v in hubs_px.values()]
    ys = [v[1] for v in hubs_px.values()]
    cx = (min(xs) + max(xs)) / 2.0
    cy = (min(ys) + max(ys)) / 2.0
    if cam_style == "spiral_reveal":
        cx += math.cos(local_u * 2.0) * 60
        cy += math.sin(local_u * 2.0) * 45
    return cx, cy, float(beat.get("zoom", 0.92))


def draw_route_on_map(draw: ImageDraw.ImageDraw, pts: list[tuple[float, float]], route_style: str, pal: dict):
    if len(pts) < 2:
        return
    rcol = hex_rgb(pal["route"])
    ralt = hex_rgb(pal["route_alt"])
    ink = hex_rgb(pal["ink"])
    if route_style == "glow_gold":
        draw.line(pts, fill=ink, width=18, joint="curve")
        draw.line(pts, fill=rcol, width=11, joint="curve")
    elif route_style == "dashed_emerald":
        for i in range(0, len(pts) - 1, 2):
            draw.line([pts[i], pts[min(i + 1, len(pts) - 1)]], fill=ink, width=15)
            draw.line([pts[i], pts[min(i + 1, len(pts) - 1)]], fill=ralt, width=9)
    elif route_style == "double_cream":
        draw.line(pts, fill=ink, width=20, joint="curve")
        draw.line(pts, fill=(252, 246, 228), width=12, joint="curve")
        draw.line(pts, fill=rcol, width=4, joint="curve")
    elif route_style == "pulse_cyan":
        draw.line(pts, fill=(20, 46, 66), width=18, joint="curve")
        draw.line(pts, fill=ralt, width=10, joint="curve")
    else:
        draw.line(pts, fill=ink, width=16, joint="curve")
        draw.line(pts, fill=(255, 138, 62), width=9, joint="curve")


def paste_rgba_centered(dst: Image.Image, src: Image.Image, cx: int, cy: int, scale: float = 1.0):
    if scale <= 0.02:
        return
    nw, nh = max(2, int(src.width * scale)), max(2, int(src.height * scale))
    resized = src if abs(scale - 1.0) < 0.01 else src.resize((nw, nh), Image.LANCZOS)
    x0, y0 = int(cx - nw // 2), int(cy - nh // 2)
    dst.paste(resized, (x0, y0), resized)


def draw_hub_label(draw: ImageDraw.ImageDraw, cx: int, cy: int, label: str, font, ink):
    draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(255, 255, 255), outline=ink, width=3)
    tb = draw.textbbox((0, 0), label, font=font)
    tw = tb[2] - tb[0]
    tx, ty = cx - tw // 2, cy + 12
    draw.text((tx, ty), label, font=font, fill=(255, 255, 255), stroke_width=5, stroke_fill=ink)


def draw_top_title(img: Image.Image, title: str, subtitle: str, pal: dict) -> tuple[int, int, int, int]:
    if not title:
        return (0, 0, 0, 0)
    draw = ImageDraw.Draw(img)
    t_u = title.upper()
    s_u = (subtitle or "").upper()
    f1_size = 76
    f1 = load_font("BeVietnamPro-ExtraBold.ttf", f1_size)
    while f1_size > 40:
        if draw.textbbox((0, 0), t_u, font=f1)[2] <= OUT_W - 110:
            break
        f1_size -= 4
        f1 = load_font("BeVietnamPro-ExtraBold.ttf", f1_size)
    b1 = draw.textbbox((0, 0), t_u, font=f1)
    w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
    x1, y1 = (OUT_W - w1) // 2, 130
    hi = hex_rgb(pal["title_hi"])
    ink = hex_rgb(pal["ink"])
    draw.text((x1 + 3, y1 + 6), t_u, font=f1, fill=(0, 0, 0), stroke_width=10, stroke_fill=(0, 0, 0))
    draw.text((x1, y1), t_u, font=f1, fill=hi, stroke_width=8, stroke_fill=ink)

    bot_y = y1 + h1 + 14
    if s_u:
        f2_size = 42
        f2 = load_font("BeVietnamPro-ExtraBold.ttf", f2_size)
        while f2_size > 24:
            if draw.textbbox((0, 0), s_u, font=f2)[2] <= OUT_W - 120:
                break
            f2_size -= 2
            f2 = load_font("BeVietnamPro-ExtraBold.ttf", f2_size)
        b2 = draw.textbbox((0, 0), s_u, font=f2)
        w2, h2 = b2[2] - b2[0], b2[3] - b2[1]
        x2 = (OUT_W - w2) // 2
        draw.text((x2 + 2, bot_y + 4), s_u, font=f2, fill=(0, 0, 0), stroke_width=7, stroke_fill=(0, 0, 0))
        draw.text((x2, bot_y), s_u, font=f2, fill=(255, 255, 255), stroke_width=6, stroke_fill=ink)
        bot_y += h2 + 12
    return (x1, y1, x1 + w1, bot_y)


def draw_source_ribbon(img: Image.Image, text: str, style: str, pal: dict, slide_u: float = 1.0):
    if not text:
        return
    draw = ImageDraw.Draw(img)
    font = load_font("BeVietnamPro-ExtraBold.ttf", 36)
    label = text.upper()
    bb = draw.textbbox((0, 0), label, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 28, 14
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    off_x = int((1.0 - ease_out_back(slide_u)) * -(bw + 60))
    x0, y0 = off_x, 225
    rib = hex_rgb(pal["ribbon"])
    ink = hex_rgb(pal["ink"])
    if style == "pill_bold":
        draw.rounded_rectangle([x0 + 28, y0, x0 + 28 + bw, y0 + bh], radius=22, fill=rib, outline=(255, 255, 255), width=3)
        draw.text((x0 + 28 + pad_x, y0 + pad_y - bb[1]), label, font=font, fill=(255, 255, 255))
    elif style == "bookmark_flag":
        pts = [(x0, y0), (x0 + bw + 34, y0), (x0 + bw + 14, y0 + bh // 2), (x0 + bw + 34, y0 + bh), (x0, y0 + bh)]
        draw.polygon(pts, fill=rib, outline=(255, 255, 255))
        draw.text((x0 + pad_x, y0 + pad_y - bb[1]), label, font=font, fill=(255, 255, 255))
    elif style == "stamp_box":
        draw.rectangle([x0 + 28, y0, x0 + 28 + bw, y0 + bh], fill=(252, 246, 232), outline=rib, width=5)
        draw.text((x0 + 28 + pad_x, y0 + pad_y - bb[1]), label, font=font, fill=rib)
    else:  # tag_skew (Video 2 BÁO 2011 magenta ribbon!)
        pts = [(x0, y0), (x0 + bw + 26, y0), (x0 + bw + 8, y0 + bh), (x0, y0 + bh)]
        draw.polygon(pts, fill=rib)
        draw.line(pts + [pts[0]], fill=ink, width=3)
        draw.text((x0 + pad_x, y0 + pad_y - bb[1]), label, font=font, fill=(255, 255, 255))


def draw_karaoke_subtitle(img: Image.Image, text: str, local_t: float, duration: float, pal: dict) -> tuple[int, int, int, int]:
    if not text.strip():
        return (0, 0, 0, 0)
    draw = ImageDraw.Draw(img)
    words = text.split()
    chunk_size = 4
    chunks = [words[i:i + chunk_size] for i in range(0, len(words), chunk_size)]
    prog = max(0.0, min(0.999, local_t / max(0.05, duration)))
    gi = int(prog * len(words))
    ci = min(len(chunks) - 1, gi // chunk_size)
    cwords = chunks[ci]
    active = gi - ci * chunk_size

    font = load_font("BeVietnamPro-ExtraBold.ttf", 52)
    full = " ".join(cwords)
    if draw.textbbox((0, 0), full, font=font)[2] > OUT_W - 150:
        font = load_font("BeVietnamPro-ExtraBold.ttf", 44)
    fb = draw.textbbox((0, 0), full, font=font)
    lw, lh = fb[2] - fb[0], fb[3] - fb[1]
    x = (OUT_W - lw) // 2
    y = int(OUT_H * 0.72)
    hi = hex_rgb(pal["sub_hi"])
    ink = hex_rgb(pal["ink"])
    min_x = x
    for wi, w in enumerate(cwords):
        fill = hi if wi == active else (255, 255, 255)
        draw.text((x + 3, y + 5), w, font=font, fill=(0, 0, 0), stroke_width=8, stroke_fill=(0, 0, 0))
        draw.text((x, y), w, font=font, fill=fill, stroke_width=7, stroke_fill=ink)
        x += int(draw.textlength(w + " ", font=font))
    return (min_x, y, x, y + lh + 10)


def render_frame_at(sb: dict, timeline: list[dict], t: float, assets: dict) -> tuple[Image.Image, dict]:
    plan = sb["style_plan"]
    pal = CARTO_PALETTES[plan["palette"]]
    base_map: Image.Image = assets["map"]
    hubs_px: dict = assets["hubs"]

    # Locate current beat & smoothly interpolate camera from previous beat
    beat = timeline[-1]
    for b in timeline:
        if b["t0"] <= t < b["t1"]:
            beat = b
            break
    local_t = max(0.0, t - beat["t0"])
    local_u = local_t / max(0.05, beat["duration"])

    # Build main smoothed route polyline across hubs
    route_keys = sb.get("route_hubs") or ["origin", "mid1", "mid2", "hub", "dest"]
    raw_route = [(hubs_px[k][0], hubs_px[k][1]) for k in route_keys if k in hubs_px]
    s_route = smooth_route(raw_route, steps=14)
    branch_keys = sb.get("branch_hubs") or ["hub", "branch"]
    s_branch = smooth_route([(hubs_px[k][0], hubs_px[k][1]) for k in branch_keys if k in hubs_px], steps=10)

    # Camera transition interpolation over first 0.55s of each beat
    cam_style = plan["camera_style"]
    tr_style = plan["transition"]
    cx, cy, zoom = get_camera_target(beat, hubs_px, cam_style, local_u, s_route)
    tr_dur = 0.55 if tr_style != "snap_whip_blur" else 0.26
    blur_amt = 0
    if beat["index"] > 0 and local_t < tr_dur:
        prev_b = timeline[beat["index"] - 1]
        pcx, pcy, pzoom = get_camera_target(prev_b, hubs_px, cam_style, 1.0, s_route)
        u = ease_in_out_cubic(local_t / tr_dur)
        cx = pcx + (cx - pcx) * u
        cy = pcy + (cy - pcy) * u
        zoom = pzoom + (zoom - pzoom) * u
        if tr_style == "swoosh_zoom_arc" or tr_style == "pullback_dive":
            zoom *= 1.0 - 0.18 * math.sin(math.pi * u)
        elif tr_style == "snap_whip_blur":
            blur_amt = int(7 * math.sin(math.pi * u))
        elif tr_style == "step_hop_bounce":
            cy -= 55 * math.sin(math.pi * u)

    # Draw dynamic map layer (routes, hub labels, pop-in stickers, moving vehicle)
    layer = base_map.copy()
    draw = ImageDraw.Draw(layer)
    ink = hex_rgb(pal["ink"])
    label_font = load_font("BeVietnamPro-ExtraBold.ttf", 28)

    # Draw main route progressively or full depending on beat
    route_prog = float(beat.get("route_progress", 1.0))
    if beat.get("animate_route"):
        r0, r1 = beat["animate_route"]
        route_prog = r0 + (r1 - r0) * ease_in_out_cubic(local_u)
    vis_route, veh_pt = sample_polyline(s_route, route_prog)
    draw_route_on_map(draw, vis_route, plan["route_style"], pal)

    if beat.get("show_branch") and len(s_branch) >= 2:
        draw_route_on_map(draw, s_branch, "dashed_emerald", pal)

    # Override hub display names from storyboard if provided
    custom_labels = sb.get("hub_labels", {})
    for hk, (hx, hy, default_lbl) in hubs_px.items():
        lbl = custom_labels.get(hk, default_lbl)
        draw_hub_label(draw, hx, hy, lbl, label_font, ink)

    # Draw active sticker props on target hubs with bouncy pop-in
    pop_u = min(1.0, local_t / 0.35)
    pop_sc = ease_out_back(pop_u)
    stickers_spec = beat.get("stickers") or []
    if not stickers_spec and beat.get("focus") in hubs_px:
        # Auto-pick from planned accent stickers if beat didn't hardcode
        auto_st = plan["accent_stickers"][beat["index"] % len(plan["accent_stickers"])]
        stickers_spec = [{"hub": beat["focus"], "icon": auto_st, "offset": [0, -110]}]
    for st in stickers_spec:
        hk = st.get("hub", "hub")
        if hk not in hubs_px:
            continue
        hx, hy, _ = hubs_px[hk]
        ox, oy = st.get("offset", [0, -115])
        ic_name = st.get("icon", "produce_crate")
        if ic_name not in assets["stickers"]:
            assets["stickers"][ic_name] = make_sticker_icon(ic_name, 170)
        paste_rgba_centered(layer, assets["stickers"][ic_name], int(hx + ox), int(hy + oy), scale=pop_sc)
        if st.get("tag"):
            tag_txt = st["tag"].upper()
            tb = draw.textbbox((0, 0), tag_txt, font=label_font)
            draw.text((hx + ox - (tb[2] - tb[0]) // 2, hy + oy - 115), tag_txt, font=label_font, fill=(255, 255, 255), stroke_width=5, stroke_fill=ink)

    # Draw moving vehicle along route
    if beat.get("show_vehicle", True) and len(vis_route) >= 2:
        v_bounce = int(math.sin(t * 14.0) * 4)
        paste_rgba_centered(layer, assets["vehicle"], int(veh_pt[0]), int(veh_pt[1] - 18 + v_bounce), scale=1.0)

    # Crop & zoom camera viewport out of 2200x2800 map canvas -> 1080x1920
    vw = int(OUT_W / max(0.55, zoom))
    vh = int(OUT_H / max(0.55, zoom))
    vw = min(MAP_W, vw)
    vh = min(MAP_H, vh)
    x0 = max(0, min(MAP_W - vw, int(cx - vw / 2)))
    y0 = max(0, min(MAP_H - vh, int(cy - vh / 2)))
    frame = layer.crop((x0, y0, x0 + vw, y0 + vh)).resize((OUT_W, OUT_H), Image.LANCZOS)
    if blur_amt >= 2:
        frame = frame.filter(ImageFilter.BoxBlur(blur_amt))

    # Optional spotlight dim during transition
    if tr_style == "spotlight_dim" and beat["index"] > 0 and local_t < 0.35:
        dark = Image.new("RGB", (OUT_W, OUT_H), (12, 18, 26))
        frame = Image.blend(frame, dark, 0.25 * (1.0 - local_t / 0.35))

    # Optional compass emblem
    if plan.get("show_compass"):
        cd = ImageDraw.Draw(frame)
        ccx, ccy, cr = OUT_W - 84, 300, 34
        cd.ellipse([ccx - cr, ccy - cr, ccx + cr, ccy + cr], fill=(20, 28, 38), outline=(255, 255, 255), width=3)
        cd.polygon([(ccx, ccy - cr + 6), (ccx + 10, ccy), (ccx - 10, ccy)], fill=hex_rgb(pal["ribbon"]))
        cd.polygon([(ccx, ccy + cr - 6), (ccx + 10, ccy), (ccx - 10, ccy)], fill=(235, 240, 245))

    # Persistent corner narrator mascot (Video 2 trâu nón lá!)
    if beat.get("show_mascot", False):
        m_pop = ease_out_back(min(1.0, local_t / 0.30))
        m_bob = int(math.sin(t * 7.5) * 8)
        mx = 155 if plan["mascot_corner"] == "bottom_left" else OUT_W - 155
        my = int(OUT_H * 0.80) + m_bob
        paste_rgba_centered(frame, assets["mascot"], mx, my, scale=m_pop)

    title_box = (0, 0, 0, 0)
    if beat.get("show_title", False):
        title_box = draw_top_title(frame, sb.get("title", ""), sb.get("subtitle", ""), pal)

    if beat.get("ribbon"):
        draw_source_ribbon(frame, beat["ribbon"], plan["ribbon_style"], pal, slide_u=min(1.0, local_t / 0.35))

    sub_box = draw_karaoke_subtitle(frame, beat.get("text", ""), local_t, beat["duration"], pal)
    return frame, {"title_box": title_box, "sub_box": sub_box, "beat_index": beat["index"]}


def init_assets(sb: dict) -> dict:
    plan = sb["style_plan"]
    pal = CARTO_PALETTES[plan["palette"]]
    base_map, hubs_px = build_map_canvas(plan["region"], pal, plan["ocean_texture"], plan["paper_texture"], seed=plan["seed"])
    return {
        "map": base_map,
        "hubs": hubs_px,
        "vehicle": make_vehicle_sticker(plan["vehicle"], 124),
        "mascot": make_mascot_sticker(plan["mascot"], 220),
        "stickers": {},
    }


def check_storyboard(sb: dict) -> list[str]:
    sb = ensure_planned(sb)
    timeline, _ = build_timeline(sb)
    assets = init_assets(sb)
    errs = []
    for b in timeline:
        _, meta = render_frame_at(sb, timeline, b["t0"] + b["duration"] * 0.5, assets)
        tx0, ty0, tx1, ty1 = meta["title_box"]
        sx0, sy0, sx1, sy1 = meta["sub_box"]
        if tx1 > tx0 and (tx0 < 24 or tx1 > OUT_W - 24):
            errs.append(f"beat {b['index']}: title clipped {meta['title_box']}")
        if sx1 > sx0 and (sx0 < 30 or sx1 > OUT_W - 30 or sy1 > OUT_H - 180):
            errs.append(f"beat {b['index']}: subtitle outside safe zone {meta['sub_box']}")
    return errs


def cmd_check(args):
    sb = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
    errs = check_storyboard(sb)
    if errs:
        for e in errs:
            print("ERROR:", e)
        sys.exit(1)
    print("frame check: OK")


def cmd_stills(args):
    sb_path = Path(args.storyboard)
    sb = ensure_planned(json.loads(sb_path.read_text(encoding="utf-8")))
    timeline, total_dur = build_timeline(sb)
    assets = init_assets(sb)
    errs = check_storyboard(sb)

    sample_times = [b["t0"] + b["duration"] * 0.55 for b in timeline]
    if len(sample_times) > 8:
        step = len(sample_times) / 8.0
        sample_times = [sample_times[int(i * step)] for i in range(8)]

    tw, th = 360, 640
    cols = min(4, max(1, len(sample_times)))
    rows = math.ceil(len(sample_times) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (16, 20, 26))
    for i, ts in enumerate(sample_times):
        fr, _ = render_frame_at(sb, timeline, ts, assets)
        sheet.paste(fr.resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * th))

    out = Path(args.out) if args.out else sb_path.parent / "qa_contact_sheet.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=92)
    print(f"Saved contact sheet ({len(sample_times)} frames, {total_dur:.1f}s) -> {out}")
    if errs:
        for e in errs:
            print("ERROR:", e)
        sys.exit(1)
    print("frame check: OK")


def cmd_full(args):
    sb_path = Path(args.storyboard)
    sb = ensure_planned(json.loads(sb_path.read_text(encoding="utf-8")))
    errs = check_storyboard(sb)
    if errs:
        for e in errs:
            print("ERROR:", e)
        sys.exit(1)

    timeline, total_dur = build_timeline(sb)
    assets = init_assets(sb)
    fps = args.fps
    n_frames = max(1, int(math.ceil(total_dur * fps)))
    out_mp4 = Path(args.out) if args.out else sb_path.parent / f"{sb.get('slug', 'output')}.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        bed_wav = Path(tmp) / "bed.wav"
        build_sound_bed(total_dur, [b["t0"] for b in timeline], bed_wav, seed=sb["style_plan"]["seed"])
        audio_inputs = ["-i", str(bed_wav)]
        audio_map = ["-map", "0:v:0", "-map", "1:a:0"]
        if args.voice and Path(args.voice).exists():
            audio_inputs = ["-i", str(args.voice), "-i", str(bed_wav)]
            audio_map = [
                "-filter_complex", "[1:a]volume=1.0[v];[2:a]volume=0.22[b];[v][b]amix=inputs=2:duration=longest[a]",
                "-map", "0:v:0", "-map", "[a]",
            ]
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{OUT_W}x{OUT_H}", "-r", str(fps), "-i", "-",
            *audio_inputs, *audio_map,
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        for fi in range(n_frames):
            fr, _ = render_frame_at(sb, timeline, fi / float(fps), assets)
            proc.stdin.write(fr.tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg render failed")
    print(f"Rendered {n_frames} frames ({total_dur:.1f}s @ {fps}fps) -> {out_mp4}")
    print("frame check: OK")


def main():
    p = argparse.ArgumentParser(description="Illustrated Geo Route renderer")
    sub = p.add_subparsers(dest="cmd", required=True)
    sc = sub.add_parser("check")
    sc.add_argument("storyboard")
    sc.set_defaults(func=cmd_check)
    ss = sub.add_parser("stills")
    ss.add_argument("storyboard")
    ss.add_argument("--out")
    ss.set_defaults(func=cmd_stills)
    sf = sub.add_parser("full")
    sf.add_argument("storyboard")
    sf.add_argument("--out")
    sf.add_argument("--voice")
    sf.add_argument("--fps", type=int, default=30)
    sf.set_defaults(func=cmd_full)
    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
