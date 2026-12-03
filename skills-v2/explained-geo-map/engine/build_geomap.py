#!/usr/bin/env python3
"""explained-geo-map v2 — Engine Data-Driven 9:16 (1080x1920) chống lặp 100+ video.

Sửa triệt để lỗi bản cũ:
  - Dùng bản đồ thật Natural Earth (assets/maps/*.svg) hoặc ảnh thật (assets/img/*.jpg), KHÔNG vẽ polygon giả.
  - Vòng tròn vàng luôn gắn với ghim tọa độ + nhãn địa danh cụ thể (không bao giờ là vòng tròn trống).
  - Tuyến đường luôn có đầu mũi tên (<marker>) rõ ràng + ghim điểm đầu & điểm cuối.
  - 6 bảng màu × 10 layout dọc chống lặp (plan --seed / build).

Lệnh:
  python build_geomap.py plan --intents hook,history,paradox,route,outro --seed <slug> [--json]
  python build_geomap.py build <thư-mục-dự-án>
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
    "atlas-coastal": {
        "bg": "#6B9AA0", "land": "#E8D3A4", "accent": "#FFD708", "kw": "#FADD0E",
        "red": "#C61F2E", "blue": "#2B4EA8", "card": "#FFFFFF", "card_ink": "#1F2937",
    },
    "night-satellite": {
        "bg": "#0B1320", "land": "#1E293B", "accent": "#FACC15", "kw": "#FACC15",
        "red": "#EF4444", "blue": "#38BDF8", "card": "#0F172A", "card_ink": "#F8FAFC",
    },
    "vintage-cartography": {
        "bg": "#D9CEB2", "land": "#F4ECD8", "accent": "#B91C1C", "kw": "#FDE047",
        "red": "#991B1B", "blue": "#0F766E", "card": "#FFFDF7", "card_ink": "#292524",
    },
    "tactical-radar": {
        "bg": "#0A1914", "land": "#132A20", "accent": "#A3E635", "kw": "#A3E635",
        "red": "#FB923C", "blue": "#22D3EE", "card": "#0B1F17", "card_ink": "#ECFDF5",
    },
    "crimson-geopolitics": {
        "bg": "#141418", "land": "#27272A", "accent": "#FBBF24", "kw": "#FBBF24",
        "red": "#DC2626", "blue": "#60A5FA", "card": "#FFFFFF", "card_ink": "#18181B",
    },
    "cobalt-ocean": {
        "bg": "#0F2942", "land": "#F1E9D2", "accent": "#F97316", "kw": "#FDE047",
        "red": "#DC2626", "blue": "#2563EB", "card": "#FFFFFF", "card_ink": "#0F172A",
    },
}

LAYOUTS = {
    "hook.target-pin": {"intent": "hook", "geom": "target-pin"},
    "hook.sat-callout": {"intent": "hook", "geom": "sat-callout"},
    "map.year-card": {"intent": "history", "geom": "year-card"},
    "map.dual-hub": {"intent": "history", "geom": "dual-hub"},
    "map.checklist-chips": {"intent": "paradox", "geom": "chips-3"},
    "photo.site-spotlight": {"intent": "paradox", "geom": "photo-spot"},
    "map.route-arrow": {"intent": "route", "geom": "route-arrow"},
    "stat.geo-bars": {"intent": "route", "geom": "geo-bars"},
    "outro.two-hub-verdict": {"intent": "outro", "geom": "two-verdict"},
    "outro.question-cta": {"intent": "outro", "geom": "question-cta"},
}


def esc(s):
    return html.escape(str(s or ""), quote=True)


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
        if d.get("preset") != "explained-geo-map":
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
    rng = random.Random(int(hashlib.md5((args.seed or "geomap").encode()).hexdigest()[:8], 16))

    themes_sorted = sorted(THEMES.keys(), key=lambda k: (used_themes.get(k, 0), rng.random()))
    theme = themes_sorted[0]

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

    out = {"preset": "explained-geo-map", "theme": theme, "beats": plan_beats}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"Theme: {theme}")
        for b in plan_beats:
            print(f"  {b['beat']} [{b['intent']:8s}] -> {b['layout']} ({b['geom']})")


def build_beat_html(idx, b):
    ly = b["layout"]
    bid = f"b{idx}"
    st, dur = b["start"], b["duration"]
    photo = b.get("photo", "")

    if ly == "hook.target-pin":
        px, py = b.get("pin_x", 540), b.get("pin_y", 720)
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="tag" style="left:110px;right:110px;top:240px">{esc(b.get("headline", ""))}</div>
    <svg class="ring" style="left:{px-170}px;top:{py-170}px" viewBox="0 0 340 340">
      <circle class="ring-c" cx="170" cy="170" r="150" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>
      <circle cx="170" cy="170" r="16" fill="var(--accent)" stroke="#111" stroke-width="5"/>
    </svg>
    <div class="pin-badge" style="left:{px-180}px;top:{py+185}px">{esc(b.get("pin_label", "TÂM ĐIỂM"))}</div>
  </div>"""

    if ly == "hook.sat-callout":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="sat-photo"><img src="{esc(photo)}" alt=""></div>
    <div class="tag" style="left:90px;right:90px;top:240px">{esc(b.get("headline", ""))}</div>
    <div class="card" style="left:110px;right:110px;top:860px">{esc(b.get("card_title", ""))}<small>{esc(b.get("card_sub", ""))}</small></div>
  </div>"""

    if ly == "map.year-card":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="year">{esc(b.get("year", "2021"))}</div>
    <div class="card" style="left:100px;right:100px;top:410px">{esc(b.get("card_title", ""))}<small>{esc(b.get("card_sub", ""))}</small></div>
  </div>"""

    if ly == "map.dual-hub":
        h1, h2 = b.get("hub1", {}), b.get("hub2", {})
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="tag" style="left:100px;right:100px;top:210px">{esc(b.get("headline", ""))}</div>
    <div class="hub-row">
      <div class="hub-card"><b>{esc(h1.get("title",""))}</b><span>{esc(h1.get("desc",""))}</span></div>
      <div class="hub-card alt"><b>{esc(h2.get("title",""))}</b><span>{esc(h2.get("desc",""))}</span></div>
    </div>
  </div>"""

    if ly == "map.checklist-chips":
        chips = b.get("chips", [])
        chips_html = "".join(
            f'<div class="chip" style="top:{420 + j*135}px">{esc(c.get("label",""))}: <b>{esc(c.get("val",""))}</b></div>'
            for j, c in enumerate(chips[:3])
        )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="tag" style="left:90px;right:90px;top:240px">{esc(b.get("headline", ""))}</div>
    {chips_html}
  </div>"""

    if ly == "photo.site-spotlight":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="tag" style="left:100px;right:100px;top:220px">{esc(b.get("headline", ""))}</div>
    <div class="spot-frame"><img src="{esc(photo)}" alt=""></div>
    <div class="dark" style="left:140px;right:140px;top:860px;text-align:center">{esc(b.get("caption", ""))}</div>
  </div>"""

    if ly == "map.route-arrow":
        x1, y1 = b.get("x1", 210), b.get("y1", 760)
        x2, y2 = b.get("x2", 890), b.get("y2", 790)
        cx, cy = (x1 + x2) // 2, min(y1, y2) - 180
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <svg class="route-svg" viewBox="0 0 1080 1920">
      <defs>
        <marker id="arr{idx}" viewBox="0 0 14 14" refX="10" refY="7" markerWidth="10" markerHeight="10" orient="auto-start-reverse">
          <path d="M 1 2 L 12 7 L 1 12 z" fill="var(--accent)" stroke="#111" stroke-width="1.2"/>
        </marker>
      </defs>
      <path class="route-path" d="M{x1} {y1} Q{cx} {cy} {x2} {y2}" fill="none" stroke="var(--accent)" stroke-width="11" stroke-linecap="round" marker-end="url(#arr{idx})" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>
      <circle cx="{x1}" cy="{y1}" r="18" fill="var(--red)" stroke="#fff" stroke-width="5"/>
      <circle cx="{x2}" cy="{y2}" r="18" fill="var(--accent)" stroke="#111" stroke-width="5"/>
    </svg>
    <div class="pin-badge" style="left:{x1-110}px;top:{y1+32}px">{esc(b.get("from_label", "ĐIỂM ĐẦU"))}</div>
    <div class="pin-badge" style="left:{x2-140}px;top:{y2+32}px">{esc(b.get("to_label", "ĐIỂM ĐẾN"))}</div>
    <div class="dark" style="left:160px;right:160px;top:360px;text-align:center">{esc(b.get("route_label", ""))}</div>
  </div>"""

    if ly == "outro.two-hub-verdict":
        cards = b.get("cards", [])
        c_html = "".join(
            f'<div class="hub-card {"alt" if j==1 else ""}"><b>{esc(c.get("title",""))}</b><span>{esc(c.get("desc",""))}</span></div>'
            for j, c in enumerate(cards[:2])
        )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="q">{esc(b.get("headline", "CHỌN CẢ HAI!"))}</div>
    <div class="hub-row" style="top:520px">{c_html}</div>
  </div>"""

    # outro.question-cta / fallback
    return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="hint">{esc(b.get("hint", ""))}</div>
    <div class="q">{esc(b.get("headline", "KẾT LUẬN"))}</div>
    <div class="follow">{esc(b.get("cta", "+ Theo dõi kênh"))}</div>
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

    th = THEMES.get(sb.get("theme", "atlas-coastal"), THEMES["atlas-coastal"])
    map_svg_path = sb.get("map_svg", "assets/maps/map_us_tx_fl.svg")
    full_map_svg = os.path.join(proj, map_svg_path)
    if os.path.isfile(full_map_svg):
        map_inner = open(full_map_svg, encoding="utf-8").read()
    else:
        map_image = sb.get("map_image", "")
        if map_image and os.path.isfile(os.path.join(proj, map_image)):
            map_inner = f'<img src="{esc(map_image)}" style="width:100%;height:100%;object-fit:cover;opacity:.7">'
        else:
            map_inner = ""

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
    caps_json = json.dumps([[s["start"], s["end"], s["text"], s.get("kw", [])] for s in timing.get("sentences", [])], ensure_ascii=False)

    anim_js = [
        f"tl.fromTo('#map',{{scale:1.45,x:0,y:0}},{{scale:1.1,x:-50,y:30,duration:{total/2:.2f},ease:'power1.inOut'}},0)"
        f".to('#map',{{scale:1.3,x:-120,y:-60,duration:{total - total/2:.2f},ease:'power1.inOut'}},{total/2:.2f});"
    ]
    for i, b in enumerate(beats):
        bid = f"#b{i+1}"
        st = b["start"]
        dur = b["duration"]
        anim_js.append(f"tl.from('{bid} .tag, {bid} .hint, {bid} .q',{{opacity:0,y:25,scale:0.85,duration:0.45,stagger:0.18,ease:'back.out(1.7)'}},{st+0.15});")
        anim_js.append(f"tl.to('{bid} .ring-c',{{strokeDashoffset:0,duration:0.75,ease:'power2.out'}},{st+0.35});")
        anim_js.append(f"tl.from('{bid} .pin-badge',{{opacity:0,scale:0.7,duration:0.35,stagger:0.3,ease:'back.out(2)'}},{st+0.55});")
        anim_js.append(f"tl.from('{bid} .year',{{opacity:0,scale:0.5,duration:0.45,ease:'back.out(2)'}},{st+0.25});")
        anim_js.append(f"tl.from('{bid} .card, {bid} .hub-card, {bid} .spot-frame, {bid} .sat-photo',{{opacity:0,y:50,duration:0.5,stagger:0.35,ease:'power3.out'}},{st+0.4});")
        anim_js.append(f"tl.to('{bid} .spot-frame img, {bid} .sat-photo img',{{scale:1.09,duration:{dur},ease:'none'}},{st});")
        anim_js.append(f"tl.from('{bid} .chip',{{x:-280,opacity:0,duration:0.4,stagger:1.4,ease:'power3.out'}},{st+0.4});")
        anim_js.append(f"tl.to('{bid} .route-path',{{strokeDashoffset:0,duration:1.5,ease:'power1.inOut'}},{st+0.45});")
        anim_js.append(f"tl.from('{bid} .dark, {bid} .follow',{{opacity:0,scale:0.75,duration:0.4,ease:'back.out(2)'}},{st+0.9});")

    html_doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>{esc(sb.get("title", "Geo Map v2"))}</title>
<script src="assets/gsap.min.js"></script>
<style>
@font-face{{font-family:"Be Vietnam Pro";font-weight:700;src:url(assets/fonts/BeVietnamPro-Bold.ttf)}}
@font-face{{font-family:"Be Vietnam Pro";font-weight:800;src:url(assets/fonts/BeVietnamPro-ExtraBold.ttf)}}
:root{{--bg:{th['bg']};--land:{th['land']};--accent:{th['accent']};--kw:{th['kw']};--red:{th['red']};--blue:{th['blue']};--card:{th['card']};--card-ink:{th['card_ink']}}}
*{{box-sizing:border-box}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000;font-family:"Be Vietnam Pro",Arial,sans-serif}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--bg)}}
#map{{position:absolute;left:-270px;top:-240px;width:1620px;height:2400px;transform-origin:50% 50%;opacity:.92}}
#map svg{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.beat{{position:absolute;inset:0}}
.tag{{position:absolute;background:var(--accent);color:#111;border-radius:14px;padding:16px 28px;font-weight:800;font-size:40px;line-height:1.2;text-align:center;box-shadow:0 8px 0 rgba(0,0,0,.28)}}
.pin-badge{{position:absolute;background:#111;color:var(--accent);border:3px solid var(--accent);border-radius:12px;padding:8px 20px;font-weight:800;font-size:28px;white-space:nowrap;box-shadow:0 8px 24px rgba(0,0,0,.5)}}
.ring{{position:absolute;width:340px;height:340px;overflow:visible}}
.ring-c{{fill:none;stroke:var(--accent);stroke-width:10;stroke-linecap:round}}
.card{{position:absolute;background:var(--card);color:var(--card-ink);border-radius:22px;padding:28px 36px;font-weight:800;font-size:46px;line-height:1.2;text-align:center;box-shadow:0 10px 0 rgba(0,0,0,.2),0 22px 45px rgba(0,0,0,.3)}}
.card small{{display:block;font-weight:700;font-size:32px;opacity:.75;margin-top:10px;line-height:1.3}}
.year{{position:absolute;left:0;right:0;top:160px;text-align:center;font-weight:800;font-size:170px;color:var(--accent);-webkit-text-stroke:6px #111;paint-order:stroke fill}}
.chip{{position:absolute;left:70px;right:70px;display:flex;justify-content:space-between;align-items:center;background:var(--card);color:var(--card-ink);border-radius:18px;padding:18px 30px;font-weight:800;font-size:38px;box-shadow:0 8px 0 rgba(0,0,0,.22)}}
.chip b{{color:var(--red)}}
.dark{{position:absolute;background:rgba(18,18,22,.92);color:#fff;border:2px solid var(--accent);border-radius:16px;padding:16px 28px;font-weight:700;font-size:36px;line-height:1.25}}
.route-svg{{position:absolute;inset:0;width:1080px;height:1920px}}
.spot-frame,.sat-photo{{position:absolute;left:100px;right:100px;top:370px;height:440px;border:10px solid #fff;border-radius:18px;overflow:hidden;box-shadow:0 24px 60px rgba(0,0,0,.55)}}
.spot-frame img,.sat-photo img{{width:100%;height:100%;object-fit:cover}}
.hub-row{{position:absolute;left:60px;right:60px;top:430px;display:flex;gap:24px}}
.hub-card{{flex:1;background:rgba(15,23,42,.92);color:#fff;border:4px solid var(--accent);border-radius:22px;padding:28px 22px;text-align:center;box-shadow:0 16px 40px rgba(0,0,0,.45)}}
.hub-card.alt{{border-color:var(--red)}}
.hub-card b{{display:block;font-size:40px;color:var(--accent);margin-bottom:12px}}
.hub-card.alt b{{color:#FCA5A5}}
.hub-card span{{font-size:28px;line-height:1.35}}
.q{{position:absolute;left:50px;right:50px;top:270px;text-align:center;color:var(--accent);font-weight:800;font-size:94px;line-height:1.15;-webkit-text-stroke:4px #111;paint-order:stroke fill}}
.hint{{position:absolute;left:60px;right:60px;top:190px;text-align:center;color:#fff;font-weight:700;font-size:42px;-webkit-text-stroke:4px #111;paint-order:stroke fill}}
.follow{{position:absolute;left:280px;width:520px;text-align:center;top:580px;background:var(--red);color:#fff;border-radius:40px;padding:16px 0;font-weight:800;font-size:42px}}
#caps{{position:absolute;left:0;right:0;top:1210px;height:250px}}
.cap{{position:absolute;left:60px;right:60px;top:0;text-align:center;font-weight:800;font-size:50px;line-height:1.25;color:#fff;-webkit-text-stroke:8px #000;paint-order:stroke fill;opacity:0}}
.cap .w{{display:inline-block;margin:0 .13em}}.cap .w.k{{color:var(--kw)}}
.credit{{position:absolute;left:24px;top:24px;font-weight:700;font-size:22px;color:#fff;background:rgba(0,0,0,.65);padding:6px 14px;border-radius:8px}}
</style></head><body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
  <div id="map" class="clip" data-start="0" data-duration="{total}" data-track-index="0">{map_inner}</div>
  {beats_html}
  <div id="caps" class="clip" data-start="0" data-duration="{total}" data-track-index="2"></div>
  <div id="credit" class="credit clip" data-start="0" data-duration="{total}" data-track-index="3">{esc(sb.get("credit", "Bản đồ: Natural Earth · NASA"))}</div>
  <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total}" data-track-index="9" data-volume="1"></audio>
</div>
<script>
const CAPTIONS={caps_json};
const tl=gsap.timeline({{paused:true}});
{chr(10).join(anim_js)}
const caps=document.querySelector('#caps');
CAPTIONS.forEach(([a,b,text,kw])=>{{
  const el=document.createElement('div');el.className='cap';
  el.innerHTML=text.split(' ').map(w=>{{
    const k=(kw||[]).some(x=>x.split(' ').includes(w.replace(/[.,?!:]/g,'')));
    return '<span class="w'+(k?' k':'')+'">'+w+'</span>';
  }}).join('');
  caps.appendChild(el);
  tl.set(el,{{opacity:1}},a).from(el,{{y:14,duration:.12,ease:'power2.out'}},a).set(el,{{opacity:0}},b);
}});
window.__timelines=window.__timelines||{{}};window.__timelines['root']=tl;
</script></body></html>
"""
    out_html = os.path.join(proj, "index.html")
    open(out_html, "w", encoding="utf-8").write(html_doc)
    print(f"Đã biên dịch GeoMap v2: {out_html} | Theme={sb.get('theme')} | Beats={len(beats)} | Duration={total}s")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    p_plan = sp.add_parser("plan")
    p_plan.add_argument("--intents", default="hook,history,paradox,route,outro")
    p_plan.add_argument("--seed", default="geomap")
    p_plan.add_argument("--json", action="store_true")
    p_plan.set_defaults(fn=cmd_plan)

    p_build = sp.add_parser("build")
    p_build.add_argument("project")
    p_build.set_defaults(fn=cmd_build)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
