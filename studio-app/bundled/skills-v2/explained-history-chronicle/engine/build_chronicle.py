#!/usr/bin/env python3
"""CHRONICLE v2 ENGINE — Biên niên sử trên giấy (22 layout đa dạng · 7 bảng màu · Chống lặp 100%).

Hỗ trợ cả ẢNH ĐƠN, ĐA ẢNH (2–4 ảnh/trang theo nhịp câu), VIDEO B-ROLL (.mp4), BẢN ĐỒ THẬT
(Natural Earth qua fetch_assets.py), BIỂU ĐỒ ĐƯỜNG/CỘT, BẢNG NỐI DÂY, CẮT BÁO DẠ QUANG,
ĐỐI ĐẦU CHÉO, THANH GIẰNG CO, LƯỚI BENTO, TRỤC THỜI GIAN.

Lệnh:
  python build_chronicle.py list [--intent compare]
      Liệt kê 22 layout kèm hình học (geometry) và nhóm nội dung (intent).
  python build_chronicle.py themes
      Liệt kê 7 bảng màu Chronicle v2.
  python build_chronicle.py plan --intents hook,question,character,map,document,compare,chart,list,outro [--seed slug]
      Lập kế hoạch CHỐNG LẶP: quét các dự án *-chronicle trước đó, đổi theme, đổi layout
      dù cùng thể loại nội dung, cấm 2 trang liền kề trùng hình học, xen kẽ sáng/tối.
  python build_chronicle.py build <thư-mục-dự-án> storyboard.json [--theme paper]
      Biên dịch storyboard.json -> index.html (0 lỗi lint, có marker <!--asset:ID--> tương thích
      fetch_assets.py, tự động Ken Burns / countUp / gõ chữ để 0 đoạn đứng yên > 3,5 s).
"""
import argparse
import glob
import hashlib
import html as htmllib
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PRESET_DIR = os.path.abspath(os.path.join(HERE, ".."))
THEMES_DIR = os.path.join(PRESET_DIR, "themes")

THEME_DESCS = {
    "paper": "Giấy xám biên niên sử + vàng nhấn #F3C31B (mặc định)",
    "sepia-archive": "Phóng sự tư liệu ố vàng hoài cổ + hổ phách",
    "ocean-chart": "Hải đồ xanh lạnh + lam nhạt (địa chính trị/kinh tế)",
    "slate-grid": "Nền tối lưới kỹ thuật + cam tín hiệu (công nghệ/tài chính)",
    "sage-graph": "Hồ sơ xanh rêu kẻ ô ly + đỏ đất nung",
    "crimson-press": "Báo chí điều tra — giấy kraft + đỏ báo chí #D93829",
    "midnight-atlas": "Bản đồ đêm — nền xanh than + vàng điện #F5C518",
}

LAYOUTS = {
    "hook-polaroid-stat": {"geo": "split-lr", "tone": "light", "intents": ["hook", "stat", "story"], "desc": "Polaroid trái dán băng keo + nhãn ngày gõ máy chữ + số lớn đếm lên"},
    "hook-fullbleed-cut": {"geo": "fullbleed", "tone": "dark", "intents": ["hook", "climax", "story"], "desc": "Ảnh tràn khung tối Ken Burns + dải tiêu đề đại tự cắt ngang"},
    "hook-filmstrip": {"geo": "filmstrip", "tone": "light", "intents": ["hook", "multi-photo", "timeline"], "desc": "Dải phim 35mm ngang 3 ảnh chạy nối tiếp + mốc ngày & tiêu đề"},
    "multi-polaroid": {"geo": "photo-multi", "tone": "light", "intents": ["character", "multi-photo", "story"], "desc": "2–4 Polaroid dán băng keo rơi lần lượt khớp nhịp từng câu nói"},
    "evidence-board": {"geo": "board-network", "tone": "light", "intents": ["character", "investigation", "story"], "desc": "Bảng hồ sơ nối dây đỏ 2–3 nhân vật/tổ chức + nhãn quan hệ + mộc"},
    "video-editorial": {"geo": "video-full", "tone": "dark", "intents": ["video-broll", "hook", "story", "climax"], "desc": "Clip video B-roll tràn khung + nhãn gõ máy chữ & tiêu đề nhấn"},
    "video-split-brief": {"geo": "split-video", "tone": "light", "intents": ["video-broll", "story", "character"], "desc": "Nửa khung chạy clip video (hoặc ảnh) + nửa khung thẻ ghi chú kem & tiêu đề"},
    "portrait-quote": {"geo": "split-rl", "tone": "light", "intents": ["character", "document", "story"], "desc": "Chân dung Polaroid dọc bên phải + thẻ kem trích phát biểu bên trái"},
    "map-full": {"geo": "map-geo", "tone": "dark", "intents": ["map"], "desc": "Bản đồ thật Natural Earth tràn khung tối + vùng đỏ + ghim + đường chấm"},
    "map-split-log": {"geo": "map-split", "tone": "dark", "intents": ["map", "timeline"], "desc": "Trái nhật ký 3 mốc diễn biến · Phải bản đồ thật zoom vùng sự kiện"},
    "line-chart": {"geo": "chart-line", "tone": "dark", "intents": ["chart", "stat", "climax"], "desc": "Biểu đồ đường SVG vẽ nét thật + mốc sự kiện + giá đầu→cuối & %"},
    "bar-chart": {"geo": "chart-bar", "tone": "light", "intents": ["chart", "stat", "compare"], "desc": "Biểu đồ cột ngang so sánh 3–5 hạng mục kèm số đếm lên"},
    "dual-stat": {"geo": "stat-center", "tone": "light", "intents": ["stat"], "desc": "2 con số đại tự 160px đếm lên so le + nhãn màu"},
    "ledger-table": {"geo": "ledger", "tone": "light", "intents": ["stat", "document", "list"], "desc": "Bảng sổ cái 3–4 dòng số liệu + dòng tổng kết bôi vàng & dấu mộc"},
    "clash-factions": {"geo": "diagonal-clash", "tone": "light", "intents": ["compare", "climax"], "desc": "Đối đầu 2 phe cắt chéo (Thẻ sáng vs Thẻ tối + dấu VS, không chia 2 cột)"},
    "tug-bar": {"geo": "bar-duel", "tone": "light", "intents": ["compare", "stat"], "desc": "Thanh giằng co tương quan lực lượng đối đầu ngang + 2 thẻ luận điểm"},
    "correction-paper": {"geo": "correction", "tone": "light", "intents": ["compare", "question"], "desc": "Nhận định cũ bị gạch đỏ chéo + từ khóa mới bôi vàng thay thế"},
    "checklist-note": {"geo": "checklist", "tone": "light", "intents": ["list", "investigation"], "desc": "Danh sách ☒ viền đỏ bật từng ô + thẻ ghi chú kem + dấu mộc đỏ"},
    "bento-grid": {"geo": "bento-tiles", "tone": "light", "intents": ["list", "outro"], "desc": "Lưới Bento báo chí bất đối xứng 3–4 ô (1 ô lớn tối + 2–3 ô sáng/vàng)"},
    "timeline-strip": {"geo": "timeline", "tone": "light", "intents": ["timeline", "list"], "desc": "Trục thời gian ngang 3–4 mốc năm vẽ nối dây lần lượt (kèm ảnh nhỏ)"},
    "doc-highlight": {"geo": "doc-clip", "tone": "light", "intents": ["document", "investigation", "story"], "desc": "Cắt báo/hồ sơ quẹt bút dạ quang chạy sáng từng cụm <mark> + ảnh tư liệu"},
    "question-center": {"geo": "centered-typo", "tone": "light", "intents": ["question", "outro"], "desc": "Câu hỏi đại tự căn giữa + cụm nhấn vàng + nhãn phụ gõ máy chữ"},
}


def find_kit(arg=None):
    for k in [arg, os.path.join(HERE, "..", "..", "..", "..", "herk-edit-kit"), os.path.join(os.getcwd(), "..", "herk-edit-kit")]:
        if k and os.path.isdir(os.path.join(k, "video-projects")):
            return os.path.abspath(k)
    return None


def scan_history(kit, exclude_proj=None):
    layout_counts, theme_counts = {}, {}
    if not kit:
        return layout_counts, theme_counts
    vp = os.path.join(kit, "video-projects")
    ex = os.path.abspath(exclude_proj) if exclude_proj else None
    for sb_path in glob.glob(os.path.join(vp, "*chronicle*", "storyboard.json")):
        if ex and os.path.abspath(os.path.dirname(sb_path)) == ex:
            continue
        try:
            sb = json.load(open(sb_path, encoding="utf-8"))
        except Exception:
            continue
        th = sb.get("theme", "paper")
        theme_counts[th] = theme_counts.get(th, 0) + 1
        for p in sb.get("pages", []):
            ly = p.get("layout")
            if ly:
                layout_counts[ly] = layout_counts.get(ly, 0) + 1
    return layout_counts, theme_counts


def cmd_themes(_a):
    for k, v in THEME_DESCS.items():
        print(f"{k:16s} {v}")


def cmd_list(a):
    for lid, m in LAYOUTS.items():
        if a.intent and a.intent not in m["intents"]:
            continue
        print(f"{lid:22s} [{m['tone']:5s}] {m['geo']:15s} intents={','.join(m['intents']):28s} {m['desc']}")


def cmd_plan(a):
    kit = find_kit(a.kit)
    l_counts, t_counts = scan_history(kit)
    seed_val = int(hashlib.md5((a.seed or str(random.random())).encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed_val)

    themes = sorted(THEME_DESCS.keys(), key=lambda t: (t_counts.get(t, 0), rng.random()))
    chosen_theme = a.theme if a.theme in THEME_DESCS else themes[0]
    intents = [x.strip() for x in a.intents.split(",") if x.strip()]

    used_here = set()
    prev_geo = None
    light_streak = 0
    rows = []

    for idx, intent in enumerate(intents, 1):
        pool = [lid for lid, m in LAYOUTS.items() if intent in m["intents"]] or list(LAYOUTS.keys())
        scored = []
        for lid in pool:
            m = LAYOUTS[lid]
            in_vid = 1 if lid in used_here else 0
            same_geo = 1 if (prev_geo and m["geo"] == prev_geo) else 0
            # Nếu đã 3 trang sáng liên tiếp, ưu tiên trang tối (bản đồ/video/chart/fullbleed) cho mắt nghỉ
            tone_pen = 1 if (light_streak >= 3 and m["tone"] == "light") else 0
            hist = l_counts.get(lid, 0)
            scored.append(((in_vid, same_geo, tone_pen, hist, rng.random()), lid, m))
        scored.sort(key=lambda x: x[0])
        _, chosen, m = scored[0]
        used_here.add(chosen)
        prev_geo = m["geo"]
        light_streak = (light_streak + 1) if m["tone"] == "light" else 0
        rows.append((idx, intent, chosen, m["geo"], m["tone"], l_counts.get(chosen, 0)))

    print(f"=== CHRONICLE v2 ANTI-REPETITION PLAN (seed={a.seed or 'random'}) ===")
    print(f"Theme đề xuất : {chosen_theme}  ({THEME_DESCS[chosen_theme]})")
    print(f"Lịch sử theme : {t_counts or '(chưa có)'}\n")
    for idx, intent, lid, geo, tone, hist in rows:
        print(f"  p{idx:02d} [{intent:12s}] -> {lid:20s} ({geo:14s}, {tone:5s}, lịch sử={hist})")


def esc(s):
    return htmllib.escape(str(s or ""))


def rich(s):
    """Cho phép <span class='hl'>, <em>, <mark>, <br> trong tiêu đề/trích dẫn."""
    return str(s or "")


def asset_slot(item, default_cap=""):
    """Sinh HTML cho ô ảnh/video/bản đồ: nhận path ảnh trực tiếp, path video .mp4, hoặc marker <!--asset:ID-->."""
    if isinstance(item, dict):
        if item.get("video"):
            vsrc = esc(item["video"])
            flt = "grayscale(1) contrast(1.1)" if item.get("grayscale", False) else "contrast(1.06)"
            return f'<video src="{vsrc}" muted playsinline style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:{flt}"></video>'
        if item.get("image"):
            im = esc(item["image"])
            flt = "grayscale(1) contrast(1.12)" if item.get("grayscale", True) else "contrast(1.06)"
            return f'<img src="{im}" style="filter:{flt}">'
        if item.get("asset"):
            aid = esc(item["asset"])
            return f"<!--asset:{aid}--><!--/asset:{aid}-->"
    elif isinstance(item, str) and item:
        if item.lower().endswith((".mp4", ".webm", ".mov")):
            return f'<video src="{esc(item)}" muted playsinline style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video>'
        if "/" in item or "." in item:
            return f'<img src="{esc(item)}">'
        return f"<!--asset:{esc(item)}--><!--/asset:{esc(item)}-->"
    return ""


def render_page(idx, p, start, dur, total_pages):
    pid = f"p{idx}"
    ly = p.get("layout", "question-center")
    t0 = start
    html_parts = []
    js_parts = []
    video_tracks = []  # Nếu trang có <video>, HyperFrames cần data-start/data-duration/data-track-index

    def add_video_el(vsrc, cls_or_style, grayscale=False, vol=0):
        nonlocal video_tracks
        vid_id = f"{pid}v{len(video_tracks)+1}"
        flt = "grayscale(1) contrast(1.12)" if grayscale else "contrast(1.06)"
        video_tracks.append(vid_id)
        return (f'<video id="{vid_id}" class="clip" src="{esc(vsrc)}" data-start="{t0}" data-duration="{dur}" '
                f'data-track-index="{2 + (idx % 3)}" data-volume="{vol}" muted playsinline '
                f'style="{cls_or_style};object-fit:cover;filter:{flt}"></video>')

    # 1. HOOK POLAROID + STAT
    if ly == "hook-polaroid-stat":
        cap = esc(p.get("caption", ""))
        media = asset_slot(p.get("media") or p.get("image") or p.get("asset", pid))
        tag = esc(p.get("tag", ""))
        num = rich(p.get("stat", ""))
        sub = esc(p.get("sub", ""))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="pol" id="{pid}p" style="left:110px;top:210px;width:850px;height:680px;transform:rotate(-1.2deg)"><div class="im">{media}{f'<div class="cp mono">{cap}</div>' if cap else ''}</div></div>
    <div class="tp" style="left:35px;top:195px;transform:rotate(-38deg)"></div>
    <div class="tp" style="left:870px;top:805px;width:170px;transform:rotate(-40deg)"></div>
    <div style="position:absolute;left:1040px;right:70px;top:190px;bottom:140px;display:flex;flex-direction:column;justify-content:center;align-items:flex-start;gap:28px">
      <div class="tag y mono" id="{pid}t">{tag}</div>
      <div class="bignum" id="{pid}n" style="font-size:132px;line-height:1.06">{num}</div>
      {f'<div id="{pid}s" class="mono" style="font-size:26px;line-height:1.4;letter-spacing:3px;color:var(--ink);opacity:.82">{sub}</div>' if sub else ''}
    </div>
  </div>""")
        js_parts.append(f"""
  tl.from("#{pid}p",{{x:-150,rotation:-5,opacity:0,duration:.65,ease:"power3.out"}},{t0+0.12:.2f})
    .from("#{pid} .tp",{{scale:0,opacity:0,duration:.28,stagger:.12}},{t0+0.62:.2f})
    .from("#{pid}t",{{x:40,opacity:0,duration:.35,ease:"power2.out"}},{t0+0.78:.2f})
    .from("#{pid}n",{{y:42,opacity:0,duration:.5,ease:"power3.out"}},{t0+1.15:.2f});
  kb("#{pid}p .im img",{t0},{dur},1,1.09);""")
        if p.get("countTo") is not None:
            js_parts.append(f'  countUp("#{pid}n .hl",{t0+1.15:.2f},{float(p["countTo"])},1.4);')

    # 2. HOOK FULLBLEED CUT
    elif ly == "hook-fullbleed-cut":
        media = asset_slot(p.get("media") or p.get("image") or p.get("asset", pid))
        tag = esc(p.get("tag", ""))
        hl = rich(p.get("headline", ""))
        sub = esc(p.get("sub", ""))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="fullmedia">{media}<div class="scrim"></div></div>
    <div class="tag y mono" id="{pid}t" style="position:absolute;left:110px;top:120px;z-index:4">{tag}</div>
    <div style="position:absolute;left:110px;right:110px;bottom:96px;z-index:4;display:flex;flex-direction:column;align-items:flex-start;gap:24px">
      <div class="h white" id="{pid}h" style="font-size:118px">{hl}</div>
      {f'<div class="tag k mono s" id="{pid}s">{sub}</div>' if sub else ''}
    </div>
  </div>""")
        js_parts.append(f"""
  kb("#{pid} .fullmedia img",{t0},{dur},1.02,1.11);
  tl.from("#{pid}t",{{x:-40,opacity:0,duration:.35}},{t0+0.18:.2f})
    .from("#{pid}h",{{y:50,opacity:0,duration:.55,ease:"power3.out"}},{t0+0.42:.2f})
    .from("#{pid}s",{{opacity:0,y:20,duration:.35}},{t0+0.95:.2f});""")

    # 3. HOOK FILMSTRIP (3 PHOTOS)
    elif ly == "hook-filmstrip":
        imgs = p.get("images", [])[:3]
        caps = p.get("captions", [])
        tag = esc(p.get("tag", ""))
        hl = rich(p.get("headline", ""))
        frames = []
        for i in range(3):
            im = asset_slot(imgs[i] if i < len(imgs) else "")
            cp = esc(caps[i]) if i < len(caps) else f"0{i+1}"
            frames.append(f'<div class="fslot fs{i+1}"><div class="fim">{im}</div><div class="fcp mono">{cp}</div></div>')
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="tag y mono" id="{pid}t" style="position:absolute;left:96px;top:64px">{tag}</div>
    <div class="h" id="{pid}h" style="position:absolute;left:96px;right:96px;top:148px;font-size:94px">{hl}</div>
    <div class="filmband"><div class="sprock top"></div><div class="fslots">{''.join(frames)}</div><div class="sprock bot"></div></div>
  </div>""")
        step = max(0.7, (dur - 1.5) / 3)
        js_parts.append(f"""
  tl.from("#{pid}t",{{x:-30,opacity:0,duration:.3}},{t0+0.1:.2f})
    .from("#{pid}h",{{y:34,opacity:0,duration:.45,ease:"power3.out"}},{t0+0.25:.2f})
    .from("#{pid} .filmband",{{x:120,opacity:0,duration:.45,ease:"power3.out"}},{t0+0.4:.2f});
  tl.from("#{pid} .fs1",{{y:30,opacity:0,duration:.4,ease:"back.out(1.6)"}},{t0+0.55:.2f})
    .from("#{pid} .fs2",{{y:30,opacity:0,duration:.4,ease:"back.out(1.6)"}},{t0+0.55+step*0.7:.2f})
    .from("#{pid} .fs3",{{y:30,opacity:0,duration:.4,ease:"back.out(1.6)"}},{t0+0.55+step*1.4:.2f});
  kb("#{pid} .fim img",{t0},{dur},1,1.08);""")

    # 4. MULTI-POLAROID (2–4 PHOTOS SYNCED TO SPEECH!)
    elif ly == "multi-polaroid":
        imgs = p.get("images", [])[:4]
        caps = p.get("captions", [])
        n = max(2, min(4, len(imgs) or 3))
        tag = esc(p.get("tag", ""))
        hl = rich(p.get("headline", ""))
        coords = {
            2: [(120, 290, 780, 650, -2.0), (1000, 310, 780, 650, 1.8)],
            3: [(80, 300, 570, 620, -2.2), (675, 275, 570, 620, 1.3), (1270, 315, 570, 620, -1.6)],
            4: [(70, 310, 430, 580, -2.4), (520, 280, 430, 580, 1.6), (970, 320, 430, 580, -1.5), (1420, 290, 430, 580, 2.0)],
        }[n]
        cards_html = []
        for i in range(n):
            x, y, w, h, rot = coords[i]
            im = asset_slot(imgs[i] if i < len(imgs) else "")
            cp = esc(caps[i]) if i < len(caps) else f"0{i+1}"
            cards_html.append(
                f'<div class="pol mp{i+1}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({rot}deg);z-index:{2+i}">'
                f'<div class="tp" style="left:50%;top:-26px;transform:translateX(-50%) rotate(-3deg);width:120px;height:40px"></div>'
                f'<div class="im">{im}<div class="cp mono">{cp}</div></div></div>'
            )
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="tag y mono" id="{pid}t" style="position:absolute;left:84px;top:56px">{tag}</div>
    <div class="h" id="{pid}h" style="position:absolute;left:84px;right:84px;top:138px;font-size:88px">{hl}</div>
    {''.join(cards_html)}
  </div>""")
        times = p.get("times") or [0.35 + i * ((dur - 1.4) / n) for i in range(n)]
        js_parts.append(f'  tl.from("#{pid}t",{{x:-30,opacity:0,duration:.3}},{t0+0.08:.2f}).from("#{pid}h",{{y:32,opacity:0,duration:.42,ease:"power3.out"}},{t0+0.2:.2f});')
        for i in range(n):
            ti = t0 + min(dur - 0.8, max(0.25, times[i]))
            js_parts.append(f'  tl.from("#{pid} .mp{i+1}",{{y:80,scale:.9,opacity:0,duration:.48,ease:"back.out(1.6)"}},{ti:.2f});')
        js_parts.append(f'  kb("#{pid} .pol .im img",{t0},{dur},1,1.08);')

    # 5. EVIDENCE BOARD (2–3 NODES + RED STRINGS)
    elif ly == "evidence-board":
        nodes = p.get("nodes", [])[:3]
        links = p.get("links", ["LIÊN HỆ", "GIAO DỊCH"])
        n = max(2, min(3, len(nodes) or 3))
        tag = esc(p.get("tag", "HỒ SƠ LIÊN HỆ"))
        hl = rich(p.get("headline", ""))
        stamp = esc(p.get("stamp", ""))
        pos = [(105, 275, -2.0), (755, 330, 1.4), (1405, 265, -1.8)] if n == 3 else [(230, 285, -2.0), (1260, 285, 1.8)]
        nodes_html = []
        for i in range(n):
            nd = nodes[i] if i < len(nodes) else {}
            x, y, rot = pos[i]
            im = asset_slot(nd.get("image") or nd.get("asset") or "")
            nodes_html.append(
                f'<div class="enode en{i+1}" style="left:{x}px;top:{y}px;transform:rotate({rot}deg)">'
                f'<div class="epin"></div><div class="eim">{im}</div>'
                f'<div class="ename">{esc(nd.get("name",""))}</div><div class="erole mono">{esc(nd.get("role",""))}</div></div>'
            )
        w12 = "M 515 480 Q 650 370 755 500" if n == 3 else "M 640 480 Q 950 350 1260 480"
        w23 = "M 1165 500 Q 1300 610 1405 475"
        lt1 = (545, 365) if n == 3 else (840, 365)
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="h" id="{pid}h" style="position:absolute;left:88px;top:52px;font-size:82px">{hl}</div>
    <div class="tag k mono s" id="{pid}t" style="position:absolute;right:88px;top:68px">{tag}</div>
    <svg class="ewires" viewBox="0 0 1920 1080">
      <path id="{pid}w1" class="ewire" d="{w12}" stroke-dasharray="1000" stroke-dashoffset="1000"/>
      {f'<path id="{pid}w2" class="ewire" d="{w23}" stroke-dasharray="1000" stroke-dashoffset="1000"/>' if n == 3 else ''}
    </svg>
    {''.join(nodes_html)}
    <div class="tag r mono s" id="{pid}l1" style="position:absolute;left:{lt1[0]}px;top:{lt1[1]}px;z-index:11;transform:rotate(-3deg)">{esc(links[0])}</div>
    {f'<div class="tag r mono s" id="{pid}l2" style="position:absolute;left:1205px;top:575px;z-index:11;transform:rotate(2deg)">{esc(links[1] if len(links)>1 else "")}</div>' if n == 3 else ''}
    {f'<div class="stamp mono" id="{pid}st" style="right:110px;bottom:76px;font-size:40px;z-index:12">{stamp}</div>' if stamp else ''}
  </div>""")
        step = (dur - 1.5) / n
        js_parts.append(f"""
  tl.from("#{pid}h,#{pid}t",{{y:-24,opacity:0,duration:.35}},{t0+0.1:.2f})
    .from("#{pid} .en1",{{y:50,opacity:0,duration:.45,ease:"back.out(1.6)"}},{t0+0.3:.2f})
    .to("#{pid}w1",{{strokeDashoffset:0,duration:.6,ease:"power2.inOut"}},{t0+0.3+step*0.65:.2f})
    .from("#{pid} .en2",{{y:50,opacity:0,duration:.45,ease:"back.out(1.6)"}},{t0+0.3+step*0.85:.2f})
    .from("#{pid}l1",{{scale:.7,opacity:0,duration:.3,ease:"back.out(2)"}},{t0+0.3+step*1.1:.2f});""")
        if n == 3:
            js_parts.append(f"""
  tl.to("#{pid}w2",{{strokeDashoffset:0,duration:.6,ease:"power2.inOut"}},{t0+0.3+step*1.65:.2f})
    .from("#{pid} .en3",{{y:50,opacity:0,duration:.45,ease:"back.out(1.6)"}},{t0+0.3+step*1.85:.2f})
    .from("#{pid}l2",{{scale:.7,opacity:0,duration:.3,ease:"back.out(2)"}},{t0+0.3+step*2.1:.2f});""")
        if stamp:
            js_parts.append(f'  tl.from("#{pid}st",{{scale:2,opacity:0,duration:.25,ease:"power4.in"}},{t0+dur-1.5:.2f});')
        js_parts.append(f'  kb("#{pid} .eim img",{t0},{dur},1,1.07);')

    # 6. VIDEO EDITORIAL (FULLSCREEN VIDEO B-ROLL + CHRONICLE OVERLAY)
    elif ly == "video-editorial":
        vsrc = p.get("video", "")
        media_html = add_video_el(vsrc, "position:absolute;inset:0;width:1920px;height:1080px", grayscale=p.get("grayscale", False)) if vsrc else f'<div class="fullmedia">{asset_slot(p.get("image") or p.get("asset", pid))}</div>'
        tag = esc(p.get("tag", ""))
        hl = rich(p.get("headline", ""))
        sub = esc(p.get("sub", ""))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    {media_html}
    <div class="scrim"></div>
    <div class="tag y mono" id="{pid}t" style="position:absolute;left:96px;top:80px;z-index:4">{tag}</div>
    <div style="position:absolute;left:96px;right:120px;bottom:84px;z-index:4;display:flex;flex-direction:column;align-items:flex-start;gap:22px">
      <div class="h white" id="{pid}h" style="font-size:104px">{hl}</div>
      {f'<div class="tag k mono s" id="{pid}s">{sub}</div>' if sub else ''}
    </div>
  </div>""")
        js_parts.append(f"""
  tl.from("#{pid}t",{{x:-36,opacity:0,duration:.35}},{t0+0.15:.2f})
    .from("#{pid}h",{{y:44,opacity:0,duration:.5,ease:"power3.out"}},{t0+0.4:.2f})
    .from("#{pid}s",{{opacity:0,y:16,duration:.3}},{t0+0.9:.2f});""")
        if not vsrc:
            js_parts.append(f'  kb("#{pid} .fullmedia img",{t0},{dur},1.02,1.10);')

    # 7. VIDEO SPLIT BRIEF (LEFT/RIGHT VIDEO OR PHOTO + CREAM NOTE)
    elif ly == "video-split-brief":
        vsrc = p.get("video", "")
        media_html = add_video_el(vsrc, "position:absolute;inset:0;width:100%;height:100%", grayscale=p.get("grayscale", False)) if vsrc else asset_slot(p.get("image") or p.get("asset", pid))
        tag = esc(p.get("tag", ""))
        hl = rich(p.get("headline", ""))
        ntitle = esc(p.get("noteTitle", "GHI CHÚ HỒ SƠ"))
        nbody = rich(p.get("noteBody", ""))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="pol" id="{pid}p" style="left:80px;top:150px;width:980px;height:780px;padding:18px"><div class="im">{media_html}</div></div>
    <div style="position:absolute;left:1120px;right:70px;top:140px;bottom:110px;display:flex;flex-direction:column;justify-content:center;align-items:flex-start;gap:26px">
      <div class="tag k mono s" id="{pid}t">{tag}</div>
      <div class="h" id="{pid}h" style="font-size:80px">{hl}</div>
      <div class="note" id="{pid}n" style="position:relative;width:100%;transform:rotate(1deg)"><div class="t mono">{ntitle}</div><div class="b">{nbody}</div></div>
    </div>
  </div>""")
        js_parts.append(f"""
  tl.from("#{pid}p",{{x:-90,opacity:0,duration:.55,ease:"power3.out"}},{t0+0.12:.2f})
    .from("#{pid}t",{{x:30,opacity:0,duration:.3}},{t0+0.35:.2f})
    .from("#{pid}h",{{y:36,opacity:0,duration:.48,ease:"power3.out"}},{t0+0.55:.2f})
    .from("#{pid}n",{{y:30,opacity:0,duration:.45,ease:"back.out(1.4)"}},{t0+1.15:.2f})
    .to("#{pid}n",{{y:-10,duration:{max(1.5,dur-2):.2f},ease:"none"}},{t0+1.65:.2f});""")
        if not vsrc:
            js_parts.append(f'  kb("#{pid}p .im img",{t0},{dur},1,1.09);')

    # 8. PORTRAIT QUOTE (REAL PORTRAIT RIGHT + CREAM QUOTE LEFT)
    elif ly == "portrait-quote":
        media = asset_slot(p.get("image") or p.get("asset", pid))
        name = esc(p.get("name", ""))
        role = esc(p.get("role", ""))
        quote = rich(p.get("quote", ""))
        tag = esc(p.get("tag", "NHÂN VẬT"))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="tag r mono" id="{pid}t" style="position:absolute;left:110px;top:160px">{tag}</div>
    <div class="note" id="{pid}q" style="left:110px;top:270px;width:960px;padding:38px 46px;transform:rotate(-0.8deg)">
      <div class="t mono" style="text-align:left">{name} · {role}</div>
      <div class="b" style="font-size:38px;line-height:1.42;margin-top:22px">“{quote}”</div>
    </div>
    <div class="pol" id="{pid}p" style="right:100px;top:145px;width:640px;height:790px;transform:rotate(1.6deg)"><div class="im">{media}<div class="cp mono">{name}</div></div></div>
    <div class="tp" style="right:340px;top:120px;transform:rotate(-4deg)"></div>
  </div>""")
        js_parts.append(f"""
  tl.from("#{pid}t",{{x:-35,opacity:0,duration:.32}},{t0+0.12:.2f})
    .from("#{pid}p",{{x:120,rotation:5,opacity:0,duration:.6,ease:"power3.out"}},{t0+0.22:.2f})
    .from("#{pid} .tp",{{scale:0,opacity:0,duration:.25}},{t0+0.72:.2f})
    .from("#{pid}q",{{y:42,opacity:0,duration:.5,ease:"power3.out"}},{t0+0.55:.2f})
    .to("#{pid}q",{{y:-12,duration:{max(1.5,dur-1.6):.2f},ease:"none"}},{t0+1.1:.2f});
  kb("#{pid}p .im img",{t0},{dur},1,1.08);""")

    # 9. MAP FULL (NATURAL EARTH MAP VIA fetch_assets.py)
    elif ly == "map-full":
        m_asset = asset_slot(p.get("asset", pid))
        date_s = esc(p.get("date", ""))
        tag = esc(p.get("tag", ""))
        hl = rich(p.get("headline", ""))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="mapbg">{m_asset}</div>
    {f'<div class="tag y mono s" style="position:absolute;left:36px;top:36px;z-index:4">{date_s}</div>' if date_s else ''}
    {f'<div class="tag y mono" id="{pid}t" style="position:absolute;left:50%;transform:translateX(-50%);top:48px;font-size:26px;letter-spacing:5px;z-index:4">{tag}</div>' if tag else ''}
    <div class="h white" id="{pid}h" style="position:absolute;left:60px;right:60px;text-align:center;bottom:90px;font-size:108px;z-index:4">{hl}</div>
  </div>""")
        js_parts.append(f"""
  fadeIn("#{pid} .mapbg",{t0},.3);
  kb("#{pid} .mapbg",{t0},{dur},1,1.07);
  tl.from("#{pid} .mapbg .hl",{{opacity:0,duration:.5}},{t0+0.5:.2f}).to("#{pid} .mapbg .hl",{{opacity:.55,duration:1.1}},{t0+1.2:.2f})
    .from("#{pid} .mapbg .pin",{{y:-28,opacity:0,duration:.4,ease:"back.out(2)",stagger:.45}},{t0+0.9:.2f})
    .from("#{pid} .mapbg .lbl",{{opacity:0,duration:.3,stagger:.45}},{t0+1.2:.2f})
    .from("#{pid}h",{{y:40,opacity:0,duration:.5,ease:"power3.out"}},{t0+1.6:.2f});
  if(document.querySelector("#{pid}-route-mask"))tl.to("#{pid}-route-mask",{{strokeDashoffset:0,duration:1.8,ease:"power1.inOut"}},{t0+1.2:.2f});""")

    # 10. MAP SPLIT LOG (LEFT TIMELINE LOG + RIGHT MAP)
    elif ly == "map-split-log":
        m_asset = asset_slot(p.get("asset", pid))
        tag = esc(p.get("tag", "DIỄN BIẾN ĐỊA LÝ"))
        hl = rich(p.get("headline", ""))
        events = p.get("events", [])[:3]
        ev_html = "".join(f'<div class="mev mev{i+1}"><div class="myr mono">{esc(e.get("date",""))}</div><div class="mtx">{esc(e.get("text",""))}</div></div>' for i, e in enumerate(events))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1" style="background:var(--mapbg)">
    <div style="position:absolute;left:0;top:0;bottom:0;width:680px;padding:70px 54px;z-index:5;background:rgba(15,15,15,.92);border-right:4px solid var(--yel)">
      <div class="tag y mono s" id="{pid}t">{tag}</div>
      <div class="h white" id="{pid}h" style="margin-top:24px;font-size:74px">{hl}</div>
      <div class="mevs">{ev_html}</div>
    </div>
    <div class="mapbg" style="left:680px;width:1240px">{m_asset}</div>
  </div>""")
        step = (dur - 1.5) / max(1, len(events))
        js_parts.append(f'  kb("#{pid} .mapbg",{t0},{dur},1,1.07); tl.from("#{pid}t,#{pid}h",{{y:28,opacity:0,duration:.4}},{t0+0.15:.2f});')
        for i in range(len(events)):
            js_parts.append(f'  tl.from("#{pid} .mev{i+1}",{{x:-40,opacity:0,duration:.42,ease:"power3.out"}},{t0+0.6+i*step*0.8:.2f});')

    # 11. LINE CHART (REAL SVG DATA CHART!)
    elif ly == "line-chart":
        pts = p.get("points", [{"x": "T1", "y": 100}, {"x": "T2", "y": 140}])
        unit = p.get("unit", "$")
        unit_after = bool(p.get("unitAfter", False))
        fmt = lambda v: f"{v}{unit}" if unit_after else f"{unit}{v}"
        ys = [pt["y"] for pt in pts]
        min_y = int(min(ys) * 0.92)
        max_y = int(max(ys) * 1.08) or 10
        span_y = max(1, max_y - min_y)
        padL, padR, padT, padB = 110, 90, 90, 70
        W, H = 1720 - padL - padR, 680 - padT - padB
        toX = lambda i: padL + (W / 2 if len(pts) == 1 else (i / (len(pts) - 1)) * W)
        toY = lambda v: padT + H - ((v - min_y) / span_y) * H
        grid_svg = []
        for g in range(5):
            val = round(min_y + span_y * g / 4)
            yy = toY(val)
            grid_svg.append(f'<line x1="{padL}" y1="{yy:.1f}" x2="{padL+W}" y2="{yy:.1f}" stroke="rgba(255,255,255,{0.6 if g==0 else 0.16})" stroke-width="{3 if g==0 else 1.5}" {"stroke-dasharray=\"6 6\"" if g>0 else ""}/>')
            grid_svg.append(f'<text x="{padL-16}" y="{yy+7:.1f}" text-anchor="end" class="cax">{esc(fmt(val))}</text>')
        for i, pt in enumerate(pts):
            grid_svg.append(f'<text x="{toX(i):.1f}" y="{padT+H+42:.1f}" text-anchor="middle" class="cax">{esc(pt["x"])}</text>')
        d_line = " ".join(f'{"M" if i==0 else "L"} {toX(i):.1f} {toY(pt["y"]):.1f}' for i, pt in enumerate(pts))
        d_area = d_line + f' L {toX(len(pts)-1):.1f} {padT+H:.1f} L {toX(0):.1f} {padT+H:.1f} Z'
        ev_svg = []
        for i, pt in enumerate(pts):
            cx, cy = toX(i), toY(pt["y"])
            is_ev = bool(pt.get("event"))
            ev_svg.append(f'<circle class="cdot cd{i}" cx="{cx:.1f}" cy="{cy:.1f}" r="{10 if is_ev else 6}" fill="{"var(--red)" if pt.get("tone")=="down" else "var(--yel)"}" stroke="#111" stroke-width="4" opacity="0"/>')
            if is_ev:
                above = cy > padT + 110
                by = cy - 74 if above else cy + 28
                bw = max(150, len(pt["event"]) * 14 + 34)
                bx = min(max(padL, cx - bw / 2), padL + W - bw)
                bgc = "var(--red)" if pt.get("tone") == "down" else "var(--yel)"
                txc = "#fff" if pt.get("tone") == "down" else "#111"
                ev_svg.append(
                    f'<g class="cev ce{i}" opacity="0">'
                    f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="38" fill="{bgc}"/>'
                    f'<text x="{bx+bw/2:.1f}" y="{by+26:.1f}" text-anchor="middle" class="cevt" fill="{txc}">{esc(pt["event"])}</text>'
                    f'<text x="{cx:.1f}" y="{(by-10) if above else (by+68):.1f}" text-anchor="middle" class="cevv">{esc(fmt(pt["y"]))}</text></g>'
                )
        delta = esc(p.get("delta", ""))
        rng_txt = esc(p.get("range", f'{fmt(pts[0]["y"])} → {fmt(pts[-1]["y"])}'))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1" style="background:#13161B;color:#F3F4F6">
    <div style="position:absolute;left:96px;right:96px;top:54px;display:flex;justify-content:space-between;align-items:flex-start">
      <div><div class="tag y mono s" id="{pid}t">{esc(p.get("tag","BIỂU ĐỒ DỮ LIỆU"))}</div><div class="h white" id="{pid}h" style="margin-top:14px;font-size:86px">{rich(p.get("headline",""))}</div></div>
      <div id="{pid}db" style="background:var(--yel);color:#111;padding:16px 28px;text-align:right"><div style="font-size:74px;font-weight:800;line-height:1">{delta}</div><div class="mono" style="font-size:20px;margin-top:6px">{rng_txt}</div></div>
    </div>
    <svg viewBox="0 0 1720 680" style="position:absolute;left:96px;top:270px;width:1728px;height:680px;overflow:visible">
      {''.join(grid_svg)}
      <path id="{pid}ar" d="{d_area}" fill="var(--yel)" fill-opacity="0.18" opacity="0"/>
      <path id="{pid}ln" d="{d_line}" fill="none" stroke="var(--yel)" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="3200" stroke-dashoffset="3200"/>
      {''.join(ev_svg)}
    </svg>
    <div class="mono" style="position:absolute;left:96px;bottom:42px;font-size:18px;opacity:.6;color:#F3F4F6">{esc(p.get("source",""))}</div>
  </div>""")
        draw_d = min(3.2, dur * 0.45)
        js_parts.append(f"""
  tl.from("#{pid}t,#{pid}h",{{y:-20,opacity:0,duration:.35}},{t0+0.1:.2f})
    .to("#{pid}ln",{{strokeDashoffset:0,duration:{draw_d:.2f},ease:"power1.inOut"}},{t0+0.45:.2f})
    .to("#{pid}ar",{{opacity:1,duration:.5}},{t0+0.45+draw_d*0.6:.2f})
    .from("#{pid}db",{{scale:.85,opacity:0,duration:.4,ease:"back.out(1.8)"}},{t0+0.45+draw_d*0.75:.2f});""")
        for i, pt in enumerate(pts):
            ti = t0 + 0.45 + (i / max(1, len(pts) - 1)) * draw_d
            js_parts.append(f'  tl.to("#{pid} .cd{i}",{{opacity:1,duration:.2}},{ti:.2f});')
            if pt.get("event"):
                js_parts.append(f'  tl.fromTo("#{pid} .ce{i}",{{opacity:0,y:12}},{{opacity:1,y:0,duration:.32,ease:"back.out(1.8)"}},{ti+0.08:.2f});')

    # 12. BAR CHART (HORIZONTAL COMPARISON BARS)
    elif ly == "bar-chart":
        bars = p.get("bars", [])[:5]
        mx = max((b.get("value", 1) for b in bars), default=1) or 1
        rows_html = []
        for i, b in enumerate(bars):
            pct = max(8, min(100, round((b.get("value", 0) / mx) * 100)))
            accent = "background:var(--yel);color:#111" if b.get("highlight") else "background:var(--ink);color:var(--white)"
            rows_html.append(
                f'<div class="brow"><div class="blbl mono">{esc(b.get("label",""))}</div>'
                f'<div class="btrk"><div class="bfill bf{i}" data-w="{pct}%" style="{accent};width:0%"><span>{esc(b.get("display", b.get("value","")))}</span></div></div></div>'
            )
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div style="position:absolute;inset:64px 96px 48px 96px;display:flex;flex-direction:column;gap:28px">
      <div>
        <div class="tag k mono s" id="{pid}t">{esc(p.get("tag","SO SÁNH DỮ LIỆU"))}</div>
        <div class="h" id="{pid}h" style="margin-top:16px;font-size:88px">{rich(p.get("headline",""))}</div>
      </div>
      <div class="bwrap" style="position:relative;left:auto;right:auto;top:auto;flex:1;justify-content:center">{''.join(rows_html)}</div>
      <div class="mono" style="font-size:18px;opacity:.65;color:var(--ink)">{esc(p.get("source",""))}</div>
    </div>
  </div>""")
        bar_step = max(0.35, min(2.6, (dur - 2.5) / max(1, len(bars))))
        js_parts.append(f'  tl.from("#{pid}t,#{pid}h",{{y:30,opacity:0,duration:.4}},{t0+0.12:.2f});')
        for i, b in enumerate(bars):
            pct = max(8, min(100, round((b.get("value", 0) / mx) * 100)))
            ti = t0 + 0.55 + i * bar_step
            js_parts.append(f'  tl.to("#{pid} .bf{i}",{{width:"{pct}%",duration:{min(1.6, max(0.75, bar_step*0.85)):.2f},ease:"power3.out"}},{ti:.2f});')

    # 13. DUAL STAT
    elif ly == "dual-stat":
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div style="position:absolute;inset:100px 90px;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:36px;text-align:center">
      <div class="bignum" id="{pid}a" style="font-size:162px">{rich(p.get("stat1",""))}</div>
      <div class="bignum" id="{pid}b" style="font-size:162px">{rich(p.get("stat2",""))}</div>
      <div style="margin-top:16px"><span class="tag b mono" id="{pid}t">{esc(p.get("tag",""))}</span></div>
    </div>
  </div>""")
        js_parts.append(f"""
  rise("#{pid}a",{t0+0.2:.2f},40); rise("#{pid}b",{t0+1.1:.2f},40);
  tl.from("#{pid}t",{{opacity:0,scale:.9,duration:.35}},{t0+1.8:.2f})
    .to("#{pid}a,#{pid}b",{{scale:1.04,duration:{max(1.5,dur-2.2):.2f},ease:"none"}},{t0+1.8:.2f});""")

    # 14. LEDGER TABLE
    elif ly == "ledger-table":
        rows = p.get("rows", [])[:4]
        r_html = "".join(
            f'<div class="lrow {"is-tot" if r.get("total") else ""}" id="{pid}r{i}"><span>{esc(r.get("label",""))}</span><span class="mono">{esc(r.get("value",""))}</span></div>'
            for i, r in enumerate(rows)
        )
        stamp = esc(p.get("stamp", ""))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div style="position:absolute;inset:68px 120px 64px 120px;display:flex;flex-direction:column;gap:26px">
      <div>
        <div class="tag k mono s" id="{pid}t">{esc(p.get("tag","SỔ CÁI THỐNG KÊ"))}</div>
        <div class="h" id="{pid}h" style="margin-top:16px;font-size:84px">{rich(p.get("headline",""))}</div>
      </div>
      <div class="ledger" style="position:relative;left:auto;right:auto;top:auto">{r_html}</div>
    </div>
    {f'<div class="stamp mono" id="{pid}st" style="right:140px;bottom:76px;font-size:46px">{stamp}</div>' if stamp else ''}
  </div>""")
        row_step = max(0.55, min(2.6, (dur - 2.6) / max(1, len(rows))))
        js_parts.append(f'  tl.from("#{pid}t,#{pid}h",{{y:28,opacity:0,duration:.4}},{t0+0.12:.2f});')
        for i in range(len(rows)):
            js_parts.append(f'  tl.from("#{pid}r{i}",{{x:-40,opacity:0,duration:.45,ease:"power2.out"}},{t0+0.6+i*row_step:.2f});')
        if stamp:
            js_parts.append(f'  tl.from("#{pid}st",{{scale:2,opacity:0,duration:.25,ease:"power4.in"}},{t0+dur-1.5:.2f});')

    # 15. CLASH FACTIONS (DIAGONAL VS — NOT 2 COLUMNS!)
    elif ly == "clash-factions":
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div style="position:absolute;left:96px;right:96px;top:48px;display:flex;align-items:center;justify-content:space-between;gap:28px;z-index:8">
      <div class="tag k mono s" id="{pid}t" style="flex:0 0 auto">{esc(p.get("tag","ĐỐI ĐẦU QUAN ĐIỂM"))}</div>
      <div class="h" id="{pid}h" style="font-size:64px;text-align:right">{rich(p.get("headline",""))}</div>
    </div>
    <div class="cslash" id="{pid}sl"></div>
    <div class="ccard ca" id="{pid}a">
      <div class="ctop"><span class="mono">{esc(p.get("sideA",""))}</span><span class="tag y mono s">{esc(p.get("tagA",""))}</span></div>
      <div class="cbody">{rich(p.get("textA",""))}</div>
    </div>
    <div class="cvs" id="{pid}vs">VS</div>
    <div class="ccard cb" id="{pid}b">
      <div class="ctop"><span class="mono">{esc(p.get("sideB",""))}</span><span class="tag r mono s">{esc(p.get("tagB",""))}</span></div>
      <div class="cbody">{rich(p.get("textB",""))}</div>
    </div>
  </div>""")
        mid = max(2.2, dur * 0.46)
        js_parts.append(f"""
  tl.from("#{pid}t,#{pid}h",{{y:-20,opacity:0,duration:.32}},{t0+0.08:.2f})
    .from("#{pid}a",{{x:-110,opacity:0,duration:.48,ease:"back.out(1.5)"}},{t0+0.28:.2f})
    .from("#{pid}sl",{{scaleX:0,opacity:0,duration:.35,transformOrigin:"center center"}},{t0+mid-0.15:.2f})
    .from("#{pid}vs",{{scale:2,opacity:0,duration:.3,ease:"back.out(2.2)"}},{t0+mid:.2f})
    .from("#{pid}b",{{x:110,opacity:0,duration:.48,ease:"back.out(1.5)"}},{t0+mid+0.12:.2f})
    .to("#{pid}a",{{y:-8,duration:{max(1.5, mid-1.0):.2f},ease:"none"}},{t0+0.9:.2f})
    .to("#{pid}b",{{y:-8,duration:{max(1.5, dur-mid-1.0):.2f},ease:"none"}},{t0+mid+0.7:.2f});""")

    # 16. TUG BAR (HORIZONTAL TUG-OF-WAR)
    elif ly == "tug-bar":
        ratio = max(22, min(78, int(round(float(p.get("ratio", 0.55)) * 100))))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div style="position:absolute;inset:68px 96px 64px 96px;display:flex;flex-direction:column;gap:28px">
      <div>
        <div class="tag y mono s" id="{pid}t">{esc(p.get("tag","TƯƠNG QUAN LỰC LƯỢNG"))}</div>
        <div class="h" id="{pid}h" style="margin-top:14px;font-size:86px">{rich(p.get("headline",""))}</div>
      </div>
      <div class="tugtrack" style="position:relative;left:auto;right:auto;top:auto"><div class="tugl" id="{pid}tl">{esc(p.get("leftVal",""))}</div><div class="tugr">{esc(p.get("rightVal",""))}</div></div>
      <div class="tugnotes" style="position:relative;left:auto;right:auto;top:auto">
        <div class="note" id="{pid}nl" style="position:relative;flex:1;width:auto"><div class="t mono">{esc(p.get("leftLabel",""))}</div><div class="b">{esc(p.get("leftNote",""))}</div></div>
        <div class="note" id="{pid}nr" style="position:relative;flex:1;width:auto;border-top:10px solid var(--red)"><div class="t mono">{esc(p.get("rightLabel",""))}</div><div class="b">{esc(p.get("rightNote",""))}</div></div>
      </div>
    </div>
  </div>""")
        mid_t = max(2.2, dur * 0.45)
        js_parts.append(f"""
  tl.from("#{pid}t,#{pid}h",{{y:28,opacity:0,duration:.35}},{t0+0.1:.2f})
    .fromTo("#{pid}tl",{{width:"0%"}},{{width:"{ratio}%",duration:{min(2.4, mid_t*0.6):.2f},ease:"power3.out"}},{t0+0.4:.2f})
    .from("#{pid}nl",{{y:36,opacity:0,duration:.42,ease:"back.out(1.5)"}},{t0+1.1:.2f})
    .from("#{pid}nr",{{y:36,opacity:0,duration:.42,ease:"back.out(1.5)"}},{t0+mid_t:.2f})
    .to("#{pid}nl",{{y:-8,duration:{max(1.5, mid_t-1.6):.2f},ease:"none"}},{t0+1.6:.2f})
    .to("#{pid}nr",{{y:-8,duration:{max(1.5, dur-mid_t-1.0):.2f},ease:"none"}},{t0+mid_t+0.5:.2f});""")

    # 17. CORRECTION PAPER (STRUCK OLD -> NEW HIGHLIGHT)
    elif ly == "correction-paper":
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="tag k mono" id="{pid}t" style="position:absolute;left:120px;top:170px">{esc(p.get("tag","BẢN CHẤT SỰ VIỆC"))}</div>
    <div class="h" id="{pid}h" style="position:absolute;left:120px;right:120px;top:300px;font-size:122px">
      {esc(p.get("pre",""))} <span class="struck" id="{pid}sk">{esc(p.get("struck",""))}</span><br>
      <span class="hl" id="{pid}nw">{esc(p.get("correction",""))}</span> {esc(p.get("post",""))}
    </div>
  </div>""")
        js_parts.append(f"""
  tl.from("#{pid}t",{{x:-30,opacity:0,duration:.3}},{t0+0.12:.2f})
    .from("#{pid}h",{{y:34,opacity:0,duration:.45}},{t0+0.28:.2f})
    .from("#{pid}nw",{{scale:.8,opacity:0,duration:.4,ease:"back.out(2)"}},{t0+1.2:.2f})
    .to("#{pid}h",{{scale:1.03,duration:{max(1.5,dur-1.6):.2f},ease:"none"}},{t0+1.4:.2f});""")

    # 18. CHECKLIST + CREAM NOTE + STAMP
    elif ly == "checklist-note":
        items = p.get("items", [])[:4]
        chk_html = "".join(f'<div><i class="x" id="{pid}c{i+1}"></i>{esc(it)}</div>' for i, it in enumerate(items))
        stamp = esc(p.get("stamp", ""))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="tag k mono" id="{pid}t" style="position:absolute;left:140px;top:120px">{esc(p.get("tag",""))}</div>
    <div class="bignum" id="{pid}h" style="position:absolute;left:135px;top:210px;font-size:118px">{rich(p.get("headline",""))}</div>
    <div class="note" id="{pid}n" style="left:1180px;top:170px;width:580px;transform:rotate(1.4deg)"><div class="t mono">{esc(p.get("noteTitle",""))}</div><div class="b">{rich(p.get("noteBody",""))}</div></div>
    <div class="chk mono" id="{pid}c" style="left:150px;top:430px;font-size:40px">{chk_html}</div>
    {f'<div class="stamp mono" id="{pid}s" style="left:1200px;top:660px;font-size:50px">{stamp}</div>' if stamp else ''}
  </div>""")
        js_parts.append(f"""
  rise("#{pid}h",{t0+0.25:.2f},36);
  tl.from("#{pid}t",{{x:-30,opacity:0,duration:.35}},{t0+0.12:.2f})
    .from("#{pid}n",{{y:-28,rotation:3,opacity:0,duration:.48,ease:"power3.out"}},{t0+0.5:.2f})
    .from("#{pid}c",{{opacity:0,duration:.25}},{t0+0.8:.2f})
    .from("#{pid}c i",{{scale:0,duration:.25,stagger:.55,ease:"back.out(2.5)"}},{t0+1.0:.2f})
    .to("#{pid}n",{{y:12,duration:{max(1.5,dur-1.5):.2f},ease:"none"}},{t0+1.1:.2f});""")
        if stamp:
            js_parts.append(f'  tl.from("#{pid}s",{{scale:2.2,opacity:0,duration:.25,ease:"power4.in"}},{t0+dur-1.7:.2f});')

    # 19. BENTO GRID (ASYMMETRIC EDITORIAL TILES)
    elif ly == "bento-grid":
        items = p.get("items", [])[:4]
        n = len(items) or 3
        boxes = [
            (0, 0, 46, 98, -0.5), (49, 0, 51, 46, 0.5), (49, 51, 51, 47, -0.4)
        ] if n <= 3 else [
            (0, 0, 48, 47, -0.4), (51, 0, 49, 47, 0.4), (0, 51, 48, 49, 0.4), (51, 51, 49, 49, -0.4)
        ]
        tiles_html = []
        for i, it in enumerate(items):
            l, t, w, h, rot = boxes[i]
            tone = "bt-dark" if it.get("tone") == "dark" else ("bt-accent" if it.get("tone") == "accent" else "bt-paper")
            tiles_html.append(
                f'<div class="btile {tone} bt{i+1}" style="left:{l}%;top:{t}%;width:{w}%;height:{h}%;transform:rotate({rot}deg)">'
                f'<div class="bttop"><span class="bttag mono">{esc(it.get("tag", f"MỤC 0{i+1}"))}</span><span class="btnum">0{i+1}</span></div>'
                f'<div><div class="bttit">{esc(it.get("title",""))}</div><div class="btdesc">{esc(it.get("desc",""))}</div></div></div>'
            )
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div style="position:absolute;left:88px;right:88px;top:52px;display:flex;justify-content:space-between;align-items:baseline;border-bottom:4px solid var(--ink);padding-bottom:12px">
      <div class="h" id="{pid}h" style="font-size:74px">{rich(p.get("headline",""))}</div>
      <div class="tag k mono s" id="{pid}t">{esc(p.get("tag","TỔNG HỢP"))}</div>
    </div>
    <div style="position:absolute;left:88px;right:88px;top:186px;bottom:84px">{''.join(tiles_html)}</div>
  </div>""")
        step = (dur - 1.5) / max(1, len(items))
        js_parts.append(f'  tl.from("#{pid}h,#{pid}t",{{y:-20,opacity:0,duration:.35}},{t0+0.1:.2f});')
        for i in range(len(items)):
            js_parts.append(f'  tl.from("#{pid} .bt{i+1}",{{y:46,scale:.93,opacity:0,duration:.45,ease:"back.out(1.6)"}},{t0+0.35+i*step*0.85:.2f});')

    # 20. TIMELINE STRIP (3–4 MILESTONES + OPTIONAL SMALL PHOTOS)
    elif ly == "timeline-strip":
        stops = p.get("stops", [])[:4]
        n = max(3, min(4, len(stops)))
        st_html = []
        for i, st in enumerate(stops):
            im = asset_slot(st.get("image") or st.get("asset") or "")
            img_block = f'<div class="tim">{im}</div>' if (st.get("image") or st.get("asset")) else ""
            st_html.append(f'<div class="tstop ts{i+1}"><div class="tyr mono">{esc(st.get("year",""))}</div><div class="tdot"></div>{img_block}<div class="tev">{esc(st.get("title",""))}</div><div class="tdsc">{esc(st.get("desc",""))}</div></div>')
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="tag y mono s" id="{pid}t" style="position:absolute;left:96px;top:64px">{esc(p.get("tag","TRỤC THỜI GIAN"))}</div>
    <div class="h" id="{pid}h" style="position:absolute;left:96px;right:96px;top:138px;font-size:88px">{rich(p.get("headline",""))}</div>
    <div class="tline" id="{pid}ln"></div>
    <div class="tstops">{''.join(st_html)}</div>
  </div>""")
        step = (dur - 1.6) / max(1, len(stops))
        js_parts.append(f'  tl.from("#{pid}t,#{pid}h",{{y:28,opacity:0,duration:.35}},{t0+0.1:.2f}).from("#{pid}ln",{{scaleX:0,transformOrigin:"left center",duration:.8,ease:"power2.out"}},{t0+0.35:.2f});')
        for i in range(len(stops)):
            js_parts.append(f'  tl.from("#{pid} .ts{i+1}",{{y:40,opacity:0,duration:.42,ease:"back.out(1.6)"}},{t0+0.5+i*step*0.85:.2f});')
        js_parts.append(f'  kb("#{pid} .tim img",{t0},{dur},1,1.08);')

    # 21. DOC HIGHLIGHT (NEWSPAPER / ARCHIVE EXCERPT + HIGHLIGHTER SWEEP + PHOTO)
    elif ly == "doc-highlight":
        media = asset_slot(p.get("image") or p.get("asset", pid))
        stamp = esc(p.get("stamp", ""))
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div class="dsheet" id="{pid}sh" style="transform:rotate(-1deg)">
      <div class="dbar mono"><span>{esc(p.get("pub","HỒ SƠ TƯ LIỆU"))}</span><span>{esc(p.get("date",""))}</span></div>
      <div class="tag r mono s" style="margin-bottom:18px">{esc(p.get("tag",""))}</div>
      <div class="h" style="font-size:66px;margin-bottom:24px">{esc(p.get("headline",""))}</div>
      <div class="dexcerpt">{rich(p.get("excerpt",""))}</div>
    </div>
    <div class="pol" id="{pid}p" style="right:80px;top:145px;width:560px;height:690px;transform:rotate(2deg)"><div class="im">{media}<div class="cp mono">{esc(p.get("caption",""))}</div></div></div>
    {f'<div class="stamp mono" id="{pid}st" style="right:130px;bottom:110px;font-size:42px;z-index:10">{stamp}</div>' if stamp else ''}
  </div>""")
        js_parts.append(f"""
  tl.from("#{pid}sh",{{y:45,opacity:0,duration:.45,ease:"back.out(1.4)"}},{t0+0.12:.2f})
    .from("#{pid}p",{{x:80,opacity:0,duration:.5,ease:"power3.out"}},{t0+0.35:.2f})
    .to("#{pid} .dexcerpt mark",{{backgroundSize:"100% 88%",duration:.65,stagger:1.1,ease:"power2.out"}},{t0+0.9:.2f});
  kb("#{pid}p .im img",{t0},{dur},1,1.08);""")
        if stamp:
            js_parts.append(f'  tl.from("#{pid}st",{{scale:2,opacity:0,duration:.25,ease:"power4.in"}},{t0+dur-1.6:.2f});')

    # 22. QUESTION CENTER
    else:
        html_parts.append(f"""
  <div id="{pid}" class="page clip" data-start="{t0}" data-duration="{dur}" data-track-index="1">
    <div style="position:absolute;inset:120px 90px;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:42px;text-align:center">
      <div class="h" id="{pid}h" style="font-size:122px">{rich(p.get("headline",""))}</div>
      <div><span class="tag w mono" id="{pid}s">{esc(p.get("sub",""))}</span></div>
    </div>
  </div>""")
        js_parts.append(f"""
  rise("#{pid}h",{t0+0.18:.2f},36);
  tl.from("#{pid}s",{{opacity:0,scale:.9,duration:.4,ease:"power2.out"}},{t0+0.95:.2f})
    .to("#{pid}h",{{scale:1.04,duration:{max(1.5,dur-1.2):.2f},ease:"none"}},{t0+0.7:.2f});""")

    return "\n".join(html_parts), "\n".join(js_parts)


BASE_CSS = """
@font-face{font-family:"Barlow Cond";font-weight:700;src:url(assets/fonts/BarlowCondensed-Bold.ttf)}
@font-face{font-family:"Barlow Cond";font-weight:800;src:url(assets/fonts/BarlowCondensed-ExtraBold.ttf)}
@font-face{font-family:"Plex Mono";font-weight:700;src:url(assets/fonts/IBMPlexMono-Bold.ttf)}
@font-face{font-family:"Plex Mono";font-weight:400;src:url(assets/fonts/IBMPlexMono-Regular.ttf)}
:root{--paper:#E1E1DB;--yel:#F3C31B;--ink:#0F0F0F;--white:#F9F9F9;--red:#D53F27;--redmap:#990303;--blue:#3F81BD;--tape:#CFC9BD;--poly:#F9F3F3;--cream:#F1EBCF;--mapbg:#151515;--land:#383838;--noteink:#2b2a22}
*{box-sizing:border-box;margin:0}
html,body{width:1920px;height:1080px;overflow:hidden;background:#000;font-family:"Barlow Cond",sans-serif}
#root{position:relative;width:1920px;height:1080px;overflow:hidden;background:var(--paper)}
.page{position:absolute;inset:0}
.mono{font-family:"Plex Mono","Courier New",monospace;font-weight:700;text-transform:uppercase}
#paper svg,.mapbg svg{position:absolute;inset:0;width:100%;height:100%}
.mapbg{position:absolute;inset:0;background:var(--mapbg);overflow:hidden}
.mapbg:after{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,transparent 55%,rgba(0,0,0,.6));pointer-events:none}
.fullmedia{position:absolute;inset:0;overflow:hidden;background:#111}
.fullmedia img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:grayscale(1) contrast(1.12)}
.scrim{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.35) 0%,rgba(0,0,0,.18) 45%,rgba(0,0,0,.82) 100%);pointer-events:none;z-index:2}
.h{font-family:"Barlow Cond";font-weight:800;text-transform:uppercase;line-height:1.24;color:var(--ink);letter-spacing:.5px;padding:4px 0}
.h.white{color:#F9F9F9}
.hl{background:var(--yel);color:#0F0F0F;padding:4px 14px;margin:0 -2px;display:inline-block;line-height:1.18}
.tag{display:inline-block;font-size:32px;letter-spacing:6px;padding:10px 22px;line-height:1.26}
.tag.k{background:var(--ink);color:var(--white)}.tag.w{background:var(--white);color:var(--ink)}.tag.y{background:var(--yel);color:#0F0F0F}.tag.r{background:var(--red);color:#F9F9F9}.tag.b{background:var(--blue);color:#F9F9F9}
.tag.s{font-size:20px;letter-spacing:4px;padding:6px 14px}
.lbl{position:absolute;background:var(--white);color:var(--ink);font-size:15px;letter-spacing:2px;padding:3px 9px;z-index:2}
.pol{position:absolute;z-index:2;background:var(--poly);padding:18px;box-shadow:0 22px 50px rgba(0,0,0,.28)}
.pol .im{position:relative;width:100%;height:100%;background:linear-gradient(135deg,#8a8a85,#2c2c2a);overflow:hidden}
.pol .im img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:grayscale(1) contrast(1.12);transform-origin:50% 50%}
.pol .cp{position:absolute;left:0;bottom:0;background:rgba(15,15,15,.88);color:#F9F9F9;font-size:15px;letter-spacing:2px;padding:6px 12px;z-index:3}
.pol .im .cr{position:absolute;right:0;top:0;background:rgba(15,15,15,.7);color:#ddd;font-size:11px;letter-spacing:1.5px;padding:3px 8px;z-index:3}
.tp{position:absolute;z-index:5;width:150px;height:52px;background:var(--tape);opacity:.9}
.note{position:absolute;background:var(--cream);color:var(--noteink);padding:24px 30px;box-shadow:0 14px 34px rgba(0,0,0,.25);width:460px}
.note .t{font-size:24px;letter-spacing:3px;text-align:center;border-bottom:2px solid var(--noteink);padding-bottom:8px}
.note .b{font:400 28px/1.45 "Plex Mono";margin-top:14px}
.chk{position:absolute;font-size:28px;letter-spacing:2.5px;color:var(--ink)}
.chk div{margin:16px 0;display:flex;align-items:center;gap:16px}
.chk i{display:inline-block;width:.85em;height:.85em;border:.1em solid var(--red);position:relative;flex:none}
.chk i.x:before,.chk i.x:after{content:"";position:absolute;left:-.1em;top:.28em;width:.85em;height:.1em;background:var(--red)}
.chk i.x:before{transform:rotate(45deg)}.chk i.x:after{transform:rotate(-45deg)}
.stamp{position:absolute;border:5px solid var(--red);color:var(--red);font-size:34px;letter-spacing:5px;padding:6px 20px;transform:rotate(-8deg);opacity:.9;background:rgba(255,255,255,.1)}
.bignum{font-family:"Barlow Cond";font-weight:800;font-size:148px;line-height:1.16;color:var(--ink);text-transform:uppercase}
/* Filmstrip */
.filmband{position:absolute;left:0;right:0;top:310px;height:620px;background:#121210;padding:54px 80px;display:flex;flex-direction:column;justify-content:center}
.sprock{position:absolute;left:0;right:0;height:28px;background:repeating-linear-gradient(90deg,transparent 0 28px,#d9d4c7 28px 54px,transparent 54px 82px);opacity:.85}
.sprock.top{top:12px}.sprock.bot{bottom:12px}
.fslots{display:flex;gap:34px;height:100%}
.fslot{flex:1;display:flex;flex-direction:column;border:4px solid #d9d4c7;background:#1f1f1d;overflow:hidden}
.fim{flex:1;position:relative;overflow:hidden}.fim img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:grayscale(1) contrast(1.12)}
.fcp{background:#121210;color:#F9F9F9;padding:10px 14px;font-size:18px;letter-spacing:2px;text-align:center}
/* Evidence board */
.ewires{position:absolute;inset:0;width:1920px;height:1080px;pointer-events:none;z-index:4}
.ewire{fill:none;stroke:var(--red);stroke-width:6;stroke-linecap:round}
.enode{position:absolute;width:410px;background:var(--poly);border:3px solid var(--ink);padding:14px 14px 20px;box-shadow:10px 12px 0 rgba(0,0,0,.22);z-index:6}
.epin{position:absolute;top:-13px;left:50%;transform:translateX(-50%);width:24px;height:24px;border-radius:50%;background:var(--red);border:3px solid var(--ink)}
.eim{position:relative;width:100%;height:310px;background:#333;overflow:hidden;border:2px solid var(--ink)}.eim img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:grayscale(1) contrast(1.12)}
.ename{margin-top:12px;font-size:40px;font-weight:800;text-transform:uppercase;color:#111;line-height:1.24}
.erole{margin-top:4px;font-size:16px;letter-spacing:1.5px;color:#555}
/* Map split log */
.mevs{margin-top:38px;display:flex;flex-direction:column;gap:26px}
.mev{border-left:5px solid var(--yel);padding-left:20px}
.myr{font-size:20px;color:var(--yel);letter-spacing:3px}
.mtx{margin-top:6px;font-size:34px;font-weight:700;color:#F9F9F9;line-height:1.34}
/* Charts */
.cax{font-family:"Plex Mono";font-size:20px;font-weight:700;fill:rgba(243,244,246,.68)}
.cevt{font-family:"Plex Mono";font-size:19px;font-weight:700;letter-spacing:1.5px}
.cevv{font-family:"Barlow Cond";font-size:34px;font-weight:800;fill:#F9F9F9}
.bwrap{position:absolute;left:96px;right:96px;top:310px;display:flex;flex-direction:column;gap:34px}
.brow{display:flex;align-items:center;gap:28px}
.blbl{width:340px;font-size:24px;letter-spacing:2px;color:var(--ink);text-align:right}
.btrk{flex:1;height:78px;background:rgba(0,0,0,.1);border:3px solid var(--ink);overflow:hidden}
.bfill{height:100%;display:flex;align-items:center;justify-content:flex-end;padding-right:22px;font-size:42px;font-weight:800}
/* Ledger */
.ledger{position:absolute;left:120px;right:120px;top:320px;border-top:5px solid var(--ink)}
.lrow{display:flex;justify-content:space-between;align-items:center;padding:28px 24px;border-bottom:2px solid var(--ink);font-size:46px;font-weight:800;color:var(--ink)}
.lrow.is-tot{background:var(--yel);color:#0F0F0F;border-bottom:5px solid var(--ink)}
/* Clash */
.cslash{position:absolute;left:-100px;right:-100px;top:552px;height:74px;background:var(--ink);transform:translateY(-50%) rotate(-4.5deg);z-index:3}
.cvs{position:absolute;left:50%;top:552px;transform:translate(-50%,-50%) rotate(-4.5deg);width:112px;height:112px;border-radius:50%;background:var(--red);color:#fff;border:5px solid var(--ink);display:flex;align-items:center;justify-content:center;font-size:52px;font-weight:800;z-index:9}
.ccard{position:absolute;width:1040px;padding:34px 44px;border:4px solid var(--ink);z-index:6}
.ccard.ca{left:96px;top:150px;background:var(--poly);color:#111;box-shadow:14px 14px 0 var(--yel);transform:rotate(-1.4deg)}
.ccard.cb{right:96px;bottom:92px;background:#161513;color:#F9F9F9;box-shadow:-14px 14px 0 var(--red);transform:rotate(1.4deg)}
.ctop{display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;font-size:24px;letter-spacing:3px}
.cbody{font-size:46px;font-weight:700;line-height:1.34}
/* Tug bar */
.tugtrack{position:absolute;left:96px;right:96px;top:350px;height:130px;border:4px solid var(--ink);display:flex;overflow:hidden}
.tugl{background:var(--yel);color:#0F0F0F;font-size:66px;font-weight:800;display:flex;align-items:center;padding-left:32px;border-right:5px solid var(--ink)}
.tugr{flex:1;background:var(--ink);color:var(--white);font-size:66px;font-weight:800;display:flex;align-items:center;justify-content:flex-end;padding-right:32px}
.tugnotes{position:absolute;left:96px;right:96px;top:535px;display:flex;gap:54px}
/* Correction */
.struck{position:relative;color:var(--red);text-decoration:line-through;text-decoration-thickness:10px}
/* Bento */
.btile{position:absolute;border:3px solid var(--ink);padding:30px 36px;box-shadow:10px 10px 0 rgba(0,0,0,.16);display:flex;flex-direction:column;justify-content:space-between}
.bt-paper{background:var(--poly);color:#111}.bt-accent{background:var(--yel);color:#0F0F0F}.bt-dark{background:#151412;color:#F9F9F9}
.bttop{display:flex;justify-content:space-between;align-items:flex-start}
.bttag{font-size:18px;letter-spacing:2.5px;border:2px solid currentColor;padding:4px 12px}
.btnum{font-size:88px;font-weight:800;line-height:1.08;opacity:.25}
.bttit{font-size:52px;font-weight:800;text-transform:uppercase;line-height:1.24}
.btdesc{margin-top:10px;font:400 26px/1.38 "Plex Mono";opacity:.88}
/* Timeline strip */
.tline{position:absolute;left:96px;right:96px;top:418px;height:6px;background:var(--ink)}
.tstops{position:absolute;left:96px;right:96px;top:330px;display:flex;gap:36px}
.tstop{flex:1;display:flex;flex-direction:column;align-items:flex-start}
.tyr{background:var(--ink);color:var(--white);font-size:24px;letter-spacing:3px;padding:6px 14px}
.tdot{width:26px;height:26px;border-radius:50%;background:var(--yel);border:4px solid var(--ink);margin:26px 0 22px}
.tim{width:100%;height:210px;position:relative;overflow:hidden;border:3px solid var(--ink);margin-bottom:16px}.tim img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:grayscale(1) contrast(1.12)}
.tev{font-size:40px;font-weight:800;text-transform:uppercase;color:var(--ink);line-height:1.24}
.tdsc{margin-top:8px;font:400 22px/1.4 "Plex Mono";color:var(--ink);opacity:.82}
/* Doc highlight */
.dsheet{position:absolute;left:84px;top:92px;width:1070px;bottom:92px;background:var(--poly);color:#111;border:3px solid var(--ink);padding:42px 50px;box-shadow:14px 16px 0 rgba(0,0,0,.18)}
.dsheet .h{color:#0F1722!important}
.dbar{display:flex;justify-content:space-between;border-top:4px solid #111;border-bottom:2px solid #111;padding:10px 0;margin-bottom:24px;font-size:19px;letter-spacing:3px}
.dexcerpt{font:400 34px/1.55 "Plex Mono";color:#1d1b18}
.dexcerpt mark{background:transparent;color:#0F0F0F;font-weight:700;padding:2px 6px;background-image:linear-gradient(var(--yel),var(--yel));background-repeat:no-repeat;background-size:0% 88%;background-position:0 72%}
"""


def cmd_build(a):
    proj = os.path.abspath(a.project)
    sb = json.load(open(a.storyboard, encoding="utf-8"))
    theme = a.theme or sb.get("theme", "paper")
    tfile = os.path.join(THEMES_DIR, f"{theme}.css")
    theme_css = open(tfile, encoding="utf-8").read() if os.path.exists(tfile) else ""

    tpath = os.path.join(proj, "assets", "timing.json")
    timing = json.load(open(tpath, encoding="utf-8")) if os.path.exists(tpath) else None
    pages = sb["pages"]

    starts = []
    for k, p in enumerate(pages):
        if timing and "from" in p:
            starts.append(0.0 if k == 0 else max(0.0, timing["sentences"][p["from"] - 1]["start"] - 0.3))
        else:
            starts.append(sum(x.get("duration", 6) for x in pages[:k]))
    total = round(timing["total"] if timing else starts[-1] + pages[-1].get("duration", 6), 3)

    page_htmls, page_jss, warns = [], [], []
    used_geos, used_layouts = [], []
    for k, p in enumerate(pages):
        st = round(starts[k], 3)
        en = round(starts[k + 1] if k + 1 < len(pages) else total, 3)
        du = round(en - st, 3)
        ly = p.get("layout", "question-center")
        meta = LAYOUTS.get(ly)
        if not meta:
            warns.append(f"p{k+1:02d}: layout '{ly}' không tồn tại -> rơi về question-center")
            meta = LAYOUTS["question-center"]
        if used_geos and used_geos[-1] == meta["geo"]:
            warns.append(f"p{k+1:02d} ({ly}) trùng hình học '{meta['geo']}' với trang liền trước")
        used_geos.append(meta["geo"])
        used_layouts.append(ly)
        h, j = render_page(k + 1, p, st, du, len(pages))
        page_htmls.append(h)
        page_jss.append(j)
        print(f"  p{k+1:02d} {st:7.2f}s +{du:5.2f}s  {ly:22s} [{meta['geo']}]")

    mix = os.path.exists(os.path.join(proj, "assets", "mix.wav"))
    audio = (f'  <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total}" '
             f'data-track-index="9" data-volume="1"></audio>' if mix else "  <!-- chưa có assets/mix.wav -->")

    seed_num = int(hashlib.md5(os.path.basename(proj).encode("utf-8")).hexdigest()[:8], 16)
    doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>{esc(sb.get("title","Chronicle v2"))}</title>
<script src="assets/gsap.min.js"></script>
<style>{BASE_CSS}
{theme_css}</style></head><body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1920" data-height="1080">
  <div id="paper" class="page clip" data-start="0" data-duration="{total}" data-track-index="0">
    <svg id="shards" viewBox="0 0 1920 1080" preserveAspectRatio="none"></svg>
  </div>
{chr(10).join(page_htmls)}
{audio}
</div>
<script>
function shards(seed,n){{let s=seed;const r=()=>{{s=(s*1664525+1013904223)%4294967296;return s/4294967296}};const g=document.getElementById("shards");if(!g)return;let h="";for(let i=0;i<n;i++){{const cx=r()*1920,cy=r()*1080,sz=70+r()*260,k=3+Math.floor(r()*2);let pts=[];for(let j=0;j<k;j++){{const a=(j/k)*6.283+r()*1.1,d=sz*(0.5+r()*0.6);pts.push((cx+Math.cos(a)*d).toFixed(0)+","+(cy+Math.sin(a)*d).toFixed(0))}}const light=r()>.45;h+=`<polygon points="${{pts.join(" ")}}" fill="${{light?"#fff":"#000"}}" opacity="${{(light?0.03+r()*.05:0.012+r()*.022).toFixed(3)}}"/>`}}g.innerHTML=h}}
shards({seed_num},75);
const tl=gsap.timeline({{paused:true}});
const fadeIn=(sel,t,d=.25)=>tl.from(sel,{{opacity:0,duration:d}},t);
const rise=(sel,t,y=34,d=.5)=>tl.from(sel,{{y,opacity:0,duration:d,ease:"power3.out"}},t);
const kb=(sel,t,d,from=1,to=1.09)=>{{if(document.querySelector(sel))tl.fromTo(sel,{{scale:from}},{{scale:to,duration:d,ease:"none"}},t)}};
const countUp=(sel,t,to,d=1.2)=>{{const el=document.querySelector(sel);if(!el)return;const o={{v:0}};tl.to(o,{{v:to,duration:d,ease:"power2.out",onUpdate:()=>{{el.textContent=Math.round(o.v).toLocaleString("de-DE")}}}},t)}};
{chr(10).join(page_jss)}
tl.set({{}},{{}},{total});
window.__timelines=window.__timelines||{{}};window.__timelines["root"]=tl;
</script></body></html>
"""
    open(os.path.join(proj, "index.html"), "w", encoding="utf-8").write(doc)
    hf = os.path.join(proj, "hyperframes.json")
    if not os.path.exists(hf):
        json.dump({"width": 1920, "height": 1080, "fps": 30, "duration": total}, open(hf, "w", encoding="utf-8"), indent=2)
    print(f"-> {os.path.join(proj, 'index.html')}  {len(pages)} trang, {total:.1f}s, theme={theme}, hình học đa dạng={len(set(used_geos))}/{len(pages)}")
    for w in warns:
        print("  ! " + w)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("--intent")
    p.set_defaults(fn=cmd_list)
    p = sub.add_parser("themes")
    p.set_defaults(fn=cmd_themes)
    p = sub.add_parser("plan")
    p.add_argument("--intents", required=True)
    p.add_argument("--seed", default="")
    p.add_argument("--theme", default="")
    p.add_argument("--kit")
    p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("build")
    p.add_argument("project")
    p.add_argument("storyboard")
    p.add_argument("--theme")
    p.set_defaults(fn=cmd_build)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
