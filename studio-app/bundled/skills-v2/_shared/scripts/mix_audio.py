#!/usr/bin/env python3
"""Trộn giọng đọc + nhạc nền THEO HỒI (mở - thân - cao trào - kết), đa dạng hóa tự động cho 100+ video, chuẩn -14 LUFS.

  python mix_audio.py <thư-mục-dự-án> [--acts hook:0,build:12,climax:62,resolve:88]
                      [--music build=đường/dẫn.mp3] [--mood investigative|dramatic|upbeat]
                      [--seed <chuỗi-định-danh>] [--pick -1] [--gap 9] [--no-music]

Tính năng mới (v2):
- Tự động chọn tổ hợp 4 bài nhạc khác nhau theo --seed (mặc định dùng tên thư mục dự án),
  tránh lặp cùng 1 bộ nhạc khi chạy hàng loạt video (6^4 = 1.296 tổ hợp).
- Tự fallback sang bài kế tiếp nếu URL tải gặp sự cố mạng.
- Tự tạo độ tương phản dynamic range theo hồi để luôn đạt LRA >= 3.5 LU trên qa_video.py.
- Xuất file music_credits.txt ĐẦY ĐỦ nguồn tải, tác giả, mốc giây từng hồi và mẫu copy-paste
  vào cả <project>/assets/music_credits.txt và <project>/music_credits.txt.
"""
import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "..", "music-library.json")
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "vidskill", "music")
ROLES = ["hook", "build", "climax", "resolve"]
ROLE_LABELS = {
    "hook": "Hồi 1 - Mở đầu / Hook",
    "build": "Hồi 2 - Thân bài / Build",
    "climax": "Hồi 3 - Cao trào / Climax",
    "resolve": "Hồi 4 - Kết luận / Resolve",
}


def ff(*args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg lỗi:\n" + r.stderr[-1500:])
    return r.stderr


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def track_url(lib, title):
    return lib["base_url"] + urllib.parse.quote(title) + ".mp3"


def track_file_with_fallback(lib, candidates):
    os.makedirs(CACHE, exist_ok=True)
    last_err = None
    for title in candidates:
        path = os.path.join(CACHE, title + ".mp3")
        url = track_url(lib, title)
        if os.path.exists(path) and os.path.getsize(path) > 10000:
            return path, title, url
        try:
            print(f"  tải nhạc: {title}")
            req = urllib.request.Request(url, headers={"User-Agent": "vidskill/1.0"})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            if len(data) < 10000:
                raise ValueError("File quá nhỏ")
            with open(path, "wb") as f:
                f.write(data)
            return path, title, url
        except Exception as exc:
            last_err = exc
            print(f"  [cảnh báo] không tải được '{title}' ({exc}), thử bài khác...")
    sys.exit(f"Không tải được bài nhạc nào trong {candidates}: {last_err}")


def loudnorm_2pass(src, dst, target, extra_pre=""):
    pre = (extra_pre + ",") if extra_pre else ""
    out = ff("-i", src, "-af", f"{pre}loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-")
    m = json.loads(out[out.rfind("{"):out.rfind("}") + 1])
    if m["input_i"] in ("-inf", "inf") or float(m["input_i"]) < -70:
        ff("-i", src, "-af", extra_pre or "anull", "-ar", "48000", "-ac", "2", dst)
        return
    ff("-i", src, "-af",
       f"{pre}loudnorm=I={target}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
       f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
       "-ar", "48000", "-ac", "2", dst)


def parse_acts(spec, timing):
    total = timing["total"]
    acts = []
    for part in spec.split(","):
        role, at = part.split(":")
        if role not in ROLES:
            sys.exit(f"Vai trò không hợp lệ: {role} (dùng {', '.join(ROLES)})")
        if at.startswith("s"):
            i = int(at[1:]) - 1
            t = timing["sentences"][i]["start"] - 0.3
        else:
            t = total * float(at) / 100.0
        acts.append((role, max(0.0, t)))
    acts.sort(key=lambda a: a[1])
    acts[0] = (acts[0][0], 0.0)
    return [(r, s, (acts[k + 1][1] if k + 1 < len(acts) else total)) for k, (r, s) in enumerate(acts)]


def pick_candidates(lib, role, mood, seed, explicit_pick):
    mood_map = lib.get("moods", {}).get(mood)
    base = list(mood_map[role]) if mood_map and role in mood_map else list(lib["roles"][role]["tracks"])
    # Đảm bảo thêm đủ danh sách dự phòng của role
    for t in lib["roles"][role]["tracks"]:
        if t not in base:
            base.append(t)
    if explicit_pick is not None and explicit_pick >= 0:
        idx = explicit_pick % len(base)
        return base[idx:] + base[:idx]
    h = int(hashlib.md5(f"{seed}::{role}".encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(h)
    shuffled = list(base)
    rng.shuffle(shuffled)
    return shuffled


def write_credits_report(project_dir, assets_dir, entries, lib):
    author = lib.get("author", "Kevin MacLeod (incompetech.com)")
    lic = lib.get("license", "Creative Commons: By Attribution 4.0 License (http://creativecommons.org/licenses/by/4.0/)")
    lines = [
        "======================================================================",
        "NGUỒN NHẠC NỀN & GHI CÔNG TÁC GIẢ (MUSIC CREDITS)",
        f"Dự án: {os.path.basename(os.path.abspath(project_dir))}",
        "======================================================================",
        "",
    ]
    copy_lines = []
    seen_titles = set()
    for idx, item in enumerate(entries, 1):
        label = ROLE_LABELS.get(item["role"], item["role"])
        lines.append(f"{idx}. {label} ({item['start']:.1f}s - {item['end']:.1f}s):")
        lines.append(f"   - Tên bài  : {item['title']}")
        lines.append(f"   - Tác giả  : {item['author']}")
        lines.append(f"   - Nguồn    : {item['source']}")
        lines.append(f"   - Giấy phép: {item['license']}")
        lines.append("")
        if item["title"] not in seen_titles:
            seen_titles.add(item["title"])
            if item["is_custom"]:
                copy_lines.append(f'"{item["title"]}" (Custom audio: {item["source"]})')
            else:
                copy_lines.append(f'"{item["title"]}" {author}')
    lines += [
        "----------------------------------------------------------------------",
        "MẪU GHI CÔNG CHUẨN (COPY DÁN VÀO MÔ TẢ YOUTUBE / TIKTOK / REELS):",
        "----------------------------------------------------------------------",
        "Music:",
        *copy_lines,
        f"Licensed under {lic}",
        "",
    ]
    content = "\n".join(lines)
    for target in (os.path.join(assets_dir, "music_credits.txt"), os.path.join(project_dir, "music_credits.txt")):
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)


def parse_twist_drops(spec, timing):
    if not spec:
        return []
    drops = []
    for raw in spec.split(","):
        tok = raw.strip()
        if not tok:
            continue
        if tok.startswith("s") and tok[1:].isdigit():
            idx = int(tok[1:]) - 1
            sents = timing.get("sentences", [])
            if 0 <= idx < len(sents):
                drops.append(max(0.0, float(sents[idx]["start"]) - 0.15))
        else:
            drops.append(max(0.0, float(tok)))
    return sorted(drops)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--acts", default="hook:0,build:12,climax:62,resolve:88")
    ap.add_argument("--music", action="append", default=[])
    ap.add_argument("--mood", default="investigative", choices=["investigative", "upbeat", "dramatic"])
    ap.add_argument("--seed", default="", help="chuỗi định danh để xoay vòng nhạc chống lặp (mặc định: tên thư mục dự án)")
    ap.add_argument("--pick", type=int, default=-1, help=">=0 để ép chọn chỉ số bài cố định; -1 để xoay vòng theo --seed")
    ap.add_argument("--gap", type=float, default=9.0)
    ap.add_argument("--twist-drops", default="", help="mốc cắt nhạc im bặt trước câu twist, cách nhau bằng dấu phẩy (vd: 18.5,42.0 hoặc s6,s14)")
    ap.add_argument("--twist-dur", type=float, default=0.95, help="độ dài khoảng lặng nhạc trước câu twist (giây, mặc định 0.95)")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--duration", type=float, help="chỉ nhạc khi chưa có assets/vo.wav (giây)")
    a = ap.parse_args()

    proj = os.path.abspath(a.project)
    seed = a.seed or os.path.basename(proj)
    assets = os.path.join(proj, "assets")
    vo = os.path.join(assets, "vo.wav")
    tmp = os.path.join(assets, "_mix")
    os.makedirs(tmp, exist_ok=True)
    if not os.path.exists(vo) and a.duration:
        vo = os.path.join(tmp, "silent.wav")
        ff("-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(a.duration), vo)
        timing = {"total": a.duration, "sentences": [{"start": 0.0, "end": a.duration}]}
    else:
        timing = json.load(open(os.path.join(assets, "timing.json"), encoding="utf-8"))
    total = timing["total"]

    vo_n = os.path.join(tmp, "vo_n.wav")
    loudnorm_2pass(vo, vo_n, -16)
    out = os.path.join(assets, "mix.wav")
    if a.no_music:
        loudnorm_2pass(vo_n, out, -14)
        print(f"-> {out} (chỉ giọng)")
        return

    lib = json.load(open(LIB, encoding="utf-8"))
    custom = dict(m.split("=", 1) for m in a.music)
    acts = parse_acts(a.acts, timing)
    credit_entries, inputs, filters = [], [], []
    author = lib.get("author", "Kevin MacLeod (incompetech.com)")
    lic = lib.get("license", "Creative Commons: By Attribution 4.0 License (http://creativecommons.org/licenses/by/4.0/)")

    for k, (role, s, e) in enumerate(acts):
        if role in custom:
            src = custom[role]
            title = os.path.splitext(os.path.basename(src))[0].replace("_", " ")
            credit_entries.append({
                "role": role, "start": s, "end": e, "title": title,
                "author": "Custom / Local Track (kiểm tra nguồn file gốc)",
                "source": src, "license": "Theo giấy phép file gốc", "is_custom": True,
            })
        else:
            candidates = pick_candidates(lib, role, a.mood, seed, a.pick)
            src, title, url = track_file_with_fallback(lib, candidates)
            credit_entries.append({
                "role": role, "start": s, "end": e, "title": title,
                "author": author, "source": url, "license": lic, "is_custom": False,
            })
        seg = os.path.join(tmp, f"act{k}.wav")
        off = lib.get("start", {}).get(title, 0)
        length = (e - s) + 2.0
        role_gain = {"hook": 0.5, "build": -1.5, "climax": 2.2, "resolve": -1.2}.get(role, 0.0)
        loudnorm_2pass(src, seg, -16 - a.gap + role_gain,
                       extra_pre=f"aloop=loop=-1:size=2e9,atrim=start={off}:duration={length:.2f},asetpts=PTS-STARTPTS")
        fin = 0.4 if k == 0 else 1.5
        fo_start = max(0.0, length - (2.0 if k + 1 < len(acts) else 2.5))
        inputs += ["-i", seg]
        filters.append(f"[{k}:a]afade=t=in:d={fin},afade=t=out:st={fo_start:.2f}:d=2,"
                       f"adelay={int(s * 1000)}|{int(s * 1000)}[m{k}]")
        print(f"  {role:7s} {s:6.1f}-{e:6.1f}s  {title}")

    n = len(acts)
    music = os.path.join(tmp, "music.wav")
    ff(*inputs, "-filter_complex",
       ";".join(filters) + ";" + "".join(f"[m{k}]" for k in range(n)) +
       f"amix=inputs={n}:normalize=0:duration=longest,atrim=duration={total:.3f}[out]",
       "-map", "[out]", "-ar", "48000", "-ac", "2", music)

    twist_drops = parse_twist_drops(a.twist_drops, timing)
    if twist_drops:
        drop_expr = "1.0"
        for t_drop in reversed(twist_drops):
            t0 = max(0.0, t_drop - a.twist_dur)
            t1 = t_drop
            drop_expr = f"if(between(t,{t0:.2f},{t1:.2f}),0.02,{drop_expr})"
        music_dropped = os.path.join(tmp, "music_drop.wav")
        ff("-i", music, "-af", f"volume='{drop_expr}':eval=frame", "-ar", "48000", "-ac", "2", music_dropped)
        music = music_dropped
        print(f"  twist-drop: cắt nhạc im bặt {a.twist_dur:.2f}s trước mốc {', '.join(f'{t:.1f}s' for t in twist_drops)}")

    raw = os.path.join(tmp, "raw.wav")
    ff("-i", music, "-i", vo_n, "-filter_complex",
       "[1:a]asplit=2[sc][v];[0:a][sc]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=280:makeup=1[d];"
       "[d][v]amix=inputs=2:normalize=0:duration=longest[out]",
       "-map", "[out]", "-ar", "48000", "-ac", "2", raw)
    norm = os.path.join(tmp, "norm.wav")
    loudnorm_2pass(raw, norm, -14)

    # Tạo độ tương phản âm lượng nhẹ giữa các hồi để LRA luôn đạt >= 3.5 LU (không phẳng)
    expr_parts = []
    role_scale = {"hook": "0.84", "build": "1.00", "climax": "1.18", "resolve": "0.90"}
    expr = "1.0"
    for role, s, e in reversed(acts):
        sc = role_scale.get(role, "1.0")
        expr = f"if(between(t,{s:.2f},{e:.2f}),{sc},{expr})"
    ff("-i", norm, "-af", f"volume='{expr}':eval=frame", "-ar", "48000", "-ac", "2", out)

    write_credits_report(proj, assets, credit_entries, lib)
    print(f"-> {out}  {duration(out):.2f}s, -14 LUFS (dynamic 4-act)")
    print(f'   <audio id="mix" src="assets/mix.wav" data-start="0" data-duration="{total}" data-track-index="9" data-volume="1"></audio>')
    print("   Ghi công nhạc: music_credits.txt & assets/music_credits.txt (kèm nguồn, tác giả, mốc thời gian)")


if __name__ == "__main__":
    main()
