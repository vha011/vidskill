#!/usr/bin/env python3
"""Finpath Editorial 9:16 — high-craft visual primitives:
  - Multi-pass Gaussian neon bloom layers
  - Die-cut white-outline sticker generator (for user PNGs & built-in vector sprites)
  - 18 built-in 2x supersampled editorial vector sprites (ship, plane, car, gold, vault, cash, etc.)
  - Glowing lime vector country coastlines (Vietnam + islands, Korea, Japan, USA, China, India)
  - Tilted adhesive tape labels, distressed crimson rubber stamps, hand-drawn ink ovals
  - Live neon-lime marker highlighter, Polaroid photo callouts with leader lines
  - Persistent top TimelineRunner bar & optional subtitle overlay
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from finpath_style import (
    H,
    W,
    clamp01,
    draw_shadow_text,
    ease_out_back,
    ease_out_cubic,
    fit_cover,
    load_font,
    stamp_slam_scale,
    text_size,
    wrap_text,
)


def paste_glow(canvas: Image.Image, glow_layer: Image.Image, radii: tuple[int, ...] = (6, 16)) -> None:
    """Fast 1/4-res multi-radius Gaussian outer bloom (visually identical, ~12x faster)."""
    w, h = glow_layer.size
    small = glow_layer.resize((max(1, w // 4), max(1, h // 4)), Image.Resampling.BILINEAR)
    for r in radii:
        sr = max(1.0, r / 4.0)
        blurred = small.filter(ImageFilter.GaussianBlur(radius=sr))
        up = blurred.resize((w, h), Image.Resampling.BILINEAR)
        canvas.paste(up, (0, 0), up)
    canvas.paste(glow_layer, (0, 0), glow_layer)


def make_diecut_sticker(src: Image.Image, stroke: int = 8, shadow: bool = True) -> Image.Image:
    """Adds a crisp white die-cut outline and soft drop shadow around any RGBA cutout or photo."""
    rgba = src.convert("RGBA")
    pad = stroke + 24
    w, h = rgba.size
    padded = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    padded.paste(rgba, (pad, pad), rgba)

    alpha = padded.split()[3]
    k = max(3, stroke * 2 + 1)
    if k % 2 == 0:
        k += 1
    dilated = alpha.filter(ImageFilter.MaxFilter(size=k))
    white_outline = Image.new("RGBA", padded.size, (246, 248, 244, 255))
    white_outline.putalpha(dilated)

    out = Image.new("RGBA", padded.size, (0, 0, 0, 0))
    if shadow:
        sh_alpha = dilated.filter(ImageFilter.GaussianBlur(radius=10))
        sh = Image.new("RGBA", padded.size, (0, 0, 0, 155))
        sh.putalpha(sh_alpha.point(lambda p: int(p * 0.62)))
        out.paste(sh, (0, 10), sh)

    out.paste(white_outline, (0, 0), white_outline)
    out.paste(padded, (0, 0), padded)
    return out


def paste_centered(
    canvas: Image.Image,
    sprite: Image.Image,
    cx: float,
    cy: float,
    scale: float = 1.0,
    angle: float = 0.0,
    alpha: float = 1.0,
) -> None:
    if alpha <= 0.01 or scale <= 0.01:
        return
    im = sprite.convert("RGBA")
    if abs(scale - 1.0) > 0.01:
        nw = max(2, int(round(im.width * scale)))
        nh = max(2, int(round(im.height * scale)))
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    if abs(angle) > 0.2:
        im = im.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    if alpha < 0.99:
        a = im.split()[3].point(lambda p: int(p * clamp01(alpha)))
        im.putalpha(a)
    x = int(round(cx - im.width / 2))
    y = int(round(cy - im.height / 2))
    canvas.paste(im, (x, y), im)


def draw_tape_label(
    canvas: Image.Image,
    cx: float,
    cy: float,
    text: str,
    bg: tuple[int, int, int] = (203, 247, 62),
    fg: tuple[int, int, int] = (14, 16, 14),
    font_size: int = 34,
    angle: float = -2.0,
    scale: float = 1.0,
    alpha: float = 1.0,
    pad_x: int = 22,
    pad_y: int = 12,
    pal: dict[str, Any] | None = None,
) -> None:
    if alpha <= 0.01 or scale <= 0.01 or not text:
        return
    st = (pal or {}).get("style") or {}
    shape = st.get("badge_shape", "tape")
    eff_angle = angle * float(st.get("tape_angle_mult", 1.0))
    font_key = "mono" if shape == "bracket" else ("condensed" if shape in ("brutal", "rule") else "extrabold")
    font = load_font(font_key, font_size)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw, th = text_size(tmp, text, font)
    bw, bh = tw + pad_x * 2, th + pad_y * 2 + 6
    badge = Image.new("RGBA", (bw + 28, bh + 28), (0, 0, 0, 0))
    d = ImageDraw.Draw(badge, "RGBA")
    if shape == "pill":
        r = bh // 2
        d.rounded_rectangle((14, 18, bw + 14, bh + 18), radius=r, fill=(0, 0, 0, 95))
        d.rounded_rectangle((12, 12, bw + 12, bh + 12), radius=r, fill=(*bg, 255))
    elif shape == "bracket":
        d.rectangle((12, 12, bw + 12, bh + 12), fill=(12, 18, 28, 235), outline=(*bg, 255), width=3)
        d.rectangle((12, 12, 22, bh + 12), fill=(*bg, 255))
        fg = bg
    elif shape == "brutal":
        d.rectangle((20, 20, bw + 20, bh + 20), fill=(8, 10, 12, 255))
        d.rectangle((12, 12, bw + 12, bh + 12), fill=(*bg, 255), outline=(10, 12, 14, 255), width=4)
    elif shape == "rule":
        d.rectangle((17, 17, bw + 17, bh + 17), fill=(18, 20, 22, 210))
        d.rectangle((12, 12, bw + 12, bh + 12), fill=(*bg, 255), outline=(18, 20, 22, 255), width=3)
    else:
        d.rectangle((14, 18, bw + 14, bh + 18), fill=(0, 0, 0, 115))
        d.rectangle((12, 12, bw + 12, bh + 12), fill=(*bg, 255))
    d.text((12 + bw // 2, 12 + bh // 2 - 2), text, font=font, fill=(*fg, 255), anchor="mm")
    paste_centered(canvas, badge, cx, cy, scale=scale, angle=eff_angle, alpha=alpha)


def draw_styled_panel(
    canvas: Image.Image,
    box: tuple[int, int, int, int],
    pal: dict[str, Any],
    fill: tuple[int, int, int, int] | None = None,
    border: tuple[int, int, int, int] | None = None,
    border_w: int = 2,
) -> None:
    """Draws a style-aware editorial card/panel (classic, HUD L-brackets, brutalist hard shadow, paper print)."""
    st = pal.get("style") or {}
    is_light = bool(pal.get("light", False))
    x0, y0, x1, y1 = box
    rad = int(st.get("card_radius", 20))
    shadow_mode = st.get("card_shadow", "soft")
    if fill is None:
        fill = (*pal["bg_panel"], 242 if is_light else 222)
    if border is None:
        border = (*pal["ink"], 220) if is_light else (255, 255, 255, 42)
    bw = max(border_w, 3) if (shadow_mode == "hard" or is_light) else border_w

    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    if shadow_mode == "hard":
        off = 10 if rad == 0 else 7
        sh_col = (*pal["ink"], 225) if is_light else (0, 0, 0, 220)
        d.rounded_rectangle((x0 + off, y0 + off, x1 + off, y1 + off), radius=rad, fill=sh_col)
    elif shadow_mode == "soft" and not is_light:
        d.rounded_rectangle((x0 + 4, y0 + 8, x1 + 4, y1 + 8), radius=rad, fill=(0, 0, 0, 110))

    d.rounded_rectangle((x0, y0, x1, y1), radius=rad, fill=fill, outline=border, width=bw)

    if st.get("corner_brackets"):
        ac = (*pal["accent"], 255)
        bl = 28
        for cx, cy, sx, sy in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
            d.line([(cx, cy), (cx + sx * bl, cy)], fill=ac, width=4)
            d.line([(cx, cy), (cx, cy + sy * bl)], fill=ac, width=4)
    canvas.paste(layer, (0, 0), layer)


def draw_style_chrome(canvas: Image.Image, pal: dict[str, Any], scene: dict[str, Any]) -> None:
    """Subtle top/bottom editorial frame chrome matching the selected style preset."""
    st = pal.get("style") or {}
    chrome = st.get("header_chrome", "none")
    if chrome == "none":
        return
    is_light = bool(pal.get("light", False))
    d = ImageDraw.Draw(canvas, "RGBA")
    if chrome == "ticker":
        d.rectangle((54, 112, W - 54, 146), fill=(10, 16, 26, 215), outline=(*pal["accent"], 190), width=2)
        d.ellipse((68, 122, 82, 136), fill=(*pal["accent"], 255))
        sid = str(scene.get("id", "S01")).upper()
        d.text((94, 129), f"TERMINAL // {sid} · LIVE FEED", font=load_font("mono", 18), fill=(*pal["accent"], 245), anchor="lm")
        d.text((W - 68, 129), str(pal.get("palette_name", "")).upper(), font=load_font("mono_reg", 17), fill=(170, 195, 220, 220), anchor="rm")
    elif chrome == "masthead":
        ink = (*pal["ink"], 220) if is_light else (238, 240, 236, 180)
        d.line([(54, 116), (W - 54, 116)], fill=ink, width=4)
        d.line([(54, 124), (W - 54, 124)], fill=ink, width=1)
        d.line([(54, H - 122), (W - 54, H - 122)], fill=ink, width=2)
    elif chrome == "hazard":
        ac = (*pal["accent"], 235)
        d.rectangle((54, 116, 260, 128), fill=ac)
        d.rectangle((W - 260, H - 128, W - 54, H - 116), fill=ac)


_STAMP_CACHE: dict[tuple[Any, ...], Image.Image] = {}


def build_rubber_stamp(text: str, color: tuple[int, int, int] = (227, 30, 46), font_size: int = 58) -> Image.Image:
    key = (text, color, font_size)
    if key in _STAMP_CACHE:
        return _STAMP_CACHE[key]
    font = load_font("condensed", font_size)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw, th = text_size(tmp, text, font)
    bw, bh = tw + 56, th + 36
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    c = (*color, 242)
    d.rounded_rectangle((4, 4, bw - 5, bh - 5), radius=10, outline=c, width=6)
    d.rounded_rectangle((13, 13, bw - 14, bh - 14), radius=6, outline=c, width=2)
    d.text((bw // 2, bh // 2), text, font=font, fill=c, anchor="mm")

    arr = np.asarray(im).copy()
    rng = np.random.default_rng(abs(hash(text)) % 99991)
    mask = rng.random((bh, bw)) < 0.14
    arr[mask, 3] = (arr[mask, 3] * 0.35).astype(np.uint8)
    out = Image.fromarray(arr, mode="RGBA")
    _STAMP_CACHE[key] = out
    return out


def draw_rubber_stamp(
    canvas: Image.Image,
    cx: float,
    cy: float,
    text: str,
    t: float,
    t_hit: float,
    color: tuple[int, int, int] = (227, 30, 46),
    font_size: int = 62,
    angle: float = -10.5,
) -> None:
    sc, al = stamp_slam_scale(t, t_hit)
    if al <= 0.01:
        return
    st = build_rubber_stamp(text, color=color, font_size=font_size)
    paste_centered(canvas, st, cx, cy, scale=sc, angle=angle, alpha=al)


def draw_neon_highlighter(
    canvas: Image.Image,
    bbox: tuple[int, int, int, int],
    p: float,
    color: tuple[int, int, int] = (203, 247, 62),
    alpha: int = 195,
) -> None:
    """Draws an authentic left-to-right marker highlight stroke behind text."""
    p = ease_out_cubic(p)
    if p <= 0.01:
        return
    x0, y0, x1, y1 = bbox
    cur_x1 = int(round(x0 + (x1 - x0) * p))
    if cur_x1 <= x0 + 2:
        return
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")
    poly = [(x0 + 3, y0), (cur_x1, y0 - 1), (cur_x1 - 5, y1 + 1), (x0, y1)]
    d.polygon(poly, fill=(*color, alpha))
    canvas.paste(overlay, (0, 0), overlay)


def draw_hand_oval(
    canvas: Image.Image,
    bbox: tuple[float, float, float, float],
    p: float,
    color: tuple[int, int, int] = (227, 30, 46),
    width: int = 7,
    seed: int = 5,
) -> None:
    """Progressively draws an organic hand-sketched crimson ink oval loop."""
    p = ease_out_cubic(p)
    if p <= 0.02:
        return
    x0, y0, x1, y1 = bbox
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    rx, ry = (x1 - x0) * 0.52, (y1 - y0) * 0.56
    steps = max(8, int(round(68 * p)))
    pts: list[tuple[float, float]] = []
    for i in range(steps + 1):
        u = (i / 68.0) * (math.pi * 2.18) - 0.35
        wobble_x = math.sin(u * 3.0 + seed) * (rx * 0.035)
        wobble_y = math.cos(u * 2.0 - seed) * (ry * 0.065)
        pts.append((cx + math.cos(u) * rx + wobble_x, cy + math.sin(u) * ry + wobble_y))
    if len(pts) >= 2:
        overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay, "RGBA")
        d.line(pts, fill=(*color, 235), width=width, joint="curve")
        canvas.paste(overlay, (0, 0), overlay)


_SPRITE_CACHE: dict[tuple[str, int, tuple[int, int, int]], Image.Image] = {}


def get_vector_sprite(
    kind: str,
    size: int = 180,
    accent: tuple[int, int, int] = (203, 247, 62),
    diecut: bool = True,
) -> Image.Image:
    """Generates crisp 2x supersampled editorial stickers matching the 4 reference videos."""
    k = (kind.lower().strip(), int(size), accent if diecut else (0, 0, 0))
    if k in _SPRITE_CACHE:
        return _SPRITE_CACHE[k]

    S = int(size * 2)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    kind_l = kind.lower().strip()
    cx, cy = S // 2, S // 2

    if kind_l == "cargo_ship":
        d.polygon([(S*0.10, S*0.58), (S*0.90, S*0.58), (S*0.80, S*0.78), (S*0.18, S*0.78)], fill=(44, 52, 60, 255), outline=(22, 26, 30, 255), width=6)
        d.rectangle((S*0.16, S*0.64, S*0.82, S*0.70), fill=(210, 52, 56, 255))
        d.rectangle((S*0.18, S*0.36, S*0.34, S*0.58), fill=(232, 236, 240, 255), outline=(30, 34, 38, 255), width=4)
        d.rectangle((S*0.21, S*0.42, S*0.31, S*0.48), fill=(52, 120, 165, 255))
        cols = [accent, (235, 240, 236), accent, (190, 200, 196), accent]
        for r in range(2):
            for c in range(4):
                x0 = S * (0.37 + c * 0.115)
                y0 = S * (0.48 - r * 0.10)
                col = cols[(r * 3 + c) % len(cols)]
                d.rectangle((x0, y0, x0 + S*0.10, y0 + S*0.09), fill=(*col, 255), outline=(25, 28, 30, 255), width=3)
        d.arc((S*0.14, S*0.76, S*0.42, S*0.86), 0, 180, fill=(210, 230, 240, 210), width=5)
        d.arc((S*0.42, S*0.76, S*0.72, S*0.86), 0, 180, fill=(210, 230, 240, 210), width=5)

    elif kind_l == "airplane":
        d.polygon([(S*0.10, S*0.52), (S*0.22, S*0.24), (S*0.31, S*0.24), (S*0.24, S*0.50)], fill=(227, 30, 46, 255), outline=(25, 25, 25, 255), width=4)
        d.rounded_rectangle((S*0.14, S*0.46, S*0.88, S*0.62), radius=int(S*0.08), fill=(232, 42, 52, 255), outline=(25, 25, 25, 255), width=5)
        d.rectangle((S*0.20, S*0.56, S*0.84, S*0.61), fill=(248, 202, 34, 255))
        d.polygon([(S*0.76, S*0.48), (S*0.86, S*0.52), (S*0.76, S*0.53)], fill=(36, 48, 62, 255))
        for wx in range(6):
            x0 = S * (0.34 + wx * 0.065)
            d.ellipse((x0, S*0.50, x0 + S*0.03, S*0.53), fill=(242, 248, 255, 255))
        d.polygon([(S*0.44, S*0.58), (S*0.64, S*0.58), (S*0.46, S*0.74), (S*0.38, S*0.74)], fill=(245, 200, 38, 255), outline=(25, 25, 25, 255), width=4)

    elif kind_l == "car":
        d.polygon([(S*0.12, S*0.52), (S*0.28, S*0.34), (S*0.66, S*0.34), (S*0.82, S*0.50), (S*0.90, S*0.54), (S*0.90, S*0.68), (S*0.10, S*0.68)], fill=(212, 36, 44, 255), outline=(24, 24, 26, 255), width=6)
        d.polygon([(S*0.30, S*0.38), (S*0.48, S*0.38), (S*0.48, S*0.50), (S*0.22, S*0.50)], fill=(195, 218, 232, 255), outline=(24, 24, 26, 255), width=4)
        d.polygon([(S*0.52, S*0.38), (S*0.64, S*0.38), (S*0.76, S*0.50), (S*0.52, S*0.50)], fill=(195, 218, 232, 255), outline=(24, 24, 26, 255), width=4)
        for wx in (S*0.26, S*0.72):
            d.ellipse((wx - S*0.10, S*0.58, wx + S*0.10, S*0.78), fill=(30, 32, 36, 255), outline=(220, 224, 226, 255), width=5)
            d.ellipse((wx - S*0.045, S*0.635, wx + S*0.045, S*0.725), fill=(215, 220, 224, 255))

    elif kind_l == "gold_bar":
        d.polygon([(S*0.24, S*0.20), (S*0.76, S*0.20), (S*0.86, S*0.80), (S*0.14, S*0.80)], fill=(214, 158, 24, 255), outline=(72, 48, 8, 255), width=6)
        d.polygon([(S*0.30, S*0.28), (S*0.70, S*0.28), (S*0.76, S*0.72), (S*0.24, S*0.72)], fill=(252, 214, 68, 255), outline=(176, 126, 18, 255), width=4)
        d.line([(S*0.34, S*0.34), (S*0.44, S*0.66)], fill=(255, 246, 190, 210), width=10)

    elif kind_l == "diamond":
        d.polygon([(S*0.24, S*0.24), (S*0.76, S*0.24), (S*0.90, S*0.44), (S*0.50, S*0.86), (S*0.10, S*0.44)], fill=(182, 228, 250, 255), outline=(36, 62, 84, 255), width=6)
        d.polygon([(S*0.24, S*0.24), (S*0.76, S*0.24), (S*0.66, S*0.44), (S*0.34, S*0.44)], fill=(235, 248, 255, 255))
        d.polygon([(S*0.34, S*0.44), (S*0.66, S*0.44), (S*0.50, S*0.86)], fill=(124, 192, 232, 255), outline=(240, 250, 255, 210), width=4)
        d.line([(S*0.10, S*0.44), (S*0.90, S*0.44)], fill=(245, 252, 255, 230), width=4)

    elif kind_l == "cash_stack":
        for i in range(4):
            dy = -i * int(S * 0.08)
            d.rounded_rectangle((S*0.14, S*0.52 + dy, S*0.86, S*0.78 + dy), radius=10, fill=(108, 162, 98, 255), outline=(34, 58, 34, 255), width=5)
            d.rectangle((S*0.20, S*0.56 + dy, S*0.80, S*0.74 + dy), outline=(176, 214, 164, 220), width=3)
            d.rectangle((S*0.43, S*0.52 + dy, S*0.57, S*0.78 + dy), fill=(236, 220, 160, 255), outline=(92, 74, 34, 255), width=3)
        f = load_font("extrabold", int(S * 0.14))
        d.text((cx, S*0.41), "$", font=f, fill=(32, 64, 30, 255), anchor="mm")

    elif kind_l == "crate":
        d.rounded_rectangle((S*0.12, S*0.24, S*0.88, S*0.76), radius=10, fill=(192, 146, 94, 255), outline=(66, 44, 22, 255), width=6)
        d.rectangle((S*0.20, S*0.32, S*0.80, S*0.68), fill=(170, 124, 76, 255), outline=(88, 58, 30, 255), width=4)
        for ry in (S*0.44, S*0.56):
            d.line([(S*0.20, ry), (S*0.80, ry)], fill=(92, 62, 32, 220), width=4)
        for rx, ry in [(S*0.16, S*0.28), (S*0.84, S*0.28), (S*0.16, S*0.72), (S*0.84, S*0.72)]:
            d.ellipse((rx - 6, ry - 6, rx + 6, ry + 6), fill=(72, 76, 80, 255))

    elif kind_l == "vault":
        d.ellipse((S*0.14, S*0.14, S*0.86, S*0.86), fill=(116, 124, 130, 255), outline=(42, 46, 50, 255), width=8)
        d.ellipse((S*0.24, S*0.24, S*0.76, S*0.76), fill=(68, 74, 80, 255), outline=(168, 176, 182, 255), width=6)
        d.ellipse((S*0.40, S*0.40, S*0.60, S*0.60), fill=(184, 192, 198, 255), outline=(36, 40, 44, 255), width=5)
        for ang in range(0, 360, 45):
            rad = math.radians(ang)
            d.line([(cx, cy), (cx + math.cos(rad)*S*0.22, cy + math.sin(rad)*S*0.22)], fill=(214, 220, 224, 255), width=8)

    elif kind_l == "bank":
        d.polygon([(S*0.12, S*0.36), (S*0.50, S*0.14), (S*0.88, S*0.36)], fill=(224, 228, 232, 255), outline=(34, 38, 42, 255), width=6)
        d.rectangle((S*0.16, S*0.36, S*0.84, S*0.44), fill=(196, 202, 208, 255), outline=(34, 38, 42, 255), width=4)
        for col_x in (S*0.22, S*0.39, S*0.56, S*0.73):
            d.rectangle((col_x, S*0.44, col_x + S*0.07, S*0.76), fill=(232, 236, 240, 255), outline=(34, 38, 42, 255), width=4)
        d.rectangle((S*0.12, S*0.76, S*0.88, S*0.86), fill=(188, 194, 200, 255), outline=(34, 38, 42, 255), width=5)

    elif kind_l == "padlock":
        d.arc((S*0.30, S*0.12, S*0.70, S*0.56), 180, 0, fill=(216, 220, 226, 255), width=16)
        d.rounded_rectangle((S*0.20, S*0.42, S*0.80, S*0.86), radius=16, fill=(227, 30, 46, 255), outline=(44, 14, 18, 255), width=6)
        d.ellipse((S*0.44, S*0.54, S*0.56, S*0.66), fill=(24, 24, 26, 255))
        d.rectangle((S*0.47, S*0.62, S*0.53, S*0.76), fill=(24, 24, 26, 255))

    elif kind_l == "gavel":
        d.line([(S*0.24, S*0.76), (S*0.62, S*0.38)], fill=(142, 88, 46, 255), width=18)
        d.rounded_rectangle((S*0.44, S*0.16, S*0.84, S*0.46), radius=12, fill=(168, 102, 52, 255), outline=(54, 30, 14, 255), width=6)
        d.rectangle((S*0.18, S*0.78, S*0.68, S*0.88), fill=(116, 68, 34, 255), outline=(44, 24, 12, 255), width=5)

    elif kind_l == "calendar":
        d.rounded_rectangle((S*0.16, S*0.20, S*0.84, S*0.84), radius=14, fill=(242, 244, 242, 255), outline=(36, 40, 44, 255), width=6)
        d.rounded_rectangle((S*0.16, S*0.20, S*0.84, S*0.38), radius=14, fill=(227, 30, 46, 255), outline=(36, 40, 44, 255), width=5)
        for gx in range(3):
            for gy in range(2):
                x0 = S * (0.26 + gx * 0.19)
                y0 = S * (0.48 + gy * 0.16)
                d.rectangle((x0, y0, x0 + S*0.11, y0 + S*0.10), fill=(182, 188, 194, 255))

    elif kind_l == "document":
        d.rounded_rectangle((S*0.20, S*0.12, S*0.80, S*0.88), radius=10, fill=(246, 246, 242, 255), outline=(38, 42, 46, 255), width=6)
        d.rectangle((S*0.28, S*0.22, S*0.54, S*0.30), fill=(227, 30, 46, 255))
        for ry in range(5):
            y0 = S * (0.38 + ry * 0.085)
            d.line([(S*0.28, y0), (S*0.72 if ry != 4 else S*0.56, y0)], fill=(120, 126, 132, 255), width=6)

    elif kind_l == "folder":
        d.polygon([(S*0.12, S*0.26), (S*0.42, S*0.26), (S*0.50, S*0.36), (S*0.88, S*0.36), (S*0.88, S*0.80), (S*0.12, S*0.80)], fill=(222, 198, 148, 255), outline=(88, 68, 36, 255), width=6)
        d.rectangle((S*0.16, S*0.42, S*0.84, S*0.76), fill=(234, 212, 166, 255))

    elif kind_l == "factory":
        d.rectangle((S*0.16, S*0.46, S*0.84, S*0.82), fill=(68, 76, 84, 255), outline=(22, 26, 30, 255), width=6)
        d.polygon([(S*0.16, S*0.46), (S*0.38, S*0.30), (S*0.38, S*0.46), (S*0.60, S*0.30), (S*0.60, S*0.46)], fill=(90, 98, 108, 255), outline=(22, 26, 30, 255), width=5)
        d.rectangle((S*0.68, S*0.16, S*0.80, S*0.46), fill=(112, 120, 128, 255), outline=(22, 26, 30, 255), width=5)
        for wx in (S*0.24, S*0.42, S*0.60):
            d.rectangle((wx, S*0.56, wx + S*0.10, S*0.68), fill=(*accent, 255))

    elif kind_l == "gym_card":
        d.rounded_rectangle((S*0.10, S*0.24, S*0.90, S*0.76), radius=18, fill=(28, 30, 34, 255), outline=(235, 196, 72, 255), width=7)
        d.rounded_rectangle((S*0.20, S*0.42, S*0.36, S*0.56), radius=6, fill=(235, 196, 72, 255))
        d.line([(S*0.20, S*0.66), (S*0.76, S*0.66)], fill=(235, 196, 72, 180), width=6)

    elif kind_l == "dollar_coin":
        d.ellipse((S*0.14, S*0.14, S*0.86, S*0.86), fill=(*accent, 255), outline=(22, 28, 18, 255), width=7)
        d.ellipse((S*0.23, S*0.23, S*0.77, S*0.77), outline=(22, 28, 18, 190), width=4)
        f = load_font("extrabold", int(S * 0.36))
        d.text((cx, cy), "$", font=f, fill=(18, 24, 16, 255), anchor="mm")

    elif kind_l == "truck":
        d.rounded_rectangle((S*0.10, S*0.34, S*0.64, S*0.66), radius=10, fill=(198, 152, 102, 255), outline=(44, 30, 18, 255), width=6)
        d.polygon([(S*0.64, S*0.40), (S*0.82, S*0.40), (S*0.90, S*0.52), (S*0.90, S*0.66), (S*0.64, S*0.66)], fill=(224, 38, 46, 255), outline=(30, 20, 20, 255), width=6)
        for wx in (S*0.26, S*0.76):
            d.ellipse((wx - S*0.09, S*0.58, wx + S*0.09, S*0.76), fill=(28, 30, 34, 255), outline=(230, 234, 236, 255), width=5)

    else:
        d.rounded_rectangle((S*0.16, S*0.16, S*0.84, S*0.84), radius=24, fill=(*accent, 255), outline=(22, 26, 24, 255), width=7)
        f = load_font("extrabold", int(S * 0.34))
        d.text((cx, cy), "⚡", font=f, fill=(16, 20, 16, 255), anchor="mm")

    down = im.resize((size, size), Image.Resampling.LANCZOS)
    out = make_diecut_sticker(down, stroke=max(4, size // 28), shadow=True) if diecut else down
    _SPRITE_CACHE[k] = out
    return out


COUNTRY_POLYGONS: dict[str, list[list[tuple[float, float]]]] = {
    "vietnam": [
        [
            (0.42, 0.25), (0.49, 0.23), (0.55, 0.26), (0.58, 0.30), (0.53, 0.34),
            (0.51, 0.39), (0.56, 0.46), (0.61, 0.53), (0.63, 0.61), (0.60, 0.67),
            (0.55, 0.72), (0.48, 0.76), (0.44, 0.73), (0.46, 0.68), (0.53, 0.63),
            (0.55, 0.56), (0.51, 0.48), (0.45, 0.41), (0.42, 0.35), (0.39, 0.30),
        ],
        [(0.72, 0.47), (0.76, 0.46), (0.78, 0.49), (0.74, 0.51)],
        [(0.73, 0.65), (0.79, 0.64), (0.81, 0.69), (0.75, 0.71)],
    ],
    "korea": [
        [
            (0.45, 0.28), (0.53, 0.27), (0.58, 0.34), (0.62, 0.45), (0.60, 0.56),
            (0.54, 0.64), (0.46, 0.66), (0.41, 0.60), (0.39, 0.49), (0.41, 0.38),
        ],
        [(0.43, 0.71), (0.48, 0.71), (0.47, 0.74), (0.42, 0.74)],
    ],
    "usa": [
        [
            (0.14, 0.36), (0.34, 0.35), (0.58, 0.36), (0.82, 0.34), (0.88, 0.41),
            (0.84, 0.50), (0.76, 0.58), (0.73, 0.65), (0.66, 0.60), (0.54, 0.61),
            (0.46, 0.66), (0.36, 0.58), (0.20, 0.55), (0.13, 0.46),
        ],
    ],
    "east_asia": [
        [(0.32, 0.58), (0.36, 0.57), (0.38, 0.64), (0.40, 0.71), (0.35, 0.75), (0.32, 0.69), (0.33, 0.63)],
        [(0.66, 0.34), (0.71, 0.34), (0.72, 0.43), (0.67, 0.44)],
    ],
    "china": [
        [
            (0.16, 0.38), (0.32, 0.30), (0.54, 0.32), (0.74, 0.26), (0.86, 0.34),
            (0.82, 0.48), (0.84, 0.58), (0.72, 0.66), (0.56, 0.68), (0.40, 0.62),
            (0.24, 0.58), (0.14, 0.48),
        ],
    ],
    "india_asia": [
        [(0.20, 0.35), (0.32, 0.33), (0.38, 0.43), (0.30, 0.60), (0.22, 0.50)],
        [(0.64, 0.44), (0.69, 0.45), (0.71, 0.55), (0.66, 0.61), (0.64, 0.52)],
    ],
}


def draw_glowing_region_outline(
    canvas: Image.Image,
    region: str,
    color: tuple[int, int, int],
    alpha_fill: int = 34,
    p: float = 1.0,
) -> None:
    polys = COUNTRY_POLYGONS.get(str(region or "").lower().strip())
    if not polys or p <= 0.01:
        return
    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(glow, "RGBA")
    for poly in polys:
        pts = [(x * W, y * H) for x, y in poly]
        if alpha_fill > 0:
            d.polygon(pts, fill=(*color, int(alpha_fill * clamp01(p))))
        closed = pts + [pts[0]]
        n_seg = max(2, int(round((len(closed) - 1) * clamp01(p))))
        d.line(closed[: n_seg + 1], fill=(*color, 235), width=5, joint="curve")
    paste_glow(canvas, glow, radii=(5, 14))


def draw_drifting_clouds(canvas: Image.Image, t: float, seed: int = 1) -> None:
    """Fast 1/4-res soft semi-transparent aerial clouds drifting across satellite maps."""
    sw, sh = W // 4, H // 4
    layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    clouds = [
        ((0.18 + t * 0.012) % 1.3 - 0.15, 0.24, 54, 22),
        ((0.76 - t * 0.009) % 1.3 - 0.15, 0.58, 62, 26),
        ((0.42 + t * 0.007) % 1.3 - 0.15, 0.78, 48, 20),
    ]
    for cx_n, cy_n, rx, ry in clouds:
        cx, cy = int(cx_n * sw), int(cy_n * sh)
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(235, 242, 246, 36))
        d.ellipse((cx - rx * 0.55, cy - ry * 1.2, cx + rx * 0.7, cy + ry * 0.6), fill=(242, 246, 250, 28))
    layer = layer.filter(ImageFilter.GaussianBlur(radius=9)).resize((W, H), Image.Resampling.BILINEAR)
    canvas.paste(layer, (0, 0), layer)


def draw_polaroid_callout(
    canvas: Image.Image,
    cx: float,
    cy: float,
    photo: Image.Image | None,
    caption: str,
    anchor_pt: tuple[float, float] | None,
    pal: dict[str, Any],
    p: float = 1.0,
    angle: float = -3.0,
    card_w: int = 290,
) -> None:
    """Crisp white-bordered Polaroid photo card anchored by a glowing lime leader line."""
    if p <= 0.02:
        return
    sc = ease_out_back(p, 1.4)
    if anchor_pt is not None:
        d = ImageDraw.Draw(canvas, "RGBA")
        ax, ay = int(anchor_pt[0]), int(anchor_pt[1])
        lp = ease_out_cubic(p)
        ex = ax + (cx - ax) * lp
        ey = ay + (cy - ay) * lp
        d.line([(ax, ay), (ex, ey)], fill=(*pal["accent"], 220), width=4)
        d.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), fill=(*pal["accent"], 255), outline=(14, 18, 16, 255), width=3)

    card_h = int(card_w * 0.86)
    pad = 12
    bot_bar = 46
    card = Image.new("RGBA", (card_w + 24, card_h + bot_bar + 24), (0, 0, 0, 0))
    dc = ImageDraw.Draw(card, "RGBA")
    dc.rectangle((14, 18, card_w + 14, card_h + bot_bar + 18), fill=(0, 0, 0, 145))
    dc.rectangle((10, 10, card_w + 10, card_h + bot_bar + 10), fill=(246, 246, 242, 255))
    pw, ph = card_w - pad * 2, card_h - pad
    if photo is not None:
        ph_im = fit_cover(photo, pw, ph)
        card.paste(ph_im, (10 + pad, 10 + pad))
    else:
        dc.rectangle((10 + pad, 10 + pad, 10 + pad + pw, 10 + pad + ph), fill=(36, 44, 48, 255))
        dc.line([(10 + pad, 10 + pad + ph), (10 + pad + pw * 0.4, 10 + pad + ph * 0.45), (10 + pad + pw, 10 + pad + ph)], fill=(*pal["accent"], 160), width=4)
    if caption:
        fc = load_font("bold", 22)
        dc.text((10 + card_w // 2, 10 + card_h + bot_bar // 2 - 2), caption[:28], font=fc, fill=(18, 20, 22, 255), anchor="mm")
    paste_centered(canvas, card, cx, cy, scale=sc, angle=angle, alpha=clamp01(p * 1.4))


def draw_timeline_runner(
    canvas: Image.Image,
    tl: dict[str, Any] | None,
    t: float,
    dur: float,
    pal: dict[str, Any],
) -> None:
    """Persistent top horizontal timeline bar (exact fdi_vn 1967 ──●── 2026 motif)."""
    if not tl:
        return
    y_start = int(tl.get("start_year", tl.get("start", 1967)))
    y_end = int(tl.get("end_year", tl.get("end", 2026)))
    y_from = int(tl.get("from_year", y_start))
    y_to = int(tl.get("to_year", tl.get("active", y_end)))
    subtitle = str(tl.get("subtitle") or tl.get("label") or "")
    marker_kind = str(tl.get("icon") or "car")

    u = ease_out_cubic(clamp01(t / max(0.35, dur * 0.72)))
    cur_yr = y_from + (y_to - y_from) * u
    span = max(1, y_end - y_start)
    frac = clamp01((cur_yr - y_start) / span)

    x0, x1 = 104, W - 104
    y_track = 198
    d = ImageDraw.Draw(canvas, "RGBA")
    d.rounded_rectangle((56, 108, W - 56, 296 if subtitle else 252), radius=18, fill=(14, 16, 18, 175))
    d.line([(x0, y_track), (x1, y_track)], fill=(235, 240, 236, 170), width=5)
    for i in range(9):
        tx = x0 + (x1 - x0) * (i / 8.0)
        h_tick = 14 if i in (0, 8) else 8
        d.line([(tx, y_track - h_tick), (tx, y_track + h_tick)], fill=(235, 240, 236, 190), width=3)

    mx = x0 + (x1 - x0) * frac
    d.line([(x0, y_track), (mx, y_track)], fill=(*pal["accent"], 255), width=7)
    d.ellipse((mx - 10, y_track - 10, mx + 10, y_track + 10), fill=(*pal["accent"], 255), outline=(14, 18, 16, 255), width=3)

    f_yr_live = load_font("mono", 28)
    draw_shadow_text(canvas, (mx, y_track - 62), f"{int(round(cur_yr))}", f_yr_live, (*pal["accent_alt"], 255), anchor="mm", shadow_offset=(0, 3))
    if marker_kind != "none":
        icon = get_vector_sprite(marker_kind, size=56, accent=pal["accent"], diecut=False)
        paste_centered(canvas, icon, mx, y_track - 28, scale=1.0)

    f_end = load_font("extrabold", 34)
    c_left = (*pal["accent"], 255) if frac < 0.25 else (238, 242, 238, 230)
    c_right = (*pal["accent"], 255) if frac > 0.75 else (238, 242, 238, 230)
    draw_shadow_text(canvas, (x0, y_track + 34), str(y_start), f_end, c_left, anchor="lm")
    draw_shadow_text(canvas, (x1, y_track + 34), str(y_end), f_end, c_right, anchor="rm")

    if subtitle:
        f_sub = load_font("extrabold", 28)
        draw_shadow_text(canvas, (W // 2, y_track + 68), subtitle.upper(), f_sub, (*pal["accent"], 255), anchor="mm")


def draw_optional_captions(
    canvas: Image.Image,
    caption_text: str,
    t: float,
    dur: float,
    mode: str,
    pal: dict[str, Any],
) -> None:
    if not caption_text or mode == "off":
        return
    words = caption_text.split()
    if not words:
        return
    if mode == "subtle":
        f = load_font("bold", 34)
        d = ImageDraw.Draw(canvas, "RGBA")
        lines = wrap_text(d, caption_text, f, W - 160, max_lines=2)
        lh = 44
        box_h = len(lines) * lh + 26
        y0 = H - 205 - box_h // 2
        d.rounded_rectangle((72, y0, W - 72, y0 + box_h), radius=14, fill=(10, 12, 14, 190))
        for i, ln in enumerate(lines):
            draw_shadow_text(canvas, (W // 2, y0 + 18 + i * lh), ln, f, (246, 248, 246, 255), anchor="mt")
    elif mode == "karaoke":
        active_idx = min(len(words) - 1, int(clamp01(t / max(0.05, dur)) * len(words)))
        chunk_start = (active_idx // 5) * 5
        chunk = words[chunk_start: chunk_start + 5]
        local_active = active_idx - chunk_start
        f = load_font("extrabold", 42)
        d = ImageDraw.Draw(canvas, "RGBA")
        widths = [text_size(d, w + " ", f)[0] for w in chunk]
        total_w = sum(widths)
        cx = (W - total_w) // 2
        cy = H - 195
        d.rounded_rectangle((max(48, cx - 24), cy - 36, min(W - 48, cx + total_w + 24), cy + 36), radius=14, fill=(10, 12, 14, 195))
        for wi, w_txt in enumerate(chunk):
            col = (*pal["accent"], 255) if wi == local_active else (246, 248, 246, 255)
            draw_shadow_text(canvas, (cx, cy), w_txt, f, col, anchor="lm", stroke_width=3)
            cx += widths[wi]
