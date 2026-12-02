#!/usr/bin/env python3
"""Đồng bộ ảnh & video người dùng vừa chép đè từ thư mục output/<slug>/assets/ vào dự án,
tự động chuẩn hóa kích thước, CROP ĐÚNG TỈ LỆ (không làm méo) và CẮT/LẶP ĐÚNG ĐỘ DÀI SLOT.

Được gọi tự động bởi `rerender.bat` trong `<ROOT>/output/<slug>/`.
  python sync_assets.py <thư-mục-bundle-output> <thư-mục-dự-án>
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys


def ffprobe_info(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
         "-of", "json", path],
        capture_output=True, text=True
    )
    if r.returncode != 0:
        return {}
    try:
        data = json.loads(r.stdout)
    except Exception:
        return {}
    dur = float(data.get("format", {}).get("duration", 0) or 0)
    has_audio = any(s.get("codec_type") == "audio" for s in data.get("streams", []))
    vstream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    return {
        "duration": dur,
        "width": int(vstream.get("width", 0) or 0),
        "height": int(vstream.get("height", 0) or 0),
        "has_audio": has_audio,
    }


def detect_project_dims(proj):
    idx = os.path.join(proj, "index.html")
    if os.path.isfile(idx):
        txt = open(idx, encoding="utf-8", errors="ignore").read()
        wm = re.search(r'data-width="(\d+)"', txt)
        hm = re.search(r'data-height="(\d+)"', txt)
        if wm and hm:
            return int(wm.group(1)), int(hm.group(1))
    return 1920, 1080


def load_video_slot_durations(proj):
    """Đọc độ dài slot mục tiêu (giây) của từng clip từ broll_plan.json và index.html."""
    durs = {}
    bp = os.path.join(proj, "assets", "broll_plan.json")
    if os.path.isfile(bp):
        try:
            plan = json.load(open(bp, encoding="utf-8"))
            for s in plan.get("slots", []):
                fn = os.path.basename(s.get("file", f"{s['n']:02d}.mp4"))
                durs[fn] = float(s["duration"])
        except Exception:
            pass
    idx = os.path.join(proj, "index.html")
    if os.path.isfile(idx):
        txt = open(idx, encoding="utf-8", errors="ignore").read()
        for m in re.finditer(r'<video[^>]*src="([^"]+)"[^>]*data-duration="([\d.]+)"', txt):
            durs[os.path.basename(m.group(1))] = float(m.group(2))
        for m in re.finditer(r'<video[^>]*data-duration="([\d.]+)"[^>]*src="([^"]+)"', txt):
            durs[os.path.basename(m.group(2))] = float(m.group(1))
    return durs


def sync_video(src, dst, target_w, target_h, target_dur=None, extract_wav=True):
    """Chuẩn hóa video: crop giữa đúng tỉ lệ (không méo), cắt/lặp khớp độ dài slot, keyframe dày 30fps."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    info = ffprobe_info(src)
    src_dur = info.get("duration", 0)
    use_dur = target_dur if (target_dur and target_dur > 0.2) else src_dur
    vf = f"scale={target_w}:{target_h}:force_original_aspect_ratio=increase,crop={target_w}:{target_h},setsar=1,fps=30"

    cmd = ["ffmpeg", "-v", "error", "-y"]
    if target_dur and src_dur > 0 and src_dur + 0.05 < target_dur:
        # Video người dùng ngắn hơn slot -> tự lặp mượt để đủ độ dài, không bị đen khung
        cmd += ["-stream_loop", "-1"]
    cmd += ["-i", src]
    if use_dur and use_dur > 0:
        cmd += ["-t", f"{use_dur:.3f}"]
    cmd += ["-an", "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            "-g", "30", "-keyint_min", "30", "-movflags", "+faststart", dst]
    subprocess.run(cmd, check=True)

    # Tách âm thanh SFX riêng (.wav) nếu video có tiếng (fade in/out mượt)
    if extract_wav and info.get("has_audio") and use_dur and use_dur > 0.3:
        wav_dst = os.path.splitext(dst)[0] + ".wav"
        fo = max(0.0, use_dur - 0.35)
        acmd = ["ffmpeg", "-v", "error", "-y"]
        if target_dur and src_dur > 0 and src_dur + 0.05 < target_dur:
            acmd += ["-stream_loop", "-1"]
        acmd += ["-i", src, "-vn", "-t", f"{use_dur:.3f}",
                 "-af", f"afade=t=in:d=0.2,afade=t=out:st={fo:.2f}:d=0.35",
                 "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", wav_dst]
        subprocess.run(acmd, check=True)

    note_dur = f"{src_dur:.1f}s -> {use_dur:.1f}s" if (target_dur and abs(src_dur - use_dur) > 0.1) else f"{use_dur:.1f}s"
    print(f"  [VIDEO] {os.path.basename(src)}: {info.get('width',0)}x{info.get('height',0)} -> {target_w}x{target_h} crop chuẩn ({note_dur})")


def sync_image(src, dst, max_dim=1920):
    """Chuẩn hóa ảnh người dùng chép đè: giữ đúng tỉ lệ gốc (không méo), tối ưu độ phân giải <= 1920px."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    ext = os.path.splitext(dst)[1].lower()
    if ext in (".svg", ".png"):
        if ext == ".svg":
            shutil.copy2(src, dst)
            print(f"  [IMG]   {os.path.basename(src)}: copy SVG")
            return
        # Preserve alpha channel for PNG cutouts/stickers
        vf = f"scale='min({max_dim},iw)':'min({max_dim},ih)':force_original_aspect_ratio=decrease"
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", vf, "-frames:v", "1", dst]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            shutil.copy2(src, dst)
        print(f"  [IMG]   {os.path.basename(src)}: đã đồng bộ PNG (giữ nền trong suốt)")
        return
    # Scale giảm nếu ảnh quá lớn (>1920px), giữ nguyên tỉ lệ tự nhiên (object-fit:cover trong HTML sẽ crop giữa không méo)
    vf = f"scale='min({max_dim},iw)':'min({max_dim},ih)':force_original_aspect_ratio=decrease"
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", vf, "-frames:v", "1"]
    if ext in (".jpg", ".jpeg"):
        cmd += ["-q:v", "2"]
    cmd.append(dst)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        shutil.copy2(src, dst)
    print(f"  [IMG]   {os.path.basename(src)}: đã đồng bộ & chuẩn hóa tỉ lệ")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bundle", help="Thư mục output/<slug> chứa assets/ người dùng chỉnh sửa")
    ap.add_argument("project", help="Thư mục dự án trong herk-edit-kit/video-projects/<slug>")
    ap.add_argument("--force", action="store_true", help="Xử lý lại toàn bộ file dù không đổi ngày giờ")
    a = ap.parse_args()

    bundle = os.path.abspath(a.bundle)
    proj = os.path.abspath(a.project)
    w, h = detect_project_dims(proj)
    slot_durs = load_video_slot_durations(proj)

    changed = 0
    # 1. Đồng bộ & chuẩn hóa ảnh (assets/img)
    b_img = os.path.join(bundle, "assets", "img")
    p_img = os.path.join(proj, "assets", "img")
    if os.path.isdir(b_img):
        for fn in sorted(os.listdir(b_img)):
            sp = os.path.join(b_img, fn)
            dp = os.path.join(p_img, fn)
            if not os.path.isfile(sp):
                continue
            if a.force or (not os.path.exists(dp)) or (os.path.getmtime(sp) > os.path.getmtime(dp) + 0.5) or (os.path.getsize(sp) != os.path.getsize(dp)):
                sync_image(sp, dp)
                changed += 1

    # 2. Đồng bộ & tự crop/cắt độ dài video (assets/broll và assets/video)
    for sub in ("broll", "video"):
        b_vid = os.path.join(bundle, "assets", sub)
        p_vid = os.path.join(proj, "assets", sub)
        if not os.path.isdir(b_vid):
            continue
        for fn in sorted(os.listdir(b_vid)):
            if not fn.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
                continue
            sp = os.path.join(b_vid, fn)
            dp = os.path.join(p_vid, os.path.splitext(fn)[0] + ".mp4")
            if not os.path.isfile(sp):
                continue
            if a.force or (not os.path.exists(dp)) or (os.path.getmtime(sp) > os.path.getmtime(dp) + 0.5) or (os.path.getsize(sp) != os.path.getsize(dp)):
                tdur = slot_durs.get(os.path.basename(dp)) or slot_durs.get(fn)
                sync_video(sp, dp, w, h, target_dur=tdur, extract_wav=(sub == "broll"))
                changed += 1

    if changed == 0:
        print("Không có file ảnh/video nào mới thay đổi (giữ nguyên tài nguyên hiện tại).")
    else:
        print(f"Đã đồng bộ & chuẩn hóa {changed} file ảnh/video vào dự án ({w}x{h}, không méo hình).")


if __name__ == "__main__":
    main()
