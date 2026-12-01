#!/usr/bin/env python3
"""Nhân bản giọng nói (voice clone) cho Vidskill Studio — lưu vào kho giọng riêng của người dùng.

  python clone_voice.py list
  python clone_voice.py add    --name "<Tên giọng>" --audio "<file hoặc nhiều file>" [--desc "..."]
  python clone_voice.py remove --name "<Tên giọng>"
  python clone_voice.py say    --name "<Tên giọng>" --text "<câu>" --out preview.wav

Kho giọng: `~/.vieneu/user_voices_v3_turbo.json` (biến môi trường `VIENEU_HOME` đổi thư mục gốc).
Đây **chính là** file mà app Gradio của VieNeu dùng, nên giọng clone ở đây xuất hiện luôn
trong dropdown của VieNeu và ngược lại. Không ghi vào `voices_v3_turbo.json` đóng gói trong
package (nâng cấp thư viện sẽ xoá mất).

`add` nhận nhiều file audio: VieNeu tự nối + khử nhiễu + cắt lấy đoạn sạch, nên đưa 20–60 giây
giọng nói rõ ràng (không nhạc nền) là tốt nhất.

Mọi lệnh in JSON ra stdout (một dòng) để Studio đọc; log tiến trình ra stderr.

Chạy bằng python của VieNeu-TTS:
  <ROOT>/VieNeu-TTS/.venv/Scripts/python.exe skills-v2/_shared/scripts/clone_voice.py ...
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
# <ROOT>/vidskill/skills-v2/_shared/scripts/clone_voice.py → lùi 4 cấp.
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "VieNeu-TTS", "src"))


def out(obj) -> None:
    """In kết quả JSON ra stdout (Studio parse dòng cuối)."""
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _load_app():
    """Nạp `apps/user_voices.py` của VieNeu-TTS (không import cả package Gradio)."""
    apps_dir = os.path.join(ROOT, "VieNeu-TTS")
    if apps_dir not in sys.path:
        sys.path.insert(0, apps_dir)
    import importlib.util

    path = os.path.join(apps_dir, "apps", "user_voices.py")
    spec = importlib.util.spec_from_file_location("vieneu_user_voices", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Không nạp được {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tts(load_clones: bool = True):
    log("Nạp VieNeu-TTS (v3 Turbo)…")
    from vieneu import Vieneu

    tts = Vieneu()
    if load_clones:
        # Giọng clone KHÔNG nằm trong file preset đóng gói của VieNeu mà ở
        # `~/.vieneu/user_voices_v3_turbo.json`. Phải nạp thủ công, nếu không
        # `infer(voice="<tên clone>")` sẽ báo không tìm thấy.
        try:
            uv = _load_app()
            names = uv.load_user_voices(tts)
            if names:
                log(f"Đã nạp {len(names)} giọng clone: {', '.join(names)}")
        except Exception as e:  # noqa: BLE001
            log(f"(bỏ qua) không nạp được giọng clone: {e}")
    return tts


def _saved_names(uv, tts) -> list:
    """Danh sách giọng clone đã lưu — đọc thẳng từ file, không dựa vào cờ `_user`
    (cờ đó chỉ tồn tại trong RAM của phiên đã tạo giọng)."""
    import json as _json

    path = uv.user_voices_path(tts)
    if not path.is_file():
        return []
    try:
        data = _json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return []
    return list((data.get("presets") or {}).keys())


def _saved_path(uv, tts):
    return uv.user_voices_path(tts)


def cmd_list(_args) -> int:
    uv = _load_app()
    tts = _tts(load_clones=False)
    names = _saved_names(uv, tts)
    items = []
    for n in names:
        e = tts._preset_voices.get(n) or {}
        items.append(
            {
                "id": n,
                "gender": e.get("gender", ""),
                "description": e.get("description", ""),
            }
        )
    out({"ok": True, "voices": items, "path": str(_saved_path(uv, tts))})
    return 0


def cmd_add(args) -> int:
    uv = _load_app()
    audio = [p for p in (args.audio or []) if os.path.isfile(p)]
    missing = [p for p in (args.audio or []) if not os.path.isfile(p)]
    if missing:
        out({"ok": False, "error": "Không thấy file audio: " + ", ".join(missing)})
        return 1
    if not audio:
        out({"ok": False, "error": "Thiếu --audio (cần ít nhất 1 file .wav/.mp3)"})
        return 1

    tts = _tts(load_clones=False)

    # Nhiều file: nối thành một mẫu duy nhất để VieNeu chỉ phải enroll một lần.
    ref = audio[0]
    tmp = None
    try:
        if len(audio) > 1:
            log(f"Nối {len(audio)} file mẫu thành 1 clip…")
            import numpy as np
            import soundfile as sf

            frames = []
            sr = None
            for p in audio:
                wav, s = sf.read(p, dtype="float32", always_2d=False)
                if wav.ndim > 1:
                    wav = wav.mean(axis=1)
                if sr is None:
                    sr = s
                elif s != sr:
                    raise RuntimeError(
                        f"Tần số lấy mẫu khác nhau ({s} vs {sr}) — hãy chuyển hết về cùng một tần số."
                    )
                frames.append(wav)
            merged = np.concatenate(frames)
            fd, tmp = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            sf.write(tmp, merged, sr)
            ref = tmp
            log(f"Clip gộp: {len(merged) / sr:.1f}s @ {sr} Hz")
        else:
            import soundfile as sf

            info = sf.info(ref)
            log(f"Clip mẫu: {info.duration:.1f}s @ {info.samplerate} Hz, {info.channels} kênh")
    except Exception as e:  # noqa: BLE001
        log(traceback.format_exc())
        out({"ok": False, "error": f"Không chuẩn bị được audio mẫu: {e}"})
        return 1

    try:
        name = uv.save_user_voice(
            tts, args.name, ref, denoise=not args.no_denoise, description=args.desc or ""
        )
    except Exception as e:  # noqa: BLE001
        log(traceback.format_exc())
        out({"ok": False, "error": str(e)})
        return 1
    finally:
        if tmp and os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass

    _sync_html()
    out({"ok": True, "id": name, "path": str(uv.user_voices_path(tts))})
    return 0


def _sync_html() -> None:
    """Tự động chạy sync_voices_html.py để đồng bộ voice_samples/custom_voices.js cho trang nghe_thu_giong.html."""
    sync_script = os.path.join(HERE, "sync_voices_html.py")
    if not os.path.isfile(sync_script):
        return
    try:
        import subprocess
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        res = subprocess.run(
            [sys.executable, sync_script],
            capture_output=True, text=True, check=False, creationflags=flags,
        )
        if res.stdout.strip():
            log(res.stdout.strip())
        if res.returncode != 0 and res.stderr.strip():
            log(f"(bỏ qua) sync_voices_html.py lỗi: {res.stderr.strip()}")
    except Exception as e:  # noqa: BLE001
        log(f"(bỏ qua) không đồng bộ được HTML giọng: {e}")


def cmd_remove(args) -> int:
    uv = _load_app()
    tts = _tts(load_clones=False)
    if args.name not in _saved_names(uv, tts):
        out({"ok": False, "error": f"'{args.name}' không phải giọng đã clone (không xoá được)."})
        return 1
    # Nạp lại kèm giọng clone để `delete_user_voice` (cần cờ `_user`) hoạt động.
    tts = _tts()
    uv.delete_user_voice(tts, args.name)
    _sync_html()
    out({"ok": True, "id": args.name})
    return 0


def cmd_say(args) -> int:
    """Đọc thử một câu bằng giọng đã clone (hoặc giọng preset của VieNeu)."""
    tts = _tts()
    try:
        wav = tts.infer(args.text, voice=args.name)
    except Exception as e:  # noqa: BLE001
        log(traceback.format_exc())
        out({"ok": False, "error": str(e)})
        return 1
    out_dir = os.path.dirname(os.path.abspath(args.out))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    tts.save(wav, args.out)
    _sync_html()
    out({"ok": True, "out": args.out, "secs": round(len(wav) / tts.sample_rate, 2)})
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(add_help=True, description="Quản lý giọng clone của Vidskill Studio")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list")

    a = sub.add_parser("add")
    a.add_argument("--name", required=True)
    a.add_argument("--audio", nargs="+", required=True)
    a.add_argument("--desc", default="")
    a.add_argument("--no-denoise", action="store_true")

    r = sub.add_parser("remove")
    r.add_argument("--name", required=True)

    s = sub.add_parser("say")
    s.add_argument("--name", required=True)
    s.add_argument("--text", required=True)
    s.add_argument("--out", required=True)

    args = ap.parse_args()
    handlers = {"list": cmd_list, "add": cmd_add, "remove": cmd_remove, "say": cmd_say}
    try:
        return handlers[args.cmd](args)
    except Exception as e:  # noqa: BLE001
        log(traceback.format_exc())
        out({"ok": False, "error": str(e)})
        return 1


if __name__ == "__main__":
    sys.exit(main())
