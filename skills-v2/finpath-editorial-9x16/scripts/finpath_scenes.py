#!/usr/bin/env python3
"""Finpath Editorial 9:16 — 14 high-craft editorial scene renderers matching every visual
motif observed across the 4 Finpath reference videos (FDI VN, Gym Center, PNJ, Vietjet).

Every scene has:
  - continuous subtle motion (0 frozen frames)
  - internal sub-beats every 0.8–2.5s (text slam, highlight sweep, oval draw, stamp hit, chart grow)
  - deterministic SFX & screen-shake timestamps aligned to visual impacts
  - clean safe zones (top >= 150px, bottom <= 1710px)
"""
from __future__ import annotations

import math
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from finpath_assets import MediaPool, scene_asset_rel
from finpath_primitives import (
    draw_drifting_clouds,
    draw_glowing_region_outline,
    draw_hand_oval,
    draw_neon_highlighter,
    draw_optional_captions,
    draw_polaroid_callout,
    draw_rubber_stamp,
    draw_style_chrome,
    draw_styled_panel,
    draw_tape_label,
    draw_timeline_runner,
    get_vector_sprite,
    make_diecut_sticker,
    paste_centered,
    paste_glow,
)
from finpath_style import (
    H,
    SAFE_LEFT,
    SAFE_RIGHT,
    W,
    apply_camera_and_transitions,
    clamp01,
    draw_shadow_text,
    ease_in_out_cubic,
    ease_out_back,
    ease_out_cubic,
    ease_out_expo,
    fit_cover,
    load_font,
    make_broll_stage,
    make_dark_grid_stage,
    make_kraft_stage,
    make_procedural_satellite_stage,
    make_wood_desk_stage,
    progress,
    text_size,
    wrap_text,
)

SCENE_TYPES = [
    "satellite_zoom_hook",
    "title_card_slam",
    "shutter_grid",
    "geo_route_map",
    "news_receipt",
    "dossier_stamp",
    "bar_chart",
    "line_chart",
    "tier_table",
    "flow_network",
    "stack_tower",
    "split_compare",
    "sticker_collage",
    "kinetic_equation",
]


# ---------------------------------------------------------------------------
# Shared Stage Resolver & Header/Source Utilities
# ---------------------------------------------------------------------------
def _build_stage(scene: dict[str, Any], t: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    stype = scene.get("type", "kinetic_equation")
    default_stage = {
        "satellite_zoom_hook": "satellite",
        "geo_route_map": "satellite",
        "title_card_slam": "broll",
        "dossier_stamp": "wood",
        "news_receipt": "kraft_split",
        "sticker_collage": "kraft_split",
        "shutter_grid": "dark",
    }.get(stype, "dark")
    stage = scene.get("stage", default_stage)
    sid = scene.get("id", "s01")

    if stage == "satellite":
        map_rel = scene_asset_rel(scene, "map_image", f"assets/maps/{sid}_map.jpg")
        custom = media.get_frame(map_rel, t_sec=t)
        mode = "city" if str(scene.get("map_region", "")).lower() in ("hcmc", "hanoi", "london", "seoul", "danang", "singapore", "los_angeles") else "region"
        return make_procedural_satellite_stage(pal, seed=seed, mode=mode, custom_img=custom)
    if stage == "wood":
        return make_wood_desk_stage(pal, seed=seed)
    if stage == "kraft":
        return make_kraft_stage(pal, seed=seed)
    if stage == "kraft_split":
        split_y = int(scene.get("split_y", 760))
        top_dark = bool(scene.get("top_dark", True))
        return make_kraft_stage(pal, seed=seed, split_y=split_y, top_dark=top_dark)
    if stage == "broll":
        bg_rel = scene_asset_rel(scene, "bg_media", f"assets/media/{sid}_bg.jpg")
        bg = media.get_frame(bg_rel, t_sec=t)
        bw = bool(scene.get("bg_bw", stype == "title_card_slam" and scene.get("mood") == "crisis"))
        blur = float(scene.get("bg_blur", 3.2 if stype == "title_card_slam" else 6.0))
        scrim = float(scene.get("bg_scrim", 0.50))
        return make_broll_stage(bg, pal, bw=bw, blur_radius=blur, scrim=scrim, seed=seed)
    return make_dark_grid_stage(pal, seed=seed)


def _is_light_stage(scene: dict[str, Any], pal: dict[str, Any]) -> bool:
    stype = scene.get("type", "kinetic_equation")
    default_stage = {
        "satellite_zoom_hook": "satellite",
        "geo_route_map": "satellite",
        "title_card_slam": "broll",
        "dossier_stamp": "wood",
        "news_receipt": "kraft_split",
        "sticker_collage": "kraft_split",
        "shutter_grid": "dark",
    }.get(stype, "dark")
    stage = scene.get("stage", default_stage)
    if stage == "kraft":
        return True
    return bool(pal.get("light", False)) and stage == "dark"


def _draw_top_kicker_and_title(
    canvas: Image.Image,
    scene: dict[str, Any],
    t: float,
    pal: dict[str, Any],
    y_base: int = 190,
    dark_text: bool = False,
) -> int:
    """Draws an animated kicker tape badge + crisp headline; returns y bottom cursor."""
    dark_text = dark_text or _is_light_stage(scene, pal)
    st = pal.get("style") or {}
    hl_font_key = st.get("headline_font", "extrabold")
    y = y_base
    if scene.get("timeline"):
        y = max(y, 368)

    kicker = scene.get("kicker") or scene.get("tag")
    if kicker:
        pk = ease_out_back(progress(t, 0.05, 0.30), 1.4)
        k_bg = pal["danger"] if scene.get("mood") == "crisis" else pal["accent"]
        k_fg = (250, 250, 250) if scene.get("mood") == "crisis" else pal.get("accent_fg", pal["highlight_fg"])
        draw_tape_label(
            canvas,
            W // 2,
            y,
            str(kicker).upper(),
            bg=k_bg,
            fg=k_fg,
            font_size=28,
            angle=-1.4,
            scale=pk,
            alpha=clamp01(progress(t, 0.02, 0.18)),
            pal=pal,
        )
        y += 66

    headline = scene.get("headline") or ""
    if headline:
        ph = ease_out_cubic(progress(t, 0.10, 0.32))
        hl_sz = int(scene.get("headline_size", 66 if hl_font_key == "condensed" else 58))
        f = load_font(hl_font_key, hl_sz)
        d = ImageDraw.Draw(canvas, "RGBA")
        lines = wrap_text(d, str(headline).upper(), f, W - 120, max_lines=3)
        lh = hl_sz + 14
        fg = pal["ink"] if dark_text else pal["text"]
        accent_words = set(str(w).upper() for w in (scene.get("accent_words") or []))
        y_off = int((1.0 - ph) * 36)
        for i, ln in enumerate(lines):
            is_accent_line = any(aw in ln for aw in accent_words) if accent_words else (i == len(lines) - 1 and len(lines) > 1 and not dark_text)
            if dark_text and i == len(lines) - 1 and len(lines) > 1:
                col = (*pal["accent"], 255)
            else:
                col = (*pal["accent"], 255) if (is_accent_line and not dark_text) else (*fg, 255)
            draw_shadow_text(
                canvas,
                (W // 2, y + i * lh + y_off),
                ln,
                f,
                col,
                anchor="mt",
                shadow_alpha=0 if dark_text else 195,
            )
        y += len(lines) * lh + 18
    return y


def _draw_source_footer(canvas: Image.Image, text: str | None, pal: dict[str, Any], dark_text: bool = False) -> None:
    if not text:
        return
    f = load_font("mono_reg", 22)
    col = (70, 74, 78, 220) if dark_text else (178, 186, 190, 210)
    draw_shadow_text(canvas, (W // 2, H - 150), f"NGUỒN: {str(text).upper()}", f, col, anchor="mm", shadow_alpha=0 if dark_text else 140)


def _format_animated_num(target_str: str, p: float) -> str:
    """Smoothly counts up the numeric prefix inside strings like '475 TỶ USD' or '7.000 TỶ'."""
    import re
    m = re.search(r"([+-]?\d+(?:[.,]\d+)?)", target_str)
    if not m or p >= 0.995:
        return target_str
    raw = m.group(1)
    sep = "." if ("." in raw and len(raw.split(".")[-1]) == 3) else ("," if "," in raw else "")
    clean = raw.replace(".", "").replace(",", ".") if sep == "." else raw.replace(",", ".")
    try:
        val = float(clean)
    except ValueError:
        return target_str
    cur = val * ease_out_expo(p)
    if sep == ".":
        fmt = f"{int(round(cur)):,}".replace(",", ".")
    elif "." in raw or "," in raw:
        dec = len(raw.split(sep)[-1]) if sep else 1
        fmt = f"{cur:.{dec}f}"
        if "," in raw:
            fmt = fmt.replace(".", ",")
    else:
        fmt = f"{int(round(cur))}"
    return target_str[:m.start(1)] + fmt + target_str[m.end(1):]


# ---------------------------------------------------------------------------
# 1. SATELLITE ZOOM HOOK (Opening signature of FDI VN, Gym Center, Vietjet)
# ---------------------------------------------------------------------------
def _render_satellite_zoom_hook(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    # Smooth extra aerial zoom-in across the hook
    z = 1.0 + 0.16 * ease_out_cubic(clamp01(t / max(0.5, dur)))
    nw, nh = int(W * z), int(H * z)
    zoomed = canvas.resize((nw, nh), Image.Resampling.BILINEAR)
    canvas = zoomed.crop(((nw - W) // 2, (nh - H) // 2, (nw + W) // 2, (nh + H) // 2))

    region = str(scene.get("map_region") or "vietnam")
    draw_glowing_region_outline(canvas, region, pal["accent"], alpha_fill=30, p=progress(t, 0.12, 0.85))
    draw_drifting_clouds(canvas, t, seed=seed)

    # Animated radar ping at focal point
    fx = float(scene.get("focus_x", 0.52)) * W
    fy = float(scene.get("focus_y", 0.56)) * H
    pulse = (t * 0.9) % 1.0
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow, "RGBA")
    r_ping = 26 + pulse * 170
    a_ping = int((1.0 - pulse) * 210)
    dg.ellipse((fx - r_ping, fy - r_ping, fx + r_ping, fy + r_ping), outline=(*pal["accent"], a_ping), width=5)
    dg.ellipse((fx - 14, fy - 14, fx + 14, fy + 14), fill=(*pal["accent"], 255))
    paste_glow(canvas, glow, radii=(6, 16))

    # Hero die-cut icon or custom cutout photo swooping onto map
    sid = scene.get("id", "s01")
    hero_im = media.get_frame(scene_asset_rel(scene, "hero_image", f"assets/media/{sid}_hero.png"), t_sec=t)
    p_hero = ease_out_back(progress(t, 0.22, 0.45), 1.5)
    if hero_im is not None:
        st = make_diecut_sticker(hero_im.resize((340, int(340 * hero_im.height / max(1, hero_im.width))), Image.Resampling.LANCZOS), stroke=8)
    else:
        st = get_vector_sprite(str(scene.get("icon") or "cargo_ship"), size=270, accent=pal["accent"], diecut=True)
    bob = math.sin(t * 2.8) * 8.0
    paste_centered(canvas, st, fx, fy - 70 + bob, scale=p_hero, angle=-4.0 + math.sin(t * 1.8) * 2.5, alpha=clamp01(progress(t, 0.18, 0.25)))

    # Top kicker + massive lime hook stat & title
    y = _draw_top_kicker_and_title(canvas, scene, t, pal, y_base=210)
    big_num = scene.get("big_number")
    if big_num:
        pn = progress(t, 0.35, 0.85)
        txt = _format_animated_num(str(big_num), pn)
        fn = load_font("extrabold", 112)
        sc = ease_out_back(progress(t, 0.30, 0.35), 1.35)
        draw_shadow_text(canvas, (W // 2, max(y + 18, H - 430)), txt, fn, (*pal["accent"], 255), anchor="mm", stroke_width=5, stroke_fill=(12, 16, 14))
        if scene.get("sub_number"):
            draw_tape_label(canvas, W // 2, max(y + 106, H - 335), str(scene["sub_number"]).upper(), bg=(242, 244, 240), fg=pal["ink"], font_size=30, angle=-1.5, scale=sc)

    _draw_source_footer(canvas, scene.get("source"), pal)
    return canvas


# ---------------------------------------------------------------------------
# 2. TITLE CARD SLAM (Signature Finpath Full-Screen Dramatic Hook / Chapter Slam)
# ---------------------------------------------------------------------------
def _render_title_card_slam(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    d = ImageDraw.Draw(canvas, "RGBA")

    # Subtle diagonal editorial speed accent strips at top & bottom corners
    p_bar = ease_out_expo(progress(t, 0.04, 0.35))
    bar_w = int(420 * p_bar)
    d.rectangle((0, 140, bar_w, 152), fill=(*pal["accent"], 235))
    d.rectangle((W - bar_w, H - 175, W, H - 163), fill=(*pal["accent"], 235))

    # Giant centered kinetic stacked title lines
    lines = scene.get("title_lines") or wrap_text(d, str(scene.get("headline") or "BÍ MẬT ĐẰNG SAU").upper(), load_font("extrabold", 88), W - 120, max_lines=4)
    highlight_idx = int(scene.get("highlight_line", len(lines) - 1))
    base_y = 660 if not scene.get("big_number") else 540

    if scene.get("kicker"):
        draw_tape_label(
            canvas,
            W // 2,
            base_y - 110,
            str(scene["kicker"]).upper(),
            bg=pal["danger"] if scene.get("mood") == "crisis" else pal["accent"],
            fg=(250, 250, 250) if scene.get("mood") == "crisis" else pal["ink"],
            font_size=32,
            angle=-2.4,
            scale=ease_out_back(progress(t, 0.04, 0.26), 1.6),
        )

    f_main = load_font("extrabold", int(scene.get("title_size", 86)))
    lh = int(scene.get("title_size", 86)) + 26
    for i, ln in enumerate(lines):
        p = ease_out_back(progress(t, 0.12 + i * 0.16, 0.32), 1.35)
        al = clamp01(progress(t, 0.10 + i * 0.16, 0.16))
        if al <= 0.01:
            continue
        cy = base_y + i * lh
        if i == highlight_idx:
            bg_c = pal["danger"] if scene.get("mood") == "crisis" else pal["accent"]
            fg_c = (252, 252, 252) if scene.get("mood") == "crisis" else pal["ink"]
            draw_tape_label(canvas, W // 2, cy, str(ln).upper(), bg=bg_c, fg=fg_c, font_size=int(scene.get("title_size", 86)) - 6, angle=-1.6 if i % 2 == 0 else 1.4, scale=p, alpha=al, pad_x=30, pad_y=14)
        else:
            y_slide = int((1.0 - ease_out_cubic(progress(t, 0.12 + i * 0.16, 0.28))) * 50)
            draw_shadow_text(canvas, (W // 2, cy + y_slide), str(ln).upper(), f_main, (248, 250, 248, int(255 * al)), anchor="mm", stroke_width=4)

    if scene.get("big_number"):
        pn = progress(t, 0.45, 0.80)
        txt = _format_animated_num(str(scene["big_number"]), pn)
        f_big = load_font("extrabold", 124)
        draw_shadow_text(canvas, (W // 2, base_y + len(lines) * lh + 115), txt, f_big, (*pal["accent_alt"], 255), anchor="mm", stroke_width=6)

    if scene.get("subtext"):
        ps = clamp01(progress(t, 0.65, 0.35))
        f_sub = load_font("bold", 34)
        draw_shadow_text(canvas, (W // 2, H - 310), str(scene["subtext"]), f_sub, (226, 232, 230, int(245 * ps)), anchor="mm")

    if scene.get("stamp"):
        draw_rubber_stamp(canvas, W // 2 + 120, base_y + len(lines) * lh + 55, str(scene["stamp"]).upper(), t, float(scene.get("stamp_at", 1.15)), color=pal["danger"], font_size=56)

    _draw_source_footer(canvas, scene.get("source"), pal)
    return canvas


# ---------------------------------------------------------------------------
# 3. SHUTTER GRID (Dense B&W Photo Wall + Lime Scan + Big Center Stat — Gym/FDI)
# ---------------------------------------------------------------------------
def _render_shutter_grid(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = Image.new("RGB", (W, H), pal["bg_dark"])
    cols, rows = int(scene.get("cols", 3)), int(scene.get("rows", 4))
    gap = 12
    tw = (W - gap * (cols + 1)) // cols
    th = (H - gap * (rows + 1)) // rows

    sid = scene.get("id", "s01")
    tile_paths = list(scene.get("tile_images") or [])
    loaded_tiles: list[Image.Image] = []
    for ti in range(max(len(tile_paths), 6)):
        rel = tile_paths[ti] if ti < len(tile_paths) and tile_paths[ti] else f"assets/media/{sid}_tile{ti + 1}.jpg"
        im = media.get_frame(rel, t_sec=t)
        if im is not None:
            loaded_tiles.append(ImageEnhance.Color(fit_cover(im, tw, th)).enhance(0.15))

    d = ImageDraw.Draw(canvas, "RGBA")
    active_cell = int(t * 2.6) % (cols * rows)
    icons = ["factory", "cargo_ship", "car", "gold_bar", "bank", "cash_stack", "airplane", "gym_card", "document"]

    for r in range(rows):
        for c in range(cols):
            idx = r * cols + c
            x0 = gap + c * (tw + gap)
            y0 = gap + r * (th + gap)
            # Rapid shutter cascade pop-in
            p_cell = ease_out_cubic(progress(t, idx * 0.045, 0.24))
            if p_cell <= 0.02:
                continue
            if loaded_tiles:
                tile = loaded_tiles[idx % len(loaded_tiles)].copy()
                if idx != active_cell:
                    tile = ImageEnhance.Brightness(tile).enhance(0.45)
                else:
                    tile = ImageEnhance.Brightness(tile).enhance(0.88)
                canvas.paste(tile, (x0, y0))
            else:
                shade = 26 + ((idx * 17 + seed) % 24)
                d.rectangle((x0, y0, x0 + tw, y0 + th), fill=(shade, shade + 2, shade + 4, 255))
                sp = get_vector_sprite(icons[(idx + seed) % len(icons)], size=110, accent=pal["accent"], diecut=False)
                paste_centered(canvas, sp, x0 + tw // 2, y0 + th // 2, scale=0.85, alpha=0.45 if idx != active_cell else 0.92)

            # Highlight active scanning cell with electric lime frame
            if idx == active_cell:
                d.rectangle((x0, y0, x0 + tw, y0 + th), outline=(*pal["accent"], 240), width=5)
                d.rectangle((x0 + 4, y0 + 4, x0 + tw - 4, y0 + th - 4), fill=(*pal["accent"], 28))
            else:
                d.rectangle((x0, y0, x0 + tw, y0 + th), outline=(255, 255, 255, 28), width=2)

    # Dark radial center scrim so central stat pops with razor contrast
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(scrim, "RGBA")
    ds.rounded_rectangle((74, 580, W - 74, 1340), radius=28, fill=(10, 12, 14, 224), outline=(*pal["accent"], 230), width=4)
    canvas.paste(scrim, (0, 0), scrim)

    if scene.get("kicker"):
        draw_tape_label(canvas, W // 2, 650, str(scene["kicker"]).upper(), bg=pal["accent"], fg=pal["ink"], font_size=30, angle=-1.8, scale=ease_out_back(progress(t, 0.25, 0.30)))

    big = str(scene.get("big_number") or "100%")
    txt = _format_animated_num(big, progress(t, 0.35, 0.85))
    f_big = load_font("extrabold", 128 if len(txt) <= 8 else 94)
    draw_shadow_text(canvas, (W // 2, 845), txt, f_big, (*pal["accent"], 255), anchor="mm")

    hl = str(scene.get("headline") or "")
    if hl:
        f_h = load_font("extrabold", 52)
        lines = wrap_text(d, hl.upper(), f_h, W - 210, max_lines=3)
        for i, ln in enumerate(lines):
            draw_shadow_text(canvas, (W // 2, 985 + i * 64), ln, f_h, (248, 250, 248, 255), anchor="mt")

    if scene.get("subtext"):
        f_s = load_font("bold", 30)
        draw_shadow_text(canvas, (W // 2, 1255), str(scene["subtext"]), f_s, (190, 198, 194, 240), anchor="mm")

    _draw_source_footer(canvas, scene.get("source"), pal)
    return canvas


# ---------------------------------------------------------------------------
# 4. GEO ROUTE MAP (Satellite + Glowing Arcs + Moving Vehicle + Polaroids)
# ---------------------------------------------------------------------------
def _render_geo_route_map(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    region = str(scene.get("map_region") or "east_asia")
    draw_glowing_region_outline(canvas, region, pal["accent"], alpha_fill=26, p=progress(t, 0.08, 0.55))
    draw_drifting_clouds(canvas, t, seed=seed)

    # Glowing curved route between origin and destination
    orig = scene.get("origin") or {"x": 0.68, "y": 0.39, "label": "SEOUL"}
    dest = scene.get("destination") or {"x": 0.36, "y": 0.66, "label": "VIỆT NAM"}
    x0, y0 = float(orig.get("x", 0.68)) * W, float(orig.get("y", 0.39)) * H
    x1, y1 = float(dest.get("x", 0.36)) * W, float(dest.get("y", 0.66)) * H
    mx = (x0 + x1) * 0.5 - (y1 - y0) * 0.18
    my = (y0 + y1) * 0.5 + (x1 - x0) * 0.18

    p_route = ease_in_out_cubic(progress(t, 0.25, max(0.9, dur * 0.55)))
    pts = []
    steps = 48
    n_draw = max(2, int(round(steps * p_route)))
    for i in range(n_draw + 1):
        u = i / steps
        bx = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u ** 2 * x1
        by = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u ** 2 * y1
        pts.append((bx, by))

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow, "RGBA")
    route_col = pal["danger"] if scene.get("mood") == "crisis" else pal["accent"]
    if len(pts) >= 2:
        dg.line(pts, fill=(*route_col, 255), width=7, joint="curve")
    dg.ellipse((x0 - 13, y0 - 13, x0 + 13, y0 + 13), fill=(*route_col, 255), outline=(14, 16, 18, 255), width=3)
    if p_route > 0.92:
        dg.ellipse((x1 - 15, y1 - 15, x1 + 15, y1 + 15), fill=(*route_col, 255), outline=(255, 255, 255, 255), width=3)
    paste_glow(canvas, glow, radii=(6, 15))

    # Moving vehicle sprite along the Bezier route
    vx, vy = pts[-1]
    veh = get_vector_sprite(str(scene.get("vehicle") or "airplane"), size=124, accent=pal["accent"], diecut=True)
    paste_centered(canvas, veh, vx, vy - 18, scale=1.0)

    # Origin & destination tape labels
    draw_tape_label(canvas, x0, y0 - 52, str(orig.get("label", "ORIGIN")).upper(), bg=(242, 244, 240), fg=pal["ink"], font_size=26, angle=-2.0)
    draw_tape_label(canvas, x1, y1 + 56, str(dest.get("label", "DEST")).upper(), bg=route_col, fg=(255, 255, 255) if route_col == pal["danger"] else pal["ink"], font_size=28, angle=1.5, scale=ease_out_back(progress(t, 0.55, 0.35)))

    # Up to 2 Polaroid photo callouts with leader lines
    sid = scene.get("id", "s01")
    pols = scene.get("polaroids") or []
    default_pos = [(255, 1485, -4.0), (820, 1515, 3.8)]
    for pi, pol in enumerate(pols[:2]):
        if not isinstance(pol, dict):
            continue
        px, py, ang = default_pos[pi]
        px = float(pol.get("x", px))
        py = float(pol.get("y", py))
        pol_rel = pol.get("image") or f"assets/media/{sid}_pol{pi + 1}.jpg"
        photo = media.get_frame(pol_rel, t_sec=t)
        anchor = (x1, y1) if pi == 1 else (x0, y0)
        draw_polaroid_callout(canvas, px, py, photo, str(pol.get("caption", "")), anchor, pal, p=progress(t, 0.45 + pi * 0.35, 0.40), angle=ang)

    _draw_top_kicker_and_title(canvas, scene, t, pal, y_base=185)
    _draw_source_footer(canvas, scene.get("source"), pal)
    return canvas


# ---------------------------------------------------------------------------
# 5. NEWS RECEIPT (Newspaper Clipping + Live Neon Highlighter + Hand-Drawn Red Oval)
# ---------------------------------------------------------------------------
def _render_news_receipt(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    y_top = _draw_top_kicker_and_title(canvas, scene, t, pal, y_base=190)

    # Tactile tilted cream newspaper card
    cw, ch = 910, 860
    card = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
    dc = ImageDraw.Draw(card, "RGBA")
    # Shadow + paper body
    dc.rounded_rectangle((28, 32, cw + 28, ch + 32), radius=12, fill=(0, 0, 0, 155))
    dc.rounded_rectangle((20, 20, cw + 20, ch + 20), radius=10, fill=(242, 238, 228, 255), outline=(196, 188, 174, 255), width=3)

    # Masthead bar (VnExpress / Bloomberg / CafeF / Reuters / Official Notice)
    outlet = str(scene.get("outlet") or "BÁO CÁO TÀI CHÍNH").upper()
    date_str = str(scene.get("date") or "HỒ SƠ CÔNG BỐ").upper()
    dc.rectangle((46, 48, cw - 6, 108), fill=(22, 24, 26, 255))
    dc.text((68, 78), outlet, font=load_font("extrabold", 28), fill=(*pal["accent"], 255), anchor="lm")
    dc.text((cw - 24, 78), date_str, font=load_font("mono", 22), fill=(220, 224, 220, 230), anchor="rm")

    # Optional inset photo inside the article
    sid = scene.get("id", "s01")
    hero = media.get_frame(scene_asset_rel(scene, "hero_image", f"assets/media/{sid}_hero.png"), t_sec=t)
    cur_y = 132
    if hero is not None:
        ph = fit_cover(hero, cw - 52, 255)
        card.paste(ph, (46, cur_y))
        cur_y += 278

    # Article headline with live sweeping neon-lime highlighter!
    news_hl = str(scene.get("news_headline") or scene.get("headline") or "THÔNG TIN TRỌNG YẾU")
    f_nh = load_font("extrabold", 42)
    hl_lines = wrap_text(dc, news_hl, f_nh, cw - 76, max_lines=3)
    hl_start_y = cur_y
    for i, ln in enumerate(hl_lines):
        lw, lh = text_size(dc, ln, f_nh)
        p_hl = progress(t, 0.45 + i * 0.24, 0.36)
        draw_neon_highlighter(card, (48, cur_y + 4, 48 + lw + 18, cur_y + lh + 14), p_hl, color=pal["highlight_bg"], alpha=215)
        dc.text((54, cur_y + 2), ln, font=f_nh, fill=(16, 18, 20, 255), anchor="la")
        cur_y += lh + 22

    # Body snippet / key quote
    body = str(scene.get("news_body") or scene.get("subtext") or "")
    if body:
        cur_y += 12
        f_b = load_font("medium", 29)
        b_lines = wrap_text(dc, body, f_b, cw - 76, max_lines=5)
        for ln in b_lines:
            dc.text((54, cur_y), ln, font=f_b, fill=(56, 60, 64, 245), anchor="la")
            cur_y += 42

    # Key circled figure box inside receipt
    circle_text = scene.get("circle_text") or scene.get("big_number")
    if circle_text:
        cy_box = max(cur_y + 46, ch - 108)
        f_ct = load_font("extrabold", 56)
        tw, th = text_size(dc, str(circle_text), f_ct)
        cx_box = 20 + cw // 2
        dc.text((cx_box, cy_box), str(circle_text), font=f_ct, fill=(*pal["danger"], 255), anchor="mm")
        draw_hand_oval(card, (cx_box - tw * 0.58 - 22, cy_box - th * 0.65 - 12, cx_box + tw * 0.58 + 22, cy_box + th * 0.65 + 14), progress(t, 1.05, 0.55), color=pal["danger"], width=7, seed=seed)

    p_card = ease_out_back(progress(t, 0.08, 0.38), 1.25)
    card_cy = max(y_top + 465, 980)
    paste_centered(canvas, card, W // 2, card_cy, scale=p_card, angle=-1.4 + math.sin(t * 1.1) * 0.5)

    if scene.get("stamp"):
        draw_rubber_stamp(canvas, W // 2 + 185, card_cy + 275, str(scene["stamp"]).upper(), t, float(scene.get("stamp_at", 1.35)), color=pal["danger"], font_size=52)

    _draw_source_footer(canvas, scene.get("source"), pal)
    return canvas


# ---------------------------------------------------------------------------
# 6. DOSSIER STAMP (Top-Down Wooden Desk + Legal Papers + Heavy Crimson Stamp Slam)
# ---------------------------------------------------------------------------
def _render_dossier_stamp(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    y_top = _draw_top_kicker_and_title(canvas, scene, t, pal, y_base=190)

    # Background stacked manila folder + rotated second sheet for rich 3D desk depth
    cx, cy = W // 2, max(y_top + 470, 990)
    back_sheet = Image.new("RGBA", (860, 940), (0, 0, 0, 0))
    db = ImageDraw.Draw(back_sheet, "RGBA")
    db.rounded_rectangle((16, 16, 844, 924), radius=10, fill=(214, 194, 152, 255), outline=(140, 118, 82, 255), width=3)
    paste_centered(canvas, back_sheet, cx - 22, cy + 16, scale=ease_out_cubic(progress(t, 0.04, 0.30)), angle=4.2)

    # Main official legal/contract document sheet
    dw, dh = 840, 900
    doc = Image.new("RGBA", (dw + 40, dh + 40), (0, 0, 0, 0))
    dd = ImageDraw.Draw(doc, "RGBA")
    dd.rounded_rectangle((28, 32, dw + 28, dh + 32), radius=8, fill=(0, 0, 0, 150))
    dd.rounded_rectangle((20, 20, dw + 20, dh + 20), radius=6, fill=(246, 244, 236, 255), outline=(194, 188, 174, 255), width=3)

    # Official header & red-accent file number
    doc_type = str(scene.get("doc_header") or "HỒ SƠ PHÁP LÝ / HỢP ĐỒNG").upper()
    doc_id = str(scene.get("doc_code") or "REF #2026-FP").upper()
    dd.text((64, 66), doc_type, font=load_font("extrabold", 28), fill=(26, 28, 30, 255), anchor="la")
    dd.text((dw - 26, 68), doc_id, font=load_font("mono", 22), fill=(*pal["danger"], 240), anchor="ra")
    dd.line([(64, 114), (dw - 24, 114)], fill=(36, 38, 42, 200), width=4)

    # Clauses / rows with live neon highlighter on flagged clauses
    clauses = scene.get("clauses") or [
        {"label": "ĐIỀU KHOẢN CHÍNH", "value": str(scene.get("subtext") or "Nghĩa vụ thanh toán & chế tài"), "highlight": True},
    ]
    ry = 152
    for idx, cl in enumerate(clauses[:5]):
        lbl = str(cl.get("label", "")) if isinstance(cl, dict) else ""
        val = str(cl.get("value", cl)) if isinstance(cl, dict) else str(cl)
        is_hl = bool(cl.get("highlight", idx == 0)) if isinstance(cl, dict) else (idx == 0)
        if lbl:
            dd.text((64, ry), lbl.upper(), font=load_font("mono", 22), fill=(112, 116, 122, 255), anchor="la")
            ry += 32
        f_v = load_font("bold", 34)
        v_lines = wrap_text(dd, val, f_v, dw - 108, max_lines=2)
        for li, ln in enumerate(v_lines):
            lw, lh = text_size(dd, ln, f_v)
            if is_hl:
                draw_neon_highlighter(doc, (60, ry + 2, 60 + lw + 18, ry + lh + 10), progress(t, 0.35 + idx * 0.25 + li * 0.14, 0.32), color=pal["highlight_bg"], alpha=210)
            dd.text((64, ry), ln, font=f_v, fill=(18, 20, 22, 255), anchor="la")
            ry += lh + 16
        ry += 22
        dd.line([(64, ry - 10), (dw - 24, ry - 10)], fill=(214, 210, 200, 255), width=2)

    # Signature line at bottom of contract
    dd.line([(64, dh - 88), (340, dh - 88)], fill=(90, 94, 98, 200), width=3)
    dd.text((64, dh - 72), "XÁC NHẬN CHÍNH THỨC", font=load_font("mono_reg", 18), fill=(116, 120, 124, 220), anchor="la")

    p_doc = ease_out_back(progress(t, 0.06, 0.35), 1.2)
    paste_centered(canvas, doc, cx, cy, scale=p_doc, angle=-1.8)

    # Dramatic distressed rubber stamp SLAM!
    stamp_txt = str(scene.get("stamp") or "HẾT HIỆU LỰC").upper()
    t_hit = float(scene.get("stamp_at", min(1.35, dur * 0.42)))
    stamp_col = pal["accent"] if scene.get("stamp_tone") == "positive" else pal["danger"]
    draw_rubber_stamp(canvas, cx + 130, cy + 255, stamp_txt, t, t_hit, color=stamp_col, font_size=62, angle=-10.0)

    _draw_source_footer(canvas, scene.get("source"), pal)
    return canvas


# ---------------------------------------------------------------------------
# 7. BAR CHART (Glowing Active/Danger Bar + Animated Growth + Callout Arrow)
# ---------------------------------------------------------------------------
def _render_bar_chart(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    y_top = _draw_top_kicker_and_title(canvas, scene, t, pal, y_base=190)

    bars = scene.get("bars") or [
        {"label": "2020", "value": 40},
        {"label": "2022", "value": 72},
        {"label": "2024", "value": 115, "highlight": True},
    ]
    unit = str(scene.get("unit") or "")
    max_v = max(0.001, max(float(b.get("value", 0)) for b in bars)) * 1.18

    # Glass editorial chart panel
    px0, py0, px1, py1 = 68, max(y_top + 30, 520), W - 68, 1540
    is_light = _is_light_stage(scene, pal)
    draw_styled_panel(canvas, (px0, py0, px1, py1), pal)

    chart_x0, chart_x1 = px0 + 62, px1 - 62
    chart_y0, chart_y1 = py0 + 130, py1 - 135
    d = ImageDraw.Draw(canvas, "RGBA")

    # Horizontal gridlines
    for g in range(5):
        gy = int(chart_y1 - (chart_y1 - chart_y0) * (g / 4.0))
        d.line([(chart_x0, gy), (chart_x1, gy)], fill=(20, 22, 24, 34) if is_light else (255, 255, 255, 28), width=2)

    n = len(bars)
    slot_w = (chart_x1 - chart_x0) / max(1, n)
    bar_w = int(min(130, slot_w * 0.56))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow, "RGBA")

    for i, b in enumerate(bars):
        val = float(b.get("value", 0))
        lbl = str(b.get("label", f"#{i + 1}"))
        disp = str(b.get("display") or (f"{val:g}{unit}"))
        is_hi = bool(b.get("highlight", i == n - 1))
        is_danger = bool(b.get("danger", False))

        pb = ease_out_back(progress(t, 0.22 + i * 0.14, 0.48), 1.05)
        bh = max(6, int((val / max_v) * (chart_y1 - chart_y0) * clamp01(pb)))
        bx_c = int(chart_x0 + slot_w * (i + 0.5))
        bx0, bx1 = bx_c - bar_w // 2, bx_c + bar_w // 2
        by0 = chart_y1 - bh

        if is_danger:
            col = pal["danger"]
        elif is_hi:
            col = pal["accent"]
        else:
            col = (140, 146, 152) if is_light else (94, 108, 114)

        d.rounded_rectangle((bx0, by0, bx1, chart_y1), radius=10, fill=(*col, 245))
        if is_hi or is_danger:
            dg.rounded_rectangle((bx0, by0, bx1, chart_y1), radius=10, outline=(*col, 220), width=4)

        # Value label floating above bar
        num_f = (pal.get("style") or {}).get("number_font", "extrabold")
        f_v = load_font(num_f, 34 if (is_hi or is_danger) else 28)
        v_col = (*col, 255) if (is_hi or is_danger) else ((*pal["ink"], 235) if is_light else (228, 234, 232, 235))
        draw_shadow_text(canvas, (bx_c, by0 - 26), disp, f_v, v_col, anchor="mb", shadow_alpha=0 if is_light else 160)

        # X-axis label
        f_x = load_font("bold", 28)
        x_col = (*pal["accent"], 255) if is_hi else ((*pal["ink"], 220) if is_light else (190, 198, 200, 235))
        draw_shadow_text(canvas, (bx_c, chart_y1 + 36), lbl, f_x, x_col, anchor="mt", shadow_alpha=0 if is_light else 160)

    paste_glow(canvas, glow, radii=(6, 16))

    # Optional callout badge at top-right of chart panel (e.g. "+185% TĂNG TRƯỞNG" or "-48% LAO DỐC")
    badge = scene.get("callout") or scene.get("big_number")
    if badge:
        pb = ease_out_back(progress(t, 0.85, 0.35), 1.5)
        is_neg = str(badge).strip().startswith("-") or scene.get("mood") == "crisis"
        draw_tape_label(canvas, px1 - 210, py0 + 58, str(badge).upper(), bg=pal["danger"] if is_neg else pal["accent"], fg=(252, 252, 252) if is_neg else pal.get("accent_fg", pal["ink"]), font_size=30, angle=2.0, scale=pb, pal=pal)

    _draw_source_footer(canvas, scene.get("source"), pal, dark_text=is_light)
    return canvas


# ---------------------------------------------------------------------------
# 8. LINE CHART (Glowing Trend Curve + Area Fill + Peak/Crash Callout Nodes)
# ---------------------------------------------------------------------------
def _render_line_chart(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    y_top = _draw_top_kicker_and_title(canvas, scene, t, pal, y_base=190)

    points = scene.get("points") or [
        {"label": "2019", "value": 25},
        {"label": "2021", "value": 48},
        {"label": "2023", "value": 92, "note": "ĐỈNH"},
        {"label": "2025", "value": 140},
    ]
    unit = str(scene.get("unit") or "")
    vals = [float(p.get("value", 0)) for p in points]
    vmin, vmax = min(vals) * 0.72, max(vals) * 1.15
    if vmax <= vmin:
        vmax = vmin + 1.0

    px0, py0, px1, py1 = 68, max(y_top + 32, 530), W - 68, 1520
    is_light = _is_light_stage(scene, pal)
    draw_styled_panel(canvas, (px0, py0, px1, py1), pal)

    cx0, cx1 = px0 + 84, px1 - 84
    cy0, cy1 = py0 + 140, py1 - 135
    d = ImageDraw.Draw(canvas, "RGBA")
    for g in range(5):
        gy = int(cy1 - (cy1 - cy0) * (g / 4.0))
        d.line([(cx0 - 20, gy), (cx1 + 20, gy)], fill=(20, 22, 24, 34) if is_light else (255, 255, 255, 26), width=2)

    coords: list[tuple[float, float]] = []
    n = max(2, len(points))
    for i, pt in enumerate(points):
        x = cx0 + (cx1 - cx0) * (i / (n - 1))
        y = cy1 - (cy1 - cy0) * ((float(pt.get("value", 0)) - vmin) / (vmax - vmin))
        coords.append((x, y))

    # Interpolated progressive trace across the chart
    p_trace = ease_in_out_cubic(progress(t, 0.20, max(1.0, dur * 0.56)))
    total_segs = len(coords) - 1
    f_seg = p_trace * total_segs
    drawn: list[tuple[float, float]] = [coords[0]]
    for i in range(total_segs):
        if f_seg >= i + 1:
            drawn.append(coords[i + 1])
        elif f_seg > i:
            u = f_seg - i
            drawn.append((coords[i][0] + (coords[i + 1][0] - coords[i][0]) * u, coords[i][1] + (coords[i + 1][1] - coords[i][1]) * u))
            break

    is_down = vals[-1] < vals[0] or scene.get("mood") == "crisis"
    line_col = pal["danger"] if is_down else pal["accent"]

    if len(drawn) >= 2:
        area = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        da = ImageDraw.Draw(area, "RGBA")
        poly = drawn + [(drawn[-1][0], cy1), (drawn[0][0], cy1)]
        da.polygon(poly, fill=(*line_col, 42))
        canvas.paste(area, (0, 0), area)

        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(glow, "RGBA")
        dg.line(drawn, fill=(*line_col, 255), width=9, joint="curve")
        for i, (px, py) in enumerate(coords):
            if f_seg >= i - 0.05:
                dg.ellipse((px - 11, py - 11, px + 11, py + 11), fill=(*line_col, 255), outline=(14, 18, 20, 255), width=3)
        paste_glow(canvas, glow, radii=(6, 16))

    # X labels and milestone value tags
    for i, pt in enumerate(points):
        px, py = coords[i]
        draw_shadow_text(canvas, (px, cy1 + 36), str(pt.get("label", "")), load_font("bold", 26), (*pal["ink"], 220) if is_light else (195, 204, 206, 235), anchor="mt", shadow_alpha=0 if is_light else 150)
        if f_seg >= i - 0.05:
            disp = str(pt.get("display") or f"{float(pt.get('value', 0)):g}{unit}")
            is_key = bool(pt.get("note") or i in (0, len(points) - 1))
            if is_key:
                num_f = (pal.get("style") or {}).get("number_font", "extrabold")
                draw_shadow_text(canvas, (px, py - 32), disp, load_font(num_f, 30), (*line_col, 255) if i == len(points) - 1 else ((*pal["ink"], 235) if is_light else (242, 246, 244, 245)), anchor="mb", shadow_alpha=0 if is_light else 150)
            if pt.get("note"):
                draw_tape_label(canvas, px, py - 88, str(pt["note"]).upper(), bg=line_col, fg=(252, 252, 252) if is_down else pal.get("accent_fg", pal["ink"]), font_size=24, angle=-2.0, pal=pal)

    if scene.get("callout"):
        draw_tape_label(canvas, W // 2, py0 + 54, str(scene["callout"]).upper(), bg=line_col, fg=(252, 252, 252) if is_down else pal.get("accent_fg", pal["ink"]), font_size=30, angle=0.0, scale=ease_out_back(progress(t, 0.85, 0.35)), pal=pal)

    _draw_source_footer(canvas, scene.get("source"), pal, dark_text=is_light)
    return canvas


# ---------------------------------------------------------------------------
# 9. TIER TABLE (Crisp Pricing / Comparison Table — Gym Center Centuryon Signature)
# ---------------------------------------------------------------------------
def _render_tier_table(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    y_top = _draw_top_kicker_and_title(canvas, scene, t, pal, y_base=190)

    rows = scene.get("rows") or [
        {"name": "GÓI CƠ BẢN", "price": "500K / THÁNG", "note": "Giới hạn"},
        {"name": "GÓI CAO CẤP", "price": "1,8 TRIỆU / THÁNG", "note": "Toàn hệ thống"},
        {"name": "VIP CENTURYON", "price": "120 TRIỆU / NĂM", "note": "Đặc quyền", "highlight": True},
    ]

    x0, x1 = 72, W - 72
    start_y = max(y_top + 48, 560)
    row_h = min(185, int(860 / max(1, len(rows))))
    gap = 24

    d = ImageDraw.Draw(canvas, "RGBA")
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow, "RGBA")

    for i, r in enumerate(rows[:5]):
        pr = ease_out_back(progress(t, 0.18 + i * 0.22, 0.38), 1.25)
        al = clamp01(progress(t, 0.16 + i * 0.22, 0.18))
        if al <= 0.01:
            continue
        ry0 = start_y + i * (row_h + gap) + int((1.0 - clamp01(pr)) * 42)
        ry1 = ry0 + row_h
        is_hi = bool(r.get("highlight", False))
        is_bad = bool(r.get("danger", False))

        is_light = _is_light_stage(scene, pal)
        fill_c = (*pal["accent"], 245) if is_hi else ((*pal["danger"], 235) if is_bad else ((*pal["bg_panel"], 242) if is_light else (*pal["bg_panel"], 232)))
        border_c = (*pal["accent"], 255) if is_hi else ((*pal["danger"], 255) if is_bad else ((*pal["ink"], 210) if is_light else (255, 255, 255, 85)))
        fg_main = pal.get("accent_fg", pal["ink"]) if is_hi else ((248, 250, 248) if is_bad else (pal["ink"] if is_light else (248, 250, 248)))
        fg_sub = (pal.get("accent_fg", (36, 42, 32))) if is_hi else ((236, 224, 224) if is_bad else (pal["muted"] if is_light else (188, 196, 198)))

        draw_styled_panel(canvas, (x0, ry0, x1, ry1), pal, fill=fill_c, border=border_c, border_w=4 if (is_hi or is_bad) else 2)
        if is_hi or is_bad:
            dg.rounded_rectangle((x0, ry0, x1, ry1), radius=int((pal.get("style") or {}).get("card_radius", 18)), outline=border_c, width=5)

        # Left label + note
        draw_shadow_text(canvas, (x0 + 36, ry0 + row_h * 0.36), str(r.get("name", "")).upper(), load_font("extrabold", 36), (*fg_main, 255), anchor="lm", shadow_alpha=0 if (is_hi or is_light) else 120)
        if r.get("note"):
            draw_shadow_text(canvas, (x0 + 36, ry0 + row_h * 0.72), str(r["note"]), load_font("medium", 26), (*fg_sub, 240), anchor="lm", shadow_alpha=0)

        # Right price / metric
        num_f = (pal.get("style") or {}).get("number_font", "extrabold")
        p_col = pal.get("accent_fg", pal["ink"]) if is_hi else (pal["accent"] if not is_bad else (255, 255, 255))
        draw_shadow_text(canvas, (x1 - 36, ry0 + row_h * 0.50), str(r.get("price", "")).upper(), load_font(num_f, 40), (*p_col, 255), anchor="rm", shadow_alpha=0 if (is_hi or is_light) else 140)

    paste_glow(canvas, glow, radii=(6, 14))

    if scene.get("callout"):
        draw_tape_label(canvas, W // 2, start_y + len(rows[:5]) * (row_h + gap) + 52, str(scene["callout"]).upper(), bg=pal["accent_alt"], fg=pal.get("accent_alt_fg", pal["ink"]), font_size=32, angle=-1.5, scale=ease_out_back(progress(t, 1.0, 0.35)), pal=pal)

    _draw_source_footer(canvas, scene.get("source"), pal)
    return canvas


# ---------------------------------------------------------------------------
# 10. FLOW NETWORK (Glowing Policy / Cashflow Nodes + Animated Energy Pulses)
# ---------------------------------------------------------------------------
def _render_flow_network(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    y_top = _draw_top_kicker_and_title(canvas, scene, t, pal, y_base=190)

    nodes = scene.get("nodes") or [
        {"title": "CHÍNH PHỦ", "sub": "Ưu đãi thuế 0%", "icon": "bank"},
        {"title": "TẬP ĐOÀN FDI", "sub": "Rót vốn nhà máy", "icon": "factory"},
        {"title": "XUẤT KHẨU", "sub": "Thu ngoại tệ kỷ lục", "icon": "cargo_ship"},
    ]
    n = min(4, len(nodes))
    start_y = max(y_top + 64, 580)
    step_y = min(285, int(920 / max(1, n)))
    card_w, card_h = 880, 178

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow, "RGBA")
    d = ImageDraw.Draw(canvas, "RGBA")

    for i in range(n):
        cy = start_y + i * step_y + card_h // 2
        if i < n - 1:
            ny = start_y + (i + 1) * step_y + card_h // 2
            p_conn = ease_out_cubic(progress(t, 0.35 + i * 0.32, 0.35))
            if p_conn > 0.02:
                y_a = cy + card_h // 2
                y_b = ny - card_h // 2
                cur_yb = y_a + (y_b - y_a) * p_conn
                # Glowing vertical connector + moving energy bead
                dg.line([(W // 2, y_a), (W // 2, cur_yb)], fill=(*pal["accent"], 240), width=6)
                bead_y = y_a + (y_b - y_a) * ((t * 1.4 + i * 0.3) % 1.0)
                if bead_y <= cur_yb:
                    dg.ellipse((W // 2 - 11, bead_y - 11, W // 2 + 11, bead_y + 11), fill=(*pal["accent"], 255))
                # Arrowhead
                if p_conn > 0.85:
                    dg.polygon([(W // 2 - 14, y_b - 18), (W // 2 + 14, y_b - 18), (W // 2, y_b)], fill=(*pal["accent"], 255))

        node = nodes[i]
        pn = ease_out_back(progress(t, 0.14 + i * 0.32, 0.36), 1.3)
        al = clamp01(progress(t, 0.12 + i * 0.32, 0.16))
        if al <= 0.01:
            continue
        is_danger = bool(node.get("danger", False))
        is_accent = bool(node.get("highlight", i == n - 1))
        border_c = pal["danger"] if is_danger else (pal["accent"] if is_accent else (130, 144, 142))

        bx0, by0 = (W - card_w) // 2, cy - card_h // 2 + int((1.0 - clamp01(pn)) * 36)
        bx1, by1 = bx0 + card_w, by0 + card_h
        is_light = _is_light_stage(scene, pal)
        card_fill = (*pal["bg_panel"], 244) if is_light else (*pal["bg_panel"], 236)
        draw_styled_panel(canvas, (bx0, by0, bx1, by1), pal, fill=card_fill, border=(*border_c, 245), border_w=4 if (is_accent or is_danger) else 2)
        if is_accent or is_danger:
            dg.rounded_rectangle((bx0, by0, bx1, by1), radius=int((pal.get("style") or {}).get("card_radius", 20)), outline=(*border_c, 210), width=4)

        # Step number badge + vector sprite
        sp = get_vector_sprite(str(node.get("icon") or "bank"), size=112, accent=pal["accent"], diecut=False)
        paste_centered(canvas, sp, bx0 + 96, (by0 + by1) // 2, scale=0.95)

        t_col = (*border_c, 255) if (is_accent or is_danger) else ((*pal["ink"], 255) if is_light else (246, 250, 248, 255))
        draw_shadow_text(canvas, (bx0 + 186, by0 + 54), str(node.get("title", "")).upper(), load_font("extrabold", 38), t_col, anchor="lm", shadow_alpha=0 if is_light else 160)
        if node.get("sub"):
            s_col = (*pal["muted"], 245) if is_light else (204, 212, 214, 240)
            draw_shadow_text(canvas, (bx0 + 186, by0 + 114), str(node["sub"]), load_font("medium", 29), s_col, anchor="lm", shadow_alpha=0 if is_light else 120)

    paste_glow(canvas, glow, radii=(5, 14))
    _draw_source_footer(canvas, scene.get("source"), pal)
    return canvas


# ---------------------------------------------------------------------------
# 11. STACK TOWER (Animated Cargo Crates / Cash / Bullion Columns — FDI VN Motif)
# ---------------------------------------------------------------------------
def _render_stack_tower(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    y_top = _draw_top_kicker_and_title(canvas, scene, t, pal, y_base=190)

    columns = scene.get("columns") or [
        {"label": "1962", "count": 2, "value": "55 TRIỆU $"},
        {"label": "1964", "count": 4, "value": "100 TRIỆU $"},
        {"label": "1970", "count": 7, "value": "835 TRIỆU $", "highlight": True},
    ]
    unit_icon = str(scene.get("icon") or "crate")
    sprite = get_vector_sprite(unit_icon, size=128, accent=pal["accent"], diecut=False)

    n = min(4, len(columns))
    base_y = 1495
    x_margin = 120
    step_x = (W - x_margin * 2) / max(1, n)

    d = ImageDraw.Draw(canvas, "RGBA")
    d.line([(72, base_y + 12), (W - 72, base_y + 12)], fill=(*pal["accent"], 190), width=5)

    for ci, col in enumerate(columns[:4]):
        cx = int(x_margin + step_x * (ci + 0.5))
        cnt = max(1, min(8, int(col.get("count", 3))))
        is_hi = bool(col.get("highlight", ci == n - 1))
        stack_dy = 96

        for bi in range(cnt):
            t0 = 0.16 + ci * 0.28 + bi * 0.09
            p = ease_out_back(progress(t, t0, 0.28), 1.15)
            if p <= 0.01:
                continue
            target_y = base_y - 48 - bi * stack_dy
            drop_y = target_y - (1.0 - clamp01(p)) * 220
            paste_centered(canvas, sprite, cx, drop_y, scale=0.98)

        # Top value callout pill above completed stack
        top_y = base_y - 54 - cnt * stack_dy - 26
        p_lbl = ease_out_back(progress(t, 0.24 + ci * 0.28 + cnt * 0.08, 0.30), 1.4)
        draw_tape_label(
            canvas,
            cx,
            max(y_top + 60, top_y),
            str(col.get("value", "")).upper(),
            bg=pal["accent"] if is_hi else (238, 240, 236),
            fg=pal["ink"],
            font_size=28 if is_hi else 24,
            angle=-1.5 if ci % 2 == 0 else 1.5,
            scale=p_lbl,
        )
        draw_shadow_text(canvas, (cx, base_y + 52), str(col.get("label", "")).upper(), load_font("extrabold", 36), (*pal["accent"], 255) if is_hi else (232, 238, 236, 240), anchor="mt")

    _draw_source_footer(canvas, scene.get("source"), pal)
    return canvas


# ---------------------------------------------------------------------------
# 12. SPLIT COMPARE (Torn-Paper Split or Left/Right Contrast + VS Badge)
# ---------------------------------------------------------------------------
def _render_split_compare(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = make_dark_grid_stage(pal, seed=seed)
    mid_y = H // 2
    d = ImageDraw.Draw(canvas, "RGBA")

    top_d = scene.get("left") or {"title": "TRƯỚC ĐÂY", "value": "CHẬM & CŨ", "tone": "muted"}
    bot_d = scene.get("right") or {"title": "HIỆN TẠI", "value": "BÙNG NỔ", "tone": "accent"}
    sid = scene.get("id", "s01")

    # Top half backdrop
    im_l = media.get_frame(scene_asset_rel(scene, "left_image", f"assets/media/{sid}_left.jpg"), t_sec=t)
    if im_l is not None:
        top_bg = ImageEnhance.Brightness(ImageEnhance.Color(fit_cover(im_l, W, mid_y)).enhance(0.25)).enhance(0.42)
        canvas.paste(top_bg, (0, 0))
    else:
        d.rectangle((0, 0, W, mid_y), fill=(26, 22, 24, 255))

    # Bottom half backdrop
    im_r = media.get_frame(scene_asset_rel(scene, "right_image", f"assets/media/{sid}_right.jpg"), t_sec=t)
    if im_r is not None:
        bot_bg = ImageEnhance.Brightness(fit_cover(im_r, W, H - mid_y)).enhance(0.50)
        canvas.paste(bot_bg, (0, mid_y))
    else:
        d.rectangle((0, mid_y, W, H), fill=(16, 26, 22, 255))

    # Jagged torn-paper divider right across middle
    p_div = ease_out_expo(progress(t, 0.08, 0.38))
    pts_top = []
    for x in range(0, W + 24, 24):
        dy = int(math.sin(x * 0.04 + seed) * 11 + math.cos(x * 0.11) * 5)
        pts_top.append((x, mid_y + dy))
    if p_div > 0.05:
        n_pts = max(2, int(len(pts_top) * p_div))
        d.line(pts_top[:n_pts], fill=(242, 238, 228, 255), width=14)
        d.line(pts_top[:n_pts], fill=(*pal["accent"], 255), width=4)

    # Top block content
    p1 = ease_out_back(progress(t, 0.16, 0.35), 1.3)
    c1 = pal["danger"] if top_d.get("tone") == "danger" else (218, 224, 226)
    if top_d.get("icon"):
        paste_centered(canvas, get_vector_sprite(str(top_d["icon"]), size=146, accent=pal["accent"]), W // 2, 265, scale=p1)
    draw_tape_label(canvas, W // 2, 410, str(top_d.get("title", "")).upper(), bg=(44, 46, 50), fg=(244, 246, 244), font_size=32, angle=-1.8, scale=p1)
    draw_shadow_text(canvas, (W // 2, 555), str(top_d.get("value", "")).upper(), load_font("extrabold", 92), (*c1, 255), anchor="mm", stroke_width=4)
    if top_d.get("sub"):
        draw_shadow_text(canvas, (W // 2, 665), str(top_d["sub"]), load_font("bold", 34), (206, 212, 216, 235), anchor="mm")

    # Bottom block content
    p2 = ease_out_back(progress(t, 0.52, 0.35), 1.4)
    c2 = pal["danger"] if bot_d.get("tone") == "danger" else pal["accent"]
    if bot_d.get("icon"):
        paste_centered(canvas, get_vector_sprite(str(bot_d["icon"]), size=154, accent=pal["accent"]), W // 2, mid_y + 185, scale=p2)
    draw_tape_label(canvas, W // 2, mid_y + 330, str(bot_d.get("title", "")).upper(), bg=c2, fg=(252, 252, 252) if c2 == pal["danger"] else pal["ink"], font_size=34, angle=1.6, scale=p2)
    draw_shadow_text(canvas, (W // 2, mid_y + 470), str(bot_d.get("value", "")).upper(), load_font("extrabold", 98), (*c2, 255), anchor="mm", stroke_width=5)
    if bot_d.get("sub"):
        draw_shadow_text(canvas, (W // 2, mid_y + 585), str(bot_d["sub"]), load_font("bold", 34), (234, 242, 236, 240), anchor="mm")

    # Center VS badge
    p_vs = ease_out_back(progress(t, 0.32, 0.32), 1.7)
    vs_badge = str(scene.get("divider_badge") or "VS").upper()
    draw_tape_label(canvas, W // 2, mid_y, vs_badge, bg=pal["accent_alt"], fg=pal["ink"], font_size=40, angle=-6.0, scale=p_vs, pad_x=28, pad_y=14)

    _draw_source_footer(canvas, scene.get("source"), pal)
    return canvas


# ---------------------------------------------------------------------------
# 13. STICKER COLLAGE (Kraft/Dark Torn Stage + Die-Cut Cutout + Orbiting Tape Tags)
# ---------------------------------------------------------------------------
def _render_sticker_collage(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    is_all_kraft = scene.get("stage") == "kraft"
    y_top = _draw_top_kicker_and_title(canvas, scene, t, pal, y_base=190, dark_text=is_all_kraft)

    # Central die-cut hero photo or editorial vector sticker
    sid = scene.get("id", "s01")
    cx, cy = W // 2, max(y_top + 380, 960)
    hero = media.get_frame(scene_asset_rel(scene, "hero_image", f"assets/media/{sid}_hero.png"), t_sec=t)
    p_hero = ease_out_back(progress(t, 0.14, 0.38), 1.45)
    bob = math.sin(t * 2.4) * 9.0
    if hero is not None:
        # Frame non-transparent photos cleanly as die-cut rounded editorial cutout
        if hero.mode != "RGBA" or hero.getextrema()[3][0] > 245:
            cropped = fit_cover(hero, 520, 520).convert("RGBA")
            mask = Image.new("L", (520, 520), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, 519, 519), radius=36, fill=255)
            cropped.putalpha(mask)
            st = make_diecut_sticker(cropped, stroke=10)
        else:
            tw = 520
            th = int(tw * hero.height / max(1, hero.width))
            st = make_diecut_sticker(hero.resize((tw, min(620, th)), Image.Resampling.LANCZOS), stroke=10)
    else:
        st = get_vector_sprite(str(scene.get("icon") or "gold_bar"), size=420, accent=pal["accent"], diecut=True)

    paste_centered(canvas, st, cx, cy + bob, scale=p_hero, angle=-2.5 + math.sin(t * 1.5) * 1.6)

    # Orbiting tilted tape labels around the hero sticker
    tags = scene.get("tags") or []
    tag_slots = [
        (250, cy - 260, -6.0),
        (830, cy - 220, 5.5),
        (240, cy + 275, 4.0),
        (820, cy + 295, -5.0),
    ]
    for i, tg in enumerate(tags[:4]):
        tx, ty, ang = tag_slots[i]
        pt = ease_out_back(progress(t, 0.35 + i * 0.22, 0.32), 1.6)
        is_lime = (i % 2 == 0)
        draw_tape_label(
            canvas,
            tx,
            ty,
            str(tg).upper(),
            bg=pal["accent"] if is_lime else (244, 242, 236),
            fg=pal["ink"],
            font_size=28,
            angle=ang,
            scale=pt,
        )

    # Bottom punchline stat or caption ribbon
    if scene.get("big_number"):
        txt = _format_animated_num(str(scene["big_number"]), progress(t, 0.45, 0.75))
        draw_tape_label(canvas, W // 2, H - 320, txt.upper(), bg=(18, 20, 22), fg=pal["accent"], font_size=54, angle=-1.2, scale=ease_out_back(progress(t, 0.40, 0.35)), pad_x=36, pad_y=16)
    elif scene.get("subtext"):
        draw_tape_label(canvas, W // 2, H - 310, str(scene["subtext"]).upper(), bg=(18, 20, 22), fg=(248, 250, 248), font_size=32, angle=-1.0, scale=ease_out_back(progress(t, 0.55, 0.35)))

    if scene.get("stamp"):
        draw_rubber_stamp(canvas, cx + 150, cy + 175, str(scene["stamp"]).upper(), t, float(scene.get("stamp_at", 1.25)), color=pal["danger"], font_size=56)

    _draw_source_footer(canvas, scene.get("source"), pal, dark_text=is_all_kraft)
    return canvas


# ---------------------------------------------------------------------------
# 14. KINETIC EQUATION & OUTRO CTA (A + B = C Formula or Brand Closing Card)
# ---------------------------------------------------------------------------
def _render_kinetic_equation(scene: dict[str, Any], t: float, dur: float, pal: dict[str, Any], media: MediaPool, seed: int) -> Image.Image:
    canvas = _build_stage(scene, t, pal, media, seed)
    y_top = _draw_top_kicker_and_title(canvas, scene, t, pal, y_base=210)

    items = scene.get("items") or []
    if items:
        # Stacked equation / punchy 2-3 card formula (e.g., [VỐN RẺ] + [ƯU ĐÃI THUẾ] = [SIÊU ĐẾ CHẾ])
        cy = max(y_top + 130, 660)
        d = ImageDraw.Draw(canvas, "RGBA")
        for i, it in enumerate(items[:3]):
            p = ease_out_back(progress(t, 0.18 + i * 0.38, 0.36), 1.35)
            al = clamp01(progress(t, 0.16 + i * 0.38, 0.16))
            if al <= 0.01:
                continue
            if i > 0:
                op = str(it.get("operator") or ("=" if i == len(items[:3]) - 1 else "+"))
                draw_shadow_text(canvas, (W // 2, cy - 144), op, load_font("extrabold", 54), (*pal["accent_alt"], 255), anchor="mm")
            is_res = bool(it.get("result", i == len(items[:3]) - 1))
            is_light = _is_light_stage(scene, pal)
            bg_c = pal["accent"] if is_res else pal["bg_panel"]
            fg_c = pal.get("accent_fg", pal["ink"]) if is_res else (pal["ink"] if is_light else (246, 248, 246))
            bw, bh = 860, 172
            bx0, by0 = (W - bw) // 2, cy - bh // 2 + int((1.0 - clamp01(p)) * 36)
            draw_styled_panel(canvas, (bx0, by0, bx0 + bw, by0 + bh), pal, fill=(*bg_c, 245), border=(*pal["accent"], 255) if is_res else ((*pal["ink"], 210) if is_light else (255, 255, 255, 55)), border_w=4 if is_res else 2)
            if it.get("icon"):
                paste_centered(canvas, get_vector_sprite(str(it["icon"]), size=104, accent=pal["accent"], diecut=False), bx0 + 88, by0 + bh // 2)
                tx = bx0 + 174
                anc = "lm"
            else:
                tx = W // 2
                anc = "mm"
            draw_shadow_text(canvas, (tx, by0 + 62), str(it.get("title", "")).upper(), load_font("extrabold", 42), (*fg_c, 255), anchor=anc, shadow_alpha=0 if (is_res or is_light) else 140)
            if it.get("sub"):
                sub_c = (*fg_c, 220) if is_res else ((*pal["muted"], 240) if is_light else (194, 202, 204, 235))
                draw_shadow_text(canvas, (tx, by0 + 118), str(it["sub"]), load_font("bold", 28), sub_c, anchor=anc, shadow_alpha=0)
            cy += 290
    else:
        # Hero counter / big punchline / CTA closing card
        big = str(scene.get("big_number") or scene.get("cta") or "FOLLOW NGAY")
        txt = _format_animated_num(big, progress(t, 0.25, 0.75))
        draw_shadow_text(canvas, (W // 2, 940), txt.upper(), load_font("extrabold", 104 if len(txt) <= 12 else 68), (*pal["accent"], 255), anchor="mm", stroke_width=5)
        if scene.get("subtext"):
            d = ImageDraw.Draw(canvas, "RGBA")
            f_s = load_font("bold", 38)
            for i, ln in enumerate(wrap_text(d, str(scene["subtext"]), f_s, W - 150, max_lines=3)):
                draw_shadow_text(canvas, (W // 2, 1090 + i * 54), ln, f_s, (236, 242, 240, 245), anchor="mt")

    if scene.get("cta_badge"):
        draw_tape_label(canvas, W // 2, H - 300, str(scene["cta_badge"]).upper(), bg=pal["accent"], fg=pal["ink"], font_size=34, angle=-1.2, scale=ease_out_back(progress(t, 0.70, 0.35), 1.5))

    _draw_source_footer(canvas, scene.get("source"), pal)
    return canvas


# ---------------------------------------------------------------------------
# Dispatch + Deterministic SFX & Impact Shake Map
# ---------------------------------------------------------------------------
RENDERERS = {
    "satellite_zoom_hook": _render_satellite_zoom_hook,
    "title_card_slam": _render_title_card_slam,
    "shutter_grid": _render_shutter_grid,
    "geo_route_map": _render_geo_route_map,
    "news_receipt": _render_news_receipt,
    "dossier_stamp": _render_dossier_stamp,
    "bar_chart": _render_bar_chart,
    "line_chart": _render_line_chart,
    "tier_table": _render_tier_table,
    "flow_network": _render_flow_network,
    "stack_tower": _render_stack_tower,
    "split_compare": _render_split_compare,
    "sticker_collage": _render_sticker_collage,
    "kinetic_equation": _render_kinetic_equation,
}


def get_scene_events(scene: dict[str, Any], dur: float) -> tuple[list[tuple[float, str, float]], list[tuple[float, float]]]:
    """Returns (sfx_events: [(t_local, kind, gain)], shake_events: [(t_local, amp)])."""
    stype = scene.get("type", "kinetic_equation")
    sfx: list[tuple[float, str, float]] = []
    shakes: list[tuple[float, float]] = []

    trans_in = scene.get("transition_in", "whip_up")
    if trans_in in ("whip_up", "whip_down", "whip_left", "zoom_blur"):
        sfx.append((0.0, "whip", 0.62))
    elif trans_in == "flash_hit":
        sfx.append((0.0, "boom", 0.72))
        shakes.append((0.0, 14.0))
    elif trans_in == "torn_wipe":
        sfx.append((0.0, "paper_slide", 0.68))

    if stype == "satellite_zoom_hook":
        sfx.extend([(0.20, "whoosh", 0.58), (0.35, "chime", 0.45)])
    elif stype == "title_card_slam":
        sfx.extend([(0.12, "boom", 0.74), (0.45, "pop", 0.46)])
        shakes.append((0.12, 13.0))
    elif stype == "shutter_grid":
        sfx.extend([(0.08, "tick", 0.48), (0.28, "tick", 0.44), (0.45, "chime", 0.52)])
    elif stype == "geo_route_map":
        sfx.extend([(0.25, "whoosh", 0.56), (0.58, "pop", 0.50)])
    elif stype == "news_receipt":
        sfx.extend([(0.08, "paper_slide", 0.62), (0.46, "marker", 0.66), (1.05, "marker", 0.55)])
    elif stype == "dossier_stamp":
        t_hit = float(scene.get("stamp_at", min(1.35, dur * 0.42)))
        sfx.extend([(0.08, "paper_slide", 0.58), (0.38, "marker", 0.55), (t_hit, "stamp_slam", 0.88)])
        shakes.append((t_hit, 18.0))
    elif stype in ("bar_chart", "line_chart"):
        sfx.extend([(0.22, "whoosh", 0.48), (0.85, "chime", 0.56)])
    elif stype == "tier_table":
        for i in range(min(4, len(scene.get("rows") or [1, 2, 3]))):
            sfx.append((0.18 + i * 0.22, "pop", 0.45))
    elif stype == "flow_network":
        for i in range(min(4, len(scene.get("nodes") or [1, 2, 3]))):
            sfx.append((0.14 + i * 0.32, "pop", 0.46))
    elif stype == "stack_tower":
        for i in range(min(4, len(scene.get("columns") or [1, 2, 3]))):
            sfx.append((0.18 + i * 0.28, "tick", 0.50))
    elif stype == "split_compare":
        sfx.extend([(0.10, "paper_slide", 0.55), (0.34, "boom", 0.66), (0.54, "pop", 0.48)])
        shakes.append((0.34, 12.0))
    elif stype == "sticker_collage":
        sfx.extend([(0.14, "pop", 0.58), (0.45, "pop", 0.44), (0.70, "chime", 0.46)])
    elif stype == "kinetic_equation":
        sfx.extend([(0.18, "pop", 0.48), (0.58, "pop", 0.48), (0.96, "boom", 0.68)])
        shakes.append((0.96, 11.0))

    if scene.get("stamp") and stype != "dossier_stamp":
        t_hit = float(scene.get("stamp_at", min(1.25, dur * 0.45)))
        sfx.append((t_hit, "stamp_slam", 0.82))
        shakes.append((t_hit, 16.0))

    return sfx, shakes


def render_scene_frame(
    scene: dict[str, Any],
    t: float,
    dur: float,
    pal: dict[str, Any],
    media: MediaPool,
    seed: int = 1,
    caption_mode: str = "off",
    brand_logo: Image.Image | None = None,
    brand_text: str | None = None,
    trans_out: str = "hard_cut",
) -> Image.Image:
    stype = scene.get("type", "kinetic_equation")
    fn = RENDERERS.get(stype, _render_kinetic_equation)
    frame = fn(scene, t, dur, pal, media, seed)

    # Persistent top TimelineRunner if enabled on this scene
    if scene.get("timeline"):
        draw_timeline_runner(frame, scene["timeline"], t, dur, pal)
    else:
        draw_style_chrome(frame, pal, scene)

    # Subtle brand watermark (top-right, tiny & classy — optional)
    if brand_logo is not None:
        lw = 110
        lh = int(lw * brand_logo.height / max(1, brand_logo.width))
        paste_centered(frame, brand_logo.resize((lw, lh), Image.Resampling.LANCZOS), W - 108, 92, alpha=0.88)
    elif brand_text:
        draw_shadow_text(frame, (W - 58, 92), str(brand_text), load_font("extrabold", 24), (242, 246, 244, 190), anchor="rm")

    # Optional bottom subtitles (`off` by default matching all 4 Finpath references)
    if caption_mode != "off":
        cap = str(scene.get("voice_text") or scene.get("caption") or "")
        draw_optional_captions(frame, cap, t, dur, caption_mode, pal)

    # Camera drift + impact shakes + crisp motion-blur edge transitions
    _, shakes = get_scene_events(scene, dur)
    frame = apply_camera_and_transitions(
        frame,
        t=t,
        dur=dur,
        camera=str(scene.get("camera") or "push_in"),
        trans_in=str(scene.get("transition_in") or "whip_up"),
        trans_out=trans_out,
        shake_events=shakes,
        seed=seed,
    )
    return frame
