#!/usr/bin/env python3
"""AI Geek Blueprint — look variation so no two videos share the same skin.

Every storyboard gets a `style` with one value per axis (palette, grid, sheet frame,
texture, type pack, reveal, callout, camera feel, route dash, title block, radar
phosphor, layout pattern). Missing axes are filled deterministically from the
project, so even an un-planned storyboard differs from the next one.

`plan` picks the least-used value on every axis from the render history (and other
aigeek-blueprint storyboards next to the project), never repeats a previous
combination, writes the result into storyboard.json and prints layout zones.

Usage:
  python blueprint_style.py plan <storyboard.json> [--scenes 8] [--keep palette,phosphor]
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
    "palette": list(PALETTES),
    "grid": ["mm", "fine", "dots", "cross", "iso"],
    "frame": ["coord", "double", "ticks", "minimal", "none"],
    "texture": list(TEXTURES),
    "type": list(TYPE_PACKS),
    "reveal": ["wipe-lr", "wipe-tb", "center-out", "dissolve", "scan"],
    "callout": ["circle", "square", "bracket"],
    "camera": list(CAMERAS),
    "route": list(ROUTES),
    "title": ["flap", "type"],
    "phosphor": ["green", "amber", "cyan"],
    "layout": ["row", "column", "zigzag", "diagonal", "ring", "grid"],
}
# axes that define the visible "skin"; two videos may never share all of them
KEY_AXES = ("palette", "grid", "frame", "texture", "type", "reveal", "callout", "camera")


def _rng(*parts):
    return random.Random(hashlib.md5("|".join(str(p) for p in parts).encode("utf-8")).hexdigest())


def resolve(sb, sb_path):
    """Full style dict for a storyboard: explicit `style` values win, then top-level `palette`,
    then a deterministic pick seeded by the project folder + sheet title."""
    st = dict(sb.get("style") or {})
    if "palette" not in st and sb.get("palette"): st["palette"] = sb["palette"]
    for ax, val in st.items():
        if ax in AXES and val not in AXES[ax]:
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

def record(sb_path, style):
    """Remember a rendered/planned style so later plans steer away from it."""
    hist = [h for h in load_history() if h.get("path") != os.path.abspath(sb_path)]
    hist.append(dict(path=os.path.abspath(sb_path), slug=os.path.basename(os.path.dirname(os.path.abspath(sb_path))),
                     style={k: style.get(k) for k in AXES}, time=time.strftime("%Y-%m-%d %H:%M:%S")))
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
                out.append(dict(path=p, style=sb["style"], time=""))
    return out

def used_styles(sb_path):
    me = os.path.abspath(sb_path); hist = [h for h in load_history() if h.get("path") != me]
    paths = {h.get("path") for h in hist}
    hist += [h for h in _neighbour_storyboards(sb_path) if h["path"] not in paths]
    return hist


def plan_style(sb, sb_path, keep=()):
    used = used_styles(sb_path)
    sigs = {tuple(h["style"].get(a) for a in KEY_AXES) for h in used}
    last = used[-1]["style"] if used else {}
    cur = resolve(sb, sb_path)
    g = random.Random(time.time_ns())
    for attempt in range(400):
        st = {}
        for ax, vals in AXES.items():
            if ax in keep: st[ax] = cur[ax]; continue
            cnt = {v: 0 for v in vals}
            for h in used:
                v = h["style"].get(ax)
                if v in cnt: cnt[v] += 1
            pool = [v for v in vals if v != last.get(ax)] or vals  # never repeat the previous video's choice
            lo = min(cnt[v] for v in pool)
            slack = 0 if attempt < 40 else 1 + attempt // 120  # widen the pool only if every low-use combo is taken
            cands = [v for v in pool if cnt[v] <= lo + slack]
            st[ax] = g.choice(cands)
        if tuple(st[a] for a in KEY_AXES) not in sigs:
            return st, len(used)
    return st, len(used)


def layout_zones(pattern, n, ww, wh, fmt):
    """Centres for n scene clusters on the sheet, following the chosen layout pattern."""
    mx, my = 700, 650; W, H = ww - 2 * mx, wh - 2 * my; pts = []
    if n <= 1: return [(ww // 2, wh // 2)]
    if pattern == "row":  # two-lane snake, left->right then right->left
        half = math.ceil(n / 2)
        for i in range(n):
            r, k = divmod(i, half); x = mx + W * (k / max(1, half - 1)); x = x if r == 0 else ww - x
            pts.append((x, my + H * (.15 if r == 0 else .85)))
    elif pattern == "column":
        half = math.ceil(n / 2)
        for i in range(n):
            c, k = divmod(i, half); y = my + H * (k / max(1, half - 1)); y = y if c == 0 else wh - y
            pts.append((mx + W * (.18 if c == 0 else .82), y))
    elif pattern == "zigzag":
        for i in range(n): pts.append((mx + W * i / (n - 1), my + H * (.12 if i % 2 == 0 else .88)))
    elif pattern == "diagonal":
        for i in range(n):
            u = i / (n - 1); v = u + ((.12 if i % 2 else -.12) if 0 < i < n - 1 else 0)
            pts.append((mx + W * u, my + H * min(1, max(0, v))))
    elif pattern == "ring":
        for i in range(n):
            a = -math.pi / 2 + 2 * math.pi * i / n; pts.append((ww / 2 + W / 2 * .92 * math.cos(a), wh / 2 + H / 2 * .92 * math.sin(a)))
    else:  # grid, raster order
        cols = 2 if fmt == "9:16" else 3; rows = math.ceil(n / cols)
        for i in range(n):
            r, c = divmod(i, cols); pts.append((mx + W * (c / max(1, cols - 1)), my + H * (r / max(1, rows - 1))))
    return [(int(round(x / 50) * 50), int(round(y / 50) * 50)) for x, y in pts]


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    mode = sys.argv[1]; args = sys.argv[2:]
    opt = lambda k, d: args[args.index(k) + 1] if k in args else d
    if mode == "history":
        for h in load_history(): print(h.get("time", ""), h.get("slug", ""), json.dumps(h.get("style"), ensure_ascii=False))
        return
    if not args: sys.exit(__doc__)
    sp = args[0]
    with open(sp, encoding="utf-8") as fh: sb = json.load(fh)
    if mode == "show":
        print(json.dumps(resolve(sb, sp), ensure_ascii=False, indent=1)); return
    if mode != "plan": sys.exit(__doc__)
    keep = [k for k in opt("--keep", "").split(",") if k]
    st, n_prev = plan_style(sb, sp, keep)
    sb["preset"] = PRESET; sb["style"] = st; sb["seed"] = random.Random(time.time_ns()).randint(1, 99999)
    if "palette" in sb and "palette" not in keep: sb.pop("palette")
    with open(sp, "w", encoding="utf-8") as fh: json.dump(sb, fh, ensure_ascii=False, indent=2)
    record(sp, st)
    wd = sb.get("world", {}); n = int(opt("--scenes", 8))
    zones = layout_zones(st["layout"], n, int(wd.get("w", 5200)), int(wd.get("h", 3600)), sb.get("format", "16:9"))
    print(f"[blueprint] style planned against {n_prev} earlier video(s) -> {sp}")
    for k in AXES: print(f"  {k:9s} {st[k]}")
    print(f"  seed      {sb['seed']}")
    print(f"[blueprint] layout '{st['layout']}': place scene clusters (in narration order) around these world points:")
    for i, z in enumerate(zones, 1): print(f"  scene {i:2d}: {list(z)}")

if __name__ == "__main__":
    main()
