"""Shared engine for the dramatic comedy skit edits (generalised from selfie_render.py).

  python3 skit_render.py plan  <skit> <workdir> <hf_project>  # assets/plan.js for the motion graphics
  (render skits/<skit>.html with HyperFrames, --format mov -> <workdir>/overlay.mov)
  python3 skit_render.py final <skit> <workdir> <out.mp4>
  python3 skit_render.py audio <skit> <workdir> <mix.wav>
  python3 skit_render.py stills <skit> <workdir> <sheet.jpg>  # camera framing only, fast

skits/<skit>.py holds the edit: segments, punch-ins, b-roll, looks, sounds.
<workdir>: dl/src.mp4, broll/*.png, sfx/*.mp3, overlay.mov
"""
import importlib
import json
import re
import subprocess
import sys

import cv2
import numpy as np

W, H, FPS, SR = 1080, 1920, 30, 48000
MODE, SKIT, WD, DEST = sys.argv[1:5]
S = importlib.import_module(f"skits.{SKIT}")
SNAP = getattr(S, "SNAP", 0.13)        # seconds a punch-in takes; longer = calmer, and no blur
SRC = f"{WD}/dl/src.mp4"
XX, YY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
VIG = np.clip(1.12 - 1.1 * (((XX - W / 2) / W) ** 2 + ((YY - H / 2) / H) ** 2), .35, 1)[..., None]

# ------------------------------------------------------------------ time
OUT0, _t = {}, 0.0
for n, a, b, s in S.SEGS:
    OUT0[n] = _t
    _t += (b - a) / s
OUT0["end"] = _t
TOTAL = _t + S.END
N = int(round(TOTAL * FPS))


def O(ts):
    """source time -> output time"""
    for n, a, b, s in S.SEGS:
        if ts < b:
            return OUT0[n] + (ts - a) / s
    return OUT0["end"] + ts - S.SEGS[-1][2]


# {segment: (a, b, lead)}: play source voice a..b that many seconds early, for clips recorded with a late voice
VOICE = getattr(S, "VOICE", {})


def V(ts):
    """time in the source voice -> output time"""
    for n, a, b, s in S.SEGS:
        if n in VOICE and VOICE[n][0] <= ts < VOICE[n][1]:
            return OUT0[n] + ts - a - VOICE[n][2]
    return O(ts)


S.V = V


def src_at(T):
    for n, a, b, s in S.SEGS:
        if T < OUT0[n] + (b - a) / s - 1e-6:
            return n, a + (T - OUT0[n]) * s, s
    return "end", S.SEGS[-1][2], 1.0


def ez(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


# ------------------------------------------------------------------ camera
def window(T):
    """zoom, left, top. Rows outside S.ROWS hold burned-in subtitles and are never shown."""
    t = min(src_at(T)[1], S.SEGS[-1][2] - .01)
    k = max(i for i, s in enumerate(S.SHOTS) if s[0] <= t + 1e-6)
    t0, z, cx, cy, d = S.SHOTS[k]
    now = np.array([z * (1 + d * (t - t0)), cx, cy], float)
    if k and t0 not in S.CUTS and O(t) - O(t0) < SNAP:
        p = S.SHOTS[k - 1]
        old = np.array([p[1] * (1 + p[4] * (t0 - p[0])), p[2], p[3]], float)
        now = old + (now - old) * ez((O(t) - O(t0)) / SNAP)
    z, cx, cy = now
    top, bot = S.ROWS(t) if callable(S.ROWS) else S.ROWS
    z = max(z, H / (bot - top))
    return z, min(max(cx - W / z / 2, 0), W - W / z), min(max(cy - H / z / 2, top), bot - H / z)


def crop(img, z, x0, y0):
    return cv2.warpAffine(img, np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]]), (W, H), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


def broll(im, p, a, b, shake, T):
    """a, b: (zoom, centre x, centre y) at start and end, centres as fractions"""
    h, w = im.shape[:2]
    q = ez(p)
    z, cx, cy = (np.array(a) + (np.array(b) - np.array(a)) * q)
    cw = min(w / z, h * W / H)
    ch = cw * H / W
    x0, y0 = min(max(cx * w - cw / 2, 0), w - cw), min(max(cy * h - ch / 2, 0), h - ch)
    s = W / cw
    f = cv2.warpAffine(im, np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]]), (W, H), flags=cv2.INTER_CUBIC)
    if shake:
        f = np.roll(f, (int(shake * np.sin(T * 70)), int(shake * np.cos(T * 83))), (0, 1))
    return f


# ------------------------------------------------------------------ looks
def zoom_blur(f, k):
    acc = f.astype(np.float32)
    for j in range(1, 6):
        z = 1 + 0.05 * k * j
        acc += crop(f, z, (W - W / z) / 2, (H - H / z) / 2)
    return (acc / 6).astype(np.uint8)


def tint(f, k, sat, con, rgb, vig=True):
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[..., None].astype(np.float32)
    x = f.astype(np.float32)
    d = ((x * sat + g * (1 - sat)) - 128) * con + 122
    d *= np.float32(rgb[::-1])
    if vig:
        d *= VIG
    return np.clip(x * (1 - k) + d * k, 0, 255).astype(np.uint8)


def look(f, kind, k, T):
    if kind == "drama":              # cold, almost black and white
        return tint(f, k, .30, 1.18, (.88, .97, 1.08))
    if kind == "night":
        return tint(f, k, .45, 1.0, (.42, .52, .86))
    if kind == "bright":             # lifts a scene shot in near darkness, the same from its first frame
        return (255 * (f / 255.) ** .58).astype(np.uint8)
    if kind == "nvg":                # night vision goggles
        g = 255 * (cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) / 255.) ** .48 * (.93 + .07 * np.sin(YY * 1.05 + T * 30))
        return np.clip(np.stack([g * .30, g * 1.08, g * .38], -1) * VIG, 0, 255).astype(np.uint8)
    if kind == "heat":               # orange grade with rippling air
        amp = 7 * k
        m = cv2.remap(f, XX + amp * np.sin(YY / 38 + T * 9), YY + amp * .5 * np.sin(YY / 25 - T * 7),
                      cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return tint(m, k, 1.12, 1.06, (1.22, .98, .70), False)
    if kind == "blackout":
        return (f * (1 - .97 * ez(k))).astype(np.uint8)
    if kind == "shake":
        return np.roll(f, (int(13 * k * np.sin(T * 61)), int(13 * k * np.cos(T * 77))), (0, 1))
    raise ValueError(kind)


# ------------------------------------------------------------------ picture
class Reader:
    """monotonic source reader with optical-flow in-betweens for slow motion"""

    def __init__(self):
        self.cap = cv2.VideoCapture(SRC)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.i, self.a, self.b, self.flow, self.bg = -1, None, self.cap.read()[1], None, None

    def step(self):
        ok, f = self.cap.read()
        self.a, self.b, self.i, self.flow = self.b, (f if ok else self.b), self.i + 1, None

    def get(self, t, slow, limit):
        x = t * self.fps
        k = int(x + 1e-6)
        while self.i < k:
            self.step()
        f = x - k
        if not slow or f < 0.05 or (k + 1) / self.fps >= limit - 1e-6:   # never blend across a cut
            return self.a
        if self.flow is None:
            g = [cv2.cvtColor(cv2.resize(q, (W // 3, H // 3)), cv2.COLOR_BGR2GRAY) for q in (self.a, self.b)]
            dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
            self.flow = [cv2.resize(dis.calc(*p, None), (W, H)) * 3 for p in (g, g[::-1])]
        A = cv2.remap(self.a, XX - self.flow[0][..., 0] * f, YY - self.flow[0][..., 1] * f, cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_REPLICATE)
        B = cv2.remap(self.b, XX - self.flow[1][..., 0] * (1 - f), YY - self.flow[1][..., 1] * (1 - f),
                      cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return cv2.addWeighted(A, 1 - f, B, f, 0)


def picture(T, rd):
    n, t, sp = src_at(T)
    if n == "end":
        if rd.bg is None:
            rd.bg = (cv2.GaussianBlur(crop(rd.a, *window(T)), (0, 0), 22) * 0.45).astype(np.uint8)
        f = rd.bg.copy()
    else:
        f = crop(rd.get(t, sp < 1, min([c for c in S.CUTS if c > t] + [999])), *window(T))
        inb = False
        for b0, b1, name, a, b, shake in S.BROLL:
            if b0 <= t < b1:
                f, inb = broll(IMG[name], (T - O(b0)) / (O(b1) - O(b0)), a, b, shake, T), True
        for k0, k1, kind, fade in S.LOOKS:
            if k0 <= t < k1 and not inb:
                f = look(f, kind, min(1, (O(t) - O(k0)) / fade), T)
        for s in S.SHOTS:            # light zoom blur on every punch-in
            if SNAP < 0.2 and s[0] not in S.CUTS and 0 <= T - O(s[0]) < 0.10 and not inb:
                f = zoom_blur(f, 0.45)
    for w in map(O, S.WHIP):
        d = T - w
        if -0.10 <= d < 0.14:
            k = 1 - abs(d) / (0.10 if d < 0 else 0.14)
            f = np.roll(f, int((-1 if d < 0 else 1) * 420 * k), 1)
            f = cv2.blur(f, (int(260 * k) | 1, 1))
    for z in map(O, S.ZOOMX):
        d = T - z
        if -0.10 <= d < 0.12:
            f = zoom_blur(f, 1 - abs(d) / 0.12)
    for z in [O(x) for x in S.FLASH] + [OUT0["end"]]:
        d = T - z
        if 0 <= d < 0.22:
            f = cv2.addWeighted(f, d / 0.22, np.full_like(f, 255), 1 - d / 0.22, 0)
    return f


# ------------------------------------------------------------------ sound
def pcm(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def sound(path):
    """S.SFX: (file, output start, dBFS of its loudest 100 ms, trim start, length[, fade out])"""
    out = np.zeros((int(TOTAL * SR) + SR * 6, 2), np.float32)
    v = pcm(SRC)
    for n, a, b, s in S.SEGS:
        if s != 1.0:
            continue
        va, vb, ld = VOICE.get(n, (a, b, 0))
        x = v[int(va * SR):int(vb * SR)].copy()
        r = np.linspace(0, 1, 240, dtype=np.float32)[:, None]
        x[:240] *= r
        x[-240:] *= r[::-1]
        i = int((OUT0[n] + va - a - ld) * SR)
        out[i:i + len(x)] += x
    for f, st, db, ss, ln, *fo in S.SFX(O, OUT0):
        x = pcm(f"{WD}/sfx/{f}.mp3")[int(ss * SR):int((ss + ln) * SR)]
        w = SR // 10
        pk = max(np.sqrt((x[k:k + w] ** 2).mean()) for k in range(0, max(1, len(x) - w // 2), w // 2))
        x = x * (10 ** (db / 20) / pk)
        fi = int(.008 * SR)
        x[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
        q = min(len(x) // 2, int((fo[0] if fo else .25) * SR))
        x[-q:] *= np.linspace(1, 0, q, dtype=np.float32)[:, None]
        i = max(0, int(st * SR))
        out[i:i + len(x)] += x
    out = out[:int(N / FPS * SR)] * S.GAIN
    out[-int(.3 * SR):] *= np.linspace(1, 0, int(.3 * SR), dtype=np.float32)[:, None]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af",
                    "alimiter=limit=0.94:level=false", path], input=out.tobytes(), check=True)


# ------------------------------------------------------------------ modes
def plan():
    p = dict(total=N / FPS, seg=OUT0, voice=[[*VOICE[n], OUT0[n] - a] for n, a, b, s in S.SEGS if n in VOICE], map=[[a, b, s, OUT0[n]] for n, a, b, s in S.SEGS],
             win=[[round(float(v), 4) for v in window(i / FPS)] for i in range(N)])
    open(f"{DEST}/assets/plan.js", "w").write("window.PLAN=" + json.dumps(p) + ";")
    html = open(f"{DEST}/index.html").read()
    open(f"{DEST}/index.html", "w").write(re.sub(r'data-duration="[\d.]+"', f'data-duration="{N / FPS:.4f}"', html))
    print(SKIT, "total", round(N / FPS, 2), {k: round(v, 2) for k, v in OUT0.items()})


def stills():
    c, out = cv2.VideoCapture(SRC), []
    for i, s in enumerate(S.SHOTS):
        e = S.SHOTS[i + 1][0] if i + 1 < len(S.SHOTS) else S.SEGS[-1][2]
        for t in (s[0] + min(.16, (e - s[0]) / 2), e - .06):
            c.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            f = cv2.resize(crop(c.read()[1], *window(O(t))), (180, 320))
            cv2.putText(f, f"{t:.2f}", (4, 312), 0, .6, (0, 0, 255), 2)
            out.append(f)
    out += [out[0] * 0] * (-len(out) % 12)
    cv2.imwrite(DEST, np.vstack([np.hstack(out[k:k + 12]) for k in range(0, len(out), 12)]))


def final():
    sound(f"{WD}/mix.wav")
    ov = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"{WD}/overlay.mov", "-f", "rawvideo", "-pix_fmt", "bgra",
                           "-"], stdout=subprocess.PIPE, bufsize=W * H * 8)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", f"{WD}/mix.wav", "-c:v", "libx264", "-preset", "fast",
                            "-crf", str(getattr(S, "CRF", 19)), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags",
                            "+faststart", DEST], stdin=subprocess.PIPE)
    rd = Reader()
    for i in range(N):
        f = picture(i / FPS, rd)
        buf = ov.stdout.read(W * H * 4)
        if len(buf) == W * H * 4:
            o = np.frombuffer(buf, np.uint8).reshape(H, W, 4)
            ys = np.flatnonzero(o[..., 3].any(1))
            if len(ys):
                y0, y1 = ys[0], ys[-1] + 1
                a = o[y0:y1, :, 3:].astype(np.float32) / 255
                f = f.copy()
                f[y0:y1] = (f[y0:y1] * (1 - a) + o[y0:y1, :, :3] * a).astype(np.uint8)
        enc.stdin.write(f.tobytes())
    enc.stdin.close()
    enc.wait()


if MODE == "final":
    IMG = {b[2]: cv2.imread(f"{WD}/broll/{b[2]}.png") for b in S.BROLL}
    final()
else:
    {"plan": plan, "audio": lambda: sound(DEST), "stills": stills}[MODE]()
