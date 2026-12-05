#!/usr/bin/env python3
"""Chạy trọn gói preset `promo-city-montage` bằng 1 lệnh.

  <ROOT>\\VieNeu-TTS\\.venv\\Scripts\\python.exe skills-v2\\promo-city-montage\\engine\\run_promo.py <slug>
      [--footage-dir <thư-mục-clip>] [--auto-slice] [--no-muse] [--no-stock] [--no-photo] [--no-render] [--music đường/dẫn.mp3]

Các bước: kiểm tra storyboard.json -> giọng đọc (VieNeu) + timing -> clip AI Muse (nếu bật)
-> gom/chuẩn hóa hình 5 tầng (file -> thư mục clip khớp từ khóa/cắt đoạn -> stock video internet -> ảnh Wikimedia)
-> trộn nhạc upbeat -14 LUFS
-> biên dịch index.html -> lint -> render <ROOT>/output/<slug>/<slug>.mp4 -> ảnh QA 2x2
-> đóng gói (package_output.py) -> qa_video.py.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys


def run_step(cmd, cwd=None, label="", fatal=True):
    print(f"\n=== {label} ===")
    print("  $", " ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode != 0 and fatal:
        sys.exit(f"[LỖI] Bước '{label}' thất bại (exit {r.returncode})")
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", help="Thư mục dự án herk-edit-kit/video-projects/<slug>")
    ap.add_argument("--style", help="Gói phong cách: vibrant-city | luxury-resort | neon-pulse | eco-nature | street-festival | swiss-brand")
    ap.add_argument("--footage-dir", help="Thư mục chứa clip/ảnh quay thật của người dùng (khớp tên file + tự cắt đoạn)")
    ap.add_argument("--auto-slice", action="store_true", help="Tự cắt nhiều đoạn ngắn từ các clip dài trong thư mục để đủ 45–65 shot")
    ap.add_argument("--no-muse", action="store_true", help="Không gọi Muse tạo clip AI (shot có prompt sẽ dùng 'photo' nếu có)")
    ap.add_argument("--no-stock", action="store_true", help="Không tự tải stock video từ Pexels/Pixabay/Wikimedia Video")
    ap.add_argument("--no-photo", action="store_true", help="Không tự tìm ảnh Wikimedia cho shot có 'photo'")
    ap.add_argument("--no-render", action="store_true", help="Chỉ tới bước lint, chưa render")
    ap.add_argument("--music", help="File nhạc riêng (mp3/wav) thay cho nhạc tự chọn")
    ap.add_argument("--acts", default="hook:0,build:14,climax:45,resolve:82", help="Mốc 4 hồi nhạc (%% thời lượng)")
    a = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.abspath(os.path.join(here, "..", "..", ".."))
    root = os.path.abspath(os.path.join(repo, ".."))
    kit = os.path.join(root, "herk-edit-kit")
    proj = os.path.join(kit, "video-projects", a.slug)
    out_dir = os.path.join(root, "output", a.slug)
    out_mp4 = os.path.join(out_dir, f"{a.slug}.mp4")
    py = sys.executable
    eng = os.path.join(here, "build_promo.py")
    shared = os.path.join(repo, "skills-v2", "_shared", "scripts")
    sb_path = os.path.join(proj, "storyboard.json")
    if not os.path.exists(sb_path):
        sys.exit(f"Không thấy {sb_path}. Tạo dự án: skills-v2\\_shared\\scripts\\new-project.bat promo-city-montage {a.slug}")
    os.makedirs(out_dir, exist_ok=True)
    # font chữ viết tay cho logo (dự án tạo trước khi có font vẫn chạy được)
    fonts = os.path.join(proj, "assets", "fonts")
    os.makedirs(fonts, exist_ok=True)
    for fn in os.listdir(os.path.join(repo, "skills-v2", "_shared", "fonts")):
        if fn.endswith(".ttf") and not os.path.exists(os.path.join(fonts, fn)):
            shutil.copy2(os.path.join(repo, "skills-v2", "_shared", "fonts", fn), fonts)
    # bảo đảm đủ SFX (whoosh + hit cho nhịp chữ chương)
    sfx_src = os.path.join(repo, "skills-v2", "_shared", "audio")
    for fn in ("sfx_whoosh.wav", "sfx_hit.wav"):
        sp = os.path.join(sfx_src, fn)
        dp = os.path.join(proj, "assets", fn)
        if os.path.exists(sp) and not os.path.exists(dp):
            shutil.copy2(sp, dp)

    run_step([py, eng, "check", proj], label="1. Kiểm tra storyboard.json")
    sb = json.load(open(sb_path, encoding="utf-8-sig"))
    narr = sb.get("narration", True) is not False

    if narr:
        run_step([py, eng, "script", proj], label="2a. Xuất script.json")
        run_step([py, os.path.join(shared, "build_voiceover.py"), proj, os.path.join(proj, "script.json")],
                 label="2b. Sinh giọng đọc VieNeu + timing.json")
    else:
        run_step([py, eng, "timing", proj], label="2. Timing (không lời)")

    prompt_cmd = [py, eng, "prompts", proj]
    if a.footage_dir:
        prompt_cmd += ["--footage-dir", a.footage_dir]
    if a.auto_slice:
        prompt_cmd.append("--auto-slice")
    run_step(prompt_cmd, label="3a. Prompt clip AI")
    prompts = os.path.join(proj, "footage_prompts.txt")
    if os.path.exists(prompts) and not a.no_muse:
        ok = run_step([py, os.path.join(shared, "muse.py"), "batch", prompts, os.path.join(proj, "footage"),
                       "--kind", "video", "--duration", "6", "--size", "16:9", "--concurrency", "3"],
                      label="3b. Tạo clip AI qua Muse (muse2api)", fatal=False)
        if not ok:
            print("  [CẢNH BÁO] Muse lỗi/chưa có tài khoản — shot thiếu clip sẽ dùng ảnh 'photo' hoặc hiện THIẾU HÌNH.")
    foot = [py, eng, "footage", proj]
    if a.footage_dir:
        foot += ["--footage-dir", a.footage_dir]
    if a.auto_slice:
        foot.append("--auto-slice")
    if a.no_stock:
        foot.append("--no-stock")
    if a.no_photo:
        foot.append("--no-photo")
    run_step(foot, label="3c. Gom & chuẩn hóa hình (5 tầng)")

    mix = [py, os.path.join(shared, "mix_audio.py"), proj, "--mood", "upbeat", "--acts", a.acts]
    if not narr:
        tm = json.load(open(os.path.join(proj, "assets", "timing.json"), encoding="utf-8"))
        mix += ["--duration", str(tm["total"])]
    music_file = a.music or sb.get("music")
    if music_file:
        mp = music_file if os.path.isabs(music_file) else os.path.join(proj, music_file)
        mix += ["--music", f"hook={mp}", "--music", f"build={mp}",
                "--music", f"climax={mp}", "--music", f"resolve={mp}"]
    run_step(mix, label="4. Trộn nhạc (-14 LUFS)")

    html_cmd = [py, eng, "html", proj] + (["--style", a.style] if a.style else [])
    run_step(html_cmd, label="5. Biên dịch index.html")
    npx = "npx.cmd" if os.name == "nt" else "npx"
    run_step([npx, "hyperframes", "lint", f"video-projects/{a.slug}"], cwd=kit, label="6. HyperFrames lint")
    if a.no_render:
        print("\n[OK] Xong --no-render. Xem FOOTAGE.md để biết shot nào thiếu hình.")
        return

    run_step([npx, "hyperframes", "render", f"video-projects/{a.slug}", "--output", out_mp4], cwd=kit, label="7. Render MP4")
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out_mp4],
                         capture_output=True, text=True).stdout.strip()
    dur = float(dur) if dur else 30.0
    qa_dir = os.path.join(proj, "assets", "_qa")
    os.makedirs(qa_dir, exist_ok=True)
    for k, frac in enumerate([0.06, 0.35, 0.62, 0.97], 1):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{dur * frac:.2f}", "-i", out_mp4, "-frames:v", "1",
                        "-vf", "scale=960:540", os.path.join(qa_dir, f"q{k}.jpg")], check=False)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(qa_dir, "q%d.jpg"), "-vf", "tile=2x2",
                    os.path.join(out_dir, f"{a.slug}-qa.jpg")], check=False)

    run_step([py, os.path.join(shared, "package_output.py"), proj, "--slug", a.slug], label="8. Đóng gói output/<slug>/")
    for fn in ["FOOTAGE.md", "footage_prompts.txt"]:
        if os.path.exists(os.path.join(proj, fn)):
            shutil.copy2(os.path.join(proj, fn), os.path.join(out_dir, fn))
    run_step([py, os.path.join(shared, "qa_video.py"), out_mp4, "--project", proj], label="9. QA thành phẩm", fatal=False)
    print(f"\n[HOÀN TẤT] {out_mp4}")


if __name__ == "__main__":
    main()
