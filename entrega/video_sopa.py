"""Sopa de Moro — Estilo Tia Nastácia. Um único script: cenas SVG, Tia (código da skill),
legenda palavra a palavra, música sintetizada, efeitos sonoros, mix e ffmpeg."""
import json, math, os, sys, wave, subprocess, random
import numpy as np
import cairosvg
from multiprocessing import Pool
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tia_nastacia as TN
from tia_nastacia import tia_svg, peca, BRACO, ANTEBRACO

VOZ = sys.argv[1] if len(sys.argv) > 1 else "voz.mp3"
WORDS = sys.argv[2] if len(sys.argv) > 2 else "words.json"
OUTDIR = sys.argv[3] if len(sys.argv) > 3 else "out"
FPS, W, H, SR = 30, 1080, 1920, 48000
os.makedirs(OUTDIR, exist_ok=True)

# ------------------------------------------------------------------ palavras
WD = json.load(open(WORDS))
FIX = {9: "2", 55: "1", 71: "1", 75: "3", 110: "Moro", 179: "Nastácia"}
KEY = {"diarreia", "2", "dólares", "vovó", "1908", "moro", "problema", "bebês", "morriam", "cozinha", "cenouras",
       "quilo", "descascadas", "litro", "hora", "meia", "triturava", "3", "gramas", "sal", "tempo", "prolongado",
       "compostos", "bactérias", "intestino", "pediatria", "atenção", "soro", "reidratação", "médico", "febre",
       "sangue", "desidratação", "médica", "amigo", "barraquinha", "vaso", "besteira", "nastácia"}
CAP = []
for i, (w, s, e) in enumerate(WD):
    w = FIX.get(i, w)
    disp = w.strip(",.;:")
    disp = disp[0].upper() + disp[1:]
    CAP.append((disp, s, e, disp.strip("?!").lower() in KEY))
T_END = WD[-1][2] + 1.3
NFR = int(math.ceil(T_END * FPS))
def wt(i): return WD[i][1]

# ------------------------------------------------------------------ fonte -> paths (Rubik ExtraBold 800)
FONT = TTFont(os.path.join(HERE, "Rubik-ExtraBold.ttf"))
GS, CMAP, UPM = FONT.getGlyphSet(), FONT.getBestCmap(), FONT["head"].unitsPerEm
_gc, _tc = {}, {}
def _glyph(ch):
    if ch not in _gc:
        n = CMAP.get(ord(ch), CMAP.get(ord("?")))
        p = SVGPathPen(GS); GS[n].draw(p)
        _gc[ch] = (p.getCommands(), GS[n].width)
    return _gc[ch]
def _tdata(s):
    if s not in _tc:
        x, parts = 0, []
        for ch in s:
            d, adv = _glyph(ch)
            if d: parts.append(f'<path transform="translate({x},0)" d="{d}"/>')
            x += adv
        _tc[s] = ("".join(parts), x)
    return _tc[s]
def tw(s, size): return _tdata(s)[1] * size / UPM
def T(s, x, y, size, fill="#FFFFFF", anchor="m", stroke=None, sw=0, op=1):
    """texto como path; y = linha de base."""
    d, wid = _tdata(s); k = size / UPM
    ox = {"m": -wid / 2, "l": 0, "r": -wid}[anchor]
    out = ""
    if stroke:
        out += f'<g transform="translate({x:.1f},{y:.1f}) scale({k:.5f},{-k:.5f}) translate({ox:.1f},0)" fill="{stroke}" stroke="{stroke}" stroke-width="{sw/k:.1f}" stroke-linejoin="round">{d}</g>'
    out += f'<g transform="translate({x:.1f},{y:.1f}) scale({k:.5f},{-k:.5f}) translate({ox:.1f},0)" fill="{fill}">{d}</g>'
    return f'<g opacity="{op:.3f}">{out}</g>' if op < 1 else out

# ------------------------------------------------------------------ easing / física
def cl(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def eo(x): x = cl(x); return 1 - (1 - x) ** 3
def eio(x): x = cl(x); return x * x * (3 - 2 * x)
def spring(dt, w=17.0, z=0.36):
    if dt <= 0: return 0.0
    wd = w * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * dt) * (math.cos(wd * dt) + z * w / wd * math.sin(wd * dt))
def pop(t, t0, w=17, z=0.36): return spring(t - t0, w, z)
def antic(t, t0, a=0.12, w=16, z=0.35):
    """antecipação (recua um pouco) e depois vai com overshoot: 0 -> 1."""
    dt = t - (t0 - a)
    if dt <= 0: return 0.0
    if dt < a: return -0.12 * math.sin(math.pi * dt / a)
    return spring(dt - a, w, z)
def fade(t, t0, t1, f=0.18): return cl((t - t0) / f) * cl((t1 - t) / f)
def osc(t, per, amp=1, ph=0): return amp * math.sin(2 * math.pi * (t / per + ph))
def lerp(a, b, x): return a + (b - a) * x
def G(c, x=0, y=0, s=1, r=0, op=1, sx=None):
    tr = f"translate({x:.1f},{y:.1f})"
    if r: tr += f" rotate({r:.2f})"
    if sx is not None: tr += f" scale({sx:.4f},{s:.4f})"
    elif s != 1: tr += f" scale({s:.4f})"
    o = f' opacity="{op:.3f}"' if op < 1 else ""
    return f'<g transform="{tr}"{o}>{c}</g>'

NAVY, OUT, ORANGE, YEL, RED, GREEN, WEEK = "#0A1C54", "#0A1C54", "#E4830E", "#FFC83B", "#E8263A", "#22AA64", "#F07918"
PURP, LBLUE = "#7B4DDB", "#2FA8E8"
random.seed(7)

# ------------------------------------------------------------------ elementos gráficos
def shadow(cx, cy, rx, ry=None, op=0.22):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry or rx*0.12}" fill="#06133F" opacity="{op}"/>'

def label(text, x, y, col, t, t0, t1=99, size=44, tcol="#FFFFFF", point=None, border="#FFFFFF"):
    if t < t0 or t > t1 + 0.25: return ""
    s = pop(t, t0) * (1 - eo((t - t1) / 0.25) if t > t1 else 1)
    op = 1 if t <= t1 else 1 - cl((t - t1) / 0.25)
    w = tw(text, size) + 58; h = size * 1.6; bob = osc(t, 2.2, 4, x / 900)
    ln = ""
    if point:
        ln = (f'<line x1="{x}" y1="{y+bob}" x2="{point[0]}" y2="{point[1]}" stroke="#FFFFFF" stroke-width="5" opacity="{op*cl((t-t0)/0.2):.2f}"/>'
              f'<circle cx="{point[0]}" cy="{point[1]}" r="10" fill="#FFFFFF" stroke="{col}" stroke-width="4" opacity="{op:.2f}"/>')
    pill = (f'<rect x="{-w/2+5}" y="{-h/2+8}" width="{w}" height="{h}" rx="{h/2}" fill="#06133F" opacity="0.25"/>'
            f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="{h/2}" fill="{col}" stroke="{border}" stroke-width="6"/>'
            + T(text, 0, size * 0.36, size, tcol))
    return ln + G(pill, x, y + bob, s, op=op)

def badge(text, x, y, t, t0, t1=99, size=76, rot=-4):
    if t < t0 or t > t1 + 0.25: return ""
    s = pop(t, t0, 15, 0.3) * (1 - eo((t - t1) / 0.25) if t > t1 else 1)
    w = tw(text, size) + 60; h = size * 1.35
    c = (f'<rect x="{-w/2+6}" y="{-h/2+10}" width="{w}" height="{h}" rx="22" fill="#06133F" opacity="0.3"/>'
         f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="22" fill="{YEL}" stroke="{NAVY}" stroke-width="8"/>'
         f'<rect x="{-w/2+14}" y="{-h/2+10}" width="{w-28}" height="12" rx="6" fill="#FFE9A6"/>' + T(text, 0, size * 0.36, size, NAVY))
    return G(c, x, y + osc(t, 1.8, 5), s, r=rot + osc(t, 2.6, 2))

def bigtxt(text, x, y, size, t, t0, col="#FFFFFF", t1=99):
    if t < t0 or t > t1 + 0.2: return ""
    s = pop(t, t0, 18, 0.33); op = 1 - cl((t - t1) / 0.2) if t > t1 else 1
    return G(T(text, 0, 0, size, col, stroke=NAVY, sw=16), x, y, s, op=op)

def sparkles(t, t0, cx, cy, n=8, rad=170, col=YEL, dur=0.8):
    dt = t - t0
    if dt < 0 or dt > dur: return ""
    o = ""
    for i in range(n):
        a = 2 * math.pi * i / n + 0.3
        r = rad * eo(dt / dur); sc = math.sin(math.pi * dt / dur) * 1.1
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        o += G(f'<path d="M0,-22 Q3,-3 22,0 Q3,3 0,22 Q-3,3 -22,0 Q-3,-3 0,-22Z" fill="{col}" stroke="#FFFFFF" stroke-width="2"/>', x, y, sc, r=dt * 200)
    return o

def xmark(cx, cy, s, op=1):
    return G(f'<path d="M-80,-80 L80,80 M80,-80 L-80,80" stroke="#FFFFFF" stroke-width="58" stroke-linecap="round"/>'
             f'<path d="M-80,-80 L80,80 M80,-80 L-80,80" stroke="{RED}" stroke-width="38" stroke-linecap="round"/>', cx, cy, s, op=op)

def check(cx, cy, s):
    return G(f'<circle r="70" fill="{GREEN}" stroke="#FFFFFF" stroke-width="8"/><path d="M-32,2 L-8,26 L36,-24" fill="none" stroke="#FFFFFF" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>', cx, cy, s)

# --- tigela de sopa (vista 3/4 de cima)
BUB = [(random.uniform(-200, 200), random.uniform(-40, 40), random.uniform(7, 17), random.random()) for _ in range(16)]
def bowl(t, cx, cy, s=1, steam=True):
    o = [shadow(0, 212, 250, 30)]
    o.append(f'<path d="M-272,0 Q-262,205 0,215 Q262,205 272,0 Z" fill="#F4F1E8" stroke="{OUT}" stroke-width="7"/>')
    o.append(f'<path d="M150,30 Q150,170 0,208 Q245,195 262,20 Z" fill="#D3DCEB"/>')
    o.append(f'<path d="M-236,80 Q-170,180 0,190 Q170,180 236,80" fill="none" stroke="#2A69DF" stroke-width="11" stroke-linecap="round"/>')
    o.append(f'<ellipse cx="-190" cy="92" rx="12" ry="44" fill="#FFFFFF" transform="rotate(-28 -190 92)"/>')
    o.append(f'<ellipse cx="0" cy="0" rx="278" ry="84" fill="#FFFFFF" stroke="{OUT}" stroke-width="7"/>')
    o.append(f'<ellipse cx="0" cy="4" rx="250" ry="68" fill="#DDE5F2"/>')
    o.append(f'<ellipse cx="0" cy="8" rx="238" ry="60" fill="url(#soupG)"/>')
    for (bx, by, br, ph) in BUB:
        yy = by * 0.75 + osc(t, 1.6 + ph, 3, ph); r = br * (0.85 + 0.15 * math.sin(t * 3 + ph * 9))
        if (bx / 230) ** 2 + (yy / 52) ** 2 < 0.85:
            o.append(f'<circle cx="{bx+osc(t,3+ph,4,ph):.1f}" cy="{yy+8:.1f}" r="{r:.1f}" fill="#FFB352" stroke="#C4520E" stroke-width="2.5"/>'
                     f'<circle cx="{bx-r*0.3:.1f}" cy="{yy+8-r*0.35:.1f}" r="{r*0.28:.1f}" fill="#FFF3D6"/>')
    o.append(f'<ellipse cx="-90" cy="-14" rx="70" ry="10" fill="#FFD9A0" opacity="0.5"/>')
    if steam:
        for k in range(3):
            ph = (t * 0.45 + k / 3) % 1
            x0 = -110 + 110 * k; y0 = -30 - ph * 300
            d = f"M{x0},{y0} q30,-40 0,-80 q-30,-40 0,-80"
            o.append(f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="{16-8*ph:.1f}" stroke-linecap="round" opacity="{0.5*math.sin(math.pi*ph):.2f}"/>')
    return G("".join(o), cx, cy, s)

# --- cenoura
def carrot(x, y, ang, s=1, peeled=False):
    body = "#F7922E" if peeled else "#D66A1C"
    o = [f'<path d="M-30,-14 Q-60,-60 -40,-78 M-30,-10 Q-80,-30 -88,-6 M-28,-4 Q-70,20 -64,44" stroke="#1E6B2A" stroke-width="18" fill="none" stroke-linecap="round"/>',
         f'<path d="M-30,-14 Q-60,-60 -40,-78 M-30,-10 Q-80,-30 -88,-6 M-28,-4 Q-70,20 -64,44" stroke="#46B450" stroke-width="9" fill="none" stroke-linecap="round"/>',
         f'<path d="M-20,-36 Q120,-30 250,-4 Q264,0 250,6 Q120,32 -20,38 Q-44,0 -20,-36Z" fill="{body}" stroke="#7A300A" stroke-width="6"/>',
         f'<path d="M0,-22 Q110,-20 220,-4" stroke="#FFC48A" stroke-width="8" fill="none" stroke-linecap="round" opacity="0.8"/>',
         f'<path d="M40,8 L70,12 M110,-6 L140,-3 M170,8 L195,6" stroke="#A64712" stroke-width="5" stroke-linecap="round"/>']
    if not peeled:
        o += [f'<ellipse cx="{a}" cy="{b}" rx="7" ry="4" fill="#6B3B1A" opacity="0.6"/>' for a, b in ((60, -10), (130, 14), (30, 18), (190, -6))]
    return G("".join(o), x, y, s, r=ang)

# --- relógio/timer
def clock(cx, cy, r, frac, t=0):
    frac = cl(frac, 0, 0.9999)
    a = 2 * math.pi * frac
    x2, y2 = r * 0.86 * math.sin(a), -r * 0.86 * math.cos(a)
    big = 1 if frac > 0.5 else 0
    o = [shadow(6, r + 14, r * 0.8, r * 0.12),
         f'<rect x="-18" y="{-r-30}" width="36" height="26" rx="6" fill="#C9D7EC" stroke="{OUT}" stroke-width="6"/>',
         f'<circle r="{r}" fill="#FFFFFF" stroke="{OUT}" stroke-width="9"/>']
    if frac > 0.001:
        o.append(f'<path d="M0,0 L0,{-r*0.86:.1f} A{r*0.86:.1f},{r*0.86:.1f} 0 {big} 1 {x2:.1f},{y2:.1f} Z" fill="{WEEK}" opacity="0.9"/>')
    for k in range(12):
        aa = k * math.pi / 6
        o.append(f'<line x1="{0.72*r*math.sin(aa):.1f}" y1="{-0.72*r*math.cos(aa):.1f}" x2="{0.86*r*math.sin(aa):.1f}" y2="{-0.86*r*math.cos(aa):.1f}" stroke="{NAVY}" stroke-width="5" stroke-linecap="round"/>')
    o.append(f'<line x1="0" y1="0" x2="{x2*0.95:.1f}" y2="{y2*0.95:.1f}" stroke="{RED}" stroke-width="9" stroke-linecap="round"/>')
    o.append(f'<circle r="11" fill="{NAVY}"/><ellipse cx="{-r*0.45}" cy="{-r*0.5}" rx="{r*0.12}" ry="{r*0.25}" fill="#E8F0FF" transform="rotate(-40 {-r*0.45} {-r*0.5})"/>')
    return G("".join(o), cx, cy)

# --- panela no fogão
PB = [(random.uniform(-190, 190), random.random()) for _ in range(12)]
def flames(t, cx, cy, n=7, w=420):
    o = ""
    for i in range(n):
        x = cx - w / 2 + w * i / (n - 1)
        h = 60 + 16 * math.sin(t * 13 + i * 1.7) + 8 * math.sin(t * 23 + i)
        o += (f'<path d="M{x-20},{cy} Q{x-22},{cy-h*0.5} {x},{cy-h} Q{x+22},{cy-h*0.5} {x+20},{cy} Z" fill="#3F8CFF" stroke="#1B4FB8" stroke-width="4"/>'
              f'<path d="M{x-9},{cy} Q{x-10},{cy-h*0.3} {x},{cy-h*0.6} Q{x+10},{cy-h*0.3} {x+9},{cy} Z" fill="#BFE3FF"/>')
    return o
def pot(t, cx, cy, s=1, fill="water", level=1.0, boil=1.0, slices=0):
    o = [f'<rect x="-300" y="200" width="600" height="40" rx="14" fill="#122C74" stroke="{OUT}" stroke-width="6"/>', flames(t, 0, 205, 8, 440)]
    o.append(f'<rect x="-292" y="-110" width="70" height="36" rx="18" fill="#2A3F78" stroke="{OUT}" stroke-width="6"/>'
             f'<rect x="222" y="-110" width="70" height="36" rx="18" fill="#2A3F78" stroke="{OUT}" stroke-width="6"/>')
    o.append(f'<path d="M-240,-150 L240,-150 L232,150 Q230,180 196,180 L-196,180 Q-230,180 -232,150 Z" fill="#A9BEDD" stroke="{OUT}" stroke-width="7"/>')
    o.append(f'<path d="M120,-146 L238,-146 L231,150 Q229,176 196,176 L110,176 Q150,40 120,-146Z" fill="#7F99C6"/>')
    o.append(f'<rect x="-190" y="-120" width="22" height="270" rx="11" fill="#E4EEFB" opacity="0.8"/>')
    o.append(f'<ellipse cx="0" cy="-150" rx="250" ry="44" fill="#C9D7EC" stroke="{OUT}" stroke-width="7"/>')
    o.append(f'<ellipse cx="0" cy="-148" rx="226" ry="34" fill="#2B3A5E"/>')
    if level > 0.02:
        col = {"water": "#6FB8F2", "soup": "#F07918"}[fill]
        sh = {"water": "#4A92D8", "soup": "#C4520E"}[fill]
        ry = 30 * level
        o.append(f'<ellipse cx="0" cy="{-148+34-ry:.1f}" rx="{226*min(1,0.75+0.25*level):.1f}" ry="{ry:.1f}" fill="{col}" stroke="{sh}" stroke-width="3"/>')
        cy0 = -148 + 34 - ry
        for i in range(slices):
            sx_ = -150 + 300 * i / max(1, slices - 1); sy_ = cy0 + osc(t, 1.3, 4, i * 0.3)
            o.append(f'<ellipse cx="{sx_:.0f}" cy="{sy_:.1f}" rx="22" ry="9" fill="#F7922E" stroke="#7A300A" stroke-width="3"/>')
        if boil > 0:
            for (bx, ph) in PB:
                p = (t * 1.8 + ph) % 1
                o.append(f'<circle cx="{bx*0.9:.0f}" cy="{cy0+osc(t,0.7,3,ph):.1f}" r="{(4+10*math.sin(math.pi*p))*boil:.1f}" fill="#FFFFFF" opacity="{0.6*boil:.2f}"/>')
            for k in range(3):
                ph = (t * 0.5 + k / 3) % 1; x0 = -120 + 120 * k; y0 = -180 - ph * 320
                o.append(f'<path d="M{x0},{y0} q30,-40 0,-80 q-30,-40 0,-80" fill="none" stroke="#FFFFFF" stroke-width="{16-8*ph:.1f}" stroke-linecap="round" opacity="{0.45*boil*math.sin(math.pi*ph):.2f}"/>')
    return G("".join(o), cx, cy, s)
def stream(t, x, y0, y1, w=28, col="#8FD0FF"):
    o = f'<rect x="{x-w/2}" y="{y0}" width="{w}" height="{y1-y0}" rx="{w/2}" fill="{col}" stroke="#2F7BD0" stroke-width="4"/>'
    o += f'<rect x="{x-w/6}" y="{y0}" width="{w/5}" height="{y1-y0}" fill="#FFFFFF" opacity="0.6"/>'
    for k in range(5):
        a = k * 1.26 + t * 9
        o += f'<circle cx="{x+30*math.cos(a):.1f}" cy="{y1-6-12*abs(math.sin(a)):.1f}" r="7" fill="{col}" stroke="#2F7BD0" stroke-width="3"/>'
    return o

# --- personagens/ícones
def grandma(t):
    hx = osc(t, 1.4, 3)
    return (f'<circle cx="{hx}" cy="-150" r="46" fill="#D9DEE8" stroke="{OUT}" stroke-width="6"/>'
            f'<circle cx="{hx}" cy="-20" r="120" fill="#D9DEE8" stroke="{OUT}" stroke-width="7"/>'
            f'<path d="M-96,-10 Q-100,110 0,118 Q100,110 96,-10 Q90,-70 0,-74 Q-90,-70 -96,-10Z" fill="#B8754A" stroke="#5A2E14" stroke-width="7"/>'
            f'<circle cx="-40" cy="10" r="30" fill="#FFFFFF" fill-opacity="0.5" stroke="{NAVY}" stroke-width="7"/><circle cx="40" cy="10" r="30" fill="#FFFFFF" fill-opacity="0.5" stroke="{NAVY}" stroke-width="7"/>'
            f'<line x1="-10" y1="10" x2="10" y2="10" stroke="{NAVY}" stroke-width="6"/>'
            f'<circle cx="-40" cy="12" r="8" fill="#140C0C"/><circle cx="40" cy="12" r="8" fill="#140C0C"/>'
            f'<ellipse cx="-62" cy="56" rx="18" ry="11" fill="#E8553A" opacity="0.8"/><ellipse cx="62" cy="56" rx="18" ry="11" fill="#E8553A" opacity="0.8"/>'
            f'<path d="M-22,74 Q0,92 22,74" fill="none" stroke="#5A2E14" stroke-width="6" stroke-linecap="round"/>')

def doctor(t):
    br = osc(t, 3, 2)
    return (f'<path d="M-170,250 Q-160,120 -60,100 L60,100 Q160,120 170,250 Z" fill="#F4F1E8" stroke="{OUT}" stroke-width="7"/>'
            f'<path d="M-60,100 L0,190 L60,100" fill="#7A8DB0" stroke="{OUT}" stroke-width="6"/><path d="M-14,120 L0,200 L14,120Z" fill="{RED}" stroke="{OUT}" stroke-width="4"/>'
            f'<rect x="-38" y="50" width="76" height="70" fill="#E8B48A" stroke="#7A3E1A" stroke-width="6"/>'
            f'<ellipse cx="0" cy="{-20+br}" rx="105" ry="118" fill="#EDBE92" stroke="#7A3E1A" stroke-width="7"/>'
            f'<path d="M-104,-40 Q-100,-140 0,-142 Q90,-140 106,-50 Q60,-110 -20,-96 Q-70,-90 -104,-40Z" fill="#6B4A2E" stroke="#3E2614" stroke-width="6"/>'
            f'<circle cx="0" cy="-92" r="30" fill="#D8E2F2" stroke="{OUT}" stroke-width="6"/><circle cx="0" cy="-92" r="12" fill="#8FA6CC"/>'
            f'<circle cx="-40" cy="-10" r="26" fill="none" stroke="{NAVY}" stroke-width="6"/><circle cx="40" cy="-10" r="26" fill="none" stroke="{NAVY}" stroke-width="6"/>'
            f'<circle cx="-40" cy="-8" r="7" fill="#140C0C"/><circle cx="40" cy="-8" r="7" fill="#140C0C"/>'
            f'<path d="M-70,46 Q-40,20 0,34 Q40,20 70,46 Q40,40 20,52 Q0,44 -20,52 Q-40,40 -70,46Z" fill="#4A2E18" stroke="#2A1608" stroke-width="4"/>'
            f'<path d="M-8,10 Q-12,28 0,30" fill="none" stroke="#7A3E1A" stroke-width="5" stroke-linecap="round"/>')

def crib(x, y, s, t, ph):
    bars = "".join(f'<rect x="{-150+i*30}" y="-120" width="10" height="150" rx="5" fill="#DCE6F5" stroke="{OUT}" stroke-width="3"/>' for i in range(11))
    bump = 4 * math.sin(t * 2.2 + ph)
    return G(f'<ellipse cx="0" cy="70" rx="190" ry="18" fill="#06133F" opacity="0.3"/>'
             f'<rect x="-175" y="-140" width="22" height="210" rx="10" fill="#DCE6F5" stroke="{OUT}" stroke-width="5"/>'
             f'<rect x="153" y="-140" width="22" height="210" rx="10" fill="#DCE6F5" stroke="{OUT}" stroke-width="5"/>'
             f'<path d="M-150,0 Q-60,{-50+bump:.1f} 0,-30 Q60,{-46-bump:.1f} 150,0 L150,30 L-150,30Z" fill="#9FC3F0" stroke="{OUT}" stroke-width="4"/>'
             + bars + f'<rect x="-160" y="20" width="320" height="22" rx="8" fill="#DCE6F5" stroke="{OUT}" stroke-width="5"/>'
             f'<rect x="-160" y="-136" width="320" height="18" rx="8" fill="#DCE6F5" stroke="{OUT}" stroke-width="5"/>', x, y, s)

def lamp(x, y, t, ph):
    a = 7 * math.sin(t * 1.9 + ph)
    return G(f'<line x1="0" y1="-400" x2="0" y2="0" stroke="#0A1C54" stroke-width="5"/>'
             f'<path d="M-50,40 L50,40 L26,0 L-26,0Z" fill="#E0B24A" stroke="{OUT}" stroke-width="5"/>'
             f'<path d="M-50,40 L-220,560 L220,560 L50,40Z" fill="#FFE6A0" opacity="0.10"/>'
             f'<circle cx="0" cy="46" r="14" fill="#FFF3C4"/>', x, y, r=a)

def bulb(t, t0):
    s = pop(t, t0, 15, 0.3)
    rays = "".join(G(f'<rect x="-8" y="-210" width="16" height="50" rx="8" fill="{YEL}"/>', 0, 0, r=i * 30 + t * 25) for i in range(12))
    glow = 0.35 + 0.15 * math.sin(t * 6)
    return G(f'<circle r="190" fill="{YEL}" opacity="{glow:.2f}"/>' + rays +
             f'<path d="M-90,-10 Q-110,-150 0,-150 Q110,-150 90,-10 Q60,30 50,80 L-50,80 Q-60,30 -90,-10Z" fill="#FFF1A8" stroke="{OUT}" stroke-width="8"/>'
             f'<path d="M-24,80 L-24,20 Q0,-30 24,20 L24,80" fill="none" stroke="#E4830E" stroke-width="7"/>'
             f'<rect x="-52" y="80" width="104" height="60" rx="12" fill="#A9BEDD" stroke="{OUT}" stroke-width="7"/>'
             f'<path d="M-52,100 L52,100 M-52,120 L52,120" stroke="{OUT}" stroke-width="5"/>'
             f'<ellipse cx="-45" cy="-80" rx="16" ry="36" fill="#FFFFFF" transform="rotate(25 -45 -80)"/>', 540, 620 + osc(t, 2, 8), s)

def blender(t, shake, lvl, swirl):
    jx = shake * 6 * math.sin(t * 70)
    o = [shadow(0, 250, 200, 26),
         f'<path d="M-170,120 L170,120 L190,240 L-190,240Z" fill="#1E3A8A" stroke="{OUT}" stroke-width="7"/>',
         f'<circle cx="-60" cy="185" r="18" fill="{RED}" stroke="{OUT}" stroke-width="5"/><circle cx="0" cy="185" r="18" fill="{YEL}" stroke="{OUT}" stroke-width="5"/><circle cx="60" cy="185" r="18" fill="{GREEN}" stroke="{OUT}" stroke-width="5"/>']
    jar = (f'<path d="M-150,-300 L150,-300 L115,120 L-115,120Z" fill="#CFE9FF" fill-opacity="0.55" stroke="{OUT}" stroke-width="7"/>')
    if lvl > 0:
        top = 120 - 400 * lvl
        wl = 115 + (150 - 115) * (120 - top) / 420
        cont = f'<path d="M{-wl:.0f},{top:.0f} L{wl:.0f},{top:.0f} L115,120 L-115,120Z" fill="#F07918"/>'
        for k in range(4):
            a = swirl * 6 + k * 1.57
            cont += f'<path d="M{80*math.cos(a):.0f},{(top+120)/2+30*math.sin(a):.0f} Q0,{(top+120)/2:.0f} {-80*math.cos(a):.0f},{(top+120)/2-30*math.sin(a):.0f}" stroke="#FFB352" stroke-width="10" fill="none" stroke-linecap="round"/>'
        jar += cont
    jar += (f'<path d="M-150,-300 L150,-300 L115,120 L-115,120Z" fill="none" stroke="{OUT}" stroke-width="7"/>'
            f'<rect x="-120" y="-280" width="20" height="360" rx="10" fill="#FFFFFF" opacity="0.6" transform="rotate(-5)"/>'
            f'<rect x="-165" y="-340" width="330" height="46" rx="16" fill="{RED}" stroke="{OUT}" stroke-width="7"/>')
    o.append(G(jar, jx, 0))
    return "".join(o)

def shaker(t, x, y, ang, grains):
    o = (f'<rect x="-55" y="-60" width="110" height="170" rx="30" fill="#EAF3FF" stroke="{OUT}" stroke-width="7"/>'
         f'<rect x="-40" y="-20" width="80" height="110" rx="20" fill="#FFFFFF"/>'
         f'<path d="M-55,-60 Q-55,-120 0,-122 Q55,-120 55,-60Z" fill="#B9C8DE" stroke="{OUT}" stroke-width="7"/>'
         + "".join(f'<circle cx="{dx}" cy="-95" r="5" fill="{NAVY}"/>' for dx in (-20, 0, 20)) +
         T("SAL", 0, 50, 40, NAVY))
    g = ""
    if grains:
        for k in range(14):
            p = (t * 2.2 + k / 14) % 1
            g += f'<rect x="{x+math.sin(k*7)*30+(-150*p)*math.sin(math.radians(ang)):.0f}" y="{y-130+260*p:.0f}" width="7" height="7" fill="#FFFFFF" stroke="#9FB4D6" stroke-width="1.5"/>'
    return g + G(o, x, y, r=ang)

# --- dentro do corpo
FIB = [(i, random.uniform(-1, 1), random.uniform(-1, 1)) for i in range(26)]
def bead(x, y, r, col="#F7922E"):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" stroke="#8A3A0A" stroke-width="4"/><circle cx="{x-r*0.3:.1f}" cy="{y-r*0.35:.1f}" r="{r*0.3:.1f}" fill="#FFE2B8"/>'
def fiber(t, brk):
    o = ""
    for i, rx, ry in FIB:
        u = i / 25
        x = 80 + 920 * u; y = 720 + 170 * math.sin(u * 7 + t * 2.0)
        grp = i // 3
        dx = brk * (rx * 140 + (grp - 4) * 30); dy = brk * (ry * 220 + math.sin(grp * 2) * 90)
        o += bead(x + dx + brk * osc(t, 1.7, 10, i * 0.1), y + dy, 26)
    return o
def bact(x, y, r, ang, t, ph=0):
    cil = "".join(f'<line x1="{0.95*r*math.cos(a)*1.2:.0f}" y1="{0.95*r*math.sin(a):.0f}" x2="{1.25*r*math.cos(a+0.15*math.sin(t*12+a*3))*1.2:.0f}" y2="{1.25*r*math.sin(a+0.15*math.sin(t*12+a*3)):.0f}" stroke="#1E6B2A" stroke-width="5" stroke-linecap="round"/>'
                  for a in [k * math.pi / 7 for k in range(14)])
    body = (cil + f'<ellipse rx="{r*1.2}" ry="{r}" fill="#5BC236" stroke="#1E6B2A" stroke-width="6"/>'
            f'<ellipse cx="{-r*0.4}" cy="{-r*0.5}" rx="{r*0.35}" ry="{r*0.18}" fill="#B8F09A"/>'
            f'<circle cx="{r*0.6}" cy="{r*0.35}" r="{r*0.12}" fill="#3E9A26"/><circle cx="{-r*0.7}" cy="{r*0.3}" r="{r*0.1}" fill="#3E9A26"/>'
            f'<ellipse cx="{-r*0.32}" cy="0" rx="{r*0.2}" ry="{r*0.24}" fill="#FFFFFF" stroke="#1E6B2A" stroke-width="3"/><ellipse cx="{r*0.32}" cy="0" rx="{r*0.2}" ry="{r*0.24}" fill="#FFFFFF" stroke="#1E6B2A" stroke-width="3"/>'
            f'<circle cx="{-r*0.28}" cy="{r*0.05}" r="{r*0.1}" fill="#140C0C"/><circle cx="{r*0.36}" cy="{r*0.05}" r="{r*0.1}" fill="#140C0C"/>'
            f'<path d="M{-r*0.55},{-r*0.35} L{-r*0.12},{-r*0.2} M{r*0.55},{-r*0.35} L{r*0.12},{-r*0.2}" stroke="#1E6B2A" stroke-width="6" stroke-linecap="round"/>'
            f'<path d="M{-r*0.25},{r*0.5} Q0,{r*0.35} {r*0.25},{r*0.5}" stroke="#1E6B2A" stroke-width="5" fill="none" stroke-linecap="round"/>')
    return G(body, x, y, r=ang)
def villi(t):
    o = f'<rect x="-20" y="1180" width="1120" height="760" fill="#C2185B"/>'
    for i in range(14):
        x = -30 + i * 82; sw = 8 * math.sin(t * 2 + i * 0.7)
        o += (f'<path d="M{x-34},1200 L{x-30+sw*0.3:.1f},1000 Q{x+sw:.1f},950 {x+30+sw*0.3:.1f},1000 L{x+34},1200Z" fill="#F06292" stroke="#880E4F" stroke-width="6"/>'
              f'<path d="M{x-14+sw*0.2:.1f},1150 L{x-12+sw*0.5:.1f},1010" stroke="#F8BBD0" stroke-width="9" stroke-linecap="round"/>')
    return o

# --- atenção / ícones de alerta
def warn(t, cx, cy, s):
    return G(f'<path d="M0,-170 L170,130 L-170,130Z" fill="{YEL}" stroke="{NAVY}" stroke-width="16" stroke-linejoin="round"/>'
             f'<path d="M0,-130 L135,108 L-135,108Z" fill="none" stroke="#FFFFFF" stroke-width="6" stroke-linejoin="round" opacity="0.6"/>'
             f'<rect x="-18" y="-70" width="36" height="120" rx="18" fill="{NAVY}"/><circle cx="0" cy="88" r="20" fill="{NAVY}"/>', cx, cy, s)
def soro(cx, cy, s, r=0):
    return G(f'<path d="M-120,-170 L120,-170 L130,170 L-130,170Z" fill="#1E88E5" stroke="{NAVY}" stroke-width="8" stroke-linejoin="round"/>'
             f'<path d="M-120,-170 L120,-170 L122,-130 L-122,-130Z" fill="#90CAF9" stroke="{NAVY}" stroke-width="6"/>'
             f'<rect x="-100" y="-90" width="200" height="120" rx="16" fill="#FFFFFF"/>' + T("SORO", 0, -36, 52, "#1E88E5") + T("ORAL", 0, 16, 46, NAVY) +
             f'<path d="M-40,90 L40,90 M0,50 L0,130" stroke="#FFFFFF" stroke-width="22" stroke-linecap="round"/>'
             f'<rect x="-104" y="-150" width="14" height="300" rx="7" fill="#FFFFFF" opacity="0.4"/>', cx, cy, s, r=r)
def medic(cx, cy, s):
    return G(f'<rect x="-150" y="-100" width="300" height="200" rx="30" fill="#FFFFFF" stroke="{NAVY}" stroke-width="8"/>'
             f'<path d="M-50,-100 L-50,-140 Q-50,-150 -40,-150 L40,-150 Q50,-150 50,-140 L50,-100" fill="none" stroke="{NAVY}" stroke-width="10"/>'
             f'<path d="M-60,0 L60,0 M0,-60 L0,60" stroke="{RED}" stroke-width="40" stroke-linecap="round"/>', cx, cy, s)
def card(icon, text, cx, cy, s, col):
    w = 440
    return G(f'<rect x="{-w/2+6}" y="-150" width="{w}" height="290" rx="34" fill="#06133F" opacity="0.25"/>'
             f'<rect x="{-w/2}" y="-160" width="{w}" height="290" rx="34" fill="#FFFFFF" stroke="{col}" stroke-width="10"/>'
             + icon + f'<rect x="{-w/2+20}" y="56" width="{w-40}" height="58" rx="29" fill="{col}"/>' + T(text, 0, 99, min(40, 40 * 380 / max(1, tw(text, 40)))), cx, cy, s)
def ic_baby(t):
    return (f'<circle cx="0" cy="-60" r="80" fill="#F2C29A" stroke="#7A3E1A" stroke-width="6"/>'
            f'<path d="M-10,-140 Q10,-160 20,-136" fill="none" stroke="#7A3E1A" stroke-width="6" stroke-linecap="round"/>'
            f'<circle cx="-28" cy="-70" r="8" fill="#140C0C"/><circle cx="28" cy="-70" r="8" fill="#140C0C"/>'
            f'<ellipse cx="-46" cy="-40" rx="14" ry="9" fill="#E8553A" opacity="0.7"/><ellipse cx="46" cy="-40" rx="14" ry="9" fill="#E8553A" opacity="0.7"/>'
            f'<ellipse cx="0" cy="-26" rx="26" ry="16" fill="{LBLUE}" stroke="{NAVY}" stroke-width="5"/><circle cx="0" cy="-26" r="7" fill="#FFFFFF"/>')
def ic_thermo(t):
    h = 60 + 40 * (0.5 + 0.5 * math.sin(t * 4))
    return (f'<rect x="-22" y="-145" width="44" height="160" rx="22" fill="#FFFFFF" stroke="{NAVY}" stroke-width="6"/>'
            f'<rect x="-10" y="{-h+10:.0f}" width="20" height="{h:.0f}" fill="{RED}"/><circle cx="0" cy="20" r="34" fill="{RED}" stroke="{NAVY}" stroke-width="6"/>'
            + T("39°", 85, -60, 50, RED))
def ic_drop(t):
    return (f'<path d="M0,-150 Q70,-50 60,-10 Q50,40 0,40 Q-50,40 -60,-10 Q-70,-50 0,-150Z" fill="{RED}" stroke="#7A0C14" stroke-width="7"/>'
            f'<ellipse cx="-24" cy="-30" rx="10" ry="22" fill="#FFB3BB"/>')
def ic_desid(t):
    return (f'<path d="M0,-150 Q70,-50 60,-10 Q50,40 0,40 Q-50,40 -60,-10 Q-70,-50 0,-150Z" fill="#BFE3FF" stroke="{NAVY}" stroke-width="7"/>'
            f'<path d="M0,-150 L-10,-90 L14,-60 L-6,-20" fill="none" stroke="{NAVY}" stroke-width="6" stroke-linejoin="round"/>'
            f'<path d="M-30,10 Q0,-8 30,10" fill="none" stroke="{NAVY}" stroke-width="6"/>'
            f'<circle cx="-22" cy="-30" r="6" fill="{NAVY}"/><circle cx="22" cy="-30" r="6" fill="{NAVY}"/>')

# --- compartilhar (cenas engraçadas)
def phone(t, cx, cy, s):
    return G(f'<rect x="-170" y="-330" width="340" height="660" rx="50" fill="{NAVY}" stroke="#FFFFFF" stroke-width="8"/>'
             f'<rect x="-145" y="-280" width="290" height="560" rx="26" fill="#2A69DF"/>'
             f'<rect x="-40" y="-310" width="80" height="14" rx="7" fill="#1E3A8A"/>'
             + G(bowl(t, 0, 0, 0.42, steam=False), 0, -60) +
             f'<rect x="-120" y="120" width="240" height="70" rx="35" fill="{GREEN}"/>' + T("ENVIAR", 0, 168, 38), cx, cy, s)
def plane(x, y, s, r):
    return G(f'<path d="M-90,0 L110,-70 L30,80 L10,20Z" fill="#FFFFFF" stroke="{NAVY}" stroke-width="7" stroke-linejoin="round"/>'
             f'<path d="M10,20 L110,-70 L-10,40Z" fill="#CFE0F7" stroke="{NAVY}" stroke-width="5" stroke-linejoin="round"/>', x, y, s, r=r)
def friend_head(t, sick=False, s=1):
    eyes = ""
    for ex in (-34, 34):
        if sick:
            eyes += G(f'<path d="M0,0 m-14,0 a14,14 0 1,1 28,0 a10,10 0 1,1 -20,0 a6,6 0 1,1 12,0" fill="none" stroke="#140C0C" stroke-width="4"/>', ex, -4, r=t * 300 * (1 if ex > 0 else -1))
        else:
            eyes += f'<ellipse cx="{ex}" cy="-4" rx="9" ry="12" fill="#140C0C"/><circle cx="{ex+3}" cy="-9" r="3.5" fill="#FFF"/>'
    face = "#8FBF6A" if sick else "#8D5524"
    mouth = (f'<path d="M-24,46 Q-12,36 0,46 Q12,56 24,46" fill="none" stroke="#3A2010" stroke-width="5" stroke-linecap="round"/>' if sick
             else f'<path d="M-26,36 Q0,62 26,36 Z" fill="#5A1E10" stroke="#3A2010" stroke-width="4"/>')
    return G(f'<ellipse cx="0" cy="0" rx="92" ry="98" fill="{face}" stroke="#3A2010" stroke-width="7"/>'
             f'<ellipse cx="-30" cy="-40" rx="26" ry="10" fill="#FFFFFF" opacity="0.25"/>'
             f'<path d="M-96,-24 Q-96,-110 0,-112 Q96,-110 96,-24 Z" fill="#7B4DDB" stroke="#3E2280" stroke-width="7"/>'
             f'<path d="M40,-40 Q150,-40 160,-20 Q120,-10 60,-24Z" fill="#7B4DDB" stroke="#3E2280" stroke-width="6"/>'
             + eyes + f'<ellipse cx="-56" cy="26" rx="14" ry="9" fill="#E8553A" opacity="0.6"/><ellipse cx="56" cy="26" rx="14" ry="9" fill="#E8553A" opacity="0.6"/>' + mouth, 0, 0, s)
def stall(t):
    stripes = "".join(f'<path d="M{-330+i*60},-260 L{-270+i*60},-260 L{-262+i*60},-170 Q{-292+i*60},-140 {-322+i*60},-170Z" fill="{RED if i%2==0 else "#FFFFFF"}" stroke="{OUT}" stroke-width="5"/>' for i in range(11))
    hd = (f'<rect x="-150" y="-30" width="300" height="70" rx="35" fill="#F4D58D" stroke="#8A5A22" stroke-width="6"/>'
          f'<rect x="-170" y="-10" width="340" height="34" rx="17" fill="#B5462A" stroke="#5A1E10" stroke-width="6"/>'
          f'<path d="M-140,2 Q-110,-14 -80,2 Q-50,18 -20,2 Q10,-14 40,2 Q70,18 100,2 Q130,-14 150,2" fill="none" stroke="{YEL}" stroke-width="8" stroke-linecap="round"/>')
    stink = "".join(f'<path d="M{x0},{-80-20*((t*0.8+k*0.3)%1)*4} q18,-25 0,-50 q-18,-25 0,-50" fill="none" stroke="#8BC34A" stroke-width="10" stroke-linecap="round" opacity="{0.7*math.sin(math.pi*((t*0.8+k*0.3)%1)):.2f}"/>' for k, x0 in enumerate((-80, 0, 80)))
    return (f'<rect x="-310" y="-170" width="20" height="420" fill="#8FA6CC" stroke="{OUT}" stroke-width="5"/><rect x="290" y="-170" width="20" height="420" fill="#8FA6CC" stroke="{OUT}" stroke-width="5"/>'
            + stripes + f'<rect x="-340" y="40" width="680" height="230" rx="18" fill="#1E3A8A" stroke="{OUT}" stroke-width="7"/>'
            + T("PASTEL", 0, 180, 70, YEL, stroke=NAVY, sw=10) + G(hd, 0, -10 + osc(t, 1.2, 3), 1.1) + stink)
def fly(t, cx, cy, rad, ph):
    a = t * 7 + ph; x = cx + rad * math.cos(a) * 1.3; y = cy + rad * 0.6 * math.sin(a * 1.7)
    wing = 0.6 + 0.4 * math.sin(t * 80 + ph)
    return G(f'<ellipse cx="-8" cy="-14" rx="{14*wing:.1f}" ry="9" fill="#E3F2FD" opacity="0.8" stroke="{NAVY}" stroke-width="2"/>'
             f'<ellipse cx="8" cy="-14" rx="{14*wing:.1f}" ry="9" fill="#E3F2FD" opacity="0.8" stroke="{NAVY}" stroke-width="2"/>'
             f'<circle r="12" fill="#140C0C"/><circle cx="6" cy="-4" r="4" fill="{RED}"/>', x, y)
def toilet(t):
    return (f'<rect x="-160" y="-420" width="320" height="200" rx="30" fill="#F4F1E8" stroke="{OUT}" stroke-width="8"/>'
            f'<rect x="-120" y="-400" width="40" height="160" rx="20" fill="#FFFFFF" opacity="0.7"/>'
            f'<rect x="90" y="-380" width="40" height="18" rx="9" fill="#B9C8DE" stroke="{OUT}" stroke-width="4"/>'
            f'<path d="M-200,-150 Q-200,120 0,150 Q200,120 200,-150Z" fill="#F4F1E8" stroke="{OUT}" stroke-width="8"/>'
            f'<path d="M80,-140 Q120,60 0,140 Q190,110 196,-140Z" fill="#D3DCEB"/>'
            f'<path d="M-90,140 L-70,260 L70,260 L90,140Z" fill="#E6ECF5" stroke="{OUT}" stroke-width="8"/>'
            f'<ellipse cx="0" cy="-160" rx="225" ry="70" fill="#FFFFFF" stroke="{OUT}" stroke-width="8"/>'
            f'<ellipse cx="0" cy="-158" rx="170" ry="46" fill="#7FC4FA" stroke="#2F7BD0" stroke-width="4"/>')

# --- confete
CONF = [(random.uniform(-1, 1), random.uniform(0.7, 1.2), random.choice([YEL, RED, GREEN, "#FFFFFF", WEEK, LBLUE]), random.uniform(0, 6.28), random.choice([0, 1])) for _ in range(70)]
def confetti(t, t0):
    dt = t - t0
    if dt < 0: return ""
    o = ""
    for i, (vx, vy, col, ph, side) in enumerate(CONF):
        x0 = 80 if side == 0 else 1000
        dirx = 1 if side == 0 else -1
        vX = dirx * (260 + 380 * abs(vx)); vY = -1500 * vy
        drag = 1.6
        x = x0 + vX * (1 - math.exp(-drag * dt)) / drag + 30 * math.sin(dt * 5 + ph)
        y = 1500 + vY * (1 - math.exp(-drag * dt)) / drag + 600 * dt * dt * 0.5 * 1.4
        if y > 2000: continue
        flip = abs(math.cos(dt * 9 + ph))
        o += G(f'<rect x="-11" y="-6" width="22" height="12" rx="3" fill="{col}"/>', x, y, 1, r=dt * 300 + ph * 50, sx=flip + 0.1)
    return o

# ------------------------------------------------------------------ boca: envelope real da voz (sílabas)
def load_voice():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", VOZ, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()
VOICE = load_voice()
def _env():
    hop = SR // FPS; n = NFR; e = np.zeros(n)
    for f in range(n):
        c = int(f * hop + hop / 2); a = VOICE[max(0, c - 700):c + 700]
        e[f] = np.sqrt(np.mean(a * a)) if len(a) else 0
    ref = np.percentile(e[e > 0.005], 92) if np.any(e > 0.005) else 1
    return np.clip(e / ref, 0, 1.3)
ENV = _env()
SPEECH = [(s, e) for _, s, e in WD]
def talking(t):
    for s, e in SPEECH:
        if s - 0.03 <= t <= e + 0.03: return True
    return False
def mouth(f):
    t = f / FPS
    if not talking(t):
        for i in range(len(SPEECH) - 1):
            if SPEECH[i][1] < t < SPEECH[i + 1][0] and SPEECH[i + 1][0] - SPEECH[i][1] < 0.16: return 0.0
        return None
    v = ENV[f]
    return float(cl((v - 0.10) / 0.75)) ** 0.8

# ------------------------------------------------------------------ Tia na CTA
def ease_pose(t, keys):
    """keys: [(tempo, {param: val})] — interpola com spring (overshoot) entre poses."""
    cur = dict(keys[0][1])
    for i in range(1, len(keys)):
        tk, pk = keys[i]
        if t < tk - 0.12: break
        prev = keys[i - 1][1]
        a = antic(t, tk, 0.10, 15, 0.38)
        for k in pk: cur[k] = lerp(prev.get(k, cur.get(k, 0)), pk[k], a)
        cur = {**prev, **{k: cur[k] for k in pk}} if False else {**cur}
    return cur
def tia_cta(t, f):
    t0 = wt(170); k = 1.15
    ab = mouth(f)
    # pausas de pose
    base = dict(ombro_e=8, cotovelo_e=-10, ombro_d=8, cotovelo_d=-10, perna_e=3, perna_d=3)
    keys = [(0, base),
            (wt(170), dict(ombro_e=10, cotovelo_e=-20, ombro_d=38, cotovelo_d=95)),        # "Cansada" - mão levantada falando
            (wt(173), dict(ombro_d=48, cotovelo_d=110, ombro_e=14, cotovelo_e=-30)),       # "besteira"
            (wt(175), dict(ombro_e=40, cotovelo_e=85, ombro_d=40, cotovelo_d=85)),         # "Instagram?" - ombros pra cima (dã?)
            (wt(176) - 0.05, dict(ombro_e=4, cotovelo_e=-25, ombro_d=4, cotovelo_d=-25)),  # antecipação
            (wt(176) + 0.20, dict(ombro_e=92, cotovelo_e=95, ombro_d=92, cotovelo_d=95))]  # duplo bíceps
    p = dict(base)
    for i in range(1, len(keys)):
        tk, pk = keys[i]
        prev = dict(p)
        a = spring(t - tk, 15, 0.42) if t > tk else 0
        for kk, vv in pk.items(): p[kk] = lerp(prev[kk], vv, a)
    # gesto no ritmo das palavras (mão que fala)
    beat = 0
    for (w, s, e, _) in CAP[170:]:
        if s <= t < e + 0.25: beat = math.sin(math.pi * cl((t - s) / max(0.15, e - s)))
    if t < wt(175):
        p["cotovelo_d"] += 14 * beat; p["ombro_d"] += 5 * beat
    elif t > wt(176) + 0.5:
        p["cotovelo_e"] += 12 * beat; p["cotovelo_d"] += 12 * beat   # bíceps pulsando no ritmo
    # corpo: respiração, peso, squash na antecipação
    breath = 1 + 0.012 * math.sin(2 * math.pi * t / 3.1)
    sq = 1.0
    if wt(176) - 0.25 < t < wt(176) + 0.9:
        sq = 1 - 0.045 * math.sin(math.pi * cl((t - (wt(176) - 0.25)) / 0.3)) + 0.04 * (spring(t - wt(176) - 0.05, 18, 0.3) - spring(t - wt(176) - 0.05, 18, 0.3) ** 2) * 2
    sway = osc(t, 2.6, 7); rot = osc(t, 2.6, 1.2) + 1.6 * beat * (1 if t < wt(176) else 0.5)
    blink = any(abs(t - b) < 0.05 for b in (64.9, 66.5, 68.7))
    expr = "satisfeita" if blink else ("falando" if ab is not None else "feliz")
    if ab is None and expr == "falando": expr = "feliz"
    svg = tia_svg("frente", p, expr, abertura=ab)
    inner = svg.split(">", 1)[1].rsplit("</svg>", 1)[0]
    ent = spring(t - t0, 14, 0.42)
    x0 = 540 - 200 * k + sway; y0 = 1330 - 850 * k + (1 - ent) * 500
    fx, fy = 540 + sway, 1330
    return (f'<g transform="translate({fx:.1f},{fy}) rotate({rot:.2f}) scale(1,{breath*sq:.4f}) translate({-fx:.1f},{-fy})">'
            f'<g transform="translate({x0:.1f},{y0:.1f}) scale({k})">{inner}</g></g>')

# ------------------------------------------------------------------ cenas
def S_hook(t):
    lt = t
    o = [bowl(t, 540, 760 + osc(t, 2.4, 6), 1.35 - 0.12 * eo(lt / 3.4))]
    # título do gancho
    for j, (w, t0, col) in enumerate((("A SOPA QUE", 0.0, "#FFFFFF"), ("FREIA A", 0.66, "#FFFFFF"), ("DIARREIA", 1.10, YEL))):
        o.append(bigtxt(w, 540, 300 + j * 118, 110 if j < 2 else 132, t, t0, col))
    # etiqueta de preço balançando
    if t >= wt(9):
        dt = t - wt(9); ang = 28 * math.exp(-2.6 * dt) * math.cos(8 * dt) + osc(t, 2.4, 3)
        tag = (f'<line x1="0" y1="-70" x2="0" y2="0" stroke="{NAVY}" stroke-width="5"/>'
               f'<path d="M-130,10 L130,10 L130,190 L-130,190 L-130,10Z" fill="#FFF6D8" stroke="{NAVY}" stroke-width="8" stroke-linejoin="round"/>'
               f'<circle cx="0" cy="40" r="12" fill="{NAVY}"/>' + T("MENOS DE", 0, 100, 38, NAVY) + T("US$ 2", 0, 168, 72, GREEN))
        o.append(G(G(tag, 0, 0, pop(t, wt(9))), 830, 960, r=ang))
    return "".join(o)

def S_vovo(t):
    lt = t - 3.56
    card_ = (f'<rect x="-230" y="-290" width="460" height="560" rx="18" fill="#FFFFFF" stroke="{NAVY}" stroke-width="8"/>'
             f'<rect x="-200" y="-260" width="400" height="400" fill="#BFD7FA"/>' + G(grandma(t), 0, -40, 1.0) + T("VOVÓ", 0, 228, 80, NAVY))
    o = [G(card_, 540, 760 + osc(t, 2, 6), pop(t, 3.56) * 1.0, r=-6 + osc(t, 3, 2))]
    if t >= wt(17):
        s = 2.2 - 1.2 * spring(t - wt(17), 20, 0.4)
        o.append(xmark(540, 740, 1.7 * s, op=cl((t - wt(17)) / 0.06)))
    o.append(label("NÃO FOI ELA!", 540, 300, RED, t, wt(12), size=56))
    return "".join(o)

def S_1908(t):
    lt = t - 5.80
    yr = int(round(lerp(2026, 1908, eio((t - 5.80) / 1.05))))
    o = []
    sep = cl((t - 5.8) / 0.8)
    if t < 7.46:
        o.append(bigtxt(str(yr), 540, 760, 300, t, 5.80, YEL))
        if int(t * 6) % 2 == 0 and t < 6.9: o.append(T("◀◀", 540, 470, 110, "#FFFFFF", stroke=NAVY, sw=12) if False else G(f'<path d="M-70,0 L0,-50 L0,50Z M0,0 L70,-50 L70,50Z" fill="#FFFFFF" stroke="{NAVY}" stroke-width="8" stroke-linejoin="round"/>', 540, 430))
    else:
        a = spring(t - 7.46, 15, 0.42)
        o.append(G(T("1908", 0, 0, 120, YEL, stroke=NAVY, sw=14), 540, lerp(760, 330, a), lerp(2.5, 1, a)))
        fr = (f'<ellipse rx="270" ry="320" fill="#C9A15A" stroke="{NAVY}" stroke-width="9"/>'
              f'<ellipse rx="236" ry="286" fill="#F1E3C2" stroke="#8A6A2A" stroke-width="6"/>'
              f'<clipPath id="pc"><ellipse rx="236" ry="286"/></clipPath><g clip-path="url(#pc)">' + G(doctor(t), 0, 40, 1.0) + '</g>')
        o.append(G(fr, 540, 820 + osc(t, 2.2, 6), a))
        o.append(label("PEDIATRA", 540, 1200, LBLUE, t, wt(21)))
        o.append(label("DR. ERNST MORO", 540, 1200, NAVY, t, wt(22), 99, 44) if False else "")
        if t >= wt(26):
            o.append(label("PROBLEMA!", 830, 560, RED, t, wt(26), size=46))
    tint = f'<rect width="1080" height="1920" fill="#C89B5A" opacity="{0.22*sep:.2f}"/>'
    return "".join(o), tint

def S_bercos(t):
    o = [lamp(260, 380, t, 0), lamp(820, 380, t, 1.3)]
    o.append(crib(270, 1020, 0.95, t, 0.5)); o.append(crib(810, 1020, 0.95, t, 2))
    o.append(crib(540, 1190, 1.4, t, 1))
    pulse = 0.18 + 0.10 * math.sin(t * 6)
    o.append(label("BEBÊS", 540, 680, WEEK, t, wt(28), size=50))
    o.append(label("DIARREIA", 540, 800, RED, t, wt(33), size=50))
    vig = f'<rect width="1080" height="1920" fill="url(#vigR)" opacity="{pulse:.2f}"/>'
    return "".join(o), vig

def S_solucao(t):
    o = []
    # bancada da cozinha (azul)
    o.append(f'<rect x="0" y="1060" width="1080" height="60" fill="#163C92" stroke="{OUT}" stroke-width="6"/>'
             f'<rect x="60" y="1120" width="960" height="260" fill="#1B4AA8" stroke="{OUT}" stroke-width="6"/>'
             f'<rect x="100" y="1150" width="420" height="200" rx="14" fill="#2A5CC4" stroke="{OUT}" stroke-width="5"/><rect x="560" y="1150" width="420" height="200" rx="14" fill="#2A5CC4" stroke="{OUT}" stroke-width="5"/>')
    o.append(G(f'<rect x="-14" y="-120" width="28" height="200" rx="14" fill="#C9A15A" stroke="{OUT}" stroke-width="5"/><ellipse cx="0" cy="-140" rx="40" ry="56" fill="#C9A15A" stroke="{OUT}" stroke-width="5"/>', 860, 960, 1, r=15 + osc(t, 1.5, 4)))
    if t < wt(40):
        o.append(G(T("?", 0, 0, 260, YEL, stroke=NAVY, sw=16), 540, 760, pop(t, 13.8), r=osc(t, 0.8, 8)))
    else:
        o.append(bulb(t, wt(40)))
        o.append(sparkles(t, wt(40), 540, 620, 10, 300))
    o.append(label("SOLUÇÃO SIMPLES", 540, 330, GREEN, t, wt(40) + 0.25, size=50))
    o.append(label("COZINHA", 280, 1000, WEEK, t, wt(43), size=42))
    return "".join(o)

CAR_T = [17.24, 17.38, 17.52, 17.66, 17.80]
def S_cenoura(t):
    o = [G(f'<rect x="-400" y="-230" width="800" height="460" rx="40" fill="#E8B877" stroke="#7A4A16" stroke-width="9"/>'
           f'<circle cx="320" cy="0" r="40" fill="#2A69DF" stroke="#7A4A16" stroke-width="7"/>'
           f'<path d="M-340,-120 Q-100,-140 200,-110 M-330,60 Q-60,40 240,70 M-300,150 Q0,130 200,160" stroke="#C99150" stroke-width="6" fill="none"/>', 540, 900, 1, r=-3)]
    peel = t >= wt(52)
    for i, t0 in enumerate(CAR_T):
        if t < t0: continue
        dt = t - t0
        y_land = 760 + i * 70
        yy = lerp(-200, y_land, cl(dt / 0.28) ** 2)
        sq = 1.0
        if dt > 0.28: sq = 1 - 0.22 * math.exp(-9 * (dt - 0.28)) * math.cos(16 * (dt - 0.28))
        bob = osc(t, 2.5, 3, i * 0.2)
        o.append(G(G(carrot(0, 0, 0, 1, peeled=peel), 0, 0, sq, sx=2 - sq), 400 - (i % 2) * 40, yy + bob, 0.95, r=-8 + i * 3))
    if peel:
        for k in range(8):
            dt = t - wt(52) - k * 0.06
            if 0 < dt < 0.9:
                x = 540 + (k - 4) * 60 + dt * (k - 4) * 160; y = 820 - 500 * dt + 700 * dt * dt
                o.append(G(f'<path d="M0,0 q20,-30 40,0 q20,30 40,0" fill="none" stroke="#C4520E" stroke-width="12" stroke-linecap="round"/>', x, y, 1, r=dt * 500 + k * 40))
    o.append(badge("500 g", 820, 470, t, wt(48)))
    o.append(label("MEIO QUILO", 330, 470, WEEK, t, wt(49), size=42))
    o.append(label("DESCASCADAS", 540, 1230, GREEN, t, wt(52), size=44))
    return "".join(o)

def S_panela(t):
    fillw = cl((t - wt(55)) / 0.8)
    o = [pot(t, 540, 960, 1.15, "water", level=0.15 + 0.85 * fillw, boil=cl((t - 22.6) / 0.6), slices=5 if t > 22.0 else 0)]
    if wt(54) <= t < wt(57) + 0.6:
        o.append(stream(t, 540, -10, 790 + 30 * (1 - fillw)))
    for i in range(5):  # cenouras em rodelas caindo
        t0 = 21.56 + i * 0.07; dt = t - t0
        if 0 < dt < 0.45:
            o.append(f'<ellipse cx="{380+i*80}" cy="{lerp(200, 800, (dt/0.45)**2):.0f}" rx="26" ry="12" fill="#F7922E" stroke="#7A300A" stroke-width="4"/>')
    o.append(badge("1 L", 260, 1220, t, wt(56)))
    if t >= wt(59):
        fr = eio((t - wt(59)) / 0.9) * 1.5
        o.append(G(clock(0, 0, 120, fr % 1 if fr < 1 else 0.5), 790, 420, pop(t, wt(59))))
        o.append(badge("1h30", 790, 600, t, wt(61), size=64))
    return "".join(o)

def S_liquid(t):
    o = []
    s = pop(t, wt(64) - 0.05)
    shake = 1 if wt(66) <= t < wt(67) + 0.3 else 0
    lvl = 0.55 if t < wt(68) else 0.55 + 0.35 * eo((t - wt(70)) / 0.9)
    o.append(G(blender(t, shake, lvl, t if shake else wt(67) + 0.3), 470, 900 + (1 - s) * 400 + osc(t, 2.3, 4), 1.05 * (0.85 + 0.15 * s)))
    if shake:
        for k in range(3):
            o.append(G(f'<path d="M0,-30 L-10,0 L10,0 L0,30" fill="none" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round"/>', 200 + k * 30, 700 + k * 120, 1, r=k * 30 + t * 200))
            o.append(G(f'<path d="M0,-30 L-10,0 L10,0 L0,30" fill="none" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round"/>', 760 - k * 30, 720 + k * 120, 1, r=-k * 30 - t * 200))
    o.append(label("TRITURA TUDO", 540, 330, WEEK, t, wt(66), wt(68) - 0.1, size=48))
    if wt(69) <= t < wt(72) + 0.5:
        o.append(stream(t, 470, -10, 560))
    o.append(badge("1 L", 230, 520, t, wt(71), wt(74) - 0.2))
    if t >= wt(73):
        a = spring(t - wt(73), 14, 0.45)
        ang = -130 + 0 * a + 18 * math.sin(t * 18) * cl((t - wt(74)) / 0.2) * (1 if t < 30.6 else 0)
        o.append(shaker(t, lerp(1200, 790, a), 470, ang, t > wt(74) and t < 30.8))
        o.append(badge("3 g", 860, 700, t, wt(75)))
    return "".join(o)

def S_pergunta(t):
    o = [pot(t, 540, 1050, 0.95, "soup", 1.0, 1.0, slices=0)]
    o.append(G(clock(0, 0, 150, (t * 1.3) % 1), 540, 520 + osc(t, 1.2, 8), pop(t, 31.04)))
    cols = [YEL, "#FFFFFF", WEEK, LBLUE, GREEN]
    for i, (tt, x, y) in enumerate(((wt(80), 220, 420), (wt(81), 860, 380), (wt(82), 180, 760), (wt(83), 900, 760), (wt(84), 540, 220))):
        if t >= tt:
            o.append(G(T("?", 0, 50, 160, cols[i], stroke=NAVY, sw=14), x, y, pop(t, tt), r=osc(t, 0.9, 12, i * 0.3)))
    return "".join(o)

def S_fibra(t):
    brk = eo((t - wt(89)) / 0.9) if t >= wt(89) else 0
    o = [fiber(t, brk)]
    o.append(label("FIBRA DA CENOURA", 540, 330, WEEK, t, wt(85), wt(89) + 0.6, size=46))
    o.append(label("COMPOSTOS", 540, 330, YEL, t, wt(90), size=50, tcol=NAVY))
    o.append(sparkles(t, wt(89), 540, 720, 12, 360))
    return "".join(o)

BAC = [(220, 0.0), (520, 0.25), (820, 0.5), (380, 0.75), (680, 1.0)]
def S_intestino(t):
    o = [villi(t)]
    lt = t - wt(93)
    for i, (x, d) in enumerate(BAC):
        u = lt - d
        if u < 0: y = 300 - 30 * i; ang = 0
        else:
            # desce até a parede, quica e é repelida (não consegue grudar)
            if u < 0.6: y = lerp(300 - 30 * i, 900, eio(u / 0.6))
            else:
                b = u - 0.6
                y = 900 - 520 * (1 - math.exp(-2.2 * b)) + 30 * math.exp(-3 * b) * math.sin(14 * b)
        ang = osc(t, 0.6, 12, i * 0.2)
        o.append(bact(x + osc(t, 1.3, 20, i * 0.3), y, 62, ang, t, i))
    for k in range(9):   # compostos flutuando
        o.append(bead(110 + k * 110 + osc(t, 1.9, 14, k * 0.17), 860 + osc(t, 1.4, 18, k * 0.3), 16))
    o.append(label("BACTÉRIAS", 540, 240, RED, t, wt(98), size=50))
    o.append(label("INTESTINO", 540, 1240, PURP, t, wt(100), size=46))
    if t >= wt(95):
        o.append(G(f'<rect x="-210" y="-48" width="420" height="96" rx="48" fill="{GREEN}" stroke="#FFFFFF" stroke-width="6"/>' + T("NÃO GRUDA!", 0, 18, 50), 540, 560, pop(t, wt(95)) * (1 - cl((t - wt(98) + 0.1) / 0.15)), r=-4))
    return "".join(o)

def S_historia(t):
    o = [bowl(t, 540, 780 + osc(t, 2.4, 5), 1.05)]
    if t >= wt(108):
        s = 2.0 - 1.0 * spring(t - wt(108), 20, 0.42)
        rib = (f'<path d="M-330,-60 L330,-60 L300,0 L330,60 L-330,60 L-300,0Z" fill="{RED}" stroke="{NAVY}" stroke-width="8" stroke-linejoin="round"/>'
               + T("SOPA DE MORO", 0, 22, 66, "#FFFFFF"))
        o.append(G(rib, 540, 1130, s, r=-3, op=cl((t - wt(108)) / 0.06)))
    if t >= wt(112):
        a = pop(t, wt(112))
        med = (f'<path d="M-50,-160 L-90,-20 L0,-60 L90,-20 L50,-160Z" fill="#2A69DF" stroke="{NAVY}" stroke-width="6"/>'
               f'<circle r="90" fill="{YEL}" stroke="{NAVY}" stroke-width="9"/><circle r="66" fill="none" stroke="#FFF1A8" stroke-width="6"/>' + T("1908", 0, 18, 50, NAVY))
        o.append(G(med, 850, 400, a, r=osc(t, 2, 6)))
        o.append(sparkles(t, wt(112), 850, 400, 10, 200))
    o.append(label("HISTÓRIA", 300, 400, GREEN, t, wt(114), size=48))
    return "".join(o)

def S_atencao(t):
    o = []
    flash = 0
    if t < wt(119):
        s = 2.4 - 1.4 * spring(t - wt(117), 18, 0.35)
        o.append(warn(t, 540, 760, s * (1 + 0.04 * math.sin(t * 14))))
        flash = 0.35 * (0.5 + 0.5 * math.sin(t * 20))
    else:
        a = spring(t - wt(119), 14, 0.45)
        o.append(warn(t, lerp(540, 150, a), lerp(760, 300, a), lerp(1, 0.38, a)))
        o.append(bowl(t, 270, 820, 0.62 * pop(t, wt(119)), steam=True))
        if t >= wt(121):
            o.append(G(T("≠", 0, 60, 230, YEL, stroke=NAVY, sw=16) if False else
                       f'<path d="M-70,-30 L70,-30 M-70,30 L70,30" stroke="{NAVY}" stroke-width="40" stroke-linecap="round"/><path d="M-70,-30 L70,-30 M-70,30 L70,30" stroke="{YEL}" stroke-width="24" stroke-linecap="round"/><path d="M40,-90 L-40,90" stroke="{NAVY}" stroke-width="40" stroke-linecap="round"/><path d="M40,-90 L-40,90" stroke="{RED}" stroke-width="24" stroke-linecap="round"/>',
                       540, 820, pop(t, wt(121))))
        o.append(soro(820, 800 + osc(t, 2, 6), 0.9 * pop(t, wt(123)), r=6))
        o.append(label("SORO ORAL", 820, 580, LBLUE, t, wt(126), size=42))
        if t >= wt(129):
            o.append(medic(540, 1150, 0.75 * pop(t, wt(129))))
            o.append(label("MÉDICO", 540, 1000, RED, t, wt(130), size=44))
    o.append(label("ATENÇÃO!", 540, 330 if t < wt(119) else 280, RED, t, wt(118), size=62))
    tint = f'<rect width="1080" height="1920" fill="url(#vigR)" opacity="{flash:.2f}"/>'
    return "".join(o), tint

def S_sinais(t):
    o = []
    items = [(ic_baby, "BEBÊS", wt(132), LBLUE, 290, 560), (ic_thermo, "FEBRE", wt(136), RED, 790, 560),
             (ic_drop, "SANGUE NAS FEZES", wt(137), RED, 290, 960), (ic_desid, "DESIDRATAÇÃO", wt(141), WEEK, 790, 960)]
    out = cl((t - wt(144)) / 0.25)
    for ic, txt, t0, col, x, y in items:
        if t >= t0:
            s = pop(t, t0) * (1 - 0.35 * out)
            o.append(card(G(ic(t), 0, -10, 0.9), txt, x, y + osc(t, 2, 5, x / 500), s, col))
    if t >= wt(144):
        a = pop(t, wt(144), 16, 0.35)
        ban = (f'<rect x="-430" y="-110" width="860" height="220" rx="40" fill="{RED}" stroke="#FFFFFF" stroke-width="10"/>'
               f'<circle cx="-330" cy="0" r="70" fill="#FFFFFF"/><path d="M-370,0 L-290,0 M-330,-40 L-330,40" stroke="{RED}" stroke-width="26" stroke-linecap="round"/>'
               + T("PROCURE", 70, -12, 74, "#FFFFFF") + T("ASSISTÊNCIA MÉDICA", 70, 62, 52, "#FFFFFF"))
        o.append(f'<rect width="1080" height="1920" fill="#06133F" opacity="{0.45*a:.2f}"/>')
        o.append(G(ban, 540, 780, a, r=-2 + osc(t, 1.6, 1)))
    return "".join(o)

def S_manda(t):
    o = [phone(t, 540, 860 + osc(t, 2, 6), 0.95 * pop(t, wt(147)), )]
    if t >= wt(149):
        dt = t - wt(149)
        o.append(plane(540 + 900 * eio(dt / 0.9), 900 - 600 * eio(dt / 0.9) + 120 * math.sin(dt * 5), pop(t, wt(149)), -20 + dt * 10))
    if t >= wt(154):
        a = pop(t, wt(154))
        o.append(G(f'<circle r="120" fill="#FFFFFF" stroke="{PURP}" stroke-width="10"/>' + G(friend_head(t), 0, 10, 0.95), 800, 360, a))
    o.append(label("MANDA PRO AMIGO", 540, 1240, PURP, t, wt(149), size=48))
    return "".join(o)

def S_barraca(t):
    o = [G(stall(t), 540, 860, pop(t, wt(156) - 0.05))]
    o.append(G(friend_head(t), 270, 1130 + osc(t, 0.6, 6), 0.9 * pop(t, wt(158)), r=osc(t, 1.2, 6)))
    for k in range(5):
        o.append(fly(t, 560 + (k - 2) * 90, 820, 70 + k * 10, k * 1.3))
    o.append(label("BARRAQUINHA", 700, 380, RED, t, wt(159), size=50))
    return "".join(o)

def S_vaso(t):
    o = [G(toilet(t), 540, 980, pop(t, wt(160)))]
    hug = spring(t - wt(165) + 0.1, 14, 0.4) if t >= wt(165) - 0.1 else 0.25 * (0.5 + 0.5 * math.sin(t * 5))
    rock = osc(t, 0.9, 4)
    # amigo abraçado ao vaso (cabeça apoiada na tampa, braços em volta)
    o.append(G(friend_head(t, sick=True), 540 + rock * 2, 760 + osc(t, 0.9, 6), 0.95, r=rock - 10))
    skin = ("#8D5524", "#6B3E19", "#B97A47")
    for side in (-1, 1):
        a = lerp(side * 75, side * 38, hug)
        arm = peca(0, 0, a, 120, *BRACO, skin)
        o.append(G(arm, 540 + side * 150, 820))
        ex, ey = 540 + side * 150 + 120 * math.sin(math.radians(a)), 820 + 120 * math.cos(math.radians(a))
        fa = lerp(side * 25, -side * 78, hug)
        o.append(G(peca(0, 0, fa, 110, *ANTEBRACO, skin), ex, ey))
    sleeve = lambda sx: f'<ellipse cx="{sx}" cy="830" rx="56" ry="46" fill="{GREEN}" stroke="#14683A" stroke-width="6"/>'
    o.append(sleeve(390) + sleeve(690))
    for k in range(3):   # gotas de suor
        p = (t * 1.2 + k / 3) % 1
        o.append(f'<path d="M{620+k*30},{660+p*120} q12,18 0,26 q-12,-8 0,-26Z" fill="#8FD0FF" stroke="#2F7BD0" stroke-width="3" opacity="{1-p:.2f}"/>')
    if t >= wt(164):   # dia -> noite girando
        ang = eio((t - wt(164)) / 1.4) * 180
        dn = (f'<circle r="140" fill="#163C92" stroke="#FFFFFF" stroke-width="6"/>'
              f'<g transform="rotate({ang:.1f})"><circle cx="0" cy="-80" r="40" fill="{YEL}" stroke="{NAVY}" stroke-width="5"/>'
              f'<path d="M-20,80 a40,40 0 1,0 40,-30 a30,30 0 1,1 -40,30Z" fill="#FFF1A8" stroke="{NAVY}" stroke-width="5" transform="rotate(180)"/></g>')
        o.append(G(dn, 850, 360, 0.8 * pop(t, wt(164))))
        o.append(label("O DIA TODO", 420, 380, YEL, t, wt(164), size=48, tcol=NAVY))
    return "".join(o)

def S_cta(t, f):
    o = [tia_cta(t, f)]
    a = spring(t - wt(170), 14, 0.4)
    band = (f'<rect x="-560" y="-62" width="1120" height="124" fill="{YEL}" stroke="{NAVY}" stroke-width="7"/>'
            + T("SIGA A TIA ", -10, 26, 64, NAVY, anchor="r") + T("NASTÁCIA", -10, 26, 64, RED, anchor="l"))
    o.append(G(band, 540, 196 - (1 - a) * 260, 1, r=-1.5 + osc(t, 3, 0.4)))
    if t >= wt(173):
        o.append(label("BESTEIRA", 200, 760, RED, t, wt(173), wt(176) - 0.2, size=42))
    if t >= wt(175):
        o.append(G(T("?", 0, 40, 130, YEL, stroke=NAVY, sw=12), 860, 640, pop(t, wt(175)) * (1 - cl((t - wt(176)) / 0.2)), r=12))
    # botão seguir com toque
    if t >= wt(176):
        done = t >= wt(178) + 0.1
        bw = 380
        btn = (f'<rect x="{-bw/2}" y="-46" width="{bw}" height="92" rx="46" fill="{GREEN if done else RED}" stroke="#FFFFFF" stroke-width="7"/>'
               + T("SEGUINDO ✓" if False else ("SEGUINDO" if done else "+ SEGUIR"), 0, 18, 50))
        tap = 1 - 0.12 * math.sin(math.pi * cl((t - wt(178) + 0.05) / 0.18))
        o.append(G(btn, 540, 330, pop(t, wt(176)) * tap))
        dt = t - wt(176)
        if dt < 1.2:
            hx = lerp(860, 600, eio(dt / 0.6)); hy = lerp(620, 360, eio(dt / 0.6))
            o.append(G(f'<path d="M0,0 L0,90 L22,68 L40,108 L58,100 L40,62 L72,62Z" fill="#FFFFFF" stroke="{NAVY}" stroke-width="6" stroke-linejoin="round"/>', hx, hy, 1.1 * tap))
    o.append(confetti(t, wt(179)))
    o.append(sparkles(t, wt(176) + 0.2, 540, 600, 12, 420))
    return "".join(o)

SCENES = [  # (início, função, fundo)
    (0.00, S_hook, "blue"), (3.56, S_vovo, "blue"), (5.80, S_1908, "blue"), (10.64, S_bercos, "dark"),
    (13.80, S_solucao, "blue"), (17.24, S_cenoura, "blue"), (21.56, S_panela, "blue"), (24.46, S_liquid, "blue"),
    (31.04, S_pergunta, "blue"), (33.20, S_fibra, "red"), (36.30, S_intestino, "red"), (40.54, S_historia, "blue"),
    (45.16, S_atencao, "blue"), (50.74, S_sinais, "blue"), (57.08, S_manda, "blue"), (59.72, S_barraca, "blue"),
    (61.36, S_vaso, "blue"), (64.32, S_cta, "blue")]
SHAKES = [(wt(17), 18), (wt(26), 10), (wt(108), 16), (wt(117), 22), (wt(144), 12), (wt(176) + 0.2, 10), (0.0, 14), (wt(9), 8)]

DEFS = ('<defs><linearGradient id="bgB" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
        '<linearGradient id="bgD" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#173E96"/><stop offset="1" stop-color="#0E2A6E"/></linearGradient>'
        '<radialGradient id="soupG" cx="0.45" cy="0.4" r="0.7"><stop offset="0" stop-color="#FFA845"/><stop offset="0.6" stop-color="#EE7414"/><stop offset="1" stop-color="#B8480C"/></radialGradient>'
        '<radialGradient id="vig" cx="0.5" cy="0.45" r="0.75"><stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#020A2A" stop-opacity="0.45"/></radialGradient>'
        '<radialGradient id="vigR" cx="0.5" cy="0.5" r="0.75"><stop offset="0.45" stop-color="#E8263A" stop-opacity="0"/><stop offset="1" stop-color="#E8263A" stop-opacity="1"/></radialGradient></defs>')

def background(kind, t):
    if kind == "red":
        st = "".join(f'<rect x="0" y="{y}" width="1080" height="60" fill="#B52032"/>' for y in range(-120 + int(t * 40) % 240, 1920, 240))
        return f'<rect width="1080" height="1920" fill="#C8283A"/>{st}'
    g = "bgB" if kind == "blue" else "bgD"
    return (f'<rect width="1080" height="1920" fill="url(#{g})"/>'
            f'<rect y="883" width="1080" height="1037" fill="#0E2A6E" opacity="0.28"/>'
            f'<rect y="881" width="1080" height="4" fill="#346ACE"/>')

def caption(t, f):
    idx = -1
    for i, (w, s, e, k) in enumerate(CAP):
        if f >= round(s * FPS): idx = i
        else: break
    if idx < 0: return ""
    w, s, e, k = CAP[idx]
    size = 65.3; tw_ = tw(w, size); pw = tw_ + 48; ph = 76
    sc = 0.9 + 0.1 * eo((t - round(s * FPS) / FPS) / 0.1)
    c = (f'<rect x="{-pw/2}" y="{-ph/2}" width="{pw:.1f}" height="{ph}" rx="14" fill="#FFFFFF"/>'
         + T(w, 0, 23, size, ORANGE if k else "#1F2730"))
    return G(c, 540, 1398, sc)

def frame_svg(f):
    t = f / FPS
    i = max(j for j, sc in enumerate(SCENES) if sc[0] <= t + 1e-6)
    t0, fn, bg = SCENES[i]
    lt = t - t0
    r = fn(t, f) if fn is S_cta else fn(t)
    over = ""
    if isinstance(r, tuple): r, over = r
    # câmera: punch-in no corte + push lento + tremida nos impactos
    z = 1 + 0.05 * (1 - eo(lt / 0.35)) + 0.035 * lt / 5
    if fn is S_cta: z = 1 + 0.03 * (1 - eo(lt / 0.35))
    sx = sy = 0
    for (ts, amp) in SHAKES:
        d = t - ts
        if 0 <= d < 0.5:
            sx += amp * math.exp(-8 * d) * math.sin(d * 70); sy += amp * math.exp(-8 * d) * math.cos(d * 55)
    cam = f'<g transform="translate({540+sx:.1f},{960+sy:.1f}) scale({z:.4f}) translate(-540,-960)">{background(bg, t)}{r}</g>'
    flash = ""
    if lt < 0.08 and i > 0: flash = f'<rect width="1080" height="1920" fill="#FFFFFF" opacity="{0.18*(1-lt/0.08):.2f}"/>'
    endf = ""
    if t > T_END - 0.2: endf = f'<rect width="1080" height="1920" fill="#000" opacity="{cl((t-(T_END-0.2))/0.2):.2f}"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}{cam}{over}'
            f'<rect width="1080" height="1920" fill="url(#vig)"/>{flash}{caption(t, f)}{endf}</svg>')

# ------------------------------------------------------------------ áudio: música + efeitos
def sfx_lib():
    def tt(d): return np.arange(int(SR * d)) / SR
    def env(x, a=0.005, r=0.1):
        n = len(x); e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
        return x * e * np.exp(-np.arange(n) / SR / r)
    def noise(d): return np.random.RandomState(1).uniform(-1, 1, int(SR * d))
    def lp(x, a):
        y = np.zeros_like(x); acc = 0
        for i in range(len(x)): acc += a * (x[i] - acc); y[i] = acc
        return y
    def sweep(f0, f1, d, wave_="sin"):
        t_ = tt(d); f = np.geomspace(f0, f1, len(t_)); ph = 2 * np.pi * np.cumsum(f) / SR
        return np.sin(ph) if wave_ == "sin" else 2 * (ph / (2 * np.pi) % 1) - 1
    L = {}
    L["boom"] = env(sweep(110, 35, 0.9), 0.002, 0.35) + 0.4 * env(noise(0.9), 0.001, 0.03)
    n = noise(0.45); L["whoosh"] = lp(n, 0.08) * np.sin(np.pi * np.linspace(0, 1, len(n))) ** 2 * 3
    L["pop"] = env(sweep(380, 1100, 0.07), 0.001, 0.04)
    t_ = tt(0.9); L["ding"] = np.exp(-t_ * 4) * (np.sin(2 * np.pi * 1318 * t_) + 0.4 * np.sin(2 * np.pi * 2637 * t_) + 0.2 * np.sin(2 * np.pi * 3951 * t_))
    t_ = tt(0.7); L["kaching"] = np.concatenate([np.zeros(int(0.08 * SR)), L["ding"][:int(0.62 * SR)]]) * 0.8 + np.pad(env(noise(0.15), 0.001, 0.04), (0, int(0.55 * SR))) * 0.6 + np.exp(-t_ * 5) * np.sin(2 * np.pi * 1975 * t_) * 0.6
    t_ = tt(0.35); L["buzz"] = np.sign(np.sin(2 * np.pi * 120 * t_)) * 0.5 * (1 - t_ / 0.35)
    t_ = tt(0.5); L["scratch"] = np.sin(2 * np.pi * np.cumsum(300 + 900 * np.abs(np.sin(t_ * 18))) / SR) * 0.4 * (1 - t_ / 0.5) + 0.3 * lp(noise(0.5), 0.3) * (1 - t_ / 0.5)
    t_ = tt(1.0); L["rewind"] = (2 * ((np.cumsum(600 + 500 * np.sin(t_ * 40)) / SR) % 1) - 1) * 0.35 * np.sin(np.pi * t_ / 1.0) + 0.2 * lp(noise(1.0), 0.2)
    t_ = tt(0.04); L["tick"] = np.sin(2 * np.pi * 2400 * t_) * np.exp(-t_ * 120)
    hb = env(sweep(70, 40, 0.18), 0.002, 0.08); L["heart"] = np.concatenate([hb, np.zeros(int(0.12 * SR)), hb * 0.7])
    L["thud"] = env(sweep(140, 50, 0.4), 0.001, 0.12) + 0.5 * env(lp(noise(0.4), 0.3), 0.001, 0.03)
    L["plop"] = env(sweep(250, 900, 0.09), 0.001, 0.05)
    n = noise(0.3); L["swish"] = (n - lp(n, 0.3)) * np.sin(np.pi * np.linspace(0, 1, len(n))) * 0.8
    t_ = tt(1.0); L["whirr"] = (2 * ((140 * t_) % 1) - 1) * 0.3 * (0.7 + 0.3 * np.sin(t_ * 40)) + 0.25 * lp(noise(1.0), 0.4); L["whirr"] *= np.minimum(1, np.minimum(t_ / 0.05, (1 - t_) / 0.1))
    t_ = tt(1.0); L["pour"] = lp(noise(1.0), 0.15) * 0.8 * np.minimum(1, np.minimum(t_ / 0.1, (1 - t_) / 0.2))
    rs = np.random.RandomState(3)
    for k in range(14):
        p = int(rs.uniform(0, 0.9) * SR); b = env(sweep(500 + 600 * rs.rand(), 1400, 0.05), 0.001, 0.02) * 0.4
        L["pour"][p:p + len(b)] += b
    sh = np.zeros(int(1.2 * SR))
    for k in range(6):
        b = env(noise(0.08) - lp(noise(0.08), 0.4), 0.002, 0.03); p = int(k * 0.2 * SR); sh[p:p + len(b)] += b
    L["shake"] = sh
    t_ = tt(1.6); L["riser"] = (np.sin(2 * np.pi * np.cumsum(np.geomspace(200, 1400, len(t_))) / SR) * 0.3 + 0.4 * (noise(1.6) - lp(noise(1.6), 0.2))) * (t_ / 1.6) ** 2
    L["crack"] = env(noise(0.25), 0.0005, 0.05) * 0.9 + env(sweep(900, 200, 0.25), 0.001, 0.06) * 0.4
    t_ = tt(0.5); L["boing"] = np.sin(2 * np.pi * np.cumsum(220 + 120 * np.sin(t_ * 50) * np.exp(-t_ * 6) + 200 * t_) / SR) * np.exp(-t_ * 6)
    t_ = tt(0.6); L["alert"] = np.sin(2 * np.pi * np.where(t_ % 0.3 < 0.15, 880, 660) * t_) * 0.5 * np.where(t_ % 0.15 < 0.12, 1, 0)
    sp = np.zeros(int(1.0 * SR))
    for k in range(9):
        p = int(k * 0.07 * SR); t2 = tt(0.25); b = np.sin(2 * np.pi * (2000 + 300 * k) * t2) * np.exp(-t2 * 18) * 0.5; sp[p:p + len(b)] += b
    L["shimmer"] = sp
    t_ = tt(1.5); L["fly"] = (2 * ((np.cumsum(210 + 30 * np.sin(t_ * 13)) / SR) % 1) - 1) * 0.2 * np.minimum(1, np.minimum(t_ / 0.1, (1.5 - t_) / 0.2))
    t_ = tt(1.4); n = noise(1.4); L["flush"] = (lp(n, 0.06) * 2.5 * (0.6 + 0.4 * np.sin(t_ * 25))) * np.minimum(1, np.minimum(t_ / 0.1, (1.4 - t_) / 0.6))
    fan = np.zeros(int(1.3 * SR))
    for k, (fq, st) in enumerate(((523, 0), (659, 0.12), (784, 0.24), (1047, 0.36))):
        t2 = tt(1.3 - st if k == 3 else 0.3); b = lp(2 * ((fq * t2) % 1) - 1, 0.25) * np.exp(-t2 * (1.5 if k == 3 else 5)) * 0.5
        p = int(st * SR); fan[p:p + len(b)] += b
    L["fanfare"] = fan
    cf = np.zeros(int(0.8 * SR))
    for k in range(12):
        p = int(rs.uniform(0, 0.6) * SR); b = L["pop"] * rs.uniform(0.3, 0.8); cf[p:p + len(b)] += b
    L["confetti"] = cf
    t_ = tt(0.08); L["click"] = np.sin(2 * np.pi * 1800 * t_) * np.exp(-t_ * 60) + 0.3 * env(noise(0.08), 0.0005, 0.01)
    t_ = tt(0.7); L["dundun"] = np.concatenate([np.sin(2 * np.pi * 98 * t_[:int(0.3 * SR)]) * np.exp(-t_[:int(0.3 * SR)] * 6), np.sin(2 * np.pi * 92 * t_) * np.exp(-t_ * 4)]) * 0.8
    t_ = tt(0.5); L["slide"] = np.sin(2 * np.pi * np.cumsum(np.geomspace(1200, 300, len(t_))) / SR) * 0.5 * np.sin(np.pi * t_ / 0.5)
    return L

SFX = [(0.0, "boom"), (0.0, "whoosh"), (wt(9), "kaching"), (3.56, "scratch"), (wt(17), "buzz"), (5.80, "rewind"),
       (7.46, "whoosh"), (7.46, "pop"), (wt(21), "pop"), (wt(26), "dundun"), (10.64, "heart"), (11.9, "heart"), (13.1, "heart"),
       (wt(33), "pop"), (13.80, "whoosh"), (wt(40), "ding"), (wt(43), "pop"), (17.24, "whoosh")]
SFX += [(t0 + 0.28, "plop") for t0 in CAR_T]
SFX += [(wt(48), "ding"), (wt(52), "swish"), (21.56, "whoosh"), (21.7, "plop"), (wt(54), "pour"), (wt(56), "pop"),
        (wt(59), "pop"), (wt(61), "ding"), (24.46, "whoosh"), (wt(66), "whirr"), (wt(69), "pour"), (wt(71), "pop"),
        (wt(73), "whoosh"), (wt(74), "shake"), (wt(75), "ding"), (31.04, "whoosh"), (wt(80), "pop"), (wt(81), "pop"),
        (wt(82), "pop"), (wt(83), "pop"), (wt(84), "pop"), (31.6, "riser"), (33.20, "boom"), (wt(85), "pop"), (wt(89), "crack"),
        (wt(89), "shimmer"), (wt(90), "pop"), (36.30, "whoosh"), (wt(93) + 0.6, "boing"), (wt(93) + 0.85, "boing"), (wt(93) + 1.1, "boing"),
        (wt(95), "ding"), (wt(98), "pop"), (wt(100), "pop"), (40.54, "whoosh"), (wt(108), "thud"), (wt(112), "shimmer"), (wt(114), "pop"),
        (45.16, "scratch"), (wt(117), "alert"), (wt(119), "whoosh"), (wt(121), "buzz"), (wt(123), "pop"), (wt(126), "pop"), (wt(129), "pop"),
        (50.74, "whoosh"), (wt(132), "pop"), (wt(136), "pop"), (wt(137), "pop"), (wt(141), "pop"), (wt(144), "alert"), (wt(144), "thud"),
        (57.08, "whoosh"), (wt(149), "whoosh"), (wt(154), "pop"), (59.72, "slide"), (59.9, "fly"), (wt(159), "pop"),
        (61.36, "whoosh"), (wt(164), "slide"), (wt(169) - 0.1, "flush"), (64.32, "whoosh"), (wt(173), "pop"), (wt(175), "boing"),
        (wt(176), "pop"), (wt(176) + 0.2, "whoosh"), (wt(178), "click"), (wt(179), "confetti"), (wt(179), "fanfare")]

def music(n):
    """trilha leve e brincalhona por síntese: piano elétrico, baixo pizzicato, marimba, kick suave e shaker."""
    bpm = 104; beat = 60 / bpm; t = np.arange(n) / SR
    L = np.zeros(n); R = np.zeros(n)
    prog = [(48, [60, 64, 67, 71]), (45, [57, 60, 64, 67]), (41, [57, 60, 65, 69]), (43, [55, 59, 62, 67])]  # Cmaj7 Am7 Fmaj7 G
    mel = [72, 76, 79, 76, 74, 72, 69, 72, 77, 76, 74, 72, 74, 71, 67, 71]
    def note(f, d, kind):
        tt_ = np.arange(int(d * SR)) / SR
        if kind == "ep": x = (np.sin(2 * np.pi * f * tt_) + 0.25 * np.sin(4 * np.pi * f * tt_)) * np.exp(-tt_ * 2.2)
        elif kind == "bass": x = (np.sin(2 * np.pi * f * tt_) + 0.3 * np.sin(4 * np.pi * f * tt_)) * np.exp(-tt_ * 5)
        else: x = (np.sin(2 * np.pi * f * tt_) + 0.15 * np.sin(2 * np.pi * 4 * f * tt_) * np.exp(-tt_ * 30)) * np.exp(-tt_ * 7)
        a = min(len(x), int(0.004 * SR)); x[:a] *= np.linspace(0, 1, a)
        return x
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    bar = 4 * beat; nb = int(n / SR / bar) + 1
    rs = np.random.RandomState(5)
    for b in range(nb):
        root, ch = prog[b % 4]; t0 = b * bar
        for k, (bt, dur) in enumerate(((0, 1.4), (1.5, 1.0), (2.5, 1.4))):   # acordes sincopados
            for m in ch:
                x = note(hz(m), dur * beat + 0.3, "ep") * 0.09
                p = int((t0 + bt * beat) * SR); e = min(n, p + len(x))
                if p < n: L[p:e] += x[:e - p] * 0.9; R[p:e] += x[:e - p] * 1.1
        for bt, mm in ((0, root), (1.5, root + 7), (2, root + 12), (3, root + 7)):
            x = note(hz(mm - 12 + 12), 0.5, "bass") * 0.28
            p = int((t0 + bt * beat) * SR); e = min(n, p + len(x))
            if p < n: L[p:e] += x[:e - p]; R[p:e] += x[:e - p]
        if b >= 2:
            for k in range(8):
                if rs.rand() < 0.55:
                    m = mel[(b * 8 + k) % 16]
                    x = note(hz(m), 0.5, "mar") * 0.10
                    p = int((t0 + k * beat / 2) * SR); e = min(n, p + len(x))
                    if p < n: L[p:e] += x[:e - p] * 1.2; R[p:e] += x[:e - p] * 0.8
        for k in range(4):   # kick suave + shaker
            tt_ = np.arange(int(0.25 * SR)) / SR
            if k in (0, 2):
                x = np.sin(2 * np.pi * np.cumsum(np.geomspace(120, 45, len(tt_))) / SR) * np.exp(-tt_ * 14) * 0.35
                p = int((t0 + k * beat) * SR); e = min(n, p + len(x))
                if p < n: L[p:e] += x[:e - p]; R[p:e] += x[:e - p]
            for h in (0, 0.5):
                x = rs.uniform(-1, 1, int(0.05 * SR)) * np.exp(-np.arange(int(0.05 * SR)) / SR * 70) * (0.05 if h else 0.035)
                x = np.diff(x, prepend=0)
                p = int((t0 + (k + h) * beat) * SR); e = min(n, p + len(x))
                if p < n: L[p:e] += x[:e - p] * 0.6; R[p:e] += x[:e - p] * 1.4
    # agudos suaves
    def lp(x, a):
        from scipy.signal import lfilter
        return lfilter([a], [1, a - 1], x)
    L, R = lp(L, 0.35), lp(R, 0.35)
    fo = int(0.5 * SR); fi = int(0.05 * SR)
    for ch in (L, R):
        ch[-fo:] *= np.linspace(1, 0, fo); ch[:fi] *= np.linspace(0, 1, fi)
    return np.stack([L, R], 1)

def rms(x): return float(np.sqrt(np.mean(x ** 2)) + 1e-12)
def build_audio(path):
    n = int(T_END * SR)
    v = np.zeros(n); v[:min(n, len(VOICE))] = VOICE[:n]
    act = np.concatenate([v[int(s * SR):int(e * SR)] for _, s, e in WD])
    Rv = rms(act)
    m = music(n); m *= (Rv * 10 ** (-14 / 20)) / rms(m)          # música 14 dB abaixo da voz
    L = sfx_lib(); fx = np.zeros((n, 2))
    for i, (t0, name) in enumerate(SFX):
        x = L[name].astype(float); act_ = x[np.abs(x) > 0.02 * np.abs(x).max()]
        x = x * (Rv * 10 ** (-13 / 20)) / rms(act_)               # efeitos ~13 dB abaixo da voz
        p = int(t0 * SR); e = min(n, p + len(x))
        pan = 0.5 + 0.18 * math.sin(i * 2.3)
        fx[p:e, 0] += x[:e - p] * (1 - pan) * 2 * 0.71; fx[p:e, 1] += x[:e - p] * pan * 2 * 0.71
    mix = m + fx + np.stack([v, v], 1)
    f2 = int(0.2 * SR); mix[-f2:] *= np.linspace(1, 0, f2)[:, None]
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    with wave.open(path, "wb") as wv:
        wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(SR)
        wv.writeframes((mix * 32767).astype(np.int16).tobytes())

# ------------------------------------------------------------------ render
def render_chunk(args):
    a, b, idx = args
    out = os.path.join(OUTDIR, f"chunk{idx:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), out], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(cairosvg.svg2png(bytestring=frame_svg(f).encode()))
    p.stdin.close(); p.wait()
    return out

if __name__ == "__main__":
    if os.environ.get("PREVIEW"):
        for f in [int(float(x) * FPS) for x in os.environ["PREVIEW"].split(",")]:
            cairosvg.svg2png(bytestring=frame_svg(f).encode(), write_to=os.path.join(OUTDIR, f"p_{f/FPS:05.2f}.png"), output_width=540)
        sys.exit()
    build_audio(os.path.join(OUTDIR, "mix.wav"))
    N = 8; step = math.ceil(NFR / N)
    with Pool(4) as pool:
        chunks = pool.map(render_chunk, [(i * step, min(NFR, (i + 1) * step), i) for i in range(N)])
    lst = os.path.join(OUTDIR, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in chunks))
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", os.path.join(OUTDIR, "mix.wav"), "-af", "loudnorm=I=-14:TP=-1.6:LRA=7:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(meas[meas.rfind("{"):meas.rfind("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.6:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", os.path.join(OUTDIR, "mix.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", ln + ",alimiter=limit=0.8:level=false,aresample=48000", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-shortest", "-movflags", "+faststart", os.path.join(OUTDIR, "sopa_de_moro_tia_nastacia.mp4")], check=True)
    print("ok", NFR, "quadros")
