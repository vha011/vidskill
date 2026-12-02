#!/usr/bin/env python3
"""Panoramic 2.5x Wide 2D Cartoon Stage, Props, Grey Round-Head Stickmen & Brush Meme Banner."""
import math
from PIL import Image, ImageDraw

# Extra vertical margin lets wide two-shot zoom-outs preserve exact 9:16 aspect ratio
STAGE_W, STAGE_H = 2700, 2700


def hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix_rgb(c1, c2, t: float):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def draw_emoji_badge(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, kind: str = "laugh", ink=(24, 20, 18)):
    w = max(2, int(r * 0.12))
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 208, 48), outline=ink, width=w)
    if kind in ("laugh", "joy", "😂"):
        for s in (-1, 1):
            ex, ey = cx + s * r * 0.36, cy - r * 0.14
            draw.arc([ex - r * 0.22, ey - r * 0.16, ex + r * 0.22, ey + r * 0.16], 195, 345, fill=ink, width=w)
            tx, ty = cx + s * r * 0.66, cy + r * 0.05
            draw.polygon([(tx, ty - r * 0.14), (tx + s * r * 0.26, ty + r * 0.10), (tx + s * r * 0.14, ty + r * 0.28), (tx - s * r * 0.04, ty + r * 0.12)], fill=(78, 195, 255), outline=ink)
        draw.pieslice([cx - r * 0.48, cy - r * 0.06, cx + r * 0.48, cy + r * 0.62], 0, 180, fill=(110, 28, 30), outline=ink, width=w)
        draw.rectangle([cx - r * 0.36, cy + r * 0.22, cx + r * 0.36, cy + r * 0.34], fill=(255, 255, 255))
    elif kind in ("skull", "💀"):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(242, 242, 246), outline=ink, width=w)
        for s in (-1, 1):
            draw.ellipse([cx + s * r * 0.32 - r * 0.18, cy - r * 0.24, cx + s * r * 0.32 + r * 0.18, cy + r * 0.08], fill=ink)
        draw.rectangle([cx - r * 0.28, cy + r * 0.24, cx + r * 0.28, cy + r * 0.52], fill=ink)
    elif kind in ("shock", "😱"):
        for s in (-1, 1):
            draw.ellipse([cx + s * r * 0.32 - r * 0.16, cy - r * 0.30, cx + s * r * 0.32 + r * 0.16, cy], fill=(255, 255, 255), outline=ink, width=w)
            draw.ellipse([cx + s * r * 0.32 - r * 0.06, cy - r * 0.20, cx + s * r * 0.32 + r * 0.06, cy - r * 0.08], fill=ink)
        draw.ellipse([cx - r * 0.22, cy + r * 0.10, cx + r * 0.22, cy + r * 0.56], fill=(95, 24, 28), outline=ink, width=w)
    else:
        for s in (-1, 1):
            draw.ellipse([cx + s * r * 0.30 - r * 0.10, cy - r * 0.24, cx + s * r * 0.30 + r * 0.10, cy - r * 0.04], fill=ink)
        draw.arc([cx - r * 0.36, cy - r * 0.05, cx + r * 0.36, cy + r * 0.46], 15, 165, fill=ink, width=w)


def _draw_sky_backdrop(draw, x, y, w, h, view: str, ink):
    """Draw outdoor sky & horizon without window mullions (for open-air venues & window panes)."""
    views = {
        "sunny_trees": ((222, 238, 242), (242, 248, 236), (176, 198, 166)),
        "sunset_city": ((248, 186, 146), (255, 222, 168), (168, 128, 148)),
        "rainy_street": ((176, 194, 206), (206, 218, 224), (124, 142, 154)),
        "night_lights": ((32, 46, 76), (56, 74, 112), (22, 30, 52)),
        "coastal_sky": ((166, 218, 244), (218, 242, 248), (112, 182, 206)),
        "cherry_blossoms": ((214, 234, 248), (248, 232, 238), (238, 174, 196)),
    }
    sky_t, sky_b, hill = views.get(view, views["sunny_trees"])
    draw.rectangle([x, y, x + w, y + h], fill=sky_t)
    draw.rectangle([x, y + int(h * 0.58), x + w, y + h], fill=sky_b)
    if view in ("sunset_city", "night_lights"):
        for bx, bw, bh in [(0.06, 0.18, 0.36), (0.28, 0.22, 0.50), (0.55, 0.16, 0.32), (0.74, 0.22, 0.44)]:
            bx0, by0 = x + int(w * bx), y + int(h * (1 - bh))
            draw.rectangle([bx0, by0, bx0 + int(w * bw), y + h], fill=hill)
            if view == "night_lights":
                for wy in range(3):
                    draw.rectangle([bx0 + 18, by0 + 20 + wy * 40, bx0 + 44, by0 + 38 + wy * 40], fill=(255, 226, 126))
    else:
        for tx, tr in [(0.14, 0.22), (0.42, 0.26), (0.72, 0.24), (0.90, 0.18)]:
            cx, cy, rad = x + int(w * tx), y + int(h * 0.86), int(w * tr)
            draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=hill)
    if view == "rainy_street":
        for rx in range(x + 30, x + w, 54):
            draw.line([(rx, y + 20), (rx - 28, y + h - 20)], fill=(224, 236, 244), width=3)


def _draw_panoramic_window(draw, x, y, w, h, view: str, ink):
    _draw_sky_backdrop(draw, x, y, w, h, view, ink)
    frame_c = (242, 234, 222)
    draw.rectangle([x, y, x + w, y + h], outline=frame_c, width=22)
    draw.line([(x + w // 2, y), (x + w // 2, y + h)], fill=frame_c, width=18)
    draw.line([(x, y + int(h * 0.38)), (x + w, y + int(h * 0.38))], fill=frame_c, width=16)
    draw.line([(x, y + int(h * 0.72)), (x + w, y + int(h * 0.72))], fill=frame_c, width=16)
    draw.rectangle([x - 18, y + h - 8, x + w + 18, y + h + 20], fill=(226, 212, 196), outline=mix_rgb(ink, frame_c, 0.55), width=4)


def _draw_table_prop(draw, prop: str, cx: int, ty: int, ink):
    w = 6
    if prop == "none_clean":
        return
    if prop == "vase_flower":
        draw.rounded_rectangle([cx - 26, ty - 78, cx + 26, ty], radius=14, fill=(102, 152, 166), outline=ink, width=w)
        draw.line([(cx, ty - 78), (cx - 12, ty - 132)], fill=(68, 128, 72), width=w)
        draw.line([(cx, ty - 78), (cx + 16, ty - 124)], fill=(68, 128, 72), width=w)
        draw.ellipse([cx - 32, ty - 154, cx + 6, ty - 116], fill=(238, 102, 114), outline=ink, width=w)
        draw.ellipse([cx - 2, ty - 144, cx + 34, ty - 108], fill=(252, 206, 82), outline=ink, width=w)
    elif prop == "candle_jar":
        draw.rounded_rectangle([cx - 24, ty - 62, cx + 24, ty], radius=8, fill=(246, 236, 210), outline=ink, width=w)
        draw.ellipse([cx - 12, ty - 96, cx + 12, ty - 64], fill=(255, 192, 54), outline=ink, width=4)
    elif prop == "laptop_open":
        draw.rectangle([cx - 64, ty - 84, cx + 64, ty - 10], fill=(184, 194, 206), outline=ink, width=w)
        draw.rectangle([cx - 78, ty - 12, cx + 78, ty + 2], fill=(138, 148, 162), outline=ink, width=w)
    elif prop == "cake_plate":
        draw.ellipse([cx - 66, ty - 14, cx + 66, ty + 10], fill=(248, 246, 242), outline=ink, width=w)
        draw.polygon([(cx - 42, ty - 6), (cx + 42, ty - 6), (cx + 32, ty - 64), (cx - 32, ty - 64)], fill=(244, 186, 196), outline=ink)
        draw.ellipse([cx - 12, ty - 78, cx + 12, ty - 54], fill=(224, 58, 66), outline=ink, width=4)
    elif prop == "menu_stand":
        draw.polygon([(cx - 32, ty), (cx + 32, ty), (cx + 22, ty - 92), (cx - 22, ty - 92)], fill=(246, 240, 224), outline=ink)
        draw.line([(cx - 32, ty), (cx + 32, ty), (cx + 22, ty - 92), (cx - 22, ty - 92), (cx - 32, ty)], fill=ink, width=w)
    elif prop == "potted_succulent":
        draw.polygon([(cx - 30, ty - 48), (cx + 30, ty - 48), (cx + 22, ty), (cx - 22, ty)], fill=(208, 118, 76), outline=ink)
        for dx, dy in [(-18, -62), (0, -76), (18, -62)]:
            draw.ellipse([cx + dx - 18, ty + dy - 18, cx + dx + 18, ty + dy + 18], fill=(92, 158, 96), outline=ink, width=4)
    elif prop == "teapot_set":
        draw.ellipse([cx - 42, ty - 68, cx + 32, ty], fill=(238, 232, 218), outline=ink, width=w)
        draw.arc([cx + 22, ty - 52, cx + 52, ty - 16], -90, 90, fill=ink, width=w)
        draw.ellipse([cx - 16, ty - 80, cx + 8, ty - 62], fill=(214, 92, 72), outline=ink, width=4)
    elif prop == "lamp_small":
        draw.rectangle([cx - 12, ty - 54, cx + 12, ty], fill=(96, 86, 78), outline=ink, width=w)
        draw.polygon([(cx - 46, ty - 48), (cx + 46, ty - 48), (cx + 30, ty - 114), (cx - 30, ty - 114)], fill=(252, 226, 152), outline=ink)
    elif prop == "stack_books":
        for i, col in enumerate([(192, 78, 72), (68, 122, 156), (222, 174, 72)]):
            draw.rectangle([cx - 56 + i * 4, ty - (i + 1) * 24, cx + 56 - i * 4, ty - i * 24], fill=col, outline=ink, width=w)
    else:  # napkin box / condiment / clean tabletop prop
        draw.rounded_rectangle([cx - 34, ty - 56, cx + 34, ty], radius=8, fill=(234, 218, 192), outline=ink, width=w)
        draw.rectangle([cx - 14, ty - 74, cx + 14, ty - 56], fill=(252, 250, 246), outline=ink, width=4)


def build_wide_stage(venue: str, pal: dict, window_view: str, wall_finish: str, table_prop: str) -> tuple[Image.Image, dict]:
    """Build 2600x1920 panoramic stage with two seated character positions across a shared table/venue."""
    img = Image.new("RGB", (STAGE_W, STAGE_H), hex_rgb(pal["wall"]))
    draw = ImageDraw.Draw(img)
    ink = hex_rgb(pal["ink"])
    wall = hex_rgb(pal["wall"])
    wall_sh = hex_rgb(pal["wall_sh"])
    floor = hex_rgb(pal["floor"])
    floor_d = hex_rgb(pal["floor_d"])
    wood = hex_rgb(pal["wood"])
    table_c = hex_rgb(pal["table"])
    chair_c = hex_rgb(pal["chair"])

    # Vertical offset keeps seated characters centered around STAGE_H/2 (1350)
    oy = 390
    floor_y = 1410 + oy

    # Wall finishes
    if wall_finish == "oak_wainscot":
        draw.rectangle([0, 960 + oy, STAGE_W, floor_y], fill=wall_sh)
        for sx in range(0, STAGE_W, 130):
            draw.line([(sx, 960 + oy), (sx, floor_y)], fill=mix_rgb(wall_sh, ink, 0.16), width=4)
        draw.rectangle([0, 946 + oy, STAGE_W, 966 + oy], fill=mix_rgb(wall, (255, 255, 255), 0.25), outline=ink, width=4)
    elif wall_finish == "brick_loft":
        for r_i, y0 in enumerate(range(0, floor_y, 72)):
            off = 64 if r_i % 2 else 0
            for c_i, x0 in enumerate(range(-64, STAGE_W + 64, 148)):
                if (r_i * 5 + c_i * 11) % 4 == 0:
                    draw.rectangle([x0 + off, y0 + 4, x0 + off + 136, y0 + 64], fill=wall_sh)
    elif wall_finish == "vertical_slats":
        for sx in range(0, STAGE_W, 74):
            draw.rectangle([sx, 0, sx + 22, floor_y], fill=mix_rgb(wall, wall_sh, 0.55))
    elif wall_finish == "vintage_stripe":
        for sx in range(0, STAGE_W, 150):
            draw.rectangle([sx, 0, sx + 75, floor_y], fill=mix_rgb(wall, wall_sh, 0.35))
    elif wall_finish == "pastel_tiles":
        for sy in range(0, floor_y, 110):
            draw.line([(0, sy), (STAGE_W, sy)], fill=mix_rgb(wall, (255, 255, 255), 0.22), width=3)
        for sx in range(0, STAGE_W, 110):
            draw.line([(sx, 0), (sx, floor_y)], fill=mix_rgb(wall, (255, 255, 255), 0.22), width=3)

    # Subtle warm upper-wall ambient glow
    hi_wall = mix_rgb(wall, (255, 255, 255), 0.14)
    for bi in range(12):
        bh = int(floor_y * 0.38) // 12
        draw.rectangle([0, bi * bh, STAGE_W, (bi + 1) * bh], fill=mix_rgb(hi_wall, wall, bi / 12.0))

    # Venue-specific iconic backgrounds (32 distinct locations!)
    if venue in ("park_bench", "rooftop_terrace"):
        _draw_sky_backdrop(draw, 0, 0, STAGE_W, floor_y, window_view, ink)
        if venue == "rooftop_terrace":
            draw.line([(0, floor_y - 260), (STAGE_W, floor_y - 260)], fill=ink, width=10)
            for rx in range(60, STAGE_W, 130):
                draw.line([(rx, floor_y - 260), (rx, floor_y)], fill=ink, width=6)
            # Warm fairy string lights across rooftop
            draw.line([(0, 260 + oy), (900, 340 + oy), (1800, 310 + oy), (STAGE_W, 240 + oy)], fill=ink, width=5)
            for lx, ly in [(450, 300), (900, 340), (1350, 325), (1800, 310), (2250, 275)]:
                draw.ellipse([lx - 22, ly + oy - 22, lx + 22, ly + oy + 22], fill=(255, 232, 132), outline=ink, width=4)
        else:
            # Park lamp post + leafy bushes along park path
            for px in (420, 2280):
                draw.line([(px, floor_y), (px, 340 + oy)], fill=(54, 62, 58), width=16)
                draw.ellipse([px - 42, 300 + oy, px + 42, 384 + oy], fill=(255, 242, 178), outline=ink, width=6)
            for bx in range(120, STAGE_W, 380):
                draw.ellipse([bx - 160, floor_y - 190, bx + 160, floor_y + 60], fill=(98, 152, 92), outline=ink, width=5)

    elif venue == "sushi_izakaya":
        # Japanese izakaya: wooden lattice shoji screen, indigo noren curtains & glowing red lanterns
        draw.rectangle([760, 300 + oy, 1940, 1080 + oy], fill=(246, 236, 214), outline=wood, width=18)
        for gx in range(920, 1940, 160):
            draw.line([(gx, 300 + oy), (gx, 1080 + oy)], fill=wood, width=8)
        for gy in range(440 + oy, 1080 + oy, 150):
            draw.line([(760, gy), (1940, gy)], fill=wood, width=8)
        # Indigo noren cloth flaps along top
        for nx in range(380, 2320, 390):
            draw.rectangle([nx, 160 + oy, nx + 340, 440 + oy], fill=(38, 62, 104), outline=ink, width=6)
            draw.ellipse([nx + 115, 245 + oy, nx + 225, 355 + oy], outline=(244, 236, 216), width=8)
        # Red glowing chochin lanterns
        for lx in (560, 1350, 2140):
            draw.line([(lx, 0), (lx, 460 + oy)], fill=ink, width=6)
            draw.ellipse([lx - 72, 460 + oy, lx + 72, 690 + oy], fill=(224, 62, 54), outline=ink, width=6)
            draw.rectangle([lx - 42, 444 + oy, lx + 42, 474 + oy], fill=ink)
            draw.rectangle([lx - 42, 676 + oy, lx + 42, 706 + oy], fill=ink)
            draw.line([(lx - 66, 540 + oy), (lx + 66, 540 + oy)], fill=(168, 36, 32), width=5)
            draw.line([(lx - 66, 610 + oy), (lx + 66, 610 + oy)], fill=(168, 36, 32), width=5)

    elif venue == "street_pho_stall":
        # Vietnamese street food stall: open street sky, corrugated awning, yellow-red signboard, sidewalk trees
        _draw_sky_backdrop(draw, 0, 0, STAGE_W, floor_y, window_view, ink)
        # Street shopfront facade behind
        draw.rectangle([280, 420 + oy, 2420, floor_y], fill=(238, 224, 188), outline=ink, width=8)
        # Classic bright yellow signboard with red border
        draw.rectangle([620, 250 + oy, 2080, 460 + oy], fill=(252, 212, 48), outline=(206, 38, 38), width=14)
        draw.line([(740, 355 + oy), (1960, 355 + oy)], fill=(206, 38, 38), width=18)
        # Striped tarp awning
        for i, ax in enumerate(range(260, 2440, 180)):
            col_a = (42, 118, 186) if i % 2 == 0 else (244, 242, 236)
            draw.polygon([(ax, 460 + oy), (ax + 180, 460 + oy), (ax + 160, 580 + oy), (ax - 20, 580 + oy)], fill=col_a, outline=ink)
        # Rolling shutter doorway + glass pho cabinet
        draw.rectangle([940, 620 + oy, 1760, floor_y], fill=(164, 174, 178), outline=ink, width=8)
        for sy in range(670 + oy, floor_y, 52):
            draw.line([(940, sy), (1760, sy)], fill=(122, 132, 138), width=4)

    elif venue == "beach_tiki_bar":
        # Tropical beach: turquoise ocean horizon, golden sand, swaying palm trees, thatched tiki roof
        draw.rectangle([0, 0, STAGE_W, 820 + oy], fill=(122, 208, 242))
        draw.ellipse([1860, 220 + oy, 2120, 480 + oy], fill=(255, 228, 108))
        draw.rectangle([0, 820 + oy, STAGE_W, 1150 + oy], fill=(38, 168, 192))
        for wy in (900, 1000, 1090):
            for wx in range(180, STAGE_W, 380):
                draw.arc([wx, wy + oy, wx + 140, wy + oy + 32], 190, 350, fill=(214, 246, 252), width=5)
        draw.rectangle([0, 1150 + oy, STAGE_W, floor_y], fill=(242, 212, 148))
        # Palm tree silhouettes left & right
        for px, lean in ((360, 1), (2340, -1)):
            draw.line([(px, floor_y), (px + lean * 90, 520 + oy)], fill=(124, 82, 48), width=36)
            for ang in (-140, -90, -40, 10, 45):
                rad = math.radians(ang)
                draw.line([(px + lean * 90, 520 + oy), (px + lean * 90 + math.cos(rad) * 260, 520 + oy + math.sin(rad) * 180)], fill=(62, 148, 72), width=26)
        # Thatched straw tiki roof overhead
        draw.polygon([(140, 240 + oy), (STAGE_W - 140, 240 + oy), (STAGE_W - 260, 10 + oy), (260, 10 + oy)], fill=(216, 174, 88), outline=ink)
        for tx in range(180, STAGE_W - 180, 95):
            draw.line([(tx, 160 + oy), (tx - 16, 265 + oy)], fill=(168, 126, 52), width=8)

    elif venue == "podcast_studio":
        # Modern neon podcast studio: dark acoustic foam grid, glowing ON AIR neon box, LED rim strips
        draw.rectangle([0, 0, STAGE_W, floor_y], fill=(28, 30, 46))
        for gx in range(180, STAGE_W - 180, 160):
            for gy in range(280 + oy, floor_y - 120, 160):
                draw.rounded_rectangle([gx, gy, gx + 132, gy + 132], radius=16, fill=(40, 44, 66), outline=(56, 62, 92), width=4)
        # Glowing cyan/magenta LED light bars
        draw.rounded_rectangle([240, 320 + oy, 272, 1060 + oy], radius=14, fill=(64, 242, 232))
        draw.rounded_rectangle([2428, 320 + oy, 2460, 1060 + oy], radius=14, fill=(255, 72, 152))
        # Glowing ON AIR studio sign
        draw.rounded_rectangle([1070, 380 + oy, 1630, 540 + oy], radius=24, fill=(44, 16, 28), outline=(255, 64, 92), width=10)
        draw.ellipse([1130, 430 + oy, 1190, 490 + oy], fill=(255, 64, 92))
        draw.line([(1230, 460 + oy), (1570, 460 + oy)], fill=(255, 224, 232), width=16)

    elif venue == "cinema_lounge":
        # Velvet red cinema lobby with illuminated movie poster lightboxes & golden marquee bulbs
        draw.rectangle([0, 0, STAGE_W, floor_y], fill=(92, 24, 34))
        for sx in range(0, STAGE_W, 140):
            draw.rectangle([sx, 0, sx + 56, floor_y], fill=(74, 18, 28))
        for px, pcol in ((460, (242, 184, 68)), (1130, (68, 174, 206)), (1800, (238, 102, 118))):
            draw.rectangle([px, 340 + oy, px + 440, 980 + oy], fill=(246, 238, 220), outline=(232, 184, 72), width=14)
            draw.rectangle([px + 28, 368 + oy, px + 412, 860 + oy], fill=pcol, outline=ink, width=5)
            draw.ellipse([px + 120, 460 + oy, px + 320, 660 + oy], fill=(252, 246, 232))
            for bx in range(px + 20, px + 430, 68):
                draw.ellipse([bx - 10, 326 + oy, bx + 10, 346 + oy], fill=(255, 242, 156))

    elif venue == "arcade_game_bar":
        # Retro neon arcade with 3 glowing game cabinets & synthwave grid
        draw.rectangle([0, 0, STAGE_W, floor_y], fill=(24, 20, 46))
        for gx in range(0, STAGE_W, 180):
            draw.line([(gx, 0), (gx, floor_y)], fill=(54, 38, 96), width=3)
        for gy in range(0, floor_y, 180):
            draw.line([(0, gy), (STAGE_W, gy)], fill=(54, 38, 96), width=3)
        for ax, acol, scol in ((340, (238, 64, 128), (74, 238, 242)), (1120, (74, 134, 242), (255, 214, 74)), (1900, (92, 212, 118), (255, 112, 168))):
            draw.rounded_rectangle([ax, 380 + oy, ax + 440, floor_y], radius=24, fill=acol, outline=ink, width=8)
            draw.rectangle([ax + 44, 420 + oy, ax + 396, 510 + oy], fill=(255, 236, 98), outline=ink, width=6)
            draw.rectangle([ax + 52, 550 + oy, ax + 388, 860 + oy], fill=(22, 28, 42), outline=scol, width=8)
            draw.ellipse([ax + 150, 640 + oy, ax + 290, 780 + oy], fill=scol)

    elif venue == "art_gallery_cafe":
        # Minimalist white museum gallery with spotlight cones & dramatic modernist paintings
        draw.rectangle([0, 0, STAGE_W, floor_y], fill=(242, 238, 230))
        # Soft spotlight beams from ceiling track
        for lx in (620, 1350, 2080):
            draw.polygon([(lx - 40, 120 + oy), (lx + 40, 120 + oy), (lx + 260, floor_y), (lx - 260, floor_y)], fill=(252, 249, 238))
            draw.rectangle([lx - 32, 95 + oy, lx + 32, 145 + oy], fill=(38, 40, 44), outline=ink, width=5)
        # Oversized museum canvases
        draw.rectangle([880, 320 + oy, 1820, 960 + oy], fill=(252, 250, 246), outline=(196, 158, 72), width=16)
        draw.ellipse([1040, 420 + oy, 1420, 800 + oy], fill=(218, 76, 62))
        draw.rectangle([1360, 500 + oy, 1680, 840 + oy], fill=(42, 86, 138))
        draw.line([(980, 840 + oy), (1720, 440 + oy)], fill=(24, 24, 28), width=14)

    elif venue == "train_dining_car":
        # Classic wood-paneled dining car with rounded scenic windows & burgundy curtains
        draw.rectangle([0, 0, STAGE_W, floor_y], fill=(116, 72, 46))
        for wx in (260, 1010, 1760):
            draw.rounded_rectangle([wx, 310 + oy, wx + 680, 980 + oy], radius=90, fill=(176, 222, 246), outline=(218, 176, 86), width=16)
            # Passing hills inside window
            draw.pieslice([wx + 16, 640 + oy, wx + 664, 1240 + oy], 180, 360, fill=(104, 162, 108))
            # Curtain swoop
            draw.polygon([(wx, 310 + oy), (wx + 150, 310 + oy), (wx + 70, 960 + oy), (wx, 960 + oy)], fill=(154, 42, 52), outline=ink)
            draw.polygon([(wx + 680, 310 + oy), (wx + 530, 310 + oy), (wx + 610, 960 + oy), (wx + 680, 960 + oy)], fill=(154, 42, 52), outline=ink)

    elif venue == "airplane_cabin":
        # Business-class aircraft cabin: curved cream panels, overhead bins, 3 oval cloud windows
        draw.rectangle([0, 0, STAGE_W, floor_y], fill=(232, 236, 242))
        draw.rounded_rectangle([60, 60 + oy, STAGE_W - 60, 290 + oy], radius=64, fill=(208, 216, 228), outline=ink, width=6)
        for wx in (540, 1350, 2160):
            draw.rounded_rectangle([wx - 150, 400 + oy, wx + 150, 880 + oy], radius=140, fill=(134, 198, 242), outline=(176, 186, 200), width=22)
            draw.ellipse([wx - 110, 680 + oy, wx + 40, 780 + oy], fill=(252, 254, 255))
            draw.ellipse([wx - 20, 640 + oy, wx + 120, 760 + oy], fill=(252, 254, 255))
            draw.rounded_rectangle([wx - 150, 400 + oy, wx + 150, 880 + oy], radius=140, outline=ink, width=6)

    elif venue == "luxury_hotel_lobby":
        # 5-star hotel lobby: tall marble columns, arched golden doorway, crystal chandelier
        draw.rectangle([0, 0, STAGE_W, floor_y], fill=(238, 228, 212))
        draw.rounded_rectangle([880, 240 + oy, 1820, floor_y + 120], radius=450, fill=(218, 204, 182), outline=(212, 168, 72), width=14)
        for cx_p in (420, 2280):
            draw.rectangle([cx_p - 120, 0, cx_p + 120, floor_y], fill=(248, 244, 236), outline=ink, width=6)
            draw.rectangle([cx_p - 150, 180 + oy, cx_p + 150, 250 + oy], fill=(216, 174, 78), outline=ink, width=6)
        # Crystal chandelier
        draw.line([(1350, 0), (1350, 280 + oy)], fill=(198, 156, 62), width=10)
        draw.arc([1080, 220 + oy, 1620, 420 + oy], 0, 180, fill=(216, 174, 78), width=12)
        for bx in range(1120, 1620, 115):
            draw.ellipse([bx - 18, 340 + oy, bx + 18, 396 + oy], fill=(255, 244, 186), outline=ink, width=4)

    elif venue == "coworking_loft":
        # Industrial glass loft with black steel mullions, whiteboard + colorful sticky notes
        _draw_sky_backdrop(draw, 1180, 240 + oy, 1260, 860, window_view, ink)
        draw.rectangle([1180, 240 + oy, 2440, 1100 + oy], outline=(36, 40, 48), width=18)
        for gx in (1600, 2020):
            draw.line([(gx, 240 + oy), (gx, 1100 + oy)], fill=(36, 40, 48), width=12)
        draw.line([(1180, 670 + oy), (2440, 670 + oy)], fill=(36, 40, 48), width=12)
        # Whiteboard with sticky notes on left wall
        draw.rectangle([220, 340 + oy, 1040, 920 + oy], fill=(250, 252, 254), outline=(74, 82, 92), width=12)
        for sx, sy, sc in [(290, 420, (255, 232, 102)), (430, 440, (255, 148, 168)), (580, 410, (124, 228, 246)), (360, 580, (164, 236, 152)), (520, 590, (255, 194, 112))]:
            draw.rectangle([sx, sy + oy, sx + 110, sy + oy + 100], fill=sc, outline=ink, width=4)

    elif venue == "vintage_vinyl_shop":
        # Warm wood vinyl record bar with rows of colorful LP sleeves & retro turntable speakers
        draw.rectangle([0, 0, STAGE_W, floor_y], fill=(122, 78, 52))
        for row_y in (320, 640):
            draw.rectangle([260, row_y + oy + 230, 2440, row_y + oy + 260], fill=(82, 48, 32), outline=ink, width=6)
            sleeve_cols = [(232, 92, 74), (68, 154, 178), (246, 198, 72), (146, 98, 184), (92, 172, 118), (238, 142, 72), (62, 78, 122)]
            for i, sx in enumerate(range(320, 2240, 290)):
                sc = sleeve_cols[(i + row_y) % len(sleeve_cols)]
                draw.rectangle([sx, row_y + oy, sx + 220, row_y + oy + 230], fill=sc, outline=ink, width=6)
                draw.ellipse([sx + 135, row_y + oy + 25, sx + 265, row_y + oy + 155], fill=(28, 28, 32), outline=ink, width=5)
                draw.ellipse([sx + 182, row_y + oy + 72, sx + 218, row_y + oy + 108], fill=(242, 198, 74))

    elif venue == "botanical_greenhouse":
        # Sunlit glass conservatory with arched white ironwork & hanging tropical ferns
        _draw_sky_backdrop(draw, 0, 0, STAGE_W, floor_y, "sunny_trees", ink)
        for ax in range(0, STAGE_W + 1, 540):
            draw.line([(ax, 0), (ax, floor_y)], fill=(248, 250, 246), width=18)
        draw.arc([140, 80 + oy, 2560, 1280 + oy], 180, 360, fill=(248, 250, 246), width=20)
        draw.line([(0, 640 + oy), (STAGE_W, 640 + oy)], fill=(248, 250, 246), width=14)
        # Lush hanging planters
        for px in (460, 1050, 1650, 2240):
            draw.line([(px, 0), (px, 380 + oy)], fill=ink, width=5)
            draw.pieslice([px - 72, 340 + oy, px + 72, 460 + oy], 0, 180, fill=(214, 118, 74), outline=ink, width=6)
            for dx, dy in [(-68, 420), (-26, 460), (26, 470), (68, 425)]:
                draw.ellipse([px + dx - 44, dy + oy - 28, px + dx + 44, dy + oy + 28], fill=(64, 148, 78), outline=ink, width=5)

    elif venue == "camping_glamping":
        # Scenic mountain glamping: warm dusk sky, pine silhouettes, cream bell tent & fairy lights
        _draw_sky_backdrop(draw, 0, 0, STAGE_W, floor_y, "sunset_city", ink)
        draw.polygon([(0, floor_y), (620, 480 + oy), (1240, floor_y)], fill=(78, 98, 94), outline=ink)
        draw.polygon([(1280, floor_y), (2060, 420 + oy), (STAGE_W, floor_y)], fill=(64, 84, 82), outline=ink)
        # Cream glamping canvas bell tent behind table
        draw.polygon([(860, floor_y), (1350, 360 + oy), (1840, floor_y)], fill=(246, 236, 212), outline=ink)
        draw.line([(860, floor_y), (1350, 360 + oy), (1840, floor_y)], fill=ink, width=8)
        draw.polygon([(1210, floor_y), (1350, 680 + oy), (1490, floor_y)], fill=(96, 68, 52), outline=ink)
        # Camp string lights
        draw.line([(0, 320 + oy), (1350, 360 + oy), (STAGE_W, 300 + oy)], fill=ink, width=5)
        for lx in range(280, STAGE_W - 200, 320):
            draw.ellipse([lx - 20, 330 + oy, lx + 20, 370 + oy], fill=(255, 228, 120), outline=ink, width=4)

    elif venue == "gym_juice_bar":
        # Bright modern gym smoothie bar: huge wall mirror, colorful menu board, fruit jars
        draw.rectangle([220, 300 + oy, 1520, 1080 + oy], fill=(204, 232, 244), outline=(44, 50, 58), width=14)
        draw.line([(360, 420 + oy), (620, 680 + oy)], fill=(255, 255, 255), width=22)
        draw.line([(480, 420 + oy), (680, 620 + oy)], fill=(255, 255, 255), width=10)
        draw.rectangle([1680, 320 + oy, 2460, 860 + oy], fill=(32, 38, 42), outline=(146, 232, 86), width=12)
        for ry, rcol in enumerate([(146, 232, 86), (255, 198, 66), (255, 108, 118), (94, 224, 242)]):
            draw.rounded_rectangle([1760, 400 + oy + ry * 105, 2360, 452 + oy + ry * 105], radius=14, fill=rcol)

    elif venue == "boardgame_cafe":
        # Cheerful boardgame cafe: tall grid shelf packed with colorful game boxes & bright pendant lamps
        draw.rectangle([380, 260 + oy, 2320, floor_y], fill=wood, outline=ink, width=10)
        box_cols = [(238, 86, 74), (66, 154, 214), (252, 206, 62), (96, 186, 112), (168, 102, 204), (242, 138, 64)]
        for row_i, gy in enumerate(range(310 + oy, floor_y - 160, 220)):
            draw.rectangle([410, gy + 180, 2290, gy + 206], fill=mix_rgb(wood, ink, 0.25), outline=ink, width=4)
            for col_i, gx in enumerate(range(440, 2180, 260)):
                bc = box_cols[(row_i * 3 + col_i) % len(box_cols)]
                draw.rounded_rectangle([gx, gy + 20, gx + 225, gy + 180], radius=10, fill=bc, outline=ink, width=5)
                draw.ellipse([gx + 75, gy + 62, gx + 150, gy + 137], fill=(255, 252, 244), outline=ink, width=4)

    elif venue == "korean_bbq":
        # Korean BBQ house: slatted warm timber wall, glowing signage & iconic silver exhaust chimney over center table!
        for sx in range(0, STAGE_W, 96):
            draw.rectangle([sx, 0, sx + 56, floor_y], fill=mix_rgb(wood, wall, 0.42), outline=ink, width=3)
        # Neon red/amber signage left & right
        draw.rounded_rectangle([280, 380 + oy, 820, 620 + oy], radius=24, fill=(44, 22, 24), outline=(255, 118, 64), width=10)
        draw.rounded_rectangle([1880, 380 + oy, 2420, 620 + oy], radius=24, fill=(44, 22, 24), outline=(255, 204, 74), width=10)
        # Iconic metallic BBQ exhaust hood dropping down toward center table
        draw.rectangle([1295, 0, 1405, 810 + oy], fill=(176, 184, 194), outline=ink, width=7)
        draw.polygon([(1210, 910 + oy), (1490, 910 + oy), (1405, 800 + oy), (1295, 800 + oy)], fill=(198, 206, 216), outline=ink)
        draw.line([(1210, 910 + oy), (1490, 910 + oy), (1405, 800 + oy), (1295, 800 + oy), (1210, 910 + oy)], fill=ink, width=7)

    elif venue == "paris_sidewalk":
        # Parisian sidewalk bistro: cream limestone facade, arched cafe door, red-white striped awning & vintage streetlamp
        _draw_sky_backdrop(draw, 0, 0, STAGE_W, floor_y, window_view, ink)
        draw.rectangle([260, 200 + oy, 2440, floor_y], fill=(242, 232, 212), outline=ink, width=8)
        draw.rounded_rectangle([940, 440 + oy, 1760, floor_y + 80], radius=360, fill=(58, 78, 96), outline=(218, 176, 86), width=14)
        # Classic red-and-cream striped French cafe awning
        for i, ax in enumerate(range(240, 2460, 185)):
            col_a = (198, 48, 56) if i % 2 == 0 else (250, 244, 232)
            draw.polygon([(ax, 300 + oy), (ax + 185, 300 + oy), (ax + 165, 490 + oy), (ax - 20, 490 + oy)], fill=col_a, outline=ink)
            draw.pieslice([ax - 20, 450 + oy, ax + 165, 530 + oy], 0, 180, fill=col_a, outline=ink, width=5)

    elif venue == "night_market_food":
        # Bustling Asian night market: twilight sky, festive silk lanterns, glowing vendor stalls behind
        draw.rectangle([0, 0, STAGE_W, floor_y], fill=(32, 28, 56))
        draw.rectangle([0, 620 + oy, STAGE_W, floor_y], fill=(64, 42, 74))
        for sx, scol in ((260, (226, 78, 68)), (990, (242, 168, 56)), (1720, (58, 162, 152))):
            draw.rectangle([sx, 600 + oy, sx + 660, floor_y], fill=(46, 36, 54), outline=ink, width=7)
            draw.polygon([(sx - 30, 620 + oy), (sx + 690, 620 + oy), (sx + 640, 480 + oy), (sx + 20, 480 + oy)], fill=scol, outline=ink)
            draw.rectangle([sx + 60, 680 + oy, sx + 600, 960 + oy], fill=(252, 224, 146), outline=ink, width=6)
        # Colorful hanging silk lanterns across top
        lcols = [(242, 74, 74), (255, 206, 56), (72, 208, 178), (246, 118, 168), (255, 142, 62)]
        draw.line([(0, 250 + oy), (1350, 340 + oy), (STAGE_W, 250 + oy)], fill=ink, width=6)
        for i, lx in enumerate(range(240, STAGE_W - 180, 320)):
            ly = 280 + oy + int(math.sin((i / 7.0) * math.pi) * 60)
            draw.ellipse([lx - 54, ly, lx + 54, ly + 132], fill=lcols[i % len(lcols)], outline=ink, width=6)

    elif venue == "law_firm_meeting":
        # High-rise executive / law firm boardroom: panoramic skyscraper window + dark mahogany bookcases
        _draw_sky_backdrop(draw, 680, 220 + oy, 1340, 920, "sunset_city", ink)
        draw.rectangle([680, 220 + oy, 2020, 1140 + oy], outline=(42, 34, 30), width=18)
        draw.line([(1126, 220 + oy), (1126, 1140 + oy)], fill=(42, 34, 30), width=12)
        draw.line([(1573, 220 + oy), (1573, 1140 + oy)], fill=(42, 34, 30), width=12)
        # Mahogany law bookshelves flanking both sides
        for bx in (140, 2100):
            draw.rectangle([bx, 220 + oy, bx + 460, floor_y], fill=(78, 44, 32), outline=ink, width=8)
            for ry in range(320 + oy, floor_y - 120, 180):
                draw.rectangle([bx + 24, ry + 130, bx + 436, ry + 154], fill=(56, 30, 22))
                for k, bcol in enumerate([(138, 42, 46), (44, 78, 56), (48, 66, 108), (168, 128, 58)]):
                    draw.rectangle([bx + 36 + k * 96, ry + 26, bx + 118 + k * 96, ry + 130], fill=bcol, outline=ink, width=4)

    else:
        _draw_panoramic_window(draw, 890, 290 + oy, 920, 820, window_view, ink)
        for fx in (260, 2040):
            draw.rectangle([fx, 430 + oy, fx + 340, 820 + oy], fill=wood, outline=ink, width=6)
            draw.rectangle([fx + 22, 452 + oy, fx + 318, 798 + oy], fill=(244, 232, 214), outline=ink, width=4)
            draw.polygon([(fx + 34, 780 + oy), (fx + 190, 520 + oy), (fx + 306, 780 + oy)], fill=wall_sh)
            draw.ellipse([fx + 64, 490 + oy, fx + 190, 616 + oy], fill=mix_rgb(wall, (255, 224, 158), 0.45))
        if venue in ("bar_counter", "bakery_counter", "diner_retro"):
            for px in (700, 1350, 2000):
                draw.line([(px, 0), (px, 210 + oy)], fill=ink, width=6)
                draw.pieslice([px - 68, 190 + oy, px + 68, 285 + oy], 180, 360, fill=wood, outline=ink, width=6)
                draw.ellipse([px - 22, 232 + oy, px + 22, 258 + oy], fill=(255, 242, 182))

    # Baseboard & wooden floor
    draw.rectangle([0, floor_y - 24, STAGE_W, floor_y], fill=mix_rgb(wood, (255, 255, 255), 0.16), outline=ink, width=4)
    draw.rectangle([0, floor_y, STAGE_W, STAGE_H], fill=floor)
    for y_p in range(floor_y + 52, STAGE_H, 62):
        draw.line([(0, y_p), (STAGE_W, y_p)], fill=floor_d, width=4)

    # Center shared table / desk / counter (Video 3 round table at center between both chairs!)
    cx_mid = STAGE_W // 2
    table_y = 1135 + oy
    rect_table_venues = {
        "office_interview", "library_table", "clinic_desk", "bar_counter", "bakery_counter",
        "sushi_izakaya", "street_pho_stall", "podcast_studio", "coworking_loft",
        "gym_juice_bar", "boardgame_cafe", "korean_bbq", "law_firm_meeting", "beach_tiki_bar",
    }
    if venue in rect_table_venues:
        draw.rounded_rectangle([cx_mid - 370, table_y, cx_mid + 370, table_y + 42], radius=14, fill=table_c, outline=ink, width=6)
        draw.rectangle([cx_mid - 310, table_y + 42, cx_mid + 310, floor_y + 140], fill=wood, outline=ink, width=6)
        if venue == "korean_bbq":
            # Built-in glowing grill grate right in the center of the table
            draw.ellipse([cx_mid - 155, table_y - 10, cx_mid + 155, table_y + 34], fill=(46, 48, 54), outline=ink, width=6)
            draw.ellipse([cx_mid - 115, table_y - 2, cx_mid + 115, table_y + 24], fill=(238, 104, 48))
        elif venue == "podcast_studio":
            # Twin broadcast microphones on the studio table
            for mx in (cx_mid - 210, cx_mid + 210):
                draw.line([(mx, table_y), (mx, table_y - 95)], fill=(42, 46, 56), width=10)
                draw.rounded_rectangle([mx - 22, table_y - 145, mx + 22, table_y - 88], radius=16, fill=(36, 40, 48), outline=(64, 242, 232), width=4)
    else:
        # Round café/bistro table (Video 3 signature!)
        draw.rectangle([cx_mid - 26, table_y + 40, cx_mid + 26, floor_y + 130], fill=chair_c, outline=ink, width=6)
        draw.ellipse([cx_mid - 140, floor_y + 100, cx_mid + 140, floor_y + 158], fill=chair_c, outline=ink, width=6)
        draw.ellipse([cx_mid - 360, table_y - 34, cx_mid + 360, table_y + 72], fill=table_c, outline=ink, width=6)
        draw.arc([cx_mid - 360, table_y - 18, cx_mid + 360, table_y + 84], 10, 170, fill=mix_rgb(table_c, ink, 0.25), width=12)

    _draw_table_prop(draw, table_prop, cx_mid, table_y - 2, ink)

    # Left & Right wooden chairs (facing each other across the table)
    lx, rx = 790, 1910
    for ch_x, side in ((lx, -1), (rx, 1)):
        back_x = ch_x + side * 86
        # Chair back & legs
        draw.rounded_rectangle([back_x - 24, 1085 + oy, back_x + 24, 1345 + oy], radius=12, fill=chair_c, outline=ink, width=6)
        draw.rounded_rectangle([ch_x - 105, 1315 + oy, ch_x + 105, 1356 + oy], radius=10, fill=mix_rgb(chair_c, (255, 255, 255), 0.12), outline=ink, width=6)
        draw.rectangle([ch_x - 86, 1356 + oy, ch_x - 62, floor_y + 185], fill=chair_c, outline=ink, width=6)
        draw.rectangle([ch_x + 62, 1356 + oy, ch_x + 86, floor_y + 185], fill=chair_c, outline=ink, width=6)

    anchors = {"left_x": lx, "right_x": rx, "seat_y": 1315 + oy, "floor_y": floor_y + 185, "center_x": cx_mid}
    return img, anchors


def _draw_held_prop(draw, prop: str, hx: float, hy: float, ink, sw: int):
    if prop == "empty_hands":
        return
    if prop == "iced_cup_straw":
        pts = [(hx - 24, hy - 34), (hx + 24, hy - 34), (hx + 17, hy + 36), (hx - 17, hy + 36)]
        draw.polygon(pts, fill=(84, 182, 118), outline=ink)
        draw.line(pts + [pts[0]], fill=ink, width=sw)
        draw.rectangle([hx - 28, hy - 44, hx + 28, hy - 28], fill=(242, 132, 52), outline=ink, width=sw)
        draw.line([(hx + 6, hy - 68), (hx + 2, hy - 44)], fill=(238, 86, 74), width=sw)
    elif prop == "water_bottle":
        draw.rounded_rectangle([hx - 22, hy - 34, hx + 22, hy + 46], radius=12, fill=(138, 224, 142), outline=ink, width=sw)
        draw.rectangle([hx - 12, hy - 54, hx + 12, hy - 34], fill=(232, 246, 232), outline=ink, width=sw)
        draw.rectangle([hx - 14, hy - 64, hx + 14, hy - 52], fill=(64, 168, 92), outline=ink, width=4)
    elif prop == "smartphone":
        draw.rounded_rectangle([hx - 18, hy - 34, hx + 18, hy + 34], radius=7, fill=(44, 52, 64), outline=ink, width=sw)
        draw.rectangle([hx - 12, hy - 24, hx + 12, hy + 22], fill=(166, 214, 242))
    elif prop == "coffee_mug":
        draw.rounded_rectangle([hx - 24, hy - 22, hx + 24, hy + 28], radius=8, fill=(246, 240, 228), outline=ink, width=sw)
        draw.arc([hx + 16, hy - 14, hx + 38, hy + 16], -90, 90, fill=ink, width=sw)
    elif prop == "bubble_tea":
        pts = [(hx - 24, hy - 32), (hx + 24, hy - 32), (hx + 16, hy + 36), (hx - 16, hy + 36)]
        draw.polygon(pts, fill=(236, 198, 148), outline=ink)
        draw.line(pts + [pts[0]], fill=ink, width=sw)
        draw.line([(hx, hy - 64), (hx, hy - 32)], fill=(38, 36, 40), width=sw + 2)
    elif prop == "wine_glass":
        draw.pieslice([hx - 20, hy - 38, hx + 20, hy + 2], 0, 180, fill=(182, 42, 58), outline=ink, width=sw)
        draw.line([(hx, hy + 2), (hx, hy + 36)], fill=ink, width=sw)
        draw.line([(hx - 16, hy + 36), (hx + 16, hy + 36)], fill=ink, width=sw)
    elif prop == "menu_card" or prop == "clipboard":
        draw.rounded_rectangle([hx - 28, hy - 42, hx + 28, hy + 38], radius=6, fill=(240, 226, 198), outline=ink, width=sw)
        for ry in (-20, -4, 12):
            draw.line([(hx - 16, hy + ry), (hx + 16, hy + ry)], fill=ink, width=4)
    elif prop == "flower_single":
        draw.line([(hx, hy + 34), (hx, hy - 26)], fill=(66, 134, 72), width=sw)
        draw.ellipse([hx - 18, hy - 48, hx + 18, hy - 14], fill=(232, 64, 82), outline=ink, width=4)
    else:
        draw.rounded_rectangle([hx - 22, hy - 24, hx + 22, hy + 24], radius=8, fill=(228, 178, 92), outline=ink, width=sw)


def draw_stage_stickman(
    draw: ImageDraw.ImageDraw,
    cx: float,
    seat_y: float,
    facing: int,
    char_cfg: dict,
    pal: dict,
    emotion: str = "neutral",
    action: str = "sit_talk",
    action_u: float = 0.0,
    talking_phase: float = 0.0,
    blinking: bool = False,
    hand_prop: str = "iced_cup_straw",
):
    """Draw Video-3 signature minimalist grey-round-head stickman with full scripted physical actions."""
    ink = hex_rgb(pal["ink"])
    head_c = hex_rgb(pal["head"])
    head_sh = hex_rgb(pal["head_sh"])
    outfit = hex_rgb(char_cfg.get("outfit_color", "#5B246D"))
    hair = char_cfg.get("hair", "bun")
    sw = 10

    # Action offsets (including iconic stand_up and walk_out_right/walk_out_left punchline!)
    dx_move, dy_move = 0.0, 0.0
    standing = False
    walk_cycle = 0.0
    if action == "stand_up":
        standing = True
        dx_move = -facing * 75 * min(1.0, action_u * 2.0)
        dy_move = -85 * min(1.0, action_u * 2.0)
    elif action == "walk_out_right":
        standing = True
        dy_move = -85
        dx_move = 75 + 780 * action_u
        facing = 1
        walk_cycle = action_u * 14.0
    elif action == "walk_out_left":
        standing = True
        dy_move = -85
        dx_move = -75 - 780 * action_u
        facing = -1
        walk_cycle = action_u * 14.0
    elif action == "lean_forward":
        dx_move = facing * 28
        dy_move = 14
    elif action == "slump_chair":
        dy_move = 26

    px = cx + dx_move
    hip_y = seat_y - 12 + dy_move
    torso_top = hip_y - 240
    head_r = 96
    hx, hy = px + (facing * 12 if action == "lean_forward" else 0), torso_top - head_r + 12

    # Legs (seated or standing/walking!)
    if standing:
        sw_l = math.sin(walk_cycle) * 44
        draw.line([(px - 18, hip_y), (px - 22 + sw_l, hip_y + 285)], fill=ink, width=16)
        draw.line([(px + 18, hip_y), (px + 22 - sw_l, hip_y + 285)], fill=ink, width=16)
        draw.line([(px - 22 + sw_l, hip_y + 285), (px - 22 + sw_l + facing * 34, hip_y + 290)], fill=ink, width=16)
        draw.line([(px + 22 - sw_l, hip_y + 285), (px + 22 - sw_l + facing * 34, hip_y + 290)], fill=ink, width=16)
    else:
        kx = px + facing * 132
        ky = hip_y + 18
        fx = kx + facing * 38
        fy = hip_y + 260
        for off in (-18, 18):
            draw.line([(px + off * 0.4, hip_y), (kx + off * 0.5, ky), (fx + off * 0.4, fy)], fill=ink, width=16, joint="curve")
            draw.line([(fx + off * 0.4, fy), (fx + off * 0.4 + facing * 38, fy + 8)], fill=ink, width=16)

    # Hair bun behind head (Video 3 female character signature!)
    if hair == "bun":
        bx, by = hx - facing * (head_r + 10), hy + 6
        draw.ellipse([bx - 38, by - 44, bx + 38, by + 44], fill=head_c, outline=ink, width=sw)
    elif hair == "ponytail":
        bx, by = hx - facing * (head_r + 12), hy + 18
        draw.ellipse([bx - 34, by - 36, bx + 34, by + 72], fill=head_sh, outline=ink, width=sw)

    # Slender rounded torso/dress
    pts = [(px - 24, torso_top), (px + 24, torso_top), (px + 42, hip_y + 14), (px - 42, hip_y + 14)]
    draw.polygon(pts, fill=outfit, outline=ink)
    draw.line(pts + [pts[0]], fill=ink, width=sw)

    # Arms (expressive gesture + held drink/prop)
    sh_y = torso_top + 28
    # Prop-holding hand near chest
    prop_x, prop_y = px + facing * 56, sh_y + 115
    draw.line([(px - facing * 14, sh_y), (px - facing * 12, sh_y + 105), (prop_x, prop_y)], fill=ink, width=15, joint="curve")
    _draw_held_prop(draw, hand_prop, prop_x, prop_y - 10, ink, 6)

    # Talking / gesturing arm
    if action == "facepalm":
        draw.line([(px + facing * 14, sh_y), (px + facing * 94, sh_y + 42), (hx + facing * 42, hy + 6)], fill=ink, width=15, joint="curve")
    elif action == "point_accuse" or (talking_phase > 0 and math.sin(talking_phase * 2.6) > 0.25):
        lift = math.sin(talking_phase * 4.0) * 28
        draw.line([(px + facing * 14, sh_y), (px + facing * 102, sh_y + 82), (px + facing * 195, sh_y + 42 + lift)], fill=ink, width=15, joint="curve")
    else:
        draw.line([(px + facing * 14, sh_y), (px + facing * 72, sh_y + 122), (px + facing * 155, sh_y + 122)], fill=ink, width=15, joint="curve")

    # Minimalist grey round head with soft cel shadow crescent (Video 3 look!)
    draw.ellipse([hx - head_r, hy - head_r, hx + head_r, hy + head_r], fill=head_c, outline=ink, width=sw)
    draw.arc([hx - head_r + 12, hy - head_r + 12, hx + head_r - 12, hy + head_r - 12], 35, 165, fill=head_sh, width=14)

    if hair == "spiky":
        sp = [(hx - 62, hy - 68), (hx - 30, hy - 128), (hx, hy - 94), (hx + 34, hy - 132), (hx + 66, hy - 68)]
        draw.polygon(sp, fill=head_sh, outline=ink)
        draw.line(sp, fill=ink, width=sw)
    elif hair == "cap":
        draw.pieslice([hx - head_r * 1.04, hy - head_r * 1.12, hx + head_r * 1.04, hy + head_r * 0.12], 180, 360, fill=outfit, outline=ink, width=sw)

    # Expressive cartoon oval eyes (with white sclera, Video 3 look!)
    fx_o = facing * 18
    eye_y = hy - 14
    for side in (-1, 1):
        ex = hx + fx_o + side * 28
        if blinking:
            draw.line([(ex - 16, eye_y), (ex + 16, eye_y)], fill=ink, width=6)
        else:
            draw.ellipse([ex - 18, eye_y - 24, ex + 18, eye_y + 22], fill=(248, 249, 250), outline=ink, width=5)
            # Pupil looking toward partner or rolling upward on "annoyed"
            px_e = ex + facing * 5
            py_e = eye_y - 10 if emotion in ("annoyed", "eyeroll") else eye_y + 2
            draw.ellipse([px_e - 7, py_e - 7, px_e + 7, py_e + 7], fill=ink)
            if emotion in ("annoyed", "deadpan", "suspicious"):
                draw.rectangle([ex - 18, eye_y - 25, ex + 18, eye_y - 8], fill=head_c)
                draw.line([(ex - 18, eye_y - 8), (ex + 18, eye_y - 8)], fill=ink, width=5)

        # Eyebrows
        by = eye_y - 34
        if emotion in ("angry", "annoyed"):
            draw.line([(ex - 16, by - side * 8), (ex + 16, by + side * 6)], fill=ink, width=6)
        elif emotion in ("shocked", "confused"):
            draw.arc([ex - 18, by - 14, ex + 18, by + 6], 195, 345, fill=ink, width=6)

    # Animated talking mouth
    mx, my = hx + fx_o, hy + 42
    m_open = (0.5 + 0.5 * math.sin(talking_phase * 15.0)) if talking_phase > 0 else 0.0
    if m_open > 0.30:
        mw, mh = 22 + 12 * m_open, 10 + 18 * m_open
        draw.pieslice([mx - mw, my - mh, mx + mw, my + mh], 180, 360, fill=(38, 36, 40), outline=ink, width=5)
        draw.rectangle([mx - mw * 0.72, my - mh * 0.75, mx + mw * 0.72, my - mh * 0.42], fill=(255, 255, 255))
    else:
        if emotion in ("happy", "smug"):
            draw.arc([mx - 20, my - 12, mx + 20, my + 14], 15, 165, fill=ink, width=6)
        elif emotion in ("shocked", "awkward"):
            draw.ellipse([mx - 12, my - 10, mx + 12, my + 14], fill=(42, 38, 42), outline=ink, width=5)
        else:
            draw.arc([mx - 20, my - 2, mx + 20, my + 22], 195, 345, fill=ink, width=6)
