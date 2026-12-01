#!/usr/bin/env python3
"""Gộp danh sách cắt của herk (cut-silences + cut-mistakes) thành MỘT danh sách giữ lại trên video gốc,
căn theo khung hình, xuất video đã cắt trong MỘT lần encode, và ghi file đúng schema short-form-edit.

  python finalize_cut.py <project> [--raw assets/raw.mp4] [--words assets/raw.json]
                         [--silence-edl assets/raw.silence-edl.json] [--mistakes-edl assets/raw.mistakes-edl.json]
                         [--out assets/edited-clean.mp4] [--lead 0.1] [--no-render] [--no-cuts]

Ghi:
  assets/edited-clean.mp4      video đã cắt (30 fps, keyframe mỗi 30 khung) — trừ khi --no-render
  assets/transcript.json       từ giữ lại: text, start/end (timeline đã cắt), sourceStart/sourceEnd (video gốc)
  assets/edit-decisions.json   duration, fps, keeps [{sourceStart, sourceEnd, start, end}], removals kèm lý do

Vì sao không dùng video do cut-silences/apply-cuts --apply xuất ra: hai lần encode nối đoạn làm lệch
khớp môi khoảng 1 khung ở nửa số chỗ nối (bài học của herk). Ở đây cắt thẳng từ raw một lần.
--no-cuts: không cắt gì (vd. giọng VieNeu đã sạch): chỉ ghi transcript.json + edit-decisions.json.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile

FPS = 30


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=r_frame_rate:format=duration", "-of", "json", path], capture_output=True, text=True)
    info = json.loads(r.stdout or "{}")
    dur = float(info.get("format", {}).get("duration", 0) or 0)
    rate = (info.get("streams") or [{}])[0].get("r_frame_rate", "30/1")
    num, den = (rate.split("/") + ["1"])[:2]
    src_fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    return dur, src_fps


def map_through(keeps, a, b):
    """Đổi khoảng [a, b] trên timeline đã cắt (của keeps) về các khoảng trên timeline gốc."""
    out, cum = [], 0.0
    for k in keeps:
        length = k["end"] - k["start"]
        lo, hi = max(a, cum), min(b, cum + length)
        if hi > lo:
            out.append({"start": k["start"] + lo - cum, "end": k["start"] + hi - cum})
        cum += length
    return out


def snap(t, fps):
    return round(round(t * fps) / fps, 6)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--raw", default="assets/raw.mp4")
    ap.add_argument("--words", default=None, help="Transcript gốc (mặc định assets/raw.json)")
    ap.add_argument("--silence-edl", default="assets/raw.silence-edl.json")
    ap.add_argument("--mistakes-edl", default="assets/raw.mistakes-edl.json")
    ap.add_argument("--out", default="assets/edited-clean.mp4")
    ap.add_argument("--lead", type=float, default=0.1, help="Lời nói bắt đầu sau tối đa bao nhiêu giây (herk: 0,1 s)")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--no-cuts", action="store_true")
    a = ap.parse_args()

    proj = os.path.abspath(a.project)
    P = lambda rel: rel if os.path.isabs(rel) else os.path.join(proj, rel)  # noqa: E731
    raw = P(a.raw)
    words_path = P(a.words or os.path.splitext(a.raw)[0] + ".json")
    tr = load_json(words_path)
    words = [w for w in tr["words"] if w.get("type", "word") == "word" and str(w.get("text", "")).strip()]
    src_dur, src_fps = probe(raw) if os.path.isfile(raw) else (float(tr.get("audio_duration_secs") or words[-1]["end"]), FPS)
    grid = src_fps if src_fps > 1 else FPS

    removals = []
    if a.no_cuts:
        keeps = [{"start": 0.0, "end": src_dur}]
    else:
        sil = P(a.silence_edl)
        if os.path.isfile(sil):
            e1 = load_json(sil)
            keeps = [{"start": k["start"], "end": k["end"]} for k in e1["keep_ranges"]]
            removals += [{"sourceStart": round(d["start"], 3), "sourceEnd": round(d["end"], 3),
                          "reason": "; ".join(d.get("reasons", [])) or "khoảng lặng"} for d in e1.get("delete_ranges", [])]
        else:
            keeps = [{"start": 0.0, "end": src_dur}]
        mis = P(a.mistakes_edl)
        if os.path.isfile(mis):
            e2 = load_json(mis)
            for d in e2.get("delete_ranges", []):
                for piece in map_through(keeps, d["start"], d["end"]):
                    removals.append({"sourceStart": round(piece["start"], 3), "sourceEnd": round(piece["end"], 3),
                                     "reason": "; ".join(d.get("reasons", [])) or "lỗi nói"})
            keeps = [p for k in e2["keep_ranges"] for p in map_through(keeps, k["start"], k["end"])]

    # Lời nói bắt đầu ngay (herk: trong 0,1 s), cắt bỏ phần đầu thừa.
    if keeps and words and not a.no_cuts:
        keeps[0]["start"] = max(keeps[0]["start"], words[0]["start"] - a.lead)

    snapped = []
    for i, k in enumerate(sorted(keeps, key=lambda k: k["start"])):
        # Đoạn đầu làm tròn lên để lời nói không bắt đầu muộn hơn --lead.
        s = math.ceil(k["start"] * grid - 1e-6) / grid if i == 0 else snap(k["start"], grid)
        e = snap(min(k["end"], src_dur), grid)
        if snapped and s <= snapped[-1]["end"] + 1e-6:
            snapped[-1]["end"] = max(snapped[-1]["end"], e)
        elif e - s >= 2 / grid:
            snapped.append({"start": s, "end": e})
    if not snapped:
        sys.exit("Không còn đoạn nào để giữ")

    out_keeps, cum = [], 0.0
    for k in snapped:
        length = k["end"] - k["start"]
        out_keeps.append({"sourceStart": round(k["start"], 6), "sourceEnd": round(k["end"], 6),
                          "start": round(cum, 6), "end": round(cum + length, 6)})
        cum += length
    duration = round(cum, 3)

    kept, dropped = [], []
    for w in words:
        k = next((k for k in out_keeps if w["start"] >= k["sourceStart"] - 0.016 and w["end"] <= k["sourceEnd"] + 0.016), None)
        if not k:
            dropped.append(w["text"])
            continue
        off = k["start"] - k["sourceStart"]
        kept.append({"text": w["text"], "start": round(max(k["start"], w["start"] + off), 3),
                     "end": round(min(k["end"], w["end"] + off), 3),
                     "sourceStart": round(w["start"], 3), "sourceEnd": round(w["end"], 3), "type": "word"})

    with open(os.path.join(proj, "assets", "transcript.json"), "w", encoding="utf-8") as f:
        json.dump({"language": tr.get("language", "vi"), "audio_duration_secs": duration, "words": kept},
                  f, ensure_ascii=False, indent=1)
    with open(os.path.join(proj, "assets", "edit-decisions.json"), "w", encoding="utf-8") as f:
        json.dump({"duration": duration, "fps": FPS, "sourceFps": round(grid, 3), "keeps": out_keeps,
                   "removals": sorted(removals, key=lambda r: r["sourceStart"])}, f, ensure_ascii=False, indent=1)
    print(f"Giữ {len(out_keeps)} đoạn, {src_dur:.2f}s -> {duration:.2f}s; {len(kept)} từ giữ, {len(dropped)} từ bỏ")
    if dropped:
        print("  Từ bị bỏ:", " ".join(dropped))

    if a.no_render or a.no_cuts or not os.path.isfile(raw):
        return
    # Một lần encode; fade 8 ms ở mỗi chỗ nối (chỗ nối nằm trong khoảng lặng) để tránh tiếng tách.
    lines = []
    for i, k in enumerate(out_keeps):
        d = k["sourceEnd"] - k["sourceStart"]
        lines.append(f"[0:v]trim=start={k['sourceStart']:.6f}:end={k['sourceEnd']:.6f},setpts=PTS-STARTPTS,fps={FPS}[v{i}];")
        lines.append(f"[0:a]atrim=start={k['sourceStart']:.6f}:end={k['sourceEnd']:.6f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d=0.008,afade=t=out:st={max(0.0, d - 0.008):.6f}:d=0.008[a{i}];")
    lines.append("".join(f"[v{i}][a{i}]" for i in range(len(out_keeps))) + f"concat=n={len(out_keeps)}:v=1:a=1[v][a]")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
        tf.write("\n".join(lines))
        script = tf.name
    out = P(a.out)
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-filter_complex_script", script,
                        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                        "-pix_fmt", "yuv420p", "-g", str(FPS), "-keyint_min", str(FPS),
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out], check=True)
    finally:
        os.remove(script)
    got = probe(out)[0]
    print(f"-> {out} ({got:.3f}s; kế hoạch {duration:.3f}s)")
    if abs(got - duration) > 2 / FPS:
        print(f"  [CẢNH BÁO] thời lượng video lệch kế hoạch {got - duration:+.3f}s")


if __name__ == "__main__":
    main()
