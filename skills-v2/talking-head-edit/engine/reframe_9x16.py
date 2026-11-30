#!/usr/bin/env python3
"""Tự động cắt khung dọc 9:16 (1080x1920) canh nhân vật vào giữa cho từng cú máy.

Cách dùng:
  python reframe_9x16.py <input-16x9.mp4> <output-9x16.mp4> [--closeup-x 676] [--wide-x 770] [--title-x 656] [--scene-thresh 0.28]

Cơ chế:
  1. Phát hiện tự động các điểm cắt cảnh (shot cuts) bằng ffmpeg scene detection.
  2. Với mỗi cú máy: nếu có OpenCV (cv2) → dò tọa độ khuôn mặt trung tâm (cx);
     nếu không có OpenCV → phân loại theo độ sáng góc trái trên (TITLE < 15, WIDE > 160, CLOSEUP còn lại)
     hoặc dùng file JSON ghi đè (--overrides).
  3. Xuất video 1080x1920, 30fps, keyframe mỗi 30 frame (-g 30) để HyperFrames render nhanh & không giật.
"""
import argparse
import json
import os
import re
import subprocess
import sys


def probe_video(path):
    r = subprocess.run(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height:format=duration",
            "-of", "json", path,
        ],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(r.stdout)
    s = info["streams"][0]
    dur = float(info["format"]["duration"])
    return int(s["width"]), int(s["height"]), dur


def detect_cuts(path, thresh=0.28, min_gap=0.5):
    r = subprocess.run(
        ["ffmpeg", "-i", path, "-vf", f"select='gt(scene,{thresh})',showinfo", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    raw = [0.0] + [round(float(m.group(1)), 2) for m in re.finditer(r"pts_time:([0-9.]+)", r.stderr)]
    cuts = []
    for t in raw:
        if not cuts or t - cuts[-1] > min_gap:
            cuts.append(t)
    return cuts


def detect_face_cx(path, timestamp, width):
    try:
        import cv2
    except ImportError:
        return None
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(timestamp * fps))
    ok, frame = cap.read()
    cap.release()
    if not ok:
        return None
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    faces = cascade.detectMultiScale(gray, 1.1, 4, minSize=(60, 60))
    if len(faces) == 0:
        return None
    fx, fy, fw, fh = max(faces, key=lambda b: b[2] * b[3])
    return int(fx + fw / 2)


def sample_corner_luma(path, timestamp):
    raw = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-ss", str(timestamp), "-i", path,
            "-vframes", "1", "-vf", "crop=400:200:100:50,scale=20:10,format=gray",
            "-f", "rawvideo", "-",
        ],
        capture_output=True,
    ).stdout
    return (sum(raw) / len(raw)) if raw else 50.0


def build_x_expr(shots, default_x):
    """Build nested ffmpeg if(between(t,s,e), x, ...) expression."""
    expr = str(default_x)
    for s, e, x in reversed(shots):
        if x == default_x:
            continue
        expr = f"if(between(t,{s:.2f},{e:.2f}),{x},{expr})"
    return expr


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input_mp4")
    ap.add_argument("output_mp4")
    ap.add_argument("--scene-thresh", type=float, default=0.28)
    ap.add_argument("--closeup-x", type=int, default=None, help="crop_x cho cú cận cảnh (mặc định: giữa khung)")
    ap.add_argument("--wide-x", type=int, default=None, help="crop_x cho cú toàn cảnh (mặc định: +94px so với giữa)")
    ap.add_argument("--title-x", type=int, default=None, help="crop_x cho thẻ chữ nền đen (mặc định: giữa khung)")
    ap.add_argument("--overrides", help="File JSON [[start, end, crop_x], ...] nếu muốn chỉ định tay")
    ap.add_argument("--dry-run", action="store_true", help="Chỉ in bảng phân tích cú máy, chưa encode")
    args = ap.parse_args()

    w, h, dur = probe_video(args.input_mp4)
    crop_w = int(round(h * 9 / 16))
    if crop_w % 2 == 1:
        crop_w += 1
    center_x = max(0, (w - crop_w) // 2)
    closeup_x = args.closeup_x if args.closeup_x is not None else min(w - crop_w, center_x + 20)
    wide_x = args.wide_x if args.wide_x is not None else min(w - crop_w, center_x + 114)
    title_x = args.title_x if args.title_x is not None else center_x

    if args.overrides:
        shots = json.load(open(args.overrides, encoding="utf-8"))
    else:
        cuts = detect_cuts(args.input_mp4, thresh=args.scene_thresh)
        cuts.append(round(dur, 2))
        shots = []
        for i in range(len(cuts) - 1):
            s, e = cuts[i], cuts[i + 1]
            mid = (s + e) / 2.0
            cx = detect_face_cx(args.input_mp4, mid, w)
            if cx is not None:
                x = max(0, min(w - crop_w, cx - crop_w // 2))
                mode = f"FACE(cx={cx})"
            else:
                luma = sample_corner_luma(args.input_mp4, mid)
                if luma < 15:
                    x, mode = title_x, f"TITLE(luma={luma:.0f})"
                elif luma > 160:
                    x, mode = wide_x, f"WIDE(luma={luma:.0f})"
                else:
                    x, mode = closeup_x, f"CLOSEUP(luma={luma:.0f})"
            shots.append([s, e, x])
            print(f"  Shot {i:2d} [{s:6.2f} -> {e:6.2f}] {mode:18s} crop_x={x}")

    x_expr = build_x_expr(shots, closeup_x)
    vf = f"crop=w={crop_w}:h={h}:x='{x_expr}':y=0,scale=1080:1920:flags=lanczos"
    print(f"\nFilter: {vf}")
    if args.dry_run:
        return

    os.makedirs(os.path.dirname(os.path.abspath(args.output_mp4)), exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-i", args.input_mp4,
        "-vf", vf, "-r", "30",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-g", "30", "-keyint_min", "30",
        "-c:a", "copy", "-movflags", "+faststart",
        args.output_mp4,
    ]
    subprocess.run(cmd, check=True)
    print(f"-> Da xuat video doc 9:16: {args.output_mp4}")


if __name__ == "__main__":
    main()
