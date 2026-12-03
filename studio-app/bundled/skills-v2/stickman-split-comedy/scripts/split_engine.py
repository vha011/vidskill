#!/usr/bin/env python3
"""Stickman Split Comedy — 9:16 multi-room dialogue video renderer & QA checker.

CLI:
  python3 split_engine.py check  <storyboard.json>
  python3 split_engine.py stills <storyboard.json> [--out qa/contact_sheet.jpg]
  python3 split_engine.py full   <storyboard.json> [--out output.mp4] [--voice voice.wav] [--fps 30]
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
from split_style import PALETTES, apply_plan_to_storyboard, plan_style
from split_scenes import draw_cartoon_emoji, draw_room_background, draw_room_foreground, draw_stickman, hex_rgb
from sound_bed import build_sound_bed

OUT_W, OUT_H = 1080, 1920
SS = 2
TRANS_DUR = 0.28


def load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        SHARED_FONTS / name,
        SHARED_FONTS / "BeVietnamPro-ExtraBold.ttf",
        SHARED_FONTS / "BarlowCondensed-ExtraBold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for p in candidates:
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except OSError:
                continue
    return ImageFont.load_default()


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_in_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def build_timeline(sb: dict) -> tuple[list[dict], float]:
    shots = sb.get("shots", [])
    out = []
    t = 0.0
    for idx, s in enumerate(shots):
        dur = float(s.get("duration", max(2.2, len(s.get("text", "").split()) * 0.42 + 0.6)))
        rec = dict(s)
        rec["index"] = idx
        rec["t0"] = t
        rec["t1"] = t + dur
        rec["duration"] = dur
        out.append(rec)
        t += dur
    return out, t


def ensure_planned(sb: dict) -> dict:
    if "style_plan" not in sb or any("resolved_room" not in s for s in sb.get("shots", [])):
        plan = sb.get("style_plan") or plan_style(sb, [], seed=sb.get("seed", 42))
        return apply_plan_to_storyboard(sb, plan)
    return sb


def render_shot_base(sb: dict, shot: dict, local_t: float, cache: dict) -> Image.Image:
    plan = sb["style_plan"]
    pal = PALETTES[plan["palette"]]
    room = shot.get("resolved_room", "living_room")
    room_props = shot.get("resolved_room_props", ["potted_monstera", "table_lamp"])
    wall_pat = plan.get("wall_pattern", "gallery_frames")
    day_mood = plan.get("day_mood", "morning_sun")
    flip = bool(shot.get("resolved_flip", False))

    bg_key = (room, tuple(room_props), plan["palette"], wall_pat, day_mood)
    if bg_key not in cache:
        bg_hi = Image.new("RGB", (OUT_W * SS, OUT_H * SS), hex_rgb(pal["wall"]))
        anchors = draw_room_background(bg_hi, room, pal, wall_pat, day_mood, room_props, sw=5 * SS)
        cache[bg_key] = (bg_hi, anchors)
    bg_hi, anchors = cache[bg_key]
    canvas = bg_hi.copy()
    draw = ImageDraw.Draw(canvas)

    chars_def = sb.get("characters", {})
    char_vars = plan.get("char_variants", {})
    pose = anchors.get("pose", "sit")
    speaker = shot.get("speaker", "")
    cast = shot.get("cast") or ([speaker] if speaker else list(chars_def.keys())[:1])
    hand_prop = shot.get("resolved_hand_prop", "smartphone")
    blink = (int(local_t * 3.1 + shot["index"]) % 11 == 0) and ((local_t * 3.1) % 1.0 < 0.14)

    if len(cast) >= 2:
        c2_id = cast[1]
        c2 = dict(chars_def.get(c2_id, {"hair": "twin_buns", "hair_color": "#1E1F24", "body": "dress"}))
        if "outfit_color" not in c2 and c2_id in char_vars:
            c2["outfit_color"] = char_vars[c2_id]["outfit_color"]
        sx, sy = anchors["secondary"]
        is_talk2 = (c2_id == speaker)
        draw_stickman(
            draw, sx, sy, scale=0.92 * SS, char_cfg=c2,
            emotion=shot.get("companion_emotion", "worried"),
            talking_phase=(local_t + 0.5) if is_talk2 else 0.0,
            blinking=blink, hand_prop=None, pose=pose, facing=1,
            ink=hex_rgb(pal["ink"]), sw=5 * SS,
        )

    c1_id = cast[0]
    c1 = dict(chars_def.get(c1_id, {"hair": "ponytail", "hair_color": "#E6C174", "body": "dress"}))
    if "outfit_color" not in c1 and c1_id in char_vars:
        c1["outfit_color"] = char_vars[c1_id]["outfit_color"]
    px, py = anchors["primary"]
    is_talk1 = (c1_id == speaker) or (len(cast) == 1)
    draw_stickman(
        draw, px, py, scale=1.10 * SS, char_cfg=c1,
        emotion=shot.get("emotion", "happy"),
        talking_phase=(local_t + 0.3) if is_talk1 else 0.0,
        blinking=blink, hand_prop=hand_prop, pose=pose, facing=1 if len(cast) == 1 else -1,
        ink=hex_rgb(pal["ink"]), sw=5 * SS,
    )

    draw_room_foreground(canvas, room, pose, pal, sw=5 * SS)
    if flip:
        canvas = canvas.transpose(Image.FLIP_LEFT_RIGHT)

    cam = shot.get("resolved_camera", "medium_wide")
    prog = local_t / max(0.001, shot["duration"])
    zoom = 1.0
    cx_n, cy_n = 0.50, 0.50
    angle = 0.0
    if cam == "medium_wide":
        zoom = 1.02 + 0.03 * ease_in_out(prog)
    elif cam == "medium_closeup":
        zoom = 1.18 + 0.04 * ease_in_out(prog)
        cy_n = 0.45
    elif cam == "tight_reaction":
        zoom = 1.32 + 0.05 * ease_out_cubic(prog)
        cy_n = 0.42
    elif cam == "dutch_tilt_subtle":
        zoom = 1.16 + 0.03 * prog
        angle = 2.6 if (shot["index"] % 2 == 0) else -2.6
        cy_n = 0.46
    elif cam == "over_shoulder_bias":
        zoom = 1.16
        cx_n = 0.55 if not flip else 0.45
        cy_n = 0.46
    elif cam == "low_hero_angle":
        zoom = 1.22
        cy_n = 0.41
    elif cam == "slow_push_in":
        zoom = 1.03 + 0.14 * ease_in_out(prog)
        cy_n = 0.48 - 0.04 * prog
    elif cam == "pull_back_reveal":
        zoom = 1.22 - 0.18 * ease_out_cubic(prog)
        cy_n = 0.44 + 0.05 * prog

    if abs(angle) > 0.05:
        canvas = canvas.rotate(angle, resample=Image.BICUBIC, expand=False)

    cw = int(OUT_W * SS / zoom)
    ch = int(OUT_H * SS / zoom)
    x0 = max(0, min(OUT_W * SS - cw, int(OUT_W * SS * cx_n - cw / 2)))
    y0 = max(0, min(OUT_H * SS - ch, int(OUT_H * SS * cy_n - ch / 2)))
    cropped = canvas.crop((x0, y0, x0 + cw, y0 + ch))
    return cropped.resize((OUT_W, OUT_H), Image.LANCZOS)


def apply_transition(prev_img: Image.Image, curr_img: Image.Image, kind: str, u: float) -> Image.Image:
    u = max(0.0, min(1.0, u))
    e = ease_out_cubic(u)
    if kind == "hard_cut" or u >= 1.0:
        return curr_img
    if kind == "whip_pan_h":
        dx = int(OUT_W * e)
        out = Image.new("RGB", (OUT_W, OUT_H))
        out.paste(prev_img, (-dx, 0))
        out.paste(curr_img, (OUT_W - dx, 0))
        blur = int(10 * math.sin(math.pi * u))
        if blur >= 2:
            out = out.filter(ImageFilter.BoxBlur(blur))
        return out
    if kind == "whip_pan_v":
        dy = int(OUT_H * e)
        out = Image.new("RGB", (OUT_W, OUT_H))
        out.paste(prev_img, (0, -dy))
        out.paste(curr_img, (0, OUT_H - dy))
        blur = int(8 * math.sin(math.pi * u))
        if blur >= 2:
            out = out.filter(ImageFilter.BoxBlur(blur))
        return out
    if kind == "slide_push":
        dx = int(OUT_W * ease_in_out(u))
        out = Image.new("RGB", (OUT_W, OUT_H))
        out.paste(prev_img, (dx, 0))
        out.paste(curr_img, (dx - OUT_W, 0))
        return out
    if kind == "zoom_punch":
        if u < 0.45:
            sc = 1.0 + 0.35 * (u / 0.45)
            w, h = int(OUT_W / sc), int(OUT_H / sc)
            return prev_img.crop(((OUT_W - w) // 2, (OUT_H - h) // 2, (OUT_W + w) // 2, (OUT_H + h) // 2)).resize((OUT_W, OUT_H), Image.BILINEAR)
        sc = 1.25 - 0.25 * ease_out_cubic((u - 0.45) / 0.55)
        w, h = int(OUT_W / sc), int(OUT_H / sc)
        return curr_img.crop(((OUT_W - w) // 2, (OUT_H - h) // 2, (OUT_W + w) // 2, (OUT_H + h) // 2)).resize((OUT_W, OUT_H), Image.BILINEAR)
    if kind == "split_reveal":
        half = int((OUT_W // 2) * e)
        out = prev_img.copy()
        if half > 0:
            out.paste(curr_img.crop((0, 0, half, OUT_H)), (0, 0))
            out.paste(curr_img.crop((OUT_W - half, 0, OUT_W, OUT_H)), (OUT_W - half, 0))
        return out
    if kind == "iris_pop":
        mask = Image.new("L", (OUT_W, OUT_H), 0)
        md = ImageDraw.Draw(mask)
        r = int(math.hypot(OUT_W, OUT_H) * 0.55 * e)
        md.ellipse([OUT_W // 2 - r, OUT_H // 2 - r, OUT_W // 2 + r, OUT_H // 2 + r], fill=255)
        return Image.composite(curr_img, prev_img, mask)
    if kind == "flash_cut":
        base = prev_img if u < 0.5 else curr_img
        alpha = math.sin(math.pi * u) * 0.85
        white = Image.new("RGB", (OUT_W, OUT_H), (255, 250, 236))
        return Image.blend(base, white, alpha)
    return curr_img


def draw_hook_banner(img: Image.Image, text: str, emoji: str, style: str, pal: dict) -> tuple[int, int, int, int]:
    if not text:
        return (0, 0, 0, 0)
    draw = ImageDraw.Draw(img)
    text_u = text.upper()
    font_size = 44
    font = load_font("BarlowCondensed-ExtraBold.ttf", font_size)
    while font_size > 26:
        bbox = draw.textbbox((0, 0), text_u, font=font)
        if bbox[2] - bbox[0] <= OUT_W - 220:
            break
        font_size -= 2
        font = load_font("BarlowCondensed-ExtraBold.ttf", font_size)
    bbox = draw.textbbox((0, 0), text_u, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    emoji_pad = 54 if emoji else 0
    pad_x, pad_y = 34, 20
    bw = tw + pad_x * 2 + emoji_pad
    bh = th + pad_y * 2
    x0 = (OUT_W - bw) // 2
    y0 = 138
    x1, y1 = x0 + bw, y0 + bh
    ink = hex_rgb(pal["ink"])
    bg = hex_rgb(pal["banner_bg"])
    fg = hex_rgb(pal["banner_fg"])
    acc = hex_rgb(pal["sub_hi"])

    if style == "pill_dark":
        draw.rounded_rectangle([x0 + 4, y0 + 6, x1 + 4, y1 + 6], radius=22, fill=(0, 0, 0))
        draw.rounded_rectangle([x0, y0, x1, y1], radius=22, fill=bg, outline=(255, 255, 255), width=3)
    elif style == "ribbon_tape":
        poly = [(x0 - 16, y0 + 6), (x1 + 16, y0), (x1 + 10, y1 + 4), (x0 - 10, y1 + 8)]
        draw.polygon(poly, fill=acc, outline=ink)
        draw.line(poly + [poly[0]], fill=ink, width=4)
        fg = ink
    elif style == "comic_burst":
        draw.rounded_rectangle([x0 + 6, y0 + 8, x1 + 6, y1 + 8], radius=10, fill=ink)
        draw.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=(255, 232, 82), outline=ink, width=5)
        fg = ink
    elif style == "neon_bar":
        draw.rounded_rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], radius=18, fill=bg, outline=acc, width=5)
    elif style == "clean_card":
        draw.rounded_rectangle([x0 + 5, y0 + 7, x1 + 5, y1 + 7], radius=18, fill=(28, 28, 32))
        draw.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(252, 250, 245), outline=ink, width=4)
        fg = ink
    else:
        draw.rectangle([x0 - 12, y0 - 8, x1 + 12, y1 + 12], fill=(252, 248, 238), outline=ink, width=4)
        draw.rectangle([x0, y0, x1, y1], fill=bg)

    tx = x0 + pad_x
    ty = y0 + pad_y - bbox[1]
    draw.text((tx, ty), text_u, font=font, fill=fg)
    if emoji:
        draw_cartoon_emoji(draw, x1 - pad_x - 18, (y0 + y1) / 2, 22, kind=emoji, ink=ink)
    return (x0, y0, x1, y1)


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

    hi_col = hex_rgb(pal["sub_hi"])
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


def render_frame_at(sb: dict, timeline: list[dict], t: float, cache: dict) -> tuple[Image.Image, dict]:
    shot = timeline[-1]
    for s in timeline:
        if s["t0"] <= t < s["t1"]:
            shot = s
            break
    local_t = max(0.0, t - shot["t0"])
    curr_img = render_shot_base(sb, shot, local_t, cache)

    idx = shot["index"]
    tr = shot.get("resolved_transition", "none")
    if idx > 0 and tr != "none" and local_t < TRANS_DUR:
        prev_shot = timeline[idx - 1]
        prev_img = render_shot_base(sb, prev_shot, prev_shot["duration"] - 0.02, cache)
        frame = apply_transition(prev_img, curr_img, tr, local_t / TRANS_DUR)
    else:
        frame = curr_img

    plan = sb["style_plan"]
    pal = PALETTES[plan["palette"]]
    banner_box = draw_hook_banner(
        frame, sb.get("hook_banner", ""), sb.get("hook_emoji", "laugh"),
        plan.get("banner_style", "pill_dark"), pal,
    )
    sub_box = draw_karaoke_subtitle(frame, shot.get("text", ""), local_t, shot["duration"], pal)
    return frame, {"banner_box": banner_box, "sub_box": sub_box, "shot_index": idx}


def check_storyboard(sb: dict) -> list[str]:
    sb = ensure_planned(sb)
    timeline, _ = build_timeline(sb)
    errors = []
    cache = {}
    for s in timeline:
        mid_t = s["t0"] + s["duration"] * 0.5
        _, meta = render_frame_at(sb, timeline, mid_t, cache)
        bx0, by0, bx1, by1 = meta["banner_box"]
        sx0, sy0, sx1, sy1 = meta["sub_box"]
        if bx1 > bx0 and (bx0 < 24 or bx1 > OUT_W - 24 or by0 < 40):
            errors.append(f"shot {s['index']}: banner out of safe frame {meta['banner_box']}")
        if sx1 > sx0 and (sx0 < 36 or sx1 > OUT_W - 36 or sy1 > OUT_H - 180):
            errors.append(f"shot {s['index']}: subtitle out of safe zone {meta['sub_box']}")
        if bx1 > bx0 and sx1 > sx0 and by1 >= sy0:
            errors.append(f"shot {s['index']}: banner overlaps subtitle")
    return errors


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
    errs = check_storyboard(sb)
    cache = {}

    sample_times = [s["t0"] + s["duration"] * 0.45 for s in timeline]
    if len(sample_times) > 8:
        step = len(sample_times) / 8.0
        sample_times = [sample_times[int(i * step)] for i in range(8)]

    tw, th = 360, 640
    cols = min(4, max(1, len(sample_times)))
    rows = math.ceil(len(sample_times) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (18, 18, 20))
    for i, ts in enumerate(sample_times):
        fr, _ = render_frame_at(sb, timeline, ts, cache)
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
    sb = _apply_timing(sb, sb_path, "shots")
    errs = check_storyboard(sb)
    if errs:
        for e in errs:
            print("ERROR:", e)
        sys.exit(1)

    timeline, total_dur = build_timeline(sb)
    fps = args.fps
    n_frames = max(1, int(math.ceil(total_dur * fps)))
    out_mp4 = Path(args.out) if args.out else sb_path.parent / f"{sb.get('slug', 'output')}.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    transitions = [(s["t0"], s.get("resolved_transition", "none")) for s in timeline if s["index"] > 0]
    with tempfile.TemporaryDirectory() as tmp:
        bed_wav = Path(tmp) / "bed.wav"
        build_sound_bed(total_dur, transitions, bed_wav, seed=sb["style_plan"]["seed"])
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
        cache = {}
        assert proc.stdin is not None
        for fi in range(n_frames):
            t = fi / float(fps)
            fr, _ = render_frame_at(sb, timeline, t, cache)
            proc.stdin.write(fr.tobytes())
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {rc}")
    print(f"Rendered {n_frames} frames ({total_dur:.1f}s @ {fps}fps) -> {out_mp4}")
    print("frame check: OK")


def main():
    p = argparse.ArgumentParser(description="Stickman Split Comedy renderer")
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
    sf.add_argument("--fps", type=int, default=30)
    sf.set_defaults(func=cmd_full)
    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
