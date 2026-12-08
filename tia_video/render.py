"""Tia Nastácia — 'Alimentos que deixam você mais atraente'. Um único script: cenas + Tia (skill) +
legenda palavra a palavra + efeitos sonoros + trilha sintetizada + montagem ffmpeg."""
import json, math, os, sys, io, random, subprocess, wave
import numpy as np
from multiprocessing import Pool
import cairosvg
from PIL import Image, ImageEnhance, ImageFont
import tia_nastacia as T

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.dirname(HERE)
MP3 = sys.argv[1] if len(sys.argv) > 1 else ""
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(S, "tia_atraente.mp4")
FPS, W, H = 30, 1080, 1920
DUR = 65.0
NF = int(DUR * FPS)
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FONTX = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
_fonts = {}


def tw(txt, size, f=FONT):
    k = (size, f)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(f, size)
    return _fonts[k].getlength(txt)


# ---------------------------------------------------------------- tempo das palavras / boca
WORDS = json.load(open(os.path.join(S, "words.json")))
FIX = {"tele": "pele", "Nastásia": "Nastácia"}
WORDS = [[FIX.get(w, w), s, e] for w, s, e in WORDS]
WSTART = [w[1] for w in WORDS if w[0] != "–"]


def mouth_track():
    """Abertura da boca por quadro, a partir do envelope de sílabas do MP3 (None = calada)."""
    v = np.fromfile(os.path.join(S, "voz16k.f32"), np.float32)
    v = np.append(v[0], v[1:] - 0.9 * v[:-1])  # pré-ênfase: realça as consoantes/sílabas
    sr, win = 16000, 400
    env = []
    for n in range(NF):
        c = int(n / FPS * sr)
        seg = v[max(0, c - win // 2): c + win // 2]
        env.append(float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0)
    env = np.array(env)
    ref = np.percentile(env[env > 0], 95)
    x = env / ref
    o = np.clip((x - 0.10) / 0.8, 0, 1) ** 0.75
    silent = x < 0.07
    out = [None] * NF
    n = 0
    while n < NF:
        if silent[n]:
            m = n
            while m < NF and silent[m]:
                m += 1
            if m - n >= 5 or n == 0 or m == NF:  # pausa real: boca fechada
                pass
            else:
                for k in range(n, m):
                    out[k] = 0.0
            n = m
        else:
            out[n] = float(o[n])
            n += 1
    return out


# ---------------------------------------------------------------- easing
def cl(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, t):
    return a + (b - a) * t


def ease_io(t):
    t = cl(t)
    return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out_back(t, s=1.9):
    t = cl(t) - 1
    return 1 + t * t * ((s + 1) * t + s)


def ease_io_back(t, k=0.9):
    """antecipação + overshoot leve"""
    t = cl(t)
    c1 = 1.70158 * k
    c2 = c1 * 1.525
    if t < .5:
        return ((2 * t) ** 2 * ((c2 + 1) * 2 * t - c2)) / 2
    return ((2 * t - 2) ** 2 * ((c2 + 1) * (t * 2 - 2) + c2) + 2) / 2


def pop(t, t0, d=0.32):
    """escala de entrada com pop (0 antes de t0)"""
    if t < t0:
        return 0.0
    return ease_out_back((t - t0) / d, 2.6)


def fade(t, t0, t1, d=0.18):
    return cl((t - t0) / d) * cl((t1 - t) / d)


def spring(t, t0, f=3.2, damp=5.0):
    """oscilação amortecida após um impacto"""
    if t < t0:
        return 0.0
    u = t - t0
    return math.exp(-damp * u) * math.sin(2 * math.pi * f * u)


def pose_at(t, keys, base):
    cur = dict(base)
    for kt, kp, kd in keys:
        if t <= kt:
            break
        e = ease_io_back((t - kt) / kd)
        for k, v in kp.items():
            cur[k] = lerp(cur.get(k, 0), v, e)
    return cur


def word_beat(t, width=0.28):
    """pulso no início de cada palavra (repetição contínua no ritmo da fala)"""
    b = 0.0
    for ws in WSTART:
        if ws > t:
            break
        u = t - ws
        if u < width:
            b = max(b, math.sin(math.pi * u / width))
    return b


# ---------------------------------------------------------------- SVG helpers
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


def text(x, y, s, size, fill, anchor="middle", weight="bold", stroke=None, sw=0, fam="Inter"):
    st = f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" paint-order="stroke"' if stroke else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-weight="{weight}" font-size="{size}" '
            f'fill="{fill}" text-anchor="{anchor}"{st}>{esc(s)}</text>')


def grp(inner, tx=0, ty=0, sc=1.0, rot=0.0, op=1.0):
    if sc <= 0.001 or op <= 0.001:
        return ""
    o = f' opacity="{op:.3f}"' if op < 0.999 else ""
    return f'<g transform="translate({tx:.1f},{ty:.1f}) rotate({rot:.2f}) scale({sc:.4f})"{o}>{inner}</g>'


def pill(cx, cy, s, bg, fg="#FFFFFF", size=40, border="#FFFFFF", bw=6, upper=True, pad=30):
    s = s.upper() if upper else s
    w = tw(s, size) + 2 * pad
    h = size * 1.75
    return (f'<rect x="{cx - w/2:.1f}" y="{cy - h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{bg}" stroke="{border}" stroke-width="{bw}"/>'
            + text(cx, cy + size * 0.36, s, size, fg))


def label(t, t0, t1, cx, cy, s, bg, size=40, dot=None):
    """rótulo com pop de entrada, fade de saída e linha opcional para um ponto"""
    sc = pop(t, t0) * (1 if t < t1 else cl(1 - (t - t1) / 0.2))
    if sc <= 0:
        return ""
    ln = ""
    if dot:
        ln = (f'<line x1="{cx:.0f}" y1="{cy:.0f}" x2="{dot[0]:.0f}" y2="{dot[1]:.0f}" stroke="#FFFFFF" stroke-width="5"/>'
              f'<circle cx="{dot[0]:.0f}" cy="{dot[1]:.0f}" r="11" fill="{bg}" stroke="#FFFFFF" stroke-width="5"/>')
        ln = f'<g opacity="{cl(sc):.2f}">{ln}</g>'
    return ln + grp(pill(0, 0, s, bg, size=size), cx, cy, sc, rot=3 * spring(t, t0, 2.5, 4))


def star(cx, cy, r, fill="#FFF6C8", rot=0):
    pts = []
    for k in range(8):
        a = math.pi / 4 * k + math.radians(rot)
        rr = r if k % 2 == 0 else r * 0.28
        pts.append(f"{cx + rr*math.sin(a):.1f},{cy - rr*math.cos(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}"/>'


def sparkles(t, t0, pts, dur=1.4, col="#FFF6C8"):
    s = ""
    for i, (x, y, r) in enumerate(pts):
        u = (t - t0 - i * 0.07) / dur
        if 0 < u < 1:
            k = math.sin(math.pi * u) * (1 + 0.25 * math.sin(u * 25))
            s += star(x, y, r * k, col, rot=u * 90)
    return s


def heart(cx, cy, r, fill="#FF4F7A"):
    return (f'<path d="M{cx},{cy + r*0.9} C{cx - r*1.6},{cy - r*0.1} {cx - r*0.9},{cy - r*1.3} {cx},{cy - r*0.45} '
            f'C{cx + r*0.9},{cy - r*1.3} {cx + r*1.6},{cy - r*0.1} {cx},{cy + r*0.9} Z" fill="{fill}" stroke="#FFFFFF" stroke-width="5"/>')


def check(cx, cy, r, ok=True):
    if ok:
        return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#22AA64" stroke="#FFFFFF" stroke-width="6"/>'
                f'<path d="M{cx - r*0.45},{cy} L{cx - r*0.1},{cy + r*0.35} L{cx + r*0.5},{cy - r*0.35}" fill="none" stroke="#FFFFFF" stroke-width="{r*0.22:.0f}" stroke-linecap="round" stroke-linejoin="round"/>')
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#E8263A" stroke="#FFFFFF" stroke-width="6"/>'
            f'<path d="M{cx - r*0.38},{cy - r*0.38} L{cx + r*0.38},{cy + r*0.38} M{cx + r*0.38},{cy - r*0.38} L{cx - r*0.38},{cy + r*0.38}" stroke="#FFFFFF" stroke-width="{r*0.22:.0f}" stroke-linecap="round"/>')


# ---------------------------------------------------------------- comidas (2D vetorial chapado, contorno escuro)
def carrot(sc=1.0):
    ridges = "".join(f'<path d="M{x},{-30 + (x + 120) * 0.12:.0f} Q{x + 10},{-14 + (x+120)*0.05:.0f} {x + 4},{-4:.0f}" fill="none" stroke="#C4580F" stroke-width="5" stroke-linecap="round"/>' for x in (-80, -30, 20, 70))
    return (f'<g transform="scale({sc})">'
            f'<path d="M-130,-20 Q-175,-70 -190,-40 Q-160,-30 -130,-6 Z" fill="#3BAA4A" stroke="#1E6A2A" stroke-width="6" stroke-linejoin="round"/>'
            f'<path d="M-130,-10 Q-200,-20 -205,10 Q-170,8 -130,6 Z" fill="#4CC05A" stroke="#1E6A2A" stroke-width="6" stroke-linejoin="round"/>'
            f'<path d="M-130,4 Q-180,40 -165,62 Q-150,38 -128,16 Z" fill="#3BAA4A" stroke="#1E6A2A" stroke-width="6" stroke-linejoin="round"/>'
            f'<path d="M-128,-38 Q-142,0 -128,38 L140,10 Q158,0 140,-10 Z" fill="#F07A1A" stroke="#A8430F" stroke-width="7" stroke-linejoin="round"/>'
            f'<path d="M-118,-22 L110,-6" stroke="#FFB067" stroke-width="8" stroke-linecap="round" opacity="0.8"/>'
            f'{ridges}</g>')


def avocado(sc=1.0):
    return (f'<g transform="scale({sc})">'
            f'<path d="M0,-150 Q60,-150 75,-60 Q120,40 85,105 Q50,150 0,150 Q-50,150 -85,105 Q-120,40 -75,-60 Q-60,-150 0,-150 Z" fill="#2E7D32" stroke="#173F19" stroke-width="8"/>'
            f'<path d="M0,-128 Q48,-128 58,-52 Q98,40 68,92 Q40,128 0,128 Q-40,128 -68,92 Q-98,40 -58,-52 Q-48,-128 0,-128 Z" fill="#A9D45A"/>'
            f'<path d="M0,-110 Q38,-110 46,-46 Q80,40 54,82 Q32,110 0,110 Q-32,110 -54,82 Q-80,40 -46,-46 Q-38,-110 0,-110 Z" fill="#E4F2A0"/>'
            f'<circle cx="0" cy="45" r="50" fill="#7A4A26" stroke="#4A2A12" stroke-width="7"/>'
            f'<ellipse cx="-16" cy="28" rx="13" ry="18" fill="#A8703F"/></g>')


def kiwi(sc=1.0, rot=0):
    seeds = "".join(f'<ellipse cx="{48*math.sin(a):.1f}" cy="{-48*math.cos(a):.1f}" rx="4" ry="8" transform="rotate({math.degrees(a):.0f} {48*math.sin(a):.1f} {-48*math.cos(a):.1f})" fill="#1A1A10"/>' for a in [k * math.pi / 9 for k in range(18)])
    return (f'<g transform="rotate({rot:.1f}) scale({sc})">'
            f'<circle r="112" fill="#8A5A2B" stroke="#4E3016" stroke-width="8"/>'
            f'<circle r="96" fill="#6DB33F"/><circle r="72" fill="#9DD25A"/>'
            f'{seeds}<ellipse rx="26" ry="34" fill="#F4F8D8"/>'
            f'<path d="M-70,-40 A80,80 0 0 1 -30,-78" fill="none" stroke="#D7F59A" stroke-width="8" stroke-linecap="round"/></g>')


def lentil_bowl(sc=1.0):
    rnd = random.Random(7)
    dots = "".join(f'<ellipse cx="{rnd.uniform(-120,120):.0f}" cy="{rnd.uniform(-22,10):.0f}" rx="12" ry="8" fill="{rnd.choice(["#B4561E","#8E3E14","#CF7334"])}" stroke="#5A2508" stroke-width="2"/>' for _ in range(60))
    return (f'<g transform="scale({sc})">'
            f'<ellipse cx="0" cy="-6" rx="150" ry="36" fill="#7A3410" stroke="#4A1E06" stroke-width="7"/>{dots}'
            f'<path d="M-152,0 Q-140,110 0,116 Q140,110 152,0 Q80,34 0,34 Q-80,34 -152,0 Z" fill="#E8782E" stroke="#8A3A0E" stroke-width="8" stroke-linejoin="round"/>'
            f'<path d="M-120,30 Q-100,80 -40,96" fill="none" stroke="#FFB070" stroke-width="10" stroke-linecap="round"/></g>')


def lentil_buddy(t, ph=0.0):
    hop = abs(math.sin(2 * math.pi * 1.6 * t + ph))
    sq = 1 - 0.12 * (1 - hop)
    return (f'<g transform="translate(0,{-34*hop:.1f}) scale({1/sq:.3f},{sq:.3f})">'
            f'<ellipse cx="0" cy="-34" rx="44" ry="34" fill="#C0642A" stroke="#5A2508" stroke-width="6"/>'
            f'<ellipse cx="-14" cy="-44" rx="10" ry="6" fill="#E59A5C"/>'
            f'<circle cx="-12" cy="-36" r="5" fill="#140C0C"/><circle cx="12" cy="-36" r="5" fill="#140C0C"/>'
            f'<path d="M-10,-22 Q0,-14 10,-22" fill="none" stroke="#140C0C" stroke-width="4" stroke-linecap="round"/>'
            f'<path d="M-40,-56 Q0,-104 40,-56 Z" fill="#FFC83B" stroke="#B88A0E" stroke-width="5"/>'
            f'<rect x="-48" y="-60" width="96" height="10" rx="5" fill="#F3B21A" stroke="#B88A0E" stroke-width="4"/></g>')


def tomato(gray=0.0):
    c = "#E53935" if gray < .5 else "#9AA3B5"
    return (f'<circle r="70" fill="{c}" stroke="#5A1010" stroke-width="7"/>'
            f'<ellipse cx="-24" cy="-22" rx="14" ry="22" fill="#FFFFFF" opacity="0.35"/>'
            f'<path d="M-24,-62 L0,-48 L24,-62 L14,-40 L0,-46 L-14,-40 Z" fill="#3BAA4A" stroke="#1E6A2A" stroke-width="5" stroke-linejoin="round"/>')


def pepper(gray=0.0):
    c = "#FFC83B" if gray < .5 else "#B6BDCB"
    return (f'<path d="M-56,-40 Q-70,40 -40,80 Q0,100 40,80 Q70,40 56,-40 Q30,-62 0,-50 Q-30,-62 -56,-40 Z" fill="{c}" stroke="#6E5208" stroke-width="7"/>'
            f'<path d="M-30,-30 Q-40,30 -24,60" fill="none" stroke="#FFFFFF" stroke-width="9" opacity="0.4" stroke-linecap="round"/>'
            f'<path d="M0,-50 Q2,-80 18,-88" fill="none" stroke="#2E7D32" stroke-width="12" stroke-linecap="round"/>')


def broccoli():
    return (f'<rect x="-14" y="0" width="28" height="50" rx="10" fill="#8BC34A" stroke="#33691E" stroke-width="5"/>'
            + "".join(f'<circle cx="{x}" cy="{y}" r="26" fill="#43A047" stroke="#1B5E20" stroke-width="5"/>' for x, y in ((-28, -6), (28, -6), (0, -24), (-12, 8), (14, 8))))


def plate(items=()):
    s = (f'<ellipse cx="0" cy="10" rx="230" ry="62" fill="#0A1C54" opacity="0.25"/>'
         f'<ellipse cx="0" cy="0" rx="225" ry="60" fill="#F4F4F8" stroke="#9CA6C8" stroke-width="6"/>'
         f'<ellipse cx="0" cy="0" rx="160" ry="38" fill="none" stroke="#D8DCEA" stroke-width="5"/>')
    return s + "".join(items)


def glass(level):
    h = 230
    lv = h * cl(level)
    return (f'<rect x="-60" y="{-h}" width="120" height="{h}" rx="10" fill="#DDF1FF" opacity="0.35" stroke="#FFFFFF" stroke-width="7"/>'
            f'<rect x="-52" y="{-lv - 4:.0f}" width="104" height="{lv:.0f}" rx="6" fill="#FFD23F"/>'
            f'<ellipse cx="0" cy="{-lv - 4:.0f}" rx="52" ry="8" fill="#FFE98A"/>'
            f'<rect x="-44" y="{-h + 14}" width="12" height="{h - 30}" rx="6" fill="#FFFFFF" opacity="0.45"/>')


def coin(n, r=92):
    return (f'<circle r="{r + 6}" fill="#0A1C54" opacity="0.25" cy="8"/>'
            f'<circle r="{r}" fill="#FFC83B" stroke="#8A5A08" stroke-width="10"/>'
            f'<circle r="{r * 0.78:.0f}" fill="none" stroke="#F09A1A" stroke-width="8"/>'
            f'<path d="M{-r*0.55:.0f},{-r*0.45:.0f} A{r*0.7:.0f},{r*0.7:.0f} 0 0 1 {r*0.2:.0f},{-r*0.68:.0f}" fill="none" stroke="#FFF2B8" stroke-width="9" stroke-linecap="round"/>'
            + text(0, r * 0.4, str(n), int(r * 1.15), "#6E3A0A", weight="900"))


def calendar(n, flip=0.0):
    sy = 1 - 2 * abs(flip - 0.5) if 0 < flip < 1 else 1
    return (f'<rect x="-80" y="-80" width="160" height="170" rx="18" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/>'
            f'<path d="M-80,-40 L-80,-62 Q-80,-80 -62,-80 L62,-80 Q80,-80 80,-62 L80,-40 Z" fill="#E8263A" stroke="#0A1C54" stroke-width="6"/>'
            + text(0, -50, "SEMANA", 26, "#FFFFFF")
            + f'<g transform="translate(0,30) scale(1,{sy:.2f})">' + text(0, 38, str(n), 100, "#0A1C54", weight="900") + '</g>')


def phone(t, x_bad=0.0):
    off = (t * 260) % 150
    feed = "".join(f'<rect x="-100" y="{-190 + k*150 - off:.0f}" width="200" height="120" rx="14" fill="{c}"/>'
                   f'<rect x="-84" y="{-174 + k*150 - off:.0f}" width="80" height="14" rx="7" fill="#FFFFFF" opacity="0.6"/>'
                   for k, c in enumerate(["#7A5AF8", "#FF6B6B", "#3EC1D3", "#F7B32B", "#7A5AF8", "#FF6B6B"]))
    return (f'<rect x="-130" y="-250" width="260" height="500" rx="40" fill="#0A1C54" stroke="#FFFFFF" stroke-width="8"/>'
            f'<clipPath id="ph"><rect x="-112" y="-220" width="224" height="440" rx="24"/></clipPath>'
            f'<g clip-path="url(#ph)"><rect x="-112" y="-220" width="224" height="440" fill="#1F2A55"/>{feed}</g>'
            f'<rect x="-40" y="-238" width="80" height="12" rx="6" fill="#33447A"/>')


# ---------------------------------------------------------------- fundos
def bg_kitchen(t):
    tiles = "".join(f'<line x1="{x}" y1="0" x2="{x}" y2="884" stroke="#3B7AEA" stroke-width="4" opacity="0.55"/>' for x in range(-60, 1200, 120))
    tiles += "".join(f'<line x1="-100" y1="{y}" x2="1200" y2="{y}" stroke="#3B7AEA" stroke-width="4" opacity="0.55"/>' for y in range(40, 884, 120))
    return ('<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient></defs>'
            f'<rect x="-200" y="-200" width="1480" height="2320" fill="url(#bg)"/>{tiles}'
            '<rect x="-200" y="884" width="1480" height="1240" fill="#1A4BB0"/>'
            '<line x1="-200" y1="884" x2="1280" y2="884" stroke="#346ACE" stroke-width="6"/>'
            # quadro na parede e planta (azul / marinho)
            '<rect x="90" y="250" width="190" height="150" rx="8" fill="#2C63CF" stroke="#0A1C54" stroke-width="10"/>'
            '<circle cx="185" cy="325" r="38" fill="#4D8BF5"/>'
            f'<g transform="translate(950,860) rotate({1.5*math.sin(t*1.3):.2f})">'
            + "".join(f'<path d="M0,0 Q{dx*0.5},{-120} {dx},{-200 + abs(dx)*0.4} Q{dx*0.2},{-90} 0,0 Z" fill="#123A8C" stroke="#0A1C54" stroke-width="5"/>' for dx in (-120, -60, 0, 60, 110))
            + '<path d="M-60,0 L60,0 L48,90 L-48,90 Z" fill="#0F2E78" stroke="#0A1C54" stroke-width="6"/></g>')


def table(y=1000):
    return (f'<defs><pattern id="chk" x="0" y="{y}" width="120" height="120" patternUnits="userSpaceOnUse">'
            f'<rect width="120" height="120" fill="#2D63CE"/><rect width="60" height="60" fill="#4A84EE"/><rect x="60" y="60" width="60" height="60" fill="#4A84EE"/>'
            f'<rect width="120" height="120" fill="none"/></pattern></defs>'
            f'<rect x="-200" y="{y}" width="1480" height="{2120 - y}" fill="url(#chk)"/>'
            f'<rect x="-200" y="{y}" width="1480" height="14" fill="#ECEBEE" opacity="0.9"/>'
            f'<rect x="-200" y="{y + 14}" width="1480" height="10" fill="#0A1C54" opacity="0.25"/>')


def bg_body(t, villi=True):
    stripes = "".join(f'<rect x="-200" y="{y}" width="1480" height="40" fill="#B51E2E" opacity="0.6"/>' for y in range(-200, 2120, 110))
    s = f'<rect x="-200" y="-200" width="1480" height="2320" fill="#D2394A"/>{stripes}'
    if villi:
        v = ""
        for i in range(14):
            x = -120 + i * 100
            sw_ = 14 * math.sin(t * 2.2 + i * 0.7)
            v += (f'<path d="M{x - 38},1300 Q{x - 40 + sw_},1120 {x + sw_},1080 Q{x + 40 + sw_},1120 {x + 38},1300 Z" '
                  f'fill="#F48B98" stroke="#8E1424" stroke-width="7"/>'
                  f'<path d="M{x - 12 + sw_*0.6},1150 Q{x + sw_*0.8},1110 {x + 12 + sw_*0.6},1150" fill="none" stroke="#FFC0C8" stroke-width="7" stroke-linecap="round"/>')
        cells = "".join(f'<ellipse cx="{(i*137 + t*90) % 1500 - 200:.0f}" cy="{1420 + (i*53) % 380}" rx="30" ry="20" fill="#E8263A" stroke="#7A0A14" stroke-width="5"/>' for i in range(30))
        s += v + f'<rect x="-200" y="1290" width="1480" height="830" fill="#A3121F"/>{cells}<rect x="-200" y="1282" width="1480" height="16" fill="#8E1424"/>'
    return s


def bg_skin(t):
    return ('<defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F28C93"/><stop offset="1" stop-color="#C94A5A"/></linearGradient></defs>'
            '<rect x="-200" y="-200" width="1480" height="2320" fill="url(#sk)"/>')


# ---------------------------------------------------------------- Tia (só o código da skill)
_BOCA_ORIG = T.boca
MOUTH = {"o": None}


def _boca_perfil(x, y, expressao, w=10):
    """ÚNICA adaptação: boca de perfil abrindo e fechando no ritmo das sílabas (mesmo traço da skill)."""
    if expressao != "falando":
        return _BOCA_ORIG(x, y, expressao, w)
    o = MOUTH["o"]
    if o is None:
        return _BOCA_ORIG(x, y, "feliz", w)
    ry = 2.5 + 8.5 * o
    rx = 5.5 + 2.0 * o
    return (f'<ellipse cx="{x - 1:.1f}" cy="{y + 2:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{T.C["boca"]}"/>'
            + (f'<ellipse cx="{x - 1:.1f}" cy="{y + 2 + ry*0.45:.1f}" rx="{rx*0.55:.1f}" ry="{ry*0.3:.1f}" fill="#B5462E"/>' if o > 0.35 else ""))


T.boca = _boca_perfil


def blink(t):
    for b in np.arange(1.7, DUR, 3.3):
        bb = b + 0.6 * math.sin(b * 7)
        if bb <= t < bb + 0.12:
            return True
    return False


def tia(t, vista, pose, x, yf, h, mouth=None, expr=None, flip=False, rot=0.0, squash=0.0):
    """Tia da skill, com respiração, peso e boca sincronizada."""
    if expr is None:
        expr = "satisfeita" if blink(t) else ("falando" if (mouth is not None and vista == "lado") else "feliz")
    MOUTH["o"] = mouth
    if vista == "frente":
        e = "satisfeita" if expr == "satisfeita" else ("falando" if mouth is not None else "feliz")
        svg = T.tia_svg("frente", pose, e, abertura=mouth if mouth is not None else None)
        if mouth is None and e == "feliz":
            pass
    else:
        svg = T.tia_svg(vista, pose, expr)
    inner = svg[svg.index(">") + 1: svg.rindex("</svg>")]
    s = h / 900
    br = 0.0  # Tia parada: sem balanço nem tremor
    sway = rot
    squash = 0.0
    fl = -1 if flip else 1
    return (f'<g transform="translate({x:.1f},{yf:.1f}) rotate({sway:.2f}) scale({fl * s * (1 - br*0.4 + squash*0.5):.4f},{s * (1 + br - squash):.4f}) translate(-200,-850)">{inner}</g>')


def fk_lado(p, ombro, cot):
    tr = p["tronco"]
    sx, sy = T._pt(200, 505, 180 - tr, 200)
    x, y = sx + 4, sy + 8
    ex, ey = T._pt(x, y, ombro, 118)
    return T._pt(ex, ey, ombro + cot, 108)


def fk_frente(ombro, cot):
    """mão direita da tela (braço "d") na vista de frente, igual à geometria de _frente_nova."""
    sx, sy = 302, 309
    c = max(-120, min(150, cot))
    ex, ey = T._pt(sx, sy, ombro, 118)
    return T._pt(ex, ey, ombro + c, 108)


def ik_frente(target):
    best = None
    for o in range(-60, 181, 2):
        for c in range(-120, 151, 2):
            hx, hy = fk_frente(o, c)
            d = (hx - target[0]) ** 2 + (hy - target[1]) ** 2
            if best is None or d < best[0]:
                best = (d, o, c)
    return best[1], best[2]


def ik_lado(p, target):
    best = None
    for o in range(-40, 140, 2):
        for c in range(0, 152, 2):
            hx, hy = fk_lado(p, o, c)
            d = (hx - target[0]) ** 2 + (hy - target[1]) ** 2
            if best is None or d < best[0]:
                best = (d, o, c)
    return best[1], best[2]


# ---------------------------------------------------------------- roteiro de cenas
TIA_FRONT = dict(x=540, yf=1640, h=1500)
BASE_F = dict(T.POSE_FRENTE)


def tia_mesa(t, mo, keys, extra_rot=0.0, squash=0.0, expr=None):
    p = pose_at(t, keys, BASE_F)
    wb = 0.0  # sem tremelique no ritmo das palavras
    return tia(t, "frente", p, TIA_FRONT["x"], TIA_FRONT["yf"] + 6 * wb, TIA_FRONT["h"], mo, expr=expr,
               rot=0.0, squash=0.0)


SCENES = []  # (t0, t1, func(t, mo) -> (world_svg, ui_svg), camera(t)->(zoom,cx,cy,shake))
SFX = []     # (tempo, nome, ganho_db)


def sfx(t, name, g=0.0):
    SFX.append((t, name, g))


def cam_static(z=1.0, cx=540, cy=960):
    return lambda t: (z, cx, cy, 0.0)


def cam_punch(t0, z0, z1, d=0.5, cx=540, cy=960, cx1=None, cy1=None, shake_at=()):
    cx1 = cx if cx1 is None else cx1
    cy1 = cy if cy1 is None else cy1

    def f(t):
        e = ease_io_back((t - t0) / d, 0.6)
        sh = sum(spring(t, s, 9, 7) for s in shake_at)
        return lerp(z0, z1, e), lerp(cx, cx1, e), lerp(cy, cy1, e), sh
    return f


def title(t, t0, t1, s):
    if not (t0 - 0.01 <= t < t1):
        return ""
    sc = pop(t, t0, 0.3)
    return grp(f'<rect x="{-tw(s, 40)/2 - 30:.0f}" y="-36" width="{tw(s, 40) + 60:.0f}" height="72" rx="36" fill="#FFFFFF" stroke="#0A1C54" stroke-width="4"/>'
               + text(0, 14, s, 40, "#0B0B13"), 540, 172, sc)


FOODS = [("cenoura", 10.52), ("abacate", 31.54), ("kiwi", 37.30), ("lentilha", 44.78)]


def mini(name, sc):
    return {"cenoura": lambda: carrot(0.17 * sc), "abacate": lambda: avocado(0.2 * sc), "kiwi": lambda: kiwi(0.24 * sc),
            "lentilha": lambda: f'<g transform="translate(0,-4)">{lentil_bowl(0.18 * sc)}</g>'}[name]()


def tracker(t, t0=9.48, t1=49.3):
    if not (t0 <= t < t1):
        return ""
    s = ""
    for i, (nm, tt) in enumerate(FOODS):
        x = 540 + (i - 1.5) * 96
        s += f'<circle cx="{x}" cy="285" r="40" fill="#0A1C54" opacity="0.55" stroke="#FFFFFF" stroke-width="4"/>'
        if t >= tt:
            s += grp(mini(nm, 1), x, 285, pop(t, tt, 0.4))
        else:
            s += text(x, 299, "?", 40, "#FFFFFF")
    return grp(s, 0, 0, 1, op=fade(t, t0, t1, 0.25))


def follow_pill(t, tclick, y=1530, sc=1.0):
    on = t >= tclick
    btn = ("#E8263A", "Seguir") if not on else ("#8C93A6", "Seguindo")
    press = 1 - 0.12 * math.sin(math.pi * cl((t - tclick + 0.08) / 0.2))
    av = T.tia_svg("frente", None, "feliz")
    av = av[av.index(">") + 1: av.rindex("</svg>")]
    return grp(f'<rect x="-340" y="-58" width="680" height="116" rx="58" fill="#0A1C54" stroke="#FFFFFF" stroke-width="5"/>'
               f'<clipPath id="avc"><circle cx="-282" cy="0" r="44"/></clipPath><circle cx="-282" cy="0" r="46" fill="#2A69DF" stroke="#FFFFFF" stroke-width="4"/>'
               f'<g clip-path="url(#avc)"><g transform="translate(-282,40) scale(0.5) translate(-200,-250)">{av}</g></g>'
               + text(-220, 14, "@tianastacia.dicas", 38, "#FFFFFF", anchor="start")
               + grp(f'<rect x="-92" y="-36" width="184" height="72" rx="36" fill="{btn[0]}"/>' + text(0, 13, btn[1], 34, "#FFFFFF"), 220, 0, press), 540, y, sc)


# ---------- CENA 1: gancho (0 – 5.28): Tia sem cor → glow-up colorido em "atraente"
T_ATR = 3.28


def s1(t, mo):
    keys = [(0.0, dict(ombro_e=20, cotovelo_e=-95, ombro_d=20, cotovelo_d=-95), 0.01),  # braços cruzados na barriga
            (2.9, dict(ombro_e=95, cotovelo_e=95, ombro_d=95, cotovelo_d=95), 0.45),  # bíceps no glow-up
            (4.2, dict(ombro_e=10, cotovelo_e=0, ombro_d=40, cotovelo_d=75), 0.4)]
    w = bg_kitchen(t) + tia_mesa(t, mo, keys) + table()
    w += grp(plate([grp(broccoli(), -110, -20, 0.9), grp(carrot(0.45), 40, -10, 1, -8), grp(kiwi(0.32), 140, -20)]), 540, 1110, 1)
    if t >= T_ATR:
        w += sparkles(t, T_ATR, [(300, 420, 46), (800, 380, 54), (250, 760, 38), (840, 720, 44), (540, 260, 40), (700, 560, 30)])
    ui = label(t, T_ATR + 0.05, 5.1, 540, 950, "Mais atraente?", "#DE7800", 46) if t < 5.1 else ""
    ui += label(t, 4.44, 5.25, 540, 1240, "Segundo a ciência", "#7A5AF8", 38)
    if T_ATR <= t < T_ATR + 0.15:
        ui += f'<rect width="1080" height="1920" fill="#FFFFFF" opacity="{1 - (t - T_ATR)/0.15:.2f}"/>'
    if t < T_ATR:
        ui += label(t, 0.05, T_ATR, 540, 950, "Sem brilho", "#E8263A", 40)
    return w, ui


SCENES.append((0.0, 5.28, s1, lambda t: (lerp(1.35, 1.0, ease_io_back(t / 0.9, 0.5)) + 0.05 * spring(t, T_ATR, 2, 3), 540, lerp(700, 960, ease_io(t / 0.9)), 0.0)))
sfx(0.0, "whoosh", -2); sfx(0.05, "record", -4); sfx(T_ATR - 0.02, "shutter", 0); sfx(T_ATR + 0.05, "shimmer", -1)
sfx(T_ATR + 0.05, "pop", -2); sfx(4.44, "ding", -3)


# ---------- CENA 2: pede o follow (5.28 – 9.45)
def s2(t, mo):
    keys = [(5.2, dict(ombro_e=8, cotovelo_e=0, ombro_d=55, cotovelo_d=95), 0.35),   # "hmm, quais são?"
            (7.1, dict(ombro_d=150, cotovelo_d=10), 0.35),                           # aponta para o botão
            (8.6, dict(ombro_e=95, cotovelo_e=95, ombro_d=95, cotovelo_d=95), 0.4)]
    w = bg_kitchen(t) + tia_mesa(t, mo, keys) + table()
    w += grp(plate([grp(broccoli(), -110, -20, 0.9), grp(carrot(0.45), 40, -10, 1, -8), grp(kiwi(0.32), 140, -20)]), 540, 1110, 1)
    ui = ""
    for i in range(4):
        tt = 5.76 + i * 0.16
        ui += grp(f'<circle r="34" fill="#22AA64" stroke="#FFFFFF" stroke-width="5"/>' + text(0, 14, "?", 42, "#FFFFFF"),
                  540 + (i - 1.5) * 90, 300 + 8 * math.sin(t * 6 + i), pop(t, tt) * cl((7.2 - t) / 0.2))
    if t >= 7.36:
        ui += follow_pill(t, 8.28, y=930, sc=pop(t, 7.36, 0.35))
        ui += grp('<path d="M0,0 L0,-60 M-26,-34 L0,-60 L26,-34" fill="none" stroke="#FFC83B" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>',
                  760, 1060 + 12 * math.sin(t * 10), 1, op=cl((t - 7.5) / 0.2) * cl((9.3 - t) / 0.2))
    return w, ui


SCENES.append((5.28, 9.45, s2, cam_punch(5.28, 1.08, 1.0, 0.6)))
for i in range(4):
    sfx(5.76 + i * 0.16, "pop", -6)
sfx(7.36, "whoosh", -6); sfx(8.28, "click", 0); sfx(8.32, "ding", -5)


# ---------- CENA 3: Nº 1 cenoura (9.45 – 15.75)
def s3(t, mo):
    w = bg_kitchen(t) + table(1240)
    w += grp(coin(1), 540, 640 + 10 * math.sin(t * 2.5), pop(t, 9.62, 0.4) * (1 + 0.06 * spring(t, 9.8, 3, 4)) * cl((12.1 - t) / 0.25 + 0.0001), rot=8 * spring(t, 9.62, 2, 3))
    # cenoura cai na mesa e quica
    if t >= 10.3:
        u = t - 10.3
        y = 1180 - 900 * max(0, 1 - u / 0.35) ** 2 + 40 * abs(math.sin(min(u, 1.0) * 9)) * math.exp(-u * 5)
        w += grp(carrot(2.3), 560, y - 40, 1, rot=-6 + 6 * spring(t, 10.65, 2, 3))
    # pigmentos saem da cenoura
    if t >= 12.2:
        rnd = random.Random(3)
        for k in range(26):
            a = rnd.uniform(-math.pi, 0)
            sp = rnd.uniform(200, 520)
            u = cl((t - 12.2 - k * 0.02) / 1.6)
            if u <= 0:
                continue
            if t < 13.95:
                px, py = 540 + math.cos(a) * sp * ease_out_back(u, 1.2), 1160 + math.sin(a) * sp * ease_out_back(u, 1.2)
            else:  # voam para os vegetais cinza
                v = ease_io((t - 13.95 - k * 0.012) / 0.5)
                tx, ty = (290, 780) if k % 2 else (790, 780)
                px0, py0 = 540 + math.cos(a) * sp, 1160 + math.sin(a) * sp
                px, py = lerp(px0, tx, v), lerp(py0, ty, v)
                if v >= 1:
                    continue
            w += f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{rnd.uniform(10,18):.0f}" fill="{rnd.choice(["#FF9A1F","#FFC83B","#E8263A"])}" stroke="#7A2A08" stroke-width="3"/>'
    if t >= 13.4:
        g = 1.0 if t < 14.4 else 0.0
        w += grp(pepper(g), 290, 780, pop(t, 13.4) * (1 + 0.15 * spring(t, 14.4, 3, 5)))
        w += grp(tomato(g), 790, 780, pop(t, 13.5) * (1 + 0.15 * spring(t, 14.45, 3, 5)))
        if t >= 14.4:
            w += sparkles(t, 14.4, [(230, 690, 34), (360, 700, 26), (850, 690, 34), (720, 700, 26)])
    ui = title(t, 9.62, 15.75, "Nº 1 · Cenoura") + tracker(t)
    ui += label(t, 12.2, 15.6, 540, 470, "Carotenoides", "#F07918", 44)
    ui += label(t, 13.4, 15.6, 540, 560, "Pigmentos de cor", "#FFC83B" if False else "#DE7800", 34) if t >= 13.4 else ""
    return w, ui


SCENES.append((9.45, 15.75, s3, lambda t: (lerp(1.0, 1.18, ease_io_back((t - 12.1) / 0.35, 0.6)) - lerp(0, 0.18, ease_io((t - 13.6) / 0.5)), 540,
                                            lerp(960, 1050, ease_io((t - 12.1) / 0.35)) - lerp(0, 90, ease_io((t - 13.6) / 0.5)), spring(t, 9.8, 10, 7) + 0.6 * spring(t, 10.65, 10, 8))))
sfx(9.55, "whoosh", -3); sfx(9.80, "slam", 0); sfx(10.62, "thud", -2); sfx(12.12, "whoosh", -5); sfx(12.2, "sparkle_burst", -3)
sfx(13.4, "pop", -5); sfx(13.5, "pop", -5); sfx(13.95, "whoosh", -6); sfx(14.4, "magic", -2)


# ---------- CENA 4: estudo, 6 semanas comendo (15.75 – 22.0) de LADO; dourado (22.0 – 25.85) de frente
POSE_L = dict(T.POSE_LADO, tronco=4, coxa_f=4, joelho_f=0, coxa_t=-4, joelho_t=0, ombro_t=-8, cotovelo_t=20)
_MOUTH_TGT = None


def s4(t, mo):
    global _MOUTH_TGT
    ui = title(t, 15.8, 25.85, "Estudo · 6 semanas") + (tracker(t) if t < 21.95 else "")
    if t < 21.95:
        w = bg_kitchen(t)
        if _MOUTH_TGT is None:
            _MOUTH_TGT = (ik_frente((205, 335)), ik_frente((262, 500)))
        (o1, c1), (o0, c0) = _MOUTH_TGT[0], _MOUTH_TGT[1]
        cyc = (t - 16.0) / 1.15  # garfada contínua no ritmo
        e = 0.5 - 0.5 * math.cos(2 * math.pi * cyc) if t > 16.0 else 0
        e = ease_io(e)
        p = dict(BASE_F, ombro_e=8, cotovelo_e=0, ombro_d=lerp(o0, o1, e), cotovelo_d=lerp(c0, c1, e))
        mx = mo if e < 0.75 else (0.15 + 0.5 * abs(math.sin(t * 14)))  # mastiga quando a cenoura chega na boca
        hx, hy = fk_frente(p["ombro_d"], p["cotovelo_d"])
        s = TIA_FRONT["h"] / 900
        w += tia(t, "frente", p, TIA_FRONT["x"], TIA_FRONT["yf"], TIA_FRONT["h"], mx)
        # cenoura na mão, apontando para a boca (acompanha a mão pela cinemática da skill)
        sx_, sy_ = TIA_FRONT["x"] + (hx - 200) * s, TIA_FRONT["yf"] + (hy - 850) * s
        bx, by = TIA_FRONT["x"], TIA_FRONT["yf"] + (242 - 850) * s  # boca na tela
        ang = math.degrees(math.atan2(by - sy_, bx - sx_))
        csc = 0.5 * lerp(0.85, 1.0, e)
        w += f'<g transform="translate({sx_:.1f},{sy_ - 6:.1f}) rotate({ang:.1f}) scale({csc:.3f}) translate(128,0)">{carrot(1.0)}</g>'
        w += table()
        w += grp(plate([grp(broccoli(), -110, -20, 0.9), grp(kiwi(0.32), 20, -20), grp(carrot(0.4), 140, -10, 1, 10)]), 540, 1110, 1)
        # calendário: semanas 1→6
        n = 1
        if t >= 19.38:
            n = min(6, 1 + int((t - 19.38) / 0.12))
        flip = ((t - 19.38) / 0.12) % 1 if 19.38 <= t < 19.38 + 0.6 else 0
        ui += grp(calendar(n, flip), 930, 420, pop(t, 15.95, 0.35))
        ui += label(t, 16.04, 18.0, 540, 980, "Estudo", "#7A5AF8", 40)
        ui += label(t, 18.12, 21.9, 540, 980, "+ Frutas e verduras", "#22AA64", 36) if t >= 18.12 else ""
    else:
        keys = [(21.9, dict(ombro_e=150, cotovelo_e=20, ombro_d=150, cotovelo_d=20), 0.4),
                (23.4, dict(ombro_e=35, cotovelo_e=-80, ombro_d=35, cotovelo_d=-80), 0.4)]
        w = bg_kitchen(t)
        # aura dourada atrás da Tia
        a = cl((t - 22.06) / 0.4)
        w += f'<circle cx="540" cy="560" r="{420 + 20*math.sin(t*4):.0f}" fill="#FFC83B" opacity="{0.35*a:.2f}"/><circle cx="540" cy="560" r="{300 + 14*math.sin(t*5):.0f}" fill="#FFE98A" opacity="{0.35*a:.2f}"/>'
        w += tia_mesa(t, mo, keys) + table()
        w += grp(plate([grp(broccoli(), -110, -20, 0.9), grp(carrot(0.45), 40, -10, 1, -8), grp(kiwi(0.32), 140, -20)]), 540, 1110, 1)
        w += sparkles(t, 22.06, [(330, 420, 40), (760, 400, 48), (300, 700, 34), (800, 690, 40), (540, 250, 34), (640, 820, 28)], 1.6, "#FFF2A0")
        if t >= 24.7:
            rnd = random.Random(5)
            for k in range(9):
                u = (t - 24.7 - k * 0.08) / 1.2
                if 0 < u < 1:
                    w += grp(heart(0, 0, 34), rnd.uniform(160, 920), 900 - 600 * u, ease_out_back(min(1, u * 4)), rot=12 * math.sin(u * 9 + k), op=1 - u ** 3)
        ui += label(t, 22.06, 25.8, 540, 950, "Tom dourado", "#FFC83B", 42)
        ui += label(t, 24.7, 25.8, 540, 1240, "Mais atraente", "#DE7800", 42)
        ui += grp(calendar(6), 930, 420, 1)
    return w, ui


SCENES.append((15.75, 25.85, s4, lambda t: ((1.0 if t < 21.95 else lerp(1.12, 1.0, ease_io_back((t - 21.95) / 0.6, 0.6))), 540, 960,
                                            0.0)))
sfx(15.8, "whoosh", -5); sfx(16.04, "pop", -5); sfx(18.12, "pop", -5)
for k in range(6):
    sfx(19.38 + k * 0.12, "page", -4)
for k in range(5):
    sfx(16.0 + 1.15 * k + 0.5, "crunch", -9)
sfx(21.95, "whoosh", -4); sfx(22.06, "shimmer", -1); sfx(24.7, "whistle", -3); sfx(24.75, "pop", -6)


# ---------- CENA 5: dentro do corpo — gordura absorve pigmentos (25.85 – 30.3)
def s5(t, mo):
    w = bg_body(t)
    rnd = random.Random(11)
    for k in range(9):
        bx = 120 + k * 105 + 18 * math.sin(t * 1.7 + k)
        by = 700 + 60 * math.sin(t * 1.3 + k * 1.7)
        fat = cl((t - 27.2 - k * 0.05) / 0.3)
        absorb = ease_io((t - 27.95 - k * 0.07) / 0.7)
        by = lerp(by, 1250, absorb)
        op = 1 - cl((absorb - 0.8) / 0.2)
        if fat > 0:
            w += grp(f'<circle r="44" fill="#FFD23F" stroke="#B88A0E" stroke-width="6"/><ellipse cx="-14" cy="-16" rx="12" ry="9" fill="#FFF3B0"/>', bx, by, ease_out_back(fat, 2.2), op=op)
        w += grp(f'<circle r="20" fill="#FF7A1A" stroke="#7A2A08" stroke-width="4"/>', bx + 30, by - 30, 1 if t > 26.0 else 0, op=op)
    ui = title(t, 25.9, 30.3, "Dentro do corpo") + tracker(t)
    ui += label(t, 27.2, 30.2, 540, 470, "Gordura", "#FFC83B", 46)
    ui += label(t, 27.9, 30.2, 540, 1000, "Absorve", "#22AA64", 42) if t >= 27.9 else ""
    return w, ui


SCENES.append((25.85, 30.3, s5, lambda t: (lerp(1.25, 1.0, ease_io_back((t - 25.85) / 0.6, 0.6)), 540, 960, 0)))
sfx(25.85, "whoosh", -3); sfx(25.9, "bubble", -6); sfx(27.2, "pop", -4); sfx(27.95, "slurp", -2)


# ---------- CENA 6: Nº 2 abacate (30.3 – 35.98)
def s6(t, mo):
    w = bg_kitchen(t) + table(1240)
    w += grp(coin(2), 540, 640 + 10 * math.sin(t * 2.5), pop(t, 30.45, 0.4) * cl((32.4 - t) / 0.25 + 0.0001), rot=8 * spring(t, 30.45, 2, 3))
    if t >= 31.4:
        u = t - 31.4
        y = 1130 - 900 * max(0, 1 - u / 0.35) ** 2
        xa = lerp(540, 720, ease_io_back((t - 33.0) / 0.5))
        w += grp(avocado(1.75), xa, y - 60, 1 + 0.08 * spring(t, 31.75, 3, 4), rot=-5 * spring(t, 31.75, 2, 3))
    if t >= 33.0:
        xc = lerp(-400, 300, ease_out_back((t - 33.0) / 0.55, 1.4))
        w += grp(carrot(1.35), xc, 1130, 1, rot=-20)
        if t >= 33.6:
            w += grp('<circle r="44" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/><path d="M-22,0 L22,0 M0,-22 L0,22" stroke="#0A1C54" stroke-width="10" stroke-linecap="round"/>', 520, 1000, pop(t, 33.6))
            w += heart(520, 860 - 30 * cl((t - 33.7) / 0.6), 30) if 33.7 < t < 35.9 else ""
    ui = title(t, 30.45, 35.98, "Nº 2 · Abacate") + tracker(t)
    ui += label(t, 31.6, 34.9, 540, 470, "Gordura boa", "#22AA64", 42)
    if t >= 35.0:
        ui += grp(pill(0, 0, "Absorção ↑", "#22AA64", size=50), 540, 470, pop(t, 35.0), rot=3 * spring(t, 35, 2.5, 4))
        ui += check(800, 470, 42) if t > 35.15 else ""
    return w, ui


SCENES.append((30.3, 35.98, s6, lambda t: (1.0 + 0.04 * ease_io((t - 33.0) / 2.5), 540, 960, spring(t, 30.72, 10, 7) + 0.5 * spring(t, 31.75, 10, 8))))
sfx(30.36, "whoosh", -3); sfx(30.72, "slam", 0); sfx(31.72, "squish", -2); sfx(33.0, "whoosh", -5); sfx(33.6, "pop", -5)
sfx(33.75, "boing", -6); sfx(35.0, "ding", -2)


# ---------- CENA 7: Nº 3 kiwi (35.98 – 39.85) + colágeno (39.85 – 43.5)
def s7(t, mo):
    if t < 39.85:
        w = bg_kitchen(t) + table(1240)
        w += grp(coin(3), 540, 640 + 10 * math.sin(t * 2.5), pop(t, 36.1, 0.4) * cl((38.0 - t) / 0.25 + 0.0001), rot=8 * spring(t, 36.1, 2, 3))
        if t >= 37.0:  # duas metades rolam e param com overshoot
            for k, xf in enumerate((250, 590)):
                u = ease_out_back((t - 37.0 - k * 0.12) / 0.8, 1.3)
                x = lerp(-250, xf, u)
                w += grp(kiwi(1.4, rot=(x + 250) / 157 * 57.3), x, 1080, 1)
        if t >= 38.6:
            w += grp(glass(ease_io((t - 38.84) / 1.0)), 900, 1236, pop(t, 38.6) * 1.3)
            w += f'<rect x="760" y="1236" width="200" height="0"/>'
        ui = title(t, 36.1, 39.85, "Nº 3 · Kiwi") + tracker(t)
        ui += label(t, 38.84, 39.8, 760, 820, "Vitamina C", "#F07918", 40)
    else:
        w = bg_skin(t)
        firm = ease_io((t - 42.16) / 0.6)
        for k in range(6):
            y0 = 520 + k * 140
            amp = lerp(55, 18, firm)
            ph = t * 3 + k * 0.6
            d = "M-150," + f"{y0}" + "".join(f" L{x},{y0 + amp*math.sin(x/70 + ph):.1f}" for x in range(-150, 1240, 30))
            drawn = cl((t - 39.9 - k * 0.12) / 0.5)
            if drawn > 0:
                w += f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="26" stroke-linecap="round" opacity="{0.9*drawn:.2f}"/>'
                w += f'<path d="{d}" fill="none" stroke="#F7B6C2" stroke-width="12" stroke-linecap="round" opacity="{drawn:.2f}"/>'
        ui = title(t, 39.86, 43.5, "Colágeno") + tracker(t)
        ui += label(t, 41.34, 43.45, 540, 420, "Colágeno", "#7A5AF8", 46)
        if t >= 42.16:
            ui += grp(pill(0, 0, "Pele firme", "#22AA64", size=48), 540, 1220, pop(t, 42.16)) + (check(800, 1220, 40) if t > 42.3 else "")
    return w, ui


SCENES.append((35.98, 43.5, s7, lambda t: ((1.0 + 0.05 * spring(t, 36.44, 3, 4)) if t < 39.85 else lerp(1.2, 1.0, ease_io_back((t - 39.85) / 0.6, 0.6)), 540, 960, spring(t, 36.44, 10, 7))))
sfx(36.04, "whoosh", -3); sfx(36.44, "slam", 0); sfx(37.0, "roll", -4); sfx(37.75, "thud", -6); sfx(38.6, "pop", -5)
sfx(38.84, "pour", -6); sfx(39.85, "whoosh", -4); sfx(41.34, "pop", -5); sfx(42.16, "boing", -3); sfx(42.3, "ding", -5)


# ---------- CENA 8: Nº 4 lentilha (43.5 – 49.3) → cabelos (49.3 – 50.85)
BRICKS = [(x, y) for y in range(4) for x in range(5 - (y % 2))]


def s8(t, mo):
    if t < 49.3:
        w = bg_kitchen(t) + table(1240)
        w += grp(coin(4), 540, 640 + 10 * math.sin(t * 2.5), pop(t, 43.65, 0.4) * cl((46.3 - t) / 0.25 + 0.0001), rot=8 * spring(t, 43.65, 2, 3))
        if t >= 44.6:
            xb = lerp(1300, 820, ease_out_back((t - 44.6) / 0.5, 1.5))
            w += grp(lentil_bowl(1.45), xb, 1150, 1)
        # parede de tijolos (proteína = tijolinhos do colágeno)
        for i, (bx, by) in enumerate(BRICKS):
            ti = 46.42 + i * 0.14
            if t < ti:
                continue
            u = cl((t - ti) / 0.22)
            x = 160 + bx * 104 + (52 if by % 2 else 0)
            y = 1170 - by * 58 - 600 * (1 - u) ** 2
            w += f'<rect x="{x:.0f}" y="{y:.0f}" width="98" height="52" rx="6" fill="#E9845A" stroke="#7A3410" stroke-width="5"/><rect x="{x+8:.0f}" y="{y+8:.0f}" width="40" height="8" rx="4" fill="#FFB89A"/>'
        if t >= 45.9:
            w += grp(lentil_buddy(t), lerp(-120, 110, ease_io((t - 45.9) / 0.6)), 1236, 1.5)
            w += grp(lentil_buddy(t, 1.2), lerp(-260, 640, ease_io((t - 46.1) / 0.9)), 1236, 1.35)
        ui = title(t, 43.65, 49.3, "Nº 4 · Lentilha") + tracker(t)
        ui += label(t, 46.42, 49.25, 540, 470, "Proteínas", "#F07918", 46)
        ui += label(t, 48.5, 49.25, 540, 570, "+ Colágeno", "#7A5AF8", 38) if t >= 48.5 else ""
        return w, ui
    keys = [(49.3, dict(ombro_e=150, cotovelo_e=60, ombro_d=150, cotovelo_d=60), 0.35)]
    w = bg_kitchen(t) + tia_mesa(t, mo, keys) + table()
    w += grp(plate([grp(lentil_bowl(0.6), 0, -30)]), 540, 1110, 1)
    w += sparkles(t, 49.6, [(400, 300, 40), (690, 300, 46), (330, 520, 36), (750, 520, 40), (540, 210, 30)], 1.2)
    ui = label(t, 49.96, 50.85, 540, 950, "Cabelos fortes", "#22AA64", 42)
    return w, ui


SCENES.append((43.5, 50.85, s8, lambda t: ((1.0 + 0.05 * spring(t, 43.9, 3, 4)) if t < 49.3 else lerp(1.15, 1.0, ease_io_back((t - 49.3) / 0.5, 0.6)), 540, 960, spring(t, 43.9, 10, 7) if t < 49.3 else 0.0)))
sfx(43.6, "whoosh", -3); sfx(43.9, "slam", 0); sfx(44.6, "whoosh", -6); sfx(45.05, "thud", -6)
for i in range(len(BRICKS)):
    sfx(46.42 + i * 0.14 + 0.2, "brick", -8)
sfx(49.3, "whoosh", -4); sfx(49.6, "shimmer", -2); sfx(49.96, "ding", -6)


# ---------- CENA 9: recapitulação (50.85 – 53.8)
REC = [("cenoura", 50.90), ("abacate", 51.78), ("kiwi", 52.66), ("lentilha", 53.26)]


def s9(t, mo):
    w = bg_kitchen(t) + table(1240)
    ui = title(t, 50.86, 53.8, "Resumo")
    for i, (nm, tt) in enumerate(REC):
        x, y = (300, 560) if i == 0 else (780, 560) if i == 1 else (300, 1000) if i == 2 else (780, 1000)
        sc = pop(t, tt, 0.35)
        g = {"cenoura": carrot(0.95), "abacate": avocado(0.8), "kiwi": kiwi(0.9), "lentilha": lentil_bowl(0.95)}[nm]
        w += grp(f'<circle r="190" fill="#0A1C54" opacity="0.25"/>' + g, x, y + 8 * math.sin(t * 3 + i), sc, rot=6 * spring(t, tt, 2, 3))
        if t > tt + 0.2:
            ui += grp(check(0, 0, 38), x + 150, y - 130, pop(t, tt + 0.2))
    return w, ui


SCENES.append((50.85, 53.8, s9, lambda t: (1.0 + 0.03 * (t - 50.85), 540, 960, 0)))
for nm, tt in REC:
    sfx(tt, "pop", -3); sfx(tt + 0.2, "tick", -8)


# ---------- CENA 10: rotina, beleza começa no prato (53.8 – 59.15)
def s10(t, mo):
    keys = [(53.8, dict(ombro_e=40, cotovelo_e=70, ombro_d=40, cotovelo_d=70), 0.4),
            (55.5, dict(ombro_e=25, cotovelo_e=-95, ombro_d=25, cotovelo_d=-95), 0.4),   # mão na barriga
            (56.85, dict(ombro_e=150, cotovelo_e=20, ombro_d=150, cotovelo_d=20), 0.35)]  # "beleza!"
    keys2 = keys
    expr = "satisfeita" if 56.1 < t < 56.8 else None
    w = bg_kitchen(t) + tia_mesa(t, mo, keys2, expr=expr) + table()
    w += grp(plate([grp(broccoli(), -140, -24, 0.8), grp(carrot(0.45), -20, -10, 1, -8), grp(kiwi(0.3), 120, -26), grp(avocado(0.22), 60, -6)]), 540, 1110, 1)
    w += sparkles(t, 56.88, [(330, 420, 40), (760, 400, 48), (540, 260, 36), (300, 700, 30), (800, 690, 34)], 1.3)
    ui = label(t, 54.0, 56.3, 540, 950, "Todo dia", "#F07918", 40)
    ui += label(t, 56.88, 59.1, 540, 950, "Beleza no prato", "#DE7800", 42) if t >= 56.88 else ""
    return w, ui


SCENES.append((53.8, 59.15, s10, cam_punch(57.6, 1.0, 1.22, 0.9, 540, 960, 540, 1080)))
sfx(53.8, "whoosh", -4); sfx(54.0, "pop", -5); sfx(56.88, "shimmer", -1); sfx(57.65, "whoosh", -7)


# ---------- CENA 11: CTA (59.15 – fim)
def s11(t, mo):
    keys = [(59.1, dict(ombro_e=12, cotovelo_e=0, ombro_d=12, cotovelo_d=0), 0.3),
            (60.3, dict(ombro_d=60, cotovelo_d=90), 0.3),
            (61.7, dict(ombro_e=95, cotovelo_e=95, ombro_d=95, cotovelo_d=95), 0.4),
            (63.2, dict(ombro_e=150, cotovelo_e=20, ombro_d=150, cotovelo_d=20), 0.35)]
    p = pose_at(t, keys, BASE_F)
    w = bg_kitchen(t)
    w += tia(t, "frente", p, lerp(470, 540, ease_io_back((t - 61.7) / 0.5, 0.6)), 1330, 1150, mo)
    ui = ""
    if t < 61.7:
        ui += grp(phone(t), 820, 760, pop(t, 59.4, 0.4) * cl((61.7 - t) / 0.2), rot=6)
        if t >= 60.42:
            ui += grp(check(0, 0, 70, ok=False), 820, 760, pop(t, 60.42))
            ui += label(t, 60.42, 61.7, 820, 1100, "Besteira", "#E8263A", 40)
    if t >= 61.7:
        ui += grp(f'<rect x="-560" y="-62" width="1120" height="124" fill="#FFC83B" stroke="#0A1C54" stroke-width="6"/>'
                  + text(0, 22, "SIGA A TIA NASTÁCIA", 64, "#0A1C54", weight="900"), 540, lerp(-100, 196, ease_out_back((t - 61.7) / 0.45, 1.6)), 1)
        ui += follow_pill(t, 62.42, 1540, pop(t, 61.8, 0.35))
        if 62.3 < t < 63.0:
            ui += grp('<path d="M0,0 L0,60 L16,44 L30,74 L42,68 L28,40 L50,40 Z" fill="#FFFFFF" stroke="#0A1C54" stroke-width="5"/>',
                      lerp(860, 770, ease_io((t - 62.3) / 0.15)), lerp(1640, 1555, ease_io((t - 62.3) / 0.15)), 1)
    if t >= 63.4:
        rnd = random.Random(9)
        for k in range(70):
            u = t - 63.4
            x = 540 + rnd.uniform(-1, 1) * 600 * min(1, u * 2) + rnd.uniform(-30, 30)
            y = 900 - rnd.uniform(500, 1000) * min(1, u * 1.6) + 900 * u * u * 0.6
            ui += grp(f'<rect x="-10" y="-6" width="20" height="12" fill="{rnd.choice(["#FFC83B","#E8263A","#22AA64","#FFFFFF","#7A5AF8","#F07918"])}"/>',
                      x, y, 1, rot=u * rnd.uniform(200, 700))
    return w, ui


SCENES.append((59.15, DUR, s11, lambda t: (lerp(1.12, 1.0, ease_io_back((t - 59.15) / 0.6, 0.6)), 540, 960, 0.0)))
sfx(59.15, "whoosh", -4); sfx(59.3, "sad", -5); sfx(60.42, "buzzer", -3); sfx(61.7, "whoosh", -3); sfx(61.85, "pop", -4)
sfx(62.42, "click", 0); sfx(62.46, "ding", -4); sfx(63.4, "confetti", -1); sfx(63.42, "fanfare", -2)


# ---------------------------------------------------------------- legenda palavra a palavra
KEY = {"atraente", "ciência", "segue", "1", "cenoura", "carotenoides", "pigmentos", "cor", "estudo", "frutas", "verduras",
       "6", "dourado", "pele", "atraentes", "gordura", "absorver", "2", "abacate", "absorção", "3", "kiwi", "vitamina",
       "c", "colágeno", "firmeza", "4", "lentilha", "proteínas", "cabelos", "beleza", "prato", "besteira", "nastácia"}


def build_caps():
    caps = []
    ws = [w for w in WORDS if w[0] != "–"]
    for i, (w, s, e) in enumerate(ws):
        disp = w.strip(",.?!–")
        disp = {"seis": "6"}.get(disp, disp)
        nxt = ws[i + 1][1] if i + 1 < len(ws) else e + 0.6
        end = nxt if nxt - e < 0.35 else e + 0.12
        if end - s < 0.05:
            continue
        caps.append((s, end, disp[:1].upper() + disp[1:], disp.lower() in KEY))
    return caps


CAPS = build_caps()


def caption(t):
    for s, e, w, k in CAPS:
        if s <= t < e:
            size = 62
            wd = tw(w, size) + 48
            sc = 0.9 + 0.1 * ease_out_back((t - s) / 0.1, 2)
            return grp(f'<rect x="{-wd/2:.1f}" y="-38" width="{wd:.1f}" height="76" rx="14" fill="#ECEBEE"/>'
                       + text(0, 22, w, size, "#DE7800" if k else "#0B0B13"), 540, 1398, sc)
    return ""


# ---------------------------------------------------------------- render de quadros
MOUTHS = None


def frame_svg(n):
    t = n / FPS
    for t0, t1, f, cam in SCENES:
        if t0 <= t < t1:
            break
    mo = MOUTHS[n]
    world, ui = f(t, mo)
    z, cx, cy, sh = cam(t)
    drift_x = 14 * sh  # sem câmera balançando; só o impacto dos números nas cenas sem a Tia
    drift_y = 8 * sh
    camt = f"translate({540 + drift_x:.1f},{960 + drift_y:.1f}) scale({z:.4f}) translate({-cx:.1f},{-cy:.1f})"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<rect width="{W}" height="{H}" fill="#1847A7"/><g transform="{camt}">{world}</g>{ui}{caption(t)}</svg>')


def render(n):
    out = os.path.join(FR, f"{n:05d}.png")
    if os.path.exists(out):
        return
    t = n / FPS
    png = cairosvg.svg2png(bytestring=frame_svg(n).encode())
    if t < T_ATR + 0.2:  # gancho: começa sem cor e "acende" no glow-up
        im = Image.open(io.BytesIO(png)).convert("RGB")
        sat = 0.08 if t < T_ATR else lerp(0.08, 1.0, cl((t - T_ATR) / 0.2))
        im = ImageEnhance.Color(im).enhance(sat)
        im.save(out)
    else:
        open(out, "wb").write(png)


def init_worker(m):
    global MOUTHS
    MOUTHS = m


# ---------------------------------------------------------------- áudio: efeitos + trilha (síntese)
SR = 48000


def env_ad(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def tone(f, dur, a=0.002, d=0.2, kind="sine"):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(f, (n,)) if np.ndim(f) else np.full(n, f)) / SR
    if kind == "sine":
        s = np.sin(ph)
    elif kind == "tri":
        s = 2 / np.pi * np.arcsin(np.sin(ph))
    elif kind == "square":
        s = np.sign(np.sin(ph)) * 0.6
    else:
        s = 2 * ((ph / (2 * np.pi)) % 1) - 1
    return s * env_ad(n, a, d)


def noise(dur, seed=0):
    return np.random.default_rng(seed).uniform(-1, 1, int(dur * SR))


def lp(x, fc):
    a = math.exp(-2 * math.pi * fc / SR)
    y = np.empty_like(x)
    z = 0.0
    for i in range(len(x)):
        z = (1 - a) * x[i] + a * z
        y[i] = z
    return y


def lp_fast(x, fc):
    # filtro passa-baixa via FFT (rápido para sinais longos)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))


def hp_fast(x, fc):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (fc / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X, len(x))


def sweep(f0, f1, dur, kind="sine", a=0.003, d=None, expo=True):
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    f = f0 * (f1 / f0) ** u if expo else f0 + (f1 - f0) * u
    return tone(f, dur, a, d or dur * 0.5, kind)


def bell(f, dur=1.2, d=0.4):
    return P(*(tone(f * m, dur, 0.001, d / (1 + i * 0.8)) * g for i, (m, g) in enumerate(((1, 1), (2.76, 0.4), (5.4, 0.2), (8.9, 0.08)))))


def P(*xs):
    n = max(len(x) for x in xs)
    o = np.zeros(n)
    for x in xs:
        o[:len(x)] += x
    return o


def make_sfx(name):
    if name == "pop":
        return P(sweep(900, 260, 0.09, d=0.03), 0.3 * sweep(1800, 500, 0.05, d=0.015))
    if name == "whoosh":
        n = noise(0.45, 1)
        e = np.sin(np.pi * np.linspace(0, 1, len(n))) ** 2
        return hp_fast(lp_fast(n * e, 2500), 300) * 1.2
    if name == "slam":
        return P(sweep(140, 40, 0.5, d=0.18) * 1.2, lp_fast(noise(0.25, 2), 1800) * env_ad(int(0.25 * SR), 0.001, 0.05) * 0.8)
    if name == "thud":
        return P(sweep(120, 55, 0.25, d=0.07), lp_fast(noise(0.1, 3), 900) * env_ad(int(0.1 * SR), 0.001, 0.02))
    if name == "ding":
        return bell(1568, 1.3, 0.5) * 0.6
    if name == "click":
        return P(hp_fast(noise(0.03, 4), 2000) * env_ad(int(0.03 * SR), 0.0005, 0.006), tone(2400, 0.04, 0.001, 0.01) * 0.4)
    if name == "tick":
        return tone(3200, 0.05, 0.0005, 0.012)
    if name == "page":
        n = noise(0.12, 5)
        return hp_fast(n, 1500) * env_ad(len(n), 0.01, 0.04) * 0.8
    if name == "shimmer":
        s = np.zeros(int(1.5 * SR))
        for i, f in enumerate((1318, 1568, 1976, 2637, 3136, 3951)):
            b = bell(f, 1.0, 0.35) * 0.35
            o = int(i * 0.06 * SR)
            s[o:o + len(b)] += b
        return s
    if name == "magic":
        s = np.zeros(int(1.2 * SR))
        for i, f in enumerate((784, 988, 1175, 1568)):
            b = bell(f, 0.9, 0.3) * 0.4
            o = int(i * 0.05 * SR)
            s[o:o + len(b)] += b
        return s
    if name == "sparkle_burst":
        s = np.zeros(int(1.0 * SR))
        rng = np.random.default_rng(6)
        for i in range(14):
            b = tone(rng.uniform(2000, 4500), 0.15, 0.001, 0.04) * 0.3
            o = int(rng.uniform(0, 0.6) * SR)
            s[o:o + len(b)] += b
        return s
    if name == "shutter":
        a = hp_fast(noise(0.05, 7), 1200) * env_ad(int(0.05 * SR), 0.0005, 0.01)
        b = hp_fast(noise(0.07, 8), 900) * env_ad(int(0.07 * SR), 0.0005, 0.015)
        s = np.zeros(int(0.2 * SR)); s[:len(a)] += a; s[int(0.08 * SR):int(0.08 * SR) + len(b)] += b
        return s * 1.5
    if name == "record":  # risco de disco (vinheta engraçada)
        n = int(0.35 * SR)
        u = np.linspace(0, 1, n)
        f = 300 + 900 * np.sin(np.pi * u * 2) ** 2
        return P(hp_fast(noise(0.35, 9), 400) * 0.25 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(n, 0.01, 0.2), sweep(600, 150, 0.35, "saw", d=0.15) * 0.2)
    if name == "whistle":  # fiu-fiu
        a = sweep(1200, 2600, 0.22, d=0.4)
        b = sweep(1400, 2400, 0.12, d=0.2)
        c = sweep(2400, 900, 0.45, d=0.35)
        s = np.zeros(int(1.0 * SR)); s[:len(a)] += a; o = int(0.32 * SR); s[o:o + len(b)] += b; o2 = o + len(b); s[o2:o2 + len(c)] += c
        return s * 0.5
    if name == "slurp":
        n = int(0.6 * SR)
        u = np.linspace(0, 1, n)
        f = 200 + 600 * u
        s = np.sin(2 * np.pi * np.cumsum(f + 60 * np.sin(2 * np.pi * 22 * u)) / SR) * np.sin(np.pi * u)
        return s * 0.5 + lp_fast(noise(0.6, 10), 1500) * np.sin(np.pi * u) * 0.25
    if name == "bubble":
        s = np.zeros(int(1.2 * SR))
        for i in range(6):
            b = sweep(300 + i * 60, 900 + i * 80, 0.08, d=0.04) * 0.4
            o = int(i * 0.17 * SR)
            s[o:o + len(b)] += b
        return s
    if name == "squish":
        return P(lp_fast(noise(0.2, 11), 700) * env_ad(int(0.2 * SR), 0.005, 0.06), sweep(260, 90, 0.2, d=0.08) * 0.6)
    if name == "boing":
        n = int(0.6 * SR)
        u = np.linspace(0, 1, n)
        f = 180 * (1 + 0.6 * np.exp(-u * 4)) * (1 + 0.15 * np.sin(2 * np.pi * 14 * u))
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-u * 5) * 0.8
    if name == "roll":
        n = noise(0.8, 12)
        u = np.linspace(0, 1, len(n))
        return lp_fast(n, 600) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * u)) * (1 - u) * 0.6
    if name == "pour":
        n = noise(1.0, 13)
        u = np.linspace(0, 1, len(n))
        return lp_fast(hp_fast(n, 500), 3000) * np.sin(np.pi * u) * 0.4 * (0.7 + 0.3 * np.sin(2 * np.pi * 30 * u))
    if name == "brick":
        return P(sweep(220, 120, 0.12, d=0.04) * 0.8, hp_fast(noise(0.05, 14), 800) * env_ad(int(0.05 * SR), 0.0005, 0.01) * 0.6)
    if name == "crunch":
        n = noise(0.18, 15)
        return hp_fast(n, 1200) * env_ad(len(n), 0.002, 0.05) * (np.random.default_rng(1).uniform(0, 1, len(n)) > 0.6)
    if name == "buzzer":
        return lp_fast(tone(110, 0.4, 0.005, 0.5, "square") + tone(116, 0.4, 0.005, 0.5, "square"), 1800) * 0.5
    if name == "sad":  # "uó uó" de trombone
        s = np.zeros(int(1.2 * SR))
        for i, (f0, f1) in enumerate(((330, 311), (294, 262))):
            b = lp_fast(sweep(f0, f1, 0.45, "saw", d=0.6), 1200) * 0.4
            o = int(i * 0.42 * SR)
            s[o:o + len(b)] += b
        return s
    if name == "confetti":
        s = np.zeros(int(1.0 * SR))
        s[:int(0.08 * SR)] += hp_fast(noise(0.08, 16), 600) * env_ad(int(0.08 * SR), 0.0005, 0.02) * 1.5
        rng = np.random.default_rng(17)
        for i in range(30):
            b = hp_fast(noise(0.02, 20 + i), 3000) * env_ad(int(0.02 * SR), 0.0005, 0.004) * 0.4
            o = int(rng.uniform(0.05, 0.9) * SR)
            s[o:o + len(b)] += b
        return s
    if name == "fanfare":
        s = np.zeros(int(1.6 * SR))
        for i, (fs, d) in enumerate((((523, 659, 784), 0.14), ((523, 659, 784), 0.14), ((587, 740, 880), 0.6))):
            o = int((0, 0.16, 0.32)[i] * SR)
            for f in fs:
                b = lp_fast(tone(f, d + 0.4, 0.01, d + 0.1, "saw"), 2500) * 0.18
                s[o:o + len(b)] += b
        return s
    raise ValueError(name)


def music(dur):
    """Trilha leve, ~103 BPM, pluck/marimba brilhante + shaker + kick suave (sem bass pesado), como a ref. 3."""
    bpm = 103.0
    beat = 60 / bpm
    n = int(dur * SR)
    L = np.zeros(n); R = np.zeros(n)
    prog = [(54, (66, 70, 73)), (51, (63, 66, 70)), (47, (63, 66, 71)), (49, (65, 68, 73))]  # F#  D#m  B  C#
    mf = lambda m: 440 * 2 ** ((m - 69) / 12)

    def add(sig, t0, pan=0.0, g=1.0):
        i = int(t0 * SR)
        if i >= n:
            return
        sig = sig[: n - i] * g
        L[i:i + len(sig)] += sig * (1 - pan) * 0.5 * 2 ** 0.5
        R[i:i + len(sig)] += sig * (1 + pan) * 0.5 * 2 ** 0.5

    def marimba(f, d=0.5):
        return P(tone(f, d, 0.002, 0.18), 0.25 * tone(f * 4, d, 0.001, 0.04), 0.1 * tone(f * 10, 0.1, 0.0005, 0.01))

    pat = [0, 1, 2, 1, 2, 0, 1, 2]
    rng = np.random.default_rng(3)
    bar = 0
    t = 0.0
    while t < dur:
        root, ch = prog[bar % 4]
        for k in range(8):  # colcheias com swing leve
            tk = t + k * beat / 2 + (0.03 if k % 2 else 0)
            note = ch[pat[k]] + (12 if (bar % 2 and k in (3, 7)) else 0)
            add(marimba(mf(note)), tk, pan=0.35 * (1 if k % 2 else -1), g=0.32 * (1.0 if k % 2 == 0 else 0.8))
            add(hp_fast(noise(0.06, 100 + k), 6000) * env_ad(int(0.06 * SR), 0.003, 0.02), tk, pan=0.5, g=0.12)  # shaker
        for k in (0, 2):
            add(sweep(110, 45, 0.25, d=0.08), t + k * beat, g=0.35)  # kick suave
            add(tone(mf(root - 12), beat * 1.6, 0.01, 0.35, "tri"), t + k * beat, g=0.22)  # baixo leve
        for k in (1, 3):
            add(hp_fast(noise(0.12, 200 + k), 1500) * env_ad(int(0.12 * SR), 0.002, 0.04), t + k * beat, pan=-0.2, g=0.18)  # snap
        # pad suave
        for m in ch:
            add(lp_fast(tone(mf(m) * 0.5 * (1 + 0.003 * rng.standard_normal()), beat * 4, 0.4, 2.0, "saw"), 900), t, pan=0.0, g=0.035)
        bar += 1
        t += beat * 4
    st = np.stack([lp_fast(L, 7000), lp_fast(R, 7000)], 1)  # agudos suaves
    fl = int(0.5 * SR)
    st[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]
    st[-fl:] *= np.linspace(1, 0, fl)[:, None]
    return st


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-12)


def build_audio(path_wav):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", MP3, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    voz = np.frombuffer(raw, np.float32).astype(np.float64)
    n = int(DUR * SR)
    v = np.zeros(n); v[:min(n, len(voz))] = voz[:n]
    fr = v[: len(v) // 4800 * 4800].reshape(-1, 4800)
    fr_r = np.sqrt((fr ** 2).mean(1))
    v_rms = float(np.sqrt(np.mean(fr_r[fr_r > 0.3 * fr_r.max() * 0.2] ** 2)))  # RMS da fala ativa
    mus = music(DUR)
    mus *= (v_rms * 10 ** (-14 / 20)) / rms(mus)  # música 14 dB abaixo da voz
    fx = np.zeros(n)
    cache = {}
    for t0, nm, g in SFX:
        if nm not in cache:
            s = make_sfx(nm)
            act = s[np.abs(s) > 0.02 * np.abs(s).max()]
            cache[nm] = s / rms(act)
        s = cache[nm] * v_rms * 10 ** ((-12 + g) / 20)  # efeitos ~12–15 dB abaixo da voz
        i = int(t0 * SR)
        s = s[: n - i]
        fx[i:i + len(s)] += s
    mix = np.stack([v + fx, v + fx], 1) + mus
    fe = int(0.2 * SR)
    mix[-fe:] *= np.linspace(1, 0, fe)[:, None]
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    with wave.open(path_wav, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())


# ---------------------------------------------------------------- main
FR = os.path.join(S, "frames")
if __name__ == "__main__":
    os.makedirs(FR, exist_ok=True)
    only = os.environ.get("ONLY")  # ex.: ONLY=0,100,300 para prévias
    m = mouth_track()
    frames = [int(x) for x in only.split(",")] if only else list(range(NF))
    if only:
        init_worker(m)
        for f in frames:
            p = os.path.join(FR, f"{f:05d}.png")
            if os.path.exists(p):
                os.remove(p)
            render(f)
        sys.exit(0)
    with Pool(os.cpu_count(), initializer=init_worker, initargs=(m,)) as pool:
        for i, _ in enumerate(pool.imap_unordered(render, frames, chunksize=8)):
            if i % 150 == 0:
                print("quadro", i, "/", NF, flush=True)
    wav = os.path.join(S, "mix.wav")
    build_audio(wav)
    # loudnorm em 2 passadas: −14 LUFS, pico −1 dBTP
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", "loudnorm=I=-14:TP=-1.6:LRA=4:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    js = json.loads(meas[meas.rindex("{"): meas.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.6:LRA=4:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}"
          f":measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(FR, "%05d.png"), "-i", wav,
                    "-af", ln + ",aresample=48000", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", OUT], check=True)
    print("OK", OUT)
