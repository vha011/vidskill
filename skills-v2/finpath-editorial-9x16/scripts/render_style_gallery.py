#!/usr/bin/env python3
"""Render a crisp 4x2 visual comparison sheet showcasing Finpath Editorial 9:16
style presets & color combos side by side.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from finpath_assets import MediaPool
from finpath_scenes import render_scene_frame
from finpath_style import get_palette, load_font

GALLERY_COMBOS = [
    ("finpath-classic", "finpath-lime", "bar_chart", "1. CLASSIC × FINPATH LIME"),
    ("terminal-hud", "bloomberg-terminal", "bar_chart", "2. TERMINAL HUD × BLOOMBERG"),
    ("paper-dossier", "noir-paper", "tier_table", "3. PAPER DOSSIER × NOIR PAPER"),
    ("kinetic-brutalist", "cobalt-editorial", "flow_network", "4. BRUTALIST × COBALT & SUN"),
    ("cinema-noir", "slate-copper", "line_chart", "5. CINEMA NOIR × SLATE COPPER"),
    ("clean-modern", "arctic-ice", "tier_table", "6. CLEAN MODERN × ARCTIC ICE"),
    ("finpath-classic", "cyber-violet", "kinetic_equation", "7. CLASSIC × CYBER VIOLET"),
    ("paper-dossier", "swiss-ivory", "bar_chart", "8. PAPER DOSSIER × SWISS IVORY"),
]

DEMO_SCENES = {
    "bar_chart": {
        "id": "s04",
        "type": "bar_chart",
        "stage": "dark",
        "kicker": "BIÊN LỢI NHUẬN NGÀNH",
        "headline": "TẦNG GIÁ TRỊ QUYẾT ĐỊNH TẤT CẢ",
        "unit": "%",
        "callout": "GẤP 6 LẦN",
        "bars": [
            {"label": "LẮP RÁP", "value": 8, "display": "8%", "danger": True},
            {"label": "LINH KIỆN", "value": 19, "display": "19%"},
            {"label": "PHẦN MỀM", "value": 34, "display": "34%"},
            {"label": "CÔNG NGHỆ", "value": 48, "display": "48%", "highlight": True},
        ],
        "source": "Phân tích chuỗi giá trị 2026",
        "transition_in": "hard_cut",
    },
    "line_chart": {
        "id": "s05",
        "type": "line_chart",
        "stage": "dark",
        "kicker": "XU HƯỚNG DÒNG VỐN",
        "headline": "GIẢI NGÂN TĂNG TỐC QUA 4 NĂM",
        "unit": " TỶ $",
        "callout": "+185% TĂNG TRƯỞNG",
        "points": [
            {"label": "2022", "value": 18, "display": "18 TỶ"},
            {"label": "2023", "value": 27, "display": "27 TỶ"},
            {"label": "2024", "value": 39, "display": "39 TỶ", "note": "ĐỘT PHÁ"},
            {"label": "2025", "value": 51, "display": "51 TỶ"},
        ],
        "source": "Báo cáo vĩ mô 2026",
        "transition_in": "hard_cut",
    },
    "tier_table": {
        "id": "s06",
        "type": "tier_table",
        "stage": "dark",
        "kicker": "CẤU TRÚC PHÂN TẦNG",
        "headline": "BA CẤP ĐỘ CẠNH TRANH THỊ TRƯỜNG",
        "rows": [
            {"name": "GIA CÔNG GIÁ RẺ", "price": "BIÊN 6%", "note": "Dễ bị thay thế", "danger": True},
            {"name": "NHÀ CUNG ỨNG CẤP 1", "price": "BIÊN 20%", "note": "Đạt chuẩn toàn cầu"},
            {"name": "LÀM CHỦ LÕI", "price": "BIÊN 45%", "note": "Định giá & tăng trưởng cao", "highlight": True},
        ],
        "callout": "BƯỚC NHẢY QUYẾT ĐỊNH",
        "source": "Dữ liệu ngành 2026",
        "transition_in": "hard_cut",
    },
    "flow_network": {
        "id": "s07",
        "type": "flow_network",
        "stage": "dark",
        "kicker": "CƠ CHẾ VẬN HÀNH",
        "headline": "BA ĐỘNG CƠ TĂNG TRƯỞNG MỚI",
        "nodes": [
            {"title": "HẠ TẦNG & ĐIỆN SẠCH", "sub": "Cảng nước sâu + logistics", "icon": "factory"},
            {"title": "CHUỖI CUNG ỨNG NỘI", "sub": "Chuyển giao công nghệ lõi", "icon": "bank"},
            {"title": "THƯƠNG HIỆU TOÀN CẦU", "sub": "Nắm trọn biên lợi nhuận", "icon": "gold_bar", "highlight": True},
        ],
        "source": "Hồ sơ chiến lược",
        "transition_in": "hard_cut",
    },
    "kinetic_equation": {
        "id": "s08",
        "type": "kinetic_equation",
        "stage": "dark",
        "kicker": "CÔNG THỨC BỨT PHÁ",
        "headline": "CHÌA KHOÁ THẬP KỶ TỚI",
        "items": [
            {"title": "VỐN & CÔNG NGHỆ", "sub": "Đòn bẩy tăng tốc ban đầu", "icon": "cargo_ship"},
            {"operator": "+", "title": "QUẢN TRỊ TỰ CHỦ", "sub": "Làm chủ R&D & thị trường", "icon": "vault"},
            {"operator": "=", "title": "SIÊU LỢI THẾ", "sub": "Tăng trưởng bền vững", "icon": "diamond", "result": True},
        ],
        "cta_badge": "FOLLOW ĐỂ XEM PHẦN 2",
        "transition_in": "hard_cut",
    },
}


def build_gallery(out_path: Path) -> Path:
    cols, rows = 4, 2
    tw, th = 360, 640
    pad, header_h = 18, 42
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + header_h + pad) + pad), (10, 12, 14))
    ds = ImageDraw.Draw(sheet)
    f_lbl = load_font("mono", 16)
    media = MediaPool(SCRIPT_DIR.parent)

    for idx, (st_name, pal_name, stype, label) in enumerate(GALLERY_COMBOS):
        pal = get_palette(pal_name, st_name)
        sc = dict(DEMO_SCENES[stype])
        frame = render_scene_frame(
            scene=sc,
            t=2.5,
            dur=3.4,
            pal=pal,
            media=media,
            seed=10 + idx * 7,
            caption_mode="off",
            trans_out="hard_cut",
        )
        r, c = divmod(idx, cols)
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + header_h + pad)
        ds.rectangle((x0, y0, x0 + tw, y0 + header_h), fill=(24, 28, 34))
        ac = pal["accent"]
        ds.rectangle((x0, y0, x0 + 8, y0 + header_h), fill=ac)
        ds.text((x0 + 16, y0 + header_h // 2), label, font=f_lbl, fill=(242, 246, 248), anchor="lm")
        sheet.paste(frame.resize((tw, th), Image.Resampling.LANCZOS), (x0, y0 + header_h))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    print(f"Style gallery saved: {out_path}")
    return out_path


def main() -> None:
    ap = argparse.ArgumentParser(description="Render Finpath style & palette comparison gallery")
    ap.add_argument(
        "--out",
        type=Path,
        default=SCRIPT_DIR.parent / "examples" / "style-gallery" / "style_gallery.jpg",
    )
    args = ap.parse_args()
    build_gallery(args.out)


if __name__ == "__main__":
    main()
