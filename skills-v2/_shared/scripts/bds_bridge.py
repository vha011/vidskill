#!/usr/bin/env python3
"""Cầu nối Vidskill Studio → engine preset bds-review-sales.

Preset bds-review-sales không dùng storyboard/cards như các preset khác:
engine gốc của preset (`engine/run_bds.py`) tự lo toàn bộ (bảng INPUT.md →
bản đồ vệ tinh → giọng đọc → nhạc → render → đóng gói → QA) và xuất video
vào `<ROOT>/output/<slug>/` theo bố cục của repo chứa engine. App quản lý
dự án ở OUTPUT riêng và cần MP4 ở `<OUTPUT>/<slug>/<slug>.mp4`.

Bridge này là máy móc của app (KHÔNG phải nội dung preset), được bước
`engine` của họ Bds gọi:
  bds_bridge.py <slug> --input <INPUT.md của dự án app> --kit <herk-edit-kit> --out <MP4 đích>

Việc của bridge:
1. Đồng bộ `assets/` của dự án app (ảnh thật trích từ video nguồn…) sang
   dự án của engine trong `<kit>/video-projects/<slug>/` — engine tra ảnh
   theo đường dẫn tương đối trong thư mục dự án của nó.
2. Chạy `run_bds.py` (cùng cây skills-v2 với bridge) bằng chính python
   đang chạy bridge — python venv mà app đã chọn cho bước engine.
3. Chép MP4 engine xuất về `--out` để trình phát của app thấy đúng chỗ
   như mọi preset khác; kèm `assets/timing.json` của engine để app đọc
   được thời lượng/nhịp đọc thật của dự án.
"""
import argparse
import os
import shutil
import subprocess
import sys

# Windows: ép stdio sang UTF-8 — log của app/bước chạy nền có thể là file
# hoặc pipe với encoding hệ thống (cp1252) làm print tiếng Việt chết.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    ap = argparse.ArgumentParser(description="Cầu nối app → engine bds-review-sales")
    ap.add_argument("slug")
    ap.add_argument("--input", required=True, help="INPUT.md trong thư mục dự án của app")
    ap.add_argument("--kit", required=True, help="Thư mục herk-edit-kit app đang dùng")
    ap.add_argument("--out", required=True, help="MP4 đích trong OUTPUT của app")
    a = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.abspath(os.path.join(here, "..", "..", ".."))
    run_bds = os.path.join(repo, "skills-v2", "bds-review-sales", "engine", "run_bds.py")
    if not os.path.isfile(run_bds):
        print(f"[LỖI] Không thấy engine của preset bds-review-sales: {run_bds}", flush=True)
        return 2
    if not os.path.isfile(a.input):
        print(f"[LỖI] Chưa có bảng nhập liệu INPUT.md: {a.input}", flush=True)
        return 2

    app_project = os.path.dirname(os.path.abspath(a.input))
    kit = os.path.abspath(a.kit)
    engine_project = os.path.join(kit, "video-projects", a.slug)
    os.makedirs(engine_project, exist_ok=True)

    # 1) Đồng bộ assets (ảnh thật) từ dự án app sang dự án engine.
    src_assets = os.path.join(app_project, "assets")
    if os.path.isdir(src_assets):
        dst_assets = os.path.join(engine_project, "assets")
        n = 0
        for base, _dirs, files in os.walk(src_assets):
            rel = os.path.relpath(base, src_assets)
            dst_dir = dst_assets if rel == "." else os.path.join(dst_assets, rel)
            os.makedirs(dst_dir, exist_ok=True)
            for name in files:
                shutil.copy2(os.path.join(base, name), os.path.join(dst_dir, name))
                n += 1
        print(f"Đã đồng bộ {n} file assets → {dst_assets}", flush=True)

    # 2) Chạy engine gốc của preset.
    cmd = [sys.executable, run_bds, a.slug,
           "--input", os.path.abspath(a.input), "--kit", kit]
    print("$ " + " ".join(cmd), flush=True)
    r = subprocess.run(cmd)
    if r.returncode != 0:
        return r.returncode

    # 3) Chép MP4 về chỗ app mong đợi.
    root = os.path.dirname(repo)
    src_mp4 = os.path.join(root, "output", a.slug, a.slug + ".mp4")
    if not os.path.isfile(src_mp4):
        print(f"[LỖI] Engine chạy xong nhưng không thấy MP4: {src_mp4}", flush=True)
        return 3
    out = os.path.abspath(a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copy2(src_mp4, out)
    print(f"[OK] Video bất động sản: {out}", flush=True)
    # timing.json của engine (nhịp đọc thật) → dự án app, cùng chỗ các họ
    # khác vẫn nhận từ build_voiceover.py.
    eng_timing = os.path.join(engine_project, "assets", "timing.json")
    if os.path.isfile(eng_timing):
        dst_timing = os.path.join(app_project, "assets", "timing.json")
        os.makedirs(os.path.dirname(dst_timing), exist_ok=True)
        shutil.copy2(eng_timing, dst_timing)
        print(f"Đã chép timing.json → {dst_timing}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
