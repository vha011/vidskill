#!/usr/bin/env python3
"""Giữ tương thích lệnh cũ: tương đương `reframe.py <in> <out> --target 9:16 [...]`.

  python reframe_9x16.py <input.mp4> <output-9x16.mp4> [--closeup-x N] [--wide-x N] [--title-x N] [--scene-thresh 0.28] [--overrides f.json] [--dry-run]

Video dọc (điện thoại) cũng dùng được: khi đó chỉ chuẩn hóa về 1080x1920.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reframe import main  # noqa: E402

if __name__ == "__main__":
    main(sys.argv[1:] + ["--target", "9:16"])
