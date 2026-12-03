#!/usr/bin/env python3
"""Stylized Illustrated Cartography, Die-Cut White-Border Sticker Icons, Vehicles & Mascots."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MAP_W, MAP_H = 2200, 2800


def hex_rgb(h: str, alpha: int | None = None):
    h = h.lstrip("#")
    rgb = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return rgb if alpha is None else (*rgb, alpha)


def mix_rgb(c1, c2, t: float):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def _scale_poly(pts, w=MAP_W, h=MAP_H):
    return [(int(x * w), int(y * h)) for x, y in pts]


# 10 stylized geographic templates (normalized 0..1 coordinates on 2200x2800 map canvas)
REGION_DATA = {
    "mekong_delta": {
        "neighbor": [(0.0, 0.0), (0.68, 0.0), (0.58, 0.22), (0.40, 0.30), (0.20, 0.38), (0.0, 0.42)],
        "land": [
            (0.0, 0.36), (0.22, 0.34), (0.42, 0.25), (0.62, 0.16), (0.86, 0.04), (1.0, 0.0),
            (1.0, 0.46), (0.86, 0.50), (0.76, 0.54), (0.74, 0.60), (0.66, 0.63), (0.59, 0.69),
            (0.51, 0.76), (0.41, 0.84), (0.31, 0.90), (0.22, 0.87), (0.21, 0.77), (0.14, 0.68),
            (0.09, 0.58), (0.04, 0.48),
        ],
        "estuaries": [
            [(0.34, 0.45), (0.48, 0.56), (0.63, 0.67)],
            [(0.28, 0.51), (0.42, 0.62), (0.56, 0.74)],
            [(0.24, 0.57), (0.36, 0.69), (0.48, 0.80)],
            [(0.68, 0.44), (0.73, 0.52), (0.75, 0.59)],
        ],
        "hubs": {
            "origin": (0.28, 0.82, "CÀ MAU"),
            "mid1": (0.44, 0.64, "CẦN THƠ"),
            "mid2": (0.52, 0.55, "VĨNH LONG"),
            "hub": (0.67, 0.48, "BÌNH ĐIỀN"),
            "dest": (0.74, 0.44, "SÀI GÒN"),
            "branch": (0.90, 0.24, "ĐÀ LẠT"),
        },
    },
    "red_river_delta": {
        "neighbor": [(0.0, 0.0), (1.0, 0.0), (1.0, 0.20), (0.70, 0.22), (0.35, 0.18), (0.0, 0.26)],
        "land": [
            (0.0, 0.22), (0.42, 0.16), (0.78, 0.18), (0.96, 0.30), (0.86, 0.44),
            (0.75, 0.52), (0.64, 0.64), (0.56, 0.78), (0.44, 0.90), (0.0, 0.92),
        ],
        "estuaries": [
            [(0.22, 0.34), (0.44, 0.46), (0.68, 0.57)],
            [(0.30, 0.46), (0.52, 0.56), (0.73, 0.53)],
            [(0.26, 0.58), (0.46, 0.68), (0.62, 0.70)],
        ],
        "hubs": {
            "origin": (0.36, 0.42, "HÀ NỘI"),
            "mid1": (0.54, 0.46, "HẢI DƯƠNG"),
            "mid2": (0.68, 0.48, "HẢI PHÒNG"),
            "hub": (0.82, 0.36, "HẠ LONG"),
            "dest": (0.48, 0.72, "NINH BÌNH"),
            "branch": (0.24, 0.28, "LÀO CAI"),
        },
    },
    "central_coast": {
        "neighbor": [(0.0, 0.0), (0.44, 0.0), (0.36, 0.45), (0.28, 0.85), (0.0, 0.95)],
        "land": [
            (0.32, 0.0), (0.62, 0.0), (0.66, 0.18), (0.74, 0.34), (0.80, 0.54),
            (0.76, 0.74), (0.66, 0.92), (0.22, 0.96), (0.28, 0.52),
        ],
        "estuaries": [
            [(0.38, 0.24), (0.54, 0.26), (0.69, 0.28)],
            [(0.40, 0.46), (0.60, 0.48), (0.77, 0.50)],
            [(0.36, 0.72), (0.56, 0.74), (0.74, 0.76)],
        ],
        "hubs": {
            "origin": (0.54, 0.18, "HUẾ"),
            "mid1": (0.64, 0.34, "ĐÀ NẴNG"),
            "mid2": (0.68, 0.46, "HỘI AN"),
            "hub": (0.68, 0.62, "QUẢNG NGÃI"),
            "dest": (0.64, 0.78, "QUY NHƠN"),
            "branch": (0.46, 0.52, "KONTUM"),
        },
    },
    "southeast_hub": {
        "neighbor": [(0.0, 0.0), (0.48, 0.0), (0.34, 0.32), (0.12, 0.48), (0.0, 0.54)],
        "land": [
            (0.10, 0.38), (0.44, 0.10), (0.96, 0.06), (1.0, 0.56), (0.82, 0.66),
            (0.68, 0.76), (0.52, 0.84), (0.30, 0.88), (0.08, 0.76),
        ],
        "estuaries": [
            [(0.32, 0.32), (0.48, 0.50), (0.58, 0.78)],
            [(0.58, 0.26), (0.66, 0.48), (0.72, 0.72)],
        ],
        "hubs": {
            "origin": (0.28, 0.34, "TÂY NINH"),
            "mid1": (0.48, 0.38, "BÌNH DƯƠNG"),
            "mid2": (0.66, 0.42, "ĐỒNG NAI"),
            "hub": (0.50, 0.56, "TP.HCM"),
            "dest": (0.70, 0.72, "VŨNG TÀU"),
            "branch": (0.82, 0.30, "PHAN THIẾT"),
        },
    },
    "central_highlands": {
        "neighbor": [(0.0, 0.0), (0.32, 0.0), (0.24, 0.60), (0.0, 0.86)],
        "land": [
            (0.24, 0.04), (0.88, 0.04), (0.84, 0.36), (0.78, 0.64),
            (0.66, 0.88), (0.20, 0.92), (0.22, 0.46),
        ],
        "estuaries": [
            [(0.46, 0.24), (0.62, 0.30), (0.84, 0.34)],
            [(0.44, 0.56), (0.60, 0.62), (0.78, 0.66)],
        ],
        "hubs": {
            "origin": (0.46, 0.20, "PLEIKU"),
            "mid1": (0.48, 0.42, "BUÔN MA THUỘT"),
            "mid2": (0.54, 0.64, "ĐÀ LẠT"),
            "hub": (0.72, 0.58, "NHA TRANG"),
            "dest": (0.62, 0.82, "PHAN THIẾT"),
            "branch": (0.74, 0.26, "QUY NHƠN"),
        },
    },
    "vietnam_north_south": {
        "neighbor": [(0.0, 0.0), (0.52, 0.0), (0.36, 0.40), (0.44, 0.74), (0.0, 0.88)],
        "land": [
            (0.26, 0.04), (0.66, 0.06), (0.58, 0.26), (0.68, 0.46),
            (0.74, 0.66), (0.64, 0.84), (0.42, 0.94), (0.32, 0.86),
            (0.42, 0.66), (0.36, 0.40), (0.24, 0.18),
        ],
        "estuaries": [
            [(0.34, 0.14), (0.50, 0.18), (0.60, 0.18)],
            [(0.44, 0.80), (0.54, 0.84), (0.60, 0.86)],
        ],
        "hubs": {
            "origin": (0.46, 0.16, "HÀ NỘI"),
            "mid1": (0.48, 0.34, "VINH"),
            "mid2": (0.60, 0.50, "ĐÀ NẴNG"),
            "hub": (0.66, 0.68, "NHA TRANG"),
            "dest": (0.52, 0.82, "TP.HCM"),
            "branch": (0.42, 0.90, "CÀ MAU"),
        },
    },
    "malacca_trade": {
        "neighbor": [(0.0, 0.50), (0.30, 0.60), (0.60, 0.86), (0.52, 1.0), (0.0, 1.0)],
        "land": [
            (0.26, 0.0), (0.64, 0.0), (0.72, 0.28), (0.78, 0.56),
            (0.68, 0.74), (0.54, 0.68), (0.40, 0.44), (0.28, 0.22),
        ],
        "estuaries": [
            [(0.44, 0.22), (0.54, 0.28), (0.68, 0.30)],
            [(0.52, 0.50), (0.62, 0.56), (0.74, 0.58)],
        ],
        "hubs": {
            "origin": (0.36, 0.20, "PENANG"),
            "mid1": (0.50, 0.40, "KUALA LUMPUR"),
            "mid2": (0.58, 0.56, "MALACCA"),
            "hub": (0.68, 0.72, "SINGAPORE"),
            "dest": (0.78, 0.82, "BATAM"),
            "branch": (0.30, 0.72, "SUMATRA"),
        },
    },
    "east_sea_corridor": {
        "neighbor": [(0.0, 0.0), (0.34, 0.0), (0.24, 0.52), (0.30, 0.88), (0.0, 0.96)],
        "land": [
            (0.18, 0.0), (0.50, 0.0), (0.44, 0.28), (0.52, 0.52),
            (0.46, 0.78), (0.28, 0.92), (0.16, 0.76), (0.22, 0.42),
        ],
        "estuaries": [
            [(0.28, 0.16), (0.38, 0.18), (0.46, 0.20)],
            [(0.28, 0.68), (0.38, 0.72), (0.46, 0.74)],
        ],
        "hubs": {
            "origin": (0.40, 0.16, "HẢI PHÒNG"),
            "mid1": (0.46, 0.42, "ĐÀ NẴNG"),
            "mid2": (0.48, 0.64, "CAM RANH"),
            "hub": (0.38, 0.80, "VŨNG TÀU"),
            "dest": (0.74, 0.70, "CẢNG BIỂN"),
            "branch": (0.76, 0.36, "HẢI ĐẢO"),
        },
    },
    "archipelago_islands": {
        "neighbor": [(0.0, 0.0), (0.44, 0.0), (0.30, 0.20), (0.0, 0.26)],
        "land": [
            (0.16, 0.26), (0.58, 0.20), (0.82, 0.34), (0.74, 0.56),
            (0.56, 0.66), (0.48, 0.82), (0.24, 0.80), (0.18, 0.52),
        ],
        "estuaries": [
            [(0.34, 0.36), (0.54, 0.42), (0.76, 0.44)],
            [(0.28, 0.58), (0.44, 0.62), (0.58, 0.64)],
        ],
        "hubs": {
            "origin": (0.28, 0.34, "CẢNG BẮC"),
            "mid1": (0.52, 0.38, "VỊNH XANH"),
            "mid2": (0.64, 0.52, "EO BIỂN"),
            "hub": (0.46, 0.64, "CHỢ ĐẦU MỐI"),
            "dest": (0.36, 0.76, "CẢNG NAM"),
            "branch": (0.78, 0.76, "ĐẢO NGỌC"),
        },
    },
    "alpine_valley_route": {
        "neighbor": [(0.0, 0.0), (1.0, 0.0), (1.0, 0.24), (0.54, 0.16), (0.0, 0.30)],
        "land": [
            (0.0, 0.24), (0.56, 0.14), (1.0, 0.20), (1.0, 0.72),
            (0.76, 0.84), (0.44, 0.90), (0.14, 0.82), (0.0, 0.68),
        ],
        "estuaries": [
            [(0.18, 0.42), (0.48, 0.54), (0.80, 0.68)],
            [(0.36, 0.28), (0.58, 0.46), (0.72, 0.78)],
        ],
        "hubs": {
            "origin": (0.20, 0.36, "CỬA KHẨU"),
            "mid1": (0.42, 0.46, "ĐÈO CAO"),
            "mid2": (0.62, 0.52, "THUNG LŨNG"),
            "hub": (0.74, 0.66, "TRẠM TRUNG CHUYỂN"),
            "dest": (0.52, 0.80, "THỦ PHỦ"),
            "branch": (0.82, 0.34, "CAO NGUYÊN"),
        },
    },
}


def build_map_canvas(region: str, pal: dict, ocean_texture: str, paper_texture: str, seed: int = 1) -> tuple[Image.Image, dict]:
    """Build stylized illustrated 2200x2800 editorial map canvas (Video 2 look)."""
    reg = REGION_DATA.get(region, REGION_DATA["mekong_delta"])
    otop = np.array(hex_rgb(pal["ocean_top"]), dtype=np.float32)
    obot = np.array(hex_rgb(pal["ocean_bot"]), dtype=np.float32)

    # Smooth ocean gradient + vignette
    yy = np.linspace(0.0, 1.0, MAP_H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, MAP_W, dtype=np.float32)[None, :]
    grad = otop * (1.0 - yy) + obot * yy
    vign = 1.0 - 0.16 * (xx ** 2 + (yy * 2.0 - 1.0) ** 2) * 0.5
    ocean_arr = np.clip(grad[:, None, :] * vign[:, :, None], 0, 255).astype(np.uint8)
    base = Image.fromarray(ocean_arr, mode="RGB").convert("RGBA")

    odraw = ImageDraw.Draw(base)
    # Ocean texture accents
    if ocean_texture == "latitude_grid":
        gc = (*mix_rgb(hex_rgb(pal["ocean_top"]), (255, 255, 255), 0.18), 55)
        for y in range(180, MAP_H, 240):
            odraw.line([(0, y), (MAP_W, y)], fill=gc, width=2)
        for x in range(180, MAP_W, 240):
            odraw.line([(x, 0), (x, MAP_H)], fill=gc, width=2)
    elif ocean_texture == "halftone_waves":
        wc = (*mix_rgb(hex_rgb(pal["ocean_top"]), (255, 255, 255), 0.20), 65)
        for y in range(120, MAP_H, 160):
            for x in range(80, MAP_W, 180):
                odraw.arc([x, y, x + 70, y + 26], 190, 350, fill=wc, width=3)
    elif ocean_texture == "contour_ripples":
        rc = (*mix_rgb(hex_rgb(pal["ocean_top"]), (255, 255, 255), 0.14), 50)
        for r in range(300, 2600, 220):
            odraw.ellipse([MAP_W - r, MAP_H - r, MAP_W + r, MAP_H + r], outline=rc, width=3)

    # Neighbor landmass (soft parchment/beige like Cambodia in Video 2)
    nb_pts = _scale_poly(reg["neighbor"])
    odraw.polygon(nb_pts, fill=(*hex_rgb(pal["neighbor"]), 255))

    # Hero landmass with soft coastline drop-shadow + bathymetry rings
    land_pts = _scale_poly(reg["land"])
    if ocean_texture == "bathymetry_rings":
        ring_mask = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring_mask)
        rd.polygon(land_pts, fill=(255, 255, 255, 34))
        ring_mask = ring_mask.filter(ImageFilter.GaussianBlur(28))
        base = Image.alpha_composite(base, ring_mask)

    shadow_layer = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow_layer)
    sd.polygon([(x + 14, y + 18) for x, y in land_pts], fill=(12, 22, 32, 120))
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(18))
    base = Image.alpha_composite(base, shadow_layer)

    land_layer = Image.new("RGBA", (MAP_W, MAP_H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(land_layer)
    ld.polygon(land_pts, fill=(*hex_rgb(pal["land"]), 255), outline=(*hex_rgb(pal["land_edge"]), 255))
    ld.line(land_pts + [land_pts[0]], fill=(*hex_rgb(pal["land_edge"]), 255), width=6)

    # Subtle internal province border lines
    pb_col = (*mix_rgb(hex_rgb(pal["land"]), (255, 240, 225), 0.25), 115)
    for i in range(1, 5):
        y0 = int(MAP_H * (0.18 + i * 0.15))
        pts = [(int(MAP_W * (0.10 + j * 0.18)), y0 + int(math.sin(j * 1.4 + i) * 38)) for j in range(6)]
        ld.line(pts, fill=pb_col, width=3)

    # Rivers & coastal estuaries cutting cleanly into landmass
    riv_col = (*hex_rgb(pal["river"]), 235)
    for river in reg["estuaries"]:
        rpts = _scale_poly(river)
        ld.line(rpts, fill=riv_col, width=26, joint="curve")
        ld.line(rpts, fill=(*hex_rgb(pal["ocean_top"]), 230), width=14, joint="curve")

    # Mask estuaries neatly by keeping them inside/near land
    base = Image.alpha_composite(base, land_layer).convert("RGB")

    # Subtle paper texture overlay
    if paper_texture != "clean_matte":
        rng = np.random.default_rng(seed + 99)
        arr = np.array(base, dtype=np.float32)
        if paper_texture == "warm_paper":
            noise = rng.normal(0.0, 4.5, (MAP_H // 2, MAP_W // 2, 1)).astype(np.float32)
            noise = np.repeat(np.repeat(noise, 2, axis=0), 2, axis=1)
            arr += noise
        elif paper_texture == "linen_grain":
            rows = (np.sin(np.arange(MAP_H) * 0.6)[:, None] * 3.0).astype(np.float32)
            cols = (np.sin(np.arange(MAP_W) * 0.6)[None, :] * 3.0).astype(np.float32)
            arr += (rows + cols)[:, :, None]
        elif paper_texture == "newsprint_dots":
            yy_d = ((np.arange(MAP_H) % 10 == 0)[:, None] & (np.arange(MAP_W) % 10 == 0)[None, :]).astype(np.float32)
            arr -= yy_d[:, :, None] * 9.0
        base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

    hubs_px = {k: (int(v[0] * MAP_W), int(v[1] * MAP_H), v[2]) for k, v in reg["hubs"].items()}
    return base, hubs_px


def _add_die_cut_sticker_border(rgba: Image.Image, border_px: int = 10) -> Image.Image:
    """Add signature thick white die-cut sticker outline + soft drop shadow (Video 2 look)."""
    alpha = rgba.split()[3]
    # Dilate alpha for crisp white sticker border
    dilated = alpha.filter(ImageFilter.MaxFilter(border_px * 2 + 1))
    white_bg = Image.new("RGBA", rgba.size, (255, 255, 255, 0))
    white_bg.paste((255, 255, 255, 255), (0, 0), dilated)
    # Drop shadow
    shadow = Image.new("RGBA", rgba.size, (0, 0, 0, 0))
    shadow.paste((15, 20, 28, 125), (5, 7), dilated)
    shadow = shadow.filter(ImageFilter.GaussianBlur(6))
    out = Image.alpha_composite(shadow, white_bg)
    return Image.alpha_composite(out, rgba)


def make_sticker_icon(kind: str, size: int = 180) -> Image.Image:
    """Generate a crisp die-cut white-bordered vector sticker prop or chibi character."""
    pad = 26
    S = size + pad * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = S // 2, S // 2
    r = size * 0.40
    ink = (28, 24, 22, 255)
    w = max(4, size // 32)

    if kind == "produce_crate":
        d.rounded_rectangle([cx - r, cy - r * 0.1, cx + r, cy + r * 0.85], radius=10, fill=(184, 128, 72, 255), outline=ink, width=w)
        d.line([(cx - r, cy + r * 0.35), (cx + r, cy + r * 0.35)], fill=ink, width=w)
        for dx, dy, col in [(-0.5, -0.35, (232, 74, 66)), (0.0, -0.45, (108, 184, 72)), (0.48, -0.32, (248, 198, 52)), (-0.18, -0.22, (242, 138, 48))]:
            d.ellipse([cx + dx * r - r * 0.32, cy + dy * r - r * 0.32, cx + dx * r + r * 0.32, cy + dy * r + r * 0.32], fill=(*col, 255), outline=ink, width=w)
    elif kind == "fish_seafood":
        d.ellipse([cx - r * 0.9, cy - r * 0.42, cx + r * 0.65, cy + r * 0.42], fill=(138, 166, 186, 255), outline=ink, width=w)
        d.polygon([(cx + r * 0.55, cy), (cx + r * 1.05, cy - r * 0.45), (cx + r * 1.05, cy + r * 0.45)], fill=(214, 96, 86, 255), outline=ink)
        d.ellipse([cx - r * 0.62, cy - r * 0.14, cx - r * 0.44, cy + r * 0.04], fill=ink)
    elif kind == "money_sack":
        d.ellipse([cx - r * 0.72, cy - r * 0.32, cx + r * 0.72, cy + r * 0.92], fill=(212, 174, 114, 255), outline=ink, width=w)
        d.polygon([(cx - r * 0.42, cy - r * 0.85), (cx + r * 0.42, cy - r * 0.85), (cx + r * 0.24, cy - r * 0.28), (cx - r * 0.24, cy - r * 0.28)], fill=(196, 156, 98, 255), outline=ink)
        d.rectangle([cx - r * 0.34, cy - r * 0.38, cx + r * 0.34, cy - r * 0.20], fill=(216, 72, 62, 255), outline=ink, width=w)
        d.ellipse([cx - r * 0.26, cy + r * 0.04, cx + r * 0.26, cy + r * 0.56], fill=(255, 212, 68, 255), outline=ink, width=w)
    elif kind == "gold_coin":
        d.ellipse([cx - r * 0.85, cy - r * 0.85, cx + r * 0.85, cy + r * 0.85], fill=(255, 206, 46, 255), outline=ink, width=w)
        d.ellipse([cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62], fill=(255, 228, 102, 255), outline=(196, 144, 20, 255), width=w)
        d.rectangle([cx - r * 0.18, cy - r * 0.18, cx + r * 0.18, cy + r * 0.18], fill=(255, 194, 38, 255), outline=ink, width=max(2, w - 1))
    elif kind == "coffee_phin":
        d.rounded_rectangle([cx - r * 0.58, cy - r * 0.15, cx + r * 0.58, cy + r * 0.85], radius=12, fill=(110, 68, 42, 255), outline=ink, width=w)
        d.rectangle([cx - r * 0.58, cy + r * 0.42, cx + r * 0.58, cy + r * 0.82], fill=(244, 232, 204, 255), outline=ink, width=w)
        d.rectangle([cx - r * 0.72, cy - r * 0.22, cx + r * 0.72, cy - r * 0.08], fill=(192, 202, 212, 255), outline=ink, width=w)
        d.rectangle([cx - r * 0.48, cy - r * 0.78, cx + r * 0.48, cy - r * 0.22], fill=(208, 216, 224, 255), outline=ink, width=w)
    elif kind == "pho_banhmi":
        d.pieslice([cx - r * 0.92, cy - r * 0.24, cx + r * 0.12, cy + r * 0.78], 0, 180, fill=(238, 86, 68, 255), outline=ink, width=w)
        d.ellipse([cx - r * 0.92, cy - r * 0.08, cx + r * 0.12, cy + r * 0.34], fill=(242, 214, 152, 255), outline=ink, width=w)
        d.rounded_rectangle([cx + r * 0.02, cy - r * 0.54, cx + r * 0.94, cy + r * 0.46], radius=24, fill=(232, 174, 86, 255), outline=ink, width=w)
    elif kind == "shipping_boxes":
        d.rectangle([cx - r * 0.82, cy - r * 0.12, cx + r * 0.08, cy + r * 0.78], fill=(212, 158, 92, 255), outline=ink, width=w)
        d.rectangle([cx - r * 0.08, cy - r * 0.28, cx + r * 0.82, cy + r * 0.78], fill=(186, 128, 68, 255), outline=ink, width=w)
        d.rectangle([cx - r * 0.42, cy - r * 0.84, cx + r * 0.42, cy - r * 0.08], fill=(224, 92, 74, 255), outline=ink, width=w)
    elif kind in ("farmer_chibi", "driver_chibi", "merchant_chibi"):
        # Cute chibi character sticker
        shirt = (168, 126, 84) if kind == "farmer_chibi" else ((68, 114, 168) if kind == "driver_chibi" else (58, 78, 122))
        d.rounded_rectangle([cx - r * 0.48, cy + r * 0.08, cx + r * 0.48, cy + r * 0.88], radius=16, fill=(*shirt, 255), outline=ink, width=w)
        d.ellipse([cx - r * 0.48, cy - r * 0.66, cx + r * 0.48, cy + r * 0.26], fill=(252, 214, 176, 255), outline=ink, width=w)
        if kind == "farmer_chibi":
            d.polygon([(cx, cy - r * 1.05), (cx + r * 0.88, cy - r * 0.42), (cx - r * 0.88, cy - r * 0.42)], fill=(236, 206, 124, 255), outline=ink)
            d.line([(cx, cy - r * 1.05), (cx + r * 0.88, cy - r * 0.42), (cx - r * 0.88, cy - r * 0.42), (cx, cy - r * 1.05)], fill=ink, width=w)
        elif kind == "driver_chibi":
            d.pieslice([cx - r * 0.52, cy - r * 0.78, cx + r * 0.52, cy - r * 0.14], 180, 360, fill=(214, 78, 56, 255), outline=ink, width=w)
        else:
            d.pieslice([cx - r * 0.50, cy - r * 0.72, cx + r * 0.50, cy - r * 0.10], 185, 355, fill=(38, 36, 40, 255), outline=ink, width=w)
        for s in (-1, 1):
            d.ellipse([cx + s * r * 0.18 - 5, cy - r * 0.24 - 5, cx + s * r * 0.18 + 5, cy - r * 0.24 + 5], fill=ink)
        d.arc([cx - r * 0.16, cy - r * 0.12, cx + r * 0.16, cy + r * 0.08], 15, 165, fill=ink, width=w)
    elif kind in ("factory", "warehouse", "market_stall"):
        d.rectangle([cx - r * 0.82, cy - r * 0.15, cx + r * 0.82, cy + r * 0.82], fill=(232, 224, 206, 255), outline=ink, width=w)
        d.polygon([(cx - r * 0.92, cy - r * 0.15), (cx, cy - r * 0.78), (cx + r * 0.92, cy - r * 0.15)], fill=(214, 82, 66, 255), outline=ink)
        d.rectangle([cx - r * 0.26, cy + r * 0.18, cx + r * 0.26, cy + r * 0.82], fill=(112, 82, 58, 255), outline=ink, width=w)
    else:
        # Clean emblem badge for remaining props
        d.ellipse([cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82], fill=(248, 226, 134, 255), outline=ink, width=w)
        d.rounded_rectangle([cx - r * 0.42, cy - r * 0.42, cx + r * 0.42, cy + r * 0.42], radius=12, fill=(68, 132, 178, 255), outline=ink, width=w)

    return _add_die_cut_sticker_border(img, border_px=max(6, size // 22))


def make_vehicle_sticker(vehicle: str, size: int = 128) -> Image.Image:
    """Generate cute animated vehicle sticker that travels along the route."""
    pad = 22
    S = size + pad * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = S // 2, S // 2
    r = size * 0.42
    ink = (26, 24, 24, 255)
    w = max(4, size // 26)

    if vehicle in ("delivery_truck", "cold_chain_truck", "pickup_van"):
        body_c = (74, 138, 188) if vehicle == "delivery_truck" else ((238, 244, 248) if vehicle == "cold_chain_truck" else (228, 122, 64))
        d.rounded_rectangle([cx - r * 0.95, cy - r * 0.56, cx + r * 0.30, cy + r * 0.36], radius=10, fill=(*body_c, 255), outline=ink, width=w)
        d.rounded_rectangle([cx + r * 0.24, cy - r * 0.30, cx + r * 0.92, cy + r * 0.36], radius=10, fill=(238, 178, 72, 255), outline=ink, width=w)
        d.rectangle([cx + r * 0.40, cy - r * 0.18, cx + r * 0.78, cy + r * 0.08], fill=(186, 232, 248, 255), outline=ink, width=max(2, w - 1))
        for wx in (-0.52, 0.56):
            d.ellipse([cx + wx * r - r * 0.24, cy + r * 0.16, cx + wx * r + r * 0.24, cy + r * 0.64], fill=(42, 46, 52, 255), outline=ink, width=w)
    elif vehicle in ("cargo_ship", "fishing_boat"):
        d.polygon([(cx - r * 0.95, cy + r * 0.05), (cx + r * 0.95, cy + r * 0.05), (cx + r * 0.65, cy + r * 0.58), (cx - r * 0.72, cy + r * 0.58)], fill=(188, 66, 58, 255), outline=ink)
        d.rectangle([cx - r * 0.62, cy - r * 0.44, cx + r * 0.12, cy + r * 0.05], fill=(66, 146, 176, 255), outline=ink, width=w)
        d.rectangle([cx + r * 0.16, cy - r * 0.62, cx + r * 0.56, cy + r * 0.05], fill=(244, 240, 232, 255), outline=ink, width=w)
    elif vehicle == "cargo_plane":
        d.polygon([(cx - r * 0.9, cy), (cx + r * 0.9, cy - r * 0.1), (cx + r * 0.9, cy + r * 0.16), (cx - r * 0.9, cy + r * 0.18)], fill=(236, 242, 248, 255), outline=ink)
        d.polygon([(cx - r * 0.1, cy - r * 0.8), (cx + r * 0.35, cy), (cx - r * 0.1, cy + r * 0.82), (cx - r * 0.34, cy)], fill=(86, 144, 198, 255), outline=ink)
    elif vehicle == "freight_train":
        d.rounded_rectangle([cx - r * 0.92, cy - r * 0.46, cx + r * 0.92, cy + r * 0.38], radius=12, fill=(58, 126, 98, 255), outline=ink, width=w)
        d.rectangle([cx - r * 0.74, cy - r * 0.24, cx + r * 0.74, cy + r * 0.08], fill=(252, 224, 118, 255), outline=ink, width=max(2, w - 1))
        for wx in (-0.56, 0.0, 0.56):
            d.ellipse([cx + wx * r - r * 0.20, cy + r * 0.22, cx + wx * r + r * 0.20, cy + r * 0.62], fill=(40, 44, 50, 255), outline=ink, width=w)
    else:  # motorbike
        d.ellipse([cx - r * 0.85, cy + r * 0.06, cx - r * 0.25, cy + r * 0.66], fill=(42, 46, 52, 255), outline=ink, width=w)
        d.ellipse([cx + r * 0.25, cy + r * 0.06, cx + r * 0.85, cy + r * 0.66], fill=(42, 46, 52, 255), outline=ink, width=w)
        d.polygon([(cx - r * 0.55, cy + r * 0.25), (cx + r * 0.10, cy - r * 0.28), (cx + r * 0.58, cy + r * 0.25)], fill=(226, 82, 66, 255), outline=ink)

    return _add_die_cut_sticker_border(img, border_px=max(5, size // 22))


def make_mascot_sticker(mascot: str, size: int = 230) -> Image.Image:
    """Generate cute persistent corner narrator mascot sticker (e.g. Trâu đội nón lá in Video 2!)."""
    pad = 28
    S = size + pad * 2
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = S // 2, S // 2 + 12
    r = size * 0.34
    ink = (28, 26, 28, 255)
    w = max(4, size // 36)

    body_colors = {
        "buffalo_nonla": ((124, 136, 152), (168, 178, 192)),
        "cat_explorer": ((240, 178, 98), (252, 224, 176)),
        "duck_reporter": ((255, 214, 72), (242, 134, 48)),
        "owl_analyst": ((142, 108, 84), (228, 206, 176)),
        "shiba_guide": ((224, 146, 72), (252, 236, 212)),
        "frog_farmer": ((104, 178, 94), (192, 234, 166)),
        "crane_scholar": ((244, 242, 236), (226, 86, 74)),
        "turtle_historian": ((92, 154, 102), (176, 142, 82)),
    }
    c_main, c_sub = body_colors.get(mascot, body_colors["buffalo_nonla"])

    # Cute chubby body + waving arm
    d.rounded_rectangle([cx - r * 0.56, cy + r * 0.14, cx + r * 0.56, cy + r * 1.05], radius=28, fill=(*c_main, 255), outline=ink, width=w)
    d.ellipse([cx - r * 0.34, cy + r * 0.34, cx + r * 0.34, cy + r * 0.92], fill=(*c_sub, 255))
    d.line([(cx + r * 0.48, cy + r * 0.34), (cx + r * 0.92, cy + r * 0.04)], fill=(*c_main, 255), width=w * 4)
    d.line([(cx + r * 0.48, cy + r * 0.34), (cx + r * 0.92, cy + r * 0.04)], fill=ink, width=w)
    # Round head
    d.ellipse([cx - r * 0.68, cy - r * 0.68, cx + r * 0.68, cy + r * 0.42], fill=(*c_main, 255), outline=ink, width=w)
    # Horns/ears depending on species
    if mascot == "buffalo_nonla":
        d.arc([cx - r * 1.05, cy - r * 0.85, cx - r * 0.45, cy - r * 0.18], 100, 290, fill=(68, 72, 82, 255), width=w * 3)
        d.arc([cx + r * 0.45, cy - r * 0.85, cx + r * 1.05, cy - r * 0.18], 250, 80, fill=(68, 72, 82, 255), width=w * 3)
        d.ellipse([cx - r * 0.42, cy - r * 0.04, cx + r * 0.42, cy + r * 0.36], fill=(*c_sub, 255), outline=ink, width=w)
    elif mascot in ("cat_explorer", "shiba_guide"):
        d.polygon([(cx - r * 0.58, cy - r * 0.42), (cx - r * 0.42, cy - r * 0.98), (cx - r * 0.12, cy - r * 0.56)], fill=(*c_main, 255), outline=ink)
        d.polygon([(cx + r * 0.58, cy - r * 0.42), (cx + r * 0.42, cy - r * 0.98), (cx + r * 0.12, cy - r * 0.56)], fill=(*c_main, 255), outline=ink)
    # Iconic Vietnamese conical hat (Nón lá) on buffalo/farmer/duck or explorer cap on others
    if mascot in ("buffalo_nonla", "frog_farmer", "duck_reporter"):
        hat = [(cx, cy - r * 1.24), (cx + r * 1.02, cy - r * 0.44), (cx - r * 1.02, cy - r * 0.44)]
        d.polygon(hat, fill=(238, 206, 126, 255), outline=ink)
        d.line(hat + [hat[0]], fill=ink, width=w)
    else:
        d.pieslice([cx - r * 0.64, cy - r * 0.96, cx + r * 0.64, cy - r * 0.24], 180, 360, fill=(214, 78, 66, 255), outline=ink, width=w)
    # Friendly expressive eyes + smile
    for s in (-1, 1):
        ex = cx + s * r * 0.24
        d.ellipse([ex - 11, cy - r * 0.26 - 11, ex + 11, cy - r * 0.26 + 11], fill=ink)
        d.ellipse([ex - 4, cy - r * 0.26 - 6, ex + 2, cy - r * 0.26], fill=(255, 255, 255, 255))
    d.arc([cx - r * 0.20, cy - r * 0.06, cx + r * 0.20, cy + r * 0.20], 15, 165, fill=ink, width=w)

    return _add_die_cut_sticker_border(img, border_px=max(7, size // 26))
