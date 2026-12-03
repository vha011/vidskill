#!/usr/bin/env python3
"""Pipeline 1-click cho preset `explained-oversimplified-chibi` (9:16 & 16:9).

Cách dùng:
  <ROOT>\\VieNeu-TTS\\.venv\\Scripts\\python.exe skills-v2\\explained-oversimplified-chibi\\engine\\run_chibi.py <slug>
"""
import argparse
import os
import subprocess
import sys


def run_step(cmd, cwd=None, label=""):
    print(f"\n=== {label} ===")
    print("  $", " ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode != 0:
        sys.exit(f"[LỖI] Bước '{label}' thất bại (exit {r.returncode})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", help="Tên thư mục dự án trong herk-edit-kit/video-projects/<slug>")
    ap.add_argument("--acts", default="hook:0,build:25,climax:60,resolve:85", help="Mốc 4 hồi nhạc")
    ap.add_argument("--no-render", action="store_true", help="Chỉ sinh audio + biên dịch + lint")
    a = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.abspath(os.path.join(here, "..", "..", ".."))
    root = os.path.abspath(os.path.join(repo, ".."))
    kit = os.path.join(root, "herk-edit-kit")
    proj = os.path.join(kit, "video-projects", a.slug)
    out_dir = os.path.join(root, "output", a.slug)
    out_mp4 = os.path.join(out_dir, f"{a.slug}.mp4")
    out_qa = os.path.join(out_dir, f"{a.slug}-qa.jpg")
    py = sys.executable

    if not os.path.exists(os.path.join(proj, "storyboard.json")):
        sys.exit(f"Không tìm thấy {os.path.join(proj, 'storyboard.json')}")

    os.makedirs(out_dir, exist_ok=True)
    builder = os.path.join(here, "build_chibi.py")
    shared = os.path.join(repo, "skills-v2", "_shared", "scripts")

    run_step([py, builder, proj, "--export-script"], label="1. Xuất script.json")
    run_step([py, os.path.join(shared, "build_voiceover.py"), proj, os.path.join(proj, "script.json")], label="2. Sinh giọng VieNeu-TTS")
    run_step([py, os.path.join(shared, "mix_audio.py"), proj, "--acts", a.acts], label="3. Trộn nhạc 4 hồi (-14 LUFS)")
    run_step([py, builder, proj], label="4. Biên dịch index.html (OverSimplified Chibi)")
    qa_bounds = os.path.join(here, "qa_svg_bounds.mjs")
    run_step(["node", qa_bounds, proj, kit], label="4b. QA lề chữ trong khung SVG (chống chạm/tràn viền)")
    npx = "npx.cmd" if os.name == "nt" else "npx"
    run_step([npx, "hyperframes", "lint", f"video-projects/{a.slug}"], cwd=kit, label="5. Kiểm tra HyperFrames Lint")

    if a.no_render:
        print("\n[OK] Đã xong --no-render.")
        return

    run_step([npx, "hyperframes", "render", f"video-projects/{a.slug}", "--output", out_mp4], cwd=kit, label="6. Render MP4")

    # Trích lưới QA 2x2
    dur_p = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out_mp4],
        capture_output=True, text=True
    )
    dur = float(dur_p.stdout.strip()) if dur_p.stdout.strip() else 20.0
    tmp_dir = os.path.join(proj, "assets", "_qa")
    os.makedirs(tmp_dir, exist_ok=True)
    for k, frac in enumerate([0.12, 0.36, 0.64, 0.88], 1):
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-ss", f"{dur * frac:.2f}", "-i", out_mp4, "-frames:v", "1", "-vf", "scale=540:-1", os.path.join(tmp_dir, f"q{k}.jpg")],
            check=False
        )
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", os.path.join(tmp_dir, "q%d.jpg"), "-vf", "tile=2x2", out_qa],
        check=False
    )

    run_step([py, os.path.join(shared, "package_output.py"), proj, "--slug", a.slug], label="7. Đóng gói vào output/<slug>/")
    run_step([py, os.path.join(shared, "qa_video.py"), out_mp4, "--project", proj], label="8. Chạy QA kiểm duyệt thành phẩm")
    print(f"\n[HOÀN TẤT] Thư mục video: {out_dir}")


if __name__ == "__main__":
    main()
