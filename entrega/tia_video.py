#!/usr/bin/env python3
"""Tia Nastácia — 'Gelo entre os dedos' (lombar). Um único script: transcrição já feita (words.json),
cenas SVG por quadro (Tia só pelo código da skill), legenda palavra a palavra, efeitos e música
sintetizados, mixagem e montagem no ffmpeg.
Uso: python3 tia_video.py            -> render completo
     python3 tia_video.py prev 1.0 9.4 ...  -> PNGs de conferência
"""
import json, math, random, os, sys, re, io, subprocess
import numpy as np, soundfile as sf
from multiprocessing import Pool
import cairosvg
from PIL import Image, ImageDraw, ImageFont
import tia_nastacia as TN

D = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
SR = 48000
VOZ = os.path.join(D, "voz.mp3")

# ---------------------------------------------------------------- palavras (MP3)
RAW = json.load(open(os.path.join(D, "words.json")))
NUM = {"três": "3", "oito": "8", "dez": "10", "dois": "2"}
KEY = {"gelo", "dedão", "3", "médico", "nunca", "curado", "cliente", "perdido", "fígado", "1", "cabeça", "frio",
       "interrompe", "lombar", "remédio", "sentada", "leve", "paninho", "queimar", "2", "comum", "8", "10",
       "piorar", "mexer", "rápido", "morninha", "20", "musculatura", "vira", "braços", "febre", "formigamento",
       "fraca", "médica", "séculos", "ninguém", "besteira", "nastácia"}
WD = []
for w, a, b in RAW:
    k = re.sub(r"[^\wÀ-ÿ]", "", w).lower()
    if k == "anastácia": k = "nastácia"  # o MP3 diz "Tia Nastácia"; a transcrição juntou o "a"
    k = NUM.get(k, k)
    WD.append(dict(txt=k[:1].upper() + k[1:], key=k in KEY, a=a, b=b, raw=k))
T_END = WD[-1]["b"] + 1.0
NF = int(math.ceil(T_END * FPS))

# ---------------------------------------------------------------- envelope da voz (boca nas sílabas)
def _load_voice():
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", VOZ, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()
VOICE = _load_voice()
HOP = SR // 100
_fr = VOICE[: len(VOICE) // HOP * HOP].reshape(-1, HOP)
ENV = np.sqrt((_fr ** 2).mean(1))
ENV = np.convolve(ENV, np.ones(4) / 4, "same")
ENV = ENV / np.percentile(ENV[ENV > ENV.max() * 0.05], 90)

def env(t):
    i = int(t * 100)
    return float(ENV[i]) if 0 <= i < len(ENV) else 0.0

def nsyl(w):
    return max(1, len(re.findall(r"[aeiouáéíóúâêôãõày]+", w.lower())))

def mouth(t):
    """None = boca fechada (pausa); 0..1 = abertura no ritmo das sílabas + energia real da voz."""
    for i, w in enumerate(WD):
        if w["a"] <= t < w["b"]:
            u = (t - w["a"]) / (w["b"] - w["a"])
            s = abs(math.sin(math.pi * u * nsyl(w["raw"]))) ** 0.7
            e = min(1.0, env(t))
            if e < 0.07: return None if (w["b"] - t) > 0.12 else 0.0
            return max(0.0, min(1.0, 0.25 * s + 0.75 * e * (0.35 + 0.65 * s)))
        if i + 1 < len(WD) and w["b"] <= t < WD[i + 1]["a"]:
            return 0.0 if WD[i + 1]["a"] - w["b"] < 0.12 else None
    return None

def talk_energy(t):
    return min(1.0, env(t))

# ---------------------------------------------------------------- boca de perfil (única adaptação da skill)
_AB = [None]
_boca_orig = TN.boca
def _boca_lado(x, y, expressao, w=10):
    a = _AB[0]
    if a is None or a < 0.08:
        return _boca_orig(x, y, "feliz", w)
    rx, ry = 4.5 + 2.8 * a, 2.5 + 8.0 * a
    s = f'<ellipse cx="{x+1:.1f}" cy="{y+3:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{TN.C["boca"]}"/>'
    if a > 0.45:
        s += f'<ellipse cx="{x+1:.1f}" cy="{y+3+ry*0.55:.1f}" rx="{rx*0.6:.1f}" ry="{ry*0.3:.1f}" fill="#C2452D"/>'
    return s
TN.boca = _boca_lado

# ---------------------------------------------------------------- easing
def cl(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def eio(x):
    x = cl(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eob(x, s=1.9):
    x = cl(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def pop(t, t0, d=0.3): return 0.0 if t < t0 else eob((t - t0) / d)
def fin(t, t0, d=0.25): return cl((t - t0) / d)
def antic(u):
    """antecipação (recua) -> vai -> passa um pouco (overshoot) -> assenta."""
    if u <= 0: return 0.0
    if u < 0.2: return -0.07 * math.sin(math.pi / 2 * u / 0.2)
    v = (u - 0.2) / 0.8
    if v >= 1: return 1.0
    return -0.07 + 1.07 * eob(v, 1.3)
def track(t, keys, dur=0.5):
    """keys: [(t0, {pose}), (t1, {...}), ...] -> pose interpolada com antecipação/overshoot."""
    out = dict(keys[0][1])
    for i in range(1, len(keys)):
        u = antic((t - keys[i][0]) / dur)
        for k, v in keys[i][1].items():
            prev = keys[i - 1][1].get(k, out.get(k, 0))
            out[k] = out.get(k, prev) + (v - prev) * u
    return out
def wob(t, f=1.0, ph=0.0): return math.sin(2 * math.pi * f * t + ph)

# ---------------------------------------------------------------- texto
FI = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", 100)
def tw(s, size): return FI.getlength(s) * size / 100
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")
def text(s, x, y, size, fill="#FFFFFF", anchor="middle", stroke=None, sw=0, w=800):
    base = f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="Inter" font-weight="{w}" font-size="{size}" '
    st = (base + f'fill="{stroke}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round">{esc(s)}</text>') if stroke else ""
    return st + base + f'fill="{fill}">{esc(s)}</text>'

NAVY, RED, GREEN, YEL, ORANGE, PURPLE, CYAN = "#0A1C54", "#E8263A", "#22AA64", "#FFC83B", "#F07918", "#7B4BDB", "#29B6F6"
P1, P2, P3 = "#3D7BEA", "#1B3C8F", "#0F2A6B"   # objetos de cena em azul

def pill(s, cx, cy, bg, fg="#FFFFFF", size=34, border="#FFFFFF", bw=5, sc=1.0, op=1.0):
    if sc <= 0.01 or op <= 0.01: return ""
    w = tw(s, size) + size * 1.4; h = size * 1.8
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sc:.3f})" opacity="{op:.2f}">'
            f'<rect x="{-w/2+3:.1f}" y="{-h/2+6:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="#000" opacity="0.18"/>'
            f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{bg}" stroke="{border}" stroke-width="{bw}"/>'
            + text(s, 0, size * 0.36, size, fg) + "</g>")

def callout(s, px, py, cx, cy, bg, t, t0, size=32):
    """rótulo ligado por linha fina a um ponto do corpo; entra com pop."""
    k = pop(t, t0, 0.3)
    if k <= 0: return ""
    lx = px + (cx - px) * cl(k); ly = py + (cy - py) * cl(k)
    return (f'<path d="M{px:.0f},{py:.0f} L{lx:.0f},{ly:.0f}" stroke="#FFFFFF" stroke-width="4" stroke-dasharray="2 8" stroke-linecap="round"/>'
            f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{9*k:.1f}" fill="#FFFFFF" stroke="{bg}" stroke-width="4"/>'
            + pill(s, cx, cy, bg, size=size, sc=k))

def check(cx, cy, r, sc):
    if sc <= 0.01: return ""
    return (f'<g transform="translate({cx:.0f},{cy:.0f}) scale({sc:.3f})"><circle r="{r}" fill="{GREEN}" stroke="#fff" stroke-width="6"/>'
            f'<path d="M{-r*.45:.0f},0 L{-r*.1:.0f},{r*.35:.0f} L{r*.5:.0f},{-r*.35:.0f}" fill="none" stroke="#fff" stroke-width="{r*.22:.0f}" stroke-linecap="round" stroke-linejoin="round"/></g>')

def xmark(cx, cy, r, sc, rot=0):
    if sc <= 0.01: return ""
    return (f'<g transform="translate({cx:.0f},{cy:.0f}) rotate({rot:.1f}) scale({sc:.3f})"><circle r="{r}" fill="{RED}" stroke="#fff" stroke-width="6"/>'
            f'<path d="M{-r*.38:.0f},{-r*.38:.0f} L{r*.38:.0f},{r*.38:.0f} M{r*.38:.0f},{-r*.38:.0f} L{-r*.38:.0f},{r*.38:.0f}" stroke="#fff" stroke-width="{r*.22:.0f}" stroke-linecap="round"/></g>')

def zigzag(x, y, L, ang, t, col="#FFFFFF", sw=6):
    a = math.radians(ang); pts = []
    for i in range(7):
        d = L * i / 6; o = (12 if i % 2 else -12)
        pts.append((x + d * math.cos(a) - o * math.sin(a), y + d * math.sin(a) + o * math.cos(a)))
    return f'<polyline points="{" ".join(f"{p:.0f},{q:.0f}" for p, q in pts)}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'

def ring(cx, cy, r, frac, big, small, col=ORANGE, sc=1.0):
    if sc <= 0.01: return ""
    a = 2 * math.pi * cl(frac); x2 = r * math.sin(a); y2 = -r * math.cos(a)
    arc = (f'<path d="M0,{-r} A{r},{r} 0 {1 if a > math.pi else 0} 1 {x2:.1f},{y2:.1f}" fill="none" stroke="{col}" stroke-width="12" stroke-linecap="round"/>'
           if frac > 0.002 else "")
    return (f'<g transform="translate({cx:.0f},{cy:.0f}) scale({sc:.3f})"><circle r="{r+14}" fill="#fff" stroke="{NAVY}" stroke-width="4"/>'
            f'<circle r="{r}" fill="none" stroke="#DCE6F7" stroke-width="12"/>{arc}'
            + text(big, 0, r * 0.28, r * 0.95, NAVY) + text(small, 0, r * 0.75, r * 0.3, NAVY) + "</g>")

def sparkles(cx, cy, t, t0, n=8, R=120, col="#FFFFFF", seed=1):
    dt = t - t0
    if dt < 0 or dt > 0.8: return ""
    rnd = random.Random(seed); s = ""
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi); r = R * (0.4 + 0.8 * eio(dt / 0.6)) * rnd.uniform(0.7, 1.2)
        k = (1 - dt / 0.8) * rnd.uniform(0.6, 1.0) * 16
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        s += f'<path d="M{x:.0f},{y-k:.0f} Q{x:.0f},{y:.0f} {x+k:.0f},{y:.0f} Q{x:.0f},{y:.0f} {x:.0f},{y+k:.0f} Q{x:.0f},{y:.0f} {x-k:.0f},{y:.0f} Q{x:.0f},{y:.0f} {x:.0f},{y-k:.0f} Z" fill="{col}"/>'
    return s

def frost(cx, cy, t, t0, n=14, R=260, seed=3):
    dt = t - t0
    if dt < 0 or dt > 0.7: return ""
    rnd = random.Random(seed); s = ""
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi); sp = rnd.uniform(0.6, 1.0)
        r = R * sp * (1 - (1 - dt / 0.7) ** 3); k = rnd.uniform(8, 18) * (1 - dt / 0.7)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a) + 120 * dt * dt
        s += f'<rect x="{x-k/2:.0f}" y="{y-k/2:.0f}" width="{k:.0f}" height="{k:.0f}" rx="3" transform="rotate({dt*400+i*30:.0f},{x:.0f},{y:.0f})" fill="{"#E8F8FF" if i % 2 else "#9FDcFF"}" opacity="0.95"/>'
    return s

def confetti(t, t0, n=80, seed=7):
    dt = t - t0
    if dt < 0: return ""
    rnd = random.Random(seed); cols = [YEL, RED, GREEN, "#FFFFFF", ORANGE, CYAN, PURPLE]; s = ""
    for i in range(n):
        x0 = rnd.choice([120, 960]) + rnd.uniform(-60, 60); y0 = 1100 + rnd.uniform(-80, 80)
        vx = (1 if x0 < 540 else -1) * rnd.uniform(150, 650); vy = -rnd.uniform(1300, 2200)
        tt = dt; drag = 1 - math.exp(-2.2 * tt)
        x = x0 + vx / 2.2 * drag + 30 * wob(t, rnd.uniform(.6, 1.4), i)
        y = y0 + vy / 2.2 * drag + 900 * tt * tt * 0.5 + 260 * tt
        if y > 2000: continue
        rot = tt * rnd.uniform(200, 700); c = rnd.choice(cols); fl = abs(math.cos(tt * rnd.uniform(4, 10)))
        s += f'<rect x="-8" y="-13" width="16" height="26" rx="3" fill="{c}" transform="translate({x:.0f},{y:.0f}) rotate({rot:.0f}) scale({fl:.2f},1)"/>'
    return s

# ---------------------------------------------------------------- Tia (só pelo código da skill)
_SHADOW = re.compile(r'<ellipse cx="200" cy="866"[^>]*/>')
def tia(t, view, pose=None, x=540, y=1700, h=1150, flip=False, rot=0.0, anchor=(200, 850), talk=True,
        expr=None, recolor=None, op=1.0, squash=0.0, shadow=True):
    ab = mouth(t) if talk else None
    if view == "lado":
        _AB[0] = ab
        svg = TN.tia_svg("lado", pose, expr or "feliz")
    elif view == "frente":
        svg = TN.tia_svg("frente", pose, expr or ("falando" if ab is not None else "feliz"), abertura=ab)
    else:
        svg = TN.tia_svg("costas", pose, "feliz")
    inner = _SHADOW.sub("", svg[svg.index(">") + 1: svg.rindex("</svg>")])
    if recolor: inner = re.sub(r"#[0-9A-Fa-f]{6}", recolor, inner)
    s = h / 760.0
    br = 0.010 * wob(t, 1 / 3.3)                       # respiração sutil
    e = talk_energy(t) if talk else 0
    sy = s * (1 + br - squash); sx = s * (1 - 0.4 * br + 0.6 * squash) * (-1 if flip else 1)
    sh = ""
    if shadow:
        sh = f'<ellipse cx="{x:.0f}" cy="{y+8:.0f}" rx="{150*s:.0f}" ry="{16*s:.0f}" fill="#000" opacity="0.2"/>'
    return sh + (f'<g opacity="{op:.2f}" transform="translate({x:.1f},{y:.1f}) rotate({rot:.2f}) scale({sx:.4f},{sy:.4f}) '
                 f'translate({-anchor[0]},{-anchor[1]})">{inner}</g>')

def vb(px, py, x, y, h, anchor=(200, 850), flip=False, rot=0.0):
    """ponto do viewBox da Tia -> pixel na tela."""
    s = h / 760.0; dx = (px - anchor[0]) * s * (-1 if flip else 1); dy = (py - anchor[1]) * s
    r = math.radians(rot)
    return x + dx * math.cos(r) - dy * math.sin(r), y + dx * math.sin(r) + dy * math.cos(r)

def xray(m):
    c = m.group(0); r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
    l = (0.3 * r + 0.59 * g + 0.11 * b) / 255
    return "#%02X%02X%02X" % (int(110 + 120 * l), int(170 + 70 * l), 255)

# ---------------------------------------------------------------- objetos
# pé visto de cima (igual ao original): dedos atrás da borda do peito do pé = presos ao pé
BODY = ("M -108,-92 Q -60,-104 -22,-92 Q 20,-84 56,-74 Q 92,-64 110,-44 "
        "C 116,40 104,150 84,250 Q 0,292 -84,250 C -104,150 -116,30 -108,-92 Z")
BODY_LEG = ("M -108,-92 Q -60,-104 -22,-92 Q 20,-84 56,-74 Q 92,-64 110,-44 "
            "C 116,40 104,150 90,260 L 84,760 L -84,760 L -90,260 C -104,150 -116,30 -108,-92 Z")
TOES = [(-62, -128, 41, 50), (4, -124, 26, 36), (46, -110, 23, 31), (80, -92, 20, 27), (106, -68, 16, 22)]
ICE_AT = (-24, -150)       # entre o dedão e o segundo dedo
def foot(cx, cy, s, t, cold=0.0, flip=False, fill=None, parch=False, leg=False):
    C = TN.C; fill = fill or C["pele"]
    stroke = "#8A5A2B" if parch else C["contorno"]
    o = [f'<g transform="translate({cx:.0f},{cy:.0f}) scale({s*(-1 if flip else 1):.3f},{s:.3f})">']
    for (x, y, rx, ry) in TOES:
        o.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="5"/>')
        if not parch:
            o.append(f'<ellipse cx="{x+rx*0.35:.0f}" cy="{y+ry*0.05:.0f}" rx="{rx*0.28:.0f}" ry="{ry*0.5:.0f}" fill="{C["pele_sombra"]}" opacity="0.6"/>'
                     f'<ellipse cx="{x:.0f}" cy="{y-ry*0.3:.0f}" rx="{rx*0.55:.0f}" ry="{ry*0.42:.0f}" fill="#E8261A" stroke="#7A140C" stroke-width="3"/>'
                     f'<ellipse cx="{x-rx*0.18:.0f}" cy="{y-ry*0.42:.0f}" rx="{rx*0.14:.0f}" ry="{ry*0.14:.0f}" fill="#FFB3A8"/>')
    body = BODY_LEG if leg else BODY
    o.append(f'<path d="{body}" fill="{fill}" stroke="{stroke}" stroke-width="5" stroke-linejoin="round"/>')
    if not parch:
        cid = "fc%d" % int(cx * 7 + cy * 3 + s * 100)
        o.append(f'<clipPath id="{cid}"><path d="{body}"/></clipPath><g clip-path="url(#{cid})">'
                 f'<path d="M60,-90 C110,40 100,300 80,800 L140,800 L140,-90 Z" fill="{C["pele_sombra"]}"/>'
                 f'<ellipse cx="-60" cy="40" rx="11" ry="80" fill="{C["pele_brilho"]}" opacity="0.85"/></g>')
        for x0, x1 in ((-40, -50), (0, -6), (36, 34), (68, 62)):
            o.append(f'<path d="M{x0},-60 Q{(x0+x1)/2+6:.0f},40 {x1},150" fill="none" stroke="{C["pele_sombra"]}" stroke-width="4" stroke-linecap="round" opacity="0.8"/>')
    o.append("</g>")
    return "".join(o)

def ice(x, y, s, rot=0.0, op=1.0):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s:.3f})" opacity="{op:.2f}">'
            f'<path d="M-22,-12 L0,-26 L24,-14 L24,14 L2,28 L-22,16 Z" fill="#A6DDFB" stroke="#3E8FC9" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M-22,-12 L0,-26 L24,-14 L2,-1 Z" fill="#E4F6FF" stroke="#3E8FC9" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M2,-1 L2,28" stroke="#3E8FC9" stroke-width="3"/>'
            f'<path d="M-15,-3 L-15,10" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round"/></g>')

def card(cx, cy, w, h, sc=1.0, fill="#FFFFFF", r=36):
    return (f'<g transform="translate({cx:.0f},{cy:.0f}) scale({sc:.3f})"><rect x="{-w/2+6}" y="{-h/2+12}" width="{w}" height="{h}" rx="{r}" fill="#000" opacity="0.2"/>'
            f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{NAVY}" stroke-width="5"/></g>')

def person(x, y, red, k):
    if k <= 0.01: return ""
    c = RED if red else "#B6C3E0"; o = "#8E1220" if red else "#7D8BAE"
    z = zigzag(x - 18, y + 50, 36, 0, 0, "#fff", 4) if red else ""
    return (f'<g transform="translate({x:.0f},{y:.0f}) scale({k:.3f}) translate({-x:.0f},{-y:.0f})">'
            f'<circle cx="{x}" cy="{y-30}" r="22" fill="{c}" stroke="{o}" stroke-width="4"/>'
            f'<rect x="{x-26}" y="{y}" width="52" height="78" rx="24" fill="{c}" stroke="{o}" stroke-width="4"/>{z}</g>')

# ---------------------------------------------------------------- cenário base
def background(extra=""):
    return (f'<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/>'
            f'<stop offset="0.46" stop-color="#2259CC"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
            f'<radialGradient id="spot" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0.16"/>'
            f'<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="hot" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#FF5A2A" stop-opacity="0.95"/>'
            f'<stop offset="0.55" stop-color="#FF3B1F" stop-opacity="0.45"/><stop offset="1" stop-color="#FF3B1F" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="cool" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#BFF0FF" stop-opacity="0.95"/>'
            f'<stop offset="0.55" stop-color="#6FD0FF" stop-opacity="0.4"/><stop offset="1" stop-color="#6FD0FF" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="warm" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#FFB347" stop-opacity="0.8"/>'
            f'<stop offset="1" stop-color="#FF8A1F" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="vig" cx="0.5" cy="0.5" r="0.75"><stop offset="0.55" stop-color="#B0001A" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="#B0001A" stop-opacity="0.85"/></radialGradient></defs>'
            f'<rect x="-400" y="-400" width="1880" height="2720" fill="url(#bg)"/>'
            f'<rect x="-400" y="883" width="1880" height="1500" fill="#1C4DB5" opacity="0.55"/>'
            f'<rect x="-400" y="881" width="1880" height="4" fill="#346ACE"/>'
            f'<ellipse cx="540" cy="900" rx="620" ry="700" fill="url(#spot)"/>{extra}')

def title(s, t, t0, sub=None, sub_t=None, sub_col=RED, out_t=None):
    o = ""
    k = pop(t, t0, 0.3)
    if out_t is not None and t >= out_t: k = 0
    if k > 0:
        o += pill(s, 540, 172, "#FFFFFF", "#111111", size=40, border="#111111", bw=3, sc=k)
    if sub and sub_t is not None:
        k2 = pop(t, sub_t, 0.3)
        if k2 > 0: o += pill(sub, 540, 252, sub_col, size=32, sc=k2)
    return o

# ---------------------------------------------------------------- tremidas (impactos)
SHAKES = [(0.9, 12), (6.96, 6), (9.34, 8)]
def shake(t):
    x = y = 0.0
    for t0, A in SHAKES:
        d = t - t0
        if 0 <= d < 0.45:
            k = A * math.exp(-9 * d); x += k * math.sin(d * 75); y += k * math.cos(d * 61)
    return x, y

def cam(t, t0, t1, fx=540, fy=900, push=0.035, punch=0.025, zooms=()):
    lt = t - t0; dur = max(0.1, t1 - t0)
    s = 1 + push * eio(lt / dur) + punch * (1 - eob(lt / 0.35))
    for (zt, zs, zx, zy) in zooms:
        k = antic((t - zt) / 0.5)
        s *= 1 + (zs - 1) * k; fx += (zx - fx) * cl(k); fy += (zy - fy) * cl(k)
    sx, sy = shake(t)
    return f"translate({fx+sx:.1f},{fy+sy:.1f}) scale({s:.4f}) translate({-fx:.1f},{-fy:.1f})"

# ================================================================= CENAS
def sc_hook(t, t0, t1):          # 0.0  gelo entre os dedos
    g = ""
    fy = 900
    cold = cl((t - 0.9) / 0.4)
    g += f'<ellipse cx="540" cy="{fy+30}" rx="330" ry="420" fill="url(#spot)"/>'
    g += foot(540, fy, 2.0, t, cold, leg=True)
    ix, iy = 540 + ICE_AT[0] * 2.0, fy + ICE_AT[1] * 2.0
    if t < 0.9:                    # cai com gravidade
        u = cl((t - 0.15) / 0.75); y = -150 + (iy + 150) * u * u; rot = 200 * (1 - u)
        if t >= 0.15: g += ice(ix, y, 2.4, rot)
    else:                          # quica (squash) e fica tremendo
        d = t - 0.9; b = abs(math.sin(d * 14)) * 40 * math.exp(-6 * d)
        g += ice(ix, iy - b, 2.4, 0)
        g += sparkles(ix + 30, iy - 30, t, 1.0, 6, 70) + sparkles(ix - 20, iy - 10, t, 2.6, 5, 60, seed=4)
    g += frost(ix, iy, t, 0.9)
    if t >= 1.0:                   # tremedeira de frio
        for i, (dx, dy) in enumerate([(-260, -360), (250, -380), (-300, -150), (300, -120)]):
            k = cl((t - 1.0 - i * 0.1) / 0.3)
            g += f'<path d="M{540+dx},{fy+dy} q12,-14 0,-28 q-12,-14 0,-28" fill="none" stroke="#BFEFFF" stroke-width="7" stroke-linecap="round" opacity="{k:.2f}"/>'
    k = pop(t, 1.54, 0.3)          # seta "bem entre"
    if k > 0:
        b = 0
        g += (f'<g transform="translate({ix-150+b:.0f},{iy-170+b:.0f}) rotate(40) scale({k:.2f})"><path d="M-70,-16 L20,-16 L20,-42 L72,0 L20,42 L20,16 L-70,16 Z" '
              f'fill="{YEL}" stroke="{NAVY}" stroke-width="6" stroke-linejoin="round"/></g>')
    # contagem 3-2-1
    n = 3 if t < 4.96 else 2 if t < 5.46 else 1
    g_ui = ring(860, 520, 70, cl((t - 4.46) / 1.5), str(n), "SEG", RED, pop(t, 4.46))
    ui = title("GELO ENTRE OS DEDOS", t, 0.05, "SÓ 3 SEGUNDOS", 4.16) + g_ui
    return cam(t, t0, t1, 540, 640, push=0.05, punch=0.15), g, ui

def sc_nunca(t, t0, t1):         # 6.0  "isso o seu médico nunca vai te ensinar"
    p = track(t, [(t0, dict(ombro_e=10, cotovelo_e=-20, ombro_d=10, cotovelo_d=-20)),
                  (6.5, dict(ombro_d=40, cotovelo_d=110))], 0.45)
    g = tia(t, "frente", p, 540, 1660, 1000)
    k = cl((t - 6.96) / 0.2) * 0.7
    ui = f'<rect width="1080" height="1920" fill="url(#vig)" opacity="{k:.2f}"/>' if t >= 6.96 else ""
    ui += title("NINGUÉM TE CONTA", t, 6.0) + pill("SEGREDO?", 830, 760, RED, size=38, sc=pop(t, 7.0)) if t >= 6.0 else ""
    return cam(t, t0, t1, 540, 640, punch=0.025, zooms=[(6.85, 1.15, 540, 900)]), g, ui

def sc_ficha(t, t0, t1):         # 8.5  paciente curado = cliente perdido
    g = card(540, 800, 760, 600, fill=P2, r=40)
    g += f'<g transform="translate(470,800) rotate(-4)"><rect x="-230" y="-250" width="420" height="500" rx="18" fill="#FFFFFF" stroke="{NAVY}" stroke-width="5"/>'
    g += text("FICHA", -20, -190, 40, NAVY)
    for i in range(6): g += f'<rect x="-180" y="{-140+i*48}" width="{300 - (i%3)*60}" height="14" rx="7" fill="#C9D4EA"/>'
    g += f'<rect x="-60" y="-275" width="120" height="44" rx="12" fill="#8EA3C8" stroke="{NAVY}" stroke-width="4"/></g>'
    # carimbo: sobe (antecipação) e bate em 9.34
    if t < 9.34:
        lift = -260 - 80 * eio((t - 9.0) / 0.22) if t > 9.0 else -260
        u = cl((t - 9.22) / 0.12); lift = lift * (1 - u * u) if t > 9.22 else lift
        g += (f'<g transform="translate(460,{880+lift:.0f})"><rect x="-80" y="-30" width="160" height="40" rx="8" fill="{RED}" stroke="#7A140C" stroke-width="5"/>'
              f'<rect x="-22" y="-130" width="44" height="100" rx="14" fill="{P3}" stroke="{NAVY}" stroke-width="5"/>'
              f'<circle cx="0" cy="-140" r="36" fill="{P3}" stroke="{NAVY}" stroke-width="5"/></g>')
    else:
        k = eob((t - 9.34) / 0.25)
        g += (f'<g transform="translate(460,900) rotate(-12) scale({0.6+0.4*k:.2f})"><rect x="-150" y="-50" width="300" height="100" rx="12" fill="none" stroke="{RED}" stroke-width="9"/>'
              + text("CURADO", 0, 22, 62, RED) + "</g>")
        up = cl((t - 9.34) / 0.35)
        g += (f'<g transform="translate(460,{880 - 300*eio(up):.0f})" opacity="{1-up:.2f}"><rect x="-80" y="-30" width="160" height="40" rx="8" fill="{RED}" stroke="#7A140C" stroke-width="5"/>'
              f'<rect x="-22" y="-130" width="44" height="100" rx="14" fill="{P3}" stroke="{NAVY}" stroke-width="5"/></g>')
    # saco de dinheiro: entra em "cliente", voa embora em "perdido"
    k = pop(t, 10.24, 0.3)
    if k > 0:
        fly = eio((t - 10.75) / 0.35); fx = 800; fy = 700 + 40 * fly; r = 0; k *= 1 - fly
        g += (f'<g transform="translate({fx:.0f},{fy:.0f}) rotate({r:.0f}) scale({k:.2f})"><path d="M-70,10 Q-80,-60 -30,-80 L-40,-110 L40,-110 L30,-80 Q80,-60 70,10 Q60,80 0,80 Q-60,80 -70,10 Z" '
              f'fill="{GREEN}" stroke="#0E5A33" stroke-width="6"/>' + text("R$", 0, 26, 56, "#FFFFFF") + "</g>")
        g += xmark(800, 700, 60, pop(t, 10.75) * (1 if t < 11.5 else 1))
    ui = title("PACIENTE CURADO", t, 8.92, "CLIENTE PERDIDO", 10.68)
    if t > 10.75:
        k = cl((t - 10.75) / 0.2)
        ui += f'<g transform="translate(540,1180) rotate(-3)">' + text("womp womp...", 0, 0, 44, "#FFFFFF", w=700) + "</g>" if k > 0 else ""
    return cam(t, t0, t1, 540, 800, punch=0.025, zooms=[(9.2, 1.08, 460, 880)]), g, ui

def sc_mapa(t, t0, t1):          # 11.84  ponto fígado 1
    k = pop(t, t0, 0.35)
    g = f'<g transform="translate(540,800) scale({k:.3f}) rotate(-2)">'
    g += '<path d="M-330,-420 L320,-430 L340,-150 L330,420 L-320,430 L-340,120 Z" fill="#F2E2B8" stroke="#B9975A" stroke-width="8" stroke-linejoin="round"/>'
    g += '<path d="M-300,-380 L290,-390 L300,380 L-290,390 Z" fill="none" stroke="#D9C28E" stroke-width="4" stroke-dasharray="14 10"/>'
    g += foot(0, 40, 1.35, t, 0, fill="#F7E9C6", parch=True)
    px, py = -62 * 1.35, 40 + (-150) * 1.35
    pk = pop(t, 12.58, 0.3)
    for i in range(3):
        rr = ((t * 1.4 + i / 3) % 1)
        g += f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{20+70*rr:.0f}" fill="none" stroke="{RED}" stroke-width="5" opacity="{(1-rr)*pk:.2f}"/>'
    g += f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{18*pk:.1f}" fill="{RED}" stroke="#fff" stroke-width="5"/>'
    g += "</g>"
    g += callout("FÍGADO 1", 540 + px * k, 800 + py * k, 300, 330, RED, t, 13.38, 36)
    ui = title("PONTO FÍGADO 1", t, 11.84)
    return cam(t, t0, t1, 540, 640, punch=0.025, zooms=[(13.3, 1.12, 500, 560)]), g, ui

def sc_corpo(t, t0, t1):         # 14.4  do pé até a cabeça (corpo raio-x)
    X, Y, Hh = 540, 1640, 1000
    p = dict(ombro_e=14, cotovelo_e=0, ombro_d=14, cotovelo_d=0)
    g = tia(t, "frente", p, X, Y, Hh, recolor=xray, op=0.8)
    path = [(255, 858), (262, 800), (262, 700), (252, 600), (238, 520), (220, 440), (210, 340), (205, 270), (205, 200), (200, 110)]
    pts = [vb(a, b, X, Y, Hh) for a, b in path]
    u = eio(cl((t - 14.88) / 1.4)); L = [0]
    for i in range(1, len(pts)): L.append(L[-1] + math.dist(pts[i - 1], pts[i]))
    cut = u * L[-1]; dr = [pts[0]]
    for i in range(1, len(pts)):
        if L[i] <= cut: dr.append(pts[i])
        else:
            f = (cut - L[i - 1]) / (L[i] - L[i - 1]); dr.append((pts[i-1][0] + f * (pts[i][0] - pts[i-1][0]), pts[i-1][1] + f * (pts[i][1] - pts[i-1][1]))); break
    if t >= 14.88:
        d = " ".join(f"{a:.0f},{b:.0f}" for a, b in dr)
        g += f'<polyline points="{d}" fill="none" stroke="#FFFFFF" stroke-width="16" stroke-linecap="round" stroke-linejoin="round" opacity="0.5"/>'
        g += f'<polyline points="{d}" fill="none" stroke="{RED}" stroke-width="9" stroke-dasharray="20 12" stroke-dashoffset="{-t*60:.0f}" stroke-linecap="round" stroke-linejoin="round"/>'
        hx, hy = dr[-1]
        g += f'<circle cx="{hx:.0f}" cy="{hy:.0f}" r="16" fill="{YEL}" stroke="#fff" stroke-width="5"/>'
    g += f'<circle cx="{pts[0][0]:.0f}" cy="{pts[0][1]:.0f}" r="16" fill="{RED}" stroke="#fff" stroke-width="5"/>'
    hk = pop(t, 16.24, 0.3)
    if hk > 0:
        g += f'<circle cx="{pts[-1][0]:.0f}" cy="{pts[-1][1]+60:.0f}" r="{150*hk:.0f}" fill="none" stroke="{YEL}" stroke-width="8" opacity="{0.9*(1-cl((t-16.24)/0.9)):.2f}"/>'
    ui = title("PONTO FÍGADO 1", t, 11.84, "DO PÉ ATÉ A CABEÇA", 14.5, PURPLE)
    return cam(t, t0, t1, 540, 1100, punch=0.025), g, ui

def sc_nervo(t, t0, t1):         # 17.2  frio interrompe os sinais de dor
    cx, cy, w, h = 540, 820, 280, 940
    g = (f'<rect x="{cx-w/2+8}" y="{cy-h/2+14}" width="{w}" height="{h}" rx="{w/2}" fill="#000" opacity="0.2"/>'
         f'<rect x="{cx-w/2}" y="{cy-h/2}" width="{w}" height="{h}" rx="{w/2}" fill="{RED}" stroke="#FFFFFF" stroke-width="8"/>'
         f'<rect x="{cx-w/2+24}" y="{cy-h/2+24}" width="{w-48}" height="{h-48}" rx="{w/2-24}" fill="#B81B2E"/>')
    cut = t >= 17.84
    bar_y = cy - 40
    for j, (col, ox) in enumerate([(YEL, -60), ("#7FD3FF", 0), ("#FFFFFF", 60)]):
        pts = []
        for i in range(41):
            y = cy + h / 2 - 50 - i * (h - 100) / 40
            amp = 22
            if cut and y < bar_y: amp = 22 * (1 - cl((t - 17.84) / 0.4))
            pts.append((cx + ox + amp * math.sin(i * 0.7 + t * 9 + j * 2), y))
        g += f'<polyline points="{" ".join(f"{a:.0f},{b:.0f}" for a, b in pts)}" fill="none" stroke="{col}" stroke-width="10" stroke-linecap="round" opacity="{0.95 if not cut else 1}"/>'
    for j in range(3):            # pulsos de dor subindo (param no gelo)
        ph = (t * 0.9 + j / 3) % 1; y = cy + h / 2 - 60 - ph * (h - 120)
        if cut and y < bar_y + 30: y = bar_y + 30 + 10 * abs(math.sin(t * 12 + j))
        g += f'<circle cx="{cx + (j-1)*60}" cy="{y:.0f}" r="14" fill="#FFFFFF" opacity="0.9"/>'
    if cut:
        k = eob((t - 17.84) / 0.35); bx = -600 + (cx + 600) * k
        g += (f'<g transform="translate({bx:.0f},{bar_y})"><rect x="-260" y="-48" width="520" height="96" rx="30" fill="#BFEFFF" stroke="#FFFFFF" stroke-width="8"/>'
              f'<rect x="-230" y="-30" width="300" height="16" rx="8" fill="#FFFFFF" opacity="0.8"/>'
              + "".join(f'<path d="M{-220+i*55},48 l14,{26+(i%2)*14} l14,-{26+(i%2)*14}" fill="#BFEFFF" stroke="#fff" stroke-width="4"/>' for i in range(8))
              + text("STOP", 0, 22, 56, "#1E6FB8") + "</g>")
        g += frost(cx, bar_y, t, 17.9, 16, 320, 9)
    g += callout("SINAIS DE DOR", cx + 120, cy + 300, 860, 1180, RED, t, 18.62, 30)
    ui = title("INTERROMPE A DOR", t, 17.2)
    return cam(t, t0, t1, 540, 820, punch=0.025), g, ui

def sc_costas_alivio(t, t0, t1):  # 20.3  pode tirar a dor lombar quase na hora
    X, Y, Hh = 540, 1660, 980
    p = track(t, [(t0, dict(ombro_e=10, cotovelo_e=0, ombro_d=10, cotovelo_d=0)), (21.0, dict(ombro_e=22, ombro_d=22, cotovelo_e=20, cotovelo_d=20))], 0.5)
    g = tia(t, "costas", p, X, Y, Hh, talk=False)
    lx, ly = vb(200, 440, X, Y, Hh)
    cool = cl((t - 20.98) / 0.5)
    pul = 1 + 0.05 * wob(t, 0.6)
    g += f'<ellipse cx="{lx:.0f}" cy="{ly:.0f}" rx="{170*pul:.0f}" ry="{110*pul:.0f}" fill="url(#hot)" opacity="{1-cool:.2f}"/>'
    g += f'<ellipse cx="{lx:.0f}" cy="{ly:.0f}" rx="{170*pul:.0f}" ry="{110*pul:.0f}" fill="url(#cool)" opacity="{cool:.2f}"/>'
    if cool < 1:
        for i, a in enumerate([-150, -30, 200, 20]):
            g += f'<g opacity="{1-cool:.2f}">' + zigzag(lx + 150 * math.cos(math.radians(a)) - 30, ly + 90 * math.sin(math.radians(a)), 60, a, t) + "</g>"
    g += sparkles(lx, ly, t, 21.0, 10, 160, "#E8FBFF", 11)
    g += callout("DOR LOMBAR", lx - 60, ly, 260, 1150, RED, t, 20.46, 32) if t < 20.98 else callout("ALÍVIO", lx + 60, ly, 820, 1150, GREEN, t, 20.98, 34)
    ui = title("QUASE NA HORA", t, 20.3)
    return cam(t, t0, t1, 540, 1100, punch=0.025, zooms=[(20.4, 1.12, lx, ly)]), g, ui

def sc_remedio(t, t0, t1):       # 22.3  sem remédio
    g = f'<g transform="translate(540,780) scale({pop(t,t0,.3):.3f})">'
    g += '<rect x="-300" y="-190" width="600" height="380" rx="40" fill="#E8EEF8" stroke="#8FA3C7" stroke-width="8"/>'
    for i in range(4):
        for j in range(2):
            x, y = -210 + i * 140, -80 + j * 160
            g += f'<ellipse cx="{x}" cy="{y}" rx="52" ry="40" fill="#FFFFFF" stroke="#B5C3DD" stroke-width="5"/>'
            g += f'<ellipse cx="{x}" cy="{y}" rx="34" ry="22" fill="{"#F28B9B" if (i+j)%2 else "#FFFFFF"}" stroke="#C25B6B" stroke-width="4"/>'
    g += "</g>"
    g += xmark(540, 780, 190, pop(t, 22.64, 0.3), -8)
    ui = title("SEM REMÉDIO!", t, 22.3)
    return cam(t, t0, t1, 540, 800, punch=0.025), g, ui

def chair():
    return (f'<rect x="88" y="335" width="34" height="235" rx="14" fill="{P2}" stroke="{NAVY}" stroke-width="5"/>'
            f'<rect x="80" y="552" width="250" height="34" rx="14" fill="{P1}" stroke="{NAVY}" stroke-width="5"/>'
            f'<rect x="98" y="584" width="22" height="110" rx="8" fill="{P2}" stroke="{NAVY}" stroke-width="5"/>'
            f'<rect x="292" y="584" width="22" height="110" rx="8" fill="{P2}" stroke="{NAVY}" stroke-width="5"/>')

def sc_sentada(t, t0, t1):       # 23.7  sentada, encaixa e aperta 3 s
    X, Y, Hh = 420, 1500, 980; A = (200, 690)
    base = dict(tronco=4, coxa_f=88, joelho_f=-88, coxa_t=82, joelho_t=-80, ombro_f=30, cotovelo_f=60, ombro_t=12, cotovelo_t=55)
    p = track(t, [(t0, base), (24.68, dict(tronco=8, ombro_f=50, cotovelo_f=80)),
                  (25.5, dict(tronco=12, ombro_f=112, cotovelo_f=12)), (27.1, dict(tronco=16, ombro_f=70, cotovelo_f=70)),
                  (28.9, dict(tronco=6, ombro_f=40, cotovelo_f=80))], 0.5)
    s = Hh / 760.0
    g = f'<ellipse cx="{X+20}" cy="{Y+8}" rx="230" ry="24" fill="#000" opacity="0.2"/>'
    g += f'<g transform="translate({X},{Y}) scale({s:.4f}) translate({-A[0]},{-A[1]})">{chair()}</g>'
    g += tia(t, "lado", p, X, Y, Hh, anchor=A, shadow=False)
    # cartão com o pé
    k = pop(t, 24.0, 0.35); cx, cy = 840, 560
    if k > 0:
        g += card(cx, cy, 300, 380, k)
        g += f'<g transform="translate({cx},{cy}) scale({k:.3f}) translate({-cx},{-cy})">{foot(cx, cy+60, 0.62, t, cl((t-25.62)/0.5)*0.6)}'
        ix, iy = cx + ICE_AT[0] * 0.62, cy + 60 + ICE_AT[1] * 0.62
        ik = pop(t, 25.62, 0.3)
        if ik > 0: g += ice(ix, iy - 60 * (1 - ik), 0.9 * ik)
        if t > 27.24:          # dedo apertando de leve
            pr = 8 * eio((t - 27.24) / 0.3) * (1 - eio((t - 28.9) / 0.2))
            g += (f'<g transform="translate({ix+6:.0f},{iy-38+pr:.0f})"><rect x="-17" y="-90" width="34" height="80" rx="17" fill="{TN.C["pele"]}" stroke="{TN.C["contorno"]}" stroke-width="5"/>'
                  f'<rect x="-10" y="-30" width="20" height="16" rx="6" fill="#F3B48A"/></g>')
        g += "</g>"
    n = 3 if t < 28.0 else 2 if t < 28.5 else 1
    ui = title("COMO FAZER", t, 23.7)
    ui += pill("SENTADA", 540, 252, "#1E88E5", size=32, sc=pop(t, 24.68)) if t < 27.24 else pill("APERTA DE LEVE: 3 S", 540, 252, RED, size=32, sc=pop(t, 27.24))
    ui += ring(840, 860, 48, cl((t - 27.5) / 1.5), str(n), "SEG", RED, pop(t, 27.5))
    return cam(t, t0, t1, 540, 1000, punch=0.025), g, ui

def bundle(x, y, s, k1, k2, t):
    """gelo enrolado no paninho: abas dobram sobre o cubo."""
    g = f'<g transform="translate({x:.0f},{y:.0f}) scale({s:.3f}) rotate(0)">'
    g += '<rect x="-150" y="-150" width="300" height="300" rx="22" fill="#EAF3FF" stroke="#7FA8E8" stroke-width="6"/>'
    for i in range(1, 6): g += f'<path d="M{-150+i*50},-150 L{-150+i*50},150 M-150,{-150+i*50} L150,{-150+i*50}" stroke="#A9C6F2" stroke-width="5"/>'
    g += ice(0, 0, 2.6)
    for kk, sg in ((k1, -1), (k2, 1)):
        if kk > 0:
            g += (f'<g transform="translate({sg*150},0) scale({kk:.3f},1)"><path d="M0,-150 L{-sg*175},0 L0,150 Z" fill="#DCEAFF" stroke="#7FA8E8" stroke-width="6" stroke-linejoin="round"/>'
                  f'<path d="M0,-70 L{-sg*95},0 L0,70" fill="none" stroke="#A9C6F2" stroke-width="5"/></g>')
    return g + "</g>"

def sc_paninho(t, t0, t1):       # 29.18  paninho fininho, nos dois pés
    g = ""
    if t < 33.0:
        k = pop(t, t0, 0.35)
        g += bundle(540, 760, 1.25 * k, pop(t, 30.6, 0.35), pop(t, 31.0, 0.35), t)
        g += callout("FININHO", 640, 640, 820, 470, "#1E88E5", t, 31.0, 32)
        wk = pop(t, 31.72, 0.3)
        if wk > 0:
            g += pill("NÃO QUEIMA A PELE", 540, 1130, RED, size=36, sc=wk)
            g += (f'<g transform="translate(540,1010) scale({wk:.2f})"><path d="M0,-56 L58,46 L-58,46 Z" fill="{YEL}" stroke="{NAVY}" stroke-width="7" stroke-linejoin="round"/>'
                  + text("!", 0, 36, 70, NAVY) + "</g>")
    else:
        for i, (x, fl, tk) in enumerate([(340, True, 33.2), (740, False, 33.48)]):
            g += foot(x, 860, 1.05, t, 0.3, flip=fl)
            k = pop(t, tk, 0.3)
            if k > 0: g += bundle(x + ICE_AT[0] * 1.05 * (-1 if fl else 1), 860 + ICE_AT[1] * 1.05, 0.34 * k, 1, 1, t + i)
        g += check(540, 1180, 56, pop(t, 33.8))
    ui = title("GELO NUM PANINHO", t, 29.18, "NOS DOIS PÉS", 33.2, GREEN)
    return cam(t, t0, t1, 540, 820, punch=0.025 if t < 33.0 else 0.0), g, ui

def sc_dor(t, t0, t1):           # 34.82  dor lombar é muito comum
    X, Y, Hh = 540, 1660, 980
    p = track(t, [(t0, dict(ombro_e=10, cotovelo_e=0, ombro_d=10, cotovelo_d=0)), (35.0, dict(ombro_e=28, cotovelo_e=-118))], 0.45)
    g = tia(t, "costas", p, X, Y, Hh, talk=False)
    lx, ly = vb(200, 440, X, Y, Hh)
    pul = 1 + 0.06 * wob(t, 0.6)
    g += f'<ellipse cx="{lx:.0f}" cy="{ly:.0f}" rx="{180*pul:.0f}" ry="{115*pul:.0f}" fill="url(#hot)" opacity="{fin(t,35.1,.2):.2f}"/>'
    if t > 35.1:
        for i, a in enumerate([-160, -20, 200, 10]):
            g += zigzag(lx + 160 * math.cos(math.radians(a)) - 30, ly + 100 * math.sin(math.radians(a)), 60, a, t)
    g += callout("DOR LOMBAR", lx + 40, ly, 820, 1150, RED, t, 35.1, 32)
    ui = title("DOR LOMBAR É COMUM", t, 35.66)
    return cam(t, t0, t1, 540, 1150, punch=0.025, zooms=[(35.0, 1.1, lx, ly)]), g, ui

def sc_oito(t, t0, t1):          # 36.92  8 em cada 10
    g = card(540, 760, 820, 560, pop(t, t0, 0.3))
    for i in range(10):
        x, y = 540 - 300 + (i % 5) * 150, 640 + (i // 5) * 210
        red = i < 8 and t >= 37.0 + i * 0.12
        k = pop(t, t0 + 0.04 * i, 0.25) * (1 + 0.15 * (1 - eob((t - 37.0 - i * 0.12) / 0.25)) if red else 1)
        g += person(x, y, red, k)
    k = pop(t, 37.62, 0.35)
    if k > 0:
        g += f'<g transform="translate(540,1170) scale({k:.2f})">' + text("8 EM CADA 10", 0, 0, 110, YEL, stroke=NAVY, sw=14) + "</g>"
    ui = title("DOR LOMBAR É COMUM", t, 34.0) + pill("1 VEZ NA VIDA", 540, 252, ORANGE, size=32, sc=pop(t, 39.44))
    return cam(t, t0, t1, 540, 860, punch=0.025), g, ui

def sc_cama(t, t0, t1):          # 40.94  ficar parada na cama piora
    g = (f'<rect x="120" y="830" width="44" height="380" rx="16" fill="{P2}" stroke="{NAVY}" stroke-width="5"/>'
         f'<rect x="130" y="1040" width="820" height="70" rx="20" fill="{P2}" stroke="{NAVY}" stroke-width="5"/>'
         f'<rect x="150" y="1100" width="30" height="110" rx="10" fill="{P3}"/><rect x="900" y="1100" width="30" height="110" rx="10" fill="{P3}"/>'
         f'<rect x="160" y="960" width="780" height="90" rx="30" fill="#F4F7FF" stroke="#8FA3C7" stroke-width="5"/>'
         f'<ellipse cx="250" cy="950" rx="85" ry="34" fill="#FFFFFF" stroke="#8FA3C7" stroke-width="5"/>')
    g += tia(t, "lado", dict(tronco=0, coxa_f=2, joelho_f=0, coxa_t=-2, joelho_t=0, ombro_f=4, cotovelo_f=12, ombro_t=-4, cotovelo_t=10),
             590, 915, 820, rot=-90, anchor=(200, 505), shadow=False)
    g += (f'<rect x="560" y="940" width="380" height="80" rx="28" fill="#5C8FF0" stroke="{NAVY}" stroke-width="5"/>'
          f'<path d="M580,960 L920,960" stroke="#86ACF5" stroke-width="8" stroke-linecap="round"/>')
    for i in range(3):            # Zzz
        k = pop(t, t0 + 0.3 + i * 0.35, 0.3)
        if k > 0: g += f'<g transform="translate({340 + 45*i},{830 - 70*i}) scale({k:.2f})">' + text("Z", 0, 0, 40 + 14 * i, "#FFFFFF") + "</g>"
    a = (t - t0) * 720          # relógio girando (o tempo passa)
    g += (f'<g transform="translate(800,560)"><circle r="90" fill="#FFFFFF" stroke="{NAVY}" stroke-width="10"/>'
          f'<path d="M0,0 L0,-62" stroke="{NAVY}" stroke-width="9" stroke-linecap="round" transform="rotate({a:.0f})"/>'
          f'<path d="M0,0 L0,-40" stroke="{RED}" stroke-width="11" stroke-linecap="round" transform="rotate({a/12:.0f})"/><circle r="9" fill="{NAVY}"/></g>')
    if t > 42.52:
        for i, a in enumerate([200, -20]):
            g += zigzag(540 + 140 * i, 1060, 70, a, t, RED, 7)
    g += xmark(820, 790, 70, pop(t, 42.52, 0.3))
    ui = title("CAMA DEMAIS PIORA", t, 40.94) + pill("PIORA", 540, 252, RED, size=32, sc=pop(t, 42.52))
    return cam(t, t0, t1, 540, 900, punch=0.025), g, ui

def sc_anda(t, t0, t1):          # 43.6  se mexer de leve ajuda
    ph = 2 * math.pi * (t - t0) / 1.1
    s1, c1 = math.sin(ph), math.cos(ph)
    p = dict(tronco=6 + 1.5 * math.cos(2 * ph),
             coxa_f=24 * s1, joelho_f=-(6 + 48 * max(0, c1) ** 2),
             coxa_t=-24 * s1, joelho_t=-(6 + 48 * max(0, -c1) ** 2),
             ombro_f=-24 * s1, cotovelo_f=40 + 12 * max(0, -s1), ombro_t=24 * s1, cotovelo_t=40 + 12 * max(0, s1))
    bob = -9 * math.cos(2 * ph)
    g = ""
    off = ((t - t0) * 420) % 240        # chão passando
    for i in range(-1, 7):
        g += f'<rect x="{i*240 - off:.0f}" y="1745" width="120" height="14" rx="7" fill="#FFFFFF" opacity="0.18"/>'
    for i in range(3):
        sx = (900 - ((t - t0) * 900 + i * 260) % 900)
        g += f'<path d="M{sx:.0f},{700+i*170} l-120,0" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round" opacity="0.25"/>'
    g += tia(t, "lado", p, 540, 1660 + bob, 980)
    g += check(830, 640, 56, pop(t, 44.76))
    g += callout("MELHORA MAIS RÁPIDO", 600, 1020, 540, 470, GREEN, t, 45.66, 32)
    ui = title("SE MEXER AJUDA", t, 43.6)
    return cam(t, t0, t1, 540, 1000, punch=0.025), g, ui

def sc_bolsa(t, t0, t1):         # 47.18  bolsa morninha 20 min
    X, Y, Hh = 540, 1660, 980
    p = dict(ombro_e=10, cotovelo_e=0, ombro_d=10, cotovelo_d=0)
    g = tia(t, "costas", p, X, Y, Hh, talk=False)
    lx, ly = vb(200, 445, X, Y, Hh)
    k = pop(t, 47.36, 0.35)
    if k > 0:
        g += f'<ellipse cx="{lx:.0f}" cy="{ly:.0f}" rx="{230*k:.0f}" ry="{150*k:.0f}" fill="url(#warm)"/>'
        dy = -200 * (1 - cl((t - 47.36) / 0.18)) ** 2
        g += (f'<g transform="translate({lx:.0f},{ly+dy:.0f}) scale({k:.3f},{k*(1-0.12*math.exp(-8*max(0,t-47.54))):.3f})">'
              f'<rect x="-120" y="-75" width="240" height="150" rx="50" fill="#FF8A2B" stroke="#A84A0A" stroke-width="7"/>'
              + "".join(f'<path d="M-80,{-40+i*26} L80,{-40+i*26}" stroke="#E66D12" stroke-width="7" stroke-linecap="round"/>' for i in range(4))
              + f'<rect x="-30" y="-108" width="60" height="40" rx="10" fill="{P2}" stroke="{NAVY}" stroke-width="6"/>'
              f'<ellipse cx="-60" cy="-40" rx="26" ry="10" fill="#FFC08A"/></g>')
        for i in range(3):
            ph = ((t - 47.4) * 0.8 + i / 3) % 1
            sx = lx - 70 + i * 70; sy = ly - 120 - 200 * ph
            g += f'<path d="M{sx:.0f},{sy+60:.0f} q-22,-15 0,-30 q22,-15 0,-30" fill="none" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round" opacity="{0.7*math.sin(math.pi*ph):.2f}"/>'
    mk = pop(t, 50.94, 0.3)
    if mk > 0:          # musculatura soltando: vermelha -> verde
        rel = cl((t - 51.3) / 0.4)
        col = RED if rel < 0.5 else GREEN
        for sgn in (-1, 1):
            g += (f'<g transform="translate({lx+sgn*95:.0f},{ly-10:.0f}) scale({mk:.2f}) rotate({sgn*(8 - 6*rel):.1f})"><ellipse rx="34" ry="{110+12*rel:.0f}" fill="{col}" stroke="#FFFFFF" stroke-width="6"/>'
                  + "".join(f'<path d="M-16,{-70+j*35} L16,{-62+j*35}" stroke="#FFFFFF" stroke-width="4" opacity="0.7"/>' for j in range(5)) + "</g>")
        g += sparkles(lx, ly, t, 51.4, 10, 200, "#FFFFFF", 13)
    ui = title("BOLSA MORNINHA", t, 47.36, "UNS 20 MINUTOS", 48.86, ORANGE)
    ui += ring(870, 560, 66, cl((t - 49.08) / 2.2), "20", "MIN", ORANGE, pop(t, 49.08))
    return cam(t, t0, t1, 540, 1150, punch=0.025, zooms=[(47.3, 1.12, lx, ly)]), g, ui

def mini_bed(cx, cy):
    return (f'<rect x="{cx-260}" y="{cy+20}" width="520" height="34" rx="12" fill="{P2}"/>'
            f'<rect x="{cx-250}" y="{cy-16}" width="500" height="44" rx="16" fill="#F4F7FF" stroke="#8FA3C7" stroke-width="4"/>'
            f'<rect x="{cx-252}" y="{cy+50}" width="16" height="40" fill="{P3}"/><rect x="{cx+236}" y="{cy+50}" width="16" height="40" fill="{P3}"/>')

def sc_levantar(t, t0, t1):      # 52.34  vira de lado, empurra com os braços
    g = ""
    k1 = pop(t, t0, 0.35)
    if k1 > 0:
        cx, cy = 540, 600
        g += card(cx, cy, 800, 400, k1)
        g += f'<g transform="translate({cx},{cy}) scale({k1:.3f}) translate({-cx},{-cy})">'
        g += f'<circle cx="{cx-340}" cy="{cy-150}" r="30" fill="{PURPLE}"/>' + text("1", cx - 340, cy - 138, 34)
        g += text("VIRA DE LADO", cx + 20, cy - 135, 38, NAVY)
        g += mini_bed(cx, cy + 80)
        if t < 54.1:
            g += tia(t, "lado", dict(tronco=0, coxa_f=0, joelho_f=0, coxa_t=0, joelho_t=0, ombro_f=0, cotovelo_f=8, ombro_t=0, cotovelo_t=8),
                     cx + 10, cy + 50, 330, rot=-90, anchor=(200, 455), shadow=False)
        else:
            sq = 1 - eob((t - 54.1) / 0.3)
            g += tia(t, "frente", dict(ombro_e=5, cotovelo_e=10, ombro_d=5, cotovelo_d=10), cx + 10, cy + 44, 330, rot=-90,
                     anchor=(200, 470), shadow=False, squash=0.1 * sq)
        ak = cl((t - 53.94) / 0.4)
        if ak > 0:
            a = math.pi * (1.1 + 0.8 * ak)
            g += (f'<path d="M{cx+170},{cy-40} A70,70 0 0 1 {cx+170+70*math.cos(a)+70:.0f},{cy-40+70*math.sin(a):.0f}" fill="none" stroke="{ORANGE}" stroke-width="12" stroke-linecap="round"/>')
        g += "</g>"
    k2 = pop(t, 55.36, 0.35)
    if k2 > 0:
        cx, cy = 540, 1080
        g += card(cx, cy, 800, 400, k2)
        g += f'<g transform="translate({cx},{cy}) scale({k2:.3f}) translate({-cx},{-cy})">'
        g += f'<circle cx="{cx-340}" cy="{cy-150}" r="30" fill="{PURPLE}"/>' + text("2", cx - 340, cy - 138, 34)
        g += text("EMPURRA COM OS BRAÇOS", cx + 20, cy - 135, 34, NAVY)
        g += mini_bed(cx, cy + 80)
        u = antic((t - 55.5) / 0.9) * cl((t - 55.5) / 0.3 + 0.5)
        r = 32 * u
        p = dict(tronco=0, coxa_f=r, joelho_f=0, coxa_t=r, joelho_t=0, ombro_f=-(90 - r) + 12, cotovelo_f=18, ombro_t=-(90 - r) + 6, cotovelo_t=14)
        g += tia(t, "lado", p, cx + 30, cy + 46, 330, rot=-90 + r, anchor=(200, 470), shadow=False)
        for i in range(2):
            ay = cy + 40
            g += f'<path d="M{cx-150+i*44},{ay-70:.0f} l0,46 l-14,-14 M{cx-150+i*44},{ay-24:.0f} l14,-14" fill="none" stroke="#1E88E5" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
        g += "</g>"
    ui = title("PRA LEVANTAR DA CAMA", t, 52.34)
    return cam(t, t0, t1, 540, 840, punch=0.025), g, ui

def sc_alerta(t, t0, t1):        # 57.28  sinais de alerta
    g = card(540, 800, 760, 780, pop(t, t0, 0.3))
    if t >= t0 + 0.1:
        g += (f'<g transform="translate(540,500)"><path d="M0,-50 L54,44 L-54,44 Z" fill="{YEL}" stroke="{NAVY}" stroke-width="6" stroke-linejoin="round"/>'
              + text("!", 0, 34, 60, NAVY) + "</g>")
    rows = [("FEBRE", 58.42, "term"), ("FORMIGAMENTO", 59.0, "zig"), ("PERNA FRACA", 59.96, "leg"), ("NÃO PASSA", 61.04, "clock")]
    for i, (s, tk, ic) in enumerate(rows):
        k = eob((t - tk) / 0.35) if t >= tk else 0
        if k <= 0: continue
        y = 640 + i * 150; dx = 400 * (1 - k)
        g += f'<g transform="translate({dx:.0f},0)"><rect x="210" y="{y-55}" width="660" height="110" rx="26" fill="#FFF1F2" stroke="#F4B6BE" stroke-width="4"/>'
        if ic == "term":
            g += f'<rect x="262" y="{y-42}" width="22" height="62" rx="11" fill="#fff" stroke="{RED}" stroke-width="5"/><circle cx="273" cy="{y+26}" r="20" fill="{RED}"/>'
        elif ic == "zig":
            g += zigzag(240, y, 70, 0, t, ORANGE, 8)
        elif ic == "leg":
            g += f'<path d="M262,{y-40} L262,{y+2} Q262,{y+20} 290,{y+30} L300,{y+40}" fill="none" stroke="{RED}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>'
        else:
            g += f'<circle cx="275" cy="{y}" r="34" fill="#fff" stroke="{RED}" stroke-width="6"/><path d="M275,{y} L275,{y-22} M275,{y} L292,{y+8}" stroke="{RED}" stroke-width="6" stroke-linecap="round"/>'
        g += text(s, 340, y + 16, 46, RED, anchor="start") + "</g>"
    ui = title("SINAIS DE ALERTA", t, t0)
    return cam(t, t0, t1, 540, 800, punch=0.025), g, ui

def sc_medica(t, t0, t1):        # 62.2  procure uma médica
    p = track(t, [(t0, dict(ombro_e=10, cotovelo_e=0, ombro_d=10, cotovelo_d=0)), (t0 + 0.05, dict(ombro_e=38, cotovelo_e=-112, ombro_d=38, cotovelo_d=-112))], 0.45)
    g = tia(t, "frente", p, 540, 1660, 980)
    k = pop(t, 62.44, 0.35)
    if k > 0:
        g += (f'<g transform="translate(860,600) scale({k:.2f})"><circle r="88" fill="#fff" stroke="{NAVY}" stroke-width="6"/>'
              f'<path d="M-40,-50 L-40,0 Q-40,40 0,40 Q40,40 40,0 L40,-50" fill="none" stroke="{P2}" stroke-width="10" stroke-linecap="round"/>'
              f'<path d="M0,40 L0,58" stroke="{P2}" stroke-width="10"/><circle cx="0" cy="66" r="16" fill="#C9D4EA" stroke="{NAVY}" stroke-width="5"/></g>')
    ui = title("SINAIS DE ALERTA", t, 57.0, "PROCURE UMA MÉDICA", 62.26, PURPLE)
    return cam(t, t0, t1, 540, 900, punch=0.025), g, ui

def sc_historia(t, t0, t1):      # 63.58  séculos de história, quase ninguém conhece
    g = (f'<rect x="150" y="1080" width="780" height="34" rx="12" fill="{P2}" stroke="{NAVY}" stroke-width="5"/>')
    cols = ["#8E3B46", "#3E7C59", "#C08A2E", "#5B4B8A", "#2E6F9E", "#A1502C"]
    for i, c in enumerate(cols):
        hh = 190 + (i * 37) % 70; x = 180 + i * 62
        g += f'<rect x="{x}" y="{1080-hh}" width="54" height="{hh}" rx="8" fill="{c}" stroke="{NAVY}" stroke-width="4"/><rect x="{x+10}" y="{1080-hh+24}" width="34" height="10" fill="#F3D27A"/>'
    # ampulheta vira
    fl = 180 * antic((t - 63.86) / 0.7)
    sand = cl((t - 64.1) / 3.5)
    g += f'<g transform="translate(330,640) rotate({fl:.1f})">'
    g += f'<path d="M-90,-150 L90,-150 L10,0 L90,150 L-90,150 L-10,0 Z" fill="#E4F6FF" stroke="{NAVY}" stroke-width="6" stroke-linejoin="round" opacity="0.9"/>'
    top = (1 - sand) if fl > 90 else 1.0
    g += f'<path d="M{-80*top:.0f},{-10-130*top:.0f} L{80*top:.0f},{-10-130*top:.0f} L8,-6 L-8,-6 Z" fill="{YEL}" transform="rotate({180 if fl > 90 else 0})"/>' if top > 0.02 else ""
    if fl > 90 and sand < 1:
        bot = sand
        g += f'<path d="M-80,140 L80,140 L{80-60*bot:.0f},{140-110*bot:.0f} L{-80+60*bot:.0f},{140-110*bot:.0f} Z" fill="{YEL}" transform="rotate(180)"/>'
        g += f'<path d="M0,0 L0,-130" stroke="{YEL}" stroke-width="5" transform="rotate(180)" stroke-dasharray="10 6" stroke-dashoffset="{t*80:.0f}"/>'
    g += f'<rect x="-110" y="-175" width="220" height="30" rx="10" fill="{P2}" stroke="{NAVY}" stroke-width="5"/><rect x="-110" y="145" width="220" height="30" rx="10" fill="{P2}" stroke="{NAVY}" stroke-width="5"/></g>'
    # pergaminho desenrola
    u = eob((t - 64.42) / 0.5) if t >= 64.42 else 0
    if u > 0:
        h = 520 * u
        g += f'<g transform="translate(760,{560 - 260 + 30:.0f}) rotate(4)"><rect x="-170" y="0" width="340" height="{h:.0f}" fill="#F2E2B8" stroke="#B9975A" stroke-width="6"/>'
        if u > 0.8: g += f'<g opacity="{cl((u-0.8)/0.2):.2f}">{foot(0, 300, 0.75, t, 0, fill="#F7E9C6", parch=True)}<circle cx="-46" cy="{300-112}" r="12" fill="{RED}"/></g>'
        g += f'<rect x="-190" y="-14" width="380" height="32" rx="16" fill="#D9B87A" stroke="#8A6A33" stroke-width="5"/>'
        g += f'<rect x="-190" y="{h-16:.0f}" width="380" height="32" rx="16" fill="#D9B87A" stroke="#8A6A33" stroke-width="5"/></g>'
    k = pop(t, 65.68, 0.22)
    if k > 0:
        s = 1.6 - 0.6 * k
        g += (f'<g transform="translate(560,1210) rotate(-8) scale({s:.2f})" opacity="{cl(k*1.5):.2f}"><rect x="-230" y="-62" width="460" height="124" rx="16" fill="none" stroke="{RED}" stroke-width="11"/>'
              + text("SEGREDO", 0, 30, 84, RED) + "</g>")
    ui = title("SÉCULOS DE HISTÓRIA", t, 63.58)
    return cam(t, t0, t1, 540, 820, punch=0.025), g, ui

def sc_cta(t, t0, t1):           # 67.74  CTA
    base = dict(ombro_e=10, cotovelo_e=-25, ombro_d=10, cotovelo_d=-25)
    p = track(t, [(t0, base), (68.5, dict(ombro_e=22, cotovelo_e=-60, ombro_d=40, cotovelo_d=70)),
                  (69.2, dict(ombro_e=48, cotovelo_e=58, ombro_d=48, cotovelo_d=58)),
                  (69.95, dict(ombro_e=92, cotovelo_e=92, ombro_d=92, cotovelo_d=92))], 0.42)
    if t > 71.6: f = 12 * math.sin(math.pi * cl((t - 71.6) / 0.7)); p["cotovelo_e"] += f; p["cotovelo_d"] += f   # contrai o bíceps em "ajudar"
    hop = 0.0
    if 70.0 < t < 70.6:
        u = (t - 70.0) / 0.6; hop = -70 * math.sin(math.pi * u)
    sq = 0.06 * math.exp(-10 * max(0, t - 70.6)) if t > 70.6 else 0.0
    g = tia(t, "frente", p, 540, 1660 + hop, 980, squash=sq)
    # celular com "besteira"
    if t < 70.24:
        k = pop(t, 67.8, 0.35) * (1 - cl((t - 70.0) / 0.24))
        if k > 0:
            g += f'<g transform="translate(200,800) rotate(-8) scale({k:.2f})">'
            g += f'<rect x="-95" y="-170" width="190" height="340" rx="30" fill="{NAVY}" stroke="#fff" stroke-width="6"/><rect x="-78" y="-140" width="156" height="280" rx="14" fill="#E8EEF8"/>'
            off = ((t - 67.8) * 160) % 90
            for i in range(4):
                y = -130 + i * 90 - off
                if -140 < y < 90: g += f'<rect x="-66" y="{y:.0f}" width="132" height="70" rx="10" fill="#C9D4EA"/><circle cx="-40" cy="{y+35:.0f}" r="14" fill="#9AA9C9"/>'
            g += "</g>"
            g += xmark(300, 600, 46, pop(t, 69.34))
    if 69.3 < t < 70.24:
        for i, (x, y, c) in enumerate([(820, 520, YEL), (900, 640, "#FFFFFF"), (760, 420, CYAN)]):
            k = pop(t, 69.34 + i * 0.08, 0.25)
            g += f'<g transform="translate({x},{y}) scale({k:.2f})">' + text("?", 0, 30, 110, c, stroke=NAVY, sw=10) + "</g>"
    g += confetti(t, 70.24)
    ui = ""
    k = pop(t, 70.24, 0.35)
    if k > 0:
        ui += (f'<g transform="translate(540,{196 - 200*(1-k):.0f})"><rect x="-330" y="-50" width="660" height="100" rx="50" fill="{YEL}" stroke="#FFFFFF" stroke-width="6"/>'
               + text("SIGA A TIA NASTÁCIA", 0, 16, 46, NAVY) + "</g>")
        hk = 1
        ui += (f'<g transform="translate(905,150) scale({k*hk:.2f}) rotate(14)"><path d="M0,22 C-40,-6 -32,-42 -10,-42 C0,-42 0,-30 0,-30 C0,-30 0,-42 10,-42 C32,-42 40,-6 0,22 Z" '
               f'fill="{RED}" stroke="#fff" stroke-width="5"/></g>')
    if t < 70.24: ui += title("CANSADA DE BESTEIRA?", t, 67.74)
    return cam(t, t0, t1, 540, 980, punch=0.025, zooms=[(70.2, 1.05, 540, 900)]), g, ui

SCENES = [(0.0, sc_hook), (6.0, sc_nunca), (8.5, sc_ficha), (11.84, sc_mapa), (14.4, sc_corpo), (17.2, sc_nervo),
          (20.3, sc_costas_alivio), (22.3, sc_remedio), (23.7, sc_sentada), (29.18, sc_paninho), (34.82, sc_dor),
          (36.92, sc_oito), (40.94, sc_cama), (43.6, sc_anda), (47.18, sc_bolsa), (52.34, sc_levantar),
          (57.28, sc_alerta), (62.2, sc_medica), (63.58, sc_historia), (67.74, sc_cta)]

# ---------------------------------------------------------------- legenda (Rubik ExtraBold 65,3 px)
FR = ImageFont.truetype(os.path.join(D, "Rubik.ttf"), 131); FR.set_variation_by_axes([800])
def caption(img, t):
    cur = None
    for w in WD:
        if w["a"] <= t + 1e-6: cur = w
        else: break
    if cur is None: return
    k = 0.9 + 0.1 * eob((t - cur["a"]) / 0.1, 1.2)
    S = 2; fs = 65.3 * k * S
    f = FR.font_variant(size=int(round(fs))); f.set_variation_by_axes([800])
    tw_ = f.getlength(cur["txt"]); bw = int(tw_ + 48 * S * k); bh = int(76 * k * S)
    patch = Image.new("RGBA", (bw + 8, bh + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(patch)
    d.rounded_rectangle([4, 4, 4 + bw, 4 + bh], radius=int(14 * S * k), fill=(255, 255, 255, 255))
    d.text((4 + bw / 2, 4 + bh / 2 + 2 * S), cur["txt"], font=f, fill="#E4830E" if cur["key"] else "#1F2730", anchor="mm")
    patch = patch.resize((patch.width // S, patch.height // S), Image.LANCZOS)
    img.alpha_composite(patch, (540 - patch.width // 2, 1398 - patch.height // 2))

def frame(n):
    t = n / FPS
    i = max(j for j, (s, _) in enumerate(SCENES) if s <= t + 1e-9)
    t0 = SCENES[i][0]; t1 = SCENES[i + 1][0] if i + 1 < len(SCENES) else T_END
    camt, g, ui = SCENES[i][1](t, t0, t1)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
           f'<g transform="{camt}">{background()}<g stroke-linecap="round">{g}</g></g>{ui}</svg>')
    png = cairosvg.svg2png(bytestring=svg.encode())
    img = Image.open(io.BytesIO(png)).convert("RGBA")
    caption(img, t)
    return img.convert("RGB").tobytes()

# ================================================================= ÁUDIO (síntese)
rng = np.random.default_rng(5)
def tt(d): return np.arange(int(d * SR)) / SR
def noise(d): return rng.uniform(-1, 1, int(d * SR))
def lp(x, fc):
    a = math.exp(-2 * math.pi * fc / SR)
    from scipy.signal import lfilter
    return lfilter([1 - a], [1, -a], x)
def hp(x, fc): return x - lp(x, fc)
def bp(x, lo, hi): return hp(lp(x, hi), lo)
def adsr(n, a=0.005, r=0.1):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    nr = min(n, int(r * SR)); e[-nr:] *= np.linspace(1, 0, nr) if nr > 0 else 1
    return e
def sweep_sin(f0, f1, d, curve="exp"):
    t = tt(d); f = f0 * (f1 / f0) ** (t / d) if curve == "exp" else f0 + (f1 - f0) * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def saw(f, d):
    t = tt(d); ph = (np.cumsum(np.full_like(t, f) if np.isscalar(f) else f) / SR) % 1
    return 2 * ph - 1

def sfx_whoosh(d=0.32, hi=False):
    from scipy.signal import stft, istft
    x = noise(d); _, _, Z = stft(x, SR, nperseg=512)
    fr = np.linspace(0, SR / 2, Z.shape[0]); n = Z.shape[1]
    for i in range(n):
        u = i / max(1, n - 1); c = (900 + 3500 * math.sin(math.pi * u)) * (1.8 if hi else 1)
        Z[:, i] *= np.exp(-((fr - c) / (c * 0.5)) ** 2) * math.sin(math.pi * u) ** 1.5
    _, y = istft(Z, SR, nperseg=512); return y[: int(d * SR)]
def sfx_pop(): return sweep_sin(900, 320, 0.07) * np.exp(-tt(0.07) * 40)
def sfx_ding(f=1320, d=0.7):
    t = tt(d); return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * k) for a, m, k in [(1, 1, 6), (.5, 2.76, 9), (.25, 5.4, 14)])
def sfx_boom(): return sweep_sin(90, 38, 0.8) * np.exp(-tt(0.8) * 4.5) + 0.4 * lp(noise(0.8), 200) * np.exp(-tt(0.8) * 8)
def sfx_thud(): return sweep_sin(160, 55, 0.25) * np.exp(-tt(0.25) * 14) + 0.5 * lp(noise(0.25), 900) * np.exp(-tt(0.25) * 30)
def sfx_buzz(): x = np.sign(np.sin(2 * np.pi * 140 * tt(0.32))) + np.sign(np.sin(2 * np.pi * 147 * tt(0.32))); return lp(x * adsr(len(x), .005, .08), 1800) * 0.6
def sfx_clink():
    t = tt(0.5); return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, k in [(2950, 18), (4210, 22), (5530, 30), (3600, 26)]) * 0.5
def sfx_brrr():
    t = tt(0.7); x = bp(noise(0.7), 1500, 6000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 26 * t))) ; return x * adsr(len(x), .05, .3)
def sfx_tick(f=2200): t = tt(0.03); return np.sin(2 * np.pi * f * t) * np.exp(-t * 200)
def sfx_dun():
    out = np.zeros(int(1.5 * SR))
    for st, f, d in [(0, 98, .18), (.24, 92.5, .18), (.48, 87.3, 1.0)]:
        t = tt(d); x = saw(f * (1 + 0.004 * np.sin(2 * np.pi * 5 * t)), d) + 0.6 * saw(f * 2.003, d)
        x = lp(x, 900) * adsr(len(x), .01, min(.3, d * .6)); i = int(st * SR); out[i:i + len(x)] += x
    return out
def psum(*xs):
    n = max(len(x) for x in xs); o = np.zeros(n)
    for x in xs: o[:len(x)] += x
    return o
def sfx_kaching(): return psum(0.7 * sfx_ding(2093, .6), 0.5 * sfx_ding(2637, .6), 0.3 * hp(noise(.15), 5000) * np.exp(-tt(.15) * 25))
def sfx_trombone():
    out = []
    for f, d in [(233, .24), (220, .24), (208, .24), (196, .7)]:
        t = tt(d); vib = 1 + (0.03 * np.sin(2 * np.pi * 6 * t) * (t / d) if d > .5 else 0)
        x = lp(saw(f * vib, d) + 0.5 * saw(f * 2 * vib, d), 1400) * adsr(int(d * SR), .02, .08); out.append(x)
    return np.concatenate(out)
def sfx_riser(d=1.2): t = tt(d); return (0.5 * sweep_sin(300, 1800, d) + 0.5 * bp(noise(d), 2000, 8000)) * (t / d) ** 2
def sfx_crackle(d=0.7):
    x = np.zeros(int(d * SR)); idx = rng.integers(0, len(x) - 200, 90)
    for i in idx: x[i:i + 120] += rng.uniform(-1, 1) * np.exp(-np.arange(120) / 20)
    return (x + 0.3 * hp(noise(d), 4000)) * np.exp(-tt(d) * 3)
def sfx_shimmer(d=0.8):
    t = tt(d); x = np.zeros(len(t))
    for k in range(9):
        st = rng.uniform(0, d * 0.5); f = rng.uniform(2500, 6500); m = t >= st
        x[m] += np.sin(2 * np.pi * f * (t[m] - st)) * np.exp(-(t[m] - st) * 9)
    return x * 0.35
def sfx_sizzle(d=0.6): return hp(noise(d), 3000) * (0.6 + 0.4 * np.sin(2 * np.pi * 13 * tt(d))) * adsr(int(d * SR), .05, .3) * 0.6
def sfx_snore(d=1.4):
    t = tt(d); amp = np.clip(np.sin(np.pi * t / d), 0, 1) ** 2
    x = lp(saw(55 + 8 * np.sin(2 * np.pi * 2 * t), d) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 28 * t))), 500) + 0.4 * bp(noise(d), 200, 900)
    return x * amp * 0.8
def sfx_alert(): return np.concatenate([np.sin(2 * np.pi * 880 * tt(.11)) * adsr(int(.11 * SR), .005, .03), np.sin(2 * np.pi * 660 * tt(.14)) * adsr(int(.14 * SR), .005, .05)]) * 0.7
def sfx_boing(d=0.45): t = tt(d); f = 260 + 220 * t / d + 60 * np.sin(2 * np.pi * 16 * t) * np.exp(-t * 6); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)
def sfx_fanfare():
    out = np.zeros(int(1.4 * SR))
    for st, fs, d in [(0, [293.7], .12), (.13, [370], .12), (.26, [440], .12), (.39, [587.3, 440, 370], .9)]:
        x = sum(lp(saw(f, d) + .4 * saw(2 * f, d), 2500) for f in fs) / len(fs) * adsr(int(d * SR), .01, .2)
        i = int(st * SR); out[i:i + len(x)] += x
    return out
def sfx_confetti(): return psum(0.6 * hp(noise(.25), 2500) * np.exp(-tt(.25) * 18), sfx_pop())
def sfx_step(): return 0.6 * sweep_sin(120, 70, .09) * np.exp(-tt(.09) * 35)
def sfx_blip(f): return np.sin(2 * np.pi * f * tt(.08)) * adsr(int(.08 * SR), .003, .05)
def sfx_swish(): return sfx_whoosh(0.22, True)
def sfx_crack(): return psum(0.7 * hp(noise(.06), 1500) * np.exp(-tt(.06) * 60), sfx_thud() * 0.5)

SFX = [(0.0, "boom", 2), (0.55, "whoosh", -2), (0.9, "clink", 0), (0.9, "thud", -3), (1.05, "brrr", -4), (1.54, "pop", -2),
       (4.16, "pop", -3), (4.46, "tick", 0), (4.96, "tick", 0), (5.46, "tick", 0),
       (5.93, "whoosh", -3), (6.96, "dun", 1), (8.43, "whoosh", -3), (8.92, "pop", -3), (9.05, "swish", -5), (9.34, "thud", 1),
       (10.24, "kaching", -1), (10.72, "trombone", -2), (11.78, "swish", -3), (13.38, "ding", -2), (14.34, "whoosh", -3),
       (14.9, "riser", -6), (16.24, "ding", -2), (17.14, "whoosh", -3), (17.84, "whoosh", -1), (17.9, "crackle", -2), (18.62, "pop", -4),
       (20.24, "whoosh", -3), (20.46, "sizzle", -4), (20.98, "shimmer", -1), (22.24, "whoosh", -3), (22.64, "thud", 0),
       (23.64, "whoosh", -3), (24.68, "pop", -3), (25.62, "clink", -3), (27.24, "pop", -3), (27.5, "tick", -1), (28.0, "tick", -1), (28.5, "tick", -1),
       (29.12, "whoosh", -3), (30.6, "swish", -3), (31.0, "swish", -3), (31.72, "buzz", -6), (32.94, "whoosh", -3), (33.2, "pop", -2),
       (33.48, "pop", -2), (33.8, "ding", -2), (34.76, "whoosh", -3), (35.1, "crack", -1), (35.66, "pop", -4), (36.86, "whoosh", -3),
       (38.05, "ding", -3), (39.44, "pop", -3), (40.88, "whoosh", -3), (41.0, "snore", -3), (42.52, "buzz", -3),
       (43.54, "whoosh", -3), (44.76, "ding", -2), (45.66, "shimmer", -2), (47.12, "whoosh", -3), (47.54, "thud", -3),
       (48.86, "pop", -3), (51.3, "shimmer", -1), (52.28, "whoosh", -3), (52.58, "pop", -3), (53.94, "swish", -2), (54.1, "boing", -4),
       (55.36, "pop", -3), (55.6, "boing", -4), (57.22, "whoosh", -3), (57.3, "alert", -3), (58.42, "alert", -5), (59.0, "alert", -5),
       (59.96, "alert", -5), (61.04, "alert", -5), (62.14, "whoosh", -3), (62.44, "ding", -2), (63.52, "whoosh", -3),
       (63.86, "swish", -2), (64.42, "swish", -4), (65.68, "thud", 1), (67.68, "whoosh", -3), (68.72, "boing", -3),
       (69.34, "buzz", -7), (70.24, "confetti", 0), (70.24, "fanfare", -2), (71.74, "shimmer", -2)]
SFX += [(37.0 + i * 0.12, f"blip{600 + i * 90}", -5) for i in range(8)]
SFX += [(41.0 + i * 0.12, "tick", -8) for i in range(12)] + [(49.1 + i * 0.25, "tick" if i % 2 else "tock", -6) for i in range(8)]
SFX += [(43.6 + 0.55 * i, "step", -8) for i in range(7)]

def make_sfx(name):
    if name.startswith("blip"): return sfx_blip(float(name[4:]))
    if name == "tock": return sfx_tick(1500)
    return globals()["sfx_" + name]()

def karplus(f, d, damp=0.996):
    n = int(d * SR); N = int(SR / f); buf = rng.uniform(-1, 1, N); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % N]; buf[i % N] = damp * 0.5 * (buf[i % N] + buf[(i + 1) % N])
    return out

def music(dur):
    """trilha leve e brincalhona (~118 BPM, ré menor): kick macio, estalo, shaker, baixo, pluck e marimba."""
    bpm = 118; b = 60 / bpm; n = int(dur * SR) + SR
    L = np.zeros(n); R = np.zeros(n)
    def add(x, t, g=1.0, pan=0.0):
        i = int(t * SR); j = min(n, i + len(x)); x = x[: j - i] * g
        L[i:j] += x * (1 - max(0, pan)); R[i:j] += x * (1 + min(0, pan))
    chords = [(146.8, [293.7, 349.2, 440.0]), (116.5, [233.1, 293.7, 349.2]), (174.6, [349.2, 440.0, 523.3]), (130.8, [261.6, 329.6, 392.0])]
    kick = sweep_sin(110, 45, .25) * np.exp(-tt(.25) * 14)
    snap = bp(noise(.08), 1200, 5000) * np.exp(-tt(.08) * 45)
    shak = hp(noise(.05), 6000) * np.exp(-tt(.05) * 60)
    plucks = {f: karplus(f, .45) * adsr(int(.45 * SR), .002, .1) for _, ns in chords for f in ns}
    mar = {}
    def marimba(f):
        if f not in mar:
            t = tt(.4); mar[f] = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 30)) * np.exp(-t * 9)
        return mar[f]
    beat = 0; t = 0.0
    while t < dur:
        bar = beat // 4; bi = beat % 4; root, ns = chords[bar % 4]
        if bi in (0, 2): add(kick, t, 0.9)
        if bi == 1 and beat % 8 == 5: add(kick, t + b / 2, 0.5)
        if bi in (1, 3): add(snap, t, 0.35, 0.1)
        for h in range(2): add(shak, t + h * b / 2, 0.12 if h else 0.07, 0.5)
        if bi in (0, 2) or (bi == 1 and bar % 2):
            x = np.sin(2 * np.pi * root / 2 * tt(b * 0.9)) + 0.3 * np.sin(2 * np.pi * root * tt(b * 0.9))
            add(x * adsr(len(x), .01, .15), t + (b / 2 if bi == 1 else 0), 0.55)
        for f in ns: add(plucks[f], t + b / 2, 0.13, -0.3)          # "skank" no contratempo
        if bar % 2 == 1:
            seq = [ns[0] * 2, ns[1] * 2, ns[2] * 2, ns[1] * 2]
            add(marimba(seq[bi]), t, 0.16, 0.35); add(marimba(seq[(bi + 2) % 4]), t + b / 2, 0.1, 0.35)
        beat += 1; t = beat * b
    L, R = lp(L, 7000), lp(R, 7000)
    m = np.stack([L, R], 1)[: int(dur * SR)]
    fo = int(0.5 * SR); m[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return m

def rms_db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)

def win_rms(x, n):
    k = len(x) // n * n; return np.sqrt((x[:k].reshape(-1, n) ** 2).mean(1) + 1e-12)

def level_voice(v):
    """voz com volume estável: cada frase recebe UM ganho fixo (sem subir/descer dentro da frase);
    a troca de ganho acontece só no silêncio entre frases."""
    ph, cur = [], [WD[0]]
    for a, b in zip(WD, WD[1:]):
        if b["a"] - a["b"] > 0.3: ph.append(cur); cur = []
        cur.append(b)
    ph.append(cur)
    lv = []
    for p in ph:
        x = v[int(p[0]["a"] * SR): int(p[-1]["b"] * SR)]; f = win_rms(x, 480); f = f[f > 10 ** (-45 / 20)]
        lv.append(rms_db(f))
    tgt = float(np.median(lv)); g = np.ones(len(v)); pts = []
    for p, l in zip(ph, lv):
        gi = 10 ** (float(np.clip(tgt - l, -3, 3)) / 20); pts += [(p[0]["a"] - 0.05, gi), (p[-1]["b"] + 0.05, gi)]
    xs = np.array([max(0, a) * SR for a, _ in pts]); ys = np.array([b for _, b in pts])
    g = np.interp(np.arange(len(v)), xs, ys)
    return v * g

def build_audio(out):
    dur = T_END; n = int(dur * SR)
    v = np.zeros(n); v[: min(n, len(VOICE))] = VOICE[:n]
    v = level_voice(v)
    fr = win_rms(v, 4800); vdb = rms_db(fr[fr > 10 ** (-40 / 20)])          # nível da voz falando
    vpk = np.percentile(np.abs(v[np.abs(v) > 1e-3]), 99.5)                   # pico típico da voz
    mus = music(dur); mus *= 10 ** ((vdb - 14 - rms_db(mus)) / 20)           # música 14 dB abaixo da voz
    fx = np.zeros(n); cache = {}
    for t0, name, gdb in SFX:
        if name not in cache:
            x = make_sfx(name); cache[name] = x / (np.max(np.abs(x)) + 1e-9)
        x = cache[name]; r = np.max(win_rms(x, 960)) if len(x) >= 960 else np.sqrt(np.mean(x ** 2))
        x = x * 10 ** ((vdb - 13 + min(0, gdb)) / 20) / r                   # efeitos ~13 dB abaixo da voz
        i = int(t0 * SR); j = min(n, i + len(x)); fx[i:j] += x[: j - i]
    # teto do barramento de efeitos: nunca acima da voz (RMS de 20 ms <= voz -9 dB, pico <= pico da voz -6 dB)
    hop = 960; e = win_rms(np.pad(fx, (0, hop)), hop)
    gr = np.minimum(1.0, 10 ** ((vdb - 8) / 20) / e)
    gr = np.minimum(gr, np.minimum(1.0, vpk * 0.5 / (np.array([np.max(np.abs(fx[i*hop:(i+1)*hop])) if i*hop < n else 0 for i in range(len(e))]) + 1e-9)))
    gr = np.minimum.accumulate(gr[::-1])[::-1] if False else gr
    gs = np.repeat(gr, hop)[:n]; gs = np.minimum(gs, np.convolve(gs, np.ones(480) / 480, "same"))
    fx *= gs
    mix = mus.copy(); mix[:, 0] += v + fx; mix[:, 1] += v + fx
    fo = int(0.2 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
    sf.write(out, mix.astype(np.float32), SR, subtype="FLOAT")
    print(f"voz {vdb:.1f} dBFS | música {rms_db(mus):.1f} | efeitos pico máx {20*np.log10(np.max(np.abs(fx))+1e-9):.1f} vs pico voz {20*np.log10(np.max(np.abs(v))):.1f}", flush=True)

def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    r = r[r.rindex("Summary"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", r).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", r).group(1))

def master(inp, out):
    """ganho FIXO até -14 LUFS (sem normalização dinâmica) + limitador rápido só nos picos (-1 dBTP)."""
    I, _ = lufs(inp); g = -14.0 - I
    for lim in (0.80, 0.76, 0.72):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", inp, "-af",
                        f"volume={g:.2f}dB,alimiter=limit={lim}:attack=4:release=40:level=false:asc=1,aresample=48000",
                        "-ar", "48000", "-c:a", "pcm_s24le", out], check=True)
        I2, tp = lufs(out)
        if tp <= -1.6: break
        g += 0.15
    print(f"master: ganho fixo {g:+.1f} dB -> {I2:.1f} LUFS, pico {tp:.1f} dBTP", flush=True)

# ================================================================= MAIN
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "prev":
        os.makedirs(os.path.join(D, "prev"), exist_ok=True)
        for s in sys.argv[2:]:
            n = int(round(float(s) * FPS))
            Image.frombytes("RGB", (W, H), frame(n)).resize((540, 960)).save(os.path.join(D, "prev", f"f{float(s):06.2f}.jpg"), quality=88)
        sys.exit()
    out_dir = sys.argv[1] if len(sys.argv) > 1 else D
    build_audio(os.path.join(D, "mix_raw.wav")); master(os.path.join(D, "mix_raw.wav"), os.path.join(D, "mix.wav"))
    if len(sys.argv) > 2 and sys.argv[2] == "audio": sys.exit()
    vid = os.path.join(D, "video_noaudio.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for i, b in enumerate(pool.imap(frame, range(NF), chunksize=6)):
            ff.stdin.write(b)
            if i % 150 == 0: print(f"quadro {i}/{NF}", flush=True)
    ff.stdin.close(); ff.wait()
    final = os.path.join(out_dir, "tia_nastacia_gelo_entre_os_dedos.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", os.path.join(D, "mix.wav"), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", "-shortest", final], check=True)
    print("OK", final)
