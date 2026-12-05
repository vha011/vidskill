#!/usr/bin/env python3
"""Engine cho preset `promo-city-montage` (montage quảng bá thành phố / điểm đến kiểu "MORE ...").

AI chỉ viết `storyboard.json`; engine lo phần còn lại. Các lệnh con:

  python build_promo.py check    <dự-án>   kiểm tra storyboard.json, in lỗi + cách sửa
  python build_promo.py script   <dự-án>   xuất script.json cho build_voiceover.py (giọng VieNeu)
  python build_promo.py timing   <dự-án>   (chỉ khi "narration": false) tạo assets/timing.json từ "dur"
  python build_promo.py prompts  <dự-án>   ghi footage_prompts.txt cho muse.py batch (shot có "prompt" mà chưa có file)
  python build_promo.py footage  <dự-án>   gom hình 5 tầng: file chỉ định -> thư mục clip (--footage-dir / footage/)
                                           -> stock video internet (Pexels/Pixabay/Wikimedia Video)
                                           -> ảnh Wikimedia ("photo") -> chuẩn hóa assets/video/NN.mp4 + FOOTAGE.md
  python build_promo.py html     <dự-án>   biên dịch index.html (HyperFrames + GSAP)

Thường không gọi tay: `run_promo.py <slug>` chạy đủ chuỗi.
"""
import argparse
import html
import json
import os
import re
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.abspath(os.path.join(HERE, "..", "..", "_shared", "scripts"))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import stock_video

W, H = 1920, 1080
VIDEO_EXT = (".mp4", ".mov", ".webm", ".mkv", ".m4v")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")
TITLE_STYLES = ["stack", "build", "split", "outline", "echo", "bar-reveal", "stamp", "cinema-sub", "none"]
MOVES = ["push-in", "pull-out", "pan-left", "pan-right", "rise", "still"]
AUTO_MOVES = ["push-in", "pan-right", "pull-out", "pan-left", "rise"]
TRANSITIONS = ["cut", "flash", "dissolve", "whip", "zoom-in"]
PAUSES = {"tight": 0.22, "short": 0.42, "long": 0.80}
LEAD, TAIL = 0.30, 1.60
GRADES = {
    "warm": "contrast(1.08) saturate(1.18) sepia(0.08) brightness(1.03)",
    "teal": "contrast(1.10) saturate(1.08) hue-rotate(-8deg) brightness(1.01)",
    "film": "contrast(1.12) saturate(0.90) sepia(0.08)",
    "clean": "none",
    "golden-luxury": "contrast(1.12) saturate(1.04) sepia(0.16) brightness(0.97)",
    "neon-night": "contrast(1.18) saturate(1.26) hue-rotate(-6deg) brightness(0.96)",
    "fresh-nature": "contrast(1.05) saturate(1.16) brightness(1.04)",
    "vivid-pop": "contrast(1.14) saturate(1.28) brightness(1.02)",
    "clean-studio": "contrast(1.06) saturate(1.02) brightness(1.02)",
}
FONT_PACKS = {
    "vietnam": ("Be Vietnam Pro", "Be Vietnam Pro", "Dancing Script"),
    "condensed": ("Barlow Condensed", "Be Vietnam Pro", "Dancing Script"),
    "tech-mono": ("Be Vietnam Pro", "IBM Plex Mono", "Be Vietnam Pro"),
    "editorial": ("Inter", "IBM Plex Mono", "Dancing Script"),
}
LABEL_STYLES = ["corner-italic", "glass-pill", "minimal-line", "hud-tag", "stamp-badge"]
END_STYLES = ["iris-rainbow", "dark-monogram", "dark-neon", "iris-clean", "wipe-bold", "split-curtain"]
FRAMES = ["full", "cinema"]
STYLE_PRESETS = {
    "vibrant-city": {
        "grade": "warm", "accent": "#F5FF0F", "font_pack": "vietnam",
        "label_style": "corner-italic", "end_style": "iris-rainbow", "frame": "full",
    },
    "luxury-resort": {
        "grade": "golden-luxury", "accent": "#E8C67C", "font_pack": "condensed",
        "label_style": "minimal-line", "end_style": "dark-monogram", "frame": "cinema",
    },
    "neon-pulse": {
        "grade": "neon-night", "accent": "#00F0FF", "font_pack": "tech-mono",
        "label_style": "hud-tag", "end_style": "dark-neon", "frame": "full",
    },
    "eco-nature": {
        "grade": "fresh-nature", "accent": "#A7F36B", "font_pack": "vietnam",
        "label_style": "glass-pill", "end_style": "iris-clean", "frame": "full",
    },
    "street-festival": {
        "grade": "vivid-pop", "accent": "#FF6B35", "font_pack": "condensed",
        "label_style": "stamp-badge", "end_style": "wipe-bold", "frame": "full",
    },
    "swiss-brand": {
        "grade": "clean-studio", "accent": "#38BDF8", "font_pack": "editorial",
        "label_style": "minimal-line", "end_style": "split-curtain", "frame": "full",
    },
}
END_PALETTE = ["#E8232A", "#F7931E", "#B6207E", "#16A085", "#1E90D6", "#2DB34A"]
WIPE_COLORS = ["#E4262C", "#F7931E", "#FFC20E", "#2DB34A", "#1E90D6", "#8E44AD"]
STYLE_SUFFIX = ("Cinematic tourism film look, shot on a full-frame cinema camera, natural vibrant colors with warm "
                "golden highlights, smooth gimbal or drone movement, one continuous shot with no cuts, realistic "
                "people and places, sharp 4K detail. Sound design: natural ambient city sound only. No text, no "
                "subtitles, no logos, no watermark, no music, no voice-over, no dialogue.")


# ---------------------------------------------------------------- tiện ích

def esc(s):
    return html.escape(str(s), quote=True)


def load_sb(proj):
    p = os.path.join(proj, "storyboard.json")
    if not os.path.exists(p):
        sys.exit(f"Không thấy {p}")
    try:
        return json.load(open(p, encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        sys.exit(f"storyboard.json sai cú pháp JSON: dòng {e.lineno}, cột {e.colno}: {e.msg}")


def ffprobe_dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def wav_dur(path):
    try:
        with wave.open(path, "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 0.8


def vo_text(b):
    return str(b.get("vo") or "").strip()


def narration_on(sb):
    return sb.get("narration", True) is not False


def pause_sec(b):
    p = b.get("pause", "short")
    if isinstance(p, (int, float)):
        return max(0.15, float(p))
    return PAUSES.get(str(p), PAUSES["short"])


def parts(title):
    return [p.strip() for p in str(title or "").split("|") if p.strip()]


def shot_list(sb):
    """Danh sách (số thứ tự toàn cục, chỉ số beat, shot). Đánh số 1..N theo thứ tự xuất hiện."""
    out, n = [], 0
    for k, b in enumerate(sb.get("beats", [])):
        for s in b.get("shots", []) or []:
            n += 1
            out.append((n, k, s))
    return out


def resolve_look(sb, style_override=None):
    """Hợp nhất style preset + các trường tùy biến riêng trong storyboard.json."""
    style_name = style_override or sb.get("style") or "vibrant-city"
    base = dict(STYLE_PRESETS.get(style_name, STYLE_PRESETS["vibrant-city"]))
    for key in ("grade", "accent", "font_pack", "label_style", "end_style", "frame"):
        if sb.get(key) and not style_override:
            base[key] = sb[key]
    if base["grade"] not in GRADES:
        base["grade"] = "warm"
    if base["font_pack"] not in FONT_PACKS:
        base["font_pack"] = "vietnam"
    if base["label_style"] not in LABEL_STYLES:
        base["label_style"] = "corner-italic"
    if base["end_style"] not in END_STYLES:
        base["end_style"] = "iris-rainbow"
    if base["frame"] not in FRAMES:
        base["frame"] = "full"
    base["style"] = style_name if style_name in STYLE_PRESETS else "vibrant-city"
    return base


def cmd_plan(proj, style_name=None, seed=None):
    """Gán hoặc xoay vòng phong cách (style/font/nhãn/màn kết) cho storyboard.json để không trùng lặp."""
    sb = load_sb(proj)
    names = list(STYLE_PRESETS.keys())
    if style_name and style_name in STYLE_PRESETS:
        chosen = style_name
        cfg = dict(STYLE_PRESETS[chosen])
    else:
        idx = abs(hash(str(seed or sb.get("title") or proj))) % len(names)
        chosen = names[idx]
        cfg = dict(STYLE_PRESETS[chosen])
        if seed:
            h = abs(hash(f"{seed}:mix"))
            cfg["label_style"] = LABEL_STYLES[h % len(LABEL_STYLES)]
            cfg["end_style"] = END_STYLES[(h // 5) % len(END_STYLES)]
    sb["style"] = chosen
    for k, v in cfg.items():
        sb[k] = v
    p = os.path.join(proj, "storyboard.json")
    json.dump(sb, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Đã áp dụng phong cách '{chosen}': grade={cfg['grade']}, accent={cfg['accent']}, "
          f"font={cfg['font_pack']}, label={cfg['label_style']}, end={cfg['end_style']}, frame={cfg['frame']}")


# ---------------------------------------------------------------- check

def check(sb, proj=None):
    errs, warns = [], []
    beats = sb.get("beats")
    if not isinstance(beats, list) or not beats:
        return ["Thiếu \"beats\" (danh sách cảnh)."], warns
    narr = narration_on(sb)
    ends = [k for k, b in enumerate(beats) if b.get("end")]
    if not ends:
        warns.append("Không có beat \"end\": true → video không có màn logo kết. Nên thêm 1 beat cuối có \"end\": true.")
    elif ends != [len(beats) - 1]:
        errs.append("Chỉ beat CUỐI CÙNG được có \"end\": true.")
    nshots = 0
    for k, b in enumerate(beats, 1):
        tag = f"beat {k}"
        if not isinstance(b, dict):
            errs.append(f"{tag}: phải là object {{...}}")
            continue
        shots = b.get("shots") or []
        if not b.get("end") and not shots:
            errs.append(f"{tag}: thiếu \"shots\" (cần 1–4 shot).")
        if len(shots) > 6:
            warns.append(f"{tag}: {len(shots)} shot — quá dày, nên tách thành 2 beat (tối đa 6).")
        if narr:
            words = len(vo_text(b).split())
            if not vo_text(b) and not b.get("dur"):
                errs.append(f"{tag}: không có \"vo\" thì phải có \"dur\" (giây) cho đoạn chỉ có nhạc.")
            if words > 16:
                warns.append(f"{tag}: câu đọc {words} từ — nên ≤ 14 từ để giữ nhịp quảng bá.")
        elif not b.get("dur"):
            errs.append(f"{tag}: \"narration\": false nên mỗi beat cần \"dur\" (giây).")
        st = b.get("title_style", "build" if b.get("title") else "none")
        if st not in TITLE_STYLES:
            errs.append(f"{tag}: title_style \"{st}\" không có. Dùng: {', '.join(TITLE_STYLES)}.")
        ps = parts(b.get("title"))
        if st == "split" and len(ps) != 2:
            errs.append(f"{tag}: title_style \"split\" cần đúng 2 phần, vd \"MORE|ENERGY\".")
        if st == "outline" and len(ps) != 2:
            errs.append(f"{tag}: title_style \"outline\" cần đúng 2 phần, vd \"MORE|CULTURE\".")
        if st in ("stack", "build", "echo") and len(ps) > 3:
            warns.append(f"{tag}: tiêu đề quá nhiều phần — tối đa 2–3 phần ngắn.")
        for i, s in enumerate(shots, 1):
            nshots += 1
            sid = f"{tag} shot {i} (#{nshots:02d})"
            if not isinstance(s, dict):
                errs.append(f"{sid}: phải là object {{...}}")
                continue
            if not (s.get("file") or s.get("video_query") or s.get("prompt") or s.get("photo")):
                errs.append(f"{sid}: cần ít nhất một nguồn hình: \"file\", \"video_query\" (stock video), \"prompt\" (clip AI) hoặc \"photo\" (Wikimedia).")
            if s.get("prompt") and len(str(s["prompt"])) < 60:
                warns.append(f"{sid}: \"prompt\" quá ngắn — tả rõ bối cảnh + chủ thể + chuyển động máy (≥ 60 ký tự, tiếng Anh).")
            if s.get("move") and s["move"] not in MOVES:
                warns.append(f"{sid}: move \"{s['move']}\" không có, sẽ tự chọn. Dùng: {', '.join(MOVES)}.")
            if s.get("tr") and s["tr"] not in TRANSITIONS:
                warns.append(f"{sid}: tr \"{s['tr']}\" không có, dùng \"cut\". Dùng: {', '.join(TRANSITIONS)}.")
            if s.get("file") and proj:
                fp = s["file"] if os.path.isabs(s["file"]) else os.path.join(proj, s["file"])
                if not os.path.exists(fp):
                    warns.append(f"{sid}: không thấy file \"{s['file']}\" (sẽ thử prompt/photo nếu có).")
    if nshots < 15:
        warns.append(f"Chỉ có {nshots} shot — montage quảng bá 60s cần nhịp cắt nhanh (khuyên dùng 45–65 shot, ≈ 0,8–1,3 s/shot).")
    if not sb.get("brand", {}).get("name"):
        warns.append("Thiếu brand.name (tên hiện ở logo góc trái + màn kết).")
    return errs, warns


def cmd_check(proj):
    sb = load_sb(proj)
    errs, warns = check(sb, proj)
    for w in warns:
        print("  [CẢNH BÁO]", w)
    for e in errs:
        print("  [LỖI]", e)
    if errs:
        sys.exit(f"storyboard.json còn {len(errs)} lỗi — sửa rồi chạy lại.")
    n = len(shot_list(sb))
    print(f"[OK] storyboard.json hợp lệ: {len(sb['beats'])} beat, {n} shot.")


# ---------------------------------------------------------------- giọng đọc / timing

def silent_after(beats):
    """extra[k] = tổng dur các beat không lời ngay sau beat k; lead_extra = beat không lời ở đầu."""
    extra = {}
    lead_extra, last_vo = 0.0, None
    for k, b in enumerate(beats):
        if vo_text(b):
            last_vo = k
            extra[k] = 0.0
        else:
            d = float(b.get("dur", 2.0))
            if last_vo is None:
                lead_extra += d
            else:
                extra[last_vo] += d
    return extra, lead_extra


def cmd_script(proj):
    sb = load_sb(proj)
    beats = sb["beats"]
    extra, lead_extra = silent_after(beats)
    vo_idx = [k for k, b in enumerate(beats) if vo_text(b)]
    if not vo_idx:
        sys.exit("Không có beat nào có \"vo\". Đặt \"narration\": false nếu muốn video chỉ có nhạc.")
    sents = []
    for k in vo_idx:
        b = beats[k]
        item = {"text": vo_text(b), "pause": round(pause_sec(b) + extra[k], 3)}
        if b.get("voice"):
            item["voice"] = b["voice"]
        sents.append(item)
    voice = sb.get("voice") or ""
    if not voice:
        vc = os.path.abspath(os.path.join(HERE, "..", "..", "..", "voice_choice.txt"))
        if os.path.exists(vc):
            voice = open(vc, encoding="utf-8").read().strip()
    last = vo_idx[-1]
    end_beat = beats[-1] if beats[-1].get("end") else None
    tail = TAIL + extra[last]
    if end_beat is not None and last == len(beats) - 1:
        tail = max(tail, float(end_beat.get("hold", 3.2)))
    # build_voiceover.py bỏ qua vo_NN.wav đã có -> xóa file của câu vừa bị sửa để tạo lại đúng câu đó
    assets = os.path.join(proj, "assets")
    os.makedirs(assets, exist_ok=True)
    cache_p = os.path.join(assets, "vo_texts.json")
    old = json.load(open(cache_p, encoding="utf-8")) if os.path.exists(cache_p) else None
    new = [[x["text"], x.get("voice") or voice] for x in sents]
    for f in sorted(os.listdir(assets)):
        m = re.match(r"^vo_(\d+)\.wav$", f)
        if m:
            i = int(m.group(1)) - 1
            if old is None or i >= len(new) or i >= len(old) or old[i] != new[i]:
                os.remove(os.path.join(assets, f))
    json.dump(new, open(cache_p, "w", encoding="utf-8"), ensure_ascii=False)
    script = {"voice": voice or None, "lead": LEAD + lead_extra, "tail": round(tail, 3), "sentences": sents}
    out = os.path.join(proj, "script.json")
    json.dump(script, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Đã ghi {out} ({len(sents)} câu, giọng: {voice or 'mặc định'})")


def cmd_timing(proj):
    sb = load_sb(proj)
    total = sum(float(b.get("dur", 3.0)) for b in sb["beats"])
    os.makedirs(os.path.join(proj, "assets"), exist_ok=True)
    json.dump({"total": round(total, 3), "sentences": [], "no_narration": True},
              open(os.path.join(proj, "assets", "timing.json"), "w", encoding="utf-8"), indent=2)
    print(f"timing.json (không lời): {total:.2f}s")


def plan_times(sb, proj):
    """Trả về [(start, end, sentence|None)] cho từng beat và tổng thời lượng."""
    beats = sb["beats"]
    tp = os.path.join(proj, "assets", "timing.json")
    if not narration_on(sb):
        t, out = 0.0, []
        for b in beats:
            d = float(b.get("dur", 3.0))
            out.append((t, t + d, None))
            t += d
        return out, t
    if not os.path.exists(tp):
        sys.exit("Chưa có assets/timing.json — chạy bước giọng đọc trước (run_promo.py làm tự động).")
    tm = json.load(open(tp, encoding="utf-8"))
    sents, total = tm["sentences"], float(tm["total"])
    extra, _ = silent_after(beats)
    out, t, si = [], 0.0, 0
    for k, b in enumerate(beats):
        if vo_text(b):
            if si >= len(sents):
                sys.exit("timing.json không khớp storyboard (thiếu câu) — xóa assets/vo_*.wav rồi chạy lại.")
            s = sents[si]
            si += 1
            end = float(s["end"]) + float(s["pause_after"]) - extra[k]
            if k == len(beats) - 1:
                end = total
            out.append((t, end, s))
            t = end
        else:
            d = float(b.get("dur", 2.0))
            out.append((t, t + d, None))
            t += d
    if out:
        s0, _, sen = out[-1]
        out[-1] = (s0, max(total, s0 + 0.5), sen)
    return out, max(total, out[-1][1])


# ---------------------------------------------------------------- footage

def find_numbered(folder, n):
    if not os.path.isdir(folder):
        return None
    pat = re.compile(rf"^0*{n}(?:_.*)?\.[a-z0-9]+$", re.I)
    for name in sorted(os.listdir(folder)):
        if pat.match(name) and name.lower().endswith(VIDEO_EXT + IMAGE_EXT):
            p = os.path.join(folder, name)
            if os.path.getsize(p) > 0:
                return p
    return None


def user_file(proj, s):
    f = s.get("file")
    if not f:
        return None
    fp = f if os.path.isabs(f) else os.path.join(proj, f)
    return fp if os.path.exists(fp) else None


def cmd_prompts(proj, footage_dir=None, auto_slice=False):
    sb = load_sb(proj)
    folders = [os.path.join(proj, "footage")]
    if footage_dir:
        folders.append(os.path.abspath(footage_dir))
    pool = stock_video.FolderPool(folders, auto_fill=auto_slice)
    lines = []
    for n, _, s in shot_list(sb):
        has_user = user_file(proj, s) is not None
        if not has_user:
            p_hit, _, _ = pool.pick(n, s)
            has_user = p_hit is not None
        if s.get("prompt") and not has_user:
            p = " ".join(str(s["prompt"]).split()).rstrip(". ")
            lines.append(f"{n}. {p}. {STYLE_SUFFIX}")
    out = os.path.join(proj, "footage_prompts.txt")
    if lines:
        open(out, "w", encoding="utf-8").write("\n\n".join(lines) + "\n")
        print(f"Đã ghi {out} ({len(lines)} prompt clip AI)")
    else:
        if os.path.exists(out):
            os.remove(out)
        print("Không cần tạo clip AI (mọi shot đã có hình hoặc dùng ảnh).")
    return len(lines)


def ff(args):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *args], capture_output=True, text=True)
    if r.returncode:
        print("  ffmpeg lỗi:", r.stderr[-400:])
    return r.returncode == 0


def normalize(src, dst, kind, trim_start=None, max_dur=15.0):
    if trim_start is None and os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return True
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if kind == "video":
        cmd = []
        if trim_start and trim_start > 0.05:
            cmd += ["-ss", f"{trim_start:.2f}"]
        cmd += ["-i", src, "-t", f"{max_dur:.2f}", "-an", "-vf",
                "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "veryfast",
                "-movflags", "+faststart", dst]
        return ff(cmd)
    tmp = dst + ".tmp.jpg"
    ok = ff(["-i", src, "-vf", "scale=2112:1188:force_original_aspect_ratio=increase,crop=2112:1188",
             "-q:v", "3", "-frames:v", "1", tmp])
    if ok:
        os.replace(tmp, dst)
    return ok


def cmd_footage(proj, no_photo=False, no_stock=False, footage_dir=None, auto_slice=False):
    sb = load_sb(proj)
    sys.path.insert(0, SHARED)
    manifest, rows, missing = {}, [], []
    repo = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
    root = os.path.abspath(os.path.join(repo, ".."))
    keys = stock_video.load_env_keys(proj, repo, root)
    folders = [os.path.join(proj, "footage")]
    if footage_dir:
        folders.append(os.path.abspath(footage_dir))
    elif sb.get("footage_dir"):
        fd = sb["footage_dir"]
        folders.append(fd if os.path.isabs(fd) else os.path.join(proj, fd))
    pool = stock_video.FolderPool(folders, auto_fill=auto_slice or bool(sb.get("auto_slice")))
    stock_cache = os.path.join(proj, "assets", "_stock_cache")
    used_urls = set()

    for n, k, s in shot_list(sb):
        src, origin, credit, auto_offset = user_file(proj, s), "file", "", None
        if not src:
            src, auto_offset, origin = pool.pick(n, s)
        if not src and not no_stock:
            vq = s.get("video_query") or s.get("photo")
            if vq:
                hit = stock_video.fetch_stock_video(vq, stock_cache, n, keys, used_urls=used_urls)
                if hit:
                    src, origin, credit = hit["file"], hit["origin"], hit["credit"]
        if not src and s.get("photo") and not no_photo:
            try:
                import fetch_assets
                r = fetch_assets.fetch_photo({"id": f"src{n:02d}", "query": s["photo"], "source": "commons"}, proj)
            except Exception as e:
                r = {"status": "ERR", "error": str(e)}
            if r.get("status") == "OK":
                src, origin = r["file"], "Wikimedia Commons"
                credit = f"{r.get('title', '')} — {r.get('author', '')} ({r.get('license', '')}) {r.get('page', '')}".strip()
        if not src:
            missing.append(n)
            rows.append(f"| {n:02d} | {k + 1} | THIẾU | — | {esc(s.get('video_query') or s.get('prompt') or s.get('photo') or '')[:70]} |")
            continue
        kind = "video" if src.lower().endswith(VIDEO_EXT) else "image"
        dst = os.path.join(proj, "assets", "video", f"{n:02d}.mp4") if kind == "video" else \
            os.path.join(proj, "assets", "img", f"shot{n:02d}.jpg")
        if not normalize(src, dst, kind, trim_start=auto_offset):
            missing.append(n)
            continue
        rel = os.path.relpath(dst, proj).replace(os.sep, "/")
        manifest[str(n)] = {
            "kind": kind, "file": rel, "dur": ffprobe_dur(dst) if kind == "video" else 0,
            "origin": origin, "credit": credit, "sliced": auto_offset is not None,
        }
        rows.append(f"| {n:02d} | {k + 1} | `{rel}` | {origin} | {esc(credit)[:90]} |")
    os.makedirs(os.path.join(proj, "assets"), exist_ok=True)
    json.dump(manifest, open(os.path.join(proj, "assets", "shots.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    vid_cnt = sum(1 for v in manifest.values() if v["kind"] == "video")
    img_cnt = sum(1 for v in manifest.values() if v["kind"] == "image")
    md = ["# FOOTAGE — hình dùng cho từng shot", "",
          f"Tổng: **{vid_cnt} clip video động** + **{img_cnt} ảnh tĩnh** + **{len(missing)} thiếu**.", "",
          "Thay hình: chép clip/ảnh mới vào `footage/` với tên `NN_ten.mp4` (NN = số shot), "
          "hoặc truyền `--footage-dir <thư-mục-clip-gốc> --auto-slice`, rồi chạy lại `run_promo.py <slug>`.", "",
          "| Shot | Beat | File | Nguồn | Ghi công |", "|---|---|---|---|---|", *rows]
    if missing:
        md += ["", f"**Còn thiếu {len(missing)} shot:** " + ", ".join(f"#{m:02d}" for m in missing)
               + " — đang hiện ô tối kèm chữ THIẾU HÌNH."]
    open(os.path.join(proj, "FOOTAGE.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"Footage: {vid_cnt} video, {img_cnt} ảnh, {len(missing)} thiếu → FOOTAGE.md")
    if missing:
        print("  [CẢNH BÁO] thiếu hình shot:", ", ".join(f"#{m:02d}" for m in missing))


# ---------------------------------------------------------------- HTML

def fit(text_len, base, maxw, k=0.70):
    if text_len <= 0:
        return base
    return int(min(base, maxw / (text_len * k)))


def title_html(k, b):
    st = b.get("title_style", "build" if b.get("title") else "none")
    ps = parts(b.get("title"))
    if st == "none" or not ps:
        return "", "none"
    tid = f"t{k}"
    if st == "stack":
        top = ps[:-1]
        big = ps[-1]
        s2 = fit(len(big), 390, 1680)
        rows = "".join(f'<div class="p p1" style="font-size:{fit(len(p), 146, 1640)}px">{esc(p)}</div>' for p in top)
        return f'<div class="tt tt-stack" id="{tid}">{rows}<div class="p p2" style="font-size:{s2}px">{esc(big)}</div></div>', st
    if st == "build":
        n = sum(len(p) for p in ps) + len(ps) - 1
        fs = fit(n, 195, 1680)
        sp = "".join(f'<span class="w w{i}">{esc(p)}</span>' for i, p in enumerate(ps))
        pos = b.get("title_pos", "top-left")
        return (f'<div class="tt tt-build pos-{esc(pos)}" id="{tid}" style="font-size:{fs}px">'
                f'<div class="build-row">{sp}</div></div>'), st
    if st == "split":
        gap = int(b.get("gap", 220))
        n = len(ps[0]) + len(ps[1])
        fs = fit(n, 182, 1720 - gap)
        rings = ('<div class="ring-burst"><span class="rb r1"></span><span class="rb r2"></span>'
                 '<span class="rb r3"></span></div>')
        return (f'<div class="tt tt-split" id="{tid}" style="font-size:{fs}px">'
                f'{rings}<div class="ozoom">O</div>'
                f'<div class="split-row" style="gap:{gap}px">'
                f'<span class="w wl">{esc(ps[0])}</span><span class="w wr">{esc(ps[1])}</span></div></div>'), st
    if st == "outline":
        n = len(ps[0]) + len(ps[1]) + 1
        fs = fit(n, 172, 1660)
        alt = parts(b.get("title_alt"))
        alt_word = alt[1] if len(alt) >= 2 else (alt[0] if alt else "")
        alt_span = f'<span class="w w2-alt">{esc(alt_word)}</span>' if alt_word else ""
        rings = ('<div class="ring-burst"><span class="rb r1"></span><span class="rb r2"></span>'
                 '<span class="rb r3"></span></div>')
        return (f'<div class="tt tt-outline" id="{tid}" style="font-size:{fs}px">'
                f'{rings}<div class="outline-row">'
                f'<span class="w w1">{esc(ps[0])}</span> '
                f'<span class="w2-wrap"><span class="w w2">{esc(ps[1])}</span>{alt_span}</span>'
                f'</div></div>'), st
    if st == "echo":
        line = " ".join(ps)
        fs = fit(len(line), 158, 1560)
        side = ps[-1]
        sfs = fit(len(side), 162, 1020)
        echoes = "".join(f'<div class="e e{i}" style="top:{190 + i * int(fs * 0.56)}px;left:{210 + i * 32}px">{esc(line)}</div>'
                         for i in range(3))
        return (f'<div class="tt tt-echo" id="{tid}" style="font-size:{fs}px">'
                f'<div class="ozoom">O</div>'
                f'<div class="side" style="font-size:{sfs}px">{esc(side)}</div>{echoes}'
                f'<div class="solid">{esc(line)}</div></div>'), st
    if st == "bar-reveal":
        kicker = ps[0] if len(ps) >= 2 else ""
        main_t = " ".join(ps[1:]) if len(ps) >= 2 else ps[0]
        fs = fit(len(main_t), 148, 1520)
        k_html = f'<div class="br-kick">{esc(kicker)}</div>' if kicker else ""
        return (f'<div class="tt tt-bar" id="{tid}">'
                f'<div class="br-line"></div><div class="br-body">{k_html}'
                f'<div class="br-main" style="font-size:{fs}px">{esc(main_t)}</div></div></div>'), st
    if st == "stamp":
        line = " ".join(ps)
        fs = fit(len(line), 178, 1620)
        return (f'<div class="tt tt-stamp" id="{tid}" style="font-size:{fs}px">'
                f'<span class="st-box">{esc(line)}</span></div>'), st
    if st == "cinema-sub":
        top_t = ps[0] if len(ps) >= 2 else ""
        bot_t = " ".join(ps[1:]) if len(ps) >= 2 else ps[0]
        fs = fit(len(bot_t), 132, 1500)
        t_html = f'<div class="cs-top">{esc(top_t)}</div>' if top_t else ""
        return (f'<div class="tt tt-cinema" id="{tid}">{t_html}'
                f'<div class="cs-rule"></div><div class="cs-main" style="font-size:{fs}px">{esc(bot_t)}</div></div>'), st
    return "", "none"


def title_js(k, st, s, e, has_alt=False, n_parts=2):
    t = f"#t{k}"
    d = e - s
    out_at = round(max(s + 0.75, e - 0.28), 3)
    js = [f'tl.set("{t}",{{autoAlpha:1}},{s:.3f});']
    if st == "stack":
        js += [
            f'tl.fromTo("{t} .p1",{{opacity:0,y:-28,letterSpacing:"0.12em"}},{{opacity:.96,y:0,letterSpacing:"0.02em",duration:.45,ease:"power3.out",stagger:.10}},{s + 0.08:.3f});',
            f'tl.fromTo("{t} .p2",{{opacity:0,scale:1.18}},{{opacity:.96,scale:1,duration:.58,ease:"power3.out"}},{s + 0.22:.3f});',
        ]
    elif st == "build":
        w2_at = round(s + min(0.45, d * 0.26), 3)
        js += [
            f'tl.fromTo("{t} .w0",{{opacity:0,scale:1.35,x:-50,color:"var(--accent)"}},{{opacity:1,scale:1,x:0,duration:.34,ease:"power3.out"}},{s + 0.05:.3f});',
            f'tl.to("{t} .w0",{{color:"#ffffff",duration:.22,ease:"power2.out"}},{w2_at:.3f});',
            f'tl.fromTo("{t} .w1",{{opacity:0,x:65}},{{opacity:1,x:0,duration:.38,ease:"power3.out"}},{w2_at:.3f});',
        ]
        if n_parts >= 3:
            js.append(f'tl.fromTo("{t} .w2",{{opacity:0,x:65}},{{opacity:1,x:0,duration:.38,ease:"power3.out"}},{w2_at + 0.16:.3f});')
    elif st == "split":
        js += [
            f'tl.fromTo("{t} .ozoom",{{opacity:0,scale:.35}},{{opacity:.92,scale:1.2,duration:.16,ease:"power2.out"}},{s:.3f});',
            f'tl.to("{t} .ozoom",{{opacity:0,scale:5.8,duration:.28,ease:"power3.in"}},{s + 0.16:.3f});',
            f'tl.fromTo("{t} .rb",{{opacity:0,scale:.25}},{{opacity:.55,scale:1.85,duration:.95,ease:"power2.out",stagger:.12}},{s + 0.12:.3f});',
            f'tl.to("{t} .rb",{{opacity:0,duration:.35}},{s + 0.85:.3f});',
            f'tl.fromTo("{t} .wl",{{opacity:0,x:90,scale:1.12}},{{opacity:1,x:0,scale:1,duration:.42,ease:"power3.out"}},{s + 0.18:.3f});',
            f'tl.fromTo("{t} .wr",{{opacity:0,x:-90,scale:1.12}},{{opacity:1,x:0,scale:1,duration:.42,ease:"power3.out"}},{s + 0.24:.3f});',
            f'tl.to("{t} .wl",{{x:-28,duration:{max(0.4, d - 0.5):.2f},ease:"none"}},{s + 0.60:.3f});',
            f'tl.to("{t} .wr",{{x:28,duration:{max(0.4, d - 0.5):.2f},ease:"none"}},{s + 0.60:.3f});',
        ]
    elif st == "outline":
        js += [
            f'tl.fromTo("{t} .rb",{{opacity:0,scale:.2}},{{opacity:.62,scale:1.9,duration:1.1,ease:"power2.out",stagger:.14}},{s + 0.06:.3f});',
            f'tl.to("{t} .rb",{{opacity:0,duration:.35}},{s + min(1.15, d * 0.72):.3f});',
            f'tl.fromTo("{t} .w1",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.36,ease:"power3.out"}},{s + 0.08:.3f});',
            f'tl.fromTo("{t} .w2",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.36,ease:"power3.out"}},{s + 0.24:.3f});',
        ]
        if has_alt and d >= 1.1:
            f1 = round(s + min(0.68, d * 0.36), 3)
            f2 = round(f1 + 0.24, 3)
            js += [
                f'tl.set("{t} .w2",{{opacity:0}},{f1:.3f});',
                f'tl.set("{t} .w2-alt",{{opacity:1}},{f1:.3f});',
                f'tl.set("{t} .w2-alt",{{opacity:0}},{f2:.3f});',
                f'tl.set("{t} .w2",{{opacity:1,color:"#ffffff"}},{f2:.3f});',
            ]
        else:
            js.append(f'tl.to("{t} .w2",{{color:"#ffffff",duration:.30,ease:"power1.out"}},{s + min(0.88, d * 0.45):.3f});')
    elif st == "echo":
        sw = min(0.88, d * 0.48)
        js += [
            f'tl.fromTo("{t} .ozoom",{{opacity:0,scale:.3}},{{opacity:.9,scale:1.15,duration:.14,ease:"power2.out"}},{s:.3f});',
            f'tl.to("{t} .ozoom",{{opacity:0,scale:5.5,duration:.22,ease:"power3.in"}},{s + 0.14:.3f});',
            f'tl.fromTo("{t} .side",{{opacity:0,y:240}},{{opacity:1,y:0,duration:.38,ease:"power3.out"}},{s + 0.08:.3f});',
            f'tl.fromTo("{t} .e",{{opacity:0,x:-70,skewX:-8}},{{opacity:(i)=>[1,.72,.42][i],x:0,duration:.28,ease:"power2.out",stagger:.06}},{s + 0.12:.3f});',
            f'tl.to("{t} .e, {t} .side",{{opacity:0,duration:.18}},{s + sw:.3f});',
            f'tl.fromTo("{t} .solid",{{opacity:0,scale:1.08}},{{opacity:1,scale:1,duration:.28,ease:"power3.out"}},{s + sw:.3f});',
        ]
    elif st == "bar-reveal":
        js += [
            f'tl.fromTo("{t} .br-line",{{scaleY:0}},{{scaleY:1,duration:.34,ease:"power3.out"}},{s + 0.05:.3f});',
            f'tl.fromTo("{t} .br-kick",{{opacity:0,x:-36}},{{opacity:1,x:0,duration:.35,ease:"power3.out"}},{s + 0.18:.3f});',
            f'tl.fromTo("{t} .br-main",{{opacity:0,x:-54}},{{opacity:1,x:0,duration:.42,ease:"power3.out"}},{s + 0.24:.3f});',
        ]
    elif st == "stamp":
        js += [
            f'tl.fromTo("{t} .st-box",{{opacity:0,scale:1.55,rotation:-4}},{{opacity:1,scale:1,rotation:-2,duration:.34,ease:"back.out(1.6)"}},{s + 0.08:.3f});',
        ]
    elif st == "cinema-sub":
        js += [
            f'tl.fromTo("{t} .cs-rule",{{scaleX:0}},{{scaleX:1,duration:.45,ease:"power2.out"}},{s + 0.08:.3f});',
            f'tl.fromTo("{t} .cs-top",{{opacity:0,y:14}},{{opacity:.92,y:0,duration:.40,ease:"power2.out"}},{s + 0.16:.3f});',
            f'tl.fromTo("{t} .cs-main",{{opacity:0,y:24,letterSpacing:"0.18em"}},{{opacity:1,y:0,letterSpacing:"0.08em",duration:.52,ease:"power3.out"}},{s + 0.22:.3f});',
        ]
    js.append(f'tl.to("{t}",{{autoAlpha:0,y:-12,duration:.24,ease:"power1.in"}},{out_at});')
    js.append(f'tl.set("{t}",{{autoAlpha:0}},{out_at + 0.24:.3f});')
    return js


def logo_html(brand, proj, dark=False):
    lid = "logo-dark" if dark else "logo"
    if brand.get("logo") and os.path.exists(os.path.join(proj, brand["logo"])):
        return f'<div id="{lid}" class="logo"><img src="{esc(brand["logo"])}" alt=""></div>'
    col = "#1d1d1f" if dark else "#ffffff"
    icon = (f'<svg width="54" height="46" viewBox="0 0 54 46" fill="none" stroke="{col}" stroke-width="3.2" '
            'stroke-linejoin="round" stroke-linecap="round"><path d="M4 18 L27 4 L50 18"/><path d="M10 18 V42 H44 V18"/>'
            '<path d="M21 42 V30 a6 6 0 0 1 12 0 V42"/><path d="M17 12 V7 M37 12 V7"/></svg>')
    script = f'<span class="lg-s">{esc(brand.get("script", ""))}</span>' if brand.get("script") else ""
    return (f'<div id="{lid}" class="logo{" dark" if dark else ""}">'
            f'<div class="lg-top">{icon}{script}</div><div class="lg-n">{esc(brand.get("name", ""))}</div></div>')


def end_html(brand, end_style="iris-rainbow", accent="#F5FF0F"):
    word = str(brand.get("end_word") or "MORE")
    size = fit(len(word), 300, 1250, 0.78)
    is_dark = end_style in ("dark-monogram", "dark-neon", "split-curtain")
    use_rainbow = end_style in ("iris-rainbow", "iris-clean", "wipe-bold")
    letters = []
    for i, ch in enumerate(word):
        if use_rainbow:
            c = END_PALETTE[i % len(END_PALETTE)]
        elif end_style == "dark-monogram":
            c = accent if i == 0 else "#F8F5EE"
        elif end_style == "dark-neon":
            c = accent if i % 2 == 1 else "#FFFFFF"
        else:
            c = "#FFFFFF" if is_dark else "#18181B"
        if ch.upper() == "O" and use_rainbow:
            letters.append('<span class="L ring-box"><span class="ring"></span><span class="ring-in"></span></span>')
        else:
            side = "L-left" if i == 0 else "L-right"
            letters.append(f'<span class="L {side}" style="color:{c}">{esc(ch)}</span>')
    left = f'<div class="es esl">{esc(brand["end_left"])}</div>' if brand.get("end_left") else ""
    right = f'<div class="es esr">{esc(brand["end_right"])}</div>' if brand.get("end_right") else ""
    lines = "".join(f"<div>{esc(x)}</div>" for x in [brand.get("url"), brand.get("hashtag")] if x)
    extra = ""
    if end_style == "wipe-bold":
        bands = "".join(f'<div class="band" style="background:{c}"></div>' for c in WIPE_COLORS)
        extra = f'<div id="wipe"><div id="wipe-in">{bands}</div></div>'
    elif end_style == "split-curtain":
        extra = '<div id="curt-l"></div><div id="curt-r"></div>'
    return (
        f'<div id="end" class="end-{esc(end_style)}">'
        f'<div class="end-glow"></div>'
        f'<div id="end-wrap"><div id="end-word" style="font-size:{size}px">{"".join(letters)}{left}{right}</div></div>'
        f'<div id="end-url">{lines}</div></div>{extra}'
    )


def compile_html(proj, style_override=None):
    sb = load_sb(proj)
    errs, _ = check(sb, proj)
    if errs:
        sys.exit("storyboard.json còn lỗi — chạy `build_promo.py check` để xem.")
    times, total = plan_times(sb, proj)
    total = round(total, 3)
    beats = sb["beats"]
    brand = sb.get("brand", {})
    look = resolve_look(sb, style_override=style_override)
    accent = look["accent"]
    grade = GRADES[look["grade"]]
    font_disp, font_ui, font_script = FONT_PACKS[look["font_pack"]]
    label_style = look["label_style"]
    end_style = look["end_style"]
    frame_mode = look["frame"]
    subtitles_on = sb.get("subtitles", True) is not False
    mp = os.path.join(proj, "assets", "shots.json")
    manifest = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}

    # --- lịch shot
    shots = []  # dict(n, start, end, shot, beat)
    n = 0
    end_at = None
    for k, b in enumerate(beats):
        s, e, _ = times[k]
        ss = b.get("shots") or []
        if b.get("end"):
            card = min(e - s, max(2.6, (e - s) * 0.58)) if ss else (e - s)
            end_at = round(e - card, 3)
            e = end_at
        if not ss or e - s < 0.05:
            n += len(ss)
            continue
        ws = [max(0.2, float(x.get("w", 1))) for x in ss]
        t = s
        for x, w in zip(ss, ws):
            n += 1
            d = (e - s) * w / sum(ws)
            shots.append({"n": n, "start": round(t, 3), "end": round(t + d, 3), "shot": x, "beat": k})
            t += d

    body, js, sfx_whoosh, sfx_hit = [], [], [], []
    whoosh_d = round(wav_dur(os.path.join(proj, "assets", "sfx_whoosh.wav")), 2)
    hit_d = round(wav_dur(os.path.join(proj, "assets", "sfx_hit.wav")), 2)
    last_shot_id = None
    for i, sh in enumerate(shots):
        x, nn = sh["shot"], sh["n"]
        tr = x.get("tr", "cut") if x.get("tr") in TRANSITIONS else "cut"
        if i == 0:
            tr = "cut"
        st = sh["start"] - (0.35 if tr == "dissolve" else 0)
        en = sh["end"]
        nxt = shots[i + 1] if i + 1 < len(shots) else None
        if nxt is None and end_at is not None:
            en = end_at + 0.72
            last_shot_id = f"#s{nn}"
        dur = round(en - st, 3)
        move = x.get("move") if x.get("move") in MOVES else AUTO_MOVES[(nn - 1) % len(AUTO_MOVES)]
        m = manifest.get(str(nn))
        track = 1 + (i % 2)
        if m and m["kind"] == "video":
            default_trim = 0.0 if m.get("sliced") else 0.3
            trim = float(x.get("trim", default_trim))
            if m["dur"] and trim + dur > m["dur"] - 0.05:
                trim = max(0.0, m["dur"] - dur - 0.05)
            media = (f'<video id="v{nn}" class="clip" src="{esc(m["file"])}" data-start="{st:.3f}" data-duration="{dur:.3f}" '
                     f'data-track-index="{track}" data-media-start="{trim:.2f}" muted playsinline></video>')
            amp = 1.0
        elif m:
            media = (f'<img id="v{nn}" class="clip" src="{esc(m["file"])}" data-start="{st:.3f}" data-duration="{dur:.3f}" '
                     f'data-track-index="{track}" alt="">')
            amp = 1.6
        else:
            hint = esc(x.get("prompt") or x.get("photo") or x.get("file") or "")[:120]
            media = (f'<div id="v{nn}" class="clip missing" data-start="{st:.3f}" data-duration="{dur:.3f}" '
                     f'data-track-index="{track}"><b>THIẾU HÌNH #{nn:02d}</b><span>{hint}</span></div>')
            amp = 0.5
        body.append(f'<div class="shot" id="s{nn}" style="z-index:{10 + i}"><div class="mv" id="m{nn}">{media}</div></div>')
        a = amp
        mv = {
            "push-in": ({"scale": 1.0}, {"scale": 1 + 0.09 * a}),
            "pull-out": ({"scale": 1 + 0.10 * a}, {"scale": 1.0}),
            "pan-left": ({"scale": 1.10, "x": 50 * a}, {"scale": 1.10, "x": -50 * a}),
            "pan-right": ({"scale": 1.10, "x": -50 * a}, {"scale": 1.10, "x": 50 * a}),
            "rise": ({"scale": 1.10, "y": 32 * a}, {"scale": 1.10, "y": -32 * a}),
            "still": ({"scale": 1.02}, {"scale": 1.045}),
        }[move]
        f0 = json.dumps(mv[0])
        f1 = dict(mv[1], duration=dur, ease="none")
        js.append(f'tl.fromTo("#m{nn}",{f0},{json.dumps(f1)},{st:.3f});')
        if tr == "dissolve":
            js.append(f'tl.fromTo("#s{nn}",{{opacity:0}},{{opacity:1,duration:.35,ease:"none"}},{st:.3f});')
        elif tr == "flash":
            js.append(f'tl.set("#flash",{{opacity:.88}},{sh["start"]:.3f});')
            js.append(f'tl.to("#flash",{{opacity:0,duration:.28,ease:"power2.out"}},{sh["start"]:.3f});')
        elif tr == "whip":
            prev = shots[i - 1]["n"]
            t_w = max(0.0, sh["start"] - 0.18)
            js.append(f'tl.to("#s{prev}",{{x:-820,filter:"blur(14px)",duration:.18,ease:"power2.in"}},{t_w:.3f});')
            js.append(f'tl.fromTo("#s{nn}",{{x:820,filter:"blur(14px)"}},{{x:0,filter:"blur(0px)",duration:.26,ease:"power3.out"}},{sh["start"]:.3f});')
            sfx_whoosh.append((t_w, 0.30))
        elif tr == "zoom-in":
            prev = shots[i - 1]["n"]
            t_z = max(0.0, sh["start"] - 0.16)
            js.append(f'tl.to("#s{prev}",{{scale:1.28,filter:"blur(8px)",duration:.16,ease:"power2.in"}},{t_z:.3f});')
            js.append(f'tl.fromTo("#s{nn}",{{scale:0.84,filter:"blur(8px)"}},{{scale:1,filter:"blur(0px)",duration:.24,ease:"power3.out"}},{sh["start"]:.3f});')
            sfx_whoosh.append((t_z, 0.26))

    # --- nhãn địa danh (gộp shot liền nhau trùng nhãn)
    labels = []
    for sh in shots:
        x = sh["shot"]
        key = tuple(str(x.get(f, "")) for f in ("place_vi", "note_vi", "place_en", "note_en"))
        if not any(key):
            continue
        if labels and labels[-1]["key"] == key and abs(labels[-1]["end"] - sh["start"]) < 0.01:
            labels[-1]["end"] = sh["end"]
        else:
            labels.append({"key": key, "start": sh["start"], "end": sh["end"]})
    for j, lb in enumerate(labels):
        pv, nv, pe, ne = lb["key"]
        lid = f"lb{j}"
        left = (f'<div class="lab lab-l"><div class="pl">{esc(pv)}</div>' + (f'<div class="nt">{esc(nv)}</div>' if nv else "") + "</div>") if pv else ""
        right = (f'<div class="lab lab-r"><div class="pl">{esc(pe)}</div>' + (f'<div class="nt">{esc(ne)}</div>' if ne else "") + "</div>") if pe else ""
        body.append(f'<div class="labs labstyle-{esc(label_style)}" id="{lid}">{left}{right}</div>')
        js.append(f'tl.fromTo("#{lid}",{{autoAlpha:0,y:10}},{{autoAlpha:1,y:0,duration:.3,ease:"power2.out"}},{lb["start"] + 0.12:.3f});')
        lx = max(lb["start"] + 0.5, lb["end"] - 0.2)
        js.append(f'tl.to("#{lid}",{{autoAlpha:0,duration:.2}},{lx:.3f});')
        js.append(f'tl.set("#{lid}",{{autoAlpha:0}},{lx + 0.2:.3f});')

    def has_label_during(a0, a1):
        return any(lb["start"] < a1 and lb["end"] > a0 for lb in labels)

    # --- tiêu đề + phụ đề
    for k, b in enumerate(beats):
        s, e, sen = times[k]
        if b.get("end") and end_at is not None:
            e = end_at
        th, st = title_html(k, b)
        if th and e - s > 0.55:
            body.append(th)
            js += title_js(k, st, s, e, has_alt=bool(b.get("title_alt")), n_parts=len(parts(b.get("title"))))
            sfx_whoosh.append((s + 0.03, 0.34))
            if st in ("build", "echo", "split", "outline", "stamp", "bar-reveal"):
                sfx_hit.append((s + 0.08, 0.36))
        sub = b.get("sub", vo_text(b) if subtitles_on else "-")
        if sub and sub != "-":
            a0 = float(sen["start"]) - 0.05 if sen else s + 0.1
            a1 = min(float(sen["end"]) + 0.35, e - 0.05) if sen else e - 0.15
            if b.get("end") and end_at is not None and sen:
                a1 = min(float(sen["end"]) + 0.35, end_at + 0.4)
            if a1 > a0 + 0.3:
                sub_cls = "sub sub-raised" if has_label_during(a0, a1) else "sub"
                body.append(f'<div class="{sub_cls}" id="sub{k}">{esc(sub)}</div>')
                js.append(f'tl.fromTo("#sub{k}",{{autoAlpha:0}},{{autoAlpha:1,duration:.18}},{a0:.3f});')
                js.append(f'tl.to("#sub{k}",{{autoAlpha:0,duration:.18}},{a1:.3f});')
                js.append(f'tl.set("#sub{k}",{{autoAlpha:0}},{a1 + 0.18:.3f});')

    # --- logo + màn kết (6 phong cách chuyển kết khác nhau theo end_style)
    logo_in = round(times[1][0] + 0.1, 3) if len(times) > 1 and beats[0].get("title_style") == "stack" else 0.25
    body.append(logo_html(brand, proj))
    js.append(f'tl.fromTo("#logo",{{autoAlpha:0}},{{autoAlpha:1,duration:.45}},{logo_in:.3f});')
    if end_at is not None:
        end_is_dark = end_style in ("dark-monogram", "dark-neon", "split-curtain")
        body.append(end_html(brand, end_style=end_style, accent=accent))
        if not end_is_dark:
            body.append(logo_html(brand, proj, dark=True))
        rest = max(1.0, total - end_at)
        iris_t = round(end_at, 3)
        if end_style in ("iris-rainbow", "iris-clean") and last_shot_id:
            ew = str(brand.get("end_word") or "MORE").upper()
            oi = ew.find("O")
            ox = round(50 + ((oi + 0.5) / len(ew) - 0.5) * 44, 1) if (oi >= 0 and ew) else 50.0
            js += [
                f'tl.set("#end",{{autoAlpha:1}},{iris_t:.3f});',
                f'tl.set("{last_shot_id}",{{zIndex:710,clipPath:"circle(1250px at {ox}% 42%)"}},{iris_t:.3f});',
                f'tl.to("{last_shot_id}",{{clipPath:"circle(96px at {ox}% 42%)",duration:.58,ease:"power3.inOut"}},{iris_t:.3f});',
                f'tl.to("{last_shot_id}",{{opacity:0,duration:.18,ease:"power1.out"}},{iris_t + 0.54:.3f});',
            ]
        elif end_style == "wipe-bold":
            w0 = max(0.0, iris_t - 0.45)
            js += [
                f'tl.set("#wipe",{{autoAlpha:1}},{w0:.3f});',
                f'tl.fromTo("#wipe-in",{{x:2400}},{{x:-4300,duration:1.15,ease:"power1.inOut"}},{w0:.3f});',
                f'tl.set("#wipe",{{autoAlpha:0}},{w0 + 1.15:.3f});',
                f'tl.set("#end",{{autoAlpha:1}},{iris_t:.3f});',
            ]
        elif end_style == "split-curtain":
            js += [
                f'tl.set("#curt-l, #curt-r",{{autoAlpha:1}},{iris_t:.3f});',
                f'tl.fromTo("#curt-l",{{x:-960}},{{x:0,duration:.42,ease:"power3.inOut"}},{iris_t:.3f});',
                f'tl.fromTo("#curt-r",{{x:960}},{{x:0,duration:.42,ease:"power3.inOut"}},{iris_t:.3f});',
                f'tl.set("#end",{{autoAlpha:1}},{iris_t + 0.40:.3f});',
                f'tl.set("#curt-l, #curt-r",{{autoAlpha:0}},{iris_t + 0.44:.3f});',
            ]
        else:
            js.append(f'tl.fromTo("#end",{{autoAlpha:0}},{{autoAlpha:1,duration:.45,ease:"power2.out"}},{iris_t:.3f});')
        if not end_is_dark:
            js += [
                f'tl.set("#logo",{{autoAlpha:0}},{iris_t + 0.28:.3f});',
                f'tl.fromTo("#logo-dark",{{autoAlpha:0}},{{autoAlpha:1,duration:.35}},{iris_t + 0.30:.3f});',
            ]
        else:
            js.append(f'tl.set("#logo",{{zIndex:730}},{iris_t:.3f});')
        js += [
            f'tl.fromTo("#end-word .ring-box",{{opacity:0,scale:.45}},{{opacity:1,scale:1,duration:.45,ease:"back.out(1.5)"}},{iris_t + 0.22:.3f});',
            f'tl.fromTo("#end-word .L-left",{{opacity:0,x:80,scale:.7}},{{opacity:1,x:0,scale:1,duration:.48,ease:"back.out(1.6)"}},{iris_t + 0.42:.3f});',
            f'tl.fromTo("#end-word .L-right",{{opacity:0,x:-80,scale:.7}},{{opacity:1,x:0,scale:1,duration:.48,ease:"back.out(1.6)",stagger:.07}},{iris_t + 0.44:.3f});',
            f'tl.fromTo("#end-word .ring",{{rotation:0}},{{rotation:220,duration:{rest:.2f},ease:"none"}},{iris_t + 0.20:.3f});',
            f'tl.fromTo("#end-word",{{scale:1}},{{scale:1.04,duration:{rest:.2f},ease:"none"}},{iris_t + 0.30:.3f});',
            f'tl.fromTo("#end .es",{{opacity:0,y:18}},{{opacity:1,y:0,duration:.40,stagger:.10}},{iris_t + 0.68:.3f});',
            f'tl.fromTo("#end-url div",{{opacity:0,y:22}},{{opacity:1,y:0,duration:.42,stagger:.10}},{iris_t + 0.82:.3f});',
        ]
        sfx_whoosh.append((iris_t, 0.42))
        sfx_hit.append((iris_t + 0.45, 0.38))

    audio = []
    if os.path.exists(os.path.join(proj, "assets", "mix.wav")):
        audio.append(f'<audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total}" data-track-index="9" data-volume="1"></audio>')
    elif os.path.exists(os.path.join(proj, "assets", "vo.wav")):
        audio.append(f'<audio id="vo" src="assets/vo.wav" data-start="0" data-duration="{total}" data-track-index="9" data-volume="1"></audio>')
    track_idx = 20
    if os.path.exists(os.path.join(proj, "assets", "sfx_whoosh.wav")):
        for j, (t, vol) in enumerate(sorted(sfx_whoosh)):
            t = max(0.0, t)
            d = min(whoosh_d, total - t)
            if d > 0.1:
                audio.append(f'<audio id="fxw{j}" src="assets/sfx_whoosh.wav" data-start="{t:.3f}" data-duration="{d:.2f}" '
                             f'data-track-index="{track_idx}" data-volume="{vol}"></audio>')
                track_idx += 1
    if os.path.exists(os.path.join(proj, "assets", "sfx_hit.wav")):
        for j, (t, vol) in enumerate(sorted(sfx_hit)):
            t = max(0.0, t)
            d = min(hit_d, total - t)
            if d > 0.1:
                audio.append(f'<audio id="fxh{j}" src="assets/sfx_hit.wav" data-start="{t:.3f}" data-duration="{d:.2f}" '
                             f'data-track-index="{track_idx}" data-volume="{vol}"></audio>')
                track_idx += 1

    css = (CSS
           .replace("__ACCENT__", accent)
           .replace("__GRADE__", grade)
           .replace("__FONT_DISP__", font_disp)
           .replace("__FONT_UI__", font_ui)
           .replace("__FONT_SCRIPT__", font_script))
    cinema_bars = '<div class="cbar cbar-t"></div><div class="cbar cbar-b"></div>' if frame_mode == "cinema" else ""
    root_cls = ' class="frame-cinema"' if frame_mode == "cinema" else ""
    page = f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{esc(sb.get("title", "Promo City Montage"))}</title>
<style>
{css}
</style>
</head>
<body>
<div id="root"{root_cls} data-composition-id="root" data-start="0" data-duration="{total}" data-width="1920" data-height="1080">
{chr(10).join(body)}
<div id="vig"></div>
{cinema_bars}
<div id="flash"></div>
{chr(10).join(audio)}
</div>
<script src="assets/gsap.min.js"></script>
<script>
(function () {{
  const tl = gsap.timeline({{ paused: true }});
{chr(10).join("  " + x for x in js)}
  tl.to({{}}, {{ duration: 0.01 }}, {total});
  window.__timelines = window.__timelines || {{}};
  window.__timelines["root"] = tl;
}})();
</script>
</body>
</html>
"""
    open(os.path.join(proj, "index.html"), "w", encoding="utf-8").write(page)
    miss = [sh["n"] for sh in shots if str(sh["n"]) not in manifest]
    print(f"Đã biên dịch index.html [{look['style']} | {look['font_pack']} | {look['label_style']} | {look['end_style']}]: "
          f"{total:.2f}s, {len(beats)} beat, {len(shots)} shot"
          + (f", THIẾU HÌNH {len(miss)} shot" if miss else ""))
    for k, b in enumerate(beats):
        s, e, _ = times[k]
        print(f"  beat {k + 1:02d} {s:6.2f}-{e:6.2f}s  {len(b.get('shots') or [])} shot  {vo_text(b)[:50]}")


CSS = r"""
@font-face { font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-Medium.ttf") format("truetype"); font-weight: 500; }
@font-face { font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-Bold.ttf") format("truetype"); font-weight: 700; }
@font-face { font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-ExtraBold.ttf") format("truetype"); font-weight: 800; }
@font-face { font-family: "Barlow Condensed"; src: url("assets/fonts/BarlowCondensed-Bold.ttf") format("truetype"); font-weight: 700; }
@font-face { font-family: "Barlow Condensed"; src: url("assets/fonts/BarlowCondensed-ExtraBold.ttf") format("truetype"); font-weight: 800; }
@font-face { font-family: "IBM Plex Mono"; src: url("assets/fonts/IBMPlexMono-Regular.ttf") format("truetype"); font-weight: 500; }
@font-face { font-family: "IBM Plex Mono"; src: url("assets/fonts/IBMPlexMono-Bold.ttf") format("truetype"); font-weight: 700; }
@font-face { font-family: "Inter"; src: url("assets/fonts/Inter.ttf") format("truetype"); font-weight: 400 800; }
@font-face { font-family: "Dancing Script"; src: url("assets/fonts/DancingScript.ttf") format("truetype"); font-weight: 400 700; }
:root { --accent: __ACCENT__; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 1920px; height: 1080px; overflow: hidden; background: #000; font-family: "__FONT_UI__", "Be Vietnam Pro", sans-serif; color: #fff; -webkit-font-smoothing: antialiased; }
#root { position: relative; width: 1920px; height: 1080px; overflow: hidden; background: #000; }
.shot { position: absolute; inset: 0; width: 1920px; height: 1080px; overflow: hidden; }
.mv { position: absolute; inset: 0; width: 1920px; height: 1080px; transform-origin: 50% 50%; filter: __GRADE__; }
.mv video, .mv img { position: absolute; inset: 0; width: 1920px; height: 1080px; object-fit: cover; }
.missing { position: absolute; inset: 0; background: linear-gradient(135deg, #1b1f27, #343b48); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 18px; }
.missing b { font-size: 64px; font-weight: 800; color: #ff6b6b; }
.missing span { font-size: 28px; color: #cfd6e4; max-width: 1400px; text-align: center; line-height: 1.4; }
#vig { position: absolute; inset: 0; z-index: 200; pointer-events: none;
  background: radial-gradient(ellipse at center, rgba(0,0,0,0) 58%, rgba(0,0,0,.38) 100%),
              linear-gradient(to bottom, rgba(0,0,0,.28) 0, rgba(0,0,0,0) 190px, rgba(0,0,0,0) 800px, rgba(0,0,0,.42) 1080px); }
.cbar { position: absolute; left: 0; right: 0; height: 74px; background: #070709; z-index: 260; pointer-events: none; }
.cbar-t { top: 0; }
.cbar-b { bottom: 0; }
.frame-cinema .logo { top: 96px; }
#flash { position: absolute; inset: 0; z-index: 650; opacity: 0; pointer-events: none;
  background: radial-gradient(circle at 55% 45%, rgba(255,255,240,.98) 0%, rgba(255,236,170,.85) 45%, rgba(255,190,90,.55) 100%); }
.logo { position: absolute; left: 92px; top: 56px; z-index: 500; opacity: 0; color: #fff; }
.logo img { height: 92px; width: auto; display: block; }
.logo .lg-top { display: flex; align-items: flex-end; gap: 4px; height: 50px; }
.logo .lg-s { font-family: "__FONT_SCRIPT__", "Dancing Script", cursive; font-weight: 700; font-size: 38px; line-height: 1.2; margin-left: -6px; transform: translateY(6px) rotate(-4deg); }
.logo .lg-n { font-family: "__FONT_DISP__", "Be Vietnam Pro", sans-serif; font-weight: 800; font-size: 27px; letter-spacing: -0.3px; line-height: 1.25; margin-top: 2px; }
.logo.dark { color: #1d1d1f; z-index: 720; }
.logo.dark .lg-s { color: #E4262C; }
.tt { position: absolute; z-index: 400; opacity: 0; visibility: hidden; font-family: "__FONT_DISP__", "Be Vietnam Pro", sans-serif; font-weight: 800; text-transform: uppercase; color: #fff; line-height: 1.15; white-space: nowrap; text-shadow: 0 4px 30px rgba(0,0,0,.18); }
.tt-stack { left: 0; right: 0; top: 44px; text-align: center; }
.tt-stack .p1 { line-height: 1.1; }
.tt-stack .p2 { line-height: 0.95; margin-top: -4px; }
.tt-build .build-row { display: flex; gap: .26em; }
.tt-build.pos-top-left { left: 112px; top: 154px; }
.tt-build.pos-top { left: 0; right: 0; top: 154px; display: flex; justify-content: center; }
.tt-build.pos-center { left: 0; right: 0; top: 390px; display: flex; justify-content: center; }
.tt-split { inset: 0; color: __ACCENT__; }
.tt-split .split-row { position: absolute; left: 0; right: 0; top: 365px; display: flex; justify-content: center; align-items: center; text-shadow: 0 4px 24px rgba(0,0,0,.28); }
.tt-outline { inset: 0; }
.tt-outline .outline-row { position: absolute; left: 0; right: 0; top: 350px; text-align: center; }
.tt-outline .w2-wrap { position: relative; display: inline-block; }
.tt-outline .w2 { color: transparent; -webkit-text-stroke: 4px #fff; }
.tt-outline .w2-alt { position: absolute; left: 0; top: 0; color: __ACCENT__; opacity: 0; white-space: nowrap; }
.ozoom { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); font-size: 620px; font-weight: 800; line-height: 1; color: transparent; -webkit-text-stroke: 34px __ACCENT__; opacity: 0; pointer-events: none; }
.ring-burst { position: absolute; left: 50%; top: 48%; width: 0; height: 0; pointer-events: none; }
.ring-burst .rb { position: absolute; left: -260px; top: -260px; width: 520px; height: 520px; border-radius: 50%; border: 3px solid __ACCENT__; opacity: 0; }
.tt-echo { inset: 0; }
.tt-echo .e { position: absolute; color: transparent; -webkit-text-stroke: 3.5px __ACCENT__; font-style: italic; }
.tt-echo .side { position: absolute; left: 36px; top: 1015px; transform-origin: 0 0; transform: rotate(-90deg); color: __ACCENT__; line-height: 1; }
.tt-echo .solid { position: absolute; left: 112px; top: 210px; color: #fff; }
.tt-bar { left: 112px; top: 360px; display: flex; align-items: stretch; gap: 32px; }
.tt-bar .br-line { width: 12px; background: __ACCENT__; transform-origin: top center; border-radius: 3px; }
.tt-bar .br-kick { font-family: "__FONT_UI__", sans-serif; font-size: 34px; font-weight: 700; letter-spacing: .22em; color: __ACCENT__; margin-bottom: 10px; }
.tt-bar .br-main { line-height: 1.02; color: #fff; }
.tt-stamp { left: 0; right: 0; top: 375px; text-align: center; }
.tt-stamp .st-box { display: inline-block; padding: 14px 48px; background: __ACCENT__; color: #0E0F12; text-shadow: none; box-shadow: 0 18px 48px rgba(0,0,0,.38); }
.tt-cinema { left: 0; right: 0; top: 380px; text-align: center; display: flex; flex-direction: column; align-items: center; gap: 18px; }
.tt-cinema .cs-top { font-family: "__FONT_UI__", sans-serif; font-size: 30px; font-weight: 500; letter-spacing: .35em; color: __ACCENT__; }
.tt-cinema .cs-rule { width: 220px; height: 2px; background: __ACCENT__; }
.tt-cinema .cs-main { font-weight: 800; letter-spacing: .08em; color: #fff; }
.sub { position: absolute; left: 220px; right: 220px; top: 928px; z-index: 450; text-align: center; font-size: 36px; font-weight: 500; line-height: 1.35; color: #fff; opacity: 0; visibility: hidden; text-shadow: 0 2px 12px rgba(0,0,0,.72), 0 0 3px rgba(0,0,0,.55); }
.sub-raised { top: 836px; }
.labs { position: absolute; inset: 0; z-index: 300; opacity: 0; visibility: hidden; pointer-events: none; }
.lab { position: absolute; top: 956px; font-style: italic; text-shadow: 0 2px 10px rgba(0,0,0,.72); max-width: 620px; }
.lab-l { left: 92px; }
.lab-r { right: 92px; text-align: right; }
.lab .pl { font-size: 25px; font-weight: 700; line-height: 1.28; }
.lab .nt { font-size: 18px; font-weight: 500; line-height: 1.32; opacity: .92; margin-left: 16px; }
.lab-r .nt { margin-left: 0; }
.labstyle-glass-pill .lab { top: 936px; font-style: normal; background: rgba(12,18,22,.56); border: 1px solid rgba(255,255,255,.26); backdrop-filter: blur(10px); padding: 12px 24px; border-radius: 999px; }
.labstyle-glass-pill .lab .nt { margin-left: 0; font-size: 16px; color: __ACCENT__; }
.labstyle-minimal-line .lab { top: 912px; font-style: normal; border-left: 3px solid __ACCENT__; padding-left: 16px; }
.labstyle-minimal-line .lab-r { border-left: none; border-right: 3px solid __ACCENT__; padding-left: 0; padding-right: 16px; }
.labstyle-minimal-line .lab .pl { font-size: 24px; letter-spacing: .06em; text-transform: uppercase; }
.labstyle-minimal-line .lab .nt { margin-left: 0; font-size: 17px; opacity: .82; }
.labstyle-hud-tag .lab { top: 934px; font-style: normal; font-family: "IBM Plex Mono", monospace; background: rgba(6,10,18,.72); border: 1px solid __ACCENT__; padding: 10px 18px; }
.labstyle-hud-tag .lab .pl { font-size: 21px; color: __ACCENT__; letter-spacing: .04em; }
.labstyle-hud-tag .lab .nt { margin-left: 0; font-size: 15px; color: #e2e8f0; }
.labstyle-stamp-badge .lab { top: 936px; font-style: normal; background: __ACCENT__; color: #111; padding: 10px 20px; text-shadow: none; }
.labstyle-stamp-badge .lab .pl { font-size: 24px; font-weight: 800; color: #111; }
.labstyle-stamp-badge .lab .nt { margin-left: 0; font-size: 16px; color: #222; opacity: 1; }
#end { position: absolute; inset: 0; z-index: 700; background: #fff; opacity: 0; visibility: hidden; }
#end.end-iris-clean { background: #FAF7F0; }
#end.end-dark-monogram { background: radial-gradient(circle at 50% 42%, #1C1B18 0%, #09090B 72%); }
#end.end-dark-neon { background: radial-gradient(circle at 50% 42%, #0C1B2E 0%, #05070D 74%); }
#end.end-split-curtain { background: #0E131D; }
#end.end-wipe-bold { background: #FFFDF7; }
#end .end-glow { display: none; position: absolute; left: 50%; top: 44%; width: 780px; height: 780px; transform: translate(-50%,-50%); border-radius: 50%; pointer-events: none; }
#end.end-dark-neon .end-glow { display: block; background: radial-gradient(circle, rgba(0,240,255,.22) 0%, rgba(0,240,255,0) 68%); }
#end.end-dark-monogram .end-glow { display: block; background: radial-gradient(circle, rgba(232,198,124,.16) 0%, rgba(232,198,124,0) 65%); }
#end-wrap { position: absolute; left: 0; right: 0; top: 278px; display: flex; justify-content: center; }
#end-word { position: relative; display: flex; align-items: center; height: 1.15em; font-family: "__FONT_DISP__", "Be Vietnam Pro", sans-serif; font-weight: 800; line-height: 1.15; letter-spacing: -0.01em; }
#end-word .L { display: inline-block; }
#end-word .ring-box { position: relative; width: .78em; height: .78em; margin: 0 .04em; display: inline-flex; align-items: center; justify-content: center; }
#end-word .ring { position: absolute; inset: 0; border-radius: 50%;
  background: conic-gradient(#E8232A 0deg, #F7931E 55deg, #FFC20E 110deg, #2DB34A 165deg, #16A085 215deg, #1E90D6 265deg, #8E44AD 315deg, #E8232A 360deg);
  -webkit-mask: radial-gradient(circle, transparent 42%, #000 43%); mask: radial-gradient(circle, transparent 42%, #000 43%); }
#end-word .ring-in { position: absolute; inset: 14%; border-radius: 50%; border: 3px solid rgba(255,255,255,.85); pointer-events: none; }
#end .es { position: absolute; top: 90%; font-family: "__FONT_SCRIPT__", "Dancing Script", cursive; font-weight: 700; font-size: .31em; line-height: 1.2; white-space: nowrap; }
#end .esl { left: .08em; color: #E8232A; }
#end .esr { right: .08em; color: #16A085; }
#end.end-dark-monogram .esl, #end.end-dark-monogram .esr,
#end.end-dark-neon .esl, #end.end-dark-neon .esr,
#end.end-split-curtain .esl, #end.end-split-curtain .esr { color: __ACCENT__; }
#end-url { position: absolute; left: 0; right: 0; top: 826px; text-align: center; color: #1d1d1f; font-size: 44px; font-weight: 500; letter-spacing: .04em; line-height: 1.32; }
#end.end-dark-monogram #end-url, #end.end-dark-neon #end-url, #end.end-split-curtain #end-url { color: #F1F5F9; }
#wipe { position: absolute; inset: 0; z-index: 800; overflow: hidden; pointer-events: none; opacity: 0; visibility: hidden; }
#wipe-in { position: absolute; top: -100px; left: 0; height: 1280px; width: 3700px; display: flex; transform: translateX(2400px); }
#wipe-in .band { flex: 0 0 620px; height: 100%; transform: skewX(-14deg); margin-right: -4px; }
#curt-l, #curt-r { position: absolute; top: 0; bottom: 0; width: 964px; background: #0E131D; z-index: 760; opacity: 0; visibility: hidden; pointer-events: none; }
#curt-l { left: 0; border-right: 4px solid __ACCENT__; }
#curt-r { right: 0; border-left: 4px solid __ACCENT__; }
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "plan", "script", "timing", "prompts", "footage", "html"])
    ap.add_argument("project")
    ap.add_argument("--no-photo", action="store_true", help="footage: không tự tìm ảnh Wikimedia")
    ap.add_argument("--no-stock", action="store_true", help="footage: không tự tìm stock video internet")
    ap.add_argument("--footage-dir", help="Thư mục chứa clip/ảnh quay thật của người dùng")
    ap.add_argument("--auto-slice", action="store_true", help="Tự cắt nhiều đoạn không trùng từ các clip trong thư mục để lấp đủ shot")
    ap.add_argument("--style", choices=list(STYLE_PRESETS.keys()), help="Chọn gói phong cách đồ họa (mặc định vibrant-city)")
    ap.add_argument("--seed", help="plan: mã seed xoay vòng phong cách chống trùng lặp")
    a = ap.parse_args()
    proj = os.path.abspath(a.project)
    if a.cmd == "check":
        cmd_check(proj)
    elif a.cmd == "plan":
        cmd_plan(proj, style_name=a.style, seed=a.seed)
    elif a.cmd == "script":
        cmd_script(proj)
    elif a.cmd == "timing":
        cmd_timing(proj)
    elif a.cmd == "prompts":
        cmd_prompts(proj, footage_dir=a.footage_dir, auto_slice=a.auto_slice)
    elif a.cmd == "footage":
        cmd_footage(proj, no_photo=a.no_photo, no_stock=a.no_stock, footage_dir=a.footage_dir, auto_slice=a.auto_slice)
    else:
        compile_html(proj, style_override=a.style)


if __name__ == "__main__":
    main()
