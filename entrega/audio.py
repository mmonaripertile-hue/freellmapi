# Áudio: voz original (MP3, sem alteração) + trilha sintetizada 120 BPM (-14 dB da voz) + efeitos sintetizados
import numpy as np, subprocess, math, json
import scipy.signal as ss, scipy.ndimage as nd
import pyloudnorm as pyln
import render as R

SR = 48000
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "voz.mp3", "-ar", str(SR), "-ac", "1", "voz48.wav"], check=True)
import scipy.io.wavfile as wf
_, v = wf.read("voz48.wav"); v = v.astype(np.float64) / 32768
N = int(R.DUR * SR)
voice = np.zeros(N); voice[:min(N, len(v))] = v[:N]
rng = np.random.default_rng(3)
def tt(d): return np.arange(int(d * SR)) / SR
def env(d, a=0.005, r=None):
    t = tt(d); e = np.minimum(1, t / a)
    return e * (np.exp(-t / r) if r else np.clip(1 - t / d, 0, 1))
def lp(x, f, o=2): b, a = ss.butter(o, f / (SR / 2)); return ss.lfilter(b, a, x)
def hp(x, f, o=2): b, a = ss.butter(o, f / (SR / 2), "high"); return ss.lfilter(b, a, x)
def bp(x, f1, f2): b, a = ss.butter(2, [f1 / (SR / 2), f2 / (SR / 2)], "band"); return ss.lfilter(b, a, x)
def noise(d): return rng.standard_normal(int(d * SR))
def nf(n): return 440 * 2 ** ((n - 69) / 12)
def saw(f, d, det=0.0):
    t = tt(d); return 2 * ((t * f * (1 + det)) % 1) - 1

# ---------------- MÚSICA (pop/house leve a 120 BPM, como a referência) ----------------
BPM = 120; B = 60 / BPM
L = np.zeros(N); Rr = np.zeros(N)
def add(buf, x, t0, g=1.0):
    i = int(t0 * SR)
    if i >= N: return
    n = min(len(x), N - i); buf[i:i + n] += g * x[:n]
def add2(x, t0, g=1.0, pan=0.0):
    add(L, x, t0, g * math.cos((pan + 1) * math.pi / 4) * 1.414); add(Rr, x, t0, g * math.sin((pan + 1) * math.pi / 4) * 1.414)

kick = np.sin(2 * np.pi * np.cumsum(45 + 75 * np.exp(-tt(0.35) / 0.04)) / SR) * env(0.35, 0.002, 0.11)
clap = bp(noise(0.25), 900, 4000) * env(0.25, 0.001, 0.045)
hat = hp(noise(0.06), 7000) * env(0.06, 0.001, 0.015)
shaker = hp(noise(0.09), 5000) * env(0.09, 0.02, 0.03)
prog = [(60, [60, 64, 67, 72]), (55, [59, 62, 67, 71]), (57, [57, 60, 64, 69]), (53, [57, 60, 65, 69])]  # C G Am F
def pluck(notes, d=0.32):
    x = sum(saw(nf(n), d, 0.003) + saw(nf(n), d, -0.003) for n in notes) / len(notes)
    return lp(x, 2600) * env(d, 0.004, 0.09)
def pad(notes, d):
    x = sum(np.sin(2 * np.pi * nf(n) * tt(d)) + 0.3 * np.sin(2 * np.pi * 2 * nf(n) * tt(d)) for n in notes) / len(notes)
    e = np.minimum(1, tt(d) / 0.3) * np.minimum(1, (d - tt(d)) / 0.3)
    return lp(x, 1800) * e
def bass(n, d):
    t = tt(d); f = nf(n - 24)
    x = np.sin(2 * np.pi * f * t) + 0.25 * lp(saw(f, d), 400)
    return x * env(d, 0.005, 0.18)
bell = lambda n: (np.sin(2 * np.pi * nf(n) * tt(0.6)) + 0.4 * np.sin(2 * np.pi * nf(n) * 3.01 * tt(0.6))) * env(0.6, 0.002, 0.18)
melody = [None, 79, None, 76, None, 74, 76, None, None, 74, None, 71, None, 72, 74, None]  # resposta leve a cada 2 compassos
bar = 0; t0 = 0.0
while t0 < R.DUR:
    root, ch = prog[bar % 4]
    for b in range(4):
        tb = t0 + b * B
        add2(kick, tb, 0.9)
        if b in (1, 3): add2(clap, tb, 0.35, 0.1)
        add2(hat, tb + B / 2, 0.22, 0.35); add2(hat, tb + B / 4 * 3, 0.08, 0.35)
        add2(shaker, tb + B / 4, 0.06, -0.4)
        add2(pluck(ch), tb + B / 2, 0.28, -0.25)          # stab no contratempo
        add2(bass(root, B / 2 * 0.9), tb + B / 2, 0.5)
        if b == 0: add2(bass(root, B / 2 * 0.9), tb, 0.35)
    add2(pad(ch, 4 * B), t0, 0.22)
    if bar % 4 in (1, 3):
        for i, n in enumerate(melody[(bar % 2) * 8:(bar % 2) * 8 + 8]):
            if n: add2(bell(n), t0 + i * B / 2, 0.10, 0.3)
    bar += 1; t0 += 4 * B
# "sidechain" suave ao bumbo para o groove respirar
ph = (np.arange(N) / SR) % B
duck = 1 - 0.35 * np.exp(-ph / 0.09)
music = np.stack([lp(L * duck, 9000), lp(Rr * duck, 9000)], 1)
fo = int(0.5 * SR); music[-fo:] *= np.linspace(1, 0, fo)[:, None]

# ---------------- EFEITOS ----------------
def S(*xs):
    n = max(len(x) for x in xs); o = np.zeros(n)
    for x in xs: o[:len(x)] += x
    return o
def boom():
    d = 1.0; f = 30 + 90 * np.exp(-tt(d) / 0.06)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, 0.002, 0.25) + 0.3 * lp(noise(d), 300) * env(d, 0.002, 0.08)
def whoosh(d=0.35, up=True):
    t = tt(d); x = noise(d); fc = np.linspace(500, 4000, len(t)) if up else np.linspace(4000, 500, len(t))
    y = np.zeros_like(x); z1 = z2 = 0.0
    out = []
    for i in range(0, len(x), 256):
        b, a = ss.butter(2, [fc[i] * 0.6 / (SR / 2), min(0.99, fc[i] * 1.6 / (SR / 2))], "band")
        out.append(ss.lfilter(b, a, x[i:i + 256]))
    return np.concatenate(out) * np.sin(np.pi * t / d) ** 2
def pop():
    d = 0.09; f = 900 * np.exp(-tt(d) / 0.03) + 300
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, 0.001, 0.025)
def ding(f=1568):
    d = 0.9; t = tt(d)
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.08)) * env(d, 0.001, 0.25)
def sparkle():
    out = np.zeros(int(0.8 * SR))
    for i, n in enumerate([88, 91, 95, 100, 103]):
        x = ding(nf(n))[:int(0.4 * SR)] * 0.5
        j = int(i * 0.06 * SR); out[j:j + len(x)] += x[:len(out) - j]
    return out
def buzzer():
    d = 0.4; return lp(np.sign(np.sin(2 * np.pi * 110 * tt(d))) + 0.5 * np.sign(np.sin(2 * np.pi * 116 * tt(d))), 1800) * env(d, 0.005, 0.3)
def sad_trombone():
    out = []
    for f, d in ((392, 0.3), (370, 0.3), (349, 0.3), (330, 0.8)):
        t = tt(d); vib = 1 + 0.012 * np.sin(2 * np.pi * 6 * t) * (d > 0.5)
        ph = np.cumsum(f * vib) / SR
        x = lp(sum(np.sin(2 * np.pi * k * ph) / k for k in range(1, 7)), 1500) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.06)
        out.append(x)
    return np.concatenate(out)
def boing(f0=180):
    d = 0.6; t = tt(d); f = f0 * (1 + 0.6 * np.sin(2 * np.pi * 10 * t) * np.exp(-t / 0.2)) * (1 + 1.2 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, 0.003, 0.2)
def riser(d=0.6):
    t = tt(d); f = 200 * 2 ** (3 * t / d)
    return (0.6 * np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * hp(noise(d), 2000)) * (t / d) ** 2
def tick(f=2500):
    d = 0.05; return bp(noise(d), f * 0.7, min(f * 1.4, 23000)) * env(d, 0.0005, 0.008) + 0.5 * np.sin(2 * np.pi * f * tt(d)) * env(d, 0.0005, 0.01)
def click(): return tick(1800) * 0.8
def thud():
    d = 0.3; f = 60 + 60 * np.exp(-tt(d) / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, 0.001, 0.07) + 0.5 * lp(noise(d), 1200) * env(d, 0.001, 0.02)
def stamp(): return S(thud() * 1.2, 0.6 * bp(noise(0.12), 300, 2500) * env(0.12, 0.001, 0.03))
def scratch():
    d = 0.45; t = tt(d); r = np.sin(2 * np.pi * 3.2 * t)
    return bp(noise(d), 800, 3000) * np.abs(r) + 0.5 * np.sin(2 * np.pi * np.cumsum(400 + 300 * r) / SR) * np.abs(r) * env(d, 0.002, 0.2)
def fire():
    d = 0.8; x = lp(noise(d), 2500) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * tt(d)))
    cr = np.zeros(int(d * SR)); idx = rng.integers(0, len(cr) - 200, 25)
    for i in idx: cr[i:i + 120] += rng.standard_normal(120) * np.exp(-np.arange(120) / 20)
    return (x + 2 * hp(cr, 2000)) * np.sin(np.pi * tt(d) / d)
def pssh():
    d = 0.7; return hp(noise(d), 3000) * env(d, 0.01, 0.25)
def blip(f): d = 0.08; return np.sign(np.sin(2 * np.pi * f * tt(d))) * 0.4 * env(d, 0.001, 0.03)
def inflate():
    d = 0.25; f = np.linspace(300, 700, int(d * SR))
    return lp(np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.6 * noise(d) * 0.3, 2500) * np.sin(np.pi * tt(d) / d)
def sting():  # zoom dramático "dun-dun-DUN" curto e engraçado
    out = np.zeros(int(1.2 * SR))
    for i, (n, d) in enumerate(((48, 0.18), (48, 0.18), (51, 0.7))):
        t = tt(d); ph = nf(n) * t
        x = lp(sum(np.sin(2 * np.pi * k * ph) / k for k in range(1, 8)), 1400) * env(d, 0.005, d * 0.6)
        j = int(i * 0.2 * SR); out[j:j + len(x)] += x
    return out
def fanfare():
    out = np.zeros(int(1.4 * SR))
    for i, n in enumerate((72, 76, 79, 84)):
        d = 0.5 if i < 3 else 0.9; t = tt(d)
        x = lp(saw(nf(n), d) + saw(nf(n), d, 0.004), 3500) * env(d, 0.01, d * 0.5)
        j = int(i * 0.12 * SR); out[j:j + len(x)] += x[:len(out) - j]
    return out
def confetti():
    d = 0.8; return S(hp(noise(d), 4000) * env(d, 0.001, 0.15), 0.25 * boom()[:int(d * SR)])
def wobble():
    d = 1.0; t = tt(d); f = 300 + 120 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 2.2)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, 0.01, 0.4)
def lock(): return S(tick(1200), 0.7 * np.concatenate([np.zeros(int(0.05 * SR)), tick(2200)]))

T = R.T; C = R.CUTS
EV = []
def ev(t, x, g=1.0): EV.append((t, x, g))
ev(0.0, boom(), 1.2); ev(0.0, riser(0.35)[::-1], 0.4)
ev(T["grande"], stamp(), 0.8); ev(T["redondo"], pop(), 0.8); ev(T["empinado"] + 0.14, boing(), 0.9)
for c in C[1:-1]: ev(c - 0.12, whoosh(0.3), 0.7)
ev(T["máximo"], ding(1319), 0.6); ev(T["médio"], ding(1568), 0.6); ev(T["mínimo"], ding(1760), 0.6)
ev(T["preste"] - 0.05, sting(), 0.8); ev(T["sequência"], sparkle(), 0.6)
ev(T["erro"], buzzer(), 0.7); ev(T["apenas"] + 0.2, sad_trombone(), 0.7)
for k in range(1, 8):  # clique a cada agachamento contado
    tk = C[3] - 0.3 + R.SQ_P * (k - 0.5)
    if C[3] < tk < C[4]: ev(tk, click(), 0.6)
ev(T["diferentes"], ding(), 0.6)
for i in range(3): ev(T["diferentes"] + 0.25 + 0.2 * i, pop(), 0.8)
ev(C[5] + 0.05, pop(), 0.8); ev(C[8] + 0.05, pop(), 0.8); ev(C[11] + 0.05, pop(), 0.8)
ev(T["maior"], pop(), 0.8)
for i in range(3): ev(T["volume"] + 0.28 * i, inflate(), 0.7)
ev(T["volume"] + 0.85, ding(2093), 0.5)
ev(T["deitada"], thud(), 0.6); ev(T["levante"] - 0.2, riser(0.7), 0.6)
for i in range(5): ev(T["contraia"] + 0.3 + 0.5 * i, tick(), 0.7)
ev(T["segundo"] - 0.4, ding(), 0.6)
ev(T["lateral"], pop(), 0.8); ev(T["estabilidade"], wobble(), 0.6); ev(T["estabilidade"] + 0.5, sparkle(), 0.6)
st = T["estendida"] - 0.2
for k in range(1, 4): ev(st + 2.0 * (k - 0.5), click(), 0.6)
ev(T["sem"], buzzer()[:int(0.25 * SR)], 0.45)
ev(T["abaixo"], sparkle(), 0.6); ev(T["estabilização"], ding(), 0.5)
st = T["abra"] - 0.15
for k in range(1, 4): ev(st + 1.5 * (k - 0.5), click(), 0.6)
ev(T["pelve"], lock(), 0.8)
for i in range(15): ev(T["15"] + 0.9 * (1 - (1 - i / 15) ** (1 / 3)), blip(600 + 40 * i), 0.5)
ev(T["rodadas"] - 0.15, pop(), 0.8); ev(T["vezes"] - 0.2, pop(), 0.8)
ev(T["não"], scratch(), 0.7); ev(T["queimar"] - 0.1, fire(), 0.7); ev(T["queimar"] + 0.65, stamp(), 0.9); ev(T["queimar"] + 0.7, pssh(), 0.5)
ev(T["funcionar"], ding(), 0.5)
ev(T["controle"], pop(), 0.8)
for i in range(4): ev(T["desafio"] + 0.18 * i, blip(500 + 150 * i), 0.6)
ev(T["gradualmente"], sparkle(), 0.6)
ev(T["me"] - 0.5, riser(0.5), 0.5); ev(T["siga"], confetti(), 0.8); ev(T["siga"] + 0.05, fanfare(), 0.55)

# nível de cada efeito: RMS ~13 dB abaixo do RMS da voz falada
vact = voice[np.abs(voice) > 0.02]
vrms = np.sqrt(np.mean(vact ** 2))
sfx = np.zeros(N)
for t0, x, g in EV:
    x = np.asarray(x, float); r = np.sqrt(np.mean(x[np.abs(x) > 0.05 * np.abs(x).max()] ** 2)) + 1e-9
    add(sfx, x / r * vrms * 10 ** (-13 / 20) * g, t0)

meter = pyln.Meter(SR)
lv = meter.integrated_loudness(voice[:, None].repeat(2, 1))
lm = meter.integrated_loudness(music)
music *= 10 ** ((lv - 14 - lm) / 20)
print("voz LUFS", round(lv, 1), "música ajustada para", round(lv - 14, 1))
mix = voice[:, None] + music + sfx[:, None]
lmix = meter.integrated_loudness(mix)
mix *= 10 ** ((-14 - lmix) / 20)
# limitador simples (pico <= -1.2 dBFS, ~ -1 dBTP)
thr = 10 ** (-1.5 / 20)
peak = np.abs(mix).max(1)
g = np.minimum(1, thr / np.maximum(peak, 1e-9))
g = nd.minimum_filter1d(g, int(0.004 * SR))
g = ss.lfilter([1 - 0.9995], [1, -0.9995], g - 1) + 1
g = np.minimum(g, nd.minimum_filter1d(np.minimum(1, thr / np.maximum(peak, 1e-9)), 32))
mix *= g[:, None]
fo = int(0.2 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
print("final LUFS", round(meter.integrated_loudness(mix), 2), "pico dBFS", round(20 * np.log10(np.abs(mix).max()), 2))
wf.write("mix.wav", SR, (mix * 32767).astype(np.int16))
