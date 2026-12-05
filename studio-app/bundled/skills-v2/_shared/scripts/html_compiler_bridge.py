#!/usr/bin/env python3
"""Bridge chạy compiler HTML gốc của 7 preset có engine/build_*.py riêng.

Dùng bởi `Family::HtmlCompiler` trong `pipeline.rs` (bước `engine`, chạy sau
`voiceover`/`mix` và trước `assets`/`lint`/`render`) để không sửa preset gốc
và không đi qua `cards.py` / Thin Server stub.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

COMPILERS: dict[str, tuple[str, str]] = {
    "explained-history-dossier": ("engine/build_dossier.py", "build_sb_theme"),
    "explained-history-chronicle": ("engine/build_chronicle.py", "build_sb_theme"),
    "explained-geo-map": ("engine/build_geomap.py", "build_proj"),
    "pro-editorial-9x16": ("engine/build_editorial.py", "proj_only"),
    "pro-geobrief-16x9": ("engine/build_geobrief.py", "proj_only"),
    "pro-geostory-9x16": ("engine/build_geostory.py", "proj_only"),
    "explained-oversimplified-chibi": ("engine/build_chibi.py", "proj_only"),
}


def skills_root() -> Path:
    # scripts -> _shared -> skills-v2
    return Path(__file__).resolve().parents[2]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="HTML compiler bridge for native presets")
    ap.add_argument("preset")
    ap.add_argument("project")
    ap.add_argument("--theme", default="")
    args = ap.parse_args(argv)

    spec = COMPILERS.get(args.preset)
    if not spec:
        print(f"Preset không thuộc nhóm HTML compiler: {args.preset}", file=sys.stderr)
        return 2

    rel_script, mode = spec
    script = skills_root() / args.preset / rel_script
    if not script.is_file():
        print(f"Không thấy compiler của preset: {script}", file=sys.stderr)
        return 2

    proj = Path(args.project).resolve()
    sb = proj / "storyboard.json"
    if args.preset == "explained-history-chronicle" and sb.is_file():
        import json
        try:
            data = json.loads(sb.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "pages" not in data and isinstance(data.get("beats"), list):
                data["pages"] = data.pop("beats")
                sb.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except Exception:
            pass
    cmd = [sys.executable, str(script)]
    if mode == "build_sb_theme":
        cmd += ["build", str(proj), str(sb)]
        if args.theme.strip():
            cmd += ["--theme", args.theme.strip()]
    elif mode == "build_proj":
        cmd += ["build", str(proj)]
    else:
        cmd += [str(proj)]

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    r = subprocess.run(cmd, cwd=str(proj), env=env)
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
