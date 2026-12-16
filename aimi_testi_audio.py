"""Audio for aimi_testi_render.py: original voice (repeat cut out) + voice chain + light SFX + end-card ding.

Usage: python3 aimi_testi_audio.py <testi.mp4> <out.wav>
"""
import subprocess
import sys

import numpy as np

sys.argv += [] if len(sys.argv) > 2 else []
SRC, OUT = sys.argv[1], sys.argv[2]
SR = 44100
CUT0, CUT1, SRC_DUR, END = 26.90, 30.55, 62.64, 2.2


def out_t(s):
    return s if s < CUT0 else s - (CUT1 - CUT0)


flt = (f"[0:a]atrim=0:{CUT0},asetpts=PTS-STARTPTS[a];[0:a]atrim={CUT1},asetpts=PTS-STARTPTS[b];"
       f"[a][b]concat=n=2:v=0:a=1,highpass=f=70,acompressor=threshold=-20dB:ratio=2.5,"
       f"loudnorm=I=-15:TP=-1.5:LRA=9,aresample={SR},apad=pad_dur={END + 0.5}")
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-filter_complex", flt, "-ac", "1", "-f", "s16le", "-"],
                     capture_output=True, check=True).stdout
voice = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
dur = SRC_DUR - (CUT1 - CUT0) + END
n = int(dur * SR)
voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]
sfx = np.zeros(n, np.float32)


def tt(d):
    return np.arange(int(d * SR)) / SR


def add(sig, at, g):
    i = int(at * SR)
    j = min(n, i + len(sig))
    if 0 <= i < n:
        sfx[i:j] += g * sig[: j - i]


def whoosh(d=0.45):
    t = tt(d)
    x = np.random.default_rng(1).normal(0, 1, len(t))
    x = np.convolve(x, np.ones(30) / 30, "same")
    return x * np.sin(np.pi * t / d) ** 2


def pop(d=0.12):
    t = tt(d)
    f = 1000 - 580 * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35)


def ding(d=1.2):
    t = tt(d)
    return (np.sin(2 * np.pi * 1318 * t) + 0.6 * np.sin(2 * np.pi * 1976 * t)) * np.exp(-t * 4) * 0.5


def tick(d=0.03):
    t = tt(d)
    return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 120)


PAGES = [(8.60, 14.10), (14.10, 17.05), (30.55, 36.20), (37.25, 43.00), (43.00, 46.80), (50.45, 54.00)]
for s, e in PAGES:
    add(whoosh(), out_t(s) - 0.15, 0.25)
    add(whoosh(), out_t(e) - 0.15, 0.18)
for s in [0.1, 0.5, out_t(16.0), out_t(33.9), out_t(39.9), out_t(44.6), out_t(51.6), out_t(17.1), out_t(24.0),
          out_t(46.9), out_t(55.0), out_t(59.5)]:
    add(pop(), s, 0.3)
for k in range(4):
    add(tick(), out_t(14.4) + k * 0.22, 0.25)
for k in range(5):
    add(tick(), out_t(40.3) + k * 0.12, 0.25)
body = SRC_DUR - (CUT1 - CUT0)
add(whoosh(), body - 0.15, 0.25)
add(ding(), body + 0.6, 0.35)
mix = np.clip(voice + sfx, -1, 1)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                "-af", "alimiter=limit=0.95", OUT], input=mix.astype(np.float32).tobytes(), check=True)
