#!/usr/bin/env python3
"""Data-driven compiler for pro-geobrief-16x9 (1920x1080, 30fps).

Documentary cartographic HUD engine inspired by kenhdao-mallaca.mp4.
Reads <project>/storyboard.json (+ optional assets/timing.json) and generates:
  - index.html
  - hyperframes.json
  - assets.json
  - ASSET-GUIDE.md

Usage:
  python build_geobrief.py <project-dir>
"""
import html
import json
import os
import sys

W, H, FPS = 1920, 1080, 30


def esc(val):
    return html.escape(str(val or ""))


def resolve_beats(sb, timing):
    beats = sb.get("beats", [])
    sents = timing.get("sentences", []) if timing else []
    resolved = []
    cursor = 0.0
    for idx, b in enumerate(beats):
        if sents and "from" in b and "to" in b:
            i0 = max(0, int(b["from"]) - 1)
            i1 = min(len(sents) - 1, int(b["to"]) - 1)
            start = float(sents[i0]["start"]) if idx > 0 else 0.0
            end = float(sents[i1]["end"]) + float(sents[i1].get("pause_after", 0.8))
            beat_sents = sents[i0 : i1 + 1]
        else:
            dur = float(b.get("duration", 6.0))
            start = cursor
            end = cursor + dur
            cap = b.get("subtitle") or b.get("summary") or ""
            beat_sents = [{"text": cap, "start": start + 0.2, "end": end - 0.2}] if cap else []
        cursor = end
        resolved.append((idx + 1, b, round(start, 3), round(end, 3), beat_sents))
    total = round(float(timing["total"]), 3) if (timing and timing.get("total")) else round(cursor, 3)
    if resolved and total > resolved[-1][3]:
        i, b, s, _, bs = resolved[-1]
        resolved[-1] = (i, b, s, total, bs)
    return resolved, total


def render_routes_svg(bid, b, start, dur):
    primary = b.get("primary_route")
    alts = b.get("alt_routes", [])
    pins = b.get("pins", [])
    if not primary and not alts and not pins:
        return "", []
    parts = [f'<svg class="map-overlay" viewBox="0 0 {W} {H}">']
    js = []
    if primary:
        d = "M" + " L".join(f"{p[0]} {p[1]}" for p in primary)
        parts.append(
            f'<path d="{d}" fill="none" stroke="rgba(246,201,69,0.28)" stroke-width="14" stroke-linecap="round" stroke-linejoin="round" id="b{bid}-rglow" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>'
            f'<path d="{d}" fill="none" stroke="#F6C945" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" id="b{bid}-rline" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>'
        )
        draw_d = min(2.4, dur * 0.52)
        js.append(
            f'(function(){{var a=document.getElementById("b{bid}-rline"),g=document.getElementById("b{bid}-rglow"),o={{v:1}};tl.to(o,{{v:0,duration:{draw_d:.3f},ease:"power2.inOut",onUpdate:function(){{a.setAttribute("stroke-dashoffset",o.v.toFixed(4));g.setAttribute("stroke-dashoffset",o.v.toFixed(4));}}}},{start + 0.35:.3f});}})();'
        )
    for k, alt in enumerate(alts):
        pts = alt.get("points", [])
        if len(pts) < 2:
            continue
        d = "M" + " L".join(f"{p[0]} {p[1]}" for p in pts)
        parts.append(
            f'<path id="b{bid}-alt{k}" d="{d}" fill="none" stroke="#9AD7E8" stroke-width="3.5" stroke-dasharray="10 10" opacity="0"/>'
        )
        js.append(f'tl.to("#b{bid}-alt{k}", {{opacity:0.85, duration:0.6}}, {start + 1.0 + k * 0.35:.3f});')
    for k, pin in enumerate(pins):
        x, y = pin.get("x", 960), pin.get("y", 540)
        lbl = esc(pin.get("label", ""))
        parts.append(
            f'<g id="b{bid}-pin{k}" opacity="0">'
            f'<circle cx="{x}" cy="{y}" r="14" fill="rgba(246,201,69,0.25)"/>'
            f'<circle cx="{x}" cy="{y}" r="6" fill="#F6C945"/>'
            f'<rect x="{x + 14}" y="{y - 18}" width="{max(120, len(lbl) * 12 + 24)}" height="32" rx="4" fill="rgba(9,16,20,0.84)" stroke="rgba(246,201,69,0.5)" stroke-width="1"/>'
            f'<text x="{x + 26}" y="{y + 4}" fill="#F6F8F9" font-size="18" font-weight="700" font-family="IBM Plex Mono, monospace">{lbl}</text>'
            f'</g>'
        )
        js.append(f'tl.to("#b{bid}-pin{k}", {{opacity:1, duration:0.35}}, {start + 0.55 + k * 0.25:.3f});')
    parts.append("</svg>")
    return "".join(parts), js


def build_panel(bid, b, start, dur):
    ptype = b.get("type", "kpi_hero")
    js = []
    if ptype == "kpi_hero":
        kpis = b.get("kpis") or [{"label": b.get("kpi_label", ""), "value": b.get("kpi_value", ""), "unit": b.get("kpi_unit", ""), "note": b.get("kpi_note", "")}]
        cards = []
        for k, kp in enumerate(kpis):
            cards.append(
                f'<div class="hud-card" id="b{bid}-k{k}">'
                f'<div class="hud-lbl">{esc(kp.get("label"))}</div>'
                f'<div class="hud-val">{esc(kp.get("value"))}</div>'
                f'<div class="hud-unit">{esc(kp.get("unit"))}</div>'
                f'<div class="hud-note">{esc(kp.get("note"))}</div></div>'
            )
            js.append(f'tl.from("#b{bid}-k{k}", {{x:40, opacity:0, duration:0.45, ease:"power3.out"}}, {start + 0.35 + k * 0.3:.3f});')
        return f'<div class="hud-right">{"".join(cards)}</div>', js

    if ptype == "compare_bars":
        bars = b.get("bars", [])
        max_v = max([float(x.get("value", 1)) for x in bars] + [1.0])
        rows = []
        for k, bar in enumerate(bars):
            pct = max(8.0, min(100.0, float(bar.get("value", 0)) / max_v * 100.0))
            cls = "accent" if k == 0 or bar.get("highlight") else "muted"
            rows.append(
                f'<div class="cbar-row">'
                f'<div class="cbar-meta"><span>{esc(bar.get("label"))}</span><span class="cbar-num {cls}">{esc(bar.get("display", bar.get("value")))}</span></div>'
                f'<div class="cbar-track"><div class="cbar-fill {cls}" id="b{bid}-cb{k}" style="width:{pct:.1f}%"></div></div></div>'
            )
            js.append(f'tl.fromTo("#b{bid}-cb{k}", {{scaleX:0}}, {{scaleX:1, duration:0.65, ease:"power3.out", transformOrigin:"left center"}}, {start + 0.45 + k * 0.25:.3f});')
        panel = (
            f'<div class="hud-right"><div class="hud-card wide" id="b{bid}-panel">'
            f'<div class="hud-lbl">{esc(b.get("chart_title", "ĐỐI CHIẾU DỮ LIỆU"))}</div>'
            f'{"".join(rows)}'
            f'<div class="hud-note">{esc(b.get("source", ""))}</div></div></div>'
        )
        js.insert(0, f'tl.from("#b{bid}-panel", {{y:28, opacity:0, duration:0.4}}, {start + 0.2:.3f});')
        return panel, js

    if ptype == "cross_section":
        width_lbl = esc(b.get("metric", "≈ 16 KM"))
        left_bank = esc(b.get("left_bank", "BỜ TÂY"))
        right_bank = esc(b.get("right_bank", "BỜ ĐÔNG"))
        panel = (
            f'<div class="hud-right"><div class="hud-card wide" id="b{bid}-panel">'
            f'<div class="hud-lbl">{esc(b.get("diagram_title", "MẶT CẮT MINH HỌA"))}</div>'
            f'<div class="hud-val">{width_lbl}</div>'
            f'<svg viewBox="0 0 640 210" class="cs-svg">'
            f'<rect x="0" y="135" width="170" height="50" fill="#2A4434" rx="4"/>'
            f'<rect x="470" y="135" width="170" height="50" fill="#2A4434" rx="4"/>'
            f'<rect x="170" y="145" width="300" height="40" fill="#174A5E"/>'
            f'<line id="b{bid}-csl" x1="175" y1="88" x2="465" y2="88" stroke="#F6C945" stroke-width="4" stroke-dasharray="8 6"/>'
            f'<text x="320" y="72" text-anchor="middle" fill="#F6C945" font-size="24" font-weight="800" font-family="IBM Plex Mono, monospace">{width_lbl}</text>'
            f'<text x="85" y="166" text-anchor="middle" fill="#E6EFE9" font-size="18" font-weight="700">{left_bank}</text>'
            f'<text x="555" y="166" text-anchor="middle" fill="#E6EFE9" font-size="18" font-weight="700">{right_bank}</text>'
            f'</svg><div class="hud-note">{esc(b.get("source", ""))}</div></div></div>'
        )
        js.append(f'tl.from("#b{bid}-panel", {{scale:0.94, opacity:0, duration:0.45, ease:"power2.out"}}, {start + 0.25:.3f});')
        return panel, js

    if ptype == "flow_nodes":
        nodes = b.get("nodes", [])
        n_html = []
        for k, nd in enumerate(nodes):
            arr = f'<div class="fn-arr" id="b{bid}-fa{k}">→</div>' if k > 0 else ""
            n_html.append(
                f'{arr}<div class="fn-box" id="b{bid}-fn{k}">'
                f'<div class="fn-t">{esc(nd.get("title"))}</div>'
                f'<div class="fn-s">{esc(nd.get("sub"))}</div></div>'
            )
            js.append(f'tl.from("#b{bid}-fn{k}", {{y:22, opacity:0, duration:0.35}}, {start + 0.35 + k * 0.28:.3f});')
            if k > 0:
                js.append(f'tl.from("#b{bid}-fa{k}", {{opacity:0, duration:0.2}}, {start + 0.3 + k * 0.28:.3f});')
        panel = (
            f'<div class="hud-right"><div class="hud-card wide" id="b{bid}-panel">'
            f'<div class="hud-lbl">{esc(b.get("flow_title", "CHUỖI KẾT NỐI"))}</div>'
            f'<div class="fn-row">{"".join(n_html)}</div>'
            f'<div class="hud-note">{esc(b.get("source", ""))}</div></div></div>'
        )
        return panel, js

    if ptype == "outro_summary":
        thesis = esc(b.get("thesis", b.get("title", "")))
        tags = "".join(f'<span class="outro-pill">{esc(t)}</span>' for t in b.get("tags", []))
        panel = (
            f'<div class="outro-box" id="b{bid}-outro">'
            f'<div class="outro-thesis">{thesis}</div>'
            f'<div class="outro-pills">{tags}</div></div>'
        )
        js.append(f'tl.from("#b{bid}-outro", {{y:34, opacity:0, duration:0.55, ease:"power3.out"}}, {start + 0.35:.3f});')
        return panel, js

    # route_map with optional legend
    legend = b.get("legend", [])
    if legend:
        items = "".join(
            f'<div class="leg-item"><span class="leg-dot {esc(l.get("color", "yellow"))}"></span><span>{esc(l.get("label"))}</span></div>'
            for l in legend
        )
        panel = f'<div class="hud-right"><div class="hud-card" id="b{bid}-leg"><div class="hud-lbl">CHÚ GIẢI TUYẾN</div>{items}</div></div>'
        js.append(f'tl.from("#b{bid}-leg", {{x:30, opacity:0, duration:0.4}}, {start + 0.4:.3f});')
        return panel, js
    return "", js


def build_subtitles(resolved):
    sub_html, sub_js = [], []
    sid = 0
    for _, _, _, _, sents in resolved:
        for s in sents:
            txt = (s.get("text") or "").strip()
            if not txt:
                continue
            sid += 1
            st, en = float(s["start"]), float(s["end"])
            sub_html.append(f'<div class="sub-line" id="sub{sid}">{esc(txt)}</div>')
            sub_js.append(f'tl.set("#sub{sid}", {{autoAlpha:1}}, {st:.3f});')
            sub_js.append(f'tl.set("#sub{sid}", {{autoAlpha:0}}, {en + 0.15:.3f});')
    return "\n".join(sub_html), "\n".join(sub_js)


def write_asset_guide(proj, assets_spec, slug):
    lines = [
        f"# Hướng dẫn tài liệu bản đồ 16:9: `{slug}` (v1 Tự động → v2 Siêu nét)",
        "",
        "1. **Bản v1:** AI tự tải ảnh vệ tinh Esri World Imagery theo từng vùng `bbox` để anh xem tổng thể bố cục HUD & chuyển động camera.",
        "2. **Bản v2 (nâng độ nét 90%):** Nếu muốn ảnh vệ tinh siêu sắc nét kiểu Copernicus Sentinel-2 hoặc chèn ảnh chụp cảng/tàu thật, chép đè đúng tên file vào `output/<slug>/assets/img/` rồi chạy `rerender.bat`.",
        "",
        "| Cảnh & Mốc giây | File đích | Tọa độ / Vai trò | Ưu tiên | Hướng dẫn nâng cấp |",
        "|---|---|---|---|---|",
    ]
    for it in assets_spec:
        prio = "**CAO**" if it.get("priority") == "high" else "Thường"
        lines.append(
            f"| {it.get('page', '')} | `assets/img/{it['id']}.jpg` | {it.get('role', it.get('kind', 'satellite'))} | {prio} | {it.get('guide', '')} |"
        )
    with open(os.path.join(proj, "ASSET-GUIDE.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    proj = os.path.abspath(sys.argv[1])
    sb_path = os.path.join(proj, "storyboard.json")
    if not os.path.isfile(sb_path):
        sys.exit(f"Missing storyboard.json in {proj}")
    sb = json.load(open(sb_path, encoding="utf-8"))
    tm_path = os.path.join(proj, "assets", "timing.json")
    timing = json.load(open(tm_path, encoding="utf-8")) if os.path.isfile(tm_path) else None

    resolved, total = resolve_beats(sb, timing)
    beats_html, beats_js, assets_spec, sfx_tags = [], [], [], []
    track_idx = 20

    for bid, b, st, en, _ in resolved:
        dur = max(1.5, en - st)
        cam = b.get("camera") or {"fromScale": 1.02, "toScale": 1.12, "fromX": 0, "toX": -26, "fromY": 0, "toY": -14}
        asset = b.get("asset")
        bg_html = ""
        if asset:
            a = dict(asset)
            a.setdefault("kind", "satellite")
            a.setdefault("width", W)
            a.setdefault("height", H)
            a.setdefault("page", f"Cảnh {bid:02d} ({int(st//60):02d}:{int(st%60):02d}–{int(en//60):02d}:{int(en%60):02d})")
            assets_spec.append(a)
            bg_html = f'<div class="sat-layer" id="b{bid}-sat"><!--asset:{a["id"]}--><!--/asset:{a["id"]}--></div>'

        routes_html, routes_js = render_routes_svg(bid, b, st, dur)
        panel_html, panel_js = build_panel(bid, b, st, dur)

        header = (
            f'<div class="hud-top-left" id="b{bid}-hdr">'
            f'<div class="ch-kicker">{esc(b.get("kicker"))}</div>'
            f'<div class="ch-title">{esc(b.get("title"))}</div>'
            f'<div class="ch-sub">{esc(b.get("subtitle_head"))}</div>'
            f'<div class="ch-desc">{esc(b.get("summary"))}</div></div>'
        )
        beats_html.append(
            f'<div id="b{bid}" class="clip beat" data-start="{st:.3f}" data-duration="{dur:.3f}" data-track-index="1">'
            f'{bg_html}<div class="map-vignette"></div>{routes_html}{header}{panel_html}</div>'
        )
        js_lines = [
            f'tl.from("#b{bid}-hdr", {{y:22, opacity:0, duration:0.42, ease:"power3.out"}}, {st + 0.08:.3f});',
        ]
        if bg_html:
            js_lines.append(
                f'tl.fromTo("#b{bid}-sat", {{scale:{cam.get("fromScale", 1.02)}, x:{cam.get("fromX", 0)}, y:{cam.get("fromY", 0)}}}, '
                f'{{scale:{cam.get("toScale", 1.12)}, x:{cam.get("toX", -24)}, y:{cam.get("toY", -12)}, duration:{dur:.3f}, ease:"none"}}, {st:.3f});'
            )
        js_lines += routes_js + panel_js
        beats_js.append("\n".join(js_lines))

        if os.path.isfile(os.path.join(proj, "assets", "sfx_whoosh.wav")):
            sfx_tags.append(
                f'<audio id="sfx-{bid}" src="assets/sfx_whoosh.wav" data-start="{st + 0.05:.3f}" data-duration="0.8" data-track-index="{track_idx}" data-volume="0.38"></audio>'
            )
            track_idx += 1

    sub_html, sub_js = build_subtitles(resolved)
    disclaimer = esc(sb.get("disclaimer", "ĐƯỜNG TUYẾN VẼ MÔ PHỎNG — PHỤC VỤ GIẢI THÍCH DỮ LIỆU"))
    attrib = esc(sb.get("attribution", "ẢNH VỆ TINH: ESRI WORLD IMAGERY / COPERNICUS SENTINEL"))
    mix_tag = (
        f'<audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total:.3f}" data-track-index="9" data-volume="1"></audio>'
        if os.path.isfile(os.path.join(proj, "assets", "mix.wav"))
        else ""
    )

    page_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{esc(sb.get("title", "Pro GeoBrief 16:9"))}</title>
<style>
@font-face {{ font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-Bold.ttf"); font-weight: 700; }}
@font-face {{ font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-ExtraBold.ttf"); font-weight: 800; }}
@font-face {{ font-family: "Barlow Condensed"; src: url("assets/fonts/BarlowCondensed-ExtraBold.ttf"); font-weight: 800; }}
@font-face {{ font-family: "IBM Plex Mono"; src: url("assets/fonts/IBMPlexMono-Bold.ttf"); font-weight: 700; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: #091216; font-family: "Be Vietnam Pro", sans-serif; color: #F5F7F8; }}
#root {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; }}
.beat {{ position: absolute; inset: 0; overflow: hidden; }}
.sat-layer {{ position: absolute; inset: -60px; z-index: 0; }}
.sat-layer img {{ width: 100%; height: 100%; object-fit: cover; filter: brightness(0.76) contrast(1.08) saturate(0.92); }}
.map-vignette {{ position: absolute; inset: 0; z-index: 1; background: linear-gradient(90deg, rgba(6,13,17,0.82) 0%, rgba(6,13,17,0.28) 46%, rgba(6,13,17,0.58) 100%), linear-gradient(180deg, rgba(6,13,17,0.45) 0%, transparent 25%, transparent 74%, rgba(6,13,17,0.88) 100%); pointer-events: none; }}
.map-overlay {{ position: absolute; inset: 0; width: 100%; height: 100%; z-index: 2; pointer-events: none; }}
.hud-top-left {{ position: absolute; top: 56px; left: 68px; width: 760px; z-index: 5; display: flex; flex-direction: column; gap: 10px; }}
.ch-kicker {{ font-family: "IBM Plex Mono", monospace; font-size: 20px; font-weight: 700; letter-spacing: 1.5px; color: #F6C945; text-transform: uppercase; }}
.ch-title {{ font-size: 56px; font-weight: 800; line-height: 1.18; letter-spacing: -0.5px; text-transform: uppercase; color: #FFFFFF; text-shadow: 0 4px 20px rgba(0,0,0,0.65); }}
.ch-sub {{ font-size: 30px; font-weight: 800; line-height: 1.24; color: #F6C945; text-transform: uppercase; }}
.ch-desc {{ font-size: 22px; line-height: 1.42; color: rgba(240,246,248,0.84); max-width: 640px; }}
.hud-right {{ position: absolute; top: 120px; right: 68px; z-index: 5; display: flex; flex-direction: column; gap: 20px; width: 580px; }}
.hud-card {{ background: rgba(9,16,21,0.86); border: 1.5px solid rgba(255,255,255,0.16); border-top: 3px solid #F6C945; border-radius: 10px; padding: 28px 32px; box-shadow: 0 20px 50px rgba(0,0,0,0.5); }}
.hud-card.wide {{ width: 680px; margin-left: -100px; }}
.hud-lbl {{ font-family: "IBM Plex Mono", monospace; font-size: 18px; font-weight: 700; letter-spacing: 1.2px; color: rgba(246,201,69,0.9); text-transform: uppercase; margin-bottom: 10px; }}
.hud-val {{ font-family: "Barlow Condensed", "Be Vietnam Pro", sans-serif; font-size: 92px; font-weight: 800; line-height: 1.1; color: #F6C945; }}
.hud-unit {{ font-size: 24px; font-weight: 800; text-transform: uppercase; color: #FFFFFF; margin-top: 4px; }}
.hud-note {{ font-family: "IBM Plex Mono", monospace; font-size: 16px; color: rgba(220,232,238,0.72); margin-top: 14px; line-height: 1.35; }}
.cbar-row {{ margin: 16px 0; }}
.cbar-meta {{ display: flex; justify-content: space-between; font-size: 22px; font-weight: 700; margin-bottom: 8px; }}
.cbar-num.accent {{ color: #F6C945; }}
.cbar-num.muted {{ color: #9AD7E8; }}
.cbar-track {{ width: 100%; height: 22px; background: rgba(255,255,255,0.12); border-radius: 4px; overflow: hidden; }}
.cbar-fill.accent {{ height: 100%; background: linear-gradient(90deg, #D9A726, #F6C945); }}
.cbar-fill.muted {{ height: 100%; background: linear-gradient(90deg, #4B8BA1, #9AD7E8); }}
.cs-svg {{ width: 100%; height: auto; display: block; margin-top: 12px; }}
.fn-row {{ display: flex; align-items: center; gap: 14px; margin-top: 12px; }}
.fn-box {{ flex: 1; background: rgba(255,255,255,0.06); border: 1px solid rgba(246,201,69,0.35); border-radius: 8px; padding: 18px; }}
.fn-t {{ font-size: 22px; font-weight: 800; color: #F6C945; line-height: 1.25; }}
.fn-s {{ font-size: 17px; color: rgba(240,245,248,0.85); margin-top: 6px; line-height: 1.35; }}
.fn-arr {{ font-size: 30px; font-weight: 800; color: #F6C945; }}
.leg-item {{ display: flex; align-items: center; gap: 12px; font-size: 20px; margin-top: 10px; }}
.leg-dot {{ width: 22px; height: 6px; border-radius: 3px; display: inline-block; }}
.leg-dot.yellow {{ background: #F6C945; }}
.leg-dot.cyan {{ background: #9AD7E8; }}
.outro-box {{ position: absolute; right: 76px; bottom: 190px; width: 760px; z-index: 6; text-align: right; }}
.outro-thesis {{ font-size: 56px; font-weight: 800; line-height: 1.2; text-transform: uppercase; color: #FFFFFF; text-shadow: 0 6px 26px rgba(0,0,0,0.8); }}
.outro-pills {{ display: flex; justify-content: flex-end; gap: 12px; margin-top: 18px; }}
.outro-pill {{ background: rgba(246,201,69,0.18); border: 1.5px solid #F6C945; color: #F6C945; font-family: "IBM Plex Mono", monospace; font-size: 18px; font-weight: 700; padding: 6px 16px; border-radius: 4px; }}
#attrib {{ position: absolute; top: 18px; right: 32px; z-index: 15; font-family: "IBM Plex Mono", monospace; font-size: 14px; color: rgba(225,235,240,0.72); background: rgba(7,13,17,0.62); padding: 4px 10px; border-radius: 4px; }}
#disclaimer {{ position: absolute; left: 68px; bottom: 132px; z-index: 15; font-family: "IBM Plex Mono", monospace; font-size: 15px; color: rgba(246,201,69,0.82); letter-spacing: 0.6px; }}
#subbar {{ position: absolute; left: 68px; right: 68px; bottom: 42px; height: 78px; z-index: 20; background: rgba(7,13,17,0.84); border-left: 5px solid #F6C945; border-radius: 0 8px 8px 0; display: flex; align-items: center; padding: 0 28px; }}
.sub-line {{ position: absolute; left: 28px; right: 28px; opacity: 0; visibility: hidden; font-size: 28px; font-weight: 700; line-height: 1.3; color: #FFFFFF; }}
.cr {{ display: none; }}
</style>
</head>
<body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
{"".join(beats_html)}
<div id="attrib">{attrib}</div>
<div id="disclaimer">{disclaimer}</div>
<div id="subbar">{sub_html}</div>
{mix_tag}
{"".join(sfx_tags)}
</div>
<script src="assets/gsap.min.js"></script>
<script>
window.__timelines = window.__timelines || {{}};
var tl = gsap.timeline({{ paused: true }});
{"".join(beats_js)}
{sub_js}
window.__timelines["root"] = tl;
</script>
</body>
</html>
"""
    with open(os.path.join(proj, "index.html"), "w", encoding="utf-8") as f:
        f.write(page_html)
    with open(os.path.join(proj, "hyperframes.json"), "w", encoding="utf-8") as f:
        json.dump({"width": W, "height": H, "fps": FPS, "duration": total}, f, indent=2)
    with open(os.path.join(proj, "assets.json"), "w", encoding="utf-8") as f:
        json.dump(assets_spec, f, ensure_ascii=False, indent=2)
    write_asset_guide(proj, assets_spec, os.path.basename(proj))
    print(f"-> Compiled pro-geobrief-16x9: {len(resolved)} beats, {total:.2f}s, {len(assets_spec)} satellite maps")
    print(f"   Asset checklist: {os.path.join(proj, 'ASSET-GUIDE.md')}")


if __name__ == "__main__":
    main()
