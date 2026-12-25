# Estampas dos bonecos (originais) (PIL): torsos, pernas, rostos (incl. sequência do sorriso)
import os, math, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else 'tex'
os.makedirs(OUT, exist_ok=True)
S = 1024
random.seed(4)

def new():
    return Image.new('RGBA', (S, S), (0, 0, 0, 0))

def scratches(im, n=40, col=(255, 255, 255, 70)):
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = random.uniform(0, S), random.uniform(0, S)
        a = random.uniform(0, math.pi)
        l = random.uniform(15, 90)
        d.line([(x, y), (x + math.cos(a) * l, y + math.sin(a) * l)], fill=col, width=random.choice((1, 2, 2, 3)))
    for _ in range(n // 3):  # lascas
        x, y = random.uniform(0, S), random.uniform(0, S)
        r = random.uniform(3, 10)
        d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=(col[0], col[1], col[2], col[3] + 40))
    return im

def save(im, name, scr=True, scol=(255, 255, 255, 60)):
    if scr:
        layer = scratches(new(), 45, scol)
        im = Image.alpha_composite(im, layer)
    im.save(os.path.join(OUT, name + '.png'))

# coordenadas do torso: imagem cobre x[-7.8,7.8] mm, z[12.8,25.6] mm (topo = z alto)
# o trapézio frontal: base 15.6 largura, topo 12.0
def trap_mask():
    m = Image.new('L', (S, S), 0)
    d = ImageDraw.Draw(m)
    tw = 12.0 / 15.6
    d.polygon([((1 - tw) / 2 * S, 0), ((1 + tw) / 2 * S, 0), (S, S), (0, S)], fill=255)
    return m

def poly(d, pts, fill, outline=None, w=1):
    d.polygon([(x * S, y * S) for x, y in pts], fill=fill, outline=outline, width=w)

GREY = (150, 152, 158, 255)
DGREY = (80, 82, 88, 255)
BLACK = (14, 14, 16, 255)
RED = (190, 20, 25, 255)
YEL = (245, 195, 30, 255)
GOLD = (210, 160, 50, 255)
WHITE = (240, 240, 236, 255)
BLUE = (25, 60, 160, 255)


CRIM = (110, 12, 20, 255)
DCRIM = (60, 8, 12, 255)
RUST = (150, 90, 50, 255)

# ---------------- Rei Riso (vilão original) ----------------
def rei_torso():
    im = new(); d = ImageDraw.Draw(im)
    # casaco carmesim escuro aberto sobre couraça preta
    poly(d, [(0.115, 0), (0.40, 0), (0.30, 1.0), (0.0, 1.0)], DCRIM)
    poly(d, [(0.885, 0), (0.60, 0), (0.70, 1.0), (1.0, 1.0)], DCRIM)
    for sx in (-1, 1):  # debrum ferrugem
        d.line([((0.5 + sx * 0.10) * S, 0), ((0.5 + sx * 0.20) * S, S)], fill=RUST, width=10)
        for k in range(6):  # rebites
            y = 0.12 + k * 0.15; x = 0.5 + sx * (0.13 + 0.1 * y)
            d.ellipse([(x - 0.012) * S, (y - 0.012) * S, (x + 0.012) * S, (y + 0.012) * S], fill=(190, 170, 150, 255))
    # emblema: coroa torta de cinco pontas, ferrugem
    cx, cy = 0.5, 0.36
    pts = [(cx - 0.11, cy + 0.06), (cx - 0.12, cy - 0.05), (cx - 0.06, cy), (cx - 0.02, cy - 0.09), (cx + 0.02, cy - 0.01),
           (cx + 0.07, cy - 0.07), (cx + 0.08, cy + 0.0), (cx + 0.13, cy - 0.04), (cx + 0.11, cy + 0.06)]
    poly(d, pts, RUST, (60, 30, 15, 255), 5)
    d.rectangle([(cx - 0.11) * S, (cy + 0.06) * S, (cx + 0.11) * S, (cy + 0.09) * S], fill=RUST)
    # cinto com fivela
    d.rectangle([0, 0.86 * S, S, 0.95 * S], fill=(30, 22, 20, 255))
    d.rectangle([0.45 * S, 0.85 * S, 0.55 * S, 0.96 * S], outline=RUST, width=8)
    save(im, 'rei_torso', scol=(200, 170, 160, 50))

def rei_legs():
    im = new(); d = ImageDraw.Draw(im)
    d.rectangle([0, 0.55 * S, S, S], fill=(25, 18, 16, 255))  # botas
    for cx in (0.25, 0.75):
        for k in range(4):  # fivelas das botas
            y = 0.6 + k * 0.09
            d.rectangle([(cx - 0.16) * S, y * S, (cx + 0.16) * S, (y + 0.025) * S], fill=RUST)
        for k in range(4):  # remendos costurados na calça
            x = cx - 0.12 + k * 0.08
            d.line([(x * S, 0.2 * S), ((x + 0.03) * S, 0.26 * S)], fill=CRIM, width=5)
    save(im, 'rei_legs', scol=(200, 170, 160, 50))

def rei_face(g, m):
    """máscara de porcelana com sorriso costurado. u 0..1 = 360°, frente em u=0.5; v 0 = topo.
    g: o sorriso se abre e as costuras rasgam (0..1); m: boca aberta (risada) 0..1"""
    W2 = S * 2
    im = Image.new('RGBA', (W2, S), DCRIM + ())
    im = Image.new('RGBA', (W2, S), (40, 8, 12, 255))  # capuz carmesim por trás/lados
    d = ImageDraw.Draw(im)
    def X(u): return u * W2
    # máscara oval de porcelana
    d.ellipse([X(0.31), S * 0.02, X(0.69), S * 1.0], fill=(226, 220, 205, 255))
    d.rectangle([0, S * 0.93, W2, S], fill=(40, 8, 12, 255))
    # rachaduras da porcelana
    rnd = random.Random(7)
    for k in range(5):
        x, y = rnd.uniform(0.36, 0.64), rnd.uniform(0.08, 0.3)
        pts = [(X(x), y * S)]
        for j in range(5):
            x += rnd.uniform(-0.012, 0.012); y += rnd.uniform(0.02, 0.05)
            pts.append((X(x), y * S))
        d.line(pts, fill=(70, 60, 55, 255), width=4)
    # olhos: fendas pretas inclinadas com brilho vermelho
    for sgn in (-1, 1):
        cx = 0.5 + sgn * 0.065
        poly_pts = [(X(cx - 0.045), S * (0.36 - 0.03 * sgn * -1)), (X(cx + 0.045), S * (0.36 + 0.03 * sgn * -1)),
                    (X(cx + 0.035), S * 0.43), (X(cx - 0.035), S * 0.43)]
        poly_pts = [(X(cx - sgn * 0.045), S * 0.33), (X(cx + sgn * 0.045), S * 0.39), (X(cx + sgn * 0.035), S * 0.44), (X(cx - sgn * 0.04), S * 0.41)]
        d.polygon(poly_pts, fill=(8, 6, 6, 255))
        d.ellipse([X(cx - 0.012), S * 0.385, X(cx + 0.012), S * 0.425], fill=(255, 40, 30, 255))
    # lágrima pintada (só à esquerda)
    d.polygon([(X(0.425), S * 0.47), (X(0.418), S * 0.55), (X(0.432), S * 0.55)], fill=(110, 12, 20, 255))
    # boca: linha costurada que vira um sorriso aberto
    mw = 0.07 + 0.07 * g
    top = 0.66 - 0.03 * g
    depth = 0.015 + 0.13 * g + 0.10 * m
    lift = 0.02 + 0.11 * g
    def upper(t): return top - lift * (t * t) + 0.02 * m * (1 - t * t)
    def lower(t): return top + depth * (1 - abs(t) ** 1.8) - lift * (t * t) * 0.95
    N = 60
    ts = [-1 + 2 * i / N for i in range(N + 1)]
    U = [(X(0.5 + mw * t), S * upper(t)) for t in ts]
    L = [(X(0.5 + mw * t), S * lower(t)) for t in ts]
    d.polygon(U + L[::-1], fill=(35, 6, 8, 255))
    d.line(U, fill=(20, 10, 10, 255), width=8)
    d.line(L, fill=(20, 10, 10, 255), width=8)
    # dentes amarelados, quadrados e tortos
    if g > 0.15:
        nt = 12
        for k in range(nt):
            t0 = -0.85 + 1.7 * k / nt; t1 = -0.85 + 1.7 * (k + 1) / nt; tm = (t0 + t1) / 2
            gap = (lower(tm) - upper(tm)) * S
            hgt = gap * (0.38 if m < 0.5 else 0.28)
            jit = rnd.uniform(-0.15, 0.15) * hgt
            y0 = S * upper(tm) + 4
            d.rectangle([X(0.5 + mw * t0) + 3, y0, X(0.5 + mw * t1) - 3, y0 + hgt + jit], fill=(222, 205, 140, 255), outline=(110, 90, 50, 255), width=3)
            y1 = S * lower(tm) - 4
            d.rectangle([X(0.5 + mw * t0) + 4, y1 - hgt * 0.8 - jit, X(0.5 + mw * t1) - 4, y1], fill=(210, 192, 125, 255), outline=(110, 90, 50, 255), width=3)
    # costuras: pontos cruzando a boca; com g alto ficam rasgadas (só tocos nas bordas)
    nst = 9
    for k in range(nst):
        t = -0.9 + 1.8 * k / (nst - 1)
        x = X(0.5 + mw * t)
        yu, yl = S * upper(t), S * lower(t)
        ext = 16
        if g < 0.35:
            d.line([(x - 6, yu - ext), (x + 6, yl + ext)], fill=(30, 20, 18, 255), width=5)
        else:
            d.line([(x - 4, yu - ext), (x, yu + 6)], fill=(30, 20, 18, 255), width=5)
            d.line([(x, yl - 6), (x + 4, yl + ext)], fill=(30, 20, 18, 255), width=5)
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    return im

# ---------------- A Aliança (heróis originais, com danos) ----------------
NAVY = (20, 30, 70, 255); ORANGE = (235, 120, 20, 255)
MAG = (170, 30, 110, 255); MINT = (90, 200, 160, 255)
STONE = (120, 105, 90, 255); PURP = (90, 40, 140, 255)
CYAN = (40, 220, 240, 255); STEEL = (70, 95, 140, 255)

def cometa_torso():  # azul-marinho e laranja, emblema de cometa
    im = new(); d = ImageDraw.Draw(im)
    d.ellipse([0.52 * S, 0.20 * S, 0.68 * S, 0.36 * S], fill=ORANGE)
    for k, w in enumerate((26, 18, 10)):
        d.line([(0.53 * S, (0.24 + 0.04 * k) * S), (0.28 * S, (0.14 + 0.06 * k) * S)], fill=ORANGE, width=w)
    d.rectangle([0, 0.86 * S, S, S], fill=ORANGE)
    save(im, 'cometa_torso')

def aurora_torso():  # magenta e branco, sol nascente
    im = new(); d = ImageDraw.Draw(im)
    d.pieslice([0.32 * S, 0.22 * S, 0.68 * S, 0.58 * S], 180, 360, fill=WHITE)
    for k in range(7):
        a = math.radians(180 + 15 + k * 25)
        d.line([(0.5 * S + math.cos(a) * 0.2 * S, 0.40 * S + math.sin(a) * 0.2 * S), (0.5 * S + math.cos(a) * 0.3 * S, 0.40 * S + math.sin(a) * 0.3 * S)], fill=WHITE, width=12)
    d.rectangle([0.2 * S, 0.40 * S, 0.8 * S, 0.43 * S], fill=WHITE)
    d.rectangle([0, 0.84 * S, S, S], fill=(200, 200, 205, 255))
    save(im, 'aurora_torso')

def vento_torso():  # verde-menta e branco, espiral
    im = new(); d = ImageDraw.Draw(im)
    pts = []
    for i in range(80):
        a = i * 0.16; r = 0.01 + i * 0.0018
        pts.append(((0.5 + math.cos(a) * r) * S, (0.38 + math.sin(a) * r) * S))
    d.line(pts, fill=WHITE, width=16, joint='curve')
    poly(d, [(0.0, 0.6), (1.0, 0.75), (1.0, 0.82), (0.0, 0.67)], WHITE)
    save(im, 'vento_torso')

def rocha_torso():  # pedra, emblema de montanha
    im = new(); d = ImageDraw.Draw(im)
    for k in range(10):  # placas de pedra
        x, y = random.uniform(0.05, 0.85), random.uniform(0.05, 0.8)
        d.rectangle([x * S, y * S, (x + 0.15) * S, (y + 0.12) * S], outline=(80, 70, 60, 255), width=6)
    poly(d, [(0.30, 0.48), (0.45, 0.22), (0.53, 0.34), (0.60, 0.26), (0.72, 0.48)], (230, 220, 200, 255), (60, 50, 40, 255), 6)
    d.rectangle([0, 0.86 * S, S, S], fill=(70, 50, 35, 255))
    save(im, 'rocha_torso')

def lume_torso():  # amarelo e roxo, estrela de oito pontas
    im = new(); d = ImageDraw.Draw(im)
    poly(d, [(0.115, 0), (0.885, 0), (0.75, 1), (0.25, 1)], PURP)
    cx, cy = 0.5, 0.36
    pts = []
    for k in range(16):
        r = 0.15 if k % 2 == 0 else 0.06
        a = math.pi * k / 8
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    poly(d, pts, YEL)
    save(im, 'lume_torso')

def pulso_torso():  # armadura branca com hexágono ciano
    im = new(); d = ImageDraw.Draw(im)
    for sx in (-1, 1):
        d.line([((0.5 + sx * 0.12) * S, 0.1 * S), ((0.5 + sx * 0.35) * S, 0.9 * S)], fill=(150, 155, 165, 255), width=8)
    d.regular_polygon(((0.5 * S, 0.38 * S), 0.11 * S), 6, fill=CYAN, outline=(20, 90, 110, 255))
    d.rectangle([0.25 * S, 0.62 * S, 0.75 * S, 0.66 * S], fill=CYAN)
    d.rectangle([0.30 * S, 0.72 * S, 0.70 * S, 0.76 * S], fill=CYAN)
    save(im, 'pulso_torso')

def sentinela_torso():  # aço azulado, escudo com chave
    im = new(); d = ImageDraw.Draw(im)
    poly(d, [(0.38, 0.18), (0.62, 0.18), (0.62, 0.40), (0.5, 0.52), (0.38, 0.40)], (215, 210, 190, 255), (40, 50, 70, 255), 6)
    d.ellipse([0.46 * S, 0.24 * S, 0.54 * S, 0.32 * S], outline=STEEL, width=8)
    d.line([(0.5 * S, 0.32 * S), (0.5 * S, 0.45 * S)], fill=STEEL, width=8)
    d.line([(0.5 * S, 0.40 * S), (0.54 * S, 0.40 * S)], fill=STEEL, width=8)
    d.rectangle([0, 0.84 * S, S, 0.92 * S], fill=(40, 40, 46, 255))
    save(im, 'sentinela_torso', scol=(220, 220, 230, 50))

def boots(name, col, top=0.62, extra=None):
    im = new(); d = ImageDraw.Draw(im)
    d.rectangle([0, top * S, S, S], fill=col)
    if extra: extra(d)
    save(im, name)

def stripes(col, x=0.25):
    def f(d):
        for cx in (x, 1 - x):
            d.line([(cx * S, 0), (cx * S, S)], fill=col, width=14)
    return f

def hero_face(name, skin, mask=None, mcol=(20, 20, 20, 255), brows=(30, 20, 15, 255)):
    """rosto desacordado: olhos fechados, boca entreaberta"""
    im = Image.new('RGBA', (S * 2, S), (*skin, 255))
    d = ImageDraw.Draw(im)
    W2 = S * 2
    def X(u): return u * W2
    if mask == 'band':   # faixa larga sobre os olhos
        d.rectangle([0, S * 0.36, W2, S * 0.52], fill=mcol)
    if mask == 'visor':  # visor de capacete
        d.rectangle([0, 0, W2, S * 0.36], fill=mcol)
        d.rectangle([X(0.36), S * 0.36, X(0.64), S * 0.52], fill=(30, 140, 160, 255))
    if mask == 'helm':   # elmo com abertura em T
        d.rectangle([0, 0, W2, S], fill=mcol)
        d.rectangle([X(0.40), S * 0.36, X(0.60), S * 0.52], fill=(*skin, 255))
        d.rectangle([X(0.46), S * 0.52, X(0.54), S * 0.80], fill=(*skin, 255))
    for sgn in (-1, 1):
        cx = 0.5 + sgn * 0.055
        d.arc([X(cx - 0.03), S * 0.40, X(cx + 0.03), S * 0.50], 200, 340, fill=(20, 15, 12, 255), width=9)
        if mask is None:
            d.line([(X(cx - 0.03 * sgn), S * 0.34), (X(cx + 0.035 * sgn), S * 0.37)], fill=brows, width=10)
    if mask != 'helm':
        d.ellipse([X(0.48), S * 0.64, X(0.52), S * 0.71], fill=(60, 15, 15, 255))
    for k in range(6):
        x, y = random.uniform(0.38, 0.62), random.uniform(0.3, 0.85)
        d.line([(X(x), y * S), (X(x + 0.02), (y + 0.04) * S)], fill=(255, 255, 255, 80), width=3)
    im.save(os.path.join(OUT, name + '.png'))

if __name__ == '__main__':
    rei_torso(); rei_legs()
    cometa_torso(); boots('cometa_legs', ORANGE, 0.66)
    aurora_torso(); boots('aurora_legs', WHITE, 0.6)
    vento_torso(); boots('vento_legs', WHITE, 0.7, stripes(WHITE))
    rocha_torso(); boots('rocha_legs', (70, 50, 35, 255), 0.65)
    lume_torso(); boots('lume_legs', PURP, 0.6)
    pulso_torso(); boots('pulso_legs', (150, 155, 165, 255), 0.7, stripes(CYAN, 0.3))
    sentinela_torso(); boots('sentinela_legs', (40, 40, 46, 255), 0.62)
    SK = (232, 180, 145)
    hero_face('cometa_face', SK)
    hero_face('aurora_face', (190, 130, 95))
    hero_face('vento_face', SK, 'band', (60, 160, 130, 255))
    hero_face('rocha_face', (160, 110, 80), brows=(60, 40, 20, 255))
    hero_face('lume_face', (120, 80, 55), 'band', PURP)
    hero_face('pulso_face', SK, 'visor', (235, 235, 240, 255))
    hero_face('sentinela_face', SK, 'helm', (110, 130, 165, 255))
    for gi in range(11):
        for mi in range(4):
            rei_face(gi / 10, mi / 3).save(os.path.join(OUT, 'rei_face_g%02d_m%d.png' % (gi, mi)))
    print('ok')
