#!/usr/bin/env python3
"""explained-data-finance v3 — Engine Data-Driven 9:16 (1080x1920) chống lặp 100+ video.

Tính năng v3:
  - 5 trục biến thiên vỏ: 12 bảng màu (9 tối + 3 sáng) × 6 texture × 5 chrome × 4 font_pack × 4 caption_style = 5.760 vỏ khác nhau
  - 16 layout beat dọc có hình học riêng biệt (KHÔNG fallback trùng lặp)
  - Sửa triệt để lỗi rớt chữ giá trị cột 3D (white-space: nowrap + auto-scale font) và lỗi icon che số
  - Tự động tính nhịp chuyển động liên tục theo thời lượng beat (0 đoạn đứng yên > 3,5s)
  - Lệnh `remix`: cùng 1 nội dung (storyboard.json) → tự động đổi vỏ & chuyển đổi chéo layout để tạo 100 video khác nhau từ cùng 1 prompt

Lệnh:
  python build_finance.py plan --intents hook,doc,compare,compare,chart,list,outro --seed <slug> [--json]
  python build_finance.py remix <storyboard.json> --seed <slug-moi> [--out <file>]
  python build_finance.py build <thư-mục-dự-án> [--theme ...] [--texture ...] [--chrome ...] [--font ...] [--caption ...]
  python build_finance.py list
  python build_finance.py themes
"""
import argparse
import copy
import hashlib
import html
import json
import math
import os
import random
import sys

THEMES = {
    # Dark themes (9)
    "emerald-terminal": {
        "desc": "Dark · Nền tối #080F0D + Lime #ADF400 + Vàng #FEC73C (chuẩn Finance)",
        "light": False,
        "bg": "#080F0D", "bg2": "#0f201b", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)",
        "accent": "#ADF400", "accent2": "#FEC73C", "neg": "#E70A23", "card": "#FFFFFF", "card_ink": "#111111",
    },
    "obsidian-gold": {
        "desc": "Dark · Đen Obsidian + Vàng kim #FACC15 + Xanh băng #38BDF8",
        "light": False,
        "bg": "#0A0A0F", "bg2": "#181826", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)",
        "accent": "#FACC15", "accent2": "#38BDF8", "neg": "#EF4444", "card": "#FAF8F2", "card_ink": "#111111",
    },
    "midnight-bloomberg": {
        "desc": "Dark · Xanh đêm Bloomberg + Ngọc #10B981 + Xanh điện #3B82F6",
        "light": False,
        "bg": "#070D19", "bg2": "#0F1D36", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.76)",
        "accent": "#10B981", "accent2": "#3B82F6", "neg": "#F97316", "card": "#FFFFFF", "card_ink": "#0F172A",
    },
    "carbon-crimson": {
        "desc": "Dark · Than chì + Vàng kem #FEF08A + Ngọc #14B8A6 + Đỏ #F43F5E",
        "light": False,
        "bg": "#110D0E", "bg2": "#241418", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)",
        "accent": "#FEF08A", "accent2": "#14B8A6", "neg": "#F43F5E", "card": "#FFFDF7", "card_ink": "#18181B",
    },
    "slate-quant": {
        "desc": "Dark · Xám lượng tử + Lime #84CC16 + Tím #A78BFA",
        "light": False,
        "bg": "#0C1118", "bg2": "#1A2234", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)",
        "accent": "#84CC16", "accent2": "#A78BFA", "neg": "#F59E0B", "card": "#FFFFFF", "card_ink": "#111827",
    },
    "cobalt-fintech": {
        "desc": "Dark · Xanh Cobalt #061224 + Cyan #22D3EE + San hô #FB7185",
        "light": False,
        "bg": "#061224", "bg2": "#0E294B", "ink": "#FFFFFF", "mut": "rgba(226,238,255,.76)",
        "accent": "#22D3EE", "accent2": "#FBBF24", "neg": "#FB7185", "card": "#F8FAFC", "card_ink": "#0F172A",
    },
    "forest-wealth": {
        "desc": "Dark · Rừng thẫm #071712 + Vàng champagne #EAB308 + Bạc hà #34D399",
        "light": False,
        "bg": "#071712", "bg2": "#123127", "ink": "#FFFFFF", "mut": "rgba(235,250,242,.74)",
        "accent": "#34D399", "accent2": "#EAB308", "neg": "#F87171", "card": "#FFFDF8", "card_ink": "#14261E",
    },
    "espresso-macro": {
        "desc": "Dark · Nâu cà phê #140F0D + Cam đồng #FB923C + Kem #FDE68A",
        "light": False,
        "bg": "#140F0D", "bg2": "#2A1E19", "ink": "#FFFBEB", "mut": "rgba(255,245,230,.74)",
        "accent": "#FDE68A", "accent2": "#FB923C", "neg": "#EF4444", "card": "#FFFDF9", "card_ink": "#1C1410",
    },
    "indigo-quant": {
        "desc": "Dark · Chàm sâu #0B0D24 + Ngọc #2DD4BF + Hồng #F472B6",
        "light": False,
        "bg": "#0B0D24", "bg2": "#1B1F4A", "ink": "#FFFFFF", "mut": "rgba(235,238,255,.74)",
        "accent": "#2DD4BF", "accent2": "#F472B6", "neg": "#FB7185", "card": "#FFFFFF", "card_ink": "#11132A",
    },
    # Light editorial themes (3)
    "paper-wsj": {
        "desc": "Light · Giấy báo WSJ #F2EDE4 + Mực đen + Xanh lá đậm #15803D",
        "light": True,
        "bg": "#F2EDE4", "bg2": "#E5DEC9", "ink": "#141210", "mut": "rgba(20,18,16,.72)",
        "accent": "#15803D", "accent2": "#D97706", "neg": "#DC2626", "card": "#FFFFFF", "card_ink": "#111111",
    },
    "ivory-economist": {
        "desc": "Light · Trắng ngà tạp chí #FAF7F0 + Đỏ Economist #DC2626 + Navy #1D4ED8",
        "light": True,
        "bg": "#FAF7F0", "bg2": "#EDE6D6", "ink": "#121212", "mut": "rgba(18,18,18,.72)",
        "accent": "#1D4ED8", "accent2": "#B45309", "neg": "#DC2626", "card": "#FFFFFF", "card_ink": "#111111",
    },
    "blueprint-ledger": {
        "desc": "Light · Giấy kỹ thuật #EDF3F8 + Xanh sâu #0369A1 + Cam #EA580C",
        "light": True,
        "bg": "#EDF3F8", "bg2": "#DCE7F2", "ink": "#0F172A", "mut": "rgba(15,23,42,.72)",
        "accent": "#0369A1", "accent2": "#0D9488", "neg": "#EA580C", "card": "#FFFFFF", "card_ink": "#0F172A",
    },
}

TEXTURES = [
    "radial-grid",
    "ticker-lines",
    "dot-matrix",
    "blueprint-mesh",
    "diagonal-stripes",
    "clean-glow",
]

CHROMES = [
    "terminal-hud",
    "ticker-strip",
    "editorial-rule",
    "minimal-pill",
    "ledger-tab",
]

FONT_PACKS = {
    "inter-terminal": {
        "desc": "Inter ExtraBold + IBM Plex Mono (sắc lạnh, tài chính)",
        "heading": '"Inter", Arial, sans-serif',
        "body": '"Inter", Arial, sans-serif',
        "mono": '"IBM Plex Mono", monospace',
        "h_tracking": "-0.5px",
    },
    "vietnam-modern": {
        "desc": "Be Vietnam Pro ExtraBold + IBM Plex Mono (hiện đại, Việt hóa chuẩn)",
        "heading": '"Be Vietnam Pro", "Inter", Arial, sans-serif',
        "body": '"Be Vietnam Pro", "Inter", Arial, sans-serif',
        "mono": '"IBM Plex Mono", monospace',
        "h_tracking": "-0.4px",
    },
    "condensed-press": {
        "desc": "Barlow Condensed ExtraBold + Inter + IBM Plex Mono (báo chí nổi bật)",
        "heading": '"Barlow Condensed", "Be Vietnam Pro", Arial, sans-serif',
        "body": '"Inter", Arial, sans-serif',
        "mono": '"IBM Plex Mono", monospace',
        "h_tracking": "0.8px",
    },
    "roboto-quant": {
        "desc": "Roboto Bold + IBM Plex Mono (báo cáo phân tích chuẩn)",
        "heading": '"Roboto", "Inter", Arial, sans-serif',
        "body": '"Roboto", "Inter", Arial, sans-serif',
        "mono": '"IBM Plex Mono", monospace',
        "h_tracking": "0px",
    },
}

CAPTION_STYLES = [
    "karaoke-clean",
    "karaoke-pill",
    "karaoke-highlight",
    "karaoke-underline",
]

LAYOUTS = {
    # hook (3)
    "hook.photo-kpi":        {"intent": "hook",    "geom": "photo-hero"},
    "hook.3d-vault":         {"intent": "hook",    "geom": "3d-hero"},
    "hook.split-card":       {"intent": "hook",    "geom": "split-photo"},
    # compare (3)
    "chart.3d-bars":         {"intent": "compare", "geom": "3d-bars"},
    "compare.duel-cards":    {"intent": "compare", "geom": "duel-cards"},
    "compare.vs-stack":      {"intent": "compare", "geom": "vs-stack"},
    # doc (2)
    "doc.press-clipping":    {"intent": "doc",     "geom": "paper-stamp"},
    "doc.quote-dossier":     {"intent": "doc",     "geom": "quote-card"},
    # chart (3)
    "chart.candlestick-area":{"intent": "chart",   "geom": "line-area"},
    "chart.donut-split":     {"intent": "chart",   "geom": "donut-split"},
    "chart.horizontal-bars": {"intent": "chart",   "geom": "h-bars"},
    # stat / flow / list (3)
    "stat.3d-stack":         {"intent": "stat",    "geom": "stat-hero-2"},
    "flow.capital-chain":    {"intent": "flow",    "geom": "flow-chain"},
    "list.bento-metrics":    {"intent": "list",    "geom": "bento-3"},
    # outro (2)
    "outro.verdict-3d":      {"intent": "outro",   "geom": "verdict-3d"},
    "outro.photo-takeaway":  {"intent": "outro",   "geom": "photo-verdict"},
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


def fit_bar_val_size(text):
    n = len(str(text or ""))
    if n <= 6:
        return 58
    if n <= 9:
        return 50
    if n <= 12:
        return 42
    return 36


def scan_history(projects_dir):
    used = {"theme": {}, "texture": {}, "chrome": {}, "font_pack": {}, "caption_style": {}, "layout": {}}
    if not os.path.isdir(projects_dir):
        return used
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
        for k in ("theme", "texture", "chrome", "font_pack", "caption_style"):
            v = d.get(k)
            if v:
                used[k][v] = used[k].get(v, 0) + 1
        for b in d.get("beats", []):
            ly = b.get("layout")
            if ly:
                used["layout"][ly] = used["layout"].get(ly, 0) + 1
    return used


def pick_least_used(pool, counts, rng, exclude=None):
    cands = [k for k in pool if k != exclude] or list(pool)
    cands.sort(key=lambda k: (counts.get(k, 0), rng.random()))
    return cands[0]


def cmd_plan(args):
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    projects_dir = os.path.join(root, "herk-edit-kit", "video-projects")
    used = scan_history(projects_dir)
    rng = random.Random(int(hashlib.md5((args.seed or "finance").encode()).hexdigest()[:8], 16))

    theme = pick_least_used(THEMES.keys(), used["theme"], rng)
    texture = pick_least_used(TEXTURES, used["texture"], rng)
    chrome = pick_least_used(CHROMES, used["chrome"], rng)
    font_pack = pick_least_used(FONT_PACKS.keys(), used["font_pack"], rng)
    caption_style = pick_least_used(CAPTION_STYLES, used["caption_style"], rng)

    intents = [x.strip() for x in args.intents.split(",") if x.strip()]
    plan_beats = []
    prev_geom = None
    for i, intent in enumerate(intents):
        cands = [k for k, v in LAYOUTS.items() if v["intent"] == intent and v["geom"] != prev_geom]
        if not cands:
            cands = [k for k, v in LAYOUTS.items() if v["intent"] == intent] or list(LAYOUTS.keys())
        cands.sort(key=lambda k: (used["layout"].get(k, 0), rng.random()))
        chosen = cands[0]
        used["layout"][chosen] = used["layout"].get(chosen, 0) + 1
        prev_geom = LAYOUTS[chosen]["geom"]
        plan_beats.append({"beat": f"b{i+1}", "intent": intent, "layout": chosen, "geom": prev_geom})

    out = {
        "preset": "explained-data-finance",
        "theme": theme,
        "texture": texture,
        "chrome": chrome,
        "font_pack": font_pack,
        "caption_style": caption_style,
        "beats": plan_beats,
    }
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"Theme: {theme} | Texture: {texture} | Chrome: {chrome} | Font: {font_pack} | Caption: {caption_style}")
        for b in plan_beats:
            print(f"  {b['beat']} [{b['intent']:8s}] -> {b['layout']} ({b['geom']})")


def adapt_beat_data(b, new_layout):
    """Chuyển đổi dữ liệu của beat sang layout mới cùng intent khi remix."""
    nb = copy.deepcopy(b)
    old_layout = b.get("layout", "")
    nb["layout"] = new_layout
    if old_layout == new_layout:
        return nb

    # compare: chart.3d-bars <-> compare.duel-cards <-> compare.vs-stack
    if new_layout in ("compare.duel-cards", "compare.vs-stack") and "left" not in nb and "bars" in nb:
        bars = nb["bars"]
        if len(bars) >= 2:
            nb["left"] = {
                "icon3d": "3d-vault" if bars[0].get("tone") == "neg" else "3d-gold-coins",
                "tag": bars[0].get("label", "TRƯỚC"),
                "value": bars[0].get("display", str(bars[0].get("value", ""))),
                "desc": nb.get("source", ""),
            }
            nb["right"] = {
                "icon3d": nb.get("icon3d", "3d-chart-up"),
                "tag": bars[1].get("label", "SAU"),
                "value": bars[1].get("display", str(bars[1].get("value", ""))),
                "desc": nb.get("subtitle", ""),
            }
    elif new_layout == "chart.3d-bars" and "bars" not in nb and "left" in nb and "right" in nb:
        def num_of(s, fallback):
            digits = "".join(ch for ch in str(s) if ch.isdigit() or ch == ".")
            try:
                return float(digits) if digits else fallback
            except Exception:
                return fallback
        lv = num_of(nb["left"].get("value", ""), 100)
        rv = num_of(nb["right"].get("value", ""), 10)
        nb["bars"] = [
            {"label": nb["left"].get("tag", "Mốc 1"), "value": max(lv, 1), "display": nb["left"].get("value", ""), "tone": "accent"},
            {"label": nb["right"].get("tag", "Mốc 2"), "value": max(rv, 0.05 * max(lv, 1)), "display": nb["right"].get("value", ""), "tone": "neg"},
        ]
        nb.setdefault("source", nb["right"].get("desc", ""))

    # chart: candlestick-area <-> horizontal-bars <-> donut-split
    if new_layout in ("chart.horizontal-bars", "chart.donut-split") and "bars" not in nb and "segments" not in nb:
        pts = nb.get("points", [])
        if pts:
            nb["bars"] = [
                {"label": f"Mốc {j+1}", "value": float(p[1]), "display": f"{p[1]:g}"}
                for j, p in enumerate(pts[:4])
            ]
            nb["segments"] = nb["bars"]

    # list / flow / stat share `items`
    if new_layout in ("stat.3d-stack", "flow.capital-chain", "list.bento-metrics") and "items" not in nb:
        nb["items"] = [
            {"icon3d": "3d-chart-up", "title": nb.get("headline", ""), "desc": nb.get("subtitle", "")}
        ]
    return nb


def cmd_remix(args):
    sb = json.load(open(args.storyboard, encoding="utf-8"))
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    projects_dir = args.kit or os.path.join(root, "herk-edit-kit", "video-projects")
    used = scan_history(projects_dir)
    rng = random.Random(int(hashlib.md5((args.seed or "remix").encode()).hexdigest()[:8], 16))

    out = copy.deepcopy(sb)
    out["theme"] = pick_least_used(THEMES.keys(), used["theme"], rng, exclude=sb.get("theme"))
    out["texture"] = pick_least_used(TEXTURES, used["texture"], rng, exclude=sb.get("texture"))
    out["chrome"] = pick_least_used(CHROMES, used["chrome"], rng, exclude=sb.get("chrome"))
    out["font_pack"] = pick_least_used(FONT_PACKS.keys(), used["font_pack"], rng, exclude=sb.get("font_pack"))
    out["caption_style"] = pick_least_used(CAPTION_STYLES, used["caption_style"], rng, exclude=sb.get("caption_style"))

    # Group intents that can cross-convert cleanly
    intent_groups = {
        "hook": ["hook.photo-kpi", "hook.3d-vault", "hook.split-card"],
        "compare": ["chart.3d-bars", "compare.duel-cards", "compare.vs-stack"],
        "doc": ["doc.press-clipping", "doc.quote-dossier"],
        "chart": ["chart.candlestick-area", "chart.donut-split", "chart.horizontal-bars"],
        "stat": ["stat.3d-stack", "list.bento-metrics", "flow.capital-chain"],
        "flow": ["flow.capital-chain", "list.bento-metrics", "stat.3d-stack"],
        "list": ["list.bento-metrics", "flow.capital-chain", "stat.3d-stack"],
        "outro": ["outro.verdict-3d", "outro.photo-takeaway"],
    }

    prev_geom = None
    new_beats = []
    for b in sb.get("beats", []):
        old_ly = b.get("layout", "list.bento-metrics")
        intent = LAYOUTS.get(old_ly, {}).get("intent", "list")
        pool = intent_groups.get(intent, [old_ly])
        # Avoid photo layouts if beat has no photo
        if not b.get("photo"):
            pool = [k for k in pool if "photo" not in k and k != "hook.split-card"] or pool
        cands = [k for k in pool if k != old_ly and LAYOUTS[k]["geom"] != prev_geom]
        if not cands:
            cands = [k for k in pool if LAYOUTS[k]["geom"] != prev_geom] or pool
        chosen = pick_least_used(cands, used["layout"], rng)
        used["layout"][chosen] = used["layout"].get(chosen, 0) + 1
        prev_geom = LAYOUTS[chosen]["geom"]
        new_beats.append(adapt_beat_data(b, chosen))

    out["beats"] = new_beats
    if args.out:
        open(args.out, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
        print(f"Đã remix -> {args.out} | Theme={out['theme']} | Texture={out['texture']} | Chrome={out['chrome']} | Font={out['font_pack']} | Caption={out['caption_style']}")
    else:
        print(json.dumps(out, ensure_ascii=False, indent=2))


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
    <div class="icon3d-float">{render_3d_icon(icon)}</div>
  </div>"""

    if ly == "hook.3d-vault":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="kpi-pill" style="top:250px">{esc(b.get("kicker", "PHÂN TÍCH TÀI CHÍNH"))}</div>
    <div class="icon3d-center">{render_3d_icon(icon)}</div>
    <div class="hero" style="top:720px">{esc(b.get("headline", ""))}<small>{esc(b.get("subtitle", ""))}</small></div>
  </div>"""

    if ly == "hook.split-card":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="split-photo-frame"><img src="{esc(photo)}" alt=""><div class="split-badge">{esc(b.get("kicker", "PHÂN TÍCH TÀI CHÍNH"))}</div></div>
    <div class="split-copy">
      <div class="split-hero">{esc(b.get("headline", ""))}</div>
      <div class="split-sub">{esc(b.get("subtitle", ""))}</div>
    </div>
    <div class="icon3d-float" style="right:76px;top:920px;left:auto;transform:none;width:150px;height:150px">{render_3d_icon(icon)}</div>
  </div>"""

    if ly == "chart.3d-bars":
        bars = b.get("bars", [])
        cols = []
        max_v = max([abs(float(x.get("value", 1))) for x in bars] + [1])
        for j, bar in enumerate(bars[:2]):
            val = float(bar.get("value", 0))
            h = max(36, int(390 * abs(val) / max_v))
            tone = "neg" if bar.get("tone") == "neg" else "accent"
            disp = str(bar.get("display", str(val)))
            fsize = fit_bar_val_size(disp)
            cols.append(f"""
      <div class="bar3d-col" style="left:{50 + j*440}px">
        <div class="bar3d-val {tone}" style="font-size:{fsize}px">{esc(disp)}</div>
        <div class="bar3d-box {tone}" style="height:{h}px"><div class="bar3d-top"></div><div class="bar3d-side"></div></div>
        <div class="bar3d-lbl">{esc(bar.get("label", ""))}</div>
      </div>""")
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="title">{esc(b.get("headline", ""))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="icon3d-badge">{render_3d_icon(icon)}</div>
    <div class="bar3d-stage">{''.join(cols)}</div>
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

    if ly == "compare.vs-stack":
        left, right = b.get("left", {}), b.get("right", {})
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="title">{esc(b.get("headline", ""))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="vs-wrap">
      <div class="vs-row top">
        <div class="vs-ic">{render_3d_icon(left.get("icon3d", "3d-gold-coins"))}</div>
        <div class="vs-body">
          <div class="duel-tag">{esc(left.get("tag", ""))}</div>
          <div class="vs-val accent">{esc(left.get("value", ""))}</div>
          <div class="vs-desc">{esc(left.get("desc", ""))}</div>
        </div>
      </div>
      <div class="vs-pill">VS</div>
      <div class="vs-row bot">
        <div class="vs-ic">{render_3d_icon(right.get("icon3d", "3d-vault"))}</div>
        <div class="vs-body">
          <div class="duel-tag">{esc(right.get("tag", ""))}</div>
          <div class="vs-val accent2">{esc(right.get("value", ""))}</div>
          <div class="vs-desc">{esc(right.get("desc", ""))}</div>
        </div>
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

    if ly == "doc.quote-dossier":
        img_tag = f'<div class="qd-photo"><img src="{esc(photo)}" alt=""></div>' if photo else ""
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="qd-wrap">
      <div class="qd-top">
        <span class="qd-pub">{esc(b.get("pub", "HỒ SƠ TÀI CHÍNH"))}</span>
        <span class="qd-stamp">{esc(b.get("stamp", "XÁC NHẬN"))}</span>
      </div>
      <h3 class="qd-title">{esc(b.get("headline", ""))}</h3>
      <div class="qd-quote">{b.get("excerpt", "")}</div>
      {img_tag}
    </div>
  </div>"""

    if ly == "chart.candlestick-area":
        pts = b.get("points", [[0, 20], [0.5, 60], [1, 100]])
        L, R, T, B = 150, 950, 620, 1280
        max_y = max([p[1] for p in pts] + [1])
        coords = [(L + (R - L) * p[0], B - (B - T) * p[1] / max_y) for p in pts]
        d_line = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in coords)
        d_area = f"{d_line}L{coords[-1][0]:.1f} {B}L{coords[0][0]:.1f} {B}Z"
        lx, ly_p = coords[-1]
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="title">{esc(b.get("headline", ""))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="note-box">{esc(b.get("note", ""))}</div>
    <svg class="area-svg" viewBox="0 0 1080 1920">
      <defs><linearGradient id="ag{idx}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="var(--accent)" stop-opacity="0.45"/><stop offset="100%" stop-color="var(--accent)" stop-opacity="0.02"/></linearGradient></defs>
      <path d="M{L} {T-20}V{B}H{R}" class="axis"/>
      <path d="{d_area}" fill="url(#ag{idx})" class="area-fill"/>
      <path d="{d_line}" class="line area-line" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>
      <circle cx="{lx:.1f}" cy="{ly_p:.1f}" r="18" fill="var(--accent)" stroke="#fff" stroke-width="5" class="area-dot"/>
    </svg>
  </div>"""

    if ly == "chart.donut-split":
        segs = b.get("segments") or b.get("bars") or [
            {"label": "Mục 1", "value": 65, "display": "65%"},
            {"label": "Mục 2", "value": 35, "display": "35%"},
        ]
        tot = sum(max(0.01, abs(float(s.get("value", 1)))) for s in segs) or 1.0
        r = 165
        circ = 2 * math.pi * r
        colors = ["var(--accent)", "var(--accent2)", "var(--neg)", "#94A3B8"]
        rings, legends = [], []
        offset = 0.0
        for j, s in enumerate(segs[:4]):
            frac = max(0.01, abs(float(s.get("value", 1)))) / tot
            dash = frac * circ
            col = colors[j % len(colors)]
            rings.append(
                f'<circle class="donut-ring" cx="220" cy="220" r="{r}" fill="none" stroke="{col}" stroke-width="52" '
                f'stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-dashoffset="{-offset:.1f}" transform="rotate(-90 220 220)"/>'
            )
            offset += dash
            legends.append(
                f'<div class="donut-leg"><span class="donut-dot" style="background:{col}"></span>'
                f'<b>{esc(s.get("label", ""))}</b><em>{esc(s.get("display", f"{int(frac*100)}%"))}</em></div>'
            )
        center_val = segs[-1].get("display", "") if segs else ""
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="title">{esc(b.get("headline", ""))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="donut-wrap">
      <svg class="donut-svg" viewBox="0 0 440 440" width="440" height="440">
        <circle cx="220" cy="220" r="{r}" fill="none" stroke="rgba(128,128,128,.22)" stroke-width="52"/>
        {''.join(rings)}
        <text x="220" y="232" text-anchor="middle" font-size="48" font-weight="900" fill="var(--ink)">{esc(center_val)}</text>
      </svg>
      <div class="donut-legs">{''.join(legends)}</div>
    </div>
    <div class="unit-note">{esc(b.get("note", b.get("source", "")))}</div>
  </div>"""

    if ly == "chart.horizontal-bars":
        bars = b.get("bars") or b.get("segments") or []
        max_v = max([abs(float(x.get("value", 1))) for x in bars] + [1])
        rows = []
        for j, bar in enumerate(bars[:4]):
            val = abs(float(bar.get("value", 0)))
            pct = max(12, int(100 * val / max_v))
            tone = "neg" if bar.get("tone") == "neg" else ("accent2" if j % 2 == 1 else "accent")
            rows.append(f"""
      <div class="hbar-row">
        <div class="hbar-head"><span>{esc(bar.get("label", ""))}</span><b class="{tone}">{esc(bar.get("display", str(val)))}</b></div>
        <div class="hbar-track"><div class="hbar-fill {tone}" style="width:{pct}%"></div></div>
      </div>""")
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="title">{esc(b.get("headline", ""))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="hbar-list">{''.join(rows)}</div>
    <div class="unit-note">{esc(b.get("note", b.get("source", "")))}</div>
  </div>"""

    if ly == "stat.3d-stack":
        items = b.get("items", [])
        top_it = items[0] if items else {"icon3d": icon, "title": "", "desc": ""}
        sub_its = items[1:3]
        sub_html = "".join(
            f'<div class="stat-sub-card"><div class="stat-sub-ic">{render_3d_icon(it.get("icon3d", icon))}</div><b>{esc(it.get("title",""))}</b><span>{esc(it.get("desc",""))}</span></div>'
            for it in sub_its
        )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="title">{esc(b.get("headline", ""))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="stat-grid">
      <div class="stat-big-card">
        <div class="stat-big-ic">{render_3d_icon(top_it.get("icon3d", icon))}</div>
        <div><b>{esc(top_it.get("title", ""))}</b><span>{esc(top_it.get("desc", ""))}</span></div>
      </div>
      <div class="stat-sub-row">{sub_html}</div>
    </div>
  </div>"""

    if ly == "flow.capital-chain":
        items = b.get("items", [])
        steps_html = []
        for j, it in enumerate(items[:3]):
            arrow = '<div class="flow-arrow">▼</div>' if j < min(len(items), 3) - 1 else ""
            steps_html.append(f"""
      <div class="flow-step">
        <div class="flow-badge">0{j+1}</div>
        <div class="flow-ic">{render_3d_icon(it.get("icon3d", icon))}</div>
        <div class="flow-copy"><b>{esc(it.get("title",""))}</b><span>{esc(it.get("desc",""))}</span></div>
      </div>{arrow}""")
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    <div class="title">{esc(b.get("headline", ""))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="flow-list">{''.join(steps_html)}</div>
  </div>"""

    if ly in ("outro.verdict-3d", "outro.photo-takeaway"):
        cards = b.get("cards", [])
        cards_html = "".join(
            f'<div class="verdict-card {"neg" if c.get("tone")=="neg" else "accent"}"><div class="v-icon">{render_3d_icon(c.get("icon3d", "3d-gold-coins"))}</div><div><b>{esc(c.get("title",""))}</b><span>{esc(c.get("desc",""))}</span></div></div>'
            for c in cards[:2]
        )
        bg_photo = f'<div class="photo-hero"><img src="{esc(photo)}" alt=""><div class="photo-scrim"></div></div>' if photo and ly == "outro.photo-takeaway" else ""
        return f"""
  <div id="{bid}" class="beat clip" data-start="{start}" data-duration="{dur}" data-track-index="2">
    {bg_photo}
    <div class="title" style="top:250px">{esc(b.get("headline", "KẾT LUẬN"))}<span class="sub">{esc(b.get("subtitle", ""))}</span></div>
    <div class="verdict-stack">{cards_html}</div>
  </div>"""

    # list.bento-metrics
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

    theme_name = args.theme or sb.get("theme", "emerald-terminal")
    texture = args.texture or sb.get("texture", "radial-grid")
    chrome = args.chrome or sb.get("chrome", "terminal-hud")
    font_name = args.font or sb.get("font_pack", "inter-terminal")
    cap_style = args.caption or sb.get("caption_style", "karaoke-clean")

    th = THEMES.get(theme_name, THEMES["emerald-terminal"])
    fp = FONT_PACKS.get(font_name, FONT_PACKS["inter-terminal"])
    is_light = bool(th.get("light", False))
    surface = "rgba(0,0,0,.055)" if is_light else "rgba(255,255,255,.065)"
    surface_strong = "rgba(255,255,255,.88)" if is_light else "rgba(10,16,22,.86)"
    border_col = "rgba(0,0,0,.16)" if is_light else "rgba(255,255,255,.20)"
    grid_col = "rgba(0,0,0,.06)" if is_light else "rgba(255,255,255,.045)"
    scrim_rgba = "242,237,228" if is_light else "8,15,13"
    cap_ink = "#111111" if is_light else "#FFFFFF"
    cap_shadow = "0 2px 10px rgba(255,255,255,.85)" if is_light else "0 4px 18px rgba(0,0,0,.95)"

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

    beats_html = "\n".join(build_beat_html(i + 1, b) for i, b in enumerate(beats))
    caps_json = json.dumps([[s["start"], s["end"], s["text"]] for s in timing.get("sentences", [])], ensure_ascii=False)

    # GSAP animations per beat (continuous ambient motion -> zero static segments > 3.5s!)
    anim_js = [f"tl.to('#bg',{{scale:1.12,x:-24,y:-24,duration:{total},ease:'none'}},0);"]
    for i, b in enumerate(beats):
        bid = f"#b{i+1}"
        st = float(b["start"])
        dur = float(b["duration"])
        rep = max(1, int((dur - 1.8) / 1.4))
        anim_js.append(f"tl.to('{bid} .photo-hero img, {bid} .split-photo-frame img',{{scale:1.12,duration:{dur},ease:'none'}},{st});")
        anim_js.append(f"tl.from('{bid} .title, {bid} .hero, {bid} .kpi-pill, {bid} .split-hero, {bid} .split-sub',{{opacity:0,y:34,duration:0.5,stagger:0.16,ease:'power3.out'}},{st+0.15});")
        anim_js.append(f"tl.from('{bid} .bar3d-box',{{scaleY:0,transformOrigin:'50% 100%',duration:0.85,stagger:0.42,ease:'back.out(1.3)'}},{st+0.5});")
        anim_js.append(f"tl.from('{bid} .bar3d-val, {bid} .bar3d-lbl, {bid} .unit-note',{{opacity:0,y:16,duration:0.4,stagger:0.18}},{st+1.0});")
        anim_js.append(f"tl.from('{bid} .duel-card, {bid} .vs-row, {bid} .verdict-card, {bid} .bento-row, {bid} .flow-step, {bid} .stat-big-card, {bid} .stat-sub-card',{{opacity:0,x:-38,duration:0.5,stagger:0.38,ease:'power3.out'}},{st+0.4});")
        anim_js.append(f"tl.from('{bid} .hbar-fill',{{scaleX:0,transformOrigin:'0% 50%',duration:0.85,stagger:0.3,ease:'power3.out'}},{st+0.5});")
        anim_js.append(f"tl.from('{bid} .donut-ring',{{opacity:0,scale:0.75,transformOrigin:'50% 50%',duration:0.7,stagger:0.25,ease:'back.out(1.4)'}},{st+0.45});")
        anim_js.append(f"tl.from('{bid} .doc-card, {bid} .qd-wrap',{{opacity:0,y:80,rotation:-3,duration:0.55,ease:'power3.out'}},{st+0.2});")
        anim_js.append(f"tl.from('{bid} .stamp, {bid} .qd-stamp',{{opacity:0,scale:2.1,duration:0.25,ease:'power4.in'}},{st+2.0});")
        anim_js.append(f"tl.to('{bid} .area-line',{{strokeDashoffset:0,duration:2.6,ease:'power1.inOut'}},{st+0.5});")
        anim_js.append(f"tl.from('{bid} .area-dot, {bid} .note-box',{{opacity:0,scale:0.75,duration:0.4}},{st+2.6});")
        anim_js.append(f"tl.from('{bid} .icon3d-float, {bid} .icon3d-center, {bid} .icon3d-badge',{{opacity:0,scale:0.6,y:24,duration:0.55,ease:'back.out(1.6)'}},{st+0.55});")
        # Continuous gentle float across entire beat duration so QA never flags static frames
        anim_js.append(
            f"tl.to('{bid} .icon3d-float, {bid} .icon3d-center, {bid} .icon3d-badge, {bid} .duel-icon, {bid} .vs-ic, {bid} .v-icon, {bid} .bento-ic, {bid} .flow-ic, {bid} .stat-big-ic, {bid} .stat-sub-ic, {bid} .donut-svg, {bid} .area-dot',{{y:-12,duration:1.4,yoyo:true,repeat:{rep},ease:'sine.inOut'}},{st+1.8});"
        )
        if b["layout"] == "chart.3d-bars":
            anim_js.append(f"tl.to('{bid} .bar3d-stage',{{y:-8,duration:1.6,yoyo:true,repeat:{max(1, rep-1)},ease:'sine.inOut'}},{st+2.2});")

    chrome_html = f'<div id="chrome" class="clip chrome-{esc(chrome)}" data-start="0" data-duration="{total}" data-track-index="6"><span>{esc(sb.get("ticker", "FINANCE TERMINAL · LIVE DATA"))}</span><b>{esc(sb.get("badge", "2026"))}</b></div>'

    html_doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>{esc(sb.get("title", "Data Finance v3"))}</title>
<script src="assets/gsap.min.js"></script>
<style>
@font-face{{font-family:"Inter";font-weight:400 900;src:url(assets/fonts/Inter.ttf)}}
@font-face{{font-family:"Roboto";font-weight:400 900;src:url(assets/fonts/Roboto.ttf)}}
@font-face{{font-family:"Be Vietnam Pro";font-weight:500;src:url(assets/fonts/BeVietnamPro-Medium.ttf)}}
@font-face{{font-family:"Be Vietnam Pro";font-weight:700;src:url(assets/fonts/BeVietnamPro-Bold.ttf)}}
@font-face{{font-family:"Be Vietnam Pro";font-weight:800 900;src:url(assets/fonts/BeVietnamPro-ExtraBold.ttf)}}
@font-face{{font-family:"Barlow Condensed";font-weight:700;src:url(assets/fonts/BarlowCondensed-Bold.ttf)}}
@font-face{{font-family:"Barlow Condensed";font-weight:800 900;src:url(assets/fonts/BarlowCondensed-ExtraBold.ttf)}}
@font-face{{font-family:"IBM Plex Mono";font-weight:400;src:url(assets/fonts/IBMPlexMono-Regular.ttf)}}
@font-face{{font-family:"IBM Plex Mono";font-weight:700;src:url(assets/fonts/IBMPlexMono-Bold.ttf)}}
:root{{
  --bg:{th['bg']};--bg2:{th['bg2']};--ink:{th['ink']};--mut:{th['mut']};
  --accent:{th['accent']};--accent2:{th['accent2']};--neg:{th['neg']};
  --card:{th['card']};--card-ink:{th['card_ink']};
  --surface:{surface};--surface-strong:{surface_strong};--border:{border_col};--grid:{grid_col};
  --font-h:{fp['heading']};--font-b:{fp['body']};--font-m:{fp['mono']};--h-track:{fp['h_tracking']};
  --cap-ink:{cap_ink};--cap-shadow:{cap_shadow};
}}
*{{box-sizing:border-box}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000;font-family:var(--font-b);color:var(--ink)}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--bg)}}

/* 6 Background Textures */
#bg{{position:absolute;inset:-80px;background-color:var(--bg)}}
#bg.tex-radial-grid{{background-image:radial-gradient(ellipse at 70% 25%,var(--bg2) 0,transparent 62%),linear-gradient(var(--grid) 2px,transparent 2px),linear-gradient(90deg,var(--grid) 2px,transparent 2px);background-size:100% 100%,72px 72px,72px 72px}}
#bg.tex-ticker-lines{{background-image:radial-gradient(ellipse at 50% 18%,var(--bg2) 0,transparent 65%),repeating-linear-gradient(180deg,var(--grid) 0 2px,transparent 2px 48px)}}
#bg.tex-dot-matrix{{background-image:radial-gradient(ellipse at 25% 30%,var(--bg2) 0,transparent 60%),radial-gradient(var(--grid) 2.5px,transparent 2.5px);background-size:100% 100%,36px 36px}}
#bg.tex-blueprint-mesh{{background-image:linear-gradient(var(--grid) 2px,transparent 2px),linear-gradient(90deg,var(--grid) 2px,transparent 2px),linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px);background-size:144px 144px,144px 144px,36px 36px,36px 36px}}
#bg.tex-diagonal-stripes{{background-image:radial-gradient(circle at 50% 45%,var(--bg2) 0,transparent 68%),repeating-linear-gradient(45deg,var(--grid) 0 2px,transparent 2px 34px)}}
#bg.tex-clean-glow{{background-image:radial-gradient(circle at 20% 20%,var(--bg2) 0,transparent 55%),radial-gradient(circle at 85% 75%,var(--bg2) 0,transparent 55%)}}

/* 5 Header Chromes */
#chrome{{position:absolute;left:60px;right:60px;top:90px;height:68px;display:flex;justify-content:space-between;align-items:center;padding:0 26px;font-family:var(--font-m);font-size:24px;font-weight:700;letter-spacing:1.2px}}
#chrome b{{color:var(--accent)}}
#chrome.chrome-terminal-hud{{border:2px solid var(--border);background:var(--surface-strong);border-radius:14px}}
#chrome.chrome-ticker-strip{{left:0;right:0;top:82px;height:72px;padding:0 48px;border-top:2px solid var(--accent);border-bottom:2px solid var(--border);background:var(--surface-strong);border-radius:0}}
#chrome.chrome-editorial-rule{{border-top:3px solid var(--ink);border-bottom:1.5px solid var(--border);background:transparent;padding:0 8px}}
#chrome.chrome-minimal-pill{{left:140px;right:140px;border:2px solid var(--accent);border-radius:999px;background:var(--surface-strong)}}
#chrome.chrome-ledger-tab{{border-left:10px solid var(--accent);border-top:1.5px solid var(--border);border-right:1.5px solid var(--border);border-bottom:1.5px solid var(--border);background:var(--surface-strong);border-radius:4px}}

.beat{{position:absolute;inset:0}}
.photo-hero{{position:absolute;inset:0;overflow:hidden}}
.photo-hero img{{width:100%;height:100%;object-fit:cover;opacity:.36}}
.photo-scrim{{position:absolute;inset:0;background:linear-gradient(180deg,rgba({scrim_rgba},.86) 0%,rgba({scrim_rgba},.38) 45%,rgba({scrim_rgba},.94) 100%)}}

.kpi-pill{{position:absolute;left:130px;right:130px;top:290px;text-align:center;padding:14px 28px;border:3px solid var(--accent);border-radius:50px;font-family:var(--font-m);font-weight:700;font-size:28px;color:var(--accent);background:var(--surface-strong)}}
.hero{{position:absolute;left:60px;right:60px;top:430px;text-align:center;font-family:var(--font-h);font-weight:900;font-size:108px;line-height:1.12;letter-spacing:var(--h-track);text-shadow:0 10px 30px rgba(0,0,0,.45)}}
.hero small{{display:block;font-family:var(--font-b);font-size:44px;font-weight:800;color:var(--accent);margin-top:26px;line-height:1.25}}
.title{{position:absolute;left:60px;right:60px;top:225px;text-align:center;font-family:var(--font-h);font-weight:800;font-size:58px;line-height:1.16;letter-spacing:var(--h-track)}}
.sub{{display:block;margin-top:14px;font-family:var(--font-b);font-weight:500;font-style:italic;font-size:31px;color:var(--mut);line-height:1.25}}

/* Split Hook */
.split-photo-frame{{position:absolute;left:70px;right:70px;top:220px;height:580px;border-radius:26px;overflow:hidden;border:3px solid var(--border);box-shadow:0 24px 60px rgba(0,0,0,.45)}}
.split-photo-frame img{{width:100%;height:100%;object-fit:cover}}
.split-badge{{position:absolute;left:28px;bottom:28px;padding:10px 22px;border-radius:10px;background:var(--accent);color:#111;font-family:var(--font-m);font-weight:700;font-size:24px}}
.split-copy{{position:absolute;left:70px;right:70px;top:850px}}
.split-hero{{font-family:var(--font-h);font-size:96px;font-weight:900;line-height:1.08;color:var(--accent)}}
.split-sub{{margin-top:20px;font-size:38px;font-weight:700;line-height:1.32;color:var(--ink);max-width:740px}}

/* 3D Icons (fixed pixel centering to avoid GSAP transform conflict) */
.icon3d-float{{position:absolute;left:435px;top:1030px;width:210px;height:210px}}
.icon3d-float svg,.icon3d-center svg,.icon3d-badge svg{{width:100%;height:100%}}
.icon3d-center{{position:absolute;left:430px;top:380px;width:220px;height:220px}}
.icon3d-badge{{position:absolute;left:475px;top:420px;width:130px;height:130px}}

/* 3D Bar Chart (FIXED: wide columns, nowrap values, zero icon collision) */
.bar3d-stage{{position:absolute;left:80px;right:80px;top:575px;height:680px;border-bottom:4px solid var(--border)}}
.bar3d-col{{position:absolute;bottom:0;width:380px;display:flex;flex-direction:column;align-items:center}}
.bar3d-val{{font-family:var(--font-h);font-weight:900;margin-bottom:18px;white-space:nowrap;text-align:center;line-height:1.1}}
.bar3d-val.accent{{color:var(--accent)}}.bar3d-val.neg{{color:var(--neg)}}
.bar3d-box{{position:relative;width:190px;border-radius:8px 8px 0 0}}
.bar3d-box.accent{{background:linear-gradient(135deg,var(--accent),var(--accent2));box-shadow:18px -10px 0 rgba(0,0,0,.32)}}
.bar3d-box.neg{{background:linear-gradient(135deg,var(--neg),#991B1B);box-shadow:18px -10px 0 rgba(0,0,0,.32)}}
.bar3d-lbl{{position:absolute;bottom:-78px;background:var(--card);color:var(--card-ink);font-weight:800;font-size:28px;padding:8px 22px;border-radius:8px;white-space:nowrap;box-shadow:0 6px 18px rgba(0,0,0,.22)}}
.unit-note{{position:absolute;left:70px;right:70px;top:1365px;text-align:center;font-size:27px;font-style:italic;color:var(--mut)}}

/* Duel Cards */
.duel-grid{{position:absolute;left:60px;right:60px;top:490px;display:flex;gap:28px}}
.duel-card{{flex:1;background:var(--surface);border:3px solid var(--border);border-radius:24px;padding:30px 24px;text-align:center}}
.duel-card.left{{border-color:var(--accent)}}.duel-card.right{{border-color:var(--accent2)}}
.duel-icon{{width:155px;height:155px;margin:0 auto 12px}}.duel-icon svg{{width:100%;height:100%}}
.duel-tag{{font-family:var(--font-m);font-size:24px;font-weight:700;color:var(--mut);letter-spacing:1px}}
.duel-val{{font-family:var(--font-h);font-size:50px;font-weight:900;margin:12px 0;color:var(--accent);white-space:nowrap}}
.duel-card.right .duel-val{{color:var(--accent2)}}
.duel-desc{{font-size:27px;line-height:1.35;color:var(--ink)}}

/* VS Stack */
.vs-wrap{{position:absolute;left:70px;right:70px;top:470px;display:flex;flex-direction:column;gap:22px;align-items:center}}
.vs-row{{width:100%;display:flex;align-items:center;gap:26px;background:var(--surface);border:3px solid var(--border);border-radius:24px;padding:28px 30px}}
.vs-row.top{{border-color:var(--accent)}}.vs-row.bot{{border-color:var(--accent2)}}
.vs-ic{{width:150px;height:150px;flex-shrink:0}}.vs-ic svg{{width:100%;height:100%}}
.vs-val{{font-family:var(--font-h);font-size:58px;font-weight:900;margin:6px 0;white-space:nowrap}}
.vs-val.accent{{color:var(--accent)}}.vs-val.accent2{{color:var(--accent2)}}
.vs-desc{{font-size:28px;line-height:1.32;color:var(--ink)}}
.vs-pill{{padding:8px 34px;border-radius:999px;background:var(--neg);color:#fff;font-family:var(--font-h);font-weight:900;font-size:34px;letter-spacing:2px}}

/* Doc Press & Quote Dossier */
.doc-card{{position:absolute;left:85px;right:85px;top:340px;background:var(--card);color:var(--card-ink);border-radius:14px;padding:38px 42px;box-shadow:0 30px 80px rgba(0,0,0,.45);transform:rotate(-1.2deg)}}
.doc-pub{{font-family:var(--font-m);font-size:22px;font-weight:700;color:var(--neg);letter-spacing:1.4px;margin-bottom:10px}}
.doc-card h3{{margin:0 0 16px;font-family:var(--font-h);font-size:44px;line-height:1.2;font-weight:900}}
.doc-card p{{margin:0;font-size:31px;line-height:1.44}}
.doc-card mark,.qd-quote mark{{background:var(--accent);color:#111;padding:0 6px;border-radius:4px}}
.doc-photo{{margin-top:22px;width:100%;height:300px;border-radius:8px;overflow:hidden}}
.doc-photo img,.qd-photo img{{width:100%;height:100%;object-fit:cover}}
.stamp{{position:absolute;left:130px;right:130px;top:1185px;text-align:center;border:9px solid var(--neg);color:var(--neg);font-family:var(--font-h);font-weight:900;font-size:60px;padding:10px 0;transform:rotate(-5deg);background:var(--surface-strong);white-space:nowrap}}

.qd-wrap{{position:absolute;left:70px;right:70px;top:290px;background:var(--surface-strong);border-left:12px solid var(--accent);border-radius:16px;padding:36px 40px;box-shadow:0 24px 60px rgba(0,0,0,.35)}}
.qd-top{{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;gap:16px}}
.qd-pub{{font-family:var(--font-m);font-size:22px;font-weight:700;color:var(--mut)}}
.qd-stamp{{padding:6px 18px;border:3px solid var(--neg);color:var(--neg);font-family:var(--font-m);font-weight:700;font-size:22px;border-radius:6px;white-space:nowrap}}
.qd-title{{margin:0 0 18px;font-family:var(--font-h);font-size:48px;line-height:1.18;font-weight:900;color:var(--ink)}}
.qd-quote{{font-size:32px;line-height:1.45;color:var(--ink)}}
.qd-photo{{margin-top:26px;width:100%;height:340px;border-radius:12px;overflow:hidden;border:2px solid var(--border)}}

/* Area Chart */
.area-svg{{position:absolute;inset:0;width:1080px;height:1920px}}
.axis{{stroke:var(--ink);stroke-width:3;fill:none;opacity:.75}}
.line{{fill:none;stroke:var(--accent);stroke-width:9;stroke-linecap:round;stroke-linejoin:round}}
.note-box{{position:absolute;left:100px;right:100px;top:465px;text-align:center;font-size:33px;font-weight:800;color:var(--accent2);background:var(--surface-strong);padding:16px 24px;border-radius:14px;border:2px solid var(--accent2)}}

/* Donut Split */
.donut-wrap{{position:absolute;left:70px;right:70px;top:455px;display:flex;flex-direction:column;align-items:center;gap:34px}}
.donut-svg{{width:440px;height:440px}}
.donut-legs{{width:100%;display:flex;flex-direction:column;gap:18px}}
.donut-leg{{display:flex;align-items:center;gap:18px;background:var(--surface);border:2px solid var(--border);border-radius:16px;padding:18px 26px;font-size:30px}}
.donut-dot{{width:24px;height:24px;border-radius:50%;flex-shrink:0}}
.donut-leg b{{flex:1;color:var(--ink)}}
.donut-leg em{{font-style:normal;font-weight:900;color:var(--accent);font-family:var(--font-m)}}

/* Horizontal Bars */
.hbar-list{{position:absolute;left:70px;right:70px;top:495px;display:flex;flex-direction:column;gap:34px}}
.hbar-head{{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:12px;font-size:32px;font-weight:800}}
.hbar-head b.accent{{color:var(--accent)}}.hbar-head b.accent2{{color:var(--accent2)}}.hbar-head b.neg{{color:var(--neg)}}
.hbar-track{{width:100%;height:46px;background:var(--surface);border-radius:999px;overflow:hidden;border:2px solid var(--border)}}
.hbar-fill{{height:100%;border-radius:999px}}
.hbar-fill.accent{{background:linear-gradient(90deg,var(--accent),var(--accent2))}}
.hbar-fill.accent2{{background:linear-gradient(90deg,var(--accent2),var(--accent))}}
.hbar-fill.neg{{background:linear-gradient(90deg,var(--neg),#F97316)}}

/* Stat 3D Stack */
.stat-grid{{position:absolute;left:70px;right:70px;top:475px;display:flex;flex-direction:column;gap:26px}}
.stat-big-card{{display:flex;align-items:center;gap:28px;background:var(--surface-strong);border:3px solid var(--accent);border-radius:24px;padding:30px}}
.stat-big-ic{{width:155px;height:155px;flex-shrink:0}}.stat-big-ic svg{{width:100%;height:100%}}
.stat-big-card b{{display:block;font-family:var(--font-h);font-size:48px;color:var(--accent);margin-bottom:8px}}
.stat-big-card span{{font-size:29px;line-height:1.35;color:var(--ink)}}
.stat-sub-row{{display:flex;gap:24px}}
.stat-sub-card{{flex:1;background:var(--surface);border:2px solid var(--border);border-radius:22px;padding:24px;text-align:center}}
.stat-sub-ic{{width:110px;height:110px;margin:0 auto 12px}}.stat-sub-ic svg{{width:100%;height:100%}}
.stat-sub-card b{{display:block;font-size:34px;color:var(--accent2);margin-bottom:8px}}
.stat-sub-card span{{font-size:25px;line-height:1.35;color:var(--ink)}}

/* Flow Capital Chain */
.flow-list{{position:absolute;left:70px;right:70px;top:470px;display:flex;flex-direction:column;align-items:center;gap:12px}}
.flow-step{{width:100%;display:flex;align-items:center;gap:20px;background:var(--surface);border:2.5px solid var(--border);border-radius:22px;padding:22px 24px}}
.flow-badge{{width:64px;height:64px;border-radius:50%;background:var(--accent);color:#111;display:flex;align-items:center;justify-content:center;font-family:var(--font-m);font-weight:700;font-size:28px;flex-shrink:0}}
.flow-ic{{width:100px;height:100px;flex-shrink:0}}.flow-ic svg{{width:100%;height:100%}}
.flow-copy b{{display:block;font-size:34px;color:var(--accent);margin-bottom:4px}}
.flow-copy span{{font-size:26px;line-height:1.32;color:var(--ink)}}
.flow-arrow{{font-size:30px;color:var(--accent2);line-height:1}}

/* Verdict & Bento */
.verdict-stack{{position:absolute;left:70px;right:70px;top:500px;display:flex;flex-direction:column;gap:30px}}
.verdict-card{{display:flex;align-items:center;gap:26px;background:var(--surface-strong);border:4px solid var(--accent);border-radius:26px;padding:28px 30px;box-shadow:0 20px 50px rgba(0,0,0,.35)}}
.verdict-card.neg{{border-color:var(--accent2)}}
.v-icon{{width:145px;height:145px;flex-shrink:0}}.v-icon svg{{width:100%;height:100%}}
.verdict-card b{{display:block;font-family:var(--font-h);font-size:44px;font-weight:900;color:var(--accent);margin-bottom:8px}}
.verdict-card.neg b{{color:var(--accent2)}}
.verdict-card span{{font-size:29px;line-height:1.35;color:var(--ink)}}

.bento-list{{position:absolute;left:70px;right:70px;top:490px;display:flex;flex-direction:column;gap:26px}}
.bento-row{{display:flex;align-items:center;gap:24px;background:var(--surface);border:2px solid var(--border);border-radius:22px;padding:24px 28px}}
.bento-ic{{width:120px;height:120px;flex-shrink:0}}.bento-ic svg{{width:100%;height:100%}}
.bento-row b{{display:block;font-size:37px;color:var(--accent);margin-bottom:6px}}
.bento-row span{{font-size:27px;line-height:1.35;color:var(--ink)}}

/* 4 Caption Styles */
#caps{{position:absolute;left:56px;right:56px;bottom:215px;height:210px;display:flex;align-items:center;justify-content:center}}
.cap{{position:absolute;left:0;right:0;text-align:center;font-weight:800;font-size:45px;line-height:1.28;color:var(--cap-ink);text-shadow:var(--cap-shadow);opacity:0}}
.cap .w{{display:inline-block;margin:0 .13em;padding:2px 4px;border-radius:8px}}
#caps.cap-karaoke-pill .cap{{background:var(--surface-strong);padding:20px 26px;border-radius:22px;border:2px solid var(--border);text-shadow:none}}
#caps.cap-karaoke-highlight .cap .w.on{{background:var(--accent);color:#111;text-shadow:none}}
#caps.cap-karaoke-underline .cap .w.on{{border-bottom:6px solid var(--accent)}}
</style></head><body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
  <div id="bg" class="clip tex-{esc(texture)}" data-start="0" data-duration="{total}" data-track-index="0"></div>
  {chrome_html}
  {beats_html}
  <div id="caps" class="clip cap-{esc(cap_style)}" data-start="0" data-duration="{total}" data-track-index="7"></div>
  <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total}" data-track-index="9" data-volume="1"></audio>
</div>
<script>
const CAPS={caps_json};
const CAP_STYLE={json.dumps(cap_style)};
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
    if(CAP_STYLE==='karaoke-highlight'){{
      tl.to(w,{{backgroundColor:'var(--accent)',color:'#111',scale:1.12,duration:0.08}},t0)
        .to(w,{{backgroundColor:'transparent',color:'var(--cap-ink)',scale:1,duration:0.1}},t0+step*0.85);
    }}else if(CAP_STYLE==='karaoke-underline'){{
      tl.to(w,{{color:'var(--accent)',borderBottom:'6px solid var(--accent)',scale:1.1,duration:0.08}},t0)
        .to(w,{{color:'var(--cap-ink)',borderBottom:'6px solid transparent',scale:1,duration:0.1}},t0+step*0.85);
    }}else{{
      tl.to(w,{{color:'var(--accent)',scale:1.15,duration:0.08}},t0)
        .to(w,{{color:'var(--cap-ink)',scale:1,duration:0.1}},t0+step*0.85);
    }}
  }});
}});
window.__timelines=window.__timelines||{{}};window.__timelines['root']=tl;
</script></body></html>
"""
    out_html = os.path.join(proj, "index.html")
    open(out_html, "w", encoding="utf-8").write(html_doc)
    print(f"Đã biên dịch Finance v3: {out_html} | Theme={theme_name} | Tex={texture} | Chrome={chrome} | Font={font_name} | Cap={cap_style} | Beats={len(beats)} | Duration={total}s")


def cmd_themes(_args):
    print("=== 12 THEMES ===")
    for k, v in THEMES.items():
        print(f"  {k:20s} {v['desc']}")
    print("=== 6 TEXTURES ===", ", ".join(TEXTURES))
    print("=== 5 CHROMES ===", ", ".join(CHROMES))
    print("=== 4 FONT PACKS ===")
    for k, v in FONT_PACKS.items():
        print(f"  {k:20s} {v['desc']}")
    print("=== 4 CAPTION STYLES ===", ", ".join(CAPTION_STYLES))
    print(f"Tổng tổ hợp vỏ: {len(THEMES)*len(TEXTURES)*len(CHROMES)*len(FONT_PACKS)*len(CAPTION_STYLES):,}")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)

    p_plan = sp.add_parser("plan")
    p_plan.add_argument("--intents", default="hook,doc,compare,compare,chart,list,outro")
    p_plan.add_argument("--seed", default="finance")
    p_plan.add_argument("--json", action="store_true")
    p_plan.set_defaults(fn=cmd_plan)

    p_remix = sp.add_parser("remix")
    p_remix.add_argument("storyboard")
    p_remix.add_argument("--seed", required=True)
    p_remix.add_argument("--out", default="")
    p_remix.add_argument("--kit", default="")
    p_remix.set_defaults(fn=cmd_remix)

    p_build = sp.add_parser("build")
    p_build.add_argument("project")
    p_build.add_argument("--theme", default="")
    p_build.add_argument("--texture", default="")
    p_build.add_argument("--chrome", default="")
    p_build.add_argument("--font", default="")
    p_build.add_argument("--caption", default="")
    p_build.set_defaults(fn=cmd_build)

    p_list = sp.add_parser("list")
    p_list.set_defaults(fn=lambda a: print("\n".join(f"{k:24s} intent={v['intent']:8s} geom={v['geom']}" for k, v in LAYOUTS.items())))

    p_themes = sp.add_parser("themes")
    p_themes.set_defaults(fn=cmd_themes)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
