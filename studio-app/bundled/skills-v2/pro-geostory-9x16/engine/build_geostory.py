#!/usr/bin/env python3
"""Data-driven compiler for pro-geostory-9x16 (1080x1920, 30fps).

Vertical map + satellite storytelling engine inspired by singapore.mp4.
Reads <project>/storyboard.json (+ optional assets/timing.json) and generates:
  - index.html
  - hyperframes.json
  - assets.json
  - ASSET-GUIDE.md

Usage:
  python build_geostory.py <project-dir>
"""
import html
import json
import os
import sys

W, H, FPS = 1080, 1920, 30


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
            end = float(sents[i1]["end"]) + float(sents[i1].get("pause_after", 0.7))
            beat_sents = sents[i0 : i1 + 1]
        else:
            dur = float(b.get("duration", 4.5))
            start = cursor
            end = cursor + dur
            cap = b.get("caption") or ""
            beat_sents = [{"text": cap, "start": start + 0.2, "end": end - 0.2, "hl": b.get("highlight_word", "")}] if cap else []
        cursor = end
        resolved.append((idx + 1, b, round(start, 3), round(end, 3), beat_sents))
    total = round(float(timing["total"]), 3) if (timing and timing.get("total")) else round(cursor, 3)
    if resolved and total > resolved[-1][3]:
        i, b, s, _, bs = resolved[-1]
        resolved[-1] = (i, b, s, total, bs)
    return resolved, total


def format_caption(txt, hl):
    safe = esc(txt)
    if hl and esc(hl) in safe:
        safe = safe.replace(esc(hl), f'<span class="yhl">{esc(hl)}</span>', 1)
    return safe


def build_beat(bid, b, start, end):
    btype = b.get("type", "sat_ring")
    dur = max(1.5, end - start)
    asset = b.get("asset")
    bg_html = ""
    if asset:
        bg_html = f'<div class="map-bg" id="b{bid}-bg"><!--asset:{asset["id"]}--><!--/asset:{asset["id"]}--></div>'

    overlay_parts = []
    js_lines = []
    if bg_html:
        js_lines.append(
            f'tl.fromTo("#b{bid}-bg", {{scale:1.02, y:0}}, {{scale:1.12, y:-16, duration:{dur:.3f}, ease:"none"}}, {start:.3f});'
        )

    if btype == "sat_ring":
        pills = b.get("pills", [])
        pill_html = []
        for k, p in enumerate(pills):
            icon = "✓" if p.get("ok") else "✕"
            cls = "ok" if p.get("ok") else "no"
            pill_html.append(
                f'<div class="pill" id="b{bid}-p{k}"><span>{esc(p.get("text"))}</span>'
                f'<span class="p-ico {cls}">{icon}</span></div>'
            )
            js_lines.append(f'tl.from("#b{bid}-p{k}", {{x:-40, opacity:0, duration:0.35, ease:"back.out(1.6)"}}, {start + 0.25 + k * 0.32:.3f});')
        ring = b.get("ring") or {"cx": 540, "cy": 860, "r": 270}
        overlay_parts.append(
            f'<div class="pill-stack">{"".join(pill_html)}</div>'
            f'<svg class="geo-svg" viewBox="0 0 {W} {H}">'
            f'<circle id="b{bid}-ring" cx="{ring["cx"]}" cy="{ring["cy"]}" r="{ring["r"]}" fill="none" stroke="#FFD708" stroke-width="10" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>'
            f'</svg>'
        )
        js_lines.append(
            f'(function(){{var c=document.getElementById("b{bid}-ring"),o={{v:1}};tl.to(o,{{v:0,duration:0.9,ease:"power2.out",onUpdate:function(){{c.setAttribute("stroke-dashoffset",o.v.toFixed(4));}}}},{start + 0.45:.3f});}})();'
        )

    elif btype == "vector_route":
        pts = b.get("route_px") or [[140, 820], [420, 960], [660, 840], [920, 520]]
        d = "M" + " L".join(f"{p[0]} {p[1]}" for p in pts)
        lbl = esc(b.get("route_label", ""))
        overlay_parts.append(
            f'<svg class="geo-svg" viewBox="0 0 {W} {H}">'
            f'<path id="b{bid}-rt" d="{d}" fill="none" stroke="#FFD708" stroke-width="12" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>'
            f'</svg>'
            + (f'<div class="route-tag" id="b{bid}-rtag">{lbl}</div>' if lbl else "")
        )
        js_lines.append(
            f'(function(){{var p=document.getElementById("b{bid}-rt"),o={{v:1}};tl.to(o,{{v:0,duration:{min(2.0, dur * 0.55):.3f},ease:"power2.inOut",onUpdate:function(){{p.setAttribute("stroke-dashoffset",o.v.toFixed(4));}}}},{start + 0.25:.3f});}})();'
        )
        if lbl:
            js_lines.append(f'tl.from("#b{bid}-rtag", {{scale:0.7, opacity:0, duration:0.35, ease:"back.out(1.6)"}}, {start + 0.65:.3f});')

    elif btype == "stat_card":
        big = esc(b.get("stat", "1/4"))
        desc = esc(b.get("desc", ""))
        pct = float(b.get("ratio", 0.25))
        dash_off = max(0.0, min(1.0, 1.0 - pct))
        overlay_parts.append(
            f'<div class="white-card" id="b{bid}-wc">'
            f'<svg class="pie-svg" viewBox="0 0 140 140"><circle cx="70" cy="70" r="54" fill="none" stroke="#E5E7EB" stroke-width="24"/>'
            f'<circle id="b{bid}-pie" cx="70" cy="70" r="54" fill="none" stroke="#FFD708" stroke-width="24" transform="rotate(-90 70 70)" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/></svg>'
            f'<div class="wc-txt"><div class="wc-big">{big}</div><div class="wc-desc">{desc}</div></div></div>'
        )
        js_lines += [
            f'tl.from("#b{bid}-wc", {{y:-40, scale:0.9, opacity:0, duration:0.45, ease:"back.out(1.5)"}}, {start + 0.2:.3f});',
            f'(function(){{var c=document.getElementById("b{bid}-pie"),o={{v:1}};tl.to(o,{{v:{dash_off:.3f},duration:0.85,ease:"power2.out",onUpdate:function(){{c.setAttribute("stroke-dashoffset",o.v.toFixed(4));}}}},{start + 0.5:.3f});}})();',
        ]

    elif btype == "sat_pins":
        title = esc(b.get("headline", ""))
        pins = b.get("pins", [])
        p_html = []
        for k, pin in enumerate(pins):
            tone = esc(pin.get("color", "blue"))
            p_html.append(
                f'<div class="hq-pin {tone}" id="b{bid}-hp{k}" style="left:{pin.get("x", 540)}px;top:{pin.get("y", 860)}px">{esc(pin.get("label", "HQ"))}</div>'
            )
            js_lines.append(f'tl.from("#b{bid}-hp{k}", {{scale:0, y:24, opacity:0, duration:0.32, ease:"back.out(2)"}}, {start + 0.35 + k * 0.22:.3f});')
        overlay_parts.append(f'<div class="top-title" id="b{bid}-tt">{title}</div>{"".join(p_html)}')
        js_lines.append(f'tl.from("#b{bid}-tt", {{y:-30, opacity:0, duration:0.4}}, {start + 0.15:.3f});')

    elif btype == "recap_list":
        title = esc(b.get("headline", ""))
        num = esc(b.get("number", "1"))
        point = esc(b.get("point", ""))
        overlay_parts.append(
            f'<div class="top-title" id="b{bid}-tt">{title}</div>'
            f'<div class="recap-pill" id="b{bid}-rp"><span class="rp-num">{num}</span><span>{point}</span></div>'
        )
        js_lines += [
            f'tl.from("#b{bid}-tt", {{y:-30, opacity:0, duration:0.4}}, {start + 0.15:.3f});',
            f'tl.from("#b{bid}-rp", {{scale:0.75, opacity:0, duration:0.42, ease:"back.out(1.6)"}}, {start + 0.45:.3f});',
        ]

    elif btype == "cta_question":
        q = esc(b.get("question", "Việt Nam mình có chỗ nào làm được vậy không?"))
        ring = b.get("ring") or {"cx": 540, "cy": 960, "r": 250}
        overlay_parts.append(
            f'<div class="top-title" id="b{bid}-tt">{q}</div>'
            f'<svg class="geo-svg" viewBox="0 0 {W} {H}">'
            f'<circle id="b{bid}-qr" cx="{ring["cx"]}" cy="{ring["cy"]}" r="{ring["r"]}" fill="rgba(255,215,8,0.12)" stroke="#FFD708" stroke-width="10" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>'
            f'<text id="b{bid}-qm" x="{ring["cx"]}" y="{ring["cy"] + 46}" text-anchor="middle" fill="#FFD708" font-size="140" font-weight="800" opacity="0">?</text>'
            f'</svg>'
        )
        js_lines += [
            f'tl.from("#b{bid}-tt", {{y:-30, opacity:0, duration:0.4}}, {start + 0.12:.3f});',
            f'(function(){{var c=document.getElementById("b{bid}-qr"),o={{v:1}};tl.to(o,{{v:0,duration:0.85,ease:"power2.out",onUpdate:function(){{c.setAttribute("stroke-dashoffset",o.v.toFixed(4));}}}},{start + 0.35:.3f});}})();',
            f'tl.to("#b{bid}-qm", {{opacity:1, duration:0.35}}, {start + 0.95:.3f});',
        ]

    beat_html = (
        f'<div id="b{bid}" class="clip beat" data-start="{start:.3f}" data-duration="{dur:.3f}" data-track-index="1">'
        f'{bg_html}<div class="scrim"></div>{"".join(overlay_parts)}</div>'
    )
    return beat_html, "\n".join(js_lines)


def write_asset_guide(proj, assets_spec, slug):
    lines = [
        f"# Hướng dẫn tài liệu Geo-Story 9:16: `{slug}` (v1 Tự động → v2 Nâng cấp)",
        "",
        "1. **Bản v1:** AI tự tải ảnh vệ tinh Esri + vẽ bản đồ ranh giới thật Natural Earth để dựng bản xem trước.",
        "2. **Bản v2 (90% như `singapore.mp4`):** Thay các cảnh đánh dấu **CAO** bằng ảnh vệ tinh góc nghiêng 3D (Google Earth Studio) hoặc bản đồ màu đậm hơn vào `output/<slug>/assets/img/`, sau đó bấm `rerender.bat`.",
        "",
        "| Cảnh & Mốc giây | File đích | Loại | Ưu tiên | Hướng dẫn lấy tài liệu |",
        "|---|---|---|---|---|",
    ]
    for it in assets_spec:
        ext = "svg" if it.get("kind") == "map" else "jpg"
        sub = "maps" if ext == "svg" else "img"
        prio = "**CAO**" if it.get("priority") == "high" else "Thường"
        lines.append(f"| {it.get('page', '')} | `assets/{sub}/{it['id']}.{ext}` | {it.get('kind', 'satellite')} | {prio} | {it.get('guide', '')} |")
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
    beats_html, beats_js, cap_html, cap_js, assets_spec, sfx_tags = [], [], [], [], [], []
    cid = 0
    track_idx = 20

    for bid, b, st, en, sents in resolved:
        bh, bj = build_beat(bid, b, st, en)
        beats_html.append(bh)
        beats_js.append(bj)
        if b.get("asset"):
            a = dict(b["asset"])
            a.setdefault("width", W)
            a.setdefault("height", H)
            a.setdefault("page", f"Cảnh {bid:02d} ({int(st//60):02d}:{int(st%60):02d}–{int(en//60):02d}:{int(en%60):02d})")
            assets_spec.append(a)
        for s in sents:
            txt = (s.get("text") or "").strip()
            if not txt:
                continue
            cid += 1
            hl = s.get("hl") or b.get("highlight_word", "")
            cap_html.append(f'<div class="gcap" id="gcap{cid}">{format_caption(txt, hl)}</div>')
            cap_js.append(f'tl.set("#gcap{cid}", {{autoAlpha:1}}, {float(s["start"]):.3f});')
            cap_js.append(f'tl.set("#gcap{cid}", {{autoAlpha:0}}, {float(s["end"]) + 0.12:.3f});')
        if os.path.isfile(os.path.join(proj, "assets", "sfx_ping.wav")):
            sfx_tags.append(
                f'<audio id="sfx-{bid}" src="assets/sfx_ping.wav" data-start="{st + 0.25:.3f}" data-duration="0.6" data-track-index="{track_idx}" data-volume="0.42"></audio>'
            )
            track_idx += 1

    mix_tag = (
        f'<audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total:.3f}" data-track-index="9" data-volume="1"></audio>'
        if os.path.isfile(os.path.join(proj, "assets", "mix.wav"))
        else ""
    )

    page_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{esc(sb.get("title", "Pro GeoStory 9:16"))}</title>
<style>
@font-face {{ font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-Bold.ttf"); font-weight: 700; }}
@font-face {{ font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-ExtraBold.ttf"); font-weight: 800; }}
@font-face {{ font-family: "IBM Plex Mono"; src: url("assets/fonts/IBMPlexMono-Bold.ttf"); font-weight: 700; }}
:root {{ --land: #D97925; --redmap: #C81E2B; --blue: #2563EB; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: #2D6E7E; font-family: "Be Vietnam Pro", sans-serif; color: #FFFFFF; }}
#root {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; }}
.beat {{ position: absolute; inset: 0; overflow: hidden; }}
.map-bg {{ position: absolute; inset: -40px; z-index: 0; }}
.map-bg img, .map-bg svg {{ width: 100%; height: 100%; object-fit: cover; }}
.scrim {{ position: absolute; inset: 0; z-index: 1; background: linear-gradient(180deg, rgba(0,0,0,0.34) 0%, transparent 28%, transparent 66%, rgba(0,0,0,0.52) 100%); pointer-events: none; }}
.geo-svg {{ position: absolute; inset: 0; width: 100%; height: 100%; z-index: 4; pointer-events: none; }}
.pill-stack {{ position: absolute; top: 185px; left: 72px; z-index: 6; display: flex; flex-direction: column; gap: 18px; align-items: flex-start; }}
.pill {{ display: inline-flex; align-items: center; gap: 18px; background: #FFFFFF; color: #161616; font-size: 40px; font-weight: 800; padding: 16px 28px; border-radius: 16px; box-shadow: 0 14px 34px rgba(0,0,0,0.36); }}
.p-ico {{ width: 46px; height: 46px; border-radius: 10px; display: inline-flex; align-items: center; justify-content: center; font-size: 32px; color: #FFF; }}
.p-ico.ok {{ background: #16A34A; }}
.p-ico.no {{ background: #DC2626; }}
.route-tag {{ position: absolute; top: 680px; left: 96px; z-index: 6; background: #FFD708; color: #111; font-size: 36px; font-weight: 800; padding: 12px 26px; border-radius: 10px; box-shadow: 0 10px 24px rgba(0,0,0,0.38); }}
.white-card {{ position: absolute; top: 210px; left: 72px; right: 72px; z-index: 6; background: #FFFFFF; color: #151515; border-radius: 22px; padding: 34px 36px; display: flex; align-items: center; gap: 30px; box-shadow: 0 22px 54px rgba(0,0,0,0.42); }}
.pie-svg {{ width: 170px; height: 170px; flex-shrink: 0; }}
.wc-big {{ font-size: 86px; font-weight: 800; line-height: 1.1; color: #111; }}
.wc-desc {{ font-size: 34px; font-weight: 700; line-height: 1.3; color: #333; margin-top: 6px; }}
.top-title {{ position: absolute; top: 190px; left: 72px; right: 72px; z-index: 6; text-align: center; font-size: 56px; font-weight: 800; line-height: 1.24; color: #FFD708; text-shadow: 0 4px 0 #111, 0 8px 24px rgba(0,0,0,0.85); }}
.hq-pin {{ position: absolute; z-index: 6; transform: translate(-50%, -50%); font-size: 30px; font-weight: 800; padding: 10px 22px; border-radius: 12px; border: 4px solid #FFF; box-shadow: 0 12px 28px rgba(0,0,0,0.45); }}
.hq-pin.blue {{ background: #2563EB; color: #FFF; }}
.hq-pin.red {{ background: #DC2626; color: #FFF; }}
.hq-pin.yellow {{ background: #FFD708; color: #111; }}
.recap-pill {{ position: absolute; top: 360px; left: 72px; z-index: 6; display: inline-flex; align-items: center; gap: 20px; background: #FFFFFF; color: #111; font-size: 42px; font-weight: 800; padding: 18px 32px; border-radius: 16px; box-shadow: 0 16px 36px rgba(0,0,0,0.4); }}
.rp-num {{ background: #DC2626; color: #FFF; width: 54px; height: 54px; border-radius: 10px; display: inline-flex; align-items: center; justify-content: center; }}
.cr {{ position: absolute; top: 118px; left: 72px; font-size: 16px; background: rgba(0,0,0,0.5); color: #EEE; padding: 4px 10px; border-radius: 4px; z-index: 10; }}
#gcaptions {{ position: absolute; left: 68px; right: 68px; bottom: 300px; z-index: 20; text-align: center; pointer-events: none; }}
.gcap {{ position: absolute; left: 0; right: 0; bottom: 0; opacity: 0; visibility: hidden; font-size: 54px; font-weight: 800; line-height: 1.28; color: #FFFFFF; -webkit-text-stroke: 3px #111111; paint-order: stroke fill; text-shadow: 0 6px 20px rgba(0,0,0,0.9); }}
.gcap .yhl {{ color: #FFD708; }}
</style>
</head>
<body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
{"".join(beats_html)}
<div id="gcaptions">{"".join(cap_html)}</div>
{mix_tag}
{"".join(sfx_tags)}
</div>
<script src="assets/gsap.min.js"></script>
<script>
window.__timelines = window.__timelines || {{}};
var tl = gsap.timeline({{ paused: true }});
{"".join(beats_js)}
{"".join(cap_js)}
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
    print(f"-> Compiled pro-geostory-9x16: {len(resolved)} beats, {total:.2f}s, {len(assets_spec)} map/sat assets")
    print(f"   Asset checklist: {os.path.join(proj, 'ASSET-GUIDE.md')}")


if __name__ == "__main__":
    main()
