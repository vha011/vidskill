#!/usr/bin/env python3
"""Biên dịch edit_plan.json -> dự án HyperFrames 16:9, 9:16 TikTok, hoặc CẢ HAI từ cùng một plan (0 lỗi lint).

Cách dùng:
  python build_talking_head.py <project_dir> <edit_plan.json> [--aspect 16:9|9:16|both] [--out-dir <dir>]

  --aspect both : dựng 2 dự án anh em <project_dir>-16x9/ và <project_dir>-9x16/ (asset được hard-link, không nhân đôi dung lượng).
  --out-dir     : (1 tỉ lệ) ghi dự án ra thư mục khác thay vì <project_dir>.

Hỗ trợ 7 loại cảnh minh họa (scenes trong edit_plan.json):
  1. hook          : Tiêu đề mở đầu + thanh sáng + camera push-in nhẹ
  2. split         : Chia khung động (Trái/Phải ở 16:9, Trên/Dưới chống cắt mặt ở 9:16) kèm ảnh Ken Burns + pills/steps/số lớn
  3. stat          : Toàn màn hình Aurora Glass hiển thị số liệu lớn + 3 thẻ gạch đầu dòng
  4. broll         : Cắt cảnh ảnh minh họa toàn màn hình Ken Burns + hộp chú thích
  5. floating_card : Thẻ ảnh nổi nghiêng nhẹ kiểu biên tập (Polaroid / Vinyl)
  6. flowchart     : Sơ đồ 3-4 bước vẽ trực tiếp theo mạch nói (nút cuối nổi bật màu vàng)
  7. word_swap     : Cao trào Kinetic Typography tự tính tọa độ hoán đổi 2 từ khóa (1 dòng ở 16:9, 2 tầng ở 9:16, không chồng chữ)

Ghi đè theo tỉ lệ: mỗi scene (hoặc cấp gốc của plan) có thể chứa khối "16:9": {...} / "9:16": {...}
để đổi chữ/ảnh/thời điểm riêng cho khung đó, và "only": "9:16" để chỉ dùng scene ở một khung.

Phụ đề: "words" = transcript từng từ (đường dẫn JSON của transcribe_vi.py hoặc mảng) -> tự chia câu.
  9:16 mặc định karaoke từng từ (Lime #CBF73E, scale 1.18); 16:9 mặc định phụ đề theo dòng.
  Đổi bằng "captions": "auto" | "karaoke" | "line" | "none". "subs" [[start, end, text], ...] vẫn dùng được.
"""
import argparse
import html as html_lib
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reframe import probe_video  # noqa: E402

SHARED_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "_shared"))
ASPECTS = {"16:9": (1920, 1080), "9:16": (1080, 1920)}
ASPECT_SUFFIX = {"16:9": "16x9", "9:16": "9x16"}

SFX_DURATIONS = {
    "sfx_whoosh.wav": 0.80,
    "sfx_ping.wav": 0.60,
    "sfx_hit.wav": 0.90,
    "sfx_click.wav": 0.20,
}

ACCENT_MAP = {
    "cyan": "#37BDF8",
    "gold": "#F5D82A",
    "red": "#FF3B30",
    "lime": "#CBF73E",
}

# Chuẩn phụ đề herk: cụm 1-3 từ, hiện trước tiếng 2 khung hình, đổi cứng không nảy.
CAPTION_RULES = {
    "karaoke": {"max_chars": 20, "max_words": 3, "pause": 0.30, "soft_min": 6},
    "line": {"max_chars": 58, "max_words": 14, "pause": 0.70, "soft_min": 28},
}
CAPTION_LEAD = 2 / 30
SENTENCE_END = ".?!…"
SOFT_BREAK = ",;:"
EMPHASIS_COLORS = {"red": "#FF4D42", "teal": "#2DD4BF", "green": "#4ADE80"}
FULLSCREEN = {"stat", "broll", "word_swap"}
STAGE_MOVERS = {"split", "flowchart", "punch"}
TRANSITION_SFX = ["sfx_whoosh.wav", "sfx_click.wav"]
# Phụ đề 9:16 nhảy lên đường nối khi khung trên che nửa trên (herk: "Split: seam").
SEAM_SHIFT_9X16 = -830


def copy_shared_assets(proj_dir):
    assets_dir = os.path.join(proj_dir, "assets")
    fonts_dst = os.path.join(assets_dir, "fonts")
    os.makedirs(fonts_dst, exist_ok=True)
    os.makedirs(os.path.join(assets_dir, "img"), exist_ok=True)

    for fname in os.listdir(os.path.join(SHARED_DIR, "fonts")):
        src = os.path.join(SHARED_DIR, "fonts", fname)
        dst = os.path.join(fonts_dst, fname)
        if os.path.isfile(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)

    for fname in os.listdir(os.path.join(SHARED_DIR, "audio")):
        if fname.endswith(".wav"):
            src = os.path.join(SHARED_DIR, "audio", fname)
            dst = os.path.join(assets_dir, fname)
            if not os.path.exists(dst):
                shutil.copy2(src, dst)

    gsap_dst = os.path.join(assets_dir, "gsap.min.js")
    if not os.path.exists(gsap_dst):
        shutil.copy2(os.path.join(SHARED_DIR, "gsap.min.js"), gsap_dst)


def link_asset(src_dir, out_dir, rel):
    """Đưa asset của dự án nguồn sang dự án xuất: hard-link (không tốn dung lượng), lỗi thì copy."""
    if not rel or "://" in rel or os.path.isabs(rel):
        return
    src = os.path.join(src_dir, rel)
    dst = os.path.join(out_dir, rel)
    if not os.path.isfile(src):
        return
    if os.path.exists(dst):
        if os.path.samefile(src, dst):
            return
        os.remove(dst)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def esc(s):
    return html_lib.escape(str(s or ""))


def accent_hex(name):
    if not name:
        return "#37BDF8"
    return ACCENT_MAP.get(name, name if name.startswith("#") else "#37BDF8")


def resolve_for_aspect(obj, aspect):
    """Gộp khối ghi đè "16:9"/"9:16" vào object; trả None nếu "only" loại object khỏi khung này."""
    only = obj.get("only")
    if only and only != aspect:
        return None
    merged = {k: v for k, v in obj.items() if k not in ASPECTS and k != "only"}
    merged.update(obj.get(aspect) or {})
    return merged


def default_video(src_dir, aspect):
    cands = (["assets/edited-9x16.mp4", "assets/edited-clean.mp4"] if aspect == "9:16"
             else ["assets/edited-16x9.mp4", "assets/edited-clean.mp4"])
    for c in cands:
        if os.path.isfile(os.path.join(src_dir, c)):
            return c
    return cands[0]


def try_probe(path):
    if not os.path.isfile(path) or not shutil.which("ffprobe"):
        return None
    try:
        return probe_video(path)
    except (subprocess.CalledProcessError, KeyError, ValueError, IndexError):
        return None


def load_words(src_dir, words):
    if isinstance(words, str):
        path = words if os.path.isabs(words) else os.path.join(src_dir, words)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        words = data.get("words", []) if isinstance(data, dict) else data
    out = []
    for w in words or []:
        if isinstance(w, dict):
            if w.get("type", "word") != "word":
                continue
            t, s, e = str(w.get("text", "")).strip(), w.get("start"), w.get("end")
        else:
            t, s, e = str(w[0]).strip(), w[1], w[2]
        if t and s is not None and e is not None:
            out.append((t, float(s), float(e)))
    return out


def chunk_words(words, mode):
    """Chia transcript từng từ thành cụm phụ đề: ngắt ở dấu câu, khoảng ngừng, hoặc khi quá dài."""
    rule = CAPTION_RULES[mode]
    chunks, cur = [], []
    for w in words:
        if cur:
            gap = w[1] - cur[-1][2]
            length = len(" ".join(x[0] for x in cur + [w]))
            if gap >= rule["pause"] or length > rule["max_chars"] or len(cur) >= rule["max_words"]:
                chunks.append(cur)
                cur = []
        cur.append(w)
        last = w[0][-1:]
        cur_len = len(" ".join(x[0] for x in cur))
        if last in SENTENCE_END or (last in SOFT_BREAK and cur_len >= rule["soft_min"]):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def split_line_words(start, end, text, mode):
    """Không có transcript từng từ: chia thời gian của dòng theo số ký tự của mỗi từ."""
    toks = text.split()
    if not toks:
        return []
    total = sum(len(t) + 1 for t in toks)
    words, t = [], start
    for tok in toks:
        d = (end - start) * (len(tok) + 1) / total
        words.append((tok, t, t + d))
        t += d
    return chunk_words(words, mode)


def norm_word(w):
    return w.strip(".,;:!?…\"'“”()[]").lower()


def build_captions(subs, words, mode, emphasis=None):
    """Trả [start, end, text, words|None, karaoke] cho window.SUBS; words = [[chữ, bắt đầu, kết thúc, màu|None], ...]."""
    if mode == "none":
        return []
    emph = {norm_word(k): EMPHASIS_COLORS.get(v) or ACCENT_MAP.get(v, v) for k, v in (emphasis or {}).items()}
    if words:
        chunks = chunk_words(words, mode)
    elif mode == "karaoke" or emph:
        chunks = [c for s, e, txt in subs for c in split_line_words(float(s), float(e), str(txt), mode)]
    else:
        return [[round(float(s), 3), round(float(e), 3), str(txt), None, False] for s, e, txt in subs]

    caps, prev_end = [], 0.0
    for i, ch in enumerate(chunks):
        # Hiện trước tiếng 2 khung hình (herk), không đè lên cụm trước.
        s, last_end = max(prev_end, ch[0][1] - CAPTION_LEAD), ch[-1][2]
        e = max(last_end + 0.3, s + 0.4)
        if i + 1 < len(chunks):
            e = min(e, max(last_end, chunks[i + 1][0][1] - CAPTION_LEAD))
        kw = [[x[0], round(x[1], 3), round(x[2], 3), emph.get(norm_word(x[0]))] for x in ch]
        caps.append([round(s, 3), round(e, 3), " ".join(x[0] for x in ch), kw, mode == "karaoke"])
        prev_end = e
    return caps


def check_plan(scenes, dur, out_dir, is_vertical):
    """Cảnh báo sớm lỗi kỹ thuật và lỗi nhịp so với chuẩn dựng reel của herk (EDITING-PLAYBOOK)."""
    warns = []
    timed = sorted((float(sc["start"]), float(sc["end"]), sc["type"]) for sc in scenes)
    stage_movers = [x for x in timed if x[2] in STAGE_MOVERS]
    for (s1, e1, t1), (s2, e2, t2) in zip(timed, timed[1:]):
        if s2 < e1 and "punch" not in (t1, t2):
            warns.append(f"cảnh {t1} [{s1}-{e1}] chồng thời gian với {t2} [{s2}-{e2}]")
    for (s1, e1, t1), (s2, e2, t2) in zip(stage_movers, stage_movers[1:]):
        if s2 < e1 and "punch" in (t1, t2):
            warns.append(f"punch [{s1}-{e1}] chồng với {t2 if t1 == 'punch' else t1}: cả hai cùng điều khiển khung người nói")
    absent_max = 3.5 if is_vertical else 6.0
    for s, e, t in timed:
        if e > dur + 0.05:
            warns.append(f"cảnh {t} kết thúc {e}s sau khi video hết ({dur:.2f}s)")
        if t != "punch" and e - s < 2.0:
            warns.append(f"cảnh {t} [{s}-{e}] ngắn hơn 2s, chữ chưa kịp đọc")
        if t in FULLSCREEN and e - s > absent_max:
            warns.append(f"cảnh {t} [{s}-{e}] che người nói {e - s:.1f}s (> {absent_max}s): tách ngắn hoặc chèn lại người nói")
    if is_vertical and timed and timed[0][0] > 1.0:
        warns.append(f"thay đổi hình đầu tiên ở {timed[0][0]}s: reel cần điểm chạm trong ~1s đầu (hook/split/punch)")
    max_gap = 8.0 if is_vertical else 20.0
    prev = 0.0
    for s, e, t in timed + [(dur, dur, "end")]:
        if s - prev > max_gap:
            warns.append(f"{prev:.1f}s -> {s:.1f}s ({s - prev:.0f}s) không có thay đổi hình nào (ngưỡng {max_gap:.0f}s)")
        prev = max(prev, s if t == "punch" else e)
    stills = 0
    for sc in scenes:
        for key in ("image", "video"):
            src = sc.get(key)
            if src and "://" not in src and not os.path.isfile(os.path.join(out_dir, src)):
                warns.append(f"thiếu {'ảnh' if key == 'image' else 'clip'} {src} (cảnh {sc['type']} @ {sc['start']}s)")
        if sc.get("image") and not sc.get("video"):
            stills += 1
        ttl = str(sc.get("title", ""))
        if is_vertical and sc["type"] == "split" and len(ttl) > 34 and "\n" not in ttl:
            warns.append(f"tiêu đề split dọc dài ({ttl!r}): thêm \\n hoặc rút gọn trong khối \"9:16\"")
    if stills:
        warns.append(f"{stills} cảnh chỉ có ảnh tĩnh + zoom: herk coi đó là ảnh, không phải B-roll; nên thay bằng \"video\" (clip Muse/quay thật)")
    return warns


def build_project(proj_dir, plan, aspect_override=None, out_dir=None):
    aspect = aspect_override or plan.get("aspect", "16:9")
    if aspect == "both":
        base = os.path.normpath(out_dir or proj_dir)
        return [build_variant(proj_dir, f"{base}-{ASPECT_SUFFIX[a]}", plan, a) for a in ("16:9", "9:16")]
    if aspect not in ASPECTS:
        sys.exit(f"aspect không hợp lệ: {aspect!r} (dùng 16:9, 9:16 hoặc both)")
    return [build_variant(proj_dir, out_dir or proj_dir, plan, aspect)]


def build_variant(src_dir, proj_dir, plan, aspect):
    plan = resolve_for_aspect(plan, aspect)
    os.makedirs(proj_dir, exist_ok=True)
    copy_shared_assets(proj_dir)

    is_vertical = aspect == "9:16"
    W, H = ASPECTS[aspect]
    title = plan.get("title", "Talking Head Video")
    video_src = plan.get("video") or default_video(src_dir, aspect)
    scenes = [r for r in (resolve_for_aspect(sc, aspect) for sc in plan.get("scenes", [])) if r]

    # HyperFrames: video luôn muted, tiếng đi bằng <audio> riêng. Có mix.wav (giọng + nhạc) thì dùng nó.
    audio_src = plan.get("audio") or ("assets/mix.wav" if os.path.isfile(os.path.join(src_dir, "assets", "mix.wav")) else video_src)

    if os.path.normpath(os.path.abspath(src_dir)) != os.path.normpath(os.path.abspath(proj_dir)):
        for rel in [video_src, audio_src] + [sc.get(k) for sc in scenes for k in ("image", "video")]:
            link_asset(src_dir, proj_dir, rel)

    probed = try_probe(os.path.join(proj_dir, video_src))
    if plan.get("duration") is None and not probed:
        sys.exit("edit_plan.json thiếu duration và không đọc được thời lượng video")
    dur = float(plan["duration"]) if plan.get("duration") is not None else round(probed[2], 3)
    warns = []
    if probed:
        vw, vh, _ = probed
        if (vh > vw) != is_vertical:
            warns.append(
                f"{video_src} là video {'dọc' if vh > vw else 'ngang'} {vw}x{vh} nhưng khung {aspect} cần video "
                f"{'dọc' if is_vertical else 'ngang'}: chạy engine/reframe.py --target {aspect} ra "
                f"assets/edited-{ASPECT_SUFFIX[aspect]}.mp4 (tự được chọn) rồi biên dịch lại"
            )

    mode = plan.get("captions", "auto")
    if mode == "auto":
        mode = "karaoke" if is_vertical else "line"
    words = load_words(src_dir, plan["words"]) if plan.get("words") else []
    subs = build_captions(plan.get("subs", []), words, mode, plan.get("emphasis"))

    with open(os.path.join(proj_dir, "hyperframes.json"), "w", encoding="utf-8") as f:
        json.dump({"width": W, "height": H, "fps": 30, "duration": round(dur, 3)}, f, indent=2)

    with open(os.path.join(proj_dir, "assets", "data.js"), "w", encoding="utf-8") as f:
        f.write(f"window.SUBS = {json.dumps(subs, ensure_ascii=False)};\n")

    warns += check_plan(scenes, dur, proj_dir, is_vertical)

    # Collect SFX audio tags & scene DOM + GSAP JS
    audio_tags = []
    scene_dom = []
    scene_js = []
    sfx_idx = 0
    track = [1]  # 0 = video người nói; mỗi clip/âm thanh khác một track riêng
    n_transition = [0]
    n_clips = [0]

    def next_track():
        track[0] += 1
        return track[0]

    audio_tags.append(
        f'  <audio id="voice" src="{esc(audio_src)}" data-start="0" data-duration="{dur:.3f}" '
        f'data-track-index="1" data-volume="1"></audio>'
    )

    def add_sfx(t, wav, vol=0.22):
        nonlocal sfx_idx
        if not wav or wav == "none":
            return
        d = SFX_DURATIONS.get(wav, 0.70)
        audio_tags.append(
            f'  <audio id="sfx-{sfx_idx}" src="assets/{wav}" data-start="{t:.2f}" '
            f'data-duration="{d:.2f}" data-track-index="{next_track()}" data-volume="{vol}"></audio>'
        )
        sfx_idx += 1

    def transition_sfx(sc):
        """Tránh whoosh ở mọi lần chuyển (herk): xoay vòng whoosh/click nếu plan không chỉ định."""
        if "sfx" in sc:
            return sc["sfx"]
        n_transition[0] += 1
        return TRANSITION_SFX[(n_transition[0] - 1) % len(TRANSITION_SFX)]

    def media_html(sid, sc, s, span):
        """Clip động ("video") ưu tiên hơn ảnh tĩnh ("image"); clip nằm trong wrapper không định thời."""
        if sc.get("video"):
            n_clips[0] += 1
            return (
                f'    <div class="media-wrap" id="{sid}-img"><video id="{sid}-vid" class="clip" src="{esc(sc["video"])}" '
                f'data-start="{s:.2f}" data-duration="{span:.2f}" data-media-start="{float(sc.get("video_from", 0)):.2f}" '
                f'data-track-index="{next_track()}" muted playsinline></video></div>\n'
            )
        if sc.get("image"):
            return f'    <img id="{sid}-img" src="{esc(sc["image"])}" alt="">\n'
        return ""

    def ken_burns(sid, sc, s, span, a, b):
        if sc.get("video"):
            a, b = 1.0, 1.0 + (b - a) * 0.4  # clip đã tự chuyển động, chỉ đẩy nhẹ
        if sc.get("video") or sc.get("image"):
            scene_js.append(f'tl.fromTo("#{sid}-img", {{ scale: {a} }}, {{ scale: {b:.3f}, duration: {span:.2f}, ease: "none" }}, {s:.2f});')

    def caption_to_seam(s, e):
        if is_vertical:
            scene_js.append(f'tl.set("#sub-wrap", {{ y: {SEAM_SHIFT_9X16} }}, {s:.2f});')
            scene_js.append(f'tl.set("#sub-wrap", {{ y: 0 }}, {e:.2f});')

    # Subtle opening camera push-in; must settle before the first scene that moves #video-stage.
    first_move = min((float(sc["start"]) for sc in scenes if sc["type"] in STAGE_MOVERS), default=99.0)
    if first_move >= 7.25:
        scene_js.append('tl.to("#video-stage", { scale: 1.06, duration: 5.5, ease: "power1.inOut" }, 0.0);')
        scene_js.append('tl.to("#video-stage", { scale: 1.0, duration: 1.0, ease: "power2.out" }, 6.2);')
    elif first_move >= 1.2:
        settle = first_move - 0.05
        push = settle * 0.7
        scene_js.append(f'tl.to("#video-stage", {{ scale: 1.06, duration: {push:.2f}, ease: "power1.inOut" }}, 0.0);')
        scene_js.append(f'tl.to("#video-stage", {{ scale: 1.0, duration: {settle - push - 0.05:.2f}, ease: "power2.out" }}, {push:.2f});')

    for i, sc in enumerate(scenes):
        stype = sc["type"]
        s = float(sc["start"])
        e = float(sc["end"])
        span = max(1.0, e - s)
        acc = accent_hex(sc.get("accent", "cyan"))
        sid = f"sc-{i}"

        # 16:9: "position" đổi góc mặc định (hook trái -> phải, floating_card phải -> trái) để thẻ không che người nói.
        flipped = (not is_vertical) and sc.get("position") == ("left" if stype == "floating_card" else "right")
        if stype == "hook":
            add_sfx(s, sc.get("sfx", "sfx_hit.wav"), 0.22)
            hook_style = ' style="left:auto;right:84px;text-align:right;"' if flipped else ""
            bar_style = ' style="margin-left:auto;transform-origin:right center;"' if flipped else ""
            scene_dom.append(
                f'  <div class="scene-hook" id="{sid}"{hook_style}>\n'
                f'    <div class="hook-kicker" style="color:{acc};">{esc(sc.get("kicker"))}</div>\n'
                f'    <div class="hook-title">{esc(sc.get("title")).replace(chr(10), "<br>")}</div>\n'
                f'    <div class="hook-bar" id="{sid}-bar"{bar_style}></div>\n'
                f'  </div>'
            )
            if is_vertical:
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, y: -36, filter: "blur(12px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.65, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}-bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.8, ease: "expo.out" }}, {s+0.25:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, y: -24, filter: "blur(8px)", duration: 0.5, ease: "power2.in" }}, {e-0.5:.2f});')
            else:
                dx = 1 if flipped else -1
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, x: {50 * dx}, filter: "blur(12px)" }}, {{ opacity: 1, x: 0, filter: "blur(0px)", duration: 0.7, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}-bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.85, ease: "expo.out" }}, {s+0.25:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, x: {30 * dx}, filter: "blur(8px)", duration: 0.5, ease: "power2.in" }}, {e-0.5:.2f});')

        elif stype == "split":
            add_sfx(s, transition_sfx(sc), 0.20)
            side = sc.get("side", "right")
            img_tag = media_html(sid, sc, s, span)
            num_html = f'<div class="split-num" id="{sid}-num" style="color:{acc};">{esc(sc["number"])}</div>' if sc.get("number") else ""
            badges_html = ""
            if sc.get("badges"):
                b_items = "".join(
                    f'<span class="split-badge" id="{sid}-b-{bi}" style="border-color:{acc};">{esc(b)}</span>'
                    for bi, b in enumerate(sc["badges"])
                )
                badges_html = f'<div class="split-badges">{b_items}</div>'

            body_html = ""
            if sc.get("pills"):
                p_items = "".join(
                    f'<div class="kw-pill" id="{sid}-p-{pi}" style="border-color:{acc};">{esc(p["text"] if isinstance(p, dict) else p)}</div>'
                    for pi, p in enumerate(sc["pills"])
                )
                body_html = f'<div class="pill-grid">{p_items}</div>'
            elif sc.get("steps"):
                st_items = "".join(
                    f'<div class="split-step" id="{sid}-st-{si}" style="border-left-color:{acc};">{esc(st)}</div>'
                    for si, st in enumerate(sc["steps"])
                )
                body_html = f'<div class="split-steps">{st_items}</div>'
            elif sc.get("quote"):
                body_html = f'<div class="split-quote" id="{sid}-q" style="border-left-color:{acc};">{esc(sc["quote"])}</div>'

            side_cls = "top-split" if is_vertical else f"side-split side-{side}"
            border_prop = f"border-bottom-color:{acc};" if is_vertical else (f"border-right-color:{acc};" if side == "left" else f"border-left-color:{acc};")
            header_html = (
                f'<div class="num-row">{num_html}<div class="panel-title">{esc(sc.get("title")).replace(chr(10), "<br>")}</div></div>'
                if (is_vertical and num_html)
                else f'{num_html}<div class="panel-title">{esc(sc.get("title")).replace(chr(10), "<br>")}</div>'
            )
            scene_dom.append(
                f'  <div class="{side_cls}" id="{sid}" style="{border_prop}">\n'
                f'{img_tag}'
                f'    <div class="split-scrim"></div>\n'
                f'    <div class="split-content">\n'
                f'      <div><div class="panel-kicker" style="color:{acc};">{esc(sc.get("kicker"))}</div>{header_html}{badges_html}</div>\n'
                f'      {body_html}\n'
                f'    </div>\n'
                f'  </div>'
            )

            if is_vertical:
                scene_js.append(f'tl.to("#video-stage", {{ y: 600, scale: 1.0, duration: 0.75, ease: "power3.inOut" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, y: -760 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, y: -760, duration: 0.55, ease: "power3.in" }}, {e-0.55:.2f});')
                scene_js.append(f'tl.to("#video-stage", {{ y: 0, scale: 1.0, duration: 0.65, ease: "power3.inOut" }}, {e-0.5:.2f});')
            else:
                vx = 320 if side == "left" else -340
                px = -900 if side == "left" else 920
                scene_js.append(f'tl.to("#video-stage", {{ x: {vx}, scale: 1.05, duration: 0.8, ease: "power3.inOut" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, x: {px} }}, {{ opacity: 1, x: 0, duration: 0.75, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, x: {px}, duration: 0.55, ease: "power3.in" }}, {e-0.55:.2f});')
                scene_js.append(f'tl.to("#video-stage", {{ x: 0, scale: 1.0, duration: 0.7, ease: "power3.inOut" }}, {e-0.5:.2f});')

            ken_burns(sid, sc, s, span, 1.0, 1.13)
            if is_vertical:
                caption_to_seam(s, e)
            if sc.get("number"):
                scene_js.append(f'tl.fromTo("#{sid}-num", {{ scale: 0.7, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.6, ease: "back.out(1.6)" }}, {s+0.3:.2f});')
            if sc.get("badges"):
                b_sel = ",".join(f"#{sid}-b-{bi}" for bi in range(len(sc["badges"])))
                scene_js.append(f'tl.fromTo("{b_sel}", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.45, stagger: 0.9, ease: "back.out(1.6)" }}, {s+1.2:.2f});')
            if sc.get("pills"):
                for pi, p in enumerate(sc["pills"]):
                    pt = float(p["at"]) if isinstance(p, dict) and "at" in p else (s + 0.8 + pi * 0.9)
                    scene_js.append(f'tl.fromTo("#{sid}-p-{pi}", {{ opacity: 0, y: 18, scale: 0.88 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.32, ease: "back.out(1.8)" }}, {pt:.2f});')
            if sc.get("steps"):
                st_sel = ",".join(f"#{sid}-st-{si}" for si in range(len(sc["steps"])))
                scene_js.append(f'tl.fromTo("{st_sel}", {{ opacity: 0, x: -28 }}, {{ opacity: 1, x: 0, duration: 0.48, stagger: 1.6, ease: "power3.out" }}, {s+1.6:.2f});')
            if sc.get("quote"):
                scene_js.append(f'tl.fromTo("#{sid}-q", {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }}, {s+2.2:.2f});')

        elif stype == "stat":
            add_sfx(s, sc.get("sfx", "sfx_hit.wav"), 0.22)
            chips = sc.get("chips", [])
            chips_html = "".join(
                f'<div class="stat-chip" id="{sid}-c-{ci}"><span>{ci+1:02d}</span>{esc(c)}</div>'
                for ci, c in enumerate(chips)
            )
            scene_dom.append(
                f'  <div class="scene-stat" id="{sid}">\n'
                f'    <div class="dot-grid"></div>\n'
                f'    <div class="aurora-orb" id="{sid}-orb"></div>\n'
                f'    <div class="stat-kicker" style="color:{acc};">{esc(sc.get("kicker"))}</div>\n'
                f'    <div class="stat-mega" id="{sid}-num">{esc(sc.get("stat"))}</div>\n'
                f'    <div class="stat-sub">{esc(sc.get("subtitle")).replace(chr(10), "<br>")}</div>\n'
                f'    <div class="stat-chips">{chips_html}</div>\n'
                f'  </div>'
            )
            scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, {s:.2f});')
            scene_js.append(f'tl.fromTo("#{sid}-num", {{ opacity: 0, scale: 0.78, filter: "blur(18px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.75, ease: "expo.out" }}, {s+0.15:.2f});')
            if chips:
                c_sel = ",".join(f"#{sid}-c-{ci}" for ci in range(len(chips)))
                scene_js.append(f'tl.fromTo("{c_sel}", {{ opacity: 0, y: 28 }}, {{ opacity: 1, y: 0, duration: 0.5, stagger: 0.35, ease: "power3.out" }}, {s+0.8:.2f});')
            scene_js.append(f'tl.to("#{sid}-orb", {{ scale: 1.15, duration: {span:.2f}, ease: "none" }}, {s:.2f});')
            scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, duration: 0.5, ease: "power2.in" }}, {e-0.5:.2f});')

        elif stype == "broll":
            add_sfx(s, transition_sfx(sc), 0.22)
            scene_dom.append(
                f'  <div class="scene-broll" id="{sid}">\n'
                f'{media_html(sid, sc, s, span)}'
                f'    <div class="broll-scrim"></div>\n'
                f'    <div class="broll-callout" id="{sid}-call" style="border-color:{acc};">\n'
                f'      <div class="ck" style="color:{acc};">{esc(sc.get("kicker"))}</div>\n'
                f'      <div class="ch">{esc(sc.get("title"))}</div>\n'
                f'      <div class="cd">{esc(sc.get("desc"))}</div>\n'
                f'    </div>\n'
                f'  </div>'
            )
            scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.55, ease: "power2.out" }}, {s:.2f});')
            ken_burns(sid, sc, s, span, 1.02, 1.15)
            scene_js.append(f'tl.fromTo("#{sid}-call", {{ opacity: 0, y: 32, filter: "blur(10px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.65, ease: "power3.out" }}, {s+0.45:.2f});')
            scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, duration: 0.55, ease: "power2.in" }}, {e-0.55:.2f});')

        elif stype == "floating_card":
            add_sfx(s, transition_sfx(sc), 0.20)
            float_style = ' style="right:auto;left:76px;"' if flipped else ""
            scene_dom.append(
                f'  <div class="scene-float" id="{sid}"{float_style}>\n'
                f'    <div class="float-img-wrap">\n'
                f'  {media_html(sid, sc, s, span)}'
                f'      <div class="float-badge" style="color:{acc};border-color:{acc};">{esc(sc.get("kicker"))}</div>\n'
                f'    </div>\n'
                f'    <div class="float-body"><h2>{esc(sc.get("title"))}</h2><p>{esc(sc.get("desc"))}</p></div>\n'
                f'  </div>'
            )
            y_in = 45
            scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, y: {y_in}, rotation: 2.5, scale: 0.92 }}, {{ opacity: 1, y: 0, rotation: -1.0, scale: 1, duration: 0.7, ease: "back.out(1.3)" }}, {s:.2f});')
            ken_burns(sid, sc, s, span, 1.0, 1.12)
            scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, y: -32, scale: 0.94, duration: 0.5, ease: "power2.in" }}, {e-0.5:.2f});')

        elif stype == "flowchart":
            add_sfx(s, sc.get("sfx", "sfx_ping.wav"), 0.20)
            nodes = sc.get("nodes", [])
            n_html = []
            for ni, nd in enumerate(nodes):
                if ni > 0:
                    arr = "↺" if nd.get("highlight") else "↓"
                    n_html.append(f'    <div class="act-arrow" id="{sid}-arr-{ni}">{arr}</div>')
                hl = " gold" if nd.get("highlight") else ""
                n_html.append(
                    f'    <div class="act-node{hl}" id="{sid}-nd-{ni}">\n'
                    f'      <div class="act-tag">{esc(nd.get("tag"))}</div>\n'
                    f'      <div class="act-h">{esc(nd.get("title"))}</div>\n'
                    f'      <div class="act-p">{esc(nd.get("desc"))}</div>\n'
                    f'    </div>'
                )
            cls = "top-split flow-panel" if is_vertical else "side-split side-right flow-panel"
            scene_dom.append(
                f'  <div class="{cls}" id="{sid}">\n'
                f'    <div><div class="panel-kicker" style="color:{acc};">{esc(sc.get("kicker"))}</div><div class="panel-title">{esc(sc.get("title"))}</div></div>\n'
                f'{chr(10).join(n_html)}\n'
                f'  </div>'
            )
            if is_vertical:
                scene_js.append(f'tl.to("#video-stage", {{ y: 600, scale: 1.0, duration: 0.75, ease: "power3.inOut" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, y: -760 }}, {{ opacity: 1, y: 0, duration: 0.7, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, y: -760, duration: 0.55, ease: "power3.in" }}, {e-0.55:.2f});')
                scene_js.append(f'tl.to("#video-stage", {{ y: 0, scale: 1.0, duration: 0.65, ease: "power3.inOut" }}, {e-0.5:.2f});')
                caption_to_seam(s, e)
            else:
                scene_js.append(f'tl.to("#video-stage", {{ x: -330, scale: 1.05, duration: 0.8, ease: "power3.inOut" }}, {s:.2f});')
                scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0, x: 880 }}, {{ opacity: 1, x: 0, duration: 0.75, ease: "power4.out" }}, {s:.2f});')
                scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, x: 880, duration: 0.6, ease: "power3.in" }}, {e-0.6:.2f});')
                scene_js.append(f'tl.to("#video-stage", {{ x: 0, scale: 1.0, duration: 0.7, ease: "power3.inOut" }}, {e-0.55:.2f});')
            for ni, nd in enumerate(nodes):
                nt = float(nd.get("at", s + 1.5 + ni * (span / max(1, len(nodes) + 1))))
                sel = f"#{sid}-arr-{ni},#{sid}-nd-{ni}" if ni > 0 else f"#{sid}-nd-{ni}"
                if nd.get("highlight"):
                    add_sfx(nt, "sfx_hit.wav", 0.22)
                scene_js.append(f'tl.fromTo("{sel}", {{ opacity: 0, y: 22 }}, {{ opacity: 1, y: 0, duration: 0.55, stagger: 0.14, ease: "power3.out" }}, {nt:.2f});')

        elif stype == "punch":
            # Cắt cứng phóng to người nói (herk: 5-15% thời lượng), mặc định không SFX.
            add_sfx(s, sc.get("sfx"), 0.18)
            zoom = float(sc.get("scale", 1.2))
            fx, fy = sc.get("focus", [0.5, 0.36 if is_vertical else 0.4])
            scene_js.append(f'tl.set("#video-stage", {{ scale: {zoom}, transformOrigin: "{fx * 100:.0f}% {fy * 100:.0f}%" }}, {s:.2f});')
            scene_js.append(f'tl.set("#video-stage", {{ scale: 1, transformOrigin: "50% 42%" }}, {e:.2f});')

        elif stype == "word_swap":
            flip_at = float(sc.get("flip_at", s + span * 0.45))
            add_sfx(s, transition_sfx(sc), 0.20)
            add_sfx(flip_at, "sfx_hit.wav", 0.26)
            p1, w1 = esc(sc.get("prefix1", "DROP A")), esc(sc.get("word1", "NAME"))
            p2, w2 = esc(sc.get("prefix2", ", BREAK A")), esc(sc.get("word2", "HEART"))
            if is_vertical:
                p2_clean = p2.lstrip(", ")
                inner = (
                    f'    <div class="swap-rows">\n'
                    f'      <div class="swap-row"><span class="sw-fixed">{p1}</span><span class="sw-word sw-a" id="{sid}-w1">{w1}</span></div>\n'
                    f'      <div class="swap-row"><span class="sw-fixed">{p2_clean}</span><span class="sw-word sw-b" id="{sid}-w2">{w2}</span></div>\n'
                    f'    </div>'
                )
            else:
                inner = (
                    f'    <div class="swap-stage">\n'
                    f'      <span class="sw-fixed">{p1}</span><span class="sw-word sw-a" id="{sid}-w1">{w1}</span>\n'
                    f'      <span class="sw-fixed">{p2}</span><span class="sw-word sw-b" id="{sid}-w2">{w2}</span>\n'
                    f'    </div>'
                )
            scene_dom.append(
                f'  <div class="scene-swap" id="{sid}">\n'
                f'    <div class="dot-grid"></div><div class="swap-orb"></div>\n'
                f'    <div class="swap-kicker">{esc(sc.get("kicker"))}</div>\n'
                f'{inner}\n'
                f'    <div class="swap-caption" id="{sid}-cap">{esc(sc.get("caption"))}</div>\n'
                f'  </div>'
            )
            scene_js.append(f'tl.fromTo("#{sid}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, {s:.2f});')
            scene_js.append(f'tl.fromTo("#{sid}-w1,#{sid}-w2", {{ scale: 0.8, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.5, stagger: 0.2, ease: "back.out(1.7)" }}, {s+0.3:.2f});')
            if is_vertical:
                scene_js.append(
                    f'(() => {{ const a=document.getElementById("{sid}-w1"), b=document.getElementById("{sid}-w2"); '
                    f'const rows=a.closest(".swap-rows"), fs=rows.querySelectorAll(".sw-fixed"); '
                    f'const mw=Math.max(a.offsetWidth, b.offsetWidth); a.style.width=mw+"px"; b.style.width=mw+"px"; '
                    f'if (fs.length===2) {{ const fw=Math.max(fs[0].offsetWidth, fs[1].offsetWidth); fs[0].style.width=fw+"px"; fs[1].style.width=fw+"px"; }} '
                    f'if (rows.scrollWidth > 960) {{ rows.style.transform="scale("+(960/rows.scrollWidth).toFixed(4)+")"; }} '
                    f'const dy=b.getBoundingClientRect().top - a.getBoundingClientRect().top; '
                    f'tl.to(a, {{ y: dy, x: 64, duration: 0.36, ease: "power2.inOut" }}, {flip_at:.2f}); '
                    f'tl.to(a, {{ x: 0, duration: 0.32, ease: "back.out(1.6)" }}, {flip_at+0.37:.2f}); '
                    f'tl.to(b, {{ y: -dy, x: -64, duration: 0.36, ease: "power2.inOut" }}, {flip_at:.2f}); '
                    f'tl.to(b, {{ x: 0, duration: 0.32, ease: "back.out(1.6)" }}, {flip_at+0.37:.2f}); }})();'
                )
            else:
                scene_js.append(
                    f'(() => {{ const a=document.getElementById("{sid}-w1"), b=document.getElementById("{sid}-w2"); '
                    f'const st=a.closest(".swap-stage"); '
                    f'const mw=Math.max(a.offsetWidth, b.offsetWidth); a.style.width=mw+"px"; b.style.width=mw+"px"; '
                    f'if (st.scrollWidth > 1760) {{ st.style.transform="scale("+(1760/st.scrollWidth).toFixed(4)+")"; }} '
                    f'const dx=b.offsetLeft - a.offsetLeft; '
                    f'tl.to(a, {{ x: dx, y: -48, duration: 0.38, ease: "power2.inOut" }}, {flip_at:.2f}); '
                    f'tl.to(a, {{ y: 0, duration: 0.34, ease: "bounce.out" }}, {flip_at+0.39:.2f}); '
                    f'tl.to(b, {{ x: -dx, y: 48, duration: 0.38, ease: "power2.inOut" }}, {flip_at:.2f}); '
                    f'tl.to(b, {{ y: 0, duration: 0.34, ease: "bounce.out" }}, {flip_at+0.39:.2f}); }})();'
                )
            scene_js.append(f'tl.to("#{sid}-cap", {{ borderColor: "#F5D82A", color: "#F5D82A", duration: 0.4 }}, {flip_at+0.25:.2f});')
            scene_js.append(f'tl.to("#{sid}", {{ opacity: 0, duration: 0.5, ease: "power2.in" }}, {e-0.5:.2f});')

    css_layout = _vertical_css() if is_vertical else _horizontal_css()
    html_out = f'''<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <title>{esc(title)}</title>
  <script src="assets/gsap.min.js"></script>
  <script src="assets/data.js"></script>
  <style>
    @font-face {{ font-family: "BeVietnam"; font-weight: 500; src: url("assets/fonts/BeVietnamPro-Medium.ttf"); }}
    @font-face {{ font-family: "BeVietnam"; font-weight: 700; src: url("assets/fonts/BeVietnamPro-Bold.ttf"); }}
    @font-face {{ font-family: "BeVietnam"; font-weight: 800; src: url("assets/fonts/BeVietnamPro-ExtraBold.ttf"); }}
    @font-face {{ font-family: "PlexMono"; font-weight: 700; src: url("assets/fonts/IBMPlexMono-Bold.ttf"); }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: #0A0E14; font-family: "BeVietnam", sans-serif; color: #F0EEE9; }}
    #root, #video-stage, #main-video {{ position: absolute; inset: 0; width: {W}px; height: {H}px; overflow: hidden; }}
    #video-stage {{ transform-origin: 50% 42%; }}
    #main-video {{ object-fit: cover; }}
    .dot-grid {{ position: absolute; inset: 0; opacity: 0.18; background-image: radial-gradient(rgba(255,255,255,0.6) 1.5px, transparent 1.5px); background-size: 44px 44px; pointer-events: none; }}
    .panel-kicker {{ font-family: "PlexMono", monospace; font-size: 19px; letter-spacing: 0.18em; text-transform: uppercase; }}
    .split-scrim {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(10,14,20,0.84) 0%, rgba(10,14,20,0.32) 45%, rgba(10,14,20,0.92) 100%); }}
    .media-wrap {{ position: absolute; inset: 0; width: 100%; height: 100%; overflow: hidden; }}
    .media-wrap video {{ width: 100%; height: 100%; object-fit: cover; }}
    .side-split .media-wrap, .top-split .media-wrap {{ opacity: 0.85; }}
    .pill-grid {{ display: flex; flex-wrap: wrap; gap: 14px; }}
    .kw-pill {{ padding: 12px 24px; border-radius: 999px; font-weight: 700; font-size: 23px; background: rgba(16,22,34,0.86); border: 1.5px solid #37BDF8; color: #FFF; opacity: 0; }}
    .split-badges {{ margin-top: 10px; }}
    .split-badge {{ display: inline-block; padding: 10px 20px; border-radius: 12px; margin-right: 12px; margin-top: 8px; background: rgba(255,59,48,0.22); border: 1.5px solid #FF3B30; font-family: "PlexMono", monospace; font-size: 18px; font-weight: 700; color: #FFF; }}
    .split-steps {{ display: flex; flex-direction: column; gap: 14px; }}
    .split-step {{ padding: 16px 24px; border-radius: 16px; background: rgba(16,22,34,0.86); border-left: 5px solid #F5D82A; font-weight: 700; font-size: 25px; }}
    .split-quote {{ padding: 24px 28px; border-radius: 20px; background: rgba(10,14,20,0.88); border-left: 5px solid #FF3B30; font-weight: 800; font-size: 34px; line-height: 1.26; }}
    .sw-a {{ background: rgba(55,189,248,0.18); border: 2.5px solid #37BDF8; color: #37BDF8; box-shadow: 0 0 36px rgba(55,189,248,0.36); }}
    .sw-b {{ background: rgba(255,59,48,0.20); border: 2.5px solid #FF3B30; color: #FF3B30; box-shadow: 0 0 36px rgba(255,59,48,0.36); }}
    .act-node {{ padding: 20px 26px; border-radius: 20px; background: rgba(255,255,255,0.05); border: 1.5px solid rgba(55,189,248,0.35); opacity: 0; }}
    .act-node.gold {{ background: rgba(245,216,42,0.12); border-color: #F5D82A; box-shadow: 0 0 32px rgba(245,216,42,0.22); }}
    .act-tag {{ font-family: "PlexMono", monospace; font-size: 16px; letter-spacing: 0.16em; color: #37BDF8; margin-bottom: 4px; }}
    .act-node.gold .act-tag {{ color: #F5D82A; }}
    .act-h {{ font-weight: 800; font-size: 27px; color: #FFF; }}
    .act-p {{ font-size: 19px; color: rgba(240,238,233,0.78); margin-top: 4px; }}
    .act-arrow {{ text-align: center; font-size: 26px; color: #37BDF8; opacity: 0; line-height: 1; }}
{css_layout}
  </style>
</head>
<body>
<div id="root" data-composition-id="root" data-start="0" data-duration="{dur:.3f}" data-width="{W}" data-height="{H}">
  <div id="video-stage">
    <video id="main-video" class="clip" src="{esc(video_src)}" data-start="0" data-duration="{dur:.3f}" data-track-index="0" muted playsinline></video>
  </div>
{chr(10).join(audio_tags)}
{chr(10).join(scene_dom)}
  <div class="vignette-bottom"></div>
  <div class="sub-wrap" id="sub-wrap"></div>
</div>
<script>
  const tl = gsap.timeline({{ paused: true }});
  {chr(10).join(scene_js)}
  const subWrap = document.getElementById("sub-wrap");
  window.SUBS.forEach(([s, e, text, words, kara], idx) => {{
    const el = document.createElement("div");
    el.className = kara ? "sub-line kara" : "sub-line";
    el.id = `sub-${{idx}}`;
    if (words) {{
      words.forEach(([w, , , color]) => {{
        const sp = document.createElement("span");
        sp.className = "w";
        sp.textContent = w;
        if (color) sp.style.color = color;
        el.appendChild(sp);
      }});
    }} else {{
      el.textContent = text;
    }}
    subWrap.appendChild(el);
    // Đổi cứng (herk: hard-swap, không nảy); chỉ dùng opacity, không động vào display.
    tl.set(el, {{ opacity: 1 }}, s);
    tl.set(el, {{ opacity: 0 }}, e);
    if (kara) {{
      el.querySelectorAll(".w").forEach((sp, j) => {{
        const [, ws, we, color] = words[j];
        tl.to(sp, {{ color: "#CBF73E", scale: 1.18, duration: 0.08, ease: "power2.out" }}, ws);
        tl.to(sp, {{ color: color || "#FFFFFF", scale: 1, duration: 0.12, ease: "power1.out" }}, Math.max(ws + 0.1, we));
      }});
    }}
  }});
  window.__timelines = window.__timelines || {{}};
  window.__timelines["root"] = tl;
</script>
</body>
</html>
'''
    with open(os.path.join(proj_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(html_out)
    n_kara = sum(1 for c in subs if c[4])
    print(f"Compiled {proj_dir} ({aspect} {W}x{H}, {dur:.2f}s, {len(scenes)} scenes, "
          f"{len(subs)} subs{' karaoke' if n_kara else ''}, {sfx_idx} SFX)")
    for w in warns:
        print(f"  [CẢNH BÁO] {w}")
    return proj_dir


def _horizontal_css():
    return """
    .vignette-bottom { position: absolute; left: 0; right: 0; bottom: 0; height: 260px; background: linear-gradient(to top, rgba(6,10,16,0.9) 0%, rgba(6,10,16,0.35) 55%, transparent 100%); pointer-events: none; z-index: 40; }
    .scene-hook { position: absolute; left: 84px; bottom: 185px; z-index: 25; opacity: 0; }
    .hook-kicker { font-family: "PlexMono", monospace; font-size: 20px; letter-spacing: 0.22em; margin-bottom: 10px; }
    .hook-title { font-weight: 800; font-size: 76px; line-height: 1.08; color: #FFF; text-shadow: 0 6px 32px rgba(0,0,0,0.85); }
    .hook-bar { width: 320px; height: 5px; margin-top: 16px; border-radius: 4px; background: linear-gradient(90deg, #37BDF8, #F5D82A); transform-origin: left center; }
    .side-split { position: absolute; top: 0; width: 900px; height: 1080px; background: #0A0E14; box-shadow: 0 0 80px rgba(0,0,0,0.8); overflow: hidden; z-index: 22; opacity: 0; }
    .side-right { right: 0; border-left: 2.5px solid #37BDF8; }
    .side-left { left: 0; border-right: 2.5px solid #F5D82A; }
    .side-split img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0.80; }
    .split-content { position: relative; z-index: 2; padding: 68px 56px 180px 56px; height: 100%; display: flex; flex-direction: column; justify-content: space-between; }
    .flow-panel { padding: 60px 56px 175px 56px; display: flex; flex-direction: column; justify-content: space-between; background: linear-gradient(160deg, rgba(10,14,20,0.96), rgba(7,18,28,0.96)); }
    .panel-title { font-weight: 800; font-size: 48px; line-height: 1.15; margin-top: 8px; }
    .split-num { font-weight: 800; font-size: 165px; line-height: 0.95; }
    .scene-stat { position: absolute; inset: 0; background: #0A0E14; z-index: 30; opacity: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; padding-bottom: 110px; overflow: hidden; }
    .aurora-orb { position: absolute; width: 1400px; height: 700px; bottom: -260px; left: 260px; background: radial-gradient(ellipse at center, rgba(55,189,248,0.45) 0%, rgba(55,189,248,0.12) 45%, transparent 72%); pointer-events: none; }
    .stat-kicker { font-family: "PlexMono", monospace; font-size: 24px; letter-spacing: 0.24em; margin-bottom: 12px; z-index: 2; }
    .stat-mega { font-weight: 800; font-size: 210px; line-height: 1; background: linear-gradient(180deg, #FFF 20%, #37BDF8 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; filter: drop-shadow(0 0 42px rgba(55,189,248,0.45)); z-index: 2; }
    .stat-sub { font-weight: 700; font-size: 36px; margin-top: 14px; z-index: 2; }
    .stat-chips { display: flex; gap: 22px; margin-top: 42px; z-index: 2; }
    .stat-chip { padding: 18px 32px; border-radius: 20px; background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.18); font-weight: 700; font-size: 24px; }
    .stat-chip span { color: #F5D82A; font-family: "PlexMono", monospace; margin-right: 10px; }
    .scene-broll { position: absolute; inset: 0; background: #0A0E14; z-index: 30; opacity: 0; overflow: hidden; }
    .scene-broll img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
    .broll-scrim { position: absolute; inset: 0; background: radial-gradient(ellipse at 55% 48%, transparent 25%, rgba(10,14,20,0.78) 100%); }
    .broll-callout { position: absolute; top: 110px; left: 96px; max-width: 640px; padding: 28px 34px; border-radius: 24px; background: rgba(16,20,28,0.80); border: 1.5px solid #F5D82A; box-shadow: 0 24px 60px rgba(0,0,0,0.65); }
    .broll-callout .ck { font-family: "PlexMono", monospace; font-size: 18px; letter-spacing: 0.18em; }
    .broll-callout .ch { font-weight: 800; font-size: 46px; line-height: 1.18; margin-top: 8px; color: #FFF; }
    .broll-callout .cd { font-size: 22px; color: rgba(240,238,233,0.82); margin-top: 10px; line-height: 1.4; }
    .scene-float { position: absolute; top: 88px; right: 76px; width: 580px; border-radius: 26px; overflow: hidden; background: rgba(16,22,34,0.92); border: 1.5px solid rgba(255,255,255,0.18); box-shadow: 0 28px 75px rgba(0,0,0,0.72); z-index: 22; opacity: 0; }
    .float-img-wrap { width: 100%; height: 320px; overflow: hidden; position: relative; }
    .float-img-wrap img { width: 100%; height: 100%; object-fit: cover; }
    .float-badge { position: absolute; top: 18px; left: 18px; padding: 8px 16px; border-radius: 999px; background: rgba(10,14,20,0.88); border: 1px solid #37BDF8; font-family: "PlexMono", monospace; font-size: 15px; letter-spacing: 0.14em; }
    .float-body { padding: 26px 30px; }
    .float-body h2 { font-weight: 800; font-size: 38px; color: #FFF; margin-bottom: 8px; }
    .float-body p { font-size: 21px; color: rgba(240,238,233,0.8); line-height: 1.4; }
    .scene-swap { position: absolute; inset: 0; background: #0A0E14; z-index: 35; opacity: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; padding-bottom: 120px; overflow: hidden; }
    .swap-orb { position: absolute; width: 1300px; height: 650px; bottom: -220px; left: 310px; background: radial-gradient(ellipse at center, rgba(255,59,48,0.38) 0%, rgba(55,189,248,0.16) 45%, transparent 72%); }
    .swap-kicker { font-family: "PlexMono", monospace; font-size: 22px; letter-spacing: 0.24em; color: #F5D82A; margin-bottom: 28px; z-index: 2; }
    .swap-stage { position: relative; width: max-content; height: 220px; display: flex; align-items: center; justify-content: center; gap: 22px; z-index: 2; white-space: nowrap; transform-origin: center center; }
    .sw-fixed { font-weight: 800; font-size: 72px; color: rgba(240,238,233,0.88); white-space: nowrap; }
    .sw-word { display: inline-flex; align-items: center; justify-content: center; width: auto; min-width: 240px; padding: 14px 32px; box-sizing: border-box; border-radius: 22px; font-weight: 800; font-size: 72px; position: relative; white-space: nowrap; }
    .swap-caption { font-size: 30px; color: rgba(240,238,233,0.78); margin-top: 32px; z-index: 2; padding: 12px 28px; border-radius: 999px; background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.14); }
    .sub-wrap { position: absolute; left: 150px; right: 150px; bottom: 38px; height: 0; z-index: 50; pointer-events: none; }
    .sub-line { position: absolute; left: 0; right: 0; bottom: 0; width: fit-content; max-width: 1480px; margin: 0 auto; text-align: center; opacity: 0; padding: 14px 32px; border-radius: 16px; background: rgba(8,12,18,0.86); border: 1px solid rgba(255,255,255,0.22); font-weight: 700; font-size: 34px; line-height: 1.35; color: #FFF; }
    .sub-line.kara { font-weight: 800; font-size: 44px; text-shadow: 0 4px 16px rgba(0,0,0,0.9); }
    .sub-line .w { display: inline-block; margin: 0 0.2em; transform-origin: 50% 70%; }
"""


def _vertical_css():
    return """
    .vignette-bottom { position: absolute; left: 0; right: 0; bottom: 0; height: 520px; background: linear-gradient(to top, rgba(6,10,16,0.92) 0%, rgba(6,10,16,0.45) 55%, transparent 100%); pointer-events: none; z-index: 38; }
    .scene-hook { position: absolute; top: 200px; left: 64px; right: 64px; text-align: center; z-index: 25; opacity: 0; }
    .hook-kicker { font-family: "PlexMono", monospace; font-size: 22px; letter-spacing: 0.22em; margin-bottom: 12px; }
    .hook-title { font-weight: 800; font-size: 72px; line-height: 1.1; color: #FFF; text-shadow: 0 8px 34px rgba(0,0,0,0.9); }
    .hook-bar { width: 300px; height: 6px; margin: 18px auto 0 auto; border-radius: 4px; background: linear-gradient(90deg, #37BDF8, #F5D82A); transform-origin: center; }
    .top-split { position: absolute; top: 0; left: 0; width: 1080px; height: 760px; background: #0A0E14; border-bottom: 3px solid #37BDF8; box-shadow: 0 28px 80px rgba(0,0,0,0.85); overflow: hidden; z-index: 22; opacity: 0; }
    .top-split img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0.80; }
    .split-content { position: relative; z-index: 2; padding: 120px 52px 32px 52px; height: 100%; display: flex; flex-direction: column; justify-content: space-between; }
    .flow-panel { padding: 110px 48px 28px 48px; display: flex; flex-direction: column; justify-content: space-between; background: linear-gradient(160deg, rgba(10,14,20,0.96), rgba(7,18,28,0.96)); }
    .panel-title { font-weight: 800; font-size: 50px; line-height: 1.14; margin-top: 6px; }
    .num-row { display: flex; align-items: baseline; gap: 24px; }
    .split-num { font-weight: 800; font-size: 145px; line-height: 0.9; }
    .scene-stat { position: absolute; inset: 0; background: #0A0E14; z-index: 30; opacity: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 120px 64px 360px 64px; text-align: center; overflow: hidden; }
    .aurora-orb { position: absolute; width: 1100px; height: 900px; bottom: -250px; left: -10px; background: radial-gradient(ellipse at center, rgba(55,189,248,0.45) 0%, rgba(55,189,248,0.12) 48%, transparent 74%); pointer-events: none; }
    .stat-kicker { font-family: "PlexMono", monospace; font-size: 24px; letter-spacing: 0.22em; margin-bottom: 16px; z-index: 2; }
    .stat-mega { font-weight: 800; font-size: 196px; line-height: 1; background: linear-gradient(180deg, #FFF 20%, #37BDF8 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; filter: drop-shadow(0 0 42px rgba(55,189,248,0.5)); z-index: 2; }
    .stat-sub { font-weight: 700; font-size: 36px; margin-top: 22px; line-height: 1.3; z-index: 2; }
    .stat-chips { display: flex; flex-direction: column; gap: 18px; margin-top: 48px; width: 100%; max-width: 780px; z-index: 2; }
    .stat-chip { padding: 22px 32px; border-radius: 22px; text-align: left; background: rgba(255,255,255,0.06); border: 1.5px solid rgba(255,255,255,0.18); font-weight: 700; font-size: 28px; }
    .stat-chip span { color: #F5D82A; font-family: "PlexMono", monospace; margin-right: 14px; }
    .scene-broll { position: absolute; inset: 0; background: #0A0E14; z-index: 30; opacity: 0; overflow: hidden; }
    .scene-broll img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 55% 50%; }
    .broll-scrim { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(10,14,20,0.82) 0%, transparent 35%, transparent 65%, rgba(10,14,20,0.92) 100%); }
    .broll-callout { position: absolute; top: 180px; left: 56px; right: 56px; padding: 30px 34px; border-radius: 24px; background: rgba(16,20,28,0.82); border: 1.5px solid #F5D82A; box-shadow: 0 24px 60px rgba(0,0,0,0.7); }
    .broll-callout .ck { font-family: "PlexMono", monospace; font-size: 19px; letter-spacing: 0.18em; }
    .broll-callout .ch { font-weight: 800; font-size: 48px; line-height: 1.15; margin-top: 8px; color: #FFF; }
    .broll-callout .cd { font-size: 24px; color: rgba(240,238,233,0.84); margin-top: 10px; line-height: 1.4; }
    .scene-float { position: absolute; bottom: 430px; left: 90px; right: 130px; border-radius: 28px; overflow: hidden; background: rgba(16,22,34,0.92); border: 1.5px solid rgba(255,255,255,0.2); box-shadow: 0 28px 75px rgba(0,0,0,0.78); z-index: 24; opacity: 0; }
    .float-img-wrap { width: 100%; height: 300px; overflow: hidden; position: relative; }
    .float-img-wrap img { width: 100%; height: 100%; object-fit: cover; }
    .float-badge { position: absolute; top: 18px; left: 18px; padding: 8px 18px; border-radius: 999px; background: rgba(10,14,20,0.88); border: 1.5px solid #37BDF8; font-family: "PlexMono", monospace; font-size: 18px; letter-spacing: 0.14em; }
    .float-body { padding: 24px 30px; }
    .float-body h2 { font-weight: 800; font-size: 40px; color: #FFF; margin-bottom: 6px; }
    .float-body p { font-size: 23px; color: rgba(240,238,233,0.82); line-height: 1.38; }
    .scene-swap { position: absolute; inset: 0; background: #0A0E14; z-index: 35; opacity: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 120px 60px 360px 60px; overflow: hidden; }
    .swap-orb { position: absolute; width: 1100px; height: 800px; bottom: -180px; left: -10px; background: radial-gradient(ellipse at center, rgba(255,59,48,0.38) 0%, rgba(55,189,248,0.16) 45%, transparent 72%); }
    .swap-kicker { font-family: "PlexMono", monospace; font-size: 22px; letter-spacing: 0.22em; color: #F5D82A; margin-bottom: 44px; z-index: 2; }
    .swap-rows { display: flex; flex-direction: column; gap: 36px; align-items: center; z-index: 2; transform-origin: center center; }
    .swap-row { display: flex; align-items: center; gap: 24px; white-space: nowrap; }
    .sw-fixed { font-weight: 800; font-size: 76px; color: rgba(240,238,233,0.9); width: auto; min-width: 180px; text-align: right; white-space: nowrap; }
    .sw-word { display: inline-flex; align-items: center; justify-content: center; width: auto; min-width: 260px; padding: 16px 36px; box-sizing: border-box; border-radius: 24px; font-weight: 800; font-size: 76px; position: relative; white-space: nowrap; }
    .swap-caption { font-size: 28px; color: rgba(240,238,233,0.82); margin-top: 52px; z-index: 2; padding: 16px 32px; border-radius: 999px; background: rgba(255,255,255,0.06); border: 1.5px solid rgba(255,255,255,0.16); text-align: center; }
    .sub-wrap { position: absolute; left: 56px; right: 112px; bottom: 290px; height: 0; z-index: 50; pointer-events: none; }
    .sub-line { position: absolute; left: 0; right: 0; bottom: 0; width: fit-content; max-width: 100%; margin: 0 auto; text-align: center; opacity: 0; padding: 16px 28px; border-radius: 20px; background: rgba(8,12,18,0.88); border: 1.5px solid rgba(203,247,62,0.45); font-weight: 800; font-size: 40px; line-height: 1.32; color: #FFF; }
    .sub-line.kara { padding: 14px 28px; background: rgba(8,12,18,0.82); border: 1.5px solid rgba(255,255,255,0.24); font-size: 58px; line-height: 1.25; text-shadow: 0 4px 16px rgba(0,0,0,0.9); }
    .sub-line .w { display: inline-block; margin: 0 0.2em; transform-origin: 50% 70%; }
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project_dir")
    ap.add_argument("plan_json")
    ap.add_argument("--aspect", choices=["16:9", "9:16", "both"], default=None,
                    help="Ghi đè tỉ lệ trong JSON; both = dựng cả 2 dự án <project_dir>-16x9 và -9x16")
    ap.add_argument("--out-dir", default=None,
                    help="Thư mục dự án xuất (mặc định = project_dir; với both là tiền tố cho -16x9/-9x16)")
    args = ap.parse_args()
    with open(args.plan_json, encoding="utf-8") as f:
        plan = json.load(f)
    built = build_project(args.project_dir, plan, aspect_override=args.aspect, out_dir=args.out_dir)
    if len(built) > 1:
        print("\nRender từng bản (trong <ROOT>/herk-edit-kit):")
        for d in built:
            name = os.path.basename(os.path.normpath(d))
            print(f"  npx hyperframes render video-projects/{name} --output ../output/{name}/{name}.mp4")


if __name__ == "__main__":
    main()
