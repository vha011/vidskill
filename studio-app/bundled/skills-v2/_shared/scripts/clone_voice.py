#!/usr/bin/env python3
"""Nhân bản giọng nói (voice clone) cho Vidskill Studio — lưu vào kho giọng riêng của người dùng.

  python clone_voice.py list
  python clone_voice.py add    --name "<Tên giọng>" --audio "<file hoặc nhiều file>" [--desc "..."]
  python clone_voice.py remove --name "<Tên giọng>"
  python clone_voice.py say    --name "<Tên giọng>" --text "<câu>" --out preview.wav
  python clone_voice.py gen    --name "<Tên giọng>" --audio <file...> --text "<câu mẫu>" --out preview.wav [--desc "..."] [--speed 1.0] [--no-trim-silence] [--no-trim-long]

`gen` là luồng của trang Upload Giọng trong Studio: convert mẫu về WAV 48 kHz mono
16-bit PCM bằng ffmpeg (cắt khoảng lặng/chuẩn hoá/cắt 45s theo cờ), enroll giọng,
rồi gen ngay câu mẫu nghe thử (tốc độ áp bằng atempo vì VieNeu không có tham số tốc độ).

Kho giọng: `~/.vieneu/user_voices_v3_turbo.json` (biến môi trường `VIENEU_HOME` đổi thư mục gốc).
Đây **chính là** file mà app Gradio của VieNeu dùng, nên giọng clone ở đây xuất hiện luôn
trong dropdown của VieNeu và ngược lại. Không ghi vào `voices_v3_turbo.json` đóng gói trong
package (nâng cấp thư viện sẽ xoá mất).

`add` nhận nhiều file audio: VieNeu tự nối + khử nhiễu + cắt lấy đoạn sạch, nên đưa 20–60 giây
giọng nói rõ ràng (không nhạc nền) là tốt nhất.

Mọi lệnh in JSON ra stdout (một dòng) để Studio đọc; log tiến trình ra stderr.

Chạy bằng python của VieNeu-TTS:
  <ROOT>/voiceclone/.venv/Scripts/python.exe skills-v2/_shared/scripts/clone_voice.py ...
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))


def _resolve_root():
    """Goc layout chua voiceclone: app truyen VIDSKILL_ROOT; fallback suy tu
    vi tri script (bundled/runtime: lui 3 cap; dev: lui 4 cap)."""
    env = os.environ.get("VIDSKILL_ROOT")
    if env and os.path.isdir(env):
        return env
    up3 = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
    if os.path.isdir(os.path.join(up3, "voiceclone")):
        return up3
    return os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))


ROOT = _resolve_root()
# VieNeu-TTS la ten cu o bo cuc dev - chi con la fallback khi voiceclone vang mat.
VIENEU_DIR = os.path.join(ROOT, "voiceclone") if os.path.isdir(os.path.join(ROOT, "voiceclone")) else os.path.join(ROOT, "VieNeu-TTS")
sys.path.insert(0, os.path.join(VIENEU_DIR, "src"))


def out(obj) -> None:
    """In kết quả JSON ra stdout (Studio parse dòng cuối)."""
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _load_app():
    """Nạp `apps/user_voices.py` của VieNeu-TTS (không import cả package Gradio)."""
    apps_dir = VIENEU_DIR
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



def _ffmpeg() -> str:
    import shutil

    ff = shutil.which("ffmpeg")
    if not ff:
        raise RuntimeError("Không tìm thấy ffmpeg trong PATH — không convert được file mẫu về WAV 48 kHz.")
    return ff


def _run_ffmpeg(args) -> None:
    import subprocess

    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    res = subprocess.run([_ffmpeg(), "-y", *args], capture_output=True, text=True, creationflags=flags)
    if res.returncode != 0:
        tail = (res.stderr or "").strip()[-400:]
        raise RuntimeError(f"ffmpeg lỗi: {tail}")


def _convert_ref(inputs, workdir: str, trim_silence: bool, trim_long: bool):
    """Convert từng file mẫu về WAV 48 kHz · mono · 16-bit PCM (đúng badge trên trang
    Upload Giọng), nối nhiều file thành một mẫu; tuỳ chọn cắt khoảng lặng đầu/cuối +
    chuẩn hoá âm lượng, và cắt 45s tối ưu khi clip dài hơn 60s.
    Trả (đường dẫn file mẫu đã convert, số giây)."""
    import soundfile as sf

    converted = []
    for idx, src in enumerate(inputs):
        dst = os.path.join(workdir, f"ref_{idx}.wav")
        af = []
        if trim_silence:
            af += [
                "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1",
                "areverse",
                "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1",
                "areverse",
                "loudnorm=I=-16:TP=-1.5:LRA=11",
            ]
        af.append("aresample=48000")
        _run_ffmpeg(["-i", src, "-vn", "-ac", "1", "-ar", "48000", "-sample_fmt", "s16", "-af", ",".join(af), dst])
        converted.append(dst)
    ref = converted[0]
    if len(converted) > 1:
        list_file = os.path.join(workdir, "concat.txt")
        with open(list_file, "w", encoding="utf-8") as f:
            for c in converted:
                f.write("file '" + c.replace("\\", "/") + "'\n")
        merged = os.path.join(workdir, "ref_merged.wav")
        _run_ffmpeg(["-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", merged])
        ref = merged
    secs = float(sf.info(ref).duration)
    if trim_long and secs > 60:
        orig = secs
        cut = os.path.join(workdir, "ref_45.wav")
        _run_ffmpeg(["-i", ref, "-t", "45", "-c", "copy", cut])
        ref = cut
        secs = float(sf.info(ref).duration)
        log(f"Clip dài {orig:.1f}s > 60s — đã cắt còn 45s tối ưu.")
    log(f"Đã convert mẫu: {secs:.1f}s @ 48000 Hz, mono, 16-bit PCM")
    return ref, secs


def cmd_gen(args) -> int:
    """Luồng của trang Upload Giọng: convert mẫu → enroll giọng clone → gen câu mẫu nghe thử."""
    uv = _load_app()
    audio = [p for p in (args.audio or []) if os.path.isfile(p)]
    missing = [p for p in (args.audio or []) if not os.path.isfile(p)]
    if missing:
        out({"ok": False, "error": "Không thấy file audio: " + ", ".join(missing)})
        return 1
    if not audio:
        out({"ok": False, "error": "Thiếu --audio (cần ít nhất 1 file mẫu)"})
        return 1
    workdir = tempfile.mkdtemp(prefix="clone_gen_")
    try:
        ref, ref_secs = _convert_ref(
            audio, workdir, trim_silence=not args.no_trim_silence, trim_long=not args.no_trim_long
        )
    except Exception as e:  # noqa: BLE001
        log(traceback.format_exc())
        out({"ok": False, "error": str(e)})
        return 1
    tts = _tts(load_clones=False)
    try:
        name = uv.save_user_voice(
            tts, args.name, ref, denoise=not args.no_denoise, description=args.desc or ""
        )
    except Exception as e:  # noqa: BLE001
        log(traceback.format_exc())
        out({"ok": False, "error": str(e)})
        return 1
    log(f"Đã enroll giọng clone '{name}' (mẫu {ref_secs:.1f}s).")
    # Gen câu mẫu bằng chính giọng vừa clone để nghe thử ngay trên trang.
    tts = _tts()
    try:
        wav = tts.infer(args.text, voice=name)
    except Exception as e:  # noqa: BLE001
        log(traceback.format_exc())
        out({"ok": False, "error": f"Đã lưu giọng nhưng gen câu mẫu lỗi: {e}"})
        return 1
    raw_out = os.path.join(workdir, "preview_raw.wav")
    tts.save(wav, raw_out)
    speed = min(1.5, max(0.8, float(args.speed or 1.0)))
    out_dir = os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)
    try:
        # VieNeu không có tham số tốc độ — áp tốc độ lên bản nghe thử bằng atempo của ffmpeg.
        _run_ffmpeg(
            ["-i", raw_out, "-af", f"atempo={speed:.3f},aresample=48000",
             "-ac", "1", "-ar", "48000", "-sample_fmt", "s16", args.out]
        )
    except Exception as e:  # noqa: BLE001
        out({"ok": False, "error": f"Đã lưu giọng nhưng xuất bản nghe thử lỗi: {e}"})
        return 1
    _sync_html()
    out({"ok": True, "id": name, "preview": args.out, "ref_seconds": round(ref_secs, 1), "speed": speed})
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

    g = sub.add_parser("gen")
    g.add_argument("--name", required=True)
    g.add_argument("--audio", nargs="+", required=True)
    g.add_argument("--desc", default="")
    g.add_argument("--text", required=True)
    g.add_argument("--out", required=True)
    g.add_argument("--speed", type=float, default=1.0)
    g.add_argument("--no-denoise", action="store_true")
    g.add_argument("--no-trim-silence", action="store_true")
    g.add_argument("--no-trim-long", action="store_true")

    args = ap.parse_args()
    handlers = {"list": cmd_list, "add": cmd_add, "remove": cmd_remove, "say": cmd_say, "gen": cmd_gen}
    try:
        return handlers[args.cmd](args)
    except Exception as e:  # noqa: BLE001
        log(traceback.format_exc())
        out({"ok": False, "error": str(e)})
        return 1


if __name__ == "__main__":
    sys.exit(main())
