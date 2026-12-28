"""Swap the bottle in 'gaji masuk' for Firea: hand-set keyframes joined by LK tracking, fingers kept in front.

Run from the work folder that holds gaj/: gaj/firea.png is skits/firea.png, gaj/fr/%03d.jpg are the source frames from 24.8 s on.
No argument writes contact sheets, any argument writes gaj/tail.mp4, which replaces the source picture from 24.8 s on."""
import cv2, numpy as np, sys, subprocess
from concurrent.futures import ProcessPoolExecutor
P = cv2.imread('gaj/firea.png', -1); ph, pw = P.shape[:2]
fr = lambda i: cv2.imread(f'gaj/fr/{i:03d}.jpg')
# frame: centre of the old cap disk x, y; axis angle in degrees (90 = upright); Firea width; how far Firea's top sits past the old cap
KEY = {4: (1118, 1352, -2, 138, 6), 8: (1118, 1340, 0, 138, 6), 30: (1095, 1206, 14, 138, 6), 44: (1085, 1117, 22, 140, 6), 47: (1062, 1050, 28, 144, 8),
       49: (985, 950, 38, 148, 24), 51: (935, 870, 58, 152, 50), 53: (830, 760, 72, 154, 80), 55: (760, 700, 80, 156, 100), 57: (697, 665, 85, 156, 108),
       60: (570, 623, 95, 156, 110), 64: (533, 650, 99, 156, 110), 68: (725, 753, 87, 156, 110), 84: (748, 695, 86, 156, 110), 105: (765, 693, 87, 156, 110),
       106: (1034, 1142, 76, 150, 128), 130: (802, 1150, 81, 142, 124), 160: (698, 1078, 85, 128, 112), 200: (605, 1042, 88, 114, 100),
       240: (515, 990, 92, 112, 98), 280: (480, 1078, 94, 112, 98)}
CUT = 105.5
def step(a, b, c):                      # similarity a -> b of the bottle and hand around c
    g0, g1 = (cv2.cvtColor(x, 6) for x in (a, b)); H = cv2.cvtColor(a, cv2.COLOR_BGR2YCrCb)
    m = ((H[..., 0] > 125) & (np.abs(H[..., 2].astype(int) - 118) < 34)).astype(np.uint8) * 255
    z = np.zeros_like(m); cv2.circle(z, (int(c[0]), int(c[1] + 90)), 210, 255, -1)
    p0 = cv2.goodFeaturesToTrack(g0, 200, .01, 6, mask=m & z)
    if p0 is None or len(p0) < 12: return np.eye(3)
    p1, s, _ = cv2.calcOpticalFlowPyrLK(g0, g1, p0, None, winSize=(31, 31), maxLevel=5)
    pb, s2, _ = cv2.calcOpticalFlowPyrLK(g1, g0, p1, None, winSize=(31, 31), maxLevel=5)
    ok = (s[:, 0] > 0) & (s2[:, 0] > 0) & (np.linalg.norm((pb - p0)[:, 0], axis=1) < 1)
    if ok.sum() < 8: return np.eye(3)
    M, _ = cv2.estimateAffinePartial2D(p0[ok], p1[ok], ransacReprojThreshold=2)
    return np.eye(3) if M is None else np.vstack([M, [0, 0, 1]])
def solve():
    K = sorted(KEY); out = {}
    F = {i: fr(i) for i in range(4, 281)}
    for a, b in zip(K, K[1:]):
        if a < CUT < b: continue
        def run(i0, i1):
            c = np.float64([*KEY[i0][:2], 1]); T = np.eye(3); d = 1 if i1 > i0 else -1; R = {i0: c[:2]}
            for i in range(i0, i1, d):
                T = step(F[i], F[i + d], (T @ c)[:2]) @ T; R[i + d] = (T @ c)[:2]
            return R
        lin = {j: np.float64(KEY[a][:2]) + (np.float64(KEY[b][:2]) - np.float64(KEY[a][:2])) * (j - a) / (b - a) for j in range(a, b + 1)}
        f, g = (run(a, b), run(b, a)) if b - a > 3 else (lin, lin)
        for i in range(a, b + 1):
            k = (i - a) / (b - a); A, B = np.float64(KEY[a]), np.float64(KEY[b])
            if np.linalg.norm(f[b] - B[:2]) > 60: f = {j: A[:2] + (B[:2] - A[:2]) * (j - a) / (b - a) for j in f}; g = f    # tracking lost: straight line
            out[i] = (*(f[i] * (1 - k) + g[i] * k), *(A[2:] * (1 - k) + B[2:] * k))
    return out
def clean(f, d, u, w, e):                   # paint out what the old, wider bottle leaves around Firea
    n = np.float32([-u[1], u[0]]); m = np.zeros(f.shape[:2], np.uint8)
    for pts in ([d + u * 30 + n * (62 + 22 * e), d + u * 30 - n * (62 + 22 * e), d - u * 110 - n * (62 + 22 * e), d - u * 110 + n * (62 + 22 * e)], [d - u * 82 + n * (60 + 40 * e), d - u * 82 - n * (60 + 40 * e), d - u * 130 - n * w * (.66 + .3 * e), d - u * 330 - n * w * (.66 + .3 * e), d - u * 330 + n * w * (.66 + .3 * e), d - u * 130 + n * w * (.66 + .3 * e)]):
        cv2.fillPoly(m, [np.int32(pts)], 255)
    c = cv2.cvtColor(f, cv2.COLOR_BGR2YCrCb).astype(int); b, g, R = (f[..., j].astype(int) for j in range(3))
    old = (c[..., 0] > 120) & (c[..., 1] < 134) & (R - b < 45); old = cv2.dilate((old & (m > 0)).astype(np.uint8) * 255, np.ones((7, 7), np.uint8)) & m
    skin = cv2.dilate(((c[..., 1] > 137) & (g > b - 2) & (R > 100)).astype(np.uint8) * 255, np.ones((3, 3), np.uint8)); old[skin > 0] = 0
    x0, y0 = max(0, int(d[0]) - 330), max(0, int(d[1]) - 120); s = np.s_[y0:y0 + 560, x0:x0 + 660]
    f = f.copy(); f[s] = cv2.inpaint(f[s].copy(), old[s].copy(), 5, cv2.INPAINT_TELEA); return f
def put(f, i, k):
    x, y, an, w, up = k; h, W = f.shape[:2]; r = np.radians(an); u = np.float32([np.cos(r), -np.sin(r)])     # u points at the cap end
    raw = f; f = clean(f, np.float32([x, y]), u, w, 1 if 47 < i < 60 else 0) if 43 < i < 106 else f
    p = np.float32([x, y]) + u * up; q = p - u * w / .385; n = np.float32([-u[1], u[0]])
    M = cv2.getAffineTransform(np.float32([[pw / 2, 8], [pw / 2, ph - 10], [pw - 8, ph / 2]]), np.float32([p, q, (p + q) / 2 + n * w / 2]))
    s = P.astype(np.float32); X = np.linspace(-1, 1, pw)[None, :, None]
    A = i < CUT; gain = np.float32([1.04, 1.0, .96]) if A else np.float32([.98, .98, .98])
    s[..., :3] = np.clip(s[..., :3] * gain * (1 - .20 * np.clip(X, 0, 1) ** 2 - .10 * np.clip(-X, 0, 1) ** 2), 0, 255)
    z = w / pw; s = cv2.GaussianBlur(s, (0, 0), .42 / z + (2.2 if 44 < i < 60 else 0)); s[..., :3] *= s[..., 3:] / 255
    o = cv2.warpAffine(s, M, (W, h), flags=cv2.INTER_LINEAR); a = o[..., 3] / 255
    c = cv2.cvtColor(raw, cv2.COLOR_BGR2YCrCb).astype(np.float32); b, g, R = (raw[..., j].astype(np.float32) for j in range(3))
    m = np.clip((c[..., 1] - 137) / 5, 0, 1) * np.clip((g - b + 4) / 8, 0, 1) * np.clip((R - 90) / 25, 0, 1)
    B = (m > .5).astype(np.uint8); B = cv2.morphologyEx(B, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    _, lab, st, _ = cv2.connectedComponentsWithStats(B); keep = np.isin(lab, [j for j in range(1, len(st)) if st[j, 4] > 900])
    YY, XX = np.mgrid[0:h, 0:W].astype(np.float32); v = ((XX - p[0]) * -u[0] + (YY - p[1]) * -u[1]) / (w / .385); t = ((XX - p[0]) * n[0] + (YY - p[1]) * n[1]) / w
    keep &= v > (.02 if i < 48 else .30)
    if i < 48: keep &= t > -.06                                                        # fingertips behind the lying bottle stay behind
    f = np.where(keep[..., None], raw, f)
    m = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.0)
    sh = cv2.GaussianBlur(m, (0, 0), 9) * .30                                            # contact shadow of the fingers
    a2 = (a * (1 - m))[..., None]
    return np.clip(f * (1 - a2) + np.where(a[..., None] > .01, o[..., :3] / np.maximum(a[..., None], .01), 0) * (1 - sh[..., None]) * a2, 0, 255).astype(np.uint8)
def one(x): return put(fr(x[0]), *x)
if __name__ == '__main__':
    R = solve()
    with ProcessPoolExecutor(4) as e:
        if len(sys.argv) > 1:
            p = subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 50 -i - -c:v libx264 -preset veryfast -crf 8 -pix_fmt yuv420p gaj/tail.mp4'.split(), stdin=subprocess.PIPE)
            for i in range(4): p.stdin.write(fr(i).tobytes())
            for f in e.map(one, sorted(R.items()), chunksize=4): p.stdin.write(f.tobytes())
            p.stdin.close(); p.wait()
        else:
            L = [4, 12, 22, 30, 38, 44, 46, 48, 49, 50, 51, 52, 53, 55, 57, 59, 61, 64, 66, 72, 84, 96, 105, 106, 116, 130, 145, 160, 180, 200, 220, 240, 260, 280]; S = []
            for i, f in zip(L, e.map(one, [(i, R[i]) for i in L])):
                x, y = int(R[i][0]) - 190, int(R[i][1]) - (190 if i < CUT else 220); g = cv2.copyMakeBorder(f, 0, 0, 200, 300, 0)[max(0, y):max(0, y) + 440, x + 200:x + 620]
                g = cv2.resize(g, (330, 346), interpolation=3); cv2.putText(g, str(i), (4, 26), 0, .8, (0, 0, 255), 2); S.append(g)
            S += [S[0] * 0] * (-len(S) % 7); cv2.imwrite('gaj/thumbs/sw.jpg', np.vstack([np.hstack(S[j:j + 7]) for j in range(0, len(S), 7)]))
