#!/usr/bin/env python3
"""Biên dịch storyboard.json (+ assets/timing.json) -> script.json và index.html (v3 · Anti-Repetition Engine).

Preset `explained-cartoon-story-hyd` v3 (tối ưu cho model Hydrogen · CHỐNG LẶP 100%):
- 5 Visual Themes: midnight-thriller, editorial-warm, wallstreet-neon, daylight-satire, geopolitics-slate.
- 14 loại bối cảnh khác biệt:
    + Nhóm cũ (nâng cấp): hero-stage, office-ceo, black-card, dinner-talk, paper-chart, corkboard, spotlight-title.
    + Nhóm mới v3: split-vs, map-route, scale-balance, breaking-news, podcast-studio, stage-podium, timeline-strip.
- Tự động nhúng `cast-library.js` (Named Cast Caricature sạch).
- Anti-repeat check: cảnh báo nếu lặp khuôn cũ hoặc dùng trùng loại cảnh quá 2 lần.
"""
import argparse
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene_variants import (
    THEMES_12, ATMOSPHERES, pick_fresh_bg,
    render_paper_chart, render_black_card, render_split_vs,
    render_scale_balance, render_map_route, render_breaking_news, render_timeline_strip,
)


def esc(s):
    return html.escape(str(s or ""), quote=True)


THEMES = THEMES_12


def export_script(proj, sb):
    sentences = []
    for sc in sb["scenes"]:
        for b in sc.get("beats", []):
            if b.get("text"):
                item = {"text": b["text"], "pause": b.get("pause", "sentence")}
                if b.get("voice"):
                    item["voice"] = b["voice"]
                sentences.append(item)
    out = {
        "voice": sb.get("voice", "Hải Đăng"),
        "lead": sb.get("lead", 0.35),
        "tail": sb.get("tail", 1.5),
        "pauses": sb.get("pauses", {"sentence": 0.38, "scene": 0.68, "question": 0.85}),
        "sentences": sentences,
    }
    path = os.path.join(proj, "script.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"Đã xuất {path} ({len(sentences)} câu)")


def _history_path(proj):
    return os.path.join(os.path.dirname(os.path.abspath(proj)), "_hyd_history.json")


def _load_history(proj):
    hp = _history_path(proj)
    if os.path.exists(hp):
        try:
            return json.load(open(hp, encoding="utf-8"))
        except Exception:
            return []
    return []


def _save_history(proj, slug, theme, bgs, types):
    hist = [h for h in _load_history(proj) if h.get("slug") != slug]
    hist.append({"slug": slug, "theme": theme, "bgs": bgs, "types": types})
    hist = hist[-20:]
    try:
        with open(_history_path(proj), "w", encoding="utf-8") as f:
            json.dump(hist, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def check_anti_repeat(sb, proj=None):
    types = [sc["type"] for sc in sb.get("scenes", [])]
    cliche = ["office-space", "black-card", "dinner-talk", "paper-chart", "spotlight-title"]
    if types == cliche or types[:5] == cliche:
        print("CẢNH BÁO CHỐNG LẶP: Storyboard đang dùng lại đúng công thức 5 cảnh cũ! Hãy đổi sang cấu trúc khác (split-vs, map-route, scale-balance, breaking-news, podcast-studio, stage-podium, timeline-strip).")
    for t in set(types):
        if t not in ("black-card", "studio-scene") and types.count(t) > 2:
            print(f"CẢNH BÁO CHỐNG LẶP: Loại cảnh '{t}' xuất hiện {types.count(t)} lần (nên ≤ 2 lần/video).")
    bgs = [sc.get("bg") for sc in sb.get("scenes", []) if sc["type"] == "studio-scene" and sc.get("bg")]
    for bg in set(bgs):
        if bgs.count(bg) > 1:
            print(f"CẢNH BÁO CHỐNG LẶP: Bối cảnh studio '{bg}' bị lặp {bgs.count(bg)} lần (hãy đổi sang bg khác trong 80 bối cảnh).")

    # Cross-video anti-repetition + auto-variation tracker (_hyd_history.json)
    chosen_theme = sb.get("theme")
    base_variant = int(sb.get("variant", 0)) if sb.get("variant") is not None else 0
    if proj:
        slug = os.path.basename(os.path.abspath(proj))
        all_hist = [h for h in _load_history(proj) if h.get("slug") != slug]
        recent_10 = all_hist[-10:]
        recent_3 = all_hist[-3:]
        run_idx = len(all_hist)
        if sb.get("variant") is None:
            base_variant = run_idx % 10

        used_themes_10 = [h.get("theme") for h in recent_10]
        if not sb.get("lock_theme"):
            if not chosen_theme or chosen_theme in used_themes_10:
                avail = [t for t in THEMES.keys() if t not in used_themes_10]
                new_theme = avail[0] if avail else list(THEMES.keys())[run_idx % len(THEMES)]
                if chosen_theme and chosen_theme != new_theme:
                    print(f"AUTO-VARY: Đổi theme '{chosen_theme}' -> '{new_theme}' (tránh trùng 10 video gần nhất).")
                chosen_theme = new_theme

        prev_bgs = {bg for h in recent_10 for bg in h.get("bgs", [])}
        if not sb.get("lock_bg"):
            used_now = set(prev_bgs)
            for idx_sc, sc in enumerate(sb.get("scenes", [])):
                if sc.get("type") == "studio-scene" and sc.get("bg"):
                    orig_bg = sc["bg"]
                    if orig_bg in used_now:
                        fresh = pick_fresh_bg(orig_bg, used_now, run_idx + idx_sc)
                        if fresh != orig_bg:
                            print(f"AUTO-VARY: Đổi studio bg '{orig_bg}' -> '{fresh}' (tránh lặp video trước).")
                            sc["bg"] = fresh
                            if not sc.get("lock_atmosphere"):
                                sc["atmosphere"] = ATMOSPHERES[(run_idx + idx_sc) % len(ATMOSPHERES)]
                    used_now.add(sc["bg"])

        final_bgs = [sc.get("bg") for sc in sb.get("scenes", []) if sc["type"] == "studio-scene" and sc.get("bg")]
        _save_history(proj, slug, chosen_theme, final_bgs, types)
    return (chosen_theme or "midnight-thriller"), base_variant


def build_backdrop_svg(idx, backdrop):
    if backdrop == "whitehouse":
        return f"""
        <defs>
          <linearGradient id="whSky{idx}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#0b132b"/><stop offset="65%" stop-color="#1c2541"/><stop offset="100%" stop-color="#2b2d42"/></linearGradient>
          <radialGradient id="whGlow{idx}" cx="50%" cy="60%" r="55%"><stop offset="0%" stop-color="#facc15" stop-opacity="0.35"/><stop offset="100%" stop-color="#000" stop-opacity="0"/></radialGradient>
        </defs>
        <rect width="1920" height="1080" fill="url(#whSky{idx})"/>
        <circle cx="1360" cy="430" r="420" fill="url(#whGlow{idx})"/>
        <g transform="translate(960, 290)" fill="#e2e8f0" stroke="#0f172a" stroke-width="5">
          <rect x="60" y="170" width="720" height="230"/><polygon points="240,170 420,90 600,170" fill="#cbd5e1"/>
          <rect x="275" y="170" width="24" height="220" fill="#f8fafc"/><rect x="335" y="170" width="24" height="220" fill="#f8fafc"/>
          <rect x="395" y="170" width="24" height="220" fill="#f8fafc"/><rect x="455" y="170" width="24" height="220" fill="#f8fafc"/>
          <rect x="515" y="170" width="24" height="220" fill="#f8fafc"/>
          <line x1="420" y1="90" x2="420" y2="20" stroke="#e2e8f0" stroke-width="5"/>
          <rect x="420" y="22" width="66" height="36" fill="#dc2626" stroke="#111" stroke-width="3"/><rect x="420" y="22" width="28" height="20" fill="#1d4ed8" stroke="none"/>
        </g>"""
    if backdrop == "wallstreet":
        return """
        <rect width="1920" height="1080" fill="#090d16"/>
        <g stroke="#1e293b" stroke-width="2" opacity="0.7">
          <line x1="0" y1="180" x2="1920" y2="180"/><line x1="0" y1="360" x2="1920" y2="360"/><line x1="0" y1="540" x2="1920" y2="540"/>
          <line x1="320" y1="0" x2="320" y2="680"/><line x1="640" y1="0" x2="640" y2="680"/><line x1="960" y1="0" x2="960" y2="680"/><line x1="1280" y1="0" x2="1280" y2="680"/>
        </g>
        <polyline points="80,600 320,570 520,540 760,420 980,260 1160,150 1320,210 1520,460 1760,610" fill="none" stroke="#22c55e" stroke-width="10" stroke-linejoin="round" opacity="0.85"/>
        <polyline points="1160,150 1320,210 1520,460 1760,610" fill="none" stroke="#ef4444" stroke-width="12" stroke-linejoin="round"/>"""
    if backdrop == "city-night":
        return """
        <rect width="1920" height="1080" fill="#0a0f1f"/>
        <g fill="#151e34" stroke="#060913" stroke-width="5">
          <rect x="80" y="210" width="240" height="470"/><rect x="350" y="120" width="280" height="560"/>
          <rect x="680" y="260" width="220" height="420"/><rect x="1020" y="150" width="310" height="530"/>
          <rect x="1390" y="200" width="260" height="480"/><rect x="1690" y="290" width="200" height="390"/>
        </g>
        <g fill="#fde047" opacity="0.8">
          <rect x="120" y="260" width="40" height="45"/><rect x="210" y="340" width="40" height="45"/>
          <rect x="410" y="190" width="48" height="52"/><rect x="1090" y="230" width="52" height="52"/>
          <rect x="1450" y="270" width="46" height="48"/>
        </g>"""
    return f"""
        <defs>
          <linearGradient id="spG{idx}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#070b18"/><stop offset="65%" stop-color="#111a30"/><stop offset="100%" stop-color="#1a1826"/></linearGradient>
          <radialGradient id="mGl{idx}" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#ff6b3d" stop-opacity="0.72"/><stop offset="100%" stop-color="#d9381e" stop-opacity="0"/></radialGradient>
          <radialGradient id="mSp{idx}" cx="35%" cy="35%" r="65%"><stop offset="0%" stop-color="#ff8559"/><stop offset="55%" stop-color="#d44322"/><stop offset="100%" stop-color="#6e190b"/></radialGradient>
        </defs>
        <rect width="1920" height="1080" fill="url(#spG{idx})"/>
        <g transform="translate(1390, 320)"><circle cx="0" cy="0" r="330" fill="url(#mGl{idx})"/><circle cx="0" cy="0" r="190" fill="url(#mSp{idx})" stroke="#240804" stroke-width="5"/></g>"""


def build_prop_svg(prop, prop_label=""):
    lbl = esc(prop_label or "$COIN")
    if prop == "coin":
        return f"""
          <g transform="translate(1060, 720)">
            <ellipse cx="0" cy="72" rx="135" ry="26" fill="#facc15" opacity="0.34"/>
            <circle cx="0" cy="-42" r="112" fill="#eab308" stroke="#111" stroke-width="7"/>
            <circle cx="0" cy="-42" r="90" fill="#fde047" stroke="#a16207" stroke-width="5"/>
            <text x="0" y="-26" text-anchor="middle" font-family="Barlow Condensed" font-size="52" font-weight="800" fill="#713f12">{lbl}</text>
            <text x="0" y="18" text-anchor="middle" font-family="IBM Plex Mono" font-size="20" font-weight="700" fill="#854d0e">MEME COIN</text>
          </g>"""
    if prop == "money":
        return """
          <g transform="translate(1060, 760)">
            <rect x="-110" y="-50" width="220" height="72" rx="8" fill="#16a34a" stroke="#111" stroke-width="6"/>
            <rect x="-95" y="-82" width="220" height="72" rx="8" fill="#22c55e" stroke="#111" stroke-width="6"/>
            <rect x="-25" y="-82" width="60" height="72" fill="#facc15" stroke="#111" stroke-width="4"/>
            <text x="5" y="-34" text-anchor="middle" font-family="Barlow Condensed" font-size="44" font-weight="800" fill="#14532d">$$$</text>
          </g>"""
    if prop == "chip":
        return """
          <g transform="translate(1040, 760)">
            <ellipse cx="0" cy="24" rx="130" ry="26" fill="#4ade80" opacity="0.32"/>
            <rect x="-80" y="-80" width="160" height="100" rx="14" fill="#15803d" stroke="#111" stroke-width="6"/>
            <rect x="-42" y="-56" width="84" height="52" rx="6" fill="#4ade80" stroke="#111" stroke-width="4"/>
            <text x="0" y="-22" text-anchor="middle" font-family="IBM Plex Mono" font-size="24" font-weight="700" fill="#052e16">AI</text>
          </g>"""
    return """
          <g transform="translate(1040, 780)">
            <ellipse cx="0" cy="14" rx="115" ry="24" fill="#38bdf8" opacity="0.28"/>
            <rect x="-70" y="2" width="140" height="18" rx="6" fill="#1e293b" stroke="#0b0d12" stroke-width="5"/>
            <path d="M-34,2 L-34,-210 C-34,-280 0,-325 0,-325 C0,-325 34,-280 34,-210 L34,2 Z" fill="#e2e8f0" stroke="#111" stroke-width="6"/>
            <path d="M-34,-210 C-34,-265 0,-325 0,-325 C0,-325 34,-265 34,-210 Z" fill="#ef4444" stroke="#111" stroke-width="6"/>
            <circle cx="0" cy="-145" r="20" fill="#38bdf8" stroke="#111" stroke-width="5"/>
          </g>"""


def build_scene_html(idx, sc, th=None, variant=0):
    sid = f"sc{idx}"
    stype = sc["type"]
    th = th or THEMES["midnight-thriller"]
    v = int(sc.get("variant", variant)) % 10
    chars = []

    # 10-variant Data-Driven scene renderers (tự đổi layout & bảng màu theo theme + variant 0..9)
    if stype == "paper-chart":
        return render_paper_chart(idx, sid, sc, th, v)
    if stype == "black-card":
        return render_black_card(idx, sid, sc, th, v)
    if stype == "split-vs":
        return render_split_vs(idx, sid, sc, th, v)
    if stype == "scale-balance":
        return render_scale_balance(idx, sid, sc, th, v)
    if stype == "map-route":
        return render_map_route(idx, sid, sc, th, v)
    if stype == "breaking-news":
        return render_breaking_news(idx, sid, sc, th, v)
    if stype == "timeline-strip":
        return render_timeline_strip(idx, sid, sc, th, v)

    # =========================================================================
    # UNIVERSAL STUDIO SCENE — 80 BACKGROUNDS + 30 MIXABLE PROPS + ATMOSPHERE
    # =========================================================================
    if stype == "studio-scene":
        c_l, c_r, c_c = f"{sid}-left", f"{sid}-right", f"{sid}-center"
        if sc.get("left"):
            chars.append((c_l, sc["left"]))
        if sc.get("right"):
            chars.append((c_r, sc["right"]))
        if sc.get("char") or sc.get("center"):
            chars.append((c_c, sc.get("char") or sc.get("center")))
        bg_img = sc.get("bg_image", "")
        bg_img_html = f'<img class="layer" src="{esc(bg_img)}" style="object-fit:cover;filter:brightness(0.68) contrast(1.08) blur(1.5px);">' if bg_img else f'<div class="layer" id="{sid}-studio-bg"></div>'
        tag_t, tag_s = esc(sc.get("tag_title", "")), esc(sc.get("tag_sub", ""))
        hud_l, hud_v = esc(sc.get("hud_label", "")), esc(sc.get("hud_value", ""))
        p_lbl, p_val = esc(sc.get("paper_label", "")), esc(sc.get("paper_value", ""))
        markup = f"""
  <div class="scene" id="{sid}">
    <div class="cam" id="{sid}-cam">
      {bg_img_html}
      {f'<div class="char-slot" id="{c_l}" style="left: 240px; top: 310px; width: 400px; height: 520px;"></div>' if sc.get('left') else ''}
      {f'<div class="char-slot" id="{c_r}" style="left: 1260px; top: 310px; width: 400px; height: 520px;"></div>' if sc.get('right') else ''}
      {f'<div class="char-slot" id="{c_c}" style="left: 750px; top: 310px; width: 420px; height: 540px;"></div>' if (sc.get('char') or sc.get('center')) else ''}
    </div>
    <div class="ui-fixed">
      {f'<div class="doc-tag" id="{sid}-tag" style="left: 84px; top: 68px; opacity:0;"><div class="doc-bar gold"></div><div><div class="doc-title">{tag_t}</div><div class="doc-sub">{tag_s}</div></div></div>' if tag_t else ''}
      {f'<div class="hud-counter" id="{sid}-hud" style="right: 84px; top: 68px; opacity:0;"><div class="hud-label">{hud_l}</div><div class="hud-val">{hud_v}</div></div>' if hud_v else ''}
      {f'<div class="paper-card" id="{sid}-paper" style="opacity:0;"><div class="paper-lbl">{p_lbl}</div><div class="paper-val">{p_val}</div></div>' if p_val else ''}
      <div class="speech" id="{sid}-bub-left" style="left: 130px; top: 195px;"></div>
      <div class="speech" id="{sid}-bub-right" style="right: 130px; top: 195px; background:#fff1f2; border-color:#991b1b;"></div>
      <div class="speech" id="{sid}-bub-center" style="left: 680px; top: 130px;"></div>
      <div class="red-flash" id="{sid}-flash"></div><div class="vignette"></div>
    </div>
  </div>"""
        return markup, chars

    # =========================================================================
    # 7 NEW v3 SCENE TYPES (Anti-Repetition Variety!)
    # =========================================================================
    if stype == "split-vs":
        c_l, c_r = f"{sid}-left", f"{sid}-right"
        if sc.get("left_char"):
            chars.append((c_l, sc["left_char"]))
        if sc.get("right_char"):
            chars.append((c_r, sc["right_char"]))
        l_bg = esc(sc.get("left_color", "#991b1b"))
        r_bg = esc(sc.get("right_color", "#1d4ed8"))
        markup = f"""
  <div class="scene" id="{sid}">
    <div class="cam" id="{sid}-cam">
      <div class="split-half split-left" style="background:linear-gradient(150deg, {l_bg}, #111827);">
        <div class="split-kicker">{esc(sc.get('left_kicker','PHE A'))}</div>
        <div class="split-title">{esc(sc.get('left_title','TEXAS'))}</div>
        <div class="split-stat" id="{sid}-lstat">{esc(sc.get('left_stat','$10 TỶ'))}</div>
        <div class="split-sub">{esc(sc.get('left_sub',''))}</div>
      </div>
      <div class="split-half split-right" style="background:linear-gradient(210deg, {r_bg}, #0f172a);">
        <div class="split-kicker">{esc(sc.get('right_kicker','PHE B'))}</div>
        <div class="split-title">{esc(sc.get('right_title','FLORIDA'))}</div>
        <div class="split-stat" id="{sid}-rstat">{esc(sc.get('right_stat','0% THUẾ'))}</div>
        <div class="split-sub">{esc(sc.get('right_sub',''))}</div>
      </div>
      <div class="split-divider"></div>
      <div class="vs-badge" id="{sid}-vs">VS</div>
      {f'<div class="char-slot" id="{c_l}" style="left: 250px; bottom: 20px; width: 340px; height: 440px;"></div>' if sc.get('left_char') else ''}
      {f'<div class="char-slot" id="{c_r}" style="right: 250px; bottom: 20px; width: 340px; height: 440px;"></div>' if sc.get('right_char') else ''}
    </div>
    <div class="ui-fixed"><div class="red-flash" id="{sid}-flash"></div><div class="vignette"></div></div>
  </div>"""
        return markup, chars

    if stype == "map-route":
        c_id = f"{sid}-c1"
        if sc.get("char"):
            chars.append((c_id, sc["char"]))
        p1 = sc.get("from_pin", {"label": "CALIFORNIA", "sub": "TRỤ SỞ CŨ", "x": 360, "y": 540})
        p2 = sc.get("mid_pin", {"label": "TEXAS", "sub": "GIGAFACTORY · $10B", "x": 960, "y": 640})
        p3 = sc.get("to_pin", {"label": "FLORIDA", "sub": "MỤC TIÊU MỚI?", "x": 1520, "y": 690})
        markup = f"""
  <div class="scene" id="{sid}" style="background:#0c1726;">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        <defs><pattern id="mg{idx}" width="80" height="80" patternUnits="userSpaceOnUse"><path d="M 80 0 L 0 0 0 80" fill="none" stroke="#1e3a5f" stroke-width="1.5" opacity="0.45"/></pattern></defs>
        <rect width="1920" height="1080" fill="#0b1524"/>
        <rect width="1920" height="1080" fill="url(#mg{idx})"/>
        <!-- Stylized continent / US silhouette landmass -->
        <path d="M180,320 C340,260 660,240 1040,260 C1380,280 1660,340 1760,460 C1720,620 1640,790 1520,840 C1380,760 1200,740 1020,810 C820,820 620,760 360,720 C220,640 160,480 180,320 Z" fill="#172a45" stroke="#38bdf8" stroke-width="5" opacity="0.9"/>
        <!-- Animated dashed route -->
        <path id="{sid}-r1" d="M{p1['x']},{p1['y']} Q{(p1['x']+p2['x'])//2},{min(p1['y'],p2['y'])-160} {p2['x']},{p2['y']}" fill="none" stroke="#facc15" stroke-width="9" stroke-dasharray="18 14" stroke-linecap="round"/>
        <path id="{sid}-r2" d="M{p2['x']},{p2['y']} Q{(p2['x']+p3['x'])//2},{min(p2['y'],p3['y'])-170} {p3['x']},{p3['y']}" fill="none" stroke="#ef4444" stroke-width="9" stroke-dasharray="18 14" stroke-linecap="round"/>
        <!-- Pins -->
        <g id="{sid}-p1"><circle cx="{p1['x']}" cy="{p1['y']}" r="22" fill="#38bdf8" stroke="#fff" stroke-width="5"/></g>
        <g id="{sid}-p2"><circle cx="{p2['x']}" cy="{p2['y']}" r="28" fill="#facc15" stroke="#111" stroke-width="6"/></g>
        <g id="{sid}-p3"><circle cx="{p3['x']}" cy="{p3['y']}" r="26" fill="#ef4444" stroke="#fff" stroke-width="5"/></g>
      </svg>
      <!-- HTML Pin Labels (auto-wrap, never overflow) -->
      <div class="map-pin-card" style="left:{p1['x']-130}px; top:{p1['y']+36}px;"><div class="mp-t">{esc(p1['label'])}</div><div class="mp-s">{esc(p1.get('sub',''))}</div></div>
      <div class="map-pin-card mp-gold" style="left:{p2['x']-150}px; top:{p2['y']+40}px;"><div class="mp-t">{esc(p2['label'])}</div><div class="mp-s">{esc(p2.get('sub',''))}</div></div>
      <div class="map-pin-card mp-red" style="left:{p3['x']-140}px; top:{p3['y']+38}px;"><div class="mp-t">{esc(p3['label'])}</div><div class="mp-s">{esc(p3.get('sub',''))}</div></div>
      {f'<div class="char-slot" id="{c_id}" style="right: 90px; top: 80px; width: 250px; height: 320px;"></div>' if sc.get('char') else ''}
    </div>
    <div class="ui-fixed">
      <div class="doc-tag" style="left:84px; top:68px;"><div class="doc-bar gold"></div><div><div class="doc-title">{esc(sc.get('title','BẢN ĐỒ DỊCH CHUYỂN'))}</div><div class="doc-sub">{esc(sc.get('subtitle',''))}</div></div></div>
      <div class="vignette"></div>
    </div>
  </div>"""
        return markup, chars

    if stype == "scale-balance":
        tilt = float(sc.get("tilt", -14))  # negative = left heavier, positive = right heavier
        markup = f"""
  <div class="scene" id="{sid}" style="background:radial-gradient(circle at 50% 40%, #1c2433 0%, #090d16 100%);">
    <div class="cam" id="{sid}-cam">
      <div class="scale-header">
        <div class="scale-kicker">{esc(sc.get('kicker','BÀI TOÁN ĐÁNH ĐỔI'))}</div>
        <div class="scale-title">{esc(sc.get('title','CÁN CÂN CHI PHÍ & LỢI ÍCH'))}</div>
      </div>
      <svg class="layer" viewBox="0 0 1920 1080">
        <!-- Center Pillar -->
        <rect x="936" y="420" width="48" height="470" rx="8" fill="#eab308" stroke="#111" stroke-width="6"/>
        <path d="M780,920 L1140,920 L1080,870 L840,870 Z" fill="#ca8a04" stroke="#111" stroke-width="6"/>
        <circle cx="960" cy="420" r="32" fill="#fde047" stroke="#111" stroke-width="6"/>
        <!-- Rotating Beam Group -->
        <g id="{sid}-beam" style="transform-origin:960px 420px;">
          <rect x="380" y="408" width="1160" height="24" rx="10" fill="#facc15" stroke="#111" stroke-width="6"/>
          <!-- Left Pan -->
          <line x1="460" y1="432" x2="380" y2="620" stroke="#e2e8f0" stroke-width="5"/>
          <line x1="460" y1="432" x2="540" y2="620" stroke="#e2e8f0" stroke-width="5"/>
          <path d="M310,620 Q460,680 610,620 Z" fill="#eab308" stroke="#111" stroke-width="6"/>
          <!-- Right Pan -->
          <line x1="1460" y1="432" x2="1380" y2="620" stroke="#e2e8f0" stroke-width="5"/>
          <line x1="1460" y1="432" x2="1540" y2="620" stroke="#e2e8f0" stroke-width="5"/>
          <path d="M1310,620 Q1460,680 1610,620 Z" fill="#eab308" stroke="#111" stroke-width="6"/>
        </g>
      </svg>
      <!-- Left & Right Weight Cards -->
      <div class="weight-card" id="{sid}-wl" style="left:220px; bottom:180px; border-color:#ef4444;">
        <div class="wc-val" style="color:#ef4444;">{esc(sc.get('left_val','$10 TỶ'))}</div>
        <div class="wc-lbl">{esc(sc.get('left_label','HẠ TẦNG TEXAS'))}</div>
      </div>
      <div class="weight-card" id="{sid}-wr" style="right:220px; bottom:180px; border-color:#38bdf8;">
        <div class="wc-val" style="color:#38bdf8;">{esc(sc.get('right_val','ƯU ĐÃI'))}</div>
        <div class="wc-lbl">{esc(sc.get('right_label','LỜI MỜI FLORIDA'))}</div>
      </div>
    </div>
    <div class="ui-fixed"><div class="red-flash" id="{sid}-flash"></div><div class="vignette"></div></div>
  </div>"""
        return markup, chars

    if stype == "breaking-news":
        c_id = f"{sid}-c1"
        if sc.get("char"):
            chars.append((c_id, sc["char"]))
        markup = f"""
  <div class="scene" id="{sid}" style="background:#0c1938;">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        <defs><linearGradient id="bnG{idx}" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#0f2557"/><stop offset="100%" stop-color="#08122b"/></linearGradient></defs>
        <rect width="1920" height="1080" fill="url(#bnG{idx})"/>
        <circle cx="960" cy="480" r="460" fill="none" stroke="#38bdf8" stroke-width="3" opacity="0.2"/>
        <circle cx="960" cy="480" r="320" fill="none" stroke="#38bdf8" stroke-width="3" opacity="0.25"/>
      </svg>
      <div class="char-slot" id="{c_id}" style="left: 220px; top: 240px; width: 420px; height: 540px;"></div>
      <!-- Anchor Desk -->
      <svg class="layer" viewBox="0 0 1920 1080" style="pointer-events:none;">
        <path d="M80,740 L1840,740 L1920,930 L0,930 Z" fill="#1e293b" stroke="#0f172a" stroke-width="8"/>
        <rect x="80" y="740" width="1760" height="22" fill="#38bdf8"/>
      </svg>
      <!-- Right OTS News Box -->
      <div class="news-ots" id="{sid}-ots">
        <div class="ots-tag">{esc(sc.get('ots_tag','TIN NÓNG'))}</div>
        <div class="ots-big">{esc(sc.get('ots_val','20,000+'))}</div>
        <div class="ots-desc">{esc(sc.get('ots_desc','NHÂN SỰ & NHÀ MÁY TẠI TEXAS'))}</div>
      </div>
    </div>
    <div class="ui-fixed">
      <div class="live-pill"><span class="live-dot"></span> LIVE · {esc(sc.get('channel','BẢN TIN KINH TẾ'))}</div>
      <div class="news-banner">
        <div class="nb-red">BREAKING NEWS</div>
        <div class="nb-main">{esc(sc.get('headline','TIÊU ĐỀ BẢN TIN'))}</div>
      </div>
    </div>
  </div>"""
        return markup, chars

    if stype == "podcast-studio":
        c_l, c_r = f"{sid}-left", f"{sid}-right"
        if sc.get("left"):
            chars.append((c_l, sc["left"]))
        if sc.get("right"):
            chars.append((c_r, sc["right"]))
        markup = f"""
  <div class="scene" id="{sid}" style="background:#261a14;">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        <rect width="1920" height="1080" fill="#2d1e16"/>
        <!-- Acoustic foam tiles -->
        <g fill="#422c20" stroke="#1a110c" stroke-width="4">
          <rect x="120" y="180" width="320" height="460"/><rect x="1480" y="180" width="320" height="460"/>
        </g>
        <!-- Glowing ON AIR Sign -->
        <rect x="800" y="90" width="320" height="84" rx="12" fill="#dc2626" stroke="#111" stroke-width="6"/>
        <text x="960" y="148" text-anchor="middle" font-family="Barlow Condensed" font-size="52" font-weight="800" fill="#fff" letter-spacing="4">ON AIR</text>
        <!-- Waveform screen -->
        <rect x="640" y="230" width="640" height="220" rx="10" fill="#0f172a" stroke="#111" stroke-width="6"/>
        <polyline points="680,340 740,340 770,270 810,400 850,300 900,370 960,260 1020,410 1070,310 1120,360 1160,340 1240,340" fill="none" stroke="#4ade80" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
      <div class="char-slot" id="{c_l}" style="left: 260px; top: 300px; width: 400px; height: 520px;"></div>
      <div class="char-slot" id="{c_r}" style="left: 1260px; top: 300px; width: 400px; height: 520px;"></div>
      <svg class="layer" viewBox="0 0 1920 1080" style="pointer-events:none;">
        <rect x="140" y="790" width="1640" height="290" rx="12" fill="#1e1b18" stroke="#0c0a09" stroke-width="8"/>
        <!-- Podcast Mics -->
        <path d="M560,790 L610,670 L660,680" fill="none" stroke="#64748b" stroke-width="10" stroke-linecap="round"/>
        <rect x="645" y="655" width="46" height="28" rx="10" fill="#111"/>
        <path d="M1360,790 L1310,670 L1260,680" fill="none" stroke="#64748b" stroke-width="10" stroke-linecap="round"/>
        <rect x="1229" y="655" width="46" height="28" rx="10" fill="#111"/>
      </svg>
    </div>
    <div class="ui-fixed">
      <div class="rel-strip">
        <div class="rel-pill">{esc(sc.get('left_label','HOST'))}</div><div class="rel-dots"></div><div class="rel-pill" style="border-color:#4ade80;color:#86efac;">{esc(sc.get('right_label','KHÁCH MỜI'))}</div>
      </div>
      <div class="speech" id="{sid}-bub-left" style="left: 120px; top: 185px;"></div>
      <div class="speech" id="{sid}-bub-right" style="right: 120px; top: 185px; background:#f0fdf4; border-color:#15803d;"></div>
      <div class="vignette"></div>
    </div>
  </div>"""
        return markup, chars

    if stype == "stage-podium":
        c_id = f"{sid}-c1"
        if sc.get("char"):
            chars.append((c_id, sc["char"]))
        markup = f"""
  <div class="scene" id="{sid}" style="background:#080d0b;">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        <defs><linearGradient id="stB{idx}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#fde047" stop-opacity="0.26"/><stop offset="100%" stop-color="#000" stop-opacity="0"/></linearGradient></defs>
        <rect width="1920" height="1080" fill="#09120e"/>
        <polygon points="740,0 1180,0 1440,1080 480,1080" fill="url(#stB{idx})"/>
      </svg>
      <div class="char-slot" id="{c_id}" style="left: 760px; top: 260px; width: 400px; height: 520px;"></div>
      <svg class="layer" viewBox="0 0 1920 1080" style="pointer-events:none;">
        <!-- Podium -->
        <rect x="760" y="690" width="400" height="390" rx="10" fill="#1e293b" stroke="#090d16" stroke-width="8"/>
        <rect x="720" y="665" width="480" height="44" rx="8" fill="#334155" stroke="#090d16" stroke-width="7"/>
        <circle cx="960" cy="830" r="56" fill="#0f172a" stroke="#facc15" stroke-width="5"/>
        <text x="960" y="844" text-anchor="middle" font-family="Barlow Condensed" font-size="34" font-weight="800" fill="#facc15">{esc(sc.get('podium_badge','KEYNOTE'))}</text>
      </svg>
    </div>
    <div class="ui-fixed">
      <div class="doc-tag" style="left:90px; bottom:90px;"><div class="doc-bar gold"></div><div><div class="doc-title">{esc(sc.get('speaker_name','DIỄN GIẢ'))}</div><div class="doc-sub">{esc(sc.get('speaker_role',''))}</div></div></div>
      <div class="speech" id="{sid}-bub" style="right: 140px; top: 160px;"></div>
      <div class="vignette"></div>
    </div>
  </div>"""
        return markup, chars

    if stype == "timeline-strip":
        milestones = sc.get("milestones", [
            {"year": "2020", "title": "MỐC 1", "desc": "Sự kiện mở đầu"},
            {"year": "2023", "title": "MỐC 2", "desc": "Bước ngoặt lớn"},
            {"year": "2026", "title": "MỐC 3", "desc": "Kết quả hiện tại"}
        ])[:4]
        cards = "".join(
            f'<div class="tl-node" id="{sid}-n{k}"><div class="tl-year">{esc(m["year"])}</div><div class="tl-dot"></div><div class="tl-card"><div class="tl-ct">{esc(m["title"])}</div><div class="tl-cd">{esc(m.get("desc",""))}</div></div></div>'
            for k, m in enumerate(milestones)
        )
        markup = f"""
  <div class="scene" id="{sid}" style="background:#0f172a;">
    <div class="cam" id="{sid}-cam">
      <div class="tl-wrap">
        <div class="tl-kicker">{esc(sc.get('kicker','DÒNG THỜI GIAN'))}</div>
        <div class="tl-title">{esc(sc.get('title','CHẶNG ĐƯỜNG THAY ĐỔI'))}</div>
        <div class="tl-rail"><div class="tl-line"></div>{cards}</div>
      </div>
    </div>
    <div class="ui-fixed"><div class="vignette"></div></div>
  </div>"""
        return markup, chars

    # =========================================================================
    # ORIGINAL 7 SCENE TYPES (v2 kept intact)
    # =========================================================================
    if stype in ("office-space", "hero-stage"):
        c_id = f"{sid}-c1"
        if sc.get("char"):
            chars.append((c_id, sc["char"]))
        tag_t, tag_s = esc(sc.get("tag_title", "")), esc(sc.get("tag_sub", ""))
        hud_l, hud_v = esc(sc.get("hud_label", "")), esc(sc.get("hud_value", ""))
        backdrop = sc.get("backdrop", "mars" if stype == "office-space" else "whitehouse")
        prop_svg = build_prop_svg(sc.get("prop", "coin"), sc.get("prop_label", ""))
        markup = f"""
  <div class="scene" id="{sid}">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        {build_backdrop_svg(idx, backdrop)}
        <g stroke="#1c2333" stroke-width="18" opacity="0.88"><line x1="0" y1="680" x2="1920" y2="680"/><line x1="480" y1="0" x2="480" y2="680"/><line x1="960" y1="0" x2="960" y2="680"/><line x1="1440" y1="0" x2="1440" y2="680"/></g>
        <rect x="0" y="680" width="1920" height="400" fill="#171b24"/>
      </svg>
      <div class="char-slot" id="{c_id}" style="left: 310px; top: 320px; width: 440px; height: 560px;"></div>
      <svg class="layer" viewBox="0 0 1920 1080" style="pointer-events:none;">
        <rect x="140" y="790" width="1640" height="290" rx="14" fill="#262c38" stroke="#0d0f14" stroke-width="8"/>
        <rect x="140" y="790" width="1640" height="32" fill="#374052" stroke="#0d0f14" stroke-width="6"/>
        {prop_svg}
      </svg>
    </div>
    <div class="ui-fixed">
      {f'<div class="doc-tag" id="{sid}-tag" style="left: 96px; bottom: 78px; opacity:0;"><div class="doc-bar"></div><div><div class="doc-title">{tag_t}</div><div class="doc-sub">{tag_s}</div></div></div>' if tag_t else ''}
      {f'<div class="hud-counter" id="{sid}-hud" style="right: 90px; top: 76px; opacity:0;"><div class="hud-label">{hud_l}</div><div class="hud-val">{hud_v}</div></div>' if hud_v else ''}
      <div class="red-flash" id="{sid}-flash"></div><div class="vignette"></div>
    </div>
  </div>"""
        return markup, chars

    if stype == "office-ceo":
        c_left, c_right = f"{sid}-left", f"{sid}-right"
        if sc.get("left"):
            chars.append((c_left, sc["left"]))
        if sc.get("right"):
            chars.append((c_right, sc["right"]))
        markup = f"""
  <div class="scene" id="{sid}" style="background:#e5e7eb;">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        <rect width="1920" height="1080" fill="#dfe4ea"/>
        <rect x="340" y="110" width="1460" height="620" fill="#f1f5f9" stroke="#334155" stroke-width="10"/>
        <line x1="840" y1="110" x2="840" y2="730" stroke="#334155" stroke-width="8"/><line x1="1340" y1="110" x2="1340" y2="730" stroke="#334155" stroke-width="8"/>
        <rect x="520" y="150" width="240" height="58" rx="6" fill="#0f766e" stroke="#111" stroke-width="4"/>
        <text x="640" y="190" text-anchor="middle" font-family="Barlow Condensed" font-size="38" font-weight="800" fill="#fff">{esc(sc.get('bg_sign','SUPPORT'))}</text>
        <rect x="95" y="250" width="180" height="210" rx="8" fill="#fff" stroke="#111" stroke-width="5"/>
        <rect x="95" y="250" width="180" height="58" rx="6" fill="#dc2626" stroke="#111" stroke-width="5"/>
        <text x="185" y="292" text-anchor="middle" font-family="Barlow Condensed" font-size="38" font-weight="800" fill="#fff">{esc(sc.get('calendar','2026'))}</text>
        <rect x="0" y="730" width="1920" height="350" fill="#cbd5e1"/>
        <rect x="1150" y="340" width="380" height="470" rx="60" fill="#1e293b" stroke="#0f172a" stroke-width="8"/>
      </svg>
      <div class="char-slot" id="{c_left}" style="left: 380px; top: 320px; width: 400px; height: 520px;"></div>
      <div class="char-slot" id="{c_right}" style="left: 1140px; top: 320px; width: 400px; height: 520px;"></div>
      <svg class="layer" viewBox="0 0 1920 1080" style="pointer-events:none;">
        <rect x="960" y="760" width="840" height="320" rx="10" fill="#334155" stroke="#0f172a" stroke-width="8"/>
        <rect x="1240" y="795" width="260" height="46" rx="6" fill="#111"/>
        <text x="1370" y="828" text-anchor="middle" font-family="Barlow Condensed" font-size="28" font-weight="800" fill="#facc15">{esc(sc.get('desk_label','CEO'))}</text>
      </svg>
    </div>
    <div class="ui-fixed">
      {f'<div class="hud-counter" id="{sid}-hud" style="right: 84px; top: 68px; opacity:0;"><div class="hud-label">{esc(sc.get("hud_label",""))}</div><div class="hud-val">{esc(sc.get("hud_value",""))}</div></div>' if sc.get("hud_value") else ''}
      <div class="speech" id="{sid}-bub-left" style="left: 120px; top: 68px;"></div>
      <div class="speech" id="{sid}-bub-right" style="right: 120px; top: 225px; background:#fff1f2; border-color:#991b1b;"></div>
      <div class="red-flash" id="{sid}-flash"></div>
    </div>
  </div>"""
        return markup, chars

    if stype == "black-card":
        words = sc.get("text", "").split()
        hl_from = int(sc.get("highlight_from", max(1, len(words) // 2)))
        spans = "".join(f'<span class="pw{" hl" if i >= hl_from else ""}">{esc(w)}</span>' for i, w in enumerate(words))
        return f'\n  <div class="scene black-card" id="{sid}"><div class="bc-glow" id="{sid}-glow"></div><div class="punch-text" id="{sid}-punch">{spans}</div></div>', chars

    if stype == "dinner-talk":
        c_left, c_right = f"{sid}-left", f"{sid}-right"
        if sc.get("left"):
            chars.append((c_left, sc["left"]))
        if sc.get("right"):
            chars.append((c_right, sc["right"]))
        markup = f"""
  <div class="scene" id="{sid}">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        <defs><radialGradient id="lGl{idx}" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#ffcf70" stop-opacity="0.72"/><stop offset="100%" stop-color="#000" stop-opacity="0"/></radialGradient></defs>
        <rect width="1920" height="1080" fill="#1b120e"/>
        <path d="M0,0 L170,0 L130,1080 L0,1080 Z" fill="#5e1318" stroke="#1a0507" stroke-width="6"/>
        <path d="M1920,0 L1750,0 L1790,1080 L1920,1080 Z" fill="#5e1318" stroke="#1a0507" stroke-width="6"/>
        <rect x="740" y="100" width="440" height="360" rx="8" fill="#0d172a" stroke="#36241b" stroke-width="12"/>
        <line x1="960" y1="100" x2="960" y2="460" stroke="#36241b" stroke-width="10"/><line x1="740" y1="280" x2="1180" y2="280" stroke="#36241b" stroke-width="10"/>
        <rect x="210" y="420" width="380" height="460" rx="50" fill="#7c1920" stroke="#140708" stroke-width="8"/>
        <rect x="1310" y="420" width="400" height="460" rx="50" fill="#7c1920" stroke="#140708" stroke-width="8"/>
      </svg>
      <div class="char-slot" id="{c_left}" style="left: 260px; top: 310px; width: 400px; height: 520px;"></div>
      <div class="char-slot" id="{c_right}" style="left: 1260px; top: 300px; width: 420px; height: 540px;"></div>
      <svg class="layer" viewBox="0 0 1920 1080" style="pointer-events:none;">
        <ellipse cx="960" cy="845" rx="690" ry="120" fill="#e7dfd1" stroke="#111" stroke-width="8"/>
        <rect x="270" y="845" width="1380" height="240" fill="#d3c9b8" stroke="#111" stroke-width="8"/>
        <circle cx="960" cy="770" r="145" fill="url(#lGl{idx})" opacity="0.8"/>
      </svg>
    </div>
    <div class="ui-fixed">
      {f'<div class="doc-tag" id="{sid}-loc" style="left: 84px; top: 68px;"><div class="doc-bar gold"></div><div><div class="doc-title">{esc(sc.get("loc_title",""))}</div><div class="doc-sub">{esc(sc.get("loc_sub",""))}</div></div></div>' if sc.get("loc_title") else ''}
      <div class="paper-card" id="{sid}-paper" style="opacity:0;"><div class="paper-lbl">{esc(sc.get("paper_label",""))}</div><div class="paper-val">{esc(sc.get("paper_value",""))}</div></div>
      <div class="rel-strip"><div class="rel-pill">{esc(sc.get("left_label","A"))}</div><div class="rel-dots"></div><div class="rel-pill" style="border-color:#ef4444;color:#fca5a5;">{esc(sc.get("right_label","B"))}</div></div>
      <div class="speech" id="{sid}-bub-left" style="left: 140px; top: 205px;"></div>
      <div class="speech" id="{sid}-bub-right" style="right: 140px; top: 195px; background:#fff1f2; border-color:#991b1b;"></div>
      <div class="red-flash" id="{sid}-flash"></div><div class="vignette"></div>
    </div>
  </div>"""
        return markup, chars

    if stype == "paper-chart":
        c_id = f"{sid}-c1"
        if sc.get("char"):
            chars.append((c_id, sc["char"]))
        b1 = sc.get("bar1", {"label": "A", "value": "80%", "height": 520, "color": "#dc2626"})
        b2 = sc.get("bar2", {"label": "B", "value": "20%", "height": 140, "color": "#16a34a"})
        h1, h2 = int(b1.get("height", 520)), int(b2.get("height", 140))
        y1, y2 = 880 - h1, 880 - h2
        markup = f"""
  <div class="scene paper-bg" id="{sid}">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        <defs><pattern id="gp{idx}" width="60" height="60" patternUnits="userSpaceOnUse"><path d="M 60 0 L 0 0 0 60" fill="none" stroke="#c8c1b0" stroke-width="1.5" opacity="0.5"/></pattern></defs>
        <rect width="1920" height="1080" fill="url(#gp{idx})"/>
        <line x1="180" y1="880" x2="1140" y2="880" stroke="#18181b" stroke-width="7"/>
        <g><rect id="{sid}-b1" x="300" y="{y1}" width="230" height="{h1}" fill="{esc(b1.get('color','#dc2626'))}" stroke="#111" stroke-width="6"/><text x="415" y="{y1 - 24}" text-anchor="middle" font-family="Barlow Condensed" font-size="68" font-weight="800" fill="{esc(b1.get('color','#dc2626'))}">{esc(b1.get('value',''))}</text><text x="415" y="940" text-anchor="middle" font-family="IBM Plex Mono" font-size="26" font-weight="700" fill="#27272a">{esc(b1.get('label',''))}</text></g>
        <g><rect id="{sid}-b2" x="750" y="{y2}" width="230" height="{h2}" fill="{esc(b2.get('color','#16a34a'))}" stroke="#111" stroke-width="6"/><text x="865" y="{y2 - 24}" text-anchor="middle" font-family="Barlow Condensed" font-size="68" font-weight="800" fill="{esc(b2.get('color','#16a34a'))}">{esc(b2.get('value',''))}</text><text x="865" y="940" text-anchor="middle" font-family="IBM Plex Mono" font-size="26" font-weight="700" fill="#27272a">{esc(b2.get('label',''))}</text></g>
      </svg>
      <div class="char-slot" id="{c_id}" style="left: 1320px; top: 340px; width: 420px; height: 540px;"></div>
    </div>
    <div class="ui-fixed">
      <div class="paper-hdr">
        <div class="paper-kicker">{esc(sc.get('kicker',''))}</div>
        <div class="paper-title">{esc(sc.get('title',''))}</div>
      </div>
      {f'<div class="hud-counter" id="{sid}-stamp" style="right: 90px; top: 68px; max-width: 520px; opacity:0; border-color:#dc2626;"><div class="hud-label" style="color:#fca5a5;">{esc(sc.get("stamp_label",""))}</div><div class="hud-val">{esc(sc.get("stamp_value",""))}</div></div>' if sc.get("stamp_value") else ''}
      <div class="red-flash" id="{sid}-flash"></div>
    </div>
  </div>"""
        return markup, chars

    if stype == "corkboard":
        c_id = f"{sid}-c1"
        if sc.get("char"):
            chars.append((c_id, sc["char"]))
        ev_items = sc.get("evidence", []) or [sc.get("note", "DỮ LIỆU QUAN TRỌNG")]
        ev_html = "".join(f'<div class="ev-row"><span class="ev-dot"></span><span>{esc(item)}</span></div>' for item in ev_items[:4])
        markup = f"""
  <div class="scene" id="{sid}" style="background:#523722;">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080"><rect width="1920" height="1080" fill="#5e4128"/><line x1="280" y1="260" x2="640" y2="480" stroke="#dc2626" stroke-width="7" stroke-dasharray="14 10"/></svg>
      <div class="cork-note"><div class="cork-pin"></div><div class="cork-note-text">{esc(sc.get('note',''))}</div></div>
      <div class="cork-folder">
        <div class="cork-badge">{esc(sc.get('badge','TOP SECRET'))}</div>
        <div class="cork-header">{esc(sc.get('folder_title','HỒ SƠ ĐIỀU TRA'))}</div>
        <div class="cork-body">
          <div class="cork-polaroid"><div class="cork-photo-box"><div class="char-slot" id="{c_id}" style="left: 16px; top: 10px; width: 280px; height: 340px;"></div></div><div class="cork-caption">{esc(sc.get('caption','HỒ SƠ LIÊN QUAN'))}</div></div>
          <div class="cork-evidence"><div class="ev-head">{esc(sc.get('evidence_title','ĐIỂM NỔI BẬT'))}</div>{ev_html}</div>
        </div>
      </div>
    </div>
    <div class="ui-fixed"><div class="red-flash" id="{sid}-flash"></div><div class="vignette"></div></div>
  </div>"""
        return markup, chars

    # Default: spotlight-title
    visual = sc.get("visual", "coin")
    c_id = f"{sid}-c1"
    if visual == "char" and sc.get("char"):
        chars.append((c_id, sc["char"]))
    coin_lbl = esc(sc.get("coin_label", "$COIN"))
    center_svg = f"""<g id="{sid}-hero" transform="translate(960, 690)"><circle cx="0" cy="0" r="210" fill="#facc15" opacity="0.18"/><circle cx="0" cy="0" r="155" fill="#eab308" stroke="#111" stroke-width="9"/><circle cx="0" cy="0" r="126" fill="#fde047" stroke="#a16207" stroke-width="6"/><text x="0" y="18" text-anchor="middle" font-family="Barlow Condensed" font-size="78" font-weight="800" fill="#713f12">{coin_lbl}</text></g>""" if visual == "coin" else ""
    markup = f"""
  <div class="scene" id="{sid}" style="background:#08090e;">
    <div class="cam" id="{sid}-cam">
      <svg class="layer" viewBox="0 0 1920 1080">
        <defs><linearGradient id="spB{idx}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#fff" stop-opacity="0.22"/><stop offset="100%" stop-color="#ff6b3d" stop-opacity="0"/></linearGradient></defs>
        <rect width="1920" height="1080" fill="#090b12"/><polygon points="780,0 1140,0 1380,1080 540,1080" fill="url(#spB{idx})"/>{center_svg}
      </svg>
      {f'<div class="char-slot" id="{c_id}" style="left: 750px; top: 430px; width: 420px; height: 540px;"></div>' if visual == 'char' else ''}
    </div>
    <div class="ui-fixed">
      <div class="hero-title-wrap" id="{sid}-title" style="opacity:0;"><div class="hero-kicker">{esc(sc.get('kicker',''))}</div><div class="hero-title">{esc(sc.get('title_main',''))} <span>{esc(sc.get('title_accent',''))}</span></div></div>
      <div class="red-flash" id="{sid}-flash"></div><div class="vignette"></div>
    </div>
  </div>"""
    return markup, chars


def compile_html(proj, sb):
    theme_name, base_variant = check_anti_repeat(sb, proj)
    tpath = os.path.join(proj, "assets", "timing.json")
    if not os.path.exists(tpath):
        sys.exit(f"Thiếu {tpath}. Hãy chạy build_voiceover.py và mix_audio.py trước.")
    timing = json.load(open(tpath, encoding="utf-8-sig"))
    sents, total = timing["sentences"], float(timing["total"])
    th = THEMES.get(theme_name, THEMES["midnight-thriller"])

    scenes_html, all_chars, scene_plans, sfx_tags = [], [], [], []
    s_idx, sfx_count = 0, 0
    track_cycle = [10, 11, 12]
    dur_map = {"sfx_whoosh.wav": 0.8, "sfx_hit.wav": 1.5, "sfx_ping.wav": 0.6, "sfx_click.wav": 0.2}

    for i, sc in enumerate(sb["scenes"]):
        markup, chars = build_scene_html(i, sc, th, variant=(base_variant + i) % 10)
        scenes_html.append(markup)
        all_chars.extend(chars)
        beat_times = []
        for b in sc.get("beats", []):
            if b.get("text"):
                beat_times.append((b, sents[s_idx]))
                s_idx += 1
        st = 0.0 if i == 0 else max(0.0, beat_times[0][1]["start"] - 0.22)
        en = total if i == len(sb["scenes"]) - 1 else min(total, beat_times[-1][1]["end"] + min(0.55, beat_times[-1][1]["pause_after"] * 0.65))
        if sc.get("sfx"):
            sfx_count += 1
            sf = sc["sfx"]
            tr = track_cycle[(sfx_count - 1) % len(track_cycle)]
            sfx_tags.append(f'  <audio id="sfx{sfx_count}" src="assets/{esc(sf)}" data-start="{round(st + 0.04, 2)}" data-duration="{dur_map.get(sf, 0.8)}" data-track-index="{tr}" data-volume="0.58"></audio>')
        scene_plans.append({"sid": f"sc{i}", "type": sc["type"], "start": round(st, 3), "end": round(en, 3), "sc": sc, "beats": [{"cfg": b, "start": bt["start"], "end": bt["end"]} for b, bt in beat_times]})

    for i in range(len(scene_plans) - 1):
        scene_plans[i]["end"] = scene_plans[i + 1]["start"]

    cast_lib_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cast-library.js")
    cast_lib_js = open(cast_lib_path, encoding="utf-8").read() if os.path.exists(cast_lib_path) else ""
    studio_lib_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene-studio.js")
    studio_lib_js = open(studio_lib_path, encoding="utf-8").read() if os.path.exists(studio_lib_path) else ""

    html_out = f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{esc(sb.get("title", "Explained Cartoon Story HYD v3"))}</title>
<style>
@font-face {{ font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-Medium.ttf") format("truetype"); font-weight: 500; }}
@font-face {{ font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-Bold.ttf") format("truetype"); font-weight: 700; }}
@font-face {{ font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-ExtraBold.ttf") format("truetype"); font-weight: 800; }}
@font-face {{ font-family: "Barlow Condensed"; src: url("assets/fonts/BarlowCondensed-Bold.ttf") format("truetype"); font-weight: 700; }}
@font-face {{ font-family: "Barlow Condensed"; src: url("assets/fonts/BarlowCondensed-ExtraBold.ttf") format("truetype"); font-weight: 800; }}
@font-face {{ font-family: "IBM Plex Mono"; src: url("assets/fonts/IBMPlexMono-Regular.ttf") format("truetype"); font-weight: 400; }}
@font-face {{ font-family: "IBM Plex Mono"; src: url("assets/fonts/IBMPlexMono-Bold.ttf") format("truetype"); font-weight: 700; }}
:root {{ --bg: {th['bg']}; --acc: {th['accent']}; --acc2: {th['accent2']}; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: 1920px; height: 1080px; overflow: hidden; background: var(--bg); font-family: "Be Vietnam Pro", sans-serif; color: #f5f5f5; text-rendering: geometricPrecision; -webkit-font-smoothing: antialiased; }}
#root {{ position: relative; width: 1920px; height: 1080px; overflow: hidden; background: var(--bg); }}
.scene {{ position: absolute; inset: 0; width: 1920px; height: 1080px; overflow: hidden; opacity: 0; visibility: hidden; }}
.cam, .layer, .ui-fixed {{ position: absolute; inset: 0; width: 1920px; height: 1080px; }}
.cam {{ transform-origin: 50% 50%; will-change: transform; backface-visibility: hidden; }}
.ui-fixed {{ pointer-events: none; }}
.paper-hdr {{ position: absolute; left: 110px; top: 68px; max-width: 1160px; }}
.paper-kicker {{ font-family: "IBM Plex Mono", monospace; font-size: 24px; font-weight: 700; color: #78716c; letter-spacing: 1.5px; text-transform: uppercase; }}
.paper-title {{ font-family: "Barlow Condensed", sans-serif; font-size: 64px; font-weight: 800; color: #141414; line-height: 1.16; margin-top: 8px; text-transform: uppercase; }}
.vignette {{ position: absolute; inset: 0; background: radial-gradient(ellipse at center, rgba(0,0,0,0) 48%, rgba(0,0,0,0.65) 100%); }}
.red-flash {{ position: absolute; inset: 0; background: radial-gradient(circle, rgba(239,68,68,0.08) 25%, rgba(220,38,38,0.58) 100%); opacity: 0; }}
.doc-tag {{ position: absolute; display: inline-flex; align-items: center; gap: 14px; background: {th['card']}; border: 2px solid rgba(255,255,255,0.18); padding: 12px 22px 12px 16px; border-radius: 6px; box-shadow: 0 10px 28px rgba(0,0,0,0.55); }}
.doc-bar {{ width: 7px; height: 42px; border-radius: 3px; background: var(--acc); }}
.doc-bar.gold {{ background: var(--acc2); }}
.doc-title {{ font-family: "Barlow Condensed", sans-serif; font-size: 38px; font-weight: 800; letter-spacing: 1.5px; line-height: 1; color: #fff; text-transform: uppercase; }}
.doc-sub {{ font-family: "IBM Plex Mono", monospace; font-size: 18px; color: #a3a3a3; margin-top: 4px; }}
.hud-counter {{ position: absolute; background: rgba(18,18,22,0.95); border: 3px solid #111; border-radius: 10px; padding: 14px 30px; text-align: center; box-shadow: 0 14px 32px rgba(0,0,0,0.65); width: fit-content; min-width: 280px; max-width: 680px; }}
.hud-label {{ font-family: "IBM Plex Mono", monospace; font-size: 20px; font-weight: 700; letter-spacing: 1.5px; color: #d4d4d8; text-transform: uppercase; white-space: nowrap; }}
.hud-val {{ font-family: "Barlow Condensed", sans-serif; font-size: 62px; font-weight: 800; line-height: 1.08; color: #ef4444; white-space: nowrap; }}
.black-card {{ background: #040405; display: flex; align-items: center; justify-content: center; }}
.bc-glow {{ position: absolute; inset: 0; background: radial-gradient(circle at 50% 50%, rgba(255,77,54,0.22) 0%, rgba(4,4,5,0) 68%); opacity: 0.25; pointer-events: none; }}
.punch-text {{ position: relative; z-index: 2; font-size: 64px; font-weight: 800; font-style: italic; color: #fff; text-align: center; max-width: 1440px; line-height: 1.32; }}
.punch-text .pw {{ display: inline-block; opacity: 0; margin: 0 8px; }}
.punch-text .hl {{ color: var(--acc); }}
.speech {{ position: absolute; background: #fffdf7; color: #111; border: 5px solid #111; border-radius: 22px; padding: 16px 26px; font-size: 31px; font-weight: 800; line-height: 1.25; box-shadow: 0 12px 24px rgba(0,0,0,0.45); max-width: 560px; opacity: 0; }}
.paper-card {{ position: absolute; left: 0; right: 0; bottom: 168px; margin: 0 auto; width: fit-content; min-width: 380px; max-width: 820px; background: #fffdf5; border: 6px solid #111; border-radius: 10px; padding: 18px 34px; text-align: center; box-shadow: 0 16px 36px rgba(0,0,0,0.65); }}
.paper-lbl {{ font-family: "IBM Plex Mono", monospace; font-size: 20px; font-weight: 700; color: #52525b; white-space: nowrap; }}
.paper-val {{ font-family: "Barlow Condensed", sans-serif; font-size: 64px; font-weight: 800; color: #dc2626; line-height: 1.08; margin-top: 4px; white-space: nowrap; }}
.paper-bg {{ background: radial-gradient(circle at 50% 45%, #f5f2ea 0%, #dfd9ca 100%); color: #141414; }}
.rel-strip {{ position: absolute; bottom: 64px; left: 190px; right: 190px; display: flex; align-items: center; justify-content: space-between; }}
.rel-pill {{ background: rgba(14,15,18,0.92); border: 2px solid rgba(255,255,255,0.2); padding: 10px 24px; font-family: "Barlow Condensed", sans-serif; font-size: 34px; font-weight: 800; letter-spacing: 1.5px; color: #fff; border-radius: 4px; }}
.rel-dots {{ flex: 1; height: 0; border-top: 4px dashed rgba(255,255,255,0.65); margin: 0 22px; }}
.hero-title-wrap {{ position: absolute; top: 82px; left: 0; right: 0; text-align: center; }}
.hero-kicker {{ font-family: "IBM Plex Mono", monospace; font-size: 26px; font-weight: 700; letter-spacing: 6px; color: var(--acc); text-transform: uppercase; margin-bottom: 14px; }}
.hero-title {{ font-family: "Barlow Condensed", sans-serif; font-size: 136px; font-weight: 800; line-height: 0.95; letter-spacing: 3px; color: #fff; text-transform: uppercase; text-shadow: 0 14px 40px rgba(0,0,0,0.85); }}
.hero-title span {{ color: var(--acc); }}
.char-slot {{ position: absolute; transform-origin: 50% 85%; }}
.char-slot svg {{ overflow: visible; display: block; }}
/* Corkboard */
.cork-note {{ position: absolute; left: 86px; top: 215px; width: 350px; min-height: 230px; background: #f5f0e2; border: 6px solid #111; padding: 36px 26px 26px; box-shadow: 0 16px 32px rgba(0,0,0,0.45); transform: rotate(-3deg); }}
.cork-pin {{ position: absolute; top: 12px; left: 50%; margin-left: -12px; width: 24px; height: 24px; border-radius: 50%; background: #dc2626; border: 4px solid #111; }}
.cork-note-text {{ font-family: "IBM Plex Mono", monospace; font-size: 26px; font-weight: 700; color: #18181b; line-height: 1.4; }}
.cork-folder {{ position: absolute; left: 490px; top: 145px; width: 1320px; height: 790px; background: #d6be8a; border: 7px solid #111; border-radius: 12px; padding: 48px 54px; display: flex; flex-direction: column; }}
.cork-badge {{ position: absolute; right: 44px; top: -32px; background: #dc2626; color: #fff; border: 5px solid #111; border-radius: 8px; padding: 10px 26px; font-family: "IBM Plex Mono", monospace; font-size: 26px; font-weight: 700; white-space: nowrap; }}
.cork-header {{ align-self: flex-start; background: #fffdf7; border: 5px solid #111; padding: 12px 30px; font-family: "Barlow Condensed", sans-serif; font-size: 52px; font-weight: 800; color: #111; margin-bottom: 34px; }}
.cork-body {{ display: flex; gap: 48px; flex: 1; }}
.cork-polaroid {{ width: 356px; background: #fff; border: 6px solid #111; padding: 18px 18px 24px; display: flex; flex-direction: column; }}
.cork-photo-box {{ position: relative; width: 308px; height: 360px; background: #23252b; border: 4px solid #111; overflow: hidden; }}
.cork-caption {{ margin-top: 18px; text-align: center; font-family: "IBM Plex Mono", monospace; font-size: 22px; font-weight: 700; color: #27272a; }}
.cork-evidence {{ flex: 1; background: rgba(255,253,247,0.92); border: 5px solid #111; border-radius: 8px; padding: 28px 34px; display: flex; flex-direction: column; justify-content: center; gap: 22px; }}
.ev-head {{ font-family: "IBM Plex Mono", monospace; font-size: 22px; font-weight: 700; color: #dc2626; border-bottom: 3px solid #111; padding-bottom: 10px; }}
.ev-row {{ display: flex; align-items: flex-start; gap: 16px; font-size: 30px; font-weight: 700; color: #18181b; line-height: 1.35; }}
.ev-dot {{ width: 16px; height: 16px; border-radius: 50%; background: #dc2626; border: 3px solid #111; margin-top: 12px; flex-shrink: 0; }}
/* NEW v3: Split VS */
.split-half {{ position: absolute; top: 0; bottom: 0; width: 50%; padding: 90px 80px; display: flex; flex-direction: column; align-items: center; text-align: center; }}
.split-left {{ left: 0; }}
.split-right {{ right: 0; }}
.split-kicker {{ font-family: "IBM Plex Mono", monospace; font-size: 24px; font-weight: 700; letter-spacing: 3px; color: #fde047; text-transform: uppercase; }}
.split-title {{ font-family: "Barlow Condensed", sans-serif; font-size: 112px; font-weight: 800; color: #fff; line-height: 1; margin-top: 10px; text-shadow: 0 8px 24px rgba(0,0,0,0.6); }}
.split-stat {{ margin-top: 26px; background: rgba(10,12,18,0.88); border: 4px solid #fff; border-radius: 12px; padding: 14px 36px; font-family: "Barlow Condensed", sans-serif; font-size: 74px; font-weight: 800; color: #fde047; }}
.split-sub {{ margin-top: 16px; font-size: 28px; font-weight: 600; color: #e2e8f0; max-width: 680px; }}
.split-divider {{ position: absolute; top: 0; bottom: 0; left: 956px; width: 8px; background: #111; }}
.vs-badge {{ position: absolute; left: 896px; top: 476px; width: 128px; height: 128px; border-radius: 50%; background: #facc15; color: #111; border: 7px solid #111; display: flex; align-items: center; justify-content: center; font-family: "Barlow Condensed", sans-serif; font-size: 68px; font-weight: 800; box-shadow: 0 14px 30px rgba(0,0,0,0.65); }}
/* NEW v3: Map Route */
.map-pin-card {{ position: absolute; background: rgba(15,23,42,0.94); border: 4px solid #38bdf8; border-radius: 10px; padding: 12px 22px; min-width: 240px; text-align: center; box-shadow: 0 12px 24px rgba(0,0,0,0.6); }}
.mp-gold {{ border-color: #facc15; }}
.mp-red {{ border-color: #ef4444; }}
.mp-t {{ font-family: "Barlow Condensed", sans-serif; font-size: 38px; font-weight: 800; color: #fff; }}
.mp-s {{ font-family: "IBM Plex Mono", monospace; font-size: 18px; font-weight: 700; color: #cbd5e1; margin-top: 4px; }}
/* NEW v3: Scale Balance */
.scale-header {{ position: absolute; top: 68px; left: 0; right: 0; text-align: center; }}
.scale-kicker {{ font-family: "IBM Plex Mono", monospace; font-size: 24px; font-weight: 700; letter-spacing: 4px; color: #facc15; }}
.scale-title {{ font-family: "Barlow Condensed", sans-serif; font-size: 86px; font-weight: 800; color: #fff; margin-top: 8px; }}
.weight-card {{ position: absolute; background: rgba(15,23,42,0.95); border: 5px solid #fff; border-radius: 12px; padding: 18px 34px; text-align: center; min-width: 340px; box-shadow: 0 16px 32px rgba(0,0,0,0.6); }}
.wc-val {{ font-family: "Barlow Condensed", sans-serif; font-size: 72px; font-weight: 800; line-height: 1; }}
.wc-lbl {{ font-family: "IBM Plex Mono", monospace; font-size: 22px; font-weight: 700; color: #e2e8f0; margin-top: 8px; }}
/* NEW v3: Breaking News */
.live-pill {{ position: absolute; left: 80px; top: 64px; display: inline-flex; align-items: center; gap: 12px; background: #dc2626; color: #fff; padding: 10px 24px; border-radius: 6px; font-family: "IBM Plex Mono", monospace; font-size: 24px; font-weight: 700; border: 3px solid #111; }}
.live-dot {{ width: 14px; height: 14px; border-radius: 50%; background: #fff; }}
.news-ots {{ position: absolute; right: 120px; top: 150px; width: 760px; background: rgba(15,23,42,0.94); border: 6px solid #38bdf8; border-radius: 14px; padding: 40px 44px; box-shadow: 0 20px 44px rgba(0,0,0,0.65); }}
.ots-tag {{ display: inline-block; background: #ef4444; color: #fff; padding: 6px 18px; border-radius: 4px; font-family: "IBM Plex Mono", monospace; font-size: 22px; font-weight: 700; }}
.ots-big {{ font-family: "Barlow Condensed", sans-serif; font-size: 118px; font-weight: 800; color: #facc15; line-height: 1; margin-top: 18px; }}
.ots-desc {{ font-size: 34px; font-weight: 700; color: #f8fafc; margin-top: 14px; line-height: 1.3; }}
.news-banner {{ position: absolute; left: 0; right: 0; bottom: 0; height: 120px; background: #f8fafc; display: flex; align-items: center; border-top: 6px solid #111; }}
.nb-red {{ background: #dc2626; color: #fff; height: 100%; padding: 0 42px; display: flex; align-items: center; font-family: "Barlow Condensed", sans-serif; font-size: 46px; font-weight: 800; letter-spacing: 2px; white-space: nowrap; }}
.nb-main {{ padding: 0 40px; font-family: "Barlow Condensed", sans-serif; font-size: 52px; font-weight: 800; color: #0f172a; text-transform: uppercase; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
/* NEW v3: Timeline Strip */
.tl-wrap {{ position: absolute; inset: 0; padding: 100px 110px; display: flex; flex-direction: column; justify-content: center; }}
.tl-kicker {{ font-family: "IBM Plex Mono", monospace; font-size: 24px; font-weight: 700; color: #38bdf8; letter-spacing: 4px; }}
.tl-title {{ font-family: "Barlow Condensed", sans-serif; font-size: 90px; font-weight: 800; color: #fff; margin: 10px 0 80px; }}
.tl-rail {{ position: relative; display: flex; justify-content: space-between; gap: 36px; }}
.tl-line {{ position: absolute; top: 82px; left: 40px; right: 40px; height: 8px; background: #38bdf8; border-radius: 4px; }}
.tl-node {{ position: relative; flex: 1; display: flex; flex-direction: column; align-items: center; z-index: 2; }}
.tl-year {{ font-family: "Barlow Condensed", sans-serif; font-size: 56px; font-weight: 800; color: #facc15; margin-bottom: 12px; }}
.tl-dot {{ width: 32px; height: 32px; border-radius: 50%; background: #facc15; border: 6px solid #0f172a; box-shadow: 0 0 0 4px #38bdf8; }}
.tl-card {{ margin-top: 34px; width: 100%; background: #1e293b; border: 4px solid #334155; border-radius: 12px; padding: 26px 24px; text-align: center; }}
.tl-ct {{ font-family: "Barlow Condensed", sans-serif; font-size: 40px; font-weight: 800; color: #fff; }}
.tl-cd {{ font-size: 24px; color: #cbd5e1; margin-top: 10px; line-height: 1.35; }}
</style>
</head>
<body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{round(total, 2)}" data-width="1920" data-height="1080">
{"".join(scenes_html)}
  <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{round(total, 2)}" data-track-index="9" data-volume="1"></audio>
{chr(10).join(sfx_tags)}
</div>
<script src="assets/gsap.min.js"></script>
<script>
{cast_lib_js}
{studio_lib_js}
</script>
<script>
(function () {{
  const CHARS = {json.dumps(all_chars, ensure_ascii=False)};
  CHARS.forEach(([id, cfg]) => window.renderCastCharacter(id, cfg));
  const PLANS = {json.dumps(scene_plans, ensure_ascii=False)};
  PLANS.forEach((p) => {{
    if (p.type === "studio-scene" && !p.sc.bg_image && window.renderStudioBackdrop) {{
      window.renderStudioBackdrop(`${{p.sid}}-studio-bg`, p.sc.bg || "city-skyline-night", p.sc.props || [], p.sc.atmosphere || "clear");
    }}
  }});

  function setExpr(tl, cid, expr, mouth, at) {{
    if (!document.getElementById(cid)) return;
    tl.set(`#${{cid}} .expr`, {{ opacity: 0 }}, at);
    tl.set(`#${{cid}} .expr-${{expr || "neutral"}}`, {{ opacity: 1 }}, at);
    tl.set(`#${{cid}} .mouth`, {{ opacity: 0 }}, at);
    tl.set(`#${{cid}} .mouth-${{mouth || "smile"}}`, {{ opacity: 1 }}, at);
  }}
  function talkBob(tl, cid, s, e) {{
    if (!document.getElementById(cid)) return;
    let tog = true;
    for (let t = s; t < e - 0.1; t += 0.22) {{
      tl.set(`#${{cid}} .mouth`, {{ opacity: 0 }}, t);
      tl.set(`#${{cid}} .mouth-${{tog ? "talk" : "smile"}}`, {{ opacity: 1 }}, t);
      tl.to(`#${{cid}} .head-group`, {{ y: tog ? -6 : 0, rotation: tog ? 2.2 : -1.2, svgOrigin: "152 215", duration: 0.18, ease: "sine.inOut" }}, t);
      tog = !tog;
    }}
    tl.to(`#${{cid}} .head-group`, {{ y: 0, rotation: 0, svgOrigin: "152 215", duration: 0.18 }}, e);
  }}
  function camShake(tl, camSel, at) {{
    [[-16, 10], [16, -10], [-12, -8], [12, 8], [-6, 4], [0, 0]].forEach(([dx, dy], k) => {{
      tl.to(camSel, {{ x: dx, y: dy, duration: 0.06, ease: "none" }}, at + k * 0.06);
    }});
  }}
  function redFlash(tl, sid, at) {{
    const el = document.getElementById(`${{sid}}-flash`);
    if (!el) return;
    tl.fromTo(el, {{ opacity: 0 }}, {{ opacity: 1, duration: 0.12 }}, at);
    tl.to(el, {{ opacity: 0, duration: 0.45, ease: "power2.out" }}, at + 0.12);
  }}
  // =========================================================================
  // CHARACTER LOCOMOTION ENGINE (strict svgOrigin on every joint — zero detach!)
  // =========================================================================
  function strideCycle(tl, cid, s, e, fast) {{
    const step = fast ? 0.16 : 0.28;
    const deg = fast ? 28 : 18;
    const armDeg = fast ? 32 : 20;
    const hop = fast ? -16 : -8;
    let tog = true;
    for (let t = s; t < e - 0.08; t += step) {{
      const d = Math.min(step * 0.9, e - t);
      tl.to(`#${{cid}} .leg-l`, {{ rotation: tog ? deg : -deg, svgOrigin: "130 382", duration: d, ease: "sine.inOut" }}, t);
      tl.to(`#${{cid}} .leg-r`, {{ rotation: tog ? -deg : deg, svgOrigin: "174 382", duration: d, ease: "sine.inOut" }}, t);
      tl.to(`#${{cid}} .arm-l`, {{ rotation: tog ? -armDeg : armDeg, svgOrigin: "98 266", duration: d, ease: "sine.inOut" }}, t);
      tl.to(`#${{cid}} .arm-r`, {{ rotation: tog ? armDeg : -armDeg, svgOrigin: "206 266", duration: d, ease: "sine.inOut" }}, t);
      tl.to(`#${{cid}}`, {{ y: tog ? hop : 0, duration: d, ease: "sine.inOut" }}, t);
      tog = !tog;
    }}
    tl.to(`#${{cid}} .leg-l`, {{ rotation: 0, svgOrigin: "130 382", duration: 0.16 }}, e);
    tl.to(`#${{cid}} .leg-r`, {{ rotation: 0, svgOrigin: "174 382", duration: 0.16 }}, e);
    tl.to(`#${{cid}} .arm-l`, {{ rotation: 0, svgOrigin: "98 266", duration: 0.16 }}, e);
    tl.to(`#${{cid}} .arm-r`, {{ rotation: 0, svgOrigin: "206 266", duration: 0.16 }}, e);
    tl.to(`#${{cid}}`, {{ y: 0, rotation: 0, duration: 0.16 }}, e);
  }}
  function animateCharAction(tl, cid, cfg, s, e) {{
    const el = document.getElementById(cid);
    if (!el) return;
    const act = cfg?.action || "idle-sway";
    const dur = Math.max(0.6, e - s);
    if (act === "walk-in-left") {{
      const wd = Math.min(1.6, dur * 0.5);
      tl.fromTo(`#${{cid}}`, {{ x: -460 }}, {{ x: 0, duration: wd, ease: "power1.out" }}, s);
      strideCycle(tl, cid, s, s + wd, false);
    }} else if (act === "walk-in-right") {{
      const wd = Math.min(1.6, dur * 0.5);
      tl.fromTo(`#${{cid}}`, {{ x: 460 }}, {{ x: 0, duration: wd, ease: "power1.out" }}, s);
      strideCycle(tl, cid, s, s + wd, false);
    }} else if (act === "walk-across") {{
      tl.fromTo(`#${{cid}}`, {{ x: -560 }}, {{ x: 640, duration: dur, ease: "none" }}, s);
      strideCycle(tl, cid, s, e, false);
    }} else if (act === "pace") {{
      const half = dur * 0.48;
      tl.fromTo(`#${{cid}}`, {{ x: -160 }}, {{ x: 180, duration: half, ease: "sine.inOut" }}, s);
      strideCycle(tl, cid, s, s + half, false);
      tl.set(`#${{cid}} .char-flip`, {{ scaleX: -1, svgOrigin: "152 220" }}, s + half);
      tl.to(`#${{cid}}`, {{ x: -160, duration: half, ease: "sine.inOut" }}, s + half);
      strideCycle(tl, cid, s + half, s + half * 2, false);
      tl.set(`#${{cid}} .char-flip`, {{ scaleX: 1, svgOrigin: "152 220" }}, e - 0.05);
    }} else if (act === "run-across") {{
      tl.fromTo(`#${{cid}}`, {{ x: -620, rotation: 9 }}, {{ x: 760, rotation: 9, duration: dur, ease: "none" }}, s);
      strideCycle(tl, cid, s, e, true);
    }} else if (act === "run-back") {{
      const go = dur * 0.42, pause = 0.22;
      tl.fromTo(`#${{cid}}`, {{ x: -420, rotation: 10 }}, {{ x: 160, rotation: 10, duration: go, ease: "power1.out" }}, s);
      strideCycle(tl, cid, s, s + go, true);
      setExpr(tl, cid, "shocked", "open", s + go);
      tl.set(`#${{cid}} .char-flip`, {{ scaleX: -1, svgOrigin: "152 220" }}, s + go + pause);
      tl.to(`#${{cid}}`, {{ x: -520, rotation: -10, duration: Math.max(0.5, dur - go - pause), ease: "power2.in" }}, s + go + pause);
      strideCycle(tl, cid, s + go + pause, e, true);
    }} else if (act === "jump-shock") {{
      const at = s + Math.min(0.8, dur * 0.3);
      setExpr(tl, cid, "shocked", "open", at);
      tl.to(`#${{cid}}`, {{ y: -95, duration: 0.22, ease: "power2.out" }}, at);
      tl.to(`#${{cid}}`, {{ y: 0, duration: 0.28, ease: "bounce.out" }}, at + 0.22);
    }} else {{
      let tog = true;
      for (let t = s; t < e - 0.3; t += 0.9) {{
        tl.to(`#${{cid}} .head-group`, {{ y: tog ? -4 : 0, rotation: tog ? 1.5 : -1.5, svgOrigin: "152 215", duration: 0.85, ease: "sine.inOut" }}, t);
        tog = !tog;
      }}
    }}
  }}

  const tl = gsap.timeline({{ paused: true }});

  PLANS.forEach((p) => {{
    const sid = p.sid, s = p.start, e = p.end, dur = Math.max(0.5, e - s);
    tl.set(`#${{sid}}`, {{ autoAlpha: 1 }}, s);
    if (p.sc.fx === "shake") camShake(tl, `#${{sid}}-cam`, s + 0.15);
    if (p.sc.fx === "red-flash") redFlash(tl, sid, s + 0.1);

    if (p.type === "studio-scene") {{
      setExpr(tl, `${{sid}}-left`, p.sc.left?.expr || "neutral", "smile", s);
      setExpr(tl, `${{sid}}-right`, p.sc.right?.expr || "smug", "smile", s);
      setExpr(tl, `${{sid}}-center`, (p.sc.char || p.sc.center)?.expr || "neutral", "smile", s);
      if (p.sc.left) animateCharAction(tl, `${{sid}}-left`, p.sc.left, s, e);
      if (p.sc.right) animateCharAction(tl, `${{sid}}-right`, p.sc.right, s, e);
      if (p.sc.char || p.sc.center) animateCharAction(tl, `${{sid}}-center`, p.sc.char || p.sc.center, s, e);
      const camMove = p.sc.camera === "pan-left" ? {{ scale: 1.07, x: 36 }} : (p.sc.camera === "pan-right" ? {{ scale: 1.07, x: -36 }} : {{ scale: 1.06, x: -14 }});
      tl.fromTo(`#${{sid}}-cam`, {{ scale: 1.0, x: 0, y: 0, force3D: true }}, Object.assign({{ duration: dur, ease: "none", force3D: true, rotationZ: 0.01 }}, camMove), s);
      if (document.getElementById(`${{sid}}-tag`)) tl.to(`#${{sid}}-tag`, {{ opacity: 1, duration: 0.35 }}, s + 0.25);
      if (document.getElementById(`${{sid}}-hud`)) tl.fromTo(`#${{sid}}-hud`, {{ opacity: 0, scale: 1.2 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.6)" }}, s + 0.55);
      p.beats.forEach((b) => {{
        const c = b.cfg;
        if (c.focus === "left") {{
          tl.to(`#${{sid}}-cam`, {{ scale: 1.16, x: 130, y: 18, duration: 0.42, ease: "power2.out" }}, b.start - 0.16);
          if (c.bubble) {{ const el = document.getElementById(`${{sid}}-bub-left`); if (el) el.textContent = c.bubble; tl.fromTo(`#${{sid}}-bub-left`, {{ opacity: 0, scale: 0.8 }}, {{ opacity: 1, scale: 1, duration: 0.28, ease: "back.out(1.7)" }}, b.start); tl.to(`#${{sid}}-bub-left`, {{ opacity: 0, duration: 0.18 }}, b.end + 0.18); }}
          talkBob(tl, `${{sid}}-left`, b.start, b.end);
        }} else if (c.focus === "right") {{
          tl.to(`#${{sid}}-cam`, {{ scale: 1.16, x: -130, y: 18, duration: 0.42, ease: "power2.out" }}, b.start - 0.16);
          if (c.bubble) {{ const el = document.getElementById(`${{sid}}-bub-right`); if (el) el.textContent = c.bubble; tl.fromTo(`#${{sid}}-bub-right`, {{ opacity: 0, scale: 0.8 }}, {{ opacity: 1, scale: 1, duration: 0.28, ease: "back.out(1.7)" }}, b.start); tl.to(`#${{sid}}-bub-right`, {{ opacity: 0, duration: 0.18 }}, b.end + 0.18); }}
          talkBob(tl, `${{sid}}-right`, b.start, b.end);
        }} else if (document.getElementById(`${{sid}}-center`)) {{
          if (c.bubble) {{ const el = document.getElementById(`${{sid}}-bub-center`); if (el) el.textContent = c.bubble; tl.fromTo(`#${{sid}}-bub-center`, {{ opacity: 0, scale: 0.8 }}, {{ opacity: 1, scale: 1, duration: 0.28, ease: "back.out(1.7)" }}, b.start); tl.to(`#${{sid}}-bub-center`, {{ opacity: 0, duration: 0.18 }}, b.end + 0.18); }}
          talkBob(tl, `${{sid}}-center`, b.start, b.end);
        }}
        if (c.show_paper && document.getElementById(`${{sid}}-paper`)) {{
          tl.fromTo(`#${{sid}}-paper`, {{ opacity: 0, scale: 1.35 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.7)" }}, b.start + 0.25);
          camShake(tl, `#${{sid}}-cam`, b.start + 0.25);
          redFlash(tl, sid, b.start + 0.25);
        }}
      }});
    }} else if (p.type === "black-card") {{
      // Chữ đứng yên sắc nét (KHÔNG slow-scale container chữ), chỉ thở ánh sáng nền phía sau
      tl.fromTo(`#${{sid}}-punch .pw`, {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.22, stagger: 0.11, ease: "power2.out" }}, s + 0.12);
      const reps = Math.max(1, Math.floor((dur - 0.5) / 1.0));
      if (document.getElementById(`${{sid}}-glow`)) {{
        tl.to(`#${{sid}}-glow`, {{ opacity: 0.85, duration: 0.5, yoyo: true, repeat: reps, ease: "sine.inOut" }}, s + 0.4);
      }}
    }} else if (p.type === "split-vs") {{
      // Giữ chữ đứng yên không rung, chỉ animate badge VS, số liệu và nhân vật
      tl.fromTo(`#${{sid}}-vs`, {{ scale: 0, rotation: -30 }}, {{ scale: 1, rotation: 0, duration: 0.45, ease: "back.out(1.8)" }}, s + 0.25);
      tl.fromTo(`#${{sid}}-lstat`, {{ y: 24, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.4 }}, s + 0.4);
      tl.fromTo(`#${{sid}}-rstat`, {{ y: 24, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.4 }}, s + 0.75);
      setExpr(tl, `${{sid}}-left`, p.sc.left_char?.expr || "smug", "smile", s);
      setExpr(tl, `${{sid}}-right`, p.sc.right_char?.expr || "happy", "smile", s);
      if (p.sc.left_char) animateCharAction(tl, `${{sid}}-left`, p.sc.left_char, s, e);
      if (p.sc.right_char) animateCharAction(tl, `${{sid}}-right`, p.sc.right_char, s, e);
    }} else if (p.type === "map-route") {{
      tl.fromTo(`#${{sid}} .map-pin-card`, {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.4, stagger: 0.55, ease: "back.out(1.4)" }}, s + 0.25);
      tl.to(`#${{sid}}-r1, #${{sid}}-r2`, {{ strokeDashoffset: -Math.round(dur * 48), duration: Math.max(1.5, dur - 0.2), ease: "none" }}, s + 0.15);
      const mReps = Math.max(1, Math.floor((dur - 0.6) / 1.1));
      tl.to(`#${{sid}}-p1, #${{sid}}-p2, #${{sid}}-p3`, {{ scale: 1.35, transformOrigin: "center center", duration: 0.55, yoyo: true, repeat: mReps, stagger: 0.15, ease: "sine.inOut" }}, s + 0.4);
      if (p.sc.char) animateCharAction(tl, `${{sid}}-c1`, p.sc.char, s, e);
    }} else if (p.type === "scale-balance") {{
      const tilt = p.sc.tilt ?? -14;
      tl.fromTo(`#${{sid}}-beam`, {{ rotation: 0 }}, {{ rotation: tilt, duration: 1.2, ease: "elastic.out(1, 0.55)" }}, s + 0.45);
      const sReps = Math.max(1, Math.floor((dur - 1.7) / 0.55));
      tl.to(`#${{sid}}-beam`, {{ rotation: tilt + 2.2, duration: 0.55, yoyo: true, repeat: sReps, ease: "sine.inOut" }}, s + 1.7);
      tl.fromTo(`#${{sid}}-wl`, {{ y: 30, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.4 }}, s + 0.35);
      tl.fromTo(`#${{sid}}-wr`, {{ y: 30, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.4 }}, s + 0.65);
    }} else if (p.type === "breaking-news") {{
      setExpr(tl, `${{sid}}-c1`, p.sc.char?.expr || "neutral", "smile", s);
      if (p.sc.char) animateCharAction(tl, `${{sid}}-c1`, p.sc.char, s, e);
      tl.fromTo(`#${{sid}}-ots`, {{ x: 60, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.45, ease: "power2.out" }}, s + 0.25);
      const bReps = Math.max(1, Math.floor((dur - 0.8) / 0.7));
      tl.to(`#${{sid}} .live-dot`, {{ opacity: 0.15, scale: 0.7, duration: 0.35, yoyo: true, repeat: bReps, ease: "sine.inOut" }}, s + 0.4);
      tl.to(`#${{sid}}-ots`, {{ y: -6, duration: 0.7, yoyo: true, repeat: Math.max(1, Math.floor((dur - 0.9) / 0.7)), ease: "sine.inOut" }}, s + 0.8);
      if (p.beats[0]) talkBob(tl, `${{sid}}-c1`, p.beats[0].start, p.beats[0].end);
    }} else if (p.type === "stage-podium") {{
      setExpr(tl, `${{sid}}-c1`, p.sc.char?.expr || "smug", "smile", s);
      tl.fromTo(`#${{sid}}-cam`, {{ scale: 1.02 }}, {{ scale: 1.08, y: 20, force3D: true, rotationZ: 0.01, duration: dur, ease: "none" }}, s);
      if (p.beats[0]) {{
        if (p.beats[0].cfg.bubble) {{
          const el = document.getElementById(`${{sid}}-bub`);
          if (el) el.textContent = p.beats[0].cfg.bubble;
          tl.fromTo(`#${{sid}}-bub`, {{ opacity: 0, scale: 0.8 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.6)" }}, p.beats[0].start);
        }}
        talkBob(tl, `${{sid}}-c1`, p.beats[0].start, p.beats[0].end);
      }}
    }} else if (p.type === "timeline-strip") {{
      tl.fromTo(`#${{sid}} .tl-node`, {{ opacity: 0, y: 34 }}, {{ opacity: 1, y: 0, duration: 0.4, stagger: 0.5, ease: "back.out(1.5)" }}, s + 0.2);
      const tReps = Math.max(1, Math.floor((dur - 1.2) / 0.6));
      tl.to(`#${{sid}} .tl-dot`, {{ scale: 1.5, duration: 0.6, yoyo: true, repeat: tReps, stagger: 0.18, ease: "sine.inOut" }}, s + 1.1);
      tl.to(`#${{sid}} .tl-card`, {{ y: -6, duration: 0.8, yoyo: true, repeat: Math.max(1, Math.floor((dur - 1.4) / 0.8)), stagger: 0.2, ease: "sine.inOut" }}, s + 1.3);
    }} else if (p.type === "office-space" || p.type === "hero-stage") {{
      setExpr(tl, `${{sid}}-c1`, p.sc.char?.expr || "smug", "smile", s);
      if (p.sc.char) animateCharAction(tl, `${{sid}}-c1`, p.sc.char, s, e);
      tl.fromTo(`#${{sid}}-cam`, {{ scale: 1.0 }}, {{ scale: 1.08, x: -24, duration: dur, ease: "none" }}, s);
      if (document.getElementById(`${{sid}}-tag`)) tl.to(`#${{sid}}-tag`, {{ opacity: 1, duration: 0.35 }}, s + 0.3);
      if (document.getElementById(`${{sid}}-hud`)) tl.fromTo(`#${{sid}}-hud`, {{ opacity: 0, scale: 1.25 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.7)" }}, s + 0.85);
      if (p.beats[0]) talkBob(tl, `${{sid}}-c1`, p.beats[0].start, p.beats[0].end);
    }} else if (p.type === "dinner-talk" || p.type === "office-ceo" || p.type === "podcast-studio") {{
      setExpr(tl, `${{sid}}-left`, p.sc.left?.expr || "neutral", "smile", s);
      setExpr(tl, `${{sid}}-right`, p.sc.right?.expr || "smug", "smile", s);
      if (p.sc.left?.action) animateCharAction(tl, `${{sid}}-left`, p.sc.left, s, e);
      if (p.sc.right?.action) animateCharAction(tl, `${{sid}}-right`, p.sc.right, s, e);
      tl.fromTo(`#${{sid}}-cam`, {{ scale: 1.0, x: 0, y: 0 }}, {{ scale: 1.05, duration: dur, ease: "none" }}, s);
      if (document.getElementById(`${{sid}}-hud`)) tl.fromTo(`#${{sid}}-hud`, {{ opacity: 0, scale: 0.85 }}, {{ opacity: 1, scale: 1, duration: 0.35 }}, s + 0.4);
      p.beats.forEach((b) => {{
        const c = b.cfg;
        if (c.focus === "left") {{
          tl.to(`#${{sid}}-cam`, {{ scale: 1.16, x: 130, y: 20, duration: 0.42, ease: "power2.out" }}, b.start - 0.18);
          if (c.bubble) {{
            const el = document.getElementById(`${{sid}}-bub-left`);
            if (el) el.textContent = c.bubble;
            tl.fromTo(`#${{sid}}-bub-left`, {{ opacity: 0, scale: 0.8 }}, {{ opacity: 1, scale: 1, duration: 0.28, ease: "back.out(1.7)" }}, b.start);
            tl.to(`#${{sid}}-bub-left`, {{ opacity: 0, duration: 0.18 }}, b.end + 0.18);
          }}
          if (c.show_paper && document.getElementById(`${{sid}}-paper`)) {{
            tl.fromTo(`#${{sid}}-paper`, {{ opacity: 0, scale: 1.35 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.7)" }}, b.start + 0.25);
            camShake(tl, `#${{sid}}-cam`, b.start + 0.25);
            redFlash(tl, sid, b.start + 0.25);
          }}
          talkBob(tl, `${{sid}}-left`, b.start, b.end);
          if (c.react_left) setExpr(tl, `${{sid}}-left`, c.react_left, "open", b.start + 0.3);
        }} else if (c.focus === "right") {{
          tl.to(`#${{sid}}-cam`, {{ scale: 1.16, x: -130, y: 20, duration: 0.42, ease: "power2.out" }}, b.start - 0.18);
          if (c.bubble) {{
            const el = document.getElementById(`${{sid}}-bub-right`);
            if (el) el.textContent = c.bubble;
            tl.fromTo(`#${{sid}}-bub-right`, {{ opacity: 0, scale: 0.8 }}, {{ opacity: 1, scale: 1, duration: 0.28, ease: "back.out(1.7)" }}, b.start);
            tl.to(`#${{sid}}-bub-right`, {{ opacity: 0, duration: 0.18 }}, b.end + 0.18);
          }}
          if (c.show_paper && document.getElementById(`${{sid}}-paper`)) {{
            tl.fromTo(`#${{sid}}-paper`, {{ opacity: 0, scale: 1.35 }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.7)" }}, b.start + 0.25);
            camShake(tl, `#${{sid}}-cam`, b.start + 0.25);
            redFlash(tl, sid, b.start + 0.25);
          }}
          talkBob(tl, `${{sid}}-right`, b.start, b.end);
          if (c.react_left) setExpr(tl, `${{sid}}-left`, c.react_left, "open", b.end + 0.05);
        }}
      }});
    }} else if (p.type === "paper-chart") {{
      setExpr(tl, `${{sid}}-c1`, p.sc.char?.expr || "smug", "smile", s);
      if (p.sc.char) animateCharAction(tl, `${{sid}}-c1`, p.sc.char, s, e);
      const b1 = document.getElementById(`${{sid}}-b1`), b2 = document.getElementById(`${{sid}}-b2`);
      const animBar = (el, tAt, d) => {{
        if (!el) return;
        const bw = parseFloat(el.getAttribute("width") || "0"), bh = parseFloat(el.getAttribute("height") || "0");
        if (bw > bh && bh <= 140) {{
          tl.fromTo(el, {{ attr: {{ width: 0 }} }}, {{ attr: {{ width: bw }}, duration: d, ease: "power3.out" }}, tAt);
        }} else {{
          tl.fromTo(el, {{ attr: {{ y: 880, height: 0 }} }}, {{ attr: {{ y: el.getAttribute("y"), height: bh }}, duration: d, ease: "power3.out" }}, tAt);
        }}
      }};
      animBar(b1, s + 0.2, 0.7);
      animBar(b2, s + 0.85, 0.55);
      const stampAt = p.beats.length > 1 ? p.beats[1].start : (s + dur * 0.5);
      if (document.getElementById(`${{sid}}-stamp`)) {{
        tl.fromTo(`#${{sid}}-stamp`, {{ opacity: 0, scale: 1.55, rotation: -8 }}, {{ opacity: 1, scale: 1, rotation: -3, duration: 0.35, ease: "back.out(1.8)" }}, stampAt);
        camShake(tl, `#${{sid}}-cam`, stampAt);
        redFlash(tl, sid, stampAt);
        setExpr(tl, `${{sid}}-c1`, "shocked", "frown", stampAt + 0.1);
      }}
    }} else if (p.type === "corkboard") {{
      setExpr(tl, `${{sid}}-c1`, p.sc.char?.expr || "shocked", "frown", s);
      tl.fromTo(`#${{sid}} .ev-row`, {{ opacity: 0, x: 30 }}, {{ opacity: 1, x: 0, duration: 0.35, stagger: 0.55, ease: "power2.out" }}, s + 0.35);
    }} else {{
      tl.fromTo(`#${{sid}}-cam`, {{ scale: 1.08 }}, {{ scale: 1.0, duration: dur, ease: "power1.out" }}, s);
      tl.fromTo(`#${{sid}}-title`, {{ opacity: 0, y: -26 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, s + 0.3);
      if (document.getElementById(`${{sid}}-hero`)) tl.fromTo(`#${{sid}}-hero`, {{ scale: 0.78, opacity: 0 }}, {{ scale: 1.04, opacity: 1, duration: 0.6, ease: "back.out(1.5)" }}, s + 0.45);
    }}
    if (e < {round(total, 2)}) tl.set(`#${{sid}}`, {{ autoAlpha: 0 }}, e);
  }});

  tl.to({{}}, {{ duration: 0.01 }}, {round(total, 2)});
  window.__timelines = window.__timelines || {{}};
  window.__timelines["root"] = tl;
}})();
</script>
</body>
</html>
"""
    out_path = os.path.join(proj, "index.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_out)
    print(f"Đã biên dịch {out_path} ({len(scene_plans)} cảnh, {total:.2f}s, theme={theme_name}, variant={base_variant})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", help="Thư mục dự án chứa storyboard.json")
    ap.add_argument("--export-script", action="store_true", help="Chỉ xuất script.json từ storyboard.json")
    a = ap.parse_args()
    sb_path = os.path.join(a.project, "storyboard.json")
    if not os.path.exists(sb_path):
        sys.exit(f"Không tìm thấy {sb_path}")
    sb = json.load(open(sb_path, encoding="utf-8-sig"))
    if a.export_script:
        export_script(a.project, sb)
    else:
        compile_html(a.project, sb)


if __name__ == "__main__":
    main()
