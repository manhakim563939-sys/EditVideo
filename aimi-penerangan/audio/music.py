"""Calm procedural music bed (200 s, 48 kHz stereo) for the Aimi explainer edits. Usage: python3 audio/music.py"""
import os, numpy as np, soundfile as sf
from scipy.signal import lfilter
SR = 48000; DUR = 200; N = DUR * SR; BPM = 96; BEAT = 60 / BPM; BAR = 4 * BEAT
rng = np.random.default_rng(7)
def midi(m): return 440 * 2 ** ((m - 69) / 12)
def lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); return lfilter([1 - a], [1, -a], x)
def add(buf, s, t, g, pan=0.0):
    i = int(t * SR)
    if i >= len(buf): return
    s = s[: len(buf) - i]; buf[i:i + len(s), 0] += s * g * (1 - pan) ; buf[i:i + len(s), 1] += s * g * (1 + pan)
def pad(fs, d):
    t = np.arange(int((d + .8) * SR)) / SR
    s = sum(np.sin(2 * np.pi * f * (1 + dt) * t) for f in fs for dt in (-.004, 0, .005))
    return lp(s, 1400) / (3 * len(fs)) * np.minimum(t / .6, 1) * np.where(t > d, np.exp(-(t - d) / .5), 1)
def pluck(f, d=.6):
    t = np.arange(int(d * SR)) / SR
    return sum((.5 ** k) * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * (6 + 4 * k)) for k in range(3)) * np.minimum(t / .003, 1)
def kick():
    t = np.arange(int(.3 * SR)) / SR
    return np.sin(2 * np.pi * np.cumsum(45 + 70 * np.exp(-t * 30)) / SR) * np.exp(-t * 11)
def hat():
    t = np.arange(int(.05 * SR)) / SR; x = rng.normal(0, 1, len(t)); return (x - lp(x, 6000)) * np.exp(-t * 70)
CH = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
ROOT = [45, 41, 36, 43]
m = np.zeros((N, 2)); t = 0.0; b = 0
while t < DUR:
    c = CH[b % 4]
    add(m, pad([midi(x + 12) for x in c], BAR), t, .5)
    for k in range(4):
        tb = t + k * BEAT
        add(m, np.sin(2 * np.pi * midi(ROOT[b % 4]) * np.arange(int(BEAT * SR)) / SR) * np.exp(-np.arange(int(BEAT * SR)) / SR * 3), tb, .28)
        if k in (0, 2): add(m, kick(), tb, .35)
        add(m, hat(), tb + BEAT / 2, .05, .3)
        add(m, pluck(midi(c[(k + b) % 3] + 24)), tb, .1, -.3 if k % 2 else .3)
    t += BAR; b += 1
m /= np.abs(m).max() + 1e-9
sf.write(os.path.join(os.path.dirname(__file__), "..", "public", "music.wav"), (m * .9).astype(np.float32), SR, subtype="PCM_16")
print("music ok", DUR)
