#!/usr/bin/env python3
"""Chuyển video người nói sang khung 9:16 (1080x1920) hoặc 16:9 (1920x1080), bất kể video gốc quay ngang hay dọc.

Cách dùng:
  python reframe.py <input.mp4> <output.mp4> --target 9:16|16:9 [--fit auto|crop|blur] [--overrides shots.json] [--dry-run]

Tự chọn cách xử lý theo hướng video gốc (đã tính cả metadata xoay của điện thoại):
  ngang -> 9:16 : cắt dọc theo từng cú máy, canh khuôn mặt vào giữa (OpenCV nếu có; không thì phân loại độ sáng).
  dọc   -> 16:9 : mặc định "blur" = người ở giữa, hai bên là chính video đó phóng to làm mờ (không mất đầu/tay).
                  --fit crop = cắt ngang quanh khuôn mặt (cận hơn, mất phần dưới khung).
  cùng hướng    : chỉ chuẩn hóa kích thước, 30 fps, keyframe mỗi 30 frame.

--overrides: JSON [[start, end, pos], ...] với pos = crop_x (cắt dọc) hoặc crop_y (cắt ngang) tính bằng pixel của video gốc.
Xuất H.264 30 fps, -g 30 để HyperFrames seek nhanh; âm thanh giữ nguyên (copy).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile

TARGETS = {"9:16": (1080, 1920), "16:9": (1920, 1080)}
_FACE_WARNED = False


def probe_video(path):
    """Trả (width, height, duration) SAU khi xoay theo metadata (video điện thoại hay lưu 1920x1080 + rotate=90)."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height:stream_tags=rotate:stream_side_data=rotation:format=duration",
         "-of", "json", path],
        capture_output=True, text=True, check=True,
    )
    info = json.loads(r.stdout)
    s = info["streams"][0]
    w, h = int(s["width"]), int(s["height"])
    rot = s.get("tags", {}).get("rotate")
    for sd in s.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = sd["rotation"]
    if rot is not None and abs(int(float(rot))) % 180 == 90:
        w, h = h, w
    return w, h, float(info["format"]["duration"])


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


def detect_face(path, timestamps, tmp_dir):
    """Tâm khuôn mặt lớn nhất (cx, cy), lấy trung vị qua vài khung. Khung lấy bằng ffmpeg nên đã xoay đúng chiều."""
    global _FACE_WARNED
    try:
        import cv2
        # OpenCV 5 bỏ Haar cascade khỏi bản chính: coi như không có OpenCV.
        cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    except (ImportError, AttributeError):
        if not _FACE_WARNED:
            print("  (không dò được mặt: cần pip install \"opencv-python-headless<5\"; dùng phân loại độ sáng)")
            _FACE_WARNED = True
        return None
    hits = []
    for k, t in enumerate(timestamps):
        png = os.path.join(tmp_dir, f"f{k}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", path, "-vframes", "1", png],
                       capture_output=True)
        frame = cv2.imread(png)
        if frame is None:
            continue
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = cascade.detectMultiScale(gray, 1.1, 4, minSize=(60, 60))
        if len(faces):
            fx, fy, fw, fh = max(faces, key=lambda b: b[2] * b[3])
            hits.append((fx + fw / 2, fy + fh / 2))
    if not hits:
        return None
    xs = sorted(p[0] for p in hits)
    ys = sorted(p[1] for p in hits)
    return int(xs[len(xs) // 2]), int(ys[len(ys) // 2])


def sample_corner_luma(path, timestamp, w, h):
    cw, ch = max(20, w * 400 // 1920), max(10, h * 200 // 1080)
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(timestamp), "-i", path, "-vframes", "1",
         "-vf", f"crop={cw}:{ch}:{w * 100 // 1920}:{h * 50 // 1080},scale=20:10,format=gray",
         "-f", "rawvideo", "-"],
        capture_output=True,
    ).stdout
    return (sum(raw) / len(raw)) if raw else 50.0


def build_pos_expr(shots, default_pos):
    """Biểu thức ffmpeg if(between(t,s,e), pos, ...) lồng nhau."""
    expr = str(default_pos)
    for s, e, p in reversed(shots):
        if p == default_pos:
            continue
        expr = f"if(between(t,{s:.2f},{e:.2f}),{p},{expr})"
    return expr


def even(n):
    n = int(round(n))
    return n + 1 if n % 2 else n


def plan_crop_shots(args, w, h, axis, crop_len):
    """Chọn vị trí cắt cho từng cú máy. axis='x' cắt dọc từ video ngang, 'y' cắt ngang từ video dọc."""
    span = (w if axis == "x" else h) - crop_len
    center = max(0, span // 2)
    if axis == "x":
        closeup = args.closeup_x if args.closeup_x is not None else min(span, center + 20 * w // 1920)
        wide = args.wide_x if args.wide_x is not None else min(span, center + 114 * w // 1920)
        title = args.title_x if args.title_x is not None else center
        default = closeup
    else:
        # Không thấy mặt: giữ phần trên khung (đầu + vai) thay vì giữa người.
        default = int(span * 0.3)

    if args.overrides:
        with open(args.overrides, encoding="utf-8") as f:
            return json.load(f), default

    cuts = detect_cuts(args.input_mp4, thresh=args.scene_thresh)
    cuts.append(round(args._dur, 2))
    shots = []
    tmp_dir = tempfile.mkdtemp(prefix="reframe_")
    try:
        for i in range(len(cuts) - 1):
            s, e = cuts[i], cuts[i + 1]
            probes = [s + (e - s) * f for f in (0.25, 0.5, 0.75)] if e - s > 1.5 else [(s + e) / 2]
            face = detect_face(args.input_mp4, probes, tmp_dir)
            if face is not None:
                if axis == "x":
                    p = face[0] - crop_len // 2
                else:
                    p = face[1] - int(crop_len * 0.38)  # mắt ở ~1/3 trên khung
                p = max(0, min(span, int(p)))
                mode = f"FACE({face[0]},{face[1]})"
            elif axis == "x":
                luma = sample_corner_luma(args.input_mp4, (s + e) / 2, w, h)
                if luma < 15:
                    p, mode = title, f"TITLE(luma={luma:.0f})"
                elif luma > 160:
                    p, mode = wide, f"WIDE(luma={luma:.0f})"
                else:
                    p, mode = closeup, f"CLOSEUP(luma={luma:.0f})"
            else:
                p, mode = default, "NO-FACE(top)"
            shots.append([s, e, p])
            print(f"  Shot {i:2d} [{s:6.2f} -> {e:6.2f}] {mode:20s} crop_{axis}={p}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return shots, default


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input_mp4")
    ap.add_argument("output_mp4")
    ap.add_argument("--target", choices=list(TARGETS), required=True, help="Khung xuất: 9:16 (dọc) hoặc 16:9 (ngang)")
    ap.add_argument("--fit", choices=["auto", "crop", "blur"], default="auto",
                    help="auto: ngang->dọc thì crop, dọc->ngang thì blur. blur: giữ trọn khung + nền mờ")
    ap.add_argument("--scene-thresh", type=float, default=0.28)
    ap.add_argument("--closeup-x", type=int, default=None, help="(ngang->dọc) crop_x cú cận cảnh khi không dò được mặt")
    ap.add_argument("--wide-x", type=int, default=None, help="(ngang->dọc) crop_x cú toàn cảnh")
    ap.add_argument("--title-x", type=int, default=None, help="(ngang->dọc) crop_x thẻ chữ nền đen")
    ap.add_argument("--overrides", help="File JSON [[start, end, pos], ...] chỉ định tay vị trí cắt")
    ap.add_argument("--dry-run", action="store_true", help="Chỉ in phân tích và filter, chưa encode")
    args = ap.parse_args(argv)

    W, H = TARGETS[args.target]
    w, h, dur = probe_video(args.input_mp4)
    args._dur = dur
    src_ar, dst_ar = w / h, W / H
    print(f"Nguồn {w}x{h} ({'dọc' if h > w else 'ngang'}) -> {args.target} {W}x{H}")

    fit = args.fit
    if fit == "auto":
        if abs(src_ar - dst_ar) / dst_ar < 0.03:
            fit = "scale"
        elif src_ar < 1 < dst_ar:
            fit = "blur"
        else:
            fit = "crop"

    if fit == "scale" or (fit == "crop" and abs(src_ar - dst_ar) / dst_ar < 0.03):
        graph = f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1[v]"
        mode_desc = "chuẩn hóa kích thước"
    elif fit == "blur":
        # Nền: thu nhỏ -> blur -> phóng to (nhanh hơn boxblur ở độ phân giải đầy đủ).
        graph = (
            f"[0:v]split[a][b];"
            f"[a]scale={W // 8}:{H // 8}:force_original_aspect_ratio=increase,crop={W // 8}:{H // 8},"
            f"boxblur=6:2,scale={W}:{H},eq=brightness=-0.10:saturation=0.85[bg];"
            f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[v]"
        )
        mode_desc = "giữ trọn khung + nền mờ"
    else:
        if src_ar > dst_ar:
            axis, crop_len = "x", min(w, even(h * dst_ar))
            crop = f"crop=w={crop_len}:h={h}:x='{{expr}}':y=0"
        else:
            axis, crop_len = "y", min(h, even(w / dst_ar))
            crop = f"crop=w={w}:h={crop_len}:x=0:y='{{expr}}'"
        shots, default = plan_crop_shots(args, w, h, axis, crop_len)
        crop = crop.replace("{expr}", build_pos_expr(shots, default))
        graph = f"[0:v]{crop},scale={W}:{H}:flags=lanczos,setsar=1[v]"
        mode_desc = f"cắt theo từng cú máy (trục {axis})"

    print(f"Chế độ: {mode_desc}\nFilter: {graph}")
    if args.dry_run:
        return

    os.makedirs(os.path.dirname(os.path.abspath(args.output_mp4)), exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-i", args.input_mp4,
        "-filter_complex", graph, "-map", "[v]", "-map", "0:a?",
        "-r", "30", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-g", "30", "-keyint_min", "30",
        "-c:a", "copy", "-movflags", "+faststart",
        args.output_mp4,
    ]
    subprocess.run(cmd, check=True)
    print(f"-> Đã xuất {args.target} {W}x{H}: {args.output_mp4}")


if __name__ == "__main__":
    main()
