"""Tia Nastácia — "Vida em ordem em 30 dias". Script único: Tia (skill) + cenas + legenda + SFX + música + mix + ffmpeg.
Uso: python3 video.py [preview t1,t2,...]   (sem argumentos renderiza tudo)"""
import json, math, os, sys, subprocess, random
import numpy as np, scipy.io.wavfile as wavf, scipy.signal as sg
import cairosvg
from PIL import ImageFont
import tia_nastacia as tn

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "..")
VOZ = os.path.join(WORK, "voz.mp3")
FPS, W, H = 30, 1080, 1920
SR = 48000
FONT = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 100)
ORANGE, CAP, INK, NAVY, RED, GREEN, YEL, WEEK = "#DE7800", "#ECEBEE", "#0B0B13", "#0A1C54", "#E8263A", "#22AA64", "#FFC83B", "#F07918"

# ------------------------------------------------------------------ ÁUDIO DA VOZ
def load_voice():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", VOZ, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

VOICE = load_voice()
DUR_V = len(VOICE) / SR
DUR = DUR_V + 1.0
NF = int(round(DUR * FPS))

# envelope de fala (banda da voz) a 100 Hz -> boca e ajuste de início das palavras
_b, _a = sg.butter(4, [250, 3500], btype="band", fs=SR)
_vb = sg.lfilter(_b, _a, VOICE)
HOP = SR // 100
_rms = np.sqrt(np.convolve(_vb ** 2, np.ones(int(SR * 0.03)) / int(SR * 0.03), "same")[::HOP] + 1e-12)
ENV_DB = 20 * np.log10(_rms)
REF = np.percentile(ENV_DB, 95)
VOICED = ENV_DB > REF - 28

def env_at(t):
    i = int(t * 100)
    return ENV_DB[i] if 0 <= i < len(ENV_DB) else -120

# boca: abertura 0..1 por quadro, None em pausa (>= 0.12 s de silêncio)
_open = np.clip((ENV_DB - (REF - 24)) / 20, 0, 1)
_quiet = ENV_DB < REF - 27
MOUTH = []
for n in range(NF):
    i = int(n / FPS * 100)
    if i >= len(_open):
        MOUTH.append(None); continue
    lo, hi = max(0, i - 6), min(len(_quiet), i + 7)
    if _quiet[i] and (_quiet[lo:i + 1].all() or _quiet[i:hi].all()):
        MOUTH.append(None)
    else:
        MOUTH.append(float(_open[max(0, i - 1):i + 2].mean()))

_m, _prev = [], 0.0
for v in MOUTH:
    if v is None: _m.append(None); _prev = 0.0; continue
    _prev = _prev + (v - _prev) * (0.75 if v > _prev else 0.45); _m.append(_prev)
MOUTH = _m

def mouth(t):
    n = int(t * FPS)
    return MOUTH[n] if 0 <= n < len(MOUTH) else None

def speech(t):  # energia suavizada (gestos)
    i = int(t * 100)
    s = _open[max(0, i - 50):i + 10]
    return float(s.mean()) if len(s) else 0.0

# palavras (transcrição com tempos) + correção do início pelo envelope
WORDS = json.load(open(os.path.join(WORK, "words.json")))
for w in WORDS:
    s, e = w[1], w[2]
    j0, j1 = int(s * 100), int(min(s + 0.8, e - 0.08) * 100)
    for j in range(j0, max(j0, j1) + 1):
        if j < len(VOICED) and VOICED[j]:
            w[1] = j / 100; break
WORDS[156][0] = "Cansado"  # grafia da legenda (a fala não muda)
def WS(i): return WORDS[i][1]
def WE(i): return WORDS[i][2]
def CUT(i): return max(WS(i) - 0.25, (WE(i - 1) + WS(i)) / 2) if i > 0 else 0.0

KEY = {"vida", "ordem", "30", "dias", "confia", "sono", "durma", "acorde", "celular", "cama", "4", "horas", "espaço",
       "gaveta", "cadeira", "roupas", "bagunçado", "bagunçada", "mau", "hábito", "10", "caminhada", "força", "tentações",
       "promessa", "pequeno", "flexões", "2", "páginas", "confiança", "perfeito", "controle", "siga", "hábitos", "transformam",
       "semana", "1", "3", "um.", "nada?"}

# ------------------------------------------------------------------ EASING
def cl(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def prog(t, t0, d): return cl((t - t0) / d)
def eob(x, s=1.70158): x = cl(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def eio(x): x = cl(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eiob(x):  # antecipação + overshoot
    x = cl(x); c2 = 1.70158 * 1.525
    return ((2 * x) ** 2 * ((c2 + 1) * 2 * x - c2)) / 2 if x < .5 else ((2 * x - 2) ** 2 * ((c2 + 1) * (2 * x - 2) + c2) + 2) / 2
def lerp(a, b, x): return a + (b - a) * x
def gw(t, t0, t1, din=0.4, dout=0.4):
    """peso de gesto: entra com antecipação/overshoot, sai com ease."""
    if t < t0: return 0.0
    if t < t1: return eio(prog(t, t0, din))
    return 1 - eio(prog(t, t1, dout))
def show(t, t0, t1=99, din=0.28, dout=0.18):
    """(escala, opacidade) de elemento que entra com pop e sai com fade."""
    if t < t0 or t > t1 + dout: return 0.0, 0.0
    s = eob(prog(t, t0, din))
    o = cl((t - t0) / 0.08) * (1 - prog(t, t1, dout))
    return s, o

# ------------------------------------------------------------------ SVG HELPERS
def tw(s, size): return FONT.getlength(s) * size / 100
def txt(x, y, s, size, fill, anchor="middle", stroke=None, sw=0, weight="bold", op=1):
    st = f' stroke="{stroke}" stroke-width="{sw}" paint-order="stroke" stroke-linejoin="round"' if stroke else ""
    s = s.replace("&", "&amp;")
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="Inter" font-weight="{weight}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" dominant-baseline="central" opacity="{op:.3f}"{st}>{s}</text>')
def grp(inner, x=0, y=0, s=1.0, o=1.0, r=0):
    if o <= 0.001 or s <= 0.001: return ""
    return f'<g transform="translate({x:.1f},{y:.1f}) rotate({r:.2f}) scale({s:.4f})" opacity="{cl(o):.3f}">{inner}</g>'
def pill(text, size, bg, fg, border="#FFFFFF", bw=5, padx=26, h=None, caps=True):
    t = text.upper() if caps else text
    w = tw(t, size) + 2 * padx; h = h or size * 1.75
    b = f' stroke="{border}" stroke-width="{bw}"' if border else ""
    return (f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{bg}"{b}/>' +
            txt(0, 2, t, size, fg))
def label(t, t0, t1, text, x, y, color, size=38, tip=None, r=0):
    s, o = show(t, t0, t1)
    if o <= 0: return ""
    line = ""
    if tip:
        line = (f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{tip[0]:.0f}" y2="{tip[1]:.0f}" stroke="#FFFFFF" stroke-width="5" opacity="{o:.2f}"/>'
                f'<circle cx="{tip[0]:.0f}" cy="{tip[1]:.0f}" r="10" fill="{color}" stroke="#FFF" stroke-width="4" opacity="{o:.2f}"/>')
    wob = math.sin(t * 2.4 + x) * 1.5
    return line + grp(pill(text, size, color, "#FFFFFF"), x, y + wob, s, o, r)

def check(s=1, c=GREEN):
    return (f'<g transform="scale({s})"><circle r="40" fill="{c}" stroke="#FFF" stroke-width="7"/>'
            f'<path d="M-18,0 L-5,14 L20,-14" fill="none" stroke="#FFF" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/></g>')
def xmark(s=1, c=RED):
    return (f'<g transform="scale({s})"><circle r="40" fill="{c}" stroke="#FFF" stroke-width="7"/>'
            f'<path d="M-15,-15 L15,15 M15,-15 L-15,15" stroke="#FFF" stroke-width="10" stroke-linecap="round"/></g>')
def ban(r, sw=16):
    return (f'<circle r="{r}" fill="none" stroke="{RED}" stroke-width="{sw}"/>'
            f'<line x1="{-r*0.7:.0f}" y1="{r*0.7:.0f}" x2="{r*0.7:.0f}" y2="{-r*0.7:.0f}" stroke="{RED}" stroke-width="{sw}"/>')
def phone(glow=1.0, badge=True, feed_off=0.0, grey=False):
    scr = "#8C93A8" if grey else "#4DA3FF"
    cards = "".join(f'<rect x="-34" y="{-62 + ((i*34 + feed_off) % 136):.0f}" width="68" height="24" rx="6" fill="{"#C9CDD8" if grey else ["#FF6B8A", "#FFC83B", "#7CE0A3", "#B98CFF"][i % 4]}"/>' for i in range(4))
    b = f'<circle cx="40" cy="-82" r="16" fill="{RED}" stroke="#FFF" stroke-width="4"/>{txt(40, -81, "9", 20, "#FFF")}' if badge else ""
    return (f'<rect x="-48" y="-90" width="96" height="180" rx="18" fill="{NAVY}" stroke="#FFF" stroke-width="5"/>'
            f'<clipPath id="ph{int(feed_off*7)%997}"><rect x="-40" y="-76" width="80" height="152" rx="8"/></clipPath>'
            f'<rect x="-40" y="-76" width="80" height="152" rx="8" fill="{scr}" opacity="{0.6+0.4*glow:.2f}"/>'
            f'<g clip-path="url(#ph{int(feed_off*7)%997})">{cards}</g>{b}')
def sparkle(x, y, t, t0, sz=1.0, col=YEL):
    p = prog(t, t0, 0.6)
    if p <= 0 or p >= 1: return ""
    s = math.sin(math.pi * p) * sz
    star = "M0,-30 L7,-7 L30,0 L7,7 L0,30 L-7,7 L-30,0 L-7,-7 Z"
    return grp(f'<path d="{star}" fill="{col}" stroke="#FFF" stroke-width="3"/>', x, y, s, 1, p * 90)
def sparkles(cx, cy, t, t0, n=5, rad=120, col=YEL):
    rnd = random.Random(int(t0 * 100))
    return "".join(sparkle(cx + rnd.uniform(-rad, rad), cy + rnd.uniform(-rad, rad) * 0.7, t, t0 + rnd.uniform(0, 0.25), rnd.uniform(0.6, 1.2), col) for _ in range(n))
def scribble(r, t, seed=3):
    rnd = random.Random(seed); pts = []
    for k in range(70):
        a = k * 2.3 + math.sin(t * 3 + k) * 0.2
        rr = r * (0.35 + 0.65 * rnd.random())
        pts.append(f"{rr*math.cos(a):.1f},{rr*math.sin(a)*0.8:.1f}")
    return (f'<g transform="rotate({t*40:.1f})"><polyline points="{" ".join(pts)}" fill="none" stroke="{NAVY}" stroke-width="7" stroke-linejoin="round"/>'
            f'<polyline points="{" ".join(pts[::2])}" fill="none" stroke="#FFFFFF" stroke-width="2.5" opacity="0.5"/></g>')
def zzz(x, y, t):
    out = ""
    for k in range(3):
        p = ((t * 0.7) + k / 3) % 1
        out += txt(x - p * 70 + math.sin(p * 6) * 8, y - p * 150, "z", 34 + 18 * p, "#FFFFFF", op=0.85 * math.sin(math.pi * p))
    return out
def drop(x, y, s=1):
    return grp('<path d="M0,-22 Q14,0 10,10 Q0,22 -10,10 Q-14,0 0,-22 Z" fill="#8FD3FF" stroke="#FFF" stroke-width="3"/>', x, y, s)

# ------------------------------------------------------------------ CENÁRIO (tons de azul)
FY = 1150  # linha do chão (parede/piso)
DEFS = ('<defs><linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
        '<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1A3F98"/><stop offset="1" stop-color="#0F2A6E"/></linearGradient>'
        '<radialGradient id="vig" cx="0.5" cy="0.45" r="0.75"><stop offset="0.55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.38"/></radialGradient>'
        '<radialGradient id="redbg" cx="0.5" cy="0.4" r="0.8"><stop offset="0" stop-color="#7A1A3A"/><stop offset="1" stop-color="#2A0A24"/></radialGradient>'
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7CC0FF"/><stop offset="1" stop-color="#CFE7FF"/></linearGradient>'
        '</defs>')

def room(night=0.0):
    planks = "".join(f'<line x1="{x}" y1="{FY}" x2="{540 + (x-540)*2.2:.0f}" y2="1920" stroke="#12337A" stroke-width="4"/>' for x in range(-200, 1300, 120))
    s = (f'<rect width="1080" height="{FY}" fill="url(#wall)"/>'
         f'<rect y="{FY}" width="1080" height="{1920-FY}" fill="url(#floor)"/>{planks}'
         f'<rect y="{FY-14}" width="1080" height="14" fill="#346ACE"/>')
    if night > 0: s += f'<rect width="1080" height="1920" fill="#06103A" opacity="{0.45*night:.2f}"/>'
    return s
def window(x, y, w=230, h=280, night=0.0):
    sun = f'<circle cx="{w*0.62:.0f}" cy="{h*0.35:.0f}" r="46" fill="{YEL}" stroke="#FFF2B0" stroke-width="6" opacity="{1-night:.2f}"/>'
    moon = (f'<g opacity="{night:.2f}"><circle cx="{w*0.6:.0f}" cy="{h*0.33:.0f}" r="44" fill="#FFE9A0"/>'
            f'<circle cx="{w*0.6+22:.0f}" cy="{h*0.33-14:.0f}" r="40" fill="#0E1F5C"/>'
            + "".join(f'<circle cx="{a}" cy="{b}" r="4" fill="#FFF"/>' for a, b in [(40, 60), (90, 190), (170, 220), (60, 140)]) + '</g>')
    return grp(f'<rect width="{w}" height="{h}" fill="url(#sky)"/><rect width="{w}" height="{h}" fill="#0E1F5C" opacity="{night:.2f}"/>{sun}{moon}'
               f'<rect width="{w}" height="{h}" fill="none" stroke="#DCE8FF" stroke-width="16"/><line x1="{w/2}" y1="0" x2="{w/2}" y2="{h}" stroke="#DCE8FF" stroke-width="10"/>'
               f'<line x1="0" y1="{h/2}" x2="{w}" y2="{h/2}" stroke="#DCE8FF" stroke-width="10"/><rect x="-24" y="{h}" width="{w+48}" height="18" rx="6" fill="#DCE8FF"/>', x, y)
def bed(x, y, neat=1.0, night=0.0):
    messy = ('<path d="M20,-70 Q80,-110 140,-74 Q200,-120 260,-80 Q330,-112 380,-70 L392,10 L10,10 Z" fill="#E86A8A" stroke="#7A2440" stroke-width="5"/>'
             '<path d="M70,-70 Q120,-40 170,-72 M230,-78 Q280,-44 330,-74" fill="none" stroke="#B5456A" stroke-width="5"/>')
    tidy = '<rect x="10" y="-62" width="382" height="72" rx="16" fill="#6FA0F2" stroke="#1E3F95" stroke-width="5"/><rect x="150" y="-62" width="242" height="18" fill="#DCE8FF"/>'
    pil = grp('<rect x="-50" y="-28" width="100" height="56" rx="24" fill="#F4F6FF" stroke="#9AA8D0" stroke-width="5"/>', 70, -86, 1, 1, lerp(-18, 0, neat))
    return grp(f'<rect x="-10" y="-200" width="34" height="230" rx="8" fill="#10296E"/><rect x="0" y="0" width="400" height="60" rx="10" fill="#10296E"/>'
               f'<rect x="10" y="-30" width="382" height="40" rx="12" fill="#DCE8FF"/>{pil}'
               f'<g opacity="{1-neat:.2f}">{messy}</g><g opacity="{neat:.2f}">{tidy}</g>'
               f'<rect x="20" y="60" width="26" height="40" fill="#0A1C54"/><rect x="360" y="60" width="26" height="40" fill="#0A1C54"/>', x, y)
def dresser(x, y, out=0.0):
    d = '<rect x="0" y="-260" width="240" height="260" rx="10" fill="#1B3C93" stroke="#0A1C54" stroke-width="6"/>'
    for k in range(3):
        oy = -246 + k * 82 + (out * 14 if k == 1 else 0); sc = 1 + (out * 0.08 if k == 1 else 0)
        d += grp(f'<rect x="-104" y="0" width="208" height="70" rx="8" fill="#2F5FC4" stroke="#0A1C54" stroke-width="5"/><circle cx="0" cy="35" r="9" fill="{YEL}"/>', 120, oy, sc)
    return grp(d + '<rect x="10" y="0" width="20" height="26" fill="#0A1C54"/><rect x="210" y="0" width="20" height="26" fill="#0A1C54"/>', x, y)
CLOTH = ["#E8263A", "#22AA64", "#F07918", "#B98CFF", "#F4F1E8", "#FFC83B", "#FF6B8A"]
def clothes_pile(n, t, fly=0.0):
    s = ""
    for k in range(n):
        rnd = random.Random(k * 7)
        dx, dy = rnd.uniform(-50, 50), -k * 26
        if fly > 0:
            dx += fly * rnd.uniform(-600, 600); dy -= fly * rnd.uniform(300, 900) - 1400 * fly * fly
        wob = math.sin(t * 5 + k) * 3 * (1 + k * 0.3)
        s += grp(f'<path d="M-60,0 Q-70,-30 -30,-34 Q0,-50 30,-34 Q74,-30 62,0 Q0,16 -60,0 Z" fill="{CLOTH[k%7]}" stroke="#0A1C54" stroke-width="4"/>',
                 dx, dy, 1, 1 - fly * 0.6, wob + fly * rnd.uniform(-300, 300))
    return s
def chair(x, y, pile=0, t=0, fly=0.0):
    c = ('<rect x="0" y="-330" width="22" height="440" rx="6" fill="#0A1C54"/><rect x="0" y="-12" width="190" height="26" rx="6" fill="#0A1C54"/>'
         '<rect x="170" y="0" width="20" height="110" fill="#0A1C54"/><rect x="20" y="10" width="18" height="100" fill="#0A1C54"/>')
    return grp(c + grp(clothes_pile(pile, t, fly), 100, -20), x, y)
def floor_mess(a, t):
    if a <= 0: return ""
    s = ""
    for k, (x, y, kind) in enumerate([(130, 1700, 0), (300, 1810, 1), (840, 1760, 0), (980, 1650, 2), (700, 1860, 1), (200, 1560, 2), (900, 1880, 0)]):
        if kind == 0:
            s += grp(f'<path d="M-60,0 Q-70,-28 -26,-30 Q0,-46 30,-30 Q70,-28 60,0 Q0,14 -60,0 Z" fill="{CLOTH[k%7]}" stroke="#0A1C54" stroke-width="4"/>', x, y, 1, a, k * 20)
        elif kind == 1:
            s += grp('<rect x="-34" y="-44" width="68" height="88" fill="#F4F6FF" stroke="#9AA8D0" stroke-width="4"/><path d="M-20,-20 H20 M-20,0 H20 M-20,20 H10" stroke="#9AA8D0" stroke-width="4"/>', x, y, 1, a, -25 + k * 9)
        else:
            s += grp(f'<path d="M-18,-40 L18,-40 L14,20 L-14,20 Z" fill="{RED}" stroke="#7A140C" stroke-width="4"/><rect x="-18" y="-40" width="36" height="8" fill="#FFF"/>', x, y, 1, a, 80 if k % 2 else 0)
    return s
def city(scroll):
    s = f'<rect width="1080" height="1920" fill="url(#wall)"/>'
    for layer, (col, win, sp, base, hmin) in enumerate([("#3F7FEF", "#7FB0FF", 0.35, 1180, 380), ("#2C62CF", "#9CC8FF", 0.7, 1230, 240)]):
        rnd = random.Random(layer)
        x = -((scroll * sp) % 1600) - 200
        blds = [(rnd.uniform(150, 230), rnd.uniform(hmin, hmin + 420)) for _ in range(12)]
        k = 0
        while x < 1300:
            bw, bh = blds[k % 12]
            s += f'<rect x="{x:.0f}" y="{base-bh:.0f}" width="{bw:.0f}" height="{bh+10:.0f}" rx="8" fill="{col}"/>'
            for wy in range(int(base - bh + 30), base - 40, 70):
                for wx in range(int(x + 22), int(x + bw - 40), 56):
                    s += f'<rect x="{wx}" y="{wy}" width="30" height="40" rx="4" fill="{win}" opacity="0.7"/>'
            x += bw + 30; k += 1
    tx = -((scroll * 1.0) % 520)
    trees = "".join(f'<rect x="{tx+i*520+90:.0f}" y="1130" width="22" height="130" fill="#0A1C54"/><circle cx="{tx+i*520+101:.0f}" cy="1110" r="80" fill="#1FA06A" stroke="#0E6A44" stroke-width="6"/>' for i in range(4))
    s += trees
    s += f'<rect y="1250" width="1080" height="500" fill="#5B7FCC"/><rect y="1250" width="1080" height="16" fill="#9CB6EE"/>'
    s += "".join(f'<line x1="{(i*160 - scroll) % 1280 - 100:.0f}" y1="1262" x2="{(i*160 - scroll) % 1280 - 160:.0f}" y2="1750" stroke="#4A6DB8" stroke-width="5"/>' for i in range(9))
    s += f'<rect y="1750" width="1080" height="170" fill="#16255A"/>' + "".join(f'<rect x="{(i*240 - scroll*1.0) % 1440 - 200:.0f}" y="1830" width="130" height="16" fill="#F4F1E8"/>' for i in range(7))
    return s

# ------------------------------------------------------------------ TIA (código da skill)
_SIDE_AB = [None]
def boca_lado(x, y, expressao, w=10):
    """Adaptação só da boca de perfil: abre e fecha com a fala, mesmo estilo vetorial inflado."""
    a = _SIDE_AB[0]
    if a is None:
        return f'<path d="M{x-w},{y} Q{x-2},{y+9} {x+w*0.6},{y-3}" fill="none" stroke="{tn.C["boca"]}" stroke-width="4.5" stroke-linecap="round"/>'
    ry = 2.0 + 7.5 * a; rx = 5.5 + 2.0 * a
    return (f'<ellipse cx="{x+1}" cy="{y+2+ry*0.25:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{tn.C["boca"]}"/>'
            f'<ellipse cx="{x+2}" cy="{y+2+ry*0.7:.1f}" rx="{rx*0.5:.1f}" ry="{max(0.6, ry*0.25):.1f}" fill="#C0483A" opacity="{min(1, a*1.5):.2f}"/>')
tn.boca = boca_lado

def tia_inner(vista, pose, expr, ab):
    _SIDE_AB[0] = ab if vista == "lado" else None
    e = expr
    if vista == "lado" and ab is not None and e == "feliz": e = "falando"
    s = tn.tia_svg(vista, pose, e, abertura=ab if vista == "frente" else None)
    return s[s.index(">") + 1:s.rindex("</svg>")]

MODE, FRAME, CALL, REC, SMOOTH = ["play"], [0], [0], [], {}
def segment(t):
    best = "A"
    for k_, v_ in CUTS.items():
        if v_ <= t and v_ >= CUTS.get(best, -1): best = k_
    return best

def tia(t, vista, pose, cx=540, foot=1660, k=1.38, expr="feliz", ab="auto", flip=False, extra="", breathe=True, shadow=True, rot=None):
    idx = CALL[0]; CALL[0] += 1
    if vista == "frente" and rot is None:
        full = dict(tn.POSE_FRENTE, **pose)
        if MODE[0] == "record":
            REC.append((FRAME[0], idx, segment(t) + str(idx), full)); return ""
        pose = SMOOTH.get((FRAME[0], idx), full)
    elif MODE[0] == "record":
        return ""
    if callable(extra): extra = extra(pose)
    if ab == "auto": ab = mouth(t)
    inner = tia_inner(vista, pose, expr, ab)
    if not shadow: inner = inner.replace('<ellipse cx="200" cy="866" rx="120" ry="12" fill="#000" opacity="0.18"/>', "")
    inner += extra
    if rot:  # (wx, wy, R, pivx, pivy)
        wx, wy, R, px, py = rot
        return f'<g transform="translate({wx:.1f},{wy:.1f}) rotate({R:.2f}) scale({k}) translate({-px},{-py})">{inner}</g>'
    by = 1 + (0.007 * math.sin(2 * math.pi * t / 3.4) if breathe else 0)
    sx = -k if flip else k
    sway = 0.5 * math.sin(2 * math.pi * t / 4.6) if vista == "frente" else 0
    return f'<g transform="translate({cx:.1f},{foot:.1f}) rotate({sway:.3f}) scale({sx:.4f},{k*by:.4f}) translate(-200,-850)">{inner}</g>'

def tia_xy(x, y, cx=540, foot=1660, k=1.38):  # coordenada da Tia -> tela
    return cx + (x - 200) * k, foot + (y - 850) * k

def hand_front(p, lado):
    hx, hy = 200, 505
    sx, sgn = (hx - 102, -1) if lado == "e" else (hx + 102, 1)
    o = p["ombro_" + lado] * sgn; c = max(-120, min(150, p["cotovelo_" + lado])) * sgn
    ex, ey = tn._pt(sx, hy - 196, o, 118)
    return tn._pt(ex, ey, o + c, 108)

def front_pose(t, **over):
    """Pose de frente viva: respiração, balanço sutil e batidas de gesto com a energia da fala."""
    sp = speech(t)
    p = dict(ombro_e=10 + 2.5 * math.sin(2 * math.pi * t / 3.3) + 5 * sp, cotovelo_e=6 + 14 * sp + 3 * math.sin(t * 2.1),
             ombro_d=10 + 2.5 * math.sin(2 * math.pi * t / 3.3 + 1.3) + 4 * sp, cotovelo_d=6 + 10 * sp + 3 * math.sin(t * 1.7 + 1),
             perna_e=3, perna_d=3)
    for kk, v in over.items(): p[kk] = v
    return p
def blend(base, target, w):
    return {k: lerp(base[k], target.get(k, base[k]), w) for k in base}

WALK_F, WALK_K = 0.85, 1.3
def walk_pose(ph):
    s, c = math.sin(ph), math.cos(ph)
    return dict(tronco=7 + 1.2 * math.cos(2 * ph), coxa_f=22 * s, joelho_f=-(5 + 48 * max(0, c) ** 2), coxa_t=-22 * s,
                joelho_t=-(5 + 48 * max(0, -c) ** 2), ombro_f=-18 * s, cotovelo_f=50 + 10 * s, ombro_t=18 * s, cotovelo_t=50 - 10 * s)
def _ankles(p):
    a = []
    for hxx, hyy, co, jo in ((210, 511, p["coxa_f"], p["joelho_f"]), (196, 499, p["coxa_t"], p["joelho_t"])):
        kx, ky = tn._pt(hxx, hyy, co, 165); a.append(tn._pt(kx, ky, co + jo, 160))
    return a
def walk_foot(ph):  # desloca o corpo para o pé de apoio ficar sempre no chão
    return (836 - max(y for _, y in _ankles(walk_pose(ph)))) * WALK_K
_SCROLL = []
def walk_scroll(t):  # o chão anda exatamente o que o pé de apoio empurra (sem patinar)
    if not _SCROLL:
        acc, dt = 0.0, 1 / 240
        prev = _ankles(walk_pose(0))
        for i in range(int(25 / dt)):
            ph = 2 * math.pi * WALK_F * (i + 1) * dt
            cur = _ankles(walk_pose(ph))
            st = 0 if cur[0][1] >= cur[1][1] else 1
            acc += max(0.0, prev[st][0] - cur[st][0]) * WALK_K
            _SCROLL.append(acc); prev = cur
    i = int(t * 240)
    return _SCROLL[min(max(i, 0), len(_SCROLL) - 1)]

def pushup(t, t0, cx=560, floor=1640, k=1.25):
    """Flexão de lado com IK: mãos fixas no chão, corpo reto girando no pé."""
    rep = (t - t0) / 0.9
    up = 0.5 + 0.5 * math.cos(2 * math.pi * rep)
    elev = lerp(6, 19, eio(up))
    R = 90 - elev
    piv = (214, 850)
    pw = (110, floor)
    rr = math.radians(R)
    def W(p):
        dx, dy = (p[0] - piv[0]) * k, (p[1] - piv[1]) * k
        return pw[0] + dx * math.cos(rr) - dy * math.sin(rr), pw[1] + dx * math.sin(rr) + dy * math.cos(rr)
    sh = (204, 313)
    shw = W(sh)
    # mão fixa no chão abaixo do ombro na posição alta
    rr0 = math.radians(90 - 19)
    shx_top = pw[0] + (sh[0] - piv[0]) * k * math.cos(rr0) - (sh[1] - piv[1]) * k * math.sin(rr0)
    hand = (shx_top + 10, floor - 18)
    dx, dy = (hand[0] - shw[0]) / k, (hand[1] - shw[1]) / k
    d = min(math.hypot(dx, dy), 118 + 118 - 1)
    aw = math.degrees(math.atan2(dx, dy))
    alpha = math.degrees(math.acos(cl((118 ** 2 + d ** 2 - 118 ** 2) / (2 * 118 * d))))
    cot = 180 - math.degrees(math.acos(max(-1, min(1, (118 ** 2 + 118 ** 2 - d ** 2) / (2 * 118 * 118)))))
    up_arm = aw - alpha + R
    pose = dict(tronco=0, coxa_f=0, joelho_f=0, coxa_t=0, joelho_t=0, ombro_f=up_arm, cotovelo_f=cot, ombro_t=up_arm - 4, cotovelo_t=cot)
    return tia(t, "lado", pose, k=k, rot=(pw[0], pw[1], R, piv[0], piv[1]), shadow=False), up

# ------------------------------------------------------------------ HUD
def calendar(cell, state_fn, labels=True):
    g = cell * 0.18; s = ""
    for r in range(5):
        for c in range(7):
            i = r * 7 + c
            if i >= 30: break
            st = state_fn(i)
            x, y = c * (cell + g), r * (cell + g)
            col = {0: "#F4F6FF", 1: YEL, 2: GREEN, 3: RED}[st[0]]
            sc = st[1] if len(st) > 1 else 1
            inner = f'<rect x="{-cell/2:.1f}" y="{-cell/2:.1f}" width="{cell}" height="{cell}" rx="{cell*0.18:.1f}" fill="{col}" stroke="#FFF" stroke-width="{max(2, cell*0.06):.1f}"/>'
            if st[0] == 2: inner += f'<path d="M{-cell*.25:.1f},0 L{-cell*.06:.1f},{cell*.2:.1f} L{cell*.27:.1f},{-cell*.2:.1f}" fill="none" stroke="#FFF" stroke-width="{cell*.12:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
            if st[0] == 3: inner += f'<path d="M{-cell*.2:.1f},{-cell*.2:.1f} L{cell*.2:.1f},{cell*.2:.1f} M{cell*.2:.1f},{-cell*.2:.1f} L{-cell*.2:.1f},{cell*.2:.1f}" stroke="#FFF" stroke-width="{cell*.12:.1f}" stroke-linecap="round"/>'
            s += grp(inner, x + cell / 2, y + cell / 2, sc)
        if labels and r < 4:
            s += f'<circle cx="{-cell*0.75:.1f}" cy="{r*(cell+g)+cell/2:.1f}" r="{cell*0.38:.1f}" fill="{NAVY}" stroke="#FFF" stroke-width="3"/>' + txt(-cell * 0.75, r * (cell + g) + cell / 2 + 1, str(r + 1), cell * 0.5, "#FFF")
    return s
def CAL_W(cell): return 7 * cell + 6 * cell * 0.18
def cal_card(cell, state_fn, cx, cy, sc=1.0, op=1.0):
    """Calendário médio: cabeçalho vermelho "30 DIAS", dias numerados, linhas = semanas. Centrado em (cx, cy)."""
    g = cell * 0.18
    gw_, gh_ = CAL_W(cell), 5 * cell + 4 * g
    x0, y0 = -cell * 1.35, -cell * 1.5
    w, h = gw_ - x0 + cell * 0.3, gh_ - y0 + cell * 0.3
    hd = cell * 1.15
    nums = ""
    for i in range(30):
        st = state_fn(i)
        if st[0] in (0, 1) and (len(st) < 2 or st[1] > 0.3):
            r, c = divmod(i, 7)
            nums += txt(c * (cell + g) + cell / 2, r * (cell + g) + cell / 2 + 1, str(i + 1), cell * 0.42, NAVY, op=min(1, st[1] if len(st) > 1 else 1))
    rings = "".join(f'<rect x="{x0 + w*f - cell*0.1:.1f}" y="{y0 - cell*0.25:.1f}" width="{cell*0.2:.1f}" height="{cell*0.5:.1f}" rx="{cell*0.1:.1f}" fill="#DCE8FF" stroke="{NAVY}" stroke-width="3"/>' for f in (0.25, 0.75))
    card = (f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{cell*0.35:.1f}" fill="{NAVY}" stroke="#FFF" stroke-width="{max(3, cell*0.1):.1f}"/>'
            f'<path d="M{x0:.1f},{y0+hd:.1f} V{y0+cell*0.35:.1f} Q{x0:.1f},{y0:.1f} {x0+cell*0.35:.1f},{y0:.1f} H{x0+w-cell*0.35:.1f} Q{x0+w:.1f},{y0:.1f} {x0+w:.1f},{y0+cell*0.35:.1f} V{y0+hd:.1f} Z" fill="{RED}" stroke="#FFF" stroke-width="{max(3, cell*0.1):.1f}"/>'
            + rings + txt(x0 + w / 2, y0 + hd / 2 + 1, "30 DIAS", cell * 0.62, "#FFFFFF") + calendar(cell, state_fn) + nums)
    return grp(grp(card, -(x0 + w / 2), -(y0 + h / 2)), cx, cy, sc, op)

def subtitle(t):
    for i, (w, s, e) in enumerate(WORDS):
        nxt = WORDS[i + 1][1] if i + 1 < len(WORDS) else 99
        end = nxt if nxt - e < 0.35 else e + 0.12
        if s <= t < end:
            word = w.strip(",.!?:")
            word = word[:1].upper() + word[1:]
            key = w.lower() in KEY or w.lower().strip(",.!?:") in KEY
            size = 62
            wpx = tw(word, size) + 48
            sc = lerp(0.9, 1.0, eio(prog(t, s, 0.1)))
            box = (f'<rect x="{-wpx/2:.1f}" y="-38" width="{wpx:.1f}" height="76" rx="14" fill="{CAP}"/>' + txt(0, 2, word, size, ORANGE if key else INK))
            return grp(box, 540, 1398, sc)
    return ""

# ------------------------------------------------------------------ CENAS
CUTS = {k: CUT(i) for k, i in dict(B=20, B2=25, B3=27, B4=34, C=39, D=49, E=63, F=70, G=78, H=86, I=108, J=123, K=125, L=130, M=132, N=141, O=156).items()}
WEEK_OF = [("B", 1), ("D", 2), ("G", 3), ("I", 4)]
TITLES = [("B", "N", "Organize seu sono", 1), ("D", "G", "Organize seu espaço", 2), ("G", "I", "Elimine um mau hábito", 3), ("I", "N", "Cumpra uma promessa", 4)]

def cal_state_week(t, week):
    def f(i):
        r = i // 7
        if r < week - 1: return (2,)
        if r == week - 1:
            if week == 4 and t > WS(118):  # "Algo pequeno todos os dias": marca um por um
                n = int((t - WS(118)) / 0.17)
                if i - r * 7 < n: return (2, eob(prog(t, WS(118) + (i - r * 7) * 0.17, 0.25)))
            return (1,)
        return (0,)
    return f

def hud(t):
    s = ""
    # título fixo + semana + calendário mini
    for a, b, title, wk in TITLES:
        ta, tb = CUTS[a], CUTS[b]
        if ta <= t < tb:
            sc, o = show(t, ta + 0.05, 99)
            s += grp(pill(title, 40, "#FFFFFF", INK, border=INK, bw=3, caps=False), 540, 172, sc, o)
            sc2 = eob(prog(t, ta + 0.1, 0.35))
            s += grp(pill(f"Semana {wk}", 40, WEEK, "#FFFFFF"), 50 + (tw(f"SEMANA {wk}", 40) + 52) / 2, 330, sc2, 1, lerp(-8, 0, sc2))
    if CUTS["B"] <= t < CUTS["N"]:
        wk = 1 + sum(t >= CUTS[k] for k in ("D", "G", "I"))
        cell = 30
        # transição do calendário grande (gancho) para o canto
        p = eio(prog(t, CUTS["B"], 0.55))
        cc = lerp(36, cell, p)
        s += cal_card(cc, cal_state_week(t, wk), lerp(865, 900, p), lerp(470, 365, p))
    return s

def scene(t):
    """Retorna (svg da câmera, svg do overlay, transformação da câmera)."""
    C = CUTS; cam = (1.0, 540, 960, 540, 960, 0, 0)  # escala, foco, destino, shake
    out = ""; ov = ""
    sp = speech(t)
    if t < C["B"]:  # ---------------- GANCHO
        out += room(0.15) + window(90, 330, night=0.2) + chair(800, 1180, 6, t) + floor_mess(1, t) + bed(-120, 1120, 0.0)
        p = front_pose(t)
        g1 = gw(t, 0.0, WS(16) - 0.1, 0.5, 0.45)  # mão na cabeça (sobrecarregada), desce antes do "Confia"
        p = blend(p, dict(ombro_d=150, cotovelo_d=125), g1)
        g2 = gw(t, WS(16) + 0.1, 99, 0.6)  # "Confia em mim": mão no peito + braço pra cima
        p = blend(p, dict(cotovelo_d=-95, ombro_d=25, ombro_e=150, cotovelo_e=20), g2)
        expr = "satisfeita" if WS(17) + 0.1 < t < WS(17) + 0.6 else "feliz"
        extra = ""
        if t < WS(17): extra += drop(272, 140, 1.0 + 0.1 * math.sin(t * 8))
        out += tia(t, "frente", p, expr=expr, extra=extra)
        # rabisco do caos sobre a cabeça, some no "Confia"
        sc = 1 - eob(prog(t, WS(17) - 0.05, 0.3)) if t > WS(17) - 0.05 else eob(prog(t, 0.15, 0.4))
        out += grp(scribble(120, t), 540, 470 + math.sin(t * 3) * 8, max(0, sc))
        ov += label(t, 0.25, WS(10) - 0.1, "Vida bagunçada", 300, 640, RED, tip=(430, 520))
        # "30 DIAS" carimbo
        if t >= WS(10):
            def st(i):
                r = i // 7
                tr = WS(13) + r * 0.28
                return (1, 1 + 0.15 * math.sin(math.pi * prog(t, tr, 0.25))) if t >= tr and r < 4 else (0, eob(prog(t, WS(10) + 0.15 + i * 0.012, 0.3)))
            ov += cal_card(36, st, 865, 470, eob(prog(t, WS(10), 0.3)), cl((t - WS(10)) / 0.08))
        ov += sparkles(540, 640, t, WS(17), 6)
        z = 1.35 - 0.35 * eob(prog(t, 0.0, 0.75))
        if t < WS(10): cam = (z, 540, 700, 540, 700 + (1 - z) * 0, 0, 0)
        sh = 0
        cam = (z if t < 1 else 1.0, 540, 760, 540, 760, sh * math.sin(t * 40), sh * math.cos(t * 33))
        if WS(17) - 0.1 < t:
            z2 = 1 + 0.08 * eob(prog(t, WS(17) - 0.1, 0.3))
            cam = (z2, 540, 760, 540, 760, 0, 0)
    elif t < C["C"]:  # ---------------- SEMANA 1: sono
        night = 1.0 if C["B2"] <= t < C["B3"] else (1 - eio(prog(t, C["B3"], 0.35)) if t >= C["B3"] else 0.15)
        if C["B"] <= t < C["B2"]: night = 0.15 + 0.85 * eio(prog(t, C["B2"] - 0.4, 0.4))
        out += room(night * 0.8) + window(80, 330, night=night) + grp(bed(0, 0, 1.0), 200, 1260, 1.6)
        out += grp('<rect x="0" y="-150" width="130" height="150" rx="10" fill="#1B3C93" stroke="#0A1C54" stroke-width="6"/>', 900, 1270)
        if t < C["B4"]: out += grp(phone(0.5, badge=True), 965, 1060, 0.55, 1, -8)
        if C["B2"] <= t < C["B3"]:  # deitada dormindo (de lado, girada), boca segue a fala
            out += tia(t, "lado", dict(tronco=0, coxa_f=0, joelho_f=-4, coxa_t=0, joelho_t=-4, ombro_f=8, cotovelo_f=20, ombro_t=-4, cotovelo_t=10),
                       k=0.9, expr="satisfeita", rot=(600, 1158 + math.sin(t * 2.2) * 3, -90, 200, 505), shadow=False)
            out += '<path d="M590,1100 Q660,1040 840,1060 L840,1214 L590,1214 Z" fill="#6FA0F2" stroke="#1E3F95" stroke-width="5"/>'
            out += zzz(250, 940, t)
            ov += grp(pill("22:30", 96, NAVY, YEL, border="#FFFFFF", bw=6, padx=40), 760, 560, *show(t, WS(25), 99))
        else:
            base = front_pose(t)
            if t >= C["B3"]:  # acorda espreguiçando (antecipação + overshoot)
                g = gw(t, C["B3"], WS(30), 0.5, 0.5)
                base = blend(base, dict(ombro_e=165, cotovelo_e=10, ombro_d=165, cotovelo_d=10), g)
                if t >= C["B4"]:  # "Nada de celular": dedo balançando
                    g2 = gw(t, C["B4"], C["C"] - 0.2)
                    base = blend(base, dict(ombro_d=100, cotovelo_d=60 + 18 * math.sin((t - C["B4"]) * 14)), g2)
            out += tia(t, "frente", base, cx=430)
        if C["B3"] <= t < C["B4"]:
            ov += grp(pill("6:30", 96, NAVY, YEL, border="#FFFFFF", bw=6, padx=40), 760, 560, *show(t, WS(27), 99))
            days = "STQQSSD"
            for i, d in enumerate(days):
                on = t >= WS(31) + i * 0.1
                sc = 1 + 0.25 * math.sin(math.pi * prog(t, WS(31) + i * 0.1, 0.2))
                ov += grp(f'<circle r="27" fill="{GREEN if on else NAVY}" stroke="#FFF" stroke-width="4"/>' + txt(0, 1, d, 30, "#FFF"), 600 + i * 66, 680, sc)
        if t >= C["B4"]:
            s_, o_ = show(t, WS(36) - 0.1, 99)
            ov += grp(phone(1.0) + grp(ban(120), 0, 0, eob(prog(t, WS(37), 0.25)), 1), 780, 650, s_, o_, -6)
        cam = (1.0 + 0.04 * prog(t, C["B"], 12), 540, 960, 540, 960, 0, 0)
        if C["B2"] <= t < C["B3"]: cam = (1.15, 560, 1100, 540, 1080, 0, 0)
    elif t < C["D"]:  # ---------------- 4 horas: close no rosto, bateria
        out += '<rect width="1080" height="1920" fill="url(#redbg)"/>'
        extra = ('<path d="M163,197 Q171,205 181,198 M219,198 Q229,205 237,197" fill="none" stroke="#5A2A6A" stroke-width="4" stroke-linecap="round" opacity="0.8"/>')
        bob = math.sin(t * 1.3) * 4
        out += tia(t, "frente", front_pose(t, ombro_e=12, ombro_d=12), cx=540, foot=1660 + bob, extra=extra)
        lvl = 0.12
        blink = 1 if (t * 3) % 1 < 0.6 else 0.35
        bat = (f'<rect x="-170" y="-80" width="320" height="160" rx="26" fill="#1A1020" stroke="#FFF" stroke-width="10"/><rect x="152" y="-34" width="28" height="68" rx="8" fill="#FFF"/>'
               f'<rect x="-152" y="-62" width="{284*lvl:.0f}" height="124" rx="12" fill="{RED}" opacity="{blink}"/>'
               f'<path d="M10,-56 L-30,8 L2,8 L-12,58 L36,-12 L4,-12 Z" fill="#FFF"/>')
        ov += grp(bat, 540, 330, *show(t, C["C"] + 0.05, 99))
        ov += grp(pill("4 horas", 52, RED, "#FFF"), 540, 500, *show(t, WS(45), 99))
        cam = (1.75 + 0.1 * prog(t, C["C"], 4), 540, 760, 540, 1020, 0, 0)
    elif t < C["G"]:  # ---------------- SEMANA 2: espaço
        mess = 1 - eio(prog(t, WS(69), 0.5)) * 0 if t < C["F"] else 0.0
        neat = eio(prog(t, WS(54), 0.45))
        fly = prog(t, WS(69), 0.7) if t >= WS(69) else 0
        out += room(0.1) + window(90, 320) + bed(-150, 1230, neat) + dresser(810, 1200, gw(t, WS(60) - 0.1, WS(63), 0.3, 0.3))
        out += chair(80, 1300, 7 if fly < 1 else 0, t, fly) if t >= C["E"] else chair(80, 1300, 7, t)
        out += floor_mess(1 - eio(prog(t, WS(70), 0.5)), t)
        if t < C["E"] or t >= C["F"]:
            p = front_pose(t)
            if t < C["E"]:
                g = gw(t, WS(54) - 0.15, WS(57), 0.35, 0.4)   # braço varre (arrumar cama)
                p = blend(p, dict(ombro_e=70 + 30 * math.sin((t - WS(54)) * 7), cotovelo_e=30), g)
                g2 = gw(t, WS(59) - 0.2, WS(62), 0.35, 0.4)   # aponta a gaveta
                p = blend(p, dict(ombro_d=85, cotovelo_d=10), g2)
            else:
                g = gw(t, WS(70), 99)
                p = blend(p, dict(ombro_e=150, cotovelo_e=125, ombro_d=150, cotovelo_d=125), g)  # mãos na cabeça
            out += tia(t, "frente", p, cx=540)
            if t >= C["F"]:
                sc = eob(prog(t, WS(72), 0.35)) * (1 + 0.5 * eob(prog(t, WS(76), 0.4)))
                out += grp(scribble(110, t, 9), 540, 520, sc)
                ov += label(t, WS(76), 99, "Mente bagunçada", 540, 760, RED)
        if C["E"] <= t < C["F"]:
            out += tia(t, "frente", front_pose(t, ombro_d=95, cotovelo_d=0), cx=700, k=1.2, foot=1640)
            ov += label(t, WS(65), WS(69), "A cadeira!", 300, 620, RED, 44, tip=(200, 980))
            ov += sparkles(180, 1100, t, WS(69) + 0.4, 6)
            if t > WS(69) + 0.45: ov += grp(check(1.6), 200, 900, eob(prog(t, WS(69) + 0.45, 0.3)))
        if t < C["E"]:
            ov += sparkles(0, 1140, t, WS(54) + 0.3, 6, 200)
            ov += label(t, WS(60), C["E"], "1 gaveta / dia", 820, 830, GREEN, tip=(930, 1010))
            ov += label(t, WS(54), C["E"], "Cama feita", 200, 820, GREEN, tip=(140, 1100))
        cam = (1.0, 540, 960, 540, 960, 0, 0)
        if C["E"] <= t < C["F"]:  # zoom seco na cadeira com tremida
            z = 1 + 0.55 * eob(prog(t, C["E"], 0.3))
            shk = 3 * math.exp(-(t - C["E"]) * 8)
            cam = (z, 260, 1180, 420, 1060, shk * math.sin(t * 38), shk * math.cos(t * 31))
        if t >= C["F"]: cam = (1.0 + 0.1 * eio(prog(t, WS(76), 0.5)), 540, 700, 540, 700, 0, 0)
    elif t < C["I"]:  # ---------------- SEMANA 3: celular -> caminhada
        if t < C["H"]:
            out += room(0.2) + window(90, 330) + '<rect x="560" y="900" width="460" height="300" rx="40" fill="#1B3C93" stroke="#0A1C54" stroke-width="6"/>'
            p = front_pose(t, ombro_e=22, cotovelo_e=-112, ombro_d=22, cotovelo_d=-112)
            def held(pp):
                hx1, hy1 = hand_front(pp, "e"); hx2, hy2 = hand_front(pp, "d")
                px, py = (hx1 + hx2) / 2, (hy1 + hy2) / 2 - 40
                return ('<circle cx="{:.0f}" cy="{:.0f}" r="110" fill="#7FD0FF" opacity="0.25"/>'.format(px, py - 60)
                        + grp(phone(0.8 + 0.2 * math.sin(t * 9), feed_off=t * 90), px, py, 0.5))
            out += tia(t, "frente", p, extra=held)
            for i, (bx, by) in enumerate([(310, 600), (770, 560), (260, 820), (820, 800)]):
                tt = C["G"] + 0.3 + i * 0.35
                ov += grp(f'<rect x="-70" y="-34" width="140" height="68" rx="20" fill="#FFF" stroke="{NAVY}" stroke-width="4"/><circle cx="-36" cy="0" r="16" fill="{RED}"/><rect x="-10" y="-10" width="60" height="10" rx="5" fill="#C9CDD8"/><rect x="-10" y="6" width="40" height="10" rx="5" fill="#C9CDD8"/>',
                          bx, by + math.sin(t * 3 + i) * 6, *show(t, tt, WS(84) - 0.1))
            ov += grp(f'<rect x="-95" y="-105" width="190" height="210" rx="28" fill="#FFFFFF" stroke="{NAVY}" stroke-width="6"/>' + txt(0, -18, "1", 120, NAVY) + txt(0, 66, "SÓ UM", 38, RED), 870, 600, *show(t, WS(84), 99))
            cam = (1.05 + 0.05 * prog(t, C["G"], 4), 540, 1000, 540, 1000, 0, 0)
        else:
            out += city(walk_scroll(t - C["H"]))
            ph = (t - C["H"]) * 2 * math.pi * WALK_F
            p = walk_pose(ph)
            out += tia(t, "lado", p, cx=520, foot=1700 + walk_foot(ph), k=WALK_K)
            # tentações: celulares voando em volta
            if t >= WS(96) - 0.2:
                for i, (bx, by) in enumerate([(200, 700), (880, 640), (160, 1050), (900, 1000), (540, 470)]):
                    t0 = WS(96) - 0.2 + i * 0.18; t1 = WS(106) + i * 0.08
                    s_, o_ = show(t, t0, t1, 0.3, 0.12)
                    ov += grp(phone(1, True, t * 60), bx + math.sin(t * 2 + i) * 20, by + math.cos(t * 2.6 + i) * 18, 0.6 * s_, o_, math.sin(t * 3 + i) * 12)
                    if t >= t1: ov += sparkle(bx, by, t, t1, 1.2)
            mm = int(lerp(0, 10, cl((t - WS(92)) / 2.0))) if t > WS(92) else 0
            ss = int(((t - C["H"]) * 37) % 60) if mm < 10 else 0
            ov += grp(pill(f"{mm:02d}:{ss:02d} min", 64, NAVY, "#7CFF9C", padx=34), 540, 470, *show(t, WS(92) - 0.1, WS(96) - 0.3))
            ov += label(t, WS(95), WS(96) - 0.3, "Caminhada", 540, 590, GREEN)
            if t >= WS(100):
                ov += label(t, WS(100), WS(104) - 0.1, "+ força de vontade", 540, 560, "#6B5BD2", 40)
                ov += grp(xmark(1.1), 880, 560, *show(t, WS(103), WS(104) - 0.1))
            ov += label(t, WS(106), 99, "Menos tentações", 540, 560, GREEN, 44)
            cam = (1.0, 540, 960, 540, 960, 0, 0)
    elif t < C["N"]:  # ---------------- SEMANA 4
        out += room(0.1) + window(90, 330) + chair(830, 1280, 0, t)
        if t < C["J"]:  # promessa: mão no peito + juramento
            p = front_pose(t)
            g = gw(t, WS(110) - 0.2, 99)
            p = blend(p, dict(ombro_d=25, cotovelo_d=-100, ombro_e=120, cotovelo_e=55), g)
            out += tia(t, "frente", p)
            heart = '<path d="M0,30 C-60,-10 -40,-60 0,-30 C40,-60 60,-10 0,30 Z" fill="#FF4D6D" stroke="#FFF" stroke-width="6"/>'
            ov += grp(heart, 700, 640 + math.sin(t * 4) * 6, *show(t, WS(112), 99))
            ov += label(t, WS(112), WS(118), "Promessa", 280, 520, "#6B5BD2", 44)
            ov += label(t, WS(119), 99, "Algo pequeno", 300, 520, GREEN, 44)
        elif t < C["K"]:  # flexões aceleradas com contador
            body, up = pushup(t, C["J"], floor=1600, k=1.22)
            out += '<rect x="40" y="1600" width="1000" height="26" rx="13" fill="#7B4FD0" stroke="#0A1C54" stroke-width="5"/>'
            out += body
            n = min(10, 1 + int((t - C["J"]) / ((C["K"] - C["J"]) / 10.5)))
            ov += grp(f'<rect x="-100" y="-100" width="200" height="200" rx="28" fill="{NAVY}" stroke="#FFF" stroke-width="6"/>' + txt(0, -16, str(n), 100, YEL) + txt(0, 62, "FLEXÕES", 30, "#FFF"), 860, 600, 1 + 0.05 * math.sin(math.pi * (((t - C["J"]) * 10.5 / (C["K"] - C["J"])) % 1)))
            ov += grp(pill("▶▶ x4", 40, NAVY, "#FFF"), 220, 560)
            for k_ in range(5):  # linhas de velocidade
                y_ = 1300 + k_ * 40
                ov += f'<line x1="{(t*2400 + k_*300) % 1300 - 200:.0f}" y1="{y_}" x2="{(t*2400 + k_*300) % 1300 - 60:.0f}" y2="{y_}" stroke="#FFF" stroke-width="6" opacity="0.35"/>'
        elif t < C["L"]:  # livro, 2 páginas
            p = front_pose(t, ombro_e=26, cotovelo_e=-100, ombro_d=26, cotovelo_d=-100)
            fl = [prog(t, WS(125), 0.35), prog(t, WS(126), 0.35)]
            pages = "".join(f'<path d="M0,-60 Q{lerp(80, -80, f):.0f},-70 {lerp(90, -90, f):.0f},-56 L{lerp(90, -90, f):.0f},56 Q{lerp(80, -80, f):.0f},44 0,60 Z" fill="#FFFFFF" stroke="#9AA8D0" stroke-width="3" opacity="{1 if 0 < f < 1 else 0}"/>' for f in fl)
            book = ('<path d="M0,-60 Q-50,-74 -96,-58 L-96,62 Q-50,46 0,62 Q50,46 96,62 L96,-58 Q50,-74 0,-60 Z" fill="#F4F1E8" stroke="#0A1C54" stroke-width="5"/>'
                    '<path d="M-80,-30 H-16 M-80,-6 H-16 M-80,18 H-26 M16,-30 H80 M16,-6 H80 M16,18 H70" stroke="#9AA8D0" stroke-width="4"/>' + pages)
            def held(pp, book=book):
                hx1, hy1 = hand_front(pp, "e"); hx2, hy2 = hand_front(pp, "d")
                return grp(book, (hx1 + hx2) / 2, (hy1 + hy2) / 2 - 50, 0.75)
            out += tia(t, "frente", p, extra=held)
            ov += label(t, WS(125), 99, "2 páginas", 540, 560, "#6B5BD2", 48)
        elif t < C["M"]:  # qualquer coisa: dar de ombros
            p = blend(front_pose(t), dict(ombro_e=38, cotovelo_e=105, ombro_d=38, cotovelo_d=105), gw(t, C["L"] - 0.05, 99, 0.3))
            out += tia(t, "frente", p)
            for i, (qx, qy, cc) in enumerate([(190, 540, "#E89A00"), (890, 540, "#FF4D6D"), (170, 760, GREEN)]):
                ov += grp(f'<circle r="44" fill="{cc}" stroke="#FFF" stroke-width="6"/>' + txt(0, 2, "?", 56, "#FFF"), qx, qy + math.sin(t * 2.5 + i) * 6, *show(t, C["L"] + i * 0.08, 99))
        else:  # confiança: duplo bíceps + medidor
            p = blend(front_pose(t), dict(ombro_e=90, cotovelo_e=95, ombro_d=90, cotovelo_d=95), gw(t, WS(132) - 0.05, 99, 0.45))
            out += tia(t, "frente", p, expr="satisfeita" if WS(140) < t else "feliz")
            f = eio(prog(t, WS(136), 1.4))
            meter = (f'<rect x="-300" y="-34" width="600" height="68" rx="34" fill="{NAVY}" stroke="#FFF" stroke-width="6"/>'
                     f'<rect x="-290" y="-24" width="{580*f:.0f}" height="48" rx="24" fill="{GREEN}"/>' + txt(0, 2, f"CONFIANÇA {int(f*100)}%", 36, "#FFF"))
            ov += grp(meter, 540, 520, *show(t, WS(135), 99))
            if f >= 1: ov += sparkles(540, 560, t, WS(136) + 1.4, 7, 260)
        cam = (1.0, 540, 960, 540, 960, 0, 0)
        pass
    elif t < C["O"]:  # ---------------- RESULTADO
        out += room(0.0) + window(90, 330)
        def st(i):
            tt = WS(141) + i * 0.03
            if i == 17 and t >= WS(147) - 0.1: return (3, eob(prog(t, WS(147) - 0.1, 0.3)))
            return (2, eob(prog(t, tt, 0.25))) if t >= tt else (0, 1)
        ov += cal_card(50, st, 540, 410)
        p = front_pose(t)
        g = gw(t, WS(150) - 0.2, 99)
        p = blend(p, dict(ombro_e=24, cotovelo_e=-106, ombro_d=24, cotovelo_d=-106), g)
        extra = ""
        if g > 0.3:
            ctrl = ('<path d="M-90,-30 Q-100,-50 -60,-50 L60,-50 Q100,-50 90,-30 L110,40 Q112,70 80,60 L40,20 L-40,20 L-80,60 Q-112,70 -110,40 Z" fill="#2A2A38" stroke="#0A0A10" stroke-width="5"/>'
                    '<circle cx="50" cy="-22" r="10" fill="#E8263A"/><circle cx="72" cy="-6" r="10" fill="#22AA64"/><path d="M-62,-22 H-34 M-48,-36 V-8" stroke="#DDD" stroke-width="8"/>')
            def extra(pp, ctrl=ctrl):
                hx1, hy1 = hand_front(pp, "e"); hx2, hy2 = hand_front(pp, "d")
                return grp(ctrl, (hx1 + hx2) / 2, (hy1 + hy2) / 2 - 20, 0.75 * eob(prog(t, WS(150), 0.3)), 1, math.sin(t * 2.5) * 3)
        out += tia(t, "frente", p, extra=extra, k=1.22, foot=1700)
        ov += label(t, WS(147), WS(149), "Não perfeito", 540, 700, RED, 44)
        ov += label(t, WS(152), 99, "No controle", 540, 700, GREEN, 48)
        ov += sparkles(540, 1000, t, WS(152) + 0.1, 6, 200)
        cam = (1.0, 540, 960, 540, 960, 0, 0)
    else:  # ---------------- CTA
        out += room(0.0) + window(90, 330)
        bin_ = ('<path d="M-60,-70 L60,-70 L48,80 L-48,80 Z" fill="#8C93A8" stroke="#0A1C54" stroke-width="6"/><rect x="-70" y="-90" width="140" height="22" rx="8" fill="#6B7390" stroke="#0A1C54" stroke-width="5"/>'
                '<path d="M-22,-40 V60 M0,-40 V60 M22,-40 V60" stroke="#6B7390" stroke-width="6"/>')
        p = front_pose(t)
        if t < WS(165) - 0.1:
            g = gw(t, C["O"], WS(164), 0.35, 0.3)
            p = blend(p, dict(ombro_d=55, cotovelo_d=70), g)
            def extra(pp):
                if t >= WS(164): return ""
                hx, hy = hand_front(pp, "d")
                return grp(phone(0.6, False, t * 120, grey=True), hx, hy - 60, 0.5)
            out += grp(bin_, 900, 1520, *show(t, WS(159), 99))
            if t >= WS(164):  # celular voa para o lixo
                f = prog(t, WS(164), 0.45)
                out += grp(phone(0.5, False, 0, True), lerp(760, 900, f), lerp(860, 1440, f) - 300 * math.sin(math.pi * f), 0.55, 1 - 0.8 * (f >= 1), f * 540)
            out += tia(t, "frente", p, extra=extra)
            ov += label(t, WS(159), WS(164), "Conteúdo inútil", 330, 620, "#6B7390")
        else:
            out += grp(bin_, 900, 1520, 1, 1 - prog(t, WS(165), 0.2))
            g = gw(t, WS(165) - 0.15, WS(170), 0.5, 0.5)  # tchauzinho
            p = blend(p, dict(ombro_d=140, cotovelo_d=28 + 16 * math.sin(2 * math.pi * 1.5 * (t - WS(165)))), g)
            g2 = gw(t, WS(171), 99, 0.55)
            p = blend(p, dict(ombro_e=90, cotovelo_e=95, ombro_d=90, cotovelo_d=95), g2)
            out += tia(t, "frente", p, expr="satisfeita" if t > WS(176) + 0.2 else "feliz")
            s_, o_ = show(t, WS(165) - 0.1, 99)
            ov += grp(f'<rect x="-1080" y="-50" width="2160" height="100" fill="{YEL}"/>' + txt(0, 2, "SIGA A TIA NASTÁCIA", 56, NAVY), 540, 196, 1, o_, -2)
            if t >= WS(166) + 0.1:  # confete caindo da faixa
                rnd = random.Random(5); ft = t - WS(166) - 0.1
                for i in range(46):
                    vx, vy = rnd.uniform(-420, 420), rnd.uniform(-60, 220)
                    x_ = 540 + vx * ft + math.sin(ft * 4 + i) * 18; y_ = 262 + vy * ft + 500 * ft * ft
                    if y_ < 2000:
                        ov += grp(f'<rect x="-10" y="-5" width="20" height="10" fill="{CLOTH[i%7]}"/>', x_, y_, 1.4, 1, ft * rnd.uniform(120, 420))
        cam = (1.0, 540, 960, 540, 960, 0, 0)
    return out, ov, cam

POSE_F0 = dict(tn.POSE_FRENTE)

def precompute():
    MODE[0] = "record"
    for n in range(NF):
        FRAME[0] = n; CALL[0] = 0; scene(n / FPS)
    MODE[0] = "play"
    w, z, sub = 2 * math.pi * 2.0, 0.78, 4
    dt = 1 / FPS / sub
    state, last = {}, {}
    for n, idx, track, pose in REC:
        if last.get(idx) != (track, n - 1):
            state[idx] = ({k_: v_ for k_, v_ in pose.items()}, {k_: 0.0 for k_ in pose})
        x, v = state[idx]
        for _ in range(sub):
            for k_ in pose:
                a = w * w * (pose[k_] - x[k_]) - 2 * z * w * v[k_]
                v[k_] += a * dt; x[k_] += v[k_] * dt
        SMOOTH[(n, idx)] = dict(x); last[idx] = (track, n)

def frame_svg(t):
    FRAME[0] = int(round(t * FPS)); CALL[0] = 0
    out, ov, (z, fx, fy, px, py, shx, shy) = scene(t)
    camt = f"translate({px+shx:.1f},{py+shy:.1f}) scale({z:.4f}) translate({-fx:.1f},{-fy:.1f})"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}'
            f'<rect width="{W}" height="{H}" fill="#1847A7"/><g transform="{camt}">{out}</g>'
            f'<rect width="{W}" height="{H}" fill="url(#vig)"/>{ov}{hud(t)}{subtitle(t)}</svg>')

def render_png(t, w=W):
    return cairosvg.svg2png(bytestring=frame_svg(t).encode(), output_width=w, output_height=int(w * 16 / 9))

# ------------------------------------------------------------------ SOM
def env_ad(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def noise(n, seed=0): return np.random.default_rng(seed).standard_normal(n)
def bp(x, lo, hi): b, a = sg.butter(2, [lo, hi], btype="band", fs=SR); return sg.lfilter(b, a, x)
def lp(x, f): b, a = sg.butter(2, f, fs=SR); return sg.lfilter(b, a, x)
def sweep(f0, f1, dur, wave=np.sin):
    n = int(dur * SR); f = np.geomspace(f0, f1, n); return wave(2 * np.pi * np.cumsum(f) / SR)
def sfx(kind, seed=0):
    if kind == "pop":
        n = int(.09 * SR); return sweep(1100, 380, .09) * env_ad(n, .002, .03) + 0.2 * bp(noise(n, seed), 1500, 5000) * env_ad(n, .001, .008)
    if kind == "whoosh":
        n = int(.42 * SR); x = noise(n, seed); out = np.zeros(n)
        for k in range(0, n, 512):
            fc = 300 * (12 ** (k / n)); seg = x[max(0, k - 1024):k + 512]
            out[k:k + 512] = bp(seg, fc, min(fc * 2.5, 20000))[-len(out[k:k + 512]):]
        return out * np.hanning(n) * 1.4
    if kind == "ding":
        n = int(.9 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 1568 * t) + .5 * np.sin(2 * np.pi * 2349 * t) + .25 * np.sin(2 * np.pi * 3136 * t)) * env_ad(n, .002, .28)
    if kind == "buzz":
        n = int(.32 * SR); t = np.arange(n) / SR
        return lp(np.sign(np.sin(2 * np.pi * 130 * t)) + np.sign(np.sin(2 * np.pi * 137 * t)), 1800) * 0.5 * np.minimum(1, (n - np.arange(n)) / 800) * np.minimum(1, np.arange(n) / 200)
    if kind == "click":
        n = int(.03 * SR); return bp(noise(n, seed), 1500, 7000) * env_ad(n, .0005, .004) + 0.5 * np.sin(2 * np.pi * 2200 * np.arange(n) / SR) * env_ad(n, .0005, .006)
    if kind == "tick":
        n = int(.02 * SR); return bp(noise(n, seed), 3000, 9000) * env_ad(n, .0003, .003) * 0.8
    if kind == "page":
        n = int(.28 * SR); fl = 0.6 + 0.4 * np.sin(2 * np.pi * 38 * np.arange(n) / SR)
        return bp(noise(n, seed), 1800, 7000) * np.hanning(n) * fl * 0.8
    if kind == "beep":
        n = int(.5 * SR); t = np.arange(n) / SR; g = ((t % .25) < .12).astype(float)
        return np.sin(2 * np.pi * 1046 * t) * lp(g, 300) * 0.6
    if kind == "hit":
        n = int(.5 * SR); return (sweep(140, 42, .5) * env_ad(n, .002, .18) + .3 * lp(noise(n, seed), 900) * env_ad(n, .001, .05)) * 1.3
    if kind == "scratch":
        n = int(.45 * SR); t = np.arange(n) / SR
        f = 900 + 700 * np.sin(2 * np.pi * 3.2 * t) * np.exp(-t * 2)
        return (bp(noise(n, seed), 600, 4000) * 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR))) * np.hanning(n) * 0.7
    if kind == "sparkle":
        n = int(.6 * SR); t = np.arange(n) / SR; out = np.zeros(n)
        for i, f in enumerate([2093, 2637, 3136, 4186]):
            k = int(i * .07 * SR); m = n - k; out[k:] += np.sin(2 * np.pi * f * t[:m]) * env_ad(m, .001, .12)
        return out * 0.5
    if kind == "boing":
        n = int(.5 * SR); t = np.arange(n) / SR; f = 180 + 200 * t / .5 + 40 * np.sin(2 * np.pi * 14 * t)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(n, .005, .25)
    if kind == "rise":
        n = int(1.4 * SR); return (sweep(260, 1100, 1.4) + .3 * sweep(390, 1650, 1.4)) * np.linspace(0.2, 1, n) * np.minimum(1, (n - np.arange(n)) / 2000) * 0.5
    if kind == "clunk":
        n = int(.5 * SR); t = np.arange(n) / SR
        return (.8 * sweep(180, 70, .5) * env_ad(n, .001, .08) + .3 * (np.sin(2 * np.pi * 820 * t) + np.sin(2 * np.pi * 1290 * t)) * env_ad(n, .001, .15))
    if kind == "fanfare":
        n = int(1.0 * SR); t = np.arange(n) / SR; out = np.zeros(n)
        for i, f in enumerate([523, 659, 784, 1047]):
            k = int(i * .09 * SR); m = n - k; ph = 2 * np.pi * f * t[:m]
            out[k:] += (2 / np.pi * np.arcsin(np.sin(ph))) * env_ad(m, .005, .35 if i == 3 else .12)
        return out * 0.6 + 0.3 * np.concatenate([sfx("pop", 3), np.zeros(n - int(.09 * SR))])
    if kind == "snore":
        n = int(1.2 * SR); t = np.arange(n) / SR
        return lp(noise(n, seed), 500) * (np.sin(np.pi * t / 1.2) ** 2) * 0.8
    if kind == "alarm":
        n = int(.6 * SR); t = np.arange(n) / SR; g = ((t % .1) < .05).astype(float)
        return np.sin(2 * np.pi * 1760 * t) * g * np.exp(-t * 1.5) * 0.6
    raise ValueError(kind)

def sfx_cues():
    C = CUTS; c = []
    a = c.append
    a((0.0, "whoosh", -4)); a((0.02, "hit", -2)); a((0.3, "pop", 0)); a((WS(10), "pop", 0)); a((WS(10) + 0.05, "page", -4))
    for r in range(4): a((WS(13) + r * 0.28, "tick", 0))
    a((WS(17), "sparkle", -2))
    a((C["B"], "whoosh", -6)); a((C["B"] + 0.1, "pop", -2)); a((C["B2"], "whoosh", -6)); a((WS(25) + 0.05, "pop", 0)); a((WS(25) + 0.3, "snore", -6))
    a((C["B3"], "alarm", -4)); a((WS(27) + 0.05, "pop", 0))
    for i in range(7): a((WS(31) + i * 0.1, "tick", -2))
    a((WS(36) - 0.1, "pop", 0)); a((WS(37), "buzz", -2))
    a((C["C"], "whoosh", -4)); a((C["C"] + 0.1, "beep", -4)); a((WS(45), "pop", 0))
    a((C["D"], "whoosh", -6)); a((C["D"] + 0.1, "pop", -2)); a((WS(54), "whoosh", -4)); a((WS(54) + 0.35, "sparkle", -4)); a((WS(60) - 0.1, "click", 0)); a((WS(60), "pop", 0))
    a((C["E"], "scratch", -2)); a((C["E"] + 0.05, "hit", -6)); a((WS(65), "pop", 0)); a((WS(69), "whoosh", -2)); a((WS(69) + 0.45, "ding", -4))
    a((WS(72), "pop", -2)); a((WS(76), "buzz", -6))
    a((C["G"], "whoosh", -6)); a((C["G"] + 0.1, "pop", -2))
    for i in range(4): a((C["G"] + 0.3 + i * 0.35, "pop", -4))
    a((WS(84), "hit", -2)); a((C["H"], "whoosh", -2)); a((WS(92) - 0.1, "pop", 0))
    for k in range(10): a((WS(92) + k * 0.2, "tick", -4))
    a((WS(95), "ding", -6))
    for i in range(5): a((WS(96) - 0.2 + i * 0.18, "pop", -4))
    a((WS(100), "pop", 0)); a((WS(103), "buzz", -2))
    for i in range(5): a((WS(106) + i * 0.08, "pop", -4))
    a((WS(106), "sparkle", -4))
    a((C["I"], "whoosh", -6)); a((C["I"] + 0.1, "pop", -2)); a((WS(112), "pop", 0))
    for i in range(7): a((WS(118) + i * 0.17, "tick", 0))
    a((C["J"], "whoosh", -4))
    for k in range(10): a((C["J"] + (k + 0.3) * (C["K"] - C["J"]) / 10.5, "click", -2))
    a((WS(125), "page", 0)); a((WS(126), "page", 0)); a((C["L"], "boing", -4)); a((WS(132), "whoosh", -6)); a((WS(135), "pop", 0)); a((WS(136), "rise", -4)); a((WS(136) + 1.4, "sparkle", -2))
    for i in range(0, 30, 3): a((WS(141) + i * 0.03, "tick", -2))
    a((WS(147) - 0.1, "buzz", -4)); a((WS(150), "pop", 0)); a((WS(152), "ding", -2))
    a((C["O"], "whoosh", -6)); a((WS(159), "pop", 0)); a((WS(164), "whoosh", -2)); a((WS(164) + 0.45, "clunk", 0))
    a((WS(165) - 0.1, "whoosh", -6)); a((WS(165), "pop", 0)); a((WS(166) + 0.1, "fanfare", -2))
    return c

def music(n):
    """Trilha quente e abafada (ré menor, ~86 BPM), igual ao clima do 3º vídeo: EP macio, sub-baixo, kick leve, tudo em passa-baixa."""
    bpm = 86; beat = 60 / bpm; t = np.arange(n) / SR; out = np.zeros(n)
    prog_ = [[50, 53, 57, 60, 64], [46, 50, 53, 57, 62], [43, 46, 50, 53, 57], [45, 49, 52, 55, 62]]  # Dm9 Bbmaj7 Gm7 A7
    roots = [38, 34, 31, 33]
    mid = lambda m: 440 * 2 ** ((m - 69) / 12)
    bar = 4 * beat
    nb = int(n / SR / bar) + 1
    for b in range(nb):
        ch = prog_[b % 4]; t0 = b * bar
        for k, hit in enumerate([0, 1.5, 2.5]):  # comping sincopado
            s0 = int((t0 + hit * beat) * SR); L = int(beat * (1.6 if k == 0 else 1.0) * SR)
            if s0 >= n: break
            L = min(L, n - s0); tt = np.arange(L) / SR
            e = np.minimum(1, tt / .012) * np.exp(-tt / (0.9 if k == 0 else 0.5))
            for m in ch:
                f = mid(m)
                out[s0:s0 + L] += (np.sin(2 * np.pi * f * tt) + .25 * np.sin(4 * np.pi * f * tt) * np.exp(-tt / .2)) * e * (0.11 if k == 0 else 0.07) * (1 + .15 * np.sin(2 * np.pi * 5 * tt))
        # baixo
        for hb in (0, 2.5):
            s0 = int((t0 + hb * beat) * SR); L = min(int(beat * 1.4 * SR), n - s0)
            if L <= 0: continue
            tt = np.arange(L) / SR; f = mid(roots[b % 4])
            out[s0:s0 + L] += np.sin(2 * np.pi * f * tt) * np.minimum(1, tt / .01) * np.exp(-tt / .6) * 0.5
        # kick macio + shaker bem baixo
        for kb in (0, 2):
            s0 = int((t0 + kb * beat) * SR); L = min(int(.3 * SR), n - s0)
            if L <= 0: continue
            tt = np.arange(L) / SR
            out[s0:s0 + L] += np.sin(2 * np.pi * np.cumsum(np.geomspace(110, 45, L)) / SR) * np.exp(-tt / .09) * 0.45
        for sb in range(8):
            s0 = int((t0 + sb * beat / 2) * SR); L = min(int(.05 * SR), n - s0)
            if L <= 0: continue
            out[s0:s0 + L] += bp(noise(L, b * 8 + sb), 3000, 8000) * env_ad(L, .002, .015) * (0.05 if sb % 2 else 0.025)
    out = lp(out, 1600)
    # estéreo leve
    d = int(0.012 * SR)
    L_, R_ = out, np.concatenate([np.zeros(d), out[:-d]])
    st = np.stack([L_, R_], 1)
    fo = int(0.5 * SR); st[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return st

def rms_db(x): return 10 * np.log10(np.mean(x ** 2) + 1e-12)

def build_audio(path):
    n = int(DUR * SR)
    v = np.zeros(n); v[:len(VOICE)] = VOICE
    act = np.repeat(VOICED, HOP)[:len(VOICE)]
    v_db = rms_db(VOICE[act[:len(VOICE)]])
    m = music(n)
    m *= 10 ** ((v_db - 14 - rms_db(m.mean(1))) / 20)            # música 14 dB abaixo da voz
    fx = np.zeros(n)
    for (tt, kind, gdb) in sfx_cues():
        x = sfx(kind, int(tt * 100))
        x = x / (np.sqrt(np.mean(x[np.abs(x) > 1e-4] ** 2)) + 1e-9)
        x *= 10 ** ((v_db - 13 + gdb) / 20)                       # efeitos ~12–15 dB abaixo da voz
        s0 = int(tt * SR); L = min(len(x), n - s0)
        if L > 0: fx[s0:s0 + L] += x[:L]
    mix = m + (v + fx)[:, None]
    fe = int(0.2 * SR); mix[-fe:] *= np.linspace(1, 0, fe)[:, None]
    mix /= np.abs(mix).max() * 1.05
    wavf.write(path, SR, mix.astype(np.float32))
    print("música -14 dB vs voz; voz rms", round(v_db, 1))

# ------------------------------------------------------------------ RENDER
def render_chunk(args):
    i0, i1, path = args
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for n in range(i0, i1):
        p.stdin.write(render_png(n / FPS))
    p.stdin.close(); p.wait()
    return path

def main():
    out_dir = os.path.join(HERE, "out"); os.makedirs(out_dir, exist_ok=True)
    precompute()
    if len(sys.argv) > 2 and sys.argv[1] == "preview":
        for ts in sys.argv[2].split(","):
            open(os.path.join(out_dir, f"p_{float(ts):05.2f}.png"), "wb").write(render_png(float(ts), 540))
        return
    from multiprocessing import Pool
    nproc = os.cpu_count() or 4
    step = math.ceil(NF / nproc)
    jobs = [(i, min(NF, i + step), os.path.join(out_dir, f"seg{k}.mp4")) for k, i in enumerate(range(0, NF, step))]
    build_audio(os.path.join(out_dir, "mix.wav"))
    with Pool(nproc) as pool: segs = pool.map(render_chunk, jobs)
    lst = os.path.join(out_dir, "list.txt")
    open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    mixw = os.path.join(out_dir, "mix.wav")
    meas = subprocess.run(["ffmpeg", "-i", mixw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=48000")
    final = os.path.join(out_dir, "tia_vida_em_ordem_30_dias.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", mixw, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", ln, "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest", "-movflags", "+faststart", final], check=True)
    print("OK", final)

if __name__ == "__main__":
    main()
