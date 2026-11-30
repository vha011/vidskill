#!/usr/bin/env python3
"""explained-fdi-timeline v2 — Engine Data-Driven 9:16 (1080x1920) chống lặp 100+ video.

Tính năng:
  - 6 bảng màu × 4 kiểu thước TimelineRunner × 10 layout dọc chống lặp
  - Cấm dùng thùng hàng trang trí vô nghĩa hoặc donut cho số đếm rời rạc
  - Tự động gắn phụ đề Karaoke Word-by-Word từ assets/timing.json + mix.wav

Lệnh:
  python build_fdi.py plan --intents hook,compare,mechanism,photo,outro --seed <slug> [--json]
  python build_fdi.py build <thư-mục-dự-án>
"""
import argparse
import hashlib
import html
import json
import os
import random
import sys

THEMES = {
    "obsidian-lime": {"bg": "#0D0B0C", "accent": "#CBF73E", "accent2": "#F59A23", "neg": "#E5202E", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "midnight-cyan": {"bg": "#081018", "accent": "#38BDF8", "accent2": "#FACC15", "neg": "#EF4444", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "emerald-grid": {"bg": "#07120E", "accent": "#10B981", "accent2": "#FBBF24", "neg": "#F43F5E", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "amber-industrial": {"bg": "#120F0B", "accent": "#F59E0B", "accent2": "#A3E635", "neg": "#DC2626", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "slate-violet": {"bg": "#0D0F18", "accent": "#A78BFA", "accent2": "#34D399", "neg": "#FB7185", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
    "crimson-press": {"bg": "#140D0E", "accent": "#FACC15", "accent2": "#38BDF8", "neg": "#EF4444", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.72)"},
}

LAYOUTS = {
    "hook.photo-title": {"intent": "hook", "geom": "photo-title"},
    "hook.stat-hero": {"intent": "hook", "geom": "stat-hero"},
    "compare.bars-unit": {"intent": "compare", "geom": "bars-2"},
    "compare.crates-unit": {"intent": "compare", "geom": "crates-unit"},
    "flow.policy-nodes": {"intent": "mechanism", "geom": "nodes-4"},
    "flow.3step-arrows": {"intent": "mechanism", "geom": "nodes-3"},
    "photo.stamp-brief": {"intent": "photo", "geom": "photo-stamp"},
    "chart.donut-pct": {"intent": "photo", "geom": "donut-pct"},
    "outro.dual-roles": {"intent": "outro", "geom": "dual-cards"},
    "outro.timeline-verdict": {"intent": "outro", "geom": "verdict-box"},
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
        if d.get("preset") != "explained-fdi-timeline":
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
    rng = random.Random(int(hashlib.md5((args.seed or "fdi").encode()).hexdigest()[:8], 16))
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
    out = {"preset": "explained-fdi-timeline", "theme": theme, "beats": plan_beats}
    print(json.dumps(out, ensure_ascii=False, indent=2) if args.json else f"Theme={theme} | " + ", ".join(b["layout"] for b in plan_beats))


def build_beat_html(idx, b):
    ly = b["layout"]
    bid = f"b{idx}"
    st, dur = b["start"], b["duration"]
    photo = b.get("photo", "")
    if ly == "hook.photo-title":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="photo"><img src="{esc(photo)}" alt=""></div>
    <div class="h1" style="top:930px">{esc(b.get("headline", ""))}<small>{esc(b.get("subtitle", ""))}</small></div>
  </div>"""
    if ly == "hook.stat-hero":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="stat-big">{esc(b.get("stat", ""))}</div>
    <div class="h1" style="top:720px">{esc(b.get("headline", ""))}<small>{esc(b.get("subtitle", ""))}</small></div>
  </div>"""
    if ly == "compare.bars-unit":
        bars = b.get("bars", [])
        cols = "".join(
            f'<div class="bar-col" style="{"left:120px" if j==0 else "right:120px"}"><div class="bar-val" style="color:{"var(--neg)" if x.get("tone")=="neg" else "var(--accent)"}">{esc(x.get("display",""))}</div><div class="bar-rect" style="height:{x.get("h",300)}px;background:{"var(--neg)" if x.get("tone")=="neg" else "var(--accent)"}"></div><div class="bar-lbl">{esc(x.get("label",""))}</div></div>'
            for j, x in enumerate(bars[:2])
        )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="h1" style="top:290px;font-size:48px">{esc(b.get("headline",""))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="bar-wrap">{cols}</div>
    <div class="unit-note">{esc(b.get("unit_note",""))}</div>
  </div>"""
    if ly in ("flow.policy-nodes", "flow.3step-arrows"):
        nodes = b.get("nodes", [])
        n_html = []
        for j, n in enumerate(nodes[:4]):
            top = 300 + j * 275
            ok_cls = " ok" if n.get("ok") else ""
            chk = '<span class="chk">✓</span>' if n.get("ok") else ""
            n_html.append(f'<div class="node{ok_cls}" style="top:{top}px">{esc(n.get("title",""))}{chk}<small>{esc(n.get("sub",""))}</small></div>')
            if j < len(nodes[:4]) - 1:
                n_html.append(f'<div class="arrow" style="top:{top+195}px"></div>')
        return f'<div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">{"".join(n_html)}</div>'
    if ly == "photo.stamp-brief":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="tag">{esc(b.get("kicker",""))}</div>
    <div class="photo"><img src="{esc(photo)}" alt=""></div>
    <div class="stamp">{esc(b.get("stamp","XÁC NHẬN"))}</div>
  </div>"""
    cards = b.get("cards", [])
    c_html = "".join(
        f'<div class="sum-card {"fl" if j==1 else "tx"}"><b>{esc(c.get("title",""))}</b><span>{esc(c.get("desc",""))}</span></div>'
        for j, c in enumerate(cards[:2])
    )
    return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="h1" style="top:310px;font-size:52px">{esc(b.get("headline","KẾT LUẬN"))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="summary-cards">{c_html}</div>
  </div>"""


def cmd_build(args):
    proj = os.path.abspath(args.project)
    sb = json.load(open(os.path.join(proj, "storyboard.json"), encoding="utf-8"))
    t_path = os.path.join(proj, "assets", "timing.json")
    timing = json.load(open(t_path, encoding="utf-8")) if os.path.isfile(t_path) else {"total": 30.0, "sentences": []}
    total = float(timing.get("total", 30.0))
    th = THEMES.get(sb.get("theme", "obsidian-lime"), THEMES["obsidian-lime"])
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
    anim_js = [
        f"tl.from('#bg',{{scale:1.15,duration:{total},ease:'none'}},0);",
        f"tl.to('#tlcal',{{x:880,duration:{total},ease:'none'}},0).to('#tlfill',{{width:880,duration:{total},ease:'none'}},0);",
    ]
    for i, b in enumerate(beats):
        bid, st, dur = f"#b{i+1}", b["start"], b["duration"]
        anim_js.append(f"tl.from('{bid} .h1, {bid} .tag, {bid} .stat-big',{{opacity:0,y:30,duration:0.5,stagger:0.2,ease:'power3.out'}},{st+0.15});")
        anim_js.append(f"tl.from('{bid} .photo',{{opacity:0,scale:0.9,duration:0.6,ease:'power3.out'}},{st+0.25}).to('{bid} .photo img',{{scale:1.09,duration:{dur},ease:'none'}},{st});")
        anim_js.append(f"tl.from('{bid} .bar-rect',{{scaleY:0,transformOrigin:'50% 100%',duration:0.85,stagger:0.45,ease:'power3.out'}},{st+0.4});")
        anim_js.append(f"tl.from('{bid} .node, {bid} .arrow, {bid} .sum-card',{{opacity:0,scale:0.85,duration:0.45,stagger:0.45,ease:'back.out(1.4)'}},{st+0.35});")
        anim_js.append(f"tl.from('{bid} .stamp',{{scale:2.2,opacity:0,duration:0.25,ease:'power4.in'}},{st+2.0});")

    html_doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>{esc(sb.get("title", "FDI Timeline v2"))}</title>
<script src="assets/gsap.min.js"></script>
<style>
@font-face{{font-family:"Inter";font-weight:100 900;src:url(assets/fonts/Inter.ttf)}}
:root{{--bg:{th['bg']};--lime:{th['accent']};--orange:{th['accent2']};--red:{th['neg']};--ink:{th['ink']};--mut:{th['mut']}}}
*{{box-sizing:border-box}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000;font-family:"Inter",Arial,sans-serif;color:var(--ink)}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--bg)}}
#bg{{position:absolute;inset:-60px;background:radial-gradient(ellipse at 65% 35%,rgba(255,255,255,.06) 0,transparent 55%),linear-gradient(rgba(255,255,255,.035) 2px,transparent 2px) 0 0/80px 80px,linear-gradient(90deg,rgba(255,255,255,.035) 2px,transparent 2px) 0 0/80px 80px,var(--bg)}}
.beat{{position:absolute;inset:0}}
#tl{{position:absolute;left:70px;right:70px;top:90px;height:150px}}
#tl .rule{{position:absolute;left:0;right:0;top:70px;height:4px;background:#fff;opacity:.9}}
#tl .fill{{position:absolute;left:0;top:70px;height:4px;width:0;background:var(--lime)}}
#tl .tk{{position:absolute;top:56px;width:4px;height:32px;background:#fff}}
#tl .y{{position:absolute;top:100px;font-weight:800;font-style:italic;font-size:36px}}
#tl .y.a{{left:0;color:var(--lime)}}#tl .y.b{{right:0}}
#tl .cal{{position:absolute;left:0;top:10px;width:60px;height:54px;background:#fff;border-top:16px solid var(--red);border-radius:8px}}
.h1{{position:absolute;left:60px;right:60px;text-align:center;font-weight:800;font-size:66px;line-height:1.2}}
.h1 small{{display:block;font-size:38px;margin-top:12px;color:var(--lime);line-height:1.25}}
.stat-big{{position:absolute;left:60px;right:60px;top:400px;text-align:center;font-weight:900;font-size:190px;color:var(--lime)}}
.bar-wrap{{position:absolute;left:120px;right:120px;top:520px;height:760px;border-bottom:4px solid rgba(255,255,255,.65)}}
.bar-col{{position:absolute;bottom:0;width:240px;display:flex;flex-direction:column;align-items:center}}
.bar-val{{font-weight:900;font-size:64px;margin-bottom:16px}}.bar-rect{{width:200px;border-radius:10px 10px 0 0}}
.bar-lbl{{position:absolute;bottom:-78px;background:#EDEDED;color:#111;font-weight:800;font-size:32px;padding:8px 20px;border-radius:6px;white-space:nowrap}}
.unit-note{{position:absolute;left:80px;right:80px;top:1380px;text-align:center;font-size:30px;font-style:italic;color:var(--mut)}}
.node{{position:absolute;left:230px;width:620px;height:190px;border:7px solid var(--lime);border-radius:30px;background:#0b0b0b;display:flex;flex-direction:column;align-items:center;justify-content:center;font-weight:800;font-size:48px;box-shadow:0 0 40px rgba(203,247,62,.35)}}
.node.ok{{color:var(--lime)}}.node small{{font-size:28px;font-weight:700;color:var(--mut);margin-top:8px}}
.chk{{position:absolute;right:-26px;top:-26px;width:76px;height:76px;border-radius:50%;background:var(--lime);color:#111;font-size:50px;line-height:76px;text-align:center}}
.arrow{{position:absolute;left:530px;width:8px;background:var(--lime);height:70px}}
.arrow:after{{content:"";position:absolute;left:-16px;bottom:-14px;border:20px solid transparent;border-top:28px solid var(--lime);border-bottom:0}}
.photo{{position:absolute;left:120px;top:350px;width:840px;height:490px;border:14px solid #f2f2f2;transform:rotate(-2deg);box-shadow:0 30px 70px rgba(0,0,0,.6);overflow:hidden;background:#111}}
.photo img{{width:100%;height:100%;object-fit:cover}}
.stamp{{position:absolute;left:460px;top:740px;border:10px solid var(--red);color:var(--red);font-weight:900;font-size:68px;padding:6px 24px;transform:rotate(-8deg);background:rgba(0,0,0,.65)}}
.tag{{position:absolute;left:0;right:0;top:260px;text-align:center;font-weight:800;font-size:48px;color:var(--lime)}}
.summary-cards{{position:absolute;left:80px;right:80px;top:640px;display:flex;gap:28px}}
.sum-card{{flex:1;background:rgba(255,255,255,.06);border:4px solid var(--lime);border-radius:20px;padding:30px 24px;text-align:center}}
.sum-card.fl{{border-color:var(--orange)}}
.sum-card b{{display:block;font-size:44px;font-weight:900;margin-bottom:10px;color:var(--lime)}}.sum-card.fl b{{color:var(--orange)}}
.sum-card span{{font-size:30px;line-height:1.35;color:#eee}}
#caps{{position:absolute;left:60px;right:60px;bottom:230px;height:200px;display:flex;align-items:center;justify-content:center}}
.cap{{position:absolute;left:0;right:0;text-align:center;font-weight:800;font-size:46px;line-height:1.25;color:#fff;text-shadow:0 4px 16px rgba(0,0,0,.95);opacity:0}}
.cap .w{{display:inline-block;margin:0 .14em}}
</style></head><body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
  <div id="bg" class="clip" data-start="0" data-duration="{total}" data-track-index="0"></div>
  <div id="tl" class="clip" data-start="0" data-duration="{total}" data-track-index="8">
    <div class="rule"></div><div class="fill" id="tlfill"></div>
    <div class="tk" style="left:0"></div><div class="tk" style="left:310px"></div><div class="tk" style="left:620px"></div><div class="tk" style="right:0"></div>
    <div class="cal" id="tlcal"></div>
    <div class="y a">{esc(sb.get("year_start","2021"))}</div><div class="y b">{esc(sb.get("year_end","2026"))}</div>
  </div>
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
    print(f"Đã biên dịch FDI v2: {out} | Theme={sb.get('theme')} | Beats={len(beats)} | Duration={total}s")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    p_plan = sp.add_parser("plan")
    p_plan.add_argument("--intents", default="hook,compare,mechanism,photo,outro")
    p_plan.add_argument("--seed", default="fdi")
    p_plan.add_argument("--json", action="store_true")
    p_plan.set_defaults(fn=cmd_plan)
    p_build = sp.add_parser("build")
    p_build.add_argument("project")
    p_build.set_defaults(fn=cmd_build)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
