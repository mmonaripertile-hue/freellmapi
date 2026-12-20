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
    """keys: [(t, dict)]; cada transição dura 0.4 s com antecipação/overshoot; micro-movimento pela fala"""
    p = dict(keys[0][1])
    for i in range(1, len(keys)):
        t0, alvo = keys[i]
        if t < t0: break
        x = antic((t - t0) / 0.42, 0.1, 1.4)
        ant = keys[i - 1][1]
        p = {k: lerp(ant.get(k, 0), alvo.get(k, 0), x) for k in set(ant) | set(alvo)}
    a = fala_amp(t)
    for k, f in (("ombro_e", 1.0), ("ombro_d", 1.3)):
        if k in p: p[k] += 3.0 * math.sin(t * 2.1 * f) + 5 * a * math.sin(t * 7.3 * f)
    for k in ("cotovelo_e", "cotovelo_d"):
        if k in p: p[k] += 4 * a * math.sin(t * 6.1 + len(k))
    return p

# ---------------------------------------------------------------- cenas
T = dict(
    A=0.0, B=ws("Porque"), D1=ws("Quem"), D2=ws("Cada"), E=ws("Dentro"), F1=ws("Mas"), F2=ws("parado"),
    F3=ws("essa", 30), G1=ws("A", 32.8), G2=ws("algumas"), H1=ws("Quando", 40), H2=ws("fazendo"), I=ws("Aos"),
    J=ws("A", 51.5), K1=ws("É", 56.5), K2=ws("onde"), L=ws("Manda"), M=ws("Você", 72), FIM=DUR)
ORD = ["A", "B", "D1", "D2", "E", "F1", "F2", "F3", "G1", "G2", "H1", "H2", "I", "J", "K1", "K2", "L", "M", "FIM"]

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

def peso(t, freq=0.21):  # troca de peso sutil de pé
    return math.sin(2 * math.pi * freq * t)

POSE_COSTAS = lambda t: dict(ombro_e=8 + 2 * math.sin(t * 1.3), ombro_d=8 + 2 * math.sin(t * 1.1 + 1), perna_e=3 + 1.5 * peso(t), perna_d=3 - 1.5 * peso(t), cotovelo_e=0, cotovelo_d=0)

def cena(t):
    """retorna lista de camadas: ('svg'|'xray', conteúdo, usa_camera(bool), transform_camera)"""
    L = []
    t_A, t_B = T["A"], T["B"]
    # ---------- A: gancho, pernas com varizes (Tia de costas)
    if t < T["B"]:
        s = shake_em(t, [0.0, ws("E", 1.9)])
        z = kf(t, [(0, 3.1), (1.6, 2.8), (ws("E", 1.9), 2.8), (ws("E", 1.9) + 0.7, 1.0), (T["B"], 0.96)], back_out)
        cy = kf(t, [(0, 1620), (1.6, 1600), (ws("E", 1.9), 1600), (ws("E", 1.9) + 0.7, 1080), (T["B"], 1080)], ease_out)
        cresce = clamp(0.55 + 0.45 * ease_out(t / 1.3))
        world = fundo_azul() + tia(t, 540, 1780, 1.55, "costas", POSE_COSTAS(t), extra=varizes(t, cresce, VAR_PTS))
        # pulsação da varize
        hud = titulo("Varizes", t, ws("varizes")) + callout(t, ws("varizes"), T["B"], 820, 1180, 660, 1540, "VARIZES", VERM)
        for k, (x, y, cor, rr) in enumerate([(230, 760, VERM, -12), (850, 640, LARANJA, 14), (300, 1060, "#7B4FD6", 8)]):
            hud += interrog(x, y, pop(t, ws("pernas") - 0.25 + 0.12 * k) * (1 + 0.05 * math.sin(t * 8 + k)), cor, rr + 6 * math.sin(t * 3 + k))
        hud += flash(t, 0.0, 0.3, VERM, 0.35)
        L.append(("svg", world, cam(540, cy, z, s, t), hud))
        return L
    # ---------- B: sangue precisa subir até o coração (raio-x)
    if t < T["D1"]:
        tb = t - t_B
        z = kf(t, [(t_B, 1.25), (t_B + 0.6, 1.0), (ws("E", 9.8), 1.0), (ws("bomba"), 1.12), (T["D1"], 1.12)], back_out)
        cyc = kf(t, [(t_B, 1150), (t_B + 0.6, 1060), (ws("bomba"), 1000)], ease_out)
        pose = gesto(t, [(t_B, dict(ombro_e=8, ombro_d=8, cotovelo_e=0, cotovelo_d=0)),
                         (ws("bomba") - 0.3, dict(ombro_e=38, ombro_d=38, cotovelo_e=55, cotovelo_d=55)),  # "dar de ombros"
                         (ws("própria") + 0.5, dict(ombro_e=10, ombro_d=10, cotovelo_e=0, cotovelo_d=0))])
        maca_t = ws("gravidade")
        dy_bonk = 0
        if maca_t + 0.32 <= t < maca_t + 0.8: dy_bonk = 18 * math.sin((t - maca_t - 0.32) / 0.48 * math.pi) * math.exp(-(t - maca_t - 0.32) * 4)
        base = f'<rect x="-60" y="-60" width="1200" height="2040" fill="#0b1f4d"/><rect x="-60" y="-60" width="1200" height="2040" fill="url(#bg)" opacity="0.35"/>' + \
               "".join(f'<path d="M{x},0 Q{x+60},{960} {x-30},1920" stroke="#3d6bd8" stroke-width="2" fill="none" opacity="0.25"/>' for x in range(-100, 1200, 140))
        corpo = tia(t, 540, 1780 + dy_bonk, 1.55, "frente", pose)
        # trajeto do sangue: pés -> coração
        xs, y_pe, y_cor = 540 - 55 * 1.55 * 0 - 44, 1745, 1105
        sobe = ease_io(clamp((t - ws("subir")) / (ws("coração") - ws("subir") + 0.3)))
        if t > maca_t + 0.3: sobe = max(0.62, 1 - 0.38 * ease_out((t - maca_t - 0.3) / 0.4)) if t < ws("E", 9.8) + 0.4 else lerp(0.62, 1.0, ease_io((t - ws("E", 9.8) - 0.4) / 1.6))
        yb = lerp(y_pe, y_cor, sobe)
        ov = (f'<path d="M{xs},{y_pe} L{xs},{y_cor+30} M{1080-xs},{y_pe} L{1080-xs},{y_cor+30}" stroke="#ff3a4a" stroke-width="10" stroke-dasharray="18 12" opacity="0.85"/>'
              f'<path d="M{xs},{y_cor+30} Q{xs},{y_cor} 540,{y_cor} M{1080-xs},{y_cor+30} Q{1080-xs},{y_cor} 540,{y_cor}" stroke="#ff3a4a" stroke-width="10" stroke-dasharray="18 12" fill="none" opacity="0.85"/>')
        hb = batida(t)
        ov += coracao(560, 1010, 1.25 + 0.18 * hb, 0.4 * hb)
        for xx in (xs, 1080 - xs):
            ov += f'<circle cx="{xx}" cy="{yb:.0f}" r="40" fill="url(#glow)"/><circle cx="{xx}" cy="{yb:.0f}" r="11" fill="#fff"/>'
            ov += f'<circle cx="{xx}" cy="{y_pe}" r="{50+12*math.sin(t*6):.0f}" fill="url(#glow)" opacity="0.6"/>'
        # seta da gravidade + maçã de Newton
        hud = titulo("Retorno do sangue", t, t_B)
        sg = pop(t, ws("enfrentando"))
        if sg > 0:
            hud += (f'<g transform="translate(900,{620+20*math.sin(t*5):.0f}) scale({sg:.3f})"><path d="M-26,-90 L26,-90 L26,20 L60,20 L0,100 L-60,20 L-26,20 Z" fill="{AMARELO}" stroke="{MARINHO}" stroke-width="7"/></g>'
                    + pill(900, 790, "GRAVIDADE", "#7B4FD6", sg, 34))
        if maca_t - 0.3 <= t < maca_t + 1.4:
            ft = t - (maca_t - 0.3)
            ay = min(-100 + 2600 * ft * ft, 560) if ft < 0.6 else 560 - 260 * math.sin(min(1, (ft - 0.6) / 0.5) * math.pi) * 0.4 + 900 * max(0, ft - 0.85) ** 2
            ax = 560 + max(0, ft - 0.6) * 380
            hud += (f'<g transform="translate({ax:.0f},{ay:.0f}) rotate({ft*300:.0f})"><circle r="36" fill="#e8263a" stroke="#7a0d18" stroke-width="5"/>'
                    f'<path d="M0,-34 q4,-20 14,-26" stroke="#5a3a1a" stroke-width="6" fill="none"/><ellipse cx="16" cy="-46" rx="14" ry="7" fill="#2faa4a"/></g>')
            if maca_t + 0.32 <= t < maca_t + 0.9:
                hud += f'<text x="680" y="560" font-family="Rubik" font-weight="800" font-size="70" fill="{AMARELO}" stroke="{MARINHO}" stroke-width="5" transform="rotate(-10,680,560)" opacity="{1-(t-maca_t-0.32)/0.58:.2f}">TÓIM!</text>'
        sb = pop(t, ws("bomba"))
        if sb > 0 and t < T["D1"]:
            hud += (f'<g transform="translate(200,1000) scale({sb:.3f})"><rect x="-80" y="-60" width="160" height="120" rx="24" fill="#cfd8e8" stroke="{MARINHO}" stroke-width="7"/>'
                    f'<rect x="-20" y="-110" width="40" height="52" fill="#9aa8c0" stroke="{MARINHO}" stroke-width="6"/><rect x="-60" y="-124" width="120" height="18" rx="9" fill="{MARINHO}"/>'
                    f'<text y="16" font-family="Rubik" font-weight="800" font-size="34" text-anchor="middle" fill="{MARINHO}">BOMBA</text></g>' + icone_x(270, 930, pop(t, ws("própria"))))
        L.append(("svg", base, cam(540, cyc, z, shake_em(t, [maca_t + 0.32]), t), ""))
        L.append(("xray", corpo, cam(540, cyc, z, shake_em(t, [maca_t + 0.32]), t), ""))
        L.append(("svg", ov, cam(540, cyc, z, shake_em(t, [maca_t + 0.32]), t), hud))
        return L
    # ---------- D1: as panturrilhas (Tia de lado, zoom no músculo)
    if t < T["D2"]:
        tp = ws("panturrilhas")
        z = kf(t, [(T["D1"], 1.0), (tp - 0.15, 1.05), (tp + 0.3, 2.3), (T["D2"], 2.45)], back_out)
        cy = kf(t, [(T["D1"], 1080), (tp - 0.15, 1080), (tp + 0.3, 1530), (T["D2"], 1540)], ease_out)
        cx = kf(t, [(T["D1"], 540), (tp - 0.15, 540), (tp + 0.3, 500)], ease_out)
        pose = dict(tronco=1 * math.sin(t * 1.7), ombro_f=4 + 3 * math.sin(t * 2.2) + 6 * fala_amp(t), cotovelo_f=10 + 8 * fala_amp(t), ombro_t=-3, cotovelo_t=8)
        mus = ""
        mo = ease_out((t - tp) / 0.35)
        if mo > 0:
            # músculo da panturrilha (gastrocnêmio) em vermelho estriado sobre a canela de trás da perna
            mus = (f'<g opacity="{mo:.2f}" transform="translate(186,712) scale({0.6+0.4*mo:.2f})">'
                   f'<path d="M0,-50 Q-38,-10 -30,40 Q-20,72 2,86 Q14,40 12,-44 Z" fill="#e8263a" stroke="#fff" stroke-width="4"/>'
                   f'<path d="M-8,-36 Q-26,10 -4,70 M2,-38 Q-14,10 4,74 M-16,-20 Q-30,20 -14,56" stroke="#8a1520" stroke-width="2.5" fill="none"/></g>')
        world = fundo_azul() + tia(t, 540, 1780, 1.55, "lado", pose, extra=mus)
        hud = titulo("Bomba da panturrilha", t, T["D1"]) + callout(t, tp + 0.2, T["D2"] + 1, 820, 600, 620, 1000, "PANTURRILHA", VERM)
        hud += callout(t, ws("Quem") + 0.1, tp, 260, 520, 540, 1500, "QUEM FAZ?", "#7B4FD6") if t < tp else ""
        L.append(("svg", world, cam(cx, cy, z, 0, t), hud))
        return L
    # ---------- D2: bomba muscular (diagrama da referência) + Tia caminhando
    if t < T["E"]:
        td = t - T["D2"]
        periodo = 1.0
        ativo = t >= ws("caminha")
        desl, aperto = bomba_passos(td, periodo) if ativo else (0, 0.0)
        if not ativo: aperto = 0.0
        z = kf(t, [(T["D2"], 1.3), (T["D2"] + 0.45, 1.0)], back_out)
        world = f'<rect x="-60" y="-60" width="1200" height="2040" fill="url(#bgv)"/>'
        world += musculo(540, 960, aperto, -1) + musculo(540, 960, aperto, 1)
        world += veia(540, 95 - 10 * aperto, -40, 1960)
        rng = np.random.RandomState(3)
        for k in range(26):
            y = (rng.rand() * 2200 - desl * 300 - td * 25 * ativo) % 2200 - 140
            x = 540 + (rng.rand() - 0.5) * 120 * (1 - 0.3 * aperto)
            world += globulo(x, y, 24, rng.rand() * 360 + t * 40)
        for vy in (520, 1240):
            ab = clamp(aperto * 1.6) if ativo else 0.15
            world += valvula(540, vy, 88 - 10 * aperto, ab)
        world += f'<rect width="{WW}" height="{HH}" fill="url(#vin)"/>'
        hud = titulo("Bomba muscular", t, T["D2"])
        # setas amarelas para cima a cada contração
        if aperto > 0.05:
            for k in range(3):
                yy = 1100 - 300 * k - 60 * aperto
                hud += f'<path d="M{540-28},{yy} L540,{yy-44} L{540+28},{yy}" fill="none" stroke="{AMARELO}" stroke-width="12" stroke-linecap="round" opacity="{aperto:.2f}"/>'
        hud += callout(t, ws("contraem"), T["E"], 230, 1220, 330, 1080, "CONTRAI", VERM) + pill(850, 1200, "SOBE!", VERDE, pop(t, ws("cima", 19)), 40)
        # Tia caminhando no "medalhão" (para manter a Tia sempre em cena)
        if ativo:
            fase = (t - ws("caminha")) * 2 * math.pi / (2 * periodo)
        else:
            fase = 0
        sm = pop(t, T["D2"] + 0.1)
        if sm > 0:
            ab = abertura(t); tn.ABERTURA_LADO = ab
            inner = tf.tia_svg("lado", tf.pose_caminhada(fase, 1.0 if ativo else 0.0), "feliz")
            tn.ABERTURA_LADO = None
            inner = inner[inner.index(">") + 1: inner.rindex("</svg>")]
            hud += (f'<g transform="translate(870,470) scale({sm:.3f})"><circle r="170" fill="{AZ1}" stroke="#fff" stroke-width="10"/>'
                    f'<clipPath id="cl"><circle r="165"/></clipPath><g clip-path="url(#cl)"><rect x="-170" y="60" width="340" height="120" fill="#163f99"/>'
                    f'<g transform="translate(0,{140 + 4*abs(math.sin(fase))}) scale(0.4) translate(-200,-{tn.CHAO})">{inner}</g></g></g>')
        L.append(("svg", world, cam(540, 960, z, 0, t), hud))
        return L
    # ---------- E: válvulas impedem a volta
    if t < T["F1"]:
        te = t - T["E"]
        z = kf(t, [(T["E"], 1.0), (ws("válvulas") - 0.1, 1.0), (ws("válvulas") + 0.35, 1.45), (ws("impedem"), 1.45), (ws("baixo"), 1.6)], back_out)
        cy = kf(t, [(T["E"], 960), (ws("válvulas") + 0.35, 900)], ease_out)
        ciclo = (te % 1.6) / 1.6
        ab = ease_io(clamp(ciclo / 0.4)) if ciclo < 0.55 else 1 - back_out((ciclo - 0.55) / 0.2, 2.5)
        tv = ws("volte")
        world = f'<rect x="-60" y="-60" width="1200" height="2040" fill="url(#bgv)"/>' + veia(540, 170, -60, 1980)
        rng = np.random.RandomState(5)
        subida = sum(ease_out(clamp(((te - k * 1.6) % 99) / 0.6)) for k in range(int(te / 1.6) + 1))
        for k in range(18):
            y0 = rng.rand() * 2200
            y = (y0 - 260 * subida) % 2200 - 140
            if t > tv and 500 < y < 900:  # quando tentam voltar, batem na válvula e quicam
                y = 880 - 40 * abs(math.sin((t - tv) * 8)) * math.exp(-(t - tv) * 2)
            x = 540 + (rng.rand() - 0.5) * 240
            world += globulo(x, y, 34, rng.rand() * 360 + t * 30)
        for vy in (900, 1640):
            a = ab if t < tv else 0.0
            world += valvula(540, vy, 162, a)
        world += f'<rect width="{WW}" height="{HH}" fill="url(#vin)"/>'
        hud = titulo("Válvulas das veias", t, T["E"])
        hud += callout(t, ws("válvulas") + 0.1, T["F1"], 820, 640, 640, 840, "VÁLVULA", "#7B4FD6")
        if t > tv:
            hud += icone_ok(830, 1150, pop(t, ws("baixo") + 0.1))
            hud += f'<path d="M300,1100 L300,1240 M260,1200 L300,1240 L340,1200" stroke="#fff" stroke-width="14" fill="none" stroke-linecap="round" opacity="{fade(t, tv, T["F1"]):.2f}"/>' + icone_x(300, 1080, pop(t, tv) * 0.7)
        L.append(("svg", world, cam(540, cy, z, 0, t), hud))
        return L
    # ---------- F1/F2: horas sentado ou parado em pé
    if t < T["F3"]:
        sentada = t < T["F2"]
        tf_ = t - T["F1"]
        # passagem do tempo acelerada
        ang = tf_ * 9
        luz = 0.5 + 0.5 * math.sin(tf_ * 2.2)
        world = fundo_azul()
        if sentada:
            pose = dict(tronco=-4 + 2 * math.sin(t * 1.6), coxa_f=88, coxa_t=86, joelho_f=-92, joelho_t=-90, ombro_f=20 + 5 * fala_amp(t), cotovelo_f=60, ombro_t=15, cotovelo_t=50)
            dy = tn.CHAO - max(tn._pe_info(208, 511, 88, -92, None)[3], tn._pe_info(202, 511, 86, -90, None)[3])
            sc = 1.45
            hipy = 1780 + (505 + dy - tn.CHAO) * sc
            cad = (f'<rect x="300" y="{hipy+48:.0f}" width="300" height="34" rx="12" fill="{MARINHO}"/>'
                   f'<rect x="300" y="{hipy-300:.0f}" width="34" height="380" rx="12" fill="#12307a"/>'
                   f'<rect x="312" y="{hipy+80:.0f}" width="24" height="{1780-hipy-80:.0f}" fill="{MARINHO}"/><rect x="566" y="{hipy+80:.0f}" width="24" height="{1780-hipy-80:.0f}" fill="{MARINHO}"/>')
            world += cad + tia(t, 520, 1780, sc, "lado", pose)
            z = kf(t, [(T["F1"], 1.5), (T["F1"] + 0.5, 1.0)], back_out)
        else:
            sway = math.sin((t - T["F2"]) * 1.4)
            pose = dict(tronco=2 * sway, ombro_f=-2 + 2 * sway, cotovelo_f=6, ombro_t=2, cotovelo_t=6)
            world += tia(t, 540, 1780, 1.55, "lado", pose)
            z = kf(t, [(T["F2"], 1.35), (T["F2"] + 0.4, 1.0)], back_out)
        hud = titulo("Muitas horas parada", t, T["F1"])
        hud += f'<rect width="{WW}" height="{HH}" fill="#000" opacity="{0.18*luz:.2f}"/>'
        hud += relogio(850, 520, pop(t, ws("horas", 27)), ang * 12, ang)
        hud += pill(850, 660, "+8 HORAS", AMARELO, pop(t, ws("horas", 27) + 0.1), 36, tc=MARINHO, borda=MARINHO)
        hud += pill(250, 600, "SENTADA" if sentada else "EM PÉ", "#7B4FD6", pop(t, ws("sentado") if sentada else T["F2"]), 38)
        if not sentada: hud += zzz(360, 760, t, fade(t, T["F2"] + 0.3, T["F3"]))
        L.append(("svg", world, cam(540, 1080, z, 0, t), hud))
        return L
    # ---------- F3: bomba muscular trabalha menos (músculo preguiçoso)
    if t < T["G1"]:
        td = t - T["F3"]
        desl, aperto = bomba_passos(td, 2.4)
        aperto *= 0.25
        world = f'<rect x="-60" y="-60" width="1200" height="2040" fill="url(#bgv)"/>' + musculo(540, 960, aperto, -1) + musculo(540, 960, aperto, 1) + veia(540, 95, -40, 1960)
        rng = np.random.RandomState(3)
        for k in range(26):
            y = (rng.rand() * 2200 - desl * 40) % 2200 - 140
            world += globulo(540 + (rng.rand() - 0.5) * 120, y, 24, rng.rand() * 360)
        for vy in (520, 1240): world += valvula(540, vy, 88, 0.2)
        world += f'<rect width="{WW}" height="{HH}" fill="url(#vin)"/><rect width="{WW}" height="{HH}" fill="#000" opacity="0.25"/>'
        z = kf(t, [(T["F3"], 1.25), (T["F3"] + 0.4, 1.0), (T["G1"], 1.06)], back_out)
        hud = titulo("Bomba muscular", t, T["F3"]) + zzz(700, 700, t) + zzz(330, 1000, t + 0.5)
        # bateria fraca
        sb = pop(t, ws("menos", 31))
        if sb > 0:
            hud += (f'<g transform="translate(540,560) scale({sb:.3f})"><rect x="-110" y="-50" width="220" height="100" rx="16" fill="#fff" stroke="{MARINHO}" stroke-width="8"/>'
                    f'<rect x="110" y="-20" width="18" height="40" rx="4" fill="{MARINHO}"/><rect x="-96" y="-36" width="{40 if int(t*4)%2 else 0}" height="72" rx="8" fill="{VERM}"/></g>' + pill(540, 680, "TRABALHA MENOS", VERM, sb, 36))
        L.append(("svg", world, cam(540, 960, z, 0, t), hud))
        return L
    # ---------- G1: pressão aumenta (raio-x de frente + medidor)
    if t < T["G2"]:
        tg = t - T["G1"]
        z = kf(t, [(T["G1"], 1.2), (T["G1"] + 0.5, 1.0)], back_out)
        pres = ease_io(clamp((t - ws("pressão")) / 2.0))
        pose = gesto(t, [(T["G1"], dict(ombro_e=10, ombro_d=10, cotovelo_e=0, cotovelo_d=0)),
                         (ws("aumenta") - 0.2, dict(ombro_e=30, ombro_d=12, cotovelo_e=70, cotovelo_d=0)),
                         (ws("tempo") + 0.1, dict(ombro_e=12, ombro_d=12, cotovelo_e=-10, cotovelo_d=-10))])
        base = f'<rect x="-60" y="-60" width="1200" height="2040" fill="#0b1f4d"/>'
        corpo = tia(t, 540, 1780, 1.55, "frente", pose)
        ov = ""
        for xx in (496, 584):
            ov += f'<rect x="{xx-14}" y="{1745-420*pres:.0f}" width="28" height="{420*pres:.0f}" rx="14" fill="#ff3a4a" opacity="0.7"/>'
            ov += f'<circle cx="{xx}" cy="1745" r="{40+30*pres+8*math.sin(t*10)*pres:.0f}" fill="url(#glow)"/>'
        hud = titulo("Pressão nas veias", t, T["G1"])
        # medidor
        sg = pop(t, ws("pressão"))
        if sg > 0:
            a = -120 + 240 * pres + 4 * math.sin(t * 25) * pres
            hud += (f'<g transform="translate(860,620) scale({sg:.3f})"><path d="M-110,40 A120,120 0 1 1 110,40" fill="#fff" stroke="{MARINHO}" stroke-width="9"/>'
                    f'<path d="M-96,10 A104,104 0 0 1 -50,-82" stroke="{VERDE}" stroke-width="18" fill="none"/><path d="M-44,-86 A104,104 0 0 1 44,-86" stroke="{AMARELO}" stroke-width="18" fill="none"/>'
                    f'<path d="M50,-82 A104,104 0 0 1 96,10" stroke="{VERM}" stroke-width="18" fill="none"/>'
                    f'<line x1="0" y1="0" x2="{90*math.sin(math.radians(a)):.1f}" y2="{-90*math.cos(math.radians(a)):.1f}" stroke="#111" stroke-width="9" stroke-linecap="round"/><circle r="12" fill="#111"/></g>'
                    + pill(860, 760, "PRESSÃO ALTA", VERM, sg, 36))
        hud += ampulheta(210, 640, pop(t, ws("tempo")), clamp((t - ws("tempo")) / 1.2))
        L.append(("svg", base, cam(540, 1060, z, 0, t), ""))
        L.append(("xray", corpo, cam(540, 1060, z, 0, t), ""))
        L.append(("svg", ov, cam(540, 1060, z, 0, t), hud))
        return L
    # ---------- G2 / H1: válvula falha, sangue retorna, veia dilata
    if t < T["H2"]:
        falha_t = ws("funcionar")
        f = ease_out(clamp((t - falha_t) / 0.6))
        bojo = ease_io(clamp((t - ws("aumentando")) / 2.2)) if t >= T["H1"] else 0
        z = kf(t, [(T["G2"], 1.3), (T["G2"] + 0.45, 1.0), (ws("retorna") - 0.1, 1.0), (ws("retorna") + 0.3, 1.18), (ws("dilatarem"), 1.18), (ws("dilatarem") + 0.35, 1.0)], back_out)
        s = shake_em(t, [ws("corretamente")]) + shake_em(t, [ws("dilatarem")]) * 0.7
        world = f'<rect x="-60" y="-60" width="1200" height="2040" fill="url(#bgv)"/>' + veia(540, 170, -60, 1980, bojo)
        rng = np.random.RandomState(9)
        tq = t - T["H1"]
        for k in range(22):
            y0 = rng.rand() * 2000 - 60
            if t < T["H1"]:
                y = (y0 - 120 * (t - T["G2"])) % 2100 - 60
            else:  # sangue volta e se acumula embaixo
                y = min(y0 + 260 * tq * (0.6 + rng.rand()), 1560 + rng.rand() * 340)
            x = 540 + (rng.rand() - 0.5) * (240 + 100 * bojo)
            world += globulo(x, y, 34, rng.rand() * 360 + t * 20)
        ab = 0.5 + 0.5 * math.sin(t * 6) if t < falha_t else 0.5
        world += valvula(540, 820, 162 + 30 * bojo, ab, f) + valvula(540, 1500, 162 + 30 * bojo, 0.3 + 0.3 * math.sin(t * 5), f * 0.5)
        if t > T["H1"]:
            world += f'<circle cx="540" cy="1650" r="{260+60*math.sin(t*4):.0f}" fill="url(#glow)" opacity="{0.35*bojo:.2f}"/>'
        world += f'<rect width="{WW}" height="{HH}" fill="url(#vin)"/>'
        hud = titulo("Válvulas das veias", t, T["G2"])
        hud += icone_x(820, 700, pop(t, ws("corretamente")))
        hud += callout(t, ws("válvulas", 36.5) + 0.1, T["H1"], 260, 560, 470, 800, "VÁLVULA", "#7B4FD6")
        if t > ws("retorna"):
            for k in range(3):
                yy = 700 + 260 * k + 40 * math.sin(t * 6 + k)
                hud += f'<path d="M{760},{yy:.0f} L{760},{yy+90:.0f} M730,{yy+60:.0f} L760,{yy+90:.0f} L790,{yy+60:.0f}" stroke="{AMARELO}" stroke-width="12" fill="none" stroke-linecap="round" opacity="{fade(t, ws("retorna"), T["H2"]):.2f}"/>'
            hud += pill(250, 1180, "VOLTA!", VERM, pop(t, ws("retorna")), 40)
        if t > ws("pressão", 43.8):
            hud += pill(820, 1180, "PRESSÃO ALTA", VERM, pop(t, ws("pressão", 43.8)), 34)
        L.append(("svg", world, cam(540, 1000, z, s, t), hud))
        return L
    # ---------- H2: mangueira estufando (gag da referência)
    if t < T["I"]:
        th = t - T["H2"]
        inch = ease_out(clamp(th / 1.3))
        wob = math.sin(th * 18) * math.exp(-th * 1.5)
        z = kf(t, [(T["H2"], 1.25), (T["H2"] + 0.4, 1.0)], back_out)
        world = f'<rect x="-60" y="-60" width="1200" height="2040" fill="#8a5a2a"/><rect width="{WW}" height="{HH}" fill="url(#vin)"/>'
        pts_l, pts_r = [], []
        for k in range(41):
            y = 560 + 900 * k / 40
            d = 70 + (32 * inch + 8 * wob) * (1 + math.sin(k / 40 * math.pi * 5)) * math.sin(k / 40 * math.pi)
            pts_l.append((540 - d, y)); pts_r.append((540 + d, y))
        path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts_l) + " L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts_r[::-1]) + " Z"
        world += (f'<path d="{path}" fill="url(#hose)" stroke="#063d16" stroke-width="7"/>'
                  f'<rect x="455" y="500" width="170" height="80" rx="12" fill="#d4a62a" stroke="#6b4a00" stroke-width="6"/><rect x="505" y="455" width="70" height="55" rx="10" fill="#e8263a" stroke="#7a0d18" stroke-width="6"/>'
                  f'<rect x="455" y="1440" width="170" height="80" rx="12" fill="#d4a62a" stroke="#6b4a00" stroke-width="6"/>')
        hud = titulo("Igual mangueira", t, T["H2"]) + pill(830, 760, "ESTUFOU!", LARANJA, pop(t, ws("dilatarem")), 38)
        L.append(("svg", world, cam(540, 1000, z, shake_em(t, [ws("dilatarem")]) * 0.6, t), hud))
        return L
    # ---------- I: inchadas, tortuosas e visíveis (Tia de costas, close nas pernas)
    if t < T["J"]:
        ti = t - T["I"]
        cresce = clamp(0.35 + 0.65 * ease_io(ti / 3.6))
        z = kf(t, [(T["I"], 1.0), (T["I"] + 0.6, 2.4), (T["J"], 2.6)], ease_io)
        cy = kf(t, [(T["I"], 1080), (T["I"] + 0.6, 1560), (T["J"], 1580)], ease_io)
        ext = varizes(t, cresce, VAR_PTS) + varizes(t + 3, cresce * 0.6, [(140, 630, 690, 5, 0.6), (262, 630, 690, 5, 2.2)])
        world = fundo_azul() + tia(t, 540, 1780, 1.55, "costas", POSE_COSTAS(t), extra=ext)
        hud = titulo("Varizes", t, T["I"])
        hud += pill(260, 560, "INCHADAS", VERM, pop(t, ws("inchadas")), 38)
        hud += pill(800, 700, "TORTUOSAS", "#7B4FD6", pop(t, ws("tortuosas")), 38)
        hud += pill(300, 860, "VISÍVEIS", LARANJA, pop(t, ws("visíveis")), 38)
        L.append(("svg", world, cam(540, cy, z, 0, t), hud))
        return L
    # ---------- J: genética, idade, gravidez (Tia de frente contando nos dedos)
    if t < T["K1"]:
        z = kf(t, [(T["J"], 1.3), (T["J"] + 0.45, 1.0), (T["K1"], 1.05)], back_out)
        pose = gesto(t, [(T["J"], dict(ombro_e=10, ombro_d=10, cotovelo_e=0, cotovelo_d=0)),
                         (ws("genética") - 0.15, dict(ombro_e=60, ombro_d=10, cotovelo_e=80, cotovelo_d=0)),
                         (ws("idade") - 0.15, dict(ombro_e=12, ombro_d=60, cotovelo_e=0, cotovelo_d=80)),
                         (ws("gravidez") - 0.15, dict(ombro_e=14, ombro_d=14, cotovelo_e=-40, cotovelo_d=-40)),
                         (ws("problema") - 0.1, dict(ombro_e=24, ombro_d=24, cotovelo_e=30, cotovelo_d=30)),
                         (ws("problema") + 0.4, dict(ombro_e=10, ombro_d=10, cotovelo_e=0, cotovelo_d=0))])
        world = fundo_azul() + tia(t, 540, 1780, 1.55, "frente", pose)
        hud = titulo("Fatores de risco", t, T["J"])
        hud += dna(190, 620, pop(t, ws("genética")), t) + pill(190, 780, "GENÉTICA", "#7B4FD6", pop(t, ws("genética") + 0.05), 32)
        hud += ampulheta(890, 600, pop(t, ws("idade")), clamp((t - ws("idade")) / 2)) + pill(890, 780, "IDADE", LARANJA, pop(t, ws("idade") + 0.05), 32)
        hud += gravidez(880, 1010, pop(t, ws("gravidez"))) + pill(880, 1150, "GRAVIDEZ", "#d0407a", pop(t, ws("gravidez") + 0.05), 32)
        L.append(("svg", world, cam(540, 1080, z, 0, t), hud))
        return L
    # ---------- K1: é por isso... nas pernas (costas, câmera desce até as pernas)
    if t < T["K2"]:
        z = kf(t, [(T["K1"], 1.0), (ws("principalmente"), 1.1), (ws("pernas", 60) + 0.1, 2.3), (T["K2"], 2.4)], back_out)
        cy = kf(t, [(T["K1"], 1080), (ws("principalmente"), 1080), (ws("pernas", 60) + 0.1, 1560)], ease_out)
        world = fundo_azul() + tia(t, 540, 1780, 1.55, "costas", POSE_COSTAS(t), extra=varizes(t, 1.0, VAR_PTS))
        hud = titulo("Varizes", t, T["K1"]) + callout(t, ws("pernas", 60), T["K2"], 830, 1180, 640, 1560, "PERNAS", VERM)
        L.append(("svg", world, cam(540, cy, z, shake_em(t, [ws("pernas", 60)]) * 0.5, t), hud))
        return L
    # ---------- K2: vencer a gravidade até o coração (raio-x)
    if t < T["L"]:
        z = kf(t, [(T["K2"], 1.25), (T["K2"] + 0.5, 1.0), (ws("coração", 63), 1.0), (ws("coração", 63) + 0.4, 1.5)], back_out)
        cyc = kf(t, [(T["K2"], 1100), (ws("coração", 63), 1080), (ws("coração", 63) + 0.4, 1020)], ease_out)
        pose = gesto(t, [(T["K2"], dict(ombro_e=10, ombro_d=10, cotovelo_e=0, cotovelo_d=0)),
                         (ws("vencer") - 0.2, dict(ombro_e=40, ombro_d=40, cotovelo_e=95, cotovelo_d=95)),
                         (ws("coração", 63) - 0.2, dict(ombro_e=20, ombro_d=12, cotovelo_e=-55, cotovelo_d=0))])
        base = f'<rect x="-60" y="-60" width="1200" height="2040" fill="#0b1f4d"/>'
        corpo = tia(t, 540, 1780, 1.55, "frente", pose)
        xs, y_pe, y_cor = 496, 1745, 1105
        sobe = ease_io(clamp((t - ws("sangue", 61)) / (ws("coração", 63) - ws("sangue", 61))))
        yb = lerp(y_pe, y_cor, sobe)
        hb = batida(t, 90)
        big = pop(t, ws("coração", 63))
        ov = (f'<path d="M{xs},{y_pe} L{xs},{y_cor+30} Q{xs},{y_cor} 540,{y_cor} M{1080-xs},{y_pe} L{1080-xs},{y_cor+30} Q{1080-xs},{y_cor} 540,{y_cor}" stroke="#ff3a4a" stroke-width="10" stroke-dasharray="18 12" fill="none" opacity="0.85"/>'
              + coracao(560, 1010, 1.25 + 0.18 * hb + 0.6 * big, 0.4 * hb + big))
        for xx in (xs, 1080 - xs):
            ov += f'<circle cx="{xx}" cy="{yb:.0f}" r="40" fill="url(#glow)"/><circle cx="{xx}" cy="{yb:.0f}" r="11" fill="#fff"/>'
        hud = titulo("Retorno do sangue", t, T["K2"]) + pill(860, 700, "VENCER A GRAVIDADE", "#7B4FD6", pop(t, ws("vencer")), 30)
        L.append(("svg", base, cam(540, cyc, z, 0, t), ""))
        L.append(("xray", corpo, cam(540, cyc, z, 0, t), ""))
        L.append(("svg", ov, cam(540, cyc, z, 0, t), hud))
        return L
    # ---------- L: manda para aquele familiar
    if t < T["M"]:
        tl = t - T["L"]
        z = kf(t, [(T["L"], 1.3), (T["L"] + 0.45, 1.0), (ws("familiar"), 1.0), (ws("familiar") + 0.35, 1.18), (ws("pernas", 71), 1.18), (ws("pernas", 71) + 0.3, 1.0)], back_out)
        pose = gesto(t, [(T["L"], dict(ombro_e=10, ombro_d=10, cotovelo_e=0, cotovelo_d=0)),
                         (T["L"] + 0.05, dict(ombro_e=10, ombro_d=85, cotovelo_e=0, cotovelo_d=10)),  # aponta
                         (ws("trabalha", 67) - 0.2, dict(ombro_e=12, ombro_d=12, cotovelo_e=-35, cotovelo_d=-35)),
                         (ws("entender") - 0.2, dict(ombro_e=30, ombro_d=30, cotovelo_e=45, cotovelo_d=45)),
                         (ws("pernas", 71), dict(ombro_e=12, ombro_d=12, cotovelo_e=0, cotovelo_d=0))])
        world = fundo_azul() + tia(t, 540, 1780, 1.55, "frente", pose)
        hud = titulo("Compartilhe", t, T["L"])
        fa = clamp((t - ws("vídeo", 65.9)) / 1.1)
        if 0 < fa < 1:
            hud += aviao(lerp(200, 1180, ease_io(fa)), lerp(820, 360, fa) - 120 * math.sin(fa * math.pi), 1.1, -18 + 20 * math.sin(fa * 6))
        hud += pill(540, 380, "MANDA PRA ELE(A)!", VERDE, pop(t, ws("aquele", 66)), 38)
        hud += pill(830, 620, "O DIA INTEIRO EM PÉ", LARANJA, pop(t, ws("dia", 67.9)), 28)
        hud += relogio(840, 800, pop(t, ws("dia", 67.9)) * 0.7, t * 14, t * 1.2)
        L.append(("svg", world, cam(540, 1080, z, 0, t), hud))
        return L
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
    if t > tz:  # bíceps "pulsando" de orgulho
        pp = 6 * math.sin((t - tz) * 9) * math.exp(-(t - tz) * 1.2)
        pose["cotovelo_e"] += pp; pose["cotovelo_d"] += pp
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
