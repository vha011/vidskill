#!/usr/bin/env python3
"""Stickman Stage Pan — 9:16 single-stage whip-pan stickman comedy renderer & QA checker.

CLI:
  python3 stagepan_engine.py check  <storyboard.json>
  python3 stagepan_engine.py stills <storyboard.json> [--out qa_contact_sheet.jpg]
  python3 stagepan_engine.py full   <storyboard.json> [--out output.mp4] [--voice voice.wav] [--fps 24]
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
SHARED_FONTS = SKILL_DIR.parent / "_shared" / "fonts"

sys.path.insert(0, str(SCRIPT_DIR))
from stagepan_style import PALETTES, apply_plan_to_storyboard, plan_style
from stagepan_stage import (
    STAGE_H, STAGE_W, build_wide_stage, draw_emoji_badge,
    draw_stage_stickman, hex_rgb,
)
from sound_bed import build_sound_bed

OUT_W, OUT_H = 1080, 1920


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for p in [
        SHARED_FONTS / name,
        SHARED_FONTS / "BeVietnamPro-Bold.ttf",
        SHARED_FONTS / "BeVietnamPro-ExtraBold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]:
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except OSError:
                continue
    return ImageFont.load_default()


def ease_in_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2


def ease_out_back(x: float) -> float:
    x = max(0.0, min(1.0, x))
    c1 = 1.4
    c3 = c1 + 1
    return 1 + c3 * ((x - 1) ** 3) + c1 * ((x - 1) ** 2)


def ensure_planned(sb: dict) -> dict:
    if "style_plan" not in sb:
        plan = plan_style(sb, [], seed=sb.get("seed", 42))
        return apply_plan_to_storyboard(sb, plan)
    return sb


def build_timeline(sb: dict) -> tuple[list[dict], float]:
    beats = sb.get("beats", [])
    out, t = [], 0.0
    for i, b in enumerate(beats):
        dur = float(b.get("duration", 2.4))
        rec = dict(b)
        rec["index"] = i
        rec["t0"] = t
        rec["t1"] = t + dur
        rec["duration"] = dur
        out.append(rec)
        t += dur
    return out, t


def target_camera(beat: dict, anchors: dict, cam_style: str, beat_idx: int, n_beats: int, flip: bool) -> tuple[float, float, float]:
    """Return stage-space (cx, cy, zoom) target for left / right / both / empty_right."""
    focus = beat.get("focus", "left")
    if flip:
        focus = {"left": "right", "right": "left"}.get(focus, focus)

    lx, rx, mid_x = float(anchors["left_x"]), float(anchors["right_x"]), float(anchors["center_x"])
    if focus == "left":
        cx = lx + 95
    elif focus == "right":
        cx = rx - 95
    else:
        cx = mid_x

    cy = STAGE_H * 0.50
    zoom = 1.0
    if focus == "both":
        zoom = 0.68
    elif cam_style == "classic_1v1_pan":
        zoom = 1.00
    elif cam_style == "tight_closeup_pan":
        zoom = 1.24
        cy = STAGE_H * 0.45
    elif cam_style == "two_shot_opening":
        zoom = 0.68 if beat_idx == 0 else 1.04
        if beat_idx == 0:
            cx = mid_x
    elif cam_style == "over_table_low":
        zoom = 1.12
        cy = STAGE_H * 0.53
    elif cam_style == "off_center_comedy":
        zoom = 1.04
        cx += 110 if focus == "left" else -110
    elif cam_style == "escalating_zoom_in":
        zoom = 0.96 + 0.30 * (beat_idx / max(1, n_beats - 1))
        cy = STAGE_H * (0.50 - 0.05 * (beat_idx / max(1, n_beats - 1)))
    elif cam_style == "wide_to_tight_punch":
        zoom = 1.26 if beat.get("punchline") else 0.92
        if beat.get("punchline"):
            cy = STAGE_H * 0.44
    elif cam_style == "deadpan_wide_hold":
        zoom = 0.72
        cx = mid_x
    return cx, cy, zoom


def draw_meme_header(img: Image.Image, text: str, emoji: str, style: str, pal: dict) -> tuple[int, int, int, int]:
    """Draw Video-3 signature rough paint-brush meme banner (or one of 5 other header styles)."""
    if not text:
        return (0, 0, 0, 0)
    draw = ImageDraw.Draw(img)
    font_size = 56
    font = load_font("BeVietnamPro-Bold.ttf", font_size)
    while font_size > 30:
        if draw.textbbox((0, 0), text, font=font)[2] <= OUT_W - 180:
            break
        font_size -= 2
        font = load_font("BeVietnamPro-Bold.ttf", font_size)
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 66, 36
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    x0 = (OUT_W - bw) // 2
    y0 = 230
    x1, y1 = x0 + bw, y0 + bh
    bg = hex_rgb(pal["banner_bg"])
    fg = hex_rgb(pal["banner_fg"])
    ink = hex_rgb(pal["ink"])
    acc = hex_rgb(pal["accent"])

    if style == "brush_black":
        # Organic jagged horizontal paint-brush stroke (Video 3 exact signature!)
        poly = []
        steps = 22
        for i in range(steps + 1):
            fx = x0 - 24 + (bw + 48) * (i / steps)
            jit = math.sin(i * 2.7) * 9 + math.cos(i * 5.3) * 5
            poly.append((fx, y0 + jit))
        # Jagged right brush bristles
        poly.extend([(x1 + 42, y0 + bh * 0.25), (x1 + 12, y0 + bh * 0.45), (x1 + 48, y0 + bh * 0.68), (x1 + 18, y1)])
        for i in range(steps, -1, -1):
            fx = x0 - 24 + (bw + 48) * (i / steps)
            jit = math.cos(i * 3.1) * 9 + math.sin(i * 4.7) * 5
            poly.append((fx, y1 + jit))
        # Jagged left brush bristles
        poly.extend([(x0 - 44, y0 + bh * 0.70), (x0 - 14, y0 + bh * 0.48), (x0 - 40, y0 + bh * 0.24)])
        draw.polygon(poly, fill=bg)
        # Extra lower swipe under emoji
        draw.rounded_rectangle([x0 + 40, y1 - 8, x1 - 40, y1 + 36], radius=16, fill=bg)
    elif style == "torn_paper":
        poly = [(x0, y0), (x1, y0 - 4), (x1 + 12, y1 + 4), (x0 - 10, y1 + 8)]
        draw.polygon(poly, fill=(250, 246, 236), outline=ink)
        draw.line(poly + [poly[0]], fill=ink, width=5)
        fg = ink
    elif style == "chalk_ribbon":
        draw.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=(36, 44, 42), outline=(242, 238, 224), width=5)
    elif style == "sticker_tape":
        draw.rectangle([x0 + 6, y0 + 8, x1 + 6, y1 + 8], fill=ink)
        draw.rectangle([x0, y0, x1, y1], fill=acc, outline=ink, width=5)
        fg = ink
    elif style == "bold_pill":
        draw.rounded_rectangle([x0, y0, x1, y1], radius=48, fill=bg, outline=acc, width=5)
    else:  # handwritten_strip
        draw.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(252, 250, 246), outline=ink, width=4)
        fg = ink

    tx = (OUT_W - tw) // 2
    ty = y0 + (bh - th) // 2 - bb[1]
    draw.text((tx, ty), text, font=font, fill=fg)
    if emoji:
        draw_emoji_badge(draw, OUT_W / 2, y1 + 18, 36, kind=emoji, ink=ink)
    return (x0, y0, x1, y1 + (56 if emoji else 0))


def _wrap_words(words: list[str], font, draw, max_w: int) -> list[list[tuple[int, str]]]:
    lines, cur, cur_text = [], [], ""
    for idx, w in enumerate(words):
        cand = (cur_text + " " + w).strip()
        bw = draw.textbbox((0, 0), cand, font=font)[2]
        if cur and bw > max_w:
            lines.append(cur)
            cur, cur_text = [(idx, w)], w
        else:
            cur.append((idx, w))
            cur_text = cand
    if cur:
        lines.append(cur)
    return lines


def draw_karaoke_subtitle(img: Image.Image, text: str, local_t: float, duration: float, pal: dict) -> tuple[int, int, int, int]:
    """Match stickman-split-comedy karaoke caption: uppercase 4-word chunks, active-word highlight, bold drop shadow."""
    if not text.strip():
        return (0, 0, 0, 0)
    draw = ImageDraw.Draw(img)
    words = text.upper().split()
    if not words:
        return (0, 0, 0, 0)
    chunk_size = 4
    chunks = [words[i:i + chunk_size] for i in range(0, len(words), chunk_size)]
    prog = max(0.0, min(0.999, local_t / max(0.05, duration)))
    global_idx = int(prog * len(words))
    chunk_idx = min(len(chunks) - 1, global_idx // chunk_size)
    chunk_words = chunks[chunk_idx]
    active_in_chunk = global_idx - chunk_idx * chunk_size

    font = load_font("BeVietnamPro-ExtraBold.ttf", 54)
    max_w = OUT_W - 140
    lines = _wrap_words(chunk_words, font, draw, max_w)
    if len(lines) > 2:
        font = load_font("BeVietnamPro-ExtraBold.ttf", 44)
        lines = _wrap_words(chunk_words, font, draw, max_w)

    hi_col = hex_rgb(pal.get("sub_hi") or pal["accent"])
    line_h = 68
    total_h = len(lines) * line_h
    base_y = int(OUT_H * 0.74) - total_h // 2
    min_x, max_x, min_y, max_y = OUT_W, 0, OUT_H, 0
    for li, line in enumerate(lines):
        full_str = " ".join(w for _, w in line)
        fb = draw.textbbox((0, 0), full_str, font=font)
        lw = fb[2] - fb[0]
        x = (OUT_W - lw) // 2
        y = base_y + li * line_h
        min_x, max_x = min(min_x, x), max(max_x, x + lw)
        min_y, max_y = min(min_y, y), max(max_y, y + line_h)
        for wi, w in line:
            token = w + " "
            fill = hi_col if wi == active_in_chunk else (255, 255, 255)
            draw.text((x + 3, y + 6), w, font=font, fill=(0, 0, 0), stroke_width=8, stroke_fill=(0, 0, 0))
            draw.text((x, y), w, font=font, fill=fill, stroke_width=7, stroke_fill=(14, 12, 12))
            x += int(draw.textlength(token, font=font))
    return (min_x, min_y, max_x, max_y)


def init_assets(sb: dict) -> dict:
    plan = sb["style_plan"]
    pal = PALETTES[plan["palette"]]
    stage, anchors = build_wide_stage(plan["venue"], pal, plan["window_view"], plan["wall_finish"], plan["table_prop"])
    return {"stage": stage, "anchors": anchors}


def render_frame_at(sb: dict, timeline: list[dict], t: float, assets: dict) -> tuple[Image.Image, dict]:
    plan = sb["style_plan"]
    pal = PALETTES[plan["palette"]]
    anchors = assets["anchors"]
    flip = bool(plan.get("flip_stage", False))

    beat = timeline[-1]
    for b in timeline:
        if b["t0"] <= t < b["t1"]:
            beat = b
            break
    local_t = max(0.0, t - beat["t0"])
    local_u = local_t / max(0.05, beat["duration"])

    # Track whether either character already walked out in an earlier beat
    left_gone = any(b.get("left_action") in ("walk_out_left", "walk_out_right") and b["index"] < beat["index"] for b in timeline)
    right_gone = any(b.get("right_action") in ("walk_out_left", "walk_out_right") and b["index"] < beat["index"] for b in timeline)

    canvas = assets["stage"].copy()
    draw = ImageDraw.Draw(canvas)

    chars = sb.get("characters", {})
    c_left = dict(chars.get("left", {"hair": "bun"}))
    c_right = dict(chars.get("right", {"hair": "none"}))
    c_left.setdefault("outfit_color", plan["left_outfit_color"])
    c_right.setdefault("outfit_color", plan["right_outfit_color"])

    speaker = beat.get("speaker", "left")
    blink = (int(t * 2.8) % 10 == 0) and ((t * 2.8) % 1.0 < 0.14)

    if not left_gone:
        draw_stage_stickman(
            draw, anchors["left_x"], anchors["seat_y"], facing=1,
            char_cfg=c_left, pal=pal,
            emotion=beat.get("left_emotion", "neutral"),
            action=beat.get("left_action", "sit_talk"),
            action_u=local_u,
            talking_phase=(local_t + 0.2) if speaker == "left" else 0.0,
            blinking=blink,
            hand_prop=beat.get("left_prop") or plan["left_prop"],
        )

    if not right_gone:
        draw_stage_stickman(
            draw, anchors["right_x"], anchors["seat_y"], facing=-1,
            char_cfg=c_right, pal=pal,
            emotion=beat.get("right_emotion", "neutral"),
            action=beat.get("right_action", "sit_talk"),
            action_u=local_u,
            talking_phase=(local_t + 0.4) if speaker == "right" else 0.0,
            blinking=blink and (beat["index"] % 2 == 1),
            hand_prop=beat.get("right_prop") or plan["right_prop"],
        )

    if flip:
        canvas = canvas.transpose(Image.FLIP_LEFT_RIGHT)

    # Compute camera viewport position & horizontal whip-pan transition!
    cam_style = plan["camera_style"]
    tr_style = plan["transition"]
    cx, cy, zoom = target_camera(beat, anchors, cam_style, beat["index"], len(timeline), flip)

    tr_durs = {
        "whip_pan_blur": 0.28, "smooth_glide": 0.55, "snappy_overshoot": 0.34,
        "cut_reaction": 0.01, "zoom_out_pan_in": 0.52, "pendulum_drift": 0.62,
        "push_punch": 0.30, "dramatic_crawl": 0.85,
    }
    tr_dur = tr_durs.get(tr_style, 0.30)
    blur_px = 0
    if beat["index"] > 0 and local_t < tr_dur and tr_style != "cut_reaction":
        prev_b = timeline[beat["index"] - 1]
        pcx, pcy, pzoom = target_camera(prev_b, anchors, cam_style, prev_b["index"], len(timeline), flip)
        u_raw = local_t / tr_dur
        if tr_style == "snappy_overshoot":
            u = ease_out_back(u_raw)
        else:
            u = ease_in_out_cubic(u_raw)
        cx = pcx + (cx - pcx) * u
        cy = pcy + (cy - pcy) * u
        zoom = pzoom + (zoom - pzoom) * max(0.0, min(1.0, u))
        if tr_style == "zoom_out_pan_in":
            zoom *= 1.0 - 0.24 * math.sin(math.pi * u_raw)
        elif tr_style == "whip_pan_blur" and abs(cx - pcx) > 40:
            blur_px = int(12 * math.sin(math.pi * u_raw))
        elif tr_style == "push_punch":
            zoom *= 1.0 + 0.14 * math.sin(math.pi * u_raw)
    elif tr_style == "pendulum_drift":
        cx += math.sin(local_u * math.pi * 2) * 28

    # Strictly preserve 9:16 aspect ratio so characters never stretch or squish
    inv_z = min(STAGE_W / float(OUT_W), STAGE_H / float(OUT_H), 1.0 / max(0.45, zoom))
    vw = int(OUT_W * inv_z)
    vh = int(OUT_H * inv_z)
    x0 = max(0, min(STAGE_W - vw, int(cx - vw / 2)))
    y0 = max(0, min(STAGE_H - vh, int(cy - vh / 2)))
    frame = canvas.crop((x0, y0, x0 + vw, y0 + vh)).resize((OUT_W, OUT_H), Image.LANCZOS)
    if blur_px >= 2:
        frame = frame.filter(ImageFilter.BoxBlur(blur_px))

    header_box = draw_meme_header(
        frame, sb.get("header_text", ""), sb.get("header_emoji", "laugh"),
        plan["header_style"], pal,
    )
    sub_box = (0, 0, 0, 0)
    if sb.get("show_subtitles", True) and beat.get("text"):
        sub_box = draw_karaoke_subtitle(frame, beat["text"], local_t, beat["duration"], pal)
    return frame, {"header_box": header_box, "sub_box": sub_box, "beat_index": beat["index"]}


def check_storyboard(sb: dict) -> list[str]:
    sb = ensure_planned(sb)
    timeline, _ = build_timeline(sb)
    assets = init_assets(sb)
    errs = []
    for b in timeline:
        _, meta = render_frame_at(sb, timeline, b["t0"] + b["duration"] * 0.5, assets)
        hx0, hy0, hx1, hy1 = meta["header_box"]
        sx0, sy0, sx1, sy1 = meta["sub_box"]
        if hx1 > hx0 and (hx0 < 24 or hx1 > OUT_W - 24 or hy0 < 60):
            errs.append(f"beat {b['index']}: header out of safe zone {meta['header_box']}")
        if sx1 > sx0 and (sx0 < 36 or sx1 > OUT_W - 36 or sy1 > OUT_H - 180):
            errs.append(f"beat {b['index']}: subtitle out of safe zone {meta['sub_box']}")
        if hx1 > hx0 and sx1 > sx0 and hy1 >= sy0:
            errs.append(f"beat {b['index']}: header overlaps subtitle")
    return errs


def cmd_check(args):
    sb = json.loads(Path(args.storyboard).read_text(encoding="utf-8"))
    errs = check_storyboard(sb)
    if errs:
        for e in errs:
            print("ERROR:", e)
        sys.exit(1)
    print("frame check: OK")


def cmd_stills(args):
    sb_path = Path(args.storyboard)
    sb = ensure_planned(json.loads(sb_path.read_text(encoding="utf-8")))
    timeline, total_dur = build_timeline(sb)
    assets = init_assets(sb)
    errs = check_storyboard(sb)

    # Sample beats + mid-pan frame to inspect horizontal pan motion!
    sample_times = [b["t0"] + b["duration"] * 0.55 for b in timeline]
    if len(timeline) >= 2:
        sample_times.insert(1, timeline[1]["t0"] + 0.14)
    if len(sample_times) > 8:
        step = len(sample_times) / 8.0
        sample_times = [sample_times[int(i * step)] for i in range(8)]

    tw, th = 360, 640
    cols = min(4, max(1, len(sample_times)))
    rows = math.ceil(len(sample_times) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (20, 18, 18))
    for i, ts in enumerate(sample_times):
        fr, _ = render_frame_at(sb, timeline, ts, assets)
        sheet.paste(fr.resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * th))

    out = Path(args.out) if args.out else sb_path.parent / "qa_contact_sheet.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=92)
    print(f"Saved contact sheet ({len(sample_times)} frames, {total_dur:.1f}s) -> {out}")
    if errs:
        for e in errs:
            print("ERROR:", e)
        sys.exit(1)
    print("frame check: OK")


def _apply_timing(sb: dict, sb_path: Path, key: str) -> dict:
    """Khớp duration từng shot/beat theo timing.json thật của bản thu
    (assets/timing.json cạnh storyboard) khi số câu khớp 1-1. Bản soạn chỉ
    ước lượng duration — không khớp theo tiếng thật thì hình/lời lệch dần
    và ffmpeg -shortest cắt mất phần lời cuối."""
    try:
        timing = json.loads((sb_path.parent / "assets" / "timing.json").read_text(encoding="utf-8"))
        starts = [float(s["start"]) for s in timing["sentences"]]
        total = float(timing["total"])
    except Exception:
        return sb
    units = sb.get(key) or []
    if not units or len(units) != len(starts):
        return sb
    edges = [0.0] + starts[1:] + [total]
    for i, u in enumerate(units):
        u["duration"] = max(0.5, round(edges[i + 1] - edges[i], 3))
    return sb


def cmd_full(args):
    sb_path = Path(args.storyboard)
    sb = ensure_planned(json.loads(sb_path.read_text(encoding="utf-8")))
    sb = _apply_timing(sb, sb_path, "beats")
    errs = check_storyboard(sb)
    if errs:
        for e in errs:
            print("ERROR:", e)
        sys.exit(1)

    timeline, total_dur = build_timeline(sb)
    assets = init_assets(sb)
    fps = args.fps
    n_frames = max(1, int(math.ceil(total_dur * fps)))
    out_mp4 = Path(args.out) if args.out else sb_path.parent / f"{sb.get('slug', 'output')}.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    pan_events = []
    for b in timeline:
        if b["index"] > 0:
            ev = "walk_out" if (b.get("right_action", "").startswith("walk_out") or b.get("left_action", "").startswith("walk_out")) else "pan"
            pan_events.append((b["t0"], ev))

    with tempfile.TemporaryDirectory() as tmp:
        bed_wav = Path(tmp) / "bed.wav"
        build_sound_bed(total_dur, pan_events, bed_wav, seed=sb["style_plan"]["seed"])
        audio_inputs = ["-i", str(bed_wav)]
        audio_map = ["-map", "0:v:0", "-map", "1:a:0"]
        if args.voice and Path(args.voice).exists():
            audio_inputs = ["-i", str(args.voice), "-i", str(bed_wav)]
            audio_map = [
                "-filter_complex", "[1:a]volume=1.0[v];[2:a]volume=0.22[b];[v][b]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
                "-map", "0:v:0", "-map", "[a]",
            ]
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{OUT_W}x{OUT_H}", "-r", str(fps), "-i", "-",
            *audio_inputs, *audio_map,
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        for fi in range(n_frames):
            fr, _ = render_frame_at(sb, timeline, fi / float(fps), assets)
            proc.stdin.write(fr.tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg render failed")
    print(f"Rendered {n_frames} frames ({total_dur:.1f}s @ {fps}fps) -> {out_mp4}")
    print("frame check: OK")


def main():
    p = argparse.ArgumentParser(description="Stickman Stage Pan renderer")
    sub = p.add_subparsers(dest="cmd", required=True)
    sc = sub.add_parser("check")
    sc.add_argument("storyboard")
    sc.set_defaults(func=cmd_check)
    ss = sub.add_parser("stills")
    ss.add_argument("storyboard")
    ss.add_argument("--out")
    ss.set_defaults(func=cmd_stills)
    sf = sub.add_parser("full")
    sf.add_argument("storyboard")
    sf.add_argument("--out")
    sf.add_argument("--voice")
    sf.add_argument("--fps", type=int, default=24)
    sf.set_defaults(func=cmd_full)
    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
