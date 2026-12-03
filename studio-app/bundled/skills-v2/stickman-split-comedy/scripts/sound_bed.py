#!/usr/bin/env python3
"""Procedural comedy sound bed + transition/dialogue SFX synthesizer."""
import math
import wave
from pathlib import Path
import numpy as np

SR = 44100


def _adsr(n: int, a=0.01, d=0.08, s=0.5, r=0.12) -> np.ndarray:
    env = np.ones(n, dtype=np.float32) * s
    na = max(1, int(a * SR))
    nd = max(1, int(d * SR))
    nr = max(1, int(r * SR))
    if na < n:
        env[:na] = np.linspace(0, 1, na)
    if na + nd < n:
        env[na:na + nd] = np.linspace(1, s, nd)
    if nr < n:
        env[-nr:] *= np.linspace(1, 0, nr)
    return env


def _add_clip(buf: np.ndarray, clip: np.ndarray, start_s: float, gain: float = 1.0):
    i0 = int(start_s * SR)
    if i0 >= len(buf) or i0 + len(clip) <= 0:
        return
    c0 = max(0, -i0)
    b0 = max(0, i0)
    length = min(len(buf) - b0, len(clip) - c0)
    if length > 0:
        buf[b0:b0 + length] += clip[c0:c0 + length] * gain


def synth_whoosh(dur: float = 0.22, pitch_hi: float = 950.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    rng = np.random.default_rng(42)
    noise = rng.standard_normal(n).astype(np.float32)
    k = np.ones(18, dtype=np.float32) / 18.0
    smooth = np.convolve(noise, k, mode="same")
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.6
    sweep = np.sin(2 * np.pi * (180 + pitch_hi * (t / dur) ** 2) * t) * 0.18
    return (smooth * 0.45 + sweep) * env


def synth_pop(freq: float = 520.0, dur: float = 0.11) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    f = freq * (1.0 + 0.55 * np.exp(-t * 32))
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return sig * np.exp(-t * 28) * 0.45


def synth_boing(dur: float = 0.28) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    f = 220 + 180 * np.sin(2 * np.pi * 11 * t) * np.exp(-t * 6) + 210 * (t / dur)
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return sig * np.exp(-t * 8) * 0.35


def build_sound_bed(duration: float, transitions: list[tuple[float, str]], out_wav: Path, seed: int = 1):
    rng = np.random.default_rng(seed)
    n_total = int(math.ceil((duration + 0.2) * SR))
    buf = np.zeros(n_total, dtype=np.float32)

    scales = [
        [261.63, 293.66, 329.63, 392.00, 440.00, 523.25],
        [293.66, 329.63, 369.99, 440.00, 493.88, 587.33],
        [246.94, 293.66, 329.63, 369.99, 440.00, 493.88],
        [220.00, 261.63, 293.66, 329.63, 392.00, 440.00],
    ]
    scale = scales[seed % len(scales)]
    bpm = 104 + (seed % 5) * 6
    step = 60.0 / bpm / 2.0
    pattern = [int(rng.integers(0, len(scale))) for _ in range(8)]

    t_cur = 0.0
    step_idx = 0
    while t_cur < duration:
        if step_idx % 4 == 0:
            f0 = scale[0] * 0.5 if (step_idx % 8 == 0) else scale[3] * 0.5
            dn = int(0.24 * SR)
            tt = np.linspace(0, 0.24, dn, dtype=np.float32)
            bass = (np.sin(2 * np.pi * f0 * tt) + 0.3 * np.sin(4 * np.pi * f0 * tt)) * np.exp(-tt * 12)
            _add_clip(buf, bass, t_cur, gain=0.14)
        if step_idx % 2 == 0 or rng.random() < 0.35:
            freq = scale[pattern[step_idx % len(pattern)]]
            dn = int(0.18 * SR)
            tt = np.linspace(0, 0.18, dn, dtype=np.float32)
            note = (np.sin(2 * np.pi * freq * tt) + 0.25 * np.sin(6 * np.pi * freq * tt)) * _adsr(dn, 0.005, 0.04, 0.2, 0.08)
            _add_clip(buf, note, t_cur, gain=0.075)
        t_cur += step
        step_idx += 1

    for ts, tr in transitions:
        if tr in ("whip_pan_h", "whip_pan_v", "slide_push"):
            _add_clip(buf, synth_whoosh(0.22), max(0.0, ts - 0.08), gain=0.32)
        elif tr in ("zoom_punch", "iris_pop"):
            _add_clip(buf, synth_pop(540.0), max(0.0, ts - 0.03), gain=0.35)
        elif tr == "flash_cut":
            _add_clip(buf, synth_boing(0.24), max(0.0, ts - 0.03), gain=0.25)
        elif tr != "none":
            _add_clip(buf, synth_pop(380.0, 0.07), max(0.0, ts - 0.02), gain=0.18)

    fade_n = min(int(0.4 * SR), n_total)
    buf[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    buf = np.clip(buf, -0.92, 0.92)
    pcm = (buf * 32767).astype(np.int16)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
