#!/usr/bin/env python3
"""Minimalist meme comedy ambience + whip-pan whoosh & footsteps SFX synthesizer."""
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


def synth_whip(dur: float = 0.24) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    rng = np.random.default_rng(19)
    noise = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(14, dtype=np.float32) / 14.0, mode="same")
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.8
    tone = np.sin(2 * np.pi * (240 + 700 * (t / dur)) * t) * 0.14
    return (noise * 0.55 + tone) * env


def synth_step(dur: float = 0.08) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    return np.sin(2 * np.pi * 115 * t) * np.exp(-t * 42) * 0.45


def build_sound_bed(duration: float, pan_events: list[tuple[float, str]], out_wav: Path, seed: int = 1):
    n_total = int(math.ceil((duration + 0.2) * SR))
    buf = np.zeros(n_total, dtype=np.float32)
    # Subtle warm cafe/room lo-fi chord bed
    notes = [220.0, 277.18, 329.63, 392.00] if seed % 2 == 0 else [196.0, 246.94, 293.66, 369.99]
    step = 0.55
    t_cur = 0.0
    idx = 0
    while t_cur < duration:
        f = notes[idx % len(notes)]
        dn = int(0.48 * SR)
        tt = np.linspace(0, 0.48, dn, dtype=np.float32)
        sig = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 5.2)
        _add(buf, sig, t_cur, gain=0.045)
        t_cur += step
        idx += 1

    for ts, ev in pan_events:
        if ev == "walk_out":
            for k in range(5):
                _add(buf, synth_step(), ts + k * 0.22, gain=0.36)
        else:
            _add(buf, synth_whip(0.22), max(0.0, ts - 0.06), gain=0.28)

    fade_n = min(int(0.35 * SR), n_total)
    buf[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
    pcm = (np.clip(buf, -0.92, 0.92) * 32767).astype(np.int16)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
