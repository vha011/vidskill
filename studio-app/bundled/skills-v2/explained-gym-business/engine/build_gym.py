#!/usr/bin/env python3
"""explained-gym-business v3 — Engine Data-Driven 9:16 (1080x1920) chống lặp 100+ video dù chung 1 prompt.

Đảm bảo:
  - 1.536 tổ hợp vỏ đặc thù điều tra kinh doanh:
      8 bảng màu × 4 kiểu nền vệ tinh/tọa độ × 4 kiểu header chrome × 4 kiểu bảng dữ liệu cao cấp × 3 kiểu cột biểu đồ
  - 10 layout trải đều toàn bộ khung dọc 9:16 (y=165..1400px, tuyệt đối không dồn cục giữa)
  - Thay thế hoàn toàn bảng HTML thô sơ bằng 4 kiểu Pricing/Data Cards cao cấp (tier-cards, ledger-rows, split-matrix, stacked-tickets)
  - Hỗ trợ `plan`, `remix` (đổi toàn bộ vỏ + layout từ cùng 1 nội dung/prompt), và `build`
  - Tự động gắn Karaoke Word-by-Word từ assets/timing.json + mix.wav + SFX chuyển cảnh

Lệnh:
  python build_gym.py plan --intents hook,hook,table,press,chart,press,chart,map,press,outro --seed <slug> [--json]
  python build_gym.py remix <thư-mục-dự-án> --seed <seed-mới>
  python build_gym.py build <thư-mục-dự-án>
"""
import argparse
import hashlib
import html
import json
import os
import random
import sys

THEMES = {
    "asphalt-lime":   {"bg": "#0E1114", "accent": "#CBF73E", "warn": "#FBBF24", "red": "#C5202B", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "midnight-amber": {"bg": "#0B101B", "accent": "#FBBF24", "warn": "#38BDF8", "red": "#EF4444", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "emerald-biz":    {"bg": "#081410", "accent": "#34D399", "warn": "#FDE047", "red": "#F43F5E", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "cobalt-steel":   {"bg": "#0A1220", "accent": "#38BDF8", "warn": "#FBBF24", "red": "#F97316", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "crimson-dark":   {"bg": "#150D10", "accent": "#FDE047", "warn": "#FB923C", "red": "#E11D48", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "slate-mint":     {"bg": "#11161A", "accent": "#A3E635", "warn": "#38BDF8", "red": "#DC2626", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "obsidian-gold":  {"bg": "#0C0C0E", "accent": "#F59E0B", "warn": "#A3E635", "red": "#E11D48", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "carbon-cyan":    {"bg": "#0B1316", "accent": "#22D3EE", "warn": "#FACC15", "red": "#EF4444", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
}

BG_STYLES = ["sat-grid", "radar-sweep", "topo-mesh", "blueprint-dot"]
CHROMES = ["rail-top", "pill-badge", "dossier-tab", "minimal-rule"]
TABLE_STYLES = ["tier-cards", "ledger-rows", "split-matrix", "stacked-tickets"]
CHART_STYLES = ["solid-bars", "gradient-bars", "striped-bars"]

LAYOUTS = {
    "hook.photo-biz":       {"intent": "hook",  "geom": "photo-hero"},
    "hook.biz-title":       {"intent": "hook",  "geom": "hero-title"},
    "hook.metric-blast":    {"intent": "hook",  "geom": "metric-hero"},
    "table.tier-cards":     {"intent": "table", "geom": "cards-3"},
    "compare.split-cards":  {"intent": "table", "geom": "split-2"},
    "press.quote-mark":     {"intent": "press", "geom": "press-card"},
    "photo.case-card":      {"intent": "press", "geom": "photo-card"},
    "chart.biz-bars":       {"intent": "chart", "geom": "bars-2"},
    "map.crisis-pins":      {"intent": "map",   "geom": "map-pins"},
    "outro.legend-verdict": {"intent": "outro", "geom": "legend-2"},
}


def esc(s):
    return html.escape(str(s or ""), quote=True)


def scan_history(roots):
    used = {"theme": {}, "bg_style": {}, "chrome": {}, "table_style": {}, "chart_style": {}, "layout": {}, "combo": set()}
    for projects_dir in roots:
        if not os.path.isdir(projects_dir):
            continue
        for name in os.listdir(projects_dir):
            sb = os.path.join(projects_dir, name, "storyboard.json")
            if not os.path.isfile(sb):
                continue
            try:
                d = json.load(open(sb, encoding="utf-8"))
            except Exception:
                continue
            if d.get("preset") != "explained-gym-business":
                continue
            for key in ("theme", "bg_style", "chrome", "table_style", "chart_style"):
                val = d.get(key)
                if val:
                    used[key][val] = used[key].get(val, 0) + 1
            combo = (d.get("theme"), d.get("bg_style"), d.get("chrome"), d.get("table_style"), d.get("chart_style"))
            used["combo"].add(combo)
            for b in d.get("beats", []):
                ly = b.get("layout")
                if ly:
                    used["layout"][ly] = used["layout"].get(ly, 0) + 1
    return used


def project_roots():
    here = os.path.dirname(os.path.abspath(__file__))
    vidskill = os.path.abspath(os.path.join(here, "..", "..", ".."))
    root = os.path.abspath(os.path.join(vidskill, ".."))
    return [
        os.path.join(root, "herk-edit-kit", "video-projects"),
        os.path.join(vidskill, "video-projects"),
    ]


def pick_shell(seed, used):
    rng = random.Random(int(hashlib.md5((seed or "gym").encode("utf-8")).hexdigest()[:12], 16))
    for _ in range(40):
        theme = sorted(THEMES.keys(), key=lambda k: (used["theme"].get(k, 0), rng.random()))[0]
        bg_style = sorted(BG_STYLES, key=lambda k: (used["bg_style"].get(k, 0), rng.random()))[0]
        chrome = sorted(CHROMES, key=lambda k: (used["chrome"].get(k, 0), rng.random()))[0]
        table_style = sorted(TABLE_STYLES, key=lambda k: (used["table_style"].get(k, 0), rng.random()))[0]
        chart_style = sorted(CHART_STYLES, key=lambda k: (used["chart_style"].get(k, 0), rng.random()))[0]
        combo = (theme, bg_style, chrome, table_style, chart_style)
        if combo not in used["combo"]:
            return {
                "theme": theme,
                "bg_style": bg_style,
                "chrome": chrome,
                "table_style": table_style,
                "chart_style": chart_style,
            }, rng
    return {
        "theme": rng.choice(list(THEMES.keys())),
        "bg_style": rng.choice(BG_STYLES),
        "chrome": rng.choice(CHROMES),
        "table_style": rng.choice(TABLE_STYLES),
        "chart_style": rng.choice(CHART_STYLES),
    }, rng


def choose_layouts(intents, used_layouts, rng):
    plan_beats, prev_geom = [], None
    local_used = dict(used_layouts)
    for i, intent in enumerate(intents):
        cands = [k for k, v in LAYOUTS.items() if v["intent"] == intent and v["geom"] != prev_geom]
        if not cands:
            cands = [k for k, v in LAYOUTS.items() if v["intent"] == intent] or list(LAYOUTS.keys())
        cands.sort(key=lambda k: (local_used.get(k, 0), rng.random()))
        chosen = cands[0]
        local_used[chosen] = local_used.get(chosen, 0) + 1
        prev_geom = LAYOUTS[chosen]["geom"]
        plan_beats.append({"beat": f"b{i+1}", "intent": intent, "layout": chosen, "geom": prev_geom})
    return plan_beats


def cmd_plan(args):
    used = scan_history(project_roots())
    shell, rng = pick_shell(args.seed, used)
    intents = [x.strip() for x in args.intents.split(",") if x.strip()]
    plan_beats = choose_layouts(intents, used["layout"], rng)
    out = {
        "preset": "explained-gym-business",
        "version": 3,
        "seed": args.seed,
        **shell,
        "beats": plan_beats,
    }
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(
            f"Theme={shell['theme']} | BG={shell['bg_style']} | Chrome={shell['chrome']} | "
            f"Table={shell['table_style']} | Chart={shell['chart_style']} | "
            + ", ".join(b["layout"] for b in plan_beats)
        )


def cmd_remix(args):
    proj = os.path.abspath(args.project)
    sb_path = os.path.join(proj, "storyboard.json")
    sb = json.load(open(sb_path, encoding="utf-8"))
    used = scan_history(project_roots())
    seed = args.seed or f"{os.path.basename(proj)}-remix-{random.randint(1000, 9999)}"
    shell, rng = pick_shell(seed, used)
    sb.update(shell)
    sb["seed"] = seed
    sb["version"] = 3
    # Xoay vòng layout theo intent nếu beat chưa khóa layout
    prev_geom = None
    for b in sb.get("beats", []):
        old_ly = b.get("layout", "hook.biz-title")
        if old_ly == "table.compare-3row":
            old_ly = "table.tier-cards"
        intent = b.get("intent") or LAYOUTS.get(old_ly, {}).get("intent", "hook")
        # Chỉ đổi layout sang các biến thể tương thích dữ liệu (ví dụ không ép photo nếu beat không có photo)
        cands = [k for k, v in LAYOUTS.items() if v["intent"] == intent and v["geom"] != prev_geom]
        if not b.get("photo"):
            cands = [k for k in cands if "photo" not in k and "map" not in k]
        if cands:
            cands.sort(key=lambda k: (1 if k == old_ly else 0, rng.random()))
            b["layout"] = cands[0]
        prev_geom = LAYOUTS.get(b["layout"], {}).get("geom")
    with open(sb_path, "w", encoding="utf-8") as f:
        json.dump(sb, f, ensure_ascii=False, indent=2)
    print(f"Đã remix {sb_path} → seed={seed} | {shell}")


def render_section_header(idx, total_beats, b, chrome):
    num = f"{idx:02d}"
    tag = esc(b.get("tag") or f"PHẦN {num}")
    meta = esc(b.get("meta") or f"{num} / {total_beats:02d}")
    if chrome == "pill-badge":
        return f'<div class="sec-tag pill"><span>{num} · {tag}</span><span>{meta}</span></div>'
    if chrome == "dossier-tab":
        return f'<div class="sec-tag tab"><span>HỒ SƠ {num} // {tag}</span><span>{meta}</span></div>'
    if chrome == "minimal-rule":
        return f'<div class="sec-tag minimal"><span>{tag}</span><span>{meta}</span></div>'
    return f'<div class="sec-tag rail"><span>{num} / {tag}</span><span>{meta}</span></div>'


def render_table_cards(b, table_style):
    # Chấp nhận cả `rows: [[name, price, src, note?]]` lẫn `cards: [{name, price, src, note}]`
    items = []
    if b.get("cards"):
        items = b["cards"]
    else:
        for r in b.get("rows", []):
            name = r[0] if len(r) > 0 else ""
            price = r[1] if len(r) > 1 else ""
            src = r[2] if len(r) > 2 else ""
            note = r[3] if len(r) > 3 else ""
            items.append({"name": name, "price": price, "src": src, "note": note})
    tones = ["tone-a", "tone-b", "tone-c"]
    widths = [48, 72, 96]

    if table_style == "ledger-rows":
        cards = []
        for j, it in enumerate(items[:3]):
            tcls = tones[j % len(tones)]
            w = widths[j % len(widths)]
            cards.append(
                f'<div class="data-card ledger {tcls}">'
                f'<div class="dc-top"><div class="dc-name">{esc(it.get("name",""))}</div>'
                f'<div class="dc-price">{esc(it.get("price",""))}</div></div>'
                f'<div class="dc-bar"><i style="width:{w}%"></i></div>'
                f'<div class="dc-foot"><span class="dc-src">{esc(it.get("src",""))}</span>'
                f'<span class="dc-note">{esc(it.get("note",""))}</span></div>'
                f'</div>'
            )
        return f'<div class="tiers">{"".join(cards)}</div>'

    if table_style == "split-matrix":
        cards = []
        for j, it in enumerate(items[:3]):
            tcls = tones[j % len(tones)]
            cards.append(
                f'<div class="data-card matrix {tcls}">'
                f'<div class="dc-num">0{j+1}</div>'
                f'<div class="dc-mid"><div class="dc-name">{esc(it.get("name",""))}</div>'
                f'<div class="dc-src">{esc(it.get("src",""))}</div></div>'
                f'<div class="dc-right"><div class="dc-price">{esc(it.get("price",""))}</div>'
                f'<div class="dc-note">{esc(it.get("note",""))}</div></div>'
                f'</div>'
            )
        return f'<div class="tiers">{"".join(cards)}</div>'

    if table_style == "stacked-tickets":
        cards = []
        for j, it in enumerate(items[:3]):
            tcls = tones[j % len(tones)]
            cards.append(
                f'<div class="data-card ticket {tcls}">'
                f'<div class="dc-left"><div class="dc-src">{esc(it.get("src",""))}</div>'
                f'<div class="dc-name">{esc(it.get("name",""))}</div></div>'
                f'<div class="dc-stub"><div class="dc-price">{esc(it.get("price",""))}</div>'
                f'<div class="dc-note">{esc(it.get("note",""))}</div></div>'
                f'</div>'
            )
        return f'<div class="tiers">{"".join(cards)}</div>'

    # Default: tier-cards
    cards = []
    for j, it in enumerate(items[:3]):
        tcls = tones[j % len(tones)]
        cards.append(
            f'<div class="data-card tier {tcls}">'
            f'<div class="dc-left"><div class="dc-name">{esc(it.get("name",""))}</div>'
            f'<div class="dc-src">{esc(it.get("src",""))}</div></div>'
            f'<div class="dc-right"><div class="dc-price">{esc(it.get("price",""))}</div>'
            f'<div class="dc-note">{esc(it.get("note",""))}</div></div>'
            f'</div>'
        )
    return f'<div class="tiers">{"".join(cards)}</div>'


def build_beat_html(idx, total_beats, b, shell):
    ly = b["layout"]
    if ly == "table.compare-3row":
        ly = "table.tier-cards"
    bid, st, dur = f"b{idx}", b["start"], b["duration"]
    hdr = render_section_header(idx, total_beats, b, shell["chrome"])

    if ly == "hook.photo-biz":
        pill = b.get("pill") or b.get("kicker") or ""
        pill_html = f'<div class="stat-pill">{esc(pill)}</div>' if pill else ""
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    {hdr}
    <div class="photo-box"><img src="{esc(b.get("photo",""))}" alt=""></div>
    <div class="hero" style="top:965px;font-size:82px">{esc(b.get("headline",""))}<span class="l" style="font-size:48px;display:block;margin-top:18px">{esc(b.get("subtitle",""))}</span></div>
    {pill_html}
  </div>"""

    if ly == "hook.biz-title":
        pairs = b.get("pairs") or [
            {"k": "DÒNG TIỀN VÀO", "v": "Thu tiền trước", "badge": "NGẮN HẠN"},
            {"k": "ÁP LỰC VẬN HÀNH", "v": "Chi phí cố định", "badge": "MỖI THÁNG", "danger": True},
        ]
        vs_html = "".join(
            f'<div class="vs-card{" danger" if p.get("danger") else ""}">'
            f'<div><div class="k">{esc(p.get("k",""))}</div><div class="v">{esc(p.get("v",""))}</div></div>'
            f'<div class="badge">{esc(p.get("badge",""))}</div></div>'
            for p in pairs[:2]
        )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    {hdr}
    <div class="hint" style="top:280px">{esc(b.get("kicker",""))}</div>
    <div class="hero" style="top:365px;font-size:102px">{esc(b.get("headline",""))}<span class="l" style="font-size:64px;display:block;margin-top:24px">{esc(b.get("subtitle",""))}</span></div>
    <div class="vs-stack">{vs_html}</div>
  </div>"""

    if ly == "hook.metric-blast":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    {hdr}
    <div class="hint" style="top:290px">{esc(b.get("kicker",""))}</div>
    <div class="metric-big">{esc(b.get("metric", b.get("headline","")))}</div>
    <div class="ttl" style="top:760px;font-size:58px">{esc(b.get("headline",""))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="stat-pill" style="top:1160px">{esc(b.get("pill") or b.get("quote") or "")}</div>
  </div>"""

    if ly == "table.tier-cards":
        sub = esc(b.get("subtitle", ""))
        sub_html = f"<small>{sub}</small>" if sub else ""
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    {hdr}
    <div class="ttl" style="top:250px">{esc(b.get("headline",""))} {sub_html}</div>
    {render_table_cards(b, shell["table_style"])}
  </div>"""

    if ly == "compare.split-cards":
        items = b.get("items") or [
            {"title": b.get("left_title", "MÔ HÌNH A"), "desc": b.get("left_desc", "")},
            {"title": b.get("right_title", "MÔ HÌNH B"), "desc": b.get("right_desc", ""), "bad": True},
        ]
        cards = []
        for j, it in enumerate(items[:2]):
            if isinstance(it, str):
                it = {"title": f"ĐIỂM {j+1}", "desc": it, "bad": j == 1}
            cls = "verdict-card bad" if it.get("bad") or j == 1 else "verdict-card"
            cards.append(f'<div class="{cls}"><div class="vt">{esc(it.get("title",""))}</div><div class="vd">{esc(it.get("desc",""))}</div></div>')
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    {hdr}
    <div class="ttl" style="top:255px">{esc(b.get("headline",""))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="verdict-wrap">{"".join(cards)}</div>
  </div>"""

    if ly == "press.quote-mark":
        q_sub = esc(b.get("quote_sub", ""))
        q_sub_html = f'<div class="q-sub">{q_sub}</div>' if q_sub else ""
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    {hdr}
    <div class="news"><div class="src">{esc(b.get("src",""))}</div>{b.get("excerpt","")}</div>
    <div class="quote-box"><div class="q-big">{esc(b.get("quote",""))}</div>{q_sub_html}</div>
  </div>"""

    if ly == "photo.case-card":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    {hdr}
    <div class="photo-box" style="height:520px"><img src="{esc(b.get("photo",""))}" alt=""></div>
    <div class="news" style="top:820px"><div class="src">{esc(b.get("src",""))}</div>{b.get("excerpt") or esc(b.get("headline",""))}</div>
  </div>"""

    if ly == "chart.biz-bars":
        bars = b.get("bars", [])
        danger_mark = b.get("danger_line")
        danger_html = ""
        if danger_mark:
            danger_html = f'<div class="gline danger" style="bottom:{danger_mark.get("bottom",625)}px"><span>{esc(danger_mark.get("val","50%"))}</span><em>{esc(danger_mark.get("label","MỐC NGUY HIỂM"))}</em></div>'
        cstyle = shell["chart_style"]
        cols = []
        for j, x in enumerate(bars[:2]):
            pos = "left:110px" if j == 0 else "right:110px"
            is_red = x.get("color") == "red"
            val_col = "#FF6B6B" if is_red else ("var(--lime)" if j == 1 else "#fff")
            bar_cls = f"brect {cstyle} " + ("c-red" if is_red else ("c-accent" if j == 1 else "c-light"))
            cols.append(
                f'<div class="bcol" style="{pos}">'
                f'<div class="bval" style="color:{val_col}">{esc(x.get("display",""))}</div>'
                f'<div class="{bar_cls}" style="height:{x.get("h",300)}px"></div>'
                f'<div class="blbl">{esc(x.get("label",""))}</div></div>'
            )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    {hdr}
    <div class="ttl" style="top:245px">{esc(b.get("headline",""))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="bstage">
      {danger_html}
      <div class="gline" style="bottom:600px"><span>60%</span></div>
      <div class="gline" style="bottom:400px"><span>40%</span></div>
      <div class="gline" style="bottom:200px"><span>20%</span></div>
      {"".join(cols)}
    </div>
  </div>"""

    if ly == "map.crisis-pins":
        pill = b.get("pill") or b.get("subtitle") or ""
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    {hdr}
    <div class="photo-box"><img src="{esc(b.get("photo",""))}" alt="">
      <div class="pin r" style="left:48%;top:28%"></div>
      <div class="pin r" style="left:54%;top:68%"></div>
      <div class="pin g" style="left:60%;top:54%"></div>
    </div>
    <div class="hero" style="top:965px;font-size:78px">{esc(b.get("headline",""))}<span class="l" style="font-size:46px;display:block;margin-top:16px">{esc(b.get("subtitle",""))}</span></div>
    <div class="stat-pill">{esc(pill)}</div>
  </div>"""

    # outro.legend-verdict
    items = b.get("items", [])
    cards = []
    for j, it in enumerate(items[:2]):
        if isinstance(it, dict):
            vt, vd = it.get("title", ""), it.get("desc", "")
        else:
            parts = str(it).split(":", 1)
            vt = parts[0].strip().upper()
            vd = parts[1].strip() if len(parts) > 1 else parts[0].strip()
        cls = "verdict-card bad" if j == 1 else "verdict-card"
        cards.append(f'<div class="{cls}"><div class="vt">{esc(vt)}</div><div class="vd">{esc(vd)}</div></div>')
    return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    {hdr}
    <div class="ttl" style="top:255px">{esc(b.get("headline","KẾT LUẬN"))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="verdict-wrap">{"".join(cards)}</div>
  </div>"""


def bg_css(bg_style):
    if bg_style == "radar-sweep":
        return (
            "radial-gradient(circle at 50% 42%,rgba(255,255,255,.06) 0 1px,transparent 1px 160px),"
            "repeating-radial-gradient(circle at 50% 42%,rgba(255,255,255,.04) 0 2px,transparent 2px 140px),"
            "radial-gradient(circle at 80% 18%,color-mix(in srgb,var(--lime) 10%,transparent),transparent 45%),var(--bg)"
        )
    if bg_style == "topo-mesh":
        return (
            "linear-gradient(90deg,rgba(255,255,255,.04) 1px,transparent 1px),"
            "linear-gradient(rgba(255,255,255,.04) 1px,transparent 1px),"
            "radial-gradient(circle at 20% 80%,color-mix(in srgb,var(--lime) 9%,transparent),transparent 48%),var(--bg);"
            "background-size:90px 90px,90px 90px,100% 100%"
        )
    if bg_style == "blueprint-dot":
        return (
            "radial-gradient(rgba(255,255,255,.12) 1.5px,transparent 1.5px),"
            "radial-gradient(circle at 85% 20%,color-mix(in srgb,var(--red) 12%,transparent),transparent 45%),var(--bg);"
            "background-size:44px 44px,100% 100%"
        )
    return (
        "repeating-linear-gradient(35deg,rgba(255,255,255,.05) 0 3px,transparent 3px 70px),"
        "repeating-linear-gradient(-55deg,rgba(255,255,255,.04) 0 2px,transparent 2px 46px),"
        "radial-gradient(circle at 80% 15%,color-mix(in srgb,var(--lime) 8%,transparent),transparent 45%),var(--bg)"
    )


def build_sfx_tags(proj, beats):
    assets_dir = os.path.join(proj, "assets")
    sfx_files = [
        ("sfx_whoosh.wav", 0.8, 0.45),
        ("sfx_hit.wav", 1.5, 0.55),
        ("sfx_click.wav", 0.2, 0.40),
        ("sfx_ping.wav", 0.6, 0.45),
    ]
    avail = [s for s in sfx_files if os.path.isfile(os.path.join(assets_dir, s[0]))]
    if not avail:
        return ""
    tags = []
    track = 10
    last_t = -99.0
    for i, b in enumerate(beats):
        t = round(float(b["start"]) + 0.1, 2)
        if t - last_t < 4.0:
            continue
        fname, d, vol = avail[i % len(avail)]
        tags.append(
            f'  <audio id="sfx{i+1}" src="assets/{fname}" data-start="{t}" data-duration="{d}" data-track-index="{track}" data-volume="{vol}"></audio>'
        )
        track += 1
        last_t = t
    return "\n".join(tags)


def cmd_build(args):
    proj = os.path.abspath(args.project)
    sb = json.load(open(os.path.join(proj, "storyboard.json"), encoding="utf-8"))
    t_path = os.path.join(proj, "assets", "timing.json")
    timing = json.load(open(t_path, encoding="utf-8")) if os.path.isfile(t_path) else {"total": 30.0, "sentences": []}
    total = float(timing.get("total", 30.0))

    shell = {
        "theme": sb.get("theme", "asphalt-lime"),
        "bg_style": sb.get("bg_style", "sat-grid"),
        "chrome": sb.get("chrome", "rail-top"),
        "table_style": sb.get("table_style", "tier-cards"),
        "chart_style": sb.get("chart_style", "solid-bars"),
    }
    th = THEMES.get(shell["theme"], THEMES["asphalt-lime"])
    beats = sb.get("beats", [])
    t_cur = 0.0
    for i, b in enumerate(beats):
        if "start" not in b:
            b["start"] = round(t_cur, 3)
        if "duration" not in b:
            b["duration"] = round((total - t_cur) / max(1, len(beats) - i), 3)
        t_cur = b["start"] + b["duration"]
    if beats:
        beats[-1]["duration"] = round(max(1.0, total - beats[-1]["start"]), 3)

    beats_html = "\n".join(build_beat_html(i + 1, len(beats), b, shell) for i, b in enumerate(beats))
    sfx_html = build_sfx_tags(proj, beats)
    caps_json = json.dumps([[s["start"], s["end"], s["text"]] for s in timing.get("sentences", [])], ensure_ascii=False)
    beats_meta = json.dumps([[f"#b{i+1}", b["start"], b["duration"]] for i, b in enumerate(beats)])

    html_doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>{esc(sb.get("title", "Gym Business v3"))}</title>
<script src="assets/gsap.min.js"></script>
<style>
@font-face{{font-family:"Inter";font-weight:100 900;src:url(assets/fonts/Inter.ttf)}}
:root{{--bg:{th['bg']};--lime:{th['accent']};--warn:{th['warn']};--red:{th['red']};--ink:{th['ink']};--mut:{th['mut']}}}
*{{box-sizing:border-box}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000;font-family:"Inter",Arial,sans-serif;color:var(--ink)}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--bg)}}
#sat{{position:absolute;inset:-100px;background:{bg_css(shell['bg_style'])}}}
#dim{{position:absolute;inset:0;background:rgba(0,0,0,.40)}}
.beat{{position:absolute;inset:0}}

/* Section Header Chrome Variants */
.sec-tag{{position:absolute;top:165px;left:60px;right:60px;display:flex;align-items:center;justify-content:space-between;font-size:26px;font-weight:800;letter-spacing:.10em;color:var(--lime)}}
.sec-tag span:last-child{{color:var(--mut);font-weight:600;letter-spacing:.06em}}
.sec-tag.rail{{border-bottom:1.5px solid rgba(255,255,255,.18);padding-bottom:16px}}
.sec-tag.pill span:first-child{{background:rgba(255,255,255,.09);border:1.5px solid var(--lime);padding:8px 22px;border-radius:999px}}
.sec-tag.tab{{background:rgba(255,255,255,.06);border-left:8px solid var(--lime);padding:14px 24px;border-radius:8px}}
.sec-tag.minimal{{border-top:2px solid var(--lime);padding-top:14px}}

.ttl{{position:absolute;left:60px;right:60px;text-align:center;font-weight:800;font-size:56px;line-height:1.18}}
.ttl small{{display:block;font-size:32px;font-weight:500;font-style:italic;color:var(--mut);margin-top:14px}}
.hint{{position:absolute;left:60px;right:60px;text-align:center;font-weight:700;font-size:34px;color:var(--mut);letter-spacing:.04em}}
.hero{{position:absolute;left:50px;right:50px;text-align:center;font-weight:900;font-size:94px;line-height:1.12}}
.hero .l{{color:var(--lime)}}
.metric-big{{position:absolute;left:40px;right:40px;top:410px;text-align:center;font-size:158px;font-weight:900;color:var(--lime);letter-spacing:-.03em;line-height:1}}

/* Photo / Map Box */
.photo-box{{position:absolute;left:60px;right:60px;top:255px;height:660px;border:4px solid rgba(255,255,255,.85);border-radius:18px;overflow:hidden;box-shadow:0 28px 70px rgba(0,0,0,.65)}}
.photo-box img{{width:100%;height:100%;object-fit:cover}}
.pin{{position:absolute;width:24px;height:24px;border-radius:50%;transform:translate(-50%,-50%)}}
.pin.r{{background:var(--red);box-shadow:0 0 0 10px rgba(197,32,43,.35)}}
.pin.g{{background:var(--lime);box-shadow:0 0 0 12px rgba(203,247,62,.35)}}
.stat-pill{{position:absolute;left:90px;right:90px;top:1265px;background:rgba(255,255,255,.07);border:1.5px solid rgba(255,255,255,.18);border-radius:16px;padding:24px 32px;text-align:center;font-size:34px;font-weight:700;color:#fff}}

/* Split VS Cards */
.vs-stack{{position:absolute;left:60px;right:60px;top:820px;display:flex;flex-direction:column;gap:34px}}
.vs-card{{background:rgba(255,255,255,.06);border:1.5px solid rgba(255,255,255,.18);border-left:10px solid var(--lime);border-radius:18px;padding:34px 40px;display:flex;justify-content:space-between;align-items:center}}
.vs-card.danger{{border-left-color:var(--red);background:rgba(197,32,43,.12)}}
.vs-card .k{{font-size:28px;font-weight:700;color:var(--mut);margin-bottom:8px}}
.vs-card .v{{font-size:44px;font-weight:900;color:#fff}}
.vs-card .badge{{font-size:34px;font-weight:900;color:var(--lime);text-align:right}}
.vs-card.danger .badge{{color:#FF6B6B}}

/* 4 Modern Table Card Styles */
.tiers{{position:absolute;left:60px;right:60px;top:415px;display:flex;flex-direction:column;gap:34px}}
.data-card{{position:relative;background:linear-gradient(135deg,rgba(255,255,255,.09),rgba(255,255,255,.03));border:1.5px solid rgba(255,255,255,.18);border-radius:20px;padding:36px 40px;box-shadow:0 20px 50px rgba(0,0,0,.45)}}
.data-card.tier{{border-left:12px solid var(--lime);display:flex;justify-content:space-between;align-items:center}}
.data-card.tier.tone-b{{border-left-color:var(--warn)}}
.data-card.tier.tone-c{{border-left-color:var(--red);background:linear-gradient(135deg,rgba(197,32,43,.22),rgba(255,255,255,.04))}}
.data-card.ledger{{display:flex;flex-direction:column;gap:16px}}
.data-card.ledger .dc-top{{display:flex;justify-content:space-between;align-items:baseline}}
.data-card.ledger .dc-bar{{height:12px;border-radius:999px;background:rgba(255,255,255,.12);overflow:hidden}}
.data-card.ledger .dc-bar i{{display:block;height:100%;background:var(--lime);border-radius:999px}}
.data-card.ledger.tone-b .dc-bar i{{background:var(--warn)}}
.data-card.ledger.tone-c .dc-bar i{{background:var(--red)}}
.data-card.ledger .dc-foot{{display:flex;justify-content:space-between;align-items:center}}
.data-card.matrix{{display:grid;grid-template-columns:86px 1fr auto;gap:20px;align-items:center;border-top:5px solid var(--lime)}}
.data-card.matrix.tone-b{{border-top-color:var(--warn)}}
.data-card.matrix.tone-c{{border-top-color:var(--red)}}
.dc-num{{font-size:52px;font-weight:900;color:rgba(255,255,255,.22)}}
.data-card.ticket{{display:flex;justify-content:space-between;align-items:center;border:2px dashed rgba(255,255,255,.28)}}
.data-card.ticket .dc-stub{{border-left:2px dashed rgba(255,255,255,.25);padding-left:32px;text-align:right}}
.dc-left{{display:flex;flex-direction:column;gap:12px;max-width:56%}}
.dc-right{{text-align:right;display:flex;flex-direction:column;gap:8px}}
.dc-name{{font-size:40px;font-weight:900;color:#fff;letter-spacing:-.01em}}
.dc-src{{display:inline-block;width:fit-content;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.18);border-radius:8px;padding:6px 16px;font-size:25px;font-weight:600;color:var(--mut)}}
.dc-price{{font-size:52px;font-weight:900;color:var(--lime);line-height:1.05}}
.tone-b .dc-price{{color:var(--warn)}}
.tone-c .dc-price{{color:#FF6B6B}}
.dc-note{{font-size:25px;font-weight:600;color:var(--mut)}}

/* Press & Quote */
.news{{position:absolute;left:60px;right:60px;top:330px;background:#fff;color:#111;border-radius:18px;padding:44px 46px;font-weight:700;font-size:42px;line-height:1.32;box-shadow:0 24px 64px rgba(0,0,0,.65);border-left:14px solid var(--red)}}
.news mark{{background:var(--lime);padding:2px 10px;border-radius:4px}}
.news .src{{font-size:28px;color:#C01818;font-weight:900;letter-spacing:.06em;margin-bottom:16px}}
.quote-box{{position:absolute;left:60px;right:60px;top:925px;background:rgba(255,255,255,.06);border:1.5px solid rgba(255,255,255,.16);border-radius:18px;padding:40px 44px;text-align:center}}
.quote-box .q-big{{font-size:40px;font-weight:800;line-height:1.3;color:#fff}}
.quote-box .q-sub{{margin-top:16px;font-size:30px;font-weight:600;color:var(--lime)}}

/* Charts */
.bstage{{position:absolute;left:95px;right:90px;top:510px;height:780px;border-left:3px solid rgba(255,255,255,.5);border-bottom:4px solid #fff}}
.gline{{position:absolute;left:0;right:0;border-top:2px dashed rgba(255,255,255,.16)}}
.gline span{{position:absolute;left:-78px;top:-16px;font-size:26px;font-weight:700;color:var(--mut)}}
.gline.danger{{border-top:3px dashed var(--red)}}
.gline.danger span{{color:#FF6B6B}}
.gline.danger em{{position:absolute;right:10px;top:-42px;font-style:normal;font-size:26px;font-weight:900;color:#FF6B6B;background:rgba(14,17,20,.88);padding:4px 12px;border-radius:6px}}
.bcol{{position:absolute;bottom:0;width:280px;display:flex;flex-direction:column;align-items:center}}
.bval{{font-weight:900;font-size:58px;margin-bottom:16px}}
.brect{{width:170px;border-radius:10px 10px 0 0}}
.brect.c-light{{background:#fff}}.brect.c-accent{{background:var(--lime)}}.brect.c-red{{background:var(--red)}}
.brect.gradient-bars.c-light{{background:linear-gradient(180deg,#fff,rgba(255,255,255,.45))}}
.brect.gradient-bars.c-accent{{background:linear-gradient(180deg,var(--lime),rgba(203,247,62,.35))}}
.brect.gradient-bars.c-red{{background:linear-gradient(180deg,#FF4D5A,var(--red))}}
.brect.striped-bars.c-light{{background:repeating-linear-gradient(45deg,#fff 0 12px,#d4d4d8 12px 24px)}}
.brect.striped-bars.c-accent{{background:repeating-linear-gradient(45deg,var(--lime) 0 12px,rgba(203,247,62,.55) 12px 24px)}}
.brect.striped-bars.c-red{{background:repeating-linear-gradient(45deg,#FF4D5A 0 12px,var(--red) 12px 24px)}}
.blbl{{position:absolute;bottom:-68px;font-weight:800;font-size:34px;white-space:nowrap}}

/* Verdict Cards */
.verdict-wrap{{position:absolute;left:60px;right:60px;top:500px;display:flex;flex-direction:column;gap:40px}}
.verdict-card{{background:rgba(255,255,255,.07);border:1.5px solid rgba(255,255,255,.18);border-top:8px solid var(--lime);border-radius:20px;padding:42px 44px}}
.verdict-card.bad{{border-top-color:var(--red);background:rgba(197,32,43,.11)}}
.verdict-card .vt{{font-size:38px;font-weight:900;color:var(--lime);margin-bottom:14px}}
.verdict-card.bad .vt{{color:#FF6B6B}}
.verdict-card .vd{{font-size:35px;font-weight:600;line-height:1.35;color:#fff}}

/* Captions */
#caps{{position:absolute;left:60px;right:60px;bottom:220px;height:210px;display:flex;align-items:center;justify-content:center}}
.cap{{position:absolute;left:0;right:0;text-align:center;font-weight:800;font-size:46px;line-height:1.25;color:#fff;text-shadow:0 4px 16px rgba(0,0,0,.95);opacity:0}}
.cap .w{{display:inline-block;margin:0 .18em}}
</style></head><body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
  <div id="sat" class="clip" data-start="0" data-duration="{total}" data-track-index="0"></div>
  <div id="dim" class="clip" data-start="0" data-duration="{total}" data-track-index="1"></div>
{beats_html}
  <div id="caps" class="clip" data-start="0" data-duration="{total}" data-track-index="7"></div>
  <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total}" data-track-index="9" data-volume="1"></audio>
{sfx_html}
</div>
<script>
const CAPS={caps_json};
const BEATS={beats_meta};
const tl=gsap.timeline({{paused:true}});
tl.to('#sat',{{scale:1.15,x:-40,y:-60,duration:{total},ease:'none'}},0);
BEATS.forEach(([id,st,dur])=>{{
  tl.from(`${{id}} .sec-tag`,{{opacity:0,y:-20,duration:0.35}},st+0.05);
  tl.from(`${{id}} .hint, ${{id}} .hero, ${{id}} .ttl, ${{id}} .metric-big`,{{opacity:0,y:32,duration:0.5,stagger:0.18}},st+0.2);
  tl.from(`${{id}} .stat-pill, ${{id}} .vs-card, ${{id}} .data-card, ${{id}} .news, ${{id}} .quote-box, ${{id}} .verdict-card`,{{opacity:0,y:38,duration:0.5,stagger:1.05}},st+0.45);
  tl.from(`${{id}} .brect`,{{scaleY:0,transformOrigin:'50% 100%',duration:0.9,stagger:0.5,ease:'power3.out'}},st+0.55);
  tl.from(`${{id}} .pin`,{{scale:0,opacity:0,duration:0.45,stagger:0.35,ease:'back.out(2)'}},st+0.6);
  tl.to(`${{id}} .photo-box img`,{{scale:1.09,duration:dur,ease:'none'}},st);
}});
const capsEl=document.getElementById('caps');
CAPS.forEach(([a,b,txt])=>{{
  const d=document.createElement('div');d.className='cap';
  d.innerHTML=txt.split(' ').map(w=>`<span class="w">${{w}}</span>`).join('');
  capsEl.appendChild(d);
  tl.set(d,{{opacity:1}},a).set(d,{{opacity:0}},b);
  const ws=d.querySelectorAll('.w'),step=(b-a)/ws.length;
  ws.forEach((w,j)=>{{
    const t0=a+j*step;
    tl.to(w,{{color:'var(--lime)',scale:1.15,duration:0.08}},t0).to(w,{{color:'#fff',scale:1,duration:0.1}},t0+step*0.85);
  }});
}});
window.__timelines=window.__timelines||{{}};window.__timelines['root']=tl;
</script></body></html>
"""
    out = os.path.join(proj, "index.html")
    open(out, "w", encoding="utf-8").write(html_doc)
    print(
        f"Đã biên dịch Gym Business v3: {out} | Theme={shell['theme']} | BG={shell['bg_style']} | "
        f"Chrome={shell['chrome']} | Table={shell['table_style']} | Chart={shell['chart_style']} | "
        f"Beats={len(beats)} | Duration={total}s"
    )


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    p_plan = sp.add_parser("plan")
    p_plan.add_argument("--intents", default="hook,hook,table,press,chart,press,chart,map,press,outro")
    p_plan.add_argument("--seed", default="gym")
    p_plan.add_argument("--json", action="store_true")
    p_plan.set_defaults(fn=cmd_plan)

    p_remix = sp.add_parser("remix")
    p_remix.add_argument("project")
    p_remix.add_argument("--seed", default="")
    p_remix.set_defaults(fn=cmd_remix)

    p_build = sp.add_parser("build")
    p_build.add_argument("project")
    p_build.set_defaults(fn=cmd_build)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
