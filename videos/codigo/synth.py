"""Sintetiza trilha (pop leve, ~110 BPM) e efeitos sonoros. Sem custo, tudo por código."""
import numpy as np, wave, os
from scipy import signal
SR = 44100
OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)

def save(name, x, sr=SR):
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1: x = np.stack([x, x], 1)
    pk = np.max(np.abs(x)) or 1
    x = x / pk * 0.89
    with wave.open(os.path.join(OUT, name), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def t_(d): return np.arange(int(d * SR)) / SR
def env_ad(n, a=0.005, d=0.2, sus=0.0):
    t = np.arange(n) / SR
    e = np.minimum(t / max(a, 1e-4), 1) * (sus + (1 - sus) * np.exp(-np.maximum(t - a, 0) / d))
    return e
def bp(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, 'lowpass', fs=SR, output='sos'), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, 'highpass', fs=SR, output='sos'), x)
def chirp(f0, f1, d, kind='exp'):
    t = t_(d)
    if kind == 'exp': f = f0 * (f1 / f0) ** (t / d)
    else: f = f0 + (f1 - f0) * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def tvbp(x, f0, f1, q=2.0, kind='exp'):
    # filtro passa-banda variável (varredura) por blocos
    n = len(x); out = np.zeros(n); B = 256
    for i in range(0, n, B):
        u = i / n
        f = f0 * (f1 / f0) ** u if kind == 'exp' else f0 + (f1 - f0) * u
        b, a = signal.iirpeak(min(f, SR / 2 - 100), q, fs=SR)
        out[i:i + B] = signal.lfilter(b, a, x[i:i + B])
    return out

# ---------------- EFEITOS ----------------
def whoosh(d=0.45, f0=300, f1=3000):
    n = int(d * SR); x = rng.standard_normal(n)
    y = tvbp(x, f0, f1, 1.2); e = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.6
    return y * e
def pop():
    d = 0.09; t = t_(d); f = 900 * np.exp(-t * 28) + 250
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), .002, .03)
    return y + 0.15 * hp(rng.standard_normal(len(t)), 3000) * env_ad(len(t), .001, .004)
def ding(notes=(1318.5, 1760.0), gap=0.09):
    out = np.zeros(int((gap * len(notes) + 0.9) * SR))
    for i, f in enumerate(notes):
        t = t_(0.9); y = (np.sin(2*np.pi*f*t) + .35*np.sin(2*np.pi*2*f*t) + .12*np.sin(2*np.pi*3.01*f*t)) * env_ad(len(t), .002, .22)
        s = int(i * gap * SR); out[s:s + len(t)] += y
    return out
def buzzer():
    t = t_(0.42); f = 180 - 60 * t / .42
    y = signal.square(2 * np.pi * np.cumsum(f) / SR) * (1 + .3*np.sin(2*np.pi*14*t))
    return lp(y, 1800) * env_ad(len(t), .005, .5, .6) * np.minimum(1, (0.42 - t) / .05)
def clank():
    t = t_(0.7); y = np.zeros(len(t))
    for f, a, d in [(523, 1, .25), (1311, .6, .18), (2190, .45, .12), (3480, .3, .08), (812, .5, .3)]:
        y += a * np.sin(2*np.pi*f*t + rng.random()*6) * np.exp(-t / d)
    y += .5 * bp(rng.standard_normal(len(t)), 1500, 6000) * np.exp(-t / .02)
    return y
def thud():
    t = t_(0.35); f = 120 * np.exp(-t * 9) + 45
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t / .09) + .3*lp(rng.standard_normal(len(t)), 400)*np.exp(-t/.03)
def ring():
    out = np.zeros(int(1.6 * SR)); mel = [1318.5, 1568, 1975.5, 1568, 1318.5, 1568, 1975.5, 2349]
    for i, f in enumerate(mel):
        t = t_(0.16); y = (np.sin(2*np.pi*f*t) + .3*np.sin(2*np.pi*2*f*t)) * env_ad(len(t), .003, .07)
        s = int(i * 0.1 * SR + (0.3 * SR if i >= 4 else 0)); out[s:s+len(t)] += y
    return out
def powerdown():
    t = t_(0.8); y = chirp(900, 90, .8) + .4 * signal.sawtooth(2*np.pi*np.cumsum(450*(0.1)**(t/.8))/SR)
    return lp(y, 2500) * np.minimum(1, (0.8 - t) / .2) * env_ad(len(t), .01, 2, 1)
def coin():
    out = np.zeros(int(0.55 * SR))
    for i, (f, d) in enumerate([(987.8, .07), (1318.5, .45)]):
        t = t_(d); y = signal.square(2*np.pi*f*t, .5) * env_ad(len(t), .001, d * .6, .2 if i else .9)
        s = int(i * 0.07 * SR); out[s:s+len(t)] += lp(y, 5000)
    return out
def tick(n=8, step=0.25):
    out = np.zeros(int((n * step + .05) * SR))
    for i in range(n):
        t = t_(0.03); y = bp(rng.standard_normal(len(t)), 2500, 7000) * np.exp(-t / .004)
        y += .4 * np.sin(2*np.pi*(1800 if i % 2 else 1400)*t) * np.exp(-t / .006)
        s = int(i * step * SR); out[s:s+len(t)] += y
    return out
def flame():
    d = 0.9; n = int(d * SR); x = rng.standard_normal(n)
    y = lp(x, 900) * np.minimum(1, t_(d) / .12) * np.exp(-t_(d) / .5)
    w = tvbp(x, 400, 1600, 1.5) * np.sin(np.pi*np.linspace(0, 1, n))**2 * .6
    cr = np.zeros(n)
    for _ in range(14):
        s = rng.integers(0, n - 800); cr[s:s+400] += hp(rng.standard_normal(400), 2000) * np.exp(-np.arange(400) / 60) * rng.random()
    return y + w + .5 * cr
def bubbles(d=1.0, k=14):
    n = int(d * SR); out = np.zeros(n)
    for i in range(k):
        dd = .06; t = t_(dd); f0 = 300 + 900 * i / k + rng.random() * 200
        y = np.sin(2*np.pi*np.cumsum(f0 * (1 + 2.5 * t / dd)) / SR) * env_ad(len(t), .003, .02)
        s = int((i / k) * (d - .08) * SR); out[s:s+len(t)] += y * (.6 + .4 * rng.random())
    return out
def boing():
    t = t_(0.5); f = 180 + 260 * (1 - np.exp(-t * 10)) + 40 * np.sin(2*np.pi*16*t) * np.exp(-t * 4)
    return np.sin(2*np.pi*np.cumsum(f)/SR) * env_ad(len(t), .005, .18)
def riser():
    d = .5; n = int(d * SR); x = rng.standard_normal(n)
    y = tvbp(x, 200, 5000, 1.4) * (np.linspace(0, 1, n) ** 2)
    hit = np.zeros(int(.25 * SR)); tt = t_(.25); hit += np.sin(2*np.pi*np.cumsum(140*np.exp(-tt*12)+50)/SR)*np.exp(-tt/.06)
    return np.concatenate([y, hit * .9])
def sparkle(d=0.8, k=16):
    n = int(d * SR); out = np.zeros(n)
    for i in range(k):
        f = rng.choice([2093, 2349, 2637, 3136, 3520, 4186]); t = t_(.25)
        y = np.sin(2*np.pi*f*t) * env_ad(len(t), .002, .07)
        s = int(rng.random() * (d - .25) * SR); out[s:s+len(t)] += y * rng.random()
    return out
def powerup():
    t = t_(0.6); f = 200 * (8) ** (t / .6)
    y = signal.sawtooth(2*np.pi*np.cumsum(f)/SR) * .5 + np.sin(2*np.pi*np.cumsum(f*1.5)/SR) * .5
    z = bp(rng.standard_normal(len(t)), 2000, 8000) * (np.sin(2*np.pi*30*t) > .3) * .4
    return lp(y + z, 6000) * env_ad(len(t), .02, 1, 1) * np.minimum(1, (0.6 - t) / .08)
def creak():
    t = t_(0.5); f = 220 + 50 * np.sin(2*np.pi*3*t)
    y = signal.sawtooth(2*np.pi*np.cumsum(f)/SR) * (np.sin(2*np.pi*35*t) > 0) * .3
    y = bp(y, 400, 2500) * np.sin(np.pi*t/.5)
    th = np.concatenate([np.zeros(int(.38*SR)), thud()])[:len(t) + int(.3*SR)]
    y = np.concatenate([y, np.zeros(len(th) - len(y))])
    return y + .8 * th
def boop():
    out = np.zeros(int(.35 * SR))
    for i, f in enumerate([660, 990]):
        t = t_(.14); y = np.sin(2*np.pi*f*(1 + .15*t/.14)*t) * env_ad(len(t), .004, .06)
        s = int(i * .11 * SR); out[s:s+len(t)] += y
    return out
def swish():
    d = .22; n = int(d * SR); y = tvbp(rng.standard_normal(n), 1500, 5000, 1.0)
    return y * np.sin(np.pi*np.linspace(0, 1, n)) ** 2
def treadmill(d=4.0):
    n = int(d * SR); t = t_(d)
    hum = (np.sin(2*np.pi*95*t) + .4*np.sin(2*np.pi*190*t)) * .25 + .15 * lp(rng.standard_normal(n), 300)
    steps = np.zeros(n)
    for k in range(int(d / .42)):
        tt = t_(.12); y = lp(rng.standard_normal(len(tt)), 700) * np.exp(-tt / .025) + .6*np.sin(2*np.pi*80*tt)*np.exp(-tt/.04)
        s = int(k * .42 * SR); steps[s:s+len(tt)] += y * (.8 if k % 2 else 1)
    return hum + steps

FX = dict(whoosh=whoosh(), pop=pop(), ding=ding(), buzzer=buzzer(), clank=clank(), thud=thud(), ring=ring(),
          powerdown=powerdown(), coin=coin(), tick=tick(), flame=flame(), bubbles=bubbles(), boing=boing(),
          riser=riser(), sparkle=sparkle(), powerup=powerup(), creak=creak(), boop=boop(), swish=swish(),
          treadmill=treadmill(), dingup=ding((1046.5, 1318.5, 1568.0), .08))
for k, v in FX.items(): save(f'fx_{k}.wav', v)

# ---------------- TRILHA ----------------
BPM = 110; beat = 60 / BPM; DUR = 80.0
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
def add(x, t0, pan=0.0, g=1.0):
    s = int(t0 * SR); e = min(N, s + len(x))
    if e <= s: return
    L[s:e] += x[:e - s] * g * (1 - max(pan, 0)); R[s:e] += x[:e - s] * g * (1 + min(pan, 0))
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
def pluck(m, d=0.35):
    f = mtof(m); t = t_(d)
    y = signal.sawtooth(2*np.pi*f*t) * .5 + signal.square(2*np.pi*f*t*1.003, .3) * .3
    y = lp(y, 2600) * env_ad(len(t), .003, .11)
    return y
def marimba(m, d=0.5):
    f = mtof(m); t = t_(d)
    return (np.sin(2*np.pi*f*t) * np.exp(-t/.18) + .3*np.sin(2*np.pi*4*f*t)*np.exp(-t/.03))
def bass(m, d):
    f = mtof(m); t = t_(d)
    y = np.sin(2*np.pi*f*t) + .25*np.sin(2*np.pi*2*f*t) + .1*signal.sawtooth(2*np.pi*f*t)
    return lp(y, 600) * env_ad(len(t), .006, d * .7, .5) * np.minimum(1, (d - t) / .02)
def kick():
    t = t_(.3); f = 150 * np.exp(-t * 30) + 48
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t / .12) + .15*hp(rng.standard_normal(len(t)), 2000)*np.exp(-t/.003)
def clap():
    t = t_(.2); x = bp(rng.standard_normal(len(t)), 900, 4000)
    e = sum(np.exp(-np.maximum(t - o, 0) / .008) * (t >= o) for o in (0, .01, .02)) + np.exp(-np.maximum(t - .03, 0) / .06) * (t >= .03)
    return x * e * .6
def hat(open_=False):
    t = t_(.12 if open_ else .05); return hp(rng.standard_normal(len(t)), 7000) * np.exp(-t / (.05 if open_ else .012))
# progressão em Dó: C  G  Am  F (2 compassos cada? 1 compasso cada)
prog = [(48, [60, 64, 67, 72]), (43, [59, 62, 67, 71]), (45, [57, 60, 64, 69]), (41, [57, 60, 65, 69])]
K, C, H, HO = kick(), clap(), hat(), hat(True)
bar = 4 * beat; nbars = int(DUR / bar) + 1
side = np.ones(N)
for b in range(nbars):
    t0 = b * bar; root, ch = prog[b % 4]
    sec = 0 if b < 4 else (1 if b < nbars - 4 else 2)   # intro leve, corpo, final
    for q in range(4):
        tq = t0 + q * beat
        if sec >= 1 or q in (0, 2):
            add(K, tq, 0, .9)
            s = int(tq * SR); e = min(N, s + int(.18 * SR))
            if e > s: side[s:e] = np.minimum(side[s:e], .55 + .45 * np.linspace(0, 1, e - s))
        if q in (1, 3) and sec >= 1: add(C, tq, .1, .55)
        add(H, tq + beat / 2, -.3, .25); add(H, tq, -.3, .12)
        if q == 3: add(HO, tq + beat / 2, -.3, .15)
    # baixo em colcheias
    for e8 in range(8):
        m = root - 12 + (12 if e8 in (3, 7) else 0)
        add(bass(m, beat / 2 * .9), t0 + e8 * beat / 2, 0, .55)
    # arpejo plucked em semicolcheias
    pat = [0, 2, 1, 3, 2, 1, 3, 2, 0, 2, 1, 3, 2, 3, 1, 2]
    for i, p in enumerate(pat):
        if sec == 0 and i % 2: continue
        add(pluck(ch[p] + 12), t0 + i * beat / 4, .35 if i % 2 else -.35, .22)
    # marimba melodia simples
    mel = [[72, None, 74, 76], [74, None, 71, None], [72, None, 69, 72], [77, 76, 74, None]][b % 4]
    if sec >= 1:
        for q, m in enumerate(mel):
            if m: add(marimba(m), t0 + q * beat, .15, .35)
L *= side; R *= side
fade = np.minimum(1, np.minimum(np.arange(N) / (1.0 * SR), (N - np.arange(N)) / (2.5 * SR)))
mus = np.stack([L * fade, R * fade], 1)
mus = mus + 0.12 * np.stack([lp(np.roll(mus[:, 1], int(.023 * SR)), 3000), lp(np.roll(mus[:, 0], int(.031 * SR)), 3000)], 1)
save('music.wav', mus)
print('ok', list(FX))
