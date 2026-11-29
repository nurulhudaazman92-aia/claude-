"""Renders the final edited video (frames composited in Python, encoded with ffmpeg)."""
import subprocess, numpy as np, json, math, os, sys, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from timeline import *

BUILD = os.path.join(HERE, "build"); os.makedirs(BUILD, exist_ok=True)
F_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
F_XB = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"
F_SB = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
F_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

CRIMSON = (214, 31, 63); YELLOW = (255, 222, 60); WHITE = (255, 255, 255); INK = (20, 20, 24)
GOLD = (255, 200, 60)
O = src_to_out
CAPTIONS = os.environ.get("CAPTIONS", "0") == "1"
PREVIEW = [float(x) for x in os.environ.get("PREVIEW", "").split(",") if x]

# ---------------------------------------------------------------- utils
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, d): return clamp((t - t0) / d)
def ease_out_cubic(x): return 1 - (1 - x) ** 3
def ease_out_back(x, s=1.9):
    x -= 1; return x * x * ((s + 1) * x + s) + 1
def ease_in_out(x): return 0.5 - 0.5 * math.cos(math.pi * x)

_fonts = {}
def font(path, size):
    k = (path, size)
    if k not in _fonts: _fonts[k] = ImageFont.truetype(path, size)
    return _fonts[k]

def is_emoji_cp(c):
    o = ord(c)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or o in (0x2B06, 0x2B50, 0x23E9, 0x23EA, 0x2705)

def clusters(text):
    out = []; i = 0
    while i < len(text):
        c = text[i]
        if is_emoji_cp(c):
            j = i + 1
            while j < len(text) and (text[j] in "‍️" or 0x1F3FB <= ord(text[j]) <= 0x1F3FF or text[j - 1] == "‍"):
                j += 1
            out.append(("e", text[i:j])); i = j
        else:
            j = i
            while j < len(text) and not is_emoji_cp(text[j]): j += 1
            out.append(("t", text[i:j])); i = j
    return out

_emoji_cache = {}
def emoji_img(e, size):
    k = (e, size)
    if k not in _emoji_cache:
        f = font(F_EMOJI, 109)
        im = Image.new("RGBA", (180, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((10, 10), e, font=f, embedded_color=True)
        im = im.crop(im.getbbox())
        s = size / 109 * 1.1
        _emoji_cache[k] = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    return _emoji_cache[k]

_text_cache = {}
def text_img(text, size, fill=WHITE, stroke=0, stroke_fill=INK, path=F_BLACK, shadow=0):
    k = (text, size, fill, stroke, stroke_fill, path, shadow)
    if k in _text_cache: return _text_cache[k]
    f = font(path, size)
    parts = []
    for kind, s in clusters(text):
        if kind == "e":
            parts.append(emoji_img(s, size))
        else:
            bb = f.getbbox(s, stroke_width=stroke)
            asc, desc = f.getmetrics()
            im = Image.new("RGBA", (bb[2] - min(bb[0], 0) + stroke * 2 + 4, asc + desc + stroke * 2 + 4), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((stroke + 2 - min(bb[0], 0), stroke + 2), s, font=f, fill=fill,
                                    stroke_width=stroke, stroke_fill=stroke_fill)
            parts.append(im)
    h = max(p.height for p in parts)
    w = sum(p.width for p in parts) + 6 * (len(parts) - 1)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0)); x = 0
    asc = font(path, size).getmetrics()[0]
    for p in parts:
        y = (h - p.height) // 2 if p.height < h * 0.98 else 0
        out.alpha_composite(p, (x, y)); x += p.width + 6
    out = out.crop(out.getbbox())
    if shadow:
        sh = Image.new("RGBA", (out.width + shadow * 4, out.height + shadow * 4), (0, 0, 0, 0))
        a = out.split()[3].point(lambda v: v * 0.55)
        blk = Image.new("RGBA", out.size, (0, 0, 0, 255)); blk.putalpha(a)
        sh.alpha_composite(blk, (shadow * 2, shadow * 3))
        sh = sh.filter(ImageFilter.GaussianBlur(shadow))
        sh.alpha_composite(out, (shadow * 2 - shadow // 2, shadow * 2 - shadow // 2))
        out = sh
    _text_cache[k] = out
    return out

_pill_cache = {}
def pill(im, bg, padx=34, pady=18, radius=None, shadow=True):
    k = (id(im), bg, padx, pady, radius)
    if k in _pill_cache: return _pill_cache[k]
    w, h = im.width + padx * 2, im.height + pady * 2
    r = radius if radius is not None else h // 2
    s = 16 if shadow else 0
    out = Image.new("RGBA", (w + s * 2, h + s * 2), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((s, s + 8, s + w, s + h + 8), r, fill=(0, 0, 0, 110))
        out = sh.filter(ImageFilter.GaussianBlur(10))
    ImageDraw.Draw(out).rounded_rectangle((s, s, s + w, s + h), r, fill=bg)
    out.alpha_composite(im, (s + padx, s + pady))
    _pill_cache[k] = out
    return out

def place(layer, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if alpha <= 0.01 or scale <= 0.01: return
    if abs(scale - 1) > 0.005:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if abs(rot) > 0.1:
        im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 0.99:
        im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
    x, y = int(cx - im.width / 2), int(cy - im.height / 2)
    # clip to canvas
    sx, sy = max(0, -x), max(0, -y)
    ex, ey = min(im.width, W - x), min(im.height, H - y)
    if ex <= sx or ey <= sy: return
    layer.alpha_composite(im.crop((sx, sy, ex, ey)) if (sx or sy or ex < im.width or ey < im.height) else im, (x + sx, y + sy))

def window(t, t0, t1, fin=0.18, fout=0.15):
    """returns (in_progress, out_alpha) or None if not visible."""
    if t < t0 or t > t1: return None
    return prog(t, t0, fin), 1 - prog(t, t1 - fout, fout)

# ---------------------------------------------------------------- face tracking
def face_track():
    cache = os.path.join(BUILD, "faces.json")
    if os.path.exists(cache): return np.array(json.load(open(cache)))
    import cv2
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf", "scale=360:640", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    pts = []; i = 0
    while True:
        b = p.stdout.read(360 * 640)
        if len(b) < 360 * 640: break
        if i % 3 == 0:
            g = np.frombuffer(b, np.uint8).reshape(640, 360)
            fs = cas.detectMultiScale(g, 1.1, 5, minSize=(50, 50))
            if len(fs):
                x, y, w, h = max(fs, key=lambda r: r[2] * r[3])
                pts.append((i, (x + w / 2) * 3, (y + h / 2) * 3, w * 3))
        i += 1
    n = i
    idx = np.array([q[0] for q in pts]); arr = np.array([q[1:] for q in pts])
    full = np.stack([np.interp(np.arange(n), idx, arr[:, k]) for k in range(3)], 1)
    ker = np.ones(15) / 15
    sm = np.stack([np.convolve(np.pad(full[:, k], 7, mode="edge"), ker, "valid") for k in range(3)], 1)
    json.dump(sm.tolist(), open(cache, "w"))
    return sm

# ---------------------------------------------------------------- captions
WORDS = load_words()
def build_chunks():
    chunks = []; cur = []
    for i, (s, e, w) in enumerate(WORDS):
        if cur:
            ps, pe, pw = cur[-1]
            nchar = sum(len(x[2]) for x in cur) + len(w)
            if len(cur) >= 3 or s - pe > 0.28 or pw[-1] in ".,?" or nchar > 17:
                chunks.append(cur); cur = []
        cur.append((s, e, w))
    if cur: chunks.append(cur)
    res = []
    for k, c in enumerate(chunks):
        t0 = O(c[0][0]); t1 = O(chunks[k + 1][0][0]) if k + 1 < len(chunks) else O(c[-1][1]) + 0.25
        t1 = min(t1, O(c[-1][1]) + 0.6)
        res.append((t0, t1, [(O(s), O(e), w) for s, e, w in c]))
    return res
CHUNKS = build_chunks()

def draw_captions(layer, t, y=1450):
    for t0, t1, ws in CHUNKS:
        if not (t0 <= t < t1): continue
        pin = ease_out_back(prog(t, t0, 0.14), 2.2)
        imgs = []
        for j, (s, e, w) in enumerate(ws):
            nxt = ws[j + 1][0] if j + 1 < len(ws) else t1
            active = s <= t < nxt
            word = w.upper().strip(",.")
            emph = w in EMPHASIS or w.strip(",.") in EMPHASIS
            if active and emph:
                im = pill(text_img(word, 80, WHITE, 0), CRIMSON, 18, 8, radius=18, shadow=False)
                sc = 1 + 0.15 * (1 - ease_out_cubic(prog(t, s, 0.15)))
            elif active:
                im = text_img(word, 80, YELLOW, 9, INK); sc = 1 + 0.12 * (1 - ease_out_cubic(prog(t, s, 0.15)))
            else:
                im = text_img(word, 80, WHITE, 9, INK); sc = 1.0
            imgs.append((im, sc))
        # wrap
        lines = [[]]; lw = 0
        for im, sc in imgs:
            if lines[-1] and lw + im.width + 22 > 960:
                lines.append([]); lw = 0
            lines[-1].append((im, sc)); lw += im.width + 22
        lh = 112
        for li, line in enumerate(lines):
            tw = sum(im.width for im, _ in line) + 22 * (len(line) - 1)
            x = 540 - tw / 2
            cy = y + (li - (len(lines) - 1) / 2) * lh
            for im, sc in line:
                place(layer, im, x + im.width / 2, cy, sc * (0.7 + 0.3 * pin), 0, clamp(pin * 2))
                x += im.width + 22

# ---------------------------------------------------------------- particles / sprites
def star_sprite(r=40, color=(255, 240, 180)):
    s = r * 2 + 2; im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = r + 1
    d.polygon([(c, 0), (c + r * .18, c - r * .18), (s - 1, c), (c + r * .18, c + r * .18), (c, s - 1),
               (c - r * .18, c + r * .18), (0, c), (c - r * .18, c - r * .18)], fill=color + (255,))
    glow = im.filter(ImageFilter.GaussianBlur(6)); glow.alpha_composite(im)
    return glow
STAR = star_sprite()
rnd = random.Random(3)
SPARKS = [(rnd.uniform(80, 1000), rnd.uniform(150, 1250), rnd.uniform(0, 6.28), rnd.uniform(0.4, 1.1)) for _ in range(26)]
CONF_COLORS = [CRIMSON, YELLOW, WHITE, (60, 200, 255), (120, 230, 120)]
CONFETTI = [(rnd.uniform(0, 1080), rnd.uniform(-600, 0), rnd.uniform(250, 520), rnd.uniform(-80, 80), rnd.choice(CONF_COLORS),
             rnd.uniform(0, 360), rnd.uniform(-400, 400)) for _ in range(90)]
HEARTS = [(rnd.uniform(-120, 120), rnd.uniform(0.0, 0.5), rnd.uniform(0.6, 1.1)) for _ in range(7)]

def draw_sparkles(layer, t, t0, t1):
    a = clamp(prog(t, t0, 0.3)) * (1 - prog(t, t1 - 0.4, 0.4))
    for x, y, ph, sc in SPARKS:
        tw = 0.5 + 0.5 * math.sin(t * 6 + ph)
        place(layer, STAR, x, y - (t - t0) * 30 * sc, sc * (0.4 + 0.6 * tw), (t * 60 * sc) % 90, a * tw)

def draw_confetti(layer, t, t0):
    if t < t0: return
    d = ImageDraw.Draw(layer); dt = t - t0
    for x, y, vy, vx, col, rot, vr in CONFETTI:
        py = y + vy * dt * 2.2 + 160 * dt * dt; px = x + vx * dt + 30 * math.sin(dt * 3 + rot)
        if py > H + 40: continue
        ang = math.radians(rot + vr * dt); w2 = 14 * abs(math.cos(ang * 1.7)) + 3; h2 = 8
        pts = [(px + c * math.cos(ang) - s * math.sin(ang), py + c * math.sin(ang) + s * math.cos(ang))
               for c, s in ((-w2, -h2), (w2, -h2), (w2, h2), (-w2, h2))]
        d.polygon(pts, fill=col + (235,))

# ---------------------------------------------------------------- graphics: chart card, balance
def chart_card(t, t_in, t_dulu, t_now):
    cw, ch = 820, 560
    im = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((20, 34, 20 + cw, 34 + ch), 44, fill=(0, 0, 0, 120))
    im = sh.filter(ImageFilter.GaussianBlur(14))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + cw, 20 + ch), 44, fill=(255, 255, 255, 246))
    im.alpha_composite(text_img("PENDAPATAN SAYA", 40, INK, 0, path=F_XB), (70, 60))
    base = 20 + ch - 90
    d.line((70, base, 20 + cw - 50, base), fill=(220, 220, 225), width=4)
    # bars
    h1 = 210 * ease_out_back(prog(t, t_dulu, 0.45), 1.4)
    h2 = 360 * ease_out_back(prog(t, t_now, 0.55), 1.6)
    bx1, bx2, bw = 150, 470, 230
    if h1 > 1:
        d.rounded_rectangle((bx1, base - h1, bx1 + bw, base), 22, fill=(170, 170, 178))
        lab = text_img("RM8K", 46, INK, 0); im.alpha_composite(lab, (int(bx1 + bw / 2 - lab.width / 2), int(base - h1 - 64)))
    if h2 > 1:
        d.rounded_rectangle((bx2, base - h2, bx2 + bw, base), 22, fill=CRIMSON)
        a = prog(t, t_now + 0.35, 0.2)
        if a > 0:
            lab = text_img("LEBIH! 📈", 46, CRIMSON, 0)
            lab2 = lab.copy(); lab2.putalpha(lab2.split()[3].point(lambda v: int(v * a)))
            im.alpha_composite(lab2, (int(bx2 + bw / 2 - lab.width / 2), int(base - h2 - 66)))
    for txt, x in (("DULU", bx1), ("SEKARANG", bx2)):
        lab = text_img(txt, 34, (90, 90, 100), 0, path=F_SB)
        im.alpha_composite(lab, (int(x + bw / 2 - lab.width / 2), int(base + 22)))
    return im

def balance_beam(t, t0, hi_k, hi_f):
    im = Image.new("RGBA", (1000, 420), (0, 0, 0, 0))
    ang = 9 * math.sin((t - t0) * 5.0) * (1 - 0.6 * prog(t, hi_f, 0.6))
    beam = Image.new("RGBA", (760, 16), (255, 255, 255, 255))
    ImageDraw.Draw(beam).rectangle((0, 0, 759, 15), fill=(255, 255, 255, 255))
    beam = beam.rotate(ang, Image.BICUBIC, expand=True)
    cx, cy = 500, 150
    im.alpha_composite(beam, (int(cx - beam.width / 2), int(cy - beam.height / 2)))
    d = ImageDraw.Draw(im)
    d.polygon([(cx, cy + 8), (cx - 34, cy + 64), (cx + 34, cy + 64)], fill=(255, 255, 255, 255))
    off = math.sin(math.radians(ang)) * 330
    for txt, dx, th in (("💼 KERJAYA", -1, hi_k), ("👨‍👩‍👧 KELUARGA", 1, hi_f)):
        on = t >= th
        lab = text_img(txt, 44, WHITE if on else INK, 0)
        p = pill(lab, CRIMSON if on else (255, 255, 255), 28, 16)
        sc = 1 + 0.18 * (1 - ease_out_cubic(prog(t, th, 0.25))) if on else 1.0
        if sc != 1.0: p = p.resize((int(p.width * sc), int(p.height * sc)), Image.BILINEAR)
        x = cx + dx * 255; y = cy - dx * off - 62
        im.alpha_composite(p, (int(x - p.width / 2), int(y - p.height / 2)))
    return im

# ---------------------------------------------------------------- frame effects
yy, xx = np.mgrid[0:H, 0:W]
VIGNETTE = np.clip(1.25 - (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2), 0.25, 1.0)[..., None].astype(np.float32)
LEAK = None
def light_leak(t):
    global LEAK
    if LEAK is None:
        sy, sx = np.mgrid[0:240, 0:135]
        LEAK = (sx, sy)
    sx, sy = LEAK
    cx = 135 * (0.2 + 0.6 * (0.5 + 0.5 * math.sin(t * 0.9))); cy = 240 * 0.15
    g = np.exp(-(((sx - cx) / 70) ** 2 + ((sy - cy) / 110) ** 2))
    rgb = np.stack([g * 255, g * 185, g * 90], -1).astype(np.uint8)
    return np.asarray(Image.fromarray(rgb).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255

def flashback(frame, t, t0):
    f = frame.astype(np.float32)
    g = f @ np.array([0.299, 0.587, 0.114], np.float32)
    sep = np.stack([g * 1.07 + 18, g * 0.92 + 8, g * 0.72], -1)
    f = sep * 0.85 + f * 0.15
    f = (f - 128) * 0.9 + 128
    noise = np.random.default_rng(int(t * 1000)).normal(0, 14, (H // 4, W // 4)).astype(np.float32)
    f += np.asarray(Image.fromarray(noise).resize((W, H), Image.NEAREST))[..., None]
    f *= VIGNETTE
    out = np.clip(f, 0, 255).astype(np.uint8)
    # VHS tracking slices
    r = np.random.default_rng(int(t * 30))
    for _ in range(3):
        y0 = int(r.uniform(0, H - 60)); hh = int(r.uniform(6, 40)); sh = int(r.uniform(-30, 30))
        out[y0:y0 + hh] = np.roll(out[y0:y0 + hh], sh, axis=1)
    bar_y = int((t - t0) * 900) % (H + 200) - 100
    if 0 <= bar_y < H - 40:
        out[bar_y:bar_y + 40] = np.clip(out[bar_y:bar_y + 40].astype(np.int16) + 35, 0, 255).astype(np.uint8)
    return out

def rgb_split(frame, amt, seed):
    out = frame.copy()
    out[..., 0] = np.roll(frame[..., 0], amt, axis=1)
    out[..., 2] = np.roll(frame[..., 2], -amt, axis=1)
    r = np.random.default_rng(seed)
    for _ in range(5):
        y0 = int(r.uniform(0, H - 80)); hh = int(r.uniform(10, 80))
        out[y0:y0 + hh] = np.roll(out[y0:y0 + hh], int(r.uniform(-60, 60)), axis=1)
    return out

# ---------------------------------------------------------------- overlays per time
FB0, FB1 = O(6.51), O(8.37)
SEG_STARTS = [O(a) for a, b in KEEP][1:]

def overlays(layer, t):
    # progress bar
    d = ImageDraw.Draw(layer)
    d.rectangle((0, 0, int(W * t / TOTAL), 9), fill=CRIMSON + (255,))

    # HOOK
    w = window(t, 0.0, O(3.60), 0.01, 0.15)
    if w:
        a1 = ease_out_back(prog(t, 0.0, 0.35)); a2 = ease_out_back(prog(t, 0.18, 0.35))
        l1 = pill(text_img("KENAPA SAYA", 66, INK, 0), WHITE, 34, 14)
        l2 = pill(text_img("BERHENTI KERJA? 🤔", 78, WHITE, 0), CRIMSON, 38, 18)
        place(layer, l1, 540, 250, a1, -3, w[1]); place(layer, l2, 540, 372, a2, 2, w[1])
    # RESIGN stamp
    w = window(t, O(1.82), O(3.60), 0.01, 0.2)
    if w:
        p = prog(t, O(1.82), 0.16)
        stamp = text_img("RESIGN", 104, CRIMSON, 0)
        box = Image.new("RGBA", (stamp.width + 70, stamp.height + 60), (0, 0, 0, 0))
        ImageDraw.Draw(box).rounded_rectangle((4, 4, box.width - 5, box.height - 5), 22, fill=(255, 255, 255, 240), outline=CRIMSON + (255,), width=10)
        box.alpha_composite(stamp, (35, 30))
        place(layer, box, 690, 1120, 2.4 - 1.4 * ease_out_cubic(p), -14, clamp(p * 3) * w[1] * 0.93)
    # RM8,000 counter
    w = window(t, O(3.64), O(6.15), 0.01, 0.15)
    if w:
        p = ease_out_cubic(prog(t, O(3.64), 0.5))
        val = int(8000 * p / 10) * 10
        num = text_img(f"RM{val:,}", 150, GOLD, 10, INK, shadow=12)
        place(layer, num, 540, 330, 0.6 + 0.4 * ease_out_back(prog(t, O(3.64), 0.25)), 0, w[1])
        if t >= O(4.38):
            sb = pill(text_img("SEBULAN 💸", 52, WHITE, 0), CRIMSON, 28, 12)
            place(layer, sb, 540, 470, ease_out_back(prog(t, O(4.38), 0.25)), 3, w[1])
    # anak: baby + hearts
    w = window(t, O(5.78), O(6.18) + 0.1, 0.01, 0.12)
    if w:
        place(layer, emoji_img("👶", 150), 850, 640, ease_out_back(prog(t, O(5.78), 0.25), 2.5), 10, w[1])
        for dx, dl, sp in HEARTS:
            tt = t - O(5.78) - dl * 0.4
            if tt > 0:
                place(layer, emoji_img("❤️", 70), 850 + dx + 20 * math.sin(tt * 8), 640 - tt * 520 * sp, 0.6 + 0.3 * sp, 0, clamp(1 - tt / 0.8) * w[1])

    # FLASHBACK hyperframe UI
    if FB0 <= t < FB1:
        tt = t - FB0
        blink = (int(tt * 4) % 2) == 0
        rw = text_img("◀◀ REWIND", 52, WHITE, 0, path=F_XB)
        if blink: place(layer, rw, 80 + rw.width / 2, 150)
        yrs = 2026 - min(6, int(ease_out_cubic(prog(tt, 0.05, 0.9)) * 6.99))
        yt = text_img(str(yrs), 210, WHITE, 0, shadow=10)
        place(layer, yt, 540, 330, 1 + 0.08 * (yrs == 2020) * (1 - prog(tt, 0.95, 0.2)))
        if tt > 0.25:
            sub = pill(text_img("6 TAHUN LEPAS", 60, INK, 0), WHITE, 30, 12, shadow=False)
            place(layer, sub, 540, 490, ease_out_back(prog(tt, 0.25, 0.25)), -2)
        rec = text_img("PLAY ▶  JAN 2020", 40, WHITE, 0, path=F_SB)
        place(layer, rec, 80 + rec.width / 2, 1780, 1, 0, 0.85)

    # TAPI SIAPA SANGKA
    w = window(t, O(8.50), O(9.90), 0.1, 0.15)
    if w:
        full = "TAPI SIAPA SANGKA..."
        n = int(len(full) * clamp((t - O(8.50)) / 0.55))
        if n:
            place(layer, pill(text_img(full[:n], 64, WHITE, 0), INK + (230,), 32, 14), 540, 330, 1, 0, w[1])
    # ALHAMDULILLAH
    w = window(t, O(9.90), O(12.20), 0.01, 0.25)
    if w:
        g = text_img("ALHAMDULILLAH ✨", 84, GOLD, 8, INK, shadow=14)
        place(layer, g, 540, 330, ease_out_back(prog(t, O(9.90), 0.35)), 0, w[1])
    if O(9.84) <= t < O(12.6):
        draw_sparkles(layer, t, O(9.84), O(12.6))
    # chart B-roll card
    w = window(t, O(11.0), O(14.77), 0.3, 0.2)
    if w:
        card = chart_card(t, O(11.0), O(11.06), O(12.8))
        place(layer, card, 540, 1010 + 500 * (1 - ease_out_back(w[0], 1.3)), 1, 0, w[1])
        if t >= O(14.16):
            aia = pill(text_img("BERSAMA AIA 💪", 66, WHITE, 0), CRIMSON, 34, 14)
            place(layer, aia, 540, 330, ease_out_back(prog(t, O(14.16), 0.25), 2.4), -2, w[1])
    # UNTUK ANDA / EDUCATED WOMAN
    w = window(t, O(15.35), O(16.46), 0.15, 0.08)
    if w:
        place(layer, pill(text_img("INI UNTUK ANDA 👇", 66, INK, 0), WHITE, 32, 14), 540, 330, ease_out_back(w[0]), 0, w[1])
    w = window(t, O(16.46), O(18.12), 0.01, 0.15)
    if w:
        lab = text_img("EDUCATED WOMAN 👩‍🎓", 76, WHITE, 0)
        p = ease_out_cubic(prog(t, O(16.46), 0.35))
        hl = Image.new("RGBA", (lab.width + 60, lab.height + 34), (0, 0, 0, 0))
        ImageDraw.Draw(hl).rounded_rectangle((0, 0, int(hl.width * p), hl.height - 1), 16, fill=CRIMSON + (255,))
        if p > 0.4: hl.alpha_composite(lab, (30, 17))
        place(layer, hl, 540, 330, 1, -2, w[1])
        sub = text_img("yang bergelut antara...", 46, WHITE, 6, INK, path=F_SB)
        if t > O(18.0): pass
    # balance beam
    w = window(t, O(18.12), O(20.94), 0.25, 0.15)
    if w:
        bb = balance_beam(t, O(18.12), O(19.64), O(20.30))
        place(layer, bb, 540, 300, 0.6 + 0.4 * ease_out_back(w[0]), 0, w[1])
    # JANGAN TAKUT / LANGKAH BESAR
    w = window(t, O(20.94), O(22.80), 0.12, 0.1)
    if w:
        place(layer, text_img("JANGAN", 100, WHITE, 9, INK, shadow=10), 540, 250, ease_out_back(w[0]), -3, w[1])
        if t >= O(21.92):
            p = prog(t, O(21.92), 0.14)
            place(layer, text_img("TAKUT!", 170, CRIMSON, 12, WHITE, shadow=12), 540, 400, 2.2 - 1.2 * ease_out_cubic(p), 2, clamp(p * 3) * w[1])
    w = window(t, O(22.80), O(24.84), 0.12, 0.15)
    if w:
        place(layer, text_img("AMBIL LANGKAH", 88, WHITE, 9, INK, shadow=10), 540, 225, ease_out_back(w[0]), -2, w[1])
        if t >= O(23.40):
            p = prog(t, O(23.40), 0.16)
            place(layer, text_img("BESAR! 🚀", 160, YELLOW, 12, INK, shadow=12), 540 + 30 * (1 - p), 420 - 40 * (1 - ease_out_cubic(p)),
                  2.0 - 1.0 * ease_out_cubic(p), 3, clamp(p * 3) * w[1])
        if t >= O(23.98):
            place(layer, pill(text_img("& MULA SEMULA", 54, INK, 0), WHITE, 28, 12), 540, 565,
                  ease_out_back(prog(t, O(23.98), 0.25)), -2, w[1])
    # TAK PERLU PILIH
    w = window(t, O(26.40), O(27.30), 0.2, 0.1)
    if w:
        place(layer, pill(text_img("TAK PERLU PILIH 🙅‍♀️", 70, WHITE, 0), INK + (235,), 34, 16), 540, 330, ease_out_back(w[0]), 0, w[1])
    w = window(t, O(27.30), TALK_DUR, 0.2, 0.06)
    if w:
        for txt, x, th in (("✅ KERJAYA", 300, O(27.45)), ("✅ KELUARGA", 790, O(27.85))):
            if t >= th:
                place(layer, pill(text_img(txt, 62, INK, 0), WHITE, 30, 16), x, 330, ease_out_back(prog(t, th, 0.3), 2.6), 0, w[1])
        place(layer, text_img("DUA-DUA DAPAT! 🎉", 80, YELLOW, 9, INK, shadow=10), 540, 480,
              ease_out_back(prog(t, O(27.95), 0.3)), -2, w[1] if t >= O(27.95) else 0)
    draw_confetti(layer, t, O(27.85))

    if CAPTIONS and t < TALK_DUR:
        draw_captions(layer, t)

# ---------------------------------------------------------------- end card
def end_card_bg(last):
    im = Image.fromarray(last).filter(ImageFilter.GaussianBlur(28))
    a = np.asarray(im).astype(np.float32) * 0.42
    grad = np.linspace(0, 1, H)[:, None, None] ** 1.5
    a = a * (1 - grad * 0.6) + np.array(CRIMSON, np.float32) * grad * 0.55
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")

def avatar(last, face):
    fx, fy, fw = face
    s = int(fw * 2.0)
    box = (int(fx - s / 2), int(fy - s * 0.45), int(fx + s / 2), int(fy + s * 0.55))
    im = Image.fromarray(last).crop(box).resize((340, 340), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (340, 340), 0); ImageDraw.Draw(m).ellipse((0, 0, 339, 339), fill=255)
    im.putalpha(m)
    out = Image.new("RGBA", (372, 372), (0, 0, 0, 0))
    ImageDraw.Draw(out).ellipse((0, 0, 371, 371), fill=WHITE + (255,))
    out.alpha_composite(im, (16, 16))
    return out

def end_card(bg, av, te):
    fr = bg.copy()
    a = ease_out_back(prog(te, 0.05, 0.45), 1.6)
    place(fr, av, 540, 390, a)
    place(fr, text_img("NAK KERJAYA", 96, WHITE, 0, shadow=10), 540, 700, ease_out_back(prog(te, 0.3, 0.3)))
    place(fr, text_img("+ MASA UNTUK KELUARGA?", 66, YELLOW, 0, shadow=10), 540, 805, ease_out_back(prog(te, 0.45, 0.3)))
    for k, txt in enumerate(("✅ Waktu kerja fleksibel", "✅ Pendapatan ikut usaha", "✅ Latihan & bimbingan penuh")):
        p = prog(te, 0.9 + 0.3 * k, 0.3)
        if p > 0:
            im = text_img(txt, 54, WHITE, 0, path=F_SB, shadow=6)
            place(fr, im, 170 + im.width / 2 - 60 * (1 - ease_out_cubic(p)), 960 + 95 * k, 1, 0, clamp(p * 2))
    if te >= 1.9:
        pulse = 1 + 0.045 * math.sin((te - 1.9) * 7)
        btn = pill(text_img("KOMEN “NAK” SEKARANG 📩", 62, INK, 0), YELLOW, 44, 26)
        place(fr, btn, 540, 1330, ease_out_back(prog(te, 1.9, 0.35), 2.2) * pulse, 0)
        place(fr, text_img("Jom jadi Ejen Takaful bersama team saya", 44, WHITE, 0, path=F_SB, shadow=6), 540, 1460,
              1, 0, prog(te, 2.2, 0.3))
    return fr

# ---------------------------------------------------------------- main render
def src_frame_for_out(k):
    t = k / FPS; acc = 0.0
    for a, b in KEEP:
        if t < acc + (b - a): return int(round((a + t - acc) * FPS))
        acc += b - a
    return int(round(KEEP[-1][1] * FPS))

def zoom_at(t, seg_i):
    base = [1.0, 1.13, 1.04, 1.16, 1.0, 1.12, 1.05, 1.15, 1.02][seg_i % 9]
    seg_t0 = O(KEEP[seg_i][0])
    z = base + 0.035 * (t - seg_t0)
    for p in PULSES:
        dt = t - O(p)
        if -0.06 < dt < 0.6:
            z += 0.07 * (clamp((dt + 0.06) / 0.08)) * math.exp(-max(dt, 0) * 5)
    return z

SHAKES = [O(1.82), O(14.16), O(21.92), O(23.46)]
def shake_at(t):
    dx = dy = 0.0
    for s in SHAKES:
        dt = t - s
        if 0 <= dt < 0.35:
            amp = 22 * math.exp(-dt * 10)
            dx += amp * math.sin(dt * 90); dy += amp * math.cos(dt * 77)
    return dx, dy

def main():
    faces = face_track()
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf",
                            "eq=contrast=1.07:saturation=1.12:gamma=1.02,colorbalance=rm=0.035:gm=0.0:bm=-0.03,unsharp=5:5:0.4",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    fsz = W * H * 3
    out_path = os.path.join(BUILD, "preview" if PREVIEW else "final_video.mp4")
    if PREVIEW: os.makedirs(out_path, exist_ok=True)
    enc = None
    if not PREVIEW:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-i", os.path.join(BUILD, "mix.wav"),
                                "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                                "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-shortest",
                                "-movflags", "+faststart", out_path], stdin=subprocess.PIPE)
    n_talk = int(round(TALK_DUR * FPS)); n_end = int(round(ENDCARD * FPS))
    want = {int(round(p * FPS)) for p in PREVIEW}
    cur_idx = -1; cur = None; last = None; last_face = None
    for k in range(n_talk):
        si = src_frame_for_out(k)
        while cur_idx < si:
            b = dec.stdout.read(fsz)
            if len(b) < fsz: break
            cur = np.frombuffer(b, np.uint8).reshape(H, W, 3); cur_idx += 1
        t = k / FPS
        if PREVIEW and k not in want: continue
        seg_i = max(i for i, (a, b) in enumerate(KEEP) if O(a) <= t + 1e-6)
        fx, fy, fw = faces[min(cur_idx, len(faces) - 1)]
        z = zoom_at(t, seg_i)
        cw, ch = W / z, H / z
        x0 = clamp(fx - cw / 2, 0, W - cw); y0 = clamp(fy - ch * 0.36, 0, H - ch)
        dx, dy = shake_at(t)
        x0 = clamp(x0 + dx / z, 0, W - cw); y0 = clamp(y0 + dy / z, 0, H - ch)
        img = Image.fromarray(cur).resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
        frame = np.asarray(img)
        if FB0 <= t < FB1:
            frame = flashback(frame, t, FB0)
        elif O(9.84) <= t < O(12.6):
            a = 0.32 * clamp(prog(t, O(9.84), 0.4)) * (1 - prog(t, O(12.2), 0.4))
            L = light_leak(t)
            f = frame.astype(np.float32) / 255
            frame = ((1 - (1 - f) * (1 - L * a)) * 255).astype(np.uint8)
        for s in SEG_STARTS:
            if 0 <= t - s < 0.1 and abs(s - FB0) > 0.05 and abs(s - O(8.5)) > 0.05:
                frame = rgb_split(frame, 14, k)
        layer = Image.fromarray(frame).convert("RGBA")
        overlays(layer, t)
        # white flashes into/out of flashback and end card
        for fl in (FB0, FB1, TALK_DUR):
            dt = t - fl
            if -0.03 <= dt < 0.22:
                a = 0.85 * (1 - clamp(dt / 0.22))
                layer = Image.blend(layer, Image.new("RGBA", (W, H), (255, 255, 255, 255)), a)
        last = np.asarray(Image.fromarray(cur)).copy(); last_face = (fx, fy, fw)
        rgb = layer.convert("RGB")
        if PREVIEW:
            rgb.save(os.path.join(out_path, f"f_{t:05.2f}.jpg"), quality=85)
        else:
            enc.stdin.write(rgb.tobytes())
        if k % 90 == 0: print("frame", k, "/", n_talk + n_end, flush=True)
    if last is None:
        b = dec.stdout.read(fsz); last = np.frombuffer(b, np.uint8).reshape(H, W, 3); last_face = faces[-1]
    dec.terminate()
    bg = end_card_bg(last); av = avatar(last, last_face)
    for k in range(n_end):
        te = k / FPS; t = TALK_DUR + te
        if PREVIEW and int(round(t * FPS)) not in want: continue
        fr = end_card(bg, av, te)
        ImageDraw.Draw(fr).rectangle((0, 0, int(W * t / TOTAL), 9), fill=CRIMSON + (255,))
        if te < 0.22:
            fr = Image.blend(fr, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 0.85 * (1 - te / 0.22))
        rgb = fr.convert("RGB")
        if PREVIEW:
            rgb.save(os.path.join(out_path, f"f_{t:05.2f}.jpg"), quality=85)
        else:
            enc.stdin.write(rgb.tobytes())
    if enc:
        enc.stdin.close(); enc.wait()
    print("done", out_path)

if __name__ == "__main__":
    main()
