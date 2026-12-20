# Script único: renderiza o reel "Por que aparecem as varizes?" com a Tia da skill, sincronizado ao MP3.
import json, math, sys, os, subprocess, io
import numpy as np
from PIL import Image, ImageFilter
import cairosvg
import tia_fala as tf, tia_nastacia as tn

FPS = 30; WW, HH = 1080, 1920
W = json.load(open("words.json"))
DUR_VOZ = 79.934
DUR = DUR_VOZ + 1.0
N = int(math.ceil(DUR * FPS))

def ws(prefix, after=0.0):
    for w, s, e in W:
        if s >= after - 0.01 and w.lower().strip("?,.!:").startswith(prefix.lower()):
            return s
    raise KeyError(prefix)

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def back_out(x, s=1.7):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def antic(x, a=0.12, s=1.5):
    """antecipação (recua um pouco) + overshoot no fim"""
    x = clamp(x)
    if x < 0.25: return -a * math.sin(math.pi * x / 0.25) * 0.5
    return back_out((x - 0.25) / 0.75, s)
def pop(t, t0, d=0.28):  # escala 0 -> 1 com overshoot
    return back_out((t - t0) / d, 2.2) if t >= t0 else 0.0
def fade(t, t0, t1, d=0.2):
    return clamp((t - t0) / d) * clamp((t1 - t) / d)
def lerp(a, b, x): return a + (b - a) * x
def kf(t, keys, fn=ease_io):
    """keys = [(t, valor), ...] ; interpola com easing"""
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            x = fn((t - t0) / (t1 - t0))
            if isinstance(v0, tuple): return tuple(lerp(a, b, x) for a, b in zip(v0, v1))
            return lerp(v0, v1, x)
    return keys[-1][1]

# ---------------------------------------------------------------- boca pelo áudio
def envelope():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "voz.mp3", "-ac", "1", "-ar", "16000", "-af",
                          "highpass=f=250,lowpass=f=3500", "-f", "s16le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    hop = 16000 // FPS
    n = len(a) // hop
    r = np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1))
    r = np.convolve(r, [0.25, 0.5, 0.25], "same")
    db = 20 * np.log10(r + 1e-6)
    ref = np.percentile(db[db > -45], 95)
    v = np.clip((db - (ref - 22)) / 20, 0, 1)
    return v
ENV = envelope()
def falando_em(t, folga=0.06):
    for w, s, e in W:
        if s - folga <= t <= e + folga: return True
    return False
def abertura(t):
    i = int(t * FPS)
    if i >= len(ENV) or not falando_em(t): return None
    v = ENV[i]
    return float(clamp(v ** 0.8 * 1.15))
def fala_amp(t):
    i = int(t * FPS)
    return float(ENV[i]) if i < len(ENV) else 0.0

# ---------------------------------------------------------------- Tia
def tia_inner(vista, pose, expr="feliz", ab=None):
    if vista == "lado":
        tn.ABERTURA_LADO = ab
        s = tf.tia_svg("lado", pose, expr)
        tn.ABERTURA_LADO = None
    else:
        s = tf.tia_svg(vista, pose, expr, abertura=ab if vista == "frente" else None)
    return s[s.index(">") + 1: s.rindex("</svg>")]

def tia(t, x, chao, sc, vista="frente", pose=None, expr="feliz", fala=True, espelho=False, resp=True, extra=""):
    ab = abertura(t) if (fala and vista != "costas") else None
    inner = tia_inner(vista, pose or {}, expr, ab)
    b = 1 + 0.009 * math.sin(2 * math.pi * t / 3.4) if resp else 1  # respiração sutil
    fx = -1 if espelho else 1
    return (f'<g transform="translate({x:.1f},{chao:.1f}) scale({fx*sc:.4f},{sc*b:.4f}) translate(-200,-{tn.CHAO})">'
            f'{inner}{extra}</g>')

# ---------------------------------------------------------------- gráficos
AZ1, AZ2 = "#2A69DF", "#1847A7"
LARANJA, AMARELO, VERM, VERDE, MARINHO = "#E4830E", "#FFC83B", "#E8263A", "#22AA64", "#0A1C54"
DEFS = f'''<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{AZ1}"/><stop offset="1" stop-color="{AZ2}"/></linearGradient>
<linearGradient id="bgv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7a1020"/><stop offset="1" stop-color="#3d0710"/></linearGradient>
<radialGradient id="vin" cx="0.5" cy="0.45" r="0.75"><stop offset="0.55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.45"/></radialGradient>
<radialGradient id="glow"><stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset="0.35" stop-color="#ff4a5a" stop-opacity="0.8"/><stop offset="1" stop-color="#ff2a3a" stop-opacity="0"/></radialGradient>
<linearGradient id="mus" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#b3202c"/><stop offset="0.5" stop-color="#e8505a"/><stop offset="1" stop-color="#b3202c"/></linearGradient>
<linearGradient id="hose" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#127a2e"/><stop offset="0.4" stop-color="#43d46a"/><stop offset="1" stop-color="#0d5a22"/></linearGradient>
</defs>'''

def fundo_azul():
    return (f'<rect x="-60" y="-60" width="1200" height="2040" fill="url(#bg)"/>'
            f'<rect x="-60" y="883" width="1200" height="1100" fill="#163f99" opacity="0.55"/>'
            f'<rect x="-60" y="881" width="1200" height="4" fill="#346ACE"/>')

def pill(x, y, txt, cor, s=1.0, fs=40, tc="#fff", borda="#fff", op=1.0):
    if s <= 0.01 or op <= 0.01: return ""
    w = len(txt) * fs * 0.62 + 56; h = fs + 30
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" opacity="{op:.2f}">'
            f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{cor}" stroke="{borda}" stroke-width="5"/>'
            f'<text x="0" y="{fs*0.36:.1f}" font-family="Rubik" font-weight="800" font-size="{fs}" fill="{tc}" text-anchor="middle">{txt}</text></g>')

def callout(t, t0, t1, x, y, px, py, txt, cor):
    s = pop(t, t0); op = fade(t, t0, t1, 0.25)
    if s <= 0 or op <= 0: return ""
    return (f'<g opacity="{op:.2f}"><line x1="{x}" y1="{y}" x2="{lerp(x,px,min(1,s)):.1f}" y2="{lerp(y,py,min(1,s)):.1f}" stroke="#fff" stroke-width="5"/>'
            f'<circle cx="{px}" cy="{py}" r="{12*s:.1f}" fill="{cor}" stroke="#fff" stroke-width="4"/></g>' + pill(x, y, txt, cor, s, 38, op=op))

def titulo(txt, t, t0):
    s = pop(t, t0, 0.3)
    return pill(540, 172, txt, "#fff", s, 40, tc="#111", borda="#111")

def icone_x(x, y, s, cor=VERM):
    if s <= 0: return ""
    return (f'<g transform="translate({x},{y}) scale({s:.3f})"><circle r="52" fill="{cor}" stroke="#fff" stroke-width="7"/>'
            f'<path d="M-22,-22 L22,22 M22,-22 L-22,22" stroke="#fff" stroke-width="13" stroke-linecap="round"/></g>')
def icone_ok(x, y, s):
    if s <= 0: return ""
    return (f'<g transform="translate({x},{y}) scale({s:.3f})"><circle r="52" fill="{VERDE}" stroke="#fff" stroke-width="7"/>'
            f'<path d="M-24,2 L-6,20 L26,-18" fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/></g>')
def interrog(x, y, s, cor, rot=0):
    if s <= 0: return ""
    return (f'<g transform="translate({x},{y}) rotate({rot}) scale({s:.3f})"><circle r="44" fill="{cor}" stroke="#fff" stroke-width="6"/>'
            f'<text y="22" font-family="Rubik" font-weight="800" font-size="66" fill="#fff" text-anchor="middle">?</text></g>')

def coracao(x, y, s, glow=0.0):
    g = f'<circle cx="{x}" cy="{y}" r="{60*s*(1+glow):.1f}" fill="url(#glow)" opacity="{0.5+0.5*glow:.2f}"/>' if glow >= 0 else ""
    return g + (f'<g transform="translate({x},{y}) scale({s:.3f})"><path d="M0,22 C-30,0 -40,-14 -34,-26 C-26,-40 -8,-38 0,-24 C8,-38 26,-40 34,-26 C40,-14 30,0 0,22 Z" '
                f'fill="#e8263a" stroke="#fff" stroke-width="4"/><ellipse cx="-16" cy="-22" rx="6" ry="4" fill="#ff9aa2"/></g>')

def batida(t, bpm=78):
    f = (t * bpm / 60) % 1
    return math.exp(-f * 9) + 0.6 * math.exp(-max(0, f - 0.22) * 12) * (f > 0.22)

def relogio(x, y, s, ang_m, ang_h):
    if s <= 0: return ""
    out = (f'<g transform="translate({x},{y}) scale({s:.3f})"><circle r="70" fill="#fff" stroke="{MARINHO}" stroke-width="9"/>'
           + "".join(f'<circle cx="{58*math.sin(k*math.pi/6):.1f}" cy="{-58*math.cos(k*math.pi/6):.1f}" r="4" fill="{MARINHO}"/>' for k in range(12))
           + f'<line x1="0" y1="0" x2="{36*math.sin(ang_h):.1f}" y2="{-36*math.cos(ang_h):.1f}" stroke="{MARINHO}" stroke-width="9" stroke-linecap="round"/>'
           + f'<line x1="0" y1="0" x2="{54*math.sin(ang_m):.1f}" y2="{-54*math.cos(ang_m):.1f}" stroke="{VERM}" stroke-width="6" stroke-linecap="round"/>'
           + '<circle r="8" fill="#111"/></g>')
    return out

def ampulheta(x, y, s, f):
    if s <= 0: return ""
    top = 1 - f
    return (f'<g transform="translate({x},{y}) scale({s:.3f})">'
            f'<rect x="-50" y="-78" width="100" height="14" rx="6" fill="#e0a030" stroke="#7a4a00" stroke-width="4"/>'
            f'<rect x="-50" y="64" width="100" height="14" rx="6" fill="#e0a030" stroke="#7a4a00" stroke-width="4"/>'
            f'<path d="M-38,-64 Q-38,-10 -4,0 Q-38,10 -38,64 L38,64 Q38,10 4,0 Q38,-10 38,-64 Z" fill="#cfe8ff" fill-opacity="0.5" stroke="#fff" stroke-width="5"/>'
            f'<path d="M{-30*top},{-6-40*top} L{30*top},{-6-40*top} L0,-4 Z" fill="{AMARELO}"/>'
            f'<path d="M-34,62 L34,62 L{20*(1-f)+2},{62-40*f} L{-20*(1-f)-2},{62-40*f} Z" fill="{AMARELO}"/>'
            f'<line x1="0" y1="-2" x2="0" y2="60" stroke="{AMARELO}" stroke-width="3"/></g>')

def dna(x, y, s, t):
    if s <= 0: return ""
    p = []
    for k in range(9):
        yy = -80 + k * 20; ph = t * 3 + k * 0.7
        a, b = 34 * math.sin(ph), -34 * math.sin(ph)
        p.append(f'<line x1="{a:.1f}" y1="{yy}" x2="{b:.1f}" y2="{yy}" stroke="#fff" stroke-width="4" opacity="0.8"/>'
                 f'<circle cx="{a:.1f}" cy="{yy}" r="9" fill="#ff6fa0"/><circle cx="{b:.1f}" cy="{yy}" r="9" fill="#5fd0ff"/>')
    return f'<g transform="translate({x},{y}) scale({s:.3f})"><rect x="-70" y="-110" width="140" height="220" rx="30" fill="{MARINHO}" opacity="0.55"/>{"".join(p)}</g>'

def gravidez(x, y, s):
    if s <= 0: return ""
    return (f'<g transform="translate({x},{y}) scale({s:.3f})"><circle r="88" fill="{MARINHO}" opacity="0.55"/>'
            f'<circle cx="-8" cy="-50" r="20" fill="#f3b6d0" stroke="#fff" stroke-width="4"/>'
            f'<path d="M-22,-28 Q-30,10 -24,60 L14,60 Q40,40 36,8 Q32,-16 8,-26 Z" fill="#f3b6d0" stroke="#fff" stroke-width="4"/>'
            f'<path d="M12,-10 Q46,4 30,40" fill="none" stroke="#fff" stroke-width="3" opacity="0.7"/>'
            f'<path d="M-2,14 C-10,6 -12,0 -8,-4 C-4,-8 0,-6 0,-2 C0,-6 4,-8 8,-4 C12,0 10,6 -2,14Z" fill="{VERM}"/></g>')

def aviao(x, y, s, rot):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s:.3f})">'
            f'<path d="M-60,0 L70,-34 L-10,40 Z" fill="#fff" stroke="{MARINHO}" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="M-10,40 L0,8 L70,-34" fill="#cfe1ff" stroke="{MARINHO}" stroke-width="5" stroke-linejoin="round"/></g>')

def lixeira(x, y, s, t):
    if s <= 0: return ""
    m = "".join(f'<circle cx="{40*math.sin(t*9+k*2.1):.1f}" cy="{-90+14*math.cos(t*11+k):.1f}" r="5" fill="#111"/>' for k in range(3))
    return (f'<g transform="translate({x},{y}) scale({s:.3f})">{m}'
            f'<path d="M-46,-50 L46,-50 L36,60 L-36,60 Z" fill="#8a9bb5" stroke="{MARINHO}" stroke-width="6" stroke-linejoin="round"/>'
            f'<rect x="-56" y="-66" width="112" height="18" rx="8" fill="#a9b8cf" stroke="{MARINHO}" stroke-width="6" transform="rotate({-12*abs(math.sin(t*6)):.1f},-56,-48)"/>'
            f'<path d="M-16,-34 L-12,46 M16,-34 L12,46" stroke="{MARINHO}" stroke-width="5"/></g>')

def zzz(x, y, t, op=1.0):
    out = []
    for k in range(3):
        f = (t * 0.6 + k / 3) % 1
        out.append(f'<text x="{x + 40*f + 10*math.sin(t*3+k):.1f}" y="{y - 120*f:.1f}" font-family="Rubik" font-weight="800" font-size="{40+40*f:.0f}" fill="#fff" opacity="{op*(1-f):.2f}" stroke="{MARINHO}" stroke-width="3">Z</text>')
    return "".join(out)

def confete(t, t0):
    if t < t0: return ""
    rng = np.random.RandomState(7); out = []
    cores = [AMARELO, VERM, VERDE, "#5fd0ff", "#ff6fa0", "#fff"]
    for k in range(90):
        dt = t - t0 - rng.rand() * 0.25
        if dt < 0: continue
        x0 = 540 + rng.randn() * 60; vx = rng.randn() * 520; vy = -900 - rng.rand() * 900
        x = x0 + vx * dt; y = 1000 + vy * dt + 900 * dt * dt
        if y > 2000: continue
        r = (dt * 400 + k * 37) % 360
        out.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="22" height="12" fill="{cores[k%6]}" transform="rotate({r:.0f},{x:.0f},{y:.0f})"/>')
    return "".join(out)

def flash(t, t0, d=0.25, cor="#fff", op=0.6):
    if not (t0 <= t < t0 + d): return ""
    return f'<rect width="{WW}" height="{HH}" fill="{cor}" opacity="{op*(1-(t-t0)/d):.2f}"/>'

# --- veia, válvulas, glóbulos, músculo
def globulo(x, y, r=26, rot=0):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.0f})"><ellipse rx="{r}" ry="{r*0.82:.1f}" fill="#d81e2c" stroke="#8a0d18" stroke-width="3"/>'
            f'<ellipse rx="{r*0.45:.1f}" ry="{r*0.36:.1f}" fill="#a3121e"/><ellipse cx="{-r*0.4:.1f}" cy="{-r*0.35:.1f}" rx="{r*0.25:.1f}" ry="{r*0.14:.1f}" fill="#ff8c94" opacity="0.8"/></g>')

def valvula(cx, y, larg, abre, falha=0.0):
    """abre 0 = fechada (cúspides se tocam no centro), 1 = aberta (encostadas na parede)"""
    out = []
    for sg in (-1, 1):
        base = cx + sg * larg
        tip_x = cx + sg * (4 + (larg - 14) * abre) + sg * falha * 30
        tip_y = y - 70 * (0.35 + 0.65 * abre) + falha * 30
        out.append(f'<path d="M{base},{y+46} Q{cx+sg*larg*0.55:.1f},{y+30} {tip_x:.1f},{tip_y:.1f} Q{lerp(base,tip_x,0.5)+sg*6:.1f},{y-8} {base},{y-6} Z" '
                   f'fill="#fde4e4" fill-opacity="0.95" stroke="#ffffff" stroke-width="3"/>')
    return "".join(out)

def veia(cx, larg, y0, y1, bojo=0.0, cor_parede="#4d6bff"):
    """tubo vertical; bojo dilata as paredes (ondulado)"""
    pts_l, pts_r = [], []
    for k in range(41):
        y = y0 + (y1 - y0) * k / 40
        d = bojo * (40 * math.sin((y - y0) / 260 * math.pi) ** 2 + 14 * math.sin(y / 70))
        pts_l.append((cx - larg - d, y)); pts_r.append((cx + larg + d, y))
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts_l) + " L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts_r[::-1]) + " Z"
    return (f'<path d="{path}" fill="#7a0d18"/>'
            f'<path d="M{" L".join(f"{x:.1f},{y:.1f}" for x, y in pts_l)}" fill="none" stroke="{cor_parede}" stroke-width="16"/>'
            f'<path d="M{" L".join(f"{x:.1f},{y:.1f}" for x, y in pts_r)}" fill="none" stroke="{cor_parede}" stroke-width="16"/>'
            f'<path d="M{" L".join(f"{x+7:.1f},{y:.1f}" for x, y in pts_l)}" fill="none" stroke="#9fb3ff" stroke-width="4" opacity="0.7"/>')

def musculo(cx, cy, aperto, lado):
    """meia-lente vermelha estriada ao lado da veia (ref.), aperto 0..1 empurra para o centro"""
    w = 330 - 40 * aperto; off = 120 - 40 * aperto
    x0 = cx + lado * off
    xe = x0 + lado * w
    out = [f'<path d="M{x0:.1f},{cy-760} Q{xe+lado*60:.1f},{cy} {x0:.1f},{cy+760} Z" fill="url(#mus)" stroke="#ffd2d2" stroke-width="5"/>']
    for k in range(1, 9):
        f = k / 9
        out.append(f'<path d="M{x0:.1f},{cy-760} Q{x0+lado*(w+60)*f:.1f},{cy} {x0:.1f},{cy+760}" fill="none" stroke="#8a1520" stroke-width="3" opacity="0.6"/>')
    out.append(f'<path d="M{x0:.1f},{cy-760} L{x0+lado*90:.1f},{cy-760} L{x0:.1f},{cy-640} Z" fill="#f3f3f3" opacity="0.9"/>')
    out.append(f'<path d="M{x0:.1f},{cy+760} L{x0+lado*90:.1f},{cy+760} L{x0:.1f},{cy+640} Z" fill="#f3f3f3" opacity="0.9"/>')
    return "".join(out)

def bomba_passos(t, periodo=1.1):
    """deslocamento acumulado em 'pulsos' (uma contração por passo)"""
    k = t / periodo; n = math.floor(k); f = k - n
    return n + ease_out(clamp((f - 0.15) / 0.45)), math.sin(math.pi * clamp((f) / 0.6)) if f < 0.6 else 0.0

def varizes(t, cresce, pontos):
    """veia roxa tortuosa desenhada sobre a panturrilha (coordenadas do viewBox da Tia)"""
    out = []
    for (x0, y0, y1, amp, fase) in pontos:
        pts = []
        n = 22
        for k in range(n + 1):
            f = k / n
            y = lerp(y0, y1, f)
            x = x0 + amp * cresce * math.sin(f * 7 + fase) + 0.6 * math.sin(t * 2 + f * 9) * cresce
            pts.append((x, y))
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        wd = 3 + 6 * cresce
        out.append(f'<path d="{d}" fill="none" stroke="#3a1a5c" stroke-width="{wd+4:.1f}" stroke-linecap="round" stroke-linejoin="round" opacity="{0.4+0.5*cresce:.2f}"/>'
                   f'<path d="{d}" fill="none" stroke="#8a4fd6" stroke-width="{wd:.1f}" stroke-linecap="round" stroke-linejoin="round" opacity="{0.5+0.5*cresce:.2f}"/>'
                   f'<path d="{d}" fill="none" stroke="#c9a2ff" stroke-width="{wd*0.3:.1f}" stroke-linecap="round" opacity="{0.6*cresce:.2f}" transform="translate(-2,-2)"/>')
        # ramificações
        for j in range(3):
            px, py = pts[5 + j * 6]
            out.append(f'<path d="M{px:.1f},{py:.1f} q{-14+28*(j%2)},{-10} {(-24+48*(j%2))*cresce:.1f},{-26*cresce:.1f}" fill="none" stroke="#b0476a" stroke-width="{2+2*cresce:.1f}" stroke-linecap="round" opacity="{0.8*cresce:.2f}"/>')
    return "".join(out)

VAR_PTS = [(152, 690, 818, 9, 0.0), (248, 690, 818, 9, 1.7)]

# ---------------------------------------------------------------- legenda
CHAVE = {"varizes", "pernas", "sangue", "coração", "gravidade", "bomba", "panturrilhas", "músculos", "contraem", "cima",
         "válvulas", "baixo", "horas", "sentado", "parado", "menos", "pressão", "aumenta", "funcionar", "retorna",
         "dilatarem", "inchadas", "tortuosas", "visíveis", "genética", "idade", "gravidez", "vencer", "familiar",
         "nastácia", "besteira", "ajudar", "manda", "própria"}
def legenda(t):
    cur = None
    for w, s, e in W:
        if s <= t + 1e-6: cur = (w, s)
        else: break
    if cur is None: return ""
    w, s = cur
    limpo = w.strip("?,.!:")
    txt = limpo[:1].upper() + limpo[1:]
    cor = LARANJA if limpo.lower() in CHAVE else "#1F2730"
    fs = 65.3
    wid = max(80, len(txt) * fs * 0.6 + 48)
    sc = lerp(0.9, 1.0, ease_out((t - s) / 0.1))
    txt = txt.replace("&", "&amp;")
    return (f'<g transform="translate(540,1398) scale({sc:.3f})"><rect x="{-wid/2:.1f}" y="-38" width="{wid:.1f}" height="76" rx="14" fill="#fff"/>'
            f'<text x="0" y="23" font-family="Rubik" font-weight="800" font-size="{fs}" fill="{cor}" text-anchor="middle">{txt}</text></g>')

# ---------------------------------------------------------------- gestos de frente (antecipação + overshoot)
def gesto(t, keys):
    """keys: [(t, dict)]; transição de 0.42 s com antecipação e overshoot. Fora das transições os braços ficam PARADOS."""
    p = dict(keys[0][1])
    for i in range(1, len(keys)):
        t0, alvo = keys[i]
        if t < t0: break
        x = antic((t - t0) / 0.42, 0.1, 1.4)
        ant = keys[i - 1][1]
        p = {k: lerp(ant.get(k, 0), alvo.get(k, 0), x) for k in set(ant) | set(alvo)}
    return p

# ---------------------------------------------------------------- cenas (decupagem do vídeo original, na mesma ordem)
T = dict(
    A=0.0, B=ws("Porque"), C=ws("Quem"), E=ws("Dentro"), F=ws("Mas"), G1=ws("A", 32.8), G1b=ws("e", 35.0), G2=ws("algumas"),
    H1=ws("Quando", 40), H2=ws("fazendo"), I=ws("visíveis"), J=ws("A", 51.5), K1=ws("É", 56.5), K2=ws("pernas", 60),
    L=ws("Manda"), M=ws("Você", 72), FIM=DUR)

def cam(cx, cy, z, shake=0.0, t=0.0):
    z = max(z, 1.0)
    cx = clamp(cx, 540 / z, 1080 - 540 / z); cy = clamp(cy, 960 / z, 1920 - 960 / z)
    if shake:
        cx += shake * 14 * math.sin(t * 61); cy += shake * 10 * math.sin(t * 47 + 1)
    return f'translate(540,960) scale({z:.4f}) translate({-cx:.1f},{-cy:.1f})'

def shake_em(t, eventos, d=0.3):
    s = 0
    for e in eventos:
        if e <= t < e + d: s = max(s, 1 - (t - e) / d)
    return s

PARADA = dict(ombro_e=8, ombro_d=8, cotovelo_e=0, cotovelo_d=0, perna_e=3, perna_d=3)   # braços quietos

# varize de frente: veia roxa tortuosa do joelho ao tornozelo na perna da esquerda da tela (como no original)
VAR_FRENTE = [(152, 655, 782, 7, 0.4)]

def fundo_xray():
    return (f'<rect x="-60" y="-60" width="1200" height="2040" fill="#071634"/>'
            + "".join(f'<path d="M{x},-60 Q{x+90},{700} {x-40},1100 T{x+20},1990" stroke="#2f5fc8" stroke-width="3" fill="none" opacity="0.22"/>' for x in range(-100, 1200, 150))
            + f'<rect x="-60" y="-60" width="1200" height="2040" fill="url(#vin)"/>')

def fundo_roxo():
    return (f'<rect x="-60" y="-60" width="1200" height="2040" fill="#2a1446"/>'
            f'<circle cx="540" cy="900" r="900" fill="#5a2f8a" opacity="0.45"/><rect x="-60" y="-60" width="1200" height="2040" fill="url(#vin)"/>')

def trajeto_sangue(t, sobe, xs=496, y_pe=1745, y_cor=1105, hb=0.0, big=0.0):
    ov = (f'<path d="M{xs},{y_pe} L{xs},{y_cor+30} Q{xs},{y_cor} 540,{y_cor} M{1080-xs},{y_pe} L{1080-xs},{y_cor+30} Q{1080-xs},{y_cor} 540,{y_cor}" '
          f'stroke="#ff3a4a" stroke-width="10" stroke-dasharray="18 12" fill="none" opacity="0.85"/>'
          + coracao(560, 1010, 1.25 + 0.18 * hb + 0.6 * big, 0.4 * hb + big))
    if sobe is not None:
        yb = lerp(y_pe, y_cor, sobe)
        for xx in (xs, 1080 - xs):
            ov += f'<circle cx="{xx}" cy="{yb:.0f}" r="40" fill="url(#glow)"/><circle cx="{xx}" cy="{yb:.0f}" r="11" fill="#fff"/>'
    return ov

def brilho_pes(t, op=1.0, xs=496, y=1745):
    return "".join(f'<circle cx="{x}" cy="{y}" r="{56+14*math.sin(t*6):.0f}" fill="url(#glow)" opacity="{0.75*op:.2f}"/>' for x in (xs, 1080 - xs))

def camadas_xray(t, corpo, ov, hud, camtr, base=None):
    return [("svg", base or fundo_xray(), camtr, ""), ("xray", corpo, camtr, ""), ("svg", ov, camtr, hud)]

def medalhao(t, s, inner, x=870, y=470, dy=0):
    if s <= 0: return ""
    return (f'<g transform="translate({x},{y}) scale({s:.3f})"><circle r="170" fill="{AZ1}" stroke="#fff" stroke-width="10"/>'
            f'<clipPath id="cl"><circle r="165"/></clipPath><g clip-path="url(#cl)"><rect x="-170" y="60" width="340" height="120" fill="#163f99"/>'
            f'<g transform="translate(0,{140 + dy:.1f}) scale(0.4) translate(-200,-{tn.CHAO})">{inner}</g></g></g>')

def tia_lado_inner(t, pose, ab=None):
    tn.ABERTURA_LADO = ab
    s = tf.tia_svg("lado", pose, "feliz"); tn.ABERTURA_LADO = None
    return s[s.index(">") + 1: s.rindex("</svg>")]

def diagrama_musculo(t, aperto, desl, escuro=0.0, ab_valv=None, n_glob=26, seed=3):
    world = f'<rect x="-60" y="-60" width="1200" height="2040" fill="url(#bgv)"/>'
    world += musculo(540, 960, aperto, -1) + musculo(540, 960, aperto, 1)
    world += veia(540, 95 - 14 * aperto, -40, 1960)
    rng = np.random.RandomState(seed)
    for k in range(n_glob):
        y = (rng.rand() * 2200 - desl * 300) % 2200 - 140
        x = 540 + (rng.rand() - 0.5) * 120 * (1 - 0.3 * aperto)
        world += globulo(x, y, 24, rng.rand() * 360 + t * 40)
    for vy in (330, 960, 1590):
        world += valvula(540, vy, 88 - 12 * aperto, clamp(aperto * 1.6) if ab_valv is None else ab_valv)
    world += f'<rect x="-60" y="-60" width="1200" height="2040" fill="url(#vin)"/>'
    if escuro: world += f'<rect x="-60" y="-60" width="1200" height="2040" fill="#000" opacity="{escuro:.2f}"/>'
    return world

def fibras_laterais():
    """músculo dos dois lados da veia no close (como no original)"""
    out = [f'<rect x="-60" y="-60" width="1200" height="2040" fill="#b8323a"/>']
    for x in list(range(-40, 330, 26)) + list(range(760, 1140, 26)):
        out.append(f'<path d="M{x},-60 Q{x+12},960 {x},1980" stroke="#7d1520" stroke-width="3" fill="none" opacity="0.55"/>'
                   f'<path d="M{x+9},-60 Q{x+20},960 {x+9},1980" stroke="#e86a72" stroke-width="2" fill="none" opacity="0.35"/>')
    return "".join(out)

def mangueira(t, inch, torce, wob):
    pts_l, pts_r = [], []
    for k in range(41):
        f = k / 40; y = 560 + 900 * f
        d = 70 + (34 * inch + 8 * wob) * (1 + math.sin(f * math.pi * 5)) * math.sin(f * math.pi)
        xo = torce * 70 * math.sin(f * math.pi * 3) * math.sin(f * math.pi)
        pts_l.append((540 + xo - d, y)); pts_r.append((540 + xo + d, y))
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts_l) + " L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts_r[::-1]) + " Z"
    luz = "M" + " L".join(f"{x+28:.1f},{y:.1f}" for x, y in pts_l[2:-2])
    return (f'<path d="{path}" fill="url(#hose)" stroke="#063d16" stroke-width="7"/>'
            f'<path d="{luz}" fill="none" stroke="#b8ffc8" stroke-width="10" stroke-linecap="round" opacity="0.6"/>'
            f'<rect x="455" y="500" width="170" height="80" rx="12" fill="#d4a62a" stroke="#6b4a00" stroke-width="6"/>'
            f'<rect x="505" y="455" width="70" height="55" rx="10" fill="#e8263a" stroke="#7a0d18" stroke-width="6"/>'
            f'<rect x="455" y="1440" width="170" height="80" rx="12" fill="#d4a62a" stroke="#6b4a00" stroke-width="6"/>')

def tubo_medida(x, y0, y1, nivel, rotulo, s=1.0):
    h = y0 - y1
    out = (f'<rect x="{x-34}" y="{y1}" width="68" height="{h}" rx="30" fill="#fff" fill-opacity="0.08" stroke="#cfe0ff" stroke-width="5"/>'
           f'<rect x="{x-24}" y="{y0-10-(h-20)*nivel:.0f}" width="48" height="{(h-20)*nivel:.0f}" rx="22" fill="#e8263a"/>')
    for k in (range(1, 8) if h > 300 else []):
        yy = y0 - 10 - (h - 20) * k / 7
        out += f'<line x1="{x-60}" y1="{yy:.0f}" x2="{x-40}" y2="{yy:.0f}" stroke="#cfe0ff" stroke-width="3"/><text x="{x-70}" y="{yy+8:.0f}" font-family="Rubik" font-weight="800" font-size="22" fill="#cfe0ff" text-anchor="end">{k}</text>'
    return out

def cena(t):
    """lista de camadas: (tipo 'svg'|'xray', mundo, transform da câmera, hud)"""
    L = []
    # ---------- A (orig. 0-4 s): close numa perna com a varize, câmera abrindo devagar. Tia DE FRENTE.
    if t < T["B"]:
        z = kf(t, [(0, 3.4), (T["B"], 1.55)], lambda x: ease_io(x) * 0.85 + x * 0.15)
        cx = kf(t, [(0, 470), (T["B"], 540)], ease_io)
        cy = kf(t, [(0, 1575), (T["B"], 1330)], ease_io)
        cresce = clamp(0.6 + 0.4 * ease_out(t / 1.5))
        world = fundo_azul() + tia(t, 540, 1780, 1.55, "frente", PARADA, extra=varizes(t, cresce, VAR_FRENTE))
        hud = titulo("Varizes", t, ws("varizes"))
        hud += pill(800, 700, "VARIZES", VERM, pop(t, ws("varizes")) * fade(t, ws("varizes"), T["B"]), 40)
        for k, (x, y, cor, rr) in enumerate([(230, 640, VERM, -12), (850, 900, LARANJA, 14), (260, 1100, "#7B4FD6", 8)]):
            hud += interrog(x, y, pop(t, ws("pernas") - 0.25 + 0.12 * k), cor, rr)
        hud += flash(t, 0.0, 0.3, VERM, 0.35)
        L.append(("svg", world, cam(cx, cy, z, shake_em(t, [0.0]), t), hud))
        return L
    # ---------- B (orig. 4-11 s): raio-x das pernas, câmera sobe com o sangue até o coração, abre no corpo todo, fecha nos pés
    if t < T["C"]:
        tc, tg, tpr = ws("coração"), ws("gravidade"), ws("própria")
        z = kf(t, [(T["B"], 2.2), (ws("subir"), 2.2), (tc, 2.0), (tc + 0.4, 2.0), (tg + 0.5, 1.0), (tpr - 0.35, 1.0), (tpr + 0.25, 2.6)], ease_io)
        cy = kf(t, [(T["B"], 1500), (ws("subir"), 1500), (tc, 1050), (tc + 0.4, 1050), (tg + 0.5, 960), (tpr - 0.35, 960), (tpr + 0.25, 1690)], ease_io)
        sobe = ease_io(clamp((t - ws("subir")) / (tc - ws("subir") + 0.2)))
        bonk = tg + 0.32
        corpo = tia(t, 540, 1780, 1.55, "frente", PARADA)
        hb = batida(t)
        ov = trajeto_sangue(t, sobe if t < tg + 0.6 else None, hb=hb)
        if t >= ws("E", 9.8): ov += brilho_pes(t, fade(t, ws("E", 9.8), T["C"] + 1, 0.3))
        hud = titulo("Retorno do sangue", t, T["B"])
        sg = pop(t, ws("enfrentando")) * fade(t, ws("enfrentando"), ws("E", 9.8) + 0.6)
        if sg > 0:
            hud += (f'<g transform="translate(900,{620+20*math.sin(t*5):.0f}) scale({sg:.3f})"><path d="M-26,-90 L26,-90 L26,20 L60,20 L0,100 L-60,20 L-26,20 Z" fill="{AMARELO}" stroke="{MARINHO}" stroke-width="7"/></g>'
                    + pill(900, 790, "GRAVIDADE", "#7B4FD6", sg, 34))
        if tg - 0.3 <= t < tg + 1.4:  # maçã de Newton (acréscimo engraçado)
            ft = t - (tg - 0.3)
            ay = min(-100 + 2600 * ft * ft, 560) if ft < 0.6 else 560 - 104 * math.sin(min(1, (ft - 0.6) / 0.5) * math.pi) + 900 * max(0, ft - 0.85) ** 2
            ax = 560 + max(0, ft - 0.6) * 380
            hud += (f'<g transform="translate({ax:.0f},{ay:.0f}) rotate({ft*300:.0f})"><circle r="36" fill="#e8263a" stroke="#7a0d18" stroke-width="5"/>'
                    f'<path d="M0,-34 q4,-20 14,-26" stroke="#5a3a1a" stroke-width="6" fill="none"/><ellipse cx="16" cy="-46" rx="14" ry="7" fill="#2faa4a"/></g>')
            if bonk <= t < bonk + 0.58:
                hud += f'<text x="680" y="560" font-family="Rubik" font-weight="800" font-size="70" fill="{AMARELO}" stroke="{MARINHO}" stroke-width="5" transform="rotate(-10,680,560)" opacity="{1-(t-bonk)/0.58:.2f}">TÓIM!</text>'
        sb = pop(t, ws("bomba")) * fade(t, ws("bomba"), T["C"] + 1)
        if sb > 0:
            hud += (f'<g transform="translate(200,760) scale({sb:.3f})"><rect x="-80" y="-60" width="160" height="120" rx="24" fill="#cfd8e8" stroke="{MARINHO}" stroke-width="7"/>'
                    f'<rect x="-20" y="-110" width="40" height="52" fill="#9aa8c0" stroke="{MARINHO}" stroke-width="6"/><rect x="-60" y="-124" width="120" height="18" rx="9" fill="{MARINHO}"/>'
                    f'<text y="16" font-family="Rubik" font-weight="800" font-size="34" text-anchor="middle" fill="{MARINHO}">BOMBA</text></g>' + icone_x(270, 690, pop(t, tpr)))
        return camadas_xray(t, corpo, ov, hud, cam(540, cy, z, shake_em(t, [bonk]), t))
    # ---------- C (orig. 12-17 s): bomba da panturrilha, músculo aperta a veia e empurra o sangue; câmera fecha no fim
    if t < T["E"]:
        tw = ws("caminha"); periodo = 1.0
        ativo = t >= tw
        desl, aperto = bomba_passos(t - tw, periodo) if ativo else (0, 0.0)
        z = kf(t, [(T["C"], 1.0), (ws("empurram"), 1.0), (T["E"], 1.35)], ease_io)
        world = diagrama_musculo(t, aperto, desl)
        hud = titulo("Bomba da panturrilha", t, T["C"]) + pill(540, 1180, "PANTURRILHA", VERM, pop(t, ws("panturrilhas")), 40)
        if aperto > 0.05:
            for k in range(3):
                yy = 1060 - 300 * k - 60 * aperto
                hud += f'<path d="M{540-28},{yy} L540,{yy-44} L{540+28},{yy}" fill="none" stroke="{AMARELO}" stroke-width="12" stroke-linecap="round" opacity="{aperto:.2f}"/>'
        hud += pill(850, 1200, "SOBE!", VERDE, pop(t, ws("cima", 19)), 40)
        fase = (t - tw) * 2 * math.pi / (2 * periodo) if ativo else 0
        hud += medalhao(t, pop(t, tw - 0.2), tia_lado_inner(t, tf.pose_caminhada(fase, 1.0 if ativo else 0.0)), dy=4 * abs(math.sin(fase)))
        L.append(("svg", world, cam(540, 960, z, 0, t), hud))
        return L
    # ---------- E (orig. 18-22 s): close na veia com as válvulas abrindo para cima; volta para o diagrama no fim
    if t < T["F"]:
        te = t - T["E"]; tv = ws("volte"); tb = ws("baixo")
        if t < tb + 0.3:
            z = kf(t, [(T["E"], 1.0), (tv, 1.15)], ease_io)
            ciclo = (te % 1.6) / 1.6
            ab = ease_io(clamp(ciclo / 0.4)) if ciclo < 0.55 else 1 - back_out((ciclo - 0.55) / 0.2, 2.5)
            world = fibras_laterais() + veia(540, 210, -60, 1980)
            rng = np.random.RandomState(5)
            subida = sum(ease_out(clamp((te - k * 1.6) / 0.6)) for k in range(int(te / 1.6) + 1))
            for k in range(18):
                y = (rng.rand() * 2200 - 260 * subida) % 2200 - 140
                if t > tv and 600 < y < 960:
                    y = 940 - 40 * abs(math.sin((t - tv) * 8)) * math.exp(-(t - tv) * 2)
                world += globulo(540 + (rng.rand() - 0.5) * 280, y, 36, rng.rand() * 360 + t * 30)
            world += valvula(540, 960, 200, ab if t < tv else 0.0) + f'<rect x="-60" y="-60" width="1200" height="2040" fill="url(#vin)"/>'
            hud = titulo("Válvulas das veias", t, T["E"]) + callout(t, ws("válvulas") + 0.1, tb + 0.3, 840, 640, 660, 900, "VÁLVULA", "#7B4FD6")
            hud += icone_ok(830, 1180, pop(t, tb)) if t > tv else ""
            L.append(("svg", world, cam(540, 960, z, 0, t), hud))
        else:  # "válvulas." no original: abre para o diagrama do músculo
            z = kf(t, [(tb + 0.3, 1.6), (T["F"], 1.0)], back_out)
            L.append(("svg", diagrama_musculo(t, 0.0, 0.0, ab_valv=0.1), cam(540, 960, z, 0, t), titulo("Válvulas das veias", t, T["E"])))
        return L
    # ---------- F (orig. 22-28 s): diagrama parado (panturrilha não aperta), contador de horas, câmera fecha na veia e o sangue pesa na válvula
    if t < T["G1"]:
        th = ws("horas", 27); tm = ws("essa", 30)
        z = kf(t, [(T["F"], 1.0), (tm, 1.25), (ws("menos", 31) + 0.2, 3.2), (T["G1"], 3.4)], ease_io)
        cy = kf(t, [(T["F"], 960), (tm, 960), (ws("menos", 31) + 0.2, 900)], ease_io)
        world = diagrama_musculo(t, 0.0, (t - T["F"]) * 0.05, escuro=0.12, ab_valv=0.0)
        if t > tm:  # sangue acumulando em cima da válvula do meio, com brilho
            acc = ease_out((t - tm) / 1.2)
            world += f'<circle cx="540" cy="900" r="{90+30*acc:.0f}" fill="url(#glow)" opacity="{0.8*acc:.2f}"/>'
            rng = np.random.RandomState(11)
            for k in range(int(14 * acc)):
                world += globulo(540 + (rng.rand() - 0.5) * 120, 930 - rng.rand() * 140, 22, rng.rand() * 360)
        hud = titulo("Bomba muscular", t, T["F"])
        sh = pop(t, th)
        if sh > 0:
            horas = int(clamp((t - th) / 1.6) * 7) + 1
            hud += (f'<g transform="translate(540,1200) scale({sh:.3f})"><rect x="-130" y="-56" width="260" height="112" rx="26" fill="#2a1a1a" fill-opacity="0.85" stroke="#fff" stroke-opacity="0.3" stroke-width="3"/>'
                    f'<text x="-50" y="28" font-family="Rubik" font-weight="800" font-size="80" fill="{AMARELO}" text-anchor="middle">{horas}</text>'
                    f'<text x="40" y="22" font-family="Rubik" font-weight="800" font-size="40" fill="#fff" text-anchor="middle">horas</text></g>')
        # acréscimo: a Tia no medalhão, sentada e depois parada em pé
        sentada = t < ws("parado")
        if sentada:
            inner = tia_lado_inner(t, dict(tronco=-4, coxa_f=88, coxa_t=86, joelho_f=-92, joelho_t=-90, ombro_f=20, cotovelo_f=60, ombro_t=15, cotovelo_t=50))
            cad = '<rect x="-80" y="95" width="120" height="14" rx="6" fill="#0A1C54"/><rect x="-80" y="20" width="14" height="120" rx="6" fill="#12307a"/>'
            md = medalhao(t, pop(t, ws("sentado") - 0.3) * fade(t, T["F"], tm + 0.4), inner, dy=0)
            md = md.replace('<g transform="translate(0,140', f'{cad}<g transform="translate(0,140') if md else md
            hud += md
        else:
            hud += medalhao(t, fade(t, T["F"], tm + 0.4), tia_lado_inner(t, {}))
            hud += zzz(820, 380, t, fade(t, ws("parado") + 0.3, tm + 0.4))
        hud += pill(540, 1060, "TRABALHA MENOS", VERM, pop(t, ws("menos", 31)) * fade(t, ws("menos", 31), T["G1"] + 1), 36)
        L.append(("svg", world, cam(540, cy, z, 0, t), hud))
        return L
    # ---------- G1 (orig. 29-33 s): em pé x deitada, tubo de pressão subindo, x7
    if t < T["G1b"]:
        z = kf(t, [(T["G1"], 1.3), (T["G1"] + 0.6, 1.0)], ease_out)
        niv = ease_io(clamp((t - ws("aumenta")) / 0.9))
        chao = 1300
        base = fundo_xray() + f'<rect x="-60" y="{chao}" width="1200" height="700" fill="#0a1d48"/><rect x="-60" y="{chao}" width="1200" height="4" fill="#3d6bd8" opacity="0.7"/>'
        pe = tia(t, 640, chao, 0.92, "frente", PARADA)
        deitada = (f'<g transform="translate(330,{chao-38}) rotate(-90) scale(0.62) translate(-200,-{tn.CHAO})">'
                   f'{tia_lado_inner(t, {})}</g>')
        ov = brilho_pes(t, 1.0, 610, chao - 20)
        ov += tubo_medida(900, chao, 560, 0.05 + 0.95 * niv, "EM PÉ") + tubo_medida(420, chao, chao - 150, 0.66, "DEITADA")
        hud = titulo("Pressão nas veias", t, T["G1"]) + pill(880, 510, "EM PÉ", "#0A1C54", pop(t, ws("pressão")), 28, borda="#cfe0ff")
        hud += pill(420, chao - 190, "DEITADA", "#0A1C54", pop(t, ws("pressão")), 28, borda="#cfe0ff")
        sx = pop(t, ws("aumenta") + 0.15)
        if sx > 0:
            hud += (f'<g transform="translate(200,800) scale({sx:.3f})"><rect x="-90" y="-60" width="180" height="120" rx="24" fill="#2a1a1a" fill-opacity="0.85"/>'
                    f'<text y="30" font-family="Rubik" font-weight="800" font-size="86" fill="#ff4a5a" text-anchor="middle">×7</text></g>')
        L.append(("svg", base, cam(540, 960, z, 0, t), ""))
        L.append(("xray", pe + deitada, cam(540, 960, z, 0, t), ""))
        L.append(("svg", ov, cam(540, 960, z, 0, t), hud))
        return L
    # ---------- G1b (orig. 34 s "con los años"): ampulheta no fundo roxo
    if t < T["G2"]:
        z = kf(t, [(T["G1b"], 1.15), (T["G2"], 1.0)], ease_out)
        world = fundo_roxo() + ampulheta(540, 900, 1.9 * pop(t, ws("tempo") - 0.1), clamp((t - ws("tempo")) / 1.1))
        L.append(("svg", world, cam(540, 960, z, 0, t), titulo("Com o tempo", t, T["G1b"])))
        return L
    # ---------- G2/H1 (orig. 36-41 s): a válvula deixa de fechar, o sangue cai para trás, se acumula e estica a veia
    if t < T["H2"]:
        falha_t = ws("funcionar")
        f = ease_out(clamp((t - falha_t) / 0.6))
        bojo = ease_io(clamp((t - ws("aumentando")) / 2.2)) if t >= T["H1"] else 0
        z = kf(t, [(T["G2"], 1.25), (T["G2"] + 0.5, 1.0), (T["H2"], 1.12)], ease_io)
        s = shake_em(t, [ws("corretamente")]) + shake_em(t, [ws("dilatarem")]) * 0.7
        world = f'<rect x="-60" y="-60" width="1200" height="2040" fill="url(#bgv)"/>' + veia(540, 170, -60, 1980, bojo)
        rng = np.random.RandomState(9)
        tq = max(0, t - ws("retorna"))
        for k in range(24):
            y0 = rng.rand() * 700 + 80  # bolo de sangue em cima da válvula (como no original)
            y = y0 if t < ws("retorna") else min(y0 + 380 * tq * (0.6 + rng.rand()), 1500 + rng.rand() * 380)
            world += globulo(540 + (rng.rand() - 0.5) * (240 + 100 * bojo), y, 34, rng.rand() * 360 + t * 10)
        world += valvula(540, 860, 162 + 30 * bojo, 0.0, f) + valvula(540, 1560, 162 + 30 * bojo, 0.25, f * 0.4)
        if t > T["H1"]:
            world += f'<circle cx="540" cy="1650" r="{280+40*math.sin(t*3):.0f}" fill="url(#glow)" opacity="{0.4*bojo:.2f}"/>'
        world += f'<rect x="-60" y="-60" width="1200" height="2040" fill="url(#vin)"/>'
        hud = titulo("Válvulas das veias", t, T["G2"]) + icone_x(820, 760, pop(t, ws("corretamente")))
        hud += callout(t, ws("válvulas", 36.5) + 0.1, T["H1"], 260, 600, 470, 840, "VÁLVULA", "#7B4FD6")
        if t > ws("retorna"):
            for k in range(3):
                yy = 700 + 260 * k
                hud += f'<path d="M780,{yy:.0f} L780,{yy+90:.0f} M750,{yy+60:.0f} L780,{yy+90:.0f} L810,{yy+60:.0f}" stroke="{AMARELO}" stroke-width="12" fill="none" stroke-linecap="round" opacity="{fade(t, ws("retorna"), T["H2"]):.2f}"/>'
            hud += pill(250, 1180, "VOLTA!", VERM, pop(t, ws("retorna")), 40)
        L.append(("svg", world, cam(540, 1000, z, s, t), hud))
        return L
    # ---------- H2 (orig. 42-44 s): mangueira tapada: reta, estufa e se torce
    if t < T["I"]:
        th = t - T["H2"]
        inch = 0.45 * ease_out(clamp((t - ws("dilatarem")) / 0.8)) + 0.55 * ease_out(clamp((t - ws("inchadas")) / 0.8))
        torce = back_out(clamp((t - ws("tortuosas")) / 0.6))
        wob = math.sin(th * 16) * (math.exp(-max(0, t - ws("dilatarem")) * 2.5) * (t > ws("dilatarem")) + math.exp(-max(0, t - ws("inchadas")) * 2.5) * (t > ws("inchadas")))
        z = kf(t, [(T["H2"], 1.2), (T["H2"] + 0.5, 1.0)], ease_out)
        world = f'<rect x="-60" y="-60" width="1200" height="2040" fill="#8a5a2a"/><rect x="-60" y="-60" width="1200" height="2040" fill="url(#vin)"/>' + mangueira(t, inch, torce, wob)
        hud = titulo("Igual mangueira tapada", t, T["H2"]) + pill(830, 760, "ESTUFOU!", LARANJA, pop(t, ws("dilatarem")), 38)
        hud += pill(250, 900, "INCHADA", VERM, pop(t, ws("inchadas")), 36) + pill(830, 1060, "TORTA", "#7B4FD6", pop(t, ws("tortuosas")), 36)
        L.append(("svg", world, cam(540, 1000, z, shake_em(t, [ws("dilatarem"), ws("inchadas")]) * 0.6, t), hud))
        return L
    # ---------- I (orig. 49-53 s): close na perna com a varize e o ponto de brilho (Tia de frente)
    if t < T["J"]:
        z = kf(t, [(T["I"], 3.0), (T["J"], 2.7)], ease_io)
        world = fundo_azul() + tia(t, 540, 1780, 1.55, "frente", PARADA, extra=varizes(t, 1.0, VAR_FRENTE)
                                   + f'<circle cx="152" cy="735" r="{22+5*math.sin(t*6):.1f}" fill="url(#glow)" opacity="0.9"/>')
        hud = titulo("Varizes", t, T["I"]) + pill(800, 1150, "VISÍVEIS", LARANJA, pop(t, ws("visíveis")), 38)
        L.append(("svg", world, cam(470, 1580, z, 0, t), hud))
        return L
    # ---------- J (orig. 34-35 s): fundo roxo, ampulheta, gestante e DNA
    if t < T["K1"]:
        z = kf(t, [(T["J"], 1.12), (T["K1"], 1.0)], ease_io)
        world = fundo_roxo() + f'<ellipse cx="540" cy="1210" rx="460" ry="30" fill="#000" opacity="0.25"/>'
        sg = pop(t, ws("gravidez"))
        gest = ""
        if sg > 0:
            gest = (f'<g transform="translate(540,1200) scale({sg:.3f})"><g transform="scale(0.72) translate(-200,-{tn.CHAO})">{tia_lado_inner(t, {})}'
                    f'<circle cx="236" cy="610" r="44" fill="url(#glow)" opacity="0.9"/></g></g>')
        hud = titulo("Fatores de risco", t, T["J"])
        hud += dna(860, 900, 1.6 * pop(t, ws("genética")), t) + pill(860, 1150, "GENÉTICA", "#7B4FD6", pop(t, ws("genética") + 0.05), 30)
        hud += ampulheta(220, 900, 1.6 * pop(t, ws("idade")), clamp((t - ws("idade")) / 2)) + pill(220, 1150, "IDADE", LARANJA, pop(t, ws("idade") + 0.05), 30)
        hud += pill(540, 1250, "GRAVIDEZ", "#d0407a", pop(t, ws("gravidez") + 0.05), 30)
        L.append(("svg", world, cam(540, 960, z, 0, t), ""))
        if gest: L.append(("xray", gest, cam(540, 960, z, 0, t), ""))
        L.append(("svg", "", cam(540, 960, z, 0, t), hud))
        return L
    # ---------- K1 (orig. 53 s "por eso salen"): perna com a varize
    if t < T["K2"]:
        z = kf(t, [(T["K1"], 2.2), (T["K2"], 2.9)], ease_io)
        world = fundo_azul() + tia(t, 540, 1780, 1.55, "frente", PARADA, extra=varizes(t, 1.0, VAR_FRENTE))
        hud = titulo("Varizes", t, T["K1"]) + pill(800, 1150, "NAS PERNAS", VERM, pop(t, ws("principalmente")), 38)
        L.append(("svg", world, cam(480, 1520, z, 0, t), hud))
        return L
    # ---------- K2 (orig. 54-56 s): raio-x, das pernas para o corpo inteiro; sangue sobe até o coração
    if t < T["L"]:
        tc = ws("coração", 63)
        z = kf(t, [(T["K2"], 2.2), (ws("onde") + 0.2, 2.2), (ws("gravidade", 62.5), 1.0), (tc, 1.0), (tc + 0.35, 1.25)], ease_io)
        cy = kf(t, [(T["K2"], 1500), (ws("onde") + 0.2, 1500), (ws("gravidade", 62.5), 960), (tc + 0.35, 1000)], ease_io)
        sobe = ease_io(clamp((t - ws("sangue", 61)) / (tc - ws("sangue", 61))))
        ov = trajeto_sangue(t, sobe, hb=batida(t, 90), big=pop(t, tc)) + brilho_pes(t, fade(t, T["K2"], ws("sangue", 61) + 0.6))
        hud = titulo("Retorno do sangue", t, T["K2"]) + pill(860, 700, "VENCER A GRAVIDADE", "#7B4FD6", pop(t, ws("vencer")), 30)
        return camadas_xray(t, tia(t, 540, 1780, 1.55, "frente", PARADA), ov, hud, cam(540, cy, z, 0, t))
    # ---------- L (orig. 57-61 s): raio-x, pés brilhando, câmera sobe pela perna até o coração grande
    if t < T["M"]:
        ttr, tdia = ws("trabalha", 67), ws("dia", 67.9)
        z = kf(t, [(T["L"], 1.0), (ws("familiar") - 0.2, 1.0), (ttr, 2.0), (tdia + 0.5, 2.5), (T["M"], 2.7)], ease_io)
        cy = kf(t, [(T["L"], 960), (ws("familiar") - 0.2, 960), (ttr, 1500), (tdia + 0.5, 1030), (T["M"], 1020)], ease_io)
        sobe = ease_io(clamp((t - ttr) / (tdia + 0.5 - ttr)))
        ov = trajeto_sangue(t, sobe if t > ttr else 0.0, hb=batida(t, 80), big=0.4 * pop(t, tdia + 0.5)) + brilho_pes(t, fade(t, T["L"] - 0.3, ttr + 0.3))
        hud = titulo("Compartilhe", t, T["L"])
        fa = clamp((t - ws("vídeo", 65.9)) / 1.1)
        if 0 < fa < 1:
            hud += aviao(lerp(200, 1180, ease_io(fa)), lerp(820, 360, fa) - 120 * math.sin(fa * math.pi), 1.1, -18 + 20 * math.sin(fa * 6))
        hud += pill(540, 380, "MANDA PRA ELE(A)!", VERDE, pop(t, ws("aquele", 66)), 38)
        hud += pill(540, 1200, "O DIA INTEIRO EM PÉ", LARANJA, pop(t, tdia), 32)
        return camadas_xray(t, tia(t, 540, 1780, 1.55, "frente", PARADA), ov, hud, cam(540, cy, z, 0, t))
    # ---------- M: CTA (zoom no tronco -> corpo inteiro; zoom de novo no bíceps)
    tm = t - T["M"]
    tz = ws("Me", 78)
    z = kf(t, [(T["M"], 2.3), (T["M"] + 2.6, 1.0), (tz - 0.1, 1.0), (tz + 0.45, 1.3), (DUR, 1.36)], ease_io)
    cy = kf(t, [(T["M"], 820), (T["M"] + 2.6, 1080), (tz - 0.1, 1080), (tz + 0.45, 960)], ease_io)
    pose = gesto(t, [(T["M"], dict(ombro_e=10, ombro_d=10, cotovelo_e=0, cotovelo_d=0)),
                     (ws("Nastácia") - 0.1, dict(ombro_e=30, ombro_d=12, cotovelo_e=-40, cotovelo_d=0)),
                     (ws("Cansado") - 0.1, dict(ombro_e=14, ombro_d=14, cotovelo_e=-30, cotovelo_d=-30)),
                     (ws("besteira") - 0.1, dict(ombro_e=12, ombro_d=55, cotovelo_e=0, cotovelo_d=10)),
                     (tz - 0.25, dict(ombro_e=90, ombro_d=90, cotovelo_e=90, cotovelo_d=90))])
    world = fundo_azul() + tia(t, 540, 1780, 1.55, "frente", pose)
    hud = pill(540, 196, "SIGA A TIA NASTÁCIA", AMARELO, pop(t, T["M"] + 0.1), 44, tc=MARINHO, borda="#fff")
    hud += lixeira(860, 760, pop(t, ws("besteira")) * fade(t, ws("besteira"), tz + 0.2), t) + icone_x(930, 690, pop(t, ws("besteira") + 0.2) * 0.6 * fade(t, ws("besteira"), tz + 0.2))
    hud += pill(220, 620, "TIA NASTÁCIA", LARANJA, pop(t, ws("Tia", 74.5)) * fade(t, ws("Tia", 74.5), ws("Cansado")), 34)
    hud += confete(t, tz)
    L.append(("svg", world, cam(540, cy, z, 0, t), hud))
    return L

# ---------------------------------------------------------------- render
def svg_doc(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{WW}" height="{HH}" viewBox="0 0 {WW} {HH}">{DEFS}{body}</svg>'

def raster(body):
    png = cairosvg.svg2png(bytestring=svg_doc(body).encode())
    return Image.open(io.BytesIO(png)).convert("RGBA")

def xray(im):
    a = np.asarray(im).astype(np.float32) / 255
    L_ = a[..., :3] @ np.array([0.3, 0.55, 0.15], np.float32)
    al = a[..., 3]
    edge = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    dark = np.array([0.08, 0.28, 0.75]); light = np.array([0.55, 0.85, 1.0])
    rgb = dark + (light - dark) * np.clip(L_[..., None] * 1.6, 0, 1)
    rgb = np.clip(rgb + edge[..., None] * 1.2 * light, 0, 1)
    alpha = np.clip(al * 0.55 + edge * 1.5, 0, 1)
    out = np.dstack([rgb, alpha]) * 255
    glow = Image.fromarray(out.astype(np.uint8), "RGBA")
    halo = glow.filter(ImageFilter.GaussianBlur(14))
    base = Image.new("RGBA", im.size); base.alpha_composite(halo); base.alpha_composite(glow)
    return base

def frame(n):
    t = n / FPS
    camadas = cena(t)
    img = Image.new("RGBA", (WW, HH), (0, 0, 0, 255))
    for i, (kind, world, camtr, hud) in enumerate(camadas):
        body = f'<g transform="{camtr}">{world}</g>' + hud
        if i == len(camadas) - 1:
            body += legenda(t)
        im = raster(body)
        if kind == "xray": im = xray(im)
        img.alpha_composite(im)
    return img.convert("RGB")

if __name__ == "__main__":
    import multiprocessing as mp
    if len(sys.argv) > 1 and sys.argv[1] == "teste":
        for tt in sys.argv[2:]:
            frame(int(float(tt) * FPS)).resize((540, 960)).save(f"teste_{tt}.png")
        sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WW}x{HH}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "video_mudo.mp4"], stdin=subprocess.PIPE)
    with mp.Pool(4) as pool:
        for i, im in enumerate(pool.imap(frame, range(N), chunksize=4)):
            ff.stdin.write(im.tobytes())
            if i % 300 == 0: print(i, "/", N, flush=True)
    ff.stdin.close(); ff.wait()
    print("ok video")
    import audio; audio.mixar()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "video_mudo.mp4", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", "mix.f32",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    "varizes_tia_nastacia.mp4"], check=True)
    print("ok final")
