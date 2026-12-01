#!/usr/bin/env python3
"""Engine cho preset `promo-city-montage` (montage quảng bá thành phố / điểm đến kiểu "MORE ...").

AI chỉ viết `storyboard.json`; engine lo phần còn lại. Các lệnh con:

  python build_promo.py check    <dự-án>   kiểm tra storyboard.json, in lỗi + cách sửa
  python build_promo.py script   <dự-án>   xuất script.json cho build_voiceover.py (giọng VieNeu)
  python build_promo.py timing   <dự-án>   (chỉ khi "narration": false) tạo assets/timing.json từ "dur"
  python build_promo.py prompts  <dự-án>   ghi footage_prompts.txt cho muse.py batch (shot có "prompt" mà chưa có file)
  python build_promo.py footage  <dự-án>   gom hình: file của người dùng / footage/NN_*.mp4 / ảnh Wikimedia ("photo")
                                           -> chuẩn hóa vào assets/video/NN.mp4, assets/img/shotNN.jpg + FOOTAGE.md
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

W, H = 1920, 1080
VIDEO_EXT = (".mp4", ".mov", ".webm", ".mkv", ".m4v")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")
TITLE_STYLES = ["stack", "build", "split", "outline", "echo", "none"]
MOVES = ["push-in", "pull-out", "pan-left", "pan-right", "rise", "still"]
AUTO_MOVES = ["push-in", "pan-right", "pull-out", "pan-left", "rise"]
TRANSITIONS = ["cut", "flash", "dissolve", "whip"]
PAUSES = {"short": 0.7, "long": 1.2}
LEAD, TAIL = 0.4, 1.8
GRADES = {
    "warm": "contrast(1.06) saturate(1.14) sepia(0.10) brightness(1.02)",
    "teal": "contrast(1.10) saturate(1.08) hue-rotate(-8deg) brightness(1.01)",
    "film": "contrast(1.12) saturate(0.90) sepia(0.08)",
    "clean": "none",
}
END_PALETTE = ["#E4262C", "#F7931E", "#8E44AD", "#1E90D6", "#16A085", "#2DB34A"]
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
        return max(0.3, float(p))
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
        if len(shots) > 4:
            warns.append(f"{tag}: {len(shots)} shot — quá dày, nên tách thành 2 beat (tối đa 4).")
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
            if not (s.get("file") or s.get("prompt") or s.get("photo")):
                errs.append(f"{sid}: cần ít nhất một nguồn hình: \"file\", \"prompt\" (clip AI) hoặc \"photo\" (tìm ảnh Wikimedia).")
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
    if nshots < 8:
        warns.append(f"Chỉ có {nshots} shot — montage quảng bá cần nhiều cảnh (≈ 1 shot / 1,5–2,5 s).")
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


def cmd_prompts(proj):
    sb = load_sb(proj)
    lines = []
    for n, _, s in shot_list(sb):
        if s.get("prompt") and not user_file(proj, s) and not find_numbered(os.path.join(proj, "footage"), n):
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


def normalize(src, dst, kind):
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return True
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if kind == "video":
        return ff(["-i", src, "-t", "15", "-an", "-vf",
                   "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,fps=30",
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "veryfast",
                   "-movflags", "+faststart", dst])
    tmp = dst + ".tmp.jpg"
    ok = ff(["-i", src, "-vf", "scale=2112:1188:force_original_aspect_ratio=increase,crop=2112:1188",
             "-q:v", "3", "-frames:v", "1", tmp])
    if ok:
        os.replace(tmp, dst)
    return ok


def cmd_footage(proj, no_photo=False):
    sb = load_sb(proj)
    sys.path.insert(0, SHARED)
    manifest, rows, missing = {}, [], []
    foot = os.path.join(proj, "footage")
    for n, k, s in shot_list(sb):
        src, origin, credit = user_file(proj, s), "file", ""
        if not src:
            src, origin = find_numbered(foot, n), "footage/"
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
            rows.append(f"| {n:02d} | {k + 1} | THIẾU | — | {esc(s.get('prompt') or s.get('photo') or '')[:70]} |")
            continue
        kind = "video" if src.lower().endswith(VIDEO_EXT) else "image"
        dst = os.path.join(proj, "assets", "video", f"{n:02d}.mp4") if kind == "video" else \
            os.path.join(proj, "assets", "img", f"shot{n:02d}.jpg")
        if not normalize(src, dst, kind):
            missing.append(n)
            continue
        rel = os.path.relpath(dst, proj).replace(os.sep, "/")
        manifest[str(n)] = {"kind": kind, "file": rel, "dur": ffprobe_dur(dst) if kind == "video" else 0,
                            "origin": origin, "credit": credit}
        rows.append(f"| {n:02d} | {k + 1} | `{rel}` | {origin} | {esc(credit)[:90]} |")
    json.dump(manifest, open(os.path.join(proj, "assets", "shots.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    md = ["# FOOTAGE — hình dùng cho từng shot", "",
          "Thay hình: chép clip/ảnh mới vào `footage/` với tên `NN_ten.mp4` (NN = số shot), "
          "hoặc sửa \"file\" trong storyboard.json, rồi chạy lại `run_promo.py <slug>`.", "",
          "| Shot | Beat | File | Nguồn | Ghi công |", "|---|---|---|---|---|", *rows]
    if missing:
        md += ["", f"**Còn thiếu {len(missing)} shot:** " + ", ".join(f"#{m:02d}" for m in missing)
               + " — đang hiện ô tối kèm chữ THIẾU HÌNH."]
    open(os.path.join(proj, "FOOTAGE.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"Footage: {len(manifest)} shot có hình, {len(missing)} thiếu → FOOTAGE.md")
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
        s2 = fit(len(big), 380, 1640)
        rows = "".join(f'<div class="p p1" style="font-size:{fit(len(p), 150, 1640)}px">{esc(p)}</div>' for p in top)
        return f'<div class="tt tt-stack" id="{tid}">{rows}<div class="p p2" style="font-size:{s2}px">{esc(big)}</div></div>', st
    if st == "build":
        n = sum(len(p) for p in ps) + len(ps) - 1
        fs = fit(n, 200, 1680)
        sp = "".join(f'<span class="w">{esc(p)}</span>' for p in ps)
        pos = b.get("title_pos", "top-left")
        return f'<div class="tt tt-build pos-{esc(pos)}" id="{tid}" style="font-size:{fs}px">{sp}</div>', st
    if st == "split":
        gap = int(b.get("gap", 170))
        n = len(ps[0]) + len(ps[1])
        fs = fit(n, 175, 1700 - gap)
        return (f'<div class="tt tt-split" id="{tid}" style="font-size:{fs}px;gap:{gap}px">'
                f'<span class="w wl">{esc(ps[0])}</span><span class="w wr">{esc(ps[1])}</span></div>'), st
    if st == "outline":
        n = len(ps[0]) + len(ps[1]) + 1
        fs = fit(n, 165, 1640)
        return (f'<div class="tt tt-outline" id="{tid}" style="font-size:{fs}px">'
                f'<span class="w w1">{esc(ps[0])}</span> <span class="w w2">{esc(ps[1])}</span></div>'), st
    if st == "echo":
        line = " ".join(ps)
        fs = fit(len(line), 150, 1560)
        side = ps[-1]
        sfs = fit(len(side), 150, 1000)
        echoes = "".join(f'<div class="e e{i}" style="top:{250 + i * int(fs * 0.5)}px;left:{170 + i * 26}px">{esc(line)}</div>'
                         for i in range(3))
        return (f'<div class="tt tt-echo" id="{tid}" style="font-size:{fs}px">'
                f'<div class="side" style="font-size:{sfs}px">{esc(side)}</div>{echoes}'
                f'<div class="solid">{esc(line)}</div></div>'), st
    return "", "none"


def title_js(k, st, s, e):
    t = f"#t{k}"
    d = e - s
    out_at = round(max(s + 0.9, e - 0.32), 3)
    js = [f'tl.set("{t}",{{autoAlpha:1}},{s:.3f});']
    if st == "stack":
        js += [f'tl.fromTo("{t} .p1",{{opacity:0,y:-36}},{{opacity:1,y:0,duration:.5,ease:"power3.out",stagger:.12}},{s + 0.12:.3f});',
               f'tl.fromTo("{t} .p2",{{opacity:0,scale:1.22}},{{opacity:1,scale:1,duration:.65,ease:"power3.out"}},{s + 0.35:.3f});']
    elif st == "build":
        js += [f'tl.fromTo("{t} .w",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:.45,ease:"power3.out",stagger:{min(0.55, d / 4):.2f}}},{s + 0.12:.3f});']
    elif st == "split":
        js += [f'tl.fromTo("{t} .wl",{{opacity:0,x:-90}},{{opacity:1,x:0,duration:.55,ease:"power3.out"}},{s + 0.12:.3f});',
               f'tl.fromTo("{t} .wr",{{opacity:0,x:90}},{{opacity:1,x:0,duration:.55,ease:"power3.out"}},{s + 0.3:.3f});']
    elif st == "outline":
        js += [f'tl.fromTo("{t} .w1",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.45,ease:"power3.out"}},{s + 0.12:.3f});',
               f'tl.fromTo("{t} .w2",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.45,ease:"power3.out"}},{s + 0.4:.3f});',
               f'tl.to("{t} .w2",{{color:"#ffffff",duration:.35,ease:"power1.out"}},{s + min(1.0, d * 0.4):.3f});']
    elif st == "echo":
        sw = min(1.1, d * 0.45)
        js += [f'tl.fromTo("{t} .side",{{opacity:0,y:200}},{{opacity:1,y:0,duration:.5,ease:"power3.out"}},{s + 0.05:.3f});',
               f'tl.fromTo("{t} .e",{{opacity:0,x:-60}},{{opacity:(i)=>[1,.6,.35][i],x:0,duration:.4,ease:"power2.out",stagger:.1}},{s + 0.15:.3f});',
               f'tl.to("{t} .e, {t} .side",{{opacity:0,duration:.25}},{s + sw:.3f});',
               f'tl.fromTo("{t} .solid",{{opacity:0,scale:1.08}},{{opacity:1,scale:1,duration:.35,ease:"power3.out"}},{s + sw:.3f});']
    js.append(f'tl.to("{t}",{{autoAlpha:0,y:-14,duration:.28,ease:"power1.in"}},{out_at});')
    js.append(f'tl.set("{t}",{{autoAlpha:0}},{out_at + 0.28:.3f});')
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


def end_html(brand):
    word = str(brand.get("end_word") or "MORE")
    size = fit(len(word), 300, 1250, 0.78)
    letters = []
    for i, ch in enumerate(word):
        c = END_PALETTE[i % len(END_PALETTE)]
        if ch.upper() == "O":
            letters.append('<span class="L ring"></span>')
        else:
            letters.append(f'<span class="L" style="color:{c}">{esc(ch)}</span>')
    left = f'<div class="es esl">{esc(brand["end_left"])}</div>' if brand.get("end_left") else ""
    right = f'<div class="es esr">{esc(brand["end_right"])}</div>' if brand.get("end_right") else ""
    lines = "".join(f"<div>{esc(x)}</div>" for x in [brand.get("url"), brand.get("hashtag")] if x)
    bands = "".join(f'<div class="band" style="background:{c}"></div>' for c in WIPE_COLORS)
    return (f'<div id="end"><div id="end-wrap"><div id="end-word" style="font-size:{size}px">{"".join(letters)}{left}{right}</div></div>'
            f'<div id="end-url">{lines}</div></div><div id="wipe"><div id="wipe-in">{bands}</div></div>')


def compile_html(proj):
    sb = load_sb(proj)
    errs, _ = check(sb, proj)
    if errs:
        sys.exit("storyboard.json còn lỗi — chạy `build_promo.py check` để xem.")
    times, total = plan_times(sb, proj)
    total = round(total, 3)
    beats = sb["beats"]
    brand = sb.get("brand", {})
    accent = sb.get("accent", "#F5FF0F")
    grade = GRADES.get(sb.get("grade", "warm"), GRADES["warm"])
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
            card = min(e - s, max(3.2, (e - s) * 0.55)) if ss else (e - s)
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

    body, js, sfx = [], [], []
    whoosh_d = round(wav_dur(os.path.join(proj, "assets", "sfx_whoosh.wav")), 2)
    for i, sh in enumerate(shots):
        x, nn = sh["shot"], sh["n"]
        tr = x.get("tr", "cut") if x.get("tr") in TRANSITIONS else "cut"
        if i == 0:
            tr = "cut"
        st = sh["start"] - (0.45 if tr == "dissolve" else 0)
        en = sh["end"]
        nxt = shots[i + 1] if i + 1 < len(shots) else None
        if nxt is None and end_at is not None:
            en = end_at + 0.8  # nằm dưới dải màu chuyển cảnh
        dur = round(en - st, 3)
        move = x.get("move") if x.get("move") in MOVES else AUTO_MOVES[(nn - 1) % len(AUTO_MOVES)]
        m = manifest.get(str(nn))
        track = 1 + (i % 2)
        if m and m["kind"] == "video":
            trim = float(x.get("trim", 0.3))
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
            js.append(f'tl.fromTo("#s{nn}",{{opacity:0}},{{opacity:1,duration:.45,ease:"none"}},{st:.3f});')
        elif tr == "flash":
            # set + to (không fromTo): fromTo giữ opacity .9 cho mọi thời điểm trước lần nháy đầu tiên
            js.append(f'tl.set("#flash",{{opacity:.9}},{sh["start"]:.3f});')
            js.append(f'tl.to("#flash",{{opacity:0,duration:.32,ease:"power2.out"}},{sh["start"]:.3f});')
        elif tr == "whip":
            prev = shots[i - 1]["n"]
            js.append(f'tl.to("#s{prev}",{{x:-700,duration:.22,ease:"power2.in"}},{sh["start"] - 0.22:.3f});')
            js.append(f'tl.fromTo("#s{nn}",{{x:900}},{{x:0,duration:.38,ease:"power3.out"}},{sh["start"]:.3f});')
            sfx.append((sh["start"] - 0.15, 0.28))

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
        body.append(f'<div class="labs" id="{lid}">{left}{right}</div>')
        js.append(f'tl.fromTo("#{lid}",{{autoAlpha:0,y:10}},{{autoAlpha:1,y:0,duration:.3,ease:"power2.out"}},{lb["start"] + 0.12:.3f});')
        lx = max(lb["start"] + 0.5, lb["end"] - 0.2)
        js.append(f'tl.to("#{lid}",{{autoAlpha:0,duration:.2}},{lx:.3f});')
        js.append(f'tl.set("#{lid}",{{autoAlpha:0}},{lx + 0.2:.3f});')

    # --- tiêu đề + phụ đề
    for k, b in enumerate(beats):
        s, e, sen = times[k]
        if b.get("end") and end_at is not None:
            e = end_at
        th, st = title_html(k, b)
        if th and e - s > 0.6:
            body.append(th)
            js += title_js(k, st, s, e)
            sfx.append((s + 0.05, 0.35))
        sub = b.get("sub", vo_text(b))
        if sub and sub != "-":
            a0 = float(sen["start"]) - 0.05 if sen else s + 0.1
            a1 = min(float(sen["end"]) + 0.35, e - 0.05) if sen else e - 0.15
            if b.get("end") and end_at is not None and sen:
                a1 = min(float(sen["end"]) + 0.35, end_at + 0.4)
            if a1 > a0 + 0.3:
                body.append(f'<div class="sub" id="sub{k}">{esc(sub)}</div>')
                js.append(f'tl.fromTo("#sub{k}",{{autoAlpha:0}},{{autoAlpha:1,duration:.18}},{a0:.3f});')
                js.append(f'tl.to("#sub{k}",{{autoAlpha:0,duration:.18}},{a1:.3f});')
                js.append(f'tl.set("#sub{k}",{{autoAlpha:0}},{a1 + 0.18:.3f});')

    # --- logo + màn kết
    body.append(logo_html(brand, proj))
    js.append('tl.fromTo("#logo",{autoAlpha:0},{autoAlpha:1,duration:.5},0.2);')
    if end_at is not None:
        body.append(end_html(brand))
        body.append(logo_html(brand, proj, dark=True))
        w0 = max(0.0, end_at - 0.55)
        rest = max(1.0, total - end_at)
        js += [
            f'tl.set("#wipe",{{autoAlpha:1}},{w0:.3f});',
            f'tl.fromTo("#wipe-in",{{x:2400}},{{x:-4300,duration:1.3,ease:"power1.inOut"}},{w0:.3f});',
            f'tl.set("#wipe",{{autoAlpha:0}},{w0 + 1.3:.3f});',
            f'tl.set("#end",{{autoAlpha:1}},{end_at:.3f});',
            f'tl.set("#logo",{{autoAlpha:0}},{end_at:.3f});',
            f'tl.set("#logo-dark",{{autoAlpha:1}},{end_at:.3f});',
            f'tl.fromTo("#end-word .L",{{opacity:0,scale:.4,y:40}},{{opacity:1,scale:1,y:0,duration:.55,ease:"back.out(1.8)",stagger:.08}},{end_at + 0.2:.3f});',
            f'tl.fromTo("#end-word .ring",{{rotation:0}},{{rotation:140,duration:{rest:.2f},ease:"none"}},{end_at:.3f});',
            f'tl.fromTo("#end-word",{{scale:1}},{{scale:1.05,duration:{rest:.2f},ease:"none"}},{end_at:.3f});',
            f'tl.fromTo("#end .es",{{opacity:0,y:20}},{{opacity:1,y:0,duration:.45,stagger:.12}},{end_at + 0.65:.3f});',
            f'tl.fromTo("#end-url div",{{opacity:0,y:24}},{{opacity:1,y:0,duration:.45,stagger:.12}},{end_at + 0.85:.3f});',
        ]
        sfx.append((w0, 0.45))

    audio = []
    if os.path.exists(os.path.join(proj, "assets", "mix.wav")):
        audio.append(f'<audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total}" data-track-index="9" data-volume="1"></audio>')
    elif os.path.exists(os.path.join(proj, "assets", "vo.wav")):
        audio.append(f'<audio id="vo" src="assets/vo.wav" data-start="0" data-duration="{total}" data-track-index="9" data-volume="1"></audio>')
    if os.path.exists(os.path.join(proj, "assets", "sfx_whoosh.wav")):
        for j, (t, vol) in enumerate(sorted(sfx)):
            t = max(0.0, t)
            d = min(whoosh_d, total - t)
            if d > 0.1:
                audio.append(f'<audio id="fx{j}" src="assets/sfx_whoosh.wav" data-start="{t:.3f}" data-duration="{d:.2f}" '
                             f'data-track-index="{20 + j}" data-volume="{vol}"></audio>')

    css = CSS.replace("__ACCENT__", accent).replace("__GRADE__", grade)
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
<div id="root" data-composition-id="root" data-start="0" data-duration="{total}" data-width="1920" data-height="1080">
{chr(10).join(body)}
<div id="vig"></div>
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
    print(f"Đã biên dịch index.html: {total:.2f}s, {len(beats)} beat, {len(shots)} shot"
          + (f", THIẾU HÌNH {len(miss)} shot" if miss else ""))
    for k, b in enumerate(beats):
        s, e, _ = times[k]
        print(f"  beat {k + 1:02d} {s:6.2f}-{e:6.2f}s  {len(b.get('shots') or [])} shot  {vo_text(b)[:50]}")


CSS = r"""
@font-face { font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-Medium.ttf") format("truetype"); font-weight: 500; }
@font-face { font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-Bold.ttf") format("truetype"); font-weight: 700; }
@font-face { font-family: "Be Vietnam Pro"; src: url("assets/fonts/BeVietnamPro-ExtraBold.ttf") format("truetype"); font-weight: 800; }
@font-face { font-family: "Dancing Script"; src: url("assets/fonts/DancingScript.ttf") format("truetype"); font-weight: 400 700; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 1920px; height: 1080px; overflow: hidden; background: #000; font-family: "Be Vietnam Pro", sans-serif; color: #fff; -webkit-font-smoothing: antialiased; }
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
#flash { position: absolute; inset: 0; z-index: 650; background: #fff; opacity: 0; pointer-events: none; }
.logo { position: absolute; left: 92px; top: 56px; z-index: 500; opacity: 0; color: #fff; }
.logo img { height: 92px; width: auto; display: block; }
.logo .lg-top { display: flex; align-items: flex-end; gap: 4px; height: 50px; }
.logo .lg-s { font-family: "Dancing Script", cursive; font-weight: 700; font-size: 38px; line-height: 1.2; margin-left: -6px; transform: translateY(6px) rotate(-4deg); }
.logo .lg-n { font-weight: 800; font-size: 27px; letter-spacing: -0.3px; line-height: 1.25; margin-top: 2px; }
.logo.dark { color: #1d1d1f; z-index: 720; }
.logo.dark .lg-s { color: #E4262C; }
.tt { position: absolute; z-index: 400; opacity: 0; visibility: hidden; font-weight: 800; text-transform: uppercase; color: #fff; line-height: 1.15; white-space: nowrap; text-shadow: 0 4px 30px rgba(0,0,0,.18); }
.tt-stack { left: 0; right: 0; top: 34px; text-align: center; }
.tt-stack .p1 { line-height: 1.1; }
.tt-stack .p2 { line-height: 0.95; margin-top: -4px; }
.tt-build { display: flex; gap: .26em; }
.tt-build.pos-top-left { left: 120px; top: 150px; }
.tt-build.pos-top { left: 0; right: 0; top: 150px; justify-content: center; }
.tt-build.pos-center { left: 0; right: 0; top: 390px; justify-content: center; }
.tt-split { left: 0; right: 0; top: 345px; display: flex; justify-content: center; color: __ACCENT__; }
.tt-outline { left: 0; right: 0; top: 325px; text-align: center; }
.tt-outline .w2 { color: transparent; -webkit-text-stroke: 4px #fff; }
.tt-echo { inset: 0; }
.tt-echo .e { position: absolute; color: transparent; -webkit-text-stroke: 3px __ACCENT__; font-style: italic; }
.tt-echo .side { position: absolute; left: 44px; top: 1000px; transform-origin: 0 0; transform: rotate(-90deg); color: __ACCENT__; line-height: 1; }
.tt-echo .solid { position: absolute; left: 120px; top: 230px; color: #fff; }
.sub { position: absolute; left: 160px; right: 160px; top: 918px; z-index: 450; text-align: center; font-size: 38px; font-weight: 500; line-height: 1.35; color: #fff; opacity: 0; visibility: hidden; text-shadow: 0 2px 10px rgba(0,0,0,.65), 0 0 2px rgba(0,0,0,.5); }
.labs { position: absolute; inset: 0; z-index: 300; opacity: 0; visibility: hidden; pointer-events: none; }
.lab { position: absolute; top: 950px; font-style: italic; text-shadow: 0 2px 8px rgba(0,0,0,.6); max-width: 560px; }
.lab-l { left: 196px; }
.lab-r { right: 196px; text-align: right; }
.lab .pl { font-size: 26px; font-weight: 700; line-height: 1.3; }
.lab .nt { font-size: 19px; font-weight: 500; line-height: 1.35; opacity: .92; margin-left: 18px; }
.lab-r .nt { margin-left: 0; }
#end { position: absolute; inset: 0; z-index: 700; background: #fff; opacity: 0; visibility: hidden; }
#end-wrap { position: absolute; left: 0; right: 0; top: 250px; display: flex; justify-content: center; }
#end-word { position: relative; display: flex; align-items: center; height: 1.15em; font-weight: 800; line-height: 1.15; letter-spacing: -0.01em; }
#end-word .L { display: inline-block; }
#end-word .ring { width: .74em; height: .74em; border-radius: 50%; margin: 0 .04em;
  background: conic-gradient(#E4262C, #F7931E, #FFC20E, #2DB34A, #16A085, #1E90D6, #8E44AD, #E4262C);
  -webkit-mask: radial-gradient(circle, transparent 41%, #000 42%); mask: radial-gradient(circle, transparent 41%, #000 42%); }
#end .es { position: absolute; top: 88%; font-family: "Dancing Script", cursive; font-weight: 700; font-size: .3em; line-height: 1.2; white-space: nowrap; }
#end .esl { left: .1em; color: #E4262C; }
#end .esr { right: .1em; color: #16A085; }
#end-url { position: absolute; left: 0; right: 0; top: 820px; text-align: center; color: #1d1d1f; font-size: 46px; font-weight: 500; letter-spacing: .04em; line-height: 1.3; }
#wipe { position: absolute; inset: 0; z-index: 800; overflow: hidden; pointer-events: none; opacity: 0; visibility: hidden; }
#wipe-in { position: absolute; top: -100px; left: 0; height: 1280px; width: 3700px; display: flex; transform: translateX(2400px); }
#wipe-in .band { flex: 0 0 620px; height: 100%; transform: skewX(-14deg); margin-right: -4px; }
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "script", "timing", "prompts", "footage", "html"])
    ap.add_argument("project")
    ap.add_argument("--no-photo", action="store_true", help="footage: không tự tìm ảnh Wikimedia")
    a = ap.parse_args()
    proj = os.path.abspath(a.project)
    if a.cmd == "check":
        cmd_check(proj)
    elif a.cmd == "script":
        cmd_script(proj)
    elif a.cmd == "timing":
        cmd_timing(proj)
    elif a.cmd == "prompts":
        cmd_prompts(proj)
    elif a.cmd == "footage":
        cmd_footage(proj, a.no_photo)
    else:
        compile_html(proj)


if __name__ == "__main__":
    main()
