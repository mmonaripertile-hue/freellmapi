# Trilha por síntese + efeitos sonoros + mixagem (voz intacta). Usa os tempos de video.py.
import math, subprocess, numpy as np
import video as V
from video import ws, T, DUR, batida

SR = 48000
n = int(DUR * SR)
rng = np.random.RandomState(1)

def voz():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "voz.mp3", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32).copy()
    out = np.zeros(n, np.float32); out[:min(n, len(a))] = a[:n]
    return out

def env(N, a=0.005, d=0.3):
    t = np.arange(N) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)

def lp(x, fc):  # passa-baixa 1 polo simples (vetorizado via filtro IIR em loop curto -> usar scipy se houver)
    from scipy.signal import lfilter, butter
    b, a = butter(2, fc / (SR / 2)); return lfilter(b, a, x)
def hp(x, fc):
    from scipy.signal import lfilter, butter
    b, a = butter(2, fc / (SR / 2), "high"); return lfilter(b, a, x)
def bp(x, lo, hi):
    from scipy.signal import lfilter, butter
    b, a = butter(2, [lo / (SR / 2), hi / (SR / 2)], "band"); return lfilter(b, a, x)

def mtof(m): return 440 * 2 ** ((m - 69) / 12)

# ------------------------------------------------------------------ música (~92 BPM, ré menor, leve e saltitante)
def musica():
    L = np.zeros(n); R = np.zeros(n)
    bpm = 92; beat = 60 / bpm; bar = 4 * beat
    acordes = [[50, 53, 57, 60], [46, 50, 53, 57], [41, 45, 48, 53], [48, 52, 55, 60]]  # Dm7, Bbmaj7, F, C
    def add(sig, t0, pan=0.0, g=1.0):
        i = int(t0 * SR)
        if i >= n: return
        m = min(len(sig), n - i)
        L[i:i + m] += sig[:m] * g * (1 - pan) ; R[i:i + m] += sig[:m] * g * (1 + pan)
    def pluck(f, d=0.5):  # kalimba/marimba
        N = int(d * SR); tt = np.arange(N) / SR
        s = np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * f * 3.01 * tt) * np.exp(-tt * 30) + 0.12 * np.sin(2 * np.pi * f * 2 * tt)
        return s * env(N, 0.002, 0.22)
    def baixo(f, d):
        N = int(d * SR); tt = np.arange(N) / SR
        s = np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)
        return s * np.minimum(1, tt / 0.01) * np.exp(-tt / 0.6)
    def kick():
        N = int(0.25 * SR); tt = np.arange(N) / SR
        return np.sin(2 * np.pi * (45 * tt + 60 * (1 - np.exp(-tt * 30)) / 30)) * np.exp(-tt * 14)
    def shaker():
        N = int(0.06 * SR); return hp(rng.randn(N), 6000) * env(N, 0.004, 0.025)
    def snap():
        N = int(0.12 * SR); tt = np.arange(N) / SR
        return (bp(rng.randn(N), 1500, 5000) * 0.8 + np.sin(2 * np.pi * 220 * tt) * 0.3) * env(N, 0.001, 0.04)
    padrao = [0, 2, 1, 3, 2, 1, 3, 2]  # índices do arpejo em colcheias
    t = 0.0; k = 0
    while t < DUR:
        ac = acordes[k % 4]
        # pad suave
        N = int(bar * SR); tt = np.arange(N) / SR
        pad = sum(np.sin(2 * np.pi * mtof(m + 12) * tt * (1 + dt)) for m in ac[1:] for dt in (-0.002, 0.002))
        pad = lp(pad, 1800) * np.minimum(1, tt / 0.4) * np.minimum(1, (bar - tt) / 0.4)
        add(pad * 0.035, t, 0.0)
        for e in range(8):
            sw = 0.035 if e % 2 else 0.0
            nota = ac[padrao[e]] + 24
            add(pluck(mtof(nota)) * 0.16, t + e * beat / 2 + sw, -0.4 if e % 2 else 0.4)
            add(shaker() * (0.05 if e % 2 else 0.03), t + e * beat / 2 + sw, 0.3)
        add(baixo(mtof(ac[0] - 12), beat * 1.5) * 0.30, t)
        add(baixo(mtof(ac[0] - 12), beat * 0.5) * 0.22, t + beat * 1.5 + 0.03)
        add(baixo(mtof(ac[2] - 12), beat * 1.0) * 0.25, t + beat * 2.5)
        for b in range(4):
            if b in (0, 2): add(kick() * 0.30, t + b * beat)
            else: add(snap() * 0.10, t + b * beat)
        # melodia curta a cada 2 compassos (assobio leve)
        if k % 2 == 1:
            for j, (dm, dur) in enumerate([(0, 0.5), (2, 0.5), (3, 1.0)]):
                f = mtof(ac[0] + 24 + dm); N = int(dur * beat * SR); tt = np.arange(N) / SR
                s = np.sin(2 * np.pi * f * tt + 0.6 * np.sin(2 * np.pi * 5.5 * tt)) * np.minimum(1, tt / 0.04) * np.minimum(1, (N / SR - tt) / 0.06)
                add(s * 0.05, t + 2 * beat + sum(d for _, d in [(0, 0.5), (2, 0.5), (3, 1.0)][:j]) * beat, 0.2)
        t += bar; k += 1
    m = np.stack([L, R])
    fade = np.ones(n); fo = int(0.5 * SR); fade[-fo:] = np.linspace(1, 0, fo); fade[:int(0.03 * SR)] = np.linspace(0, 1, int(0.03 * SR))
    return lp(m, 9000) * fade

# ------------------------------------------------------------------ efeitos
def tom(f0, f1, d, tipo="sin", dec=None):
    N = int(d * SR); tt = np.arange(N) / SR
    f = np.geomspace(f0, f1, N) if f0 > 0 and f1 > 0 else np.linspace(f0, f1, N)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) if tipo == "sin" else np.sign(np.sin(ph)) * 0.5 if tipo == "sq" else (2 * ((ph / (2 * np.pi)) % 1) - 1)
    return s * (env(N, 0.004, dec) if dec else np.minimum(1, tt / 0.005) * np.minimum(1, (d - tt) / 0.02))
def ruido(d, lo, hi, a=0.01, dec=0.2):
    N = int(d * SR); return bp(rng.randn(N), lo, hi) * env(N, a, dec)
def whoosh(d=0.35, sobe=True):
    N = int(d * SR); tt = np.arange(N) / SR
    x = rng.randn(N); out = np.zeros(N); seg = N // 16
    for i in range(16):
        fc = 400 + 3000 * ((i / 16) if sobe else (1 - i / 16))
        out[i * seg:(i + 1) * seg] = bp(x[i * seg:(i + 1) * seg + 0], fc * 0.6, fc * 1.4)[:seg]
    return out * np.sin(np.pi * tt / d) ** 2
def popn():
    s = tom(1100, 380, 0.09, dec=0.035); return s
def ding(f=1760):
    N = int(0.9 * SR); tt = np.arange(N) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 6)) * env(N, 0.002, 0.35)
def sparkle():
    out = np.zeros(int(0.7 * SR))
    for k in range(7):
        d = ding(2000 + 300 * k)[:int(0.3 * SR)] * 0.5; i = int(k * 0.06 * SR); out[i:i + len(d)] += d[:len(out) - i]
    return out
def boom():
    N = int(1.0 * SR); tt = np.arange(N) / SR
    return (np.sin(2 * np.pi * (40 * tt + 80 * (1 - np.exp(-tt * 12)) / 12)) * np.exp(-tt * 3.5) + 0.4 * lp(rng.randn(N), 300) * np.exp(-tt * 8))
def buzzer():
    N = int(0.35 * SR); tt = np.arange(N) / SR
    return lp(np.sign(np.sin(2 * np.pi * 140 * tt)) + np.sign(np.sin(2 * np.pi * 147 * tt)), 2500) * 0.5 * np.minimum(1, (0.35 - tt) / 0.03)
def boing(f=300):
    N = int(0.5 * SR); tt = np.arange(N) / SR
    f_ = f * (1 + 0.8 * np.exp(-tt * 8)) * (1 + 0.15 * np.sin(2 * np.pi * 14 * tt) * np.exp(-tt * 4))
    return np.sin(2 * np.pi * np.cumsum(f_) / SR) * env(N, 0.003, 0.25)
def bonk():
    N = int(0.25 * SR); tt = np.arange(N) / SR
    return (np.sin(2 * np.pi * 520 * tt) + 0.6 * np.sin(2 * np.pi * 1340 * tt)) * env(N, 0.001, 0.05) + 0.4 * ruido(0.25, 800, 3000, 0.001, 0.02)
def assobio_cai(d=0.62):
    return tom(2400, 700, d, dec=None) * 0.6
def heartbeat():
    N = int(0.18 * SR); tt = np.arange(N) / SR
    return np.sin(2 * np.pi * 55 * tt) * env(N, 0.004, 0.06)
def riser(d):
    N = int(d * SR); tt = np.arange(N) / SR
    s = tom(200, 900, d) * 0.5 + bp(rng.randn(N), 1000, 6000) * 0.25
    return s * (tt / d) ** 2
def squish():
    N = int(0.18 * SR); tt = np.arange(N) / SR
    return lp(rng.randn(N), 900) * env(N, 0.01, 0.06) + 0.5 * tom(180, 90, 0.18, dec=0.06)
def tic():
    return ruido(0.04, 3000, 8000, 0.0005, 0.008) + 0.4 * tom(2500, 2500, 0.04, dec=0.006)
def scratch():
    N = int(0.45 * SR); tt = np.arange(N) / SR
    f = 600 + 500 * np.sin(2 * np.pi * 3.2 * tt)
    return bp(rng.randn(N), 400, 3000) * np.abs(np.sin(2 * np.pi * np.cumsum(f) / SR / 40)) * np.minimum(1, (0.45 - tt) / 0.05) * 1.6
def snore():
    N = int(1.0 * SR); tt = np.arange(N) / SR
    am = np.sin(np.pi * tt) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 28 * tt))
    return lp(rng.randn(N), 500) * am * 1.5
def powerdown():
    return tom(900, 120, 0.7, "sq", dec=0.5) * 0.5
def stretch(d=1.1):
    N = int(d * SR); tt = np.arange(N) / SR
    f = 250 + 500 * tt / d + 40 * np.sin(2 * np.pi * 9 * tt)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3 + np.sin(2 * np.pi * np.cumsum(f) / SR)
    return lp(s, 2500) * np.minimum(1, tt / 0.05) * np.minimum(1, (d - tt) / 0.05) * 0.7
def plop():
    return tom(200, 900, 0.12, dec=0.06)
def mosca(d=1.0):
    N = int(d * SR); tt = np.arange(N) / SR
    f = 210 + 30 * np.sin(2 * np.pi * 3 * tt)
    return lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 1500) * 0.25 * np.sin(np.pi * tt / d)
def fanfarra():
    out = np.zeros(int(1.6 * SR))
    for (t0, notas, d) in [(0, [62, 66, 69], 0.14), (0.16, [62, 66, 69], 0.14), (0.32, [67, 71, 74], 0.9)]:
        N = int(d * SR); tt = np.arange(N) / SR
        s = sum((2 * ((mtof(m) * tt) % 1) - 1) for m in notas)
        s = lp(s, 3500) * np.minimum(1, tt / 0.02) * np.exp(-tt / (d * 1.2)) * (1 + 0.1 * np.sin(2 * np.pi * 6 * tt))
        i = int(t0 * SR); out[i:i + N] += s
    return out * 0.4
def confete_pop():
    r = ruido(0.3, 1500, 9000, 0.001, 0.06); r[:int(0.2 * SR)] += 0.6 * tom(400, 120, 0.2, dec=0.08); return r

# ------------------------------------------------------------------ partitura dos efeitos (tempo, som, ganho relativo)
def partitura():
    E = []
    a = E.append
    a((0.0, boom(), 1.0)); a((0.0, whoosh(0.5, False), 0.5))
    a((ws("varizes"), popn(), 0.6))
    for k in range(3): a((ws("pernas") - 0.25 + 0.12 * k, boing(260 + 90 * k), 0.55))
    a((T["B"] - 0.15, whoosh(0.35), 0.7))
    a((ws("subir"), riser(ws("coração") - ws("subir")), 0.5))
    t = T["B"]; per = 60 / 78
    while t < T["C"]:
        k = math.ceil(t / per) * per
        if k < T["C"]: a((k, heartbeat(), 0.6)); a((k + 0.22 * per, heartbeat(), 0.4))
        t = k + per
    a((ws("enfrentando"), popn(), 0.5)); a((ws("gravidade") + 0.1, whoosh(0.5, False), 0.5))
    a((ws("gravidade") - 0.3, assobio_cai(0.62), 0.35)); a((ws("gravidade") + 0.32, bonk(), 0.9)); a((ws("gravidade") + 0.36, boing(420), 0.5))
    a((ws("bomba"), popn(), 0.6)); a((ws("própria") - 0.3, whoosh(0.4), 0.6)); a((ws("própria"), buzzer(), 0.5))
    a((T["C"] - 0.1, whoosh(0.35, False), 0.6)); a((ws("panturrilhas"), popn(), 0.6))
    t = ws("caminha")
    while t < T["E"] - 0.2:
        a((t + 0.15, squish(), 0.7)); t += 1.0
    a((ws("cima", 19), sparkle(), 0.5))
    a((T["E"] - 0.1, whoosh(0.35), 0.6)); a((ws("válvulas") + 0.1, popn(), 0.6))
    te = T["E"]; k = 0
    while te + k * 1.6 + 0.88 < ws("volte"):
        a((te + k * 1.6 + 0.88, tic(), 0.6)); k += 1
    a((ws("volte"), bonk(), 0.5)); a((ws("baixo"), ding(), 0.55)); a((ws("baixo") + 0.25, whoosh(0.35, False), 0.5))
    a((T["F"] - 0.05, scratch(), 0.8))
    a((ws("sentado") - 0.3, popn(), 0.45))
    th = ws("horas", 27)
    for k in range(8): a((th + k * 1.6 / 7, tic(), 0.5))
    a((ws("parado") + 0.4, snore(), 0.45))
    a((ws("essa", 30), whoosh(1.2), 0.5)); a((ws("menos", 31), powerdown(), 0.5))
    a((T["G1"] - 0.1, whoosh(0.35, False), 0.6)); a((ws("aumenta"), riser(0.9), 0.5)); a((ws("aumenta") + 0.15, popn(), 0.6))
    a((T["G1b"] - 0.1, whoosh(0.35), 0.5)); a((ws("tempo") - 0.1, popn(), 0.5))
    a((T["G2"] - 0.1, whoosh(0.35, False), 0.6)); a((ws("corretamente"), buzzer(), 0.55)); a((ws("corretamente"), bonk(), 0.4))
    a((ws("retorna"), tom(900, 200, 0.5, dec=0.3), 0.4)); a((ws("retorna"), popn(), 0.5))
    a((T["H2"] - 0.05, whoosh(0.3), 0.5)); a((ws("dilatarem") - 0.1, stretch(0.8), 0.45)); a((ws("dilatarem"), boing(200), 0.7))
    a((ws("inchadas") - 0.1, stretch(0.7), 0.4)); a((ws("inchadas"), boing(170), 0.6)); a((ws("tortuosas"), boing(240), 0.6)); a((ws("tortuosas"), popn(), 0.5))
    a((T["I"] - 0.1, whoosh(0.45), 0.6)); a((ws("visíveis"), sparkle(), 0.4))
    a((T["J"] - 0.1, whoosh(0.35, False), 0.6))
    for w, f in (("genética", 1568), ("idade", 1760), ("gravidez", 1976)): a((ws(w), popn(), 0.5)); a((ws(w) + 0.05, ding(f)[:int(0.4 * SR)], 0.3))
    a((T["K1"] - 0.1, whoosh(0.35), 0.6)); a((ws("principalmente"), popn(), 0.5))
    a((T["K2"] - 0.1, whoosh(0.4, False), 0.6)); a((ws("sangue", 61), riser(ws("coração", 63) - ws("sangue", 61)), 0.5))
    a((ws("coração", 63), heartbeat(), 1.0)); a((ws("coração", 63) + 0.2, heartbeat(), 0.7)); a((ws("coração", 63), sparkle(), 0.45))
    a((T["L"] - 0.1, whoosh(0.3), 0.6)); a((ws("vídeo", 65.9), whoosh(1.0), 0.6)); a((ws("aquele", 66), popn(), 0.5))
    a((ws("trabalha", 67) - 0.4, riser(1.3), 0.4)); a((ws("dia", 67.9), popn(), 0.5))
    tdia = ws("dia", 67.9) + 0.5
    for k in range(4): a((tdia + k * 0.75, heartbeat(), 0.6)); a((tdia + k * 0.75 + 0.18, heartbeat(), 0.4))
    a((T["M"] - 0.1, whoosh(0.4, False), 0.7)); a((T["M"] + 0.1, popn(), 0.5)); a((ws("Tia", 74.5), popn(), 0.45))
    a((ws("besteira"), plop(), 0.6)); a((ws("besteira"), mosca(1.2), 0.5)); a((ws("besteira") + 0.2, buzzer()[:int(0.2 * SR)], 0.35))
    tz = ws("Me", 78)
    a((tz - 0.1, whoosh(0.4), 0.6)); a((tz, confete_pop(), 0.7)); a((tz + 0.05, fanfarra(), 0.75))
    return E

def rms(x): return float(np.sqrt(np.mean(np.square(x)) + 1e-12))

def mixar():
    v = voz()
    ativo = np.abs(v) > 0
    # RMS da voz só nos trechos com fala (janelas de 50 ms acima de -45 dBFS)
    w = int(0.05 * SR); fr = v[: len(v) // w * w].reshape(-1, w); r = np.sqrt((fr ** 2).mean(1))
    v_rms = float(np.sqrt(np.mean(r[r > 10 ** (-45 / 20)] ** 2)))
    mus = musica()
    mus *= (v_rms * 10 ** (-14 / 20)) / rms(mus)          # música 14 dB abaixo da voz, do começo ao fim
    fx = np.zeros(n)
    alvo_fx = v_rms * 10 ** (-11 / 20)                     # efeitos ~11-12 dB abaixo da voz (acima da música)
    for t0, s, g in partitura():
        s = np.asarray(s, float)
        pk = np.sqrt(np.max(np.convolve(s ** 2, np.ones(2400) / 2400, "same")) + 1e-12)
        s = s / pk * alvo_fx * 1.6 * g
        i = int(max(0, t0) * SR); m = min(len(s), n - i)
        if m > 0: fx[i:i + m] += s[:m]
    mix = np.stack([v + fx * 0.95 + mus[0], v + fx * 1.05 + mus[1]])
    fo = int(0.2 * SR); mix[:, -fo:] *= np.linspace(1, 0, fo)
    import pyloudnorm as pyln
    meter = pyln.Meter(SR); lu = meter.integrated_loudness(mix.T)
    mix *= 10 ** ((-14 - lu) / 20)
    pk = np.max(np.abs(mix))
    lim = 10 ** (-1.2 / 20)
    if pk > lim:  # limitador suave (soft clip) só nos picos
        mix = np.where(np.abs(mix) > lim * 0.8, np.sign(mix) * (lim * 0.8 + (lim * 0.2) * np.tanh((np.abs(mix) - lim * 0.8) / (lim * 0.2))), mix)
    print("LUFS antes", round(lu, 2), "depois", round(meter.integrated_loudness(mix.T), 2), "pico", round(20 * np.log10(np.max(np.abs(mix))), 2))
    print("musica vs voz dB", round(20 * np.log10(rms(mus) / v_rms), 1))
    (mix.T.astype(np.float32)).tofile("mix.f32")


if __name__ == "__main__":
    mixar()
