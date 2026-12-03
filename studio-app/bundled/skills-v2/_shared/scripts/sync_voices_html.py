#!/usr/bin/env python3
"""Quét thư mục `voice_samples/` để tự đồng bộ giọng mới vào trang `nghe_thu_giong.html`.

Cách dùng:
  python skills-v2/_shared/scripts/sync_voices_html.py

Chức năng:
  1. Quét toàn bộ file `.wav` (và `.mp3`/`.m4a`/`.ogg`/`.flac`) trong `voice_samples/`.
  2. Bỏ qua 25 giọng có sẵn mặc định.
  3. Nếu file mới chưa đúng chuẩn `WAV · 48 kHz · Mono · 16-bit PCM`, tự động convert qua FFmpeg.
  4. Ghi danh sách giọng riêng vào `voice_samples/custom_voices.js` (được `nghe_thu_giong.html` tự nạp kể cả khi mở bằng `file:///`).
  5. File nào bị xóa khỏi `voice_samples/` cũng tự động được gỡ khỏi trang.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
VIDSKILL = HERE.parent.parent.parent
VOICE_SAMPLES = VIDSKILL / "voice_samples"
CUSTOM_VOICES_JS = VOICE_SAMPLES / "custom_voices.js"

BUILTIN_FILES = {
    "Adam_bựa.wav", "Trúc_Ly.wav", "Thiện_Minh.wav", "Mai_Anh.wav", "Hải_Đăng.wav",
    "Thùy_Dung.wav", "Thiền_Tâm_Đức.wav", "Ngọc_Huyền.wav", "Quang_Sơn.wav", "Ngọc_Trân.wav",
    "Minh_Đức.wav", "Phạm_Tuyên.wav", "Thái_Sơn.wav", "Xuân_Vĩnh.wav", "Thanh_Bình.wav",
    "Ngọc_Linh.wav", "Đoan_Trang.wav", "Thục_Đoan.wav", "Minh_Triết.wav", "Mỹ_Duyên.wav",
    "Quỳnh_Anh.wav", "Đức_Trí.wav", "Kim_Thanh.wav", "Adam.wav", "Quốc_Tuấn.wav",
}
AUDIO_EXTS = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm", ".aac"}


def load_existing() -> dict[str, dict]:
    if not CUSTOM_VOICES_JS.is_file():
        return {}
    txt = CUSTOM_VOICES_JS.read_text(encoding="utf-8")
    m = re.search(r"window\.SAVED_CUSTOM_VOICES\s*=\s*(\[[\s\S]*\])\s*;?", txt)
    if not m:
        return {}
    try:
        items = json.loads(m.group(1))
        return {it["file"]: it for it in items if isinstance(it, dict) and it.get("file")}
    except Exception:
        return {}


def ensure_standard_wav(path: Path) -> tuple[Path, float]:
    """Đảm bảo file là WAV 48kHz Mono 16-bit PCM. Trả về (đường dẫn .wav, thời lượng giây)."""
    needs_convert = path.suffix.lower() != ".wav"
    if not needs_convert:
        try:
            with wave.open(str(path), "rb") as w:
                if w.getnchannels() == 1 and w.getframerate() == 48000 and w.getsampwidth() == 2:
                    return path, w.getnframes() / 48000.0
                needs_convert = True
        except Exception:
            needs_convert = True

    dst = path.with_suffix(".wav")
    tmp = dst.with_suffix(".tmp.wav")
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(path), "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(tmp)],
        check=True,
        capture_output=True,
        creationflags=flags,
    )
    tmp.replace(dst)
    if path != dst and path.is_file():
        path.unlink()
    with wave.open(str(dst), "rb") as w:
        dur = w.getnframes() / float(w.getframerate())
    print(f"  [CONVERT] {path.name} -> {dst.name} (48kHz · Mono · 16-bit, {dur:.1f}s)")
    return dst, dur


def main() -> None:
    VOICE_SAMPLES.mkdir(parents=True, exist_ok=True)
    existing = load_existing()

    candidates = sorted(
        p for p in VOICE_SAMPLES.iterdir()
        if p.is_file() and p.suffix.lower() in AUDIO_EXTS and p.name not in BUILTIN_FILES
    )

    voices: list[dict] = []
    for p in candidates:
        wav_path, dur = ensure_standard_wav(p)
        prev = existing.get(wav_path.name) or {}
        voice_id = prev.get("id") or wav_path.stem.replace("_", " ").strip()
        voices.append({
            "id": voice_id,
            "file": wav_path.name,
            "gender": prev.get("gender") or "Nam",
            "region": prev.get("region") or "Bắc",
            "style": prev.get("style") or "Giọng riêng tự nhiên",
            "refLang": prev.get("refLang") or "vi",
            "outLang": prev.get("outLang") or "vi",
            "speed": prev.get("speed") or 1.0,
            "langLabel": prev.get("langLabel") or "",
            "duration": round(dur, 1),
            "format": "WAV · 48kHz · Mono · 16-bit",
            "mode": prev.get("mode") or "Đã lưu trên ổ cứng",
            "savedOnDisk": True,
        })

    header = "// Danh sách giọng riêng đã lưu vĩnh viễn vào trang nghe_thu_giong.html (tự động cập nhật bởi voice_studio_server.py / sync_voices_html.py)\n"
    payload = json.dumps(voices, ensure_ascii=False, indent=2)
    CUSTOM_VOICES_JS.write_text(f"{header}window.SAVED_CUSTOM_VOICES = {payload};\n", encoding="utf-8")
    print(f"Đã đồng bộ {len(voices)} giọng riêng vào {CUSTOM_VOICES_JS}")


if __name__ == "__main__":
    main()
