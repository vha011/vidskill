#!/usr/bin/env python3
"""Kiểm tra video thành phẩm trước khi bàn giao. Trả mã lỗi 1 nếu không đạt.

  python qa_video.py <video.mp4> [--project <thư-mục-dự-án>]

Đo:
  - Độ lớn tổng (mục tiêu -14 LUFS ± 1,5) và độ sống động (LRA; < 3 LU = phẳng, đều đều).
    Họ engine riêng (preset stickman / blueprint / FDI ghi trong meta.json của dự án) tự trộn
    tiếng với nền drone/pulse hằng số theo thiết kế — bỏ qua mục LRA cho các preset đó.
  - Khoảng nghỉ của giọng: lấy từ assets/timing.json nếu có --project, không thì ước lượng từ đường bao âm lượng.
    Đạt: ≥ 70% khoảng giữa câu ≥ 0,6 s; không đoạn nào đọc liền > 15 s không nghỉ.
  - Hình đứng yên: đoạn hình không đổi > 3,5 s (người xem rời đi). Đạt: không có đoạn nào.
  - Ô giữ chỗ còn sót trong index.html (ảnh/bản đồ giả) nếu có --project.
"""
import argparse
import json
import os
import re
import subprocess
import sys


def run(args):
    return subprocess.run(args, capture_output=True, text=True).stderr


def loudness(v):
    out = run(["ffmpeg", "-hide_banner", "-nostats", "-i", v, "-af", "ebur128", "-f", "null", "-"])
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", out)
    lra = re.findall(r"LRA:\s+([\d.]+) LU", out)
    if not i or not lra:
        return None, None
    return float(i[-1]), float(lra[-1])


def gaps_from_envelope(v):
    # RMS mỗi 50 ms; nghỉ = đoạn thấp hơn trung vị lời nói ≥ 12 dB, dài ≥ 0,25 s (nhạc nền nhỏ vẫn tính là nghỉ)
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", v, "-af",
                          "aresample=16000,asetnsamples=800,astats=metadata=1:reset=1,"
                          "ametadata=print:key=lavfi.astats.Overall.RMS_level", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    lv = [float(x) if x not in ("-inf", "inf") else -120.0
          for x in re.findall(r"RMS_level=(-?[\d.]+|-inf)", out)]
    if not lv:
        return [], 0
    loud = sorted(x for x in lv if x > -60)
    speech = loud[int(len(loud) * 0.6)] if loud else -20
    thr = speech - 12
    gaps, run_len = [], 0
    for x in lv + [0]:
        if x < thr:
            run_len += 1
        else:
            if run_len * 0.05 >= 0.25:
                gaps.append(run_len * 0.05)
            run_len = 0
    return gaps, len(lv) * 0.05


def freezes(v):
    out = run(["ffmpeg", "-hide_banner", "-nostats", "-i", v, "-vf", "freezedetect=n=0.002:d=3.5", "-map", "0:v", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", out)]
    durs = [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", out)]
    return list(zip(starts, durs))


def check_title_overlaps(html_text):
    """Phát hiện tiêu đề/bignum position:absolute có thể xuống 2+ dòng và đè chữ đặt absolute bên dưới."""
    issues = []
    # Tách từng trang/beat
    pages = re.split(r'<div\s+id="((?:p|b)\d+)"[^>]*class="(?:page|beat)[^"]*"', html_text)
    for i in range(1, len(pages), 2):
        pid = pages[i]
        chunk = pages[i + 1]
        # Tìm các thẻ có position:absolute và top:...px
        abs_els = []
        for m in re.finditer(r'<div([^>]*style="[^"]*position\s*:\s*absolute[^"]*"[^>]*)>(.*?)</div>', chunk, re.S):
            attrs, inner = m.group(1), m.group(2)
            # Bỏ qua container flex (tự đẩy dòng, không đè)
            if "display:flex" in attrs or "display: flex" in attrs:
                continue
            tm = re.search(r"top\s*:\s*(\d+)px", attrs)
            if not tm:
                continue
            top = int(tm.group(1))
            lm = re.search(r"left\s*:\s*(\d+)px", attrs)
            rm = re.search(r"right\s*:\s*(\d+)px", attrs)
            wm = re.search(r"width\s*:\s*(\d+)px", attrs)
            fm = re.search(r"font-size\s*:\s*(\d+)px", attrs)
            cls = re.search(r'class="([^"]+)"', attrs)
            cls_s = cls.group(1) if cls else ""
            if fm:
                fs = int(fm.group(1))
            elif "bignum" in cls_s:
                fs = 148
            elif re.search(r"\bh1?\b", cls_s):
                fs = 88
            else:
                fs = 26
            txt = re.sub(r"<[^>]+>", "", inner).strip()
            if not txt:
                continue
            char_w = fs * (0.48 if "bignum" in cls_s or "Barlow" in html_text else 0.56)
            if lm:
                left = int(lm.group(1))
                avail = int(wm.group(1)) if wm else max(200, 1920 - left - (int(rm.group(1)) if rm else 80))
                width = avail if (wm or rm) else min(avail, max(160, int(len(txt) * char_w) + 32))
            elif rm:
                est_w = min(900, max(160, int(len(txt) * char_w) + 48))
                width = int(wm.group(1)) if wm else est_w
                left = max(0, 1920 - int(rm.group(1)) - width)
            else:
                left = 0
                width = int(wm.group(1)) if wm else 1920
            eid_m = re.search(r'id="([^"]+)"', attrs)
            eid = eid_m.group(1) if eid_m else f"top{top}"
            est_lines = max(1, int((len(txt) * char_w) // max(120, width)) + 1)
            est_lines = max(est_lines, inner.count("<br") + 1)
            bottom = top + int(est_lines * fs * 1.22)
            abs_els.append({"id": eid, "top": top, "bottom": bottom, "left": left, "right": left + width, "lines": est_lines, "fs": fs})
        abs_els.sort(key=lambda x: x["top"])
        for a_idx in range(len(abs_els)):
            a = abs_els[a_idx]
            if a["fs"] < 42 and a["lines"] < 2:
                continue
            for b in abs_els[a_idx + 1:]:
                h_overlap = min(a["right"], b["right"]) - max(a["left"], b["left"]) > 40
                if h_overlap and b["top"] < a["bottom"] - 2:
                    issues.append(f"{pid}: #{a['id']} ({a['lines']} dòng, đáy≈{a['bottom']}px) đè lên #{b['id']} (top={b['top']}px)")
    return issues


def collect_project_html_files(proj):
    """Thu thập index.html và toàn bộ compositions/*.html của dự án."""
    files = []
    idx = os.path.join(proj, "index.html")
    if os.path.isfile(idx):
        files.append(("index.html", open(idx, encoding="utf-8").read()))
    comp_dir = os.path.join(proj, "compositions")
    if os.path.isdir(comp_dir):
        for fn in sorted(os.listdir(comp_dir)):
            if fn.endswith(".html"):
                fp = os.path.join(comp_dir, fn)
                files.append((f"compositions/{fn}", open(fp, encoding="utf-8").read()))
    return files


def check_forbidden_watermarks(proj_files):
    """Cấm xuất hiện chữ thương hiệu 'VOX' trong văn bản hiển thị của video."""
    issues = []
    for name, txt in proj_files:
        wordmark_hidden = bool(re.search(r"\.wordmark\s*\{[^}]*display\s*:\s*none", txt, re.I))
        # Bỏ <style>, <script>, comment
        clean = re.sub(r"<style[^>]*>.*?</style>", " ", txt, flags=re.S | re.I)
        clean = re.sub(r"<script[^>]*>.*?</script>", " ", clean, flags=re.S | re.I)
        clean = re.sub(r"<!--.*?-->", " ", clean, flags=re.S)
        if wordmark_hidden:
            clean = re.sub(r'<[^>]*class="[^"]*\bwordmark\b[^"]*"[^>]*>.*?</[^>]+>', " ", clean, flags=re.S | re.I)
        visible = re.sub(r"<[^>]+>", " ", clean)
        if re.search(r"\bVOX\b", visible, re.I):
            issues.append(f"{name}: còn chữ 'VOX' hiển thị trên khung hình")
    return issues


def check_raw_image_slots(proj_files):
    """Phát hiện ô ảnh bị điền đường dẫn dạng text thô thay vì thẻ <img>."""
    issues = []
    for name, txt in proj_files:
        for m in re.finditer(r'data-slot="([^"]+)"[^>]*>\s*(assets/img/[^<\s]+)\s*<', txt):
            issues.append(f"{name}: slot '{m.group(1)}' hiện chữ đường dẫn '{m.group(2)}' thay vì <img>")
    return issues


def check_vietnamese_typography(proj_files):
    """Kiểm tra line-height tiếng Việt (chống mất dấu/đè dòng) và lỗi đè chữ trên card Vox/Dossier/Chronicle."""
    issues = []
    head_sel = re.compile(r"(?:\.title|\.headline|\.h1|\.h(?![a-z0-9_-])|\.l[123]\b|\.hl\b|\.ename|\.bttit|\.tev)\b")
    for name, txt in proj_files:
        clean = re.sub(r"<style[^>]*>.*?</style>", " ", txt, flags=re.S | re.I)
        clean = re.sub(r"<script[^>]*>.*?</script>", " ", clean, flags=re.S | re.I)
        visible = re.sub(r"<[^>]+>", " ", clean)
        has_vi = bool(re.search(r"[À-ỹ]", visible))
        if not has_vi:
            continue
        styles = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", txt, re.S | re.I))
        # Nếu có rule !important an toàn >= 1.18 cho tiêu đề thì coi là đã vá
        has_safe_override = bool(re.search(r"\.title[^\{]*\{[^}]*line-height\s*:\s*(1\.[2-9]\d*|[2-9])[^;]*!important", styles))
        if not has_safe_override:
            for m in re.finditer(r"([^{}]+)\{([^}]+)\}", styles):
                sel, body = m.group(1).strip(), m.group(2)
                if not head_sel.search(sel):
                    continue
                lh = re.search(r"line-height\s*:\s*([\d.]+)", body)
                if lh and float(lh.group(1)) < 1.14:
                    issues.append(f"{name}: '{sel[:40]}' có line-height={lh.group(1)} < 1.14 (dễ chạm/mất dấu tiếng Việt)")
        # Kiểm tra riêng các card herk dễ đè chữ nếu chưa có CSS vá
        if "multiplier" in name and not re.search(r"\.label\s*\{[^}]*right\s*:\s*110px\s*!important", styles):
            sm = re.search(r'data-slot="stat"[^>]*>([^<]+)<', txt)
            if sm and len(sm.group(1).strip()) >= 3:
                issues.append(f"{name}: stat '{sm.group(1).strip()}' quá rộng ở stat.multiplier, dễ đè lên .label bên phải")
        if "indexcard" in name and not re.search(r"\.card\s*\{[^}]*display\s*:\s*flex\s*!important", styles):
            issues.append(f"{name}: .title và .sub đặt position:absolute cố định ở indexcard, dễ đè chữ khi tiêu đề xuống 2 dòng")
    return issues


def check_text_jitter_and_stamp_overlap(proj_files):
    """Phát hiện lỗi chữ giật (slow-scale trực tiếp lên container chữ) và lỗi popup/stamp đè tiêu đề paper-chart."""
    issues = []
    for name, txt in proj_files:
        if re.search(r"fromTo\([^)]*-punch[^)]*scale\s*:", txt):
            issues.append(f"{name}: black-card đang slow-scale trực tiếp lên #-punch (gây giật/nhún chữ khi render)")
        for m in re.finditer(r'<text[^>]*x="120"[^>]*y="218"[^>]*>([^<]+)</text>', txt):
            title_txt = m.group(1).strip()
            if len(title_txt) >= 28 and re.search(r'id="sc\d+-stamp"[^>]*top:\s*96px', txt):
                issues.append(f"{name}: tiêu đề paper-chart '{title_txt[:32]}...' bị con dấu -stamp bên phải che mất chữ")
    return issues


def check_word_swap_overflow(proj_files):
    """Phát hiện lỗi tràn hộp / đè chữ khi hoán đổi từ khóa trong word_swap."""
    issues = []
    for name, txt in proj_files:
        if "scene-swap" not in txt:
            continue
        styles = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", txt, re.S | re.I))
        has_equalizer = "Math.max(a.offsetWidth" in txt
        has_autoscale = "scrollWidth" in txt
        sw_m = re.search(r"\.sw-word\s*\{([^}]+)\}", styles)
        if sw_m:
            w_m = re.search(r"(?<![a-z-])width\s*:\s*(\d+)px", sw_m.group(1))
            if w_m and not has_equalizer:
                fixed_w = int(w_m.group(1))
                for wm in re.finditer(r'class="sw-word[^"]*"[^>]*>([^<]+)<', txt):
                    word_txt = wm.group(1).strip()
                    if len(word_txt) * 46 > fixed_w:
                        issues.append(f"{name}: từ '{word_txt}' tràn khỏi hộp .sw-word ({fixed_w}px), dễ đè chữ bên cạnh khi swap")
        if not has_equalizer:
            issues.append(f"{name}: word_swap chưa cân bằng chiều rộng 2 hộp .sw-word trước khi swap (dễ đè .sw-fixed)")
        if not has_autoscale:
            issues.append(f"{name}: word_swap chưa có auto-scale theo scrollWidth cho cụm từ dài")
    return issues


# Preset có engine riêng tự trộn tiếng (nền drone/pulse hằng số theo thiết kế
# của preset, không qua mix_audio.py --acts của họ cards): LRA thấp là đúng
# thiết kế, không phải lỗi — qa bỏ qua CHỈ mục LRA cho các preset này.
ENGINE_NATIVE_PRESETS = {
    "stickman-split-comedy",
    "stickman-stage-pan",
    "aigeek-blueprint",
    "explained-fdi-timeline",
    "finpath-editorial-9x16",
    "illustrated-geo-route",
}


def project_preset(proj):
    """Preset của dự án: meta.json trước (pipeline ghi lúc scaffold/soạn),
    thiếu thì rơi về `style` trong storyboard.json — cùng thứ tự ưu tiên
    với family_of_project phía app. Không đọc được thì trả None (họ cards)."""
    if not proj:
        return None
    try:
        meta = json.load(open(os.path.join(proj, "meta.json"), encoding="utf-8"))
        preset = str(meta.get("preset") or "").strip()
        if preset:
            return preset
    except Exception:
        pass
    try:
        sb = json.load(open(os.path.join(proj, "storyboard.json"), encoding="utf-8"))
        style = str(sb.get("style") or "").strip()
        if style:
            return style
    except Exception:
        pass
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", nargs="?", help="Đường dẫn video MP4 (bỏ qua nếu dùng --html-only)")
    ap.add_argument("--project", help="Thư mục dự án chứa index.html và compositions/")
    ap.add_argument("--html-only", action="store_true", help="Chỉ kiểm tra HTML/CSS/chữ/ảnh trước khi render MP4")
    a = ap.parse_args()
    fails, rep = [], []

    if not a.html_only:
        if not a.video:
            sys.exit("Thiếu đường dẫn video MP4 (hoặc truyền --html-only --project <thư-mục>).")
        i, lra = loudness(a.video)
        if i is None:
            rep.append("Độ lớn: KHÔNG ĐO ĐƯỢC — video không có audio stream")
            fails.append("video không có âm thanh (thiếu audio stream) → kiểm tra bước mix và compile phía server")
        else:
            rep.append(f"Độ lớn: {i:.1f} LUFS (mục tiêu -14), LRA {lra:.1f} LU")
            if abs(i + 14) > 1.5:
                fails.append(f"độ lớn {i:.1f} LUFS lệch mục tiêu -14 → chạy mix_audio.py")
            if lra < 3.0:
                preset = project_preset(a.project)
                if preset in ENGINE_NATIVE_PRESETS:
                    rep.append(f"LRA {lra:.1f} < 3: bỏ qua mục nhạc theo hồi — preset {preset} thuộc họ engine riêng, tự trộn tiếng (nền hằng số theo thiết kế)")
                else:
                    fails.append(f"âm thanh phẳng (LRA {lra:.1f} < 3): nhạc một màu, không có hồi → mix_audio.py --acts")

        tpath = os.path.join(a.project, "assets", "timing.json") if a.project else ""
        if tpath and os.path.exists(tpath):
            s = json.load(open(tpath, encoding="utf-8"))["sentences"]
            gaps = [x["pause_after"] for x in s[:-1]]
            longest, cur = 0.0, 0.0
            for x in s:
                cur += x["end"] - x["start"]
                if x["pause_after"] >= 0.6:
                    longest, cur = max(longest, cur), 0.0
            longest = max(longest, cur)
            src = "timing.json"
        else:
            gaps, total = gaps_from_envelope(a.video)
            longest = 0.0  # ước lượng: khoảng lớn nhất giữa hai lần nghỉ ≥ 0,6 s
            src = "ước lượng từ âm thanh"
        good = sum(1 for g in gaps if g >= 0.6)
        ratio = good / len(gaps) if gaps else 0
        is_talking_head = bool(a.project and any(
            os.path.exists(os.path.join(a.project, "assets", f))
            for f in ("edited-clean.mp4", "edited-silenced.mp4", "edited-9x16.mp4", "edited-16x9.mp4")
        ))
        if is_talking_head:
            rep.append("Nghỉ giữa câu: bỏ qua (talking-head quay thật đã qua cut-silences)")
        elif not gaps:
            rep.append(f"Nghỉ giữa câu ({src}): không có giọng đọc nhiều câu — bỏ qua kiểm tra nhịp")
        else:
            rep.append(f"Nghỉ giữa câu ({src}): {len(gaps)} khoảng, {good} khoảng ≥ 0,6 s ({ratio:.0%})"
                       + (f", đoạn đọc liền dài nhất {longest:.1f} s" if longest else ""))
            if ratio < 0.7:
                fails.append(f"đọc dồn: chỉ {ratio:.0%} khoảng nghỉ ≥ 0,6 s → dùng build_voiceover.py (nghỉ 0,7/1,3/1,5 s)")
            if longest > 15:
                fails.append(f"đọc liền {longest:.1f} s không nghỉ → tách câu / thêm nghỉ")

        fr = freezes(a.video)
        rep.append(f"Hình đứng yên > 3,5 s: {len(fr)} đoạn" +
                   (" (" + ", ".join(f"{s:.0f}s+{d:.1f}" for s, d in fr[:8]) + ("…" if len(fr) > 8 else "") + ")" if fr else ""))
        if fr:
            fails.append(f"{len(fr)} đoạn hình đứng yên → thêm chuyển động ≤ 2,5 s/lần (Ken Burns ảnh, đếm số, nhãn mới)")

    if a.project:
        proj_files = collect_project_html_files(a.project)
        all_html = "\n".join(txt for _, txt in proj_files)
        empty = re.findall(r"<!--asset:([\w-]+)--><!--/asset:\1-->", all_html)
        rep.append(f"Ô ảnh/bản đồ còn trống: {len(empty)}" + (f" ({', '.join(empty)})" if empty else ""))
        if empty:
            fails.append(f"còn ô giữ chỗ {', '.join(empty)} → fetch_assets.py hoặc ghi trong ASSETS.md cho người dùng thay")

        raw_imgs = check_raw_image_slots(proj_files)
        rep.append(f"Kiểm tra slot ảnh <img>: {len(raw_imgs)} lỗi" + (f" ({'; '.join(raw_imgs[:3])})" if raw_imgs else ""))
        if raw_imgs:
            fails.append(f"slot ảnh bị hiện text đường dẫn thay vì <img>: {'; '.join(raw_imgs[:3])}")

        wm = check_forbidden_watermarks(proj_files)
        rep.append(f"Kiểm tra chữ thương hiệu cấm (VOX): {len(wm)} lỗi" + (f" ({'; '.join(wm[:3])})" if wm else ""))
        if wm:
            fails.append(f"còn chữ VOX hiển thị trong video: {'; '.join(wm[:3])}")

        typo = check_vietnamese_typography(proj_files)
        rep.append(f"Kiểm tra dãn dòng & chống mất dấu tiếng Việt: {len(typo)} lỗi" + (f" ({'; '.join(typo[:4])})" if typo else ""))
        if typo:
            fails.append(f"chữ quá sát/dễ đè hoặc mất dấu tiếng Việt: {'; '.join(typo[:4])}")

        ov = []
        for fn, txt in proj_files:
            ov.extend(f"{fn}:{x}" for x in check_title_overlaps(txt))
        rep.append(f"Kiểm tra đè chữ tiêu đề 2+ dòng: {len(ov)} lỗi" + (f" ({'; '.join(ov[:4])})" if ov else ""))
        if ov:
            fails.append(f"tiêu đề 2+ dòng đè chữ bên dưới: {'; '.join(ov[:4])} → bọc flex-column thay vì position:absolute cố định")

        jit = check_text_jitter_and_stamp_overlap(proj_files)
        rep.append(f"Kiểm tra giật chữ & đè popup/stamp: {len(jit)} lỗi" + (f" ({'; '.join(jit[:3])})" if jit else ""))
        if jit:
            fails.append(f"lỗi giật chữ hoặc popup che chữ: {'; '.join(jit[:3])}")

        sw = check_word_swap_overflow(proj_files)
        rep.append(f"Kiểm tra tràn/đè chữ word_swap: {len(sw)} lỗi" + (f" ({'; '.join(sw[:3])})" if sw else ""))
        if sw:
            fails.append(f"lỗi tràn/đè chữ word_swap: {'; '.join(sw[:3])}")

    print("\n".join(rep))
    print("\nKẾT QUẢ: " + ("ĐẠT" if not fails else "CHƯA ĐẠT"))
    for f in fails:
        print("  - " + f)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
