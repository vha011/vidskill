#!/usr/bin/env python3
"""explained-gym-business v2 — Engine Data-Driven 9:16 (1080x1920) chống lặp 100+ video.

Tính năng:
  - 6 bảng màu × 8 layout phân tích mô hình kinh doanh dọc chống lặp
  - Hỗ trợ bảng giá/so sánh, thẻ báo highlight, biểu đồ cột SVG, ảnh hiện trường, bản đồ điểm chốt
  - Tự động gắn phụ đề Karaoke Word-by-Word từ assets/timing.json + mix.wav

Lệnh:
  python build_gym.py plan --intents hook,table,press,chart,outro --seed <slug> [--json]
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
    "asphalt-lime": {"bg": "#0E1114", "accent": "#CBF73E", "red": "#C5202B", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "midnight-amber": {"bg": "#0B101B", "accent": "#FBBF24", "red": "#EF4444", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "emerald-biz": {"bg": "#081410", "accent": "#34D399", "red": "#F43F5E", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "cobalt-steel": {"bg": "#0A1220", "accent": "#38BDF8", "red": "#F97316", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "crimson-dark": {"bg": "#150D10", "accent": "#FDE047", "red": "#E11D48", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "slate-mint": {"bg": "#11161A", "accent": "#A3E635", "red": "#DC2626", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
}

LAYOUTS = {
    "hook.biz-title": {"intent": "hook", "geom": "hero-title"},
    "hook.photo-biz": {"intent": "hook", "geom": "photo-hero"},
    "table.compare-3row": {"intent": "table", "geom": "table-3"},
    "compare.split-cards": {"intent": "table", "geom": "split-2"},
    "press.quote-mark": {"intent": "press", "geom": "press-card"},
    "photo.case-card": {"intent": "press", "geom": "photo-card"},
    "chart.biz-bars": {"intent": "chart", "geom": "bars-2"},
    "outro.legend-verdict": {"intent": "outro", "geom": "legend-2"},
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
        if d.get("preset") != "explained-gym-business":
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
    rng = random.Random(int(hashlib.md5((args.seed or "gym").encode()).hexdigest()[:8], 16))
    theme = sorted(THEMES.keys(), key=lambda k: (used_themes.get(k, 0), rng.random()))[0]
    intents = [x.strip() for x in args.intents.split(",") if x.strip()]
    plan_beats, prev_geom = [], None
    for i, intent in enumerate(intents):
        cands = [k for k, v in LAYOUTS.items() if v["intent"] == intent and v["geom"] != prev_geom]
        if not cands:
            cands = [k for k, v in LAYOUTS.items() if v["intent"] == intent] or list(LAYOUTS.keys())
        cands.sort(key=lambda k: (used_layouts.get(k, 0), rng.random()))
        chosen = cands[0]
        used_layouts[chosen] = used_layouts.get(chosen, 0) + 1
        prev_geom = LAYOUTS[chosen]["geom"]
        plan_beats.append({"beat": f"b{i+1}", "intent": intent, "layout": chosen, "geom": prev_geom})
    out = {"preset": "explained-gym-business", "theme": theme, "beats": plan_beats}
    print(json.dumps(out, ensure_ascii=False, indent=2) if args.json else f"Theme={theme} | " + ", ".join(b["layout"] for b in plan_beats))


def build_beat_html(idx, b):
    ly = b["layout"]
    bid, st, dur = f"b{idx}", b["start"], b["duration"]
    if ly == "hook.biz-title":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    <div class="hint" style="top:520px">{esc(b.get("kicker",""))}</div>
    <div class="hero" style="top:600px">{esc(b.get("headline",""))}<span class="l" style="font-size:64px;display:block;margin-top:24px">{esc(b.get("subtitle",""))}</span></div>
  </div>"""
    if ly == "hook.photo-biz":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    <div class="photo-box"><img src="{esc(b.get("photo",""))}" alt=""></div>
    <div class="hero" style="top:860px;font-size:84px">{esc(b.get("headline",""))}<span class="l" style="font-size:50px;display:block;margin-top:16px">{esc(b.get("subtitle",""))}</span></div>
  </div>"""
    if ly == "table.compare-3row":
        hdrs = "".join(f"<th>{esc(h)}</th>" for h in b.get("headers", ["Mục", "Giá trị", "Vai trò"]))
        rows = "".join("<tr class='r'>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in b.get("rows", []))
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    <div class="cap-ttl" style="top:400px">{esc(b.get("headline",""))}</div>
    <table class="tbl" style="top:490px"><tr>{hdrs}</tr>{rows}</table>
  </div>"""
    if ly == "press.quote-mark":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    <div class="news" style="top:460px"><div class="src">{esc(b.get("src",""))}</div>{b.get("excerpt","")}</div>
    <div class="hint" style="top:960px">{esc(b.get("quote",""))}</div>
  </div>"""
    if ly == "chart.biz-bars":
        bars = b.get("bars", [])
        cols = "".join(
            f'<div class="bcol" style="{"left:140px" if j==0 else "right:140px"}"><div class="bval">{esc(x.get("display",""))}</div><div class="brect" style="height:{x.get("h",300)}px;background:{"#fff" if j==0 else "var(--lime)"}"></div><div class="blbl">{esc(x.get("label",""))}</div></div>'
            for j, x in enumerate(bars[:2])
        )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    <div class="ttl" style="top:280px">{esc(b.get("headline",""))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="bstage">{cols}</div>
  </div>"""
    items = b.get("items", [])
    rows = "".join(f'<div style="margin-top:16px"><i style="background:{"var(--lime)" if j==0 else "var(--red)"}"></i>{esc(it)}</div>' for j, it in enumerate(items[:2]))
    return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="2">
    <div class="ttl" style="top:340px">{esc(b.get("headline","KẾT LUẬN"))}</div>
    <div class="legend">{rows}</div>
  </div>"""


def cmd_build(args):
    proj = os.path.abspath(args.project)
    sb = json.load(open(os.path.join(proj, "storyboard.json"), encoding="utf-8"))
    t_path = os.path.join(proj, "assets", "timing.json")
    timing = json.load(open(t_path, encoding="utf-8")) if os.path.isfile(t_path) else {"total": 30.0, "sentences": []}
    total = float(timing.get("total", 30.0))
    th = THEMES.get(sb.get("theme", "asphalt-lime"), THEMES["asphalt-lime"])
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
    anim_js = [f"tl.to('#sat',{{scale:1.15,x:-40,y:-60,duration:{total},ease:'none'}},0);"]
    for i, b in enumerate(beats):
        bid, st, dur = f"#b{i+1}", b["start"], b["duration"]
        anim_js.append(f"tl.from('{bid} .hint, {bid} .hero, {bid} .ttl, {bid} .cap-ttl',{{opacity:0,y:35,duration:0.5,stagger:0.2}},{st+0.2});")
        anim_js.append(f"tl.from('{bid} .tbl .r, {bid} .news, {bid} .legend',{{opacity:0,y:40,duration:0.45,stagger:0.8}},{st+0.4});")
        anim_js.append(f"tl.from('{bid} .brect',{{scaleY:0,transformOrigin:'50% 100%',duration:0.85,stagger:0.45,ease:'power3.out'}},{st+0.45});")
        anim_js.append(f"tl.to('{bid} .photo-box img',{{scale:1.09,duration:{dur},ease:'none'}},{st});")

    html_doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>{esc(sb.get("title", "Gym Business v2"))}</title>
<script src="assets/gsap.min.js"></script>
<style>
@font-face{{font-family:"Inter";font-weight:100 900;src:url(assets/fonts/Inter.ttf)}}
:root{{--bg:{th['bg']};--lime:{th['accent']};--red:{th['red']};--ink:{th['ink']};--mut:{th['mut']}}}
*{{box-sizing:border-box}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000;font-family:"Inter",Arial,sans-serif;color:var(--ink)}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--bg)}}
#sat{{position:absolute;inset:-100px;background:repeating-linear-gradient(35deg,rgba(255,255,255,.05) 0 3px,transparent 3px 70px),repeating-linear-gradient(-55deg,rgba(255,255,255,.04) 0 2px,transparent 2px 46px),var(--bg)}}
#dim{{position:absolute;inset:0;background:rgba(0,0,0,.45)}}
.beat{{position:absolute;inset:0}}
.ttl{{position:absolute;left:60px;right:60px;text-align:center;font-weight:800;font-size:56px;line-height:1.18}}.ttl small{{display:block;font-size:32px;font-weight:500;font-style:italic;color:var(--mut);margin-top:12px}}
.hint{{position:absolute;left:60px;right:60px;text-align:center;font-weight:600;font-size:32px;color:var(--mut)}}
.hero{{position:absolute;left:40px;right:40px;text-align:center;font-weight:900;font-size:98px;line-height:1.15}}.hero .l{{color:var(--lime)}}
.tbl{{position:absolute;left:100px;right:100px;border-collapse:collapse;font-size:34px}}.tbl th,.tbl td{{border:2px solid #fff;padding:18px 20px;text-align:center}}.tbl td:first-child{{text-align:left;font-weight:600}}
.cap-ttl{{position:absolute;left:100px;font-weight:800;font-style:italic;font-size:44px;color:var(--lime)}}
.news{{position:absolute;left:60px;right:60px;background:#fff;color:#111;padding:36px 40px;font-weight:700;font-size:40px;line-height:1.3;box-shadow:0 20px 60px rgba(0,0,0,.6)}}
.news mark{{background:var(--lime);padding:0 8px}}.news .src{{font-size:26px;color:#C01818;font-weight:800;margin-bottom:12px}}
.bstage{{position:absolute;left:100px;right:100px;top:520px;height:760px;border-bottom:4px solid #fff}}
.bcol{{position:absolute;bottom:0;width:240px;display:flex;flex-direction:column;align-items:center}}
.bval{{font-weight:900;font-size:54px;margin-bottom:16px}}.brect{{width:160px}}.blbl{{position:absolute;bottom:-64px;font-weight:800;font-size:32px}}
.photo-box{{position:absolute;left:120px;right:120px;top:300px;height:480px;border:10px solid #fff;overflow:hidden}}.photo-box img{{width:100%;height:100%;object-fit:cover}}
.legend{{position:absolute;left:90px;top:580px;right:90px;background:rgba(40,40,40,.85);border:1px solid rgba(255,255,255,.2);border-radius:14px;padding:28px 34px;font-style:italic;font-size:38px;font-weight:600}}
.legend i{{display:inline-block;width:42px;height:34px;margin-right:18px;vertical-align:-4px}}
#caps{{position:absolute;left:60px;right:60px;bottom:230px;height:200px;display:flex;align-items:center;justify-content:center}}
.cap{{position:absolute;left:0;right:0;text-align:center;font-weight:800;font-size:46px;line-height:1.25;color:#fff;text-shadow:0 4px 16px rgba(0,0,0,.95);opacity:0}}
.cap .w{{display:inline-block;margin:0 .14em}}
</style></head><body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
  <div id="sat" class="clip" data-start="0" data-duration="{total}" data-track-index="0"></div>
  <div id="dim" class="clip" data-start="0" data-duration="{total}" data-track-index="1"></div>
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
    tl.to(w,{{color:'var(--lime)',scale:1.15,duration:0.08}},t0).to(w,{{color:'#fff',scale:1,duration:0.1}},t0+step*0.85);
  }});
}});
window.__timelines=window.__timelines||{{}};window.__timelines['root']=tl;
</script></body></html>
"""
    out = os.path.join(proj, "index.html")
    open(out, "w", encoding="utf-8").write(html_doc)
    print(f"Đã biên dịch Gym Business v2: {out} | Theme={sb.get('theme')} | Beats={len(beats)} | Duration={total}s")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    p_plan = sp.add_parser("plan")
    p_plan.add_argument("--intents", default="hook,table,press,chart,outro")
    p_plan.add_argument("--seed", default="gym")
    p_plan.add_argument("--json", action="store_true")
    p_plan.set_defaults(fn=cmd_plan)
    p_build = sp.add_parser("build")
    p_build.add_argument("project")
    p_build.set_defaults(fn=cmd_build)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
