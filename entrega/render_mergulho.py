#!/usr/bin/env python3
"""Reel 'Mergulho na cadeira 30 dias' – Tia Nastácia 2D vetorial inflado.
Um único script: lê o MP3 + tempos das palavras (words.json, transcrição do MP3), gera a Tia pelo código da skill
(tia_nastacia.py), anima cenas/legenda/efeitos, sintetiza música e efeitos sonoros, mixa e junta no ffmpeg."""
import json, math, os, subprocess, sys, random
import numpy as np
from multiprocessing import Pool
from PIL import ImageFont
from scipy.signal import butter, lfilter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import tia_nastacia as tn

FPS, W, H = 30, 1080, 1920
VOZ = os.path.join(BASE, "voz.mp3")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "mergulho_cadeira.mp4")
TESTE = os.environ.get("TESTE")  # lista de tempos para quadros de teste
FONT = os.path.expanduser("~/.fonts/Rubik.ttf")

# ------------------------------------------------------------------ palavras (transcrição do MP3)
WORDS = json.load(open(os.path.join(BASE, "words.json")))
for w in WORDS:
    if w[0] == "Apoi":
        w[0] = "Apoie"
DUR = round((WORDS[-1][2] + 1.0) * FPS) / FPS
NF = int(round(DUR * FPS))
def wt(txt, n=1):
    """tempo de início da n-ésima ocorrência da palavra"""
    k = 0
    for w, a, b in WORDS:
        if w.lower().strip(",.?!") == txt:
            k += 1
            if k == n:
                return a
    raise KeyError(txt)

KEY = {"braços", "mergulhos", "cadeira", "30", "dias", "tríceps", "trás", "firme", "estável", "primeira", "3", "8",
       "mãos", "borda", "joelhos", "dobrados", "cotovelos", "lentamente", "empurre", "segunda", "12", "segredo",
       "lados", "terceira", "pernas", "calcanhares", "dificuldade", "quarta", "perna", "controle", "força",
       "resistência", "dor", "ombros", "interrompe", "nastácia", "siga"}

# ------------------------------------------------------------------ envelope da voz (boca no ritmo das sílabas)
def _env():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", VOZ, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    b, a = butter(2, [250 / 8000, 3000 / 8000], "band")
    x = lfilter(b, a, x)
    hop = 16000 // 120
    e = np.array([np.sqrt(np.mean(x[i:i + 480] ** 2)) for i in range(0, len(x), hop)])
    e = e / (np.percentile(e, 97) + 1e-9)
    out, v = np.zeros_like(e), 0.0
    for i, s in enumerate(e):  # ataque rápido, soltura de ~40 ms
        v = v + (s - v) * (0.6 if s > v else 0.25)
        out[i] = v
    return out
ENV = _env()

def abertura(t):
    """None = boca fechada (pausa); 0..1 = abertura no ritmo das sílabas."""
    ativo, gap = False, False
    for i, (w, a, b) in enumerate(WORDS):
        if a - 0.02 <= t <= b + 0.03:
            ativo = True
            break
        if i + 1 < len(WORDS) and b < t < WORDS[i + 1][1] and WORDS[i + 1][1] - b < 0.18:
            gap = True
    if not ativo:
        return 0.0 if gap else None
    i = int(t * 120)
    v = float(ENV[min(i, len(ENV) - 1)])
    return max(0.0, min(1.0, (v - 0.12) / 0.65)) ** 0.8

# ------------------------------------------------------------------ boca de perfil animada (única adaptação da skill)
_boca_orig = tn.boca
tn._AB = None
def _boca_lado(x, y, expressao, w=10):
    if expressao != "lado_fala":
        return _boca_orig(x, y, expressao, w)
    a = tn._AB
    if a is None:
        return _boca_orig(x, y, "feliz", w)
    h = 2.0 + 11.0 * a
    return (f'<path d="M{x-9},{y-1} Q{x+1},{y-4} {x+9},{y-3} Q{x+9},{y+h*0.7:.1f} {x+1},{y+h:.1f} Q{x-8},{y+h*0.8:.1f} {x-9},{y-1} Z" '
            f'fill="#3A1208" stroke="{tn.C["boca"]}" stroke-width="3" stroke-linejoin="round"/>'
            f'<ellipse cx="{x+1}" cy="{y+h*0.72:.1f}" rx="{4+2*a:.1f}" ry="{1+h*0.22:.1f}" fill="#C2412E"/>')
tn.boca = _boca_lado

SOMBRA = f'<ellipse cx="200" cy="{tn.CHAO}" rx="120" ry="12" fill="#000" opacity="0.18"/>'
def _miolo(svg):
    return svg[svg.index(">") + 1: svg.rindex("</svg>")].replace(SOMBRA, "")

def tia_lado(pose, bx=0, by=0, ab=None, fala=True):
    tn._AB = ab
    return f'<g transform="translate({bx:.2f},{by:.2f})">' + _miolo(tn.tia_svg("lado", pose, "lado_fala" if fala else "feliz")) + "</g>"

def tia_frente(pose, bx=0, by=0, ab=None, vista="frente"):
    expr = "falando" if ab is not None else "feliz"
    return f'<g transform="translate({bx:.2f},{by:.2f})">' + _miolo(tn.tia_svg(vista, pose, expr, abertura=ab)) + "</g>"

# ------------------------------------------------------------------ easing
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = cl(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout(x): x = cl(x); return 1 - (1 - x) ** 3
def bout(x, s=1.9): x = cl(x); c = s + 1; return 1 + c * (x - 1) ** 3 + s * (x - 1) ** 2
def lerp(a, b, t): return a + (b - a) * t
def keys(t, ks):
    """ks = [(t, v, easing)], easing da chegada; com antecipação/overshoot via 'back'."""
    if t <= ks[0][0]: return ks[0][1]
    for (t0, v0, _), (t1, v1, e) in zip(ks, ks[1:]):
        if t <= t1:
            x = (t - t0) / (t1 - t0)
            f = {"io": eio, "out": eout, "back": bout, "lin": cl}[e](x)
            return v0 + (v1 - v0) * f
    return ks[-1][1]
def pop(t, t0, d=0.32): return 0.0 if t < t0 else 0.35 + 0.65 * bout((t - t0) / d, 2.4)
def fade(t, t0, t1, d=0.2):
    if t < t0: return 0.0
    if t1 is not None and t > t1: return cl(1 - (t - t1) / d)
    return 1.0
def ruido(t, s, f=0.37):
    return math.sin(t * f * 6.283 + s) * 0.6 + math.sin(t * f * 2.71 * 6.283 + 2 * s) * 0.4

# ------------------------------------------------------------------ geometria
def pt(x, y, a, L): r = math.radians(a); return x + L * math.sin(r), y + L * math.cos(r)
def ik(S, P, L1, L2, s):
    dx, dy = P[0] - S[0], P[1] - S[1]
    d = cl(math.hypot(dx, dy), abs(L1 - L2) + 1, L1 + L2 - 0.3)
    b = math.degrees(math.atan2(dx, dy))
    A = math.degrees(math.acos(cl((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1)))
    a1 = b + s * A
    E = pt(S[0], S[1], a1, L1)
    a2 = math.degrees(math.atan2(P[0] - E[0], P[1] - E[1]))
    return a1, a2, E

SFX = []  # (tempo, nome, ganho dB)
def sfx(t, n, g=0.0): SFX.append((round(t, 3), n, g))

# ------------------------------------------------------------------ texto
_fonts = {}
def tw(txt, size):
    if size not in _fonts:
        f = ImageFont.truetype(FONT, size)
        try: f.set_variation_by_axes([800])
        except Exception: pass
        _fonts[size] = f
    return _fonts[size].getlength(txt)
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")
def _fnt(size):
    k = int(round(size))
    if k not in _fonts:
        f = ImageFont.truetype(FONT, k)
        try: f.set_variation_by_axes([800])
        except Exception: pass
        _fonts[k] = f
    return _fonts[k]
def texto(x, y, s, size, fill, w=800, anchor="middle", extra=""):
    """texto centrado de verdade no ponto (x,y): vertical pela altura das maiúsculas, horizontal pela tinta"""
    f = _fnt(size); k = size / round(size)
    cap = -f.getbbox("H", anchor="ls")[1] * k
    x0, _, x1, _ = f.getbbox(s, anchor="ls")
    xs = x - (x0 + x1) / 2 * k if anchor == "middle" else x
    return (f'<text x="{xs:.1f}" y="{y + cap / 2:.1f}" font-family="Rubik" font-weight="{w}" font-size="{size}" fill="{fill}" '
            f'{extra}>{esc(s)}</text>')

# ------------------------------------------------------------------ camera (Tia-unidades -> tela)
class Cam:
    def __init__(s, z=1.0, fx=540, fy=960, sh=(0, 0)): s.z, s.fx, s.fy, s.sh = z, fx, fy, sh
    def tr(s):
        return (f'translate({540 + s.sh[0]:.2f},{960 + s.sh[1]:.2f}) scale({s.z:.4f}) translate({-s.fx:.2f},{-s.fy:.2f}) '
                f'translate(240,0) scale(1.5)')
    def p(s, x, y):
        px, py = 240 + 1.5 * x, 1.5 * y
        return (px - s.fx) * s.z + 540 + s.sh[0], (py - s.fy) * s.z + 960 + s.sh[1]
def foco(x, y): return 240 + 1.5 * x, 1.5 * y

def mao_cam(t, z, fx, fy, amp=2.2):
    """câmera na mão: deriva bem sutil + punch-in depois de cada corte"""
    return Cam(z, fx + amp * ruido(t, 1.3), fy + amp * ruido(t, 4.1, 0.29))

# ------------------------------------------------------------------ elementos gráficos (tela)
def pilula(x, y, txt, cor, t, t0, t1=None, size=34, borda="#FFFFFF", cortxt="#FFFFFF", anc=None, h=60):
    a = fade(t, t0, t1)
    if a <= 0: return ""
    s = pop(t, t0)
    wdt = tw(txt, size) + 44
    lin = ""
    if anc:
        ax, ay = anc
        lin = (f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{ax:.1f}" y2="{ay:.1f}" stroke="#FFFFFF" stroke-width="4" opacity="{a:.2f}"/>'
               f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="{9*s:.1f}" fill="{cor}" stroke="#fff" stroke-width="4" opacity="{a:.2f}"/>')
    return (lin + f'<g opacity="{a:.2f}" transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
            f'<rect x="{-wdt/2-3:.1f}" y="{-h/2+5}" width="{wdt+6:.1f}" height="{h}" rx="{h/2}" fill="#0A1C54" opacity="0.25"/>'
            f'<rect x="{-wdt/2:.1f}" y="{-h/2}" width="{wdt:.1f}" height="{h}" rx="{h/2}" fill="{cor}" stroke="{borda}" stroke-width="5"/>'
            + texto(0, 0, txt, size, cortxt) + "</g>")

def titulo(t, txt, t0=-1):
    wdt = tw(txt, 40) * 0.92 + 56
    s = pop(t, t0) if t0 >= 0 else 1
    return (f'<g transform="translate(540,172) scale({s:.3f})"><rect x="{-wdt/2:.1f}" y="-34" width="{wdt:.1f}" height="68" rx="34" fill="#fff" stroke="#111" stroke-width="3"/>'
            + texto(0, 0, txt, 40, "#111", 700) + "</g>")

def semana(t, n, t0):
    return pilula(180, 330, f"SEMANA {n}", "#F07918", t, t0, size=36, h=64)

def calendario(t, trocas, x=930, y=330):
    """trocas = [(t, numero)]; vira a folha com squash + overshoot"""
    num, tc = trocas[0][1], -9
    for a, n in trocas:
        if t >= a: num, tc = n, a
    k = t - tc
    sy = 0.15 + 0.85 * bout(k / 0.3, 2.6) if k < 0.3 else 1.0
    rot = -8 * (1 - eout(k / 0.4)) if k < 0.4 else 0
    brilho = ""
    if 0 <= k < 0.6 and num in (30,):
        for i in range(8):
            ang = i * 45 + 20
            r1, r2 = 95 + 60 * eout(k / 0.6), 115 + 75 * eout(k / 0.6)
            ox, oy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            brilho += f'<line x1="{r1*ox:.1f}" y1="{r1*oy:.1f}" x2="{r2*ox:.1f}" y2="{r2*oy:.1f}" stroke="#FFC83B" stroke-width="8" stroke-linecap="round" opacity="{1-k/0.6:.2f}"/>'
    return (f'<g transform="translate({x},{y}) rotate({rot:.1f}) scale(1,{sy:.3f})">{brilho}'
            f'<rect x="-78" y="-70" width="156" height="150" rx="20" fill="#0A1C54" opacity="0.25" transform="translate(4,6)"/>'
            f'<rect x="-78" y="-70" width="156" height="150" rx="20" fill="#fff" stroke="#0A1C54" stroke-width="4"/>'
            f'<path d="M-78,-50 Q-78,-70 -58,-70 L58,-70 Q78,-70 78,-50 L78,-28 L-78,-28 Z" fill="#E8263A"/>'
            f'<rect x="-50" y="-84" width="12" height="26" rx="6" fill="#0A1C54"/><rect x="38" y="-84" width="12" height="26" rx="6" fill="#0A1C54"/>'
            + texto(0, -48, "DIA", 26, "#fff") + texto(0, 28, str(num), 78, "#1F2730") + "</g>")

def contador(t, reps, total, t0, x=935, y=640):
    if t < t0: return ""
    n = sum(1 for r in reps if r <= t)
    ult = max([r for r in reps if r <= t], default=-9)
    s = pop(t, t0) * (1 + 0.18 * math.exp(-(t - ult) * 9) if t - ult < 0.6 else 1)
    prog = min(1, n / total)
    return (f'<g transform="translate({x},{y}) scale({s:.3f})">'
            f'<rect x="-92" y="-78" width="184" height="170" rx="24" fill="#0A1C54" opacity="0.55"/>'
            + texto(0, -10, str(n), 92, "#FFC83B", extra='stroke="#0A1C54" stroke-width="6" paint-order="stroke"')
            + texto(0, 52, f"REPS / {total}", 26, "#fff")
            + f'<rect x="-70" y="72" width="140" height="10" rx="5" fill="#fff" opacity="0.3"/>'
            f'<rect x="-70" y="72" width="{140*prog:.1f}" height="10" rx="5" fill="#22AA64"/></g>')

def series(t, txt, t0, x2txt, t2, x=935, y=455):
    o = pilula(x, y, txt, "#7B4DE0", t, t0, size=32, h=56)
    if t >= t2:
        s = pop(t, t2, 0.36)
        o += (f'<g transform="translate({x},{y+70}) scale({s:.3f}) rotate({-6*(1-eout((t-t2)/0.4)):.1f})">'
              + texto(0, 0, x2txt, 74, "#22AA64", extra='stroke="#fff" stroke-width="10" paint-order="stroke"') + "</g>")
    return o

def check(x, y, t, t0, ok=True, r=46):
    if t < t0: return ""
    s = pop(t, t0, 0.36)
    cor = "#22AA64" if ok else "#E8263A"
    sim = ('<path d="M-20,2 L-6,16 L22,-14" fill="none" stroke="#fff" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>' if ok else
           '<path d="M-16,-16 L16,16 M16,-16 L-16,16" stroke="#fff" stroke-width="11" stroke-linecap="round"/>')
    return f'<g transform="translate({x:.1f},{y:.1f}) scale({s*r/46:.3f})"><circle r="46" fill="{cor}" stroke="#fff" stroke-width="6"/>{sim}</g>'

def seta(x, y, ang, cor, s=1.0, op=1.0):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang:.1f}) scale({s:.3f})" opacity="{op:.2f}">'
            f'<path d="M-16,-40 L16,-40 L16,4 L36,4 L0,46 L-36,4 L-16,4 Z" fill="{cor}" stroke="#fff" stroke-width="6" stroke-linejoin="round"/></g>')

def gota(x, y, s=1.0, op=1.0):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.2f})" opacity="{op:.2f}"><path d="M0,-22 Q14,-2 12,8 Q8,20 0,20 Q-8,20 -12,8 Q-14,-2 0,-22 Z" '
            f'fill="#8FD3FF" stroke="#fff" stroke-width="4"/><ellipse cx="-4" cy="6" rx="3" ry="5" fill="#fff"/></g>')

def zigue(x, y, s=1.0, rot=0, op=1.0):
    return (f'<path transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s:.2f})" d="M0,0 L14,-12 L22,4 L36,-10 L44,6" fill="none" '
            f'stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" opacity="{op:.2f}"/>')

def brilho_glow(cx, cy, r, cor, op, gid):
    return (f'<radialGradient id="{gid}"><stop offset="0" stop-color="{cor}" stop-opacity="{op:.2f}"/>'
            f'<stop offset="1" stop-color="{cor}" stop-opacity="0"/></radialGradient><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="url(#{gid})"/>')

def musculo(S, a, s=1.0, lado=-13, L=118):
    """tríceps: forma de músculo vermelha estriada, contorno branco, sobre o braço (coordenadas da Tia)"""
    if s <= 0: return ""
    return (f'<g transform="translate({S[0]:.1f},{S[1]:.1f}) rotate({-a:.1f}) translate({lado},{L*0.47:.1f}) scale({s:.3f})">'
            f'<path d="M0,-40 Q16,-22 14,4 Q12,30 0,42 Q-14,28 -15,2 Q-14,-24 0,-40 Z" fill="#E8263A" stroke="#fff" stroke-width="4"/>'
            f'<path d="M-6,-24 Q-1,0 -6,26 M3,-28 Q9,0 4,30" fill="none" stroke="#FF8A8A" stroke-width="3" stroke-linecap="round"/></g>')

def confete(t, t0, n=70, seed=3, cx=540, cy=700):
    if t < t0 or t > t0 + 3.2: return ""
    rnd = random.Random(seed)
    k = t - t0
    o = []
    cores = ["#FFC83B", "#E8263A", "#22AA64", "#7B4DE0", "#FFFFFF", "#F07918", "#3FA9F5"]
    for i in range(n):
        ang = rnd.uniform(-math.pi, 0)
        v = rnd.uniform(500, 1300)
        x = cx + math.cos(ang) * v * k * 0.9 + 40 * math.sin(k * 6 + i)
        y = cy + math.sin(ang) * v * k + 900 * k * k
        r = rnd.uniform(0, 360) + k * rnd.uniform(200, 700)
        o.append(f'<rect x="-9" y="-5" width="18" height="10" rx="3" fill="{rnd.choice(cores)}" '
                 f'transform="translate({x:.0f},{y:.0f}) rotate({r:.0f}) scale(1,{abs(math.cos(k*8+i)):.2f})" opacity="{cl(3.2-k):.2f}"/>')
    return "".join(o)

def pare(x, y, t, t0):
    if t < t0: return ""
    s = pop(t, t0, 0.38)
    pts = " ".join(f"{70*math.cos(math.radians(22.5+45*i)):.1f},{70*math.sin(math.radians(22.5+45*i)):.1f}" for i in range(8))
    wob = 4 * math.sin((t - t0) * 18) * math.exp(-(t - t0) * 4)
    return (f'<g transform="translate({x},{y}) rotate({wob:.1f}) scale({s:.3f})"><polygon points="{pts}" fill="#E8263A" stroke="#fff" stroke-width="8"/>'
            + texto(0, 0, "PARE", 38, "#fff") + "</g>")

def interrog(x, y, t, t0):
    if t < t0: return ""
    s = pop(t, t0, 0.4)
    b = 6 * math.sin((t - t0) * 7)
    return f'<g transform="translate({x},{y + b:.1f}) scale({s:.3f}) rotate({8*math.sin((t-t0)*3):.1f})">' + texto(0, 0, "?", 150, "#FFC83B", extra='stroke="#0A1C54" stroke-width="10" paint-order="stroke"') + "</g>"

# ------------------------------------------------------------------ cadeiras (azul, família do fundo)
AZ, AZE, AZC, NAV = "#5B8DEF", "#3A68C9", "#9CC0FF", "#0A1C54"
XC, YS = 190, 660  # borda da frente do assento (vista de lado) e altura do assento

def cadeira_lado():
    x0, x1 = XC - 175, XC
    return (f'<rect x="{x0+6}" y="{YS+18}" width="12" height="{tn.CHAO-YS-18}" rx="5" fill="{AZE}" stroke="{NAV}" stroke-width="4"/>'
            f'<rect x="{x1-24}" y="{YS+18}" width="12" height="{tn.CHAO-YS-18}" rx="5" fill="{AZE}" stroke="{NAV}" stroke-width="4"/>'
            f'<rect x="{x0-8}" y="{YS-250}" width="18" height="{tn.CHAO-YS+250}" rx="8" fill="{AZ}" stroke="{NAV}" stroke-width="5"/>'
            f'<rect x="{x1-18}" y="{YS+18}" width="18" height="{tn.CHAO-YS-18}" rx="8" fill="{AZ}" stroke="{NAV}" stroke-width="5"/>'
            f'<rect x="{x0-14}" y="{YS-250}" width="30" height="52" rx="12" fill="{AZ}" stroke="{NAV}" stroke-width="5"/>'
            f'<rect x="{x0-12}" y="{YS-150}" width="26" height="26" rx="10" fill="{AZ}" stroke="{NAV}" stroke-width="5"/>'
            f'<rect x="{x0-14}" y="{YS}" width="{x1-x0+16}" height="24" rx="10" fill="{AZ}" stroke="{NAV}" stroke-width="5"/>'
            f'<rect x="{x0}" y="{YS+5}" width="{x1-x0-14}" height="5" rx="2.5" fill="{AZC}"/>'
            f'<ellipse cx="{(x0+x1)/2}" cy="{tn.CHAO}" rx="110" ry="10" fill="#000" opacity="0.15"/>')

def cadeira_frente(cx, ys, w=150, alto=300, rot=0, piv=None, so_encosto=False, so_assento=False):
    pv = piv or (cx, tn.CHAO)
    g = f'<g transform="rotate({rot:.2f} {pv[0]:.1f} {pv[1]:.1f})">'
    enc = (f'<rect x="{cx-w+8}" y="{ys-alto}" width="18" height="{alto}" rx="8" fill="{AZE}" stroke="{NAV}" stroke-width="5"/>'
           f'<rect x="{cx+w-26}" y="{ys-alto}" width="18" height="{alto}" rx="8" fill="{AZE}" stroke="{NAV}" stroke-width="5"/>'
           f'<rect x="{cx-w+4}" y="{ys-alto-6}" width="{2*w-8}" height="54" rx="14" fill="{AZ}" stroke="{NAV}" stroke-width="5"/>'
           f'<rect x="{cx-w+20}" y="{ys-alto+4}" width="{2*w-40}" height="7" rx="3.5" fill="{AZC}"/>'
           f'<rect x="{cx-w+26}" y="{ys-alto*0.55}" width="{2*w-52}" height="26" rx="10" fill="{AZ}" stroke="{NAV}" stroke-width="5"/>')
    pernas = (f'<rect x="{cx-w+22}" y="{ys+10}" width="14" height="{tn.CHAO-ys-24}" rx="6" fill="{AZE}" stroke="{NAV}" stroke-width="4"/>'
              f'<rect x="{cx+w-36}" y="{ys+10}" width="14" height="{tn.CHAO-ys-24}" rx="6" fill="{AZE}" stroke="{NAV}" stroke-width="4"/>'
              f'<rect x="{cx-w+2}" y="{ys+10}" width="20" height="{tn.CHAO-ys-10}" rx="8" fill="{AZ}" stroke="{NAV}" stroke-width="5"/>'
              f'<rect x="{cx+w-22}" y="{ys+10}" width="20" height="{tn.CHAO-ys-10}" rx="8" fill="{AZ}" stroke="{NAV}" stroke-width="5"/>')
    ass = (f'<path d="M{cx-w+18},{ys-22} L{cx+w-18},{ys-22} L{cx+w},{ys} L{cx-w},{ys} Z" fill="{AZC}" stroke="{NAV}" stroke-width="5" stroke-linejoin="round"/>'
           f'<rect x="{cx-w}" y="{ys-2}" width="{2*w}" height="26" rx="9" fill="{AZ}" stroke="{NAV}" stroke-width="5"/>')
    if so_encosto: return g + enc + "</g>"
    if so_assento: return g + pernas + ass + "</g>"
    return g + enc + pernas + ass + f'<ellipse cx="{cx}" cy="{tn.CHAO}" rx="{w+20}" ry="10" fill="#000" opacity="0.15"/></g>'

def fundo_palco():
    hz = 883 / 1.5
    return (f'<rect x="-3000" y="{hz:.1f}" width="7000" height="4000" fill="url(#chao)"/>'
            f'<line x1="-3000" y1="{hz:.1f}" x2="4000" y2="{hz:.1f}" stroke="#346ACE" stroke-width="3"/>')

DEFS = ('<defs><linearGradient id="ceu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
        '<linearGradient id="chao" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2258C8"/><stop offset="0.5" stop-color="#1A48AA"/><stop offset="1" stop-color="#143C92"/></linearGradient>'
        '<linearGradient id="faixa" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#143C92" stop-opacity="0"/><stop offset="0.18" stop-color="#143C92" stop-opacity="1"/><stop offset="1" stop-color="#0F2F78"/></linearGradient>'
        '<radialGradient id="vinh" cx="0.5" cy="0.45" r="0.75"><stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.28"/></radialGradient></defs>')

# ------------------------------------------------------------------ mergulho de lado (IK: mãos presas na borda, pés presos no chão)
PE_DOBRADO = (470, 836, 0.0)
PE_ESTICADO = (512, 824, 28.0)
QUADRIL_CIMA = (252, 608)
PE_SENTADA = (330, 836, 0.0)

def _pose_ik(hip, tr, af, at, pe_f, pe_t, levantar=0.0, mao_dx=0.0, mao_dy=0.0):
    hipx, hipy = hip
    bx, by = hipx - 200, hipy - 505
    sx, sy = pt(200, 505, 180 - tr, 200)
    Sf, St = (sx + 4, sy + 8), (sx - 6, sy + 4)
    Pf = (XC - 4 + mao_dx - bx, YS - 15 + mao_dy - by)
    Pt = (XC - 12 + mao_dx - bx, YS - 15 + mao_dy - by)
    of, ff, _ = ik(Sf, Pf, 118, 108, -1)
    ot, ft, _ = ik(St, Pt, 118, 108, -1)
    cf, sf, _ = ik((208, 511), (af[0] - bx, af[1] - by), 165, 160, 1)
    ct, st, _ = ik((202, 511), (at[0] - bx, at[1] - by), 165, 160, 1)
    jf, jt = min(0, sf - cf), min(0, st - ct)
    pf = pe_f
    if levantar > 0:
        cf, jf, pf = lerp(cf, 80, levantar), lerp(jf, -4, levantar), lerp(pe_f, 12, levantar)
    pose = dict(tronco=tr, coxa_f=min(cf, 94), joelho_f=jf, coxa_t=min(ct, 94), joelho_t=jt, pe_f=pf, pe_t=pe_t,
                ombro_f=of, cotovelo_f=max(0, ff - of), ombro_t=ot, cotovelo_t=max(0, ft - ot), chao=False)
    info = dict(bx=bx, by=by, ombro=(Sf[0] + bx, Sf[1] + by), a_braco=of, mao=(XC - 4, YS - 5),
                cabeca=pt(hipx, hipy, 180 - tr, 318), joelho=pt(208 + bx, 511 + by, cf, 165),
                calcanhar=(af[0] - 22, tn.CHAO - 4), pe=(af[0] + 30, af[1]))
    return pose, info

def _resp(t): return 1.2 * math.sin(t * 2 * math.pi / 3.4)

def pose_mergulho(u, esticar=0.0, levantar=0.0, t=0.0):
    """u = profundidade (0 em cima, 1 embaixo, com overshoot); esticar 0..1 = joelhos dobrados -> pernas esticadas;
    levantar 0..1 = perna da frente no ar. Mãos presas na borda, pés presos no chão, tronco quase reto (como na referência)."""
    hip = (QUADRIL_CIMA[0] - lerp(4, 15, esticar) * u, QUADRIL_CIMA[1] + 84 * u + _resp(t))
    ax, ay, pe = (lerp(a, b, esticar) for a, b in zip(PE_DOBRADO, PE_ESTICADO))
    return _pose_ik(hip, 2 + 6 * u, (ax, ay), (ax - 10, ay), pe, pe, levantar)

def ciclo(fase):
    """uma repetição: antecipação, descida lenta, pausa embaixo, subida com overshoot, assentamento"""
    f = fase % 1.0
    if f < 0.08: return -0.05 * eio(f / 0.08)
    if f < 0.52: return lerp(-0.05, 1.0, eio((f - 0.08) / 0.44))
    if f < 0.60: return 1.0
    if f < 0.86: return lerp(1.0, -0.06, eout((f - 0.60) / 0.26))
    return lerp(-0.06, 0.0, eio((f - 0.86) / 0.14))

def reps_u(t, inicio, periodo):
    if t < inicio: return 0.0
    return ciclo((t - inicio) / periodo)

def reps_tempos(inicio, periodo, fim):
    r, k = [], 0
    while inicio + (k + 0.86) * periodo < fim:
        r.append(inicio + (k + 0.86) * periodo); k += 1
    return r

# ------------------------------------------------------------------ cenas
CORTES = [0.0, 6.62, 9.72, 12.62, 16.20, 20.35, 30.62, 35.12, 40.92, 48.95, 56.35, 62.25, 65.75, DUR]

def cena_de(t):
    for i in range(len(CORTES) - 1):
        if CORTES[i] <= t < CORTES[i + 1]: return i
    return len(CORTES) - 2

def punch(t, c, amt=0.06):
    k = t - CORTES[c]
    return 1 + amt * (1 - eout(k / 0.35)) if k < 0.35 else 1.0

# tempos de repetição por cena (para o contador e o clique)
R1 = (0.0, 1.9); R5 = (16.40, 2.0); R8 = (30.75, 1.6); R10a = (41.00, 2.0); R10b = (45.30, 2.0); R11a = (49.05, 2.2); R11b = (52.40, 2.2)
REPS5 = reps_tempos(*R5, 20.35)
REPS8 = reps_tempos(*R8, 35.12)
REPS10 = reps_tempos(*R10a, 43.2) + reps_tempos(*R10b, 48.95)
REPS11 = reps_tempos(*R11a, 51.3) + reps_tempos(*R11b, 56.35)
REPS6 = [29.0 + 0.9]

T_DESLIZA = (22.25, 23.35)

def u_cena6(t):
    if t < 24.64: return -0.04 * math.sin((t - T_DESLIZA[1]) * 2.2) ** 2  # pequenos ajustes em cima (nada congelado)
    if t < 27.2: return eio((t - 24.64) / 2.56)
    if t < 29.0: return 1.0 + 0.015 * math.sin((t - 27.2) * 9)  # tremidinha segurando embaixo
    if t < 29.9: return lerp(1.0, -0.07, eout((t - 29.0) / 0.9))
    return lerp(-0.07, 0, eio((t - 29.9) / 0.4))

def pose_cena6(t):
    """como na referência: sentada na cadeira -> apoia as mãos na borda -> desliza para a frente -> desce e sobe"""
    t0, t1 = T_DESLIZA
    if t >= t1:
        return pose_mergulho(u_cena6(t), 0, 0, t)
    ta = wt("apoie")
    km = eio((t - ta) / 0.45)  # mãos sobem um pouco e pousam na borda
    mdx, mdy = 30 * (1 - km), -40 * (1 - km) + 10 * math.sin(math.pi * km)
    if t < t0:
        return _pose_ik((145, 606 + _resp(t)), 8, PE_SENTADA[:2], (PE_SENTADA[0] - 10, 836), 0, 0, 0, mdx, mdy)
    k = (t - t0) / (t1 - t0)
    e = eio(k)
    hip = (lerp(145, QUADRIL_CIMA[0], e), lerp(606, QUADRIL_CIMA[1], e) - 16 * math.sin(math.pi * k) + _resp(t))
    tr = lerp(8, 2, e) + 4 * math.sin(math.pi * cl(k * 1.4))  # antecipação: inclina antes de deslizar
    def passo(kk):
        kk = eio(kk); return lerp(PE_SENTADA[0], PE_DOBRADO[0], kk), 836 - 30 * math.sin(math.pi * kk)
    at = passo(cl(k / 0.55)); af = passo(cl((k - 0.35) / 0.65))
    return _pose_ik(hip, tr, af, (at[0] - 10, at[1]), 0, 0)

def cena_mergulho(t, u, esticar=0.0, levantar=0.0, ab=None, cam=None, glow_tri=0.0, tremor=0.0, suor=None, pi=None):
    pose, inf = pi if pi else pose_mergulho(u, esticar, levantar, t)
    if tremor:
        pose["tronco"] += tremor * math.sin(t * 38)
    st = cadeira_lado()
    st += f'<ellipse cx="{inf["pe"][0]-10:.1f}" cy="{tn.CHAO}" rx="70" ry="9" fill="#000" opacity="0.16"/>'
    st += tia_lado(pose, inf["bx"], inf["by"], ab)
    if glow_tri > 0:
        st += brilho_glow(*pt(*inf["ombro"], inf["a_braco"], 60), 95, "#FF5A3A", 0.55 * glow_tri, "gt")
        st += musculo(inf["ombro"], inf["a_braco"], glow_tri)
    if suor is not None:
        k = (t - suor) % 1.6
        hx, hy = inf["cabeca"]
        st += gota(hx + 70 + 60 * k, hy - 40 - 140 * k + 260 * k * k, 0.9, cl(1.4 - k))
        st += gota(hx - 40 - 50 * k, hy - 60 - 120 * k + 240 * k * k, 0.7, cl(1.2 - k))
    return st, inf

def frame(n):
    t = n / FPS
    c = cena_de(t)
    ab = abertura(t)
    st, ov = "", ""  # palco (unidades da Tia, com câmera) e sobreposição (tela)
    cam = Cam()
    TIT = "MERGULHO NA CADEIRA"

    if c == 0:  # GANCHO: no meio da ação, close, tríceps em brasa, calendário correndo para 30
        u = ciclo(0.32 + t / 1.9)
        z = keys(t, [(0, 1.75, "lin"), (0.35, 1.32, "back"), (6.6, 1.45, "io")])
        sh = (14 * math.exp(-t * 6) * math.sin(t * 60), 10 * math.exp(-t * 6) * math.cos(t * 50))
        cam = Cam(z, *foco(215, 545)); cam.sh = sh
        s, inf = cena_mergulho(t, u, ab=ab, glow_tri=0.75 + 0.25 * math.sin(t * 7))
        st += s
        for i in range(3):
            k = (t * 1.5 + i / 3) % 1
            ox, oy = pt(*inf["ombro"], inf["a_braco"], 70)
            st += zigue(ox - 70 - 20 * k, oy - 30 - 40 * k + i * 25, 0.9, -20, cl(1.2 - k))
        ov += titulo(t, TIT)
        ov += pilula(250, 560, "MERGULHO", "#7B4DE0", t, wt("mergulhos"), anc=cam.p(*inf["ombro"]))
        ov += pilula(300, 1180, "NA CADEIRA", "#3FA9F5", t, wt("cadeira"), anc=cam.p(XC - 80, YS + 10))
        ov += calendario(t, [(0, 27), (wt("todos"), 28), (wt("dias"), 29), (wt("30"), 30)])
        ov += interrog(880, 560, t, wt("dias", 2))
        ov += pilula(180, 330, "30 DIAS", "#E8263A", t, 0.05, size=38, h=66)

    elif c == 1:  # tríceps de lado (falando)
        tt = t - CORTES[1]
        p = dict(tronco=1 * math.sin(t * 1.8), ombro_f=keys(t, [(6.6, 4, "lin"), (8.9, 4, "lin"), (9.25, -26, "back")]),
                 cotovelo_f=keys(t, [(6.6, 12, "lin"), (8.9, 12, "lin"), (9.25, 4, "back")]), ombro_t=-4, cotovelo_t=12)
        p["ombro_f"] += 2 * math.sin(t * 2.1)
        z = keys(t, [(6.62, 1.12, "lin"), (8.95, 1.12, "io"), (9.3, 1.75, "back")]) * punch(t, 1)
        cam = mao_cam(t, z, *foco(keys(t, [(8.95, 205, "lin"), (9.3, 215, "io")]), keys(t, [(8.95, 470, "lin"), (9.3, 390, "io")])))
        st += tia_lado(p, 0, 1.5 * math.sin(t * 1.85), ab)
        hx, hy = 200, 505
        sx, sy = pt(hx, hy, 180 - p["tronco"], 200)
        S = (sx + 4, sy + 8)
        if t >= wt("tríceps"):
            s = pop(t, wt("tríceps"))
            st += brilho_glow(*pt(*S, p["ombro_f"], 60), 90, "#FF5A3A", 0.5, "g1") + musculo(S, p["ombro_f"], s)
            ov += pilula(260, 520, "TRÍCEPS", "#E8263A", t, wt("tríceps"), anc=cam.p(*pt(*S, p["ombro_f"], 55)), size=40, h=68)

    elif c == 2:  # costas: tríceps nos dois braços
        p = dict(ombro_e=keys(t, [(9.72, 8, "lin"), (10.1, 20, "back")]), ombro_d=keys(t, [(9.72, 8, "lin"), (10.1, 20, "back")]),
                 cotovelo_e=6, cotovelo_d=6)
        p["ombro_e"] += 1.5 * math.sin(t * 2); p["ombro_d"] += 1.5 * math.sin(t * 2 + 0.5)
        z = keys(t, [(9.72, 1.3, "lin"), (12.6, 1.42, "io")]) * punch(t, 2)
        cam = mao_cam(t, z, *foco(200, 420))
        st += tia_frente(p, 0, 1.4 * math.sin(t * 1.85), None, "costas")
        dy0 = tn._dy_chao(dict(tn.POSE_FRENTE, **p), 505)
        for lado, sgn in (("e", -1), ("d", 1)):
            S = (200 + sgn * 96, 505 - 178 + dy0)
            a = p["ombro_" + lado] * sgn
            s = pop(t, wt("músculo"))
            if t >= wt("músculo"):
                st += brilho_glow(*pt(*S, a, 60), 80, "#FF5A3A", 0.45, "g2" + lado) + musculo(S, a, s, lado=0)
                ov += pilula(540 + sgn * 330, 760, "TRÍCEPS", "#E8263A", t, wt("músculo") + (0.12 if sgn > 0 else 0),
                             anc=cam.p(*pt(*S, a, 60)), size=34)
        ov += pilula(540, 330, "PARTE DE TRÁS", "#3FA9F5", t, wt("trás"), size=40, h=70)
        if t > wt("trás"):
            k = (t - wt("trás")) % 0.8
            for sgn in (-1, 1):
                x, y = cam.p(200 + sgn * 150, 340)
                ov += seta(x + sgn * 40, y - 10 * math.sin(k * 7.85), 180 + sgn * 0, "#FFC83B", 0.9)

    elif c == 3:  # só uma cadeira firme e estável (frente, falando, aponta para a cadeira bamba)
        tc, tf = wt("cadeira", 2), wt("firme")
        gesto = keys(t, [(12.62, 0, "lin"), (tc - 0.25, 0, "lin"), (tc - 0.1, -0.12, "io"), (tc + 0.25, 1, "back"), (15.6, 1, "lin"), (16.1, 0.2, "io")])
        p = dict(ombro_e=lerp(8, 62, gesto) + 2 * math.sin(t * 2), cotovelo_e=lerp(0, 18, gesto),
                 ombro_d=8 + 3 * math.sin(t * 2.3) + 10 * eout(cl((t - 12.74) / 0.3)) * (1 - eout(cl((t - 13.4) / 0.4))), cotovelo_d=-10)
        z = keys(t, [(12.62, 1.05, "lin"), (16.2, 1.12, "io")]) * punch(t, 3)
        cam = mao_cam(t, z, *foco(140, 480))
        if t >= tc:
            wob = 0 if t >= tf else 9 * math.sin((t - tc) * 30)
            wob2 = 3 * math.sin((t - tf) * 25) * math.exp(-(t - tf) * 10) if t >= tf else 0
            s = pop(t, tc)
            piv = (-90 + (70 if wob > 0 else -70), tn.CHAO)
            st += f'<g transform="translate(-90,{tn.CHAO}) scale({s:.3f}) translate(90,{-tn.CHAO})">' + cadeira_frente(-90, 640, 105, 240, wob + wob2, piv) + "</g>"
            if t < tf:
                k = (t - tc) * 3
                x, y = cam.p(-200, 520)
                ov += zigue(x, y, 1.2, 200, 0.9) + zigue(x + 300, y + 30, 1.2, -20, 0.9)
        st += tia_frente(p, 90, 1.4 * math.sin(t * 1.85), ab)
        ov += pilula(300, 330, "SÓ ISSO!", "#7B4DE0", t, wt("só"), size=38, h=66)
        ov += check(*cam.p(-90, 540), t, tf)
        ov += pilula(330, 1140, "FIRME E ESTÁVEL", "#22AA64", t, wt("estável"), size=34)

    elif c in (4, 5, 6, 8, 9):  # semanas (de lado, repetições contínuas)
        if c == 4:
            u = reps_u(t, *R5); esticar = levantar = 0; sem, dia = 1, 1
            z, fx, fy = 1.08, 650, 950
        elif c == 5:
            u = u_cena6(t); esticar = levantar = 0; sem, dia = 1, 1
            z, fx, fy = 1.08, 650, 950
            hx_, hy_ = foco(XC + 20, YS - 150); kx_, ky_ = foco(320, 590)
            K = [(20.35, (1.08, 650, 950), "lin"), (20.95, (1.08, 650, 950), "lin"), (21.4, (1.35, hx_, hy_), "back"),
                 (22.05, (1.35, hx_, hy_), "lin"), (22.45, (1.08, 650, 950), "io"), (23.3, (1.08, 650, 950), "lin"),
                 (23.7, (1.3, kx_, ky_), "back"), (24.6, (1.3, kx_, ky_), "lin"), (25.05, (1.08, 650, 950), "io")]
            z, fx, fy = (keys(t, [(a, v[i_], e) for a, v, e in K]) for i_ in range(3))
        elif c == 6:
            u = reps_u(t, *R8); esticar = levantar = 0; sem, dia = 2, 8
            z, fx, fy = 1.08, 650, 950
        elif c == 8:
            te = wt("estenda")
            u = reps_u(t, *R10a) if t < 43.2 else (reps_u(t, *R10b) if t >= R10b[0] else 0.012 * math.sin((t - 43.2) * 3))
            esticar = bout((t - te) / 0.7, 1.4) if t >= te else 0; levantar = 0; sem, dia = 3, 15
            z, fx, fy = keys(t, [(40.92, 1.1, "lin"), (45.6, 1.1, "lin"), (46.0, 1.4, "io"), (47.1, 1.4, "lin"), (47.5, 1.1, "io")]), 650, 950
            if 45.6 <= t < 47.5:
                k = eio((t - 45.6) / 0.4) if t < 47.1 else 1 - eio((t - 47.1) / 0.4)
                fx, fy = lerp(630, foco(450, 0)[0], k), lerp(950, foco(0, 760)[1], k)
        else:
            tl = wt("levantar")
            u = reps_u(t, *R11a) if t < 51.3 else (reps_u(t, *R11b) if t >= R11b[0] else 0.0)
            esticar = 1
            levantar = keys(t, [(tl - 0.2, 0, "lin"), (tl, -0.08, "io"), (tl + 0.55, 1.0, "back")]) if t >= tl - 0.2 else 0
            sem, dia = 4, 22
            z, fx, fy = 1.08, 650, 950
        z *= punch(t, c)
        cam = mao_cam(t, z, fx, fy)
        glow = 0.0
        if c == 5 and t >= wt("cotovelos"): glow = 0.5 + 0.2 * math.sin(t * 6)
        s, inf = cena_mergulho(t, u, esticar, max(0, levantar), ab, cam, glow,
                               pi=(pose_cena6(t) if c == 5 else None), tremor=0.35 if (c == 9 and t > wt("levantar") + 0.6) else 0,
                               suor=(33.0 if c == 6 else 47.3 if (c == 8 and t > 47.3) else 52.5 if (c == 9 and t > 52.5) else None))
        st += s
        ov += titulo(t, TIT)
        tsem = {4: wt("primeira"), 6: wt("segunda"), 8: wt("terceira"), 9: wt("quarta")}.get(c, -1)
        ov += semana(t, sem, tsem if c != 5 else -1)
        ant = {4: None, 5: None, 6: 1, 8: 8, 9: 15}[c]
        trocas = [(0, dia)] if ant is None else [(0, ant), (tsem, dia)]
        ov += calendario(t, trocas)
        if c == 4:
            ov += series(t, "3 SÉRIES", wt("3"), "×8", wt("8"))
            ov += contador(t, REPS5, 8, wt("repetições"), y=760)
        elif c == 5:
            ov += series(t, "3 SÉRIES", -1, "×8", -1)
            ov += pilula(330, 520, "MÃOS NA BORDA", "#7B4DE0", t, wt("mãos"), wt("mantenha") - 0.1, anc=cam.p(*inf["mao"]))
            ov += pilula(700, 520, "JOELHOS DOBRADOS", "#3FA9F5", t, wt("joelhos"), wt("flexione") - 0.1, anc=cam.p(*inf["joelho"]))
            if wt("joelhos") <= t < wt("flexione"):
                x, y = cam.p(*inf["joelho"])
                ov += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{70*pop(t, wt("joelhos")):.1f}" fill="none" stroke="#FFC83B" stroke-width="8"/>'
            if wt("flexione") <= t < 29.0:
                x, y = cam.p(inf["ombro"][0] + 70, inf["ombro"][1] - 30)
                ov += seta(x, y + 30 * ((t * 1.2) % 1), 0, "#E8263A", pop(t, wt("flexione")))
                ov += pilula(330, 520, "DESCE DEVAGAR", "#E8263A", t, wt("lentamente"), 29.0)
            if t >= 29.0:
                x, y = cam.p(inf["ombro"][0] + 70, inf["ombro"][1] - 30)
                ov += seta(x, y - 30 * ((t * 1.2) % 1), 180, "#22AA64", pop(t, 29.0))
                ov += pilula(330, 520, "EMPURRA E SOBE", "#22AA64", t, 29.0)
            ov += contador(t, REPS6, 8, -1, y=760)
        elif c == 6:
            ov += series(t, "3 SÉRIES", wt("3", 2), "×12", wt("12"))
            ov += contador(t, REPS8, 12, wt("repetições", 2), y=760)
        elif c == 8:
            ov += series(t, "3 SÉRIES", 40.92, "×12", 40.92)
            ov += contador(t, REPS10, 12, 40.92, y=760)
            ov += pilula(330, 520, "PERNAS ESTICADAS", "#7B4DE0", t, wt("estenda"), wt("calcanhares") - 0.1)
            if t >= wt("calcanhares"):
                ov += pilula(330, 520, "SÓ OS CALCANHARES", "#7B4DE0", t, wt("calcanhares"), wt("isso") - 0.05, anc=cam.p(*inf["calcanhar"]))
                if t < wt("isso"):
                    x, y = cam.p(*inf["calcanhar"])
                    ov += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{55*pop(t, wt("calcanhares")):.1f}" fill="none" stroke="#FFC83B" stroke-width="8"/>'
            ov += pilula(330, 520, "+ DIFÍCIL", "#E8263A", t, wt("dificuldade"), size=40, h=68)
            if t >= wt("estenda"):
                k = (t - wt("estenda"))
                if k < 1.0:
                    x, y = cam.p(inf["pe"][0] + 30, tn.CHAO - 40)
                    ov += seta(x, y, -90, "#FFC83B", pop(t, wt("estenda")), cl(1.5 - k * 1.5))
        else:
            ov += series(t, "3 SÉRIES", 48.95, "×12", 48.95)
            ov += contador(t, REPS11, 12, 48.95, y=760)
            tl = wt("levantar")
            ov += pilula(330, 520, "UMA PERNA NO AR", "#7B4DE0", t, wt("uma", 2) if wt("uma", 2) > 49 else tl, wt("somente") - 0.05)
            if tl <= t < tl + 1.2:
                x, y = cam.p(inf["pe"][0] - 20, inf["pe"][1] - 120)
                ov += seta(x, y - 40 * eout((t - tl) / 1.2), 180, "#22AA64", pop(t, tl))
            ov += pilula(330, 520, "SÓ COM CONTROLE", "#F07918", t, wt("somente"), size=34)
            if t >= wt("força"):
                hx, hy = cam.p(*inf["cabeca"])
                for i in range(2):
                    kk = (t * 2 + i * 0.5) % 1
                    ov += zigue(hx + 90 + 20 * kk, hy - 80 - 30 * i, 1.0, -30 + 20 * i, cl(1.3 - kk))

    elif c == 7:  # frente, do tronco para cima: cotovelos para trás x cotovelos abertos
        dy0 = tn._dy_chao(dict(tn.POSE_FRENTE), 505)
        ys = 505 - 178 + dy0 + 222 + 15  # assento na altura em que o braço fica quase esticado em cima
        tabre = wt("sem", 1) if wt("sem", 1) > 35 else 38.7
        D = 78 * ciclo((t - 35.2) / 1.8)
        abre = eio((t - tabre) / 0.35)
        p = {}
        for lado, sgn in (("e", -1), ("d", 1)):
            S = (200 + sgn * 96, 505 - 178 + dy0 + D)
            P = (200 + sgn * 132, ys - 30)
            # cotovelo para trás (rente ao corpo) x cotovelo aberto para o lado
            # certo: braço rente ao corpo, cotovelo vai para trás (mão some atrás do assento)
            a1t = sgn * (5 + 3 * D / 78); a2t = a1t + sgn * (-4 - 6 * D / 78)
            a1f, a2f, _ = ik(S, P, 118, 108, sgn)
            a1, a2 = lerp(a1t, a1f, abre), lerp(a2t, a2f, abre)
            p["ombro_" + lado] = a1 * sgn
            p["cotovelo_" + lado] = (a2 - a1) * sgn
        z = keys(t, [(35.12, 1.22, "lin"), (40.9, 1.3, "io")]) * punch(t, 7)
        sh = (0, 0)
        if t >= tabre:
            k = t - tabre
            sh = (10 * math.exp(-k * 7) * math.sin(k * 55), 0)
        ycorte = ys + 26
        cam = Cam(z, 540, 1.5 * ys - (1350 - 960) / z, sh)
        st += cadeira_frente(200, ys, 160, 300, so_encosto=True)
        st += f'<rect x="{200-160}" y="{ys-2}" width="320" height="26" rx="9" fill="{AZ}" stroke="{NAV}" stroke-width="5"/>'
        st += (f'<clipPath id="cl7"><rect x="-400" y="-200" width="1200" height="{ycorte+200:.1f}"/></clipPath>'
               f'<g clip-path="url(#cl7)">' + tia_frente(p, 0, D, ab) + "</g>")
        st += f'<rect x="-3000" y="{ycorte:.1f}" width="7000" height="900" fill="url(#faixa)"/>'
        ok_t = wt("cotovelos", 2) if t < tabre else None
        for sgn, lado in ((-1, "e"), (1, "d")):
            S = (200 + sgn * 96, 505 - 178 + dy0 + D)
            E = pt(*S, p["ombro_" + lado] * sgn, 118)
            ex, ey = cam.p(*E)
            if t >= tabre:
                ov += seta(ex + sgn * 80, ey, -90 * sgn, "#E8263A", 0.8 * pop(t, tabre), 1)
        ov += pilula(540, 330, "O SEGREDO", "#FFC83B", t, wt("segredo"), wt("cotovelos", 2) - 0.05, cortxt="#1F2730", size=40, h=70)
        ov += pilula(540, 330, "COTOVELOS PARA TRÁS", "#22AA64", t, wt("cotovelos", 2), tabre - 0.05, size=36, h=66)
        ov += check(860, 520, t, wt("trás", 2)) if t < tabre else ""
        if t >= tabre:
            ov += pilula(540, 330, "SEM ABRIR PARA OS LADOS", "#E8263A", t, tabre, size=34, h=66)
            ov += check(860, 520, t, tabre + 0.1, ok=False)

    elif c == 10:  # resultado: 30 dias, duplo bíceps
        tm = wt("melhorar")
        g = keys(t, [(56.35, 0, "lin"), (tm - 0.3, 0, "lin"), (tm - 0.05, -0.12, "io"), (tm + 0.4, 1.0, "back")])
        flex = 0
        for kw in (wt("força", 2), wt("resistência")):
            if t >= kw:
                flex += 1 * math.exp(-(t - kw) * 3) * math.sin((t - kw) * 9)
        p = dict(ombro_e=lerp(8, 92, g) + 3 * math.sin(t * 2.2), cotovelo_e=lerp(0, 92, g) + 12 * flex,
                 ombro_d=lerp(8, 92, g) + 3 * math.sin(t * 2.2 + 0.4), cotovelo_d=lerp(0, 92, g) + 12 * flex)
        z = keys(t, [(56.35, 1.0, "lin"), (62.2, 1.14, "io")]) * punch(t, 10)
        cam = mao_cam(t, z, *foco(200, 470))
        st += tia_frente(p, 0, 1.5 * math.sin(t * 1.9), ab)
        dy0 = tn._dy_chao(dict(tn.POSE_FRENTE, **p), 505)
        if t >= wt("tríceps", 2) - 0.6:
            for lado, sgn in (("e", -1), ("d", 1)):
                S = (200 + sgn * 96, 505 - 178 + dy0 + 1.5 * math.sin(t * 1.9))
                a = p["ombro_" + lado] * sgn
                st += brilho_glow(*pt(*S, a, 60), 80, "#FF5A3A", 0.45, "g3" + lado) + musculo(S, a, pop(t, wt("tríceps", 2) - 0.6), lado=-sgn * 12)
        ov += calendario(t, [(0, 22), (wt("30", 2), 30)])
        ov += pilula(215, 1060, "+ FORÇA", "#22AA64", t, wt("força", 2), size=42, h=72)
        ov += pilula(870, 1190, "+ RESISTÊNCIA", "#22AA64", t, wt("resistência"), size=38, h=68)
        if t >= wt("30", 2):
            k = (t - wt("30", 2))
            for i in range(6):
                ang = i * 60 + k * 40
                r = 330 + 20 * math.sin(k * 4 + i)
                x, y = 540 + r * math.cos(math.radians(ang)), 760 + r * 0.9 * math.sin(math.radians(ang))
                s = 0.6 + 0.4 * math.sin(k * 6 + i)
                ov += f'<path transform="translate({x:.0f},{y:.0f}) scale({s:.2f})" d="M0,-22 Q3,-3 22,0 Q3,3 0,22 Q-3,3 -22,0 Q-3,-3 0,-22 Z" fill="#FFC83B" opacity="{cl(k*3):.2f}"/>'

    elif c == 11:  # alerta: dor no ombro -> pare
        ti = wt("interrompe")
        up = keys(t, [(62.25, 0, "lin"), (ti - 0.25, 0, "lin"), (ti - 0.08, -0.15, "io"), (ti + 0.3, 1, "back")])
        p = dict(ombro_e=8 + 2 * math.sin(t * 2), cotovelo_e=0, ombro_d=lerp(8, 128, up), cotovelo_d=lerp(-4, 40, up))
        z = keys(t, [(62.25, 1.25, "lin"), (65.7, 1.3, "io")]) * punch(t, 11)
        sh = (0, 0)
        if t >= ti:
            k = t - ti
            sh = (12 * math.exp(-k * 6) * math.sin(k * 60), 8 * math.exp(-k * 6) * math.cos(k * 47))
        cam = Cam(z, *foco(200, 385), sh)
        st += tia_frente(p, 0, 1.4 * math.sin(t * 1.9), ab)
        if t >= wt("dor"):
            for sgn in (-1, 1):
                S = (200 + sgn * 100, 505 - 178)
                st += brilho_glow(*S, 80, "#FF3A2A", 0.6 + 0.2 * math.sin(t * 10), "g4" + str(sgn))
                x, y = cam.p(*S)
                for i in range(2):
                    kk = (t * 2.2 + i * 0.5) % 1
                    ov += zigue(x + sgn * (40 + 25 * kk) - (44 if sgn < 0 else 0), y - 60 - 25 * kk + 30 * i, 1.0, sgn * -20, cl(1.3 - kk))
        ov += pilula(540, 250, "DOR NO OMBRO?", "#E8263A", t, wt("dor"), size=40, h=70)
        ov += pare(830, 1080, t, ti)

    else:  # CTA: frente, zoom do tronco para corpo inteiro, cadeira-cabide, bíceps com zoom, confete
        ts = wt("me") if wt("me") > 65 else 69.54
        g = keys(t, [(65.75, 0, "lin"), (ts - 0.25, 0, "lin"), (ts - 0.05, -0.15, "io"), (ts + 0.4, 1.0, "back")])
        flex = math.sin((t - ts) * 5) * 0.5 + 0.5 if t > ts + 0.5 else 0
        p = dict(ombro_e=lerp(8, 92, g) + 2 * math.sin(t * 2), cotovelo_e=lerp(0, 90, g) + 10 * flex,
                 ombro_d=lerp(8, 92, g) + 2 * math.sin(t * 2.2), cotovelo_d=lerp(0, 90, g) + 10 * flex)
        if t < ts - 0.25:  # gesto de fala com a mão direita
            p["ombro_d"] += 14 * eio(cl((t - 66.0) / 0.4)) * (1 - eio(cl((t - 67.6) / 0.5)))
            p["cotovelo_d"] += 55 * eio(cl((t - 66.0) / 0.4)) * (1 - eio(cl((t - 67.6) / 0.5)))
        z = keys(t, [(65.75, 2.1, "lin"), (68.4, 1.0, "io"), (ts, 1.0, "lin"), (ts + 0.5, 1.5, "back"), (DUR, 1.36, "io")])
        fyk = keys(t, [(65.75, 430, "lin"), (68.4, 470, "io"), (ts, 470, "lin"), (ts + 0.5, 330, "io"), (DUR, 350, "io")])
        fxk = keys(t, [(65.75, 240, "lin"), (68.4, 160, "io"), (ts, 160, "lin"), (ts + 0.5, 240, "io")])
        cam = mao_cam(t, z, *foco(fxk, fyk))
        # cadeira-cabide (piada): roupas caindo na cadeira
        cx, ys = -70, 690
        st += cadeira_frente(cx, ys, 92, 230)
        cores = ["#22AA64", "#7B4DE0", "#FF7AB6", "#3FA9F5", "#FFC83B", "#E8263A"]
        base = ys - 22
        for i, cor in enumerate(cores):
            tq = 66.7 + 0.38 * i
            if t < tq: break
            k = t - tq
            yy = base - 24 * i - 520 * (1 - bout(k / 0.4, 1.6)) if k < 0.4 else base - 24 * i
            rot = (-8, 6, -4, 9, -6, 3)[i]
            st += (f'<g transform="translate({cx + (-10, 12, -6, 8, -12, 4)[i]},{yy:.1f}) rotate({rot})">'
                   f'<rect x="-82" y="-15" width="164" height="30" rx="12" fill="{cor}" stroke="{NAV}" stroke-width="4"/>'
                   f'<path d="M-70,-4 L70,-4" stroke="#fff" stroke-width="3" opacity="0.5"/></g>')
        if t >= 66.7 + 0.38 * 6:  # meia no topo
            k = t - (66.7 + 0.38 * 6)
            yy = base - 24 * 6 - 10 - 520 * (1 - bout(k / 0.4, 1.6)) if k < 0.4 else base - 24 * 6 - 10
            st += f'<path transform="translate({cx+20},{yy:.1f}) rotate(-15)" d="M-14,-30 L8,-30 L8,6 L30,10 Q38,22 26,26 L-6,22 Q-16,20 -14,8 Z" fill="#fff" stroke="{NAV}" stroke-width="4"/>'
        st += tia_frente(p, 60, 1.4 * math.sin(t * 1.9), ab)
        ov += (f'<g transform="translate(540,196) scale({pop(t, 65.9):.3f})"><rect x="-430" y="-52" width="860" height="104" rx="22" fill="#FFC83B" stroke="#fff" stroke-width="6"/>'
               + texto(0, 0, "SIGA A TIA NASTÁCIA", 58, "#1F2730") + "</g>")
        ov += pilula(300, 1150, "CADEIRA OU CABIDE?", "#FF4F9A", t, 68.75, ts + 1.3, size=34)
        if t >= ts + 0.3:
            ov += confete(t, ts + 0.3, 90, 7, 540, 620)
            x, y = cam.p(260 + 140, 300)
            ov += (f'<g transform="translate({x+40:.0f},{y:.0f}) scale({pop(t, ts + 0.45):.2f})">'
                   f'<circle r="44" fill="#FFC83B" stroke="#fff" stroke-width="6"/>' + texto(0, 0, "+1", 40, "#1F2730") + "</g>")

    # ------------------------------------------------------------------ legenda palavra a palavra
    leg = ""
    idx = None
    for i, (w, a, b) in enumerate(WORDS):
        if t >= a: idx = i
    if idx is not None:
        w, a, b = WORDS[idx]
        txt = w.strip(",.;:")
        txt = txt[:1].upper() + txt[1:]
        laranja = w.lower().strip(",.?!") in KEY
        s = 0.9 + 0.1 * eout((t - a) / 0.1)
        wd = tw(txt, 65) + 48
        leg = (f'<g transform="translate(540,1398) scale({s:.3f})"><rect x="{-wd/2:.1f}" y="-38" width="{wd:.1f}" height="76" rx="14" fill="#FFFFFF"/>'
               + texto(0, 0, txt, 65.3, "#E4830E" if laranja else "#1F2730") + "</g>")

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}'
            f'<rect width="{W}" height="{H}" fill="url(#ceu)"/>'
            f'<g transform="{cam.tr()}">{fundo_palco()}{st}</g>'
            f'<rect width="{W}" height="{H}" fill="url(#vinh)"/>{ov}{leg}</svg>')

def render(n):
    svg = frame(n)
    return subprocess.run(["rsvg-convert", "-f", "png"], input=svg.encode(), capture_output=True, check=True).stdout

# ------------------------------------------------------------------ efeitos sonoros (síntese)
SR = 48000
def _t(d): return np.arange(int(d * SR)) / SR
def _bp(x, lo, hi, o=2): b, a = butter(o, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], "band"); return lfilter(b, a, x)
def _lp(x, f, o=2): b, a = butter(o, f / (SR / 2)); return lfilter(b, a, x)
def _hp(x, f, o=2): b, a = butter(o, f / (SR / 2), "high"); return lfilter(b, a, x)
RNG = np.random.default_rng(7)
def _n(d): return RNG.standard_normal(int(d * SR))
def _sweep(f0, f1, d, curve=1.0):
    t = _t(d); f = f0 + (f1 - f0) * (t / d) ** curve
    return np.sin(2 * np.pi * np.cumsum(f) / SR)

def gera_sfx(nome):
    if nome == "boom":
        t = _t(1.0); s = _sweep(90, 32, 1.0, 0.5) * np.exp(-t * 4.5) + 0.5 * _lp(_n(1.0), 200) * np.exp(-t * 14)
    elif nome == "whoosh":
        d = 0.42; t = _t(d); x = _n(d); out = np.zeros_like(x); k = len(x) // 14
        for i in range(14):
            fc = 400 * (8 ** (i / 13)); out[i*k:(i+1)*k] = _bp(x, fc * 0.7, fc * 1.4)[i*k:(i+1)*k]
        s = out * np.sin(np.pi * t / d) ** 2
    elif nome == "pop":
        t = _t(0.09); s = _sweep(1100, 320, 0.09, 0.6) * np.exp(-t * 45)
        s[:60] += np.linspace(0.8, 0, 60)
    elif nome == "ding":
        t = _t(1.1); s = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dcy) for f, a, dcy in ((1568, 1, 4), (2349, .5, 5), (3136, .3, 6), (4699, .12, 8)))
    elif nome == "sparkle":
        s = np.zeros(int(0.8 * SR)); r = np.random.default_rng(3)
        for i in range(9):
            o = int(r.uniform(0, 0.55) * SR); f = r.uniform(2500, 5500); t = _t(0.18)
            s[o:o+len(t)] += np.sin(2 * np.pi * f * t) * np.exp(-t * 25) * r.uniform(0.4, 1)
    elif nome == "buzzer":
        t = _t(0.38); s = _lp(np.sign(np.sin(2 * np.pi * 150 * t)) + np.sign(np.sin(2 * np.pi * 157 * t)), 1800) * np.minimum(1, (0.38 - t) * 25)
    elif nome == "click":
        t = _t(0.03); s = np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 220) + _hp(_n(0.03), 3000) * np.exp(-t * 300) * 0.5
    elif nome == "flip":
        s = np.zeros(int(0.3 * SR))
        for o in (0, 0.09):
            t = _t(0.12); s[int(o*SR):int(o*SR)+len(t)] += _bp(_n(0.12), 1200, 5000) * np.exp(-t * 40)
    elif nome == "riser":
        d = 1.0; t = _t(d); s = (0.6 * _hp(_n(d), 2000) * (t / d) ** 2 + _sweep(250, 1400, d, 2) * (t / d) ** 1.5 * 0.5)
    elif nome == "hit":
        t = _t(0.5); s = _sweep(140, 45, 0.5, 0.4) * np.exp(-t * 9) + 0.6 * _bp(_n(0.5), 800, 5000) * np.exp(-t * 25)
    elif nome == "scratch":
        d = 0.35; t = _t(d); f = 300 + 900 * np.abs(np.sin(2 * np.pi * 4.5 * t))
        s = (np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4 + _bp(_n(d), 600, 4000)) * np.minimum(1, (d - t) * 20)
        s = _lp(s, 3500)
    elif nome == "creak":
        d = 0.55; t = _t(d); r = np.random.default_rng(5)
        f = 95 + 40 * np.cumsum(r.standard_normal(len(t))) / np.sqrt(len(t)) * 3 + 25 * np.sin(2 * np.pi * 7 * t)
        saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
        s = _bp(saw * (1 + 0.6 * np.sign(np.sin(2 * np.pi * 23 * t))), 500, 2200) * np.sin(np.pi * t / d)
    elif nome == "boing":
        d = 0.5; t = _t(d); f = 260 + 160 * np.sin(2 * np.pi * 13 * t) * np.exp(-t * 6) + 120 * t
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)
    elif nome == "bloop":
        t = _t(0.14); s = _sweep(500, 1300, 0.14, 0.7) * np.exp(-t * 18)
    elif nome == "alert":
        s = np.zeros(int(0.62 * SR))
        for i, f in enumerate((988, 740, 988, 740)):
            t = _t(0.13); o = int(i * 0.15 * SR); s[o:o+len(t)] += np.sign(np.sin(2 * np.pi * f * t)) * 0.4 * np.minimum(1, (0.13 - t) * 60)
        s = _lp(s, 3000)
    elif nome == "thud":
        t = _t(0.3); s = _sweep(120, 50, 0.3) * np.exp(-t * 16) + 0.4 * _lp(_n(0.3), 600) * np.exp(-t * 30)
    elif nome == "fanfare":
        s = np.zeros(int(1.3 * SR))
        for i, f in enumerate((523.25, 659.25, 783.99, 1046.5)):
            d = 1.2 - i * 0.12; t = _t(d); o = int(i * 0.09 * SR)
            saw = sum(np.sin(2 * np.pi * f * h * t) / h for h in range(1, 7))
            s[o:o+len(t)] += _lp(saw, 2800) * np.minimum(1, t * 30) * np.exp(-t * 2.2) * 0.5
    elif nome == "confete":
        s = np.zeros(int(0.9 * SR)); r = np.random.default_rng(9)
        t = _t(0.08); s[:len(t)] += _bp(_n(0.08), 300, 3000) * np.exp(-t * 40) * 1.5
        for i in range(40):
            o = int(r.uniform(0.02, 0.8) * SR); tt = _t(0.012)
            s[o:o+len(tt)] += _hp(r.standard_normal(len(tt)), 2500) * np.exp(-tt * 400) * r.uniform(0.2, 0.7)
    elif nome == "whistle":
        d = 0.45; t = _t(d); f = 550 + 900 * (t / d) ** 1.3 + 25 * np.sin(2 * np.pi * 9 * t)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 0.6
    else:
        raise KeyError(nome)
    s = np.asarray(s, np.float64)
    return s / (np.max(np.abs(s)) + 1e-9)

def agenda_sfx():
    sfx(0.0, "boom", 2); sfx(0.0, "whoosh", -3)
    for k, tt in enumerate((wt("todos"), wt("dias"), wt("30"))): sfx(tt, "flip", -2)
    sfx(wt("30") + 0.02, "ding", 0); sfx(wt("mergulhos"), "pop", -3); sfx(wt("cadeira"), "pop", -3); sfx(wt("dias", 2), "boing", -4)
    for c in range(1, len(CORTES) - 1): sfx(CORTES[c] - 0.12, "whoosh", -4)
    sfx(wt("tríceps") + 0.02, "whoosh", -3); sfx(wt("tríceps") + 0.1, "pop", -2)
    sfx(wt("músculo"), "pop", -3); sfx(wt("trás"), "pop", -3)
    sfx(wt("só"), "pop", -3); sfx(wt("cadeira", 2), "creak", -1); sfx(wt("firme"), "thud", 0); sfx(wt("firme") + 0.05, "ding", -3)
    sfx(wt("estável"), "pop", -4)
    for w_, n_ in (("primeira", 1), ("segunda", 1), ("terceira", 1), ("quarta", 1)): sfx(wt(w_), "flip", -1)
    for w_ in ("8", "12"): sfx(wt(w_), "ding", -3)
    sfx(wt("3"), "pop", -4); sfx(wt("3", 2), "pop", -4)
    for r in REPS5 + REPS6 + REPS8 + REPS10 + REPS11: sfx(r, "click", -4)
    sfx(wt("mãos") - 0.35, "whoosh", -5); sfx(wt("mãos"), "pop", -3); sfx(wt("joelhos"), "pop", -3); sfx(wt("lentamente"), "pop", -4)
    sfx(29.0, "whistle", -5); sfx(33.0, "bloop", -6)
    sfx(wt("segredo") - 1.0, "riser", -5); sfx(wt("segredo"), "hit", -2)
    sfx(wt("trás", 2), "ding", -3)
    tabre = wt("sem", 1) if wt("sem", 1) > 35 else 38.7
    sfx(tabre, "scratch", -2); sfx(tabre + 0.1, "buzzer", -5)
    sfx(wt("estenda"), "whoosh", -4); sfx(wt("calcanhares"), "pop", -3); sfx(wt("dificuldade"), "thud", -2); sfx(47.3, "bloop", -6)
    sfx(wt("levantar"), "whistle", -3); sfx(wt("somente"), "pop", -4); sfx(52.5, "bloop", -6)
    sfx(wt("30", 2), "flip", -1); sfx(wt("30", 2) + 0.05, "sparkle", -2)
    sfx(wt("melhorar"), "whoosh", -4); sfx(wt("força", 2), "sparkle", -3); sfx(wt("força", 2), "pop", -4); sfx(wt("resistência"), "ding", -4)
    sfx(wt("dor"), "pop", -3); sfx(wt("interrompe"), "alert", -3); sfx(wt("interrompe"), "thud", -2)
    sfx(65.9, "pop", -3)
    for i in range(7): sfx(66.7 + 0.38 * i + 0.33, "boing" if i % 2 == 0 else "thud", -6)
    sfx(68.75, "pop", -3)
    ts = wt("me") if wt("me") > 65 else 69.54
    sfx(ts + 0.25, "whoosh", -4); sfx(ts + 0.3, "confete", -2); sfx(ts + 0.32, "fanfare", -4); sfx(ts + 0.45, "pop", -4)

# ------------------------------------------------------------------ música (síntese, ~92 BPM, lá menor, pop leve)
def musica(dur):
    N = int(dur * SR); L = np.zeros(N); R = np.zeros(N)
    bpm = 92; bt = 60 / bpm; bar = 4 * bt
    def add(sig, t0, g=1.0, pan=0.0):
        i = int(t0 * SR)
        if i >= N: return
        j = min(N, i + len(sig)); s = sig[:j - i] * g
        L[i:j] += s * math.cos((pan + 1) * math.pi / 4); R[i:j] += s * math.sin((pan + 1) * math.pi / 4)
    def nota(m): return 440 * 2 ** ((m - 69) / 12)
    tt = _t(0.35); kick = (np.sin(2 * np.pi * np.cumsum(55 + 90 * np.exp(-tt * 30)) / SR) * np.exp(-tt * 9))
    tt = _t(0.25); clap = _bp(_n(0.25), 900, 4500) * (np.exp(-tt * 22) + 0.4 * np.exp(-((tt - 0.012) ** 2) / 1e-5))
    tt = _t(0.06); hat = _hp(_n(0.06), 7000) * np.exp(-tt * 70)
    tt = _t(0.35); ohat = _hp(_n(0.35), 6500) * np.exp(-tt * 10)
    def ep(f, d=1.4):
        t = _t(d); return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t) + 0.08 * np.sin(2 * np.pi * 3 * f * t)) * np.exp(-t * 2.4) * np.minimum(1, t * 150) * (1 + 0.15 * np.sin(2 * np.pi * 5 * t))
    def baixo(f, d):
        t = _t(d); s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)
        return np.tanh(1.5 * s) * np.exp(-t * 3) * np.minimum(1, t * 200) * np.minimum(1, (d - t) * 60)
    def mar(f):
        t = _t(0.5); return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 40)) * np.exp(-t * 9)
    prog = [(57, [69, 72, 76]), (53, [69, 72, 77]), (48, [67, 72, 76]), (55, [67, 71, 74])]  # Am F C G
    mel = [76, None, 79, 76, 74, None, 72, None, 74, None, 76, None, 72, 69, None, None]
    nbar = int(dur / bar) + 2
    for b in range(nbar):
        t0 = b * bar
        raiz, acorde = prog[b % 4]
        for k in (0, 2): add(kick, t0 + k * bt, 1.0)
        if b % 2 == 1: add(kick, t0 + 2.5 * bt, 0.6)
        for k in (1, 3): add(clap, t0 + k * bt, 0.45, 0.1)
        for k in range(8):
            sw = 0.04 * bt if k % 2 else 0
            add(hat, t0 + k * bt / 2 + sw, 0.22 if k % 2 else 0.32, 0.35)
        if b % 2 == 1: add(ohat, t0 + 3.5 * bt, 0.15, -0.3)
        for k, d in ((0, 1.4), (1.5, 0.9), (2.5, 0.6), (3.0, 0.9)):
            add(baixo(nota(raiz - 12 if k != 2.5 else raiz - 5), d * bt), t0 + k * bt, 0.55)
        for k in (0, 1.5, 3):
            for m in acorde:
                add(ep(nota(m)), t0 + k * bt, 0.11, -0.35)
                add(ep(nota(m) * 1.003), t0 + k * bt + 0.012, 0.08, 0.35)
        if (b // 4) % 2 == 1:
            for k, m in enumerate(mel):
                if m: add(mar(nota(m)), t0 + k * bt / 4 * 2 if k < 8 else t0 + 2 * bt + (k - 8) * bt / 4, 0.12, 0.2)
    # leve "pump" no ritmo do bumbo
    tt = np.arange(N) / SR
    pump = 1 - 0.18 * np.exp(-((tt % bt) / 0.09))
    L *= pump; R *= pump
    L, R = _lp(L, 9000), _lp(R, 9000)
    fo = np.ones(N); nf = int(0.5 * SR); fo[-nf:] = np.linspace(1, 0, nf)
    return np.stack([L * fo, R * fo], 1)

def audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", VOZ, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    voz = np.frombuffer(raw, np.float32).astype(np.float64)
    N = int(DUR * SR)
    v = np.zeros(N); v[:min(N, len(voz))] = voz[:N]
    def rms_ativo(x):
        fr = x[: len(x) // 4800 * 4800].reshape(-1, 4800); r = np.sqrt((fr ** 2).mean(1))
        return np.sqrt((r[r > r.max() * 0.1] ** 2).mean())
    vr = rms_ativo(v)
    mus = musica(DUR)
    mr = np.sqrt((mus ** 2).mean())
    mus *= vr * 10 ** (-14 / 20) / mr  # música 14 dB abaixo da voz, do começo ao fim
    fx = np.zeros(N)
    cache = {}
    for t0, nome, g in SFX:
        if nome not in cache:
            s = gera_sfx(nome); r = np.sqrt((s[np.abs(s) > 0.02] ** 2).mean()); cache[nome] = s / r
        s = cache[nome] * vr * 10 ** ((-12 + g) / 20)
        i = int(t0 * SR); j = min(N, i + len(s))
        if i < N: fx[i:j] += s[: j - i]
    mix = mus + np.stack([v + fx, v + fx], 1)
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())

# ------------------------------------------------------------------ principal
if __name__ == "__main__":
    agenda_sfx()
    if TESTE:
        ts = [float(x) for x in TESTE.split(",")]
        os.makedirs(os.path.join(BASE, "teste"), exist_ok=True)
        for x in ts:
            open(os.path.join(BASE, "teste", f"q_{x:06.2f}.png"), "wb").write(render(int(x * FPS)))
        sys.exit()
    wav = os.path.join(BASE, "mix.wav")
    audio(wav)
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", "loudnorm=I=-14:TP=-1:LRA=4:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    m = json.loads(meas[meas.rindex("{"): meas.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1:LRA=4:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,afade=t=out:st={DUR-0.2:.2f}:d=0.2")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-",
                           "-i", wav, "-af", ln, "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for i, png in enumerate(pool.imap(render, range(NF), chunksize=4)):
            ff.stdin.write(png)
            if i % 150 == 0: print(f"{i}/{NF}", flush=True)
    ff.stdin.close(); ff.wait()
    print("ok", OUT)
