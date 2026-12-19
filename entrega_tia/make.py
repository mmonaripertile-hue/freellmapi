"""Mergulho na cadeira 30 dias — Tia Nastácia. Um único script: quadros (SVG->PNG), som, música, mix e ffmpeg.
uso: python3 make.py [preview t1,t2,...]"""
import json, math, os, random, subprocess, sys
from multiprocessing import Pool
import numpy as np
import scipy.io.wavfile as wf
from PIL import ImageFont
import core as K
import tia_nastacia as T

FPS = 30
W, H = 1080, 1920
WORDS = json.load(open("words.json"))
DUR = round(WORDS[-1][2] + 1.0, 2)          # termina ~1 s depois da última palavra
NF = int(DUR * FPS)
OUT = "frames"

# ===================== utilidades de tempo / easing =====================
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def lin(t, a, b): return cl((t - a) / (b - a)) if b > a else float(t >= a)
def eio(x): x = cl(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout(x): x = cl(x); return 1 - (1 - x) ** 3
def back(x, s=1.7): x = cl(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def ant(x, s=1.2):                              # antecipação + leve overshoot (easeInOutBack)
    x = cl(x); c = s * 1.525
    return ((2 * x) ** 2 * ((c + 1) * 2 * x - c)) / 2 if x < .5 else ((2 * x - 2) ** 2 * ((c + 1) * (x * 2 - 2) + c) + 2) / 2
def mix(a, b, k): return a + (b - a) * k
def pop(t, t0, d=.28): return back(lin(t, t0, t0 + d), 2.2) if t >= t0 else 0.0

# ===================== voz: envelope (sílabas) =====================
sr, vz = wf.read("voz16.wav"); vz = vz.astype(np.float32) / 32768
HOP = 160
_fr = np.lib.stride_tricks.sliding_window_view(np.pad(vz, (0, 512)), 512)[::HOP]
_sp = np.abs(np.fft.rfft(_fr * np.hanning(512), axis=1))
_f = np.fft.rfftfreq(512, 1 / sr)
_band = _sp[:, (_f > 250) & (_f < 3200)].sum(1)
_db = 20 * np.log10(_band + 1e-6)
_ref = np.percentile(_db, 97)
from scipy.ndimage import maximum_filter1d, minimum_filter1d, uniform_filter1d
_dbs = uniform_filter1d(_db, 3)
_lmax, _lmin = maximum_filter1d(_dbs, 31), minimum_filter1d(_dbs, 31)   # janela ~0,3 s: realça cada sílaba
_gate = np.clip((_dbs - (_ref - 34)) / 10, 0, 1)
ENV = np.clip((_dbs - _lmin) / np.maximum(_lmax - _lmin, 8), 0, 1) ** 1.1 * _gate * np.clip((_dbs - (_ref - 30)) / 14, 0.35, 1)  # 100 Hz
def env(t):
    i = int(t * 100); return float(ENV[max(0, i - 1):i + 2].mean()) if 0 <= i < len(ENV) else 0.0
SPEECH = []                                      # trechos de fala (palavras emendadas se pausa < 0.35 s)
for w, a, b in WORDS:
    if SPEECH and a - SPEECH[-1][1] < 0.35: SPEECH[-1][1] = b
    else: SPEECH.append([a, b])
_mouth = {}
_BOCA = None
def boca(n):
    """abertura final: pausas de menos de 4 quadros viram boca quase fechada (bolinha mínima), sem piscar arquinho."""
    global _BOCA
    if _BOCA is None:
        raw = [_boca_raw(i) for i in range(int(DUR * FPS) + 2)]
        i = 0
        while i < len(raw):
            if raw[i] is None:
                j = i
                while j < len(raw) and raw[j] is None: j += 1
                if j - i < 4 and i > 0 and j < len(raw): raw[i:j] = [0.0] * (j - i)
                i = j
            else: i += 1
        _BOCA = raw
    return _BOCA[n] if n < len(_BOCA) else None
def _boca_raw(n):
    """abertura 0..1 no ritmo das sílabas; None = calada (fecha nas pausas)."""
    if n in _mouth: return _mouth[n]
    t = n / FPS
    prev = _boca_raw(n - 1) if n > 0 else None
    inside = any(a - 0.03 <= t <= b + 0.05 for a, b in SPEECH)
    e = env(t)
    if not inside and e < 0.12: v = None
    else:
        v = max(e, (prev or 0) * 0.45)           # abre rápido, fecha suave
        v = 0.0 if v < 0.08 else v
    _mouth[n] = v
    return v

# ===================== legenda (palavra a palavra) =====================
KEY = {"braços", "mergulhos", "cadeira", "30", "tríceps", "trás", "firme", "estável", "primeira", "3", "8", "borda",
       "joelhos", "cotovelos", "lentamente", "empurre", "segunda", "12", "segredo", "lados", "terceira", "pernas",
       "calcanhares", "dificuldade", "quarta", "perna", "controle", "força", "resistência", "dor", "ombros",
       "interrompa", "nastácia", "siga", "academia", "aparelho"}
CAP = []
for w, a, b in WORDS:
    raw = w.strip(".,!;:")
    raw = "Nastácia" if raw.lower() in ("anastácia",) else raw
    disp = raw[:1].upper() + raw[1:]
    CAP.append((a, disp, raw.lower().strip("?") in KEY))
F_CAP = ImageFont.truetype("fonts/Rubik.ttf", 65)
F_CAP.set_variation_by_name("ExtraBold")
F_LAB = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 40)
F_LAB.set_variation_by_name if False else None
def tw(font, s): return font.getlength(s)
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")

def legenda(t):
    i = max([k for k, c in enumerate(CAP) if c[0] <= t + 1e-6] or [0])
    a, s, key = CAP[i]
    k = 0.9 + 0.1 * eout(lin(t, a, a + 0.1))
    w = tw(F_CAP, s) + 48
    col = "#E4830E" if key else "#1F2730"
    return (f'<g transform="translate(540,1398) scale({k:.3f})"><rect x="{-w/2:.1f}" y="-38" width="{w:.1f}" height="76" rx="14" fill="#FFFFFF"/>'
            f'<text x="0" y="23" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="65.3" fill="{col}">{esc(s)}</text></g>')

# ===================== efeitos sonoros (lista preenchida pelas cenas) =====================
SFX = []
def sfx(t, nome, g=1.0): SFX.append((round(t, 3), nome, g))

# ===================== elementos gráficos =====================
COR = {"verm": "#E8263A", "verde": "#22AA64", "roxo": "#7B4DE0", "azul": "#2FA4F0", "amar": "#FFC83B", "lar": "#F07918", "mar": "#0A1C54"}

def pilula(x, y, txt, cor, k=1.0, op=1.0, txt_cor="#FFFFFF", fs=40, ang=0):
    w = tw(F_LAB, txt) * fs / 40 + 44
    return (f'<g opacity="{op:.3f}" transform="translate({x:.1f},{y:.1f}) rotate({ang}) scale({k:.3f})">'
            f'<rect x="{-w/2:.1f}" y="-34" width="{w:.1f}" height="68" rx="34" fill="{cor}" stroke="#FFFFFF" stroke-width="6"/>'
            f'<text x="0" y="{fs*0.36:.1f}" text-anchor="middle" font-family="Inter" font-weight="700" font-size="{fs}" fill="{txt_cor}">{esc(txt)}</text></g>')

def rotulo(t, t0, t1, x, y, txt, cor, alvo=None, som=True):
    """Rótulo com pop (overshoot) e fade; linha fina até um ponto do corpo (alvo em tela)."""
    if t < t0 or t > t1 + 0.3: return ""
    if som and abs(t - t0) < 0.5 / FPS: pass
    k = pop(t, t0)
    op = 1 - lin(t, t1, t1 + 0.3)
    bob = 3 * math.sin(2 * math.pi * (t - t0) / 1.6)
    s = ""
    if alvo:
        ax, ay = alvo
        dl = eout(lin(t, t0 + 0.08, t0 + 0.35))
        ex, ey = mix(x, ax, dl), mix(y + bob, ay, dl)
        s += (f'<g opacity="{op:.3f}"><line x1="{x:.1f}" y1="{y+bob:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="#FFFFFF" stroke-width="4"/>'
              f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="{9*dl:.1f}" fill="#FFFFFF"/></g>')
    return s + pilula(x, y + bob, txt, cor, k, op)

def anel(t, t0, t1, x, y, r=46, cor="#FFC83B"):
    if not (t0 <= t <= t1 + 0.25): return ""
    k = pop(t, t0, 0.3) * (1 + 0.06 * math.sin(2 * math.pi * (t - t0) * 2.2))
    op = 1 - lin(t, t1, t1 + 0.25)
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*k:.1f}" fill="none" stroke="{cor}" stroke-width="8" opacity="{op:.3f}"/>'

def seta(t, t0, t1, x, y, para_baixo, cor, esc_=1.0):
    if not (t0 <= t <= t1 + 0.25): return ""
    k = pop(t, t0) * esc_
    op = 1 - lin(t, t1, t1 + 0.25)
    d = 14 * math.sin(2 * math.pi * (t - t0) * 1.6) * (1 if para_baixo else -1)
    rot = 180 if para_baixo else 0
    return (f'<g opacity="{op:.3f}" transform="translate({x:.1f},{y+d:.1f}) scale({k:.3f}) rotate({rot})">'
            f'<path d="M0,-70 L52,-10 L20,-10 L20,60 L-20,60 L-20,-10 L-52,-10 Z" fill="{cor}" stroke="#FFFFFF" stroke-width="7" stroke-linejoin="round"/></g>')

def icone(t, t0, t1, x, y, tipo, r=48):
    if not (t0 <= t <= t1 + 0.25): return ""
    k = pop(t, t0, 0.32)
    op = 1 - lin(t, t1, t1 + 0.25)
    if tipo == "ok":
        g = f'<circle r="{r}" fill="#22AA64" stroke="#FFF" stroke-width="7"/><path d="M-22,2 L-6,18 L24,-16" fill="none" stroke="#FFF" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>'
    else:
        g = f'<circle r="{r}" fill="#E8263A" stroke="#FFF" stroke-width="7"/><path d="M-17,-17 L17,17 M17,-17 L-17,17" stroke="#FFF" stroke-width="11" stroke-linecap="round"/>'
    return f'<g opacity="{op:.3f}" transform="translate({x:.1f},{y:.1f}) scale({k:.3f}) rotate({(1-k)*-30:.1f})">{g}</g>'

def calendario(t, t0, t1, dias, x=905, y=330):
    """dias = [(t, n), ...] o número rola para cima a cada troca."""
    if not (t0 <= t <= t1 + 0.2): return ""
    k = pop(t, t0) * (1 - lin(t, t1, t1 + 0.2))
    n_cur, n_prev, tc = dias[0][1], None, dias[0][0]
    for tt, n in dias:
        if t >= tt: n_prev, n_cur, tc = (n_cur if tt != dias[0][0] else None), n, tt
    r = eout(lin(t, tc, tc + 0.22)) if n_prev is not None else 1
    num = (f'<text x="0" y="{58-60*(1-r):.1f}" opacity="{r:.2f}" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="96" fill="#0A1C54">{n_cur}</text>')
    if n_prev is not None and r < 1:
        num += f'<text x="0" y="{58+60*r:.1f}" opacity="{1-r:.2f}" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="96" fill="#0A1C54">{n_prev}</text>'
    cid = "calc"
    return (f'<g transform="translate({x},{y}) scale({k:.3f}) rotate({-4*math.sin(t*1.3):.2f})">'
            f'<rect x="-82" y="-82" width="164" height="172" rx="22" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/>'
            f'<clipPath id="{cid}"><rect x="-80" y="-36" width="160" height="124"/></clipPath><g clip-path="url(#{cid})">{num}</g>'
            f'<path d="M-82,-60 Q-82,-82 -60,-82 L60,-82 Q82,-82 82,-60 L82,-36 L-82,-36 Z" fill="#E8263A" stroke="#0A1C54" stroke-width="6"/>'
            f'<text x="0" y="-48" text-anchor="middle" font-family="Inter" font-weight="800" font-size="30" fill="#FFF">DIA</text>'
            f'<rect x="-50" y="-98" width="14" height="30" rx="7" fill="#0A1C54"/><rect x="36" y="-98" width="14" height="30" rx="7" fill="#0A1C54"/></g>')

def semana_pill(t, t0, t1, n):
    if not (t0 <= t <= t1 + 0.2): return ""
    k = pop(t, t0) * (1 - lin(t, t1, t1 + 0.2))
    txt = f"SEMANA {n}"
    w = tw(F_LAB, txt) + 50
    return (f'<g transform="translate({60+w/2:.1f},330) scale({k:.3f})"><rect x="{-w/2:.1f}" y="-36" width="{w:.1f}" height="72" rx="20" fill="#F07918" stroke="#FFF" stroke-width="6"/>'
            f'<text x="0" y="14" text-anchor="middle" font-family="Inter" font-weight="800" font-size="40" fill="#FFF">{txt}</text></g>')

def titulo(t, t0, t1, txt):
    if not (t0 <= t <= t1 + 0.2): return ""
    k = pop(t, t0) * (1 - lin(t, t1, t1 + 0.2))
    w = tw(F_LAB, txt) + 56
    return (f'<g transform="translate(540,172) scale({k:.3f})"><rect x="{-w/2:.1f}" y="-34" width="{w:.1f}" height="68" rx="34" fill="#FFF" stroke="#111" stroke-width="3"/>'
            f'<text x="0" y="14" text-anchor="middle" font-family="Inter" font-weight="700" font-size="40" fill="#111">{esc(txt)}</text></g>')

def contador(t, t0, t1, n, tot):
    if not (t0 <= t <= t1 + 0.2): return ""
    k = pop(t, t0) * (1 - lin(t, t1, t1 + 0.2))
    return (f'<g transform="translate(925,1180) scale({k:.3f})">'
            f'<text x="0" y="0" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="120" fill="#FFC83B" stroke="#0A1C54" stroke-width="10" paint-order="stroke">{n}</text>'
            f'<text x="0" y="44" text-anchor="middle" font-family="Inter" font-weight="800" font-size="28" fill="#FFF">REPS / {tot}</text>'
            f'<rect x="-80" y="62" width="160" height="16" rx="8" fill="#0A1C54"/><rect x="-80" y="62" width="{160*cl(n/tot):.1f}" height="16" rx="8" fill="#22AA64"/></g>')

def carimbo(t, t0, t1, txt, x, y, cor="#FFC83B", fs=120, rot=-7):
    if not (t0 <= t <= t1 + 0.25): return ""
    a = lin(t, t0, t0 + 0.22)
    k = mix(2.4, 1.0, eout(a)) if a < 1 else 1 + 0.03 * math.sin((t - t0) * 9) * math.exp(-(t - t0 - .22) * 4)
    op = min(1, a * 3) * (1 - lin(t, t1, t1 + 0.25))
    return (f'<g opacity="{op:.3f}" transform="translate({x},{y}) rotate({rot}) scale({k:.3f})">'
            f'<text x="0" y="{fs*0.35:.1f}" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="{fs}" fill="{cor}" stroke="#0A1C54" stroke-width="{fs/9:.1f}" paint-order="stroke">{esc(txt)}</text></g>')

def gotas(t, t0, t1, x, y, n=7, seed=1, cor="#BFE6FF"):
    """Gotas de suor saltando da cabeça (física: lançamento + gravidade)."""
    if not (t0 <= t <= t1): return ""
    rnd = random.Random(seed); s = ""
    for i in range(n):
        ts = t0 + rnd.uniform(0, (t1 - t0) * 0.7); dt = t - ts
        if dt < 0 or dt > 0.9: continue
        vx, vy = rnd.uniform(-260, 260), rnd.uniform(-520, -380)
        px, py = x + vx * dt, y + vy * dt + 0.5 * 1500 * dt * dt
        a = math.degrees(math.atan2(vx, -(vy + 1500 * dt)))
        s += (f'<g opacity="{1-lin(dt,.6,.9):.2f}" transform="translate({px:.1f},{py:.1f}) rotate({a:.1f})">'
              f'<path d="M0,-22 Q14,0 10,10 Q0,20 -10,10 Q-14,0 0,-22 Z" fill="{cor}" stroke="#FFF" stroke-width="4"/></g>')
    return s

def confete(t, t0, x=540, y=900, n=90, seed=7):
    if t < t0: return ""
    rnd = random.Random(seed); dt = t - t0; s = ""
    cols = ["#FFC83B", "#E8263A", "#22AA64", "#2FA4F0", "#F07918", "#FFFFFF", "#B76CF0"]
    for i in range(n):
        ang_ = rnd.uniform(-math.pi * 0.95, -math.pi * 0.05); v = rnd.uniform(700, 1600)
        vx, vy = math.cos(ang_) * v, math.sin(ang_) * v
        drag = 2.2
        px = x + vx * (1 - math.exp(-drag * dt)) / drag + 40 * math.sin(dt * 5 + i)
        py = y + (vy + 400 / drag) * (1 - math.exp(-drag * dt)) / drag + 400 * dt / drag
        rot = rnd.uniform(0, 360) + dt * rnd.uniform(-500, 500)
        if py > 2000: continue
        w_, h_ = rnd.uniform(14, 24), rnd.uniform(8, 14)
        s += f'<rect x="{-w_/2:.1f}" y="{-h_/2:.1f}" width="{w_:.1f}" height="{h_*abs(math.cos(dt*8+i)):.1f}" fill="{cols[i%7]}" transform="translate({px:.1f},{py:.1f}) rotate({rot:.0f})"/>'
    return s

def calor(x, y, k, t):
    """Brilho de calor + zigue-zagues (dor) num ponto."""
    if k <= 0: return ""
    s = (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{70*k:.1f}" fill="url(#gCalor)" opacity="{0.9*k:.2f}"/>')
    for i, a in enumerate((-50, 0, 50)):
        r0 = 60 + 6 * math.sin(t * 14 + i)
        ra = math.radians(a - 90)
        x0, y0 = x + r0 * math.cos(ra), y + r0 * math.sin(ra)
        dx, dy = math.cos(ra), math.sin(ra); px, py = -dy, dx
        pts = [(x0 + dx * j * 12 + px * (8 if j % 2 else -8), y0 + dy * j * 12 + py * (8 if j % 2 else -8)) for j in range(5)]
        s += f'<polyline points="{" ".join(f"{a_:.1f},{b_:.1f}" for a_, b_ in pts)}" fill="none" stroke="#FFF" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" opacity="{k:.2f}"/>'
    return s

def pilha_roupa(x, y, k):
    """Cadeira-cabide: cadeira de frente com pilha de roupas coloridas (piada)."""
    if k <= 0: return ""
    cols = ["#22AA64", "#E8263A", "#2FA4F0", "#F0BB26", "#B76CF0", "#F07918", "#FFFFFF", "#22AA64", "#E8263A"]
    s = K.cadeira_frente(0, 700, 260, 230, parte="tras") + K.cadeira_frente(0, 700, 260, parte="frente")
    yy = 690
    for i, c in enumerate(cols):
        w_ = 250 - (i % 3) * 20; dx = (-1) ** i * 10
        s += f'<rect x="{dx-w_/2}" y="{yy-38}" width="{w_}" height="40" rx="16" fill="{c}" stroke="#0A1C54" stroke-width="5" transform="rotate({(-1)**i*3} {dx} {yy-18})"/>'
        yy -= 36
    s += '<path d="M60,660 Q110,700 120,780" stroke="#E8263A" stroke-width="22" stroke-linecap="round" fill="none"/>'
    return f'<g transform="translate({x},{y}) scale({0.62*k:.3f}) translate(0,-860)">{s}</g>'

# ===================== a Tia na cena (unidades da skill -> mundo) =====================
FLOOR = 1290
SS = 1.32
def tia_g(inner, X0, S, ref=245, sc_y=1.0, rot=0):
    return (f'<g transform="translate({X0},{FLOOR}) rotate({rot:.2f}) scale({S},{S*sc_y:.4f}) translate({-ref},{-T.CHAO})">{inner}</g>')
def to_w(lx, ly, X0, S, ref=245): return X0 + S * (lx - ref), FLOOR + S * (ly - T.CHAO)

SEAT, XF = 690, 175
FEET_DOB, FEET_EST = XF + 215, XF + 390
def pose_cadeira(sl=1.0, d=0.0, e=0.0, calc=0.0, r=0.0):
    """Como a mulher rosa: sl=0 sentada NO assento -> sl=1 quadril à frente da borda (braços esticados);
    d = profundidade do mergulho; e = pernas esticando (pés deslizam para a frente); calc = apoio no calcanhar;
    r = perna da frente no ar. Mãos fixas na borda do assento e pés fixos no chão (IK)."""
    hx = mix(XF - 50, mix(XF + 45, XF + 60, d), sl)
    hy = mix(SEAT - 34, mix(SEAT - 30, SEAT + 85, d), sl) - 16 * math.sin(math.pi * cl(sl))
    tr = mix(0, mix(4, 9, d), sl)
    off = (hx - 200, hy - 505)
    hand = (XF - 6, SEAT - 4)
    fx_ = mix(FEET_DOB, FEET_EST, e); inc = 38 * calc
    p = K.pose_lado_ik(off, tr, (hand, (hand[0] - 10, hand[1] - 2)), [(fx_ + 8, inc), (fx_ - 4, inc)])
    if r > 0:
        p["coxa_f"] = mix(p["coxa_f"], 95, r); p["joelho_f"] = mix(p["joelho_f"], -3, r); p["pe_f"] = mix(p["pe_f"], 5, r)
    sx, sy = K.shoulder_pts(off, tr)
    ex, ey = K.seg_end(sx, sy, p["ombro_f"], 118)
    kx, ky = K.seg_end(hx + 8, hy + 6, p["coxa_f"], 165)
    axx, ayy = K.seg_end(kx, ky, p["coxa_f"] + p["joelho_f"], 160)
    pts = dict(ombro=(sx, sy), cotovelo=(ex, ey), mao=hand, joelho=(kx, ky), tornozelo=(axx, ayy),
               cabeca=(hx + 40, hy - 318), quadril=(hx, hy))
    return p, off, pts

def rep_cycle(t, t0, P=2.0):
    """Profundidade 0..1 de uma repetição contínua: desce devagar, sobe com força e leve overshoot no topo."""
    if t < t0: return 0.0, 0
    u = (t - t0) / P; n = int(u); f = u - n
    if f < 0.5: d = eio(f / 0.5)
    elif f < 0.58: d = 1.0
    elif f < 0.9: x = (f - 0.58) / 0.32; d = 1 - back(x, 1.3)
    else: d = 0.0 + 0.0 * f
    return d, n

# ===================== roteiro de cenas =====================
def wt(i): return WORDS[i][1]
# tempos-chave (início das palavras)
T_ESSE, T_TRICEPS, T_PARTE, T_E, T_CADEIRA2, T_FIRME, T_ESTAVEL = wt(20), wt(25), wt(30), wt(35), wt(41), wt(42), wt(44)
T_S1, T_3a, T_8, T_APOIE, T_MAOS, T_JOELHOS, T_FLEX, T_DESCER, T_LENT, T_DEPOIS, T_EMPURRE, T_VOLTAR = (
    wt(45), wt(49), wt(52), wt(54), wt(56), wt(63), wt(66), wt(70), wt(73), wt(74), wt(75), wt(77))
T_S2, T_3b, T_12, T_SEGREDO, T_COTOV, T_SEM, T_LADOS = wt(78), wt(83), wt(86), wt(88), wt(93), wt(97), wt(102)
T_S3, T_SE, T_ESTENDA, T_PERNAS, T_CALC, T_ISSO, T_DIFIC = wt(103), wt(106), wt(109), wt(111), wt(115), wt(118), wt(121)
T_S4, T_LEVANTAR, T_UMA, T_MAS, T_FORCA1, T_CONTROLE = wt(122), wt(128), wt(129), wt(131), wt(135), wt(137)
T_EM30, T_30b, T_MELHORAR, T_FORCA2, T_TRI2, T_RESIST = wt(139), wt(140), wt(145), wt(147), wt(149), wt(152)
T_SE2, T_DOR, T_OMBROS, T_INTERR = wt(155), wt(157), wt(159), wt(160)
T_CTA, T_TIA, T_NAST, T_ME, T_SIGA, T_DESCOB, T_SEM1, T_ACAD, T_SEM2, T_APAR = (
    wt(163), wt(172), wt(173), wt(174), wt(175), wt(177), wt(182), wt(183), wt(185), wt(186))

CENAS = [  # (início, fim, nome)
    (0.0, T_ESSE, "gancho"), (T_ESSE, T_CADEIRA2 - 0.05, "triceps"), (T_CADEIRA2 - 0.05, T_S1, "cadeira"), (T_S1, T_APOIE, "sem1"),
    (T_APOIE, T_S2, "instr"), (T_S2, T_SEGREDO, "sem2"), (T_SEGREDO, T_SEM, "certo"), (T_SEM, T_S3, "erro"), (T_S3, T_S4, "sem3"),
    (T_S4, T_EM30, "sem4"), (T_EM30, T_TRI2 - 0.05, "resultado"), (T_TRI2 - 0.05, T_SE2, "costas_flex"),
    (T_SE2, T_CTA, "dor"), (T_CTA, DUR + 1, "cta")]
def cena(t):
    for a, b, n in CENAS:
        if a <= t < b: return a, b, n
    return CENAS[-1]

# ---- efeitos sonoros fixos (por momento) ----
sfx(0.0, "boom", 1.0); sfx(0.02, "whoosh", 0.7)
sfx(wt(6), "pop"); sfx(wt(10), "pop"); sfx(wt(13), "pop")
for i, tt in enumerate((wt(14), wt(16), wt(17))): sfx(tt, "tick", 0.8)
sfx(wt(18), "ding", 1.0); sfx(wt(18), "impact", 0.8); sfx(wt(19), "question", 0.8)
for a, b, n in CENAS[1:]: sfx(a - 0.06, "swoosh", 0.75)
sfx(T_TRICEPS, "pop"); sfx(T_TRICEPS + 0.05, "shimmer", 0.6); sfx(T_PARTE, "whoosh", 0.6); sfx(T_PARTE + 0.05, "pop")
sfx(wt(37), "pop"); sfx(T_CADEIRA2, "poof", 1.0); sfx(T_CADEIRA2 + 0.02, "sparkle", 0.7); sfx(T_CADEIRA2 + 0.08, "boing", 0.7)
sfx(T_FIRME, "ding", 0.8); sfx(T_ESTAVEL, "ding", 0.8)
for tt, n in ((T_S1, 1), (T_S2, 2), (T_S3, 3), (T_S4, 4)): sfx(tt + 0.02, "page", 1.0)
sfx(T_3a, "pop"); sfx(T_8, "sparkle"); sfx(T_MAOS, "pop"); sfx(T_JOELHOS, "pop"); sfx(T_DESCER, "slide_down", 0.7)
sfx(T_EMPURRE, "slide_up", 0.7); sfx(T_3b, "pop"); sfx(T_12, "sparkle")
sfx(T_SEGREDO - 0.6, "riser", 0.7); sfx(T_SEGREDO, "shimmer", 0.8); sfx(T_COTOV, "ding", 0.9)
sfx(T_SEM, "scratch", 1.0); sfx(T_SEM + 0.35, "buzzer", 0.9); sfx(T_ESTENDA + 0.1, "slide_up", 0.5)
sfx(T_PERNAS, "pop"); sfx(T_CALC, "pop"); sfx(T_DIFIC, "sweat", 0.9); sfx(T_DIFIC + 0.1, "impact", 0.5)
sfx(T_LEVANTAR, "whistle_up", 0.8); sfx(T_UMA, "pop"); sfx(T_FORCA1, "alert", 0.8); sfx(T_CONTROLE, "wobble", 0.7)
sfx(T_30b, "ding", 1.0); sfx(T_30b, "impact", 0.8); sfx(T_FORCA2, "shimmer", 0.8); sfx(T_RESIST, "sparkle", 0.9)
sfx(T_DOR, "crack", 0.9); sfx(T_INTERR, "alert", 1.0); sfx(T_INTERR + 0.05, "thud", 0.8)
sfx(T_CTA, "whoosh", 0.7); sfx(T_SIGA, "confetti", 1.0); sfx(T_SIGA, "fanfare", 0.8)
sfx(T_SEM1 + 0.05, "pop", 1.0); sfx(T_APAR, "poof", 0.9)

# cliques de repetição (calculados como na animação)
REP = {"sem1": (T_S1 + 0.25, 2.0, 8), "sem2": (T_S2 + 0.25, 1.9, 12), "sem3": (T_S3 + 0.3, 2.1, 0), "sem4": (T_S4 + 0.3, 2.2, 0),
       "gancho": (0.0, 1.55, 0)}
for nome, (t0, P, tot) in REP.items():
    a, b = [(c[0], c[1]) for c in CENAS if c[2] == nome][0]
    k = 1
    while t0 + k * P - 0.25 * P < b:
        tt = t0 + (k - 1) * P + 0.86 * P
        if tot and tt < b: sfx(tt, "click", 0.7)
        k += 1

# ===================== câmera =====================
def camera(t, a, b, nome, pts_w=None):
    z, fx, fy = 1.0, 540, 960
    u = t - a
    if nome == "gancho":     # gancho: começa perto (cintura para cima, cabeça no quadro) e abre com overshoot
        k = ant(lin(u, 0.0, 1.1), 1.0)
        z, fx, fy = mix(1.7, 1.12, k), mix(500, 560, k), mix(790, 900, k)
        k2 = eio(lin(t, wt(18) - 0.1, wt(18) + 0.25))
        z += 0.06 * k2
    elif nome == "triceps":  # aproxima no braço (cabeça segue no quadro) e volta para o corpo inteiro
        k = eio(lin(t, T_PARTE - 0.1, T_PARTE + 0.45)) * (1 - eio(lin(t, T_E - 0.1, T_E + 0.5)))
        z, fx, fy = mix(1.0, 1.5, k) + 0.01 * u, mix(540, 650, k), mix(960, 650, k)
    elif nome == "cadeira":
        z, fx, fy = 1.12 + 0.012 * u, 560, 900
    elif nome in ("sem1", "sem2"):
        z, fx, fy = 1.1 + 0.012 * u, 560, 910
    elif nome == "instr":
        k = eio(lin(t, T_JOELHOS - 0.1, T_JOELHOS + 0.5)); k2 = eio(lin(t, T_EMPURRE + 0.6, T_EMPURRE + 1.2))
        z, fx, fy = mix(1.12, 1.28, k * (1 - k2)), mix(560, 590, k), mix(900, 920, k)
    elif nome == "certo":
        k = eio(lin(t, T_COTOV - 0.1, T_COTOV + 0.4))
        z, fx, fy = mix(1.12, 1.35, k), mix(560, 500, k), mix(900, 860, k)
    elif nome == "erro":
        z, fx, fy = 1.08 + 0.015 * u, 540, 880
    elif nome in ("sem3", "sem4"):
        z, fx, fy = 1.02 + 0.01 * u, 580, 920
    elif nome == "resultado":
        k = eio(lin(t, T_MELHORAR - 0.1, T_MELHORAR + 0.5))
        z, fx, fy = mix(1.0, 1.25, k), 540, mix(960, 760, k)
    elif nome == "costas_flex":
        z, fx, fy = 1.28 + 0.03 * u, 540, 650
    elif nome == "dor":
        k = eio(lin(t, T_DOR - 0.1, T_DOR + 0.35))
        z, fx, fy = mix(1.0, 1.4, k), 540, mix(960, 700, k)
    elif nome == "cta":      # CTA: fechado no tronco -> corpo inteiro -> zoom no bíceps
        k = eio(lin(u, 0.0, 2.3)); k2 = ant(lin(t, T_ME - 0.05, T_ME + 0.7), 0.8)
        z = mix(1.8, 1.0, k); fx = 540; fy = mix(590, 960, k)
        z = mix(z, 1.38, k2); fy = mix(fy, 760, k2)
    # tremida de impacto
    sh = 0
    for tt, amp in ((0.0, 14), (wt(18), 10), (T_CADEIRA2, 6), (T_SEM, 8), (T_30b, 9), (T_INTERR, 10)):
        if 0 <= t - tt < 0.35: sh += amp * math.exp(-(t - tt) * 10) * math.sin((t - tt) * 70)
    return z, fx + sh, fy + sh * 0.6

# ===================== fundo =====================
DEFS = ('<defs><linearGradient id="gBg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
        '<linearGradient id="gChao" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2258C8"/><stop offset="1" stop-color="#163E98"/></linearGradient>'
        '<radialGradient id="gCalor"><stop offset="0" stop-color="#FF5A2A" stop-opacity="1"/><stop offset="0.6" stop-color="#E8263A" stop-opacity="0.55"/><stop offset="1" stop-color="#E8263A" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="gSpot"><stop offset="0" stop-color="#4C8BFF" stop-opacity="0.55"/><stop offset="1" stop-color="#4C8BFF" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="gVin" cx="0.5" cy="0.5" r="0.75"><stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.28"/></radialGradient></defs>')
def fundo_mundo():
    return (f'<rect x="-2000" y="-2000" width="5080" height="2883" fill="url(#gBg)"/><rect x="-2000" y="883" width="5080" height="3000" fill="url(#gChao)"/>'
            f'<rect x="-2000" y="881" width="5080" height="4" fill="#346ACE"/><ellipse cx="540" cy="760" rx="520" ry="520" fill="url(#gSpot)"/>')

def num_gigante(n, t, t0):
    k = pop(t, t0, 0.35)
    return (f'<text x="540" y="760" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="720" fill="#FFFFFF" opacity="0.16" '
            f'transform="translate(540,520) scale({k:.3f}) translate(-540,-520)">{n}</text>')

# ===================== quadro =====================
def respira(t, per=3.4): return math.sin(2 * math.pi * t / per)
def gesto(t, tempos, dur=0.7):
    """Impulsos de gesto nas palavras-chave: sobe com antecipação, assenta com overshoot."""
    g = 0.0
    for tt in tempos:
        u = t - tt
        if -0.12 < u < dur + 0.4:
            g = max(g, (-0.25 * math.sin(math.pi * lin(u, -0.12, 0)) if u < 0 else back(lin(u, 0, 0.25), 2.0) * (1 - eio(lin(u, dur, dur + 0.4)))))
    return g

def quadro(n):
    t = n / FPS
    a, b, nome = cena(t)
    ab = boca(n)
    mundo, hud = [], []
    alvo = {}
    X0, S = 540, SS

    if nome in ("gancho", "sem1", "sem2", "instr", "certo", "sem3", "sem4", "cadeira"):
        sl, d, e, calc, r, reps = 1.0, 0.0, 0.0, 0.0, 0.0, 0
        br = respira(t, 2.8)
        if nome == "cadeira":                      # sentada no assento (a cadeira surge num puf, como na referência)
            sl, d = 0.0, 0.0
        elif nome == "instr":                      # sentada c/ mãos na borda -> desliza para a frente -> desce devagar -> empurra
            sl = ant(lin(t, wt(61) - 0.05, wt(61) + 0.8), 0.9)
            d = eio(lin(t, T_FLEX + 0.1, T_LENT + 0.45)) * (1 - back(lin(t, T_EMPURRE, T_EMPURRE + 0.6), 1.3))
            if t > T_EMPURRE + 1.0: d = rep_cycle(t, T_EMPURRE + 1.0, 2.0)[0]
        elif nome == "certo":                      # sentada -> sai do assento e faz mergulhos curtos, cotovelos para trás
            sl = ant(lin(t, a + 0.25, a + 1.05), 0.9)
            d = 0.75 * rep_cycle(t, a + 1.1, 1.7)[0]
        elif nome == "sem3":                       # mergulho -> para no alto -> estica as pernas -> apoia o calcanhar -> mergulho
            d1 = rep_cycle(t, REP["sem3"][0], REP["sem3"][1])[0] * (1 - lin(t, T_ESTENDA - 0.5, T_ESTENDA - 0.2))
            e = ant(lin(t, T_ESTENDA, T_ESTENDA + 1.1), 0.6)
            calc = eio(lin(t, wt(113), wt(113) + 0.6))
            d2 = rep_cycle(t, wt(113) + 0.9, 2.1)[0]
            d = d1 if t < T_ESTENDA else (d2 if t > wt(113) + 0.9 else 0.0)
        elif nome == "sem4":
            e, calc = 1.0, 1.0
            r = ant(lin(t, T_LEVANTAR - 0.1, T_LEVANTAR + 0.6), 1.0)
            r += 0.04 * math.sin(2 * math.pi * t / 1.1) * lin(t, T_LEVANTAR + .6, T_LEVANTAR + 1.1)
            if T_CONTROLE <= t < T_CONTROLE + 1.0:       # bambeia de leve (graça) e reequilibra
                r += 0.07 * math.sin((t - T_CONTROLE) * 20) * math.exp(-(t - T_CONTROLE) * 3.5)
            d = 0.75 * rep_cycle(t, REP["sem4"][0], REP["sem4"][1])[0]
        else:
            t0r, P, tot = REP[nome]
            d, reps = rep_cycle(t, t0r, P)
        d = max(0.0, d + 0.015 * (1 + br))         # respiração sutil: nunca congelado
        p, off, pts = pose_cadeira(sl, d, e, calc, r)
        Sx = mix(1.55, 1.45, e)
        X0 = mix(560, 515, e)
        ch = K.cadeira_lado(XF, SEAT)
        if nome == "cadeira":                      # cadeira aparece num puf
            kc = pop(t, T_CADEIRA2, 0.35)
            ch = f'<g transform="translate({XF-95},{T.CHAO}) scale({kc:.3f}) translate({-(XF-95)},{-T.CHAO})">{ch}</g>'
        mundo.append(tia_g(K.sombra(mix(300, 380, e), 150, 0.16) + ch + K.lado(p, off, ab), X0, Sx))
        if nome == "cadeira" and t - T_CADEIRA2 < 0.7:
            u_ = t - T_CADEIRA2
            for i in range(9):
                a_ = 2 * math.pi * i / 9; rr = 60 + 150 * eout(u_ / 0.7)
                cx_, cy_ = to_w(XF - 95 + math.cos(a_) * rr * 1.2, 700 + math.sin(a_) * rr * 0.8, X0, Sx)
                mundo.append(f'<circle cx="{cx_:.1f}" cy="{cy_:.1f}" r="{(40*(1-u_/0.7)+8)*Sx:.1f}" fill="#FFFFFF" opacity="{0.85*(1-u_/0.7):.2f}"/>')
        W_ = {k_: to_w(*v, X0, Sx) for k_, v in pts.items()}
        alvo.update(W_)
        alvo["cadeira"] = to_w(XF - 95, SEAT, X0, Sx)
        if nome == "gancho":
            mundo.append(K.musculo(to_w(*pts["ombro"], X0, Sx), to_w(*pts["cotovelo"], X0, Sx), 34 * Sx, 1, op=eout(lin(t, wt(6), wt(6) + 0.3))))
        if nome in ("sem3",) and t > T_ISSO:
            hx_, hy_ = W_["cabeca"]
            mundo.append(gotas(t, T_DIFIC - 0.1, b, hx_, hy_ - 40, 9, 3))
        if nome == "sem1" or nome == "sem2":
            hud.append(contador(t, REP[nome][0] + 0.2, b - 0.05, min(reps, REP[nome][2]), REP[nome][2]))
    elif nome == "triceps":
        X0, S = 540, SS
        br = respira(t)
        g = gesto(t, [T_TRICEPS, T_PARTE])
        p = {"ombro_e": 10 + 1.5 * br + 6 * g, "ombro_d": 10 + 1.5 * br + 6 * g, "cotovelo_e": 4 + 10 * g, "cotovelo_d": 4 + 10 * g}
        mundo.append(tia_g(K.sombra() + K.costas(p), X0, S, ref=200, sc_y=1 + 0.006 * br))
        for lado_, sx_, sg in (("e", 104, -1), ("d", 296, 1)):
            o = p["ombro_" + lado_] * sg
            p0 = (sx_, 505 - 178 + T._dy_chao(dict(T.POSE_FRENTE, **p), 505)); p1 = K.seg_end(*p0, o, 118)
            mundo.append(K.musculo(to_w(*p0, X0, S, 200), to_w(*p1, X0, S, 200), 30 * S, -1, op=eout(lin(t, T_TRICEPS, T_TRICEPS + .3)) * (0.85 + 0.15 * math.sin(t * 6)), desloc=0.0))
            alvo["tri_" + lado_] = to_w(*((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), X0, S, 200)
    elif nome == "erro":                           # de frente, sentada: cotovelos abrindo para os lados (o erro)
        erro = ant(lin(t, a, a + 0.45), 1.0)
        dip = 0.5 - 0.5 * math.cos(2 * math.pi * max(0.0, t - a - 0.3) / 1.6)
        body, hip_y, p = K.frente_sentada(dip * erro, erro, ab)
        cad = K.cadeira_frente(200, 646, 330, 300, parte="tras") + K.cadeira_frente(200, 646, 330, parte="frente")
        mundo.append(tia_g(K.sombra(200, 170) + cad + body, 540, 1.5, ref=200))
        for lado_, sx_, sg in (("e", 104, -1), ("d", 296, 1)):
            ex_, ey_ = K.seg_end(sx_, hip_y - 178, p["ombro_" + lado_] * sg, 118)
            alvo["cot_" + lado_] = to_w(ex_, ey_, 540, 1.5, 200)
    elif nome == "resultado":
        br = respira(t, 3.0)
        k = ant(lin(t, T_30b - 0.15, T_30b + 0.5), 1.1)
        fl = 0.5 + 0.5 * math.sin(2 * math.pi * (t - T_30b) / 1.3) if t > T_30b + .5 else 0.5
        p = {"ombro_e": mix(8, 92, k) + 4 * fl, "ombro_d": mix(8, 92, k) + 4 * fl, "cotovelo_e": mix(0, 80 + 25 * fl, k), "cotovelo_d": mix(0, 80 + 25 * fl, k)}
        mundo.append(tia_g(K.sombra() + K.frente(p, ab), 540, SS, ref=200, sc_y=1 + 0.006 * br))
        alvo["braco_d"] = to_w(200 + 160, 330, 540, SS, 200)
    elif nome == "costas_flex":
        fl = 0.5 + 0.5 * math.sin(2 * math.pi * (t - a) / 1.2)
        p = {"ombro_e": 90, "ombro_d": 90, "cotovelo_e": 80 + 30 * fl, "cotovelo_d": 80 + 30 * fl}
        mundo.append(tia_g(K.sombra() + K.costas(p), 540, SS, ref=200))
        for lado_, sx_, sg in (("e", 104, -1), ("d", 296, 1)):
            p0 = (sx_, 505 - 178 + T._dy_chao(dict(T.POSE_FRENTE, **p), 505)); p1 = K.seg_end(*p0, 90 * sg, 118)
            mundo.append(K.musculo(to_w(*p0, 540, SS, 200), to_w(*p1, 540, SS, 200), 28 * 1.5, 1, op=0.8 + 0.2 * fl, desloc=0.1))
            alvo["tri_" + lado_] = to_w((p0[0] + p1[0]) / 2, p0[1] + 10, 540, SS, 200)
    elif nome == "dor":
        br = respira(t)
        k = ant(lin(t, T_INTERR - 0.1, T_INTERR + 0.4), 1.0)
        g = gesto(t, [T_DOR])
        p = {"ombro_e": mix(10 + 8 * g, 30, k), "ombro_d": mix(10 + 8 * g, 30, k), "cotovelo_e": mix(6, -115, k), "cotovelo_d": mix(6, -115, k)}
        mundo.append(tia_g(K.sombra() + K.frente(p, ab), 540, SS, ref=200, sc_y=1 + 0.006 * br))
        hk = eout(lin(t, T_DOR, T_DOR + 0.3))
        for sx_ in (104 - 10, 296 + 10):
            x_, y_ = to_w(sx_, 335, 540, SS, 200)
            mundo.append(calor(x_, y_, hk * (0.85 + 0.15 * math.sin(t * 10)), t))
        alvo["ombro"] = to_w(296, 330, 540, SS, 200)
    elif nome == "cta":
        br = respira(t, 3.0)
        k = ant(lin(t, T_ME - 0.1, T_ME + 0.5), 1.1)
        fl = 0.5 + 0.5 * math.sin(2 * math.pi * (t - T_ME) / 1.2) if t > T_ME + .5 else 0.5
        g = gesto(t, [T_TIA, T_NAST], 0.5) * (1 - k)
        p = {"ombro_e": mix(10 + 10 * g, 92, k) + 4 * fl * k, "ombro_d": mix(10 + 25 * g, 92, k) + 4 * fl * k,
             "cotovelo_e": mix(4, 80 + 25 * fl, k), "cotovelo_d": mix(4 + 30 * g, 80 + 25 * fl, k)}
        mundo.append(tia_g(K.sombra() + K.frente(p, ab), 540, SS, ref=200, sc_y=1 + 0.006 * br, rot=1.2 * math.sin(t * 2.1) * (1 - k)))
        kr = pop(t, T_SEM1, 0.35) * (1 - eio(lin(t, T_APAR + 0.25, T_APAR + 0.5)))
        mundo.insert(0, pilha_roupa(190, 1290, kr))

    # ---- números gigantes de semana atrás da Tia ----
    for nm, num, tt in (("sem1", 1, T_S1), ("instr", 1, T_S1), ("certo", 2, T_S2), ("erro", 2, T_S2), ("sem2", 2, T_S2), ("sem3", 3, T_S3), ("sem4", 4, T_S4)):
        if nome == nm: mundo.insert(0, num_gigante(num, t, tt))

    # ---- câmera ----
    z, fx, fy = camera(t, a, b, nome)
    def cam(p_): return (540 + z * (p_[0] - fx), 960 + z * (p_[1] - fy))
    A = {k_: cam(v) for k_, v in alvo.items()}

    # ---- rótulos e ícones (HUD, ligados ao corpo) ----
    R = hud.append
    if nome == "gancho":
        R(rotulo(t, wt(6), a + 6.6, 250, 520, "BRAÇOS", COR["verm"], A.get("cotovelo")))
        R(rotulo(t, wt(10), b, 760, 470, "MERGULHO", COR["roxo"]))
        R(rotulo(t, wt(13), b, 760, 555, "NA CADEIRA", COR["roxo"], A.get("mao")))
        R(calendario(t, wt(14), b, [(wt(14), 27), (wt(16), 28), (wt(17), 29), (wt(18), 30)]))
        R(carimbo(t, wt(18), b, "30 DIAS?", 540, 1180, fs=130))
    if nome == "triceps":
        R(rotulo(t, T_TRICEPS, T_E, 840, 560, "TRÍCEPS", COR["verm"], A.get("tri_d")))
        R(rotulo(t, T_PARTE, T_E, 250, 470, "PARTE DE TRÁS", COR["roxo"], A.get("tri_e")))
        R(rotulo(t, wt(37), b + 0.6, 540, 1225, "SÓ UMA CADEIRA", COR["roxo"]))
    if nome == "cadeira":
        R(rotulo(t, a - 1.0, b, 540, 1225, "SÓ UMA CADEIRA", COR["roxo"]))
        R(icone(t, T_FIRME, b, 690, 500, "ok", 36)); R(rotulo(t, T_FIRME, b, 830, 500, "FIRME", COR["verde"], None))
        R(rotulo(t, T_ESTAVEL, b, 830, 590, "ESTÁVEL", COR["verde"], A.get("cadeira")))
    if nome in ("sem1", "instr"):
        R(semana_pill(t, T_S1, T_S2 - 0.05, 1)); R(calendario(t, T_S1, T_S2 - 0.05, [(T_S1, 1)]))
    if nome == "sem1":
        R(rotulo(t, T_3a, b, 840, 520, "3 SÉRIES", COR["roxo"]))
        R(carimbo(t, T_8, b, "×8", 880, 860, COR["verde"], 120, -6))
    if nome == "instr":
        R(rotulo(t, T_MAOS, T_JOELHOS + 1.0, 250, 1225, "MÃOS NA BORDA", COR["roxo"], A.get("mao")))
        R(anel(t, T_MAOS, T_JOELHOS + 1.0, *A.get("mao", (0, 0)), 44))
        R(rotulo(t, T_JOELHOS, T_FLEX + 0.9, 790, 560, "JOELHOS 90°", COR["azul"], A.get("joelho")))
        R(anel(t, T_JOELHOS, T_FLEX + 0.9, *A.get("joelho", (0, 0)), 50))
        R(rotulo(t, T_DESCER, T_DEPOIS + 0.6, 790, 520, "DESCE DEVAGAR", COR["verm"]))
        R(seta(t, T_DESCER, T_DEPOIS + 0.6, 800, 700, True, COR["verm"]))
        R(rotulo(t, T_EMPURRE, b, 790, 520, "EMPURRA E SOBE", COR["verde"]))
        R(seta(t, T_EMPURRE, b, 800, 720, False, COR["verde"]))
    if nome == "sem2":
        R(semana_pill(t, a, b, 2)); R(calendario(t, a, b, [(a, 8)]))
        R(rotulo(t, T_3b, b, 840, 520, "3 SÉRIES", COR["roxo"]))
        R(carimbo(t, T_12, b, "×12", 880, 860, COR["verde"], 120, -6))
    if nome in ("certo", "erro"):
        R(semana_pill(t, T_S2, T_S3 - 0.05, 2)); R(calendario(t, T_S2, T_S3 - 0.05, [(T_S2, 8)]))
    if nome == "certo":
        R(rotulo(t, a + 0.05, b, 820, 1135, "O SEGREDO", "#E4830E"))
        R(rotulo(t, T_COTOV, b, 700, 1225, "COTOVELOS PARA TRÁS", COR["verde"], A.get("cotovelo")))
        R(anel(t, T_COTOV, b, *A.get("cotovelo", (0, 0)), 46, "#22AA64"))
        R(icone(t, T_COTOV + 0.1, b, 980, 1225, "ok", 40))
    if nome == "erro":
        R(rotulo(t, a, b, 230, 470, "ERRO", COR["verm"]))
        R(rotulo(t, a + 0.25, b, 540, 1225, "COTOVELOS ABERTOS", COR["verm"]))
        R(icone(t, a + 0.3, b, A.get("cot_e", (0, 0))[0], A.get("cot_e", (0, 0))[1], "x", 44))
        R(icone(t, a + 0.3, b, A.get("cot_d", (0, 0))[0], A.get("cot_d", (0, 0))[1], "x", 44))
    if nome == "sem3":
        R(semana_pill(t, a, b, 3)); R(calendario(t, a, b, [(a, 15)]))
        R(rotulo(t, T_SE, T_ESTENDA - 0.1, 540, 1225, "SE ESTIVER CONFORTÁVEL", COR["azul"]))
        R(rotulo(t, T_PERNAS, b, 830, 470, "PERNAS ESTICADAS", COR["roxo"]))
        R(rotulo(t, T_CALC, b, 850, 560, "SÓ CALCANHAR", COR["roxo"], A.get("tornozelo")))
        R(anel(t, T_CALC, b, A.get("tornozelo", (0, 0))[0], A.get("tornozelo", (0, 0))[1] + 30, 40))
        R(carimbo(t, T_DIFIC, b, "+ DIFÍCIL!", 330, 1215, COR["verm"], 90, -8))
    if nome == "sem4":
        R(semana_pill(t, a, b, 4)); R(calendario(t, a, b, [(a, 22)]))
        R(rotulo(t, T_UMA, b, 760, 470, "UMA PERNA NO AR", COR["roxo"]))
        R(seta(t, T_LEVANTAR + 0.1, T_MAS + 0.2, A.get("tornozelo", (0, 0))[0] - 20, A.get("tornozelo", (0, 0))[1] - 150, False, COR["verde"], 0.8))
        R(rotulo(t, T_FORCA1, b, 540, 1225, "⚠ SÓ COM CONTROLE", "#E4830E"))
    if nome == "resultado":
        R(calendario(t, a + 0.05, b, [(a + 0.05, 29), (T_30b, 30)]))
        R(carimbo(t, T_30b, b, "30 DIAS DEPOIS", 540, 1215, fs=88, rot=-4))
        R(rotulo(t, T_FORCA2, b, 820, 460, "MAIS FORÇA", COR["verde"], A.get("braco_d")))
    if nome == "costas_flex":
        R(calendario(t, a, b, [(a, 30)]))
        R(rotulo(t, a + 0.1, b, 260, 470, "TRÍCEPS", COR["verm"], A.get("tri_e")))
        R(rotulo(t, T_RESIST, b, 800, 430, "MAIS RESISTÊNCIA", COR["verde"], A.get("tri_d")))
    if nome == "dor":
        R(rotulo(t, T_DOR, b, 760, 400, "DOR NO OMBRO?", COR["verm"], A.get("ombro")))
        R(carimbo(t, T_INTERR, b, "PARE!", 540, 1180, COR["verm"], 150, -6))
    if nome == "cta":
        k = pop(t, a + 0.1)
        hud.append(f'<g transform="translate(540,196) scale({k:.3f})"><rect x="-330" y="-46" width="660" height="92" rx="22" fill="#FFC83B" stroke="#FFF" stroke-width="6"/>'
                   f'<text x="0" y="16" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="48" fill="#0A1C54">SIGA A TIA NASTÁCIA</text></g>')
        hud.append(confete(t, T_SIGA, 540, 1050))
        R(rotulo(t, T_SEM1 + 0.1, b, 300, 1180, "ADEUS, CADEIRA-CABIDE", COR["roxo"]))
    if T_ESSE <= t < T_EM30 and nome not in ("cadeira",):
        R(titulo(t, T_ESSE + 0.1, T_EM30 - 0.1, "MERGULHO NA CADEIRA"))

    flash = ""
    for tt, dd in ((0.0, 0.18), (T_INTERR, 0.12), (T_SIGA, 0.15)):
        if 0 <= t - tt < dd: flash += f'<rect width="{W}" height="{H}" fill="#FFF" opacity="{0.55*(1-(t-tt)/dd):.2f}"/>'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}'
           f'<g transform="translate(540,960) scale({z:.4f}) translate({-fx:.2f},{-fy:.2f})">{fundo_mundo()}{"".join(mundo)}</g>'
           f'<rect width="{W}" height="{H}" fill="url(#gVin)"/>{"".join(hud)}{legenda(t)}{flash}</svg>')
    return svg

# ===================== áudio: efeitos, trilha (síntese) e mix =====================
from scipy import signal as sg
SR = 48000
def _t(d): return np.arange(int(d * SR)) / SR
def _env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r)
def _bp(x, lo, hi, o=2): return sg.sosfilt(sg.butter(o, [lo, hi], "band", fs=SR, output="sos"), x)
def _lp(x, f, o=2): return sg.sosfilt(sg.butter(o, f, "low", fs=SR, output="sos"), x)
def _hp(x, f, o=2): return sg.sosfilt(sg.butter(o, f, "high", fs=SR, output="sos"), x)
def _sweep(f0, f1, d, curve=1.0):
    t = _t(d); f = f0 + (f1 - f0) * (t / d) ** curve; return np.sin(2 * np.pi * np.cumsum(f) / SR)
RNG = np.random.default_rng(3)
def _noise(d): return RNG.standard_normal(int(d * SR))

def S_boom():   x = _sweep(120, 38, 0.9, 0.4) * _env(int(.9 * SR), .002, .35); return x + 0.3 * _lp(_noise(.9), 300) * _env(int(.9 * SR), .001, .08)
def S_impact(): x = _sweep(90, 45, 0.5, .5) * _env(int(.5 * SR), .001, .15); return x + 0.5 * _bp(_noise(.5), 800, 4000) * _env(int(.5 * SR), .001, .03)
def S_whoosh():
    d = .45; n = _noise(d); t = _t(d); out = np.zeros_like(n)
    for i in range(0, len(n), 960):
        fc = 400 + 3500 * np.sin(np.pi * min(1, i / len(n))) ; seg = n[max(0, i - 2000):i + 960]
        out[i:i + 960] = _bp(seg, fc * .6, min(fc * 1.6, 20000))[-len(out[i:i + 960]):]
    return out * np.sin(np.pi * t / d) ** 2 * 0.8
def S_swoosh(): x = S_whoosh(); return x[::2] if len(x) > 4 else x
def S_pop():    d = .12; return _sweep(500, 1100, d, .3) * _env(int(d * SR), .001, .03)
def S_tick():   d = .05; return _bp(_noise(d), 2500, 6000) * _env(int(d * SR), .0005, .008) + 0.5 * np.sin(2 * np.pi * 1800 * _t(d)) * _env(int(d * SR), .0005, .01)
def S_click():  d = .06; return 0.8 * np.sin(2 * np.pi * 1400 * _t(d)) * _env(int(d * SR), .0005, .012) + 0.4 * _hp(_noise(d), 3000) * _env(int(d * SR), .0005, .004)
def S_ding(f=1568):
    d = 1.2; t = _t(d); return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * dk) for a, m, dk in ((1, 1, 3), (.5, 2.76, 6), (.3, 5.4, 9))) * np.minimum(1, t / .002)
def S_sparkle():
    d = .9; out = np.zeros(int(d * SR))
    for i, f in enumerate((2093, 2637, 3136, 4186)):
        o = int(i * .07 * SR); x = S_ding(f)[: len(out) - o] * .5; out[o:o + len(x)] += x
    return out
def S_shimmer():
    d = 1.3; t = _t(d); x = sum(np.sin(2 * np.pi * f * t) for f in (1760, 2217, 2637, 3520)) / 4
    return x * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)) * np.sin(np.pi * t / d) ** 1.5
def S_question(): d = .35; return _sweep(500, 900, d, 2) * _env(int(d * SR), .01, .25) * (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * 30 * _t(d))))
def S_fall():   d = .45; return 0.6 * _sweep(1400, 300, d, .8) * np.minimum(1, _t(d) / .05)
def S_boing():
    d = .7; t = _t(d); f = 160 * (1 + 0.35 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 5)) * (1 + .4 * np.exp(-t * 10))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5)
def S_thud():   d = .4; return _sweep(110, 40, d, .3) * _env(int(d * SR), .001, .09) + 0.4 * _lp(_noise(d), 500) * _env(int(d * SR), .001, .05)
def S_page():
    d = .38; t = _t(d); n = _bp(_noise(d), 1500, 7000)
    return n * (np.exp(-((t - .06) / .03) ** 2) + .8 * np.exp(-((t - .2) / .05) ** 2)) * .8
def S_slide_down(): d = .9; return 0.5 * _sweep(900, 250, d, .7) * np.sin(np.pi * _t(d) / d) ** .5
def S_slide_up():   d = .5; return 0.5 * _sweep(300, 1000, d, 1.3) * np.sin(np.pi * _t(d) / d) ** .5
def S_whistle_up(): d = .6; t = _t(d); x = _sweep(500, 1600, d, 1.5) * np.sin(np.pi * t / d) ** .6; return x + .15 * _bp(_noise(d), 1000, 3000) * np.sin(np.pi * t / d)
def S_riser():  d = .6; t = _t(d); return (0.5 * _sweep(200, 1400, d, 2) + .4 * _hp(_noise(d), 2000) * (t / d)) * (t / d) ** 2
def S_scratch():
    d = .45; t = _t(d); f = 600 + 500 * np.sin(2 * np.pi * 5 * t); x = _bp(_noise(d), 400, 3000) * np.abs(np.sin(2 * np.pi * np.cumsum(f) / SR / 40))
    return x * 1.4 * np.exp(-t * 3)
def S_buzzer(): d = .38; t = _t(d); return 0.5 * np.sign(np.sin(2 * np.pi * 140 * t)) * _lp(np.ones_like(t), 50) * np.minimum(1, (d - t) / .03) * np.minimum(1, t / .005)
def S_sweat():
    d = .5; out = np.zeros(int(d * SR))
    for o, f in ((0, 1300), (.12, 1700), (.24, 1500)):
        x = _sweep(f * .6, f, .1, .4) * _env(int(.1 * SR), .001, .03); i = int(o * SR); out[i:i + len(x)] += x
    return out
def S_alert():
    d = .5; t = _t(d); f = np.where(t < .25, 880, 660); return 0.5 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * _lp(np.ones_like(t), 40) * (0.6 + 0.4 * np.cos(2 * np.pi * 4 * t)) * np.minimum(1, (d - t) / .02)
def S_wobble(): d = .7; t = _t(d); return 0.5 * np.sin(2 * np.pi * np.cumsum(300 + 120 * np.sin(2 * np.pi * 9 * t)) / SR) * np.exp(-t * 3)
def S_crack():  d = .2; return _hp(_noise(d), 1500) * _env(int(d * SR), .0005, .02) * 1.2
def S_confetti():
    d = 1.2; out = np.zeros(int(d * SR)); out[:int(.3 * SR)] += _bp(_noise(.3), 1500, 8000) * _env(int(.3 * SR), .001, .05)
    for i in range(40):
        o = int(RNG.uniform(.02, 1.0) * SR); x = _hp(_noise(.02), 4000) * _env(int(.02 * SR), .0005, .004) * RNG.uniform(.2, .6); out[o:o + len(x)] += x[:len(out) - o]
    return out
def S_fanfare():
    out = np.zeros(int(1.3 * SR))
    for o, f, d in ((0, 587, .14), (.15, 740, .14), (.3, 880, .7)):
        t = _t(d); x = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 7)) * _env(len(t), .01, d * .7)
        i = int(o * SR); out[i:i + len(x)] += _lp(x, 4000) * .5
    return out
def S_poof():   d = .5; return _lp(_noise(d), 1200) * _env(int(d * SR), .005, .12)
SONS = {k[2:]: v for k, v in globals().items() if k.startswith("S_")}

def trilha(dur):
    """Trilha leve em ré menor ~100 BPM: piano elétrico FM, baixo redondo, marimba em arpejo, kick suave e shaker."""
    bpm = 100; beat = 60 / bpm; n = int(dur * SR); L = np.zeros(n); R = np.zeros(n)
    def put(x, t0, gl, gr):
        i = int(t0 * SR); m = min(len(x), n - i)
        if m > 0: L[i:i + m] += x[:m] * gl; R[i:i + m] += x[:m] * gr
    def mid(m): return 440 * 2 ** ((m - 69) / 12)
    prog = [(50, (62, 65, 69, 72)), (46, (62, 65, 70, 74)), (53, (60, 65, 69, 72)), (48, (60, 64, 67, 72))]  # Dm Bb F C
    def ep(f, d):
        t = _t(d); I = 1.6 * np.exp(-t * 6); x = np.sin(2 * np.pi * f * t + I * np.sin(2 * np.pi * f * t))
        return x * np.minimum(1, t / .006) * np.exp(-t * 1.6)
    def mar(f, d=.5): t = _t(d); return (np.sin(2 * np.pi * f * t) + .25 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 30)) * np.minimum(1, t / .002) * np.exp(-t * 9)
    def bas(f, d): t = _t(d); x = np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t); return x * np.minimum(1, t / .01) * np.minimum(1, (d - t) / .05)
    kick = _sweep(120, 48, .3, .3) * _env(int(.3 * SR), .001, .12)
    shk = _hp(_noise(.06), 6000) * _env(int(.06 * SR), .003, .02)
    rim = _bp(_noise(.08), 1500, 5000) * _env(int(.08 * SR), .001, .02)
    bar = 4 * beat; nb = int(dur / bar) + 1
    for b in range(nb):
        root, ch = prog[b % 4]; t0 = b * bar
        for c in ch: put(ep(mid(c), bar * .9), t0, .16, .16); put(ep(mid(c), bar * .45) * .55, t0 + 1.5 * beat, .12, .12)
        put(bas(mid(root - 12), beat * 1.4), t0, .5, .5); put(bas(mid(root - 12), beat * .9), t0 + 2 * beat, .45, .45)
        put(bas(mid(root), beat * .45) * .5, t0 + 3.5 * beat, .4, .4)
        arp = [ch[0] + 12, ch[2] + 12, ch[1] + 12, ch[3] + 12, ch[2] + 12, ch[1] + 12, ch[3], ch[2] + 12]
        for i, m in enumerate(arp):
            sw = 0.06 * beat if i % 2 else 0
            put(mar(mid(m)) * (.18 if i % 2 else .24), t0 + i * beat / 2 + sw, .08 if i % 2 else .2, .2 if i % 2 else .08)
        for k in (0, 2): put(kick * .55, t0 + k * beat, .5, .5)
        for k in (1, 3): put(rim * .18, t0 + k * beat, .45, .55)
        for i in range(8): put(shk * (.10 if i % 2 else .06), t0 + i * beat / 2 + (0.05 * beat if i % 2 else 0), .3, .7)
    L, R = _lp(L, 7000), _lp(R, 7000)
    fade = np.ones(n); fn = int(.5 * SR); fade[-fn:] = np.linspace(1, 0, fn); fade[:int(.02 * SR)] = np.linspace(0, 1, int(.02 * SR))
    return np.stack([L * fade, R * fade], 1)

def rms_db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)

def audio(dur):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "voz.mp3", "-ac", "1", "-ar", str(SR), "voz48.wav"], check=True)
    _, v = wf.read("voz48.wav"); v = v.astype(np.float64) / 32768
    n = int(dur * SR); v = np.pad(v, (0, max(0, n - len(v))))[:n]
    blk = v[: len(v) // 4800 * 4800].reshape(-1, 4800); br = np.sqrt((blk ** 2).mean(1))
    voz_db = 20 * np.log10(np.sqrt(np.mean(br[br > np.percentile(br, 40)] ** 2)))   # nível da voz ativa
    mus = trilha(dur)
    mus *= 10 ** ((voz_db - 14 - rms_db(mus)) / 20)                                    # música 14 dB abaixo da voz
    fx = np.zeros((n, 2))
    for t0, nome, g in SFX:
        x = SONS[nome](); x = x / (np.max(np.abs(x)) + 1e-9)
        x *= 10 ** ((voz_db - 12.5 - rms_db(x[np.abs(x) > 0.05] if np.any(np.abs(x) > 0.05) else x)) / 20) * g * 0.75
        i = int(t0 * SR); m = min(len(x), n - i)
        if m > 0: fx[i:i + m, 0] += x[:m]; fx[i:i + m, 1] += x[:m]
    out = np.stack([v, v], 1) + mus + fx
    out[-int(.2 * SR):] *= np.linspace(1, 0, int(.2 * SR))[:, None]
    out /= max(1.0, np.max(np.abs(out)) / 0.98)
    wf.write("mix_raw.wav", SR, (out * 32767).astype(np.int16))
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", "mix_raw.wav", "-af", "loudnorm=I=-14:TP=-1.6:LRA=4:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-1.6:LRA=4:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "mix_raw.wav", "-af", af, "-ar", str(SR), "mix.wav"], check=True)

# ===================== render =====================
def render(n):
    path = f"{OUT}/{n:05d}.png"
    if os.path.exists(path): return
    svg = quadro(n).encode()
    subprocess.run(["rsvg-convert", "-o", path], input=svg, check=True)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "audio":
        audio(DUR); sys.exit()
    if len(sys.argv) > 2 and sys.argv[1] == "preview":
        ts = [float(x) for x in sys.argv[2].split(",")]
        os.makedirs("prev", exist_ok=True)
        for t in ts:
            subprocess.run(["rsvg-convert", "-w", "360", "-o", f"prev/{t:06.2f}.png"], input=quadro(int(t * FPS)).encode(), check=True)
        sys.exit()
    for nn in range(NF): boca(nn)
    json.dump(SFX, open("sfx.json", "w"))
    with Pool(4) as pl:
        for i, _ in enumerate(pl.imap_unordered(render, range(NF), chunksize=8)):
            if i % 300 == 0: print("quadro", i, "/", NF, flush=True)
    audio(DUR)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{OUT}/%05d.png", "-i", "mix.wav",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-profile:v", "high",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", "tia_mergulho_cadeira.mp4"], check=True)
    print("ok")
