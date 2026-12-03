#!/usr/bin/env python3
"""Sinh giọng đọc từng câu, ghép thành vo.wav với khoảng nghỉ đủ dài, xuất timing.json.

Dùng (bằng python của VieNeu-TTS, hoặc python bất kỳ nếu các file câu đã có sẵn):
  python build_voiceover.py <thư-mục-dự-án> script.json

script.json:
  {
    "voice": "<ID giọng, xem preview_voices.bat>",
    "pauses": {"sentence": 0.7, "scene": 1.3, "question": 1.5},   # tùy chọn
    "lead": 0.5, "tail": 1.5,                                     # tùy chọn
    "sentences": [
      {"text": "Câu 1.", "pause": "sentence"},
      {"text": "Câu cuối của cảnh.", "pause": "scene"},
      {"text": "Câu hỏi dẫn dắt?", "pause": "question"}
    ]
  }
`pause` = khoảng lặng SAU câu đó. Câu cuối cảnh dùng "scene" để chuyển cảnh không bị dồn.

Kết quả (trong <thư-mục-dự-án>/assets/):
  vo_NN.wav  từng câu | vo.wav  bản ghép | timing.json  thời điểm bắt đầu/kết thúc mỗi câu
Thời lượng cảnh trên timeline = end của câu cuối cảnh + khoảng nghỉ (đã có trong "scene_end").
"""
import json
import os
import sys
import wave

DEFAULT_PAUSES = {"sentence": 0.7, "scene": 1.3, "question": 1.5}


def _load_user_voices(tts, root):
    """Nạp giọng clone của người dùng (~/.vieneu/user_voices_v3_turbo.json) vào engine.

    Giọng clone KHÔNG nằm trong preset đóng gói của VieNeu; không nạp thủ công thì
    `infer(voice="<tên clone>")` báo không tìm thấy giọng. Lỗi khi nạp không chặn
    pipeline — giọng preset vẫn chạy bình thường (cùng cách clone_voice.py làm).
    """
    try:
        apps_dir = os.path.join(root, "voiceclone") if os.path.isdir(os.path.join(root, "voiceclone")) else os.path.join(root, "VieNeu-TTS")
        if apps_dir not in sys.path:
            sys.path.insert(0, apps_dir)
        import importlib.util

        path = os.path.join(apps_dir, "apps", "user_voices.py")
        spec = importlib.util.spec_from_file_location("vieneu_user_voices", path)
        if spec is None or spec.loader is None:
            return
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        names = mod.load_user_voices(tts)
        if names:
            print(f"Đã nạp {len(names)} giọng clone: {', '.join(names)}", file=sys.stderr)
    except Exception as e:  # noqa: BLE001
        print(f"(bỏ qua) không nạp được giọng clone: {e}", file=sys.stderr)


def synth(items, default_voice, paths):
    here = os.path.dirname(os.path.abspath(__file__))
    env = os.environ.get("VIDSKILL_ROOT")
    if env and os.path.isdir(env):
        root = env
    else:
        up3 = os.path.abspath(os.path.join(here, "..", "..", ".."))
        root = up3 if os.path.isdir(os.path.join(up3, "voiceclone")) else os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    vieneu_dir = os.path.join(root, "voiceclone") if os.path.isdir(os.path.join(root, "voiceclone")) else os.path.join(root, "VieNeu-TTS")
    sys.path.insert(0, os.path.join(vieneu_dir, "src"))
    from vieneu import Vieneu

    tts = Vieneu()
    _load_user_voices(tts, root)
    try:
        for item, path in zip(items, paths):
            if os.path.exists(path):
                continue
            v = item.get("voice") or default_voice
            tts.save(tts.infer(item["text"], voice=v), path)
    finally:
        tts.close()


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    proj, script_path = sys.argv[1], sys.argv[2]
    cfg = json.load(open(script_path, encoding="utf-8"))
    pauses = {**DEFAULT_PAUSES, **cfg.get("pauses", {})}
    lead, tail = float(cfg.get("lead", 0.5)), float(cfg.get("tail", 1.5))
    items = cfg["sentences"]
    default_voice = cfg.get("voice")
    assets = os.path.join(proj, "assets")
    os.makedirs(assets, exist_ok=True)
    paths = [os.path.join(assets, f"vo_{i + 1:02d}.wav") for i in range(len(items))]

    if not all(os.path.exists(p) for p in paths):
        synth(items, default_voice, paths)

    params, frames, timing = None, [], []
    t = lead
    out_frames = []

    def silence(sec):
        n = int(round(sec * params.framerate))
        return b"\x00" * (n * params.nchannels * params.sampwidth)

    for i, (item, path) in enumerate(zip(items, paths)):
        with wave.open(path, "rb") as w:
            p = w.getparams()
            data = w.readframes(w.getnframes())
        if params is None:
            params = p
            out_frames.append(silence(lead))
        elif (p.nchannels, p.sampwidth, p.framerate) != (params.nchannels, params.sampwidth, params.framerate):
            sys.exit(f"{path}: định dạng WAV khác các câu trước")
        dur = p.nframes / p.framerate
        kind = item.get("pause", "sentence")
        if i < len(items) - 1:
            gap = float(kind) if isinstance(kind, (int, float)) else pauses[kind]
        else:
            gap = tail
        out_frames += [data, silence(gap)]
        timing.append({
            "i": i + 1, "text": item["text"], "voice": item.get("voice") or default_voice,
            "start": round(t, 3), "end": round(t + dur, 3),
            "pause_after": gap, "kind": str(kind), "scene_end": round(t + dur + gap, 3),
        })
        t += dur + gap

    out = os.path.join(assets, "vo.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(params.nchannels)
        w.setsampwidth(params.sampwidth)
        w.setframerate(params.framerate)
        w.writeframes(b"".join(out_frames))
    json.dump({"total": round(t, 3), "sentences": timing},
              open(os.path.join(assets, "timing.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(f"{out}  tổng {t:.2f}s, {len(items)} câu")
    for x in timing:
        print(f"  {x['i']:02d} {x['start']:7.2f}-{x['end']:7.2f}  nghỉ {x['pause_after']:.1f}s ({x['kind']})")


if __name__ == "__main__":
    main()
