#!/usr/bin/env python3
"""Finpath Editorial 9:16 — visual style system, palettes, typography, physics,
motion-blur transitions, stage textures, and anti-repeat style planner.

Dependencies: Pillow, NumPy (no browser or heavy runtime required).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SKILL_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_DIR.parent.parent
SHARED_FONTS = REPO_ROOT / "skills-v2" / "_shared" / "fonts"
DEFAULT_HISTORY = SKILL_DIR / ".render-history.jsonl"

W, H = 1080, 1920
FPS = 30

# Safe margins matching vertical platforms (TikTok / Reels / Shorts)
SAFE_TOP = 150
SAFE_BOTTOM = 210
SAFE_LEFT = 54
SAFE_RIGHT = 54

# 14 cohesive editorial color combos (12 dark + 2 light/paper);
# default `finpath-lime` matches all 4 Finpath reference videos exactly.
PALETTES: dict[str, dict[str, Any]] = {
    "finpath-lime": {
        "name": "Finpath Electric Lime (Chuẩn 4 video mẫu)",
        "light": False,
        "bg_dark": (16, 18, 20),
        "bg_panel": (22, 26, 28),
        "bg_kraft": (192, 170, 132),
        "bg_cream": (226, 217, 198),
        "bg_wood": (64, 42, 26),
        "accent": (203, 247, 62),       # #CBF73E electric lime
        "accent_alt": (245, 197, 24),   # #F5C518 amber gold
        "danger": (227, 30, 46),        # #E31E2E crimson red
        "danger_soft": (239, 83, 80),
        "text": (246, 248, 246),
        "muted": (158, 166, 172),
        "ink": (18, 20, 22),
        "grid": (255, 255, 255, 11),
        "highlight_bg": (203, 247, 62),
        "highlight_fg": (14, 16, 14),
    },
    "finpath-gold": {
        "name": "Finpath Sovereign Gold (Tài chính · Vàng · Ngân hàng)",
        "light": False,
        "bg_dark": (14, 16, 19),
        "bg_panel": (22, 25, 30),
        "bg_kraft": (196, 176, 140),
        "bg_cream": (232, 224, 206),
        "bg_wood": (58, 38, 24),
        "accent": (248, 202, 42),
        "accent_alt": (203, 247, 62),
        "danger": (229, 36, 52),
        "danger_soft": (238, 92, 92),
        "text": (248, 248, 244),
        "muted": (164, 170, 178),
        "ink": (18, 19, 20),
        "grid": (255, 245, 210, 10),
        "highlight_bg": (248, 202, 42),
        "highlight_fg": (16, 16, 14),
    },
    "finpath-crimson": {
        "name": "Finpath Investigative Alert (Điều tra · Pháp lý · Nợ xấu)",
        "light": False,
        "bg_dark": (18, 17, 19),
        "bg_panel": (28, 25, 28),
        "bg_kraft": (188, 168, 136),
        "bg_cream": (224, 215, 198),
        "bg_wood": (56, 36, 22),
        "accent": (204, 245, 60),
        "accent_alt": (255, 168, 38),
        "danger": (236, 28, 44),
        "danger_soft": (244, 92, 96),
        "text": (248, 246, 246),
        "muted": (164, 158, 162),
        "ink": (18, 18, 20),
        "grid": (255, 230, 230, 10),
        "highlight_bg": (204, 245, 60),
        "highlight_fg": (14, 16, 14),
    },
    "finpath-cyan": {
        "name": "Finpath Tech & Macro (Công nghệ · Chuỗi cung ứng · AI)",
        "light": False,
        "bg_dark": (11, 16, 22),
        "bg_panel": (18, 26, 36),
        "bg_kraft": (184, 170, 144),
        "bg_cream": (222, 226, 230),
        "bg_wood": (48, 36, 28),
        "accent": (72, 235, 184),
        "accent_alt": (203, 247, 62),
        "danger": (239, 54, 72),
        "danger_soft": (245, 104, 114),
        "text": (244, 249, 252),
        "muted": (150, 168, 184),
        "ink": (14, 18, 24),
        "grid": (180, 230, 255, 11),
        "highlight_bg": (203, 247, 62),
        "highlight_fg": (12, 16, 18),
    },
    "finpath-amber": {
        "name": "Finpath Industrial Trade (Sản xuất · Ô tô · Xuất khẩu)",
        "light": False,
        "bg_dark": (17, 17, 15),
        "bg_panel": (26, 26, 23),
        "bg_kraft": (196, 172, 128),
        "bg_cream": (230, 220, 198),
        "bg_wood": (68, 44, 24),
        "accent": (212, 248, 56),
        "accent_alt": (250, 162, 34),
        "danger": (224, 34, 42),
        "danger_soft": (236, 94, 86),
        "text": (248, 247, 242),
        "muted": (166, 164, 154),
        "ink": (18, 18, 16),
        "grid": (255, 250, 220, 10),
        "highlight_bg": (212, 248, 56),
        "highlight_fg": (15, 15, 12),
    },
    "finpath-emerald": {
        "name": "Finpath Market Pulse (Tiêu dùng · Bán lẻ · BĐS)",
        "light": False,
        "bg_dark": (12, 19, 17),
        "bg_panel": (19, 29, 26),
        "bg_kraft": (190, 172, 138),
        "bg_cream": (226, 222, 208),
        "bg_wood": (60, 40, 25),
        "accent": (178, 248, 48),
        "accent_alt": (250, 196, 42),
        "danger": (232, 32, 52),
        "danger_soft": (240, 92, 100),
        "text": (244, 250, 246),
        "muted": (152, 172, 164),
        "ink": (14, 20, 18),
        "grid": (220, 255, 235, 10),
        "highlight_bg": (178, 248, 48),
        "highlight_fg": (12, 18, 14),
    },
    "bloomberg-terminal": {
        "name": "Bloomberg Terminal (Sàn chứng khoán · Dữ liệu vĩ mô)",
        "light": False,
        "bg_dark": (7, 10, 15),
        "bg_panel": (14, 20, 30),
        "bg_kraft": (178, 164, 138),
        "bg_cream": (224, 222, 214),
        "bg_wood": (46, 34, 24),
        "accent": (255, 140, 26),       # #FF8C1A terminal orange
        "accent_alt": (42, 179, 255),   # #2AB3FF data blue
        "danger": (255, 59, 78),
        "danger_soft": (255, 106, 118),
        "text": (242, 246, 252),
        "muted": (142, 160, 184),
        "ink": (10, 14, 20),
        "grid": (42, 179, 255, 16),
        "highlight_bg": (255, 140, 26),
        "highlight_fg": (10, 12, 16),
    },
    "cobalt-editorial": {
        "name": "Cobalt & Sun (Kinh tế quốc tế · The Economist / WSJ)",
        "light": False,
        "bg_dark": (11, 21, 40),
        "bg_panel": (19, 34, 62),
        "bg_kraft": (198, 184, 154),
        "bg_cream": (236, 230, 214),
        "bg_wood": (54, 38, 28),
        "accent": (255, 226, 74),       # #FFE24A sun yellow
        "accent_alt": (104, 212, 255),
        "danger": (255, 76, 84),        # #FF4C54 coral crimson
        "danger_soft": (255, 122, 128),
        "text": (246, 248, 252),
        "muted": (162, 178, 204),
        "ink": (12, 20, 36),
        "grid": (160, 205, 255, 13),
        "highlight_bg": (255, 226, 74),
        "highlight_fg": (12, 20, 36),
    },
    "cyber-violet": {
        "name": "Cyber Violet (AI · Crypto · Startup Công nghệ)",
        "light": False,
        "bg_dark": (16, 12, 28),
        "bg_panel": (26, 20, 44),
        "bg_kraft": (182, 166, 184),
        "bg_cream": (228, 222, 238),
        "bg_wood": (46, 30, 44),
        "accent": (199, 125, 255),      # #C77DFF electric violet
        "accent_alt": (0, 245, 212),    # #00F5D4 cyber mint
        "danger": (255, 56, 100),       # #FF3864 hot crimson
        "danger_soft": (255, 108, 142),
        "text": (246, 244, 254),
        "muted": (168, 158, 194),
        "ink": (16, 12, 26),
        "grid": (199, 125, 255, 15),
        "highlight_bg": (0, 245, 212),
        "highlight_fg": (14, 12, 24),
    },
    "slate-copper": {
        "name": "Slate & Copper (Địa chính trị · Năng lượng · Hạ tầng)",
        "light": False,
        "bg_dark": (22, 25, 30),
        "bg_panel": (32, 37, 44),
        "bg_kraft": (196, 172, 142),
        "bg_cream": (232, 224, 212),
        "bg_wood": (66, 44, 30),
        "accent": (232, 146, 70),       # #E89246 burnished copper
        "accent_alt": (84, 214, 223),   # #54D6DF teal
        "danger": (218, 62, 68),
        "danger_soft": (234, 106, 110),
        "text": (246, 244, 240),
        "muted": (166, 172, 180),
        "ink": (20, 22, 26),
        "grid": (232, 186, 140, 12),
        "highlight_bg": (232, 146, 70),
        "highlight_fg": (18, 18, 20),
    },
    "olive-dossier": {
        "name": "Olive Dossier (Hồ sơ mật · Quốc phòng · Lịch sử kinh tế)",
        "light": False,
        "bg_dark": (20, 26, 21),
        "bg_panel": (30, 38, 31),
        "bg_kraft": (204, 188, 150),
        "bg_cream": (232, 224, 202),
        "bg_wood": (64, 44, 26),
        "accent": (232, 196, 88),       # #E8C458 sand gold
        "accent_alt": (242, 100, 25),   # #F26419 signal orange
        "danger": (214, 48, 42),
        "danger_soft": (232, 96, 88),
        "text": (244, 242, 232),
        "muted": (168, 174, 158),
        "ink": (18, 22, 18),
        "grid": (232, 216, 160, 11),
        "highlight_bg": (232, 196, 88),
        "highlight_fg": (18, 22, 18),
    },
    "arctic-ice": {
        "name": "Arctic Ice (Khoa học · Y tế · Công nghệ sạch)",
        "light": False,
        "bg_dark": (11, 22, 32),
        "bg_panel": (19, 35, 50),
        "bg_kraft": (188, 196, 204),
        "bg_cream": (232, 238, 244),
        "bg_wood": (46, 38, 34),
        "accent": (120, 230, 255),      # #78E6FF arctic ice
        "accent_alt": (255, 194, 72),
        "danger": (255, 96, 74),        # #FF604A coral alert
        "danger_soft": (255, 138, 120),
        "text": (245, 250, 255),
        "muted": (152, 178, 198),
        "ink": (10, 20, 30),
        "grid": (120, 230, 255, 13),
        "highlight_bg": (120, 230, 255),
        "highlight_fg": (10, 20, 30),
    },
    "noir-paper": {
        "name": "Noir Paper (Giấy báo sáng · Vox / NYT Editorial)",
        "light": True,
        "bg_dark": (239, 233, 221),     # #EFE9DD warm newsprint
        "bg_panel": (249, 246, 239),
        "bg_kraft": (218, 205, 180),
        "bg_cream": (246, 242, 234),
        "bg_wood": (76, 52, 34),
        "accent": (217, 38, 38),        # #D92626 editorial vermilion
        "accent_alt": (29, 91, 150),    # #1D5B96 ink blue
        "danger": (198, 24, 34),
        "danger_soft": (224, 72, 78),
        "text": (20, 22, 24),
        "muted": (96, 98, 102),
        "ink": (20, 22, 24),
        "grid": (20, 22, 24, 15),
        "highlight_bg": (246, 214, 74),
        "highlight_fg": (20, 22, 24),
    },
    "swiss-ivory": {
        "name": "Swiss Ivory (Tối giản Thuỵ Sĩ · Trắng ngà · Đỏ son)",
        "light": True,
        "bg_dark": (244, 241, 234),     # #F4F1EA swiss ivory
        "bg_panel": (255, 254, 250),
        "bg_kraft": (226, 220, 206),
        "bg_cream": (250, 248, 244),
        "bg_wood": (68, 46, 30),
        "accent": (225, 37, 27),        # #E1251B swiss red
        "accent_alt": (240, 180, 0),    # #F0B400 ochre gold
        "danger": (225, 37, 27),
        "danger_soft": (238, 86, 78),
        "text": (17, 18, 20),
        "muted": (92, 96, 104),
        "ink": (17, 18, 20),
        "grid": (17, 18, 20, 12),
        "highlight_bg": (240, 198, 42),
        "highlight_fg": (17, 18, 20),
    },
}

# 6 distinct visual style presets (geometry, card chrome, typography, background pattern)
STYLE_PRESETS: dict[str, dict[str, Any]] = {
    "finpath-classic": {
        "name": "Finpath Classic (Chuẩn 4 video mẫu · Băng keo nghiêng · Lưới 60px)",
        "default_palette": "finpath-lime",
        "bg_pattern": "grid",
        "card_radius": 20,
        "card_shadow": "soft",
        "corner_brackets": False,
        "tape_angle_mult": 1.0,
        "badge_shape": "tape",
        "headline_font": "extrabold",
        "number_font": "extrabold",
        "header_chrome": "none",
    },
    "terminal-hud": {
        "name": "Terminal HUD (Sàn Bloomberg · Khung góc chữ L · Font Mono · Scanline)",
        "default_palette": "bloomberg-terminal",
        "bg_pattern": "scanline",
        "card_radius": 4,
        "card_shadow": "none",
        "corner_brackets": True,
        "tape_angle_mult": 0.0,
        "badge_shape": "bracket",
        "headline_font": "extrabold",
        "number_font": "mono",
        "header_chrome": "ticker",
    },
    "paper-dossier": {
        "name": "Paper Dossier (Báo chí Vox/NYT · Nền giấy in · Viền mực sắc · Chấm halftone)",
        "default_palette": "noir-paper",
        "bg_pattern": "paper_dots",
        "card_radius": 6,
        "card_shadow": "hard",
        "corner_brackets": False,
        "tape_angle_mult": 0.0,
        "badge_shape": "rule",
        "headline_font": "condensed",
        "number_font": "condensed",
        "header_chrome": "masthead",
    },
    "kinetic-brutalist": {
        "name": "Kinetic Brutalist (Tạp chí năng lượng cao · Góc vuông 0px · Đổ bóng cứng · Condensed)",
        "default_palette": "cobalt-editorial",
        "bg_pattern": "stripes",
        "card_radius": 0,
        "card_shadow": "hard",
        "corner_brackets": False,
        "tape_angle_mult": 1.35,
        "badge_shape": "brutal",
        "headline_font": "condensed",
        "number_font": "condensed",
        "header_chrome": "hazard",
    },
    "cinema-noir": {
        "name": "Cinema Noir (Phim tài liệu điện ảnh · Ánh sáng spotlight · Vignette sâu)",
        "default_palette": "slate-copper",
        "bg_pattern": "spotlight",
        "card_radius": 14,
        "card_shadow": "soft",
        "corner_brackets": False,
        "tape_angle_mult": 0.35,
        "badge_shape": "tape",
        "headline_font": "extrabold",
        "number_font": "extrabold",
        "header_chrome": "none",
    },
    "clean-modern": {
        "name": "Clean Modern (Fintech tối giản · Bo tròn lớn · Nhãn Pill thẳng · Sạch sắc nét)",
        "default_palette": "arctic-ice",
        "bg_pattern": "minimal",
        "card_radius": 28,
        "card_shadow": "soft",
        "corner_brackets": False,
        "tape_angle_mult": 0.0,
        "badge_shape": "pill",
        "headline_font": "extrabold",
        "number_font": "extrabold",
        "header_chrome": "none",
    },
}

TRANSITION_TYPES = [
    "whip_up",
    "whip_down",
    "whip_left",
    "zoom_blur",
    "torn_wipe",
    "flash_hit",
    "hard_cut",
]

CAMERA_MOTIONS = [
    "push_in",
    "pull_out",
    "drift_right",
    "drift_up",
    "punch_settle",
]


def get_style(name: str | None) -> dict[str, Any]:
    if not name or name not in STYLE_PRESETS:
        return dict(STYLE_PRESETS["finpath-classic"])
    return dict(STYLE_PRESETS[name])


def get_palette(name: str | None, style_name: str | None = None) -> dict[str, Any]:
    st_key = style_name if (style_name and style_name in STYLE_PRESETS) else "finpath-classic"
    st = STYLE_PRESETS[st_key]
    if not name or name == "auto" or name not in PALETTES:
        pal_key = st["default_palette"] if (style_name and style_name in STYLE_PRESETS) else "finpath-lime"
    else:
        pal_key = name
    pal = dict(PALETTES[pal_key])
    pal["palette_name"] = pal_key
    pal["style_name"] = st_key
    pal["style"] = st
    ar, ag, ab = pal["accent"]
    luma = 0.299 * ar + 0.587 * ag + 0.114 * ab
    pal["accent_fg"] = (14, 16, 18) if luma > 145 else (250, 250, 250)
    br, bg, bb = pal["accent_alt"]
    luma_alt = 0.299 * br + 0.587 * bg + 0.114 * bb
    pal["accent_alt_fg"] = (14, 16, 18) if luma_alt > 145 else (250, 250, 250)
    return pal


# ---------------------------------------------------------------------------
# Typography loader (100% Vietnamese diacritics safe via repo local fonts)
# ---------------------------------------------------------------------------
_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}

FONT_MAP = {
    "extrabold": "BeVietnamPro-ExtraBold.ttf",
    "bold": "BeVietnamPro-Bold.ttf",
    "medium": "BeVietnamPro-Medium.ttf",
    "mono": "IBMPlexMono-Bold.ttf",
    "mono_reg": "IBMPlexMono-Regular.ttf",
    "condensed": "BarlowCondensed-ExtraBold.ttf",
    "condensed_bold": "BarlowCondensed-Bold.ttf",
    "sans": "Inter.ttf",
}


def load_font(style: str = "extrabold", size: int = 48) -> ImageFont.FreeTypeFont:
    key = (style, int(size))
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    fname = FONT_MAP.get(style, "BeVietnamPro-ExtraBold.ttf")
    candidates = [
        SHARED_FONTS / fname,
        SHARED_FONTS / "BeVietnamPro-Bold.ttf",
        SHARED_FONTS / "Inter.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ]
    for p in candidates:
        if p.exists():
            f = ImageFont.truetype(str(p), int(size))
            _FONT_CACHE[key] = f
            return f
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
    max_lines: int | None = None,
) -> list[str]:
    """Word-wrap Vietnamese text cleanly without clipping words or diacritics."""
    paragraphs = str(text or "").split("\n")
    lines: list[str] = []
    for para in paragraphs:
        words = para.split()
        if not words:
            lines.append("")
            continue
        cur = words[0]
        for w in words[1:]:
            cand = f"{cur} {w}"
            bbox = draw.textbbox((0, 0), cand, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                cur = cand
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        if lines:
            lines[-1] = lines[-1].rstrip(".,; ") + "…"
    return lines


def text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def draw_shadow_text(
    img: Image.Image,
    pos: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, ...],
    anchor: str = "la",
    shadow_offset: tuple[int, int] = (0, 5),
    shadow_alpha: int = 185,
    stroke_width: int = 0,
    stroke_fill: tuple[int, ...] = (10, 12, 14),
) -> None:
    """Draw crisp text with drop shadow (and optional outline) directly on image."""
    d = ImageDraw.Draw(img, "RGBA")
    x, y = int(round(pos[0])), int(round(pos[1]))
    sx, sy = shadow_offset
    if shadow_alpha > 0:
        d.text(
            (x + sx, y + sy),
            text,
            font=font,
            fill=(0, 0, 0, shadow_alpha),
            anchor=anchor,
            stroke_width=stroke_width,
            stroke_fill=(0, 0, 0, shadow_alpha) if stroke_width else None,
        )
    d.text(
        (x, y),
        text,
        font=font,
        fill=fill,
        anchor=anchor,
        stroke_width=stroke_width,
        stroke_fill=stroke_fill if stroke_width else None,
    )


# ---------------------------------------------------------------------------
# Animation easing, spring overshoot, and impact screen-shake math
# ---------------------------------------------------------------------------
def clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else x)


def progress(t: float, t0: float, dur: float) -> float:
    if dur <= 0.0:
        return 1.0 if t >= t0 else 0.0
    return clamp01((t - t0) / dur)


def ease_out_cubic(x: float) -> float:
    x = clamp01(x)
    return 1.0 - (1.0 - x) ** 3


def ease_in_out_cubic(x: float) -> float:
    x = clamp01(x)
    return 4 * x * x * x if x < 0.5 else 1.0 - ((-2 * x + 2) ** 3) / 2.0


def ease_out_expo(x: float) -> float:
    x = clamp01(x)
    return 1.0 if x >= 1.0 else 1.0 - math.pow(2.0, -10.0 * x)


def ease_out_back(x: float, overshoot: float = 1.65) -> float:
    """Crisp editorial pop-in with subtle overshoot bounce (Finpath sticker physics)."""
    x = clamp01(x)
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + overshoot * ((x - 1.0) ** 2)


def stamp_slam_scale(t: float, t_hit: float) -> tuple[float, float]:
    """Returns (scale, alpha) for a heavy rubber stamp slamming down at t_hit."""
    if t < t_hit - 0.14:
        return 2.4, 0.0
    if t < t_hit:
        p = clamp01((t - (t_hit - 0.14)) / 0.14)
        sc = 2.2 - 1.25 * (p * p)
        return sc, clamp01(p * 1.4)
    dt = t - t_hit
    if dt < 0.16:
        p = dt / 0.16
        sc = 0.95 + 0.05 * ease_out_back(p, 1.2)
        return sc, 1.0
    return 1.0, 1.0


def impact_shake(t: float, t_hit: float, amp: float = 14.0, dur: float = 0.28) -> tuple[int, int]:
    """Damped micro screen-shake triggered on stamp slam, title hit, or crash."""
    dt = t - t_hit
    if dt < 0.0 or dt > dur:
        return 0, 0
    decay = math.exp(-dt * 12.5)
    dx = int(round(math.sin(dt * 82.0) * amp * decay))
    dy = int(round(math.cos(dt * 97.0) * amp * 0.72 * decay))
    return dx, dy


# ---------------------------------------------------------------------------
# Real motion blur & self-contained scene edge transitions
# ---------------------------------------------------------------------------
def directional_blur(img: Image.Image, radius: int, axis: str = "y") -> Image.Image:
    """Fast NumPy vectorized directional motion blur for authentic whip-pan transitions."""
    r = int(max(0, min(42, radius)))
    if r <= 1:
        return img
    arr = np.asarray(img, dtype=np.float32)
    k = 2 * r + 1
    if axis == "y":
        pad = np.pad(arr, ((r, r), (0, 0), (0, 0)), mode="edge")
        cs = np.cumsum(pad, axis=0)
        cs = np.concatenate([np.zeros((1, arr.shape[1], arr.shape[2]), dtype=np.float32), cs], axis=0)
        out = (cs[k:] - cs[:-k]) / k
    else:
        pad = np.pad(arr, ((0, 0), (r, r), (0, 0)), mode="edge")
        cs = np.cumsum(pad, axis=1)
        cs = np.concatenate([np.zeros((arr.shape[0], 1, arr.shape[2]), dtype=np.float32), cs], axis=1)
        out = (cs[:, k:] - cs[:, :-k]) / k
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode=img.mode)


def radial_zoom_blur(img: Image.Image, strength: float) -> Image.Image:
    """Fast multi-tap radial zoom blur (Finpath satellite zoom-through effect)."""
    s = clamp01(strength)
    if s <= 0.04:
        return img
    w, h = img.size
    base = np.asarray(img, dtype=np.float32)
    acc = base.copy()
    taps = 4
    for i in range(1, taps + 1):
        sc = 1.0 + s * 0.14 * (i / taps)
        nw, nh = int(w * sc), int(h * sc)
        zoomed = img.resize((nw, nh), Image.Resampling.BILINEAR)
        x0 = (nw - w) // 2
        y0 = (nh - h) // 2
        cropped = zoomed.crop((x0, y0, x0 + w, y0 + h))
        acc += np.asarray(cropped, dtype=np.float32)
    acc /= (taps + 1)
    return Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8), mode=img.mode)


def apply_camera_and_transitions(
    frame: Image.Image,
    t: float,
    dur: float,
    camera: str = "push_in",
    trans_in: str = "whip_up",
    trans_out: str = "whip_up",
    shake_events: list[tuple[float, float]] | None = None,
    seed: int = 0,
) -> Image.Image:
    """Applies subtle continuous camera life, impact shakes, and crisp motion-blur edge transitions."""
    u = clamp01(t / max(0.001, dur))
    w, h = frame.size

    scale = 1.0
    dx, dy = 0.0, 0.0
    if camera == "push_in":
        scale = 1.0 + 0.045 * u
    elif camera == "pull_out":
        scale = 1.05 - 0.045 * u
    elif camera == "drift_right":
        scale = 1.035
        dx = -16.0 + 32.0 * u
    elif camera == "drift_up":
        scale = 1.035
        dy = 16.0 - 32.0 * u
    elif camera == "punch_settle":
        scale = 1.06 - 0.05 * ease_out_expo(clamp01(t / 0.55)) + 0.025 * u

    if shake_events:
        for th, amp in shake_events:
            sx, sy = impact_shake(t, th, amp=amp)
            dx += sx
            dy += sy

    # Self-contained edge transitions enable lossless -c:v copy segment splicing.
    in_dur = min(0.28, dur * 0.18)
    out_dur = min(0.22, dur * 0.15)
    blur_axis = None
    blur_rad = 0
    zoom_strength = 0.0
    flash_alpha = 0.0
    torn_p: float | None = None

    if t < in_dur and trans_in != "hard_cut":
        p = ease_out_cubic(t / max(0.001, in_dur))
        rem = 1.0 - p
        if trans_in == "whip_up":
            dy += rem * 380.0
            blur_axis, blur_rad = "y", int(rem * 28)
        elif trans_in == "whip_down":
            dy -= rem * 380.0
            blur_axis, blur_rad = "y", int(rem * 28)
        elif trans_in == "whip_left":
            dx += rem * 340.0
            blur_axis, blur_rad = "x", int(rem * 26)
        elif trans_in == "zoom_blur":
            scale *= (1.0 + rem * 0.34)
            zoom_strength = rem * 0.95
        elif trans_in == "flash_hit":
            scale *= (1.0 + rem * 0.12)
            flash_alpha = rem * 0.55
        elif trans_in == "torn_wipe":
            torn_p = p

    t_rem = dur - t
    if t_rem < out_dur and trans_out != "hard_cut":
        p = ease_in_out_cubic(1.0 - t_rem / max(0.001, out_dur))
        if trans_out == "whip_up":
            dy -= p * 340.0
            blur_axis, blur_rad = "y", max(blur_rad, int(p * 26))
        elif trans_out == "whip_down":
            dy += p * 340.0
            blur_axis, blur_rad = "y", max(blur_rad, int(p * 26))
        elif trans_out == "whip_left":
            dx -= p * 300.0
            blur_axis, blur_rad = "x", max(blur_rad, int(p * 24))
        elif trans_out == "zoom_blur":
            scale *= (1.0 + p * 0.36)
            zoom_strength = max(zoom_strength, p * 0.95)

    out = frame
    if abs(scale - 1.0) > 0.001 or abs(dx) > 0.5 or abs(dy) > 0.5:
        nw, nh = max(w, int(round(w * scale))), max(h, int(round(h * scale)))
        scaled = out.resize((nw, nh), Image.Resampling.BILINEAR) if (nw != w or nh != h) else out
        cx = (nw - w) // 2 - int(round(dx))
        cy = (nh - h) // 2 - int(round(dy))
        if 0 <= cx <= nw - w and 0 <= cy <= nh - h:
            out = scaled.crop((cx, cy, cx + w, cy + h))
        else:
            canvas = Image.new("RGB", (w, h), (14, 16, 18))
            canvas.paste(scaled, (-cx, -cy))
            out = canvas

    if blur_axis and blur_rad > 1:
        out = directional_blur(out, blur_rad, axis=blur_axis)
    if zoom_strength > 0.05:
        out = radial_zoom_blur(out, zoom_strength)

    if torn_p is not None and torn_p < 0.99:
        cut_y = int(h * (1.0 - torn_p))
        arr = np.asarray(out).copy()
        xs = np.arange(w)
        jag = (np.sin(xs * 0.045 + seed) * 14 + np.sin(xs * 0.13 + seed * 2) * 7).astype(np.int32)
        ys = np.arange(h)[:, None]
        edge = cut_y + jag[None, :]
        arr[ys < edge - 7] = (14, 16, 18)
        lip = (ys >= edge - 7) & (ys <= edge)
        arr[lip] = (234, 229, 218)
        out = Image.fromarray(arr, mode="RGB")

    if flash_alpha > 0.02:
        arr = np.asarray(out, dtype=np.float32)
        arr = arr * (1.0 - flash_alpha) + 255.0 * flash_alpha
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

    return out


# ---------------------------------------------------------------------------
# Stage background texture cache (fast, high-craft, zero flat fills!)
# ---------------------------------------------------------------------------
_STAGE_CACHE: dict[tuple[Any, ...], Image.Image] = {}


def _add_vignette_and_grain(arr: np.ndarray, vignette: float = 0.42, grain: float = 5.5, seed: int = 11) -> np.ndarray:
    h, w = arr.shape[:2]
    yy, xx = np.ogrid[:h, :w]
    nx = (xx - w * 0.5) / (w * 0.5)
    ny = (yy - h * 0.5) / (h * 0.5)
    dist2 = nx * nx + ny * ny
    vig = np.clip(1.0 - vignette * np.maximum(0.0, dist2 - 0.25), 0.28, 1.0)[..., None]
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, grain, size=(h // 2, w // 2, 1)).astype(np.float32)
    noise = np.repeat(np.repeat(noise, 2, axis=0), 2, axis=1)[:h, :w]
    out = arr.astype(np.float32) * vig + noise
    return np.clip(out, 0, 255).astype(np.uint8)


def make_dark_grid_stage(pal: dict[str, Any], seed: int = 1, glow_pos: tuple[float, float] = (0.5, 0.35)) -> Image.Image:
    st = pal.get("style") or STYLE_PRESETS["finpath-classic"]
    pattern = st.get("bg_pattern", "grid")
    is_light = bool(pal.get("light", False))
    key = ("dark", pal["bg_dark"], pal["accent"], pattern, is_light, seed, glow_pos)
    if key in _STAGE_CACHE:
        return _STAGE_CACHE[key].copy()
    base = np.full((H, W, 3), pal["bg_dark"], dtype=np.float32)
    yy, xx = np.ogrid[:H, :W]
    gx, gy = glow_pos[0] * W, glow_pos[1] * H
    r2 = ((xx - gx) / (W * 0.65)) ** 2 + ((yy - gy) / (H * 0.45)) ** 2
    if not is_light:
        glow_amp = 0.14 if pattern == "spotlight" else (0.04 if pattern == "minimal" else 0.085)
        glow = np.exp(-r2 * (1.4 if pattern == "spotlight" else 1.9))[..., None] * glow_amp
        base += glow * np.array(pal["accent"], dtype=np.float32)
    grid_alpha = pal["grid"][3] / 255.0
    grid_rgb = np.array(pal["grid"][:3], dtype=np.float32)
    if pattern == "grid":
        base[::60, :, :] = base[::60, :, :] * (1 - grid_alpha) + grid_rgb * grid_alpha
        base[:, ::60, :] = base[:, ::60, :] * (1 - grid_alpha) + grid_rgb * grid_alpha
    elif pattern == "scanline":
        base[::48, :, :] = base[::48, :, :] * (1 - grid_alpha) + grid_rgb * grid_alpha
        base[:, ::48, :] = base[:, ::48, :] * (1 - grid_alpha) + grid_rgb * grid_alpha
        base[::4, :, :] *= 0.94
    elif pattern == "paper_dots":
        base[::28, ::28, :] = base[::28, ::28, :] * 0.84 + grid_rgb * 0.16
        base[1::28, 1::28, :] = base[1::28, 1::28, :] * 0.88 + grid_rgb * 0.12
    elif pattern == "stripes":
        base[::90, :, :] = base[::90, :, :] * (1 - grid_alpha * 1.4) + grid_rgb * (grid_alpha * 1.4)
        base[:, ::90, :] = base[:, ::90, :] * (1 - grid_alpha * 1.6) + grid_rgb * (grid_alpha * 1.6)
    elif pattern == "minimal":
        base[::80, ::80, :] = base[::80, ::80, :] * (1 - grid_alpha) + grid_rgb * grid_alpha
    vig = 0.14 if is_light else (0.58 if pattern == "spotlight" else (0.28 if pattern == "minimal" else 0.45))
    gr = 3.2 if is_light else (2.2 if pattern == "minimal" else 4.2)
    arr = _add_vignette_and_grain(np.clip(base, 0, 255), vignette=vig, grain=gr, seed=seed + 10)
    img = Image.fromarray(arr, mode="RGB")
    if len(_STAGE_CACHE) < 64:
        _STAGE_CACHE[key] = img
    return img.copy()


def make_kraft_stage(pal: dict[str, Any], seed: int = 2, split_y: int | None = None, top_dark: bool = False) -> Image.Image:
    """Warm tactile kraft/cream paper stage, optionally with Finpath jagged white-edged torn split."""
    key = ("kraft", pal["bg_kraft"], pal["bg_dark"], seed, split_y, top_dark)
    if key in _STAGE_CACHE:
        return _STAGE_CACHE[key].copy()
    rng = np.random.default_rng(seed + 40)
    base = np.full((H, W, 3), pal["bg_kraft"], dtype=np.float32)
    fibers = rng.normal(0.0, 5.5, size=(H, 1, 1)).astype(np.float32)
    speck = rng.normal(0.0, 6.0, size=(H // 2, W // 2, 1)).astype(np.float32)
    speck = np.repeat(np.repeat(speck, 2, axis=0), 2, axis=1)[:H, :W]
    base = np.clip(base + fibers * 0.45 + speck, 0, 255)
    arr = _add_vignette_and_grain(base, vignette=0.28, grain=3.0, seed=seed + 41)

    if split_y is not None:
        dark = np.asarray(make_dark_grid_stage(pal, seed=seed))
        xs = np.arange(W)
        jag = (
            np.sin(xs * 0.032 + seed) * 11
            + np.sin(xs * 0.095 + seed * 3) * 5
            + np.cos(xs * 0.21 + seed * 5) * 2.5
        ).astype(np.int32)
        ys = np.arange(H)[:, None]
        edge = int(split_y) + jag[None, :]
        if top_dark:
            arr[ys < edge] = dark[ys < edge]
            lip = (ys >= edge - 6) & (ys <= edge + 2)
        else:
            arr[ys > edge] = dark[ys > edge]
            lip = (ys >= edge - 2) & (ys <= edge + 6)
        arr[lip] = (238, 233, 224)

    img = Image.fromarray(arr, mode="RGB")
    _STAGE_CACHE[key] = img
    return img.copy()


def make_wood_desk_stage(pal: dict[str, Any], seed: int = 3) -> Image.Image:
    """Top-down dark walnut wooden desk (seen in Vietjet dossier/contract/stamp scenes)."""
    key = ("wood", pal["bg_wood"], seed)
    if key in _STAGE_CACHE:
        return _STAGE_CACHE[key].copy()
    rng = np.random.default_rng(seed + 77)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    grain = (
        np.sin(y * 145.0 + np.sin(x * 7.5 + seed) * 2.8) * 0.45
        + np.sin(y * 340.0 + np.cos(x * 13.0) * 1.4) * 0.25
        + np.sin(y * 36.0 + x * 2.0) * 0.30
    )
    plank_bias = np.zeros((H, 1), dtype=np.float32)
    plank_h = H // 5
    for p in range(5):
        y0, y1 = p * plank_h, min(H, (p + 1) * plank_h)
        plank_bias[y0:y1, 0] = rng.uniform(-7.0, 7.0)
        if y0 > 0:
            plank_bias[max(0, y0 - 2):min(H, y0 + 2), 0] = -24.0

    r0, g0, b0 = pal["bg_wood"]
    r = r0 + grain * 15.0 + plank_bias
    g = g0 + grain * 10.5 + plank_bias * 0.72
    b = b0 + grain * 6.5 + plank_bias * 0.48
    arr = np.stack([r, g, b], axis=-1)
    arr = _add_vignette_and_grain(np.clip(arr, 0, 255), vignette=0.42, grain=3.2, seed=seed + 78)
    img = Image.fromarray(arr, mode="RGB")
    _STAGE_CACHE[key] = img
    return img.copy()


def fit_cover(img: Image.Image, tw: int, th: int) -> Image.Image:
    """Aspect-preserving center-crop cover resize."""
    src = img.convert("RGB")
    sw, sh = src.size
    if sw <= 0 or sh <= 0:
        return Image.new("RGB", (tw, th), (18, 20, 22))
    scale = max(tw / sw, th / sh)
    nw, nh = max(tw, int(round(sw * scale))), max(th, int(round(sh * scale)))
    resized = src.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    return resized.crop((x0, y0, x0 + tw, y0 + th))


def make_procedural_satellite_stage(
    pal: dict[str, Any],
    seed: int = 4,
    mode: str = "region",
    custom_img: Image.Image | None = None,
) -> Image.Image:
    """Dark graded satellite backdrop: uses real Esri/user image if supplied, else rich
    multi-octave procedural dark satellite earth/urban texture (so offline v1 ALWAYS looks crisp)."""
    if custom_img is not None:
        ckey = ("custom_sat", id(custom_img), custom_img.size, seed)
        if ckey in _STAGE_CACHE:
            return _STAGE_CACHE[ckey].copy()
        img = fit_cover(custom_img, W, H)
        img = ImageEnhance.Color(img).enhance(0.68)
        img = ImageEnhance.Brightness(img).enhance(0.62)
        img = ImageEnhance.Contrast(img).enhance(1.18)
        arr = _add_vignette_and_grain(np.asarray(img), vignette=0.38, grain=3.0, seed=seed)
        out = Image.fromarray(arr, mode="RGB")
        if len(_STAGE_CACHE) < 48:
            _STAGE_CACHE[ckey] = out
        return out.copy()

    key = ("proc_sat", mode, seed)
    if key in _STAGE_CACHE:
        return _STAGE_CACHE[key].copy()

    rng = np.random.default_rng(seed + 101)
    sh, sw = H // 4, W // 4
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    nx, ny = xx / sw, yy / sh
    f = (
        np.sin(nx * 6.2 + seed) * np.cos(ny * 5.4 - seed * 0.7) * 0.40
        + np.sin((nx + ny) * 14.0 + seed * 1.3) * 0.22
        + np.cos((nx * 1.7 - ny * 1.3) * 24.0) * 0.14
    )
    n_lo = rng.normal(0.0, 0.25, size=(sh // 6 + 2, sw // 6 + 2)).astype(np.float32)
    n_img = Image.fromarray(((np.clip(n_lo, -1, 1) + 1) * 127.5).astype(np.uint8)).resize((sw, sh), Image.Resampling.BICUBIC)
    f = f + (np.asarray(n_img, dtype=np.float32) / 127.5 - 1.0) * 0.55

    if mode == "city":
        base = np.zeros((sh, sw, 3), dtype=np.float32)
        base[..., 0] = 24 + np.clip(f * 18, -10, 18)
        base[..., 1] = 28 + np.clip(f * 20, -10, 20)
        base[..., 2] = 26 + np.clip(f * 16, -10, 16)
        road_img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).resize((W, H), Image.Resampling.BICUBIC)
        d = ImageDraw.Draw(road_img, "RGBA")
        river_pts = []
        for ry in range(-40, H + 80, 70):
            rx = int(W * 0.66 + math.sin(ry * 0.0042 + seed) * 165)
            river_pts.append((rx, ry))
        d.line(river_pts, fill=(13, 21, 27, 235), width=130)
        d.line(river_pts, fill=(18, 30, 38, 190), width=95)
        for _ in range(95):
            x0 = int(rng.integers(0, W))
            y0 = int(rng.integers(0, H))
            ang = float(rng.choice([0.12, 0.48, 1.57, 1.95, -0.35])) + float(rng.uniform(-0.08, 0.08))
            ln = int(rng.integers(140, 520))
            x1, y1 = int(x0 + math.cos(ang) * ln), int(y0 + math.sin(ang) * ln)
            col = (52, 58, 52, 95) if rng.random() > 0.25 else (76, 82, 68, 120)
            d.line([(x0, y0), (x1, y1)], fill=col, width=int(rng.choice([2, 3, 5])))
        for _ in range(180):
            lx, ly = int(rng.integers(20, W - 20)), int(rng.integers(20, H - 20))
            d.ellipse((lx - 2, ly - 2, lx + 2, ly + 2), fill=(190, 205, 145, 70))
        arr = _add_vignette_and_grain(np.asarray(road_img), vignette=0.45, grain=3.5, seed=seed + 102)
        img = Image.fromarray(arr, mode="RGB")
    else:
        land = f > 0.05
        r = np.where(land, 30 + f * 34, 10 + (f + 1.0) * 8)
        g = np.where(land, 42 + f * 38, 22 + (f + 1.0) * 12)
        b = np.where(land, 29 + f * 22, 36 + (f + 1.0) * 15)
        small = np.stack([np.clip(r, 6, 95), np.clip(g, 12, 110), np.clip(b, 14, 90)], axis=-1).astype(np.uint8)
        up = Image.fromarray(small, mode="RGB").resize((W, H), Image.Resampling.BICUBIC)
        arr = _add_vignette_and_grain(np.asarray(up), vignette=0.42, grain=3.5, seed=seed + 103)
        img = Image.fromarray(arr, mode="RGB")

    _STAGE_CACHE[key] = img
    return img.copy()


def make_broll_stage(
    bg_img: Image.Image | None,
    pal: dict[str, Any],
    bw: bool = False,
    blur_radius: float = 5.0,
    scrim: float = 0.56,
    seed: int = 5,
) -> Image.Image:
    """Cinematic full-bleed darkened/blurred B-roll photo or video frame backdrop."""
    if bg_img is None:
        return make_dark_grid_stage(pal, seed=seed)
    ckey = ("custom_broll", id(bg_img), bg_img.size, bw, round(blur_radius, 1), round(scrim, 2), seed)
    if ckey in _STAGE_CACHE:
        return _STAGE_CACHE[ckey].copy()
    img = fit_cover(bg_img, W, H)
    img = ImageEnhance.Color(img).enhance(0.12 if bw else 0.82)
    if blur_radius > 0.4:
        img = img.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    arr = np.asarray(img, dtype=np.float32)
    arr = arr * (1.0 - clamp01(scrim)) + np.array(pal["bg_dark"], dtype=np.float32) * clamp01(scrim) * 0.5
    arr = _add_vignette_and_grain(np.clip(arr, 0, 255), vignette=0.42, grain=3.0, seed=seed)
    out = Image.fromarray(arr, mode="RGB")
    if len(_STAGE_CACHE) < 48:
        _STAGE_CACHE[ckey] = out
    return out.copy()


# ---------------------------------------------------------------------------
# Anti-repeat style planner (compatible with VidSkill's 100-video uniqueness gate)
# ---------------------------------------------------------------------------
def _load_history(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def plan_style(
    storyboard_path: Path,
    history_path: Path = DEFAULT_HISTORY,
    palette_override: str | None = None,
    style_override: str | None = None,
) -> dict[str, Any]:
    sb = json.loads(storyboard_path.read_text(encoding="utf-8"))
    hist = _load_history(history_path)
    used_sigs = {h.get("signature") for h in hist}
    recent_palettes = [h.get("palette") for h in hist[-3:]]
    recent_styles = [h.get("style") for h in hist[-2:]]

    style_names = list(STYLE_PRESETS.keys())
    chosen_style = style_override or sb.get("style")
    if not chosen_style or chosen_style == "auto":
        if not hist:
            chosen_style = "finpath-classic"
        else:
            scands = [s for s in style_names if s not in recent_styles] or style_names
            chosen_style = scands[len(hist) % len(scands)]
    elif chosen_style not in STYLE_PRESETS:
        chosen_style = "finpath-classic"

    pal_names = list(PALETTES.keys())
    chosen_pal = palette_override or sb.get("palette")
    if not chosen_pal or chosen_pal == "auto":
        if style_override and style_override in STYLE_PRESETS:
            chosen_pal = STYLE_PRESETS[chosen_style]["default_palette"]
        elif not hist:
            chosen_pal = STYLE_PRESETS[chosen_style]["default_palette"]
        else:
            candidates = [p for p in pal_names if p not in recent_palettes] or pal_names
            chosen_pal = candidates[len(hist) % len(candidates)]

    rng = random.Random(hashlib.sha256(f"{sb.get('title','')}-{len(hist)}".encode()).hexdigest())
    default_trans = rng.choice(["whip_up", "zoom_blur", "whip_left"])
    seed = int(hashlib.sha256(f"{sb.get('slug', sb.get('title',''))}-{len(hist)}".encode()).hexdigest()[:8], 16) % 100000

    scenes = sb.get("scenes", [])
    prev_trans = None
    for idx, sc in enumerate(scenes):
        if "camera" not in sc:
            sc["camera"] = CAMERA_MOTIONS[(idx + seed) % len(CAMERA_MOTIONS)]
        if "transition_in" not in sc:
            if idx == 0:
                sc["transition_in"] = "zoom_blur" if sc.get("type") == "satellite_zoom_hook" else "hard_cut"
            else:
                tr_pool = [t for t in TRANSITION_TYPES[:-1] if t != prev_trans]
                sc["transition_in"] = tr_pool[(idx + seed) % len(tr_pool)]
        prev_trans = sc["transition_in"]

    sig = hashlib.sha1(f"{chosen_style}:{chosen_pal}:{default_trans}:{seed}:{len(scenes)}".encode()).hexdigest()[:12]
    while sig in used_sigs:
        seed += 1
        sig = hashlib.sha1(f"{chosen_style}:{chosen_pal}:{default_trans}:{seed}:{len(scenes)}".encode()).hexdigest()[:12]

    sb["style"] = chosen_style
    sb["palette"] = chosen_pal
    sb["style_seed"] = seed
    sb["style_signature"] = sig
    storyboard_path.write_text(json.dumps(sb, ensure_ascii=False, indent=2), encoding="utf-8")

    history_path.parent.mkdir(parents=True, exist_ok=True)
    with history_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps({
            "ts": datetime.now(timezone.utc).isoformat(),
            "slug": sb.get("slug", storyboard_path.parent.name),
            "style": chosen_style,
            "palette": chosen_pal,
            "seed": seed,
            "signature": sig,
        }, ensure_ascii=False) + "\n")

    return {"style": chosen_style, "palette": chosen_pal, "seed": seed, "signature": sig, "scenes": len(scenes)}


def main():
    ap = argparse.ArgumentParser(description="Finpath Editorial style planner")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_plan = sub.add_parser("plan")
    p_plan.add_argument("storyboard", type=Path)
    p_plan.add_argument("--style", default=None)
    p_plan.add_argument("--palette", default=None)
    p_plan.add_argument("--history", type=Path, default=DEFAULT_HISTORY)
    sub.add_parser("palettes")
    sub.add_parser("styles")
    args = ap.parse_args()
    if args.cmd == "palettes":
        for k, v in PALETTES.items():
            mode = "LIGHT" if v.get("light") else "DARK "
            print(f"  {k:20s} [{mode}] — {v['name']}")
    elif args.cmd == "styles":
        for k, v in STYLE_PRESETS.items():
            print(f"  {k:20s} (mặc định: {v['default_palette']:18s}) — {v['name']}")
    elif args.cmd == "plan":
        res = plan_style(args.storyboard, args.history, args.palette, args.style)
        print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
