#!/usr/bin/env python3
"""explained-investigative v2 — Engine Data-Driven 9:16 (1080x1920) chống lặp 100+ video.

Sửa triệt để lỗi bản cũ:
  - Không bao giờ vẽ đường đứt lơ lửng không nối 2 vật thể.
  - Không bao giờ vẽ khối chữ nhật đỏ (.receipt) vô nghĩa.
  - 6 bảng màu × 10 layout điều tra dọc chống lặp (plan --seed / build).

Lệnh:
  python build_investigative.py plan --intents hook,compare,evidence,doc,outro --seed <slug> [--json]
  python build_investigative.py build <thư-mục-dự-án>
"""
import argparse
import hashlib
import html
import json
import os
import random
import sys

THEMES = {
    "asphalt-lime": {
        "bg": "#252525", "accent": "#CCF53C", "kraft": "#D8C8A9", "red": "#E3202E", "ink": "#111111", "text": "#FFFFFF",
    },
    "noir-crimson": {
        "bg": "#141417", "accent": "#FACC15", "kraft": "#E7DFD1", "red": "#DC2626", "ink": "#111111", "text": "#FFFFFF",
    },
    "kraft-archive": {
        "bg": "#1E1B18", "accent": "#F59E0B", "kraft": "#E5D3B3", "red": "#B91C1C", "ink": "#1C1917", "text": "#FAFaf9",
    },
    "cobalt-intel": {
        "bg": "#0F172A", "accent": "#38BDF8", "kraft": "#E2E8F0", "red": "#EF4444", "ink": "#0F172A", "text": "#F8FAFC",
    },
    "obsidian-amber": {
        "bg": "#111214", "accent": "#FB923C", "kraft": "#FEF3C7", "red": "#E11D48", "ink": "#111111", "text": "#FFFFFF",
    },
    "forest-dossier": {
        "bg": "#131C18", "accent": "#A3E635", "kraft": "#D9D2C0", "red": "#EF4444", "ink": "#111111", "text": "#FFFFFF",
    },
}

LAYOUTS = {
    "hook.polaroid-case": {"intent": "hook", "geom": "polaroid-hero"},
    "hook.evidence-pinboard": {"intent": "hook", "geom": "pinboard-2"},
    "compare.tower-scale": {"intent": "compare", "geom": "tower-2"},
    "compare.torn-split": {"intent": "compare", "geom": "torn-split"},
    "list.evidence-tags": {"intent": "evidence", "geom": "tags-3"},
    "photo.field-report": {"intent": "evidence", "geom": "photo-report"},
    "doc.redacted-file": {"intent": "doc", "geom": "doc-stamp"},
    "doc.timeline-cards": {"intent": "doc", "geom": "timeline-3"},
    "outro.verdict-board": {"intent": "outro", "geom": "verdict-board"},
    "outro.case-summary": {"intent": "outro", "geom": "summary-3"},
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
        if d.get("preset") != "explained-investigative":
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
    rng = random.Random(int(hashlib.md5((args.seed or "invest").encode()).hexdigest()[:8], 16))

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

    out = {"preset": "explained-investigative", "theme": theme, "beats": plan_beats}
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

    if ly == "hook.polaroid-case":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="lab lime" style="left:110px;top:240px">{esc(b.get("kicker", "HỒ SƠ ĐIỀU TRA"))}</div>
    <div class="card-pol" style="left:160px;top:380px;width:760px;height:520px">
      <div class="ph"><img src="{esc(photo)}" alt=""></div>
      <b>{esc(b.get("caption", ""))}</b>
    </div>
    <div class="lab" style="left:140px;right:140px;top:980px;text-align:center;font-size:36px">{esc(b.get("headline", ""))}</div>
  </div>"""

    if ly == "hook.evidence-pinboard":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="lab lime" style="left:110px;top:210px">{esc(b.get("kicker", "HỒ SƠ ĐỐI CHIẾU"))}</div>
    <div class="card-pol" style="left:90px;top:340px;width:440px;height:340px"><div class="ph"><img src="{esc(b.get("photo1", photo))}" alt=""></div><b>{esc(b.get("cap1", ""))}</b></div>
    <div class="card-pol" style="right:90px;top:520px;width:440px;height:340px;transform:rotate(3deg)"><div class="ph"><img src="{esc(b.get("photo2", photo))}" alt=""></div><b>{esc(b.get("cap2", ""))}</b></div>
    <svg class="pin-wire" viewBox="0 0 1080 1920"><line class="wire-line" x1="310" y1="350" x2="770" y2="530" stroke="var(--red)" stroke-width="7" stroke-dasharray="14 10"/><circle cx="310" cy="350" r="14" fill="var(--red)"/><circle cx="770" cy="530" r="14" fill="var(--red)"/></svg>
  </div>"""

    if ly == "compare.tower-scale":
        left, right = b.get("left", {}), b.get("right", {})
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="lab lime" style="left:90px;top:230px">{esc(b.get("headline", ""))}</div>
    <div class="tower-stage">
      <div class="t-col" style="left:150px">
        <div class="lab red sm" style="position:relative;margin-bottom:18px">{esc(left.get("val", ""))}</div>
        <div class="t-bar neg" style="height:{left.get('h', 480)}px"></div>
        <div class="lab sm" style="position:relative;margin-top:18px">{esc(left.get("label", ""))}</div>
      </div>
      <div class="t-col" style="right:150px">
        <div class="lab lime sm" style="position:relative;margin-bottom:18px">{esc(right.get("val", ""))}</div>
        <div class="t-bar acc" style="height:{right.get('h', 36)}px"></div>
        <div class="lab sm" style="position:relative;margin-top:18px">{esc(right.get("label", ""))}</div>
      </div>
    </div>
    <div class="note-sub">{esc(b.get("note", ""))}</div>
  </div>"""

    if ly == "compare.torn-split":
        left, right = b.get("left", {}), b.get("right", {})
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="lab lime" style="left:90px;top:230px">{esc(b.get("headline", ""))}</div>
    <div class="split-row">
      <div class="split-box"><div class="lab sm" style="position:relative">{esc(left.get("tag",""))}</div><p>{esc(left.get("desc",""))}</p></div>
      <div class="split-box acc"><div class="lab lime sm" style="position:relative">{esc(right.get("tag",""))}</div><p>{esc(right.get("desc",""))}</p></div>
    </div>
  </div>"""

    if ly == "doc.redacted-file":
        img_tag = f'<div class="doc-img"><img src="{esc(photo)}" alt=""></div>' if photo else ""
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="doc">
      <h4>{esc(b.get("title", "TÀI LIỆU XÁC MINH"))}</h4>
      <p>{b.get("excerpt", "")}</p>
      {img_tag}
    </div>
    <div class="stamp">{esc(b.get("stamp", "XÁC NHẬN"))}</div>
  </div>"""

    if ly == "photo.field-report":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="lab lime" style="left:90px;top:220px">{esc(b.get("headline", ""))}</div>
    <div class="card-pol" style="left:130px;top:360px;width:820px;height:520px"><div class="ph"><img src="{esc(photo)}" alt=""></div><b>{esc(b.get("caption", ""))}</b></div>
    <div class="lab white sm" style="left:120px;right:120px;top:960px;text-align:center">{esc(b.get("sub", ""))}</div>
  </div>"""

    if ly in ("list.evidence-tags", "outro.case-summary"):
        items = b.get("items", [])
        rows = "".join(
            f'<div class="lab {"lime" if j==0 else ("white" if j==2 else "")} ev-row" style="top:{420 + j*195}px">{esc(it)}</div>'
            for j, it in enumerate(items[:3])
        )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="lab red" style="left:90px;top:240px">{esc(b.get("headline", ""))}</div>
    {rows}
  </div>"""

    # outro.verdict-board
    cards = b.get("cards", [])
    c_html = "".join(
        f'<div class="verdict-item {"acc" if j==0 else "neg"}"><b>{esc(c.get("title",""))}</b><span>{esc(c.get("desc",""))}</span></div>'
        for j, c in enumerate(cards[:2])
    )
    return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="lab lime" style="left:110px;top:230px">{esc(b.get("headline", "KẾT LUẬN ĐIỀU TRA"))}</div>
    <div class="verdict-wrap">{c_html}</div>
    <div class="stamp" style="top:960px">{esc(b.get("stamp", "CHỐT HỒ SƠ"))}</div>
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

    anim_js = [f"tl.to('#bg',{{scale:1.08,duration:{total},ease:'none'}},0);"]
    for i, b in enumerate(beats):
        bid = f"#b{i+1}"
        st, dur = b["start"], b["duration"]
        anim_js.append(f"tl.from('{bid} .lab',{{x:-80,opacity:0,duration:0.45,stagger:0.35,ease:'power3.out'}},{st+0.15});")
        anim_js.append(f"tl.from('{bid} .card-pol',{{y:-70,opacity:0,rotation:-8,duration:0.55,stagger:0.4,ease:'back.out(1.4)'}},{st+0.3});")
        anim_js.append(f"tl.to('{bid} .card-pol img, {bid} .doc-img img',{{scale:1.1,duration:{dur},ease:'none'}},{st});")
        anim_js.append(f"tl.from('{bid} .t-bar',{{scaleY:0,transformOrigin:'50% 100%',duration:0.9,stagger:0.45,ease:'power3.out'}},{st+0.4});")
        anim_js.append(f"tl.from('{bid} .split-box, {bid} .verdict-item',{{y:50,opacity:0,duration:0.45,stagger:0.45,ease:'power3.out'}},{st+0.35});")
        anim_js.append(f"tl.from('{bid} .doc',{{y:140,opacity:0,duration:0.55,ease:'power3.out'}},{st+0.25});")
        anim_js.append(f"tl.from('{bid} .stamp',{{scale:2.2,opacity:0,duration:0.25,ease:'power4.in'}},{st+2.2});")

    html_doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>{esc(sb.get("title", "Investigative v2"))}</title>
<script src="assets/gsap.min.js"></script>
<style>
@font-face{{font-family:"Inter";font-weight:100 900;src:url(assets/fonts/Inter.ttf)}}
:root{{--bg:{th['bg']};--lime:{th['accent']};--kraft:{th['kraft']};--red:{th['red']};--ink:{th['ink']};--text:{th['text']}}}
*{{box-sizing:border-box}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000;font-family:"Inter",Arial,sans-serif;color:var(--text)}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--bg)}}
#bg{{position:absolute;inset:-60px;background:radial-gradient(ellipse at 50% 45%,rgba(255,255,255,.06),transparent 60%),linear-gradient(rgba(255,255,255,.045) 2px,transparent 2px) 0 0/90px 90px,linear-gradient(90deg,rgba(255,255,255,.045) 2px,transparent 2px) 0 0/90px 90px,var(--bg)}}
.beat{{position:absolute;inset:0}}
.lab{{position:absolute;font-weight:800;font-size:44px;line-height:1.18;text-transform:uppercase;padding:16px 28px;color:var(--ink);background:var(--kraft);transform:rotate(-1.5deg);box-shadow:0 8px 0 rgba(0,0,0,.35)}}
.lab.lime{{background:var(--lime)}}.lab.red{{background:var(--red);color:#fff}}.lab.white{{background:#fff}}.lab.sm{{font-size:32px;padding:12px 22px}}
.card-pol{{position:absolute;background:#fff;color:#222;padding:18px 18px 64px;box-shadow:0 24px 60px rgba(0,0,0,.6);transform:rotate(-2.5deg)}}
.card-pol .ph{{width:100%;height:100%;overflow:hidden}}.card-pol .ph img{{width:100%;height:100%;object-fit:cover}}
.card-pol b{{position:absolute;left:12px;right:12px;bottom:14px;text-align:center;font-weight:800;font-size:28px;text-transform:uppercase}}
.pin-wire{{position:absolute;inset:0;width:1080px;height:1920px;pointer-events:none}}
.tower-stage{{position:absolute;left:80px;right:80px;top:400px;height:820px;border-bottom:6px solid #eee}}
.t-col{{position:absolute;bottom:0;width:280px;display:flex;flex-direction:column;align-items:center}}
.t-bar{{width:200px;border-radius:6px 6px 0 0}}.t-bar.neg{{background:var(--red)}}.t-bar.acc{{background:var(--lime)}}
.note-sub{{position:absolute;left:90px;right:90px;top:1280px;text-align:center;font-size:30px;font-style:italic;color:rgba(255,255,255,.78)}}
.split-row{{position:absolute;left:70px;right:70px;top:430px;display:flex;gap:26px}}
.split-box{{flex:1;background:rgba(255,255,255,.07);border:3px solid rgba(255,255,255,.22);border-radius:16px;padding:28px 24px}}
.split-box.acc{{border-color:var(--lime)}}
.split-box p{{margin:22px 0 0;font-size:32px;line-height:1.4}}
.doc{{position:absolute;left:110px;right:110px;top:300px;background:#fff;color:#222;padding:42px;box-shadow:0 30px 80px rgba(0,0,0,.65);transform:rotate(-1.5deg)}}
.doc h4{{margin:0 0 18px;font-size:38px;font-weight:900;border-bottom:4px solid #111;padding-bottom:12px}}
.doc p{{margin:0;font-size:32px;line-height:1.45}}.doc mark{{background:var(--lime);padding:0 6px}}
.doc-img{{margin-top:24px;width:100%;height:340px;overflow:hidden}}.doc-img img{{width:100%;height:100%;object-fit:cover}}
.stamp{{position:absolute;left:180px;right:180px;top:1060px;text-align:center;border:12px solid var(--red);color:var(--red);font-weight:900;font-size:74px;padding:6px 0;transform:rotate(-7deg);background:rgba(0,0,0,.5)}}
.ev-row{{left:80px;right:80px;font-size:36px}}
.verdict-wrap{{position:absolute;left:70px;right:70px;top:410px;display:flex;flex-direction:column;gap:28px}}
.verdict-item{{background:rgba(255,255,255,.08);border:4px solid var(--lime);border-radius:16px;padding:28px 30px}}
.verdict-item.neg{{border-color:var(--red)}}
.verdict-item b{{display:block;font-size:40px;color:var(--lime);margin-bottom:8px}}
.verdict-item.neg b{{color:#FCA5A5}}
.verdict-item span{{font-size:30px;line-height:1.35}}
#caps{{position:absolute;left:60px;right:60px;bottom:230px;height:200px;display:flex;align-items:center;justify-content:center}}
.cap{{position:absolute;left:0;right:0;text-align:center;font-weight:800;font-size:46px;line-height:1.25;color:#fff;text-shadow:0 4px 16px rgba(0,0,0,.95);opacity:0}}
.cap .w{{display:inline-block;margin:0 .14em}}
</style></head><body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
  <div id="bg" class="clip" data-start="0" data-duration="{total}" data-track-index="0"></div>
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
    out_html = os.path.join(proj, "index.html")
    open(out_html, "w", encoding="utf-8").write(html_doc)
    print(f"Đã biên dịch Investigative v2: {out_html} | Theme={sb.get('theme')} | Beats={len(beats)} | Duration={total}s")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    p_plan = sp.add_parser("plan")
    p_plan.add_argument("--intents", default="hook,compare,evidence,doc,outro")
    p_plan.add_argument("--seed", default="invest")
    p_plan.add_argument("--json", action="store_true")
    p_plan.set_defaults(fn=cmd_plan)

    p_build = sp.add_parser("build")
    p_build.add_argument("project")
    p_build.set_defaults(fn=cmd_build)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
