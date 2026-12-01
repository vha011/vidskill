#!/usr/bin/env python3
"""AI Geek Documentary — Multi-Voice & Cameo Voiceover Builder (VieNeu-TTS Offline).

Usage:
  python build_vo_cameo.py <project_dir> <script.json>

script.json format:
{
  "voice": "Minh Đức",          // Default narrator voice (or auto-read from voice_choice.txt)
  "lead": 0.4,                  // Initial silence (seconds)
  "tail": 1.4,                  // Trailing silence (seconds)
  "pauses": {"sentence": 0.65, "scene": 1.1, "cameo": 0.55},
  "lines": [
    {
      "id": "b1",
      "text": "Ngày 28 tháng 6 năm 1914.",
      "role": "narrator",
      "pause": "scene"
    },
    {
      "id": "c1",
      "text": "Dừng lại! Anh đi nhầm đường rồi!",
      "role": "cameo",
      "voice": "Hải Đăng",
      "speaker": "THỐNG ĐỐC POTIOREK · CẦU LATIN",
      "quote": "“Dừng lại! Anh đi nhầm đường rồi!”",
      "fx": "archive",          // Optional: "none" | "archive" | "radio"
      "pause": "cameo"
    }
  ]
}

Outputs in <project_dir>/assets/:
  - vo_<id>.wav   individual lines
  - vo.wav        stitched 48 kHz mono master voiceover
  - timing.json   exact start/end timestamps + cameo_quotes list for board_engine.py
"""
import json
import os
import sys
import wave
import numpy as np

DEFAULT_PAUSES = {"sentence": 0.65, "scene": 1.15, "question": 1.35, "cameo": 0.55}


def find_root():
    here = os.path.dirname(os.path.abspath(__file__))
    # skills-v2/aigeek-documentary/scripts -> repo -> <ROOT>
    return os.path.abspath(os.path.join(here, "..", "..", "..", ".."))


def default_voice_from_repo():
    here = os.path.dirname(os.path.abspath(__file__))
    vc = os.path.abspath(os.path.join(here, "..", "..", "..", "voice_choice.txt"))
    if os.path.exists(vc):
        v = open(vc, encoding="utf-8").read().strip()
        if v:
            return v
    return "Minh Đức"


def apply_cameo_fx(audio: np.ndarray, sr: int, fx: str) -> np.ndarray:
    """Apply subtle period archival / radio EQ so cameo voices sit authentically in documentary mix."""
    if not fx or fx == "none":
        return audio
    try:
        from scipy.signal import butter, sosfilt
        if fx == "radio":
            sos = butter(4, [380, 3100], btype="bandpass", fs=sr, output="sos")
            y = sosfilt(sos, audio)
            rng = np.random.default_rng(19)
            y = np.tanh(y * 1.35) * 0.85 + rng.normal(0, 0.004, len(y)).astype(np.float32)
            return y.astype(np.float32)
        if fx == "archive":
            sos = butter(3, [260, 4200], btype="bandpass", fs=sr, output="sos")
            y = sosfilt(sos, audio)
            rng = np.random.default_rng(11)
            y = np.tanh(y * 1.15) * 0.92 + rng.normal(0, 0.002, len(y)).astype(np.float32)
            return y.astype(np.float32)
    except Exception:
        pass
    return audio


def resample_linear(x: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    if sr_in == sr_out:
        return x
    n_out = int(round(len(x) * sr_out / sr_in))
    xp = np.linspace(0.0, 1.0, len(x), endpoint=False)
    xq = np.linspace(0.0, 1.0, n_out, endpoint=False)
    return np.interp(xq, xp, x).astype(np.float32)


def build_voiceover(proj_dir: str, script_path: str):
    cfg = json.load(open(script_path, encoding="utf-8"))
    pauses = {**DEFAULT_PAUSES, **cfg.get("pauses", {})}
    lead = float(cfg.get("lead", 0.4))
    tail = float(cfg.get("tail", 1.4))
    narrator_voice = cfg.get("voice") or default_voice_from_repo()
    lines = cfg.get("lines") or cfg.get("sentences") or []
    if not lines:
        sys.exit("script.json must contain a non-empty 'lines' array.")

    assets = os.path.join(proj_dir, "assets")
    os.makedirs(assets, exist_ok=True)

    root = find_root()
    sys.path.insert(0, os.path.join(root, "VieNeu-TTS", "src"))
    from vieneu import Vieneu

    target_sr = 48000
    chunks = [np.zeros(int(round(lead * target_sr)), dtype=np.float32)]
    timing = []
    cameo_quotes = []
    t_cur = lead

    tts = Vieneu()
    try:
        for idx, item in enumerate(lines):
            bid = item.get("id") or f"b{idx + 1:02d}"
            text = item["text"]
            role = item.get("role", "narrator")
            voice = item.get("voice") or narrator_voice
            fx = item.get("fx", "archive" if role == "cameo" else "none")
            wav_path = os.path.join(assets, f"vo_{bid}.wav")

            if not os.path.exists(wav_path) or item.get("force_regen"):
                audio_obj = tts.infer(text, voice=voice)
                tts.save(audio_obj, wav_path)

            with wave.open(wav_path, "rb") as w:
                sr_in = w.getframerate()
                nch = w.getnchannels()
                raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
                if nch > 1:
                    raw = raw.reshape(-1, nch).mean(axis=1)

            raw = resample_linear(raw, sr_in, target_sr)

            # Trim leading/trailing near-silence
            nz = np.where(np.abs(raw) > 0.008)[0]
            if len(nz) > 0:
                raw = raw[max(0, nz[0] - int(0.05 * target_sr)):min(len(raw), nz[-1] + int(0.08 * target_sr))]

            raw = apply_cameo_fx(raw, target_sr, fx)
            dur = len(raw) / target_sr

            p_spec = item.get("pause", "cameo" if role == "cameo" else "sentence")
            if idx < len(lines) - 1:
                gap = float(p_spec) if isinstance(p_spec, (int, float)) else float(pauses.get(p_spec, 0.65))
            else:
                gap = tail

            entry = {
                "id": bid,
                "role": role,
                "voice": voice,
                "speaker": item.get("speaker", ""),
                "fx": fx,
                "text": text,
                "start": round(t_cur, 3),
                "end": round(t_cur + dur, 3),
                "dur": round(dur, 3),
                "pause_after": round(gap, 3),
                "scene_end": round(t_cur + dur + gap, 3),
            }
            timing.append(entry)

            if role == "cameo":
                cameo_quotes.append({
                    "id": bid,
                    "speaker": item.get("speaker") or voice.upper(),
                    "quote": item.get("quote") or f"“{text}”",
                    "voice": voice,
                    "start": entry["start"],
                    "end": entry["end"],
                })

            chunks.append(raw)
            chunks.append(np.zeros(int(round(gap * target_sr)), dtype=np.float32))
            t_cur += dur + gap
    finally:
        tts.close()

    full = np.concatenate(chunks)
    out_wav = os.path.join(assets, "vo.wav")
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(target_sr)
        w.writeframes((np.clip(full, -1.0, 1.0) * 32767).astype(np.int16).tobytes())

    meta = {
        "narrator_voice": narrator_voice,
        "sr": target_sr,
        "total_dur": round(len(full) / target_sr, 3),
        "beats": timing,
        "cameo_quotes": cameo_quotes,
    }
    timing_path = os.path.join(assets, "timing.json")
    with open(timing_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"Built {out_wav} ({meta['total_dur']:.2f}s, {len(timing)} lines, {len(cameo_quotes)} cameos)")
    for e in timing:
        tag = f"[CAMEO:{e['voice']}|{e['fx']}]" if e["role"] == "cameo" else f"[NARR:{e['voice']}]"
        print(f"  {e['id']:>3} {e['start']:6.2f}-{e['end']:6.2f}s {tag} {e['text']}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build_voiceover(sys.argv[1], sys.argv[2])
