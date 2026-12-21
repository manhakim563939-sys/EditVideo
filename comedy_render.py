"""Comedy re-edit of the short drama "wartawan cuaca" (weather reporter skit).

Keeps the original footage and audio, and adds on top: a fake TV-news package
(LIVE badge, name straps, scrolling ticker), AI B-roll inserts, emoji pop-ups,
punch zooms, heat shimmer, a "ZON BENCANA" armpit callout, a heavenly product
reveal, an end card, and timed sound effects.

Usage: python3 comedy_render.py <workdir> <out.mp4>
  <workdir>/src.mp4                 source video (1080x1920)
  <workdir>/broll/{thermo,egg,bird}.png
  <workdir>/sfx/*.mp3               sound effects (see SFX list)
  <workdir>/fonts/{Anton,Bangers,Inter}.ttf
"""
import math
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WD, OUT = sys.argv[1], sys.argv[2]
TAU = 0.0   # output-time clock for looping animations (keeps running in freeze-frames)
W, H, FPS = 1080, 1920, 30
SRC_DUR = 38.82
END_HOLD = 2.4                      # freeze-frame end card
DUR = SRC_DUR + END_HOLD
N = int(DUR * FPS)
EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

RED = (220, 30, 40)
YEL = (255, 210, 0)
WHITE = (255, 255, 255)
NAVY = (14, 26, 60)

# scenes: A = anchor Alia (studio), B = reporter Janna (outdoor)
CUTS = [0.0, 9.84, 15.82, 19.08, 24.58, 28.46, 32.80, SRC_DUR]
SCENE = ["A", "B", "A", "B", "A", "B", "A"]


def scene_at(t):
    for i in range(len(CUTS) - 1):
        if t < CUTS[i + 1]:
            return SCENE[i], CUTS[i]
    return SCENE[-1], CUTS[-2]


# ------------------------------------------------------------------ helpers
_fc = {}


def font(name, size):
    k = (name, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(f"{WD}/fonts/{name}.ttf", size)
    return _fc[k]


_ec = {}


def emoji(ch, size):
    k = (ch, size)
    if k not in _ec:
        f = ImageFont.truetype(EMOJI_FONT, 109)
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
        im = im.crop(im.getbbox())
        s = size / max(im.size)
        _ec[k] = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    return _ec[k]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = clamp(x)
    c1 = 1.9
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


def pop(t, t0, dur=0.25):
    """scale factor for a pop-in starting at t0"""
    return ease_back((t - t0) / dur)


def fade(t, t0, t1, fi=0.15, fo=0.2):
    if t < t0 or t > t1:
        return 0.0
    return clamp(min((t - t0) / fi, (t1 - t) / fo))


def paste_center(canvas, im, cx, cy, scale=1.0, alpha=1.0, angle=0.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 1.0:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im = im.copy()
        im.putalpha(a)
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def text_img(txt, fnt, fill, stroke=0, stroke_fill=(0, 0, 0), pad=10):
    l, t, r, b = fnt.getbbox(txt, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - l, pad - t), txt, font=fnt, fill=fill,
                            stroke_width=stroke, stroke_fill=stroke_fill)
    return im


def label(txt, size, fg, bg, fname="Anton", padx=34, pady=16, radius=16, tilt=0):
    """text on a rounded slab, with drop shadow"""
    t = text_img(txt, font(fname, size), fg, pad=0)
    w, h = t.width + padx * 2, t.height + pady * 2
    im = Image.new("RGBA", (w + 16, h + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 12, w + 10, h + 12), radius, fill=(0, 0, 0, 150))
    d.rounded_rectangle((0, 0, w, h), radius, fill=bg + (255,), outline=WHITE, width=5)
    im.alpha_composite(t, (padx, pady))
    if tilt:
        im = im.rotate(tilt, resample=Image.BICUBIC, expand=True)
    return im


# ------------------------------------------------------------------ assets
def load_broll(name):
    im = Image.open(f"{WD}/broll/{name}.png").convert("RGB")
    s = max(W / im.width, H / im.height) * 1.12
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    return np.asarray(im)


BROLL = {k: load_broll(k) for k in ("thermo", "egg", "bird")}
# (start, end, image, zoom from, zoom to, focus y fraction)
BROLL_TL = [
    (3.25, 4.10, "thermo", 1.00, 1.10, 0.45),
    (4.10, 4.92, "egg", 1.08, 1.00, 0.70),
    (14.15, 15.82, "bird", 1.00, 1.12, 0.62),
]


def broll_frame(name, p, z0, z1, fy):
    img = BROLL[name]
    ih, iw = img.shape[:2]
    z = z0 + (z1 - z0) * ease_out(p)
    base = min(iw / W, ih / H)
    cw, ch = int(W * base / z), int(H * base / z)
    x0 = (iw - cw) // 2
    y0 = int(clamp(fy * ih - ch / 2, 0, ih - ch))
    crop = img[y0:y0 + ch, x0:x0 + cw]
    return cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)


def zoom_frame(fr, z, cx, cy):
    """zoom into point (cx, cy) by factor z, keep frame filled"""
    if abs(z - 1.0) < 1e-3:
        return fr
    cw, ch = W / z, H / z
    x0 = clamp(cx - cw / 2, 0, W - cw)
    y0 = clamp(cy - ch / 2, 0, H - ch)
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
    return cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)


def heat_shimmer(fr, t, amp=2.5):
    dx = amp * np.sin(_yy / 23.0 + t * 9.0)
    dy = amp * 0.6 * np.sin(_xx / 31.0 + t * 7.0)
    return cv2.remap(fr, _xx + dx, _yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def warm(fr, k):
    f = fr.astype(np.float32)
    f[..., 0] *= 1 + 0.07 * k
    f[..., 1] *= 1 + 0.01 * k
    f[..., 2] *= 1 - 0.10 * k
    return np.clip(f, 0, 255).astype(np.uint8)


VIG = None


def vignette(fr, k):
    global VIG
    if VIG is None:
        r = np.sqrt(((_xx - W / 2) / (W / 2)) ** 2 + ((_yy - H * 0.42) / (H / 2)) ** 2)
        VIG = np.clip(1 - 0.75 * np.clip(r - 0.35, 0, None), 0.15, 1)[..., None]
    v = 1 - (1 - VIG) * k
    return (fr.astype(np.float32) * v).astype(np.uint8)


def light_rays(canvas, cx, cy, t, a):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    n = 14
    R = 1400
    rot = t * 25
    for i in range(n):
        ang = math.radians(rot + i * 360 / n)
        da = math.radians(360 / n / 3.2)
        pts = [(cx, cy),
               (cx + R * math.cos(ang - da), cy + R * math.sin(ang - da)),
               (cx + R * math.cos(ang + da), cy + R * math.sin(ang + da))]
        d.polygon(pts, fill=(255, 240, 170, int(50 * a)))
    for rr, al in ((260, 60), (170, 80), (100, 90)):
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(255, 250, 220, int(al * a)))
    canvas.alpha_composite(im)


# ------------------------------------------------------------------ news package
TICKER = ("AMARAN CUACA PANAS 36°C   •   BURUNG MULA BERATUR DEPAN AIRCOND   •   "
          "KAWASAN PALING TERJEJAS: KETIAK   •   PIHAK BERKUASA: PAKAI DEODORAN SEBELUM KELUAR RUMAH   •   ")
TICK_IMG = text_img(TICKER * 3, font("Inter", 34), WHITE, pad=0)


def news_package(c, t):
    d = ImageDraw.Draw(c)
    # LIVE badge, top-left
    d.rounded_rectangle((40, 150, 190, 212), 10, fill=RED + (255,))
    if int(t * 2) % 2 == 0:
        d.ellipse((58, 168, 84, 194), fill=WHITE)
    d.text((96, 158), "LIVE", font=font("Anton", 40), fill=WHITE)
    d.rounded_rectangle((198, 150, 520, 212), 10, fill=NAVY + (230,))
    d.text((216, 160), "BERITA PANAS TV", font=font("Anton", 36), fill=YEL)
    # ticker just above the burned-in subtitles
    y0 = 1655
    d.rectangle((0, y0, W, y0 + 62), fill=(10, 10, 10, 215))
    d.rectangle((0, y0, 230, y0 + 62), fill=RED + (255,))
    d.text((18, y0 + 8), "TERKINI", font=font("Anton", 40), fill=WHITE)
    off = int((t * 190) % (TICK_IMG.width / 3))
    strip = TICK_IMG.crop((off, 0, off + W - 250, TICK_IMG.height))
    c.alpha_composite(strip, (248, y0 + (62 - TICK_IMG.height) // 2))


def name_strap(c, t, t0, t1, name, role, color):
    a = fade(t, t0, t1, 0.01, 0.25)
    if a <= 0:
        return
    slide = ease_out((t - t0) / 0.35)
    x = int(-760 + 800 * slide)
    im = Image.new("RGBA", (760, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 740, 92), fill=color + (255,))
    d.rectangle((0, 92, 620, 160), fill=WHITE + (255,))
    d.text((28, 6), name, font=font("Anton", 66), fill=WHITE)
    d.text((28, 102), role, font=font("Inter", 36), fill=NAVY)
    if a < 1:
        im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    c.alpha_composite(im, (x, 1440))


# ------------------------------------------------------------------ captions / gags
def big_caption(c, t, t0, t1, txt, y, fg=WHITE, bg=RED, size=92, tilt=-3, em=None, fo=0.15):
    if not (t0 <= t <= t1):
        return
    s = pop(t, t0)
    a = fade(t, t0, t1, 0.05, fo)
    im = label(txt, size, fg, bg, tilt=tilt)
    paste_center(c, im, W / 2, y, s, a)
    if em:
        e = emoji(em, 150)
        bob = 10 * math.sin(TAU * 8)
        paste_center(c, e, W / 2 + im.width / 2 - 20, y - im.height / 2 + bob, s, a, angle=12)


def stamp(c, t, t0, t1, lines, cx, cy, color=RED, angle=-14, fo=0.2):
    if not (t0 <= t <= t1):
        return
    p = clamp((t - t0) / 0.18)
    s = 2.2 - 1.2 * ease_out(p)
    a = fade(t, t0, t1, 0.08, fo)
    w, h = 640, 120 + 110 * (len(lines) - 1)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, w - 6, h - 6), 18, outline=color + (255,), width=12)
    for i, ln in enumerate(lines):
        f = font("Anton", 92 if i == 0 else 60)
        d.text((w / 2, 70 + i * 100), ln, font=f, fill=color + (255,), anchor="mm")
    im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    paste_center(c, im, cx, cy, s, a)


def armpit_callout(c, t, t0, t1):
    """red circle + arrow on the raised armpit, stink lines and flies"""
    if not (t0 <= t <= t1):
        return
    cx, cy = 300, 990
    p = clamp((t - t0) / 0.35)
    d = ImageDraw.Draw(c)
    r = 135
    # hand-drawn circle that draws itself
    end = -90 + 360 * ease_out(p)
    for k in range(3):
        d.arc((cx - r - k * 3, cy - r * 0.9 - k * 2, cx + r + k * 3, cy + r * 0.9 + k * 2),
              -90, end, fill=RED + (255,), width=10)
    if p >= 1:
        # arrow from the right
        ax, ay = 640, 700
        d.line((ax, ay, cx + 120, cy - 90), fill=RED + (255,), width=16)
        d.polygon([(cx + 100, cy - 70), (cx + 175, cy - 85), (cx + 135, cy - 140)], fill=RED + (255,))
    # stink waves
    for i in range(3):
        ph = (TAU * 1.3 + i / 3) % 1
        yy = cy - 40 - ph * 260
        xx = cx + 40 + 30 * math.sin(ph * 9 + i)
        al = int(230 * (1 - ph))
        pts = [(xx + 18 * math.sin(k / 3 + TAU * 6 + i), yy - k * 9) for k in range(14)]
        d.line(pts, fill=(110, 200, 40, al), width=12, joint="curve")
    # flies orbiting
    fly = emoji("\U0001FAB0", 70)
    for i in range(3):
        ang = TAU * (5 + i) + i * 2.1
        paste_center(c, fly, cx + 40 + 190 * math.cos(ang), cy - 60 + 120 * math.sin(ang * 1.3), 1.0, 1.0)


def sweat_drops(c, t, t0, t1, seed):
    if not (t0 <= t <= t1):
        return
    rng = np.random.default_rng(seed)
    drop = emoji("\U0001F4A6", 80)
    for i in range(5):
        st = t0 + rng.uniform(0, 1.2)
        x = rng.uniform(320, 780)
        ph = ((t - st) / 1.4) % 1 if t >= st else None
        if ph is None:
            continue
        y = 420 + ph * 520
        paste_center(c, drop, x, y, 0.8 + 0.3 * rng.random(), 1 - ph)


def sparkles(c, t, t0, t1, cx, cy, fo=0.2):
    if not (t0 <= t <= t1):
        return
    sp = emoji("\u2728", 90)
    for i in range(7):
        ang = i * 0.9 + TAU * 1.5
        rad = 230 + 40 * math.sin(TAU * 4 + i)
        tw = 0.6 + 0.5 * abs(math.sin(TAU * 6 + i * 1.7))
        paste_center(c, sp, cx + rad * math.cos(ang), cy + rad * math.sin(ang), tw, fade(t, t0, t1, 0.15, fo))


def sun_corner(c, t, t0, t1):
    if not (t0 <= t <= t1):
        return
    s = pop(t, t0, 0.3)
    e = emoji("\U0001F31E", 210)
    paste_center(c, e, 900, 330, s * (1 + 0.05 * math.sin(TAU * 6)), fade(t, t0, t1), angle=(TAU * 40) % 360)


BOTTLE_KF = [(31.30, 920, 960), (31.55, 720, 760), (31.80, 660, 780), (32.05, 660, 840),
             (32.30, 680, 840), (32.55, 600, 840), (32.80, 600, 840)]


def bottle_pos(t):
    """hand-tracked position of the product the reporter holds up"""
    xs = [k[0] for k in BOTTLE_KF]
    return float(np.interp(t, xs, [k[1] for k in BOTTLE_KF])), float(np.interp(t, xs, [k[2] for k in BOTTLE_KF]))


BIRD_HEAD = (640, 980)     # bird's head on screen during the bird B-roll
BIRD_HIT = 15.38           # "aircond" is said here


def frost(fr, k):
    f = fr.astype(np.float32)
    f[..., 0] *= 1 - 0.18 * k
    f[..., 1] *= 1 - 0.03 * k
    f[..., 2] = f[..., 2] * (1 + 0.10 * k) + 25 * k
    return np.clip(f, 0, 255).astype(np.uint8)


def cold_air(c, t, k):
    """icy streams pouring from the aircond vent onto the bird, with snowflakes"""
    if k <= 0:
        return
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(9):
        x0 = 90 + i * 110
        ph = (TAU * 1.6 + i * 0.37) % 1
        pts = []
        for j in range(24):
            y = 470 + j * 40
            if y > 470 + ph * 1100:
                break
            pts.append((x0 + 40 * math.sin(j / 3.0 + TAU * 5 + i) + (BIRD_HEAD[0] - x0) * j / 60, y))
        if len(pts) > 1:
            d.line(pts, fill=(200, 235, 255, int(150 * k * (1 - ph * 0.6))), width=10, joint="curve")
    c.alpha_composite(im)
    flake = emoji("\u2744\uFE0F", 60)
    rng = np.random.default_rng(9)
    for i in range(12):
        x, sp, off = rng.uniform(40, 1040), rng.uniform(0.5, 0.9), rng.uniform(0, 1)
        y = 450 + ((TAU * sp + off) % 1) * 1300
        paste_center(c, flake, x + 30 * math.sin(TAU * 3 + i), y, 0.6 + 0.5 * rng.random(), k, angle=(TAU * 90 + i * 30) % 360)


# ------------------------------------------------------------------ main frame
def punch(t):
    """short zoom punch at every scene cut"""
    for cpt in CUTS[1:-1]:
        if 0 <= t - cpt < 0.25:
            return 1.10 - 0.10 * ease_out((t - cpt) / 0.25)
    return 1.0


def compose(fr, t, tau=None, look=None):
    global TAU
    TAU = t if tau is None else tau
    sc, s0 = scene_at(min(t, SRC_DUR - 0.01))
    # ---- camera moves
    z, zc = punch(t), (W / 2, H * 0.4)
    if 19.15 <= t < 22.55:          # slow dramatic push-in on Janna's face
        z = 1.0 + 0.32 * ease_out((t - 19.15) / 3.2)
        zc = (W / 2, 640)
    if 22.55 <= t < 23.5:           # snap out as the arm goes up
        z = 1.0
    if 24.58 <= t < 25.3:           # deadpan reaction zoom on Alia
        z = 1.22
        zc = (W / 2, 560)
    if t >= SRC_DUR:
        z = 1.0 + 0.04 * (t - SRC_DUR)
    fr = zoom_frame(fr, z, *zc)
    # ---- shake on the armpit reveal
    if 23.55 <= t < 23.95:
        k = (23.95 - t) / 0.4
        dx, dy = int(18 * k * math.sin(t * 90)), int(14 * k * math.cos(t * 77))
        fr = np.roll(np.roll(fr, dx, 1), dy, 0)
    # ---- heat look for the field reporter
    if sc == "B" and t < SRC_DUR:
        fr = warm(fr, 1.0)
        fr = heat_shimmer(fr, TAU)
    if 19.6 <= t < 22.55:
        fr = vignette(fr, clamp((t - 19.6) / 1.5) * 0.9)
    # ---- B-roll inserts
    for b0, b1, name, z0, z1, fy in BROLL_TL:
        if b0 <= t < b1:
            fr = broll_frame(name, (t - b0) / (b1 - b0), z0, z1, fy)
    if BIRD_HIT <= t < 15.82:          # snap zoom onto the bird as "aircond" lands
        q = ease_out((t - BIRD_HIT) / 0.15)
        fr = zoom_frame(fr, 1.0 + 0.35 * q, *BIRD_HEAD)
        if t < BIRD_HIT + 0.3:
            k = (BIRD_HIT + 0.3 - t) / 0.3
            fr = np.roll(np.roll(fr, int(16 * k * math.sin(TAU * 90)), 1), int(12 * k * math.cos(TAU * 77)), 0)
        fr = frost(fr, q)
    if look:
        fr = look(fr)
    # ---- white flash on cuts to/from the field
    for cpt in (9.84, 32.80):
        if 0 <= t - cpt < 0.12:
            k = 1 - (t - cpt) / 0.12
            fr = (fr.astype(np.float32) * (1 - k) + 255 * k).astype(np.uint8)

    c = Image.fromarray(fr).convert("RGBA")

    # ---- overlays
    if t < SRC_DUR:
        news_package(c, TAU)
    name_strap(c, t, 0.3, 4.4, "ALIA", "Pembaca Berita • Studio", NAVY)
    name_strap(c, t, 10.0, 14.0, "JANNA", "Wartawan Lapangan • LIVE 36°C", RED)

    sun_corner(c, t, 2.4, 3.25)
    big_caption(c, t, 2.45, 3.25, "PANAS TERIK!", 560, em="\U0001F975")
    big_caption(c, t, 3.30, 4.10, "36°C", 520, fg=YEL, bg=RED, size=200, tilt=-5, em="\U0001F525")
    big_caption(c, t, 4.15, 4.92, "TELUR PUN MASAK SENDIRI", 420, fg=NAVY, bg=YEL, size=70, em="\U0001F373")
    big_caption(c, t, 5.0, 7.0, "JOM KE LOKASI", 420, fg=WHITE, bg=NAVY, size=70, tilt=2, em="\U0001F3C3")

    sweat_drops(c, t, 12.4, 14.15, 3)
    big_caption(c, t, 13.3, 14.15, "SANGAT PANAS", 330, em="\U0001F975")
    if 14.15 <= t < 15.82:
        cold_air(c, t, clamp((t - 14.3) / 0.5) * (0.6 if t < BIRD_HIT else 1.0))
    big_caption(c, t, 14.25, BIRD_HIT, "BURUNG PUN CARI AIRCOND", 360, fg=NAVY, bg=YEL, size=66, em="\U0001F426", fo=0.02)
    big_caption(c, t, BIRD_HIT, 15.82, "AIRCOND!!", 360, fg=WHITE, bg=(30, 120, 220), size=130, tilt=-4,
                em="\U0001F976", fo=0.02)

    big_caption(c, t, 17.0, 19.05, "KAWASAN PALING TERJEJAS?", 330, fg=WHITE, bg=RED, size=66, tilt=-2, em="\u26A0\uFE0F", fo=0.02)
    if 20.4 <= t < 22.55:
        a = fade(t, 20.4, 22.55, 0.3, 0.05)
        im = text_img("...", font("Anton", 160), WHITE, stroke=6)
        paste_center(c, im, W / 2, 330, 1.0, a)

    armpit_callout(c, t, 23.50, 24.57)
    stamp(c, t, 23.60, 24.57, ["ZON BENCANA", "TAHAP: KRITIKAL"], 700, 560, fo=0.02)
    big_caption(c, t, 23.65, 24.57, "KETIAK SAYA", 1250, fg=YEL, bg=RED, size=110, tilt=3, em="\U0001F62D", fo=0.02)

    if 24.6 <= t < 25.6:
        paste_center(c, emoji("\U0001F610", 170), 860, 380, pop(t, 24.6), fade(t, 24.6, 25.6))
    big_caption(c, t, 25.7, 28.46, "LANGKAH KESELAMATAN?", 330, fg=WHITE, bg=NAVY, size=72, em="\U0001F6E1\uFE0F", fo=0.02)

    stamp(c, t, 29.45, 31.25, ["NASIHAT RASMI", "PIHAK BERKUASA"], 540, 330, color=(20, 90, 200), angle=8)
    if 31.63 <= t < 32.80:
        bx, by = bottle_pos(t)
        light_rays(c, bx, by, TAU, fade(t, 31.63, 32.80, 0.2, 0.03))
        sparkles(c, t, 31.63, 32.80, bx, by, fo=0.03)
        big_caption(c, t, 31.66, 32.80, "PENYELAMAT KETIAK", 300, fg=NAVY, bg=YEL, size=80, tilt=-3, em="\u2728", fo=0.03)

    big_caption(c, t, 36.55, 37.9, "JAGA DIRI", 420, fg=WHITE, bg=NAVY, size=100, tilt=-3, em="\U0001F64F")
    big_caption(c, t, 37.95, SRC_DUR, "JAGA KETIAK!", 420, fg=YEL, bg=RED, size=120, tilt=3, em="\U0001F60E")

    if t >= SRC_DUR:   # end card on the freeze frame
        k = ease_out((t - SRC_DUR) / 0.3)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, int(120 * k)))
        c.alpha_composite(ov)
        big_caption(c, t, SRC_DUR, DUR, "JAGA KETIAK!", 420, fg=YEL, bg=RED, size=120, tilt=3, em="\U0001F60E")
        big_caption(c, t, SRC_DUR + 0.35, DUR, "SEKIAN LAPORAN CUACA", 1000, fg=WHITE, bg=NAVY, size=72, tilt=-2)
        big_caption(c, t, SRC_DUR + 0.8, DUR, "TAG KAWAN KETIAK BASAH", 1180, fg=NAVY, bg=YEL, size=64, tilt=2,
                    em="\U0001F923")
    return np.asarray(c.convert("RGB"))


# ------------------------------------------------------------------ dramatic freeze-frames
# Inserted beats so each punchline gets room to land. Source audio is split at
# `split` (chosen on silent gaps) and silence is inserted while the picture
# holds on the source frame at `frame_t` with an extra look/overlay.
class Hold:
    def __init__(self, split, dur, frame_t, kind):
        self.split, self.dur, self.frame_t, self.kind = split, dur, frame_t, kind
        self.out = 0.0    # output start time, filled by layout()
        self.frame = None


HOLDS = [
    Hold(9.84, 0.90, 9.80, "signal"),       # connecting to the field reporter
    Hold(15.82, 1.10, 15.79, "bird"),       # bird basks in the cold air
    Hold(22.20, 1.20, 22.18, "drumroll"),   # "...kawasan paling terjejas ialah..." (no drum)
    Hold(24.57, 1.30, 24.50, "laugh"),      # after "ketiak saya"
    Hold(24.57, 1.60, 24.66, "crickets"),   # anchor's deadpan: "Haa...?" then krik krik
]


def layout():
    added = 0.0
    for h in HOLDS:
        h.out = h.split + added
        added += h.dur
    return added


ADDED = layout()
TOTAL = DUR + ADDED
N = int(TOTAL * FPS)


def O(t_src):
    """source time -> output time (events at a split land after its holds)"""
    return t_src + sum(h.dur for h in HOLDS if h.split <= t_src)


def at_output(T):
    """output time -> (source time, active hold, hold progress)"""
    prev, cur = 0.0, 0.0
    for h in HOLDS:
        seg = h.split - prev
        if T < cur + seg:
            return prev + (T - cur), None, 0.0
        cur += seg
        if T < cur + h.dur:
            return h.frame_t, h, (T - cur) / h.dur
        cur += h.dur
        prev = h.split
    return prev + (T - cur), None, 0.0


def desat(fr, k):
    g = cv2.cvtColor(fr, cv2.COLOR_RGB2GRAY)[..., None].astype(np.float32)
    return np.clip(fr.astype(np.float32) * (1 - k) + g * k, 0, 255).astype(np.uint8)


def contrast(fr, k):
    return np.clip((fr.astype(np.float32) - 128) * k + 128, 0, 255).astype(np.uint8)


_RNG = np.random.default_rng(11)


def tv_static(fr, k):
    small = _RNG.integers(0, 255, (H // 4, W // 4), dtype=np.uint8)
    n = cv2.resize(small, (W, H), interpolation=cv2.INTER_NEAREST)[..., None].repeat(3, 2)
    out = fr.copy()
    sh = int(30 * k)                                  # RGB split
    out[..., 0] = np.roll(fr[..., 0], sh, 1)
    out[..., 2] = np.roll(fr[..., 2], -sh, 1)
    for _ in range(int(6 * k)):                       # tearing bands
        y = int(_RNG.integers(0, H - 80))
        hgt = int(_RNG.integers(10, 80))
        out[y:y + hgt] = np.roll(out[y:y + hgt], int(_RNG.integers(-120, 120)), 1)
    return (out.astype(np.float32) * (1 - k) + n.astype(np.float32) * k).astype(np.uint8)


def typewriter(c, txt, p, y, size=76, fg=WHITE, bg=(0, 0, 0)):
    n = int(len(txt) * clamp(p))
    if n <= 0:
        return
    im = label(txt[:n], size, fg, bg, tilt=0)
    paste_center(c, im, W / 2, y)


def hold_frame(h, T, p):
    tau = T
    z0 = lambda zc, zmax, k=0.0, ct=1.0: (lambda fr: contrast(desat(zoom_frame(fr, 1 + (zmax - 1) * ease_out(p), *zc), k), ct))
    look = None
    if h.kind == "signal":
        look = lambda fr: tv_static(fr, clamp(p / 0.25) if p < 0.85 else clamp((1 - p) / 0.15))
    elif h.kind == "bird":
        look = z0(BIRD_HEAD, 1.10)
    elif h.kind == "suspense":
        look = z0((W / 2, 560), 1.28, 0.55)
    elif h.kind in ("drumroll", "drumroll2"):
        zc = (W / 2, 640) if h.kind == "drumroll" else bottle_pos(31.60)
        look = lambda fr: vignette(z0(zc, 1.18, 1.0, 1.25)(fr), 0.9)
    elif h.kind == "crickets":
        look = lambda fr: desat(fr, 0.35)
    elif h.kind == "think":
        look = z0((W / 2, 560), 1.2, 0.3)
    fr = compose(h.frame.copy(), h.frame_t, tau, look)
    c = Image.fromarray(fr).convert("RGBA")
    if h.kind == "signal":
        if 0.15 < p < 0.9:
            a = fade(p, 0.15, 0.9, 0.08, 0.08)
            card = label("MENYAMBUNG KE LOKASI" + "." * (1 + int(tau * 4) % 3), 70, WHITE, NAVY)
            paste_center(c, card, W / 2, 820, 1.0, a)
            paste_center(c, emoji("\U0001F4E1", 170), W / 2, 640, 1 + 0.08 * math.sin(tau * 12), a)
            d = ImageDraw.Draw(c)                    # loading bar
            d.rounded_rectangle((240, 930, 840, 970), 20, outline=WHITE, width=5)
            d.rounded_rectangle((248, 938, 248 + int(584 * clamp((p - 0.15) / 0.7)), 962), 14, fill=YEL)
    elif h.kind == "bird":
        big_caption(c, p, 0.12, 1.0, "AHHH... SEJUKNYA", 1350, fg=NAVY, bg=WHITE, size=80, tilt=3, em="\U0001F60C")
    elif h.kind == "suspense":
        big_caption(c, p, 0.25, 1.0, "JANNA...?", 1250, fg=YEL, bg=RED, size=100, tilt=2, em="\U0001F3A4")
    elif h.kind == "drumroll":
        typewriter(c, "KAWASAN PALING TERJEJAS IALAH...", p / 0.6, 1250, 64)
    elif h.kind == "laugh":
        rain = emoji("\U0001F602", 110)
        rng = np.random.default_rng(5)
        for i in range(10):
            x, st, sp = rng.uniform(80, 1000), rng.uniform(0, 0.5), rng.uniform(0.9, 1.4)
            y = -100 + (p - st) * sp * 2200
            if p > st:
                paste_center(c, rain, x, y, 1.0, 1.0, angle=(tau * 200 + i * 40) % 360)
    elif h.kind == "crickets":
        if p < 0.42:
            big_caption(c, p, 0.0, 0.42, "HAA...?", 1250, fg=YEL, bg=RED, size=110, tilt=-3, em="\U0001F633", fo=0.05)
        else:
            typewriter(c, "krik... krik...", (p - 0.42) / 0.3, 1250, 80, fg=WHITE, bg=(30, 30, 30))
            cr = emoji("\U0001F997", 120)
            paste_center(c, cr, 200 + 600 * (p - 0.42) / 0.58, 1420 + 20 * math.sin(tau * 20), 1.0)
    elif h.kind == "think":
        big_caption(c, p, 0.1, 1.0, "HMMM...", 1250, fg=NAVY, bg=YEL, size=100, tilt=-2, em="\U0001F914")
    elif h.kind == "drumroll2":
        typewriter(c, "PENYELAMAT KITA IALAH...", p / 0.6, 1250, 72)
        if p > 0.6:
            paste_center(c, emoji("\U0001F941", 160), W / 2, 1420, 1 + 0.15 * abs(math.sin(tau * 30)))
    elif h.kind == "glow":
        big_caption(c, p, 0.1, 1.0, "WAJIB ADA!", 1250, fg=WHITE, bg=(20, 150, 60), size=110, tilt=3, em="\u2705")
    return np.asarray(c.convert("RGB"))


def hold_out(kind):
    return next(h.out for h in HOLDS if h.kind == kind)


# ------------------------------------------------------------------ sound design
# (file, OUTPUT time, volume, trim start, trim length or None)
def sfx_list():
    return [
        ("jingle", 0.00, 0.30, 0.0, 6.0),
        ("pop", O(2.40), 0.9, 0.0, 0.3),
        ("boom", O(3.25), 0.9, 0.0, 1.8),
        ("sizzle", O(4.10), 0.9, 0.0, 1.2),
        # -- connecting to location
        ("whoosh", O(9.40), 0.8, 0.0, 1.5),
        ("static", hold_out("signal"), 0.9, 0.0, None),
        ("static", hold_out("signal") + 0.55, 0.7, 0.0, None),
        ("ding", hold_out("signal") + 0.75, 0.5, 0.0, 0.3),
        ("pop", O(13.25), 0.8, 0.0, 0.3),
        ("sizzle", O(13.30), 0.6, 0.0, 0.9),
        ("bird", O(14.15), 0.8, 0.0, 1.6),
        ("acblow", O(14.15), 4.0, 10.0, 1.7 + 1.10),
        ("orchhit", O(BIRD_HIT), 0.9, 0.9, 2.2),
        ("bird", hold_out("bird") + 0.3, 0.6, 2.18, 0.5),
        # -- bird gag lands
        ("whoosh", O(15.82) - 0.45, 0.5, 0.0, 1.5),
        ("pop", O(16.95), 0.8, 0.0, 0.3),
        # -- anchor's question hangs
        # -- suspense stinger rings through the pause before "ketiak saya"
        ("dundun", O(21.25), 0.8, 0.0, 2.3),
        ("scratch", O(22.55), 1.0, 0.0, None),
        ("boom", O(23.50), 1.0, 0.0, 1.8),
        ("stamp", O(23.62), 1.0, 0.0, None),
        ("fly", O(23.60), 0.7, 0.0, 1.0),
        ("fail", O(23.95), 0.65, 0.0, 2.2),
        ("fly", hold_out("laugh"), 0.6, 1.0, 1.4),
        ("toink", hold_out("laugh") + 0.1, 1.0, 0.0, None),
        # -- deadpan anchor
        ("boom", hold_out("crickets"), 0.35, 0.0, 0.8),
        ("haa_f", hold_out("crickets") + 0.02, 1.6, 3.75, 0.95),
        ("crickets", hold_out("crickets") + 0.68, 2.5, 3.0, 0.95),
        ("whoosh", O(24.58) - 0.45, 0.35, 0.0, 1.5),
        ("pop", O(25.65), 0.7, 0.0, 0.3),
        # -- hmm
        ("whoosh", O(28.46) - 0.45, 0.5, 0.0, 1.5),
        ("stamp", O(29.47), 1.0, 0.0, None),
        # -- the heavenly reveal
        ("choir", O(31.63) - 0.45, 0.6, 0.0, 2.6),
        ("sparkle", O(31.63), 0.7, 0.0, 2.0),
        ("whoosh", O(32.80) - 0.45, 0.6, 0.0, 1.5),
        ("pop", O(36.50), 0.8, 0.0, 0.3),
        ("ding", O(37.90), 0.8, 0.0, 1.2),
        ("toink", O(38.85), 1.0, 0.0, None),
    ]


def voice_track(path):
    """source audio with silence inserted at every hold"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{WD}/src.mp4", "-vn", "-ac", "2", "-ar", "48000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).reshape(-1, 2)
    parts, prev = [], 0
    for h in HOLDS:
        i = int(h.split * 48000)
        seg = a[prev:i].astype(np.float32)
        if len(seg) > 240:                       # 5 ms fade-out at the split
            seg[-240:] *= np.linspace(1, 0, 240)[:, None]
        parts += [seg, np.zeros((int(h.dur * 48000), 2), np.float32)]
        prev = i
    parts.append(a[prev:].astype(np.float32))
    out = np.concatenate(parts)
    out = np.concatenate([out, np.zeros((int(TOTAL * 48000) - len(out), 2), np.float32)])[:int(TOTAL * 48000)]
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(out.astype(np.int16).tobytes())


def mix_audio(path):
    voice_track(f"{WD}/voice.wav")
    ins = ["-i", f"{WD}/voice.wav"]
    parts = ["[0:a]anull[a0]"]
    labels = ["[a0]"]
    for i, (f, st, vol, ss, ln) in enumerate(sfx_list(), 1):
        ins += ["-i", f"{WD}/sfx/{f}.mp3"]
        tr = f"atrim={ss}:{ss + ln}," if ln else ""
        fo = f"afade=t=out:st={max(0, (ln or 9) - 0.3)}:d=0.3," if ln else ""
        ms = max(0, int(st * 1000))
        parts.append(f"[{i}:a]{tr}asetpts=PTS-STARTPTS,{fo}volume={vol},"
                     f"aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[s{i}]")
        labels.append(f"[s{i}]")
    parts.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first,"
                 f"alimiter=limit=0.95[aout]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(parts),
                    "-map", "[aout]", "-c:a", "pcm_s16le", path], check=True)


def grab(t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", f"{WD}/src.mp4", "-frames:v", "1",
                          "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3)


def render_frame(T, reader):
    t, h, p = at_output(T)
    if h is not None:
        return hold_frame(h, T, p)
    return compose(reader(t).copy(), t, T)


def main():
    mix_audio(f"{WD}/mix.wav")
    for h in HOLDS:
        h.frame = grab(h.frame_t)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"{WD}/src.mp4", "-vf", f"fps={FPS},scale={W}:{H}",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", f"{WD}/mix.wav",
                            "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                            "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    state = {"idx": -1, "frame": None}

    def reader(t):
        want = int(round(t * FPS))
        while state["idx"] < want:
            buf = dec.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            state["frame"] = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            state["idx"] += 1
        return state["frame"]

    for i in range(N):
        enc.stdin.write(render_frame(i / FPS, reader).tobytes())
        if i % 150 == 0:
            print(f"frame {i}/{N}", file=sys.stderr)
    enc.stdin.close()
    enc.wait()
    dec.kill()


if __name__ == "__main__":
    main()
