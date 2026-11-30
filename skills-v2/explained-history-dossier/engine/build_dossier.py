#!/usr/bin/env python3
"""Explained History Dossier v3 — 100-Video Anti-Repetition & Same-Content Remix Engine (16:9 · 1920x1080).

5 trục biến thiên vỏ (12 themes × 6 chromes × 5 textures × 4 font_packs × 4 photo_styles = 5,760 vỏ)
× 28 layout beat (mỗi layout 2-3 biến thể) → 100+ video cùng chủ đề hoặc cùng nội dung vẫn khác biệt hoàn toàn.

Commands:
  python build_dossier.py list [--intent stat]
      Liệt kê toàn bộ 28 layout beat theo intent, hình học (geometry) và biến thể (variant).
  python build_dossier.py themes
      Liệt kê 12 bảng màu (dark + light), 6 kiểu khung, 5 chất liệu nền, 4 bộ font, 4 kiểu ảnh.
  python build_dossier.py plan --intents hook,stat,pivot,map,phase,compare,outro [--seed <slug>] [--json]
      Lập kế hoạch chống lặp: quét toàn bộ video dossier trước đó, chọn tổ hợp vỏ + layout ít dùng nhất,
      cấm 2 beat liền kề trùng hình học.
  python build_dossier.py remix <storyboard.json> --seed <slug-moi> [--out <file>] [--kit <dir>]
      Cùng 1 nội dung (storyboard.json) → tự động đổi sang phong cách vỏ mới & chuyển đổi chéo layout
      cùng intent (có adapter dữ liệu) để tạo cách thể hiện hoàn toàn khác.
  python build_dossier.py build <project_dir> [storyboard.json] [--theme ...] [--chrome ...] [--texture ...] [--font ...] [--photo-style ...]
      Biên dịch storyboard.json (+ assets/timing.json) ra index.html chuẩn HyperFrames (0 lỗi lint,
      chữ đứng yên sắc nét không rung, ảnh zoom mượt trong khung cố định không viền trắng).
"""
import argparse
import copy
import glob
import hashlib
import html as htmllib
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.abspath(os.path.join(HERE, ".."))
THEMES_DIR = os.path.join(SKILL_DIR, "themes")
REPO_DIR = os.path.abspath(os.path.join(SKILL_DIR, "..", ".."))
DEFAULT_KIT = os.path.abspath(os.path.join(REPO_DIR, "..", "herk-edit-kit"))

THEMES = {
    # Dark Archive (7)
    "olive-archive": "Dark · Rêu quân sự gốc (#121411 + kem + đỏ hồ sơ + vàng cát)",
    "slate-intel": "Dark · Tình báo / Công nghệ (xanh than + xanh băng + đỏ radar)",
    "charcoal-bureau": "Dark · Điều tra / Chính sách (than chì + cam cháy + vàng đồng)",
    "sepia-ledger": "Dark · Lưu trữ cổ điển (nâu tối + giấy ố + đỏ son)",
    "navy-maritime": "Dark · Hàng hải / Thương mại (xanh hải quân + vàng la bàn + đỏ phao)",
    "obsidian-red": "Dark · Hồ sơ tối mật (đen tuyền + đỏ mộc + vàng nhạt)",
    "forest-vault": "Dark · Kho lưu trữ rừng sâu (xanh đậm + ngọc bích + đồng đỏ)",
    # Light Archival Paper (5)
    "parchment-ink": "Light · Giấy hồ sơ kem sáng + mực đen + đỏ dấu mộc",
    "newsprint-press": "Light · Giấy báo xám sáng + mực chì + vàng biên tập + đỏ",
    "blueprint-paper": "Light · Giấy kỹ thuật trắng lạnh + mực xanh đậm + cobalt",
    "warm-manila": "Light · Bìa hồ sơ manila vàng nhạt + mực nâu đen + đỏ gạch",
    "ivory-editorial": "Light · Trắng ngà tạp chí + mực đen + xanh ngọc đậm + cam đất",
}

CHROMES = {
    "classic-bar": "Thanh tiến trình mảnh trên đỉnh + núm nhấn + ngày góc phải",
    "classified-stamp": "Huy hiệu mã hồ sơ góc trái + số trang góc phải dưới + thanh tiến trình đáy",
    "editorial-rule": "Đường kẻ đôi báo chí trên đỉnh + tiêu đề căn giữa + tiến trình mảnh",
    "minimal-frame": "Khung tối giản + thanh tiến trình dọc mép phải",
    "folder-tab": "Tai bìa hồ sơ góc trên trái + viền thẻ nổi + vạch tiến trình đáy",
    "broadcast-ticker": "Thanh tiêu đề báo chí mảnh + thanh tiến trình chia đốt theo số trang ở đáy",
}

TEXTURES = {
    "clean-gradient": "Nền gradient mượt + quầng sáng nhẹ",
    "micro-grid": "Lưới ô vuông kỹ thuật mờ 48px",
    "dot-matrix": "Lưới chấm tọa độ mờ 32px",
    "ledger-lines": "Dòng kẻ ngang sổ hồ sơ mờ 44px",
    "crosshair-radar": "Dấu cộng tọa độ 4 góc + vạch đo tinh tế",
}

FONT_PACKS = {
    "roboto-mono": {
        "desc": "Roboto ExtraBold + IBM Plex Mono (chuẩn gốc)",
        "heading": '"Roboto", Arial, sans-serif',
        "body": '"Roboto", Arial, sans-serif',
        "h_tracking": "0px",
    },
    "condensed-press": {
        "desc": "Barlow Condensed ExtraBold + Inter + IBM Plex Mono (báo chí phóng sự)",
        "heading": '"Barlow Condensed", "Roboto", Arial, sans-serif',
        "body": '"Inter", "Roboto", Arial, sans-serif',
        "h_tracking": "1px",
    },
    "vietnam-editorial": {
        "desc": "Be Vietnam Pro ExtraBold + Medium + IBM Plex Mono (tạp chí hiện đại)",
        "heading": '"Be Vietnam Pro", "Roboto", Arial, sans-serif',
        "body": '"Be Vietnam Pro", "Roboto", Arial, sans-serif',
        "h_tracking": "-0.5px",
    },
    "inter-tech": {
        "desc": "Inter ExtraBold + IBM Plex Mono (sắc lạnh, tài chính/công nghệ)",
        "heading": '"Inter", "Roboto", Arial, sans-serif',
        "body": '"Inter", "Roboto", Arial, sans-serif',
        "h_tracking": "-0.5px",
    },
}

PHOTO_STYLES = {
    "archival-bw": {
        "desc": "Đen trắng tư liệu tương phản chuẩn",
        "filter": "grayscale(1) contrast(1.08)",
    },
    "sepia-film": {
        "desc": "Phim tư liệu ngả ấm cổ điển",
        "filter": "grayscale(0.85) sepia(0.24) contrast(1.08)",
    },
    "muted-cinema": {
        "desc": "Màu điện ảnh giảm bão hòa sâu",
        "filter": "saturate(0.42) contrast(1.1) brightness(0.95)",
    },
    "high-contrast-noir": {
        "desc": "Đen trắng gắt kiểu ảnh báo in",
        "filter": "grayscale(1) contrast(1.26) brightness(0.96)",
    },
}

# 28 modular beat layouts grouped by semantic intent and visual geometry
LAYOUTS = {
    # --- HOOK (3) ---
    "hook.photo-panel": {
        "intent": "hook",
        "geometry": "split-55-45",
        "variants": ["photo-left", "photo-right"],
        "desc": "Ảnh tư liệu + panel tiêu đề hồ sơ (không mũi tên thừa)",
    },
    "hook.full-bleed": {
        "intent": "hook",
        "geometry": "full-hero",
        "variants": ["bottom-left", "center-band"],
        "desc": "Ảnh tư liệu tràn khung tối góc + tiêu đề lớn + thẻ ngày",
    },
    "hook.split-headline": {
        "intent": "hook",
        "geometry": "asymmetric-60-40",
        "variants": ["left-type", "right-type"],
        "desc": "Bìa hồ sơ chữ lớn 60% + ảnh tư liệu & 2 thông số nhanh bên cạnh",
    },
    # --- STAT / DATA (5) ---
    "stat.unit-grid": {
        "intent": "stat",
        "geometry": "grid-strip",
        "variants": ["pills", "squares"],
        "desc": "Lưới đơn vị data-driven + dải số liệu lớn ở đáy",
    },
    "stat.bar-compare": {
        "intent": "stat",
        "geometry": "horizontal-bars",
        "variants": ["dark-panel", "paper-card"],
        "desc": "Biểu đồ thanh ngang so sánh 2-5 thực thể",
    },
    "stat.kpi-trio": {
        "intent": "stat",
        "geometry": "three-col-kpi",
        "variants": ["top-red", "framed-gold"],
        "desc": "3 thẻ chỉ số lớn (KPI) + băng lưu ý đáy",
    },
    "stat.trend-line": {
        "intent": "stat",
        "geometry": "line-chart",
        "variants": ["red-line", "gold-line"],
        "desc": "Biểu đồ đường SVG vẽ thật từ mảng points",
    },
    "stat.big-callout": {
        "intent": "stat",
        "geometry": "hero-number-split",
        "variants": ["number-left", "number-right"],
        "desc": "1 con số khổng lồ chiếm 45% + 2-3 thẻ thông số phụ xếp dọc bên cạnh",
    },
    # --- PIVOT / TURNING POINT / CAUSE (3) ---
    "pivot.dossier-shift": {
        "intent": "pivot",
        "geometry": "kraft-plus-panel",
        "variants": ["left-kraft", "right-kraft"],
        "desc": "Thẻ chuyển trạng thái (A → B) + panel quyết định + 3 mốc đáy",
    },
    "pivot.cause-chain": {
        "intent": "pivot",
        "geometry": "flow-chain",
        "variants": ["horizontal-3", "horizontal-4"],
        "desc": "Chuỗi nhân quả 3-4 bước nối trực tiếp bằng mũi tên đỏ logic",
    },
    "pivot.quote-verdict": {
        "intent": "pivot",
        "geometry": "quote-split",
        "variants": ["paper-quote", "dark-quote"],
        "desc": "Trích dẫn tuyên bố/sắc lệnh nổi bật + ảnh tư liệu",
    },
    # --- PHASE / TIMELINE / EVENTS (4) ---
    "phase.timeline-rail": {
        "intent": "phase",
        "geometry": "rail-horizontal",
        "variants": ["red-nodes", "gold-nodes"],
        "desc": "Trục thời gian ngang 3-5 mốc + thẻ chi tiết",
    },
    "phase.event-cards": {
        "intent": "phase",
        "geometry": "three-col-cards",
        "variants": ["top-red", "left-accent", "staggered-rows"],
        "desc": "3 thẻ sự kiện + băng tóm tắt đáy",
    },
    "phase.photo-brief": {
        "intent": "phase",
        "geometry": "dual-photo",
        "variants": ["side-by-side", "stacked-right"],
        "desc": "2 ảnh tư liệu + 2-3 luận điểm cô đọng",
    },
    "phase.vertical-dossier": {
        "intent": "phase",
        "geometry": "vertical-rail-photo",
        "variants": ["rail-left", "rail-right"],
        "desc": "Trục diễn biến dọc 3 mục + ảnh tư liệu lớn bên cạnh",
    },
    # --- COMPARE / VERSUS (3) ---
    "compare.versus-split": {
        "intent": "compare",
        "geometry": "two-col-versus",
        "variants": ["split-panels", "balance-bar"],
        "desc": "Đối đầu 2 phe / 2 chiến lược + thanh tỷ trọng nếu có",
    },
    "compare.matrix-table": {
        "intent": "compare",
        "geometry": "intel-table",
        "variants": ["dark-grid", "paper-ledger"],
        "desc": "Bảng đối chiếu hồ sơ 3-4 hàng × 3 cột",
    },
    "compare.scorecard": {
        "intent": "compare",
        "geometry": "duel-rows",
        "variants": ["red-gold", "boxed-vs"],
        "desc": "Đối chiếu từng cặp luận điểm đối xứng giữa 2 phe theo hàng ngang",
    },
    # --- MAP / GEO (3) ---
    "map.dossier-geo": {
        "intent": "map",
        "geometry": "map-split",
        "variants": ["map-right", "map-left"],
        "desc": "Bản đồ vector/ảnh thật + 3 thẻ mốc + ảnh nhỏ bên cạnh",
    },
    "map.focus-banner": {
        "intent": "map",
        "geometry": "map-top-strip",
        "variants": ["cards-bottom", "cards-top"],
        "desc": "Bản đồ rộng toàn chiều ngang + dải 3 thẻ sự kiện nằm ngang",
    },
    "map.split-callout": {
        "intent": "map",
        "geometry": "map-wide-sidebar",
        "variants": ["sidebar-left", "sidebar-right"],
        "desc": "Bản đồ chiếm 66% khung hình + cột tóm tắt hồ sơ gọn bên cạnh",
    },
    # --- DOCUMENT / PROFILE (4) ---
    "doc.excerpt-highlight": {
        "intent": "document",
        "geometry": "paper-excerpt",
        "variants": ["paper-left", "paper-right"],
        "desc": "Trích đoạn tài liệu nền nhấn quẹt sáng từ khóa + mộc đỏ + ảnh",
    },
    "doc.redacted-file": {
        "intent": "document",
        "geometry": "declassified-sheet",
        "variants": ["full-sheet", "sheet-with-photo"],
        "desc": "Trang hồ sơ giải mật với thanh che mực đen trượt mở dần + con dấu",
    },
    "doc.entity-profile": {
        "intent": "profile",
        "geometry": "profile-card",
        "variants": ["portrait-left", "portrait-right"],
        "desc": "Hồ sơ đối tượng: ảnh + bảng thông số 4 dòng + nhận định",
    },
    "doc.dual-profile": {
        "intent": "profile",
        "geometry": "dual-cards-profile",
        "variants": ["side-by-side", "stacked-compare"],
        "desc": "Hồ sơ song song 2 nhân vật / 2 tổ chức kèm ảnh & vai trò",
    },
    # --- OUTRO / CONCLUSION (3) ---
    "outro.metric-question": {
        "intent": "outro",
        "geometry": "circle-qstrip",
        "variants": ["ring-right", "ring-left"],
        "desc": "Vòng đếm con số chốt + tiêu đề + dải câu hỏi trượt vào",
    },
    "outro.verdict-summary": {
        "intent": "outro",
        "geometry": "summary-3-q",
        "variants": ["cards-top", "paper-box"],
        "desc": "3 điểm đúc kết ngắn gọn + hộp câu hỏi mở",
    },
    "outro.split-takeaway": {
        "intent": "outro",
        "geometry": "split-outro-panel",
        "variants": ["metric-left", "metric-right"],
        "desc": "Khối con số chốt khổ lớn một bên + kết luận & hộp câu hỏi bên kia",
    },
}


def esc(text):
    if text is None:
        return ""
    s = htmllib.escape(str(text))
    s = s.replace("→", '<span class="mono">→</span>')
    s = s.replace("\n", "<br>")
    return s


def esc_mark(text):
    if text is None:
        return ""
    parts = re.split(r"(<mark>.*?</mark>)", str(text), flags=re.DOTALL)
    out = []
    for p in parts:
        if p.startswith("<mark>") and p.endswith("</mark>"):
            inner = esc(p[6:-7])
            out.append(f'<mark class="hl">{inner}</mark>')
        else:
            out.append(esc(p))
    return "".join(out)


def load_theme_css(theme_name):
    path = os.path.join(THEMES_DIR, f"{theme_name}.css")
    if not os.path.exists(path):
        raise SystemExit(f"Theme '{theme_name}' không tồn tại. Có: {', '.join(THEMES.keys())}")
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()


def scan_history(kit_dir):
    """Quét toàn bộ dự án explained-history-dossier đã dựng để đếm tần suất sử dụng từng trục biến thiên."""
    t_cnt = {k: 0 for k in THEMES}
    c_cnt = {k: 0 for k in CHROMES}
    tx_cnt = {k: 0 for k in TEXTURES}
    f_cnt = {k: 0 for k in FONT_PACKS}
    ps_cnt = {k: 0 for k in PHOTO_STYLES}
    l_cnt = {k: 0 for k in LAYOUTS}
    vp_dir = os.path.join(kit_dir, "video-projects")
    if not os.path.isdir(vp_dir):
        return t_cnt, c_cnt, tx_cnt, f_cnt, ps_cnt, l_cnt, 0
    found = 0
    for sb_path in glob.glob(os.path.join(vp_dir, "*", "storyboard.json")):
        try:
            with open(sb_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("preset") != "explained-history-dossier":
                continue
            found += 1
            for key, bag in [
                ("theme", t_cnt),
                ("chrome", c_cnt),
                ("texture", tx_cnt),
                ("font_pack", f_cnt),
                ("photo_style", ps_cnt),
            ]:
                val = data.get(key)
                if val in bag:
                    bag[val] += 1
            for b in data.get("beats", []):
                lay = b.get("layout")
                if lay in l_cnt:
                    l_cnt[lay] += 1
        except Exception:
            continue
    return t_cnt, c_cnt, tx_cnt, f_cnt, ps_cnt, l_cnt, found


def pick_least_used(counts_dict, rng, exclude=None):
    exclude = set(exclude or [])
    pool = {k: v for k, v in counts_dict.items() if k not in exclude} or counts_dict
    min_v = min(pool.values())
    cands = [k for k, v in pool.items() if v == min_v]
    return rng.choice(cands)


def adapt_beat_data(beat, target_layout):
    """Chuyển đổi dữ liệu của 1 beat sang layout mới cùng intent mà không làm mất thông tin."""
    nb = copy.deepcopy(beat)
    old_layout = beat.get("layout", "")
    nb["layout"] = target_layout
    if target_layout == old_layout:
        return nb

    intent = LAYOUTS.get(target_layout, {}).get("intent", "")

    # --- HOOK adapters ---
    if intent == "hook":
        if target_layout == "hook.split-headline" and not nb.get("facts"):
            k_part = str(nb.get("kicker", "PHÂN TÍCH")).split("/")[-1].strip()
            nb["facts"] = [
                {"value": nb.get("badge", nb.get("date", "01")), "label": "MỐC SỰ KIỆN"},
                {"value": "HỒ SƠ", "label": k_part},
            ]

    # --- STAT adapters ---
    elif intent == "stat":
        kpis = nb.get("kpis", [])
        if target_layout == "stat.big-callout":
            if kpis:
                primary = kpis[1] if len(kpis) > 1 else kpis[0]
                nb.setdefault("big_number", primary.get("value", "100%"))
                nb.setdefault("big_label", primary.get("tag", ""))
                nb.setdefault("big_desc", primary.get("label", ""))
                nb.setdefault("side_items", [
                    {"value": x.get("value", ""), "label": f"{x.get('tag','')} — {x.get('label','')}"}
                    for x in kpis if x is not primary
                ])
            elif nb.get("big_number"):
                nb.setdefault("big_label", nb.get("strip_label", "CHỈ SỐ CHÍNH"))
                nb.setdefault("big_desc", nb.get("strip_text", ""))
                nb.setdefault("side_items", [
                    {"value": nb.get("box_title", ""), "label": nb.get("box_sub", "")},
                    {"value": "LƯU Ý", "label": nb.get("strip_note", nb.get("detail", ""))},
                ])
        elif target_layout == "stat.bar-compare" and not nb.get("bars"):
            if kpis:
                bars = []
                for idx, x in enumerate(kpis):
                    m = re.search(r"[\d.]+", str(x.get("value", "")))
                    v = float(m.group(0)) if m else float((idx + 1) * 30)
                    bars.append({"label": f"{x.get('tag','')} · {x.get('label','')}", "value": max(10, min(100, v)), "display": x.get("value", ""), "highlight": idx == 1})
                nb["bars"] = bars
                nb.setdefault("note", nb.get("footer_text", ""))
        elif target_layout == "stat.unit-grid" and "total" not in nb:
            nb["total"] = 48
            nb["active"] = 16
            nb.setdefault("unit_label", "MỖI Ô = 1 ĐƠN VỊ THAM CHIẾU")
            if kpis:
                nb.setdefault("box_title", kpis[0].get("label", ""))
                nb.setdefault("box_sub", kpis[0].get("tag", ""))
                nb.setdefault("big_number", kpis[-1].get("value", "≈ 1/3"))
                nb.setdefault("strip_text", kpis[-1].get("label", ""))
                nb.setdefault("strip_note", nb.get("footer_text", ""))
        elif target_layout == "stat.kpi-trio" and not nb.get("kpis"):
            nb["kpis"] = [
                {"tag": nb.get("box_sub", "CHỈ SỐ 01"), "value": nb.get("box_title", "01")[:10], "label": nb.get("detail", "")},
                {"tag": nb.get("strip_label", "TỶ LỆ"), "value": nb.get("big_number", "—"), "label": nb.get("strip_text", "")},
                {"tag": "GHI CHÚ", "value": "100%", "label": nb.get("strip_note", "")},
            ]

    # --- PIVOT adapters ---
    elif intent == "pivot":
        if target_layout == "pivot.dossier-shift":
            nb.setdefault("diagram_label", "CHUYỂN TRỤC CHIẾN LƯỢC")
            nb.setdefault("from_state", "MÔ HÌNH CŨ")
            nb.setdefault("to_state", "CƠ CHẾ MỚI")
            nb.setdefault("left_note", nb.get("subtitle", ""))
            nb.setdefault("headline", nb.get("kicker", "ĐIỂM RẼ"))
            nb.setdefault("milestones", [
                {"date": nb.get("date", "01"), "label": "QUYẾT ĐỊNH CHÍNH"},
                {"date": "TÁC ĐỘNG", "label": "THAY ĐỔI LUẬT CHƠI"},
                {"date": "TIẾP THEO", "label": "TÁI ĐỊNH HÌNH CỤC DIỆN"},
            ])
        elif target_layout == "pivot.cause-chain" and not nb.get("steps"):
            nb["headline"] = nb.get("headline") or nb.get("kicker", "CHUỖI NHÂN QUẢ")
            nb["steps"] = [
                {"tag": "NGUYÊN NHÂN", "title": nb.get("from_state", "BỐI CẢNH CŨ"), "desc": nb.get("subtitle", "")[:110]},
                {"tag": "ĐIỂM RẼ", "title": nb.get("speaker", nb.get("badge", "QUYẾT ĐỊNH MỚI")), "desc": nb.get("quote", "")[:110]},
                {"tag": "HỆ QUẢ", "title": nb.get("to_state", "CỤC DIỆN MỚI"), "desc": nb.get("left_note", nb.get("subtitle", ""))[:110]},
            ]
            nb.setdefault("note", nb.get("subtitle", ""))
        elif target_layout == "pivot.quote-verdict":
            nb.setdefault("quote", nb.get("quote") or nb.get("headline", ""))
            nb.setdefault("speaker", nb.get("badge", nb.get("date", "HỒ SƠ GHI NHẬN")))

    # --- PHASE adapters ---
    elif intent == "phase":
        bullets = nb.get("bullets", [])
        cards = nb.get("cards", [])
        nodes = nb.get("nodes", [])
        if target_layout == "phase.event-cards" and not cards:
            if bullets:
                nb["cards"] = [{"title": f"ĐIỂM 0{i+1}", "desc": b} for i, b in enumerate(bullets[:3])]
            elif nodes:
                nb["cards"] = [{"title": n.get("date", ""), "desc": f"{n.get('title','')} — {n.get('desc','')}"} for n in nodes[:3]]
        elif target_layout == "phase.timeline-rail" and not nodes:
            src_list = bullets or [f"{c.get('title','')}: {c.get('desc','')}" for c in cards]
            nb["nodes"] = [{"date": f"MỐC 0{i+1}", "title": f"DIỄN BIẾN {i+1}", "desc": txt} for i, txt in enumerate(src_list[:4])]
        elif target_layout == "phase.vertical-dossier":
            if not bullets and cards:
                nb["bullets"] = [f"{c.get('title','')}: {c.get('desc','')}" for c in cards[:3]]
            elif not bullets and nodes:
                nb["bullets"] = [f"{n.get('date','')} — {n.get('title','')}: {n.get('desc','')}" for n in nodes[:3]]
            if not nb.get("photo") and nb.get("photos"):
                nb["photo"] = nb["photos"][0]

    # --- COMPARE adapters ---
    elif intent == "compare":
        left = nb.get("left", {})
        right = nb.get("right", {})
        if target_layout == "compare.matrix-table" and not nb.get("rows"):
            nb["columns"] = ["HẠNG MỤC", left.get("name", "PHE A"), right.get("name", "PHE B")]
            lp = left.get("points", [])
            rp = right.get("points", [])
            n = max(len(lp), len(rp), 1)
            nb["rows"] = [[f"TIÊU CHÍ 0{i+1}", lp[i] if i < len(lp) else "—", rp[i] if i < len(rp) else "—"] for i in range(min(4, n))]
        elif target_layout == "compare.scorecard" and not nb.get("pairs"):
            lp = left.get("points", [])
            rp = right.get("points", [])
            n = max(len(lp), len(rp), 1)
            nb["pairs"] = [{"label": f"MŨI {i+1}", "left": lp[i] if i < len(lp) else "—", "right": rp[i] if i < len(rp) else "—"} for i in range(min(3, n))]

    # --- OUTRO adapters ---
    elif intent == "outro":
        if target_layout == "outro.verdict-summary" and not nb.get("points"):
            nb["points"] = [
                {"title": f"{nb.get('metric_value','')} {nb.get('metric_unit','')}".strip() or "CON SỐ CHỐT", "desc": nb.get("kicker", "")},
                {"title": "TÁC ĐỘNG TRỰC TIẾP", "desc": nb.get("subtitle", "")},
                {"title": "BƯỚC NGOẶT TIẾP THEO", "desc": nb.get("headline", "").replace("\n", " ")},
            ]

    return nb


def cmd_list(args):
    intent_filter = args.intent
    print(f"{'LAYOUT':<26} {'INTENT':<10} {'GEOMETRY':<20} {'VARIANTS':<30} MÔ TẢ")
    print("-" * 124)
    for name, meta in LAYOUTS.items():
        if intent_filter and meta["intent"] != intent_filter:
            continue
        vs = ",".join(meta["variants"])
        print(f"{name:<26} {meta['intent']:<10} {meta['geometry']:<20} {vs:<30} {meta['desc']}")


def cmd_themes(_args):
    print("=== 12 BẢNG MÀU (THEMES) ===")
    for k, v in THEMES.items():
        print(f"  {k:<18} {v}")
    print("\n=== 6 KIỂU KHUNG (CHROMES) ===")
    for k, v in CHROMES.items():
        print(f"  {k:<18} {v}")
    print("\n=== 5 CHẤT LIỆU NỀN (TEXTURES) ===")
    for k, v in TEXTURES.items():
        print(f"  {k:<18} {v}")
    print("\n=== 4 BỘ FONT VIỆT HÓA (FONT_PACKS) ===")
    for k, v in FONT_PACKS.items():
        print(f"  {k:<18} {v['desc']}")
    print("\n=== 4 PHONG CÁCH ẢNH (PHOTO_STYLES) ===")
    for k, v in PHOTO_STYLES.items():
        print(f"  {k:<18} {v['desc']}")


def cmd_plan(args):
    intents = [x.strip() for x in args.intents.split(",") if x.strip()]
    seed_int = int(hashlib.sha256((args.seed or "dossier").encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed_int)
    t_cnt, c_cnt, tx_cnt, f_cnt, ps_cnt, l_cnt, n_prev = scan_history(args.kit)

    chosen_theme = pick_least_used(t_cnt, rng)
    chosen_chrome = pick_least_used(c_cnt, rng)
    chosen_texture = pick_least_used(tx_cnt, rng)
    chosen_font = pick_least_used(f_cnt, rng)
    chosen_photo_style = pick_least_used(ps_cnt, rng)

    used_layouts = set()
    prev_geom = None
    plan_beats = []

    for idx, intent in enumerate(intents, 1):
        cands = [k for k, m in LAYOUTS.items() if m["intent"] == intent] or list(LAYOUTS.keys())
        strict = [k for k in cands if k not in used_layouts and LAYOUTS[k]["geometry"] != prev_geom]
        if not strict:
            strict = [k for k in cands if LAYOUTS[k]["geometry"] != prev_geom] or cands
        strict.sort(key=lambda k: (l_cnt.get(k, 0), rng.random()))
        chosen = strict[0]
        variant = rng.choice(LAYOUTS[chosen]["variants"])
        used_layouts.add(chosen)
        prev_geom = LAYOUTS[chosen]["geometry"]
        plan_beats.append({
            "beat": f"b{idx}",
            "intent": intent,
            "layout": chosen,
            "variant": variant,
            "geometry": prev_geom,
        })

    print(f"Đã quét {n_prev} video dossier trước đó (5,760 tổ hợp vỏ × 28 layout).")
    print(f"Theme       : {chosen_theme}  ({THEMES[chosen_theme]})")
    print(f"Chrome      : {chosen_chrome}  ({CHROMES[chosen_chrome]})")
    print(f"Texture     : {chosen_texture}  ({TEXTURES[chosen_texture]})")
    print(f"Font pack   : {chosen_font}  ({FONT_PACKS[chosen_font]['desc']})")
    print(f"Photo style : {chosen_photo_style}  ({PHOTO_STYLES[chosen_photo_style]['desc']})")
    print("\nKế hoạch beat chống lặp:")
    for pb in plan_beats:
        print(f"  {pb['beat']:<4} [{pb['intent']:<8}] -> {pb['layout']:<24} (variant={pb['variant']}, geom={pb['geometry']})")
    if args.json:
        print("\nJSON:")
        print(json.dumps({
            "preset": "explained-history-dossier",
            "theme": chosen_theme,
            "chrome": chosen_chrome,
            "texture": chosen_texture,
            "font_pack": chosen_font,
            "photo_style": chosen_photo_style,
            "beats": plan_beats,
        }, ensure_ascii=False, indent=2))


def cmd_remix(args):
    """Lấy cùng 1 storyboard.json, đổi toàn bộ phong cách vỏ + hoán đổi layout cùng intent."""
    with open(args.storyboard, "r", encoding="utf-8") as f:
        sb = json.load(f)

    seed_int = int(hashlib.sha256((args.seed or "remix").encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed_int)
    t_cnt, c_cnt, tx_cnt, f_cnt, ps_cnt, l_cnt, _ = scan_history(args.kit)

    new_sb = copy.deepcopy(sb)
    new_sb["preset"] = "explained-history-dossier"
    new_sb["theme"] = pick_least_used(t_cnt, rng, exclude=[sb.get("theme")])
    new_sb["chrome"] = pick_least_used(c_cnt, rng, exclude=[sb.get("chrome")])
    new_sb["texture"] = pick_least_used(tx_cnt, rng, exclude=[sb.get("texture")])
    new_sb["font_pack"] = pick_least_used(f_cnt, rng, exclude=[sb.get("font_pack")])
    new_sb["photo_style"] = pick_least_used(ps_cnt, rng, exclude=[sb.get("photo_style")])

    used_layouts = set()
    prev_geom = None
    new_beats = []

    for b in sb.get("beats", []):
        old_lay = b.get("layout", "hook.photo-panel")
        intent = LAYOUTS.get(old_lay, {}).get("intent", "phase")
        cands = [k for k, m in LAYOUTS.items() if m["intent"] == intent]
        # Không chuyển sang stat.trend-line nếu beat không có dữ liệu chuỗi thời gian (points)
        if not b.get("points") and "stat.trend-line" in cands:
            cands = [k for k in cands if k != "stat.trend-line"]
        # Ưu tiên layout KHÁC layout cũ, chưa dùng trong video này, và khác hình học beat liền trước
        diff = [k for k in cands if k != old_lay and k not in used_layouts and LAYOUTS[k]["geometry"] != prev_geom]
        if not diff:
            diff = [k for k in cands if k not in used_layouts and LAYOUTS[k]["geometry"] != prev_geom] or cands
        diff.sort(key=lambda k: (l_cnt.get(k, 0), rng.random()))
        chosen = diff[0]
        old_var = b.get("variant")
        var_pool = [v for v in LAYOUTS[chosen]["variants"] if v != old_var] or LAYOUTS[chosen]["variants"]
        chosen_var = rng.choice(var_pool)

        nb = adapt_beat_data(b, chosen)
        nb["variant"] = chosen_var
        used_layouts.add(chosen)
        prev_geom = LAYOUTS[chosen]["geometry"]
        new_beats.append(nb)

    new_sb["beats"] = new_beats

    out_path = args.out or args.storyboard
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(new_sb, f, indent=2, ensure_ascii=False)

    print(f"Đã remix nội dung sang cách thể hiện mới: {out_path}")
    print(f"  Theme={new_sb['theme']} | Chrome={new_sb['chrome']} | Texture={new_sb['texture']} | Font={new_sb['font_pack']} | Photo={new_sb['photo_style']}")
    for idx, (ob, nb) in enumerate(zip(sb.get("beats", []), new_beats), 1):
        print(f"  b{idx}: {ob.get('layout')} ({ob.get('variant','')})  ==>  {nb['layout']} ({nb['variant']})")


def resolve_timing(project_dir, sb):
    timing_path = os.path.join(project_dir, "assets", "timing.json")
    timing_items = None
    if os.path.exists(timing_path):
        with open(timing_path, "r", encoding="utf-8") as f:
            tdata = json.load(f)
            if isinstance(tdata, dict) and "items" in tdata:
                timing_items = tdata["items"]
            elif isinstance(tdata, dict) and "sentences" in tdata:
                timing_items = tdata["sentences"]
            elif isinstance(tdata, list):
                timing_items = tdata

    beats = sb.get("beats", [])
    resolved = []
    cursor = 0.0
    for i, b in enumerate(beats):
        if "start" in b and "duration" in b:
            st = float(b["start"])
            dur = float(b["duration"])
        elif timing_items is not None and ("from" in b or "to" in b):
            fr = int(b.get("from", 0))
            to = int(b.get("to", fr))
            st = 0.0 if i == 0 else float(timing_items[fr]["start"])
            if i + 1 < len(beats) and "from" in beats[i + 1]:
                nxt_fr = int(beats[i + 1]["from"])
                end_t = float(timing_items[nxt_fr]["start"])
            else:
                end_t = float(timing_items[to]["end"]) + 1.5
            dur = max(2.0, round(end_t - st, 2))
        else:
            dur = float(b.get("duration", 10.0))
            st = cursor
        resolved.append((round(st, 2), round(dur, 2)))
        cursor = round(st + dur, 2)

    total_dur = float(sb.get("duration", 0)) or (round(resolved[-1][0] + resolved[-1][1], 2) if resolved else 30.0)
    return resolved, total_dur


def render_photo_box(photo_cfg, bid, project_dir, warnings, extra_class="", style=""):
    src = ""
    credit = ""
    if isinstance(photo_cfg, str):
        src = photo_cfg
    elif isinstance(photo_cfg, dict):
        src = photo_cfg.get("src", "")
        credit = photo_cfg.get("credit", "")
    if src and not src.startswith("http") and not os.path.exists(os.path.join(project_dir, src)):
        warnings.append(f"[{bid}] Không tìm thấy ảnh: {src}")
    cr_html = f'<div class="cr mono">{esc(credit)}</div>' if credit else ""
    if src:
        inner = f'<img src="{htmllib.escape(src)}" alt="">{cr_html}'
    else:
        inner = '<div class="ph-empty mono">ẢNH TƯ LIỆU — THAY BẰNG ẢNH THẬT</div>'
    return f'<div class="photo {extra_class}" id="{bid}" style="{style}"><div class="im">{inner}</div></div>'


def render_map_inner(map_cfg, bid, project_dir, warnings, js, st):
    if isinstance(map_cfg, dict) and map_cfg.get("svg_file"):
        svg_path = os.path.join(project_dir, map_cfg["svg_file"])
        if os.path.exists(svg_path):
            with open(svg_path, "r", encoding="utf-8") as sf:
                raw_svg = sf.read()
            if "preserveAspectRatio" not in raw_svg:
                raw_svg = raw_svg.replace("<svg ", '<svg preserveAspectRatio="xMidYMid slice" width="100%" height="100%" ', 1)
            if "route-mask" in raw_svg:
                js.append(f"tl.to('#{bid}m [id$=\"route-mask\"]',{{strokeDashoffset:0,duration:1.6,ease:'power1.inOut'}},{st+1.1:.2f});")
            return raw_svg
        warnings.append(f"[{bid}] Không tìm thấy SVG bản đồ: {map_cfg['svg_file']}")
        return '<div class="ph-empty mono">THIẾU FILE SVG BẢN ĐỒ</div>'
    if isinstance(map_cfg, dict) and map_cfg.get("src"):
        src = map_cfg["src"]
        if not os.path.exists(os.path.join(project_dir, src)):
            warnings.append(f"[{bid}] Không tìm thấy ảnh bản đồ: {src}")
        return f'<img src="{htmllib.escape(src)}" alt="" style="width:100%;height:100%;object-fit:cover">'

    pins = map_cfg.get("pins", []) if isinstance(map_cfg, dict) else []
    routes = map_cfg.get("routes", []) if isinstance(map_cfg, dict) else []
    pin_map = {p["id"]: p for p in pins if "id" in p}
    r_svg = []
    for r_i, rt in enumerate(routes):
        pA = pin_map.get(rt.get("from"))
        pB = pin_map.get(rt.get("to"))
        if pA and pB:
            x1, y1 = float(pA["x"]) * 9.2, float(pA["y"]) * 6.4
            x2, y2 = float(pB["x"]) * 9.2, float(pB["y"]) * 6.4
            cx, cy = (x1 + x2) / 2, min(y1, y2) - 65
            r_svg.append(
                f'<path id="{bid}rt{r_i}" d="M{x1:.1f} {y1:.1f} Q{cx:.1f} {cy:.1f} {x2:.1f} {y2:.1f}" '
                f'fill="none" stroke="var(--red)" stroke-width="4" stroke-dasharray="10 7" pathLength="1"/>'
            )
    p_svg = []
    for p in pins:
        px, py = float(p["x"]) * 9.2, float(p["y"]) * 6.4
        p_svg.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="var(--red-hi)" stroke="var(--paper)" stroke-width="3"/>'
            f'<rect x="{px+14:.1f}" y="{py-16:.1f}" width="{max(90, len(p.get("label",""))*14+20)}" height="32" rx="2" fill="var(--paper)"/>'
            f'<text x="{px+24:.1f}" y="{py+6:.1f}" fill="var(--paper-ink)" font-size="18" font-weight="700" font-family="Plex Mono, monospace">{esc(p.get("label",""))}</text>'
        )
    return f'<svg viewBox="0 0 920 640" style="width:100%;height:100%;background:#181c19"><g opacity=".15">{"".join(f"<line x1=\'{gx}\' y1=\'0\' x2=\'{gx}\' y2=\'640\' stroke=\'#fff\'/>" for gx in range(0,921,80))}{"".join(f"<line x1=\'0\' y1=\'{gy}\' x2=\'920\' y2=\'640\' stroke=\'#fff\'/>" for gy in range(0,641,80))}</g>{"".join(r_svg)}{"".join(p_svg)}</svg>'


def build_beat_html_and_js(idx, beat, start, dur, project_dir, warnings, total_beats):
    bid = f"b{idx + 1}"
    layout = beat.get("layout", "hook.photo-panel")
    variant = beat.get("variant") or LAYOUTS.get(layout, {}).get("variants", ["default"])[0]
    date_txt = beat.get("date", "")
    src_txt = beat.get("source", "")
    st = start
    js = []
    body = ""

    meta_html = (
        f'<div class="dt mono">{esc(date_txt)}</div>'
        f'<div class="src mono">{esc(src_txt)}</div>'
        f'<div class="pg-idx mono">{idx + 1:02d} / {total_beats:02d}</div>'
    )

    if layout == "hook.photo-panel":
        flip = (variant == "photo-right")
        p_left = "820px" if flip else "0px"
        c_left = "0px" if flip else "1020px"
        rot = "1.2deg" if flip else "-1.2deg"
        p_html = render_photo_box(beat.get("photo"), f"{bid}p", project_dir, warnings,
                                  style=f"left:{p_left};top:40px;width:920px;height:660px;transform:rotate({rot})")
        body = f"""
        {p_html}
        <div class="panel" id="{bid}c" style="left:{c_left};top:52px;width:720px;min-height:610px;padding:38px 44px;display:flex;flex-direction:column;justify-content:center">
          <div class="kick mono">{esc(beat.get('kicker', 'HỒ SƠ 01'))}</div>
          <div style="margin-top:20px"><span class="tag mono">{esc(beat.get('badge', date_txt))}</span></div>
          <div class="h1" id="{bid}h" style="font-size:78px;margin-top:28px">{esc(beat.get('headline', ''))}</div>
          <div class="sub" id="{bid}s" style="margin-top:22px">{esc(beat.get('subtitle', ''))}</div>
        </div>
        """
        x_in = 80 if flip else -80
        js.append(f"tl.from('#{bid}p',{{x:{x_in},opacity:0,duration:.7,ease:'power3.out'}},{st+.15:.2f});")
        js.append(f"tl.from('#{bid}c',{{x:{-x_in//2},opacity:0,duration:.6,ease:'power3.out'}},{st+.45:.2f});")
        js.append(f"tl.from('#{bid}h',{{y:24,opacity:0,duration:.5,ease:'power3.out'}},{st+.85:.2f});")
        js.append(f"tl.from('#{bid}s',{{opacity:0,y:12,duration:.5}},{st+1.45:.2f});")
        js.append(f"tl.fromTo('#{bid}p .im img',{{scale:1.0}},{{scale:1.08,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "hook.full-bleed":
        p_html = render_photo_box(beat.get("photo"), f"{bid}p", project_dir, warnings,
                                  style="left:0;top:16px;width:1740px;height:780px")
        align_style = "left:60px;bottom:56px;max-width:1180px" if variant == "bottom-left" else "left:140px;right:140px;top:50%;transform:translateY(-50%);text-align:center"
        body = f"""
        {p_html}
        <div class="vignette" id="{bid}v" style="position:absolute;left:0;top:16px;width:1740px;height:780px;background:linear-gradient(0deg,rgba(12,14,12,.92) 0%,rgba(12,14,12,.52) 50%,rgba(12,14,12,.25) 100%)"></div>
        <div id="{bid}c" style="position:absolute;{align_style}">
          <div style="display:inline-flex;gap:14px;align-items:center;margin-bottom:20px">
            <span class="tag red mono" style="font-size:19px;padding:6px 16px">{esc(beat.get('badge', date_txt))}</span>
            <span class="kick mono" style="color:#E8C988">{esc(beat.get('kicker', ''))}</span>
          </div>
          <div class="h1" id="{bid}h" style="font-size:84px;color:#F5EFE4">{esc(beat.get('headline', ''))}</div>
          <div class="sub" id="{bid}s" style="margin-top:20px;color:#E2E4DC;max-width:1050px;{('margin-left:auto;margin-right:auto' if variant=='center-band' else '')}">{esc(beat.get('subtitle', ''))}</div>
        </div>
        """
        js.append(f"tl.from('#{bid}p',{{opacity:0,duration:.7,ease:'power2.out'}},{st+.1:.2f});")
        js.append(f"tl.from('#{bid}h',{{y:30,opacity:0,duration:.6,ease:'power3.out'}},{st+.55:.2f});")
        js.append(f"tl.from('#{bid}s',{{y:16,opacity:0,duration:.5}},{st+1.1:.2f});")
        js.append(f"tl.fromTo('#{bid}p .im img',{{scale:1.0}},{{scale:1.08,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "hook.split-headline":
        flip = (variant == "right-type")
        facts = beat.get("facts", [])[:3]
        facts_html = "".join(
            f'<div class="mini-stat" id="{bid}f{j}"><b class="mono">{esc(f.get("value",""))}</b><span class="mono">{esc(f.get("label",""))}</span></div>'
            for j, f in enumerate(facts)
        )
        type_col = f"""
        <div id="{bid}c" style="flex:1.35;display:flex;flex-direction:column;justify-content:center;padding:12px 10px">
          <div class="kick mono">{esc(beat.get('kicker', ''))}</div>
          <div style="margin-top:18px"><span class="tag mono">{esc(beat.get('badge', date_txt))}</span></div>
          <div class="h1" id="{bid}h" style="font-size:82px;margin-top:26px">{esc(beat.get('headline', ''))}</div>
          <div class="sub" id="{bid}s" style="margin-top:22px">{esc(beat.get('subtitle', ''))}</div>
        </div>
        """
        media_col = f"""
        <div style="flex:1;display:flex;flex-direction:column;gap:20px;justify-content:center">
          {render_photo_box(beat.get("photo"), f"{bid}p", project_dir, warnings, style="position:relative;width:100%;height:480px")}
          <div style="display:grid;grid-template-columns:repeat({max(1,len(facts))},1fr);gap:16px">{facts_html}</div>
        </div>
        """
        order = (media_col + type_col) if flip else (type_col + media_col)
        body = f'<div style="position:absolute;inset:24px 0 12px 0;display:flex;gap:48px;align-items:stretch">{order}</div>'
        js.append(f"tl.from('#{bid}h',{{y:30,opacity:0,duration:.6,ease:'power3.out'}},{st+.25:.2f});")
        js.append(f"tl.from('#{bid}s',{{opacity:0,duration:.5}},{st+.8:.2f});")
        js.append(f"tl.from('#{bid}p',{{opacity:0,y:24,duration:.6,ease:'power3.out'}},{st+.45:.2f});")
        if facts:
            ids = ",".join(f"#{bid}f{j}" for j in range(len(facts)))
            js.append(f"tl.from('{ids}',{{opacity:0,y:18,duration:.4,stagger:.3}},{st+1.15:.2f});")
        js.append(f"tl.fromTo('#{bid}p .im img',{{scale:1.0}},{{scale:1.08,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "stat.unit-grid":
        total = max(4, min(100, int(beat.get("total", 40))))
        active = max(0, min(total, int(beat.get("active", total // 3))))
        cols = 10 if total > 56 else (8 if total > 24 else 6)
        shape_cls = "sq" if variant == "squares" else "pill"
        unit_lbl = beat.get("unit_label", "MỖI DẤU = 1 ĐƠN VỊ")
        cells = "".join(f'<div class="u-cell {shape_cls}{" on" if j < active else ""}"></div>' for j in range(total))
        body = f"""
        <div style="position:absolute;left:0;right:0;top:16px;height:575px;display:flex;gap:56px;align-items:flex-start">
          <div style="flex:1.05;display:flex;flex-direction:column;gap:28px;padding-top:8px">
            <div class="h1" id="{bid}h" style="font-size:58px">{esc(beat.get('headline', ''))}</div>
            <div class="panel-inline" id="{bid}k" style="max-width:520px;border-top:4px solid var(--red-hi);padding:22px 26px">
              <b style="font-size:28px;display:block;color:var(--cream)">{esc(beat.get('box_title', ''))}</b>
              <div class="mono" style="font-size:15px;letter-spacing:3px;margin-top:8px;color:var(--mut)">{esc(beat.get('box_sub', ''))}</div>
            </div>
            <div class="sub" id="{bid}d" style="font-size:26px">{esc(beat.get('detail', ''))}</div>
          </div>
          <div style="flex:1;display:flex;flex-direction:column;gap:16px;padding-top:10px" id="{bid}gw">
            <div class="mono" style="font-size:17px;letter-spacing:2.5px;color:var(--muted-ui);text-transform:uppercase">{esc(unit_lbl)}</div>
            <div class="u-grid" id="{bid}g" style="grid-template-columns:repeat({cols},1fr)">{cells}</div>
          </div>
        </div>
        <div class="strip" id="{bid}s" style="left:0;right:0;bottom:14px">
          <div class="m mono">{esc(beat.get('strip_label', date_txt))}</div>
          <div class="big">{esc(beat.get('big_number', f'{active}/{total}'))}</div>
          <div class="tx">{esc(beat.get('strip_text', ''))}</div>
          <div class="nt mono">{esc(beat.get('strip_note', ''))}</div>
        </div>
        """
        stagger = round(min(0.08, max(0.03, (dur * 0.4) / max(1, total))), 3)
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:22,duration:.5}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}k',{{opacity:0,x:-24,duration:.45}},{st+.6:.2f});")
        js.append(f"tl.from('#{bid}gw .mono',{{opacity:0,duration:.35}},{st+.7:.2f});")
        js.append(f"tl.from('#{bid}g .u-cell',{{opacity:0,scale:.5,duration:.16,stagger:{stagger},ease:'power2.out'}},{st+1.0:.2f});")
        js.append(f"tl.from('#{bid}s',{{opacity:0,y:36,duration:.55,ease:'power3.out'}},{st+min(dur*0.58, 5.5):.2f});")

    elif layout == "stat.bar-compare":
        bars = beat.get("bars", [])[:5]
        max_v = max([float(x.get("value", 1)) for x in bars] or [1.0])
        is_paper = (variant == "paper-card")
        box_cls = "paper-box" if is_paper else "panel-inline"
        rows_html = []
        for j, br in enumerate(bars):
            val = float(br.get("value", 0))
            pct = max(4, round((val / max_v) * 100, 1)) if max_v > 0 else 10
            hl = br.get("highlight", False)
            bar_color = "var(--red-hi)" if hl else ("var(--paper-ink)" if is_paper else "var(--gold)")
            rows_html.append(f"""
            <div class="bar-row" id="{bid}r{j}">
              <div class="bar-meta">
                <span class="bar-lbl">{esc(br.get('label', ''))}</span>
                <span class="bar-val mono" style="color:{'var(--red-hi)' if hl else 'inherit'}">{esc(br.get('display', str(val)))}</span>
              </div>
              <div class="bar-track"><div class="bar-fill" id="{bid}bf{j}" style="width:{pct}%;background:{bar_color}"></div></div>
            </div>
            """)
        body = f"""
        <div style="position:absolute;inset:14px 0 14px 0;display:flex;flex-direction:column;gap:26px">
          <div>
            <div class="kick mono">{esc(beat.get('kicker', ''))}</div>
            <div class="h1" id="{bid}h" style="font-size:60px;margin-top:10px">{esc(beat.get('headline', ''))}</div>
          </div>
          <div class="{box_cls}" style="flex:1;padding:34px 42px;display:flex;flex-direction:column;justify-content:center;gap:26px">
            {''.join(rows_html)}
          </div>
          <div class="sub" id="{bid}n" style="font-size:25px">{esc(beat.get('note', ''))}</div>
        </div>
        """
        step_b = max(0.6, min(2.4, (dur * 0.55) / max(1, len(bars))))
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:22,duration:.5}},{st+.2:.2f});")
        for j in range(len(bars)):
            t_j = st + 0.7 + j * step_b
            js.append(f"tl.from('#{bid}r{j}',{{opacity:0,x:-18,duration:.35}},{t_j:.2f});")
            js.append(f"tl.from('#{bid}bf{j}',{{scaleX:0,transformOrigin:'left center',duration:.7,ease:'power3.out'}},{t_j+.1:.2f});")
        js.append(f"tl.from('#{bid}n',{{opacity:0,duration:.45}},{st+0.9+len(bars)*step_b:.2f});")

    elif layout == "stat.kpi-trio":
        kpis = beat.get("kpis", [])[:3]
        cls = "kpi-card gold" if variant == "framed-gold" else "kpi-card"
        cards_html = "".join(
            f'<div class="{cls}" id="{bid}k{j}"><div class="mono kpi-tag">{esc(k.get("tag",""))}</div>'
            f'<div class="kpi-num">{esc(k.get("value",""))}</div>'
            f'<div class="kpi-desc">{esc(k.get("label",""))}</div></div>'
            for j, k in enumerate(kpis)
        )
        body = f"""
        <div style="position:absolute;inset:16px 0 14px 0;display:flex;flex-direction:column;gap:30px">
          <div>
            <div class="kick mono">{esc(beat.get('kicker', ''))}</div>
            <div class="h1" id="{bid}h" style="font-size:62px;margin-top:10px">{esc(beat.get('headline', ''))}</div>
          </div>
          <div style="display:grid;grid-template-columns:repeat({max(1,len(kpis))},1fr);gap:28px;flex:1">
            {cards_html}
          </div>
          <div class="kraft-inline" id="{bid}ft">
            <span class="k mono">{esc(beat.get('footer_kicker', 'NHẬN ĐỊNH'))}</span>
            <span class="t-sm">{esc(beat.get('footer_text', ''))}</span>
          </div>
        </div>
        """
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:24,duration:.5}},{st+.2:.2f});")
        step_t = max(0.8, min(4.2, (dur * 0.62) / max(1, len(kpis))))
        for j in range(len(kpis)):
            js.append(f"tl.from('#{bid}k{j}',{{opacity:0,y:28,duration:.5,ease:'power3.out'}},{st+.6+j*step_t:.2f});")
        js.append(f"tl.from('#{bid}ft',{{opacity:0,y:22,duration:.5}},{st+min(dur*0.76, .8+len(kpis)*step_t):.2f});")

    elif layout == "stat.big-callout":
        flip = (variant == "number-right")
        side_items = beat.get("side_items", [])[:3]
        side_html = "".join(
            f'<div class="card-inline l" id="{bid}si{j}" style="padding:24px 28px"><b style="font-size:40px;color:var(--gold)">{esc(it.get("value",""))}</b>'
            f'<span style="font-size:19px;margin-top:8px;color:var(--txt);text-transform:none;letter-spacing:0">{esc(it.get("label",""))}</span></div>'
            for j, it in enumerate(side_items)
        )
        hero_col = f"""
        <div class="paper-box" id="{bid}bn" style="flex:0.92;padding:46px 50px;display:flex;flex-direction:column;justify-content:center;border-top:6px solid var(--red-hi)">
          <div class="mono" style="font-size:18px;letter-spacing:3.5px;color:var(--red-hi);font-weight:700">{esc(beat.get('big_label', 'CHỈ SỐ TRỌNG TÂM'))}</div>
          <div style="font-size:138px;font-weight:800;line-height:1;margin-top:20px;color:var(--paper-ink)">{esc(beat.get('big_number', ''))}</div>
          <div style="font-size:28px;line-height:1.4;margin-top:24px;opacity:.9">{esc(beat.get('big_desc', ''))}</div>
        </div>
        """
        side_col = f"""
        <div style="flex:1.08;display:flex;flex-direction:column;justify-content:center;gap:22px">
          <div class="kick mono">{esc(beat.get('kicker', ''))}</div>
          <div class="h1" id="{bid}h" style="font-size:54px">{esc(beat.get('headline', ''))}</div>
          <div style="display:flex;flex-direction:column;gap:16px;margin-top:6px">{side_html}</div>
        </div>
        """
        order = (side_col + hero_col) if flip else (hero_col + side_col)
        body = f'<div style="position:absolute;inset:18px 0 18px 0;display:flex;gap:44px;align-items:stretch">{order}</div>'
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:22,duration:.5}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}bn',{{opacity:0,scale:.92,duration:.6,ease:'power3.out'}},{st+.55:.2f});")
        step_s = max(0.7, min(3.2, (dur * 0.5) / max(1, len(side_items))))
        for j in range(len(side_items)):
            js.append(f"tl.from('#{bid}si{j}',{{opacity:0,x:{-24 if flip else 24},duration:.45}},{st+1.2+j*step_s:.2f});")

    elif layout == "stat.trend-line":
        pts = beat.get("points", [])
        if len(pts) < 2:
            pts = [{"label": "T1", "value": 10}, {"label": "T2", "value": 45}, {"label": "T3", "value": 80}]
        vals = [float(p.get("value", 0)) for p in pts]
        vmin, vmax = min(vals), max(vals)
        if vmax == vmin:
            vmax = vmin + 1
        W, H = 1520, 420
        pad_x, pad_y = 90, 56
        coords = []
        for j, p in enumerate(pts):
            x = pad_x + (W - 2 * pad_x) * (j / max(1, len(pts) - 1))
            y = (H - pad_y) - (H - 2 * pad_y) * ((float(p.get("value", 0)) - vmin) / (vmax - vmin))
            coords.append((round(x, 1), round(y, 1), p))
        path_d = " ".join(f"{'M' if j==0 else 'L'}{x} {y}" for j, (x, y, _) in enumerate(coords))
        stroke_col = "var(--gold)" if variant == "gold-line" else "var(--red)"
        dots_svg = []
        for j, (x, y, p) in enumerate(coords):
            disp = esc(p.get("display", str(p.get("value", ""))))
            lbl = esc(p.get("label", ""))
            dots_svg.append(
                f'<g class="tr-pt" id="{bid}pt{j}">'
                f'<circle cx="{x}" cy="{y}" r="9" fill="{stroke_col}" stroke="var(--bg)" stroke-width="3"/>'
                f'<text x="{x}" y="{y - 20}" text-anchor="middle" fill="var(--cream)" font-size="22" font-weight="800" font-family="Plex Mono, monospace">{disp}</text>'
                f'<text x="{x}" y="{H - 12}" text-anchor="middle" fill="var(--muted-ui)" font-size="18" font-family="Plex Mono, monospace">{lbl}</text>'
                f'</g>'
            )
        grid_lines = "".join(
            f'<line x1="{pad_x}" y1="{round(pad_y + k*(H-2*pad_y)/3,1)}" x2="{W-pad_x}" y2="{round(pad_y + k*(H-2*pad_y)/3,1)}" stroke="var(--rule-line)" stroke-dasharray="4 6"/>'
            for k in range(4)
        )
        body = f"""
        <div style="position:absolute;inset:14px 0 14px 0;display:flex;flex-direction:column;gap:22px">
          <div>
            <div class="kick mono">{esc(beat.get('kicker', ''))}</div>
            <div class="h1" id="{bid}h" style="font-size:60px;margin-top:8px">{esc(beat.get('headline', ''))}</div>
          </div>
          <div class="panel-inline" style="flex:1;padding:24px 30px;display:flex;align-items:center;justify-content:center">
            <svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="overflow:visible">
              {grid_lines}
              <path id="{bid}ln" d="{path_d}" fill="none" stroke="{stroke_col}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>
              {''.join(dots_svg)}
            </svg>
          </div>
          <div class="sub" id="{bid}n" style="font-size:25px">{esc(beat.get('note', ''))}</div>
        </div>
        """
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:22,duration:.5}},{st+.2:.2f});")
        js.append(f"tl.to('#{bid}ln',{{strokeDashoffset:0,duration:1.8,ease:'power2.inOut'}},{st+.7:.2f});")
        js.append(f"tl.from('#{bid} .tr-pt',{{opacity:0,scale:.7,transformOrigin:'center center',duration:.3,stagger:.25}},{st+.85:.2f});")
        js.append(f"tl.from('#{bid}n',{{opacity:0,duration:.45}},{st+2.6:.2f});")

    elif layout == "pivot.dossier-shift":
        flip = (variant == "right-kraft")
        milestones = beat.get("milestones", [])[:3]
        ms_html = "".join(
            f'<div class="card-inline l" id="{bid}m{j}"><b class="mono" style="color:var(--gold);font-size:26px">{esc(m.get("date",""))}</b>'
            f'<span class="mono">{esc(m.get("label",""))}</span></div>'
            for j, m in enumerate(milestones)
        )
        left_block = f"""
        <div style="flex:1.08;display:flex;flex-direction:column;justify-content:space-between;gap:24px">
          <div>
            <div class="kick mono" id="{bid}k">{esc(beat.get('kicker', ''))}</div>
            <div class="kraft-inline" id="{bid}p" style="margin-top:22px;padding:30px 36px;display:block">
              <div class="k mono">{esc(beat.get('diagram_label', 'CHUYỂN TRẠNG THÁI'))}</div>
              <div class="t" style="font-size:44px;margin-top:14px">{esc(beat.get('from_state', ''))} <span class="mono" style="color:var(--red-hi)">→</span> {esc(beat.get('to_state', ''))}</div>
            </div>
            <div class="sub" id="{bid}subl" style="margin-top:24px;font-size:26px">{esc(beat.get('left_note', ''))}</div>
          </div>
          <div style="display:grid;grid-template-columns:repeat({max(1,len(milestones))},1fr);gap:18px">{ms_html}</div>
        </div>
        """
        right_block = f"""
        <div class="panel-inline" id="{bid}c" style="flex:0.92;padding:38px 44px;display:flex;flex-direction:column;justify-content:center">
          <div><span class="tag mono" style="font-size:21px">{esc(beat.get('badge', date_txt))}</span></div>
          <div class="kick mono" style="margin-top:18px;font-size:17px">{esc(beat.get('panel_kicker', 'ĐIỂM RẼ'))}</div>
          <div class="h1" style="font-size:50px;margin-top:10px">{esc(beat.get('headline', ''))}</div>
          <div style="height:2px;background:var(--edge);margin:24px 0"></div>
          <div id="{bid}q" style="font-size:38px;font-weight:800;line-height:1.18;color:var(--gold)">{esc(beat.get('quote', ''))}</div>
          <div class="sub" style="margin-top:20px;font-size:25px">{esc(beat.get('subtitle', ''))}</div>
        </div>
        """
        order = (right_block + left_block) if flip else (left_block + right_block)
        body = f'<div style="position:absolute;inset:20px 0 18px 0;display:flex;gap:48px;align-items:stretch">{order}</div>'
        js.append(f"tl.from('#{bid}k',{{opacity:0,duration:.4}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}p',{{opacity:0,x:-36,duration:.55,ease:'power3.out'}},{st+.45:.2f});")
        js.append(f"tl.from('#{bid}c',{{opacity:0,x:36,duration:.55,ease:'power3.out'}},{st+1.2:.2f});")
        js.append(f"tl.from('#{bid}q',{{opacity:0,y:16,duration:.45}},{st+2.0:.2f});")
        if milestones:
            m_st = max(0.5, min(2.2, (dur * 0.35) / max(1, len(milestones))))
            ids = ",".join(f"#{bid}m{j}" for j in range(len(milestones)))
            js.append(f"tl.from('{ids}',{{opacity:0,y:22,duration:.4,stagger:{m_st:.2f}}},{st+min(dur*0.45, 3.2):.2f});")

    elif layout == "pivot.cause-chain":
        steps = beat.get("steps", [])[:4]
        items_html = []
        for j, sp in enumerate(steps):
            items_html.append(
                f'<div class="chain-box" id="{bid}s{j}">'
                f'<div class="mono chain-num">BƯỚC 0{j+1} · {esc(sp.get("tag",""))}</div>'
                f'<div class="chain-title">{esc(sp.get("title",""))}</div>'
                f'<div class="chain-desc">{esc(sp.get("desc",""))}</div>'
                f'</div>'
            )
            if j < len(steps) - 1:
                items_html.append(
                    f'<div class="chain-arrow" id="{bid}ar{j}">'
                    f'<svg width="58" height="36" viewBox="0 0 58 36">'
                    f'<path d="M4 18 L48 18" stroke="var(--red)" stroke-width="5" stroke-linecap="round"/>'
                    f'<path d="M38 8 L50 18 L38 28" fill="none" stroke="var(--red)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
                    f'</svg></div>'
                )
        body = f"""
        <div style="position:absolute;inset:16px 0 14px 0;display:flex;flex-direction:column;gap:28px">
          <div>
            <div class="kick mono">{esc(beat.get('kicker', 'CHUỖI NHÂN QUẢ'))}</div>
            <div class="h1" id="{bid}h" style="font-size:60px;margin-top:10px">{esc(beat.get('headline', ''))}</div>
          </div>
          <div style="flex:1;display:flex;align-items:center;gap:10px">{''.join(items_html)}</div>
          <div class="sub" id="{bid}n" style="font-size:26px">{esc(beat.get('note', ''))}</div>
        </div>
        """
        c_step = max(0.8, min(3.6, (dur * 0.62) / max(1, len(steps))))
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:22,duration:.5}},{st+.2:.2f});")
        for j in range(len(steps)):
            tj = st + 0.7 + j * c_step
            js.append(f"tl.from('#{bid}s{j}',{{opacity:0,y:26,duration:.45,ease:'power3.out'}},{tj:.2f});")
            if j < len(steps) - 1:
                js.append(f"tl.from('#{bid}ar{j}',{{opacity:0,x:-12,duration:.3}},{tj+.35:.2f});")
        js.append(f"tl.from('#{bid}n',{{opacity:0,duration:.45}},{st+0.9+len(steps)*c_step:.2f});")

    elif layout == "pivot.quote-verdict":
        is_paper = (variant == "paper-quote")
        q_cls = "paper-box" if is_paper else "panel-inline"
        q_color = "var(--paper-ink)" if is_paper else "var(--cream)"
        p_html = render_photo_box(beat.get("photo"), f"{bid}p", project_dir, warnings,
                                  style="position:relative;width:100%;height:100%")
        body = f"""
        <div style="position:absolute;inset:20px 0 18px 0;display:flex;gap:44px;align-items:stretch">
          <div style="flex:0.85">{p_html}</div>
          <div class="{q_cls}" id="{bid}q" style="flex:1.15;padding:48px 52px;display:flex;flex-direction:column;justify-content:center;border-left:6px solid var(--red-hi)">
            <div class="kick mono" style="color:{'var(--red-hi)' if is_paper else 'var(--gold)'}">{esc(beat.get('kicker', 'TUYÊN BỐ / SẮC LỆNH'))}</div>
            <div style="font-size:46px;font-weight:800;line-height:1.18;margin-top:26px;color:{q_color}">“{esc(beat.get('quote', ''))}”</div>
            <div class="mono" style="margin-top:28px;font-size:20px;letter-spacing:2.5px;color:{'var(--red-hi)' if is_paper else 'var(--gold)'}">— {esc(beat.get('speaker', ''))}</div>
            <div style="margin-top:22px;font-size:26px;line-height:1.4;color:{q_color};opacity:.85">{esc(beat.get('subtitle', ''))}</div>
          </div>
        </div>
        """
        js.append(f"tl.from('#{bid}p',{{opacity:0,x:-36,duration:.6,ease:'power3.out'}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}q',{{opacity:0,x:36,duration:.6,ease:'power3.out'}},{st+.55:.2f});")
        js.append(f"tl.fromTo('#{bid}p .im img',{{scale:1.0}},{{scale:1.08,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "phase.timeline-rail":
        nodes = beat.get("nodes", [])[:5]
        accent = "var(--gold)" if variant == "gold-nodes" else "var(--red-hi)"
        cols_html = "".join(
            f'<div class="tl-node" id="{bid}n{j}">'
            f'<div class="tl-dot" style="background:{accent}"></div>'
            f'<div class="mono tl-date" style="color:var(--gold)">{esc(nd.get("date",""))}</div>'
            f'<div class="tl-card"><b>{esc(nd.get("title",""))}</b><p>{esc(nd.get("desc",""))}</p></div>'
            f'</div>'
            for j, nd in enumerate(nodes)
        )
        body = f"""
        <div style="position:absolute;inset:16px 0 14px 0;display:flex;flex-direction:column;gap:28px">
          <div>
            <div class="kick mono">{esc(beat.get('kicker', 'DIỄN BIẾN'))}</div>
            <div class="h1" id="{bid}h" style="font-size:60px;margin-top:10px">{esc(beat.get('headline', ''))}</div>
          </div>
          <div style="position:relative;flex:1;display:flex;flex-direction:column;justify-content:center">
            <div id="{bid}rail" style="position:absolute;left:24px;right:24px;top:92px;height:4px;background:var(--edge)"><div id="{bid}rfill" style="height:100%;width:0;background:{accent}"></div></div>
            <div style="display:grid;grid-template-columns:repeat({max(1,len(nodes))},1fr);gap:22px;position:relative;z-index:2;padding-top:78px">
              {cols_html}
            </div>
          </div>
        </div>
        """
        n_step = max(0.7, min(3.0, (dur * 0.6) / max(1, len(nodes))))
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:22,duration:.5}},{st+.2:.2f});")
        js.append(f"tl.to('#{bid}rfill',{{width:'100%',duration:{min(dur*0.65, len(nodes)*n_step):.2f},ease:'power1.out'}},{st+.65:.2f});")
        for j in range(len(nodes)):
            js.append(f"tl.from('#{bid}n{j}',{{opacity:0,y:24,duration:.45,ease:'power3.out'}},{st+.75+j*n_step:.2f});")

    elif layout == "phase.event-cards":
        cards = beat.get("cards", [])[:3]
        is_rows = (variant == "staggered-rows")
        c_cls = "card-inline l" if variant == "left-accent" else "card-inline"
        cards_html = "".join(
            f'<div class="{c_cls}" id="{bid}c{j}" style="padding:26px 28px">'
            f'<b style="font-size:36px;color:{"var(--gold)" if variant=="left-accent" else "var(--cream)"}">{esc(c.get("title",""))}</b>'
            f'<span class="mono" style="margin-top:10px">{esc(c.get("desc",""))}</span></div>'
            for j, c in enumerate(cards)
        )
        grid_style = "display:flex;flex-direction:column;gap:18px" if is_rows else f"display:grid;grid-template-columns:repeat({max(1,len(cards))},1fr);gap:26px"
        footer_html = ""
        if beat.get("footer_text"):
            footer_html = f"""
            <div class="kraft-inline" id="{bid}k" style="padding:26px 34px;display:block">
              <div class="k mono">{esc(beat.get('footer_kicker', 'TÁC ĐỘNG'))}</div>
              <div class="t" style="font-size:38px;margin-top:10px">{esc(beat.get('footer_text', ''))}</div>
            </div>
            """
        body = f"""
        <div style="position:absolute;inset:16px 0 14px 0;display:flex;flex-direction:column;gap:28px;justify-content:space-between">
          <div>
            <div class="kick mono">{esc(beat.get('kicker', ''))}</div>
            <div class="h1" id="{bid}h" style="font-size:62px;margin-top:8px">{esc(beat.get('headline', ''))}</div>
          </div>
          <div style="{grid_style}">{cards_html}</div>
          {footer_html}
        </div>
        """
        c_step = max(0.8, min(3.6, (dur * 0.58) / max(1, len(cards))))
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:24,duration:.5}},{st+.2:.2f});")
        for j in range(len(cards)):
            js.append(f"tl.from('#{bid}c{j}',{{opacity:0,y:26,duration:.45,ease:'power3.out'}},{st+.65+j*c_step:.2f});")
        if footer_html:
            js.append(f"tl.from('#{bid}k',{{opacity:0,y:26,duration:.5,ease:'power3.out'}},{st+0.9+len(cards)*c_step:.2f});")

    elif layout == "phase.photo-brief":
        photos = beat.get("photos", [])[:2]
        bullets = beat.get("bullets", [])[:3]
        p1 = render_photo_box(photos[0] if len(photos) > 0 else {}, f"{bid}p1", project_dir, warnings,
                              style="position:relative;width:100%;height:100%")
        p2 = render_photo_box(photos[1] if len(photos) > 1 else {}, f"{bid}p2", project_dir, warnings,
                              style="position:relative;width:100%;height:100%")
        bul_html = "".join(
            f'<div class="brief-item" id="{bid}bl{j}"><span class="mono brief-idx">0{j+1}</span><div>{esc(bl)}</div></div>'
            for j, bl in enumerate(bullets)
        )
        if variant == "stacked-right":
            body = f"""
            <div style="position:absolute;inset:16px 0 14px 0;display:flex;gap:42px;align-items:stretch">
              <div style="flex:1;display:flex;flex-direction:column;justify-content:center;gap:24px">
                <div class="kick mono">{esc(beat.get('kicker', ''))}</div>
                <div class="h1" id="{bid}h" style="font-size:56px">{esc(beat.get('headline', ''))}</div>
                <div style="display:flex;flex-direction:column;gap:18px;margin-top:8px">{bul_html}</div>
              </div>
              <div style="flex:1;display:flex;flex-direction:column;gap:22px">
                <div style="flex:1">{p1}</div>
                <div style="flex:1">{p2}</div>
              </div>
            </div>
            """
        else:
            body = f"""
            <div style="position:absolute;inset:14px 0 14px 0;display:flex;flex-direction:column;gap:22px">
              <div>
                <div class="kick mono">{esc(beat.get('kicker', ''))}</div>
                <div class="h1" id="{bid}h" style="font-size:56px;margin-top:6px">{esc(beat.get('headline', ''))}</div>
              </div>
              <div style="display:grid;grid-template-columns:1fr 1fr;gap:28px;height:410px">{p1}{p2}</div>
              <div style="display:grid;grid-template-columns:repeat({max(1,len(bullets))},1fr);gap:22px">{bul_html}</div>
            </div>
            """
        b_step = max(0.7, min(3.2, (dur * 0.5) / max(1, len(bullets))))
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:22,duration:.5}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}p1',{{opacity:0,y:24,duration:.55}},{st+.55:.2f});")
        js.append(f"tl.from('#{bid}p2',{{opacity:0,y:24,duration:.55}},{st+1.05:.2f});")
        for j in range(len(bullets)):
            js.append(f"tl.from('#{bid}bl{j}',{{opacity:0,y:18,duration:.4}},{st+1.45+j*b_step:.2f});")
        js.append(f"tl.fromTo('#{bid}p1 .im img,#{bid}p2 .im img',{{scale:1.0}},{{scale:1.07,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "phase.vertical-dossier":
        flip = (variant == "rail-right")
        bullets = beat.get("bullets", [])[:4]
        photo = beat.get("photo") or (beat.get("photos", [{}])[0] if beat.get("photos") else {})
        p_html = render_photo_box(photo, f"{bid}p", project_dir, warnings, style="position:relative;width:100%;height:100%")
        rail_items = "".join(
            f'<div class="v-step" id="{bid}vs{j}"><div class="v-dot"></div><div><div class="mono" style="font-size:15px;letter-spacing:2.5px;color:var(--gold)">MỤC 0{j+1}</div><div style="font-size:24px;line-height:1.4;color:var(--txt);margin-top:6px">{esc(bl)}</div></div></div>'
            for j, bl in enumerate(bullets)
        )
        rail_col = f"""
        <div style="flex:1.05;display:flex;flex-direction:column;justify-content:center;gap:22px">
          <div class="kick mono">{esc(beat.get('kicker', 'DIỄN BIẾN'))}</div>
          <div class="h1" id="{bid}h" style="font-size:54px">{esc(beat.get('headline', ''))}</div>
          <div class="v-rail" style="margin-top:8px">{rail_items}</div>
        </div>
        """
        media_col = f'<div style="flex:0.95">{p_html}</div>'
        order = (media_col + rail_col) if flip else (rail_col + media_col)
        body = f'<div style="position:absolute;inset:16px 0 16px 0;display:flex;gap:44px;align-items:stretch">{order}</div>'
        v_step = max(0.7, min(3.2, (dur * 0.55) / max(1, len(bullets))))
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:22,duration:.5}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}p',{{opacity:0,x:{-36 if flip else 36},duration:.6}},{st+.45:.2f});")
        for j in range(len(bullets)):
            js.append(f"tl.from('#{bid}vs{j}',{{opacity:0,x:{24 if flip else -24},duration:.45}},{st+.9+j*v_step:.2f});")
        js.append(f"tl.fromTo('#{bid}p .im img',{{scale:1.0}},{{scale:1.08,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "compare.versus-split":
        left = beat.get("left", {})
        right = beat.get("right", {})
        l_pts = "".join(f"<li>{esc(x)}</li>" for x in left.get("points", [])[:4])
        r_pts = "".join(f"<li>{esc(x)}</li>" for x in right.get("points", [])[:4])
        bal_html = ""
        if variant == "balance-bar" or beat.get("balance"):
            bal = beat.get("balance", {"left_pct": 50, "label": ""})
            lp = max(10, min(90, int(bal.get("left_pct", 50))))
            bal_html = f"""
            <div id="{bid}bal" style="margin-top:6px">
              <div style="display:flex;justify-content:space-between;font-size:16px;margin-bottom:8px" class="mono">
                <span style="color:var(--red-hi)">{esc(left.get('name',''))} ({lp}%)</span>
                <span style="color:var(--muted-ui)">{esc(bal.get('label',''))}</span>
                <span style="color:var(--gold)">{esc(right.get('name',''))} ({100-lp}%)</span>
              </div>
              <div style="height:18px;display:flex;border-radius:3px;overflow:hidden;background:var(--edge)">
                <div style="width:{lp}%;background:var(--red-hi)"></div>
                <div style="width:{100-lp}%;background:var(--gold)"></div>
              </div>
            </div>
            """
        body = f"""
        <div style="position:absolute;inset:14px 0 14px 0;display:flex;flex-direction:column;gap:24px">
          <div>
            <div class="kick mono">{esc(beat.get('kicker', 'ĐỐI CHIẾU'))}</div>
            <div class="h1" id="{bid}h" style="font-size:58px;margin-top:8px">{esc(beat.get('headline', ''))}</div>
          </div>
          <div style="flex:1;display:grid;grid-template-columns:1fr 1fr;gap:34px">
            <div class="panel-inline" id="{bid}L" style="padding:32px 38px;border-top:5px solid var(--red-hi)">
              <div class="mono" style="font-size:18px;letter-spacing:3px;color:var(--red-hi)">{esc(left.get('tag','PHE A'))}</div>
              <div class="h1" style="font-size:44px;margin-top:10px">{esc(left.get('name',''))}</div>
              <ul class="vs-list">{l_pts}</ul>
            </div>
            <div class="panel-inline" id="{bid}R" style="padding:32px 38px;border-top:5px solid var(--gold)">
              <div class="mono" style="font-size:18px;letter-spacing:3px;color:var(--gold)">{esc(right.get('tag','PHE B'))}</div>
              <div class="h1" style="font-size:44px;margin-top:10px">{esc(right.get('name',''))}</div>
              <ul class="vs-list">{r_pts}</ul>
            </div>
          </div>
          {bal_html}
        </div>
        """
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:22,duration:.5}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}L',{{opacity:0,x:-36,duration:.55,ease:'power3.out'}},{st+.55:.2f});")
        l_cnt = len(left.get("points", [])[:4])
        r_cnt = len(right.get("points", [])[:4])
        half_t = max(2.2, dur * 0.44)
        if l_cnt:
            l_st = max(0.5, min(2.2, (half_t - 1.0) / max(1, l_cnt)))
            js.append(f"tl.from('#{bid}L li',{{opacity:0,x:-14,duration:.4,stagger:{l_st:.2f}}},{st+1.1:.2f});")
        js.append(f"tl.from('#{bid}R',{{opacity:0,x:36,duration:.55,ease:'power3.out'}},{st+half_t:.2f});")
        if r_cnt:
            r_st = max(0.5, min(2.2, (dur - half_t - 2.0) / max(1, r_cnt)))
            js.append(f"tl.from('#{bid}R li',{{opacity:0,x:14,duration:.4,stagger:{r_st:.2f}}},{st+half_t+0.55:.2f});")
        if bal_html:
            js.append(f"tl.from('#{bid}bal',{{opacity:0,y:16,duration:.45}},{st+min(dur*0.8, half_t+2.2):.2f});")

    elif layout == "compare.matrix-table":
        cols = beat.get("columns", ["TIÊU CHÍ", "PHƯƠNG ÁN A", "PHƯƠNG ÁN B"])
        rows = beat.get("rows", [])[:5]
        is_paper = (variant == "paper-ledger")
        tbl_cls = "intel-tbl paper" if is_paper else "intel-tbl"
        th = "".join(f"<th class='mono'>{esc(c)}</th>" for c in cols)
        trs = "".join(
            f"<tr id='{bid}tr{j}'>" + "".join(f"<td>{esc(cell)}</td>" for cell in r) + "</tr>"
            for j, r in enumerate(rows)
        )
        body = f"""
        <div style="position:absolute;inset:14px 0 14px 0;display:flex;flex-direction:column;gap:24px">
          <div>
            <div class="kick mono">{esc(beat.get('kicker', 'BẢNG ĐỐI CHIẾU'))}</div>
            <div class="h1" id="{bid}h" style="font-size:58px;margin-top:8px">{esc(beat.get('headline', ''))}</div>
          </div>
          <div style="flex:1;display:flex;align-items:center">
            <table class="{tbl_cls}"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>
          </div>
          <div class="sub" id="{bid}n" style="font-size:25px">{esc(beat.get('note', ''))}</div>
        </div>
        """
        r_step = max(0.6, min(2.6, (dur * 0.58) / max(1, len(rows))))
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:22,duration:.5}},{st+.2:.2f});")
        for j in range(len(rows)):
            js.append(f"tl.from('#{bid}tr{j}',{{opacity:0,y:18,duration:.4}},{st+.65+j*r_step:.2f});")
        js.append(f"tl.from('#{bid}n',{{opacity:0,duration:.45}},{st+0.9+len(rows)*r_step:.2f});")

    elif layout == "compare.scorecard":
        left = beat.get("left", {})
        right = beat.get("right", {})
        pairs = beat.get("pairs", [])[:4]
        rows_html = "".join(
            f'<div class="duel-row" id="{bid}dr{j}">'
            f'<div class="duel-cell left">{esc(pr.get("left",""))}</div>'
            f'<div class="duel-mid mono">{esc(pr.get("label", f"0{j+1}"))}</div>'
            f'<div class="duel-cell right">{esc(pr.get("right",""))}</div>'
            f'</div>'
            for j, pr in enumerate(pairs)
        )
        body = f"""
        <div style="position:absolute;inset:14px 0 14px 0;display:flex;flex-direction:column;gap:22px">
          <div>
            <div class="kick mono">{esc(beat.get('kicker', 'ĐỐI CHIẾU TRỰC DIỆN'))}</div>
            <div class="h1" id="{bid}h" style="font-size:56px;margin-top:8px">{esc(beat.get('headline', ''))}</div>
          </div>
          <div style="display:grid;grid-template-columns:1fr 160px 1fr;gap:18px;align-items:center">
            <div class="mono" style="font-size:22px;font-weight:700;color:var(--red-hi);border-bottom:3px solid var(--red-hi);padding-bottom:10px">{esc(left.get('name','PHE A'))}</div>
            <div class="mono" style="text-align:center;font-size:20px;font-weight:700;color:var(--muted-ui)">VS</div>
            <div class="mono" style="font-size:22px;font-weight:700;color:var(--gold);border-bottom:3px solid var(--gold);padding-bottom:10px;text-align:right">{esc(right.get('name','PHE B'))}</div>
          </div>
          <div style="flex:1;display:flex;flex-direction:column;justify-content:center;gap:18px">{rows_html}</div>
        </div>
        """
        d_step = max(0.7, min(3.2, (dur * 0.6) / max(1, len(pairs))))
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:22,duration:.5}},{st+.2:.2f});")
        for j in range(len(pairs)):
            js.append(f"tl.from('#{bid}dr{j}',{{opacity:0,y:22,duration:.45,ease:'power3.out'}},{st+.75+j*d_step:.2f});")

    elif layout == "map.dossier-geo":
        flip = (variant == "map-left")
        cards = beat.get("cards", [])[:3]
        cards_html = "".join(
            f'<div class="card-inline" id="{bid}c{j}" style="padding:18px 20px">'
            f'<b style="font-size:34px">{esc(c.get("title",""))}</b>'
            f'<span class="mono" style="font-size:15px">{esc(c.get("desc",""))}</span></div>'
            for j, c in enumerate(cards)
        )
        map_inner = render_map_inner(beat.get("map", {}), bid, project_dir, warnings, js, st)
        info_col = f"""
        <div style="flex:0.88;display:flex;flex-direction:column;gap:20px">
          <div class="h1" id="{bid}h" style="font-size:52px">{esc(beat.get('headline', ''))}</div>
          <div><span class="tag red mono" style="font-size:18px;padding:6px 16px">{esc(beat.get('badge', date_txt))}</span></div>
          <div style="display:grid;grid-template-columns:repeat({max(1,len(cards))},1fr);gap:14px">{cards_html}</div>
          {render_photo_box(beat.get("photo"), f"{bid}p", project_dir, warnings, style="position:relative;flex:1;min-height:240px") if beat.get("photo") else f'<div class="sub" style="margin-top:10px">{esc(beat.get("note",""))}</div>'}
        </div>
        """
        map_col = f"""
        <div style="flex:1.12;display:flex;flex-direction:column;gap:12px">
          <div id="{bid}m" style="flex:1;background:var(--paper);padding:14px;box-shadow:0 24px 50px rgba(0,0,0,.45);overflow:hidden;position:relative">
            <div style="width:100%;height:100%;overflow:hidden;position:relative">{map_inner}</div>
          </div>
          <div class="mono" style="font-size:16px;letter-spacing:2px;color:var(--muted-ui);text-transform:uppercase">{esc(beat.get('map_caption', ''))}</div>
        </div>
        """
        order = (map_col + info_col) if flip else (info_col + map_col)
        body = f'<div style="position:absolute;inset:14px 0 14px 0;display:flex;gap:38px;align-items:stretch">{order}</div>'
        js.append(f"tl.from('#{bid}m',{{opacity:0,x:{-36 if flip else 36},duration:.6,ease:'power3.out'}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:20,duration:.5}},{st+.35:.2f});")
        c_step = max(0.6, min(2.8, (dur * 0.42) / max(1, len(cards))))
        for j in range(len(cards)):
            js.append(f"tl.from('#{bid}c{j}',{{opacity:0,y:18,duration:.45}},{st+.8+j*c_step:.2f});")
        if beat.get("photo"):
            js.append(f"tl.from('#{bid}p',{{opacity:0,y:20,duration:.5}},{st+1.2:.2f});")
            js.append(f"tl.fromTo('#{bid}p .im img',{{scale:1.0}},{{scale:1.08,duration:{dur:.2f},ease:'none'}},{st:.2f});")
        js.append(f"tl.fromTo('#{bid}m svg,#{bid}m img',{{scale:1.0}},{{scale:1.06,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "map.focus-banner":
        top_cards = (variant == "cards-top")
        cards = beat.get("cards", [])[:3]
        cards_html = "".join(
            f'<div class="card-inline" id="{bid}c{j}" style="padding:18px 24px"><b style="font-size:34px">{esc(c.get("title",""))}</b>'
            f'<span class="mono" style="font-size:15px">{esc(c.get("desc",""))}</span></div>'
            for j, c in enumerate(cards)
        )
        map_inner = render_map_inner(beat.get("map", {}), bid, project_dir, warnings, js, st)
        map_block = f"""
        <div id="{bid}m" style="flex:1;background:var(--paper);padding:12px;box-shadow:0 22px 46px rgba(0,0,0,.42);overflow:hidden;position:relative">
          <div style="width:100%;height:100%;overflow:hidden;position:relative">{map_inner}</div>
        </div>
        """
        strip_block = f'<div style="display:grid;grid-template-columns:repeat({max(1,len(cards))},1fr);gap:22px">{cards_html}</div>'
        middle = (strip_block + map_block) if top_cards else (map_block + strip_block)
        body = f"""
        <div style="position:absolute;inset:12px 0 12px 0;display:flex;flex-direction:column;gap:20px">
          <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:24px">
            <div class="h1" id="{bid}h" style="font-size:52px">{esc(beat.get('headline', ''))}</div>
            <span class="tag red mono" style="font-size:18px;padding:6px 16px;white-space:nowrap">{esc(beat.get('badge', date_txt))}</span>
          </div>
          {middle}
        </div>
        """
        c_step = max(0.7, min(3.0, (dur * 0.45) / max(1, len(cards))))
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:20,duration:.5}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}m',{{opacity:0,y:24,duration:.6}},{st+.4:.2f});")
        for j in range(len(cards)):
            js.append(f"tl.from('#{bid}c{j}',{{opacity:0,y:20,duration:.45}},{st+.95+j*c_step:.2f});")
        js.append(f"tl.fromTo('#{bid}m svg,#{bid}m img',{{scale:1.0}},{{scale:1.06,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "map.split-callout":
        flip = (variant == "sidebar-right")
        cards = beat.get("cards", [])[:3]
        cards_html = "".join(
            f'<div class="card-inline l" id="{bid}c{j}" style="padding:18px 22px"><b style="font-size:30px;color:var(--gold)">{esc(c.get("title",""))}</b>'
            f'<span class="mono" style="font-size:15px">{esc(c.get("desc",""))}</span></div>'
            for j, c in enumerate(cards)
        )
        map_inner = render_map_inner(beat.get("map", {}), bid, project_dir, warnings, js, st)
        side_col = f"""
        <div style="flex:0.62;display:flex;flex-direction:column;justify-content:center;gap:18px">
          <div><span class="tag red mono" style="font-size:17px;padding:6px 14px">{esc(beat.get('badge', date_txt))}</span></div>
          <div class="h1" id="{bid}h" style="font-size:48px">{esc(beat.get('headline', ''))}</div>
          <div style="display:flex;flex-direction:column;gap:14px;margin-top:6px">{cards_html}</div>
        </div>
        """
        map_col = f"""
        <div style="flex:1.38;display:flex;flex-direction:column;gap:10px">
          <div id="{bid}m" style="flex:1;background:var(--paper);padding:12px;box-shadow:0 24px 50px rgba(0,0,0,.45);overflow:hidden;position:relative">
            <div style="width:100%;height:100%;overflow:hidden;position:relative">{map_inner}</div>
          </div>
          <div class="mono" style="font-size:15px;letter-spacing:2px;color:var(--muted-ui);text-transform:uppercase">{esc(beat.get('map_caption', ''))}</div>
        </div>
        """
        order = (map_col + side_col) if flip else (side_col + map_col)
        body = f'<div style="position:absolute;inset:14px 0 14px 0;display:flex;gap:34px;align-items:stretch">{order}</div>'
        c_step = max(0.7, min(3.0, (dur * 0.45) / max(1, len(cards))))
        js.append(f"tl.from('#{bid}m',{{opacity:0,duration:.6}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:20,duration:.5}},{st+.35:.2f});")
        for j in range(len(cards)):
            js.append(f"tl.from('#{bid}c{j}',{{opacity:0,x:{24 if flip else -24},duration:.45}},{st+.85+j*c_step:.2f});")
        js.append(f"tl.fromTo('#{bid}m svg,#{bid}m img',{{scale:1.0}},{{scale:1.06,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "doc.excerpt-highlight":
        flip = (variant == "paper-right")
        stamp = beat.get("stamp", "HỒ SƠ MẬT")
        paper_col = f"""
        <div class="paper-box" id="{bid}doc" style="flex:1.15;padding:42px 48px;position:relative;display:flex;flex-direction:column;justify-content:center">
          <div class="stamp mono" id="{bid}st">{esc(stamp)}</div>
          <div class="mono" style="font-size:18px;letter-spacing:3px;color:var(--red-hi);font-weight:700">{esc(beat.get('doc_header', 'TRÍCH ĐOẠN TÀI LIỆU'))}</div>
          <div class="doc-excerpt" style="margin-top:24px">{esc_mark(beat.get('excerpt', ''))}</div>
          <div class="mono" style="margin-top:28px;font-size:16px;letter-spacing:2px;opacity:.7">{esc(beat.get('doc_footer', ''))}</div>
        </div>
        """
        side_col = f"""
        <div style="flex:0.85;display:flex;flex-direction:column;gap:22px;justify-content:center">
          <div class="kick mono">{esc(beat.get('kicker', ''))}</div>
          <div class="h1" id="{bid}h" style="font-size:52px">{esc(beat.get('headline', ''))}</div>
          {render_photo_box(beat.get("photo"), f"{bid}p", project_dir, warnings, style="position:relative;width:100%;height:340px") if beat.get("photo") else ""}
          <div class="sub" style="font-size:25px">{esc(beat.get('subtitle', ''))}</div>
        </div>
        """
        order = (side_col + paper_col) if flip else (paper_col + side_col)
        body = f'<div style="position:absolute;inset:16px 0 14px 0;display:flex;gap:44px;align-items:stretch">{order}</div>'
        js.append(f"tl.from('#{bid}doc',{{opacity:0,y:26,duration:.6,ease:'power3.out'}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:20,duration:.5}},{st+.45:.2f});")
        js.append(f"tl.from('#{bid}doc .hl',{{backgroundColor:'transparent',color:'var(--paper-ink)',duration:.45,stagger:.6}},{st+1.0:.2f});")
        js.append(f"tl.from('#{bid}st',{{opacity:0,scale:1.7,rotation:-18,duration:.35,ease:'back.out(1.6)'}},{st+1.9:.2f});")
        if beat.get("photo"):
            js.append(f"tl.fromTo('#{bid}p .im img',{{scale:1.0}},{{scale:1.08,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "doc.redacted-file":
        lines = beat.get("lines", [beat.get("excerpt", ""), beat.get("subtitle", "")])
        lines_html = "".join(
            f'<div class="redact-line" id="{bid}rl{j}"><span class="redact-bar" id="{bid}rb{j}"></span>{esc(ln)}</div>'
            for j, ln in enumerate(lines[:4]) if ln
        )
        body = f"""
        <div style="position:absolute;inset:16px 0 16px 0;display:flex;gap:40px;align-items:stretch">
          <div class="paper-box" id="{bid}doc" style="flex:1.25;padding:44px 50px;position:relative;display:flex;flex-direction:column;justify-content:center;gap:22px">
            <div class="stamp mono" id="{bid}st">{esc(beat.get('stamp', 'GIẢI MẬT'))}</div>
            <div class="mono" style="font-size:18px;letter-spacing:3.5px;color:var(--red-hi);font-weight:700">{esc(beat.get('doc_header', 'TÀI LIỆU LƯU TRỮ'))}</div>
            <div class="h1" style="font-size:48px;color:var(--paper-ink)">{esc(beat.get('headline', ''))}</div>
            <div style="display:flex;flex-direction:column;gap:18px;margin-top:8px">{lines_html}</div>
          </div>
          {f'<div style="flex:0.75">{render_photo_box(beat.get("photo"), f"{bid}p", project_dir, warnings, style="position:relative;width:100%;height:100%")}</div>' if (variant == "sheet-with-photo" and beat.get("photo")) else ""}
        </div>
        """
        js.append(f"tl.from('#{bid}doc',{{opacity:0,y:24,duration:.55}},{st+.2:.2f});")
        for j in range(len([x for x in lines[:4] if x])):
            js.append(f"tl.to('#{bid}rb{j}',{{scaleX:0,transformOrigin:'right center',duration:.75,ease:'power2.inOut'}},{st+.9+j*1.1:.2f});")
        js.append(f"tl.from('#{bid}st',{{opacity:0,scale:1.7,duration:.35,ease:'back.out(1.6)'}},{st+2.2:.2f});")
        if variant == "sheet-with-photo" and beat.get("photo"):
            js.append(f"tl.fromTo('#{bid}p .im img',{{scale:1.0}},{{scale:1.08,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "doc.entity-profile":
        flip = (variant == "portrait-right")
        specs = beat.get("specs", [])[:4]
        spec_rows = "".join(
            f'<div class="spec-row" id="{bid}sp{j}"><span class="mono">{esc(s.get("k",""))}</span><b>{esc(s.get("v",""))}</b></div>'
            for j, s in enumerate(specs)
        )
        photo_col = render_photo_box(beat.get("photo"), f"{bid}p", project_dir, warnings,
                                     style="position:relative;flex:0.78;height:100%")
        info_col = f"""
        <div class="panel-inline" id="{bid}c" style="flex:1.22;padding:38px 46px;display:flex;flex-direction:column;justify-content:center;gap:20px">
          <div class="kick mono">{esc(beat.get('kicker', 'HỒ SƠ ĐỐI TƯỢNG'))}</div>
          <div class="h1" id="{bid}h" style="font-size:58px">{esc(beat.get('name', beat.get('headline', '')))}</div>
          <div style="display:flex;flex-direction:column;gap:12px;margin-top:6px">{spec_rows}</div>
          <div class="sub" style="margin-top:10px;font-size:26px">{esc(beat.get('verdict', ''))}</div>
        </div>
        """
        order = (info_col + photo_col) if flip else (photo_col + info_col)
        body = f'<div style="position:absolute;inset:18px 0 18px 0;display:flex;gap:42px;align-items:stretch">{order}</div>'
        js.append(f"tl.from('#{bid}p',{{opacity:0,x:{36 if flip else -36},duration:.6,ease:'power3.out'}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}c',{{opacity:0,x:{-36 if flip else 36},duration:.6,ease:'power3.out'}},{st+.45:.2f});")
        for j in range(len(specs)):
            js.append(f"tl.from('#{bid}sp{j}',{{opacity:0,x:-16,duration:.35}},{st+.9+j*.55:.2f});")
        js.append(f"tl.fromTo('#{bid}p .im img',{{scale:1.0}},{{scale:1.08,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "doc.dual-profile":
        entities = beat.get("entities", [beat.get("left", {}), beat.get("right", {})])[:2]
        cols_html = []
        for j, ent in enumerate(entities):
            p_html = render_photo_box(ent.get("photo"), f"{bid}ep{j}", project_dir, warnings, style="position:relative;width:100%;height:300px")
            cols_html.append(f"""
            <div class="panel-inline" id="{bid}ec{j}" style="padding:26px 30px;display:flex;flex-direction:column;gap:16px;border-top:4px solid {'var(--red-hi)' if j==0 else 'var(--gold)'}">
              {p_html}
              <div class="mono" style="font-size:16px;letter-spacing:2.5px;color:{'var(--red-hi)' if j==0 else 'var(--gold)'}">{esc(ent.get('role', ent.get('tag','')))}</div>
              <div class="h1" style="font-size:40px">{esc(ent.get('name', ''))}</div>
              <div class="sub" style="font-size:23px">{esc(ent.get('summary', ''))}</div>
            </div>
            """)
        body = f"""
        <div style="position:absolute;inset:14px 0 14px 0;display:flex;flex-direction:column;gap:22px">
          <div class="h1" id="{bid}h" style="font-size:54px">{esc(beat.get('headline', ''))}</div>
          <div style="flex:1;display:grid;grid-template-columns:1fr 1fr;gap:34px">{''.join(cols_html)}</div>
        </div>
        """
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:20,duration:.5}},{st+.2:.2f});")
        js.append(f"tl.from('#{bid}ec0',{{opacity:0,x:-30,duration:.55}},{st+.55:.2f});")
        js.append(f"tl.from('#{bid}ec1',{{opacity:0,x:30,duration:.55}},{st+1.1:.2f});")
        js.append(f"tl.fromTo('#{bid}ep0 .im img,#{bid}ep1 .im img',{{scale:1.0}},{{scale:1.07,duration:{dur:.2f},ease:'none'}},{st:.2f});")

    elif layout == "outro.metric-question":
        flip = (variant == "ring-left")
        ring = f"""
        <div style="flex:0.42;display:flex;align-items:center;justify-content:center">
          <div class="count-ring" id="{bid}cnt">
            <b class="mono">{esc(beat.get('metric_value', ''))}</b>
            <em class="mono">{esc(beat.get('metric_unit', ''))}</em>
          </div>
        </div>
        """
        txt = f"""
        <div style="flex:1;display:flex;flex-direction:column;justify-content:center;gap:20px">
          <div class="kick mono" id="{bid}k">{esc(beat.get('kicker', 'KẾT LUẬN HỒ SƠ'))}</div>
          <div class="h1" id="{bid}h" style="font-size:68px">{esc(beat.get('headline', ''))}</div>
          <div class="sub" id="{bid}s" style="max-width:1020px">{esc(beat.get('subtitle', ''))}</div>
        </div>
        """
        order = (ring + txt) if flip else (txt + ring)
        body = f"""
        <div style="position:absolute;inset:14px 0 14px 0;display:flex;flex-direction:column;justify-content:space-between;gap:28px">
          <div style="flex:1;display:flex;gap:48px;align-items:center">{order}</div>
          <div class="qstrip-inline" id="{bid}q">
            <div class="k mono">{esc(beat.get('question_kicker', 'CÂU HỎI DÀNH CHO BẠN'))}</div>
            <div class="t">{esc(beat.get('question', ''))}</div>
          </div>
        </div>
        """
        js.append(f"tl.from('#{bid}k',{{opacity:0,duration:.4}},{st+.25:.2f});")
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:24,duration:.55}},{st+.55:.2f});")
        js.append(f"tl.from('#{bid}cnt',{{opacity:0,scale:.72,duration:.6,ease:'back.out(1.6)'}},{st+min(dur*0.24, 4.5):.2f});")
        js.append(f"tl.from('#{bid}s',{{opacity:0,y:14,duration:.5}},{st+min(dur*0.48, 8.5):.2f});")
        js.append(f"tl.from('#{bid}q',{{opacity:0,x:-90,duration:.6,ease:'power3.out'}},{st+min(dur*0.68, 14.0):.2f});")

    elif layout == "outro.verdict-summary":
        pts = beat.get("points", [])[:3]
        pts_html = "".join(
            f'<div class="card-inline" id="{bid}v{j}" style="padding:26px 28px">'
            f'<div class="mono" style="font-size:17px;letter-spacing:3px;color:var(--gold)">ĐIỂM 0{j+1}</div>'
            f'<div style="font-size:28px;font-weight:700;margin-top:10px;color:var(--cream)">{esc(p.get("title",""))}</div>'
            f'<div style="font-size:21px;margin-top:8px;color:var(--txt);line-height:1.35">{esc(p.get("desc",""))}</div></div>'
            for j, p in enumerate(pts)
        )
        body = f"""
        <div style="position:absolute;inset:14px 0 14px 0;display:flex;flex-direction:column;justify-content:space-between;gap:26px">
          <div>
            <div class="kick mono">{esc(beat.get('kicker', 'TỔNG KẾT HỒ SƠ'))}</div>
            <div class="h1" id="{bid}h" style="font-size:60px;margin-top:8px">{esc(beat.get('headline', ''))}</div>
          </div>
          <div style="display:grid;grid-template-columns:repeat({max(1,len(pts))},1fr);gap:24px">{pts_html}</div>
          <div class="qstrip-inline" id="{bid}q">
            <div class="k mono">{esc(beat.get('question_kicker', 'CÂU HỎI DÀNH CHO BẠN'))}</div>
            <div class="t">{esc(beat.get('question', ''))}</div>
          </div>
        </div>
        """
        v_step = max(0.8, min(3.6, (dur * 0.5) / max(1, len(pts))))
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:24,duration:.5}},{st+.2:.2f});")
        for j in range(len(pts)):
            js.append(f"tl.from('#{bid}v{j}',{{opacity:0,y:24,duration:.45}},{st+.75+j*v_step:.2f});")
        js.append(f"tl.from('#{bid}q',{{opacity:0,y:28,duration:.55,ease:'power3.out'}},{st+min(dur*0.68, 12.0):.2f});")

    elif layout == "outro.split-takeaway":
        flip = (variant == "metric-right")
        metric_box = f"""
        <div class="panel-inline" id="{bid}mb" style="flex:0.72;padding:44px 40px;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;border-top:6px solid var(--gold)">
          <div class="mono" style="font-size:18px;letter-spacing:3.5px;color:var(--mut)">{esc(beat.get('kicker', 'CON SỐ CHỐT'))}</div>
          <div class="mono" style="font-size:128px;font-weight:800;line-height:1;color:var(--gold);margin-top:18px">{esc(beat.get('metric_value', ''))}</div>
          <div class="mono" style="font-size:32px;letter-spacing:4px;color:var(--cream);margin-top:12px">{esc(beat.get('metric_unit', ''))}</div>
        </div>
        """
        right_box = f"""
        <div style="flex:1.28;display:flex;flex-direction:column;justify-content:space-between;gap:24px">
          <div style="display:flex;flex-direction:column;gap:20px;padding-top:18px">
            <div class="h1" id="{bid}h" style="font-size:64px">{esc(beat.get('headline', ''))}</div>
            <div class="sub" id="{bid}s">{esc(beat.get('subtitle', ''))}</div>
          </div>
          <div class="qstrip-inline" id="{bid}q">
            <div class="k mono">{esc(beat.get('question_kicker', 'CÂU HỎI DÀNH CHO BẠN'))}</div>
            <div class="t">{esc(beat.get('question', ''))}</div>
          </div>
        </div>
        """
        order = (right_box + metric_box) if flip else (metric_box + right_box)
        body = f'<div style="position:absolute;inset:18px 0 18px 0;display:flex;gap:44px;align-items:stretch">{order}</div>'
        js.append(f"tl.from('#{bid}h',{{opacity:0,y:24,duration:.55}},{st+.25:.2f});")
        js.append(f"tl.from('#{bid}mb',{{opacity:0,scale:.92,duration:.6,ease:'power3.out'}},{st+min(dur*0.22, 4.0):.2f});")
        js.append(f"tl.from('#{bid}s',{{opacity:0,y:14,duration:.5}},{st+min(dur*0.45, 8.0):.2f});")
        js.append(f"tl.from('#{bid}q',{{opacity:0,y:24,duration:.55,ease:'power3.out'}},{st+min(dur*0.68, 13.5):.2f});")

    else:
        warnings.append(f"[{bid}] Layout không xác định '{layout}', bỏ qua.")
        body = f'<div class="h1">{esc(beat.get("headline", ""))}</div>'

    # Không scale/translate .stage để chữ và khung luôn sắc nét tuyệt đối, không rung lắc!
    beat_html = f"""
  <!-- {bid.upper()} ({layout} · {variant}) {st}s..{round(st+dur,2)}s -->
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="3">
    {meta_html}
    <div class="stage">
      {body}
    </div>
  </div>"""
    return beat_html, "\n".join(js)


def build_chrome_html(chrome_style, header_title, total_dur, total_beats):
    if chrome_style == "classified-stamp":
        return f"""
  <div id="chrome" class="clip chrome-classified" data-start="0" data-duration="{total_dur}" data-track-index="2">
    <div id="hd" class="mono"><span class="badge-code">HỒ SƠ</span> {esc(header_title)}</div>
    <div id="rule" style="top:auto;bottom:48px"></div>
    <div id="fill" style="top:auto;bottom:48px"></div>
    <div id="knob" style="top:auto;bottom:44px"></div>
  </div>"""
    elif chrome_style == "editorial-rule":
        return f"""
  <div id="chrome" class="clip chrome-editorial" data-start="0" data-duration="{total_dur}" data-track-index="2">
    <div id="hd" class="mono" style="left:50%;transform:translateX(-50%)">{esc(header_title)}</div>
    <div id="rule" style="top:100px;height:4px;border-top:1px solid var(--rule-line);border-bottom:1px solid var(--rule-line);background:none"></div>
    <div id="fill" style="top:101px"></div>
    <div id="knob" style="top:96px"></div>
  </div>"""
    elif chrome_style == "minimal-frame":
        return f"""
  <div id="chrome" class="clip chrome-minimal" data-start="0" data-duration="{total_dur}" data-track-index="2">
    <div id="hd" class="mono" style="opacity:.85">{esc(header_title)}</div>
    <div id="rule" style="left:auto;right:48px;top:120px;bottom:110px;width:2px;height:auto"></div>
    <div id="fill" class="vfill" style="left:auto;right:47px;top:120px;width:4px;height:0"></div>
    <div id="knob" style="display:none"></div>
  </div>"""
    elif chrome_style == "folder-tab":
        return f"""
  <div id="chrome" class="clip chrome-folder" data-start="0" data-duration="{total_dur}" data-track-index="2">
    <div id="hd" class="mono" style="top:34px;background:var(--panel2);border:1.5px solid var(--edge);border-bottom:0;padding:10px 24px">{esc(header_title)}</div>
    <div id="rule" style="top:auto;bottom:46px"></div>
    <div id="fill" style="top:auto;bottom:46px"></div>
    <div id="knob" style="top:auto;bottom:42px"></div>
  </div>"""
    elif chrome_style == "broadcast-ticker":
        ticks = "".join(
            f'<div style="flex:1;height:100%;border-right:2px solid var(--bg)"></div>'
            for _ in range(max(1, total_beats))
        )
        return f"""
  <div id="chrome" class="clip chrome-ticker" data-start="0" data-duration="{total_dur}" data-track-index="2">
    <div id="hd" class="mono"><span style="color:var(--red-hi);margin-right:10px">■</span>{esc(header_title)}</div>
    <div id="rule" style="top:auto;bottom:44px;height:6px;display:flex;overflow:hidden">{ticks}</div>
    <div id="fill" style="top:auto;bottom:44px;height:6px"></div>
    <div id="knob" style="display:none"></div>
  </div>"""
    else:  # classic-bar
        return f"""
  <div id="chrome" class="clip chrome-classic" data-start="0" data-duration="{total_dur}" data-track-index="2">
    <div id="hd" class="mono">{esc(header_title)}</div>
    <div id="rule"></div><div id="fill"></div><div id="knob"></div>
  </div>"""


def build_texture_css(texture_name):
    if texture_name == "micro-grid":
        return "#bg-tex{position:absolute;inset:0;background-image:linear-gradient(var(--tex-line) 1px,transparent 1px),linear-gradient(90deg,var(--tex-line) 1px,transparent 1px);background-size:48px 48px;pointer-events:none}"
    elif texture_name == "dot-matrix":
        return "#bg-tex{position:absolute;inset:0;background-image:radial-gradient(var(--tex-line) 1.5px,transparent 1.5px);background-size:32px 32px;pointer-events:none}"
    elif texture_name == "ledger-lines":
        return "#bg-tex{position:absolute;inset:0;background-image:linear-gradient(var(--tex-line) 1px,transparent 1px);background-size:100% 44px;pointer-events:none}"
    elif texture_name == "crosshair-radar":
        return "#bg-tex{position:absolute;inset:44px;border:1px dashed var(--tex-line);pointer-events:none}#bg-tex:before,#bg-tex:after{content:'+';position:absolute;font:700 22px 'Plex Mono',monospace;color:var(--rule-line)}#bg-tex:before{left:14px;top:8px}#bg-tex:after{right:14px;bottom:8px}"
    return "#bg-tex{display:none}"


BASE_CSS = """
@font-face{font-family:"Roboto";font-weight:100 900;src:url(assets/fonts/Roboto.ttf)}
@font-face{font-family:"Inter";font-weight:100 900;src:url(assets/fonts/Inter.ttf)}
@font-face{font-family:"Barlow Condensed";font-weight:700;src:url(assets/fonts/BarlowCondensed-Bold.ttf)}
@font-face{font-family:"Barlow Condensed";font-weight:800;src:url(assets/fonts/BarlowCondensed-ExtraBold.ttf)}
@font-face{font-family:"Be Vietnam Pro";font-weight:500;src:url(assets/fonts/BeVietnamPro-Medium.ttf)}
@font-face{font-family:"Be Vietnam Pro";font-weight:700;src:url(assets/fonts/BeVietnamPro-Bold.ttf)}
@font-face{font-family:"Be Vietnam Pro";font-weight:800;src:url(assets/fonts/BeVietnamPro-ExtraBold.ttf)}
@font-face{font-family:"Plex Mono";font-weight:400;src:url(assets/fonts/IBMPlexMono-Regular.ttf)}
@font-face{font-family:"Plex Mono";font-weight:700;src:url(assets/fonts/IBMPlexMono-Bold.ttf)}
:root{--frame-line:rgba(255,255,255,.1);--rule-line:rgba(255,255,255,.14);--tex-line:rgba(255,255,255,.04)}
*{box-sizing:border-box}
html,body{margin:0;width:1920px;height:1080px;overflow:hidden;background:#000;font-family:var(--font-body);color:var(--cream)}
#root{position:relative;width:1920px;height:1080px;overflow:hidden;background:var(--bg)}
#bg{position:absolute;inset:0;overflow:hidden;background:linear-gradient(160deg,var(--bg) 20%,var(--bg2))}
#bg-glow{position:absolute;left:-20%;top:-20%;width:140%;height:140%;background:radial-gradient(ellipse 46% 42% at 72% 78%,var(--glow),transparent 62%),radial-gradient(ellipse 38% 36% at 24% 28%,rgba(255,255,255,.035),transparent 58%);pointer-events:none}
#frame{position:absolute;inset:28px;border:1.5px solid var(--frame-line)}
.mono{font-family:"Plex Mono","Courier New",monospace}
#hd{position:absolute;left:87px;top:52px;font-size:21px;font-weight:700;letter-spacing:4px;color:var(--cream);text-transform:uppercase}
.badge-code{display:inline-block;background:var(--red-hi);color:#fff;padding:3px 10px;margin-right:10px;font-size:16px;letter-spacing:2px}
.dt{position:absolute;right:93px;top:54px;font-size:20px;letter-spacing:2px;color:var(--muted-ui)}
#rule{position:absolute;left:87px;right:93px;top:104px;height:2px;background:var(--rule-line)}
#fill{position:absolute;left:87px;top:104px;height:3px;width:0;background:linear-gradient(90deg,var(--red-hi),var(--salmon))}
#knob{position:absolute;top:99px;left:87px;width:12px;height:12px;border-radius:50%;background:var(--gold)}
.src{position:absolute;left:87px;bottom:64px;font-size:16px;letter-spacing:1.5px;color:var(--mut);text-transform:uppercase;max-width:1480px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pg-idx{position:absolute;right:93px;bottom:64px;font-size:16px;letter-spacing:2px;color:var(--muted-ui)}
.beat{position:absolute;inset:0}
.stage{position:absolute;left:87px;right:93px;top:128px;bottom:106px}
.panel,.panel-inline{background:var(--panel);border:1.5px solid var(--edge);box-shadow:0 20px 44px rgba(0,0,0,.22)}
.panel{position:absolute}
.paper-box{background:var(--paper);color:var(--paper-ink);box-shadow:0 20px 42px rgba(0,0,0,.28)}
.kick{font-size:19px;font-weight:700;letter-spacing:3.5px;color:var(--gold);text-transform:uppercase}
.tag{display:inline-block;border:2px solid var(--gold);color:var(--gold);padding:7px 20px;font-size:22px;font-weight:700;letter-spacing:3px}
.tag.red{background:var(--red-hi);border-color:var(--red-hi);color:#fff}
.h1{font-family:var(--font-head);font-weight:800;line-height:1.22;letter-spacing:var(--h-track);color:var(--cream);text-transform:uppercase;padding:4px 0}
.sub{font-size:29px;line-height:1.44;color:var(--txt)}
.photo{position:absolute;background:#0d0e0d;box-shadow:0 20px 44px rgba(0,0,0,.35);overflow:hidden;isolation:isolate}
.photo .im{position:absolute;inset:0;background:#0d0e0d;overflow:hidden}
.photo .im img{position:absolute;inset:-6px;width:calc(100% + 12px);height:calc(100% + 12px);object-fit:cover;filter:var(--photo-filter);transform-origin:center center;will-change:transform}
.photo .im .cr{position:absolute;right:0;top:0;z-index:2;background:rgba(15,15,15,.78);color:#ddd;font-size:11px;letter-spacing:1.5px;padding:3px 8px}
.ph-empty{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:18px;letter-spacing:2px;color:rgba(255,255,255,.35);text-align:center;padding:20px}
.mini-stat{background:var(--panel);border:1.5px solid var(--edge);border-top:3px solid var(--red-hi);padding:16px 18px}
.mini-stat b{display:block;font-size:32px;color:var(--gold)}
.mini-stat span{display:block;font-size:14px;letter-spacing:1.8px;color:var(--mut);margin-top:6px;text-transform:uppercase}
.u-grid{display:grid;gap:12px 14px;align-content:start}
.u-cell{height:22px;border-radius:11px;border:2px solid var(--edge);background:rgba(128,128,128,.12)}
.u-cell.sq{height:26px;border-radius:3px}
.u-cell.on{background:var(--red-hi);border-color:var(--salmon)}
.strip{position:absolute;height:152px;background:var(--panel2);border:1.5px solid var(--edge);box-shadow:0 16px 36px rgba(0,0,0,.22);display:grid;grid-template-columns:280px 260px 1fr 390px;align-items:center;padding:0 34px;gap:24px}
.strip .m{font-size:19px;font-weight:700;letter-spacing:3.5px;color:var(--gold)}
.strip .big{font-family:var(--font-head);font-size:84px;font-weight:800;color:var(--salmon);line-height:1.16}
.strip .tx{font-size:26px;line-height:1.4;color:var(--txt)}
.strip .nt{font-size:15px;letter-spacing:1.4px;line-height:1.45;color:var(--mut);text-transform:uppercase}
.bar-row{display:flex;flex-direction:column;gap:8px}
.bar-meta{display:flex;justify-content:space-between;align-items:baseline;font-size:26px;font-weight:700}
.bar-track{height:24px;background:rgba(128,128,128,.22);border-radius:3px;overflow:hidden}
.bar-fill{height:100%;border-radius:3px}
.kpi-card{background:var(--panel);border:1.5px solid var(--edge);border-top:5px solid var(--red-hi);padding:32px 30px;display:flex;flex-direction:column;justify-content:center;gap:14px}
.kpi-card.gold{border-top-color:var(--gold)}
.kpi-tag{font-size:16px;letter-spacing:3px;color:var(--mut);text-transform:uppercase}
.kpi-num{font-family:var(--font-head);font-size:82px;font-weight:800;line-height:1.16;color:var(--cream)}
.kpi-desc{font-size:24px;line-height:1.42;color:var(--txt)}
.kraft-inline{background:var(--paper);color:var(--paper-ink);padding:20px 30px;display:flex;align-items:center;gap:24px;box-shadow:0 16px 34px rgba(0,0,0,.26)}
.kraft-inline .k{font-size:18px;font-weight:700;letter-spacing:3.5px;color:var(--red-hi);text-transform:uppercase;white-space:nowrap}
.kraft-inline .t{font-family:var(--font-head);font-weight:800;text-transform:uppercase;line-height:1.26}
.kraft-inline .t-sm{font-size:26px;font-weight:700;line-height:1.4}
.card-inline{background:var(--panel2);border-top:4px solid var(--red-hi);padding:20px 22px}
.card-inline.l{border-top:0;border-left:4px solid var(--red-hi)}
.card-inline b{display:block;font-weight:800;color:var(--cream)}
.card-inline span{display:block;font-size:16px;letter-spacing:1.8px;color:var(--mut);margin-top:6px;text-transform:uppercase;line-height:1.35}
.chain-box{flex:1;background:var(--panel);border:1.5px solid var(--edge);border-top:4px solid var(--red-hi);padding:28px 24px;min-height:360px;display:flex;flex-direction:column;justify-content:center;gap:14px}
.chain-num{font-size:15px;letter-spacing:2.5px;color:var(--gold)}
.chain-title{font-family:var(--font-head);font-size:34px;font-weight:800;color:var(--cream);text-transform:uppercase;line-height:1.26}
.chain-desc{font-size:22px;color:var(--txt);line-height:1.4}
.chain-arrow{flex:0 0 auto;display:flex;align-items:center}
.tl-node{display:flex;flex-direction:column;align-items:flex-start;gap:14px}
.tl-dot{width:28px;height:28px;border-radius:50%;border:4px solid var(--bg);box-shadow:0 0 0 2px var(--rule-line)}
.tl-date{font-size:22px;font-weight:700;letter-spacing:2px}
.tl-card{background:var(--panel);border:1.5px solid var(--edge);padding:20px 22px;width:100%;flex:1}
.tl-card b{display:block;font-size:26px;color:var(--cream);text-transform:uppercase;line-height:1.2}
.tl-card p{margin:10px 0 0;font-size:20px;color:var(--txt);line-height:1.4}
.v-rail{border-left:3px solid var(--edge);padding-left:28px;display:flex;flex-direction:column;gap:24px}
.v-step{position:relative}
.v-dot{position:absolute;left:-37px;top:4px;width:15px;height:15px;border-radius:50%;background:var(--red-hi);border:3px solid var(--bg)}
.brief-item{background:var(--panel);border-left:4px solid var(--gold);padding:16px 20px;display:flex;gap:16px;align-items:flex-start;font-size:22px;line-height:1.38;color:var(--txt)}
.brief-idx{font-size:18px;font-weight:700;color:var(--gold);flex:0 0 auto;margin-top:2px}
.vs-list{margin:24px 0 0;padding-left:24px;font-size:25px;line-height:1.55;color:var(--txt)}
.vs-list li{margin-bottom:12px}
.duel-row{display:grid;grid-template-columns:1fr 160px 1fr;gap:18px;align-items:stretch}
.duel-cell{background:var(--panel);border:1.5px solid var(--edge);padding:20px 26px;font-size:23px;line-height:1.38;color:var(--txt);display:flex;align-items:center}
.duel-cell.left{border-left:4px solid var(--red-hi)}
.duel-cell.right{border-right:4px solid var(--gold);justify-content:flex-end;text-align:right}
.duel-mid{background:var(--panel2);border:1.5px solid var(--edge);display:flex;align-items:center;justify-content:center;font-size:16px;font-weight:700;letter-spacing:2px;color:var(--gold);text-transform:uppercase;text-align:center;padding:8px}
.intel-tbl{width:100%;border-collapse:collapse;font-size:23px;background:var(--panel);border:1.5px solid var(--edge)}
.intel-tbl th{background:var(--panel2);color:var(--gold);text-align:left;padding:18px 24px;font-size:18px;letter-spacing:2.5px;border-bottom:3px solid var(--red-hi);text-transform:uppercase}
.intel-tbl td{padding:20px 24px;border-bottom:1px solid var(--edge);color:var(--txt);line-height:1.35}
.intel-tbl td:first-child{font-weight:700;color:var(--cream)}
.intel-tbl.paper{background:var(--paper);color:var(--paper-ink);border-color:var(--edge)}
.intel-tbl.paper th{background:rgba(0,0,0,.12);color:var(--red-hi)}
.intel-tbl.paper td{color:var(--paper-ink);border-bottom-color:rgba(128,128,128,.3)}
.doc-excerpt{font-size:31px;line-height:1.52;color:var(--paper-ink);font-weight:500}
.doc-excerpt .hl{background:var(--gold);color:#14120e;padding:2px 8px;font-weight:700}
.redact-line{position:relative;font-size:28px;line-height:1.45;color:var(--paper-ink);padding:8px 12px;background:rgba(128,128,128,.12);overflow:hidden}
.redact-bar{position:absolute;inset:0;background:var(--paper-ink)}
.stamp{position:absolute;right:34px;top:28px;border:3px solid var(--red-hi);color:var(--red-hi);padding:6px 16px;font-size:18px;font-weight:700;letter-spacing:3px;transform:rotate(-8deg);opacity:.9}
.spec-row{display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid var(--edge);padding:12px 0;gap:20px}
.spec-row span{font-size:16px;letter-spacing:2px;color:var(--mut);text-transform:uppercase}
.spec-row b{font-size:24px;color:var(--cream);text-align:right}
.count-ring{width:280px;height:280px;border-radius:50%;border:3px solid var(--gold);display:flex;flex-direction:column;align-items:center;justify-content:center;color:var(--gold);background:rgba(0,0,0,.1)}
.count-ring b{font-size:74px;line-height:1}
.count-ring em{font-style:normal;font-size:26px;letter-spacing:2.5px;margin-top:10px;text-transform:uppercase}
.qstrip-inline{background:var(--paper);color:var(--paper-ink);padding:26px 36px;box-shadow:0 20px 42px rgba(0,0,0,.3)}
.qstrip-inline .k{font-size:20px;font-weight:700;letter-spacing:3.5px;color:var(--red-hi)}
.qstrip-inline .t{font-size:26px;font-weight:600;margin-top:8px;line-height:1.35}
"""


def cmd_build(args):
    project_dir = os.path.abspath(args.project_dir)
    sb_path = os.path.abspath(args.storyboard) if args.storyboard else os.path.join(project_dir, "storyboard.json")
    if not os.path.exists(sb_path):
        raise SystemExit(f"Không tìm thấy storyboard: {sb_path}")
    with open(sb_path, "r", encoding="utf-8") as f:
        sb = json.load(f)

    theme = args.theme or sb.get("theme") or "olive-archive"
    chrome = args.chrome or sb.get("chrome") or "classic-bar"
    texture = args.texture or sb.get("texture") or "clean-gradient"
    font_pack = args.font or sb.get("font_pack") or "roboto-mono"
    photo_style = args.photo_style or sb.get("photo_style") or "archival-bw"

    if font_pack not in FONT_PACKS:
        raise SystemExit(f"Font pack '{font_pack}' không tồn tại. Có: {', '.join(FONT_PACKS.keys())}")
    if photo_style not in PHOTO_STYLES:
        raise SystemExit(f"Photo style '{photo_style}' không tồn tại. Có: {', '.join(PHOTO_STYLES.keys())}")

    fp = FONT_PACKS[font_pack]
    ps = PHOTO_STYLES[photo_style]
    theme_css = load_theme_css(theme)
    tex_css = build_texture_css(texture)
    style_vars = (
        f":root{{--font-head:{fp['heading']};--font-body:{fp['body']};"
        f"--h-track:{fp['h_tracking']};--photo-filter:{ps['filter']}}}"
    )

    resolved, total_dur = resolve_timing(project_dir, sb)
    beats = sb.get("beats", [])
    warnings = []
    seen_layouts = []
    prev_geom = None
    beat_htmls = []
    beat_js = []

    for i, b in enumerate(beats):
        lay = b.get("layout", "hook.photo-panel")
        geom = LAYOUTS.get(lay, {}).get("geometry", lay)
        if prev_geom and geom == prev_geom:
            warnings.append(f"[Variety] Beat b{i+1} ({lay}) trùng hình học '{geom}' với beat liền trước b{i}!")
        if lay in seen_layouts:
            warnings.append(f"[Variety] Layout '{lay}' bị lặp lại trong cùng video (b{i+1}).")
        seen_layouts.append(lay)
        prev_geom = geom

        st, dur = resolved[i]
        bh, bj = build_beat_html_and_js(i, b, st, dur, project_dir, warnings, len(beats))
        beat_htmls.append(bh)
        beat_js.append(bj)

    audio_tags = []
    mix_path = os.path.join(project_dir, "assets", "mix.wav")
    if os.path.exists(mix_path):
        audio_tags.append(
            f'  <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total_dur}" data-track-index="9" data-volume="1"></audio>'
        )
    sfx_track = 10
    for i, b in enumerate(beats):
        sfx = b.get("sfx")
        if sfx:
            sfx_file = sfx if sfx.startswith("assets/") else f"assets/{sfx}"
            st, _ = resolved[i]
            sfx_dur = 1.4 if "hit" in sfx_file else (0.25 if "click" in sfx_file else 0.58)
            audio_tags.append(
                f'  <audio id="sfx{i+1}" src="{htmllib.escape(sfx_file)}" data-start="{round(st+0.25,2)}" data-duration="{sfx_dur}" data-track-index="{sfx_track}" data-volume="0.38"></audio>'
            )
            sfx_track += 1

    progress_js = (
        f"tl.to('#fill',{{height:850,duration:{total_dur},ease:'none'}},0);"
        if chrome == "minimal-frame"
        else f"tl.to('#fill',{{width:1740,duration:{total_dur},ease:'none'}},0).to('#knob',{{x:1740,duration:{total_dur},ease:'none'}},0);"
    )

    title = sb.get("title", "Hồ sơ tư liệu")
    header_title = sb.get("header", title)
    chrome_html = build_chrome_html(chrome, header_title, total_dur, len(beats))

    html_doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>{esc(title)}</title>
<script src="assets/gsap.min.js"></script>
<style>
{BASE_CSS}
{theme_css}
{style_vars}
{tex_css}
</style></head><body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total_dur}" data-width="1920" data-height="1080">
  <div id="bg" class="clip" data-start="0" data-duration="{total_dur}" data-track-index="0"><div id="bg-glow"></div><div id="bg-tex"></div></div>
  <div id="frame" class="clip" data-start="0" data-duration="{total_dur}" data-track-index="1"></div>
{chrome_html}
{"".join(beat_htmls)}
{chr(10).join(audio_tags)}
</div>
<script>
const tl = gsap.timeline({{paused: true}});
{progress_js}
tl.to('#bg-glow', {{x: -160, y: -90, duration: {total_dur}, ease: 'none'}}, 0);
tl.from('#chrome', {{opacity: 0, duration: .5}}, 0);
{chr(10).join(beat_js)}
window.__timelines = window.__timelines || {{}};
window.__timelines['root'] = tl;
</script></body></html>
"""

    out_html = os.path.join(project_dir, "index.html")
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html_doc)

    hf_path = os.path.join(project_dir, "hyperframes.json")
    hf = {"width": 1920, "height": 1080, "fps": 30, "duration": total_dur}
    if os.path.exists(hf_path):
        try:
            with open(hf_path, "r", encoding="utf-8") as f:
                hf.update(json.load(f))
            hf["width"] = 1920
            hf["height"] = 1080
            hf["fps"] = 30
            hf["duration"] = total_dur
        except Exception:
            pass
    with open(hf_path, "w", encoding="utf-8") as f:
        json.dump(hf, f, indent=2, ensure_ascii=False)

    print(f"Đã biên dịch: {out_html}")
    print(f"Theme={theme} | Chrome={chrome} | Texture={texture} | Font={font_pack} | Photo={photo_style} | Beats={len(beats)} | Duration={total_dur}s")
    if warnings:
        print("\n=== VARIETY & LOGIC AUDIT WARNINGS ===")
        for w in warnings:
            print("  !", w)
    else:
        print("Variety & Logic Audit: ĐẠT (0 cảnh báo).")


def main():
    p = argparse.ArgumentParser(description="Explained History Dossier v3 Engine")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="Liệt kê 28 layout beat")
    p_list.add_argument("--intent", default="", help="Lọc theo intent")
    p_list.set_defaults(func=cmd_list)

    p_th = sub.add_parser("themes", help="Liệt kê 12 themes, 6 chromes, 5 textures, 4 fonts, 4 photo styles")
    p_th.set_defaults(func=cmd_themes)

    p_pl = sub.add_parser("plan", help="Lập kế hoạch chống lặp cho video mới")
    p_pl.add_argument("--intents", required=True, help="Danh sách intent cách nhau bởi dấu phẩy")
    p_pl.add_argument("--seed", default="", help="Slug dự án làm seed")
    p_pl.add_argument("--kit", default=DEFAULT_KIT, help="Đường dẫn herk-edit-kit")
    p_pl.add_argument("--json", action="store_true", help="In thêm khung JSON")
    p_pl.set_defaults(func=cmd_plan)

    p_rm = sub.add_parser("remix", help="Cùng nội dung storyboard.json → đổi toàn bộ vỏ & layout sang cách thể hiện mới")
    p_rm.add_argument("storyboard", help="File storyboard.json nguồn")
    p_rm.add_argument("--seed", required=True, help="Tên/seed cho biến thể mới")
    p_rm.add_argument("--out", default="", help="File đích (mặc định ghi đè file nguồn)")
    p_rm.add_argument("--kit", default=DEFAULT_KIT, help="Đường dẫn herk-edit-kit")
    p_rm.set_defaults(func=cmd_remix)

    p_bd = sub.add_parser("build", help="Biên dịch storyboard.json ra index.html")
    p_bd.add_argument("project_dir", help="Thư mục dự án")
    p_bd.add_argument("storyboard", nargs="?", default="", help="File storyboard.json (mặc định trong project_dir)")
    p_bd.add_argument("--theme", default="", help="Ghi đè theme")
    p_bd.add_argument("--chrome", default="", help="Ghi đè chrome")
    p_bd.add_argument("--texture", default="", help="Ghi đè texture")
    p_bd.add_argument("--font", default="", help="Ghi đè font_pack")
    p_bd.add_argument("--photo-style", default="", help="Ghi đè photo_style")
    p_bd.set_defaults(func=cmd_build)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
