#!/usr/bin/env python3
"""Thêm nhạc nền cho video người nói: tách giọng từ video đã cắt rồi trộn bằng _shared/scripts/mix_audio.py.

  python mix_talking_head.py <project> [--video assets/edited-clean.mp4] [--words assets/raw.mistakes-transcript.json]
                             [--gap 11] [các tùy chọn khác của mix_audio.py: --mood, --music build=f.mp3, --no-music, --seed]

Ra <project>/assets/mix.wav (+ music_credits.txt). build_talking_head.py tự dùng mix.wav khi có.
Mặc định nhạc thấp hơn giọng 11 dB (herk: 9-14 dB), tự hạ dưới lời nói, chuẩn -14 LUFS.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_talking_head import SENTENCE_END, load_words  # noqa: E402
from reframe import probe_video  # noqa: E402

MIX_AUDIO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "_shared", "scripts", "mix_audio.py"))


def sentences_from_words(words, total):
    """Chia câu theo dấu câu hoặc khoảng ngừng > 0.6 s để mix_audio hạ nhạc đúng chỗ có lời."""
    if not words:
        return [{"start": 0.0, "end": total}]
    out, start = [], words[0][1]
    for i, (text, _, end) in enumerate(words):
        nxt = words[i + 1][1] if i + 1 < len(words) else None
        if nxt is None or text[-1:] in SENTENCE_END or nxt - end > 0.6:
            out.append({"start": round(start, 3), "end": round(end, 3)})
            if nxt is not None:
                start = nxt
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--video", default=None, help="Video đã cắt (mặc định assets/edited-clean.mp4)")
    ap.add_argument("--words", default=None, help="Transcript từng từ khớp video đã cắt")
    ap.add_argument("--gap", default="11", help="Nhạc thấp hơn giọng bao nhiêu dB (mặc định 11)")
    args, rest = ap.parse_known_args()

    proj = os.path.abspath(args.project)
    assets = os.path.join(proj, "assets")
    video = os.path.join(proj, args.video or "assets/edited-clean.mp4")
    if not os.path.isfile(video):
        sys.exit(f"Không thấy video: {video}")
    total = probe_video(video)[2]

    vo = os.path.join(assets, "vo.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ac", "1", "-ar", "48000", vo], check=True)
    words = load_words(proj, args.words) if args.words else []
    timing = {"total": round(total, 3), "sentences": sentences_from_words(words, total)}
    with open(os.path.join(assets, "timing.json"), "w", encoding="utf-8") as f:
        json.dump(timing, f, ensure_ascii=False, indent=1)
    print(f"Giọng: {vo} ({total:.1f}s, {len(timing['sentences'])} câu)")

    subprocess.run([sys.executable, MIX_AUDIO, proj, "--gap", str(args.gap)] + rest, check=True)


if __name__ == "__main__":
    main()
