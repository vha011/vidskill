#!/usr/bin/env python3
"""Pre-render Look-Check gate: runs HyperFrames lint, HTML QA, and stitches keyframe stills into a contact sheet BEFORE full MP4 render.

Usage:
  python lookcheck.py <project-dir> [--count 6] [--out <path/to/lookcheck-sheet.jpg>]
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys


def detect_duration(proj):
    hf = os.path.join(proj, "hyperframes.json")
    if os.path.isfile(hf):
        try:
            d = float(json.load(open(hf, encoding="utf-8")).get("duration", 0))
            if d > 0:
                return d
        except Exception:
            pass
    idx = os.path.join(proj, "index.html")
    if os.path.isfile(idx):
        m = re.search(r'data-duration="([\d.]+)"', open(idx, encoding="utf-8").read())
        if m:
            return float(m.group(1))
    return 15.0


def find_kit_dir(proj):
    cand = os.path.abspath(os.path.join(proj, "..", ".."))
    if os.path.isfile(os.path.join(cand, "package.json")):
        return cand
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", help="Project directory (e.g. herk-edit-kit/video-projects/<slug>)")
    ap.add_argument("--count", type=int, default=6, help="Number of evenly-spaced stills to capture (default 6)")
    ap.add_argument("--out", default="", help="Output contact sheet path (default <project>/lookcheck-sheet.jpg)")
    ap.add_argument("--skip-stills", action="store_true", help="Only run lint + HTML QA without headless snapshot")
    a = ap.parse_args()

    proj = os.path.abspath(a.project)
    if not os.path.isdir(proj):
        sys.exit(f"Project directory not found: {proj}")

    kit_dir = find_kit_dir(proj)
    npx = "npx.cmd" if os.name == "nt" else "npx"
    here = os.path.dirname(os.path.abspath(__file__))
    qa_script = os.path.join(here, "qa_video.py")

    print("[1/3] Running qa_video.py --html-only ...")
    r_qa = subprocess.run([sys.executable, qa_script, "--html-only", "--project", proj], capture_output=True, text=True)
    print(r_qa.stdout.strip())
    if r_qa.returncode != 0:
        if r_qa.stderr:
            print(r_qa.stderr.strip())
        sys.exit(1)

    if kit_dir:
        proj_rel = os.path.relpath(proj, kit_dir).replace("\\", "/")
        print(f"\n[2/3] Running hyperframes lint on {proj_rel} ...")
        r_lint = subprocess.run([npx, "hyperframes", "lint", proj_rel], cwd=kit_dir, capture_output=True, text=True)
        print((r_lint.stdout or r_lint.stderr).strip())
        if r_lint.returncode != 0:
            sys.exit(r_lint.returncode)
    else:
        print("\n[2/3] Skipped hyperframes lint (project is outside herk-edit-kit/video-projects).")

    if a.skip_stills or not kit_dir:
        print("\n[3/3] Look-check static gates PASSED.")
        return

    dur = detect_duration(proj)
    n = max(2, min(12, a.count))
    stamps = [round(dur * (i + 0.5) / n, 2) for i in range(n)]
    stills_dir = os.path.join(proj, "_lookcheck")
    os.makedirs(stills_dir, exist_ok=True)
    proj_rel = os.path.relpath(proj, kit_dir).replace("\\", "/")

    print(f"\n[3/3] Capturing {n} look-check stills ({', '.join(f'{t}s' for t in stamps)}) ...")
    at_arg = ",".join(str(t) for t in stamps)
    cmd = [npx, "hyperframes", "snapshot", proj_rel, "--at", at_arg, "--no-end", "--describe", "false", "--output", stills_dir]
    r = subprocess.run(cmd, cwd=kit_dir, capture_output=True, text=True)
    if r.returncode != 0:
        print((r.stdout or r.stderr)[-500:].strip())
    captured = sorted(
        os.path.join(stills_dir, fn)
        for fn in os.listdir(stills_dir)
        if fn.lower().endswith(".png") and os.path.isfile(os.path.join(stills_dir, fn))
    )

    if not captured:
        sys.exit("No stills captured for look-check.")

    cols = 3 if len(captured) >= 3 else len(captured)
    rows = math.ceil(len(captured) / cols)
    sheet_path = os.path.abspath(a.out) if a.out else os.path.join(proj, "lookcheck-sheet.jpg")
    inputs = []
    for p in captured:
        inputs += ["-i", p]
    vf = f"concat=n={len(captured)}:v=1:a=0,scale=540:-1,tile={cols}x{rows}"
    ff_cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", vf, "-frames:v", "1", "-q:v", "2", sheet_path]
    subprocess.run(ff_cmd, check=True)
    print(f"-> Look-check contact sheet ready: {sheet_path}")
    print("   Inspect framing, typography, contrast, and asset coverage BEFORE running full render.")


if __name__ == "__main__":
    main()
