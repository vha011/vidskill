#!/usr/bin/env python3
"""Generate VieNeu-TTS voiceover & exact timing.json directly from a Finpath storyboard.json.

Reads `voice_text` from each scene in storyboard.json, builds `script.json`, runs
`skills-v2/_shared/scripts/build_voiceover.py` via `<ROOT>/VieNeu-TTS`, and wires
`from_sentence` / `to_sentence` back into storyboard.json so every visual beat
locks 100% to the real spoken Vietnamese voice.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent.parent
PARENT_ROOT = REPO_ROOT.parent
SHARED_VO = REPO_ROOT / "skills-v2" / "_shared" / "scripts" / "build_voiceover.py"


def find_vieneu_python() -> Path | None:
    for cand in (
        PARENT_ROOT / "VieNeu-TTS" / ".venv" / "Scripts" / "python.exe",
        PARENT_ROOT / "VieNeu-TTS" / ".venv" / "bin" / "python",
    ):
        if cand.exists():
            return cand
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description="Build VieNeu-TTS voiceover from Finpath storyboard.json")
    ap.add_argument("project_dir", type=Path)
    ap.add_argument("--voice", default="Minh Đức", help="VieNeu-TTS voice ID (default: Minh Đức)")
    ap.add_argument("--pause", type=float, default=0.45, help="Pause between scenes in seconds (Finpath snappy default: 0.45)")
    ap.add_argument("--dry-run", action="store_true", help="Only generate script.json without invoking VieNeu-TTS")
    args = ap.parse_args()

    proj = args.project_dir.resolve()
    sb_path = proj / "storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))

    sentences = []
    s_idx = 1
    for i, sc in enumerate(sb.get("scenes", [])):
        txt = str(sc.get("voice_text") or "").strip()
        if not txt:
            continue
        pause_after = 0.85 if sc.get("twist") else float(sc.get("pause_after", args.pause))
        sentences.append({
            "id": sc.get("id") or f"s{i + 1:02d}",
            "text": txt,
            "pause_after": pause_after,
        })
        sc["from_sentence"] = s_idx
        sc["to_sentence"] = s_idx
        s_idx += 1

    script_data = {
        "voice": args.voice,
        "lead_in": 0.25,
        "tail": 0.80,
        "sentences": sentences,
    }
    script_path = proj / "script.json"
    script_path.write_text(json.dumps(script_data, ensure_ascii=False, indent=2), encoding="utf-8")
    sb_path.write_text(json.dumps(sb, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {script_path} ({len(sentences)} sentences, voice={args.voice})")

    if args.dry_run:
        return

    vpy = find_vieneu_python()
    if vpy is None or not SHARED_VO.exists():
        print("VieNeu-TTS not found on this machine; keeping storyboard timing estimate (ready for local TTS later).")
        return

    subprocess.run([str(vpy), str(SHARED_VO), str(proj), str(script_path)], check=True)
    print(f"Voiceover ready: {proj / 'assets' / 'vo.wav'} + {proj / 'assets' / 'timing.json'}")


if __name__ == "__main__":
    main()
