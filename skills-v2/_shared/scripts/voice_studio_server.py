#!/usr/bin/env python3
"""Local HTTP bridge cho trang nghe_thu_giong.html.

Chạy:
  python skills-v2/_shared/scripts/voice_studio_server.py

Mở trình duyệt:
  http://127.0.0.1:8765/nghe_thu_giong.html

Khi người dùng upload giọng riêng trên trang, server tự:
  1. Chuẩn hóa file audio đầu vào về đúng chuẩn WAV 48 kHz · Mono · 16-bit PCM (pcm_s16le) qua FFmpeg.
  2. Gọi `clone_voice.py add` để đăng ký giọng vào kho giọng riêng cục bộ.
  3. Gọi `clone_voice.py say` để gen câu đọc mẫu lưu thẳng vào `voice_samples/<Ten_Giong>.wav`.
  4. Chuẩn hóa file đầu ra về đúng 48 kHz · Mono · 16-bit PCM và trả JSON về trình duyệt.
"""
from __future__ import annotations

import email
import email.policy
import json
import os
import re
import subprocess
import sys
import tempfile
import wave
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
VIDSKILL = HERE.parent.parent.parent
ROOT = VIDSKILL.parent
VOICE_SAMPLES = VIDSKILL / "voice_samples"
CUSTOM_VOICES_JS = VOICE_SAMPLES / "custom_voices.js"
CLONE_SCRIPT = HERE / "clone_voice.py"
PORT = int(os.environ.get("VOICE_STUDIO_PORT", "8765"))
LANG_NAMES = {"vi": "Việt", "en": "Anh", "other": "Ngoại ngữ"}


def load_saved_voices() -> list[dict]:
    if not CUSTOM_VOICES_JS.is_file():
        return []
    txt = CUSTOM_VOICES_JS.read_text(encoding="utf-8")
    m = re.search(r"window\.SAVED_CUSTOM_VOICES\s*=\s*(\[[\s\S]*\])\s*;?", txt)
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def write_saved_voices(voices: list[dict]) -> None:
    VOICE_SAMPLES.mkdir(parents=True, exist_ok=True)
    header = "// Danh sách giọng clone đã lưu vĩnh viễn vào trang nghe_thu_giong.html (tự động cập nhật bởi voice_studio_server.py)\n"
    payload = json.dumps(voices, ensure_ascii=False, indent=2)
    CUSTOM_VOICES_JS.write_text(f"{header}window.SAVED_CUSTOM_VOICES = {payload};\n", encoding="utf-8")


def find_tts_python() -> str:
    win_py = ROOT / "VieNeu-TTS" / ".venv" / "Scripts" / "python.exe"
    if win_py.is_file():
        return str(win_py)
    unix_py = ROOT / "VieNeu-TTS" / ".venv" / "bin" / "python"
    if unix_py.is_file():
        return str(unix_py)
    return sys.executable


def sanitize_filename(name: str) -> str:
    clean = re.sub(r'[\\/:*?"<>|]+', "", name.strip())
    clean = re.sub(r"\s+", "_", clean) or "Giong_Rieng"
    return f"{clean}.wav"


def convert_to_standard_wav(src: Path, dst: Path) -> float:
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(src),
            "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le",
            str(dst),
        ],
        check=True,
        capture_output=True,
    )
    with wave.open(str(dst), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def parse_multipart(content_type: str, body: bytes) -> tuple[dict[str, str], bytes | None, str]:
    header = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8")
    msg = email.message_from_bytes(header + body, policy=email.policy.default)
    fields: dict[str, str] = {}
    audio_bytes: bytes | None = None
    audio_name = "upload.wav"
    if msg.is_multipart():
        for part in msg.iter_parts():
            cd = part.get_content_disposition()
            if cd != "form-data":
                continue
            name = part.get_param("name", header="content-disposition")
            filename = part.get_filename()
            payload = part.get_payload(decode=True) or b""
            if filename:
                audio_bytes = payload
                audio_name = filename
            elif name:
                fields[name] = payload.decode("utf-8", errors="replace")
    return fields, audio_bytes, audio_name


class VoiceStudioHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(VIDSKILL), **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def _send_json(self, code: int, obj: dict):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        route = self.path.split("?")[0]
        if route == "/api/delete-voice":
            self._handle_delete_voice()
            return
        if route != "/api/clone-voice":
            self._send_json(404, {"ok": False, "error": "Not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            ctype = self.headers.get("Content-Type", "")
            fields, audio_bytes, audio_name = parse_multipart(ctype, body)
            if not audio_bytes:
                self._send_json(400, {"ok": False, "error": "Thiếu file âm thanh upload"})
                return

            voice_name = (fields.get("name") or "Giọng Riêng").strip()
            gender = (fields.get("gender") or "Nam").strip()
            region = (fields.get("region") or "Bắc").strip()
            style = (fields.get("style") or "Giọng riêng tự nhiên").strip()
            ref_lang = (fields.get("ref_lang") or "vi").strip()
            out_lang = (fields.get("out_lang") or "vi").strip()
            default_txt = (
                "Hello, this is a custom voice test for your explainer video. "
                "Today we will uncover the fascinating story behind these numbers."
                if out_lang == "en"
                else "Xin chào, đây là giọng đọc thử nghiệm dùng cho video giải thích của bạn. "
                     "Hôm nay chúng ta sẽ cùng khám phá câu chuyện đằng sau những con số thú vị này."
            )
            sample_text = (fields.get("text") or default_txt).strip()
            desc = f"{gender} · Miền {region} · {style} · Mẫu:{ref_lang.upper()}→Đọc:{out_lang.upper()}"

            VOICE_SAMPLES.mkdir(parents=True, exist_ok=True)
            out_name = sanitize_filename(voice_name)
            final_wav = VOICE_SAMPLES / out_name
            tts_py = find_tts_python()

            with tempfile.TemporaryDirectory() as td:
                td_path = Path(td)
                raw_in = td_path / ("raw_" + Path(audio_name).name)
                raw_in.write_bytes(audio_bytes)
                std_ref = td_path / "ref_48k_mono.wav"
                convert_to_standard_wav(raw_in, std_ref)

                # 1. Enroll custom voice
                r_add = subprocess.run(
                    [tts_py, str(CLONE_SCRIPT), "add", "--name", voice_name, "--audio", str(std_ref), "--desc", desc],
                    capture_output=True, text=True, check=False,
                )
                if r_add.returncode != 0:
                    self._send_json(500, {"ok": False, "error": f"Enroll failed: {r_add.stderr[-400:]}"})
                    return

                # 2. Generate demo sample sentence
                raw_gen = td_path / "gen_raw.wav"
                r_say = subprocess.run(
                    [tts_py, str(CLONE_SCRIPT), "say", "--name", voice_name, "--text", sample_text, "--out", str(raw_gen)],
                    capture_output=True, text=True, check=False,
                )
                if r_say.returncode != 0 or not raw_gen.is_file():
                    self._send_json(500, {"ok": False, "error": f"Generate failed: {r_say.stderr[-400:]}"})
                    return

                # 3. Convert generated sample to exact 48kHz Mono 16-bit PCM WAV
                dur = convert_to_standard_wav(raw_gen, final_wav)

            entry = {
                "id": voice_name,
                "file": out_name,
                "gender": gender,
                "region": region,
                "style": style,
                "refLang": ref_lang,
                "outLang": out_lang,
                "langLabel": f"Mẫu: {LANG_NAMES.get(ref_lang, ref_lang)} → Đọc: {LANG_NAMES.get(out_lang, out_lang)}",
                "duration": round(dur, 1),
                "format": "WAV · 48kHz · Mono · 16-bit",
                "mode": "Đã lưu & gen giọng AI",
                "savedOnDisk": True,
            }
            saved = [v for v in load_saved_voices() if v.get("id") != voice_name]
            saved.insert(0, entry)
            write_saved_voices(saved)

            self._send_json(200, {
                "ok": True,
                "id": voice_name,
                "file": out_name,
                "sample_url": f"http://127.0.0.1:{PORT}/voice_samples/{out_name}",
                "duration": round(dur, 1),
                "entry": entry,
            })
        except Exception as e:
            self._send_json(500, {"ok": False, "error": str(e)})

    def _handle_delete_voice(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8", errors="replace")
            payload = json.loads(raw or "{}")
            voice_name = (payload.get("id") or "").strip()
            file_name = (payload.get("file") or "").strip()
            if not voice_name:
                self._send_json(400, {"ok": False, "error": "Thiếu tên giọng cần xóa"})
                return

            saved = [v for v in load_saved_voices() if v.get("id") != voice_name]
            write_saved_voices(saved)

            if file_name:
                wav_path = (VOICE_SAMPLES / Path(file_name).name).resolve()
                if wav_path.parent == VOICE_SAMPLES.resolve() and wav_path.is_file():
                    wav_path.unlink()

            tts_py = find_tts_python()
            subprocess.run(
                [tts_py, str(CLONE_SCRIPT), "remove", "--name", voice_name],
                capture_output=True, text=True, check=False,
            )
            self._send_json(200, {"ok": True, "id": voice_name})
        except Exception as e:
            self._send_json(500, {"ok": False, "error": str(e)})


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), VoiceStudioHandler)
    print(f"Voice Studio Server đang chạy tại: http://127.0.0.1:{PORT}/nghe_thu_giong.html")
    print("Nhấn Ctrl+C để dừng.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng server.")


if __name__ == "__main__":
    main()
