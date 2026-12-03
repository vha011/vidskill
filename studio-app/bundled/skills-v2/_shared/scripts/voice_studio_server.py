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
import socket
import subprocess
import sys
import tempfile
import wave
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
VIDSKILL = HERE.parent.parent.parent
_env_root = os.environ.get("VIDSKILL_ROOT")
ROOT = Path(_env_root) if _env_root else VIDSKILL.parent


def _vieneu_dir() -> Path:
    for base in (VIDSKILL, ROOT):
        for name in ("voiceclone", "VieNeu-TTS"):  # VieNeu-TTS: fallback bo cuc dev cu
            d = base / name
            if d.is_dir():
                return d
    return ROOT / "voiceclone"
VOICE_SAMPLES = VIDSKILL / "voice_samples"
CUSTOM_VOICES_JS = VOICE_SAMPLES / "custom_voices.js"
CLONE_SCRIPT = HERE / "clone_voice.py"
PORT = int(os.environ.get("VOICE_STUDIO_PORT", "8765"))
LANG_NAMES = {"vi": "Việt", "en": "Anh", "other": "Ngoại ngữ"}
SUBPROC_FLAGS = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0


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
    win_py = _vieneu_dir() / ".venv" / "Scripts" / "python.exe"
    if win_py.is_file():
        return str(win_py)
    unix_py = _vieneu_dir() / ".venv" / "bin" / "python"
    if unix_py.is_file():
        return str(unix_py)
    return sys.executable


def sanitize_filename(name: str) -> str:
    clean = re.sub(r'[\\/:*?"<>|]+', "", name.strip())
    clean = re.sub(r"\s+", "_", clean) or "Giong_Rieng"
    return f"{clean}.wav"


def convert_to_standard_wav(src: Path, dst: Path, speed: float = 1.0) -> float:
    speed = max(0.7, min(1.8, float(speed)))
    cmd = ["ffmpeg", "-y", "-i", str(src)]
    if abs(speed - 1.0) > 0.01:
        cmd += ["-af", f"atempo={speed:.3f}"]
    cmd += ["-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(dst)]
    subprocess.run(cmd, check=True, capture_output=True, creationflags=SUBPROC_FLAGS)
    with wave.open(str(dst), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def rename_in_user_voices_json(old_name: str, new_name: str) -> None:
    home = Path(os.environ.get("VIENEU_HOME") or (Path.home() / ".vieneu"))
    for fname in ("user_voices_v3_turbo.json", "user_voices_v3_nano.json"):
        p = home / fname
        if not p.is_file():
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            presets = data.get("presets")
            if isinstance(presets, dict) and old_name in presets:
                presets[new_name] = presets.pop(old_name)
                p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass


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

    def log_message(self, format, *args):
        # Dưới pythonw.exe, sys.stderr có thể là None -> bỏ qua log nếu không có stderr
        if sys.stderr is not None:
            super().log_message(format, *args)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        if self.path.split("?")[0] == "/api/health":
            self._send_json(200, {"ok": True, "port": PORT})
            return
        super().do_GET()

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
        if route == "/api/rename-voice":
            self._handle_rename_voice()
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
            try:
                speed = max(0.8, min(1.5, float(fields.get("speed") or "1.0")))
            except ValueError:
                speed = 1.0
            default_txt = (
                "Hello, this is a custom voice test for your explainer video. "
                "Today we will uncover the fascinating story behind these numbers."
                if out_lang == "en"
                else "Xin chào, đây là giọng đọc thử nghiệm dùng cho video giải thích của bạn. "
                     "Hôm nay chúng ta sẽ cùng khám phá câu chuyện đằng sau những con số thú vị này."
            )
            sample_text = (fields.get("text") or default_txt).strip()
            desc = f"{gender} · Miền {region} · {style} · Mẫu:{ref_lang.upper()}→Đọc:{out_lang.upper()} · {speed:.2f}x"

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
                    capture_output=True, text=True, check=False, creationflags=SUBPROC_FLAGS,
                )
                if r_add.returncode != 0:
                    self._send_json(500, {"ok": False, "error": f"Enroll failed: {r_add.stderr[-400:]}"})
                    return

                # 2. Generate demo sample sentence
                raw_gen = td_path / "gen_raw.wav"
                r_say = subprocess.run(
                    [tts_py, str(CLONE_SCRIPT), "say", "--name", voice_name, "--text", sample_text, "--out", str(raw_gen)],
                    capture_output=True, text=True, check=False, creationflags=SUBPROC_FLAGS,
                )
                if r_say.returncode != 0 or not raw_gen.is_file():
                    self._send_json(500, {"ok": False, "error": f"Generate failed: {r_say.stderr[-400:]}"})
                    return

                # 3. Convert generated sample to exact 48kHz Mono 16-bit PCM WAV (applying requested speed)
                dur = convert_to_standard_wav(raw_gen, final_wav, speed=speed)

            entry = {
                "id": voice_name,
                "file": out_name,
                "gender": gender,
                "region": region,
                "style": style,
                "refLang": ref_lang,
                "outLang": out_lang,
                "speed": round(speed, 2),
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
                capture_output=True, text=True, check=False, creationflags=SUBPROC_FLAGS,
            )
            self._send_json(200, {"ok": True, "id": voice_name})
        except Exception as e:
            self._send_json(500, {"ok": False, "error": str(e)})

    def _handle_rename_voice(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8", errors="replace")
            payload = json.loads(raw or "{}")
            old_id = (payload.get("old_id") or "").strip()
            new_id = (payload.get("new_id") or "").strip()
            old_file = (payload.get("old_file") or "").strip()
            if not old_id or not new_id:
                self._send_json(400, {"ok": False, "error": "Thiếu tên cũ hoặc tên mới"})
                return

            new_file = sanitize_filename(new_id)
            if old_file:
                old_wav = (VOICE_SAMPLES / Path(old_file).name).resolve()
                new_wav = (VOICE_SAMPLES / new_file).resolve()
                if old_wav.parent == VOICE_SAMPLES.resolve() and old_wav.is_file() and old_wav != new_wav:
                    old_wav.replace(new_wav)

            saved = load_saved_voices()
            for v in saved:
                if v.get("id") == old_id:
                    v["id"] = new_id
                    v["file"] = new_file
            write_saved_voices(saved)
            rename_in_user_voices_json(old_id, new_id)

            self._send_json(200, {
                "ok": True,
                "id": new_id,
                "file": new_file,
                "sample_url": f"http://127.0.0.1:{PORT}/voice_samples/{new_file}",
            })
        except Exception as e:
            self._send_json(500, {"ok": False, "error": str(e)})


def is_port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.4):
            return True
    except OSError:
        return False


def register_windows_protocol() -> None:
    """Đăng ký custom URL protocol `vidskill-voice://` trong HKCU để trình duyệt bật server tự động."""
    if sys.platform != "win32":
        print("Chỉ hỗ trợ đăng ký protocol tự động trên Windows.")
        return
    import winreg

    py_dir = Path(sys.executable).resolve().parent
    pyw = py_dir / "pythonw.exe"
    exe = str(pyw if pyw.is_file() else Path(sys.executable).resolve())
    script = str(Path(__file__).resolve())
    cmd = f'"{exe}" "{script}"'

    base = r"Software\Classes\vidskill-voice"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base) as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "URL:Vidskill Voice Studio Protocol")
        winreg.SetValueEx(k, "URL Protocol", 0, winreg.REG_SZ, "")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base + r"\shell\open\command") as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, cmd)
    print(f"Đã đăng ký protocol vidskill-voice:// -> {cmd}")


def main():
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")

    if "--register-protocol" in sys.argv:
        register_windows_protocol()
        return

    # Tránh bật trùng server nếu cổng 8765 đã chạy sẵn
    if is_port_open("127.0.0.1", PORT):
        print(f"Voice Studio Server đã chạy sẵn tại http://127.0.0.1:{PORT} — bỏ qua khởi chạy mới.")
        return

    server = ThreadingHTTPServer(("127.0.0.1", PORT), VoiceStudioHandler)
    print(f"Voice Studio Server đang chạy tại: http://127.0.0.1:{PORT}/nghe_thu_giong.html")
    print("Nhấn Ctrl+C để dừng.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng server.")


if __name__ == "__main__":
    main()
