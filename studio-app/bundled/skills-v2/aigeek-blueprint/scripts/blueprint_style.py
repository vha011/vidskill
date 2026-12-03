#!/usr/bin/env python3
"""AI Geek Blueprint — structure and look variation so no two videos are composed alike.

Every storyboard gets a `style`: structural axes (scene arrangement on the sheet, shot
transition, screen chrome, chapter markers, camera feel, title block, reveal, callouts)
and surface axes (palette, grid, sheet frame, texture, fonts, route dash, radar phosphor).
Storyboards written as `scenes` also get one layout per scene (see blueprint_layouts.py).

`plan` picks the least-used value on every axis and the least-used layout per scene
intent from the render history (and other aigeek-blueprint storyboards next to the
project), never reuses the previous video's choices, and never repeats an earlier
structure + layout sequence. It writes the result into storyboard.json.

Usage:
  python blueprint_style.py plan <storyboard.json> [--keep palette,phosphor,layouts] [--scenes 8]
  python blueprint_style.py show <storyboard.json>
  python blueprint_style.py history
"""
import hashlib, json, math, os, random, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))  # parent of the vidskill repo
HISTORY = os.environ.get("AIGEEK_BLUEPRINT_HISTORY") or os.path.join(ROOT, "output", ".aigeek-blueprint-history.json")
PRESET = "aigeek-blueprint"

# bg/bg2: sheet tones · ink: line work · dim: grid & secondary lines · accent: meaning only
# panel: dark fill behind tags/notes · text: light text drawn on panel
PALETTES = {
    "cyanotype": dict(bg=(20, 56, 104), bg2=(13, 40, 80), ink=(228, 238, 247), dim=(120, 160, 205),
                      accent=(255, 166, 43), panel=(9, 27, 55), text=(238, 244, 250)),
    "graphite": dict(bg=(32, 35, 40), bg2=(22, 24, 28), ink=(224, 228, 232), dim=(98, 106, 116),
                     accent=(255, 106, 19), panel=(12, 13, 16), text=(238, 240, 242)),
    "diazo": dict(bg=(232, 233, 223), bg2=(216, 218, 206), ink=(36, 56, 140), dim=(150, 160, 196),
                  accent=(212, 38, 38), panel=(28, 34, 66), text=(246, 246, 240)),
    "sepia": dict(bg=(214, 196, 160), bg2=(196, 176, 138), ink=(66, 42, 22), dim=(150, 122, 86),
                  accent=(178, 42, 26), panel=(52, 34, 20), text=(248, 238, 218)),
    "ozalid": dict(bg=(236, 232, 240), bg2=(220, 214, 228), ink=(78, 36, 118), dim=(168, 150, 196),
                   accent=(232, 96, 20), panel=(38, 22, 58), text=(246, 244, 250)),
    "nightops": dict(bg=(22, 36, 28), bg2=(13, 23, 18), ink=(204, 232, 196), dim=(84, 124, 94),
                     accent=(255, 196, 46), panel=(7, 14, 10), text=(228, 242, 222)),
    "arctic": dict(bg=(214, 224, 232), bg2=(194, 207, 219), ink=(22, 46, 78), dim=(136, 158, 184),
                   accent=(214, 36, 58), panel=(18, 34, 56), text=(240, 246, 250)),
    "teal": dict(bg=(14, 62, 66), bg2=(8, 41, 45), ink=(220, 244, 240), dim=(96, 160, 160),
                 accent=(255, 122, 92), panel=(4, 29, 32), text=(236, 250, 248)),
    "carbon": dict(bg=(24, 24, 27), bg2=(12, 12, 14), ink=(232, 232, 232), dim=(86, 86, 96),
                   accent=(232, 44, 52), panel=(6, 6, 8), text=(244, 244, 244)),
    "navy-gold": dict(bg=(16, 30, 60), bg2=(9, 19, 40), ink=(238, 230, 208), dim=(112, 132, 172),
                      accent=(242, 192, 72), panel=(5, 13, 30), text=(248, 242, 230)),
}

TYPE_PACKS = {  # all ship Vietnamese glyphs (skills-v2/_shared/fonts)
    "plex-barlow": dict(mono="IBMPlexMono-Bold.ttf", mono_l="IBMPlexMono-Regular.ttf",
                        cond="BarlowCondensed-ExtraBold.ttf", body="BeVietnamPro-Bold.ttf"),
    "plex-vietnam": dict(mono="IBMPlexMono-Bold.ttf", mono_l="IBMPlexMono-Regular.ttf",
                         cond="BeVietnamPro-ExtraBold.ttf", body="BeVietnamPro-Medium.ttf"),
    "roboto-barlow": dict(mono="Roboto.ttf", mono_l="Roboto.ttf",
                          cond="BarlowCondensed-Bold.ttf", body="BeVietnamPro-Bold.ttf"),
    "inter-vietnam": dict(mono="Inter.ttf", mono_l="Inter.ttf",
                          cond="BeVietnamPro-ExtraBold.ttf", body="BeVietnamPro-Medium.ttf"),
}

TEXTURES = {  # blot: mottling strength, blot_scale: mottle size (world units), fiber, grain sigma, vignette
    "clean": dict(blot=.7, blot_scale=420, fiber=4, grain=2.5, vig=.26),
    "aged": dict(blot=2.2, blot_scale=300, fiber=9, grain=4.5, vig=.38),
    "blotchy": dict(blot=3.0, blot_scale=520, fiber=6, grain=4.0, vig=.44),
    "grain": dict(blot=1.2, blot_scale=360, fiber=12, grain=6.5, vig=.30),
}

CAMERAS = {  # move: travel seconds, drift: zoom factor over the hold (>1 push in, <1 pull out)
    "glide": dict(move=.9, drift=1.06),
    "push": dict(move=1.1, drift=1.11),
    "pull": dict(move=.95, drift=.94),
    "snap": dict(move=.55, drift=1.03),
}

ROUTES = {"dash": (18, 12), "dot": (4, 11), "long": (36, 14)}

AXES = {
    # structure: how the video is composed and told
    "arrange": ["snake", "columns", "zigzag", "brick", "spiral", "ring"],
    "transition": ["glide", "dip", "zoom", "whip"],
    "chrome": ["none", "sidebar", "lower", "strip", "minimap"],
    "chapter": ["none", "card", "corner"],
    "camera": list(CAMERAS),
    "title": ["flap", "type"],
    "reveal": ["wipe-lr", "wipe-tb", "center-out", "dissolve", "scan"],
    "callout": ["circle", "square", "bracket"],
    # surface
    "palette": list(PALETTES),
    "grid": ["mm", "fine", "dots", "cross", "iso"],
    "frame": ["coord", "double", "ticks", "minimal", "none"],
    "texture": list(TEXTURES),
    "type": list(TYPE_PACKS),
    "route": list(ROUTES),
    "phosphor": ["green", "amber", "cyan"],
}
# a new video may never repeat this structural signature (plus its sequence of scene layouts)
KEY_AXES = ("arrange", "transition", "chrome", "chapter", "camera")


def _rng(*parts):
    return random.Random(hashlib.md5("|".join(str(p) for p in parts).encode("utf-8")).hexdigest())


def resolve(sb, sb_path):
    """Full style dict for a storyboard: explicit `style` values win, then top-level `palette`,
    then a deterministic pick seeded by the project folder + sheet title."""
    st = {k: v for k, v in (sb.get("style") or {}).items() if k in AXES}  # unknown/legacy keys are ignored
    if "palette" not in st and sb.get("palette"): st["palette"] = sb["palette"]
    for ax, val in st.items():
        if val not in AXES[ax]:
            sys.exit(f"[blueprint] style.{ax}='{val}' is not valid (have: {', '.join(AXES[ax])})")
    proj = os.path.basename(os.path.dirname(os.path.abspath(sb_path)))
    g = _rng(proj, (sb.get("sheet") or {}).get("title", ""), sb.get("seed", ""))
    for ax, vals in AXES.items():
        pick = g.choice(vals)
        st.setdefault(ax, pick)
    return st


# ---------------------------------------------------------------- history
def load_history():
    try:
        with open(HISTORY, encoding="utf-8") as fh: return json.load(fh)
    except (OSError, ValueError):
        return []

def scene_layouts(sb):
    return [f"{s.get('intent')}:{s.get('layout')}" for s in sb.get("scenes", []) if s.get("layout")]

def record(sb_path, style, sb=None):
    """Remember a rendered/planned style so later plans steer away from it."""
    hist = [h for h in load_history() if h.get("path") != os.path.abspath(sb_path)]
    hist.append(dict(path=os.path.abspath(sb_path), slug=os.path.basename(os.path.dirname(os.path.abspath(sb_path))),
                     style={k: style.get(k) for k in AXES}, layouts=scene_layouts(sb or {}),
                     time=time.strftime("%Y-%m-%d %H:%M:%S")))
    try:
        os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
        with open(HISTORY, "w", encoding="utf-8") as fh: json.dump(hist, fh, ensure_ascii=False, indent=1)
    except OSError as e:
        print(f"[blueprint] warning: cannot write style history {HISTORY}: {e}")

def _neighbour_storyboards(sb_path):
    """Other aigeek-blueprint storyboards beside this project and in herk-edit-kit/video-projects."""
    me = os.path.abspath(sb_path); seen = set(); out = []
    dirs = [os.path.dirname(os.path.dirname(me)), os.path.join(ROOT, "herk-edit-kit", "video-projects")]
    for d in dirs:
        if not os.path.isdir(d): continue
        for name in os.listdir(d):
            p = os.path.abspath(os.path.join(d, name, "storyboard.json"))
            if p == me or p in seen or not os.path.isfile(p): continue
            seen.add(p)
            try:
                with open(p, encoding="utf-8") as fh: sb = json.load(fh)
            except (OSError, ValueError):
                continue
            if sb.get("preset") == PRESET and isinstance(sb.get("style"), dict):
                out.append(dict(path=p, style=sb["style"], layouts=scene_layouts(sb), time=""))
    return out

def used_styles(sb_path):
    me = os.path.abspath(sb_path); hist = [h for h in load_history() if h.get("path") != me]
    paths = {h.get("path") for h in hist}
    hist += [h for h in _neighbour_storyboards(sb_path) if h["path"] not in paths]
    return hist


def _least(vals, counts, g, avoid=()):
    pool = [v for v in vals if v not in avoid] or list(vals)
    lo = min(counts.get(v, 0) for v in pool)
    return g.choice([v for v in pool if counts.get(v, 0) == lo])

def plan_style(sb, sb_path, keep=()):
    import blueprint_layouts as blay
    used = used_styles(sb_path)
    sigs = {(tuple(h["style"].get(a) for a in KEY_AXES), tuple(h.get("layouts", []))) for h in used}
    last = used[-1] if used else {"style": {}, "layouts": []}
    cur = resolve(sb, sb_path); g = random.Random(time.time_ns())
    lay_cnt = {}
    for h in used:
        for x in h.get("layouts", []): lay_cnt[x] = lay_cnt.get(x, 0) + 1
    last_by_intent = {}
    for x in last.get("layouts", []):
        it, _, l = x.partition(":"); last_by_intent.setdefault(it, set()).add(l)
    scenes = sb.get("scenes", [])
    for attempt in range(300):
        st = {}
        for ax, vals in AXES.items():
            if ax in keep: st[ax] = cur[ax]; continue
            cnt = {}
            for h in used:
                v = h["style"].get(ax); cnt[v] = cnt.get(v, 0) + 1
            if attempt > 60: cnt = {v: 0 for v in vals}  # every low-use combination is taken: allow any
            st[ax] = _least(vals, cnt, g, avoid={last["style"].get(ax)})
        lays, prev, used_here = [], None, set()
        for s in scenes:
            intent = s.get("intent", "")
            if "layouts" in keep and s.get("layout"): lays.append(s["layout"]); prev = s["layout"]; continue
            cands = blay.candidates(s)
            if not cands: lays.append(None); continue
            avoid = {prev} | last_by_intent.get(intent, set()) | {l for l in used_here if l in cands}
            cnt = {l: lay_cnt.get(f"{intent}:{l}", 0) for l in cands}
            pick = _least(cands, cnt, g, avoid=avoid if len(cands) > 1 else ())
            lays.append(pick); prev = pick; used_here.add(pick)
        sig = (tuple(st[a] for a in KEY_AXES), tuple(f"{s.get('intent')}:{l}" for s, l in zip(scenes, lays) if l))
        if sig not in sigs: break
    if not scenes and st.get("chrome") != "none":
        st["chrome"] = "none"  # chrome needs scene titles; hand-placed storyboards keep the full frame
    return st, lays, len(used)


def layout_zones(n, ww, wh, pattern):
    """World points for hand-placed (non-`scenes`) storyboards, following the arrangement."""
    import blueprint_layouts as blay
    cs = blay.cells(pattern, n)
    if not cs: return []
    xs, ys = [c[0] for c in cs], [c[1] for c in cs]
    sx = (ww - 1400) / max(1, max(xs) - min(xs)); sy = (wh - 1300) / max(1, max(ys) - min(ys))
    return [(int(round((700 + (x - min(xs)) * sx) / 50) * 50), int(round((650 + (y - min(ys)) * sy) / 50) * 50)) for x, y in cs]


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    mode = sys.argv[1]; args = sys.argv[2:]
    opt = lambda k, d: args[args.index(k) + 1] if k in args else d
    if mode == "history":
        for h in load_history():
            print(h.get("time", ""), h.get("slug", ""), json.dumps(h.get("style"), ensure_ascii=False), " ".join(h.get("layouts", [])))
        return
    if not args: sys.exit(__doc__)
    sp = args[0]
    with open(sp, encoding="utf-8") as fh: sb = json.load(fh)
    if mode == "show":
        print(json.dumps(resolve(sb, sp), ensure_ascii=False, indent=1)); return
    if mode != "plan": sys.exit(__doc__)
    keep = [k for k in opt("--keep", "").split(",") if k]
    st, lays, n_prev = plan_style(sb, sp, keep)
    g = random.Random(time.time_ns())
    for s, l in zip(sb.get("scenes", []), lays):
        if l: s["layout"] = l
        if "layouts" not in keep: s["flip"] = g.random() < .5
    sb["preset"] = PRESET; sb["style"] = st; sb["seed"] = g.randint(1, 99999)
    if "palette" in sb and "palette" not in keep: sb.pop("palette")
    with open(sp, "w", encoding="utf-8") as fh: json.dump(sb, fh, ensure_ascii=False, indent=2)
    record(sp, st, sb)
    print(f"[blueprint] style planned against {n_prev} earlier video(s) -> {sp}")
    for k in AXES: print(f"  {k:10s} {st[k]}")
    if sb.get("scenes"):
        print("[blueprint] scene layouts:")
        for s in sb["scenes"]: print(f"  {str(s.get('id', '')):6s} {s.get('intent', ''):9s} {s.get('layout', '-')}{'  (mirrored)' if s.get('flip') else ''}")
    else:
        wd = sb.get("world", {}); n = int(opt("--scenes", 8))
        print(f"[blueprint] hand-placed storyboard, arrangement '{st['arrange']}': put scene clusters (in narration order) around:")
        for i, z in enumerate(layout_zones(n, int(wd.get("w", 5200)), int(wd.get("h", 3600)), st["arrange"]), 1): print(f"  scene {i:2d}: {list(z)}")

if __name__ == "__main__":
    main()
