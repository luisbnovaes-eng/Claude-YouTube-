# Trilha + efeitos originais (numpy): phonk sombrio, batimentos, correntes, vento, trovões, graves, drop aos 10 s
import numpy as np, wave, sys, os, subprocess
SR = 44100; DUR = 20.0; N = int(SR * DUR)
OUT = sys.argv[1]
LAUGH = sys.argv[2]           # risada (mp3 curta) — usada em camadas
os.makedirs(OUT, exist_ok=True)
t = np.arange(N) / SR
rng = np.random.default_rng(7)
DROP, END = 10.0, 18.0
BPM = 140; B = 60 / BPM

def filt(x, lo=None, hi=None, order=4):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    if hi: X *= 1 / np.sqrt(1 + (f / hi) ** order)
    if lo: X *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** order)
    return np.fft.irfft(X, len(x))
def env(n, a, d):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    e[na:] = np.exp(-np.arange(n - na) / (d * SR)); return e
def note(m): return 440 * 2 ** ((m - 69) / 12)
def sm(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)

class Bus:
    def __init__(s): s.L = np.zeros(N); s.R = np.zeros(N)
    def add(s, sig, start, g=1.0, pan=0.0):
        i = int(start * SR)
        if i >= N or i + len(sig) <= 0: return
        if i < 0: sig = sig[-i:]; i = 0
        sig = sig[:N - i]
        s.L[i:i + len(sig)] += sig * g * (1 - max(0, pan)); s.R[i:i + len(sig)] += sig * g * (1 + min(0, pan))
    def arr(s): return np.stack([s.L, s.R], 1)

def save(name, a, peak=0.9):
    a = a / (np.abs(a).max() + 1e-9) * peak
    w = wave.open(os.path.join(OUT, name), 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((a * 32767).astype(np.int16).tobytes()); w.close()

# ================= MÚSICA =================
mu = Bus()
# drone grave com batimento
dr = np.zeros(N)
for f, g in ((note(29), 1.0), (note(29) * 1.007, 0.8), (note(36) * 0.996, 0.5), (note(30), 0.3)):
    ph = (f * t) % 1; dr += g * (2 * ph - 1)
dr = filt(dr, hi=180) * (0.3 + 0.7 * sm(0, 4, t)) * (1 - 0.7 * sm(18.0, 19.5, t))
mu.add(dr, 0, 0.22)
# caixinha de música desafinada (0–10 s, volta no final)
def mbox(f, d=1.8):
    n = int(d * SR); tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 9) + 0.2 * np.sin(2 * np.pi * f * 5.4 * tt) * np.exp(-tt * 18)
    return s * env(n, 0.002, 0.5) * (1 + 0.006 * np.sin(2 * np.pi * 4.5 * tt))
mel = [81, 84, 88, 87, 81, 84, 89, 88, 84, 81, 80, 76, 81, 84, 88, 93]
for i, m in enumerate(mel * 2):
    st = 0.4 + i * B * 1.5
    if st > DROP - 0.4: break
    mu.add(mbox(note(m) * (1 + 0.007 * np.sin(i * 1.3))), st, 0.07 + 0.03 * (st / DROP), pan=0.35 * np.sin(i))
for i, m in enumerate([88, 84, 81, 80, 76]):
    mu.add(mbox(note(m), 2.5), 18.2 + i * 0.32, 0.06, pan=0.3 * np.sin(i))
# pad sombrio crescente 6–10
pad = np.zeros(N)
for m in (45, 48, 52, 53):
    f = note(m); pad += np.sin(2 * np.pi * f * t + 0.4 * np.sin(2 * np.pi * 0.15 * t)) + 0.4 * np.sin(2 * np.pi * 2.01 * f * t)
pad = filt(pad, hi=1400) * (sm(5.5, 9.9, t) * (1 - sm(9.95, 10.05, t)) + 0.6 * sm(10, 11, t) * (1 - sm(17.6, 18.2, t)))
mu.add(pad, 0, 0.03)
# riser 6–10
nr = int(4.0 * SR)
rz = filt(rng.standard_normal(nr), lo=1200, hi=9000) * np.linspace(0, 1, nr) ** 3
mu.add(rz, DROP - 4.0, 0.16)
sw = np.sin(2 * np.pi * np.cumsum(np.linspace(60, 900, nr)) / SR) * np.linspace(0, 1, nr) ** 2
mu.add(sw, DROP - 4.0, 0.05)
# hats no build
for k in range(int(4.0 / (B / 2))):
    n = int(0.03 * SR); mu.add(filt(rng.standard_normal(n), lo=7000, hi=15000) * env(n, 0.001, 0.01), DROP - 4 + k * B / 2, 0.06 + 0.06 * k / 16, 0.2)
# drop: kick, 808 distorcido, cowbell phonk, palmas, hats
def kick():
    n = int(0.55 * SR); tt = np.arange(n) / SR; f = 42 + 130 * np.exp(-tt * 28)
    return np.tanh(2.8 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 5.5))
def b808(f0, f1, d):
    n = int(d * SR); tt = np.arange(n) / SR; f = f1 + (f0 - f1) * np.exp(-tt * 10)
    return np.tanh(3.5 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * env(n, 0.003, d * 0.6)
def cowbell(f):
    n = int(0.3 * SR); tt = np.arange(n) / SR
    s = np.sign(np.sin(2 * np.pi * f * tt)) + np.sign(np.sin(2 * np.pi * f * 1.48 * tt))
    return filt(s, lo=500, hi=3200) * env(n, 0.001, 0.07)
def clap():
    n = int(0.25 * SR); s = filt(rng.standard_normal(n), lo=900, hi=5000); e = env(n, 0.001, 0.06)
    for o in (0.008, 0.018): e[int(o * SR):] += 0.6 * np.exp(-np.arange(n - int(o * SR)) / (0.02 * SR))
    return s * e
KICKS = []
cb = [note(m) for m in (76, 79, 76, 81, 79, 76, 74, 72)]
bassline = [(29, 1.5), (29, 1.0), (32, 1.0), (27, 0.5), (29, 1.5), (36, 1.0), (34, 1.0), (32, 0.5)]
bar = 0
while DROP + bar * 4 * B < END:
    b0 = DROP + bar * 4 * B
    for beat in (0, 2.5):
        if b0 + beat * B < END: mu.add(kick(), b0 + beat * B, 0.6); KICKS.append(b0 + beat * B)
    for beat in (1, 3):
        if b0 + beat * B < END: mu.add(clap(), b0 + beat * B, 0.2)
    for k, st in enumerate((0, 0.75, 1.5, 2, 2.75, 3.5)):
        if b0 + st * B < END: mu.add(cowbell(cb[(k + bar * 2) % 8] * 0.5), b0 + st * B, 0.1, 0.25)
    pos = 0
    for m, d in bassline[(bar % 2) * 4:(bar % 2) * 4 + 4]:
        if b0 + pos * B < END: mu.add(b808(note(m + 12), note(m), d * B * 1.1), b0 + pos * B, 0.36)
        pos += d
    for k in range(8):
        if b0 + k * B / 2 < END:
            n = int(0.03 * SR); mu.add(filt(rng.standard_normal(n), lo=8000, hi=15000) * env(n, 0.001, 0.01), b0 + k * B / 2, 0.06, -0.2)
    bar += 1
def boom(d=3.0, f0=100):
    n = int(d * SR); tt = np.arange(n) / SR; f = 28 + f0 * np.exp(-tt * 7)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 1.3) + filt(rng.standard_normal(n), hi=380) * np.exp(-tt * 3) * 0.6
    return np.tanh(1.8 * s)
mu.add(boom(3.5), DROP, 0.75)          # bass drop na revelação
mu.add(boom(4.0, 80), END, 0.8)        # impacto final
save('musica.wav', mu.arr())

# ================= EFEITOS =================
fx = Bus()
# vento sombrio (todo o vídeo, mais forte 15–18)
wl = filt(rng.standard_normal(N), lo=150, hi=1800); wr = filt(rng.standard_normal(N), lo=150, hi=1800)
mod = 0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t + 1) * np.sin(2 * np.pi * 0.11 * t)
amp = (0.35 + 0.4 * mod) * (0.6 + 0.8 * sm(9.8, 10.5, t) - 0.4 * sm(11, 13, t) + 1.0 * sm(15, 16, t) - 0.9 * sm(18.5, 20, t))
whistle = filt(rng.standard_normal(N), lo=700, hi=1100, order=8) * 3
fx.L += (wl + whistle * 0.4) * amp * 0.5; fx.R += (wr + whistle * 0.4) * amp * 0.5
# batimentos cardíacos 0–10 (acelerando), param no drop
def thump(f0=55, d=0.25):
    n = int(d * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * (f0 + 30 * np.exp(-tt * 30)) * tt) * env(n, 0.004, 0.07)
tb = 0.3
while tb < DROP - 0.2:
    bpm = 58 + 60 * (tb / DROP) ** 2
    fx.add(thump(), tb, 0.9); fx.add(thump(48), tb + 0.26 * 60 / bpm, 0.65)
    tb += 60 / bpm
# trovões
def thunder(d=5.0):
    n = int(d * SR); tt = np.arange(n) / SR
    crack = filt(rng.standard_normal(n), lo=200, hi=7000) * np.exp(-tt * 8)
    rumble = filt(rng.standard_normal(n), lo=20, hi=170) * np.exp(-tt * 0.8) * (1 + 0.5 * np.sin(2 * np.pi * 1.1 * tt))
    s = crack * 0.9 + rumble * 2.4; return np.tanh(s / np.abs(s).max() * 1.6)
for st, g in ((4.5, 0.7), (10.0, 1.0), (12.7, 0.6), (18.0, 1.0)):
    fx.add(thunder(), st - 0.02, g)
# correntes (tilintar metálico)
def clink():
    n = int(0.35 * SR); tt = np.arange(n) / SR; s = np.zeros(n)
    for fr in rng.uniform(2200, 7500, 5):
        s += np.sin(2 * np.pi * fr * tt + rng.uniform(0, 6)) * np.exp(-tt * rng.uniform(18, 40))
    s += filt(rng.standard_normal(n), lo=3000) * np.exp(-tt * 120) * 0.6
    return s
def rattle(st, dur, dens):
    tt = st
    while tt < st + dur:
        fx.add(clink(), tt, rng.uniform(0.08, 0.2), rng.uniform(-0.5, 0.5)); tt += rng.exponential(1 / dens)
rattle(6.4, 1.2, 14); rattle(8.0, 0.8, 10); rattle(15.2, 1.6, 22); rattle(17.2, 0.8, 10)
# sub graves sob a revelação
sub = np.sin(2 * np.pi * 36 * t) * sm(10, 10.3, t) * (1 - sm(14, 17, t)) * 0.5
fx.L += sub * 0.4; fx.R += sub * 0.4
save('efeitos.wav', fx.arr(), 0.8)

# ================= RISADA (camadas a partir do clipe curto) =================
def load(path, rate=1.0):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-af', 'asetrate=%d,aresample=%d' % (int(SR * rate), SR),
                          '-f', 's16le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.int16).reshape(-1, 2).astype(np.float64) / 32768
    return a
la = Bus()
lo = load(LAUGH, 1.0); dn = load(LAUGH, 0.82); dd = load(LAUGH, 0.7)
def addst(a, st, g, pan=0):
    la.add(a[:, 0], st, g, pan); la.add(a[:, 1], st, g, pan)
addst(lo, 0.5, 0.55)                     # começa no close
addst(dn, 1.9, 0.35, -0.3)
addst(dn, 15.2, 0.7)                     # vitória: risada ecoando
addst(dd, 16.4, 0.5, 0.3)
addst(lo, 17.3, 0.45, -0.2)
addst(dd, 18.3, 0.8)                     # final: continua no preto
L = la.arr()
# eco/reverb simples
for dly, g in ((0.18, 0.45), (0.37, 0.3), (0.61, 0.2), (0.93, 0.12)):
    d = int(dly * SR); L[d:] += L[:-d] * g * np.array([1.0, 0.8]) if g > 0.3 else L[:-d] * g * np.array([0.8, 1.0])
save('risada.wav', L, 0.9)
np.save(os.path.join(OUT, 'kicks.npy'), np.array(KICKS))
print('ok', len(KICKS))
