#!/usr/bin/env python3
"""2D Cel-Shaded Cartoon Room, Prop, Stickman Character & Emoji Renderer."""
import math
from PIL import Image, ImageDraw


def hex_rgb(h: str, alpha: int | None = None):
    h = h.lstrip("#")
    rgb = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return rgb if alpha is None else (*rgb, alpha)


def mix_rgb(c1, c2, t: float):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def lighten(h: str, amt: float = 0.18):
    return mix_rgb(hex_rgb(h), (255, 255, 255), amt)


def darken(h: str, amt: float = 0.22):
    return mix_rgb(hex_rgb(h), (18, 15, 14), amt)


def draw_cartoon_emoji(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, kind: str = "laugh", ink=(25, 20, 18)):
    """Crisp vector cartoon emoji (renders identically across platforms)."""
    w = max(2, int(r * 0.12))
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 208, 48), outline=ink, width=w)
    draw.arc([cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8], 200, 340, fill=(255, 236, 130), width=max(2, w // 2))
    if kind in ("laugh", "joy", "😂"):
        for s in (-1, 1):
            ex = cx + s * r * 0.36
            ey = cy - r * 0.14
            draw.arc([ex - r * 0.22, ey - r * 0.16, ex + r * 0.22, ey + r * 0.16], 195, 345, fill=ink, width=w)
            tx = cx + s * r * 0.66
            ty = cy + r * 0.04
            draw.polygon([
                (tx, ty - r * 0.14), (tx + s * r * 0.26, ty + r * 0.10),
                (tx + s * r * 0.14, ty + r * 0.28), (tx - s * r * 0.04, ty + r * 0.12),
            ], fill=(78, 195, 255), outline=ink)
        draw.pieslice([cx - r * 0.48, cy - r * 0.06, cx + r * 0.48, cy + r * 0.62], 0, 180, fill=(110, 28, 30), outline=ink, width=w)
        draw.rectangle([cx - r * 0.36, cy + r * 0.22, cx + r * 0.36, cy + r * 0.34], fill=(255, 255, 255))
    elif kind in ("shock", "😱"):
        for s in (-1, 1):
            ex = cx + s * r * 0.32
            draw.ellipse([ex - r * 0.16, cy - r * 0.32, ex + r * 0.16, cy], fill=(255, 255, 255), outline=ink, width=w)
            draw.ellipse([ex - r * 0.06, cy - r * 0.22, ex + r * 0.06, cy - r * 0.10], fill=ink)
        draw.ellipse([cx - r * 0.24, cy + r * 0.08, cx + r * 0.24, cy + r * 0.56], fill=(90, 24, 28), outline=ink, width=w)
    elif kind in ("skull", "💀"):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(242, 242, 246), outline=ink, width=w)
        for s in (-1, 1):
            ex = cx + s * r * 0.32
            draw.ellipse([ex - r * 0.18, cy - r * 0.24, ex + r * 0.18, cy + r * 0.08], fill=ink)
        draw.rectangle([cx - r * 0.28, cy + r * 0.24, cx + r * 0.28, cy + r * 0.52], fill=ink)
    elif kind in ("fire", "🔥"):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 98, 36), outline=ink, width=w)
        draw.polygon([(cx, cy - r * 0.72), (cx + r * 0.44, cy + r * 0.42), (cx - r * 0.44, cy + r * 0.42)], fill=(255, 224, 70))
    else:
        for s in (-1, 1):
            ex = cx + s * r * 0.32
            draw.ellipse([ex - r * 0.10, cy - r * 0.24, ex + r * 0.10, cy - r * 0.04], fill=ink)
        draw.arc([cx - r * 0.38, cy - r * 0.05, cx + r * 0.38, cy + r * 0.48], 15, 165, fill=ink, width=w)


def _draw_window(draw, x, y, w, h, pal, day_mood, ink, sw):
    sky_colors = {
        "morning_sun": ((186, 228, 250), (242, 247, 220), (255, 232, 138)),
        "golden_hour": ((245, 178, 128), (255, 219, 158), (255, 198, 92)),
        "overcast_soft": ((196, 214, 222), (226, 234, 236), (242, 246, 248)),
        "night_city": ((24, 38, 66), (48, 66, 102), (245, 236, 178)),
    }
    sky_top, sky_bot, sun_col = sky_colors.get(day_mood, sky_colors["morning_sun"])
    draw.rectangle([x, y, x + w, y + h], fill=sky_top, outline=ink, width=sw)
    draw.rectangle([x + sw, y + h * 0.55, x + w - sw, y + h - sw], fill=sky_bot)
    if day_mood == "night_city":
        draw.ellipse([x + w * 0.65, y + h * 0.12, x + w * 0.83, y + h * 0.12 + w * 0.18], fill=sun_col)
        for bx, bw, bh in [(0.05, 0.22, 0.38), (0.30, 0.25, 0.52), (0.58, 0.20, 0.33), (0.76, 0.22, 0.44)]:
            bx0, by0 = x + w * bx, y + h * (1 - bh)
            draw.rectangle([bx0, by0, bx0 + w * bw, y + h - sw], fill=(22, 28, 46))
            for wy in range(3):
                draw.rectangle([bx0 + 10, by0 + 14 + wy * 26, bx0 + 26, by0 + 26 + wy * 26], fill=(255, 224, 122))
    else:
        draw.ellipse([x + w * 0.62, y + h * 0.10, x + w * 0.84, y + h * 0.10 + w * 0.22], fill=sun_col)
        for tx, tr in [(0.15, 0.20), (0.45, 0.24), (0.82, 0.22)]:
            cx, cy, rad = x + w * tx, y + h * 0.88, w * tr
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(122, 168, 114))
    draw.line([(x + w / 2, y), (x + w / 2, y + h)], fill=ink, width=sw)
    draw.line([(x, y + h * 0.48), (x + w, y + h * 0.48)], fill=ink, width=sw)
    wood = hex_rgb(pal["wood"])
    draw.rectangle([x - sw * 2, y, x + w + sw * 2, y + h], outline=ink, width=sw)
    draw.rectangle([x - sw * 3, y + h - sw * 2, x + w + sw * 3, y + h + sw * 3], fill=wood, outline=ink, width=sw)
    curt = mix_rgb(hex_rgb(pal["blanket_alt"]), (255, 250, 240), 0.35)
    curt_sh = mix_rgb(curt, hex_rgb(pal["ink"]), 0.18)
    cw = int(w * 0.22)
    draw.polygon([(x - sw * 2, y - sw * 2), (x + cw, y - sw * 2), (x + int(cw * 0.7), y + h + sw * 8), (x - sw * 2, y + h + sw * 8)], fill=curt, outline=ink)
    draw.line([(x + cw * 0.4, y), (x + cw * 0.28, y + h + sw * 6)], fill=curt_sh, width=max(2, sw // 2))
    draw.polygon([(x + w + sw * 2, y - sw * 2), (x + w - cw, y - sw * 2), (x + w - int(cw * 0.7), y + h + sw * 8), (x + w + sw * 2, y + h + sw * 8)], fill=curt, outline=ink)


def _draw_wall_pattern(draw, W, floor_y, pal, pattern, ink, sw):
    wall = hex_rgb(pal["wall"])
    wall_sh = hex_rgb(pal["wall_shadow"])
    draw.rectangle([0, 0, W, floor_y], fill=wall)
    # Subtle warm ambient lighting gradient along upper wall for richer cel depth
    hi_wall = lighten(pal["wall"], 0.14)
    bands = 16
    band_h = max(1, int(floor_y * 0.45) // bands)
    for bi in range(bands):
        col = mix_rgb(hi_wall, wall, bi / float(bands))
        draw.rectangle([0, bi * band_h, W, (bi + 1) * band_h], fill=col)
    if pattern == "wainscot_stripe":
        wy = int(floor_y * 0.62)
        draw.rectangle([0, wy, W, floor_y], fill=wall_sh)
        for sx in range(0, W, int(W * 0.085)):
            draw.line([(sx, wy), (sx, floor_y)], fill=mix_rgb(wall_sh, ink, 0.15), width=max(2, sw // 2))
        draw.rectangle([0, wy - sw * 2, W, wy + sw], fill=lighten(pal["wall"], 0.25), outline=ink, width=sw)
    elif pattern == "brick_accent":
        bw, bh = int(W * 0.11), int(floor_y * 0.05)
        bcol = mix_rgb(wall, wall_sh, 0.65)
        for row in range(0, floor_y // bh + 1):
            off = (bw // 2) if (row % 2) else 0
            y0 = row * bh
            for col in range(-1, W // bw + 2):
                x0 = col * bw + off
                if (row * 7 + col * 13) % 5 == 0:
                    draw.rectangle([x0 + 3, y0 + 3, x0 + bw - 3, y0 + bh - 3], fill=bcol, outline=mix_rgb(wall_sh, ink, 0.18), width=2)
    elif pattern == "wood_slats":
        slat_w = int(W * 0.045)
        for x0 in range(0, int(W * 0.36), slat_w):
            draw.rectangle([x0, 0, x0 + slat_w - 6, floor_y], fill=mix_rgb(hex_rgb(pal["wood"]), wall, 0.35), outline=ink, width=max(2, sw // 2))
    elif pattern == "arched_niche":
        ax0, ay0, ax1, ay1 = int(W * 0.18), int(floor_y * 0.18), int(W * 0.82), floor_y
        draw.rounded_rectangle([ax0, ay0, ax1, ay1 + 80], radius=int((ax1 - ax0) * 0.48), fill=wall_sh, outline=mix_rgb(wall_sh, ink, 0.25), width=sw)
    elif pattern == "botanical_dots":
        dot_c = mix_rgb(wall_sh, (255, 255, 255), 0.32)
        step = int(W * 0.095)
        for row, y0 in enumerate(range(step // 2, floor_y, step)):
            for x0 in range((step // 2) if row % 2 else 20, W, step):
                draw.ellipse([x0 - 8, y0 - 8, x0 + 8, y0 + 8], fill=dot_c)
    else:
        frame_specs = [
            (0.06, 0.17, 0.17, 0.14, pal["accent2"]),
            (0.26, 0.14, 0.16, 0.13, pal["accent"]),
            (0.08, 0.34, 0.15, 0.12, pal["blanket"]),
            (0.26, 0.31, 0.17, 0.13, pal["accent2"]),
        ]
        for fx, fy, fw, fh, fc in frame_specs:
            x0, y0 = int(W * fx), int(floor_y * fy / 0.62)
            x1, y1 = int(x0 + W * fw), int(y0 + floor_y * fh / 0.62)
            draw.rectangle([x0, y0, x1, y1], fill=hex_rgb(pal["wood"]), outline=ink, width=sw)
            pad = max(10, sw * 2)
            draw.rectangle([x0 + pad, y0 + pad, x1 - pad, y1 - pad], fill=(248, 242, 232), outline=ink, width=max(2, sw // 2))
            draw.ellipse([x0 + pad * 2, y0 + pad * 2, x1 - pad * 2, y1 - pad * 2], fill=hex_rgb(fc))
            draw.pieslice([x0 + pad * 2, y0 + pad * 2, x1 - pad * 2, y1 - pad * 2], 40, 210, fill=lighten(fc, 0.35))
    draw.rectangle([0, floor_y - sw * 4, W, floor_y], fill=lighten(pal["wood"], 0.12), outline=ink, width=sw)


def _draw_floor(draw, W, H, floor_y, pal, ink, sw):
    fl = hex_rgb(pal["floor"])
    fl_d = hex_rgb(pal["floor_dark"])
    draw.rectangle([0, floor_y, W, H], fill=fl)
    for i in range(1, 9):
        y = int(floor_y + (H - floor_y) * (i / 9.0) ** 1.15)
        draw.line([(0, y), (W, y)], fill=fl_d, width=max(2, sw // 2))
    for x in range(-W // 2, W + W // 2, int(W * 0.18)):
        draw.line([(x, floor_y), (x + (x - W // 2) * 0.6, H)], fill=fl_d, width=max(2, sw // 2))
    draw.line([(0, floor_y), (W, floor_y)], fill=ink, width=sw)


def _draw_room_prop(draw, prop: str, W, H, floor_y, pal, ink, sw):
    wood = hex_rgb(pal["wood"])
    acc = hex_rgb(pal["accent"])
    acc2 = hex_rgb(pal["accent2"])
    if prop == "potted_monstera":
        px, py = int(W * 0.85), int(floor_y + H * 0.03)
        draw.polygon([(px - 52, py - 90), (px + 52, py - 90), (px + 38, py), (px - 38, py)], fill=acc2, outline=ink)
        draw.line([(px - 52, py - 90), (px + 52, py - 90), (px + 38, py), (px - 38, py), (px - 52, py - 90)], fill=ink, width=sw)
        for ang, ln, lr in [(-65, 165, 44), (-30, 195, 52), (5, 180, 48), (40, 160, 44), (72, 130, 38)]:
            rad = math.radians(ang - 90)
            lx, ly = px + math.cos(rad) * ln, py - 90 + math.sin(rad) * ln
            draw.line([(px, py - 90), (lx, ly)], fill=(45, 92, 54), width=sw)
            draw.ellipse([lx - lr, ly - lr * 0.72, lx + lr, ly + lr * 0.72], fill=(74, 136, 80), outline=ink, width=sw)
    elif prop == "table_lamp":
        lx, ly = int(W * 0.13), int(floor_y + H * 0.04)
        draw.rectangle([lx - 78, ly - 150, lx + 78, ly - 130], fill=wood, outline=ink, width=sw)
        draw.line([(lx - 60, ly - 130), (lx - 68, ly)], fill=ink, width=sw * 2)
        draw.line([(lx + 60, ly - 130), (lx + 68, ly)], fill=ink, width=sw * 2)
        draw.rectangle([lx - 14, ly - 235, lx + 14, ly - 150], fill=acc, outline=ink, width=sw)
        draw.polygon([(lx - 58, ly - 225), (lx + 58, ly - 225), (lx + 38, ly - 315), (lx - 38, ly - 315)], fill=(252, 224, 152), outline=ink)
        draw.line([(lx - 58, ly - 225), (lx + 58, ly - 225), (lx + 38, ly - 315), (lx - 38, ly - 315), (lx - 58, ly - 225)], fill=ink, width=sw)
    elif prop == "floor_lamp":
        lx, ly = int(W * 0.88), int(floor_y + H * 0.02)
        draw.line([(lx, ly), (lx, ly - 440)], fill=ink, width=sw * 2)
        draw.ellipse([lx - 44, ly - 14, lx + 44, ly + 14], fill=darken(pal["wood"], 0.25), outline=ink, width=sw)
        draw.polygon([(lx - 72, ly - 420), (lx + 72, ly - 420), (lx + 46, ly - 520), (lx - 46, ly - 520)], fill=(252, 232, 168), outline=ink)
        draw.line([(lx - 72, ly - 420), (lx + 72, ly - 420), (lx + 46, ly - 520), (lx - 46, ly - 520), (lx - 72, ly - 420)], fill=ink, width=sw)
    elif prop == "patterned_rug":
        ry0, ry1 = int(floor_y + H * 0.08), int(H * 0.90)
        pts = [(int(W * 0.16), ry0), (int(W * 0.88), ry0), (int(W * 0.96), ry1), (int(W * 0.06), ry1)]
        draw.polygon(pts, fill=acc2, outline=ink)
        draw.line(pts + [pts[0]], fill=ink, width=sw)
        inner = [(int(W * 0.26), ry0 + 36), (int(W * 0.78), ry0 + 36), (int(W * 0.84), ry1 - 36), (int(W * 0.18), ry1 - 36)]
        draw.polygon(inner, fill=hex_rgb(pal["blanket_alt"]), outline=ink)
        cx, cy = W // 2, (ry0 + ry1) // 2
        draw.polygon([(cx, cy - 58), (cx + 120, cy), (cx, cy + 58), (cx - 120, cy)], fill=acc, outline=ink)
    elif prop == "wall_clock":
        cx, cy, r = int(W * 0.78), int(floor_y * 0.30), int(W * 0.068)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 246, 238), outline=ink, width=sw)
        draw.line([(cx, cy), (cx, cy - int(r * 0.6))], fill=ink, width=sw)
        draw.line([(cx, cy), (cx + int(r * 0.45), cy + int(r * 0.15))], fill=acc2, width=sw)
        draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=ink)
    elif prop == "bookshelf":
        bx, by = int(W * 0.42), int(floor_y * 0.28)
        draw.rectangle([bx, by, bx + 240, by + 24], fill=wood, outline=ink, width=sw)
        bcols = [acc, acc2, hex_rgb(pal["blanket"]), (95, 138, 102), (188, 92, 92)]
        for i, bc in enumerate(bcols):
            h_bk = 62 + (i % 3) * 14
            draw.rectangle([bx + 18 + i * 38, by - h_bk, bx + 50 + i * 38, by], fill=bc, outline=ink, width=max(2, sw // 2))
    elif prop == "ceiling_pendant":
        px = int(W * 0.50)
        draw.line([(px, 0), (px, int(H * 0.14))], fill=ink, width=sw)
        draw.pieslice([px - 75, int(H * 0.12), px + 75, int(H * 0.22)], 180, 360, fill=acc2, outline=ink, width=sw)
        draw.ellipse([px - 22, int(H * 0.16), px + 22, int(H * 0.185)], fill=(255, 242, 180))
    elif prop == "neon_sign":
        nx0, ny0, nx1, ny1 = int(W * 0.62), int(floor_y * 0.22), int(W * 0.90), int(floor_y * 0.34)
        draw.rounded_rectangle([nx0, ny0, nx1, ny1], radius=22, fill=(24, 20, 34), outline=(255, 92, 168), width=sw)
        draw.ellipse([nx0 + 36, ny0 + 26, nx0 + 82, ny1 - 26], outline=(94, 242, 232), width=sw)
        draw.line([(nx0 + 108, (ny0 + ny1) // 2), (nx1 - 36, (ny0 + ny1) // 2)], fill=(255, 212, 82), width=sw)
    elif prop == "cat_sleeping":
        cx, cy = int(W * 0.18), int(floor_y + H * 0.12)
        draw.ellipse([cx - 64, cy - 36, cx + 64, cy + 36], fill=(228, 162, 92), outline=ink, width=sw)
        draw.ellipse([cx - 72, cy - 42, cx - 16, cy + 12], fill=(228, 162, 92), outline=ink, width=sw)
        draw.polygon([(cx - 66, cy - 34), (cx - 58, cy - 64), (cx - 42, cy - 38)], fill=(228, 162, 92), outline=ink)
        draw.polygon([(cx - 38, cy - 38), (cx - 24, cy - 64), (cx - 18, cy - 32)], fill=(228, 162, 92), outline=ink)
    elif prop == "mirror_oval":
        mx, my = int(W * 0.16), int(floor_y * 0.42)
        draw.ellipse([mx - 74, my - 112, mx + 74, my + 112], fill=(214, 234, 244), outline=wood, width=sw * 2)
        draw.ellipse([mx - 74, my - 112, mx + 74, my + 112], outline=ink, width=sw)
        draw.line([(mx - 36, my - 60), (mx + 22, my - 12)], fill=(255, 255, 255), width=sw)
    elif prop == "hanging_plant":
        px, py = int(W * 0.84), int(H * 0.18)
        draw.line([(px, 0), (px, py)], fill=ink, width=max(2, sw // 2))
        draw.pieslice([px - 44, py - 24, px + 44, py + 44], 0, 180, fill=acc2, outline=ink, width=sw)
        for dx, dy in [(-36, 18), (-12, 36), (16, 42), (38, 22)]:
            draw.ellipse([px + dx - 18, py + dy - 12, px + dx + 18, py + dy + 12], fill=(78, 146, 86), outline=ink, width=max(2, sw // 2))


def draw_room_background(img: Image.Image, room: str, pal: dict, wall_pattern: str, day_mood: str, room_props: list[str], sw: int = 8):
    W, H = img.size
    draw = ImageDraw.Draw(img)
    ink = hex_rgb(pal["ink"])
    acc = hex_rgb(pal["accent"])
    acc2 = hex_rgb(pal["accent2"])
    wood = hex_rgb(pal["wood"])
    floor_y = int(H * 0.62)
    # Suppress gallery_frames behind rooms that already have full-wall architectural fixtures
    eff_pattern = "wainscot_stripe" if (wall_pattern == "gallery_frames" and room in ("office_cubicle", "gym_corner", "hospital_wait", "barbershop", "kitchen_island")) else wall_pattern
    _draw_wall_pattern(draw, W, floor_y, pal, eff_pattern, ink, sw)
    _draw_floor(draw, W, H, floor_y, pal, ink, sw)

    if "patterned_rug" in room_props and room not in ("car_interior", "balcony_night", "rooftop_bar"):
        _draw_room_prop(draw, "patterned_rug", W, H, floor_y, pal, ink, sw)

    # Anchors specify exact physical contact_y:
    # - pose == "sit": hips sit directly on seat cushion surface
    # - pose in ("table_behind", "bed", "car_dash"): torso hem tucks behind foreground surface (zero gap!)
    # - pose == "stand": shoes rest directly on floor_y contact line
    anchors = {"primary": (W * 0.52, H * 0.635), "secondary": (W * 0.32, H * 0.635), "pose": "sit"}

    if room == "living_room":
        _draw_window(draw, int(W * 0.58), int(H * 0.16), int(W * 0.34), int(H * 0.34), pal, day_mood, ink, sw)
        sx0, sy0, sx1, sy1 = int(W * 0.12), int(H * 0.47), int(W * 0.88), int(H * 0.71)
        seat_top = int(H * 0.625)
        draw.ellipse([sx0 - 20, sy1 + 30, sx1 + 20, sy1 + 78], fill=darken(pal["floor"], 0.25))
        draw.rounded_rectangle([sx0, sy0, sx1, seat_top + 40], radius=38, fill=acc, outline=ink, width=sw)
        draw.rounded_rectangle([sx0 + 44, sy0 + 26, (sx0 + sx1) // 2 - 10, seat_top + 12], radius=26, fill=lighten(pal["accent"], 0.12), outline=ink, width=sw)
        draw.rounded_rectangle([(sx0 + sx1) // 2 + 10, sy0 + 26, sx1 - 44, seat_top + 12], radius=26, fill=lighten(pal["accent"], 0.12), outline=ink, width=sw)
        draw.rounded_rectangle([sx0 + 60, sy0 + 82, sx0 + 215, seat_top + 8], radius=26, fill=acc2, outline=ink, width=sw)
        draw.rounded_rectangle([sx0 + 34, seat_top, sx1 - 34, int(H * 0.675)], radius=24, fill=lighten(pal["accent"], 0.20), outline=ink, width=sw)
        draw.rounded_rectangle([sx0 + 10, int(H * 0.668), sx1 - 10, sy1], radius=16, fill=darken(pal["accent"], 0.14), outline=ink, width=sw)
        draw.rounded_rectangle([sx0 - 18, int(H * 0.56), sx0 + 60, sy1 + 8], radius=28, fill=darken(pal["accent"], 0.12), outline=ink, width=sw)
        draw.rounded_rectangle([sx1 - 60, int(H * 0.56), sx1 + 18, sy1 + 8], radius=28, fill=darken(pal["accent"], 0.12), outline=ink, width=sw)
        for lx in (sx0 + 34, sx1 - 58):
            draw.rectangle([lx, sy1, lx + 26, sy1 + 52], fill=wood, outline=ink, width=sw)
        anchors = {"primary": (W * 0.54, H * 0.635), "secondary": (W * 0.35, H * 0.635), "pose": "sit"}
    elif room == "bedroom":
        hx0, hy0, hx1, hy1 = int(W * 0.10), int(H * 0.31), int(W * 0.94), int(H * 0.62)
        bed_c = hex_rgb(pal["bed"])
        draw.rounded_rectangle([hx0, hy0, hx1, hy1], radius=36, fill=bed_c, outline=ink, width=sw)
        for gx in range(hx0 + 90, hx1 - 60, 120):
            for gy in range(hy0 + 60, hy0 + 200, 90):
                draw.ellipse([gx - 8, gy - 8, gx + 8, gy + 8], fill=darken(pal["bed"], 0.32))
        draw.rectangle([0, int(H * 0.52), int(W * 0.16), int(H * 0.72)], fill=wood, outline=ink, width=sw)
        draw.polygon([(int(W * 0.02), int(H * 0.44)), (int(W * 0.14), int(H * 0.44)), (int(W * 0.12), int(H * 0.37)), (int(W * 0.04), int(H * 0.37))], fill=(252, 218, 128), outline=ink)
        draw.rounded_rectangle([int(W * 0.16), int(H * 0.48), int(W * 0.54), int(H * 0.60)], radius=36, fill=(242, 232, 210), outline=ink, width=sw)
        draw.rounded_rectangle([int(W * 0.52), int(H * 0.48), int(W * 0.90), int(H * 0.60)], radius=36, fill=(246, 238, 218), outline=ink, width=sw)
        anchors = {"primary": (W * 0.63, H * 0.632), "secondary": (W * 0.38, H * 0.632), "pose": "bed"}
    elif room == "cafe_booth":
        _draw_window(draw, int(W * 0.10), int(H * 0.16), int(W * 0.46), int(H * 0.34), pal, day_mood, ink, sw)
        draw.rectangle([int(W * 0.64), int(H * 0.22), int(W * 0.92), int(H * 0.44)], fill=(38, 44, 42), outline=wood, width=sw * 2)
        for ry in range(4):
            y_ln = int(H * 0.26) + ry * 42
            draw.line([(int(W * 0.68), y_ln), (int(W * 0.87), y_ln)], fill=(232, 228, 210), width=max(3, sw // 2))
        draw.rounded_rectangle([int(W * 0.12), int(H * 0.50), int(W * 0.88), int(H * 0.74)], radius=28, fill=acc, outline=ink, width=sw)
        for bx in range(int(W * 0.24), int(W * 0.80), int(W * 0.18)):
            draw.line([(bx, int(H * 0.52)), (bx, int(H * 0.66))], fill=darken(pal["accent"], 0.18), width=max(3, sw // 2))
        anchors = {"primary": (W * 0.54, H * 0.678), "secondary": (W * 0.34, H * 0.678), "pose": "table_behind"}
    elif room == "office_cubicle":
        _draw_window(draw, int(W * 0.56), int(H * 0.16), int(W * 0.36), int(H * 0.32), pal, day_mood, ink, sw)
        draw.rectangle([int(W * 0.10), int(H * 0.22), int(W * 0.48), int(H * 0.44)], fill=(196, 152, 102), outline=wood, width=sw * 2)
        for sx, sy, sc in [(0.14, 0.25, (255, 236, 128)), (0.26, 0.27, (255, 178, 168)), (0.36, 0.24, (168, 228, 255)), (0.18, 0.34, (192, 242, 172))]:
            draw.rectangle([int(W * sx), int(H * sy), int(W * sx) + 84, int(H * sy) + 74], fill=sc, outline=ink, width=max(2, sw // 2))
        draw.rounded_rectangle([int(W * 0.33), int(H * 0.49), int(W * 0.72), int(H * 0.72)], radius=36, fill=hex_rgb(pal["bed"]), outline=ink, width=sw)
        anchors = {"primary": (W * 0.53, H * 0.678), "secondary": (W * 0.33, H * 0.678), "pose": "table_behind"}
    elif room == "kitchen_island":
        draw.rectangle([0, int(H * 0.14), int(W * 0.56), int(H * 0.36)], fill=lighten(pal["wood"], 0.18), outline=ink, width=sw)
        draw.line([(int(W * 0.28), int(H * 0.14)), (int(W * 0.28), int(H * 0.36))], fill=ink, width=sw)
        _draw_window(draw, int(W * 0.60), int(H * 0.16), int(W * 0.34), int(H * 0.28), pal, day_mood, ink, sw)
        for ty in range(int(H * 0.38), floor_y, 58):
            draw.line([(0, ty), (W, ty)], fill=mix_rgb(hex_rgb(pal["wall"]), ink, 0.15), width=2)
        anchors = {"primary": (W * 0.54, H * 0.678), "secondary": (W * 0.34, H * 0.678), "pose": "table_behind"}
    elif room == "balcony_night":
        draw.rectangle([0, 0, W, floor_y], fill=(24, 34, 58))
        draw.rectangle([0, int(floor_y * 0.56), W, floor_y], fill=(42, 54, 84))
        draw.ellipse([int(W * 0.72), int(H * 0.18), int(W * 0.86), int(H * 0.18) + int(W * 0.14)], fill=(252, 240, 184))
        for bx, bw, bh in [(0.02, 0.18, 0.34), (0.22, 0.20, 0.46), (0.45, 0.16, 0.28), (0.64, 0.20, 0.42), (0.85, 0.16, 0.32)]:
            x0, y0 = int(W * bx), int(floor_y - H * bh)
            draw.rectangle([x0, y0, int(x0 + W * bw), floor_y], fill=(16, 22, 38), outline=ink, width=max(2, sw // 2))
            for r_i in range(4):
                for c_i in range(2):
                    if (r_i + c_i + int(bx * 10)) % 2 == 0:
                        draw.rectangle([x0 + 24 + c_i * 58, y0 + 28 + r_i * 58, x0 + 52 + c_i * 58, y0 + 56 + r_i * 58], fill=(255, 220, 118))
        pts_s = [(0, int(H * 0.20)), (int(W * 0.30), int(H * 0.25)), (int(W * 0.65), int(H * 0.22)), (W, int(H * 0.18))]
        draw.line(pts_s, fill=ink, width=max(3, sw // 2))
        for lx, ly in [(0.15, 0.225), (0.30, 0.25), (0.48, 0.235), (0.65, 0.22), (0.83, 0.20)]:
            cx, cy = int(W * lx), int(H * ly)
            draw.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=(255, 232, 132))
            draw.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(255, 252, 220))
        ry = int(H * 0.50)
        draw.line([(0, ry), (W, ry)], fill=ink, width=sw * 2)
        for rx in range(40, W, 95):
            draw.line([(rx, ry), (rx, floor_y)], fill=ink, width=sw)
        draw.ellipse([int(W * 0.26), int(H * 0.715), int(W * 0.74), int(H * 0.75)], fill=darken(pal["floor"], 0.25))
        anchors = {"primary": (W * 0.54, H * 0.73), "secondary": (W * 0.32, H * 0.73), "pose": "stand"}
    elif room == "car_interior":
        draw.rectangle([0, 0, W, H], fill=(42, 46, 54))
        sky = (34, 48, 78) if day_mood == "night_city" else (168, 214, 242)
        draw.rounded_rectangle([int(W * 0.06), int(H * 0.16), int(W * 0.94), int(H * 0.56)], radius=40, fill=sky, outline=ink, width=sw * 2)
        draw.rectangle([int(W * 0.06) + sw, int(H * 0.42), int(W * 0.94) - sw, int(H * 0.56) - sw], fill=(78, 86, 94))
        draw.polygon([(int(W * 0.44), int(H * 0.42)), (int(W * 0.56), int(H * 0.42)), (int(W * 0.72), int(H * 0.56)), (int(W * 0.28), int(H * 0.56))], fill=(58, 62, 70))
        draw.rounded_rectangle([int(W * 0.39), int(H * 0.20), int(W * 0.61), int(H * 0.25)], radius=12, fill=(32, 34, 38), outline=ink, width=sw)
        for sx in (0.31, 0.67):
            cx = int(W * sx)
            draw.rounded_rectangle([cx - 260, int(H * 0.45), cx + 260, int(H * 0.82)], radius=64, fill=hex_rgb(pal["bed"]), outline=ink, width=sw)
            draw.rounded_rectangle([cx - 190, int(H * 0.48), cx + 190, int(H * 0.78)], radius=42, fill=lighten(pal["bed"], 0.10), outline=ink, width=max(3, sw // 2))
            draw.rounded_rectangle([cx - 135, int(H * 0.34), cx + 135, int(H * 0.45)], radius=36, fill=darken(pal["bed"], 0.10), outline=ink, width=sw)
        anchors = {"primary": (W * 0.66, H * 0.742), "secondary": (W * 0.32, H * 0.742), "pose": "car_dash"}
    elif room == "restaurant_table":
        draw.rounded_rectangle([int(W * 0.22), int(H * 0.17), int(W * 0.78), int(H * 0.48)], radius=240, fill=(232, 224, 206), outline=acc2, width=sw * 2)
        draw.rounded_rectangle([int(W * 0.14), int(H * 0.50), int(W * 0.86), int(H * 0.74)], radius=30, fill=darken(pal["accent2"], 0.22), outline=ink, width=sw)
        anchors = {"primary": (W * 0.54, H * 0.678), "secondary": (W * 0.34, H * 0.678), "pose": "table_behind"}
    elif room == "gym_corner":
        draw.rectangle([int(W * 0.08), int(H * 0.18), int(W * 0.62), int(H * 0.58)], fill=(208, 228, 238), outline=ink, width=sw)
        draw.line([(int(W * 0.16), int(H * 0.24)), (int(W * 0.28), int(H * 0.38))], fill=(255, 255, 255), width=sw * 2)
        draw.rectangle([int(W * 0.68), int(H * 0.24), int(W * 0.92), int(H * 0.46)], fill=acc2, outline=ink, width=sw)
        draw.ellipse([int(W * 0.18), int(H * 0.755), int(W * 0.82), int(H * 0.79)], fill=darken(pal["floor"], 0.26))
        draw.rounded_rectangle([int(W * 0.16), int(H * 0.625), int(W * 0.84), int(H * 0.678)], radius=20, fill=(46, 52, 62), outline=ink, width=sw)
        draw.line([(int(W * 0.20), int(H * 0.638)), (int(W * 0.80), int(H * 0.638))], fill=(88, 96, 112), width=max(4, sw // 2))
        draw.rectangle([int(W * 0.24), int(H * 0.678), int(W * 0.285), int(H * 0.772)], fill=ink)
        draw.rectangle([int(W * 0.715), int(H * 0.678), int(W * 0.76), int(H * 0.772)], fill=ink)
        anchors = {"primary": (W * 0.52, H * 0.632), "secondary": (W * 0.33, H * 0.632), "pose": "sit"}
    elif room == "hospital_wait":
        draw.rectangle([int(W * 0.12), int(H * 0.20), int(W * 0.54), int(H * 0.44)], fill=(216, 238, 242), outline=ink, width=sw)
        draw.rectangle([int(W * 0.68), int(H * 0.24), int(W * 0.88), int(H * 0.40)], fill=(252, 252, 252), outline=ink, width=sw)
        cx, cy = int(W * 0.78), int(H * 0.32)
        draw.rectangle([cx - 34, cy - 12, cx + 34, cy + 12], fill=(220, 68, 68))
        draw.rectangle([cx - 12, cy - 34, cx + 12, cy + 34], fill=(220, 68, 68))
        draw.ellipse([int(W * 0.14), int(H * 0.745), int(W * 0.86), int(H * 0.78)], fill=darken(pal["floor"], 0.24))
        draw.rectangle([int(W * 0.16), int(H * 0.675), int(W * 0.84), int(H * 0.695)], fill=(72, 78, 86), outline=ink, width=sw)
        draw.rectangle([int(W * 0.20), int(H * 0.695), int(W * 0.235), int(H * 0.765)], fill=(72, 78, 86), outline=ink, width=sw)
        draw.rectangle([int(W * 0.765), int(H * 0.695), int(W * 0.80), int(H * 0.765)], fill=(72, 78, 86), outline=ink, width=sw)
        for cx_ch in (0.27, 0.50, 0.73):
            px = int(W * cx_ch)
            draw.rounded_rectangle([px - 195, int(H * 0.495), px + 195, int(H * 0.632)], radius=28, fill=acc, outline=ink, width=sw)
            draw.rounded_rectangle([px - 195, int(H * 0.622), px + 195, int(H * 0.676)], radius=22, fill=lighten(pal["accent"], 0.18), outline=ink, width=sw)
        anchors = {"primary": (W * 0.52, H * 0.632), "secondary": (W * 0.30, H * 0.632), "pose": "sit"}
    elif room == "barbershop":
        draw.rounded_rectangle([int(W * 0.18), int(H * 0.18), int(W * 0.82), int(H * 0.52)], radius=22, fill=(218, 236, 244), outline=wood, width=sw * 2)
        for bx in range(int(W * 0.24), int(W * 0.80), 84):
            draw.ellipse([bx - 14, int(H * 0.18) - 14, bx + 14, int(H * 0.18) + 14], fill=(255, 244, 178), outline=ink, width=3)
        draw.ellipse([int(W * 0.18), int(H * 0.745), int(W * 0.82), int(H * 0.785)], fill=darken(pal["floor"], 0.24))
        draw.rounded_rectangle([int(W * 0.20), int(H * 0.50), int(W * 0.80), int(H * 0.64)], radius=32, fill=acc2, outline=ink, width=sw)
        draw.rounded_rectangle([int(W * 0.18), int(H * 0.622), int(W * 0.82), int(H * 0.682)], radius=26, fill=lighten(pal["accent2"], 0.16), outline=ink, width=sw)
        draw.rectangle([int(W * 0.45), int(H * 0.682), int(W * 0.55), int(H * 0.76)], fill=(120, 128, 138), outline=ink, width=sw)
        draw.ellipse([int(W * 0.34), int(H * 0.745), int(W * 0.66), int(H * 0.778)], fill=(140, 148, 158), outline=ink, width=sw)
        anchors = {"primary": (W * 0.56, H * 0.632), "secondary": (W * 0.34, H * 0.632), "pose": "sit"}
    else:
        draw.rectangle([0, 0, W, floor_y], fill=(56, 44, 88))
        draw.rectangle([0, int(floor_y * 0.42), W, floor_y], fill=(138, 72, 102))
        draw.rectangle([0, int(floor_y * 0.72), W, floor_y], fill=(224, 126, 92))
        for bx, bw, bh in [(0.04, 0.16, 0.30), (0.24, 0.22, 0.42), (0.50, 0.18, 0.35), (0.74, 0.22, 0.44)]:
            x0, y0 = int(W * bx), int(floor_y - H * bh)
            draw.rectangle([x0, y0, int(x0 + W * bw), floor_y], fill=(34, 28, 52), outline=ink, width=max(2, sw // 2))
            for ry_w in range(3):
                draw.rectangle([x0 + 36, y0 + 36 + ry_w * 56, x0 + 78, y0 + 66 + ry_w * 56], fill=(255, 224, 134))
        pts_s = [(0, int(H * 0.21)), (int(W * 0.35), int(H * 0.26)), (int(W * 0.72), int(H * 0.23)), (W, int(H * 0.19))]
        draw.line(pts_s, fill=ink, width=max(3, sw // 2))
        for lx, ly in [(0.16, 0.235), (0.35, 0.26), (0.54, 0.245), (0.72, 0.23), (0.88, 0.21)]:
            cx, cy = int(W * lx), int(H * ly)
            draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(255, 234, 146))
        anchors = {"primary": (W * 0.54, H * 0.678), "secondary": (W * 0.34, H * 0.678), "pose": "table_behind"}

    allowed_props = {
        "living_room": {"potted_monstera", "ceiling_pendant", "cat_sleeping", "hanging_plant"},
        "bedroom": {"potted_monstera", "wall_clock", "ceiling_pendant", "hanging_plant"},
        "cafe_booth": {"potted_monstera", "ceiling_pendant", "neon_sign", "hanging_plant"},
        "office_cubicle": {"potted_monstera", "ceiling_pendant", "hanging_plant"},
        "kitchen_island": {"potted_monstera", "ceiling_pendant"},
        "balcony_night": {"potted_monstera", "cat_sleeping"},
        "car_interior": set(),
        "restaurant_table": {"potted_monstera", "ceiling_pendant", "hanging_plant"},
        "gym_corner": {"potted_monstera", "ceiling_pendant", "wall_clock"},
        "hospital_wait": {"potted_monstera", "ceiling_pendant"},
        "barbershop": {"potted_monstera", "hanging_plant"},
        "rooftop_bar": {"potted_monstera"},
    }.get(room, {"potted_monstera", "ceiling_pendant"})
    for rp in room_props:
        if rp != "patterned_rug" and rp in allowed_props:
            _draw_room_prop(draw, rp, W, H, floor_y, pal, ink, sw)
    return anchors


def draw_room_foreground(img: Image.Image, room: str, pose: str, pal: dict, sw: int = 8):
    W, H = img.size
    draw = ImageDraw.Draw(img)
    ink = hex_rgb(pal["ink"])
    wood = hex_rgb(pal["wood"])
    blanket = hex_rgb(pal["blanket"])
    blanket_alt = hex_rgb(pal["blanket_alt"])

    if pose == "bed":
        by = int(H * 0.59)
        pts_top = [(0, by + 35), (int(W * 0.25), by - 12), (int(W * 0.58), by + 18), (W, by + 40), (W, H), (0, H)]
        draw.polygon(pts_top, fill=blanket, outline=ink)
        draw.line(pts_top[:4], fill=ink, width=sw)
        cuff = [
            (0, by + 35), (int(W * 0.25), by - 12), (int(W * 0.58), by + 18), (W, by + 40),
            (W, by + 110), (int(W * 0.58), by + 84), (int(W * 0.25), by + 56), (0, by + 102),
        ]
        draw.polygon(cuff, fill=blanket_alt, outline=ink)
        draw.line(cuff[:4], fill=ink, width=sw)
        draw.line(cuff[4:], fill=ink, width=sw)
        for sy in range(by + 165, H, 120):
            draw.line([(0, sy), (W, sy + 55)], fill=darken(pal["blanket"], 0.24), width=sw)
            draw.line([(0, sy + 32), (W, sy + 87)], fill=lighten(pal["blanket"], 0.16), width=max(3, sw // 2))
    elif pose == "table_behind":
        ty = int(H * 0.66)
        draw.rounded_rectangle([int(W * 0.04), ty, int(W * 0.96), ty + 54], radius=18, fill=lighten(pal["wood"], 0.14), outline=ink, width=sw)
        draw.rectangle([int(W * 0.10), ty + 54, int(W * 0.90), int(H * 0.88)], fill=wood, outline=ink, width=sw)
        draw.line([(int(W * 0.10), ty + 54), (int(W * 0.90), ty + 54)], fill=ink, width=sw)
    elif pose == "car_dash":
        dy = int(H * 0.72)
        draw.rounded_rectangle([-20, dy, W + 20, H + 40], radius=60, fill=(32, 36, 44), outline=ink, width=sw * 2)
        cx, cy, r = int(W * 0.66), int(H * 0.76), int(W * 0.16)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(22, 24, 28), width=sw * 3)
        draw.ellipse([cx - r * 0.32, cy - r * 0.32, cx + r * 0.32, cy + r * 0.32], fill=(50, 54, 62), outline=ink, width=sw)


def _draw_hand_prop(draw, prop: str, hx: float, hy: float, scale: float, ink, sw: int):
    s = scale
    if prop == "smartphone":
        draw.rounded_rectangle([hx - 20 * s, hy - 36 * s, hx + 20 * s, hy + 36 * s], radius=int(8 * s), fill=(48, 56, 68), outline=ink, width=sw)
        draw.rectangle([hx - 14 * s, hy - 26 * s, hx + 14 * s, hy + 24 * s], fill=(162, 212, 242))
    elif prop == "coffee_mug":
        draw.rounded_rectangle([hx - 24 * s, hy - 22 * s, hx + 24 * s, hy + 26 * s], radius=int(6 * s), fill=(244, 238, 224), outline=ink, width=sw)
        draw.arc([hx + 16 * s, hy - 14 * s, hx + 40 * s, hy + 16 * s], -90, 90, fill=ink, width=sw)
    elif prop == "boba_cup":
        pts = [(hx - 24 * s, hy - 30 * s), (hx + 24 * s, hy - 30 * s), (hx + 16 * s, hy + 32 * s), (hx - 16 * s, hy + 32 * s)]
        draw.polygon(pts, fill=(238, 196, 146), outline=ink)
        draw.line(pts + [pts[0]], fill=ink, width=sw)
        draw.line([(hx + 4 * s, hy - 54 * s), (hx, hy - 30 * s)], fill=(42, 42, 46), width=sw)
    elif prop == "wine_glass":
        draw.pieslice([hx - 22 * s, hy - 36 * s, hx + 22 * s, hy + 4 * s], 0, 180, fill=(178, 38, 56), outline=ink, width=sw)
        draw.line([(hx, hy + 4 * s), (hx, hy + 34 * s)], fill=ink, width=sw)
        draw.line([(hx - 16 * s, hy + 34 * s), (hx + 16 * s, hy + 34 * s)], fill=ink, width=sw)
    elif prop == "bouquet":
        draw.polygon([(hx - 28 * s, hy - 10 * s), (hx + 28 * s, hy - 10 * s), (hx, hy + 42 * s)], fill=(236, 206, 162), outline=ink)
        for dx, dy, fc in [(-18, -22, (238, 88, 102)), (0, -32, (255, 202, 72)), (18, -20, (238, 112, 168))]:
            draw.ellipse([hx + dx * s - 14 * s, hy + dy * s - 14 * s, hx + dx * s + 14 * s, hy + dy * s + 14 * s], fill=fc, outline=ink, width=max(2, sw // 2))
    elif prop == "dumbbell":
        draw.line([(hx - 36 * s, hy), (hx + 36 * s, hy)], fill=(96, 102, 112), width=sw * 2)
        draw.rounded_rectangle([hx - 46 * s, hy - 24 * s, hx - 26 * s, hy + 24 * s], radius=6, fill=(44, 48, 56), outline=ink, width=sw)
        draw.rounded_rectangle([hx + 26 * s, hy - 24 * s, hx + 46 * s, hy + 24 * s], radius=6, fill=(44, 48, 56), outline=ink, width=sw)
    elif prop == "clipboard":
        draw.rounded_rectangle([hx - 28 * s, hy - 36 * s, hx + 28 * s, hy + 36 * s], radius=6, fill=(178, 126, 78), outline=ink, width=sw)
        draw.rectangle([hx - 20 * s, hy - 24 * s, hx + 20 * s, hy + 28 * s], fill=(250, 248, 242))
    elif prop == "shopping_bag":
        draw.rectangle([hx - 28 * s, hy - 16 * s, hx + 28 * s, hy + 42 * s], fill=(226, 98, 88), outline=ink, width=sw)
        draw.arc([hx - 14 * s, hy - 34 * s, hx + 14 * s, hy - 4 * s], 180, 360, fill=ink, width=sw)
    elif prop == "laptop":
        draw.rectangle([hx - 42 * s, hy - 30 * s, hx + 42 * s, hy + 18 * s], fill=(176, 186, 198), outline=ink, width=sw)
        draw.rectangle([hx - 50 * s, hy + 18 * s, hx + 50 * s, hy + 30 * s], fill=(132, 142, 154), outline=ink, width=sw)
    elif prop == "newspaper":
        draw.rectangle([hx - 36 * s, hy - 26 * s, hx + 36 * s, hy + 28 * s], fill=(242, 236, 224), outline=ink, width=sw)
        for ry in (-12, 0, 12):
            draw.line([(hx - 26 * s, hy + ry * s), (hx + 26 * s, hy + ry * s)], fill=ink, width=max(2, sw // 2))
    elif prop == "car_keys":
        draw.ellipse([hx - 14 * s, hy - 26 * s, hx + 14 * s, hy + 2 * s], outline=(196, 168, 62), width=sw)
        draw.rectangle([hx - 12 * s, hy + 2 * s, hx + 12 * s, hy + 32 * s], fill=(42, 46, 54), outline=ink, width=sw)
    else:
        draw.rounded_rectangle([hx - 14 * s, hy - 36 * s, hx + 14 * s, hy + 36 * s], radius=8, fill=(46, 50, 58), outline=ink, width=sw)
        draw.ellipse([hx - 6 * s, hy - 24 * s, hx + 6 * s, hy - 12 * s], fill=(232, 72, 68))


def draw_stickman(
    draw: ImageDraw.ImageDraw,
    cx: float,
    contact_y: float,
    scale: float,
    char_cfg: dict,
    emotion: str = "happy",
    talking_phase: float = 0.0,
    blinking: bool = False,
    hand_prop: str | None = None,
    pose: str = "sit",
    facing: int = 1,
    ink=(28, 26, 24),
    sw: int = 9,
):
    s = scale
    head_r = 96 * s
    outfit = hex_rgb(char_cfg.get("outfit_color", "#8E8349"))
    hair_style = char_cfg.get("hair", "ponytail")
    hair_col = hex_rgb(char_cfg.get("hair_color", "#E6C174"))
    body_style = char_cfg.get("body", "dress")

    # Derive hip_y and head position directly from physical contact_y so character NEVER floats
    torso_h = 144 * s
    if pose == "sit":
        hip_y = contact_y - 12 * s
        torso_bottom = contact_y + 18 * s
    elif pose == "stand":
        hip_y = contact_y - 205 * s
        torso_bottom = hip_y + 38 * s
    else:
        torso_bottom = contact_y
        hip_y = contact_y - 36 * s

    neck_y = hip_y - torso_h
    hy = neck_y - head_r + 4 * s
    hx = cx

    if hair_style == "ponytail":
        px, py = hx - facing * head_r * 0.96, hy - head_r * 0.10
        draw.ellipse([px - 44 * s, py - 38 * s, px + 44 * s, py + 72 * s], fill=hair_col, outline=ink, width=sw)
    elif hair_style == "twin_buns":
        for side in (-1, 1):
            bx, by = hx + side * head_r * 0.88, hy - head_r * 0.36
            draw.ellipse([bx - 36 * s, by - 36 * s, bx + 36 * s, by + 36 * s], fill=hair_col, outline=ink, width=sw)

    if pose == "sit":
        thigh_y = contact_y + 4 * s
        kx, ky = cx + facing * 108 * s, thigh_y + 4 * s
        fx, fy = kx + facing * 22 * s, contact_y + 185 * s
        for off in (-18 * s, 18 * s):
            draw.line([(cx + off * 0.4, thigh_y), (kx + off * 0.5, ky), (fx + off * 0.4, fy)], fill=ink, width=int(sw * 1.45), joint="curve")
            draw.line([(fx + off * 0.4, fy), (fx + off * 0.4 + facing * 38 * s, fy + 6 * s)], fill=ink, width=int(sw * 1.45))
    elif pose == "stand":
        for side in (-1, 1):
            fx_s = cx + side * 34 * s
            draw.line([(cx + side * 22 * s, hip_y), (fx_s, contact_y)], fill=ink, width=int(sw * 1.5))
            draw.line([(fx_s, contact_y), (fx_s + facing * 32 * s, contact_y)], fill=ink, width=int(sw * 1.5))

    if body_style == "dress":
        pts = [(cx - 26 * s, neck_y), (cx + 26 * s, neck_y), (cx + 68 * s, torso_bottom), (cx - 62 * s, torso_bottom)]
        draw.polygon(pts, fill=outfit, outline=ink)
        draw.line(pts + [pts[0]], fill=ink, width=sw)
    elif body_style == "bare_white":
        pts = [(cx - 34 * s, neck_y), (cx + 34 * s, neck_y), (cx + 52 * s, torso_bottom), (cx - 52 * s, torso_bottom)]
        draw.polygon(pts, fill=(250, 248, 244), outline=ink)
        draw.line(pts + [pts[0]], fill=ink, width=sw)
    else:
        draw.rounded_rectangle([cx - 54 * s, neck_y, cx + 54 * s, torso_bottom], radius=int(24 * s), fill=outfit, outline=ink, width=sw)

    sh_y = neck_y + 24 * s
    draw.line([(cx - facing * 28 * s, sh_y), (cx - facing * 76 * s, sh_y + 102 * s), (cx - facing * 18 * s, sh_y + 150 * s)], fill=ink, width=int(sw * 1.35), joint="curve")
    if hand_prop == "smartphone":
        ex_a, ey_a = cx + facing * 118 * s, sh_y + 42 * s
        hx_p, hy_p = hx + facing * (head_r + 12 * s), hy + 28 * s
        draw.line([(cx + facing * 28 * s, sh_y), (ex_a, ey_a), (hx_p, hy_p)], fill=ink, width=int(sw * 1.35), joint="curve")
        _draw_hand_prop(draw, hand_prop, hx_p, hy_p, s, ink, max(4, sw - 2))
    else:
        gest = math.sin(talking_phase * 2.2) * 16 * s if talking_phase > 0 else 0
        ex_a, ey_a = cx + facing * 96 * s, sh_y + 78 * s
        hx_p, hy_p = cx + facing * 138 * s, sh_y + 14 * s + gest
        draw.line([(cx + facing * 28 * s, sh_y), (ex_a, ey_a), (hx_p, hy_p)], fill=ink, width=int(sw * 1.35), joint="curve")
        if hand_prop:
            _draw_hand_prop(draw, hand_prop, hx_p, hy_p, s, ink, max(4, sw - 2))

    draw.ellipse([hx - head_r, hy - head_r, hx + head_r, hy + head_r], fill=(252, 249, 244), outline=ink, width=sw)
    draw.arc([hx - head_r * 0.86, hy - head_r * 0.86, hx + head_r * 0.86, hy + head_r * 0.86], 25, 155, fill=(228, 222, 212), width=int(12 * s))

    if hair_style == "ponytail":
        draw.pieslice([hx - head_r * 1.03, hy - head_r * 1.04, hx + head_r * 1.03, hy + head_r * 0.42], 185, 355, fill=hair_col, outline=ink, width=sw)
    elif hair_style == "twin_buns":
        draw.pieslice([hx - head_r * 1.02, hy - head_r * 1.02, hx + head_r * 1.02, hy + head_r * 0.25], 190, 350, fill=hair_col, outline=ink, width=sw)
    elif hair_style in ("cap_orange", "cap_navy"):
        cap_c = (196, 102, 54) if hair_style == "cap_orange" else (48, 76, 122)
        draw.pieslice([hx - head_r * 1.05, hy - head_r * 1.15, hx + head_r * 1.05, hy + head_r * 0.20], 180, 360, fill=cap_c, outline=ink, width=sw)
        bx0 = hx - head_r * 0.25 if facing > 0 else hx - head_r * 1.42
        bx1 = hx + head_r * 1.42 if facing > 0 else hx + head_r * 0.25
        draw.rounded_rectangle([bx0, hy - head_r * 0.42, bx1, hy - head_r * 0.16], radius=int(14 * s), fill=cap_c, outline=ink, width=sw)
    elif hair_style == "beanie":
        draw.pieslice([hx - head_r * 1.04, hy - head_r * 1.14, hx + head_r * 1.04, hy + head_r * 0.14], 180, 360, fill=(182, 68, 68), outline=ink, width=sw)
        draw.rounded_rectangle([hx - head_r * 1.06, hy - head_r * 0.42, hx + head_r * 1.06, hy - head_r * 0.18], radius=int(12 * s), fill=(156, 52, 52), outline=ink, width=sw)
    elif hair_style == "spiky":
        spikes = [
            (hx - head_r * 0.85, hy - head_r * 0.45), (hx - head_r * 0.65, hy - head_r * 1.25),
            (hx - head_r * 0.25, hy - head_r * 0.85), (hx + head_r * 0.05, hy - head_r * 1.32),
            (hx + head_r * 0.35, hy - head_r * 0.86), (hx + head_r * 0.72, hy - head_r * 1.18),
            (hx + head_r * 0.90, hy - head_r * 0.42),
        ]
        draw.polygon(spikes, fill=hair_col, outline=ink)
        draw.line(spikes, fill=ink, width=sw)
    elif hair_style == "curly_bob":
        for ang in range(175, 366, 28):
            rad = math.radians(ang)
            bx, by = hx + math.cos(rad) * head_r * 0.92, hy + math.sin(rad) * head_r * 0.92
            draw.ellipse([bx - 28 * s, by - 28 * s, bx + 28 * s, by + 28 * s], fill=hair_col, outline=ink, width=max(4, sw - 2))
    elif hair_style == "headband":
        draw.arc([hx - head_r * 0.96, hy - head_r * 0.96, hx + head_r * 0.96, hy + head_r * 0.96], 195, 345, fill=(226, 78, 92), width=int(20 * s))
    elif hair_style == "glasses_neat":
        draw.pieslice([hx - head_r * 0.98, hy - head_r * 1.04, hx + head_r * 0.98, hy - head_r * 0.05], 190, 350, fill=hair_col, outline=ink, width=sw)

    fx_off = facing * 14 * s
    eye_y = hy - 4 * s
    eye_dx = 30 * s
    for side in (-1, 1):
        ex = hx + fx_off + side * eye_dx
        if blinking or emotion == "happy_closed":
            draw.arc([ex - 16 * s, eye_y - 10 * s, ex + 16 * s, eye_y + 10 * s], 195, 345, fill=ink, width=max(4, sw - 2))
        elif emotion == "shocked":
            draw.ellipse([ex - 17 * s, eye_y - 20 * s, ex + 17 * s, eye_y + 20 * s], fill=(255, 255, 255), outline=ink, width=max(4, sw - 2))
            draw.ellipse([ex - 6 * s, eye_y - 6 * s, ex + 6 * s, eye_y + 6 * s], fill=ink)
        else:
            draw.ellipse([ex - 10 * s, eye_y - 12 * s, ex + 10 * s, eye_y + 12 * s], fill=ink)
            draw.ellipse([ex - 3 * s, eye_y - 7 * s, ex + 3 * s, eye_y - 1 * s], fill=(255, 255, 255))
        by = eye_y - 26 * s
        if emotion in ("worried", "sad"):
            draw.line([(ex - 16 * s, by + side * 6 * s), (ex + 16 * s, by - side * 8 * s)], fill=ink, width=max(4, sw - 2))
        elif emotion in ("angry", "suspicious"):
            draw.line([(ex - 16 * s, by - side * 8 * s), (ex + 16 * s, by + side * 8 * s)], fill=ink, width=max(4, sw - 2))
        elif emotion == "shocked":
            draw.arc([ex - 18 * s, by - 16 * s, ex + 18 * s, by + 6 * s], 195, 345, fill=ink, width=max(4, sw - 2))
        elif emotion == "smug":
            dy_b = -8 * s if side == facing else 2 * s
            draw.line([(ex - 16 * s, by + dy_b), (ex + 16 * s, by - dy_b * 0.5)], fill=ink, width=max(4, sw - 2))
        else:
            draw.arc([ex - 15 * s, by - 6 * s, ex + 15 * s, by + 12 * s], 200, 340, fill=ink, width=max(3, sw - 3))

    if hair_style == "glasses_neat":
        for side in (-1, 1):
            ex = hx + fx_off + side * eye_dx
            draw.ellipse([ex - 22 * s, eye_y - 18 * s, ex + 22 * s, eye_y + 18 * s], outline=ink, width=max(4, sw - 3))
        draw.line([(hx + fx_off - 8 * s, eye_y), (hx + fx_off + 8 * s, eye_y)], fill=ink, width=max(4, sw - 3))

    if emotion == "blushing":
        for side in (-1, 1):
            bx = hx + fx_off + side * 48 * s
            draw.ellipse([bx - 16 * s, eye_y + 16 * s, bx + 16 * s, eye_y + 32 * s], fill=(246, 152, 152))

    mx, my = hx + fx_off, hy + 38 * s
    mouth_open = (0.5 + 0.5 * math.sin(talking_phase * 14.0)) if talking_phase > 0 else 0.0
    if mouth_open > 0.28:
        mh = (12 + 20 * mouth_open) * s
        mw = (18 + 12 * mouth_open) * s
        draw.ellipse([mx - mw, my - mh * 0.65, mx + mw, my + mh * 0.85], fill=(72, 24, 28), outline=ink, width=max(4, sw - 2))
        if mouth_open > 0.55:
            draw.ellipse([mx - mw * 0.55, my + mh * 0.20, mx + mw * 0.55, my + mh * 0.72], fill=(224, 102, 108))
    else:
        if emotion in ("happy", "smug", "blushing"):
            draw.arc([mx - 24 * s, my - 14 * s, mx + 24 * s, my + 18 * s], 15, 165, fill=ink, width=max(4, sw - 2))
        elif emotion in ("worried", "angry", "suspicious"):
            draw.arc([mx - 22 * s, my - 2 * s, mx + 22 * s, my + 24 * s], 195, 345, fill=ink, width=max(4, sw - 2))
        elif emotion == "shocked":
            draw.ellipse([mx - 14 * s, my - 14 * s, mx + 14 * s, my + 16 * s], fill=(72, 24, 28), outline=ink, width=max(4, sw - 2))
        else:
            draw.line([(mx - 18 * s, my + 4 * s), (mx + 18 * s, my + 4 * s)], fill=ink, width=max(4, sw - 2))
