#!/usr/bin/env python3
"""Warm documentary acoustic pulse + map pin/whoosh SFX synthesizer."""
import math
import wave
from pathlib import Path
import numpy as np

SR = 44100


def _add(buf: np.ndarray, clip: np.ndarray, t0: float, gain: float = 1.0):
    i0 = int(t0 * SR)
    if i0 >= len(buf) or i0 + len(clip) <= 0:
        return
    c0, b0 = max(0, -i0), max(0, i0)
    n = min(len(buf) - b0, len(clip) - c0)
    if n > 0:
        buf[b0:b0 + n] += clip[c0:c0 + n] * gain


def synth_chime(freq: float = 784.0, dur: float = 0.24) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    sig = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2.0 * t)
    return sig * np.exp(-t * 14) * 0.38


def synth_glide(dur: float = 0.35) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    rng = np.random.default_rng(7)
    noise = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(24, dtype=np.float32) / 24.0, mode="same")
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.5
    return noise * env * 0.28


def build_sound_bed(duration: float, beat_times: list[float], out_wav: Path, seed: int = 1):
    n_total = int(math.ceil((duration + 0.2) * SR))
    buf = np.zeros(n_total, dtype=np.float32)
    chords = [
        [220.0, 261.63, 329.63],
        [174.61, 220.0, 261.63],
        [196.0, 246.94, 293.66],
        [164.81, 196.0, 246.94],
    ]
    bpm = 92 + (seed % 4) * 6
    step = 60.0 / bpm / 2.0
    t_cur = 0.0
    idx = 0
    while t_cur < duration:
        chord = chords[(idx // 8 + seed) % len(chords)]
        freq = chord[idx % len(chord)] * (1.0 if idx % 2 == 0 else 2.0)
        dn = int(0.32 * SR)
        tt = np.linspace(0, 0.32, dn, dtype=np.float32)
        pluck = (np.sin(2 * np.pi * freq * tt) + 0.2 * np.sin(4 * np.pi * freq * tt)) * np.exp(-tt * 9.5)
        _add(buf, pluck, t_cur, gain=0.075)
        if idx % 4 == 0:
            sub = np.sin(2 * np.pi * (chord[0] * 0.5) * tt) * np.exp(-tt * 7.0)
            _add(buf, sub, t_cur, gain=0.11)
        t_cur += step
        idx += 1

    for bi, bt in enumerate(beat_times):
        if bi > 0:
            _add(buf, synth_glide(0.30), max(0.0, bt - 0.10), gain=0.22)
            _add(buf, synth_chime(660.0 + (bi % 3) * 110.0), bt, gain=0.18)

    fade_n = min(int(0.5 * SR), n_total)
    buf[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    pcm = (np.clip(buf, -0.92, 0.92) * 32767).astype(np.int16)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
