#!/usr/bin/env python3
"""Data-driven compiler for pro-editorial-9x16 (1080x1920, 30fps).

Reads <project>/storyboard.json (and optional assets/timing.json), compiles:
  - index.html (HyperFrames + GSAP timeline + Karaoke captions + SFX)
  - hyperframes.json
  - assets.json (for _shared/scripts/fetch_assets.py)
  - ASSET-GUIDE.md (per-slot checklist for user v2 asset upgrade)

Usage:
  python build_editorial.py <project-dir>
"""
import html
import json
import os
import sys

W, H, FPS = 1080, 1920, 30

DEFAULT_SFX = {
    "hook_stat": ("sfx_hit.wav", 0.65),
    "news_highlight": ("sfx_click.wav", 0.45),
    "sticker_cutout": ("sfx_whoosh.wav", 0.48),
    "chart_bar": ("sfx_ping.wav", 0.50),
    "chart_line": ("sfx_ping.wav", 0.50),
    "policy_flow": ("sfx_click.wav", 0.42),
    "stamp_doc": ("sfx_hit.wav", 0.70),
    "price_table": ("sfx_whoosh.wav", 0.48),
}


def esc(val):
    return html.escape(str(val or ""))


def resolve_beat_times(sb, timing):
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
            dur = float(b.get("duration", 5.5))
            start = cursor
            end = cursor + dur
            cap = b.get("caption") or b.get("headline") or ""
            beat_sents = [{"text": cap, "start": start + 0.3, "end": end - 0.3}] if cap else []
        cursor = end
        resolved.append((idx + 1, b, round(start, 3), round(end, 3), beat_sents))
    total = round(float(timing["total"]), 3) if (timing and timing.get("total")) else round(cursor, 3)
    if resolved and total > resolved[-1][3]:
        i, b, s, _, bs = resolved[-1]
        resolved[-1] = (i, b, s, total, bs)
    return resolved, total


def render_timeline_runner(bid, tl):
    if not tl:
        return ""
    y0 = esc(tl.get("start", ""))
    y1 = esc(tl.get("end", ""))
    active = esc(tl.get("active", y0))
    return (
        f'<div class="tl-bar" id="b{bid}-tl">'
        f'<span class="tl-yr active">{y0}</span>'
        f'<div class="tl-track"><div class="tl-fill" id="b{bid}-tl-fill"></div>'
        f'<div class="tl-dot" id="b{bid}-tl-dot"></div></div>'
        f'<span class="tl-yr">{y1}</span>'
        f'<div class="tl-badge">{active}</div>'
        f'</div>'
    )


def render_asset_layer(bid, asset):
    if not asset:
        return ""
    aid = asset["id"]
    kind = asset.get("kind", "photo")
    cls = "stage-img sat-bg" if kind == "satellite" else "stage-img"
    return f'<div class="{cls}" id="b{bid}-bg"><!--asset:{aid}--><!--/asset:{aid}--></div>'


def build_beat_html_and_js(bid, b, start, end):
    btype = b.get("type", "hook_stat")
    stage = b.get("stage", "dark")
    dur = max(1.5, end - start)
    asset = b.get("asset")
    aid = asset["id"] if asset else ""
    tl_html = render_timeline_runner(bid, b.get("timeline"))
    kicker = f'<div class="kicker" id="b{bid}-kicker">{esc(b.get("kicker"))}</div>' if b.get("kicker") else ""
    headline = f'<div class="headline" id="b{bid}-hl">{esc(b.get("headline"))}</div>' if b.get("headline") else ""
    source = f'<div class="src-note">{esc(b.get("source"))}</div>' if b.get("source") else ""

    bg_html = render_asset_layer(bid, asset) if stage in ("satellite", "broll") and btype not in ("sticker_cutout", "news_highlight") else ""
    body_parts = []
    js_lines = []
    if bg_html:
        js_lines.append(
            f'tl.fromTo("#b{bid}-bg", {{scale:1.0, x:0, y:0}}, {{scale:1.10, x:-14, y:-10, duration:{dur:.3f}, ease:"none"}}, {start:.3f});'
        )
    if b.get("timeline"):
        js_lines.append(
            f'tl.fromTo("#b{bid}-tl-fill", {{scaleX:0}}, {{scaleX:1, duration:{dur:.3f}, ease:"none", transformOrigin:"left center"}}, {start:.3f});'
        )
        js_lines.append(
            f'tl.fromTo("#b{bid}-tl-dot", {{x:0}}, {{x:680, duration:{dur:.3f}, ease:"none"}}, {start:.3f});'
        )

    if btype == "hook_stat":
        stat = esc(b.get("stat", ""))
        stat_sub = esc(b.get("stat_sub", ""))
        tone = "red" if b.get("tone") == "red" else "lime"
        body_parts.append(
            f'<div class="center-stack">{kicker}{headline}'
            f'<div class="hero-stat {tone}" id="b{bid}-stat">{stat}</div>'
            f'<div class="stat-sub" id="b{bid}-sub">{stat_sub}</div>{source}</div>'
        )
        js_lines += [
            f'tl.from("#b{bid}-hl", {{y:42, opacity:0, duration:0.45, ease:"power3.out"}}, {start + 0.08:.3f});',
            f'tl.from("#b{bid}-stat", {{scale:0.72, opacity:0, duration:0.48, ease:"back.out(1.6)"}}, {start + 0.35:.3f});',
            f'tl.from("#b{bid}-sub", {{y:24, opacity:0, duration:0.35, ease:"power2.out"}}, {start + 0.65:.3f});',
        ]

    elif btype == "news_highlight":
        outlet = esc(b.get("outlet", "BÁO CHÍ"))
        news_title = esc(b.get("news_title", b.get("headline", "")))
        quote_before = esc(b.get("quote_before", ""))
        quote_hl = esc(b.get("quote_highlight", ""))
        quote_after = esc(b.get("quote_after", ""))
        img_slot = f'<div class="news-photo" id="b{bid}-nimg"><!--asset:{aid}--><!--/asset:{aid}--></div>' if aid else ""
        body_parts.append(
            f'<div class="news-wrap">{kicker}'
            f'<div class="news-card" id="b{bid}-card">'
            f'<div class="news-head"><span class="news-outlet">{outlet}</span><span class="news-date">{esc(b.get("date", ""))}</span></div>'
            f'<div class="news-title">{news_title}</div>'
            f'{img_slot}'
            f'<div class="news-body">{quote_before} '
            f'<span class="hl-mark" id="b{bid}-hlmark"><span class="hl-bg" id="b{bid}-hlbg"></span><span class="hl-txt">{quote_hl}</span></span> '
            f'{quote_after}</div>'
            f'<svg class="red-oval" id="b{bid}-oval" viewBox="0 0 420 110"><ellipse cx="210" cy="55" rx="198" ry="44" fill="none" stroke="#E3202E" stroke-width="6" stroke-dasharray="900" stroke-dashoffset="900" id="b{bid}-oval-p"/></svg>'
            f'</div>{source}</div>'
        )
        js_lines += [
            f'tl.from("#b{bid}-card", {{y:60, rotation:-2.2, opacity:0, duration:0.45, ease:"power3.out"}}, {start + 0.1:.3f});',
            f'tl.to("#b{bid}-card", {{scale:1.03, rotation:0, duration:{max(1.0, dur - 0.65):.3f}, ease:"none"}}, {start + 0.60:.3f});',
            f'tl.fromTo("#b{bid}-hlbg", {{scaleX:0}}, {{scaleX:1, duration:0.65, ease:"power2.inOut", transformOrigin:"left center"}}, {start + 0.85:.3f});',
            f'tl.to("#b{bid}-oval-p", {{strokeDashoffset:0, duration:0.75, ease:"power2.out"}}, {start + 1.45:.3f});',
        ]

    elif btype == "sticker_cutout":
        tag = esc(b.get("tag", ""))
        sub = esc(b.get("sub", ""))
        img_box = f'<div class="sticker-frame" id="b{bid}-stk"><!--asset:{aid}--><!--/asset:{aid}--></div>' if aid else ""
        body_parts.append(
            f'<div class="center-stack">{kicker}{headline}{img_box}'
            f'<div class="tape-label" id="b{bid}-tape">{tag}</div>'
            f'<div class="stat-sub" id="b{bid}-sub">{sub}</div>{source}</div>'
        )
        js_lines += [
            f'tl.from("#b{bid}-stk", {{y:75, scale:0.86, rotation:-4, opacity:0, duration:0.50, ease:"back.out(1.4)"}}, {start + 0.12:.3f});',
            f'tl.to("#b{bid}-stk", {{y:-10, rotation:1.5, duration:{max(1.0, dur - 0.72):.3f}, ease:"none"}}, {start + 0.68:.3f});',
            f'tl.from("#b{bid}-tape", {{scale:0.6, rotation:-6, opacity:0, duration:0.35, ease:"back.out(1.7)"}}, {start + 0.55:.3f});',
        ]

    elif btype == "chart_bar":
        bars = b.get("bars", [])
        max_v = max([float(x.get("value", 1)) for x in bars] + [1.0])
        bar_html = []
        for k, bar in enumerate(bars):
            pct = max(8.0, min(100.0, float(bar.get("value", 0)) / max_v * 100.0))
            col = bar.get("color", "lime")
            bar_html.append(
                f'<div class="bar-col">'
                f'<div class="bar-val {col}" id="b{bid}-bv{k}">{esc(bar.get("display", bar.get("value", "")))}</div>'
                f'<div class="bar-track"><div class="bar-fill {col}" id="b{bid}-bf{k}" style="height:{pct:.1f}%"></div></div>'
                f'<div class="bar-lbl">{esc(bar.get("label", ""))}</div></div>'
            )
            t_bar = start + 0.35 + k * 0.25
            js_lines += [
                f'tl.fromTo("#b{bid}-bf{k}", {{scaleY:0}}, {{scaleY:1, duration:0.55, ease:"power3.out", transformOrigin:"bottom center"}}, {t_bar:.3f});',
                f'tl.from("#b{bid}-bv{k}", {{y:18, opacity:0, duration:0.32}}, {t_bar + 0.25:.3f});',
            ]
        body_parts.append(
            f'<div class="chart-wrap">{kicker}{headline}'
            f'<div class="bars-grid">{"".join(bar_html)}</div>{source}</div>'
        )

    elif btype == "chart_line":
        pts = b.get("points", [])
        vals = [float(p.get("value", 0)) for p in pts] or [0.0, 1.0]
        vmin, vmax = min(vals), max(vals)
        span = max(vmax - vmin, 1e-6)
        svg_w, svg_h, pad_x, pad_y = 860, 440, 60, 50
        coords = []
        lbls = []
        for idx_p, p in enumerate(pts):
            x = pad_x + (svg_w - 2 * pad_x) * (idx_p / max(1, len(pts) - 1))
            y = svg_h - pad_y - (svg_h - 2 * pad_y) * ((float(p.get("value", 0)) - vmin) / span)
            coords.append((x, y))
            lbls.append(f'<text x="{x:.1f}" y="{svg_h - 10}" text-anchor="middle" class="svg-axis">{esc(p.get("label", ""))}</text>')
        path_d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in coords) if coords else "M60 390 L800 90"
        lx, ly = coords[-1] if coords else (800, 90)
        peak_txt = esc(b.get("peak_label", ""))
        body_parts.append(
            f'<div class="chart-wrap">{kicker}{headline}'
            f'<div class="line-box"><svg viewBox="0 0 {svg_w} {svg_h}" class="line-svg">'
            f'<line x1="{pad_x}" y1="{svg_h - pad_y}" x2="{svg_w - pad_x}" y2="{svg_h - pad_y}" stroke="rgba(255,255,255,.35)" stroke-width="2"/>'
            f'<path id="b{bid}-lpath" d="{path_d}" fill="none" stroke="#CBF73E" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>'
            f'<circle id="b{bid}-lpt" cx="{lx:.1f}" cy="{ly:.1f}" r="11" fill="#CBF73E" opacity="0"/>'
            f'{"".join(lbls)}</svg>'
            f'<div class="peak-badge" id="b{bid}-peak">{peak_txt}</div></div>{source}</div>'
        )
        js_lines += [
            f'(function(){{var p=document.getElementById("b{bid}-lpath");var o={{v:1}};tl.to(o,{{v:0,duration:{min(2.2, dur * 0.55):.3f},ease:"power2.inOut",onUpdate:function(){{p.setAttribute("stroke-dashoffset",o.v.toFixed(4));}}}},{start + 0.3:.3f});}})();',
            f'tl.to("#b{bid}-lpt", {{opacity:1, duration:0.25}}, {start + 0.3 + min(2.2, dur * 0.55):.3f});',
            f'tl.from("#b{bid}-peak", {{scale:0.7, opacity:0, duration:0.35, ease:"back.out(1.6)"}}, {start + 0.35 + min(2.2, dur * 0.55):.3f});',
        ]

    elif btype == "policy_flow":
        steps = b.get("steps", [])
        nodes_html = []
        step_dt = max(0.55, (dur - 0.8) / max(1, len(steps)))
        for k, st in enumerate(steps):
            arrow = f'<div class="flow-arrow" id="b{bid}-fa{k}">↓</div>' if k > 0 else ""
            nodes_html.append(
                f'{arrow}<div class="flow-box" id="b{bid}-fb{k}">'
                f'<div class="flow-title">{esc(st.get("title", ""))}</div>'
                f'<div class="flow-sub">{esc(st.get("sub", ""))}</div></div>'
            )
            t_node = start + 0.25 + k * step_dt
            if k > 0:
                js_lines.append(f'tl.fromTo("#b{bid}-fa{k}", {{scaleY:0, opacity:0}}, {{scaleY:1, opacity:1, duration:0.25}}, {t_node - 0.15:.3f});')
            js_lines.append(f'tl.to("#b{bid}-fb{k}", {{opacity:1, scale:1, borderColor:"#CBF73E", boxShadow:"0 0 36px rgba(203,247,62,0.42)", duration:0.35, ease:"back.out(1.4)"}}, {t_node:.3f});')
        body_parts.append(f'<div class="flow-wrap">{kicker}{headline}<div class="flow-stack">{"".join(nodes_html)}</div>{source}</div>')

    elif btype == "stamp_doc":
        doc_title = esc(b.get("doc_title", ""))
        doc_body = esc(b.get("doc_body", ""))
        stamp = esc(b.get("stamp", "HẾT HIỆU LỰC"))
        body_parts.append(
            f'<div class="center-stack">{kicker}'
            f'<div class="doc-sheet" id="b{bid}-doc">'
            f'<div class="doc-top">{doc_title}</div>'
            f'<div class="doc-body">{doc_body}</div>'
            f'<div class="red-stamp" id="b{bid}-stamp">{stamp}</div>'
            f'</div>{source}</div>'
        )
        js_lines += [
            f'tl.from("#b{bid}-doc", {{y:60, opacity:0, rotation:-2, duration:0.45, ease:"power3.out"}}, {start + 0.1:.3f});',
            f'tl.fromTo("#b{bid}-stamp", {{scale:2.4, opacity:0, rotation:-18}}, {{scale:1, opacity:1, rotation:-8, duration:0.28, ease:"power4.in"}}, {start + 0.95:.3f});',
            f'tl.to("#b{bid}-doc", {{x:6, duration:0.05, yoyo:true, repeat:3}}, {start + 1.22:.3f});',
            f'tl.to("#b{bid}-doc", {{scale:1.035, duration:{max(1.0, dur - 1.5):.3f}, ease:"none"}}, {start + 1.45:.3f});',
        ]

    elif btype == "price_table":
        cols = b.get("columns", ["Hạng mục", "Giá trị", "Nguồn"])
        rows = b.get("rows", [])
        th = "".join(f"<th>{esc(c)}</th>" for c in cols)
        tr_list = []
        for r_i, row in enumerate(rows):
            hl_cls = " hl-row" if row.get("highlight") else ""
            tds = "".join(f"<td>{esc(c)}</td>" for c in row.get("cells", []))
            tr_list.append(f'<tr class="{hl_cls}" id="b{bid}-tr{r_i}">{tds}</tr>')
            js_lines.append(f'tl.from("#b{bid}-tr{r_i}", {{x:-30, opacity:0, duration:0.35, ease:"power2.out"}}, {start + 0.35 + r_i * 0.28:.3f});')
        body_parts.append(
            f'<div class="table-wrap">{kicker}{headline}'
            f'<table class="pro-table"><thead><tr>{th}</tr></thead><tbody>{"".join(tr_list)}</tbody></table>'
            f'{source}</div>'
        )

    beat_html = (
        f'<div id="b{bid}" class="clip beat stage-{esc(stage)}" data-start="{start:.3f}" data-duration="{dur:.3f}" data-track-index="1">'
        f'{bg_html}<div class="stage-scrim"></div>{tl_html}{"".join(body_parts)}</div>'
    )
    return beat_html, "\n".join(js_lines)


def build_karaoke_captions(resolved):
    cap_html = []
    cap_js = []
    cid = 0
    for _, _, _, _, sents in resolved:
        for s in sents:
            txt = (s.get("text") or "").strip()
            if not txt:
                continue
            cid += 1
            st = float(s["start"])
            en = float(s["end"])
            words = txt.split()
            spans = "".join(f'<span class="w" id="c{cid}w{k}">{esc(w)}</span> ' for k, w in enumerate(words))
            cap_html.append(f'<div class="cap-line" id="cap{cid}">{spans}</div>')
            cap_js.append(f'tl.set("#cap{cid}", {{autoAlpha:1}}, {st:.3f});')
            w_dur = max(0.08, (en - st) / max(1, len(words)))
            for k in range(len(words)):
                wt = st + k * w_dur
                cap_js.append(f'tl.to("#c{cid}w{k}", {{color:"#CBF73E", scale:1.12, duration:0.08}}, {wt:.3f});')
                if k > 0:
                    cap_js.append(f'tl.to("#c{cid}w{k-1}", {{color:"#FFFFFF", scale:1.0, duration:0.08}}, {wt:.3f});')
            cap_js.append(f'tl.set("#cap{cid}", {{autoAlpha:0}}, {en + 0.12:.3f});')
    return "\n".join(cap_html), "\n".join(cap_js)


def write_asset_guide(proj, assets_spec, slug):
    lines = [
        f"# Hướng dẫn tài liệu cho video: `{slug}` (v1 Tự động → v2 Chất lượng 90%)",
        "",
        "## Quy trình 2 bước",
        "1. **Bản v1 (AI tự tải sẵn):** Chạy `fetch_assets.py` để lấy ảnh tự do (Wikimedia/NASA/vệ tinh Esri) và xem trước bản dựng v1.",
        "2. **Nâng cấp bản v2 (90% như video mẫu):** Thu thập các tư liệu đánh dấu **ƯU TIÊN CAO** dưới đây, chép đè đúng tên file vào `output/<slug>/assets/img/` (hoặc `assets/broll/`) rồi click đúp **`rerender.bat`**.",
        "",
        "| Cảnh & Mốc giây | File đích | Vai trò | Ưu tiên | Cách lấy / chụp đúng chuẩn |",
        "|---|---|---|---|---|",
    ]
    for it in assets_spec:
        ext = "png" if it.get("role") == "cutout" else "jpg"
        prio = "**CAO**" if it.get("priority") == "high" else "Thường"
        lines.append(
            f"| {it.get('page', '')} | `assets/img/{it['id']}.{ext}` | {it.get('role', it.get('kind', 'photo'))} | {prio} | {it.get('guide', it.get('query', ''))} |"
        )
    if not assets_spec:
        lines.append("| *(chưa khai báo asset ảnh trong storyboard)* | — | — | — | — |")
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

    resolved, total = resolve_beat_times(sb, timing)
    beats_html, beats_js, sfx_tags, assets_spec = [], [], [], []
    track_idx = 20

    for bid, b, st, en, _ in resolved:
        bh, bj = build_beat_html_and_js(bid, b, st, en)
        beats_html.append(bh)
        beats_js.append(bj)
        if b.get("asset"):
            a = dict(b["asset"])
            a.setdefault("page", f"Cảnh {bid:02d} ({int(st//60):02d}:{int(st%60):02d}–{int(en//60):02d}:{int(en%60):02d})")
            assets_spec.append(a)
        sfx_name, sfx_vol = DEFAULT_SFX.get(b.get("type", ""), ("sfx_whoosh.wav", 0.45))
        if b.get("sfx"):
            sfx_name = b["sfx"]
        if os.path.isfile(os.path.join(proj, "assets", sfx_name)):
            sfx_at = st + (0.95 if b.get("type") == "stamp_doc" else 0.10)
            sfx_tags.append(
                f'<audio id="sfx-{bid}" src="assets/{sfx_name}" data-start="{sfx_at:.3f}" data-duration="1.2" data-track-index="{track_idx}" data-volume="{sfx_vol}"></audio>'
            )
            track_idx += 1

    cap_html, cap_js = build_karaoke_captions(resolved)
    mix_tag = (
        f'<audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total:.3f}" data-track-index="9" data-volume="1"></audio>'
        if os.path.isfile(os.path.join(proj, "assets", "mix.wav"))
        else ""
    )

    page_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{esc(sb.get("title", "Pro Editorial 9:16"))}</title>
<style>
@font-face {{ font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-Bold.ttf"); font-weight: 700; }}
@font-face {{ font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-ExtraBold.ttf"); font-weight: 800; }}
@font-face {{ font-family: "Inter"; src: url("assets/fonts/Inter.ttf"); font-weight: 400 900; }}
@font-face {{ font-family: "Barlow Condensed"; src: url("assets/fonts/BarlowCondensed-ExtraBold.ttf"); font-weight: 800; }}
@font-face {{ font-family: "IBM Plex Mono"; src: url("assets/fonts/IBMPlexMono-Bold.ttf"); font-weight: 700; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: #0D0B0C; font-family: "Be Vietnam Pro", "Inter", sans-serif; color: #FFFFFF; }}
#root {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; }}
.beat {{ position: absolute; inset: 0; overflow: hidden; padding: 170px 72px 300px; display: flex; flex-direction: column; justify-content: center; }}
.stage-dark {{ background: #0D0B0C; background-image: linear-gradient(rgba(255,255,255,.035) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.035) 1px, transparent 1px); background-size: 72px 72px; }}
.stage-satellite, .stage-broll {{ background: #0B1012; }}
.stage-kraft {{ background: #B7A98B; color: #161412; }}
.stage-wood {{ background: radial-gradient(circle at 50% 35%, #6A4F3A 0%, #3E2B1E 100%); }}
.stage-img {{ position: absolute; inset: -40px; z-index: 0; }}
.stage-img img {{ width: 100%; height: 100%; object-fit: cover; filter: brightness(0.45) contrast(1.08); }}
.stage-scrim {{ position: absolute; inset: 0; z-index: 1; background: radial-gradient(circle at 50% 45%, rgba(0,0,0,0.08) 0%, rgba(0,0,0,0.58) 100%); pointer-events: none; }}
.stage-kraft .stage-scrim {{ background: radial-gradient(circle at 50% 45%, rgba(255,248,230,0.05) 0%, rgba(50,38,20,0.22) 100%); }}
.center-stack, .news-wrap, .chart-wrap, .flow-wrap, .table-wrap {{ position: relative; z-index: 3; display: flex; flex-direction: column; gap: 26px; align-items: center; text-align: center; width: 100%; }}
.kicker {{ font-family: "IBM Plex Mono", monospace; font-size: 32px; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; background: #CBF73E; color: #0D0B0C; padding: 8px 22px; border-radius: 6px; }}
.headline {{ font-size: 62px; font-weight: 800; line-height: 1.24; letter-spacing: -0.5px; text-transform: uppercase; }}
.stage-kraft .headline {{ color: #161412; }}
.hero-stat {{ font-family: "Barlow Condensed", "Be Vietnam Pro", sans-serif; font-size: 164px; font-weight: 800; line-height: 1.15; letter-spacing: -1px; }}
.hero-stat.lime {{ color: #CBF73E; text-shadow: 0 10px 40px rgba(203,247,62,0.35); }}
.hero-stat.red {{ color: #E3202E; text-shadow: 0 10px 40px rgba(227,32,46,0.35); }}
.stat-sub {{ font-size: 38px; font-weight: 700; line-height: 1.32; opacity: 0.92; max-width: 880px; }}
.src-note {{ font-family: "IBM Plex Mono", monospace; font-size: 24px; opacity: 0.72; margin-top: 8px; }}
.tl-bar {{ position: absolute; top: 96px; left: 72px; right: 72px; z-index: 6; display: flex; align-items: center; gap: 20px; }}
.tl-yr {{ font-size: 34px; font-weight: 800; font-style: italic; }}
.tl-yr.active {{ color: #CBF73E; }}
.tl-track {{ position: relative; flex: 1; height: 6px; background: rgba(255,255,255,0.28); border-radius: 3px; }}
.tl-fill {{ position: absolute; inset: 0; background: #CBF73E; border-radius: 3px; }}
.tl-dot {{ position: absolute; left: 0; top: -11px; width: 28px; height: 28px; margin-left: -14px; border-radius: 50%; background: #E3202E; border: 4px solid #FFF; }}
.tl-badge {{ position: absolute; top: 44px; left: 50%; transform: translateX(-50%); background: #CBF73E; color: #0D0B0C; font-size: 28px; font-weight: 800; padding: 4px 16px; border-radius: 4px; }}
.news-card {{ position: relative; width: 100%; background: #F8F8F5; color: #151515; border-radius: 14px; padding: 42px; text-align: left; box-shadow: 0 26px 70px rgba(0,0,0,0.58); }}
.news-head {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 3px solid #E3202E; padding-bottom: 14px; margin-bottom: 22px; }}
.news-outlet {{ font-size: 30px; font-weight: 800; color: #E3202E; text-transform: uppercase; }}
.news-date {{ font-family: "IBM Plex Mono", monospace; font-size: 24px; color: #555; }}
.news-title {{ font-size: 44px; font-weight: 800; line-height: 1.28; margin-bottom: 22px; color: #111; }}
.news-photo {{ width: 100%; height: 290px; border-radius: 8px; overflow: hidden; margin-bottom: 22px; background: #DDD; position: relative; }}
.news-photo img {{ width: 100%; height: 100%; object-fit: cover; }}
.news-body {{ font-size: 34px; line-height: 1.48; color: #222; }}
.hl-mark {{ position: relative; display: inline-block; padding: 0 8px; font-weight: 800; }}
.hl-bg {{ position: absolute; inset: 2px -2px; background: #CBF73E; z-index: 0; border-radius: 4px; }}
.hl-txt {{ position: relative; z-index: 1; color: #0D0B0C; }}
.red-oval {{ position: absolute; bottom: 26px; left: 50%; transform: translateX(-50%); width: 420px; height: 110px; pointer-events: none; }}
.sticker-frame {{ width: 660px; height: 540px; border: 14px solid #FFFFFF; border-radius: 10px; overflow: hidden; box-shadow: 0 26px 60px rgba(0,0,0,0.5); background: #222; position: relative; }}
.sticker-frame img {{ width: 100%; height: 100%; object-fit: cover; }}
.tape-label {{ background: #CBF73E; color: #0D0B0C; font-size: 40px; font-weight: 800; padding: 14px 36px; transform: rotate(-2deg); box-shadow: 0 10px 24px rgba(0,0,0,0.35); text-transform: uppercase; }}
.bars-grid {{ display: flex; align-items: flex-end; justify-content: center; gap: 38px; width: 100%; height: 600px; padding: 30px 20px 10px; border-bottom: 4px solid rgba(255,255,255,0.3); }}
.bar-col {{ flex: 1; max-width: 220px; height: 100%; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; gap: 14px; }}
.bar-track {{ width: 100%; flex: 1; display: flex; align-items: flex-end; }}
.bar-fill {{ width: 100%; border-radius: 10px 10px 0 0; }}
.bar-fill.lime {{ background: linear-gradient(180deg, #CBF73E 0%, #8BBF1A 100%); }}
.bar-fill.red {{ background: linear-gradient(180deg, #E3202E 0%, #9E111B 100%); }}
.bar-fill.white {{ background: linear-gradient(180deg, #F0F0F0 0%, #BDBDBD 100%); }}
.bar-val {{ font-size: 44px; font-weight: 800; }}
.bar-val.lime {{ color: #CBF73E; }}
.bar-val.red {{ color: #E3202E; }}
.bar-lbl {{ font-size: 32px; font-weight: 700; opacity: 0.9; }}
.line-box {{ position: relative; width: 100%; background: rgba(15,18,22,0.78); border: 2px solid rgba(255,255,255,0.16); border-radius: 16px; padding: 30px 18px; }}
.line-svg {{ width: 100%; height: auto; display: block; }}
.svg-axis {{ fill: rgba(255,255,255,0.85); font-size: 26px; font-weight: 700; font-family: "IBM Plex Mono", monospace; }}
.peak-badge {{ position: absolute; top: 24px; right: 28px; background: #CBF73E; color: #0D0B0C; font-size: 32px; font-weight: 800; padding: 8px 20px; border-radius: 8px; }}
.flow-stack {{ display: flex; flex-direction: column; align-items: center; gap: 14px; width: 100%; }}
.flow-box {{ width: 820px; padding: 30px 34px; border-radius: 20px; border: 5px solid rgba(203,247,62,0.28); background: rgba(18,22,20,0.92); opacity: 0.25; transform: scale(0.95); }}
.flow-title {{ font-size: 40px; font-weight: 800; color: #CBF73E; line-height: 1.24; }}
.flow-sub {{ font-size: 30px; line-height: 1.32; color: #F2F2F2; margin-top: 6px; }}
.flow-arrow {{ font-size: 46px; font-weight: 800; color: #CBF73E; line-height: 1; opacity: 0; }}
.doc-sheet {{ position: relative; width: 100%; background: #F5F1E6; color: #1A1A1A; border-radius: 8px; padding: 52px 48px 130px; text-align: left; box-shadow: 0 30px 70px rgba(0,0,0,0.58); }}
.doc-top {{ font-family: "IBM Plex Mono", monospace; font-size: 32px; font-weight: 700; border-bottom: 3px solid #222; padding-bottom: 16px; margin-bottom: 26px; text-transform: uppercase; }}
.doc-body {{ font-size: 40px; font-weight: 800; line-height: 1.38; }}
.red-stamp {{ position: absolute; bottom: 26px; right: 36px; border: 8px solid #C91824; color: #C91824; font-size: 52px; font-weight: 800; padding: 12px 28px; border-radius: 8px; letter-spacing: 2px; background: rgba(245,241,230,0.92); opacity: 0; }}
.pro-table {{ width: 100%; border-collapse: collapse; background: rgba(14,17,20,0.88); color: #FFFFFF; border: 2px solid rgba(255,255,255,0.3); font-size: 32px; }}
.pro-table th, .pro-table td {{ padding: 24px 20px; border: 1px solid rgba(255,255,255,0.22); text-align: left; line-height: 1.3; }}
.pro-table th {{ background: rgba(255,255,255,0.1); color: #CBF73E; font-weight: 800; text-transform: uppercase; }}
.pro-table tr.hl-row {{ background: rgba(203,247,62,0.18); color: #CBF73E; font-weight: 800; }}
.cr {{ position: absolute; bottom: 8px; right: 12px; font-size: 16px; background: rgba(0,0,0,0.55); color: #DDD; padding: 3px 8px; border-radius: 4px; }}
#captions {{ position: absolute; left: 64px; right: 64px; bottom: 260px; z-index: 20; text-align: center; pointer-events: none; }}
.cap-line {{ position: absolute; left: 0; right: 0; bottom: 0; opacity: 0; visibility: hidden; font-size: 54px; font-weight: 800; line-height: 1.28; text-shadow: 0 4px 16px rgba(0,0,0,0.95), 0 0 8px rgba(0,0,0,0.95); }}
.cap-line .w {{ display: inline-block; transition: none; }}
</style>
</head>
<body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
{"".join(beats_html)}
<div id="captions">{cap_html}</div>
{mix_tag}
{"".join(sfx_tags)}
</div>
<script src="assets/gsap.min.js"></script>
<script>
window.__timelines = window.__timelines || {{}};
var tl = gsap.timeline({{ paused: true }});
{"".join(beats_js)}
{cap_js}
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
    print(f"-> Compiled pro-editorial-9x16: {len(resolved)} beats, {total:.2f}s, {len(assets_spec)} assets")
    print(f"   Asset checklist: {os.path.join(proj, 'ASSET-GUIDE.md')}")


if __name__ == "__main__":
    main()
