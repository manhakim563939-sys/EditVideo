"""Swap the bottle in 'azam tahun baru' for Firea: hand-set keyframes joined by LK tracking, fingers kept in front.

Run from the work folder that holds azm/: azm/firea.png is skits/firea.png, azm/fr/%03d.jpg are the source frames from 32.8 s on.
No argument writes a contact sheet, any argument writes azm/tail.mp4, which replaces the source picture from 32.8 s on."""
import cv2, numpy as np, sys, subprocess
from concurrent.futures import ProcessPoolExecutor
cv2.setNumThreads(1)
P = cv2.imread('azm/firea.png', -1); ph, pw = P.shape[:2]
fr = lambda i: cv2.imread(f'azm/fr/{i:03d}.jpg')
# frame: centre of the cap end x, y; axis angle in degrees (90 = upright); Firea width
KEY = {10: (1218, 503, 77, 178), 12: (1173, 507, 77, 178), 14: (1133, 513, 77, 178), 17: (1052, 527, 77, 178), 20: (970, 542, 77, 178), 30: (751, 591, 78, 168),
       40: (593, 648, 80, 158), 60: (508, 685, 82, 156), 80: (636, 762, 77, 160), 100: (618, 765, 82, 164), 110: (565, 763, 86, 162), 118: (518, 760, 89, 160),
       175: (1072, 1638, 133, 148), 176: (1054, 1620, 133, 148), 177: (1034, 1588, 133, 148), 178: (1026, 1575, 133, 148), 180: (1010, 1565, 134, 148), 182: (995, 1550, 134, 148), 184: (979, 1540, 134, 148), 187: (946, 1530, 134, 148), 195: (882, 1493, 134, 148), 205: (826, 1432, 135, 147), 220: (780, 1335, 136, 146), 234: (748, 1268, 136, 142),
       235: (-42, 480, 113, 97), 236: (-34, 511, 113, 96), 240: (-15, 656, 116, 92), 250: (53, 818, 124, 84), 270: (171, 860, 128, 74), 301: (205, 893, 128, 70)}
SHOTS = [(10, 118), (175, 234), (235, 301)]
# handover shot: upper edge of the index finger, hand-traced; Firea is only drawn above it, the thin slices of plastic between the fingers stay
EDGE = {20: [(740, 750), (790, 732), (840, 722), (890, 720), (940, 724), (990, 730), (1040, 732)], 30: [(600, 770), (650, 762), (700, 762), (750, 766), (800, 766)],
        40: [(450, 818), (500, 808), (550, 806), (600, 810), (650, 812)], 60: [(320, 865), (370, 852), (420, 840), (470, 835), (520, 836), (570, 838), (610, 850)],
        80: [(450, 945), (500, 933), (550, 928), (600, 918), (650, 912), (690, 918)], 100: [(440, 985), (480, 965), (520, 945), (570, 930), (620, 917), (660, 910), (690, 915), (715, 935)],
        110: [(400, 990), (460, 955), (510, 940), (560, 923), (610, 912), (650, 918), (685, 945)]}
TS = np.linspace(-.7, .7, 15)
def axes(k):
    r = np.radians(k[2]); u = np.float32([np.cos(r), -np.sin(r)]); return np.float32(k[:2]), u, np.float32([-u[1], u[0]])
def edge(i):                                # finger edge in bottle coordinates: distance along the axis / width, at the places TS across it
    def at(j):
        p, u, n = axes(KEY[j] if j in KEY else ALL[j]); w = (KEY[j] if j in KEY else ALL[j])[3]; d = np.float32(EDGE[j]) - p
        t, v = d @ n / w, d @ -u / w; o = np.argsort(t); return np.interp(TS, t[o], v[o])
    J = sorted(EDGE); i = min(max(i, J[0]), J[-1]); a = max(j for j in J if j <= i); b = min(j for j in J if j >= i)
    return at(a) if a == b else at(a) + (at(b) - at(a)) * (i - a) / (b - a)
ALL = {}
def tidy(f, zone):                          # wipe the old label's print (thin dark lines) off the slices between the fingers
    ys, xs = np.where(zone)
    if not len(ys): return f
    s = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; q = f[s].copy(); Y = cv2.cvtColor(q, 6); R, b = q[..., 2].astype(int), q[..., 0].astype(int)
    pale = cv2.morphologyEx(((R - b < 26) & (Y > 120)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    bh = cv2.morphologyEx(Y, cv2.MORPH_BLACKHAT, np.ones((9, 9), np.uint8)); m = ((bh > 22) & (pale > 0) & zone[s] & (R - b < 40)).astype(np.uint8) * 255
    f = f.copy(); f[s] = cv2.inpaint(q, cv2.dilate(m, np.ones((3, 3), np.uint8)), 3, cv2.INPAINT_TELEA); return f
def step(a, b, c):                      # similarity a -> b of the bottle and hand around c
    g0, g1 = (cv2.cvtColor(x, 6) for x in (a, b)); H = cv2.cvtColor(a, cv2.COLOR_BGR2YCrCb)
    m = (((H[..., 0] > 150) & (a[..., 0] >= a[..., 2].astype(int) - 2)) | (H[..., 1] > 143)).astype(np.uint8) * 255
    z = np.zeros_like(m); cv2.circle(z, (int(c[0]), int(c[1] + 110)), 210, 255, -1)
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
    F = {i: fr(i) for s in SHOTS for i in range(s[0], s[1] + 1)}
    for a, b in zip(K, K[1:]):
        if not any(s[0] <= a and b <= s[1] for s in SHOTS): continue
        A, B = np.float64(KEY[a]), np.float64(KEY[b])
        lin = {j: A[:2] + (B[:2] - A[:2]) * (j - a) / (b - a) for j in range(a, b + 1)}
        def run(i0, i1):
            c = np.float64([*KEY[i0][:2], 1]); T = np.eye(3); d = 1 if i1 > i0 else -1; R = {i0: c[:2]}
            for i in range(i0, i1, d):
                T = step(F[i], F[i + d], (T @ c)[:2]) @ T; R[i + d] = (T @ c)[:2]
            return R
        f, g = (run(a, b), run(b, a)) if b - a > 4 else (lin, lin)
        e = np.linalg.norm(f[b] - B[:2]), np.linalg.norm(g[a] - A[:2])
        if b - a > 4: print(a, b, 'track error %.0f %.0f' % e)
        if max(e) > 70: f = g = lin
        for i in range(a, b + 1):
            k = (i - a) / (b - a); out[i] = (*(f[i] * (1 - k) + g[i] * k), *(A[2:] * (1 - k) + B[2:] * k))
    return out
def put(f, i, k):
    x, y, an, w = k; w0 = w; w = w * 1.1 if i <= 118 else w; h, W = f.shape[:2]; r = np.radians(an); u = np.float32([np.cos(r), -np.sin(r)])     # u points at the cap end
    shot = 0 if i <= 118 else 1 if i < 235 else 2; raw = f; L = w / .385
    p0 = np.float32([x, y]); p = p0 + u * (w0 * .56 if shot == 0 else 3); q = p - u * L; n = np.float32([-u[1], u[0]])
    M = cv2.getAffineTransform(np.float32([[pw / 2, 8], [pw / 2, ph - 10], [pw - 8, ph / 2]]), np.float32([p, q, (p + q) / 2 + n * w / 2]))
    s = P.astype(np.float32); X = np.linspace(-1, 1, pw)[None, :, None]
    gain = np.float32([[1.0, 1.0, 1.0], [1.04, 1.04, 1.04], [.95, .95, .97]][shot])
    s[..., :3] = np.clip(s[..., :3] * gain * (1 - .20 * np.clip(X, 0, 1) ** 2 - .10 * np.clip(-X, 0, 1) ** 2), 0, 255)
    z = w / pw; s = cv2.GaussianBlur(s, (0, 0), .42 / z + (2 if i < 19 or 235 <= i < 242 else 0)); s[..., :3] *= s[..., 3:] / 255
    o = cv2.warpAffine(s, M, (W, h), flags=cv2.INTER_LINEAR); a = o[..., 3] / 255
    c = cv2.cvtColor(raw, cv2.COLOR_BGR2YCrCb).astype(np.float32); b, g, R = (raw[..., j].astype(np.float32) for j in range(3))
    m = np.clip((c[..., 1] - (137, 133, 143)[shot]) / 4, 0, 1) * np.clip((R - b - 18) / 12, 0, 1) * np.clip((R - 90) / 25, 0, 1)
    B = (m > .5).astype(np.uint8); B = cv2.morphologyEx(B, cv2.MORPH_CLOSE, np.ones((9, 9) if shot != 1 else (25, 25), np.uint8))
    _, lab, st, _ = cv2.connectedComponentsWithStats(B); keep = np.isin(lab, [j for j in range(1, len(st)) if st[j, 4] > 900])
    YY, XX = np.mgrid[0:h, 0:W].astype(np.float32); v = ((XX - p[0]) * -u[0] + (YY - p[1]) * -u[1]) / L; t = ((XX - p[0]) * n[0] + (YY - p[1]) * n[1]) / w
    keep &= v > (.24, .20, .10)[shot]
    if shot == 0:
        T, V = t * w / w0, v * L / w0 - .56; keep = V > np.interp(T, TS, edge(i)).astype(np.float32)
        f = tidy(f, (V > np.interp(T, TS, edge(i)) + .22) & (np.abs(T) < .85) & (V < 2.9))
    if shot == 1: keep &= t < .1 + .9 * np.clip((v - .74) / .2, 0, 1)                                                       # fingertips behind the bottle stay behind
    if shot == 2: keep |= v > .72
    m = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.0)
    sh = cv2.GaussianBlur(m, (0, 0), 9) * .30                                            # contact shadow of the fingers
    a2 = (a * (1 - m))[..., None]
    return np.clip(f * (1 - a2) + np.where(a[..., None] > .01, o[..., :3] / np.maximum(a[..., None], .01), 0) * (1 - sh[..., None]) * a2, 0, 255).astype(np.uint8)
def one(x): return put(fr(x[0]), *x) if x[1] else fr(x[0])
if __name__ == '__main__':
    R = solve(); ALL.update(R)
    with ProcessPoolExecutor(4) as e:
        if len(sys.argv) > 1:
            list(e.map(abs, range(8)))              # start the workers first: forked later they would hold ffmpeg's pipe open
            p = subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 50 -i - -c:v libx264 -preset veryfast -crf 8 -pix_fmt yuv420p azm/tail.mp4'.split(), stdin=subprocess.PIPE)
            for f in e.map(one, [(i, R.get(i)) for i in range(302)], chunksize=4): p.stdin.write(f.tobytes())
            p.stdin.close(); p.wait()
        else:
            L = [11, 14, 17, 20, 25, 30, 35, 40, 50, 60, 70, 75, 80, 90, 100, 105, 110, 176, 178, 180, 184, 187, 195, 200, 205, 212, 220, 228, 234, 235, 236, 238, 240, 245, 250, 260, 270, 285, 300]; S = []
            for i, f in zip(L, e.map(one, [(i, R[i]) for i in L])):
                x, y = int(R[i][0]), int(R[i][1]); hw, up = (260, 90) if i < 150 else (290, 150) if i < 235 else (170, 80)
                x = int(np.clip(x, hw, 1080 - hw)); g = f[max(0, y - up):max(0, y - up) + int(hw * 2.1), x - hw:x + hw]
                g = cv2.resize(cv2.copyMakeBorder(g, 0, int(hw * 2.1) - g.shape[0], 0, 0, 0), (330, 346), interpolation=3); cv2.putText(g, str(i), (4, 26), 0, .8, (0, 0, 255), 2); S.append(g)
            S += [S[0] * 0] * (-len(S) % 7); cv2.imwrite('azm/thumbs/sw.jpg', np.vstack([np.hstack(S[j:j + 7]) for j in range(0, len(S), 7)]))
