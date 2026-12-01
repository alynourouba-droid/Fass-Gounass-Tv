#!/usr/bin/env python3
"""Pub Ziarra annuelle Thierno Amadou Tidiane Fass (RTA) - 17 janvier 2027."""
import math, random, subprocess, sys, os, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

S = os.path.dirname(os.path.abspath(__file__))
U = "/root/.claude/uploads/887c1215-25a3-5263-88fe-f69672049ce8"
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(S, "promo.mp4")
PREVIEW = os.environ.get("PREVIEW")  # e.g. "12.5" -> write one png at that time
W, H, FPS, T = 1920, 1080, 30, 0.7
SR = 48000
F = S + "/fonts"
FONT = {
    "cinzel9": F + "/fontsource-cinzel/files/cinzel-latin-900-normal.woff",
    "cinzel7": F + "/fontsource-cinzel/files/cinzel-latin-700-normal.woff",
    "cinzel6": F + "/fontsource-cinzel/files/cinzel-latin-600-normal.woff",
    "mont8": F + "/fontsource-montserrat/files/montserrat-latin-800-normal.woff",
    "mont6": F + "/fontsource-montserrat/files/montserrat-latin-600-normal.woff",
    "mont4": F + "/fontsource-montserrat/files/montserrat-latin-400-normal.woff",
    "amiri": F + "/fontsource-amiri/files/amiri-arabic-700-normal.woff",
}
vid = lambda n: glob.glob(f"{U}/*_{n}.mp4")[0]
PHOTO1 = f"{U}/b4645bd1-image.jpg"
PHOTO3 = f"{U}/5012d355-image.jpg"
PHOTO4 = f"{U}/e9c7e8fe-image.jpg"
PHOTO2 = f"{U}/8197f1c8-image.jpg"

GOLD = [(255, 236, 160), (226, 177, 66), (176, 124, 30), (246, 214, 120)]
EMERALD = (6, 58, 42)

# ---------------------------------------------------------------- helpers
def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3

def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

def ramp(t, a, b):
    return min(max((t - a) / (b - a), 0.0), 1.0)

def font(k, size):
    return ImageFont.truetype(FONT[k], size)

def gold_fill(w, h):
    y = np.linspace(0, 1, h)[:, None]
    stops = np.array(GOLD, float)
    pos = np.array([0, 0.45, 0.62, 1.0])
    img = np.zeros((h, w, 3))
    for c in range(3):
        img[..., c] = np.interp(y, pos, stops[:, c]).repeat(w, 1) if False else np.interp(np.broadcast_to(y, (h, w)), pos, stops[:, c])
    return Image.fromarray(img.astype(np.uint8))

def text_layer(txt, fk, size, color="gold", track=0, glow=True, shadow=True, direction=None):
    f = font(fk, size)
    # measure with tracking
    if direction:
        bb = f.getbbox(txt, direction=direction, features=["liga", "calt"])
        widths = None
        tw = bb[2] - bb[0]
    else:
        widths = [f.getlength(ch) for ch in txt]
        tw = sum(widths) + track * (len(txt) - 1)
        bb = f.getbbox(txt)
    asc, desc = f.getmetrics()
    th = asc + desc
    pad = int(size * 0.5)
    Wl, Hl = int(tw + pad * 2), int(th + pad * 2)
    mask = Image.new("L", (Wl, Hl), 0)
    d = ImageDraw.Draw(mask)
    if direction:
        d.text((pad - bb[0], pad), txt, font=f, fill=255, direction=direction, features=["liga", "calt"])
    else:
        x = pad
        for ch, w_ in zip(txt, widths):
            d.text((x, pad), ch, font=f, fill=255)
            x += w_ + track
    if color == "gold":
        fill = gold_fill(Wl, Hl).convert("RGBA")
        # put gradient over glyph box only
        gy0, gy1 = pad + int(asc * 0.15), pad + asc
        g = gold_fill(Wl, max(gy1 - gy0, 2))
        fill = Image.new("RGB", (Wl, Hl), GOLD[2])
        fill.paste(Image.new("RGB", (Wl, gy0), GOLD[0]), (0, 0))
        fill.paste(g, (0, gy0))
        fill = fill.convert("RGBA")
    else:
        fill = Image.new("RGBA", (Wl, Hl), color)
    fill.putalpha(mask)
    out = Image.new("RGBA", (Wl, Hl), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", (Wl, Hl), (0, 0, 0, 0))
        sm = mask.filter(ImageFilter.GaussianBlur(size * 0.08)).point(lambda v: int(v * 0.75))
        sh.putalpha(sm)
        out.alpha_composite(sh, (int(size * 0.03), int(size * 0.05)))
    if glow:
        gl = Image.new("RGBA", (Wl, Hl), (255, 200, 90, 0))
        gm = mask.filter(ImageFilter.GaussianBlur(size * 0.22)).point(lambda v: int(v * 0.45))
        gl.putalpha(gm)
        out.alpha_composite(gl)
    out.alpha_composite(fill)
    out.info["pad"] = pad
    return out

def with_alpha(layer, a):
    if a >= 0.999:
        return layer
    l = layer.copy()
    l.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return l

def put(canvas, layer, cx, cy, a=1.0, scale=1.0, anchor="c"):
    if a <= 0.003:
        return
    if abs(scale - 1) > 1e-3:
        layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.BICUBIC)
    l = with_alpha(layer, a)
    if anchor == "c":
        x, y = int(cx - l.width / 2), int(cy - l.height / 2)
    elif anchor == "l":
        x, y = int(cx - l.info.get("pad", 0) * scale), int(cy - l.height / 2)
    canvas.alpha_composite(l, (x, y)) if 0 <= x and 0 <= y and x + l.width <= W and y + l.height <= H else safe_paste(canvas, l, x, y)

def safe_paste(canvas, l, x, y):
    tmp = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    tmp.paste(l, (x, y), l)
    canvas.alpha_composite(tmp)

def sweep(layer, p, width=0.18):
    """light sweep across a text layer, p in [0,1]"""
    if p <= 0 or p >= 1:
        return layer
    w, h = layer.size
    xs = np.arange(w)[None, :] + np.arange(h)[:, None] * 0.35
    c = -0.2 * w + p * 1.6 * w
    m = np.clip(1 - np.abs(xs - c) / (width * w), 0, 1) ** 2
    arr = np.asarray(layer).astype(np.float32)
    arr[..., :3] = arr[..., :3] + (255 - arr[..., :3]) * (m[..., None] * 0.85)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")

def radial_bg(c_in=(14, 82, 58), c_out=(2, 16, 12)):
    y, x = np.mgrid[0:H, 0:W]
    r = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.75)) ** 2)
    r = np.clip(r, 0, 1) ** 1.4
    a = np.array(c_in, float)[None, None] * (1 - r[..., None]) + np.array(c_out, float)[None, None] * r[..., None]
    return Image.fromarray(a.astype(np.uint8)).convert("RGBA")

def star_pattern(size=2700, cell=150):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = (226, 180, 80, 255)
    for gy in range(0, size + cell, cell):
        for gx in range(0, size + cell, cell):
            cx, cy = gx, gy
            r1, r2 = cell * 0.42, cell * 0.30
            pts = []
            for k in range(16):
                ang = math.pi / 8 * k
                rr = r1 if k % 2 == 0 else r2 * 0.78
                pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
            d.line(pts + [pts[0]], fill=col, width=2)
            d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], outline=col, width=2)
            # diamonds between stars
            mx, my = cx + cell / 2, cy + cell / 2
            q = cell * 0.13
            d.polygon([(mx, my - q), (mx + q, my), (mx, my + q), (mx - q, my)], outline=col)
    return img

class Particles:
    def __init__(self, n=80, seed=3):
        rnd = random.Random(seed)
        self.p = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(8, 40), rnd.uniform(1.2, 4.2),
                   rnd.uniform(0, 6.28), rnd.uniform(0.5, 2.0)) for _ in range(n)]
        dot = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
        dd = ImageDraw.Draw(dot)
        for r in range(20, 0, -1):
            a = int(255 * (1 - r / 20) ** 2.2)
            dd.ellipse([20 - r, 20 - r, 20 + r, 20 + r], fill=(255, 215, 120, a))
        self.dot = dot

    def draw(self, canvas, t, alpha=1.0):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for x, y, sp, s, ph, tw in self.p:
            yy = (y - sp * t) % (H + 60) - 30
            xx = x + 25 * math.sin(t * 0.5 + ph)
            a = (0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * tw * 2 + ph))) * alpha
            sz = int(s * 6)
            d = self.dot.resize((sz, sz), Image.BILINEAR)
            d = with_alpha(d, a)
            layer.alpha_composite(d, (int(xx - sz / 2) % W, int(yy - sz / 2) % H)) if 0 <= int(xx - sz / 2) < W - sz and 0 <= int(yy - sz / 2) < H - sz else None
        canvas.alpha_composite(layer)

def vignette(strength=0.55):
    y, x = np.mgrid[0:H, 0:W]
    r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
    return (1 - strength * np.clip((r - 0.35) / 0.65, 0, 1) ** 1.6).astype(np.float32)[..., None]

VIG = vignette()
BG = radial_bg()
PATTERN = star_pattern()
PART = Particles()

def pattern_frame(t, alpha):
    ang = t * 1.6
    p = PATTERN.rotate(ang, resample=Image.BILINEAR)
    c = (p.width - W) // 2, (p.height - H) // 2
    p = p.crop((c[0], c[1], c[0] + W, c[1] + H))
    return with_alpha(p, alpha * 0.10)

def gold_line(canvas, cx, cy, length, thick=3, a=1.0):
    if length < 2 or a <= 0:
        return
    l = Image.new("RGBA", (int(length) + 40, thick + 20), (0, 0, 0, 0))
    m = np.zeros((thick + 20, int(length) + 40), np.float32)
    xs = np.linspace(-1, 1, int(length))
    prof = (1 - np.abs(xs) ** 3)
    m[10:10 + thick, 20:20 + int(length)] = prof[None]
    glow = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
    m2 = np.maximum(np.asarray(glow) * 0.6, m * 255)
    l = Image.new("RGBA", l.size, (240, 200, 110, 0))
    l.putalpha(Image.fromarray(np.clip(m2 * a, 0, 255).astype(np.uint8)))
    canvas.alpha_composite(l, (int(cx - l.width / 2), int(cy - l.height / 2)))

def diamond(canvas, cx, cy, r, a=1.0):
    l = Image.new("RGBA", (int(r * 2 + 4), int(r * 2 + 4)), (0, 0, 0, 0))
    d = ImageDraw.Draw(l)
    c = r + 2
    d.polygon([(c, c - r), (c + r, c), (c, c + r), (c - r, c)], fill=(236, 196, 100, int(255 * a)))
    canvas.alpha_composite(l, (int(cx - c), int(cy - c)))

# ---------------------------------------------------------------- photos
P1 = Image.open(PHOTO1).convert("RGB")
P2 = Image.open(PHOTO2).convert("RGB")

def circle_medallion(size):
    k_ = P1.width / 622
    face = P1.crop(tuple(int(v * k_) for v in (70, 70, 560, 560))).resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).ellipse([0, 0, size * 4 - 1, size * 4 - 1], fill=255)
    m = m.resize((size, size), Image.LANCZOS)
    pad = int(size * 0.12)
    out = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
    ring = Image.new("L", (out.width * 4, out.height * 4), 0)
    rd = ImageDraw.Draw(ring)
    rd.ellipse([0, 0, out.width * 4 - 1, out.height * 4 - 1], fill=255)
    ring = ring.resize(out.size, Image.LANCZOS)
    gold = gold_fill(out.width, out.height).convert("RGBA")
    gold.putalpha(ring)
    glow = Image.new("RGBA", out.size, (255, 205, 100, 0))
    glow.putalpha(ring.filter(ImageFilter.GaussianBlur(pad * 0.6)).point(lambda v: int(v * 0.5)))
    out.alpha_composite(glow)
    inner = int(pad * 0.55)
    gold2 = gold.resize((out.width - inner * 2, out.height - inner * 2))
    out.alpha_composite(gold, (0, 0))
    dark = Image.new("RGBA", (size + 8, size + 8), (8, 40, 30, 255))
    dm = Image.new("L", (dark.width * 4, dark.height * 4), 0)
    ImageDraw.Draw(dm).ellipse([0, 0, dark.width * 4 - 1, dark.height * 4 - 1], fill=255)
    dark.putalpha(dm.resize(dark.size, Image.LANCZOS))
    out.alpha_composite(dark, (pad - 4, pad - 4))
    f = face.convert("RGBA")
    f.putalpha(m)
    out.alpha_composite(f, (pad, pad))
    return out

MEDAL_SMALL = circle_medallion(118)
MEDAL_BIG = circle_medallion(300)

# ---------------------------------------------------------------- lower third
def build_lower_third():
    lt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y0 = 912
    # dark gradient bottom
    g = np.zeros((H - y0 + 60, W, 4), np.uint8)
    g[..., 3] = (np.linspace(0, 1, g.shape[0]) ** 1.3 * 190).astype(np.uint8)[:, None]
    lt.alpha_composite(Image.fromarray(g, "RGBA").resize((W, g.shape[0] + 140)), (0, y0 - 200))
    # bar
    bar = Image.new("RGBA", (1180, 118), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bar)
    bd.polygon([(0, 0), (1120, 0), (1180, 118), (0, 118)], fill=(7, 62, 45, 240))
    bd.polygon([(0, 0), (1120, 0), (1124, 6), (0, 6)], fill=(232, 190, 92, 255))
    bd.polygon([(0, 112), (1177, 112), (1180, 118), (0, 118)], fill=(232, 190, 92, 255))
    lt.alpha_composite(bar, (0, y0 + 20))
    lt.alpha_composite(MEDAL_SMALL, (40, y0 + 20 + 59 - MEDAL_SMALL.height // 2))
    t1 = text_layer("ZIARRA ANNUELLE  •  THIERNO AMADOU TIDIANE FASS (RTA)", "cinzel7", 38, glow=False)
    t2 = text_layer("DIMANCHE 17 JANVIER 2027", "mont8", 30, color=(255, 255, 255, 255), track=6, glow=False)
    lt.alpha_composite(t1, (215 - t1.info["pad"], y0 + 20 + 34 - t1.height // 2))
    lt.alpha_composite(t2, (215 - t2.info["pad"], y0 + 20 + 84 - t2.height // 2))
    return lt

LOWER = build_lower_third()
LOWER_IN = None

def lower_third(canvas, local_t, animate):
    if animate and local_t < 0.9:
        p = ease(local_t / 0.9)
        off = int((1 - p) * -1300)
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        # gradient part fades, bar slides
        tmp.paste(LOWER, (off, 0))
        # keep the 2026 banner region covered even while sliding: dark patch
        cover = Image.new("RGBA", (820, 170), (7, 50, 37, int(255 * (1 - p))))
        canvas.alpha_composite(cover, (0, 910))
        canvas.alpha_composite(tmp)
    else:
        canvas.alpha_composite(LOWER)

def kicker(txt):
    l = text_layer(txt, "mont8", 26, color=(255, 255, 255, 255), track=7, glow=False, shadow=False)
    box = Image.new("RGBA", (l.width - l.info["pad"] * 2 + 56, 52), (0, 0, 0, 0))
    d = ImageDraw.Draw(box)
    d.rectangle([0, 0, box.width, box.height], fill=(170, 28, 48, 230))
    d.rectangle([0, 0, 8, box.height], fill=(236, 196, 100, 255))
    box.alpha_composite(l, (28 - l.info["pad"], 26 - l.height // 2))
    return box

KICK_2026 = kicker("RETOUR SUR L'ÉDITION 2026")
KICK_WORDS = kicker("ZIARRA 2026  •  TEMPS FORTS")

def draw_kicker(canvas, k, local_t, dur):
    a = ramp(local_t, 0.3, 0.8) * (1 - ramp(local_t, 3.8, 4.3))
    if a <= 0:
        return
    x = int(60 - (1 - ease(ramp(local_t, 0.3, 0.9))) * 120)
    canvas.alpha_composite(with_alpha(k, a), (max(x, 0), 60))

# ---------------------------------------------------------------- video reader
class Reader:
    def __init__(self, path, start, dur):
        self.cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur + 0.5), "-i", path,
                    "-vf", "crop=1280:720:136:0,fps=30,eq=contrast=1.06:saturation=1.12:gamma=0.98",
                    "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.p = None
        self.idx = -1
        self.cur = None

    def get(self, i):
        if self.p is None:
            self.p = subprocess.Popen(self.cmd, stdout=subprocess.PIPE)
        while self.idx < i:
            b = self.p.stdout.read(1280 * 720 * 3)
            if len(b) < 1280 * 720 * 3:
                break
            self.cur = np.frombuffer(b, np.uint8).reshape(720, 1280, 3)
            self.idx += 1
        return self.cur

    def close(self):
        if self.p:
            self.p.kill()

def kenburns(img, z0, z1, p, pan=(0, 0)):
    """img PIL -> WxH, zoom from z0 to z1 with subpixel affine"""
    z = z0 + (z1 - z0) * ease_io(p)
    sx = img.width / (W * z)
    sy = img.height / (H * z)
    cx = img.width / 2 + pan[0] * img.width * (p - 0.5)
    cy = img.height / 2 + pan[1] * img.height * (p - 0.5)
    a = (sx, 0, cx - sx * W / 2, 0, sy, cy - sy * H / 2)
    return img.transform((W, H), Image.AFFINE, a, resample=Image.BICUBIC)

# ---------------------------------------------------------------- segments
class Seg:
    audio = None  # (path, start, dur)
    def close(self): pass

class Intro(Seg):
    dur = 8.0
    def __init__(self):
        self.bism = text_layer("بسم الله الرحمن الرحيم", "amiri", 104, direction="rtl")
        self.pres = text_layer("FASS GOUNASS TV  PRÉSENTE", "mont6", 34, color=(255, 255, 255, 235), track=10, glow=False)
        self.title = text_layer("ZIARRA ANNUELLE", "cinzel9", 158, track=6)
        self.sub = text_layer("DE THIERNO AMADOU TIDIANE FASS", "cinzel7", 60, color=(255, 255, 255, 255), track=4, glow=False)
        self.rta = text_layer("(RAHMATULLAHI ALAYHI)", "mont6", 28, color=(236, 205, 140, 255), track=8, glow=False)
        self.date = text_layer("17  •  JANVIER  •  2027", "mont8", 40, color=(20, 40, 30, 255), track=6, glow=False, shadow=False)

    def frame(self, t):
        c = BG.copy()
        c.alpha_composite(pattern_frame(t, ramp(t, 0, 1.5)))
        PART.draw(c, t, ramp(t, 0, 1.0))
        # phase 1
        a1 = ramp(t, 0.3, 1.2) * (1 - ramp(t, 2.9, 3.4))
        put(c, self.bism, W / 2, 470 - 14 * ease(ramp(t, 0.3, 1.4)), a1)
        a2 = ramp(t, 1.2, 1.9) * (1 - ramp(t, 2.9, 3.4))
        put(c, self.pres, W / 2, 610 + 20 * (1 - ease(ramp(t, 1.2, 1.9))), a2)
        # phase 2
        if t > 3.1:
            p = ease(ramp(t, 3.2, 4.1))
            title = sweep(self.title, ramp(t, 4.3, 5.6))
            put(c, title, W / 2, 470, p, scale=1.18 - 0.18 * p)
            L = 1300 * ease(ramp(t, 3.7, 4.6))
            gold_line(c, W / 2, 365, L, 3, 1)
            gold_line(c, W / 2, 575, L, 3, 1)
            if L > 50:
                diamond(c, W / 2, 365, 9, ramp(t, 4.2, 4.6))
                diamond(c, W / 2, 575, 9, ramp(t, 4.2, 4.6))
            put(c, self.sub, W / 2, 650 + 18 * (1 - ease(ramp(t, 4.5, 5.2))), ramp(t, 4.5, 5.2))
            put(c, self.rta, W / 2, 712, ramp(t, 5.0, 5.6))
            # date pill
            pa = ease(ramp(t, 5.6, 6.3))
            if pa > 0:
                pw = int(700 * pa) + 20
                pill = Image.new("RGBA", (pw, 74), (0, 0, 0, 0))
                gf = gold_fill(pw, 74).convert("RGBA")
                m = Image.new("L", (pw, 74), 0)
                ImageDraw.Draw(m).rounded_rectangle([0, 0, pw - 1, 73], 37, fill=255)
                gf.putalpha(m)
                put(c, gf, W / 2, 820, pa)
                put(c, self.date, W / 2, 820, ramp(t, 6.0, 6.5))
        flash = max(0, 1 - abs(t - 3.2) / 0.25)
        arr = np.asarray(c.convert("RGB")).astype(np.float32) * VIG
        if flash > 0:
            arr = arr + (np.array([255, 235, 190]) - arr) * flash * 0.8
        return arr

class Portrait(Seg):
    dur = 7.0
    def __init__(self):
        bg = P1.resize((W, int(W * P1.height / P1.width)), Image.LANCZOS)
        bg = bg.crop((0, (bg.height - H) // 3, W, (bg.height - H) // 3 + H)).filter(ImageFilter.GaussianBlur(40))
        arr = np.asarray(bg).astype(np.float32) * 0.42
        arr = arr * np.array([0.7, 1.05, 0.85])
        self.bg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        self.ph = 820
        self.pw = int(self.ph * P1.width / P1.height)
        self.t1 = text_layer("THIERNO", "cinzel7", 62, track=14)
        self.t2 = text_layer("AMADOU TIDIANE", "cinzel9", 80, color=(255, 255, 255, 255), track=2, glow=False)
        self.t3 = text_layer("FASS", "cinzel9", 140, track=20)
        self.t4 = text_layer("(RTA)", "mont6", 38, color=(236, 205, 140, 255), track=10, glow=False)
        self.t5 = text_layer("Ziarra annuelle  —  17 janvier 2027", "mont4", 38, color=(255, 255, 255, 240), track=2, glow=False)

    def frame(self, t):
        c = self.bg.copy()
        c.alpha_composite(pattern_frame(t + 10, 1.0))
        PART.draw(c, t + 8, 0.8)
        p = ease(ramp(t, 0, 1.0))
        z = 1.0 + 0.09 * (t / self.dur)
        cw, ch = P1.width / z, P1.height / z
        x0, y0 = (P1.width - cw) / 2, (P1.height - ch) * 0.35
        photo = P1.transform((self.pw, self.ph), Image.AFFINE,
                             (cw / self.pw, 0, x0, 0, ch / self.ph, y0), resample=Image.BICUBIC).convert("RGBA")
        fx = int(230 - (1 - p) * 500)
        fy = (H - self.ph) // 2
        frame = Image.new("RGBA", (self.pw + 60, self.ph + 60), (0, 0, 0, 0))
        fd = ImageDraw.Draw(frame)
        fd.rectangle([0, 0, frame.width - 1, frame.height - 1], outline=(226, 180, 80, 200), width=2)
        fd.rectangle([18, 18, frame.width - 19, frame.height - 19], fill=(226, 180, 80, 255))
        sh = Image.new("RGBA", (frame.width + 80, frame.height + 80), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([40, 50, sh.width - 40, sh.height - 30], fill=(0, 0, 0, 170))
        sh = sh.filter(ImageFilter.GaussianBlur(22))
        put(c, sh, fx + frame.width / 2, fy + frame.height / 2 - 30 + 10, p)
        frame.alpha_composite(photo, (30, 30))
        put(c, frame, fx + frame.width / 2, fy + frame.height / 2 - 30, p)
        # text block
        X = 940
        for i, (lay, y, st) in enumerate([(self.t1, 300, 0.6), (self.t2, 405, 0.85), (self.t3, 545, 1.1),
                                          (self.t4, 650, 1.4)]):
            q = ease(ramp(t, st, st + 0.7))
            if lay is self.t3:
                lay = sweep(lay, ramp(t, 2.2, 3.4))
            put(c, lay, X + 60 * (1 - q), y, q, anchor="l")
        gold_line(c, X + 330, 715, 660 * ease(ramp(t, 1.7, 2.5)), 3)
        q = ease(ramp(t, 2.0, 2.7))
        put(c, self.t5, X, 775 + 20 * (1 - q), q, anchor="l")
        return np.asarray(c.convert("RGB")).astype(np.float32) * VIG

class Clip(Seg):
    def __init__(self, n, start, dur, zoom=(1.0, 1.08), pan=(0.0, 0.0), muted=True, lt_anim=False, kick=None, caption=None):
        self.caption = caption
        self.dur = dur
        self.r = Reader(vid(n), start, dur)
        self.zoom, self.pan, self.lt_anim, self.kick = zoom, pan, lt_anim, kick
        self.audio = None if muted else (vid(n), start, dur)

    def frame(self, t):
        fr = self.r.get(int(round(t * FPS)))
        img = Image.fromarray(fr)
        img = kenburns(img, self.zoom[0], self.zoom[1], t / self.dur, self.pan)
        arr = np.asarray(img).astype(np.float32)
        arr = arr * (VIG * 0.6 + 0.4)
        c = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        lower_third(c, t, self.lt_anim)
        if self.kick is not None:
            draw_kicker(c, self.kick, t, self.dur)
        if self.caption is not None:
            ba = ramp(t, 0.4, 0.9) * (1 - ramp(t, self.dur - 1.0, self.dur - 0.5))
            if ba > 0:
                c.alpha_composite(with_alpha(self.caption.back, ba), (-40, 840 - 100))
            self.caption.draw(c, 80, 840, t, 0.6, self.dur - 1.0)
        return np.asarray(c.convert("RGB")).astype(np.float32)

    def close(self):
        self.r.close()

class Photo2(Seg):
    dur = 6.5
    def __init__(self):
        g = np.zeros((H, W, 4), np.uint8)
        x = np.linspace(0, 1, W)
        g[..., 3] = (np.clip((x - 0.38) / 0.4, 0, 1) ** 1.2 * 225).astype(np.uint8)[None]
        g[..., 1] = 18
        g[..., 2] = 12
        self.grad = Image.fromarray(g, "RGBA")
        self.a = text_layer("UNE VIE DE FOI,", "cinzel7", 58, color=(255, 255, 255, 255), glow=False)
        self.b = text_layer("DE SAVOIR", "cinzel9", 82, track=4)
        self.c = text_layer("ET DE PAIX", "cinzel9", 82, track=4)
        self.d = text_layer("Honorons sa mémoire ensemble", "mont4", 34, color=(255, 255, 255, 235), glow=False)

    def frame(self, t):
        p = t / self.dur
        q = ease_io(p)
        # crop window (avoid watermark at bottom right)
        w0, w1 = 2000, 1720
        x0, x1 = 0, 90
        y0, y1 = 40, 120
        cw = w0 + (w1 - w0) * q
        ch = cw * 9 / 16
        cx, cy = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
        img = P2.transform((W, H), Image.AFFINE, (cw / W, 0, cx, 0, ch / H, cy), resample=Image.BICUBIC)
        img = Image.fromarray((np.asarray(img).astype(np.float32) * np.array([1.02, 1.0, 0.96])).clip(0, 255).astype(np.uint8)).convert("RGBA")
        img.alpha_composite(self.grad)
        X = 1200
        for lay, y, st in [(self.a, 380, 0.6), (self.b, 485, 1.0), (self.c, 595, 1.35)]:
            k = ease(ramp(t, st, st + 0.8))
            put(img, lay, X + 50 * (1 - k), y, k, anchor="l")
        gold_line(img, X + 260, 680, 520 * ease(ramp(t, 1.9, 2.6)), 3)
        k = ease(ramp(t, 2.2, 2.9))
        put(img, self.d, X, 735, k, anchor="l")
        return np.asarray(img.convert("RGB")).astype(np.float32) * VIG

class Outro(Seg):
    dur = 10.0
    def __init__(self):
        self.k = text_layer("RENDEZ-VOUS À LA", "mont6", 32, color=(255, 255, 255, 230), track=12, glow=False)
        self.title = text_layer("ZIARRA ANNUELLE", "cinzel9", 118, track=4)
        self.sub = text_layer("DE THIERNO AMADOU TIDIANE FASS (RTA)", "cinzel7", 46, color=(255, 255, 255, 255), track=3, glow=False)
        self.day = text_layer("17", "cinzel9", 190)
        self.m1 = text_layer("DIMANCHE", "mont6", 34, color=(236, 205, 140, 255), track=12, glow=False)
        self.m2 = text_layer("JANVIER 2027", "mont8", 64, color=(255, 255, 255, 255), track=4, glow=False)
        self.cta = text_layer("VENEZ NOMBREUX !", "mont8", 40, color=(20, 40, 30, 255), track=8, glow=False, shadow=False)
        self.brand = text_layer("FASS GOUNASS TV", "mont8", 28, color=(255, 255, 255, 200), track=10, glow=False)

    def frame(self, t):
        c = BG.copy()
        c.alpha_composite(pattern_frame(t + 20, 1.0))
        PART.draw(c, t + 15, 1.0)
        m = ease(ramp(t, 0.1, 0.9))
        # gentle breathing
        br = 1 + 0.015 * math.sin(t * 1.6)
        put(c, MEDAL_BIG, W / 2, 215, m, scale=(0.7 + 0.3 * m) * br * 0.95)
        put(c, self.k, W / 2, 420, ease(ramp(t, 0.6, 1.2)))
        put(c, sweep(self.title, ramp(t, 2.0, 3.2)), W / 2, 505, ease(ramp(t, 0.8, 1.5)), scale=1.08 - 0.08 * ease(ramp(t, 0.8, 1.5)))
        put(c, self.sub, W / 2, 595, ease(ramp(t, 1.2, 1.9)))
        # date block
        q = ease(ramp(t, 1.9, 2.6))
        gold_line(c, W / 2, 665, 820 * q, 3)
        put(c, self.day, 820 - 40 * (1 - q), 765, q)
        r = ease(ramp(t, 2.2, 2.9))
        put(c, self.m1, 925 + 40 * (1 - r), 730, r, anchor="l")
        put(c, self.m2, 925 + 40 * (1 - r), 795, r, anchor="l")
        gold_line(c, W / 2, 865, 820 * q, 3)
        # CTA pill, pulsing
        pa = ease(ramp(t, 3.0, 3.6))
        if pa > 0:
            pulse = 1 + 0.03 * math.sin((t - 3) * 4) * ramp(t, 3.6, 4.0)
            pw = self.cta.width + 40
            pill = gold_fill(pw, 76).convert("RGBA")
            mm = Image.new("L", (pw, 76), 0)
            ImageDraw.Draw(mm).rounded_rectangle([0, 0, pw - 1, 75], 38, fill=255)
            pill.putalpha(mm)
            pill.alpha_composite(self.cta, ((pw - self.cta.width) // 2, (76 - self.cta.height) // 2))
            put(c, sweep(pill, ramp(t, 4.0, 5.0) if t < 5 else ramp(t, 7.0, 8.0)), W / 2, 950, pa, scale=pulse)
        put(c, self.brand, W - 230, H - 40, ramp(t, 3.5, 4.2))
        arr = np.asarray(c.convert("RGB")).astype(np.float32) * VIG
        fade = 1 - ramp(t, self.dur - 1.0, self.dur)
        return arr * fade


# ---------------------------------------------------------------- kinetic text
class Kinetic:
    """letter-by-letter animated text"""
    def __init__(self, txt, fk, size, color="gold", track=0, glow=True, stagger=0.035, rise=36):
        f = font(fk, size)
        self.chars = []
        x = 0.0
        for ch in txt:
            w_ = f.getlength(ch)
            if ch != " ":
                lay = text_layer(ch, fk, size, color=color, glow=glow)
                self.chars.append((x, lay))
            x += w_ + track
        self.width = x - track
        self.size, self.stagger, self.rise = size, stagger, rise

    def draw(self, canvas, x, y, t, t_in, t_out=None, anchor="l", a=1.0):
        if t < t_in:
            return
        x0 = x - self.width / 2 if anchor == "c" else x
        out = 1.0 if t_out is None else 1 - ramp(t, t_out, t_out + 0.45)
        if out <= 0:
            return
        for i, (cx, lay) in enumerate(self.chars):
            st = t_in + i * self.stagger
            q = ease(ramp(t, st, st + 0.5))
            if q <= 0:
                continue
            pad = lay.info["pad"]
            px = x0 + cx - pad
            py = y - lay.height / 2 + self.rise * (1 - q) - (1 - out) * 20
            l = with_alpha(lay, q * out * a)
            safe_paste(canvas, l, int(px), int(py)) if (px < 0 or py < 0 or px + l.width > W or py + l.height > H) else canvas.alpha_composite(l, (int(px), int(py)))

class PhotoKB(Seg):
    """photo with ken burns window (x,y,w) start->end and kinetic captions"""
    def __init__(self, path, dur, win0, win1, lines, grad="bottom", tint=(1.0, 1.0, 1.0)):
        self.img = Image.open(path).convert("RGB")
        self.dur, self.win0, self.win1, self.lines, self.tint = dur, win0, win1, lines, tint
        g = np.zeros((H, W, 4), np.uint8)
        if grad == "bottom":
            yy = np.linspace(0, 1, H)
            g[..., 3] = (np.clip((yy - 0.45) / 0.55, 0, 1) ** 1.3 * 235).astype(np.uint8)[:, None]
        else:
            xx = np.linspace(0, 1, W)
            g[..., 3] = (np.clip((xx - 0.38) / 0.4, 0, 1) ** 1.2 * 225).astype(np.uint8)[None]
        g[..., 1], g[..., 2] = 18, 12
        self.grad = Image.fromarray(g, "RGBA")

    def frame(self, t):
        q = ease_io(t / self.dur)
        x = self.win0[0] + (self.win1[0] - self.win0[0]) * q
        y = self.win0[1] + (self.win1[1] - self.win0[1]) * q
        w = self.win0[2] + (self.win1[2] - self.win0[2]) * q
        h = w * 9 / 16
        img = self.img.transform((W, H), Image.AFFINE, (w / W, 0, x, 0, h / H, y), resample=Image.BICUBIC)
        arr = np.asarray(img).astype(np.float32) * np.array(self.tint)
        c = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        c.alpha_composite(self.grad)
        for item in self.lines:
            kind = item[0]
            if kind == "k":
                _, kt, lx, ly, tin, anc = item
                kt.draw(c, lx, ly, t, tin, self.dur - 0.9, anchor=anc)
            elif kind == "line":
                _, cx, cy, L, tin = item
                gold_line(c, cx, cy, L * ease(ramp(t, tin, tin + 0.7)) * (1 - ramp(t, self.dur - 0.9, self.dur - 0.45)), 3)
        PART.draw(c, t + 30, 0.35)
        return np.asarray(c.convert("RGB")).astype(np.float32) * VIG

class TitleCard(Seg):
    dur = 4.2
    def __init__(self):
        self.a = Kinetic("TOUS À LA ZIARRA", "cinzel9", 128, track=8, stagger=0.05)
        self.b = Kinetic("DIMANCHE 17 JANVIER 2027", "mont8", 46, color=(255, 255, 255, 255), track=10, glow=False, stagger=0.025)
        self.c = Kinetic("THIERNO AMADOU TIDIANE FASS (RTA)", "cinzel7", 40, color=(236, 205, 140, 255), track=6, glow=False, stagger=0.02)

    def frame(self, t):
        c = BG.copy()
        c.alpha_composite(pattern_frame(t + 40, 1.0))
        PART.draw(c, t + 40, 1.0)
        z = 1 + 0.04 * t / self.dur
        self.a.draw(c, W / 2, 485, t, 0.2, anchor="c")
        L = 1150 * ease(ramp(t, 0.9, 1.6))
        gold_line(c, W / 2, 570, L, 3)
        if L > 40:
            diamond(c, W / 2, 570, 9, ramp(t, 1.4, 1.7))
        self.b.draw(c, W / 2, 640, t, 1.1, anchor="c")
        self.c.draw(c, W / 2, 345, t, 1.6, anchor="c")
        return np.asarray(c.convert("RGB")).astype(np.float32) * VIG

def cap(txt, size=60):
    k = Kinetic(txt, "cinzel9", size, track=4, stagger=0.03)
    bw = int(k.width + 260)
    m = Image.new("L", (bw, 200), 0)
    ImageDraw.Draw(m).rounded_rectangle([40, 55, bw - 40, 145], 40, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(28)).point(lambda v: int(v * 0.72))
    back = Image.new("RGBA", m.size, (4, 22, 16, 0))
    back.putalpha(m)
    k.back = back
    return k

CAPS = {
    "c1": cap("LA FERVEUR DES FIDÈLES"),
    "c2": cap("UNE COMMUNION SPIRITUELLE"),
    "c3": cap("DANS LA PAIX ET LE RECUEILLEMENT", 56),
    "c4": cap("UN HÉRITAGE VIVANT"),
    "c5": cap("RENDEZ-VOUS EN 2027"),
}

# ---------------------------------------------------------------- timeline
P3_LINES = None
segs = [
    Intro(),
    Portrait(),
    PhotoKB(PHOTO3, 6.2, (0, 8, 1080), (170, 70, 840), [
        ("k", Kinetic("UN GUIDE", "cinzel7", 54, color=(255, 255, 255, 255), track=10, glow=False), 110, 820, 0.5, "l"),
        ("k", Kinetic("PROCHE DE SA COMMUNAUTÉ", "cinzel9", 78, track=3), 110, 905, 0.9, "l"),
        ("line", 470, 965, 720, 1.6)], tint=(1.03, 1.0, 0.97)),
    Photo2(),
    PhotoKB(PHOTO4, 6.2, (0, 40, 1170), (120, 90, 930), [
        ("k", Kinetic("UNE FAMILLE  •  UNE FOI  •  UNE MÉMOIRE", "cinzel9", 62, track=3), W / 2, 900, 0.6, "c"),
        ("line", W / 2, 975, 900, 1.5)], tint=(1.0, 0.98, 1.02)),
    TitleCard(),
    Clip("01", 0.5, 4.6, (1.0, 1.08), (0.03, 0), lt_anim=True, kick=KICK_2026, caption=CAPS["c1"]),
    Clip("01", 16.5, 4.2, (1.08, 1.0), (-0.03, 0), caption=CAPS["c2"]),
    Clip("02", 2.5, 7.0, (1.0, 1.1), (0, -0.02), caption=CAPS["c3"]),
    Clip("03", 1.0, 5.0, (1.04, 1.12), (0, 0), caption=CAPS["c4"]),
    Clip("01", 27.0, 4.2, (1.1, 1.02), (0.02, 0), caption=CAPS["c5"]),
    Clip("08", 0.6, 7.8, (1.0, 1.06), (0, 0), muted=False, kick=KICK_WORDS),
    Clip("09", 2.2, 15.8, (1.0, 1.07), (0.01, 0), muted=False),
    Clip("10", 0.4, 29.2, (1.0, 1.08), (0, -0.01), muted=False),
    Outro(),
]
trans = ["flash", "zoom", "fade", "fade", "flash", "flash", "fade", "flash", "fade", "zoom", "flash", "fade", "fade", "dark"]
starts = [0.0]
for s in segs[:-1]:
    starts.append(starts[-1] + s.dur - T)
TOTAL = starts[-1] + segs[-1].dur

def blend(a, b, p, kind):
    if kind == "fade":
        return a * (1 - p) + b * p
    if kind == "flash":
        f = 1 - abs(p - 0.5) * 2
        base = a if p < 0.5 else b
        return base + (np.array([255, 238, 200], np.float32) - base) * (max(f, 0) ** 1.5) * 0.92
    if kind == "dark":
        f = 1 - abs(p - 0.5) * 2
        base = a if p < 0.5 else b
        return base * (1 - max(f, 0) ** 1.2)
    if kind == "zoom":
        # outgoing zooms in & fades, incoming settles from slight zoom
        z = 1 + 0.25 * ease_io(p)
        ai = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        ai = ai.transform((W, H), Image.AFFINE, (1 / z, 0, W / 2 - W / 2 / z, 0, 1 / z, H / 2 - H / 2 / z), resample=Image.BILINEAR)
        z2 = 1.12 - 0.12 * ease_io(p)
        bi = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8))
        bi = bi.transform((W, H), Image.AFFINE, (1 / z2, 0, W / 2 - W / 2 / z2, 0, 1 / z2, H / 2 - H / 2 / z2), resample=Image.BILINEAR)
        e = ease_io(p)
        return np.asarray(ai).astype(np.float32) * (1 - e) + np.asarray(bi).astype(np.float32) * e
    return b

def render_frame(t):
    act = [i for i, s in enumerate(segs) if starts[i] - 1e-6 <= t < starts[i] + s.dur]
    if len(act) == 1:
        i = act[0]
        return segs[i].frame(t - starts[i])
    i, j = act[0], act[1]
    a = segs[i].frame(t - starts[i])
    b = segs[j].frame(t - starts[j])
    p = (t - starts[j]) / T
    return blend(a, b, p, trans[i])

# ---------------------------------------------------------------- audio
def load_audio(path, start, dur):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", path, "-ac", "2", "-ar", str(SR),
                        "-af", "highpass=f=70,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:attack=10:release=200",
                        "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, 2).copy()

def music(total):
    n = int(total * SR)
    t = np.arange(n) / SR
    notes = {"D2": 73.42, "A2": 110.0, "D3": 146.83, "F3": 174.61, "A3": 220.0, "Bb2": 116.54, "Bb3": 233.08,
             "C3": 130.81, "C4": 261.63, "E3": 164.81, "G3": 196.0, "F2": 87.31, "C2": 65.41, "D4": 293.66,
             "F4": 349.23, "A4": 440.0, "G2": 98.0, "E4": 329.63, "G4": 392.0}
    prog = [("D2", "D3", "F3", "A3", "D4"), ("Bb2", "D3", "F3", "Bb3", "F4"), ("F2", "C3", "F3", "A3", "C4"),
            ("C2", "G2", "E3", "G3", "E4")]
    cl = 5.0
    out = np.zeros(n)
    for k in range(int(total / cl) + 2):
        ch = prog[k % 4]
        s0 = k * cl - 1.5
        env = np.clip((t - s0) / 2.0, 0, 1) * np.clip((s0 + cl + 3.0 - t) / 2.0, 0, 1)
        env = np.sin(env * np.pi / 2) ** 2
        idx = np.nonzero(env)[0]
        if len(idx) == 0:
            continue
        tt = t[idx]
        sig = np.zeros(len(idx))
        for m, nm in enumerate(ch):
            f = notes[nm]
            for det in (-0.25, 0.25):
                sig += 0.18 * np.sin(2 * np.pi * (f + det) * tt + m) + 0.05 * np.sin(2 * np.pi * 2 * (f + det) * tt)
        out[idx] += sig * env[idx]
    # slow shimmer arpeggio
    rng = np.random.default_rng(1)
    for k in range(int(total / 1.25)):
        ch = prog[int(k * 1.25 / cl) % 4]
        f = notes[ch[rng.integers(2, 5)]] * 2
        s0 = k * 1.25 + 0.3
        i0 = int(s0 * SR)
        L = int(3.0 * SR)
        if i0 + L >= n:
            break
        tt = np.arange(L) / SR
        out[i0:i0 + L] += 0.10 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 1.8) * (1 - np.exp(-tt * 60))
    # reverb
    ir_len = int(2.8 * SR)
    ir = rng.standard_normal(ir_len) * np.exp(-np.arange(ir_len) / SR * 2.4)
    ir[0] = 3
    from numpy.fft import rfft, irfft
    N = 1 << int(np.ceil(np.log2(n + ir_len)))
    wet = irfft(rfft(out, N) * rfft(ir, N), N)[:n]
    out = out + wet * 0.05
    out /= np.max(np.abs(out)) + 1e-9
    L = out.copy()
    R = np.roll(out, int(0.012 * SR))
    return np.stack([L, R], 1) * 0.5

def whoosh(dur=1.0, seed=0):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    x = rng.standard_normal(n)
    # crude band sweep: moving average with varying window
    t = np.linspace(0, 1, n)
    env = np.sin(np.pi * t) ** 2 * t ** 0.5
    k = 8
    y = np.convolve(x, np.ones(k) / k, mode="same")
    y = y - np.convolve(y, np.ones(60) / 60, mode="same")
    return np.stack([y * env, np.roll(y, 300) * env], 1) * 0.35

def boom(dur=2.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 55 * np.exp(-t * 1.5) + 32
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-t * 2.2) * (1 - np.exp(-t * 200))
    return np.stack([y, y], 1) * 0.9

def build_audio():
    n = int(TOTAL * SR) + SR
    mix = np.zeros((n, 2))
    duck = np.ones(n)
    voice = np.zeros((n, 2))
    for i, s in enumerate(segs):
        if s.audio is None:
            continue
        a = load_audio(*s.audio)
        rms = np.sqrt(np.mean(a ** 2)) + 1e-9
        a = a * (0.11 / rms)
        L = len(a)
        fi = int(T * SR)
        env = np.ones(L)
        env[:fi] = np.linspace(0, 1, fi)
        env[-fi:] = np.linspace(1, 0, fi)
        i0 = int(starts[i] * SR)
        voice[i0:i0 + L] += a[: n - i0] * env[:, None][: n - i0]
        duck[i0:i0 + L] = np.minimum(duck[i0:i0 + L], 1 - 0.86 * env[: n - i0])
    # smooth duck
    k = int(0.4 * SR)
    duck = np.convolve(duck, np.ones(k) / k, mode="same")
    mus = music(TOTAL + 1)[:n]
    fade_in = np.clip(np.arange(n) / (1.5 * SR), 0, 1)
    fade_out = np.clip((TOTAL - np.arange(n) / SR) / 2.5, 0, 1)
    mix += mus * (duck * fade_in * fade_out)[:, None] * 0.55
    mix += voice
    # sfx
    def add(x, at, g=1.0):
        i0 = int(at * SR)
        e = min(n, i0 + len(x))
        if i0 < 0: return
        mix[i0:e] += x[: e - i0] * g
    add(boom(), 3.15, 0.55)
    for i, kind in enumerate(trans):
        at = starts[i + 1] + T / 2 - 0.55
        if i + 1 < len(segs) and segs[i + 1].audio is not None and segs[i].audio is not None:
            continue
        add(whoosh(1.0, i), at, 0.5)
    add(boom(), starts[-1] + 0.9, 0.35)
    mix = np.tanh(mix * 1.1) * 0.92
    return mix[: int(TOTAL * SR)].astype(np.float32)

# ---------------------------------------------------------------- main
if __name__ == "__main__":
    if PREVIEW:
        for i, tt in enumerate(PREVIEW.split(",")):
            fr = render_frame(float(tt))
            Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)).save(f"{S}/prev_{float(tt):06.2f}.jpg", quality=85)
        for s in segs: s.close()
        sys.exit()
    print(f"TOTAL {TOTAL:.2f}s, starts {[round(x, 2) for x in starts]}", flush=True)
    wav = S + "/audio.f32"
    build_audio().tofile(wav)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
                            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high",
                            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    nf = int(TOTAL * FPS)
    for k in range(nf):
        fr = render_frame(k / FPS)
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
        if k % 150 == 0:
            print(f"frame {k}/{nf}", flush=True)
    enc.stdin.close()
    enc.wait()
    for s in segs: s.close()
    print("done", OUT)
