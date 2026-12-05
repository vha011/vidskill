#!/usr/bin/env python3
"""Chạy trọn gói preset bds-review-sales bằng 1 lệnh.

  <ROOT>/VieNeu-TTS/.venv/Scripts/python.exe skills-v2/bds-review-sales/engine/run_bds.py <slug> [--input đường/dẫn/INPUT.md]

Các bước: bảng nhập liệu -> storyboard -> kiểm tra -> bản đồ + ảnh vệ tinh -> giọng đọc -> nhạc 4 hồi
-> index.html -> lint -> render <ROOT>/output/<slug>/<slug>.mp4 -> ảnh QA -> đóng gói -> qa_video.
Tùy chọn: --no-voice (bỏ TTS, dùng thời lượng ước lượng), --no-render, --keep-storyboard (không sinh lại từ bảng).
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_bds as BB  # noqa: E402


def step(cmd, label, cwd=None, must=True):
    print(f"\n=== {label} ===\n  $ {' '.join(cmd)}", flush=True)
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode != 0 and must:
        sys.exit(f"[LỖI] Bước '{label}' thất bại (exit {r.returncode}).")
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    ap.add_argument("--input", help="Bảng nhập liệu (mặc định video-projects/<slug>/INPUT.md)")
    ap.add_argument("--kit", help="Thư mục herk-edit-kit (mặc định <ROOT>/herk-edit-kit)")
    ap.add_argument("--no-voice", action="store_true")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--keep-storyboard", action="store_true")
    ap.add_argument("--style", default="", help="Phong cách hiển thị (hoặc auto)")
    ap.add_argument("--hook", default="", help="Kiểu mở đầu (satellite-drop|media-hero|split-showcase|minimal-card)")
    ap.add_argument("--camera", default="", help="Chế độ camera (cinematic-zoom|smooth-drift|angled-25d|dynamic-pan)")
    ap.add_argument("--flow", default="", help="Nhịp kịch bản (location-first|property-tour|investor-brief|quick-highlight)")
    a = ap.parse_args()

    repo = BB.REPO
    root = os.path.dirname(repo)
    kit = os.path.abspath(a.kit) if a.kit else os.path.join(root, "herk-edit-kit")
    proj = os.path.join(kit, "video-projects", a.slug)
    out_dir = os.path.join(root, "output", a.slug)
    out_mp4 = os.path.join(out_dir, f"{a.slug}.mp4")
    shared = os.path.join(repo, "skills-v2", "_shared", "scripts")
    py, me = sys.executable, os.path.join(HERE, "build_bds.py")
    os.makedirs(proj, exist_ok=True)

    inp = os.path.abspath(a.input) if a.input else os.path.join(proj, "INPUT.md")
    sb_path = os.path.join(proj, "storyboard.json")
    if os.path.isfile(inp) and not a.keep_storyboard:
        if a.input and os.path.dirname(inp) != proj:
            shutil.copy(inp, os.path.join(proj, "INPUT.md"))
        init_cmd = [py, me, "init", proj, "--input", inp]
        for flag, val in (("--style", a.style), ("--hook", a.hook), ("--camera", a.camera), ("--flow", a.flow)):
            if val:
                init_cmd += [flag, val]
        step(init_cmd, "1. Bảng nhập liệu -> storyboard.json")
    elif not os.path.isfile(sb_path):
        step([py, me, "init", proj], "1. Tạo bảng nhập liệu mẫu", must=False)
        sys.exit("Điền INPUT.md trong thư mục dự án rồi chạy lại.")
    step([py, me, "check", proj], "2. Kiểm tra storyboard")
    step([py, me, "geo", proj], "3. Bản đồ + ảnh vệ tinh")
    step([py, me, "script", proj], "4. Xuất lời đọc")
    if not a.no_voice:
        step([py, os.path.join(shared, "build_voiceover.py"), proj, os.path.join(proj, "script.json")], "5. Giọng đọc VieNeu-TTS")
        sb = BB.load_sb(proj)
        step([py, os.path.join(shared, "mix_audio.py"), proj, "--mood", sb.get("mood") or "upbeat",
              "--acts", BB.acts_spec(sb)], "6. Nhạc 4 hồi (-14 LUFS)")
    step([py, me, "build", proj], "7. Dựng index.html")
    npx = "npx.cmd" if os.name == "nt" else "npx"
    step([npx, "hyperframes", "lint", f"video-projects/{a.slug}"], "8. HyperFrames lint", cwd=kit)
    if a.no_render:
        print("\n[OK] Đã dựng xong (chưa render). Xem trước: cd herk-edit-kit && npx hyperframes preview video-projects/" + a.slug)
        return
    os.makedirs(out_dir, exist_ok=True)
    step([npx, "hyperframes", "render", f"video-projects/{a.slug}", "--output", out_mp4], "9. Render MP4", cwd=kit)
    qa = os.path.join(out_dir, f"{a.slug}-qa.jpg")
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out_mp4],
                         capture_output=True, text=True).stdout.strip()
    d = float(dur or 60)
    tiles = os.path.join(proj, "assets", "_qa")
    os.makedirs(tiles, exist_ok=True)
    for i, f in enumerate([0.08, 0.3, 0.55, 0.85], 1):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{d * f:.2f}", "-i", out_mp4, "-frames:v", "1",
                        "-vf", "scale=540:960", os.path.join(tiles, f"q{i}.jpg")])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(tiles, "q%d.jpg"), "-vf", "tile=4x1", qa])
    step([py, os.path.join(shared, "package_output.py"), proj, "--slug", a.slug], "10. Đóng gói output/<slug>/")
    ok = step([py, os.path.join(shared, "qa_video.py"), out_mp4, "--project", proj], "11. Kiểm tra thành phẩm", must=False)
    print(f"\n[{'HOÀN TẤT' if ok else 'CẦN SỬA'}] {out_dir}")


if __name__ == "__main__":
    main()
