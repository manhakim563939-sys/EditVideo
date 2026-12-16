"""Testimoni Aimi Curtain — re-edit with animated sales graphs (1080x1920@30).

A-roll (Kak Aimi talking) alternates with emerald/gold data pages built from the sales infographic
(Ogos-Nov 2026). A repeated line in the source (src 26.90-30.55 s) is cut. Ends with a 2 s card.

Usage: python3 aimi_testi_render.py <testi.mp4> <out_video.mp4|prefix.jpg> [t ...]
"""
import json
import os
import math
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1080, 1920, 30
CUT0, CUT1 = 26.90, 30.55
SRC_DUR = 62.64
BODY = SRC_DUR - (CUT1 - CUT0)
OUTRO = 5.0          # extra 5 s: tail of the Aimi Curtain ad (b1) before the end card
END = 2.2
DUR = BODY + OUTRO + END
N = int(DUR * FPS)


def src_t(t):
    return t if t < CUT0 else t + (CUT1 - CUT0)


def out_t(s):
    return s if s < CUT0 else s - (CUT1 - CUT0)


# ---------------------------------------------------------------- style
EM = (14, 61, 45)
EM2 = (22, 92, 66)
EM3 = (61, 122, 98)
GOLD = (232, 200, 115)
GOLD2 = (184, 138, 52)
CREAM = (244, 238, 222)
WHITE = (255, 255, 255)
RED = (214, 72, 60)
INK = (16, 30, 24)
FD = "/usr/share/fonts/opentype/inter/"


def F(name, size):
    return ImageFont.truetype(name, size)


def INTER(s, w="Bold"):
    return F(FD + f"Inter-{w}.otf", s)


ANTON = lambda s: F("assets/fonts/Anton.woff", s)
SERIF = lambda s: F("assets/fonts/Playfair.woff", s)
SERIFI = lambda s: F("assets/fonts/PlayfairIt.woff", s)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = clamp(x)
    c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def paste(c, s, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    if scale != 1.0:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.LANCZOS)
    if rot:
        s = s.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1:
        a = s.getchannel("A").point(lambda v: int(v * alpha))
        s = s.copy()
        s.putalpha(a)
    c.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height / 2)))


def pop(c, s, t, t0, cx, cy, rot=0.0, dur=0.3):
    if t >= t0:
        paste(c, s, cx, cy, scale=ease_back((t - t0) / dur), rot=rot)


def text_img(txt, f, fill, stroke=0, sfill=None):
    b = f.getbbox(txt, stroke_width=stroke)
    im = Image.new("RGBA", (b[2] - b[0] + 8, b[3] - b[1] + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    return im


def gold_text(txt, f):
    m = text_img(txt, f, WHITE).getchannel("A")
    g = np.linspace(0, 1, m.height)[:, None]
    top, bot = np.array(GOLD + (255,)), np.array(GOLD2 + (255,))
    arr = (top * (1 - g[..., None]) + bot * g[..., None]).repeat(m.width, 1).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    im.putalpha(m)
    return im


def card(w, h, fill=(255, 255, 255, 18), outline=(232, 200, 115, 90), r=28):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=fill, outline=outline, width=2)
    return im


def label(txt, f, fg, bg, padx=26, pady=14, r=14):
    t = text_img(txt, f, fg)
    im = Image.new("RGBA", (t.width + 2 * padx, t.height + 2 * pady), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=bg)
    im.alpha_composite(t, (padx, pady))
    return im


def page_bg():
    y = np.linspace(0, 1, H)[:, None, None]
    x = np.linspace(-1, 1, W)[None, :, None]
    top, bot = np.array(EM2), np.array((8, 38, 28))
    rgb = top * (1 - y) + bot * y
    rgb = rgb * (1 - 0.25 * (x ** 2)) + np.zeros((1, W, 1))
    rng = np.random.default_rng(3)
    rgb = rgb + rng.normal(0, 3, (H, W, 1))
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")


BGP = page_bg()
LOGO = Image.open("assets/aimi_logo.png").convert("RGBA")
_m = Image.new("L", LOGO.size, 0)
ImageDraw.Draw(_m).ellipse((2, 2, LOGO.width - 3, LOGO.height - 3), fill=255)
LOGO.putalpha(_m)


def running_head(c, left, right):
    d = ImageDraw.Draw(c)
    f = INTER(26, "SemiBold")
    c.alpha_composite(LOGO.resize((74, 74), Image.LANCZOS), (60, 70))
    d.text((150, 80), left, font=f, fill=CREAM)
    d.text((150, 114), "Prestasi jualan · Ogos – Nov 2026", font=INTER(22, "Medium"), fill=GOLD)
    d.text((W - 60 - f.getlength(right), 96), right, font=f, fill=GOLD)
    d.line((60, 168, W - 60, 168), fill=(232, 200, 115, 120), width=2)


# ---------------------------------------------------------------- data (from the Aimi Curtain sales infographic)
MONTHS = [("Ogos", 4887), ("September", 24651), ("Oktober", 25779), ("November", 49000)]


def page_path(c, t, t0, t_straight):
    """Before: a wobbly path. After: a straight gold arrow."""
    running_head(c, "AIMI CURTAIN", "SEBELUM · SELEPAS")
    d = ImageDraw.Draw(c)
    d.text((80, 250), "Sebelum ni", font=SERIFI(70), fill=CREAM)
    c.alpha_composite(text_img("JALAN BERLENGKUK", ANTON(120), WHITE), (74, 340))
    p = ease_out((t - t0 - 0.2) / 1.4)
    pts = []
    for i in range(int(200 * p) + 1):
        u = i / 200
        x = 110 + u * 860
        y = 760 + 120 * math.sin(u * 14) * (1 - 0.3 * u) + 60 * math.sin(u * 31)
        pts.append((x, y))
    if len(pts) > 1:
        d.line(pts, fill=(200, 205, 200), width=10, joint="curve")
    if t > t_straight:
        q = ease_out((t - t_straight) / 0.7)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        x1 = 110 + 820 * q
        dl.line((110, 1180, x1, 1180), fill=GOLD + (255,), width=22)
        if q > 0.95:
            dl.polygon([(x1 + 50, 1180), (x1 - 10, 1135), (x1 - 10, 1225)], fill=GOLD + (255,))
        c.alpha_composite(lay)
        if t > t_straight + 0.3:
            paste(c, text_img("Selepas: track yang betul", SERIFI(64), GOLD), W / 2, 1300,
                  alpha=ease_out((t - t_straight - 0.3) / 0.4))


def page_bars(c, t, t0, t_badge):
    running_head(c, "AIMI CURTAIN", "JUALAN BULANAN (RM)")
    d = ImageDraw.Draw(c)
    d.text((80, 240), "Jualan November 2026", font=INTER(40, "SemiBold"), fill=GOLD)
    k = ease_out((t - t0 - 0.2) / 1.6)
    v = int(49000 * k)
    paste(c, gold_text(f"RM{v:,}", SERIF(170)), W / 2 - 40, 410)
    base, top = 1340, 640
    bw, gap, x0 = 200, 40, 80
    mx = 49000
    for i, (m, val) in enumerate(MONTHS):
        u = ease_out((t - t0 - 0.3 - i * 0.22) / 0.8)
        h = (base - top) * val / mx * u
        x = x0 + i * (bw + gap)
        if i == 3:
            g = Image.new("RGBA", (bw, max(1, int(h))), (0, 0, 0, 0))
            arr = np.zeros((g.height, bw, 4), np.uint8)
            yy = np.linspace(0, 1, g.height)[:, None]
            arr[..., :3] = (np.array((243, 213, 138)) * (1 - yy) + np.array(GOLD2) * yy)[:, None, :].astype(np.uint8)
            arr[..., 3] = 255
            g = Image.fromarray(arr, "RGBA")
            c.alpha_composite(g, (x, int(base - h)))
        else:
            d.rounded_rectangle((x, base - h, x + bw, base), 10, fill=EM3)
        if u > 0.2:
            s = f"{int(val * u):,}"
            fv = INTER(40, "Bold")
            d.text((x + bw / 2 - fv.getlength(s) / 2, base - h - 58), s, font=fv, fill=GOLD if i == 3 else CREAM)
        fm = INTER(34, "SemiBold")
        d.text((x + bw / 2 - fm.getlength(m) / 2, base + 22), m, font=fm, fill=GOLD if i == 3 else CREAM)
    d.line((x0, base, x0 + 4 * bw + 3 * gap, base), fill=(232, 200, 115), width=3)
    if t > t_badge:
        pop(c, label("▲ 90% berbanding Oktober", INTER(42, "Bold"), INK, GOLD, r=40), t, t_badge, W / 2, 1500)
    if t > t_badge + 0.6:
        paste(c, text_img("Purata setiap pelanggan RM3,267 (+39%)", INTER(34, "Medium"), CREAM), W / 2, 1590,
              alpha=ease_out((t - t_badge - 0.6) / 0.4))


def page_customers(c, t, t0, t1):
    running_head(c, "AIMI CURTAIN", "PELANGGAN")
    d = ImageDraw.Draw(c)
    d.text((80, 240), "Marketing sampai", font=SERIFI(72), fill=CREAM)
    c.alpha_composite(text_img("DEKAT CUSTOMER", ANTON(124), WHITE), (74, 330))
    n = int(42 * ease_out((t - t0 - 0.3) / 2.2))
    cols, r, gx, gy, ox, oy = 7, 44, 132, 132, 145, 620
    for i in range(42):
        x, y = ox + (i % cols) * gx, oy + (i // cols) * gy
        if i < n:
            col = GOLD if i >= 27 else EM3   # last 15 = November customers
            d.ellipse((x - r, y - r, x + r, y + r), fill=col)
            d.ellipse((x - 14, y - 26, x + 14, y + 2), fill=INK if i >= 27 else CREAM)
            d.pieslice((x - 26, y + 2, x + 26, y + 50), 180, 360, fill=INK if i >= 27 else CREAM)
        else:
            d.ellipse((x - r, y - r, x + r, y + r), outline=(61, 122, 98), width=3)
    if t > t1:
        pop(c, card(900, 230, fill=(8, 38, 28, 230)), t, t1, W / 2, 1530)
        if t > t1 + 0.15:
            paste(c, gold_text("42", ANTON(150)), 230, 1530)
            d.text((340, 1440), "pelanggan dalam 4 bulan", font=INTER(40, "SemiBold"), fill=CREAM)
            d.text((340, 1500), "15 pada November (+4)", font=INTER(40, "Bold"), fill=GOLD)
            d.text((340, 1560), "●  emas = pelanggan November", font=INTER(28, "Medium"), fill=(200, 210, 200))


def page_rating(c, t, t0, t_ten):
    running_head(c, "TESTIMONI", "KEPUASAN")
    d = ImageDraw.Draw(c)
    d.text((80, 250), "Dari segi kepuasan", font=SERIFI(72), fill=CREAM)
    if t > t_ten:
        k = ease_back((t - t_ten) / 0.45)
        paste(c, gold_text("10/10", ANTON(330)), W / 2, 760, scale=k)
        for i in range(5):
            tt = t_ten + 0.4 + i * 0.12
            if t > tt:
                cx, cy, R = 220 + i * 160, 1080, 62
                pts = []
                for j in range(10):
                    a = -math.pi / 2 + j * math.pi / 5
                    rr = R if j % 2 == 0 else R * 0.45
                    pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
                s = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(s).polygon(pts, fill=GOLD + (255,))
                c.alpha_composite(s)
    if t > t_ten + 1.6:
        paste(c, text_img("Sampai & on track", SERIFI(70), GOLD), W / 2, 1260, alpha=ease_out((t - t_ten - 1.6) / 0.4))


def page_roas(c, t, t0, t1):
    running_head(c, "AIMI CURTAIN", "JUMLAH 4 BULAN")
    d = ImageDraw.Draw(c)
    d.text((80, 240), "Spend banyak,", font=SERIFI(72), fill=CREAM)
    c.alpha_composite(text_img("TAPI ADA HASIL", ANTON(124), WHITE), (74, 330))
    pop(c, card(900, 220), t, t0 + 0.2, W / 2, 680)
    if t > t0 + 0.3:
        d.text((150, 600), "BELANJA IKLAN", font=INTER(30, "SemiBold"), fill=(200, 210, 200))
        v = 3610.83 * ease_out((t - t0 - 0.3) / 0.8)
        d.text((150, 640), f"RM{v:,.2f}", font=SERIF(90), fill=CREAM)
    if t > t0 + 0.9:
        a = ease_out((t - t0 - 0.9) / 0.4)
        paste(c, text_img("↓", INTER(110, "Black"), GOLD), W / 2, 880, alpha=a)
    pop(c, card(900, 240, fill=(232, 200, 115, 40), outline=(232, 200, 115, 220)), t, t0 + 1.1, W / 2, 1090)
    if t > t0 + 1.2:
        d.text((150, 1000), "JUALAN", font=INTER(30, "SemiBold"), fill=GOLD)
        v = 104316.50 * ease_out((t - t0 - 1.2) / 1.0)
        paste(c, gold_text(f"RM{v:,.2f}", SERIF(110)), W / 2, 1110)
    if t > t1:
        pop(c, label("RM43.92 jualan bagi setiap RM1 iklan", INTER(40, "Bold"), INK, GOLD, r=40), t, t1, W / 2, 1310)


def page_compare(c, t, t0, t1):
    running_head(c, "TESTIMONI", "BEZA")
    d = ImageDraw.Draw(c)
    d.text((80, 250), "Run ads sendiri?", font=SERIFI(76), fill=CREAM)
    pop(c, card(900, 330, fill=(214, 72, 60, 40), outline=(214, 72, 60, 220)), t, t0 + 0.1, W / 2, 620)
    if t > t0 + 0.2:
        d.text((150, 490), "RUN ADS SENDIRI", font=ANTON(64), fill=WHITE)
        d.text((150, 590), "✗  Tak sampai", font=INTER(48, "Bold"), fill=(255, 150, 140))
        if t > t0 + 0.8:
            d.text((150, 660), "✗  Tak dapat lead", font=INTER(48, "Bold"), fill=(255, 150, 140))
    if t > t1:
        pop(c, card(900, 330, fill=(232, 200, 115, 40), outline=(232, 200, 115, 220)), t, t1, W / 2, 1020)
        if t > t1 + 0.1:
            d.text((150, 890), "DENGAN MAN", font=ANTON(64), fill=GOLD)
            d.text((150, 990), "✓  Sampai & on track", font=INTER(48, "Bold"), fill=GOLD)
            d.text((150, 1060), "✓  Kak tak payah fikir", font=INTER(48, "Bold"), fill=GOLD)


def page_end(c, t, t0):
    d = ImageDraw.Draw(c)
    paste(c, LOGO.resize((240, 240), Image.LANCZOS), W / 2, 470, scale=ease_back((t - t0) / 0.4))
    f = SERIF(84)
    s = "AIMI CURTAIN"
    d.text((W / 2 - f.getlength(s) / 2, 640), s, font=f, fill=CREAM)
    if t > t0 + 0.3:
        paste(c, text_img("Ogos  RM4,887", INTER(54, "SemiBold"), CREAM), W / 2, 860, alpha=ease_out((t - t0 - 0.3) / 0.3))
    if t > t0 + 0.6:
        paste(c, gold_text("Nov  RM49,000", ANTON(140)), W / 2, 1000, scale=ease_back((t - t0 - 0.6) / 0.35))
    if t > t0 + 1.0:
        pop(c, label("Nak hasil macam ni? DM sekarang", INTER(46, "Bold"), INK, GOLD, r=40), t, t0 + 1.0, W / 2, 1220)


# B-roll pages in OUTPUT time: (start, end, fn, args)
PAGES = [
    (out_t(8.60), out_t(14.10), page_path, (out_t(8.60), out_t(11.84))),
    (out_t(14.10), out_t(17.05), page_bars, (out_t(14.10), out_t(16.0))),
    (out_t(33.30), out_t(36.20), page_customers, (out_t(33.10), out_t(34.6))),
    (out_t(37.25), out_t(43.00), page_rating, (out_t(37.25), out_t(39.9))),
    (out_t(43.00), out_t(46.80), page_roas, (out_t(43.00), out_t(44.6))),
    (out_t(50.45), out_t(54.00), page_compare, (out_t(50.45), out_t(51.6))),
]

# A-roll tags (out time, text, gold?)
TAGS = [(out_t(24.0), "ADA TEMPAT BERTANYA", True),
        (out_t(46.9), "RUN ADS SENDIRI?", False), (out_t(55.0), "HIRE ORANG = FIKIR SAMA-SAMA", False),
        (out_t(59.5), "KAK TAKYAH FIKIR", True)]

# ---------------------------------------------------------------- captions
WORDS = [w for w in json.load(open("assets/aimi_testi_words.json")) if not (CUT0 - 0.05 <= w[1] < CUT1) and w[0] != "aa"]
for w in WORDS:
    w[1], w[2] = out_t(w[1]), out_t(w[2])
KEY = {"sales", "meningkat", "benarlah.", "track", "betul.", "idea-idea", "marketing", "customer.", "sepuluh",
       "hasil.", "lead-lead", "fikir.", "fikir", "bertanya,", "rujukkan.", "sampai", "spend"}


def groups():
    out, cur = [], []
    for w in WORDS:
        cur.append(w)
        txt = " ".join(x[0] for x in cur)
        if len(cur) >= 3 or len(txt) > 18 or w[0][-1] in ".?,":
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


GROUPS = groups()


def draw_caption(c, t, y):
    g = None
    for i, gr in enumerate(GROUPS):
        nxt = GROUPS[i + 1][0][1] if i + 1 < len(GROUPS) else gr[-1][2] + 0.5
        if gr[0][1] - 0.05 <= t < min(nxt, gr[-1][2] + 0.6):
            g = gr
            break
    if not g:
        return
    f = INTER(60, "ExtraBold")
    words = [w[0].upper().strip('"') for w in g]
    widths = [f.getlength(s) for s in words]
    sp = 18
    tw = sum(widths) + sp * (len(words) - 1)
    x = W / 2 - tw / 2
    plate = Image.new("RGBA", (int(tw + 60), 100), (0, 0, 0, 0))
    ImageDraw.Draw(plate).rounded_rectangle((0, 0, plate.width - 1, 99), 22, fill=(8, 38, 28, 225))
    c.alpha_composite(plate, (int(x - 30), int(y - 50)))
    d = ImageDraw.Draw(c)
    for w, s, wd in zip(g, words, widths):
        active = w[1] - 0.05 <= t
        col = GOLD if (w[0].lower() in KEY) else WHITE
        if not active:
            col = (150, 170, 160)
        d.text((x, y - 38), s, font=f, fill=col)
        x += wd + sp


# ---------------------------------------------------------------- video
def reader():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    fi = 0
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        yield fi / FPS, np.frombuffer(b, np.uint8).reshape(H, W, 3)
        fi += 1


BDIR = os.path.join(os.path.dirname(os.path.abspath(SRC)), "broll")
# B-roll clips from Drive: (out start, out end, file, clip start, mode, label)
CLIPS = [
    (out_t(3.90), out_t(8.60), "b3.mp4", 9.0, "land", "DI SEBALIK TABIR · SHOOTING CONTENT"),
    (out_t(17.10), out_t(23.60), "b2.mp4", 5.0, "land", "IDEA KONTEN · DI SEBALIK TABIR"),
    (out_t(30.55), out_t(33.30), "b1.mp4", 13.0, "phone", "IKLAN YANG MAN BUAT"),
    (BODY, BODY + OUTRO, "b1.mp4", 41.6, "full", None),
]
A_STARTS = sorted({0.0} | {p[1] for p in PAGES} | {c[1] for c in CLIPS})


class Clip:
    SIZE = {"land": (960, 1200), "phone": (620, 1102), "full": (W, H)}

    def __init__(self, spec):
        self.s, self.e, f, self.cs, self.mode, self.label = spec
        self.path = os.path.join(BDIR, f)
        self.gen, self.idx, self.cur = None, -1, None

    def get(self, t):
        w, h = self.SIZE[self.mode]
        if self.gen is None:
            vf = f"fps={FPS},crop=ih*0.8*0.95:ih*0.95,scale={w}:{h}" if self.mode == "land" else f"fps={FPS},scale={w}:{h}"
            p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(self.cs), "-i", self.path, "-vf", vf,
                                  "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
            self.gen = (np.frombuffer(b, np.uint8).reshape(h, w, 3) for b in iter(lambda: p.stdout.read(w * h * 3), b"")
                        if len(b) == w * h * 3)
        want = int(round((t - self.s) * FPS))
        while self.cur is None or self.idx < want:
            try:
                self.cur = next(self.gen)
                self.idx += 1
            except StopIteration:
                break
        return self.cur


CLIP_OBJ = [Clip(c) for c in CLIPS]


def rounded(im, r=36, border=6):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    out = Image.new("RGBA", (im.width + 2 * border, im.height + 2 * border), (0, 0, 0, 0))
    ImageDraw.Draw(out).rounded_rectangle((0, 0, out.width - 1, out.height - 1), r + border, fill=GOLD + (255,))
    im = im.convert("RGBA")
    im.putalpha(m)
    out.alpha_composite(im, (border, border))
    return out


def clip_frame(cl, t):
    arr = cl.get(t)
    lt = t - cl.s
    if cl.mode == "full":
        return Image.fromarray(arr).convert("RGBA")
    if cl.mode == "land":
        bg = cv2.resize(cv2.GaussianBlur(cv2.resize(arr, (108, 192)), (0, 0), 6), (W, H))
        c = Image.fromarray((bg * 0.55).astype(np.uint8)).convert("RGBA")
    else:
        c = BGP.copy()
    k = 0.9 + 0.1 * ease_back(lt / 0.35)
    k *= 1.0 + 0.03 * clamp(lt / (cl.e - cl.s))
    paste(c, rounded(Image.fromarray(arr)), W / 2, 1000 if cl.mode == "land" else 960, scale=k)
    if cl.label:
        pop(c, label(cl.label, INTER(40, "Bold"), INK, GOLD, r=16), t, cl.s + 0.15,
            W / 2, 300, rot=-2)
    return c

PUNCH = [0.0] + [tt for tt, _, _ in TAGS]


def zoom_img(arr, z, cy_frac=0.4):
    """Sub-pixel smooth zoom about (W/2, cy_frac*H) with cv2 (no jitter on slow zooms)."""
    if abs(z - 1.0) < 1e-4:
        return arr
    cx, cy = W / 2, H * cy_frac
    M = np.float32([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]])
    return cv2.warpAffine(arr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def a_zoom(t):
    a0 = max(s for s in A_STARTS if s <= t + 1e-6)
    lt = t - a0
    z = 1.07 - 0.07 * math.cos(2 * math.pi * lt / 7.0)   # slow zoom in then out, 7 s cycle
    for p in PUNCH + [a0]:                                 # quick punch-in on tags / segment start
        d = t - p
        if 0 <= d < 0.45:
            z += 0.06 * (1 - ease_out(d / 0.45))
    return z


def a_roll(img, t):
    im = Image.fromarray(zoom_img(img, a_zoom(t)))
    c = im.convert("RGBA")
    # header plate hides the old burned-in captions (y 70-170)
    hdr = Image.new("RGBA", (W, 210), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hdr)
    hd.rectangle((0, 0, W, 210), fill=EM + (255,))
    hd.line((0, 208, W, 208), fill=GOLD, width=3)
    c.alpha_composite(hdr)
    c.alpha_composite(LOGO.resize((96, 96), Image.LANCZOS), (54, 60))
    d = ImageDraw.Draw(c)
    d.text((170, 62), "TESTIMONI PELANGGAN", font=INTER(28, "SemiBold"), fill=GOLD)
    d.text((170, 96), "Aimi Curtain", font=SERIF(64), fill=CREAM)
    return c


def frame(t, img):
    if t >= BODY + OUTRO:
        c = BGP.copy()
        page_end(c, t, BODY + OUTRO)
        return c
    for cl in CLIP_OBJ:
        if cl.s <= t < cl.e:
            c = clip_frame(cl, t)
            if cl.mode != "full":
                draw_caption(c, t, 1760)
            return c
    for s, e, fn, args in PAGES:
        if s <= t < e:
            c = BGP.copy()
            fn(c, t, *args)
            lt = t - s
            # entry punch then a slow push-in for the rest of the page
            k = 1.0 + 0.035 * clamp(lt / (e - s)) + (0.06 * (1 - ease_out(lt / 0.3)) if lt < 0.3 else 0)
            c = Image.fromarray(zoom_img(np.asarray(c), k, 0.5), "RGBA")
            draw_caption(c, t, 1760)
            return c
    c = a_roll(img, t)
    if t < 3.6:  # hook title
        u = ease_back(t / 0.4)
        paste(c, label("Jualan sebulan naik dari RM4,887", INTER(48, "Bold"), CREAM, EM + (235,), r=20), W / 2, 330, scale=u)
        paste(c, gold_text("KE RM49,000", ANTON(140)), W / 2, 470, scale=ease_back((t - 0.4) / 0.4))
    for i, (tt, txt, gold) in enumerate(TAGS):
        end = TAGS[i + 1][0] if i + 1 < len(TAGS) else BODY
        if tt <= t < min(end, tt + 3.2):
            lb = label(txt, INTER(44, "Bold"), INK if gold else WHITE, GOLD if gold else RED, r=16)
            pop(c, lb, t, tt, W / 2, 330, rot=-2)
    draw_caption(c, t, 1380)
    return c


def frames():
    last = None
    out_i = 0
    gen = reader()
    cur_t, cur = next(gen)
    for fi in range(N):
        t = fi / FPS
        s = min(src_t(t), SRC_DUR - 0.05)
        while cur_t + 1e-6 < s - 0.5 / FPS:
            try:
                cur_t, cur = next(gen)
            except StopIteration:
                break
        yield t, cur


if __name__ == "__main__":
    if OUT.endswith(".jpg"):
        want = sorted(float(x) for x in sys.argv[3:])
        for t, img in frames():
            if want and t >= want[0] - 1e-6:
                frame(t, img).convert("RGB").save(OUT.replace(".jpg", f"_{want[0]}.jpg"), quality=85)
                want.pop(0)
            if not want:
                break
        sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", os.environ.get("CRF", "20"),
                          "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
    for t, img in frames():
        p.stdin.write(np.asarray(frame(t, img).convert("RGB")).tobytes())
    p.stdin.close()
    p.wait()
