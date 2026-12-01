#!/usr/bin/env python3
"""AI Geek Blueprint — offline sound bed synthesizer (no downloads).

Usage:
  python sound_bed.py cues.json bed.wav        # cues.json from: blueprint_engine.py <sb> cues

Cue kinds: whoosh, plot, scratch, type(n), lock, thud, flap(dur), swipe, hit, boom, crt, hum(dur), ping, crackle.
Bed (storyboard "bed"): {"drone": 0.16, "pulse": 0.05, "root": 55}
"""
import json, sys, wave
import numpy as np

SR = 48000
try:
    from scipy.signal import butter, sosfilt
    def bp(x, lo, hi, order=2):
        return sosfilt(butter(order, [lo, hi], btype="bandpass", fs=SR, output="sos"), x)
    def lp(x, hi, order=2):
        return sosfilt(butter(order, hi, btype="lowpass", fs=SR, output="sos"), x)
except ImportError:  # crude fallbacks keep the script usable without scipy
    def lp(x, hi, order=2):
        k = max(1, int(SR / hi / 2)); return np.convolve(x, np.ones(k) / k, mode="same")
    def bp(x, lo, hi, order=2):
        return lp(x, hi) - lp(x, lo)

rng = np.random.default_rng(3)
def env(n, a, r):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
def tone(f, d, a=.002, r=.1):
    n = int(SR * d); t = np.arange(n) / SR; return np.sin(2 * np.pi * f * t) * env(n, a, r)
def noise(d): return rng.standard_normal(int(SR * d))
def mix(*xs):
    out = np.zeros(max(len(x) for x in xs))
    for x in xs: out[:len(x)] += x
    return out

def sfx(kind, c):
    if kind == "whoosh":
        d = .55; n = int(SR * d); x = bp(noise(d), 300, 2600); w = np.sin(np.linspace(0, np.pi, n)) ** 2; return x * w * .22
    if kind == "plot":  # pen-plotter servo + nib scratch
        d = max(.3, float(c.get("dur", .8))); n = int(SR * d); t = np.arange(n) / SR
        servo = np.sin(2 * np.pi * (180 + 40 * np.sin(t * 9)) * t) * .03; nib = bp(noise(d), 2500, 7000) * .05
        return (servo + nib) * np.minimum(1, t / .05) * np.minimum(1, (d - t) / .08)
    if kind == "scratch":
        d = max(.25, float(c.get("dur", .7))); n = int(SR * d); t = np.arange(n) / SR
        return bp(noise(d), 1800, 6000) * .07 * (0.6 + .4 * np.sin(t * 40)) * np.minimum(1, (d - t) / .06)
    if kind == "type":
        n_ = int(c.get("n", 10)); out = np.zeros(int(SR * (n_ / 24 + .2)))
        for i in range(n_):
            k = bp(noise(.018), 2000, 5000) * env(int(SR * .018), .0005, .004) * .25 * (0.7 + .6 * rng.random())
            s = int(SR * i / 24); out[s:s + len(k)] += k
        return out
    if kind == "flap":
        d = max(.2, float(c.get("dur", .6))); out = np.zeros(int(SR * (d + .1))); k = 0
        while k / 38 < d:
            cl = bp(noise(.012), 900, 4000) * env(int(SR * .012), .0003, .003) * .3; s = int(SR * k / 38); out[s:s + len(cl)] += cl; k += 1
        return out
    if kind == "lock":
        return np.concatenate([tone(1600, .09, r=.04) * .18, np.zeros(int(SR * .04)), tone(2150, .14, r=.07) * .2])
    if kind == "thud":
        return mix(tone(58, .7, r=.18) * .55, lp(noise(.25), 900) * env(int(SR * .25), .001, .05) * .5)
    if kind == "hit":
        return mix(tone(44, 1.2, r=.35) * .6, lp(noise(.5), 2500) * env(int(SR * .5), .001, .09) * .45)
    if kind == "boom":
        return mix(tone(38, 3.0, r=.9) * .6, lp(noise(1.5), 600) * env(int(SR * 1.5), .005, .4) * .4)
    if kind == "swipe":
        d = .35; n = int(SR * d); return bp(noise(d), 600, 5000) * np.sin(np.linspace(0, np.pi, n)) * .16
    if kind == "crt":
        x = bp(noise(.18), 3000, 9000) * env(int(SR * .18), .001, .04) * .2
        return np.concatenate([x, tone(90, .25, r=.08) * .3])
    if kind == "ping":
        p = tone(1180, 1.2, a=.001, r=.28) * .14; dl = int(SR * .19)
        for k in range(1, 4): p[dl * k:] += p[:-dl * k] * (.35 ** k) if dl * k < len(p) else 0
        return p
    if kind == "hum":
        d = float(c.get("dur", 4)); n = int(SR * d); t = np.arange(n) / SR
        x = (np.sin(2 * np.pi * 60 * t) * .5 + np.sin(2 * np.pi * 120 * t) * .3 + bp(noise(d), 4000, 8000) * .05) * .07
        return x * np.minimum(1, t / .2) * np.minimum(1, (d - t) / .2)
    if kind == "crackle":
        d = .5; x = np.zeros(int(SR * d)); idx = rng.integers(0, len(x), 60); x[idx] = rng.standard_normal(60)
        return bp(x + noise(d) * .05, 800, 4500) * .35 * np.linspace(1, 0, len(x))
    return np.zeros(1)

def bed(dur, cfg):
    n = int(SR * dur); t = np.arange(n) / SR; root = float(cfg.get("root", 55))
    lfo = .75 + .25 * np.sin(2 * np.pi * t / 11.0)
    drone = (np.sin(2 * np.pi * root * t) + .5 * np.sin(2 * np.pi * root * 1.5 * t + .3) + .3 * np.sin(2 * np.pi * root * 2.003 * t)) * lfo
    air = lp(np.cumsum(rng.standard_normal(n)) * .002, 400); air -= lp(air, 20)
    x = drone * float(cfg.get("drone", .16)) * .5 + air * float(cfg.get("drone", .16)) * 2.5
    pulse_amt = float(cfg.get("pulse", .05)); per = float(cfg.get("pulse_every", 2.0))
    for k in range(int(dur / per)):
        p = tone(48, .5, r=.12) * pulse_amt * 4; s = int(SR * k * per); x[s:s + len(p)] += p[:max(0, n - s)]
    fade = np.minimum(1, t / 1.5) * np.minimum(1, (dur - t) / 1.5)
    return x * fade

def render(cues, out):
    dur = float(cues["duration"]) + .5; x = bed(dur, cues.get("bed", {}))
    for c in cues["cues"]:
        s = sfx(c["kind"], c); i = int(SR * max(0.0, c["t"]))
        if i >= len(x): continue
        e = min(len(x), i + len(s)); x[i:e] += s[:e - i]
    x = x / max(1e-6, np.max(np.abs(x))) * .89
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
    print(f"[sound_bed] {len(cues['cues'])} cues, {dur:.1f}s -> {out}")

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    render(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2])
