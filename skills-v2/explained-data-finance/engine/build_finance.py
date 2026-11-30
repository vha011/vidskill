#!/usr/bin/env python3
"""explained-data-finance v2 — Engine Data-Driven 9:16 (1080x1920) chống lặp 100+ video.

Tính năng:
  - 6 bảng màu (themes) × 4 texture × 4 chrome × 12 layout beat dọc
  - Kho Asset 3D Isometric SVG (3d-gold-coins, 3d-rocket, 3d-factory, 3d-vault, 3d-chart-up, 3d-globe)
  - Hỗ trợ ảnh thật (Ken Burns), biểu đồ cột 3D, biểu đồ đường gradient, thẻ báo đóng mộc, Bento metrics
  - Tự động gắn phụ đề Karaoke Word-by-Word từ assets/timing.json + mix.wav

Lệnh:
  python build_finance.py plan --intents hook,compare,doc,chart,outro --seed <slug> [--json]
  python build_finance.py build <thư-mục-dự-án>
  python build_finance.py list
"""
import argparse
import hashlib
import html
import json
import os
import random
import re
import sys

THEMES = {
    "emerald-terminal": {
        "desc": "Nền tối #080F0D + Lime #ADF400 + Vàng #FEC73C (chuẩn Finance)",
        "bg": "#080F0D", "bg2": "#0f201b", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)",
        "accent": "#ADF400", "accent2": "#FEC73C", "neg": "#E70A23", "card": "#FFFFFF", "card_ink": "#111111",
    },
    "obsidian-gold": {
        "desc": "Đen Obsidian + Vàng kim #FACC15 + Xanh băng #38BDF8",
        "bg": "#0A0A0F", "bg2": "#181826", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)",
        "accent": "#FACC15", "accent2": "#38BDF8", "neg": "#EF4444", "card": "#FAF8F2", "card_ink": "#111111",
    },
    "midnight-bloomberg": {
        "desc": "Xanh đêm Bloomberg + Xanh điện #3B82F6 + Ngọc #10B981",
        "bg": "#070D19", "bg2": "#0F1D36", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)",
        "accent": "#10B981", "accent2": "#3B82F6", "neg": "#F97316", "card": "#FFFFFF", "card_ink": "#0F172A",
    },
    "carbon-crimson": {
        "desc": "Than chì + Đỏ chứng khoán #F43F5E + Kem #FEF3C7",
        "bg": "#110D0E", "bg2": "#241418", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)",
        "accent": "#FEF08A", "accent2": "#14B8A6", "neg": "#F43F5E", "card": "#FFFDF7", "card_ink": "#18181B",
    },
    "slate-quant": {
        "desc": "Xám lượng tử + Tím #A78BFA + Lime #84CC16",
        "bg": "#0C1118", "bg2": "#1A2234", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)",
        "accent": "#84CC16", "accent2": "#A78BFA", "neg": "#F59E0B", "card": "#FFFFFF", "card_ink": "#111827",
    },
    "paper-wsj": {
        "desc": "Nền giấy báo tài chính sáng #F2EDE4 + Mực đen + Xanh lá đậm",
        "bg": "#F2EDE4", "bg2": "#E5DEC9", "ink": "#141210", "mut": "rgba(20,18,16,.68)",
        "accent": "#15803D", "accent2": "#D97706", "neg": "#DC2626", "card": "#FFFFFF", "card_ink": "#111111",
    },
}

TEXTURES = ["radial-grid", "ticker-lines", "dot-matrix", "blueprint-mesh"]
CHROMES = ["ticker-strip", "terminal-hud", "editorial-rule", "minimal-pill"]

LAYOUTS = {
    "hook.photo-kpi": {"intent": "hook", "geom": "photo-hero"},
    "hook.3d-vault": {"intent": "hook", "geom": "3d-hero"},
    "chart.3d-bars": {"intent": "compare", "geom": "3d-bars"},
    "compare.duel-cards": {"intent": "compare", "geom": "duel-cards"},
    "doc.press-clipping": {"intent": "doc", "geom": "paper-stamp"},
    "stat.3d-stack": {"intent": "stat", "geom": "3d-stack"},
    "chart.candlestick-area": {"intent": "chart", "geom": "line-area"},
    "chart.donut-split": {"intent": "chart", "geom": "donut-split"},
    "flow.capital-chain": {"intent": "flow", "geom": "flow-3"},
    "list.bento-metrics": {"intent": "list", "geom": "bento-3"},
    "outro.verdict-3d": {"intent": "outro", "geom": "verdict-3d"},
    "outro.photo-takeaway": {"intent": "outro", "geom": "photo-verdict"},
}

ASSETS_3D = {
    "3d-gold-coins": """<svg viewBox="0 0 220 220" width="220" height="220">
      <defs><linearGradient id="gCoin" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#FEF08A"/><stop offset="55%" stop-color="#F59E0B"/><stop offset="100%" stop-color="#B45309"/></linearGradient></defs>
      <g transform="translate(110,165)">
        <ellipse cx="0" cy="0" rx="76" ry="26" fill="#92400E" stroke="#111" stroke-width="4"/>
        <path d="M-76,0 v-24 a76,26 0 0,0 152,0 v24 a76,26 0 0,1 -152,0 z" fill="#D97706" stroke="#111" stroke-width="4"/>
        <ellipse cx="0" cy="-24" rx="76" ry="26" fill="url(#gCoin)" stroke="#111" stroke-width="4"/>
        <path d="M-66,-28 v-24 a66,22 0 0,0 132,0 v24 a66,22 0 0,1 -132,0 z" fill="#D97706" stroke="#111" stroke-width="4"/>
        <ellipse cx="0" cy="-52" rx="66" ry="22" fill="url(#gCoin)" stroke="#111" stroke-width="4"/>
        <path d="M-56,-56 v-24 a56,19 0 0,0 112,0 v24 a56,19 0 0,1 -112,0 z" fill="#F59E0B" stroke="#111" stroke-width="4"/>
        <ellipse cx="0" cy="-80" rx="56" ry="19" fill="#FEF08A" stroke="#111" stroke-width="4"/>
        <text x="0" y="-73" text-anchor="middle" font-size="26" font-weight="900" fill="#92400E">$</text>
      </g></svg>""",
    "3d-rocket": """<svg viewBox="0 0 220 220" width="220" height="220">
      <defs><linearGradient id="gHull" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#F8FAFC"/><stop offset="60%" stop-color="#CBD5E1"/><stop offset="100%" stop-color="#64748B"/></linearGradient></defs>
      <g transform="translate(110,115) rotate(22)">
        <ellipse cx="0" cy="76" rx="22" ry="38" fill="#F97316" opacity="0.85"/>
        <ellipse cx="0" cy="68" rx="12" ry="22" fill="#FEF08A"/>
        <path d="M-28,45 L-56,74 L-24,62 Z" fill="#EF4444" stroke="#111" stroke-width="4"/>
        <path d="M28,45 L56,74 L24,62 Z" fill="#EF4444" stroke="#111" stroke-width="4"/>
        <path d="M-28,55 L-28,-35 C-28,-75 0,-96 0,-96 C0,-96 28,-75 28,-35 L28,55 Z" fill="url(#gHull)" stroke="#111" stroke-width="4"/>
        <path d="M-26,-38 C-26,-70 0,-96 0,-96 C0,-96 26,-70 26,-38 Z" fill="#EF4444" stroke="#111" stroke-width="4"/>
        <circle cx="0" cy="-6" r="15" fill="#38BDF8" stroke="#111" stroke-width="4"/>
      </g></svg>""",
    "3d-factory": """<svg viewBox="0 0 220 220" width="220" height="220">
      <g transform="translate(110,130)">
        <polygon points="-78,10 0,-30 78,10 0,50" fill="#334155" stroke="#111" stroke-width="4"/>
        <polygon points="-78,10 0,50 0,78 -78,38" fill="#1E293B" stroke="#111" stroke-width="4"/>
        <polygon points="78,10 0,50 0,78 78,38" fill="#475569" stroke="#111" stroke-width="4"/>
        <polygon points="-58,-4 0,-34 0,-2 -58,28" fill="#94A3B8" stroke="#111" stroke-width="3"/>
        <polygon points="0,-34 58,-4 58,28 0,-2" fill="#CBD5E1" stroke="#111" stroke-width="3"/>
        <rect x="-44" y="-74" width="20" height="58" rx="4" fill="#64748B" stroke="#111" stroke-width="4"/>
        <rect x="-8" y="-86" width="20" height="66" rx="4" fill="#94A3B8" stroke="#111" stroke-width="4"/>
        <circle cx="-34" cy="-94" r="10" fill="#E2E8F0" opacity="0.7"/>
        <circle cx="4" cy="-106" r="13" fill="#E2E8F0" opacity="0.6"/>
      </g></svg>""",
    "3d-vault": """<svg viewBox="0 0 220 220" width="220" height="220">
      <g transform="translate(110,115)">
        <polygon points="0,-72 74,-34 0,4 -74,-34" fill="#94A3B8" stroke="#111" stroke-width="4"/>
        <polygon points="-74,-34 0,4 0,78 -74,40" fill="#334155" stroke="#111" stroke-width="4"/>
        <polygon points="74,-34 0,4 0,78 74,40" fill="#475569" stroke="#111" stroke-width="4"/>
        <circle cx="38" cy="22" r="22" fill="#FACC15" stroke="#111" stroke-width="4"/>
        <circle cx="38" cy="22" r="8" fill="#111"/>
      </g></svg>""",
    "3d-chart-up": """<svg viewBox="0 0 220 220" width="220" height="220">
      <g transform="translate(110,140)">
        <polygon points="-66,30 -36,30 -36,-10 -66,-10" fill="#38BDF8" stroke="#111" stroke-width="4"/>
        <polygon points="-20,30 10,30 10,-38 -20,-38" fill="#10B981" stroke="#111" stroke-width="4"/>
        <polygon points="26,30 56,30 56,-72 26,-72" fill="#ADF400" stroke="#111" stroke-width="4"/>
        <path d="M-74,-28 L-10,-62 L56,-104" fill="none" stroke="#FACC15" stroke-width="8" stroke-linecap="round"/>
        <polygon points="56,-104 34,-104 52,-82" fill="#FACC15"/>
      </g></svg>""",
    "3d-globe": """<svg viewBox="0 0 220 220" width="220" height="220">
      <defs><radialGradient id="gGlobe" cx="35%" cy="35%" r="65%"><stop offset="0%" stop-color="#60A5FA"/><stop offset="60%" stop-color="#2563EB"/><stop offset="100%" stop-color="#1E3A8A"/></radialGradient></defs>
      <g transform="translate(110,110)">
        <circle cx="0" cy="0" r="68" fill="url(#gGlobe)" stroke="#111" stroke-width="4"/>
        <ellipse cx="0" cy="0" rx="68" ry="24" fill="none" stroke="#93C5FD" stroke-width="3" opacity="0.65"/>
        <ellipse cx="0" cy="0" rx="28" ry="68" fill="none" stroke="#93C5FD" stroke-width="3" opacity="0.65"/>
        <ellipse cx="0" cy="0" rx="88" ry="26" fill="none" stroke="#FACC15" stroke-width="5" stroke-dasharray="10 8" transform="rotate(-22)"/>
      </g></svg>""",
}


def esc(s):
    return html.escape(str(s or ""), quote=True)


def render_3d_icon(name):
    return ASSETS_3D.get(name or "3d-chart-up", ASSETS_3D["3d-chart-up"])


def scan_history(projects_dir):
    used_themes, used_layouts = {}, {}
    if not os.path.isdir(projects_dir):
        return used_themes, used_layouts
    for name in os.listdir(projects_dir):
        sb = os.path.join(projects_dir, name, "storyboard.json")
        if not os.path.isfile(sb):
            continue
        try:
            d = json.load(open(sb, encoding="utf-8"))
        except Exception:
            continue
        if d.get("preset") != "explained-data-finance":
            continue
        th = d.get("theme")
        if th:
            used_themes[th] = used_themes.get(th, 0) + 1
        for b in d.get("beats", []):
            ly = b.get("layout")
            if ly:
                used_layouts[ly] = used_layouts.get(ly, 0) + 1
    return used_themes, used_layouts


def cmd_plan(args):
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    projects_dir = os.path.join(root, "herk-edit-kit", "video-projects")
    used_themes, used_layouts = scan_history(projects_dir)
    rng = random.Random(int(hashlib.md5((args.seed or "finance").encode()).hexdigest()[:8], 16))

    themes_sorted = sorted(THEMES.keys(), key=lambda k: (used_themes.get(k, 0), rng.random()))
    theme = themes_sorted[0]
    texture = rng.choice(TEXTURES)
    chrome = rng.choice(CHROMES)

    intents = [x.strip() for x in args.intents.split(",") if x.strip()]
    plan_beats = []
    prev_geom = None
    for i, intent in enumerate(intents):
        cands = [k for k, v in LAYOUTS.items() if v["intent"] == intent and v["geom"] != prev_geom]
        if not cands:
            cands = [k for k, v in LAYOUTS.items() if v["intent"] == intent] or list(LAYOUTS.keys())
        cands.sort(key=lambda k: (used_layouts.get(k, 0), rng.random()))
        chosen = cands[0]
        used_layouts[chosen] = used_layouts.get(chosen, 0) + 1
        prev_geom = LAYOUTS[chosen]["geom"]
        plan_beats.append({"beat": f"b{i+1}", "intent": intent, "layout": chosen, "geom": prev_geom})

    out = {"preset": "explained-data-finance", "theme": theme, "texture": texture, "chrome": chrome, "beats": plan_beats}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"Theme: {theme} | Texture: {texture} | Chrome: {chrome}")
        for b in plan_beats:
            print(f"  {b['beat']} [{b['intent']:8s}] -> {b['layout']} ({b['geom']})")


def build_beat_html(idx, b):
    ly = b["layout"]
    bid = f"b{idx}"
    start, dur = b["start"], b["duration"]
    photo = b.get("photo", "")
    icon = b.get("icon3d", "3d-chart-up")

    if ly == "hook.photo-kpi":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="photo-hero"><img src="{esc(photo)}" alt=""><div class="photo-scrim"></div></div>
    <div class="kpi-pill">{esc(b.get("kicker", "PHÂN TÍCH TÀI CHÍNH"))}</div>
    <div class="hero">{esc(b.get("headline", ""))}<small>{esc(b.get("subtitle", ""))}</small></div>
    <div class="icon3d-float" style="right:70px;top:980px">{render_3d_icon(icon)}</div>
  </div>"""

    if ly == "hook.3d-vault":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="icon3d-center">{render_3d_icon(icon)}</div>
    <div class="hero" style="top:720px">{esc(b.get("headline", ""))}<small>{esc(b.get("subtitle", ""))}</small></div>
  </div>"""

    if ly == "chart.3d-bars":
        bars = b.get("bars", [])
        cols = []
        max_v = max([abs(float(x.get("value", 1))) for x in bars] + [1])
        for j, bar in enumerate(bars[:2]):
            val = float(bar.get("value", 0))
            h = max(28, int(460 * abs(val) / max_v))
            tone = "neg" if bar.get("tone") == "neg" else "accent"
            cols.append(f"""
      <div class="bar3d-col" style="left:{150 + j*460}px">
        <div class="bar3d-val {tone}">{esc(bar.get("display", str(val)))}</div>
        <div class="bar3d-box {tone}" style="height:{h}px"><div class="bar3d-top"></div><div class="bar3d-side"></div></div>
        <div class="bar3d-lbl">{esc(bar.get("label", ""))}</div>
      </div>""")
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="title">{esc(b.get("headline", ""))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="bar3d-stage">{''.join(cols)}</div>
    <div class="icon3d-corner">{render_3d_icon(icon)}</div>
    <div class="unit-note">{esc(b.get("source", ""))}</div>
  </div>"""

    if ly == "compare.duel-cards":
        left, right = b.get("left", {}), b.get("right", {})
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="title">{esc(b.get("headline", ""))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="duel-grid">
      <div class="duel-card left">
        <div class="duel-icon">{render_3d_icon(left.get("icon3d", "3d-gold-coins"))}</div>
        <div class="duel-tag">{esc(left.get("tag", ""))}</div>
        <div class="duel-val">{esc(left.get("value", ""))}</div>
        <div class="duel-desc">{esc(left.get("desc", ""))}</div>
      </div>
      <div class="duel-card right">
        <div class="duel-icon">{render_3d_icon(right.get("icon3d", "3d-rocket"))}</div>
        <div class="duel-tag">{esc(right.get("tag", ""))}</div>
        <div class="duel-val">{esc(right.get("value", ""))}</div>
        <div class="duel-desc">{esc(right.get("desc", ""))}</div>
      </div>
    </div>
  </div>"""

    if ly == "doc.press-clipping":
        img_tag = f'<div class="doc-photo"><img src="{esc(photo)}" alt=""></div>' if photo else ""
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="doc-card">
      <div class="doc-pub">{esc(b.get("pub", "HỒ SƠ TÀI CHÍNH"))}</div>
      <h3>{esc(b.get("headline", ""))}</h3>
      <p>{b.get("excerpt", "")}</p>
      {img_tag}
    </div>
    <div class="stamp">{esc(b.get("stamp", "XÁC NHẬN"))}</div>
  </div>"""

    if ly == "chart.candlestick-area":
        pts = b.get("points", [[0, 20], [0.5, 60], [1, 100]])
        L, R, T, B = 150, 960, 560, 1280
        max_y = max([p[1] for p in pts] + [1])
        coords = [(L + (R - L) * p[0], B - (B - T) * p[1] / max_y) for p in pts]
        d_line = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in coords)
        d_area = f"{d_line}L{coords[-1][0]:.1f} {B}L{coords[0][0]:.1f} {B}Z"
        lx, ly_p = coords[-1]
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="title">{esc(b.get("headline", ""))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <svg class="area-svg" viewBox="0 0 1080 1920">
      <defs><linearGradient id="ag{idx}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="var(--accent)" stop-opacity="0.45"/><stop offset="100%" stop-color="var(--accent)" stop-opacity="0.02"/></linearGradient></defs>
      <path d="M{L} {T-20}V{B}H{R}" class="axis"/>
      <path d="{d_area}" fill="url(#ag{idx})" class="area-fill"/>
      <path d="{d_line}" class="line area-line" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>
      <circle cx="{lx:.1f}" cy="{ly_p:.1f}" r="18" fill="var(--accent)" stroke="#fff" stroke-width="5" class="area-dot"/>
    </svg>
    <div class="note-box">{esc(b.get("note", ""))}</div>
  </div>"""

    if ly in ("outro.verdict-3d", "outro.photo-takeaway"):
        cards = b.get("cards", [])
        cards_html = "".join(
            f'<div class="verdict-card {"neg" if c.get("tone")=="neg" else "accent"}"><div class="v-icon">{render_3d_icon(c.get("icon3d", "3d-gold-coins"))}</div><div><b>{esc(c.get("title",""))}</b><span>{esc(c.get("desc",""))}</span></div></div>'
            for c in cards[:2]
        )
        bg_photo = f'<div class="photo-hero"><img src="{esc(photo)}" alt=""><div class="photo-scrim"></div></div>' if photo else ""
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    {bg_photo}
    <div class="title" style="top:250px">{esc(b.get("headline", "KẾT LUẬN"))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="verdict-stack">{cards_html}</div>
  </div>"""

    # Fallback: list.bento-metrics / stat.3d-stack / flow.capital-chain
    items = b.get("items", [])
    rows = "".join(
        f'<div class="bento-row"><div class="bento-ic">{render_3d_icon(it.get("icon3d", icon))}</div><div><b>{esc(it.get("title",""))}</b><span>{esc(it.get("desc",""))}</span></div></div>'
        for it in items[:3]
    )
    return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="title" style="top:260px">{esc(b.get("headline", ""))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="bento-list">{rows}</div>
  </div>"""


def cmd_build(args):
    proj = os.path.abspath(args.project)
    sb_path = os.path.join(proj, "storyboard.json")
    timing_path = os.path.join(proj, "assets", "timing.json")
    if not os.path.isfile(sb_path):
        sys.exit(f"Thiếu {sb_path}")
    sb = json.load(open(sb_path, encoding="utf-8"))
    timing = json.load(open(timing_path, encoding="utf-8")) if os.path.isfile(timing_path) else {"total": 30.0, "sentences": []}
    total = float(timing.get("total", 30.0))

    th = THEMES.get(sb.get("theme", "emerald-terminal"), THEMES["emerald-terminal"])
    chrome = sb.get("chrome", "ticker-strip")
    beats = sb.get("beats", [])

    # Compute start/duration from sentences or explicit duration
    t_cur = 0.0
    for i, b in enumerate(beats):
        if "start" not in b:
            b["start"] = round(t_cur, 3)
        if "duration" not in b:
            b["duration"] = round((total - t_cur) / max(1, len(beats) - i), 3)
        t_cur = b["start"] + b["duration"]
    if beats:
        beats[-1]["duration"] = round(max(1.0, total - beats[-1]["start"]), 3)

    beats_html = "\n".join(build_beat_html(i + 1, b) for i, b in enumerate(beats))
    caps_json = json.dumps([[s["start"], s["end"], s["text"]] for s in timing.get("sentences", [])], ensure_ascii=False)

    # GSAP animations per beat (zero static segments > 3s!)
    anim_js = [f"tl.to('#bg',{{scale:1.1,duration:{total},ease:'none'}},0);"]
    for i, b in enumerate(beats):
        bid = f"#b{i+1}"
        st = b["start"]
        dur = b["duration"]
        anim_js.append(f"tl.to('{bid} .photo-hero img',{{scale:1.1,duration:{dur},ease:'none'}},{st});")
        anim_js.append(f"tl.from('{bid} .title, {bid} .hero, {bid} .kpi-pill',{{opacity:0,y:35,duration:0.5,stagger:0.18,ease:'power3.out'}},{st+0.15});")
        anim_js.append(f"tl.from('{bid} .bar3d-box',{{scaleY:0,transformOrigin:'50% 100%',duration:0.85,stagger:0.45,ease:'back.out(1.3)'}},{st+0.5});")
        anim_js.append(f"tl.from('{bid} .bar3d-val, {bid} .bar3d-lbl, {bid} .unit-note',{{opacity:0,y:16,duration:0.4,stagger:0.2}},{st+1.0});")
        anim_js.append(f"tl.from('{bid} .duel-card, {bid} .verdict-card, {bid} .bento-row',{{opacity:0,x:-40,duration:0.5,stagger:0.45,ease:'power3.out'}},{st+0.4});")
        anim_js.append(f"tl.from('{bid} .doc-card',{{opacity:0,y:90,rotation:-5,duration:0.55,ease:'power3.out'}},{st+0.2});")
        anim_js.append(f"tl.from('{bid} .stamp',{{opacity:0,scale:2.2,duration:0.25,ease:'power4.in'}},{st+2.2});")
        anim_js.append(f"tl.to('{bid} .area-line',{{strokeDashoffset:0,duration:2.6,ease:'power1.inOut'}},{st+0.5});")
        anim_js.append(f"tl.from('{bid} .area-dot, {bid} .note-box',{{opacity:0,scale:0.7,duration:0.4}},{st+2.8});")
        anim_js.append(f"tl.from('{bid} .icon3d-float, {bid} .icon3d-center, {bid} .icon3d-corner',{{opacity:0,scale:0.6,y:25,duration:0.55,ease:'back.out(1.6)'}},{st+0.6});")
        if dur > 4.0:
            anim_js.append(f"tl.to('{bid} .icon3d-float, {bid} .icon3d-center, {bid} .icon3d-corner, {bid} .duel-icon, {bid} .v-icon',{{y:-12,duration:1.6,yoyo:true,repeat:1,ease:'sine.inOut'}},{st+2.2});")

    chrome_html = f'<div id="chrome" class="clip chrome-{esc(chrome)}" data-start="0" data-duration="{total}" data-track-index="6"><span>{esc(sb.get("ticker", "FINANCE TERMINAL · LIVE DATA"))}</span><b>{esc(sb.get("badge", "2026"))}</b></div>'

    html_doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>{esc(sb.get("title", "Data Finance v2"))}</title>
<script src="assets/gsap.min.js"></script>
<style>
@font-face{{font-family:"Inter";font-weight:400 900;src:url(assets/fonts/Inter.ttf)}}
:root{{--bg:{th['bg']};--bg2:{th['bg2']};--ink:{th['ink']};--mut:{th['mut']};--accent:{th['accent']};--accent2:{th['accent2']};--neg:{th['neg']};--card:{th['card']};--card-ink:{th['card_ink']}}}
*{{box-sizing:border-box}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000;font-family:"Inter",Arial,sans-serif;color:var(--ink)}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--bg)}}
#bg{{position:absolute;inset:-60px;background:radial-gradient(ellipse at 70% 25%,var(--bg2) 0,transparent 60%),linear-gradient(rgba(255,255,255,.04) 2px,transparent 2px) 0 0/72px 72px,linear-gradient(90deg,rgba(255,255,255,.04) 2px,transparent 2px) 0 0/72px 72px,var(--bg)}}
#chrome{{position:absolute;left:60px;right:60px;top:90px;height:68px;display:flex;justify-content:space-between;align-items:center;padding:0 26px;border:2px solid rgba(255,255,255,.18);background:rgba(0,0,0,.45);border-radius:14px;font-size:26px;font-weight:800;letter-spacing:1.2px}}
#chrome b{{color:var(--accent)}}
.beat{{position:absolute;inset:0}}
.photo-hero{{position:absolute;inset:0;overflow:hidden}}
.photo-hero img{{width:100%;height:100%;object-fit:cover;opacity:.36}}
.photo-scrim{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(8,15,13,.85) 0%,rgba(8,15,13,.35) 45%,rgba(8,15,13,.92) 100%)}}
.kpi-pill{{position:absolute;left:180px;right:180px;top:310px;text-align:center;padding:14px 28px;border:3px solid var(--accent);border-radius:50px;font-weight:800;font-size:32px;color:var(--accent);background:rgba(0,0,0,.5)}}
.hero{{position:absolute;left:60px;right:60px;top:450px;text-align:center;font-weight:900;font-size:108px;line-height:1.15;text-shadow:0 10px 30px rgba(0,0,0,.7)}}
.hero small{{display:block;font-size:48px;font-weight:800;color:var(--accent);margin-top:28px;line-height:1.25}}
.title{{position:absolute;left:60px;right:60px;top:240px;text-align:center;font-weight:800;font-size:56px;line-height:1.18}}
.sub{{display:block;margin-top:14px;font-weight:500;font-style:italic;font-size:32px;color:var(--mut);line-height:1.25}}
.icon3d-float{{position:absolute;width:240px;height:240px}}
.icon3d-center{{position:absolute;left:420px;top:360px;width:240px;height:240px}}
.icon3d-corner{{position:absolute;right:80px;top:480px;width:210px;height:210px}}
.bar3d-stage{{position:absolute;left:80px;right:80px;top:480px;height:780px;border-bottom:4px solid rgba(255,255,255,.55)}}
.bar3d-col{{position:absolute;bottom:0;width:240px;display:flex;flex-direction:column;align-items:center}}
.bar3d-val{{font-weight:900;font-size:64px;margin-bottom:20px}}
.bar3d-val.accent{{color:var(--accent)}}.bar3d-val.neg{{color:var(--neg)}}
.bar3d-box{{position:relative;width:180px;border-radius:6px 6px 0 0}}
.bar3d-box.accent{{background:linear-gradient(135deg,var(--accent),var(--accent2));box-shadow:18px -10px 0 rgba(0,0,0,.35)}}
.bar3d-box.neg{{background:linear-gradient(135deg,var(--neg),#991B1B);box-shadow:18px -10px 0 rgba(0,0,0,.35)}}
.bar3d-lbl{{position:absolute;bottom:-78px;background:var(--card);color:var(--card-ink);font-weight:800;font-size:30px;padding:8px 20px;border-radius:8px;white-space:nowrap}}
.unit-note{{position:absolute;left:80px;right:80px;top:1360px;text-align:center;font-size:28px;font-style:italic;color:var(--mut)}}
.duel-grid{{position:absolute;left:60px;right:60px;top:490px;display:flex;gap:28px}}
.duel-card{{flex:1;background:rgba(255,255,255,.06);border:3px solid rgba(255,255,255,.22);border-radius:24px;padding:30px 24px;text-align:center}}
.duel-card.left{{border-color:var(--accent)}}.duel-card.right{{border-color:var(--accent2)}}
.duel-icon{{width:160px;height:160px;margin:0 auto 12px}}.duel-icon svg{{width:160px;height:160px}}
.duel-tag{{font-size:28px;font-weight:800;color:var(--mut);letter-spacing:1.2px}}
.duel-val{{font-size:54px;font-weight:900;margin:10px 0;color:var(--accent)}}
.duel-card.right .duel-val{{color:var(--accent2)}}
.duel-desc{{font-size:28px;line-height:1.35;color:var(--ink)}}
.doc-card{{position:absolute;left:85px;right:85px;top:380px;background:var(--card);color:var(--card-ink);border-radius:12px;padding:38px 42px;box-shadow:0 30px 80px rgba(0,0,0,.6);transform:rotate(-1.5deg)}}
.doc-pub{{font-size:24px;font-weight:800;color:var(--neg);letter-spacing:1.5px;margin-bottom:10px}}
.doc-card h3{{margin:0 0 16px;font-size:44px;line-height:1.2;font-weight:900}}
.doc-card p{{margin:0;font-size:32px;line-height:1.45}}
.doc-card mark{{background:var(--accent);color:#111;padding:0 6px}}
.doc-photo{{margin-top:22px;width:100%;height:320px;border-radius:8px;overflow:hidden}}
.doc-photo img{{width:100%;height:100%;object-fit:cover}}
.stamp{{position:absolute;left:160px;right:160px;top:1160px;text-align:center;border:10px solid var(--neg);color:var(--neg);font-weight:900;font-size:74px;padding:8px 0;transform:rotate(-6deg);background:rgba(0,0,0,.55)}}
.area-svg{{position:absolute;inset:0;width:1080px;height:1920px}}
.axis{{stroke:var(--ink);stroke-width:3;fill:none;opacity:.8}}
.line{{fill:none;stroke:var(--accent);stroke-width:9;stroke-linecap:round;stroke-linejoin:round}}
.note-box{{position:absolute;left:140px;right:140px;top:520px;text-align:center;font-size:36px;font-weight:800;color:var(--accent2);background:rgba(0,0,0,.55);padding:16px 24px;border-radius:14px;border:2px solid var(--accent2)}}
.verdict-stack{{position:absolute;left:70px;right:70px;top:500px;display:flex;flex-direction:column;gap:30px}}
.verdict-card{{display:flex;align-items:center;gap:26px;background:rgba(12,18,16,.88);border:4px solid var(--accent);border-radius:26px;padding:28px 30px;box-shadow:0 20px 50px rgba(0,0,0,.55)}}
.verdict-card.neg{{border-color:var(--accent2)}}
.v-icon svg{{width:150px;height:150px}}
.verdict-card b{{display:block;font-size:44px;font-weight:900;color:var(--accent);margin-bottom:8px}}
.verdict-card.neg b{{color:var(--accent2)}}
.verdict-card span{{font-size:30px;line-height:1.35;color:#fff}}
.bento-list{{position:absolute;left:70px;right:70px;top:490px;display:flex;flex-direction:column;gap:26px}}
.bento-row{{display:flex;align-items:center;gap:24px;background:rgba(255,255,255,.07);border:2px solid rgba(255,255,255,.2);border-radius:22px;padding:24px 28px}}
.bento-ic svg{{width:120px;height:120px}}
.bento-row b{{display:block;font-size:38px;color:var(--accent);margin-bottom:6px}}
.bento-row span{{font-size:28px;line-height:1.35}}
#caps{{position:absolute;left:60px;right:60px;bottom:220px;height:200px;display:flex;align-items:center;justify-content:center}}
.cap{{position:absolute;left:0;right:0;text-align:center;font-weight:800;font-size:46px;line-height:1.25;color:#fff;text-shadow:0 4px 16px rgba(0,0,0,.95);opacity:0}}
.cap .w{{display:inline-block;margin:0 .14em}}
</style></head><body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
  <div id="bg" class="clip" data-start="0" data-duration="{total}" data-track-index="0"></div>
  {chrome_html}
  {beats_html}
  <div id="caps" class="clip" data-start="0" data-duration="{total}" data-track-index="7"></div>
  <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total}" data-track-index="9" data-volume="1"></audio>
</div>
<script>
const CAPS={caps_json};
const tl=gsap.timeline({{paused:true}});
{chr(10).join(anim_js)}
const capsEl=document.getElementById('caps');
CAPS.forEach(([a,b,txt])=>{{
  const d=document.createElement('div');d.className='cap';
  d.innerHTML=txt.split(' ').map(w=>`<span class="w">${{w}}</span>`).join('');
  capsEl.appendChild(d);
  tl.set(d,{{opacity:1}},a).set(d,{{opacity:0}},b);
  const ws=d.querySelectorAll('.w'),step=(b-a)/ws.length;
  ws.forEach((w,j)=>{{
    const t0=a+j*step;
    tl.to(w,{{color:'var(--accent)',scale:1.15,duration:0.08}},t0).to(w,{{color:'#fff',scale:1,duration:0.1}},t0+step*0.85);
  }});
}});
window.__timelines=window.__timelines||{{}};window.__timelines['root']=tl;
</script></body></html>
"""
    out_html = os.path.join(proj, "index.html")
    open(out_html, "w", encoding="utf-8").write(html_doc)
    print(f"Đã biên dịch Finance v2: {out_html} | Theme={sb.get('theme')} | Beats={len(beats)} | Duration={total}s")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    p_plan = sp.add_parser("plan")
    p_plan.add_argument("--intents", default="hook,compare,doc,chart,outro")
    p_plan.add_argument("--seed", default="finance")
    p_plan.add_argument("--json", action="store_true")
    p_plan.set_defaults(fn=cmd_plan)

    p_build = sp.add_parser("build")
    p_build.add_argument("project")
    p_build.set_defaults(fn=cmd_build)

    p_list = sp.add_parser("list")
    p_list.set_defaults(fn=lambda a: print("\n".join(f"{k:24s} intent={v['intent']:8s} geom={v['geom']}" for k, v in LAYOUTS.items())))

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
