#!/usr/bin/env python3
"""Estimate assets/timing.json from script.json before any TTS exists.

Lets you block camera/marks against line ids ("b3", "b3~radar") and render stills
immediately. Re-running build_vo_cameo.py later overwrites timing.json with exact
timings, and the storyboard keeps working unchanged because it only references ids.

Usage:  python estimate_timing.py <project_dir> <script.json> [--rate 4.3]
"""
import json, os, re, sys

PAUSES = {"sentence": 0.65, "scene": 1.15, "question": 1.35, "cameo": 0.55}

def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    proj, sp = sys.argv[1], sys.argv[2]
    rate = float(sys.argv[sys.argv.index("--rate") + 1]) if "--rate" in sys.argv else 4.3  # Vietnamese syllables/second
    sc = json.load(open(sp, encoding="utf-8")); pauses = dict(PAUSES, **sc.get("pauses", {}))
    t = float(sc.get("lead", 0.4)); beats, cameos = [], []
    lines = sc["lines"]
    for i, ln in enumerate(lines):
        syl = len(re.findall(r"[\w\u00C0-\u1EF9]+", ln["text"]))
        dur = syl / rate + 0.25 * len(re.findall(r"[,;:]", ln["text"]))
        ps = ln.get("pause", "cameo" if ln.get("role") == "cameo" else "sentence")
        gap = float(ps) if isinstance(ps, (int, float)) else pauses.get(ps, 0.65)
        if i == len(lines) - 1: gap = float(sc.get("tail", 1.4))
        e = dict(id=ln["id"], role=ln.get("role", "narrator"), speaker=ln.get("speaker", ""), text=ln["text"],
                 start=round(t, 3), end=round(t + dur, 3), dur=round(dur, 3), pause_after=round(gap, 3))
        beats.append(e)
        if ln.get("role") == "cameo":
            cameos.append(dict(id=ln["id"], speaker=ln.get("speaker", ""), quote=ln.get("quote") or f"“{ln['text']}”",
                               voice=ln.get("voice", ""), start=e["start"], end=e["end"]))
        t += dur + gap
    out = os.path.join(proj, "assets", "timing.json"); os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(dict(estimated=True, total_dur=round(t, 3), beats=beats, cameo_quotes=cameos), open(out, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(f"[estimate] {len(beats)} lines, ~{t:.1f}s -> {out}  (ESTIMATE: replace with build_vo_cameo.py output)")

if __name__ == "__main__":
    main()
