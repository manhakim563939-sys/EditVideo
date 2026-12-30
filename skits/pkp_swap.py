"""Give Janna a big rose in 'peluk pokok' instead of the tiny flower: it drops in and is held between her two hands.

Run from the work folder that holds pkp/: pkp/fr/%03d.jpg are the source frames from 33.2 s on, pkp/broll/bungaros.png the rose on a plain blue background.
No argument writes a contact sheet, any argument writes pkp/ros.mp4, which replaces those source frames."""
import cv2, numpy as np, sys, subprocess
from concurrent.futures import ProcessPoolExecutor
cv2.setNumThreads(1)
fr = lambda i: cv2.imread(f'pkp/fr/{i:03d}.jpg')
A, B = 12, 137                       # first and last frame of the shot, 50 fps
BLOOM, SMALL, WIDE = (612, 392), (692, 468), 350   # in frame A: centre of the bloom, the tiny flower, width of the bloom
FALL = (6, 30)                       # frames after A during which the rose drops
def rose():
    im = cv2.imread('pkp/broll/bungaros.png').astype(np.float32); b, g, r = im[..., 0], im[..., 1], im[..., 2]
    a = np.clip(1 - (b - np.maximum(r, g * .80) - 18) / 45, 0, 1); a[b < 95] = 1
    im[..., 0] = np.minimum(b, np.maximum(g, r) * .85 + 4)          # blue spill
    return np.dstack([im, cv2.erode(a, np.ones((3, 3))) * 255])
R = rose(); RC = (int(.475 * R.shape[1]), int(.225 * R.shape[0])); RW = .49 * R.shape[1]
def track():
    M, out = np.eye(3), {A: np.eye(3)}; p = cv2.cvtColor(fr(A), 6)
    for i in range(A + 1, B + 1):
        q = cv2.cvtColor(fr(i), 6); c = M @ [650, 560, 1]; z = np.zeros_like(p); cv2.ellipse(z, (int(c[0]), int(c[1])), (330, 330), 0, 0, 360, 255, -1)
        z[:150] = 0
        a = cv2.goodFeaturesToTrack(p, 300, .01, 8, mask=z); b, s, _ = cv2.calcOpticalFlowPyrLK(p, q, a, None, winSize=(31, 31), maxLevel=4)
        d, t, _ = cv2.calcOpticalFlowPyrLK(q, p, b, None, winSize=(31, 31), maxLevel=4); ok = (s & t)[:, 0].astype(bool) & (np.linalg.norm((d - a)[:, 0], axis=1) < 1)
        S, _ = cv2.estimateAffinePartial2D(a[ok], b[ok], ransacReprojThreshold=2); M = np.vstack([S, [0, 0, 1]]) @ M; out[i] = M; p = q
    return out
def put(i, M):
    f = fr(i); h, w = f.shape[:2]; k = np.hypot(M[0, 0], M[1, 0])
    x, y, _ = M @ [*SMALL, 1]; m = np.zeros((h, w), np.uint8); cv2.circle(m, (int(x), int(y)), int(42 * k), 255, -1)
    f = cv2.inpaint(f, m, 5, cv2.INPAINT_TELEA)
    u = min(1, max(0, (i - A - FALL[0]) / (FALL[1] - FALL[0])))
    if i - A < FALL[0]: return f
    X, Y, _ = M @ [*BLOOM, 1]; s = WIDE * k / RW; an = np.radians(-7 + 30 * (1 - u)); c0, s0 = s * np.cos(an), s * np.sin(an)
    Y -= 900 * (1 - u * u); X += 60 * (1 - u)
    if u == 1: Y += 14 * np.exp(-(i - A - FALL[1]) / 5) * np.sin((i - A - FALL[1]) * .9)
    T = np.float32([[c0, -s0, X - c0 * RC[0] + s0 * RC[1]], [s0, c0, Y - s0 * RC[0] - c0 * RC[1]]])
    P = R.copy(); P[..., :3] *= P[..., 3:] / 255; P = cv2.GaussianBlur(P, (0, 0), .5 / s)
    if u < 1: P = cv2.blur(P, (1, int(70 * u / s / 2) | 1))
    o = cv2.warpAffine(P, T, (w, h), flags=cv2.INTER_AREA); al = o[..., 3] / 255
    yy, xx = np.mgrid[0:h, 0:w]; iv = cv2.invertAffineTransform(T); ry = iv[1, 0] * xx + iv[1, 1] * yy + iv[1, 2]; cut = np.clip((.505 * R.shape[0] - ry) / 12, 0, 1)   # shorter stem
    yc = cv2.cvtColor(f, cv2.COLOR_BGR2YCrCb).astype(np.float32); skin = ((yc[..., 1] > 139) & (yc[..., 0] > 95) & (yc[..., 2] < 128)).astype(np.uint8)
    skin = cv2.morphologyEx(cv2.morphologyEx(skin, cv2.MORPH_CLOSE, np.ones((9, 9))), cv2.MORPH_OPEN, np.ones((9, 9)))
    front = cv2.GaussianBlur(skin.astype(np.float32), (0, 0), 1.2) * np.clip((ry - .335 * R.shape[0]) / 20, 0, 1)      # hands in front of the stem, behind the bloom
    al = al * cut * (1 - front); sh = cv2.GaussianBlur(np.roll(al, (int(16 * k), int(12 * k)), (0, 1)), (0, 0), 13 * k) * .5 * u ** 4
    g = f * (1 - sh[..., None]); col = o[..., :3] / np.maximum(o[..., 3:] / 255, 1e-3) * .97
    return np.clip(g * (1 - al[..., None]) + np.clip(col, 0, 255) * al[..., None], 0, 255).astype(np.uint8)
def one(a): return fr(a[0]) if a[1] is None else put(*a)
if __name__ == '__main__':
    T = track()
    if len(sys.argv) < 2:
        L = [A + 2, A + 12, A + 20, A + 26, A + 31, A + 45, A + 60, A + 80, A + 100, B]
        with ProcessPoolExecutor(4) as e: F = [cv2.resize(x, (432, 768), interpolation=cv2.INTER_AREA) for x in e.map(one, [(i, T[i]) for i in L])]
        cv2.imwrite('pkp/thumbs/ros.jpg', np.vstack([np.hstack(F[:5]), np.hstack(F[5:])])); sys.exit()
    n = len(__import__('glob').glob('pkp/fr/*.jpg')); p = subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s 1080x1920 -r 50 -i - -c:v libx264 -preset fast -crf 12 -pix_fmt yuv420p pkp/ros.mp4'.split(), stdin=subprocess.PIPE)
    with ProcessPoolExecutor(4) as e:
        for f in e.map(one, [(i, T.get(i)) for i in range(n)]): p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
