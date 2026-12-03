#!/usr/bin/env python3
"""explained-fdi-timeline v3 — Engine Data-Driven 9:16 (1080x1920) chống lặp 100+ video dù cùng 1 prompt.

Không gian biến thể:
  - 12 bảng màu (tối + sáng) × 6 kiểu nền động × 5 kiểu thước TimelineRunner
  - × 5 kiểu chuyển cảnh × 4 kiểu khung ảnh × 4 kiểu phụ đề Karaoke = 28.800 tổ hợp vỏ
  - 10+ layout dọc đầy đủ (không fallback) + đồng bộ chuyển động theo timing.json + SFX tự động
  - Lịch sử chống trùng toàn cục (.history.json): gọi cùng 1 prompt/seed 100 lần -> ra 100 biến thể khác nhau 100%

Lệnh:
  python build_fdi.py plan --intents hook,photo,compare,mechanism,outro --seed <slug> [--record] [--json]
  python build_fdi.py build <thư-mục-dự-án>
  python build_fdi.py remix <thư-mục-dự-án>
  python build_fdi.py test-unique --count 100 --seed same-prompt
"""
import argparse
import hashlib
import html
import json
import os
import random
import sys
import time

THEMES = {
    "obsidian-lime":    {"bg": "#0D0B0C", "accent": "#CBF73E", "accent2": "#F59A23", "neg": "#E5202E", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)", "card": "rgba(255,255,255,.06)", "node_bg": "#0b0b0b", "light": False},
    "midnight-cyan":    {"bg": "#081018", "accent": "#38BDF8", "accent2": "#FACC15", "neg": "#EF4444", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)", "card": "rgba(56,189,248,.08)", "node_bg": "#0a1520", "light": False},
    "emerald-grid":     {"bg": "#07120E", "accent": "#10B981", "accent2": "#FBBF24", "neg": "#F43F5E", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)", "card": "rgba(16,185,129,.08)", "node_bg": "#091812", "light": False},
    "amber-industrial": {"bg": "#120F0B", "accent": "#F59E0B", "accent2": "#A3E635", "neg": "#DC2626", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)", "card": "rgba(245,158,11,.08)", "node_bg": "#17120d", "light": False},
    "slate-violet":     {"bg": "#0D0F18", "accent": "#A78BFA", "accent2": "#34D399", "neg": "#FB7185", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)", "card": "rgba(167,139,250,.08)", "node_bg": "#111424", "light": False},
    "crimson-press":    {"bg": "#140D0E", "accent": "#FACC15", "accent2": "#38BDF8", "neg": "#EF4444", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)", "card": "rgba(250,204,21,.07)", "node_bg": "#1b1012", "light": False},
    "cobalt-gold":      {"bg": "#091326", "accent": "#FBBF24", "accent2": "#60A5FA", "neg": "#F87171", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)", "card": "rgba(251,191,36,.08)", "node_bg": "#0d1b36", "light": False},
    "forest-mint":      {"bg": "#0A1412", "accent": "#2DD4BF", "accent2": "#FB923C", "neg": "#F43F5E", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)", "card": "rgba(45,212,191,.08)", "node_bg": "#0d1d1a", "light": False},
    "carbon-coral":     {"bg": "#111114", "accent": "#FB7185", "accent2": "#38BDF8", "neg": "#EF4444", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)", "card": "rgba(251,113,133,.08)", "node_bg": "#18181d", "light": False},
    "arctic-navy":      {"bg": "#0B1622", "accent": "#4ADE80", "accent2": "#38BDF8", "neg": "#F87171", "ink": "#FFFFFF", "mut": "rgba(255,255,255,.74)", "card": "rgba(74,222,128,.08)", "node_bg": "#102030", "light": False},
    "paper-ink":        {"bg": "#EAE6DC", "accent": "#0F766E", "accent2": "#D97706", "neg": "#DC2626", "ink": "#141413", "mut": "rgba(20,20,19,.68)",  "card": "rgba(20,20,19,.06)",   "node_bg": "#F7F4EC", "light": True},
    "warm-editorial":   {"bg": "#F2EDE4", "accent": "#1D4ED8", "accent2": "#EA580C", "neg": "#B91C1C", "ink": "#18181B", "mut": "rgba(24,24,27,.68)",  "card": "rgba(24,24,27,.06)",   "node_bg": "#FAF7F2", "light": True},
}

BG_STYLES = ["grid", "dots", "diag", "radar", "mesh", "blueprint"]
TIMELINE_STYLES = ["cal-classic", "pill-progress", "ruler-ticks", "step-dots", "top-bar-minimal"]
TRANSITIONS = ["slide-up", "slide-left", "zoom-pop", "wipe-tilt", "snap-drop"]
PHOTO_FRAMES = ["polaroid", "cinema-border", "tape-dossier", "offset-shadow"]
CAPTION_STYLES = ["clean-glow", "pill-bg", "highlight-box", "underline-pop"]

LAYOUTS = {
    "hook.photo-title":     {"intent": "hook",      "geom": "photo-title"},
    "hook.stat-hero":       {"intent": "hook",      "geom": "stat-hero"},
    "compare.bars-unit":    {"intent": "compare",   "geom": "bars-2"},
    "compare.hbar-split":   {"intent": "compare",   "geom": "hbars-2"},
    "compare.crates-unit":  {"intent": "compare",   "geom": "crates-unit"},
    "flow.policy-nodes":    {"intent": "mechanism", "geom": "nodes-4"},
    "flow.3step-arrows":    {"intent": "mechanism", "geom": "nodes-3"},
    "photo.stamp-brief":    {"intent": "photo",     "geom": "photo-stamp"},
    "chart.donut-pct":      {"intent": "photo",     "geom": "donut-pct"},
    "outro.dual-roles":     {"intent": "outro",     "geom": "dual-cards"},
    "outro.timeline-verdict": {"intent": "outro",   "geom": "verdict-box"},
}

HERE = os.path.dirname(os.path.abspath(__file__))
HISTORY_PATH = os.path.join(HERE, ".history.json")


def esc(s):
    return html.escape(str(s or ""), quote=True)


def load_history():
    if os.path.isfile(HISTORY_PATH):
        try:
            return json.load(open(HISTORY_PATH, encoding="utf-8"))
        except Exception:
            pass
    return {"entries": []}


def save_history(hist):
    hist["entries"] = hist.get("entries", [])[-300:]
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)


def scan_usage(projects_dir, hist):
    counts = {k: {} for k in ("theme", "bg_style", "timeline_style", "transition", "photo_frame", "caption_style", "layout", "music_seed")}
    seen_sigs = set()

    def add_rec(d):
        for k in ("theme", "bg_style", "timeline_style", "transition", "photo_frame", "caption_style", "music_seed"):
            v = d.get(k)
            if v is not None:
                counts[k][v] = counts[k].get(v, 0) + 1
        sig = d.get("signature")
        if sig:
            seen_sigs.add(sig)
        for b in d.get("beats", []):
            ly = b.get("layout") if isinstance(b, dict) else b
            if ly:
                counts["layout"][ly] = counts["layout"].get(ly, 0) + 1

    if os.path.isdir(projects_dir):
        for name in os.listdir(projects_dir):
            sb = os.path.join(projects_dir, name, "storyboard.json")
            if not os.path.isfile(sb):
                continue
            try:
                d = json.load(open(sb, encoding="utf-8"))
                if d.get("preset") == "explained-fdi-timeline":
                    add_rec(d)
            except Exception:
                continue

    for e in hist.get("entries", []):
        add_rec(e)

    return counts, seen_sigs


def pick_least_used(pool, used_map, rng):
    return sorted(pool, key=lambda k: (used_map.get(k, 0), rng.random()))[0]


def generate_plan(intents, seed, projects_dir, hist, record=True):
    counts, seen_sigs = scan_usage(projects_dir, hist)
    # Đếm số lần seed này đã dùng để cùng 1 prompt luôn sinh biến thể mới
    same_seed_n = sum(1 for e in hist.get("entries", []) if e.get("seed") == seed)

    chosen = None
    for attempt in range(40):
        salt = f"{seed}::v{same_seed_n}::a{attempt}::{len(seen_sigs)}"
        rng = random.Random(int(hashlib.md5(salt.encode("utf-8")).hexdigest()[:12], 16))

        theme = pick_least_used(list(THEMES.keys()), counts["theme"], rng)
        bg_style = pick_least_used(BG_STYLES, counts["bg_style"], rng)
        tl_style = pick_least_used(TIMELINE_STYLES, counts["timeline_style"], rng)
        trans = pick_least_used(TRANSITIONS, counts["transition"], rng)
        pframe = pick_least_used(PHOTO_FRAMES, counts["photo_frame"], rng)
        cstyle = pick_least_used(CAPTION_STYLES, counts["caption_style"], rng)
        music_seed = f"{seed}-v{same_seed_n + 1}"

        plan_beats, prev_geom = [], None
        tmp_ly = dict(counts["layout"])
        for i, intent in enumerate(intents):
            cands = [k for k, v in LAYOUTS.items() if v["intent"] == intent and v["geom"] != prev_geom]
            if not cands:
                cands = [k for k, v in LAYOUTS.items() if v["intent"] == intent] or list(LAYOUTS.keys())
            ly = pick_least_used(cands, tmp_ly, rng)
            tmp_ly[ly] = tmp_ly.get(ly, 0) + 1
            prev_geom = LAYOUTS[ly]["geom"]
            plan_beats.append({"beat": f"b{i+1}", "intent": intent, "layout": ly, "geom": prev_geom})

        sig = "|".join([theme, bg_style, tl_style, trans, pframe, cstyle, ",".join(b["layout"] for b in plan_beats)])
        if sig not in seen_sigs or attempt == 39:
            chosen = {
                "preset": "explained-fdi-timeline",
                "variant": same_seed_n + 1,
                "seed": seed,
                "signature": sig,
                "theme": theme,
                "bg_style": bg_style,
                "timeline_style": tl_style,
                "transition": trans,
                "photo_frame": pframe,
                "caption_style": cstyle,
                "music_seed": music_seed,
                "beats": plan_beats,
            }
            break

    if record and chosen:
        hist.setdefault("entries", []).append({
            "ts": int(time.time()),
            "seed": seed,
            "variant": chosen["variant"],
            "signature": chosen["signature"],
            "theme": chosen["theme"],
            "bg_style": chosen["bg_style"],
            "timeline_style": chosen["timeline_style"],
            "transition": chosen["transition"],
            "photo_frame": chosen["photo_frame"],
            "caption_style": chosen["caption_style"],
            "music_seed": chosen["music_seed"],
            "beats": [b["layout"] for b in chosen["beats"]],
        })
        save_history(hist)
    return chosen


def cmd_plan(args):
    root = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
    projects_dir = os.path.join(root, "herk-edit-kit", "video-projects")
    intents = [x.strip() for x in args.intents.split(",") if x.strip()]
    hist = load_history()
    out = generate_plan(intents, args.seed or "fdi", projects_dir, hist, record=not args.no_record)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(
            f"Variant #{out['variant']} | Theme={out['theme']} | BG={out['bg_style']} | "
            f"TL={out['timeline_style']} | Trans={out['transition']} | Frame={out['photo_frame']} | "
            f"Cap={out['caption_style']} | MusicSeed={out['music_seed']}"
        )


def cmd_test_unique(args):
    root = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
    projects_dir = os.path.join(root, "herk-edit-kit", "video-projects")
    intents = [x.strip() for x in args.intents.split(",") if x.strip()]
    hist = {"entries": []}
    sigs, shells = set(), set()
    for _ in range(args.count):
        out = generate_plan(intents, args.seed, projects_dir, hist, record=False)
        hist["entries"].append({
            "seed": args.seed,
            "signature": out["signature"],
            "theme": out["theme"],
            "bg_style": out["bg_style"],
            "timeline_style": out["timeline_style"],
            "transition": out["transition"],
            "photo_frame": out["photo_frame"],
            "caption_style": out["caption_style"],
            "music_seed": out["music_seed"],
            "beats": [b["layout"] for b in out["beats"]],
        })
        sigs.add(out["signature"])
        shells.add("|".join([out["theme"], out["bg_style"], out["timeline_style"], out["transition"], out["photo_frame"], out["caption_style"]]))
    print(f"Tested {args.count} runs with SAME seed='{args.seed}':")
    print(f"  Unique full signatures : {len(sigs)}/{args.count}")
    print(f"  Unique visual shells   : {len(shells)}/{args.count}")
    if len(sigs) < args.count:
        sys.exit(1)


def bg_css(bg_style, is_light):
    line = "rgba(0,0,0,.065)" if is_light else "rgba(255,255,255,.045)"
    line2 = "rgba(0,0,0,.03)" if is_light else "rgba(255,255,255,.02)"
    glow = "rgba(0,0,0,.04)" if is_light else "rgba(255,255,255,.07)"
    if bg_style == "dots":
        return f"radial-gradient({line} 3px,transparent 3px) 0 0/46px 46px,radial-gradient(ellipse at 50% 35%,{glow} 0,transparent 60%),var(--bg)"
    if bg_style == "diag":
        return f"repeating-linear-gradient(-45deg,{line} 0 2px,transparent 2px 34px),radial-gradient(ellipse at 70% 25%,{glow} 0,transparent 55%),var(--bg)"
    if bg_style == "radar":
        return f"repeating-radial-gradient(circle at 50% 44%,{line} 0 2px,transparent 2px 110px),var(--bg)"
    if bg_style == "mesh":
        return f"radial-gradient(circle at 20% 22%,color-mix(in srgb,var(--accent) 16%,transparent) 0,transparent 48%),radial-gradient(circle at 82% 72%,color-mix(in srgb,var(--orange) 14%,transparent) 0,transparent 50%),var(--bg)"
    if bg_style == "blueprint":
        return f"linear-gradient({line} 2px,transparent 2px) 0 0/120px 120px,linear-gradient(90deg,{line} 2px,transparent 2px) 0 0/120px 120px,linear-gradient({line2} 1px,transparent 1px) 0 0/30px 30px,linear-gradient(90deg,{line2} 1px,transparent 1px) 0 0/30px 30px,var(--bg)"
    return f"radial-gradient(ellipse at 65% 35%,{glow} 0,transparent 55%),linear-gradient({line} 2px,transparent 2px) 0 0/80px 80px,linear-gradient(90deg,{line} 2px,transparent 2px) 0 0/80px 80px,var(--bg)"


def timeline_html(tl_style, ys, ye, total):
    if tl_style == "pill-progress":
        return f"""  <div id="tl" class="clip tl-pill" data-start="0" data-duration="{total}" data-track-index="8">
    <div class="rule"></div><div class="fill" id="tlfill"></div>
    <div class="knob" id="tlcal"></div>
    <div class="y a">{esc(ys)}</div><div class="y b">{esc(ye)}</div>
  </div>"""
    if tl_style == "ruler-ticks":
        ticks = "".join(f'<div class="tk" style="left:{k*94}px;height:{28 if k%2==0 else 16}px"></div>' for k in range(11))
        return f"""  <div id="tl" class="clip tl-ruler" data-start="0" data-duration="{total}" data-track-index="8">
    <div class="rule"></div><div class="fill" id="tlfill"></div>
    {ticks}
    <div class="tri" id="tlcal"></div>
    <div class="y a">{esc(ys)}</div><div class="y b">{esc(ye)}</div>
  </div>"""
    if tl_style == "step-dots":
        dots = "".join(f'<div class="sdot" style="left:{k*310}px"></div>' for k in range(4))
        return f"""  <div id="tl" class="clip tl-dots" data-start="0" data-duration="{total}" data-track-index="8">
    <div class="rule"></div><div class="fill" id="tlfill"></div>
    {dots}
    <div class="knob" id="tlcal"></div>
    <div class="y a">{esc(ys)}</div><div class="y b">{esc(ye)}</div>
  </div>"""
    if tl_style == "top-bar-minimal":
        return f"""  <div id="tl" class="clip tl-min" data-start="0" data-duration="{total}" data-track-index="8">
    <div class="rule"></div><div class="fill" id="tlfill"></div>
    <div class="pill-tag" id="tlcal">{esc(ys)}→{esc(ye)}</div>
    <div class="y a">{esc(ys)}</div><div class="y b">{esc(ye)}</div>
  </div>"""
    return f"""  <div id="tl" class="clip tl-cal" data-start="0" data-duration="{total}" data-track-index="8">
    <div class="rule"></div><div class="fill" id="tlfill"></div>
    <div class="tk" style="left:0"></div><div class="tk" style="left:310px"></div><div class="tk" style="left:620px"></div><div class="tk" style="right:0"></div>
    <div class="cal" id="tlcal"></div>
    <div class="y a">{esc(ys)}</div><div class="y b">{esc(ye)}</div>
  </div>"""


def build_beat_html(idx, b, photo_frame="polaroid"):
    ly = b["layout"]
    bid = f"b{idx}"
    st, dur = b["start"], b["duration"]
    photo = b.get("photo", "")
    pf_cls = f"photo pf-{photo_frame}"

    if ly == "hook.photo-title":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="{pf_cls}"><img src="{esc(photo)}" alt=""></div>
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
            f'<div class="bar-col" style="{"left:110px" if j==0 else "right:110px"}"><div class="bar-val" style="color:{"var(--neg)" if x.get("tone")=="neg" else "var(--accent)"}">{esc(x.get("display",""))}</div><div class="bar-rect" style="height:{x.get("h",300)}px;background:{"var(--neg)" if x.get("tone")=="neg" else "var(--accent)"}"></div><div class="bar-lbl">{esc(x.get("label",""))}</div></div>'
            for j, x in enumerate(bars[:2])
        )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="h1" style="top:280px;font-size:48px">{esc(b.get("headline",""))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="bar-wrap">{cols}</div>
    <div class="unit-note">{esc(b.get("unit_note",""))}</div>
  </div>"""

    if ly == "compare.hbar-split":
        bars = b.get("bars", [])
        rows = []
        for j, x in enumerate(bars[:2]):
            pct = max(25, min(100, int(round(x.get("h", 400) / 6.8))))
            color = "var(--neg)" if x.get("tone") == "neg" else "var(--accent)"
            rows.append(
                f'<div class="hbar-row"><div class="hbar-head"><span>{esc(x.get("label",""))}</span><b style="color:{color}">{esc(x.get("display",""))}</b></div>'
                f'<div class="hbar-track"><div class="hbar-fill" style="width:{pct}%;background:{color}"></div></div></div>'
            )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="h1" style="top:310px;font-size:50px">{esc(b.get("headline",""))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="hbar-wrap">{"".join(rows)}</div>
    <div class="unit-note" style="top:1280px">{esc(b.get("unit_note",""))}</div>
  </div>"""

    if ly == "compare.crates-unit":
        bars = b.get("bars", [])
        cols = []
        for j, x in enumerate(bars[:2]):
            n_crates = max(2, min(6, int(round(x.get("h", 300) / 110))))
            stack = "".join('<div class="crate"></div>' for _ in range(n_crates))
            color = "var(--neg)" if x.get("tone") == "neg" else "var(--accent)"
            cols.append(
                f'<div class="bar-col" style="{"left:110px" if j==0 else "right:110px"}">'
                f'<div class="bar-val" style="color:{color}">{esc(x.get("display",""))}</div>'
                f'<div class="crate-stack">{stack}</div>'
                f'<div class="bar-lbl">{esc(x.get("label",""))}</div></div>'
            )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="h1" style="top:280px;font-size:48px">{esc(b.get("headline",""))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="bar-wrap">{"".join(cols)}</div>
    <div class="unit-note">{esc(b.get("unit_note",""))}</div>
  </div>"""

    if ly in ("flow.policy-nodes", "flow.3step-arrows"):
        nodes = b.get("nodes", [])[:4]
        n_html = []
        step_y = 275 if len(nodes) >= 4 else 320
        start_y = 290 if len(nodes) >= 4 else 340
        for j, n in enumerate(nodes):
            top = start_y + j * step_y
            ok_cls = " ok" if n.get("ok") else ""
            chk = '<span class="chk">✓</span>' if n.get("ok") else ""
            n_html.append(f'<div class="node{ok_cls}" style="top:{top}px">{esc(n.get("title",""))}{chk}<small>{esc(n.get("sub",""))}</small></div>')
            if j < len(nodes) - 1:
                n_html.append(f'<div class="arrow" style="top:{top+195}px;height:{step_y-205}px"></div>')
        return f'<div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">{"".join(n_html)}</div>'

    if ly == "photo.stamp-brief":
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="tag">{esc(b.get("kicker",""))}</div>
    <div class="{pf_cls}"><img src="{esc(photo)}" alt=""></div>
    <div class="stamp">{esc(b.get("stamp","XÁC NHẬN"))}</div>
  </div>"""

    if ly == "chart.donut-pct":
        pct = float(b.get("pct", 65))
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="h1" style="top:290px;font-size:50px">{esc(b.get("headline", b.get("kicker","TỶ TRỌNG")))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="donut-box">
      <svg viewBox="0 0 220 220" width="520" height="520">
        <circle cx="110" cy="110" r="76" fill="none" stroke="rgba(128,128,128,.28)" stroke-width="28"/>
        <circle class="donut-arc" cx="110" cy="110" r="76" fill="none" stroke="var(--accent)" stroke-width="28" stroke-linecap="round" stroke-dasharray="477.5" stroke-dashoffset="477.5" transform="rotate(-90 110 110)" data-pct="{pct}"/>
      </svg>
      <div class="donut-num">{esc(b.get("stat", f"{int(pct)}%"))}</div>
    </div>
    <div class="unit-note" style="top:1280px">{esc(b.get("unit_note",""))}</div>
  </div>"""

    if ly == "outro.timeline-verdict":
        cards = b.get("cards", [])
        lines = "".join(
            f'<div class="verdict-item"><b>{esc(c.get("title",""))}</b><span>{esc(c.get("desc",""))}</span></div>'
            for c in cards[:2]
        )
        return f"""
  <div id="{bid}" class="beat clip" data-start="{st}" data-duration="{dur}" data-track-index="1">
    <div class="h1" style="top:300px;font-size:54px">{esc(b.get("headline","KẾT LUẬN"))}<small>{esc(b.get("subtitle",""))}</small></div>
    <div class="verdict-box">{lines}</div>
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


def transition_js(trans, bid, st):
    if trans == "slide-left":
        return f"tl.from('{bid}',{{x:120,opacity:0,duration:0.25,ease:'power4.out'}},{st});"
    if trans == "zoom-pop":
        return f"tl.from('{bid}',{{scale:0.86,opacity:0,duration:0.26,ease:'back.out(1.6)'}},{st});"
    if trans == "wipe-tilt":
        return f"tl.from('{bid}',{{y:48,rotation:-2.5,opacity:0,duration:0.26,ease:'power4.out'}},{st});"
    if trans == "snap-drop":
        return f"tl.from('{bid}',{{y:-55,opacity:0,duration:0.24,ease:'power4.out'}},{st});"
    return f"tl.from('{bid}',{{y:52,opacity:0,duration:0.24,ease:'power4.out'}},{st});"


def cmd_build(args):
    proj = os.path.abspath(args.project)
    sb = json.load(open(os.path.join(proj, "storyboard.json"), encoding="utf-8"))
    t_path = os.path.join(proj, "assets", "timing.json")
    timing = json.load(open(t_path, encoding="utf-8")) if os.path.isfile(t_path) else {"total": 30.0, "sentences": []}
    total = float(timing.get("total", 30.0))

    th_name = sb.get("theme", "obsidian-lime")
    th = THEMES.get(th_name, THEMES["obsidian-lime"])
    bg_style = sb.get("bg_style", "grid")
    tl_style = sb.get("timeline_style", "cal-classic")
    trans = sb.get("transition", "slide-up")
    pframe = sb.get("photo_frame", "polaroid")
    cstyle = sb.get("caption_style", "clean-glow")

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

    beats_html = "\n".join(build_beat_html(i + 1, b, pframe) for i, b in enumerate(beats))
    sentences = timing.get("sentences", [])
    caps_json = json.dumps([[s["start"], s["end"], s["text"]] for s in sentences], ensure_ascii=False)
    tl_dist = 820 if tl_style == "top-bar-minimal" else 880
    anim_js = [
        f"tl.fromTo('#bg',{{scale:1.12,y:0}},{{scale:1.0,y:-120,duration:{total},ease:'none'}},0);",
        f"tl.to('#tlcal',{{x:{tl_dist},duration:{total},ease:'none'}},0).to('#tlfill',{{width:940,duration:{total},ease:'none'}},0);",
    ]
    sfx_tags = []
    last_track_end = {10: -1.0, 11: -1.0, 12: -1.0}
    sfx_idx = 0

    def add_sfx(kind, t_at):
        nonlocal sfx_idx
        cfg = {
            "whoosh": ("assets/sfx_whoosh.wav", 10, 0.65, 0.42),
            "hit":    ("assets/sfx_hit.wav",    11, 0.90, 0.62),
            "ping":   ("assets/sfx_ping.wav",   12, 0.50, 0.42),
        }[kind]
        src, trk, sdur, vol = cfg
        t0 = round(max(0.0, t_at), 3)
        if t0 + sdur > total - 0.05 or t0 < last_track_end[trk] + 0.15:
            return
        last_track_end[trk] = t0 + sdur
        sfx_idx += 1
        sfx_tags.append(
            f'  <audio id="sfx_{sfx_idx}" src="{src}" data-start="{t0}" data-duration="{sdur}" data-track-index="{trk}" data-volume="{vol}"></audio>'
        )

    for i, b in enumerate(beats):
        bid, st, dur, ly = f"#b{i+1}", b["start"], b["duration"], b["layout"]
        bsents = [s for s in sentences if s["start"] >= st - 0.15 and s["start"] < st + dur - 0.2]

        if i > 0:
            anim_js.append(transition_js(trans, bid, st))
            add_sfx("whoosh", st)

        if ly == "hook.stat-hero":
            anim_js.append(f"tl.from('{bid} .stat-big',{{scale:0.45,opacity:0,duration:0.34,ease:'back.out(2.0)'}},{st+0.04});")
            anim_js.append(f"tl.from('{bid} .h1',{{y:36,opacity:0,duration:0.28,ease:'power4.out'}},{st+0.16});")
            add_sfx("ping", st + 0.06)
            raw_stat = str(b.get("stat", "")).strip()
            if raw_stat.isdigit() and len(raw_stat) == 4:
                val = int(raw_stat)
                v0 = max(0, val - 12)
                anim_js.append(
                    f"(() => {{ const el=document.querySelector('{bid} .stat-big'), o={{v:{v0}}}; "
                    f"tl.to(o,{{v:{val},duration:0.65,ease:'power2.out',onUpdate:()=>{{el.textContent=Math.round(o.v);}}}},{st+0.05}); }})();"
                )
            for s in bsents[1:]:
                t_s = round(s["start"], 3)
                anim_js.append(f"tl.to('{bid} .stat-big',{{scale:1.09,duration:0.16,yoyo:true,repeat:1,ease:'power2.inOut'}},{t_s});")

        elif ly == "hook.photo-title":
            anim_js.append(f"tl.from('{bid} .photo',{{scale:0.84,y:50,rotation:-6,opacity:0,duration:0.34,ease:'back.out(1.5)'}},{st+0.05});")
            anim_js.append(f"tl.fromTo('{bid} .photo img',{{scale:1.0,x:-16}},{{scale:1.15,x:16,duration:{dur},ease:'none'}},{st});")
            anim_js.append(f"tl.from('{bid} .h1',{{y:36,opacity:0,duration:0.28,ease:'power4.out'}},{st+0.16});")
            add_sfx("ping", st + 0.16)

        elif ly == "photo.stamp-brief":
            anim_js.append(f"tl.from('{bid} .tag',{{y:-28,opacity:0,duration:0.24,ease:'power4.out'}},{st+0.04});")
            anim_js.append(f"tl.from('{bid} .photo',{{scale:0.84,y:55,rotation:-6,opacity:0,duration:0.34,ease:'back.out(1.6)'}},{st+0.08});")
            anim_js.append(f"tl.fromTo('{bid} .photo img',{{scale:1.0,x:-18}},{{scale:1.16,x:18,duration:{dur},ease:'none'}},{st});")
            t_stamp = round(st + 1.05, 3)
            anim_js.append(f"tl.from('{bid} .stamp',{{scale:2.9,opacity:0,rotation:-24,duration:0.18,ease:'power4.in'}},{t_stamp});")
            anim_js.append(
                f"tl.to('{bid}',{{keyframes:[{{x:-12,duration:0.04}},{{x:10,duration:0.04}},{{x:-6,duration:0.04}},{{x:0,duration:0.05}}],ease:'none'}},{round(t_stamp+0.16,3)});"
            )
            add_sfx("hit", t_stamp + 0.10)
            for k_s, s in enumerate(bsents[1:]):
                t_s = round(s["start"], 3)
                rot = 1.4 if k_s % 2 == 0 else -2.2
                anim_js.append(f"tl.to('{bid} .photo',{{rotation:{rot},scale:1.03,duration:0.28,ease:'back.out(1.6)'}},{t_s});")
                anim_js.append(f"tl.to('{bid} .stamp',{{scale:1.09,duration:0.14,yoyo:true,repeat:1,ease:'power2.inOut'}},{t_s});")

        elif ly == "compare.bars-unit":
            anim_js.append(f"tl.from('{bid} .h1',{{y:30,opacity:0,duration:0.26,ease:'power4.out'}},{st+0.04});")
            t_b1 = round(st + 0.22, 3)
            t_b2 = round(bsents[1]["start"], 3) if len(bsents) >= 2 else round(st + 1.15, 3)
            anim_js.append(f"tl.from('{bid} .bar-col:nth-child(1) .bar-rect',{{scaleY:0,transformOrigin:'50% 100%',duration:0.40,ease:'back.out(1.4)'}},{t_b1});")
            anim_js.append(f"tl.from('{bid} .bar-col:nth-child(1) .bar-val, {bid} .bar-col:nth-child(1) .bar-lbl',{{scale:0.5,opacity:0,duration:0.26,ease:'back.out(1.8)'}},{t_b1+0.12});")
            add_sfx("ping", t_b1 + 0.08)
            anim_js.append(f"tl.from('{bid} .bar-col:nth-child(2) .bar-rect',{{scaleY:0,transformOrigin:'50% 100%',duration:0.44,ease:'back.out(1.5)'}},{t_b2});")
            anim_js.append(f"tl.from('{bid} .bar-col:nth-child(2) .bar-val, {bid} .bar-col:nth-child(2) .bar-lbl',{{scale:0.5,opacity:0,duration:0.26,ease:'back.out(1.9)'}},{t_b2+0.12});")
            anim_js.append(f"tl.from('{bid} .unit-note',{{y:18,opacity:0,duration:0.26,ease:'power3.out'}},{t_b2+0.25});")
            add_sfx("ping", t_b2 + 0.08)
            for s in bsents[2:]:
                t_s = round(s["start"], 3)
                anim_js.append(f"tl.to('{bid} .bar-col:nth-child(2)',{{scale:1.07,duration:0.18,yoyo:true,repeat:1,ease:'power2.inOut'}},{t_s});")

        elif ly == "compare.hbar-split":
            anim_js.append(f"tl.from('{bid} .h1',{{y:30,opacity:0,duration:0.26,ease:'power4.out'}},{st+0.04});")
            t_b1 = round(st + 0.22, 3)
            t_b2 = round(bsents[1]["start"], 3) if len(bsents) >= 2 else round(st + 1.15, 3)
            anim_js.append(f"tl.from('{bid} .hbar-row:nth-child(1) .hbar-fill',{{scaleX:0,transformOrigin:'0% 50%',duration:0.42,ease:'power4.out'}},{t_b1});")
            add_sfx("ping", t_b1 + 0.06)
            anim_js.append(f"tl.from('{bid} .hbar-row:nth-child(2) .hbar-fill',{{scaleX:0,transformOrigin:'0% 50%',duration:0.46,ease:'power4.out'}},{t_b2});")
            anim_js.append(f"tl.from('{bid} .unit-note',{{y:18,opacity:0,duration:0.26,ease:'power3.out'}},{t_b2+0.25});")
            add_sfx("ping", t_b2 + 0.06)
            for s in bsents[2:]:
                t_s = round(s["start"], 3)
                anim_js.append(f"tl.to('{bid} .hbar-row:nth-child(2)',{{scale:1.04,duration:0.18,yoyo:true,repeat:1,ease:'power2.inOut'}},{t_s});")

        elif ly == "compare.crates-unit":
            anim_js.append(f"tl.from('{bid} .h1',{{y:30,opacity:0,duration:0.26,ease:'power4.out'}},{st+0.04});")
            t_b1 = round(st + 0.20, 3)
            t_b2 = round(bsents[1]["start"], 3) if len(bsents) >= 2 else round(st + 1.20, 3)
            anim_js.append(f"tl.from('{bid} .bar-col:nth-child(1) .crate',{{y:-650,opacity:0,duration:0.38,stagger:0.09,ease:'back.out(1.3)'}},{t_b1});")
            add_sfx("ping", t_b1 + 0.08)
            anim_js.append(f"tl.from('{bid} .bar-col:nth-child(2) .crate',{{y:-750,opacity:0,duration:0.40,stagger:0.09,ease:'back.out(1.4)'}},{t_b2});")
            add_sfx("hit", t_b2 + 0.12)

        elif ly == "chart.donut-pct":
            anim_js.append(f"tl.from('{bid} .h1',{{y:30,opacity:0,duration:0.26,ease:'power4.out'}},{st+0.04});")
            anim_js.append(f"tl.from('{bid} .donut-box',{{scale:0.8,opacity:0,duration:0.35,ease:'back.out(1.6)'}},{st+0.15});")
            anim_js.append(
                f"(() => {{ const c=document.querySelector('{bid} .donut-arc'); if(!c) return; "
                f"const pct=parseFloat(c.dataset.pct||65), o={{p:0}}; "
                f"tl.to(o,{{p:pct,duration:0.95,ease:'power3.out',onUpdate:()=>{{c.setAttribute('stroke-dashoffset',(477.5*(1-o.p/100)).toFixed(1));}}}},{st+0.25}); }})();"
            )
            add_sfx("ping", st + 0.25)

        elif ly in ("flow.policy-nodes", "flow.3step-arrows"):
            nodes = b.get("nodes", [])[:4]
            n_cnt = len(nodes)
            anim_js.append(f"tl.set('{bid} .node',{{opacity:0.22,scale:0.93}},{st});")
            anim_js.append(f"tl.set('{bid} .arrow',{{scaleY:0,opacity:0,transformOrigin:'50% 0%'}},{st});")
            anim_js.append(f"tl.set('{bid} .chk',{{scale:0,rotation:-35}},{st});")
            for j in range(n_cnt):
                if len(bsents) >= n_cnt:
                    t_j = round(bsents[j]["start"], 3)
                else:
                    step_n = min(2.2, max(0.7, (dur - 1.2) / max(1, n_cnt)))
                    t_j = round(st + 0.18 + j * step_n, 3)
                if j > 0:
                    anim_js.append(f"tl.to('{bid} .arrow:nth-of-type({j*2})',{{scaleY:1,opacity:1,duration:0.18,ease:'power3.out'}},{round(max(st, t_j-0.16),3)});")
                nth_node = j * 2 + 1
                anim_js.append(f"tl.to('{bid} .node:nth-of-type({nth_node})',{{opacity:1,scale:1.05,duration:0.22,ease:'back.out(1.9)'}},{t_j}).to('{bid} .node:nth-of-type({nth_node})',{{scale:1,duration:0.18,ease:'power2.out'}},{round(t_j+0.22,3)});")
                add_sfx("ping", t_j)
                if nodes[j].get("ok"):
                    anim_js.append(f"tl.to('{bid} .chk',{{scale:1,rotation:0,duration:0.30,ease:'back.out(2.4)'}},{round(t_j+0.12,3)});")
                    anim_js.append(f"tl.to('{bid} .node:nth-of-type({nth_node})',{{scale:1.04,duration:0.16,yoyo:true,repeat:3,ease:'power1.inOut'}},{round(t_j+0.45,3)});")

        elif ly == "outro.timeline-verdict":
            anim_js.append(f"tl.from('{bid} .h1',{{y:30,opacity:0,duration:0.26,ease:'power4.out'}},{st+0.04});")
            anim_js.append(f"tl.from('{bid} .verdict-box',{{scale:0.9,opacity:0,duration:0.32,ease:'back.out(1.5)'}},{st+0.18});")
            anim_js.append(f"tl.from('{bid} .verdict-item',{{x:-40,opacity:0,duration:0.28,stagger:0.35,ease:'power3.out'}},{st+0.30});")
            add_sfx("ping", st + 0.25)

        else:
            anim_js.append(f"tl.from('{bid} .h1',{{y:30,opacity:0,duration:0.26,ease:'power4.out'}},{st+0.04});")
            t_c1 = round(st + 0.22, 3)
            t_c2 = round(bsents[1]["start"], 3) if len(bsents) >= 2 else round(st + 1.0, 3)
            anim_js.append(f"tl.from('{bid} .sum-card:nth-child(1)',{{x:-70,opacity:0,scale:0.9,duration:0.30,ease:'back.out(1.6)'}},{t_c1});")
            add_sfx("ping", t_c1 + 0.04)
            anim_js.append(f"tl.from('{bid} .sum-card:nth-child(2)',{{x:70,opacity:0,scale:0.9,duration:0.30,ease:'back.out(1.6)'}},{t_c2});")
            add_sfx("ping", t_c2 + 0.04)
            for s in bsents[2:]:
                t_s = round(s["start"], 3)
                anim_js.append(f"tl.to('{bid} .sum-card',{{y:-12,scale:1.04,duration:0.18,stagger:0.10,yoyo:true,repeat:1,ease:'power2.inOut'}},{t_s});")

    sfx_html = "\n".join(sfx_tags)
    cap_active_js = (
        "tl.to(w,{background:'var(--accent)',color:'#111',scale:1.12,duration:0.07},t0).to(w,{background:'transparent',color:'var(--ink)',scale:1,duration:0.09},t0+step*0.85);"
        if cstyle == "highlight-box"
        else "tl.to(w,{color:'var(--accent)',scale:1.15,duration:0.07},t0).to(w,{color:'var(--ink)',scale:1,duration:0.09},t0+step*0.85);"
    )
    is_light = th.get("light", False)
    cap_shadow = "none" if is_light else "0 4px 16px rgba(0,0,0,.95)"
    cap_bg_css = (
        "background:rgba(0,0,0,.62);padding:18px 28px;border-radius:22px;color:#fff;"
        if cstyle == "pill-bg"
        else ""
    )

    html_doc = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><title>{esc(sb.get("title", "FDI Timeline v3"))}</title>
<script src="assets/gsap.min.js"></script>
<style>
@font-face{{font-family:"Inter";font-weight:100 900;src:url(assets/fonts/Inter.ttf)}}
:root{{--bg:{th['bg']};--lime:{th['accent']};--accent:{th['accent']};--orange:{th['accent2']};--red:{th['neg']};--neg:{th['neg']};--ink:{th['ink']};--mut:{th['mut']};--card:{th['card']};--node-bg:{th['node_bg']}}}
*{{box-sizing:border-box}}
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000;font-family:"Inter",Arial,sans-serif;color:var(--ink)}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--bg)}}
#bg{{position:absolute;inset:-80px;background:{bg_css(bg_style, is_light)}}}
.beat{{position:absolute;inset:0}}
#tl{{position:absolute;left:70px;right:70px;top:90px;height:150px}}
#tl .rule{{position:absolute;left:0;right:0;top:70px;height:4px;background:var(--ink);opacity:.35}}
#tl .fill{{position:absolute;left:0;top:70px;height:4px;width:0;background:var(--accent)}}
#tl .tk{{position:absolute;top:56px;width:4px;height:32px;background:var(--ink);opacity:.65}}
#tl .y{{position:absolute;top:100px;font-weight:800;font-style:italic;font-size:36px;color:var(--ink)}}
#tl .y.a{{left:0;color:var(--accent)}}#tl .y.b{{right:0}}
#tl .cal{{position:absolute;left:0;top:10px;width:60px;height:54px;background:#fff;border-top:16px solid var(--red);border-radius:8px;box-shadow:0 6px 18px rgba(0,0,0,.35)}}
#tl.tl-pill .rule,#tl.tl-pill .fill{{height:16px;top:64px;border-radius:10px}}
#tl.tl-pill .knob,#tl.tl-dots .knob{{position:absolute;left:0;top:54px;width:36px;height:36px;border-radius:50%;background:var(--accent);box-shadow:0 0 24px var(--accent)}}
#tl.tl-ruler .tri{{position:absolute;left:0;top:16px;width:0;height:0;border-left:22px solid transparent;border-right:22px solid transparent;border-top:34px solid var(--accent)}}
#tl.tl-dots .sdot{{position:absolute;top:60px;width:24px;height:24px;border-radius:50%;background:var(--ink);opacity:.4}}
#tl.tl-min .pill-tag{{position:absolute;left:0;top:12px;padding:6px 18px;border-radius:999px;background:var(--accent);color:#111;font-weight:900;font-size:26px}}
.h1{{position:absolute;left:60px;right:60px;text-align:center;font-weight:800;font-size:66px;line-height:1.2}}
.h1 small{{display:block;font-size:38px;margin-top:12px;color:var(--accent);line-height:1.25}}
.stat-big{{position:absolute;left:60px;right:60px;top:400px;text-align:center;font-weight:900;font-size:190px;color:var(--accent)}}
.bar-wrap{{position:absolute;left:110px;right:110px;top:520px;height:760px;border-bottom:4px solid var(--mut)}}
.bar-col{{position:absolute;bottom:0;width:250px;display:flex;flex-direction:column;align-items:center}}
.bar-val{{font-weight:900;font-size:62px;margin-bottom:16px}}.bar-rect{{width:200px;border-radius:10px 10px 0 0}}
.bar-lbl{{position:absolute;bottom:-78px;background:#EDEDED;color:#111;font-weight:800;font-size:30px;padding:8px 18px;border-radius:6px;white-space:nowrap}}
.crate-stack{{display:flex;flex-direction:column-reverse;gap:6px;align-items:center}}
.crate{{width:220px;height:84px;background:linear-gradient(#caa26e,#b98a52);border:5px solid #8c6532;border-radius:6px;box-shadow:inset 0 0 0 6px rgba(0,0,0,.08)}}
.hbar-wrap{{position:absolute;left:90px;right:90px;top:580px;display:flex;flex-direction:column;gap:85px}}
.hbar-head{{display:flex;justify-content:space-between;font-size:38px;font-weight:800;margin-bottom:18px}}
.hbar-track{{width:100%;height:74px;background:var(--card);border-radius:16px;overflow:hidden;border:2px solid var(--mut)}}
.hbar-fill{{height:100%;border-radius:14px}}
.unit-note{{position:absolute;left:80px;right:80px;top:1380px;text-align:center;font-size:30px;font-style:italic;color:var(--mut)}}
.node{{position:absolute;left:210px;width:660px;height:190px;border:7px solid var(--accent);border-radius:30px;background:var(--node-bg);display:flex;flex-direction:column;align-items:center;justify-content:center;font-weight:800;font-size:46px;box-shadow:0 0 36px color-mix(in srgb,var(--accent) 32%,transparent)}}
.node.ok{{color:var(--accent)}}.node small{{font-size:28px;font-weight:700;color:var(--mut);margin-top:8px}}
.chk{{position:absolute;right:-26px;top:-26px;width:76px;height:76px;border-radius:50%;background:var(--accent);color:#111;font-size:50px;line-height:76px;text-align:center}}
.arrow{{position:absolute;left:536px;width:8px;background:var(--accent);height:70px}}
.arrow:after{{content:"";position:absolute;left:-16px;bottom:-14px;border:20px solid transparent;border-top:28px solid var(--accent);border-bottom:0}}
.photo{{position:absolute;left:120px;top:360px;width:840px;height:490px;overflow:hidden;background:#111}}
.photo img{{width:100%;height:100%;object-fit:cover}}
.photo.pf-polaroid{{border:14px solid #f2f2f2;transform:rotate(-2deg);box-shadow:0 30px 70px rgba(0,0,0,.55)}}
.photo.pf-cinema-border{{border:6px solid var(--accent);border-radius:20px;box-shadow:0 24px 60px color-mix(in srgb,var(--accent) 28%,transparent)}}
.photo.pf-tape-dossier{{border:10px solid #e5e0d4;transform:rotate(1.5deg);box-shadow:0 26px 60px rgba(0,0,0,.5)}}
.photo.pf-offset-shadow{{border:5px solid var(--ink);border-radius:10px;box-shadow:18px 18px 0 var(--accent)}}
.stamp{{position:absolute;left:460px;top:740px;border:10px solid var(--red);color:var(--red);font-weight:900;font-size:68px;padding:6px 24px;transform:rotate(-8deg);background:rgba(0,0,0,.68)}}
.tag{{position:absolute;left:0;right:0;top:260px;text-align:center;font-weight:800;font-size:48px;color:var(--accent)}}
.donut-box{{position:absolute;left:280px;top:560px;width:520px;height:520px;display:flex;align-items:center;justify-content:center}}
.donut-num{{position:absolute;font-weight:900;font-size:108px;color:var(--accent)}}
.summary-cards{{position:absolute;left:80px;right:80px;top:640px;display:flex;gap:28px}}
.sum-card{{flex:1;background:var(--card);border:4px solid var(--accent);border-radius:20px;padding:30px 24px;text-align:center}}
.sum-card.fl{{border-color:var(--orange)}}
.sum-card b{{display:block;font-size:44px;font-weight:900;margin-bottom:10px;color:var(--accent)}}.sum-card.fl b{{color:var(--orange)}}
.sum-card span{{font-size:30px;line-height:1.35;color:var(--ink)}}
.verdict-box{{position:absolute;left:90px;right:90px;top:610px;background:var(--card);border:5px solid var(--accent);border-radius:28px;padding:42px 38px;display:flex;flex-direction:column;gap:34px}}
.verdict-item b{{display:block;font-size:42px;color:var(--accent);margin-bottom:8px}}
.verdict-item span{{font-size:32px;line-height:1.35;color:var(--ink)}}
#caps{{position:absolute;left:60px;right:60px;bottom:230px;height:210px;display:flex;align-items:center;justify-content:center}}
.cap{{position:absolute;left:0;right:0;text-align:center;font-weight:800;font-size:46px;line-height:1.25;color:var(--ink);text-shadow:{cap_shadow};opacity:0;{cap_bg_css}}}
.cap .w{{display:inline-block;margin:0 .12em;padding:2px 6px;border-radius:8px}}
</style></head><body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
  <div id="bg" class="clip" data-start="0" data-duration="{total}" data-track-index="0"></div>
{timeline_html(tl_style, sb.get("year_start","2023"), sb.get("year_end","2027"), total)}
  {beats_html}
  <div id="caps" class="clip" data-start="0" data-duration="{total}" data-track-index="7"></div>
  <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total}" data-track-index="9" data-volume="1"></audio>
{sfx_html}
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
    {cap_active_js}
  }});
}});
window.__timelines=window.__timelines||{{}};window.__timelines['root']=tl;
</script></body></html>
"""
    out = os.path.join(proj, "index.html")
    open(out, "w", encoding="utf-8").write(html_doc)
    print(f"Đã biên dịch FDI v3: {out} | Theme={th_name} | BG={bg_style} | TL={tl_style} | Trans={trans} | Frame={pframe} | Cap={cstyle} | Beats={len(beats)} | Duration={total}s")


def cmd_remix(args):
    proj = os.path.abspath(args.project)
    sb_path = os.path.join(proj, "storyboard.json")
    sb = json.load(open(sb_path, encoding="utf-8"))
    root = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
    projects_dir = os.path.join(root, "herk-edit-kit", "video-projects")
    intents = [b.get("intent", "photo") for b in sb.get("beats", [])]
    seed = args.seed or sb.get("seed") or os.path.basename(proj)
    hist = load_history()
    plan = generate_plan(intents, seed, projects_dir, hist, record=True)

    for k in ("variant", "seed", "signature", "theme", "bg_style", "timeline_style", "transition", "photo_frame", "caption_style", "music_seed"):
        sb[k] = plan[k]

    # Hoán đổi layout tương thích dữ liệu cho từng beat (giữ nguyên dữ liệu text/ảnh/số)
    compat = {
        "compare": ["compare.bars-unit", "compare.hbar-split", "compare.crates-unit"],
        "outro":   ["outro.dual-roles", "outro.timeline-verdict"],
    }
    for b, pb in zip(sb.get("beats", []), plan["beats"]):
        intent = b.get("intent")
        if intent in compat and pb["layout"] in compat[intent]:
            b["layout"] = pb["layout"]

    with open(sb_path, "w", encoding="utf-8") as f:
        json.dump(sb, f, ensure_ascii=False, indent=2)
    print(f"Đã remix storyboard -> Variant #{plan['variant']} ({plan['theme']} / {plan['bg_style']} / {plan['timeline_style']} / {plan['transition']} / {plan['photo_frame']} / {plan['caption_style']})")
    cmd_build(args)


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)

    p_plan = sp.add_parser("plan")
    p_plan.add_argument("--intents", default="hook,photo,compare,mechanism,outro")
    p_plan.add_argument("--seed", default="fdi")
    p_plan.add_argument("--json", action="store_true")
    p_plan.add_argument("--no-record", action="store_true")
    p_plan.set_defaults(fn=cmd_plan)

    p_build = sp.add_parser("build")
    p_build.add_argument("project")
    p_build.set_defaults(fn=cmd_build)

    p_remix = sp.add_parser("remix")
    p_remix.add_argument("project")
    p_remix.add_argument("--seed", default="")
    p_remix.set_defaults(fn=cmd_remix)

    p_test = sp.add_parser("test-unique")
    p_test.add_argument("--count", type=int, default=100)
    p_test.add_argument("--seed", default="same-prompt-100")
    p_test.add_argument("--intents", default="hook,photo,compare,mechanism,photo,compare,mechanism,photo,outro")
    p_test.set_defaults(fn=cmd_test_unique)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
