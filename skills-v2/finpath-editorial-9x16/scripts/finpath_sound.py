#!/usr/bin/env python3
"""Finpath Editorial 9:16 — broadcast-grade sound bed, synced SFX cues,
twist music drops, and -14 LUFS loudness mastering (matching all 4 reference videos).
"""
from __future__ import annotations

import math
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

SR = 44100
SKILL_DIR = Path(__file__).resolve().parent.parent
SHARED_AUDIO = SKILL_DIR.parent / "_shared" / "audio"


def _read_wav_mono(path: Path) -> np.ndarray | None:
    if not path.exists():
        return None
    try:
        with wave.open(str(path), "rb") as wf:
            ch = wf.getnchannels()
            sw = wf.getsampwidth()
            sr = wf.getframerate()
            raw = wf.readframes(wf.getnframes())
        if sw == 2:
            arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        elif sw == 4:
            arr = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
        else:
            return None
        if ch > 1:
            arr = arr.reshape(-1, ch).mean(axis=1)
        if sr != SR and len(arr) > 2:
            new_n = int(round(len(arr) * SR / sr))
            arr = np.interp(np.linspace(0, len(arr) - 1, new_n), np.arange(len(arr)), arr).astype(np.float32)
        return arr
    except Exception:
        return None


def _add(buf: np.ndarray, clip: np.ndarray, t0: float, gain: float = 1.0) -> None:
    i0 = int(round(t0 * SR))
    if i0 >= len(buf) or i0 + len(clip) <= 0:
        return
    c0, b0 = max(0, -i0), max(0, i0)
    n = min(len(buf) - b0, len(clip) - c0)
    if n > 0:
        buf[b0:b0 + n] += clip[c0:c0 + n] * gain


def _lp_noise(n: int, kernel: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n).astype(np.float32)
    k = max(1, kernel)
    return np.convolve(x, np.ones(k, dtype=np.float32) / k, mode="same")


# ---------------------------------------------------------------------------
# Layered Editorial SFX Library (shared repo WAVs + crisp procedural synths)
# ---------------------------------------------------------------------------
def synth_sfx(kind: str, seed: int = 1) -> np.ndarray:
    if kind == "whoosh":
        wav = _read_wav_mono(SHARED_AUDIO / "sfx_whoosh.wav")
        if wav is not None:
            return wav * 0.72
        dur = 0.28
        n = int(dur * SR)
        t = np.linspace(0, dur, n, dtype=np.float32)
        noise = _lp_noise(n, 22, seed + 1)
        env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.6
        return noise * env * 0.55

    if kind == "whip":
        dur = 0.22
        n = int(dur * SR)
        t = np.linspace(0, dur, n, dtype=np.float32)
        noise = _lp_noise(n, 14, seed + 2)
        sweep = np.sin(2 * np.pi * (160 + 520 * (t / dur) ** 2) * t)
        env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.2
        return (noise * 0.55 + sweep * 0.22) * env * 0.60

    if kind == "stamp_slam" or kind == "boom":
        wav = _read_wav_mono(SHARED_AUDIO / "sfx_hit.wav")
        dur = 0.45
        n = int(dur * SR)
        t = np.linspace(0, dur, n, dtype=np.float32)
        freq = 128.0 * np.exp(-t * 8.5) + 42.0
        phase = 2 * np.pi * np.cumsum(freq) / SR
        sub = np.sin(phase) * np.exp(-t * 7.2) * 0.85
        crack = _lp_noise(n, 5, seed + 3) * np.exp(-t * 42.0) * 0.65
        out = sub + crack
        if wav is not None:
            m = min(len(out), len(wav))
            out[:m] = out[:m] * 0.65 + wav[:m] * 0.55
        return out

    if kind == "paper_slide":
        dur = 0.26
        n = int(dur * SR)
        t = np.linspace(0, dur, n, dtype=np.float32)
        hi = _lp_noise(n, 6, seed + 4) - _lp_noise(n, 24, seed + 4)
        env = (np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.1) * np.exp(-t * 3.5)
        return hi * env * 0.65

    if kind == "marker":
        dur = 0.34
        n = int(dur * SR)
        t = np.linspace(0, dur, n, dtype=np.float32)
        band = _lp_noise(n, 9, seed + 5) - _lp_noise(n, 32, seed + 5)
        mod = 0.75 + 0.25 * np.sin(2 * np.pi * 24.0 * t)
        env = np.minimum(1.0, t / 0.04) * np.minimum(1.0, (dur - t) / 0.06)
        return band * mod * env * 0.48

    if kind == "pop" or kind == "tick":
        wav = _read_wav_mono(SHARED_AUDIO / "sfx_click.wav")
        dur = 0.09
        n = int(dur * SR)
        t = np.linspace(0, dur, n, dtype=np.float32)
        f0 = 580.0 if kind == "pop" else 1150.0
        sig = np.sin(2 * np.pi * (f0 * np.exp(-t * 18.0)) * t) * np.exp(-t * 36.0) * 0.55
        if wav is not None and kind == "tick":
            m = min(len(sig), len(wav))
            sig[:m] = sig[:m] * 0.5 + wav[:m] * 0.45
        return sig

    if kind == "chime" or kind == "ping":
        wav = _read_wav_mono(SHARED_AUDIO / "sfx_ping.wav")
        if wav is not None:
            return wav * 0.52
        dur = 0.30
        n = int(dur * SR)
        t = np.linspace(0, dur, n, dtype=np.float32)
        sig = (np.sin(2 * np.pi * 880 * t) + 0.35 * np.sin(2 * np.pi * 1320 * t)) * np.exp(-t * 12.0)
        return sig * 0.42

    if kind == "riser":
        dur = 0.65
        n = int(dur * SR)
        t = np.linspace(0, dur, n, dtype=np.float32)
        u = t / dur
        noise = _lp_noise(n, 16, seed + 8)
        tone = np.sin(2 * np.pi * (140 + 420 * u * u) * t)
        return (noise * 0.35 + tone * 0.25) * (u ** 2.2) * 0.50

    return synth_sfx("pop", seed)


def build_editorial_music_bed(
    duration: float,
    twist_times: list[float],
    seed: int = 1,
) -> np.ndarray:
    """Driving dark-editorial investigative pulse bed (Finpath/Vox tempo ~116 BPM)
    with automatic 0.85s music drops before twist timestamps."""
    n_total = int(math.ceil((duration + 0.15) * SR))
    buf = np.zeros(n_total, dtype=np.float32)

    # Minor investigative tension chord progression (Dm - Bb - Gm - A)
    chords = [
        (146.83, 174.61, 220.00, 293.66),
        (116.54, 146.83, 174.61, 233.08),
        (98.00, 146.83, 196.00, 233.08),
        (110.00, 164.81, 220.00, 261.63),
    ]
    bpm = 114 + (seed % 3) * 4
    eighth = 60.0 / bpm / 2.0
    t_cur = 0.0
    step = 0

    # Subtle continuous low atmospheric drone
    t_all = np.arange(n_total, dtype=np.float32) / SR
    drone = (
        np.sin(2 * np.pi * 73.42 * t_all) * 0.045
        + np.sin(2 * np.pi * 110.0 * t_all) * 0.025
    ) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.22 * t_all))
    buf += drone

    while t_cur < duration:
        bar = (step // 8) % len(chords)
        chord = chords[(bar + seed) % len(chords)]
        # Driving muted pluck on 8th notes
        note_f = chord[(step % 4)] * (1.0 if (step % 8) < 4 else 1.5 if (step % 2) else 1.0)
        dn = int(0.24 * SR)
        tt = np.linspace(0, 0.24, dn, dtype=np.float32)
        pluck = (
            np.sin(2 * np.pi * note_f * tt) * 0.7
            + np.sin(2 * np.pi * note_f * 2.0 * tt) * 0.22
        ) * np.exp(-tt * 14.5)
        _add(buf, pluck, t_cur, gain=0.068)

        # Tight sub-bass pulse on beats 1 and 3
        if step % 4 == 0:
            bn = int(0.30 * SR)
            bt = np.linspace(0, 0.30, bn, dtype=np.float32)
            bass = np.sin(2 * np.pi * (chord[0] * 0.5) * bt) * np.exp(-bt * 8.5)
            _add(buf, bass, t_cur, gain=0.14)

        # Crisp editorial clockwork hi-hat tick
        if step % 2 == 1:
            hn = int(0.045 * SR)
            ht = np.linspace(0, 0.045, hn, dtype=np.float32)
            tick = (_lp_noise(hn, 2, step + seed) - _lp_noise(hn, 8, step + seed)) * np.exp(-ht * 75.0)
            _add(buf, tick, t_cur, gain=0.055)

        t_cur += eighth
        step += 1

    # Apply 0.85s music drops right before marked twists for dramatic impact
    for tw in twist_times:
        drop_start = max(0.0, tw - 0.85)
        drop_end = tw + 0.05
        i0, i1 = int(drop_start * SR), min(n_total, int(drop_end * SR))
        if i1 > i0:
            ramp = np.ones(i1 - i0, dtype=np.float32) * 0.08
            fade_in = min(int(0.12 * SR), len(ramp) // 3)
            if fade_in > 0:
                ramp[:fade_in] = np.linspace(1.0, 0.08, fade_in)
            buf[i0:i1] *= ramp

    fade_n = min(int(0.6 * SR), n_total)
    if fade_n > 0:
        buf[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    return buf


def build_master_audio(
    duration: float,
    sfx_cues: list[tuple[float, str, float]],
    twist_times: list[float],
    out_wav: Path,
    voice_wav: Path | None = None,
    music_file: Path | None = None,
    seed: int = 1,
) -> Path:
    """Renders complete editorial sound track (Music bed + Synced SFX + Optional Voiceover)
    and normalizes to -14 LUFS broadcast loudness."""
    n_total = int(math.ceil((duration + 0.15) * SR))

    # 1. Music bed (custom file or procedural editorial pulse)
    music_buf: np.ndarray
    if music_file and music_file.exists():
        with tempfile.TemporaryDirectory() as td:
            tmp_m = Path(td) / "music.wav"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-stream_loop", "-1", "-i", str(music_file),
                    "-t", f"{duration + 0.15:.3f}", "-ar", str(SR), "-ac", "1", str(tmp_m),
                ],
                check=True,
            )
            loaded = _read_wav_mono(tmp_m)
            music_buf = loaded[:n_total] if loaded is not None else build_editorial_music_bed(duration, twist_times, seed)
            if len(music_buf) < n_total:
                music_buf = np.pad(music_buf, (0, n_total - len(music_buf)))
            music_buf *= 0.35
    else:
        music_buf = build_editorial_music_bed(duration, twist_times, seed)

    # 2. Voiceover track + automatic smooth music ducking when voice is present
    voice_buf = np.zeros(n_total, dtype=np.float32)
    has_voice = False
    if voice_wav and voice_wav.exists():
        with tempfile.TemporaryDirectory() as td:
            tmp_v = Path(td) / "vo.wav"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(voice_wav), "-ar", str(SR), "-ac", "1", str(tmp_v),
                ],
                check=True,
            )
            v = _read_wav_mono(tmp_v)
            if v is not None and len(v) > 0:
                has_voice = True
                m = min(n_total, len(v))
                voice_buf[:m] = v[:m]
                # Smooth RMS envelope ducking (-14 dB under voice)
                win = int(0.18 * SR)
                env = np.convolve(np.abs(voice_buf), np.ones(win, dtype=np.float32) / win, mode="same")
                duck = np.where(env > 0.015, 0.28, 0.72).astype(np.float32)
                duck = np.convolve(duck, np.ones(int(0.12 * SR), dtype=np.float32) / int(0.12 * SR), mode="same")
                music_buf *= duck

    # 3. Synced SFX layer
    sfx_buf = np.zeros(n_total, dtype=np.float32)
    for idx, (t0, kind, gain) in enumerate(sfx_cues):
        clip = synth_sfx(kind, seed=seed + idx * 7)
        _add(sfx_buf, clip, t0, gain=gain * (0.72 if has_voice else 0.92))

    mix = (voice_buf * 1.05 if has_voice else 0.0) + music_buf * (0.85 if has_voice else 1.25) + sfx_buf
    # Trim exact duration
    target_n = int(round(duration * SR))
    mix = mix[:target_n]
    if len(mix) < target_n:
        mix = np.pad(mix, (0, target_n - len(mix)))

    # Soft limiter before loudnorm
    mix = np.nan_to_num(mix, nan=0.0, posinf=0.95, neginf=-0.95)
    mix = np.tanh(mix * 1.15) * 0.92
    out_wav.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        raw_wav = Path(td) / "raw_mix.wav"
        pcm = (np.clip(mix, -0.98, 0.98) * 32767).astype(np.int16)
        with wave.open(str(raw_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())

        # Master to stereo 44.1kHz at exact -14.0 LUFS (matching 4 Finpath references)
        subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(raw_wav),
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
                "-ar", str(SR), "-ac", "2",
                str(out_wav),
            ],
            check=True,
        )
    return out_wav
