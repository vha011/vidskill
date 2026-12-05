"""Kho phong cách, góc quay camera, kiểu mở đầu, nhịp kịch bản & xoay vòng chống lặp cho bds-review-sales."""
import json
import os

PROPERTY_TYPES = {
    "nha-pho": {
        "label": "nhà phố",
        "site_label": "VỊ TRÍ CĂN NHÀ",
        "card_title": "THÔNG TIN CĂN NHÀ",
        "cta_action": "xem nhà thực tế",
        "preferred_styles": ["luxury-noir", "warm-home", "street-reel", "editorial-ivory"],
        "default_flow": "property-tour",
        "default_hook": "media-hero",
    },
    "biet-thu": {
        "label": "biệt thự",
        "site_label": "VỊ TRÍ BIỆT THỰ",
        "card_title": "THÔNG TIN BIỆT THỰ",
        "cta_action": "xem biệt thự thực tế",
        "preferred_styles": ["luxury-noir", "warm-home", "editorial-ivory"],
        "default_flow": "property-tour",
        "default_hook": "media-hero",
    },
    "can-ho": {
        "label": "căn hộ",
        "site_label": "VỊ TRÍ CĂN HỘ",
        "card_title": "THÔNG TIN CĂN HỘ",
        "cta_action": "xem căn hộ thực tế",
        "preferred_styles": ["luxury-noir", "editorial-ivory", "warm-home", "street-reel"],
        "default_flow": "property-tour",
        "default_hook": "media-hero",
    },
    "dat-le": {
        "label": "lô đất",
        "site_label": "VỊ TRÍ LÔ ĐẤT",
        "card_title": "THÔNG TIN LÔ ĐẤT",
        "cta_action": "xem đất thực tế",
        "preferred_styles": ["satellite-sales", "modern-blueprint", "editorial-ivory", "street-reel"],
        "default_flow": "location-first",
        "default_hook": "satellite-drop",
    },
    "quy-dat": {
        "label": "quỹ đất",
        "site_label": "VỊ TRÍ QUỸ ĐẤT",
        "card_title": "THÔNG TIN QUỸ ĐẤT",
        "cta_action": "xem đất thực tế",
        "preferred_styles": ["satellite-sales", "modern-blueprint", "editorial-ivory"],
        "default_flow": "investor-brief",
        "default_hook": "satellite-drop",
    },
    "mat-bang": {
        "label": "mặt bằng",
        "site_label": "VỊ TRÍ MẶT BẰNG",
        "card_title": "THÔNG TIN MẶT BẰNG",
        "cta_action": "xem mặt bằng thực tế",
        "preferred_styles": ["modern-blueprint", "editorial-ivory", "street-reel", "luxury-noir"],
        "default_flow": "investor-brief",
        "default_hook": "split-showcase",
    },
}

PROPERTY_ALIASES = {
    "nha": "nha-pho", "nha-pho": "nha-pho", "nha-rieng": "nha-pho", "nha-hem": "nha-pho",
    "nha-mat-tien": "nha-pho", "nha-cap-4": "nha-pho", "nha-o": "nha-pho",
    "biet-thu": "biet-thu", "villa": "biet-thu", "nha-vuon": "biet-thu",
    "can-ho": "can-ho", "chung-cu": "can-ho", "penthouse": "can-ho", "studio": "can-ho",
    "dat": "dat-le", "dat-le": "dat-le", "dat-nen": "dat-le", "lo-dat": "dat-le",
    "dat-tho-cu": "dat-le", "dat-vuon": "dat-le",
    "quy-dat": "quy-dat", "phan-lo": "quy-dat", "du-an": "quy-dat",
    "mat-bang": "mat-bang", "shophouse": "mat-bang", "kho-xuong": "mat-bang", "nha-xuong": "mat-bang",
}

HOOKS = {
    "satellite-drop": "Mây tan → zoom vệ tinh vào vị trí",
    "media-hero": "Mở thẳng bằng ảnh/clip thật toàn màn hình + thẻ giá",
    "split-showcase": "Chia đôi: nửa trên vệ tinh zoom vị trí, nửa dưới ảnh/clip thật",
    "minimal-card": "Thẻ tiêu đề & giá gọn trên nền bản đồ/ảnh làm mờ nhẹ",
}

CAMERAS = {
    "cinematic-zoom": "Zoom/pan vệ tinh top-down mượt chuẩn",
    "smooth-drift": "Đến điểm nhanh rồi đẩy zoom mượt liên tục trong suốt cảnh",
    "angled-25d": "Nghiêng nhẹ 2.5D kiểu flycam ở cảnh cận, phẳng lại ở cảnh toàn khu",
    "dynamic-pan": "Nhịp cắt gọn, đổi chiều đẩy/lùi và xoay góc nhẹ theo từng cảnh",
}

FLOWS = {
    "location-first": "Vị trí → Hành chính → Thông số → Tour thực tế → Mặt đường → Kết nối → KCN → Tiện ích → Sông → Di chuyển → Tổng kết → Điểm nổi bật → Liên hệ",
    "property-tour": "Mở đầu → Thông số nhà/đất → Tour ảnh/clip thực tế → Mặt đường → Vị trí bản đồ & Địa chỉ → Tiện ích → Kết nối & Di chuyển → Điểm nổi bật → Liên hệ",
    "investor-brief": "Mở đầu → Quy mô/Thông số → Mặt đường & Kết nối → KCN & Hạ tầng → Hành chính & Khu vực → Di chuyển & Tổng kết → Điểm nổi bật → Liên hệ",
    "quick-highlight": "Rút gọn 30–45s: Mở đầu → Tour thực tế / Vị trí → Thông số → Tiện ích & Kết nối chính → Liên hệ",
}

STYLES = {
    "satellite-sales": {
        "name": "Vệ tinh Sales (Năng động, đất nền)",
        "default_hook": "satellite-drop",
        "default_camera": "cinematic-zoom",
        "default_flow": "location-first",
        "tour_layout": "collage",
        "map_media_mode": "inset",
        "pin_fill": "#e3262f",
        "pin_stroke": "#7d0b12",
        "pin_inner": "#5a0a10",
        "poi_icon_color": "#ffd21a",
        "caption_hi": "#CBF73E",
        "css": r"""
#root.st-satellite-sales{--panel-bg:linear-gradient(180deg,#000 0%,#02030b 50%,#091a86 100%);--grid-col:rgba(255,255,255,.14)}
""",
    },
    "luxury-noir": {
        "name": "Luxury Noir (Tối giản sang trọng — nhà phố, biệt thự, căn hộ)",
        "default_hook": "media-hero",
        "default_camera": "smooth-drift",
        "default_flow": "property-tour",
        "tour_layout": "full-bleed",
        "map_media_mode": "split",
        "pin_fill": "#d8b46a",
        "pin_stroke": "#6f5623",
        "pin_inner": "#1a1408",
        "poi_icon_color": "#e8c87e",
        "caption_hi": "#e8c87e",
        "css": r"""
#root.st-luxury-noir{background:radial-gradient(circle at 50% 30%,#1b1d24,#0b0c0f)}
.st-luxury-noir .panel{background:linear-gradient(180deg,#0c0d10 0%,#14161b 55%,#1b1813 100%)}
.st-luxury-noir .grid{background-image:linear-gradient(rgba(216,180,106,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(216,180,106,.07) 1px,transparent 1px);background-size:72px 72px}
.st-luxury-noir .tag{background:rgba(14,15,19,.88);border:2px solid #d8b46a;border-radius:999px;font-style:normal;letter-spacing:1.4px;color:#f7ecd2;box-shadow:0 8px 24px rgba(0,0,0,.55)}
.st-luxury-noir .ring{border-color:#d8b46a}
.st-luxury-noir .pre{font-style:normal;font-weight:700;letter-spacing:3px;color:#d8b46a;font-size:34px;text-shadow:0 4px 16px rgba(0,0,0,.85)}
.st-luxury-noir .price{font-style:normal;font-family:"BarlowC","BVP",sans-serif;font-weight:800;color:#fff;letter-spacing:0;text-shadow:0 10px 30px rgba(0,0,0,.85)}
.st-luxury-noir .sub{font-style:normal;font-weight:600;color:#e8c87e;font-size:40px;letter-spacing:1px}
.st-luxury-noir .big1,.st-luxury-noir .big2{font-style:normal;font-family:"BarlowC","BVP",sans-serif;letter-spacing:1px}
.st-luxury-noir .big1{color:#f8f5ee;text-shadow:0 10px 30px rgba(0,0,0,.85)}
.st-luxury-noir .big2{color:#d8b46a;text-shadow:0 10px 30px rgba(0,0,0,.85)}
.st-luxury-noir .al1{font-style:normal;color:#e8c87e;-webkit-text-stroke:2px #0f1014}
.st-luxury-noir .al2{font-style:normal;color:#fff}
.st-luxury-noir .llab{font-style:normal;color:#e8c87e;-webkit-text-stroke:2px #111}
.st-luxury-noir .ltag{font-style:normal;background:rgba(15,16,20,.9);border:2px solid #d8b46a;color:#f7ecd2}
.st-luxury-noir .pi{background:#121318;border:2px solid #d8b46a;border-radius:12px}
.st-luxury-noir .pl{background:rgba(12,13,17,.84);border:1px solid rgba(216,180,106,.35);border-radius:10px}
.st-luxury-noir .callout{background:#15161b;border:2px solid rgba(216,180,106,.65);border-radius:12px;padding:6px}
.st-luxury-noir .callout img{border-radius:8px}
.st-luxury-noir .cl{background:transparent;color:#f5ebd4;font-weight:700}
.st-luxury-noir .lcard{border:2px solid rgba(216,180,106,.55);border-radius:20px;background:rgba(18,19,24,.82);text-align:left;padding:34px 38px;box-shadow:0 24px 60px rgba(0,0,0,.6)}
.st-luxury-noir .lt{font-style:normal;color:#e8c87e;font-size:44px;letter-spacing:1.2px;border-bottom:1px solid rgba(216,180,106,.35);padding-bottom:16px;margin-bottom:8px}
.st-luxury-noir .ll{font-style:normal;color:#b8b4aa;font-size:28px;margin-top:16px;font-family:"Mono","Inter",sans-serif;text-transform:uppercase;letter-spacing:1px}
.st-luxury-noir .lv{font-style:normal;color:#fff;font-size:40px;font-weight:700}
.st-luxury-noir .ln{font-style:normal;color:#d8b46a;font-size:30px;margin-top:18px}
.st-luxury-noir .pframe{border:3px solid rgba(216,180,106,.65);border-radius:16px;overflow:visible}
.st-luxury-noir .pframe img,.st-luxury-noir .pframe video{border-radius:13px}
.st-luxury-noir .pcap,.st-luxury-noir .bcap{font-style:normal;font-weight:700;color:#f7ecd2}
.st-luxury-noir .quote{font-style:normal;font-weight:700;background:rgba(12,13,17,.74);border:1px solid rgba(216,180,106,.45);border-radius:16px;padding:22px 28px}
.st-luxury-noir .c1{font-style:normal;color:#fff;-webkit-text-stroke:0;text-shadow:0 8px 26px rgba(0,0,0,.85)}
.st-luxury-noir .c2{font-style:normal;color:#e8c87e;-webkit-text-stroke:0;text-shadow:0 6px 20px rgba(0,0,0,.85)}
.st-luxury-noir .c3{background:linear-gradient(135deg,#d8b46a,#b48836);color:#111;border:2px solid #fff3cf}
.st-luxury-noir .hero-card{background:linear-gradient(180deg,rgba(10,11,14,0) 0%,rgba(10,11,14,.86) 36%,rgba(10,11,14,.96) 100%);border-top:2px solid rgba(216,180,106,.5)}
.st-luxury-noir .badge-pill{background:rgba(216,180,106,.18);border:1.5px solid #d8b46a;color:#f5dfaa}
.st-luxury-noir .kpi-box{background:rgba(255,255,255,.04);border:1.5px solid rgba(216,180,106,.4)}
.st-luxury-noir .kpi-val{color:#e8c87e}
""",
    },
    "editorial-ivory": {
        "name": "Editorial Ivory (Sáng báo chí — tư vấn tin cậy, phân tích)",
        "default_hook": "split-showcase",
        "default_camera": "angled-25d",
        "default_flow": "investor-brief",
        "tour_layout": "collage",
        "map_media_mode": "split",
        "pin_fill": "#c83b2b",
        "pin_stroke": "#6e1b11",
        "pin_inner": "#fff4f2",
        "poi_icon_color": "#0e7c66",
        "caption_hi": "#ffe066",
        "css": r"""
#root.st-editorial-ivory{background:#e8e2d6}
.st-editorial-ivory .panel{background:linear-gradient(180deg,#f6f2ea 0%,#ede6d9 100%)}
.st-editorial-ivory .grid{background-image:linear-gradient(rgba(20,23,28,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(20,23,28,.07) 1px,transparent 1px);background-size:64px 64px}
.st-editorial-ivory .tag{background:#14171c;border:3px solid #f6f2ea;border-radius:4px;font-style:normal;color:#f6f2ea;box-shadow:0 8px 20px rgba(0,0,0,.45)}
.st-editorial-ivory .ring{border-color:#c83b2b}
.st-editorial-ivory .pre{font-style:normal;font-family:"Mono","Inter",sans-serif;font-weight:700;font-size:32px;letter-spacing:2px;color:#f6f2ea;background:#0e7c66;display:inline-block;padding:8px 18px;border-radius:4px;text-shadow:none}
.st-editorial-ivory .price{font-style:normal;font-family:"BarlowC","BVP",sans-serif;color:#fff;text-shadow:0 4px 0 #14171c,0 14px 28px rgba(0,0,0,.7)}
.st-editorial-ivory .sub{font-style:normal;color:#f6f2ea;background:#c83b2b;display:inline-block;padding:8px 20px;border-radius:4px;font-size:38px;text-shadow:none;margin-top:14px}
.st-editorial-ivory .big1,.st-editorial-ivory .big2{font-style:normal;font-family:"BarlowC","BVP",sans-serif}
.st-editorial-ivory .big1{color:#f6f2ea;text-shadow:0 5px 0 #0e7c66,0 14px 26px rgba(0,0,0,.75)}
.st-editorial-ivory .big2{color:#ffe066;text-shadow:0 5px 0 #14171c,0 14px 26px rgba(0,0,0,.75)}
.st-editorial-ivory .ltag{font-style:normal;background:#0e7c66;border:3px solid #f6f2ea;color:#fff}
.st-editorial-ivory .pi{background:#f6f2ea;border:3px solid #0e7c66;border-radius:10px}
.st-editorial-ivory .pl{background:#f6f2ea;color:#14171c;text-shadow:none;border:2px solid #14171c;font-weight:800}
.st-editorial-ivory .callout{background:#f6f2ea;border:3px solid #14171c;border-radius:6px;padding:6px}
.st-editorial-ivory .cl{background:#14171c;color:#f6f2ea}
.st-editorial-ivory .lcard{border:3px solid #14171c;border-radius:8px;background:#ffffff;text-align:left;padding:34px 36px;box-shadow:10px 10px 0 #0e7c66}
.st-editorial-ivory .lt{font-style:normal;font-family:"BarlowC","BVP",sans-serif;color:#14171c;font-size:52px;border-bottom:3px solid #14171c;padding-bottom:12px}
.st-editorial-ivory .ll{font-style:normal;color:#525866;font-size:28px;margin-top:16px;font-family:"Mono","Inter",sans-serif;text-transform:uppercase}
.st-editorial-ivory .lv{font-style:normal;color:#c83b2b;font-size:40px;font-weight:800}
.st-editorial-ivory .ln{font-style:normal;color:#0e7c66;font-size:32px;font-weight:700}
.st-editorial-ivory .pframe{border:5px solid #14171c;background:#fff;box-shadow:10px 10px 0 rgba(20,23,28,.22)}
.st-editorial-ivory .pcap,.st-editorial-ivory .bcap{font-style:normal;color:#14171c;text-shadow:none;background:#f6f2ea;padding:6px 12px;border:2px solid #14171c;display:inline-block}
.st-editorial-ivory .btit{color:#14171c;font-style:normal}
.st-editorial-ivory .bph{border:5px solid #14171c;box-shadow:10px 10px 0 rgba(14,124,102,.3)}
.st-editorial-ivory .quote{font-style:normal;background:rgba(246,242,234,.94);color:#14171c!important;text-shadow:none;border-left:10px solid #c83b2b;padding:22px 26px;text-align:left;box-shadow:0 12px 30px rgba(0,0,0,.35)}
.st-editorial-ivory .c1{font-style:normal;color:#f6f2ea;-webkit-text-stroke:3px #14171c;text-shadow:0 8px 0 #0e7c66}
.st-editorial-ivory .c2{font-style:normal;color:#ffe066;-webkit-text-stroke:3px #14171c}
.st-editorial-ivory .c3{background:#0e7c66;color:#fff;border:4px solid #f6f2ea;border-radius:10px}
.st-editorial-ivory .hero-card{background:linear-gradient(180deg,rgba(20,23,28,0) 0%,rgba(20,23,28,.85) 38%,rgba(20,23,28,.96) 100%)}
.st-editorial-ivory .badge-pill{background:#0e7c66;color:#f6f2ea;border:2px solid #f6f2ea}
.st-editorial-ivory .kpi-box{background:#fff;border:2.5px solid #14171c;box-shadow:6px 6px 0 #0e7c66}
.st-editorial-ivory .kpi-lbl{color:#525866}
.st-editorial-ivory .kpi-val{color:#14171c}
.st-editorial-ivory .split-bar{background:#f6f2ea;color:#14171c;border-top:4px solid #14171c;border-bottom:4px solid #14171c}
.st-editorial-ivory .split-price{color:#c83b2b}
.st-editorial-ivory .split-sub{color:#0e7c66}
""",
    },
    "modern-blueprint": {
        "name": "Modern Blueprint (Kỹ thuật quy hoạch — đất nền, đầu tư, hạ tầng)",
        "default_hook": "satellite-drop",
        "default_camera": "angled-25d",
        "default_flow": "investor-brief",
        "tour_layout": "collage",
        "map_media_mode": "split",
        "pin_fill": "#22d3ee",
        "pin_stroke": "#0e7490",
        "pin_inner": "#082f49",
        "poi_icon_color": "#22d3ee",
        "caption_hi": "#22d3ee",
        "css": r"""
#root.st-modern-blueprint{background:#07111f}
.st-modern-blueprint .panel{background:linear-gradient(180deg,#060f1d 0%,#0b1e36 55%,#0e2a47 100%)}
.st-modern-blueprint .grid{background-image:linear-gradient(rgba(34,211,238,.12) 1px,transparent 1px),linear-gradient(90deg,rgba(34,211,238,.12) 1px,transparent 1px);background-size:60px 60px}
.st-modern-blueprint .tag{background:rgba(6,18,34,.92);border:2px solid #22d3ee;border-radius:4px;font-style:normal;font-family:"Mono","BVP",sans-serif;color:#cffafe;box-shadow:0 0 22px rgba(34,211,238,.45)}
.st-modern-blueprint .ring{border-color:#22d3ee}
.st-modern-blueprint .pre{font-style:normal;font-family:"Mono","Inter",sans-serif;color:#22d3ee;font-size:34px;letter-spacing:2px}
.st-modern-blueprint .price{font-style:normal;font-family:"BarlowC","BVP",sans-serif;color:#fff;text-shadow:0 4px 0 #0891b2,0 14px 30px rgba(0,0,0,.8)}
.st-modern-blueprint .sub{font-style:normal;color:#fbbf24;font-family:"Mono","BVP",sans-serif;font-size:36px}
.st-modern-blueprint .big1,.st-modern-blueprint .big2{font-style:normal;font-family:"BarlowC","BVP",sans-serif}
.st-modern-blueprint .big1{color:#e0f2fe;text-shadow:0 4px 0 #0284c7,0 14px 28px rgba(0,0,0,.8)}
.st-modern-blueprint .big2{color:#fbbf24;text-shadow:0 4px 0 #92400e,0 14px 28px rgba(0,0,0,.8)}
.st-modern-blueprint .ltag{font-style:normal;font-family:"Mono","BVP",sans-serif;background:#0c2a46;border:2px solid #22d3ee;color:#e0f2fe}
.st-modern-blueprint .pi{background:#08192d;border:2.5px solid #22d3ee;border-radius:6px}
.st-modern-blueprint .pl{background:rgba(6,18,34,.88);border-left:4px solid #22d3ee;border-radius:4px}
.st-modern-blueprint .lcard{border:2px solid #22d3ee;border-radius:8px;background:rgba(6,18,34,.82);text-align:left;padding:30px 34px;box-shadow:0 0 36px rgba(34,211,238,.2)}
.st-modern-blueprint .lt{font-style:normal;font-family:"Mono","BVP",sans-serif;color:#22d3ee;font-size:40px;letter-spacing:1px}
.st-modern-blueprint .ll{font-style:normal;font-family:"Mono","Inter",sans-serif;color:#94a3b8;font-size:26px;text-transform:uppercase;margin-top:16px}
.st-modern-blueprint .lv{font-style:normal;color:#f8fafc;font-size:40px;font-weight:800}
.st-modern-blueprint .ln{font-style:normal;color:#fbbf24;font-size:30px}
.st-modern-blueprint .pframe{border:3px solid #22d3ee;border-radius:6px}
.st-modern-blueprint .pcap,.st-modern-blueprint .bcap{font-style:normal;font-family:"Mono","BVP",sans-serif;color:#cffafe}
.st-modern-blueprint .quote{font-style:normal;background:rgba(6,18,34,.84);border:2px solid #22d3ee;border-radius:8px;padding:20px 26px}
.st-modern-blueprint .c1{font-style:normal;color:#22d3ee;-webkit-text-stroke:3px #07111f;text-shadow:0 8px 24px rgba(0,0,0,.85)}
.st-modern-blueprint .c2{font-style:normal;color:#fbbf24;-webkit-text-stroke:2px #07111f}
.st-modern-blueprint .c3{background:#0284c7;color:#fff;border:3px solid #22d3ee;border-radius:10px}
.st-modern-blueprint .badge-pill{background:rgba(34,211,238,.18);border:1.5px solid #22d3ee;color:#cffafe;font-family:"Mono","BVP",sans-serif}
.st-modern-blueprint .kpi-box{background:rgba(6,18,34,.8);border:1.5px solid rgba(34,211,238,.55)}
.st-modern-blueprint .kpi-val{color:#22d3ee}
""",
    },
    "warm-home": {
        "name": "Warm Home (Ấm áp an cư — nhà ở thực, gia đình, căn hộ)",
        "default_hook": "media-hero",
        "default_camera": "smooth-drift",
        "default_flow": "property-tour",
        "tour_layout": "full-bleed",
        "map_media_mode": "split",
        "pin_fill": "#d9663c",
        "pin_stroke": "#7a2f14",
        "pin_inner": "#fff4ee",
        "poi_icon_color": "#f4a261",
        "caption_hi": "#ffd18c",
        "css": r"""
#root.st-warm-home{background:#1b1512}
.st-warm-home .panel{background:linear-gradient(180deg,#201814 0%,#2d211a 60%,#3b2a20 100%)}
.st-warm-home .grid{background-image:linear-gradient(rgba(250,240,228,.06) 1px,transparent 1px),linear-gradient(90deg,rgba(250,240,228,.06) 1px,transparent 1px);background-size:80px 80px}
.st-warm-home .tag{background:#d9663c;border:3px solid #faf5ee;border-radius:999px;font-style:normal;color:#fff;box-shadow:0 8px 20px rgba(0,0,0,.45)}
.st-warm-home .ring{border-color:#f4a261}
.st-warm-home .pre{font-style:normal;color:#ffd18c;font-size:38px}
.st-warm-home .price{font-style:normal;color:#fff;text-shadow:0 6px 0 #8a3415,0 16px 32px rgba(0,0,0,.75)}
.st-warm-home .sub{font-style:normal;color:#faf5ee;background:#2f7d57;display:inline-block;padding:8px 22px;border-radius:999px;font-size:36px;text-shadow:none;margin-top:12px}
.st-warm-home .big1,.st-warm-home .big2{font-style:normal}
.st-warm-home .big1{color:#faf5ee;text-shadow:0 6px 0 #7a2f14,0 14px 28px rgba(0,0,0,.75)}
.st-warm-home .big2{color:#ffd18c;text-shadow:0 6px 0 #2d211a,0 14px 28px rgba(0,0,0,.75)}
.st-warm-home .ltag{font-style:normal;background:#2f7d57;border:3px solid #faf5ee;border-radius:999px}
.st-warm-home .pi{background:#241b16;border:3px solid #f4a261;border-radius:50%}
.st-warm-home .pl{background:rgba(32,24,20,.88);border:1.5px solid rgba(244,162,97,.5);border-radius:12px}
.st-warm-home .lcard{border:none;border-radius:26px;background:#faf5ee;text-align:left;padding:36px 40px;box-shadow:0 24px 50px rgba(0,0,0,.45)}
.st-warm-home .lt{font-style:normal;color:#241b16;font-size:44px;border-bottom:2px solid rgba(217,102,60,.3);padding-bottom:14px}
.st-warm-home .ll{font-style:normal;color:#7a675b;font-size:28px;margin-top:16px}
.st-warm-home .lv{font-style:normal;color:#c54e24;font-size:40px;font-weight:800}
.st-warm-home .ln{font-style:normal;color:#2f7d57;font-size:32px;font-weight:700}
.st-warm-home .pframe{border:8px solid #faf5ee;border-radius:20px;box-shadow:0 20px 44px rgba(0,0,0,.5)}
.st-warm-home .pframe img,.st-warm-home .pframe video{border-radius:12px}
.st-warm-home .pcap,.st-warm-home .bcap{font-style:normal;color:#faf5ee}
.st-warm-home .quote{font-style:normal;background:rgba(32,24,20,.84);border-radius:22px;padding:22px 28px;border:2px solid rgba(244,162,97,.55)}
.st-warm-home .c1{font-style:normal;color:#ffd18c;-webkit-text-stroke:3px #241b16}
.st-warm-home .c2{font-style:normal;color:#fff;-webkit-text-stroke:2px #241b16}
.st-warm-home .c3{background:#d9663c;color:#fff;border:4px solid #faf5ee;border-radius:999px}
.st-warm-home .badge-pill{background:#d9663c;color:#fff;border:2px solid #faf5ee}
.st-warm-home .kpi-box{background:#faf5ee;border-radius:18px;border:none}
.st-warm-home .kpi-lbl{color:#7a675b}
.st-warm-home .kpi-val{color:#241b16}
""",
    },
    "street-reel": {
        "name": "Street Reel (Thực tế năng động — quay điện thoại, bán nhanh)",
        "default_hook": "media-hero",
        "default_camera": "dynamic-pan",
        "default_flow": "quick-highlight",
        "tour_layout": "full-bleed",
        "map_media_mode": "split",
        "pin_fill": "#d9ff2e",
        "pin_stroke": "#111",
        "pin_inner": "#111",
        "poi_icon_color": "#d9ff2e",
        "caption_hi": "#d9ff2e",
        "css": r"""
#root.st-street-reel{background:#090a0d}
.st-street-reel .panel{background:linear-gradient(180deg,#090a0d 0%,#13161d 100%)}
.st-street-reel .grid{background-image:linear-gradient(rgba(217,255,46,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(217,255,46,.07) 1px,transparent 1px);background-size:76px 76px}
.st-street-reel .tag{background:#d9ff2e;border:3px solid #090a0d;border-radius:10px;font-style:normal;color:#090a0d;box-shadow:0 8px 20px rgba(0,0,0,.55)}
.st-street-reel .ring{border-color:#d9ff2e}
.st-street-reel .pre{font-style:normal;color:#090a0d;background:#d9ff2e;display:inline-block;padding:6px 18px;border-radius:8px;font-size:36px;text-shadow:none}
.st-street-reel .price{font-style:normal;color:#fff;text-shadow:0 6px 0 #090a0d,0 16px 30px rgba(0,0,0,.85)}
.st-street-reel .sub{font-style:normal;color:#d9ff2e;font-size:42px}
.st-street-reel .big1,.st-street-reel .big2{font-style:normal}
.st-street-reel .big1{color:#fff;text-shadow:0 6px 0 #090a0d,0 16px 28px rgba(0,0,0,.85)}
.st-street-reel .big2{color:#d9ff2e;text-shadow:0 6px 0 #090a0d,0 16px 28px rgba(0,0,0,.85)}
.st-street-reel .ltag{font-style:normal;background:#d9ff2e;border:3px solid #090a0d;color:#090a0d}
.st-street-reel .pi{background:#090a0d;border:3px solid #d9ff2e;border-radius:12px}
.st-street-reel .pl{background:#090a0d;border:2px solid #d9ff2e;border-radius:10px}
.st-street-reel .lcard{border:3px solid #d9ff2e;border-radius:20px;background:rgba(12,14,19,.9);text-align:left;padding:32px 36px}
.st-street-reel .lt{font-style:normal;color:#d9ff2e;font-size:46px}
.st-street-reel .ll{font-style:normal;color:#a5adba;font-size:28px;margin-top:14px}
.st-street-reel .lv{font-style:normal;color:#fff;font-size:42px;font-weight:800}
.st-street-reel .ln{font-style:normal;color:#d9ff2e;font-size:32px}
.st-street-reel .pframe{border:5px solid #d9ff2e;border-radius:16px}
.st-street-reel .pframe img,.st-street-reel .pframe video{border-radius:11px}
.st-street-reel .pcap,.st-street-reel .bcap{font-style:normal;color:#fff}
.st-street-reel .quote{font-style:normal;background:rgba(9,10,13,.86);border:2px solid #d9ff2e;border-radius:14px;padding:18px 24px}
.st-street-reel .c1{font-style:normal;color:#d9ff2e;-webkit-text-stroke:3px #090a0d}
.st-street-reel .c2{font-style:normal;color:#fff;-webkit-text-stroke:3px #090a0d}
.st-street-reel .c3{background:#d9ff2e;color:#090a0d;border:4px solid #fff;border-radius:16px}
.st-street-reel .badge-pill{background:#d9ff2e;color:#090a0d;border:2px solid #090a0d}
.st-street-reel .kpi-box{background:rgba(255,255,255,.06);border:2px solid rgba(217,255,46,.5)}
.st-street-reel .kpi-val{color:#d9ff2e}
""",
    },
}


def resolve_property_type(raw_slug, has_multi_lots=False, has_building_specs=False):
    if raw_slug in PROPERTY_ALIASES:
        return PROPERTY_ALIASES[raw_slug]
    if has_multi_lots:
        return "quy-dat"
    if has_building_specs:
        return "nha-pho"
    return "dat-le"


def get_style(name):
    return STYLES.get(name) or STYLES["satellite-sales"]


def _history_path():
    return os.path.join(os.path.expanduser("~"), ".cache", "vidskill", "bds", "style_history.json")


def scan_history(proj=None):
    """Đọc lịch sử style/hook/camera từ các dự án lân cận và cache để xoay vòng chống trùng lặp."""
    s_cnt = {k: 0 for k in STYLES}
    h_cnt = {k: 0 for k in HOOKS}
    c_cnt = {k: 0 for k in CAMERAS}
    last_entry = {}
    records = []

    if proj:
        parent = os.path.dirname(os.path.abspath(proj))
        cur_name = os.path.basename(os.path.abspath(proj))
        if os.path.isdir(parent):
            sibs = []
            for d in os.listdir(parent):
                if d == cur_name:
                    continue
                sbp = os.path.join(parent, d, "storyboard.json")
                if os.path.isfile(sbp):
                    try:
                        data = json.load(open(sbp, encoding="utf-8"))
                        if isinstance(data, dict) and data.get("style") in STYLES:
                            sibs.append((os.path.getmtime(sbp), data))
                    except Exception:
                        pass
            for _, data in sorted(sibs):
                records.append({
                    "style": data.get("style"),
                    "hook": data.get("hook"),
                    "camera": data.get("camera"),
                })

    hp = _history_path()
    if os.path.isfile(hp):
        try:
            hist = json.load(open(hp, encoding="utf-8"))
            if isinstance(hist, list):
                for item in hist[-40:]:
                    if isinstance(item, dict) and item.get("style") in STYLES:
                        records.append(item)
        except Exception:
            pass

    for r in records:
        if r.get("style") in s_cnt:
            s_cnt[r["style"]] += 1
        if r.get("hook") in h_cnt:
            h_cnt[r["hook"]] += 1
        if r.get("camera") in c_cnt:
            c_cnt[r["camera"]] += 1
    if records:
        last_entry = records[-1]
    return s_cnt, h_cnt, c_cnt, last_entry


def record_history(slug, style, hook, camera, flow):
    hp = _history_path()
    try:
        os.makedirs(os.path.dirname(hp), exist_ok=True)
        hist = json.load(open(hp, encoding="utf-8")) if os.path.isfile(hp) else []
        if not isinstance(hist, list):
            hist = []
        hist = [x for x in hist if x.get("slug") != slug][-49:]
        hist.append({"slug": slug, "style": style, "hook": hook, "camera": camera, "flow": flow})
        json.dump(hist, open(hp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception:
        pass


def pick_presentation(prop_type, has_media=False, proj=None,
                      style_req="", hook_req="", camera_req="", flow_req=""):
    """Chọn tổ hợp (style, hook, camera, flow) phù hợp loại BĐS và không lặp dự án liền trước."""
    pt = PROPERTY_TYPES.get(prop_type, PROPERTY_TYPES["dat-le"])
    s_cnt, h_cnt, c_cnt, last = scan_history(proj)

    def _pick_least(candidates, counts, avoid_val=None):
        pool = [x for x in candidates if x != avoid_val] or list(candidates)
        return min(pool, key=lambda x: (counts.get(x, 0), candidates.index(x)))

    if style_req in STYLES:
        style = style_req
    else:
        pref = pt["preferred_styles"]
        style = _pick_least(pref, s_cnt, last.get("style"))

    st_cfg = STYLES[style]

    valid_hooks = ["media-hero", "split-showcase", "satellite-drop", "minimal-card"] if has_media else ["satellite-drop", "minimal-card"]
    if hook_req in HOOKS:
        hook = hook_req
        if hook in ("media-hero", "split-showcase") and not has_media:
            hook = "satellite-drop"
    elif style_req in STYLES:
        hook = st_cfg["default_hook"]
        if hook in ("media-hero", "split-showcase") and not has_media:
            hook = "satellite-drop"
    else:
        order = [st_cfg["default_hook"]] + [h for h in valid_hooks if h != st_cfg["default_hook"]]
        order = [h for h in order if h in valid_hooks]
        hook = _pick_least(order, h_cnt, last.get("hook"))

    if camera_req in CAMERAS:
        camera = camera_req
    elif style_req in STYLES:
        camera = st_cfg["default_camera"]
    else:
        cam_order = [st_cfg["default_camera"]] + [c for c in CAMERAS if c != st_cfg["default_camera"]]
        camera = _pick_least(cam_order, c_cnt, last.get("camera"))

    if flow_req in FLOWS:
        flow = flow_req
    else:
        flow = pt["default_flow"] if prop_type in ("nha-pho", "biet-thu", "can-ho") else st_cfg["default_flow"]

    return {"style": style, "hook": hook, "camera": camera, "flow": flow}
