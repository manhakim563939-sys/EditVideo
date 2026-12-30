"""Turn the sunny park of 'sesat dalam taman' into a gloomy, foggy forest: new sky, cold grade, fog behind the actors.

Run from the work folder that holds sst/ with a Python that has mediapipe: sst/dl/raw.mp4 is the original, sst/broll/langit.png the forest sky.
  sst_suram.py test out.jpg     contact sheet
  sst_suram.py run k n          every n-th block of frames, written to sst/gl/<block>.mp4"""
import cv2, numpy as np, sys, subprocess, mediapipe as mp
cv2.setNumThreads(1)
FPS, W, H = 50, 1080, 1920
SHOTS = [4.76, 7.94, 10.94, 13.74, 15.86, 18.60, 20.80, 24.84, 28.86, 29.64, 30.94, 32.66, 35.80, 38.40, 39.74, 43.40]
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1.10 - .95 * (((X - W / 2) / W) ** 2 + ((Y - H / 2) / H) ** 2), .45, 1)[..., None]
r = np.random.default_rng(4); N = np.zeros((1024, 2048), np.float32)      # cloudy noise, tiles sideways
for k in (4, 8, 16, 32): N += cv2.resize(np.pad(r.random((k, 2 * k)), ((0, 0), (0, 1)), mode='wrap').astype(np.float32), (2048, 1024), interpolation=cv2.INTER_CUBIC) / k ** .8
N = (N - N.min()) / (N.max() - N.min())
def fog(t, v, s): return cv2.remap(N, ((X * s + t * v) % 2047).astype(np.float32), np.clip(Y * s + 30, 0, 1023), cv2.INTER_LINEAR)
SKY = cv2.imread('sst/broll/langit.png'); SKY = cv2.resize(SKY, None, fx=2350 / SKY.shape[1], fy=2350 / SKY.shape[1], interpolation=cv2.INTER_CUBIC).astype(np.float32)
SKY = cv2.GaussianBlur(SKY, (0, 0), 1.6)
KEY = [1.22, .12, .73]        # red/green and blue/green ratios that count as pink scarf or skin
SEG = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=0)
def masks(f, old):
    g = cv2.resize(f, (540, 960), interpolation=cv2.INTER_AREA); m = cv2.resize(SEG.process(g[:, :, ::-1]).segmentation_mask, (540, 960))
    m = m if old is None else .6 * m + .4 * old
    b, G, R = (g[..., i].astype(int) for i in range(3)); s = ((b >= R - 4) & (b > 118) & (m < .5)).astype(np.uint8); s[:75] = 1    # the top rows hold subtitles and are cropped out
    s = cv2.morphologyEx(s, cv2.MORPH_OPEN, np.ones((3, 3))); n, l = cv2.connectedComponents(s); s = np.isin(l, np.unique(l[:75])[1:] if (l[:75] == 0).any() else np.unique(l[:75])).astype(np.float32)
    s = cv2.guidedFilter(g, s, 4, 40) if hasattr(cv2, 'guidedFilter') else cv2.GaussianBlur(cv2.dilate(s, np.ones((3, 3))), (0, 0), 1.0)
    p = np.clip((m - .3) / .4, 0, 1)
    h = cv2.GaussianBlur(g, (0, 0), 3).astype(np.float32); hb, hg, hr = h[..., 0], h[..., 1], h[..., 2]     # pink scarf and skin of a person cut by the frame edge, which the model misses
    k = np.clip((hr / (hg + 1) - KEY[0]) / KEY[1], 0, 1) * np.clip((hb / (hg + 1) - KEY[2]) / .08, 0, 1) * np.clip((np.abs(np.arange(540) - 270) - 90) / 60, 0, 1) * np.clip((860 - np.arange(960)) / 200, 0, 1)[:, None]
    p = np.maximum(p, cv2.GaussianBlur(k.astype(np.float32), (0, 0), 3) * .9); up = lambda q: cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR)
    return m, up(p), up(np.clip(s, 0, 1)) * (1 - up(p)), g
def shift(a, b, p):                 # camera move between two half-size frames, from the background only
    g0, g1 = (cv2.cvtColor(q, 6) for q in (a, b)); k = (cv2.resize(p, (540, 960)) < .1).astype(np.uint8) * 255; k[:80] = 0
    c = cv2.goodFeaturesToTrack(g0, 120, .01, 10, mask=k)
    if c is None or len(c) < 8: return np.zeros(2)
    d, s, _ = cv2.calcOpticalFlowPyrLK(g0, g1, c, None, winSize=(21, 21), maxLevel=3); ok = s[:, 0] > 0
    return np.median((d - c)[ok][:, 0], axis=0) * 2 if ok.sum() > 6 else np.zeros(2)
def close(t, p, s): return (p * 0 + 1, s * 0) if 38.40 <= t < 39.74 else (p, s)        # hands and bottle fill this shot
def gloom(f, p, s, off, t):
    f = f.astype(np.float32); y = f @ np.float32([.114, .587, .299]); y = y[..., None]
    P = (f * .62 + y * .38) * np.float32([.86, .79, .74]); P = 255 * (P / 255) ** 1.03       # actors: cooler, a little darker, faces stay readable
    B = (f * .30 + y * .70) * np.float32([.60, .54, .48])
    d = np.clip(1.15 - Y / 1500, .22, 1) * (.45 + .55 * fog(t, 60, .8)); B = B * (1 - .62 * d[..., None]) + np.float32([122, 116, 108]) * .62 * d[..., None]
    x = np.clip(off[0] + (SKY.shape[1] - W) / 2 * -1, -(SKY.shape[1] - W), 0); q = cv2.warpAffine(SKY, np.float32([[1, 0, x], [0, 1, min(0, max(H - SKY.shape[0] - 1, off[1] - 120))]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
    q = q * (1 - .28 * fog(t, 90, .6)[..., None]) + np.float32([128, 122, 115]) * .28 * fog(t, 90, .6)[..., None]
    p, s = p[..., None], s[..., None]; o = B * (1 - s) + q * s; o = o * (1 - p) + P * p
    a = (.16 * fog(t, 130, .5) * np.clip(Y / 1500, .25, 1))[..., None]; o = o * (1 - a) + np.float32([140, 134, 126]) * a
    return np.clip(o * VIG, 0, 255).astype(np.uint8)
def frames(i0, i1):
    c = cv2.VideoCapture('sst/dl/raw.mp4'); c.set(1, i0)
    for i in range(i0, i1):
        ok, f = c.read()
        if ok: yield i, f
if __name__ == '__main__':
    if sys.argv[1] == 'test':
        out = []
        for t in (4.8, 5.6, 6.6, 9.5, 12.0, 17.0, 19.0, 19.8, 23.0, 30.2, 31.8, 33.0, 35.0, 39.0, 42.0):
            f = next(frames(int(t * 50), int(t * 50) + 1))[1]; m, p, s, g = masks(f, None); p, s = close(t, p, s); out.append(cv2.resize(gloom(f, p, s, (0, 0), t), (324, 576), interpolation=cv2.INTER_AREA))
        out.append(out[0] * 0); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(out[:8]), np.hstack(out[8:])]))
    else:
        k, n = int(sys.argv[2]), int(sys.argv[3])
        for j, (a, b) in list(enumerate(zip(SHOTS, SHOTS[1:])))[k::n]:
            p_ = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r {FPS} -i - -c:v libx264 -preset veryfast -crf 14 -pix_fmt yuv420p sst/gl/{j:02d}.mp4'.split(), stdin=subprocess.PIPE)
            KEY[:] = [1.12, .08, .76] if j in (0, 5) else [1.22, .12, .73]     # her cheek is in shade in these two
            old = pg = pp = None; off = np.zeros(2)
            for i, f in frames(round(a * 50), round(b * 50)):
                old, p, s, g = masks(f, old); p, s = close(i / 50, p, s)
                if pg is not None: off = off + shift(pg, g, pp)
                pg, pp = g, p; p_.stdin.write(gloom(f, p, s, off, i / 50).tobytes())
            p_.stdin.close(); p_.wait()
