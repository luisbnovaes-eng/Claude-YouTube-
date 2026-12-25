# Pós: tremor sincronizado com o áudio, upscale, grade (preto / vermelho escuro / cinza), relâmpagos,
# aberração cromática, cinzas e brasas, grão, vinheta, fade para o preto.
import numpy as np, sys, os, math
from PIL import Image, ImageDraw, ImageFilter
SRC, DST, F0, F1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
KICKS = list(np.load(sys.argv[5])) if len(sys.argv) > 5 else []
os.makedirs(DST, exist_ok=True)
W, H, FPS = 1080, 1920, 30
THUNDER = [(4.5, 0.8), (10.0, 1.0), (12.7, 0.6), (18.0, 1.0)]
FLASH = [(4.5, 0.35), (4.62, 0.2), (10.0, 0.15), (10.12, 0.1), (12.7, 0.25), (18.0, 0.45), (18.1, 0.25)]

def sm(a, b, x):
    u = min(1, max(0, (x - a) / (b - a))); return u * u * (3 - 2 * u)

def shake(t):
    a = 0.0
    for tk in KICKS:
        if 0 <= t - tk < 0.4: a = max(a, 0.55 * math.exp(-(t - tk) * 10))
    for tt, g in THUNDER:
        if 0 <= t - tt < 0.9: a = max(a, g * math.exp(-(t - tt) * 5))
    hand = 0.12 + 0.1 * sm(10, 11, t)
    dx = (math.sin(t * 23.1) * 0.6 + math.sin(t * 41.7 + 1) * 0.4) * a * 9 + math.sin(t * 1.3) * hand * 3
    dy = (math.sin(t * 29.3 + 2) * 0.6 + math.sin(t * 37.9) * 0.4) * a * 9 + math.sin(t * 1.7 + 1) * hand * 3
    rot = math.sin(t * 19.7) * a * 0.5
    return dx, dy, rot, a

def flash(t):
    v = 0.0
    for tt, g in FLASH:
        if 0 <= t - tt < 0.5: v = max(v, g * math.exp(-(t - tt) * 12))
    return v

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r2 = ((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.58)) ** 2
VIG = (1 - 0.6 * np.clip(r2, 0, 1) ** 1.3)[..., None]

rng = np.random.default_rng(3)
NA = 170
ash = np.stack([rng.uniform(0, W, NA), rng.uniform(0, H, NA), rng.uniform(0.3, 1.0, NA), rng.uniform(0, 6.28, NA)], 1)
NE = 40
emb = np.stack([rng.uniform(0, W, NE), rng.uniform(0, H, NE), rng.uniform(0.3, 1.0, NE), rng.uniform(0, 6.28, NE)], 1)

def ca(img, amt):
    """aberração cromática radial (R para fora, B para dentro)"""
    r, g, b = img.split()
    def sc(ch, s):
        w2, h2 = int(W * s), int(H * s)
        c = ch.resize((w2, h2), Image.BILINEAR)
        l, tp = (w2 - W) // 2, (h2 - H) // 2
        return c.crop((l, tp, l + W, tp + H))
    return Image.merge('RGB', (sc(r, 1 + 2 * amt), sc(g, 1 + amt), b))

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    im = Image.open(os.path.join(SRC, 'f_%04d.png' % f)).convert('RGB')
    w0, h0 = im.size
    dx, dy, rot, sa = shake(t)
    z = 1.035
    if abs(rot) > 0.01:
        im = im.rotate(rot, resample=Image.BICUBIC)
    cw, ch = w0 / z, h0 / z
    cx, cy = w0 / 2 + dx * w0 / W, h0 / 2 + dy * h0 / H
    im = im.resize((W, H), Image.LANCZOS, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=45, threshold=2))
    a = np.asarray(im).astype(np.float32) / 255
    # ---- grade: preto, vermelho escuro e cinza
    lum = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    red = np.clip((a[..., 0:1] - np.maximum(a[..., 1:2], a[..., 2:3])) * 2.5, 0, 1)
    sat = 0.45 + 0.55 * red
    a = lum + (a - lum) * sat
    a = a * np.array([1.0, 0.93, 0.92], np.float32) ** (1 - red)       # cinza levemente quente/sujo
    a = np.where(red > 0, a * (1 - 0.25 * red) + red * np.array([0.10, -0.02, -0.02], np.float32), a)
    a = np.clip(a, 0, 1)
    a = np.clip((a - 0.025) / 0.97, 0, 1)
    a = a * a * (3 - 2 * a) * 0.6 + a * 0.4                            # contraste em S
    a *= 0.92
    a = a ** (1 + 0.5 * (1 - sm(2.5, 4.0, t)))   # abertura mais escura
    a *= 0.8 + 0.2 * sm(2.5, 4.0, t)
    # relâmpago
    fl = flash(t)
    a = a * (1 + 1.4 * fl) + np.array([0.75, 0.8, 0.9], np.float32) * 0.18 * fl
    a *= VIG
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    out = ca(out, 0.0018 + 0.004 * sa)
    # ---- cinzas e brasas
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    lay2 = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(lay2)
    for x0, y0, s, ph in ash:
        x = (x0 + t * 40 * s + 18 * math.sin(t * 1.3 + ph)) % W
        y = (y0 + t * 90 * s) % H
        rr = 1.5 + 4.5 * s ** 3
        c = int(150 + 60 * s)
        (d2 if s > 0.85 else d).ellipse([x - rr, y - rr * 0.6, x + rr, y + rr * 0.6], fill=(c, c, c, int(110 * s)))
    ea = sm(5.5, 8, t)
    for x0, y0, s, ph in emb:
        x = (x0 + 25 * math.sin(t * 2.1 + ph) + t * 15) % W
        y = (y0 - t * 120 * s) % H
        rr = 1.2 + 2.8 * s
        fl_ = 0.6 + 0.4 * math.sin(t * 9 + ph * 3)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, int(120 + 60 * s), 40, int(220 * fl_ * ea)))
    lay = lay.filter(ImageFilter.GaussianBlur(1.0))
    lay2 = lay2.filter(ImageFilter.GaussianBlur(5))
    glow = lay.filter(ImageFilter.GaussianBlur(6))
    out = out.convert('RGBA')
    out = Image.alpha_composite(out, glow); out = Image.alpha_composite(out, lay); out = Image.alpha_composite(out, lay2)
    a = np.asarray(out.convert('RGB')).astype(np.float32) / 255
    # grão discreto
    a += rng.normal(0, 0.018, (H, W, 1)).astype(np.float32)
    # fade
    a *= sm(0.0, 0.4, t) * (1 - sm(18.55, 19.75, t))
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(DST, 'p_%04d.png' % f), compress_level=1)
print('done', F0, F1)
