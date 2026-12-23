"""Dramatic comedy edit of the "selfie 01" skit.

  python3 selfie_render.py plan  <workdir> <hf_project>   # writes assets/plan.js + polaroid photo
  (render the HyperFrames project selfie_hyperframes/ with --format mov -> <workdir>/overlay.mov)
  python3 selfie_render.py final <workdir> <out.mp4>
  python3 selfie_render.py audio <workdir> <mix.wav>      # sound only

<workdir>: dl/src.mp4, broll/{frog,hazmat,arm}.png, sfx/*.mp3, overlay.mov
"""
import json
import subprocess
import sys
import wave

import cv2
import numpy as np

MODE, WD, DEST = sys.argv[1:4]
W, H, FPS, SR = 1080, 1920, 30, 48000
SRC = f"{WD}/dl/src.mp4"

# (name, source start, source end, speed) - speech always runs at 1x
SEGS = [
    ("call", 0.00, 4.56, 1.0),
    ("pose", 4.56, 5.30, 0.45),     # selfie pose, smell creeps in
    ("rescue", 5.30, 6.12, 0.38),   # Alia pulls the arm down in slow motion
    ("talk", 6.12, 14.74, 1.0),
    ("product", 14.74, 15.34, 0.40),
    ("advice", 15.34, 20.90, 1.0),
    ("smile", 20.90, 21.86, 0.75),
]
END = 2.6                            # polaroid end card
OUT0 = {}
_t = 0.0
for n, a, b, s in SEGS:
    OUT0[n] = _t
    _t += (b - a) / s
OUT0["end"] = _t
TOTAL = _t + END
N = int(round(TOTAL * FPS))


def O(ts):
    """source time -> output time"""
    for n, a, b, s in SEGS:
        if ts < b:
            return OUT0[n] + (ts - a) / s
    return OUT0["end"]


def src_at(T):
    for n, a, b, s in SEGS:
        d = (b - a) / s
        if T < OUT0[n] + d - 1e-6:
            return n, a + (T - OUT0[n]) * s, s
    return "end", SEGS[-1][2], 1.0


def ez(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


POSE, RESC, PROD, SMILE, ENDT = (OUT0[k] for k in ("pose", "rescue", "product", "smile", "end"))
NOSE_IN = POSE + 0.72                # snap zoom to Alia's nose
BROLL = [(O(9.80), O(10.74), "frog"), (O(12.08), O(13.24), "hazmat"), (O(19.50), O(20.86), "arm")]
# transitions: output time -> kind
WHIP = [O(1.02), O(15.40)]
ZOOMX = [POSE, O(7.10), SMILE]
FLASH = [POSE, PROD, ENDT]


# Punch-ins, timed to the words: (source time, zoom, centre x, centre y, extra drift per second).
# CUT keys jump (the footage itself cuts there), the others snap across in SNAP seconds.
SNAP = 0.13
CUTS = {0.0, 1.02, 6.12, 7.10, 10.70, 13.24, 15.40}
SHOTS = [
    (0.00, 1.10, 490, 860, .05), (0.54, 1.30, 490, 880, .05), (0.74, 1.58, 490, 900, .10),       # Janna x3
    (1.02, 1.10, 470, 900, .03), (2.56, 1.62, 330, 1080, .05), (3.24, 1.10, 470, 900, .02),       # "angle dari sini"
    (4.12, 1.34, 420, 860, .05),                                                                 # "atas"
    (6.12, 1.00, 540, 900, .14),
    (7.10, 1.55, 300, 800, .06),                                                                 # "eh awat hang Alia"
    (8.42, 1.10, 540, 900, .04), (9.50, 1.95, 330, 760, .30),                                    # both, then "double chin"
    (10.70, 1.10, 480, 900, .03), (11.42, 1.48, 450, 960, .08),                                  # "angle bawah tu"
    (13.24, 1.12, 440, 760, .26), (14.32, 1.72, 440, 760, .10),                                  # "faham"
    (15.40, 1.10, 560, 900, .03), (16.45, 1.55, 610, 1120, .05), (17.22, 1.10, 560, 900, .04),    # "deodorant ni"
    (18.42, 1.36, 520, 960, .06), (19.12, 1.60, 540, 900, .12),                                  # "angkat tangan"
]


def shot(t):
    k = max(i for i, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    t0, z, cx, cy, d = SHOTS[k]
    now = np.array([z * (1 + d * (t - t0)), cx, cy], float)
    if k and t0 not in CUTS and t - t0 < SNAP:
        p = SHOTS[k - 1]
        old = np.array([p[1] * (1 + p[4] * (t0 - p[0])), p[2], p[3]], float)
        now = old + (now - old) * ez((t - t0) / SNAP)
    return tuple(now)


def cam(T):
    """zoom, centre x, centre y"""
    n, t, _ = src_at(T)
    if n == "pose":
        return (1.0, 540, 960) if T < NOSE_IN else (1 + 0.95 * ez((T - NOSE_IN) / 0.16) + 0.1 * (T - NOSE_IN), 850, 740)
    if n == "rescue":                # creeping push-in on both faces
        return 1.03 + 0.30 * (T - RESC) / 2.16, 560, 800
    if n == "product":
        return 1 + 0.26 * ez((T - PROD) / 1.5), 300, 860
    if n == "smile":
        return 1.04 + 0.30 * ez((T - SMILE) / 1.28), 520, 860
    if n == "end":
        return 1.34, 520, 860
    return shot(t)


SUB_Y = 142                          # burned-in subtitles live above this row


def window(T):
    z, cx, cy = cam(T)
    n, t, _ = src_at(T)
    top = 0
    if n in ("call", "talk", "advice") and not 6.12 <= t < 7.10:
        top, z = SUB_Y, max(z, 1.085)
    return z, min(max(cx - W / z / 2, 0), W - W / z), min(max(cy - H / z / 2, top), H - H / z)


# ------------------------------------------------------------------ plan for HyperFrames
def plan():
    cap = cv2.VideoCapture(SRC)
    cap.set(cv2.CAP_PROP_POS_MSEC, 4900)
    fr = cap.read()[1]
    cv2.imwrite(f"{DEST}/assets/selfie.jpg", fr[330:1410], [cv2.IMWRITE_JPEG_QUALITY, 92])
    src_marks = dict(j1=.30, j2=.54, j3=.74, sini=2.68, atas=4.14, awat=7.86, frog=9.80, frogEnd=10.74,
                     hazmat=12.08, hazmatEnd=13.24, hmm=13.26, faham=14.34, tangan=18.42, langit=19.50,
                     langitEnd=20.86)
    p = dict(total=N / FPS, pose=POSE, nose=NOSE_IN, rescue=RESC, talk=OUT0["talk"], product=PROD,
             advice=OUT0["advice"], smile=SMILE, end=ENDT, m={k: O(v) for k, v in src_marks.items()},
             win=[[round(v, 4) for v in window(i / FPS)] for i in range(N)])
    open(f"{DEST}/assets/plan.js", "w").write("window.PLAN=" + json.dumps(p) + ";")
    html = open(f"{DEST}/index.html").read()
    import re
    open(f"{DEST}/index.html", "w").write(re.sub(r'data-duration="[\d.]+"', f'data-duration="{N / FPS:.4f}"', html))
    print("total", N / FPS, {k: round(v, 2) for k, v in OUT0.items()})


# ------------------------------------------------------------------ picture
class Reader:
    """monotonic source reader with optical-flow in-betweens for slow motion"""

    def __init__(self):
        self.cap = cv2.VideoCapture(SRC)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.i, self.a, self.b, self.flow = -1, None, self.cap.read()[1], None

    def step(self):
        ok, f = self.cap.read()
        self.a, self.b, self.i, self.flow = self.b, (f if ok else self.b), self.i + 1, None

    def get(self, t, slow, limit):
        x = t * self.fps
        k = int(x)
        while self.i < k:
            self.step()
        f = x - k
        if not slow or f < 0.05 or (k + 1) / self.fps >= limit:   # never blend across a cut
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


XX, YY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))


def crop(img, z, x0, y0):
    if z < 1.001:
        return img
    return cv2.warpAffine(img, np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]]), (W, H), flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REPLICATE)


def broll(name, p):
    im = IMG[name]
    h, w = im.shape[:2]
    if name == "arm":                # crane up the endless arm to the phone in the sky
        q = p * p * (3 - 2 * p)
        cw = w * (0.72 - 0.06 * q)
        cx, cy = w * 0.60, h * (0.80 - 0.62 * q)
    elif name == "frog":             # crash zoom on the double chin
        cw = w * (1 - 0.42 * ez(p / 0.35) - 0.04 * p)
        cx, cy = w * 0.52, h * 0.31
    else:
        cw = w * (0.98 - 0.36 * p)
        cx, cy = w * 0.51, h * 0.20
    ch = cw * H / W
    x0, y0 = min(max(cx - cw / 2, 0), w - cw), min(max(cy - ch / 2, 0), h - ch)
    s = W / cw
    return cv2.warpAffine(im, np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]]), (W, H), flags=cv2.INTER_LINEAR)


def zoom_blur(f, k):
    acc = f.astype(np.float32)
    for j in range(1, 6):
        z = 1 + 0.05 * k * j
        acc += crop(f, z, (W - W / z) / 2, (H - H / z) / 2)
    return (acc / 6).astype(np.uint8)


def grade_drama(f, k):
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)[..., None].astype(np.float32)
    x = f.astype(np.float32)
    d = (x * 0.45 + g * 0.55 - 128) * 1.18 + 120
    d *= np.float32([1.08, 1.0, 0.92])
    d *= VIG
    return np.clip(x * (1 - k) + d * k, 0, 255).astype(np.uint8)


def picture(T, rd):
    n, t, sp = src_at(T)
    if n == "end":
        rd.bg = getattr(rd, "bg", None)
        if rd.bg is None:
            rd.bg = (cv2.GaussianBlur(crop(rd.a, *window(T)), (0, 0), 22) * 0.55).astype(np.uint8)
        return rd.bg.copy()
    cuts = [1.02, 4.56, 6.12, 7.10, 10.70, 13.24, 14.74, 15.40, 20.92, 99]
    f = crop(rd.get(t, sp < 1, min(c for c in cuts if c > t)), *window(T))
    if n == "rescue":
        f = grade_drama(f, min(1, (T - RESC) / 0.25))
    for b0, b1, name in BROLL:
        if b0 <= T < b1:
            f = broll(name, (T - b0) / (b1 - b0))
            if name == "hazmat":
                f = np.roll(f, (int(9 * np.sin(T * 70)), int(9 * np.cos(T * 83))), (0, 1))
    for w in WHIP:                   # whip pan
        d = T - w
        if -0.10 <= d < 0.14:
            k = 1 - abs(d) / (0.10 if d < 0 else 0.14)
            f = np.roll(f, int((-1 if d < 0 else 1) * 420 * k), 1)
            f = cv2.blur(f, (int(260 * k) | 1, 1))
    for z in ZOOMX:
        d = T - z
        if -0.10 <= d < 0.12:
            f = zoom_blur(f, 1 - abs(d) / 0.12)
    for ts, *_ in SHOTS:             # light zoom blur on every punch-in
        if ts not in CUTS and 0 <= T - O(ts) < 0.10 and not any(a <= T < b for a, b, _ in BROLL):
            f = zoom_blur(f, 0.45)
    if 0 <= T - NOSE_IN < 0.16:
        f = zoom_blur(f, 0.8)
    for z in FLASH:
        d = T - z
        if 0 <= d < 0.22:
            f = cv2.addWeighted(f, d / 0.22, np.full_like(f, 255), 1 - d / 0.22, 0)
    return f


# ------------------------------------------------------------------ sound
# (file, output start, loudness in dBFS of its loudest 100 ms, trim start, length)
def sfx():
    m = O
    return [
        ("pop", m(.30), -17, 0, .1), ("pop", m(.54), -16, .5, .15), ("pop", m(.74), -14, .9, .2),
        ("whoosh", m(1.02) - .80, -15, 0, 1.6),
        ("whoosh", m(2.56) - .80, -20, 0, 1.4),
        ("pop", m(4.14), -16, 0, .1),
        ("whoosh", m(8.42) - .80, -17, 0, 1.4),
        ("whoosh", m(16.45) - .80, -19, 0, 1.4),
        ("shutter", POSE - .22, -11, 0, 1.0),
        ("whoosh", NOSE_IN - .75, -16, 0, 1.4),
        ("hiss", NOSE_IN, -25, 0, 1.4),
        ("sniff", NOSE_IN + .02, -7, .42, .96),
        ("deepwhoosh", RESC - .95, -12, 0, 2.6),
        ("dundun", RESC + .05, -13, 0, 2.6),
        ("heart", RESC, -13, 0, 2.2),
        ("whoosh", m(6.30) - .80, -14, 0, 1.5),
        ("scratch", m(6.74), -13, .1, .34),
        ("pop", m(9.80), -14, 0, .1),
        ("frog", m(9.80), -13, 0, .8), ("frog", m(10.62), -11, 1.25, .35),
        ("boom", m(12.08), -14, 0, 1.6),
        ("alarm", m(12.08), -17, 0, 1.16),
        ("toink", m(14.58), -12, 0, 1.1),
        ("choir", PROD - .15, -13, 3.0, 2.6),
        ("sparkle", PROD + .05, -17, 0, 2.2),
        ("whoosh", m(15.40) - .80, -18, 0, 1.4),
        ("pop", m(18.42), -15, 0, .1),
        ("slideup", m(19.42), -15, 0, 1.5),
        ("sparkle", SMILE + .1, -16, 0, 1.6),
        ("shutter", ENDT - .22, -10, 0, 1.0),
        ("boom", ENDT + .95, -13, 0, 1.4),
        ("toink", ENDT + 1.0, -12, 0, 1.1),
    ]


def pcm(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def sound(path):
    out = np.zeros((int(TOTAL * SR) + SR * 4, 2), np.float32)
    v = pcm(SRC)
    for n, a, b, s in SEGS:
        if s != 1.0:
            continue
        x = v[int(a * SR):int(b * SR)].copy()
        r = np.linspace(0, 1, 240, dtype=np.float32)[:, None]
        x[:240] *= r
        x[-240:] *= r[::-1]
        i = int(OUT0[n] * SR)
        out[i:i + len(x)] += x
    for f, st, db, ss, ln in sfx():
        x = pcm(f"{WD}/sfx/{f}.mp3")[int(ss * SR):int((ss + ln) * SR)]
        w = SR // 10
        pk = max(np.sqrt((x[k:k + w] ** 2).mean()) for k in range(0, max(1, len(x) - w // 2), w // 2))
        x = x * (10 ** (db / 20) / pk)
        fo = min(len(x) // 3, int(.25 * SR))
        x[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        i = max(0, int(st * SR))
        out[i:i + len(x)] += x
    out = out[:int(N / FPS * SR)] * 0.68      # source voice is mastered very hot
    out[-int(.3 * SR):] *= np.linspace(1, 0, int(.3 * SR), dtype=np.float32)[:, None]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af",
                    "alimiter=limit=0.94:level=false", path], input=out.tobytes(), check=True)


# ------------------------------------------------------------------ final
def final():
    sound(f"{WD}/mix.wav")
    ov = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"{WD}/overlay.mov", "-f", "rawvideo", "-pix_fmt", "bgra",
                           "-"], stdout=subprocess.PIPE, bufsize=W * H * 8)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", f"{WD}/mix.wav", "-c:v", "libx264", "-preset", "fast",
                            "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags",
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


if MODE == "plan":
    plan()
elif MODE == "audio":                 # DEST = wav only, for remuxing an existing render
    sound(DEST)
else:
    IMG = {k: cv2.imread(f"{WD}/broll/{k}.png") for k in ("frog", "hazmat", "arm")}
    VIG = np.clip(1.12 - 0.55 * (((XX - W / 2) / W) ** 2 + ((YY - H / 2) / H) ** 2) * 2, .35, 1)[..., None]
    final()
