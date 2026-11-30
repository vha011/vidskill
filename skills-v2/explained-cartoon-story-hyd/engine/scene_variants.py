#!/usr/bin/env python3
"""Hệ thống đa dạng hóa hình ảnh v4 cho `explained-cartoon-story-hyd`:
- 12 Visual Themes đồng bộ toàn bộ bảng màu cho mọi scene type.
- 10 biến thể layout/style (variant 0..9) cho MỖI scene type (đặc biệt paper-chart,
  black-card, split-vs, scale-balance, map-route, breaking-news, corkboard,
  podcast-studio, stage-podium, timeline-strip, dinner-talk, office-ceo).
- Cơ chế xoay vòng 80 bối cảnh `studio-scene` theo nhóm để 10 video cùng 1 prompt
  luôn ra 10 video hoàn toàn khác nhau về màu sắc, bối cảnh và bố cục.
"""
import html

THEMES_12 = {
    "midnight-thriller": {
        "bg": "#070b18", "bg2": "#131c36", "accent": "#ff4d36", "accent2": "#facc15",
        "ink": "#f8fafc", "muted": "#94a3b8", "card": "rgba(14,17,26,0.94)",
        "paper_bg": "#f5f2ea", "paper_bg2": "#dfd9ca", "paper_ink": "#141414", "grid": "#c8c1b0",
    },
    "editorial-warm": {
        "bg": "#efe9dc", "bg2": "#dfd5c0", "accent": "#dc2626", "accent2": "#ca8a04",
        "ink": "#141414", "muted": "#57534e", "card": "rgba(24,22,20,0.94)",
        "paper_bg": "#fbf7ee", "paper_bg2": "#e9dfc8", "paper_ink": "#1c1917", "grid": "#cbbba0",
    },
    "wallstreet-neon": {
        "bg": "#050911", "bg2": "#0c1829", "accent": "#22c55e", "accent2": "#ef4444",
        "ink": "#f8fafc", "muted": "#94a3b8", "card": "rgba(8,14,24,0.95)",
        "paper_bg": "#08101c", "paper_bg2": "#111f36", "paper_ink": "#f8fafc", "grid": "#1e3a5f",
    },
    "daylight-satire": {
        "bg": "#e2e8f0", "bg2": "#cbd5e1", "accent": "#0f766e", "accent2": "#f97316",
        "ink": "#0f172a", "muted": "#475569", "card": "rgba(15,23,42,0.94)",
        "paper_bg": "#f8fafc", "paper_bg2": "#e2e8f0", "paper_ink": "#0f172a", "grid": "#cbd5e1",
    },
    "geopolitics-slate": {
        "bg": "#0f172a", "bg2": "#1e293b", "accent": "#f59e0b", "accent2": "#38bdf8",
        "ink": "#f8fafc", "muted": "#94a3b8", "card": "rgba(15,23,42,0.95)",
        "paper_bg": "#111a2e", "paper_bg2": "#1e293b", "paper_ink": "#f8fafc", "grid": "#334155",
    },
    "crimson-dossier": {
        "bg": "#1c0a0d", "bg2": "#381219", "accent": "#ef4444", "accent2": "#fde047",
        "ink": "#fef2f2", "muted": "#fca5a5", "card": "rgba(32,10,14,0.95)",
        "paper_bg": "#f7efe9", "paper_bg2": "#e6d5c8", "paper_ink": "#240a0e", "grid": "#d1b7a5",
    },
    "cyber-emerald": {
        "bg": "#03120e", "bg2": "#0a2920", "accent": "#10b981", "accent2": "#a855f7",
        "ink": "#ecfdf5", "muted": "#6ee7b7", "card": "rgba(4,24,18,0.95)",
        "paper_bg": "#061c16", "paper_bg2": "#0d3026", "paper_ink": "#ecfdf5", "grid": "#134e4a",
    },
    "nordic-ice": {
        "bg": "#eaf4fb", "bg2": "#cfe5f5", "accent": "#0284c7", "accent2": "#f43f5e",
        "ink": "#0c2340", "muted": "#475569", "card": "rgba(12,35,64,0.94)",
        "paper_bg": "#f0f9ff", "paper_bg2": "#dbeafe", "paper_ink": "#0c2340", "grid": "#bae6fd",
    },
    "sunset-amber": {
        "bg": "#1c1018", "bg2": "#3b1d2a", "accent": "#fb923c", "accent2": "#facc15",
        "ink": "#fff7ed", "muted": "#fdba74", "card": "rgba(30,16,24,0.95)",
        "paper_bg": "#fff7ed", "paper_bg2": "#ffedd5", "paper_ink": "#29140c", "grid": "#fed7aa",
    },
    "cobalt-broadcast": {
        "bg": "#081433", "bg2": "#132963", "accent": "#38bdf8", "accent2": "#ef4444",
        "ink": "#f8fafc", "muted": "#93c5fd", "card": "rgba(8,20,51,0.95)",
        "paper_bg": "#0c1d47", "paper_bg2": "#173275", "paper_ink": "#f8fafc", "grid": "#1e40af",
    },
    "olive-archive": {
        "bg": "#171c14", "bg2": "#283022", "accent": "#84cc16", "accent2": "#f97316",
        "ink": "#f4f7f0", "muted": "#a3b18a", "card": "rgba(23,28,20,0.95)",
        "paper_bg": "#f1f3ea", "paper_bg2": "#dfe4d1", "paper_ink": "#1a2115", "grid": "#c5ccb3",
    },
    "obsidian-gold": {
        "bg": "#09090b", "bg2": "#18181b", "accent": "#eab308", "accent2": "#38bdf8",
        "ink": "#fafafa", "muted": "#a1a1aa", "card": "rgba(12,12,15,0.95)",
        "paper_bg": "#111114", "paper_bg2": "#1f1f24", "paper_ink": "#fafafa", "grid": "#2e2e36",
    },
}

# 8 nhóm bối cảnh x 10 cảnh (khớp scene-studio.js) để tự động đổi bg cùng ngữ cảnh
BG_GROUPS = [
    ["refinery-day", "refinery-night", "offshore-rig", "seaport-cranes", "container-ship", "power-plant", "solar-farm", "wind-turbines", "factory-assembly", "construction-site"],
    ["wallstreet-floor", "bank-vault", "boardroom-glass", "office-ceo", "office-open", "office-night", "startup-garage", "stock-ticker-wall", "crypto-mining", "warehouse-boxes"],
    ["whitehouse-ext", "oval-office", "capitol-hall", "courtroom", "un-assembly", "press-conference", "kremlin-night", "beijing-hall", "embassy-gate", "war-room"],
    ["server-room", "chip-cleanroom", "ai-lab", "rocket-launchpad", "space-mars", "mission-control", "cyber-darkweb", "smartphone-store", "ev-showroom", "robotics-lab"],
    ["city-skyline-day", "city-skyline-night", "street-shops", "shopping-mall", "coffee-shop", "restaurant-vip", "hotel-rain", "airport-terminal", "airplane-cabin", "highway-traffic"],
    ["tv-newsroom", "podcast-studio", "corkboard-intel", "archive-library", "police-interrog", "cctv-control", "newspaper-press", "blueprint-desk", "paper-grid", "black-stage"],
    ["world-map-dark", "world-map-paper", "vietnam-coast", "strait-shipping", "oil-pipeline", "mountain-border", "arctic-ice", "bridge-city", "train-station", "cargo-yard"],
    ["stage-keynote", "red-carpet", "protest-crowd", "ghost-town", "gold-reserve", "chessboard-power", "clockwork-time", "scale-arena", "spotlight-void", "fire-crisis"],
]

ATMOSPHERES = ["clear", "night", "sunset", "smoke", "rain", "alert-red"]


def esc(s):
    return html.escape(str(s or ""), quote=True)


def pick_fresh_bg(orig_bg, used_bgs, run_idx):
    """Nếu orig_bg đã dùng gần đây, tự xoay sang 1 bg khác trong cùng nhóm (hoặc nhóm kế)."""
    if not orig_bg or orig_bg not in used_bgs:
        return orig_bg
    for grp in BG_GROUPS:
        if orig_bg in grp:
            start = (grp.index(orig_bg) + max(1, run_idx)) % len(grp)
            for step in range(len(grp)):
                cand = grp[(start + step) % len(grp)]
                if cand not in used_bgs:
                    return cand
    all_bgs = [b for g in BG_GROUPS for b in g]
    for step in range(len(all_bgs)):
        cand = all_bgs[(run_idx * 7 + step) % len(all_bgs)]
        if cand not in used_bgs:
            return cand
    return orig_bg


def bg_pattern_svg(idx, variant, th):
    """10 nền đồ họa hình học khác nhau ăn theo theme cho mọi scene."""
    v = variant % 10
    g = th["grid"]
    acc = th["accent"]
    acc2 = th["accent2"]
    if v == 0:
        return f'<defs><pattern id="vp{idx}" width="60" height="60" patternUnits="userSpaceOnUse"><path d="M60 0 L0 0 0 60" fill="none" stroke="{g}" stroke-width="1.5" opacity="0.45"/></pattern></defs><rect width="1920" height="1080" fill="url(#vp{idx})"/>'
    if v == 1:
        return f'<defs><pattern id="vp{idx}" width="36" height="36" patternUnits="userSpaceOnUse"><circle cx="18" cy="18" r="2.2" fill="{g}" opacity="0.55"/></pattern></defs><rect width="1920" height="1080" fill="url(#vp{idx})"/>'
    if v == 2:
        return f'<defs><pattern id="vp{idx}" width="48" height="48" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="48" stroke="{g}" stroke-width="2" opacity="0.32"/></pattern></defs><rect width="1920" height="1080" fill="url(#vp{idx})"/>'
    if v == 3:
        return f'<circle cx="960" cy="540" r="580" fill="none" stroke="{acc}" stroke-width="2" opacity="0.16"/><circle cx="960" cy="540" r="400" fill="none" stroke="{acc2}" stroke-width="2" opacity="0.18"/><circle cx="960" cy="540" r="220" fill="none" stroke="{acc}" stroke-width="2" opacity="0.22"/>'
    if v == 4:
        return f'<polygon points="0,0 1120,0 760,1080 0,1080" fill="{acc}" opacity="0.09"/><polygon points="1920,0 1260,0 1540,1080 1920,1080" fill="{acc2}" opacity="0.08"/>'
    if v == 5:
        return f'<g stroke="{g}" stroke-width="2" opacity="0.35"><line x1="0" y1="270" x2="1920" y2="270"/><line x1="0" y1="540" x2="1920" y2="540"/><line x1="0" y1="810" x2="1920" y2="810"/></g><rect x="64" y="64" width="1792" height="952" fill="none" stroke="{acc}" stroke-width="3" opacity="0.22"/>'
    if v == 6:
        return f'<defs><pattern id="vp{idx}" width="80" height="80" patternUnits="userSpaceOnUse"><path d="M40 0 L80 40 L40 80 L0 40 Z" fill="none" stroke="{g}" stroke-width="1.4" opacity="0.35"/></pattern></defs><rect width="1920" height="1080" fill="url(#vp{idx})"/>'
    if v == 7:
        return f'<polygon points="620,0 1300,0 1620,1080 300,1080" fill="{acc2}" opacity="0.11"/><line x1="0" y1="980" x2="1920" y2="980" stroke="{acc}" stroke-width="6" opacity="0.35"/>'
    if v == 8:
        return f'<g fill="{acc}" opacity="0.08"><circle cx="240" cy="220" r="260"/><circle cx="1680" cy="860" r="320"/></g><g fill="{acc2}" opacity="0.08"><circle cx="1640" cy="200" r="210"/></g>'
    return f'<defs><pattern id="vp{idx}" width="90" height="90" patternUnits="userSpaceOnUse"><path d="M90 0 L0 0 0 90" fill="none" stroke="{acc2}" stroke-width="1.5" opacity="0.24"/><circle cx="0" cy="0" r="3" fill="{acc}" opacity="0.45"/></pattern></defs><rect width="1920" height="1080" fill="url(#vp{idx})"/>'


def render_paper_chart(idx, sid, sc, th, variant):
    """10 biến thể hoàn toàn khác nhau cho `paper-chart` (ăn theo theme + layout đa dạng)."""
    v = variant % 10
    chars = []
    c_id = f"{sid}-c1"
    if sc.get("char"):
        chars.append((c_id, sc["char"]))

    b1 = sc.get("bar1", {"label": "A", "value": "80%", "height": 520})
    b2 = sc.get("bar2", {"label": "B", "value": "20%", "height": 140})
    h1, h2 = max(90, min(520, int(b1.get("height", 520)))), max(90, min(520, int(b2.get("height", 140))))
    c1 = esc(b1.get("color") or th["accent"])
    c2 = esc(b2.get("color") or th["accent2"])
    # Đổi màu cột theo theme ở các variant chẵn/lẻ để không bị trùng màu đỏ-xanh cố định
    if v in (1, 3, 5, 7, 9):
        c1, c2 = th["accent"], th["accent2"]
    elif v in (2, 6, 8):
        c1, c2 = th["accent2"], th["accent"]

    # Chọn nền sáng hay tối theo variant + theme
    dark_modes = (2, 4, 7, 9)
    if v in dark_modes:
        bg_css = f"radial-gradient(circle at 50% 40%, {th['bg2']} 0%, {th['bg']} 100%)"
        ink, muted, axis_c = "#f8fafc", th["muted"], "#e2e8f0"
    else:
        bg_css = f"radial-gradient(circle at 50% 45%, {th['paper_bg']} 0%, {th['paper_bg2']} 100%)"
        ink, muted, axis_c = th["paper_ink"], th["muted"], th["paper_ink"]

    pat = bg_pattern_svg(idx, v, th)
    lbl1, val1 = esc(b1.get("label", "")), esc(b1.get("value", ""))
    lbl2, val2 = esc(b2.get("label", "")), esc(b2.get("value", ""))

    # 10 biến thể bố cục biểu đồ:
    # v=1, 4, 8: Biểu đồ thanh NGANG / thẻ KPI lớn
    # v=3, 6: Đảo nhân vật sang TRÁI, biểu đồ sang PHẢI
    # v=0, 2, 5, 7, 9: Cột đứng với vị trí, bo góc, sọc hatch, bệ 3D, viền neon khác nhau
    if v in (1, 4, 8):
        w1 = max(240, min(920, int(h1 * 1.75)))
        w2 = max(180, min(920, int(h2 * 1.75)))
        rx = 18 if v == 4 else (0 if v == 1 else 28)
        char_pos = "left: 1360px; top: 360px; width: 400px; height: 520px;"
        chart_svg = f"""
        <line x1="160" y1="350" x2="160" y2="870" stroke="{axis_c}" stroke-width="7"/>
        <text x="180" y="425" font-family="IBM Plex Mono" font-size="28" font-weight="700" fill="{ink}">{lbl1}</text>
        <rect id="{sid}-b1" x="160" y="445" width="{w1}" height="125" rx="{rx}" fill="{c1}" stroke="#111" stroke-width="6"/>
        <text x="{180 + w1}" y="528" font-family="Barlow Condensed" font-size="68" font-weight="800" fill="{c1}">{val1}</text>
        <text x="180" y="675" font-family="IBM Plex Mono" font-size="28" font-weight="700" fill="{ink}">{lbl2}</text>
        <rect id="{sid}-b2" x="160" y="695" width="{w2}" height="125" rx="{rx}" fill="{c2}" stroke="#111" stroke-width="6"/>
        <text x="{180 + w2}" y="778" font-family="Barlow Condensed" font-size="68" font-weight="800" fill="{c2}">{val2}</text>"""
    elif v in (3, 6):
        # Đảo nhân vật sang TRÁI, biểu đồ sang PHẢI
        y1, y2 = 880 - h1, 880 - h2
        char_pos = "left: 140px; top: 360px; width: 420px; height: 540px;"
        rx = 14 if v == 6 else 0
        chart_svg = f"""
        <line x1="720" y1="880" x2="1760" y2="880" stroke="{axis_c}" stroke-width="7"/>
        <g><rect id="{sid}-b1" x="860" y="{y1}" width="240" height="{h1}" rx="{rx}" fill="{c1}" stroke="#111" stroke-width="6"/>
        <text x="980" y="{y1 - 24}" text-anchor="middle" font-family="Barlow Condensed" font-size="68" font-weight="800" fill="{c1}">{val1}</text>
        <text x="980" y="940" text-anchor="middle" font-family="IBM Plex Mono" font-size="26" font-weight="700" fill="{ink}">{lbl1}</text></g>
        <g><rect id="{sid}-b2" x="1320" y="{y2}" width="240" height="{h2}" rx="{rx}" fill="{c2}" stroke="#111" stroke-width="6"/>
        <text x="1440" y="{y2 - 24}" text-anchor="middle" font-family="Barlow Condensed" font-size="68" font-weight="800" fill="{c2}">{val2}</text>
        <text x="1440" y="940" text-anchor="middle" font-family="IBM Plex Mono" font-size="26" font-weight="700" fill="{ink}">{lbl2}</text></g>"""
    else:
        # Cột đứng biến thể 0, 2, 5, 7, 9
        y1, y2 = 880 - h1, 880 - h2
        rx = {0: 0, 2: 14, 5: 22, 7: 8, 9: 4}[v]
        bar_w = 260 if v in (5, 7) else 230
        x1 = 260 if v == 7 else 300
        x2 = 760 if v == 7 else 750
        char_pos = "left: 1320px; top: 350px; width: 420px; height: 540px;"
        hatch = f'<defs><pattern id="ht{idx}" width="18" height="18" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="18" stroke="#fff" stroke-width="3" opacity="0.22"/></pattern></defs>' if v in (5, 9) else ""
        overlay1 = f'<rect x="{x1}" y="{y1}" width="{bar_w}" height="{h1}" rx="{rx}" fill="url(#ht{idx})" pointer-events="none"/>' if hatch else ""
        overlay2 = f'<rect x="{x2}" y="{y2}" width="{bar_w}" height="{h2}" rx="{rx}" fill="url(#ht{idx})" pointer-events="none"/>' if hatch else ""
        glow = f'filter="drop-shadow(0 0 18px {c1})"' if v in (2, 9) else ""
        chart_svg = f"""
        {hatch}
        <line x1="160" y1="880" x2="1160" y2="880" stroke="{axis_c}" stroke-width="7"/>
        <g {glow}><rect id="{sid}-b1" x="{x1}" y="{y1}" width="{bar_w}" height="{h1}" rx="{rx}" fill="{c1}" stroke="#111" stroke-width="6"/>{overlay1}
        <text x="{x1 + bar_w // 2}" y="{y1 - 24}" text-anchor="middle" font-family="Barlow Condensed" font-size="68" font-weight="800" fill="{c1}">{val1}</text>
        <text x="{x1 + bar_w // 2}" y="940" text-anchor="middle" font-family="IBM Plex Mono" font-size="26" font-weight="700" fill="{ink}">{lbl1}</text></g>
        <g><rect id="{sid}-b2" x="{x2}" y="{y2}" width="{bar_w}" height="{h2}" rx="{rx}" fill="{c2}" stroke="#111" stroke-width="6"/>{overlay2}
        <text x="{x2 + bar_w // 2}" y="{y2 - 24}" text-anchor="middle" font-family="Barlow Condensed" font-size="68" font-weight="800" fill="{c2}">{val2}</text>
        <text x="{x2 + bar_w // 2}" y="940" text-anchor="middle" font-family="IBM Plex Mono" font-size="26" font-weight="700" fill="{ink}">{lbl2}</text></g>"""

    stamp_border = c1 if v % 2 == 0 else th["accent2"]
    markup = f"""
  <div class="scene" id="{sid}" style="background:{bg_css}; color:{ink};">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        {pat}
        {chart_svg}
      </svg>
      <div class="char-slot" id="{c_id}" style="{char_pos}"></div>
    </div>
    <div class="ui-fixed">
      <div class="paper-hdr">
        <div class="paper-kicker" style="color:{muted};">{esc(sc.get('kicker',''))}</div>
        <div class="paper-title" style="color:{ink};">{esc(sc.get('title',''))}</div>
      </div>
      {f'<div class="hud-counter" id="{sid}-stamp" style="right: 90px; top: 68px; max-width: 520px; opacity:0; border-color:{stamp_border};"><div class="hud-label" style="color:{th["accent2"]};">{esc(sc.get("stamp_label",""))}</div><div class="hud-val" style="color:{stamp_border};">{esc(sc.get("stamp_value",""))}</div></div>' if sc.get("stamp_value") else ''}
      <div class="red-flash" id="{sid}-flash"></div>
    </div>
  </div>"""
    return markup, chars


def render_black_card(idx, sid, sc, th, variant):
    """10 biến thể cho `black-card` (chữ luôn đứng yên, đổi nền/khung/căn lề/màu theo theme)."""
    v = variant % 10
    words = sc.get("text", "").split()
    hl_from = int(sc.get("highlight_from", max(1, len(words) // 2)))
    hl_c = th["accent"] if v % 2 == 0 else th["accent2"]
    spans = "".join(f'<span class="pw{" hl" if i >= hl_from else ""}" style="{"color:" + hl_c if i >= hl_from else ""}">{esc(w)}</span>' for i, w in enumerate(words))

    bgs = [
        "#040405", th["bg"], f"linear-gradient(135deg, {th['bg']}, {th['bg2']})",
        "#090b12", f"radial-gradient(circle at 50% 50%, {th['bg2']} 0%, #030407 100%)",
        "#0c0a09", th["bg"], "#050a14", f"linear-gradient(180deg, {th['bg2']}, {th['bg']})", "#08080a"
    ]
    align_css = "text-align:left; border-left:14px solid " + hl_c + "; padding-left:46px;" if v in (2, 6) else (
        "border:5px solid " + hl_c + "; padding:48px 64px; border-radius:16px; background:rgba(0,0,0,0.45);" if v in (3, 7) else (
            "border-top:6px solid " + hl_c + "; border-bottom:6px solid " + hl_c + "; padding:40px 24px;" if v in (4, 8) else ""
        )
    )
    pat = bg_pattern_svg(idx, v, th) if v in (1, 5, 7, 9) else ""
    glow_bg = f"radial-gradient(circle at 50% 50%, {hl_c}44 0%, rgba(4,4,5,0) 68%)"
    markup = f"""
  <div class="scene black-card" id="{sid}" style="background:{bgs[v]};">
    {f'<svg class="layer" viewBox="0 0 1920 1080" style="opacity:0.45;">{pat}</svg>' if pat else ''}
    <div class="bc-glow" id="{sid}-glow" style="background:{glow_bg};"></div>
    <div class="punch-text" id="{sid}-punch" style="{align_css}">{spans}</div>
  </div>"""
    return markup, []


def render_split_vs(idx, sid, sc, th, variant):
    """10 biến thể cho `split-vs` (đổi màu theme, góc chia, hình dạng badge VS, thẻ thống kê)."""
    v = variant % 10
    chars = []
    c_l, c_r = f"{sid}-left", f"{sid}-right"
    if sc.get("left_char"):
        chars.append((c_l, sc["left_char"]))
    if sc.get("right_char"):
        chars.append((c_r, sc["right_char"]))

    palettes = [
        (th["accent"], th["accent2"]), (th["bg2"], th["accent"]), ("#7f1d1d", "#1e3a8a"),
        ("#065f46", "#7c2d12"), ("#312e81", "#9d174d"), ("#1e293b", "#0f766e"),
        ("#78350f", "#1d4ed8"), ("#4c1d95", "#b91c1c"), ("#0c4a6e", "#a16207"), (th["accent2"], th["accent"])
    ]
    l_bg, r_bg = palettes[v]
    angle_l, angle_r = 150 + (v * 9) % 60, 210 + (v * 11) % 60
    vs_radius = "50%" if v % 3 == 0 else ("14px" if v % 3 == 1 else "0px")
    vs_rot = "transform:rotate(45deg);" if v % 3 == 2 else ""
    stat_bg = "rgba(0,0,0,0.42)" if v % 2 == 0 else th["card"]

    markup = f"""
  <div class="scene" id="{sid}">
    <div class="cam" id="{sid}-cam">
      <div class="split-half split-left" style="background:linear-gradient({angle_l}deg, {l_bg}, {th['bg']});">
        <div class="split-kicker" style="color:{th['accent2']};">{esc(sc.get('left_kicker','PHE A'))}</div>
        <div class="split-title">{esc(sc.get('left_title','TEXAS'))}</div>
        <div class="split-stat" id="{sid}-lstat" style="background:{stat_bg}; border-color:{th['accent2']};">{esc(sc.get('left_stat','$10 TỶ'))}</div>
        <div class="split-sub">{esc(sc.get('left_sub',''))}</div>
      </div>
      <div class="split-half split-right" style="background:linear-gradient({angle_r}deg, {r_bg}, {th['bg']});">
        <div class="split-kicker" style="color:{th['accent']};">{esc(sc.get('right_kicker','PHE B'))}</div>
        <div class="split-title">{esc(sc.get('right_title','FLORIDA'))}</div>
        <div class="split-stat" id="{sid}-rstat" style="background:{stat_bg}; border-color:{th['accent']};">{esc(sc.get('right_stat','0% THUẾ'))}</div>
        <div class="split-sub">{esc(sc.get('right_sub',''))}</div>
      </div>
      <div class="split-divider" style="background:{th['ink']}; opacity:0.85;"></div>
      <div class="vs-badge" id="{sid}-vs" style="border-radius:{vs_radius}; background:{th['accent2']}; {vs_rot}"><span style="{"display:inline-block;transform:rotate(-45deg);" if vs_rot else ""}">VS</span></div>
      {f'<div class="char-slot" id="{c_l}" style="left: 250px; bottom: 20px; width: 340px; height: 440px;"></div>' if sc.get('left_char') else ''}
      {f'<div class="char-slot" id="{c_r}" style="right: 250px; bottom: 20px; width: 340px; height: 440px;"></div>' if sc.get('right_char') else ''}
    </div>
    <div class="ui-fixed"><div class="red-flash" id="{sid}-flash"></div><div class="vignette"></div></div>
  </div>"""
    return markup, chars


def render_scale_balance(idx, sid, sc, th, variant):
    """10 biến thể cho `scale-balance` (đổi nền, màu kim loại cân, màu thẻ & họa tiết)."""
    v = variant % 10
    beam_colors = [th["accent2"], "#eab308", "#38bdf8", "#f97316", "#22c55e", "#e2e8f0", "#f43f5e", "#a855f7", "#14b8a6", "#facc15"]
    bc = beam_colors[v]
    pat = bg_pattern_svg(idx, v, th)
    bg_css = f"radial-gradient(circle at 50% 38%, {th['bg2']} 0%, {th['bg']} 100%)"
    card_r = 16 if v % 2 == 0 else 4
    markup = f"""
  <div class="scene" id="{sid}" style="background:{bg_css};">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        {pat}
        <rect x="936" y="420" width="48" height="470" rx="8" fill="{bc}" stroke="#111" stroke-width="6"/>
        <path d="M780,920 L1140,920 L1080,870 L840,870 Z" fill="{bc}" stroke="#111" stroke-width="6"/>
        <circle cx="960" cy="420" r="32" fill="#fff" stroke="#111" stroke-width="6"/>
        <g id="{sid}-beam" style="transform-origin:960px 420px;">
          <rect x="380" y="408" width="1160" height="24" rx="10" fill="{bc}" stroke="#111" stroke-width="6"/>
          <line x1="460" y1="432" x2="380" y2="620" stroke="#e2e8f0" stroke-width="5"/>
          <line x1="460" y1="432" x2="540" y2="620" stroke="#e2e8f0" stroke-width="5"/>
          <path d="M310,620 Q460,680 610,620 Z" fill="{bc}" stroke="#111" stroke-width="6"/>
          <line x1="1460" y1="432" x2="1380" y2="620" stroke="#e2e8f0" stroke-width="5"/>
          <line x1="1460" y1="432" x2="1540" y2="620" stroke="#e2e8f0" stroke-width="5"/>
          <path d="M1310,620 Q1460,680 1610,620 Z" fill="{bc}" stroke="#111" stroke-width="6"/>
        </g>
      </svg>
      <div class="scale-header">
        <div class="scale-kicker" style="color:{th['accent2']};">{esc(sc.get('kicker','BÀI TOÁN ĐÁNH ĐỔI'))}</div>
        <div class="scale-title" style="color:{th['ink']};">{esc(sc.get('title','CÁN CÂN CHI PHÍ & LỢI ÍCH'))}</div>
      </div>
      <div class="weight-card" id="{sid}-wl" style="left:220px; bottom:180px; border-color:{th['accent']}; border-radius:{card_r}px; background:{th['card']};">
        <div class="wc-val" style="color:{th['accent']};">{esc(sc.get('left_val','$10 TỶ'))}</div>
        <div class="wc-lbl">{esc(sc.get('left_label','HẠ TẦNG TEXAS'))}</div>
      </div>
      <div class="weight-card" id="{sid}-wr" style="right:220px; bottom:180px; border-color:{th['accent2']}; border-radius:{card_r}px; background:{th['card']};">
        <div class="wc-val" style="color:{th['accent2']};">{esc(sc.get('right_val','ƯU ĐÃI'))}</div>
        <div class="wc-lbl">{esc(sc.get('right_label','LỜI MỜI FLORIDA'))}</div>
      </div>
    </div>
    <div class="ui-fixed"><div class="red-flash" id="{sid}-flash"></div><div class="vignette"></div></div>
  </div>"""
    return markup, []


def render_map_route(idx, sid, sc, th, variant):
    """10 biến thể cho `map-route` (đổi màu biển/đất liền, kiểu lưới, kiểu tuyến bay & màu ghim)."""
    v = variant % 10
    chars = []
    c_id = f"{sid}-c1"
    if sc.get("char"):
        chars.append((c_id, sc["char"]))
    p1 = sc.get("from_pin", {"label": "CALIFORNIA", "sub": "TRỤ SỞ CŨ", "x": 360, "y": 540})
    p2 = sc.get("mid_pin", {"label": "TEXAS", "sub": "GIGAFACTORY · $10B", "x": 960, "y": 640})
    p3 = sc.get("to_pin", {"label": "FLORIDA", "sub": "MỤC TIÊU MỚI?", "x": 1520, "y": 690})

    paper_map = v in (1, 5, 8)
    sea_c = th["paper_bg"] if paper_map else th["bg"]
    land_c = th["paper_bg2"] if paper_map else th["bg2"]
    stroke_c = th["accent"] if v % 2 == 0 else th["accent2"]
    pat = bg_pattern_svg(idx, v, th)
    arc_h = 120 + (v % 4) * 45

    markup = f"""
  <div class="scene" id="{sid}" style="background:{sea_c};">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        <rect width="1920" height="1080" fill="{sea_c}"/>
        {pat}
        <path d="M180,320 C340,260 660,240 1040,260 C1380,280 1660,340 1760,460 C1720,620 1640,790 1520,840 C1380,760 1200,740 1020,810 C820,820 620,760 360,720 C220,640 160,480 180,320 Z" fill="{land_c}" stroke="{stroke_c}" stroke-width="5" opacity="0.92"/>
        <path id="{sid}-r1" d="M{p1['x']},{p1['y']} Q{(p1['x']+p2['x'])//2},{min(p1['y'],p2['y'])-arc_h} {p2['x']},{p2['y']}" fill="none" stroke="{th['accent2']}" stroke-width="9" stroke-dasharray="18 14" stroke-linecap="round"/>
        <path id="{sid}-r2" d="M{p2['x']},{p2['y']} Q{(p2['x']+p3['x'])//2},{min(p2['y'],p3['y'])-arc_h} {p3['x']},{p3['y']}" fill="none" stroke="{th['accent']}" stroke-width="9" stroke-dasharray="18 14" stroke-linecap="round"/>
        <g id="{sid}-p1"><circle cx="{p1['x']}" cy="{p1['y']}" r="22" fill="{stroke_c}" stroke="#fff" stroke-width="5"/></g>
        <g id="{sid}-p2"><circle cx="{p2['x']}" cy="{p2['y']}" r="28" fill="{th['accent2']}" stroke="#111" stroke-width="6"/></g>
        <g id="{sid}-p3"><circle cx="{p3['x']}" cy="{p3['y']}" r="26" fill="{th['accent']}" stroke="#fff" stroke-width="5"/></g>
      </svg>
      <div class="map-pin-card" style="left:{p1['x']-130}px; top:{p1['y']+36}px; border-color:{stroke_c};"><div class="mp-t">{esc(p1['label'])}</div><div class="mp-s">{esc(p1.get('sub',''))}</div></div>
      <div class="map-pin-card mp-gold" style="left:{p2['x']-150}px; top:{p2['y']+40}px; border-color:{th['accent2']};"><div class="mp-t">{esc(p2['label'])}</div><div class="mp-s">{esc(p2.get('sub',''))}</div></div>
      <div class="map-pin-card mp-red" style="left:{p3['x']-140}px; top:{p3['y']+38}px; border-color:{th['accent']};"><div class="mp-t">{esc(p3['label'])}</div><div class="mp-s">{esc(p3.get('sub',''))}</div></div>
      {f'<div class="char-slot" id="{c_id}" style="right: 90px; top: 80px; width: 250px; height: 320px;"></div>' if sc.get('char') else ''}
    </div>
    <div class="ui-fixed">
      <div class="doc-tag" style="left:84px; top:68px;"><div class="doc-bar gold"></div><div><div class="doc-title">{esc(sc.get('title','BẢN ĐỒ DỊCH CHUYỂN'))}</div><div class="doc-sub">{esc(sc.get('subtitle',''))}</div></div></div>
      <div class="vignette"></div>
    </div>
  </div>"""
    return markup, chars


def render_breaking_news(idx, sid, sc, th, variant):
    """10 biến thể cho `breaking-news` (đổi màu studio, đảo MC trái/phải, kiểu banner)."""
    v = variant % 10
    chars = []
    c_id = f"{sid}-c1"
    if sc.get("char"):
        chars.append((c_id, sc["char"]))
    flip_side = v in (1, 3, 5, 7, 9)
    char_style = "right: 220px; top: 240px; width: 420px; height: 540px;" if flip_side else "left: 220px; top: 240px; width: 420px; height: 540px;"
    ots_style = "left: 140px; right: auto;" if flip_side else "right: 140px;"
    pat = bg_pattern_svg(idx, v, th)
    markup = f"""
  <div class="scene" id="{sid}" style="background:linear-gradient(135deg, {th['bg2']}, {th['bg']});">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        {pat}
        <circle cx="960" cy="480" r="460" fill="none" stroke="{th['accent2']}" stroke-width="3" opacity="0.22"/>
      </svg>
      <div class="char-slot" id="{c_id}" style="{char_style}"></div>
      <svg class="layer" viewBox="0 0 1920 1080" style="pointer-events:none;">
        <path d="M80,740 L1840,740 L1920,930 L0,930 Z" fill="{th['bg2']}" stroke="#0f172a" stroke-width="8"/>
        <rect x="80" y="740" width="1760" height="22" fill="{th['accent']}"/>
      </svg>
      <div class="news-ots" id="{sid}-ots" style="{ots_style} border-color:{th['accent2']}; background:{th['card']};">
        <div class="ots-tag" style="background:{th['accent']};">{esc(sc.get('ots_tag','TIN NÓNG'))}</div>
        <div class="ots-big" style="color:{th['accent2']};">{esc(sc.get('ots_val','20,000+'))}</div>
        <div class="ots-desc">{esc(sc.get('ots_desc',''))}</div>
      </div>
    </div>
    <div class="ui-fixed">
      <div class="live-pill" style="background:{th['accent']};"><span class="live-dot"></span> LIVE · {esc(sc.get('channel','BẢN TIN KINH TẾ'))}</div>
      <div class="news-banner">
        <div class="nb-red" style="background:{th['accent']};">BREAKING NEWS</div>
        <div class="nb-main">{esc(sc.get('headline','TIÊU ĐỀ BẢN TIN'))}</div>
      </div>
    </div>
  </div>"""
    return markup, chars


def render_timeline_strip(idx, sid, sc, th, variant):
    """10 biến thể cho `timeline-strip` (đổi nền theo theme, kiểu chấm mốc & thẻ)."""
    v = variant % 10
    milestones = sc.get("milestones", [
        {"year": "2020", "title": "MỐC 1", "desc": "Sự kiện mở đầu"},
        {"year": "2023", "title": "MỐC 2", "desc": "Bước ngoặt lớn"},
        {"year": "2026", "title": "MỐC 3", "desc": "Kết quả hiện tại"}
    ])[:4]
    dot_r = "50%" if v % 2 == 0 else "4px"
    cards = "".join(
        f'<div class="tl-node" id="{sid}-n{k}"><div class="tl-year" style="color:{th["accent2"]};">{esc(m["year"])}</div><div class="tl-dot" style="background:{th["accent"]}; border-radius:{dot_r};"></div><div class="tl-card" style="background:{th["card"]}; border-color:{th["accent2"] if k % 2 else th["accent"]};"><div class="tl-ct">{esc(m["title"])}</div><div class="tl-cd">{esc(m.get("desc",""))}</div></div></div>'
        for k, m in enumerate(milestones)
    )
    pat = bg_pattern_svg(idx, v, th)
    markup = f"""
  <div class="scene" id="{sid}" style="background:linear-gradient(150deg, {th['bg']}, {th['bg2']});">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">{pat}</svg>
      <div class="tl-wrap">
        <div class="tl-kicker" style="color:{th['accent']};">{esc(sc.get('kicker','DÒNG THỜI GIAN'))}</div>
        <div class="tl-title" style="color:{th['ink']};">{esc(sc.get('title','CHẶNG ĐƯỜNG THAY ĐỔI'))}</div>
        <div class="tl-rail"><div class="tl-line" style="background:{th['accent2']};"></div>{cards}</div>
      </div>
    </div>
    <div class="ui-fixed"><div class="vignette"></div></div>
  </div>"""
    return markup, []
