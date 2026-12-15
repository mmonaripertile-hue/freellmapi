#!/usr/bin/env python3
"""Tia Nastácia — "Gelo entre os dedos" (Fígado 1).
Script único: lê o MP3 + tempos das palavras, desenha cada quadro em SVG (Tia pela skill
personagem-tia-nastacia-2d-vetorial-inflado), renderiza com rsvg-convert, sintetiza música
e efeitos por código, mixa e junta tudo no ffmpeg.
Uso: python3 render_tia.py voz.mp3 words.json saida.mp4 [t_ini t_fim]  (t_* = prévia)
"""
import json, math, os, subprocess, sys, random
from multiprocessing import Pool
import numpy as np
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tia_nastacia as T

VOZ, WJSON, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FPS, W, H, SR = 30, 1080, 1920, 48000

# ======================= ÁUDIO DA VOZ / PALAVRAS =======================
def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

VOICE = decode(VOZ)
WORDS = json.load(open(WJSON))
FIX = {15: "3", 39: "Fígado", 84: "3", 100: "2", 108: "8", 111: "10", 206: "Nastácia"}
for i, w in enumerate(WORDS):
    w["txt"] = FIX.get(i, w["w"].strip(".,!;:"))
LAST = WORDS[-1]["e"]
DUR = LAST + 1.0
NF = int(round(DUR * FPS))

KEY = {"gelo", "dedão", "3", "médico", "nunca", "curado", "perdido", "fígado", "1", "cabeça", "frio",
       "interrompe", "dor", "lombar", "remédio", "sentada", "paninho", "fininho", "queimar", "2", "pés",
       "comum", "8", "10", "cama", "piorar", "mexer", "bolsa", "morninha", "20", "musculatura",
       "levantar", "braços", "febre", "formigamento", "fraca", "médica", "truque", "séculos", "ninguém",
       "besteira", "nastácia"}

def ws(i): return WORDS[i]["s"]

# envelope da voz (30 fps) -> abertura da boca no ritmo das sílabas
def mouth_track():
    v = np.concatenate([[0], VOICE[1:] - 0.95 * VOICE[:-1]])  # pré-ênfase: realça as sílabas
    hop = SR // FPS
    env = np.zeros(NF)
    for n in range(NF):
        c = int((n + 0.5) * hop)
        seg = v[max(0, c - 800): c + 800]
        env[n] = 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-7) if len(seg) else -120
    ref = np.percentile(env[env > -80], 95)
    a = np.clip((env - (ref - 24)) / 20, 0, 1) ** 0.9
    out = np.zeros(NF); prev = 0
    for n in range(NF):  # ataque rápido, soltura suave (fecha entre sílabas)
        prev = a[n] if a[n] > prev else prev * 0.45 + a[n] * 0.55
        out[n] = prev
    speak = np.zeros(NF, bool)
    for i, w in enumerate(WORDS):
        e = w["e"]
        if i + 1 < len(WORDS) and WORDS[i + 1]["s"] - e < 0.25:
            e = WORDS[i + 1]["s"]
        speak[int(w["s"] * FPS): int(math.ceil(e * FPS)) + 1] = True
    return out, speak

MOUTH, SPEAK = mouth_track()

def ab(t):
    n = min(NF - 1, max(0, int(t * FPS)))
    return float(MOUTH[n]) if SPEAK[n] else None

# ======================= BOCA DE PERFIL (adaptação só neste ponto) =======================
_STATE = {"ab": None}
def _boca_perfil(x, y, expressao, w=10):
    a = _STATE["ab"]
    if a is None or a < 0.07:   # calada: sorriso curto, igual ao original
        return (f'<path d="M{x-w},{y} Q{x-2},{y+9} {x+w*0.6},{y-3}" fill="none" stroke="{T.C["boca"]}" '
                f'stroke-width="4.5" stroke-linecap="round"/>')
    ry = 2.2 + 7.0 * a; rx = 6.0 + 1.6 * a
    s = (f'<ellipse cx="{x-1:.1f}" cy="{y+1+ry*0.35:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="#4A160A" '
         f'stroke="{T.C["boca"]}" stroke-width="3.2"/>')
    if a > 0.45:
        s += f'<ellipse cx="{x-2:.1f}" cy="{y+1+ry*0.9:.1f}" rx="{rx*0.55:.1f}" ry="{ry*0.32:.1f}" fill="#C9503A"/>'
    return s
T.boca = _boca_perfil

# ======================= FERRAMENTAS =======================
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def eoc(x): x = clamp(x); return 1 - (1 - x) ** 3
def eioc(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eob(x, s=1.9):
    x = clamp(x); c3 = s + 1
    return 1 + c3 * (x - 1) ** 3 + s * (x - 1) ** 2
def pop(dt, dur=0.32, s=2.2):  # 0 -> overshoot -> 1
    return 0.0 if dt < 0 else eob(dt / dur, s)
def fade(dt, dur=0.2): return clamp(dt / dur)
def gest(dt):  # antecipação, subida com overshoot, segura, volta com easing
    if dt < 0 or dt > 1.0: return 0.0
    if dt < 0.08: return -0.14 * math.sin(math.pi * dt / 0.08)
    if dt < 0.32: return eob((dt - 0.08) / 0.24, 1.6)
    if dt < 0.58: return 1.0
    return 1 - eioc((dt - 0.58) / 0.42)

FONT_R = os.path.expanduser("~/.fonts/Rubik.ttf")
FONT_I = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
_fc = {}
def tw(text, size, font="r", wt=800):
    k = (font, size, wt)
    if k not in _fc:
        f = ImageFont.truetype(FONT_R if font == "r" else FONT_I, 100)
        if font == "r": f.set_variation_by_axes([wt])
        _fc[k] = f
    return _fc[k].getlength(text) * size / 100

def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")

def pill(cx, cy, text, size=40, bg="#FFFFFF", fg="#111111", stroke="#111111", sw=3, font="i", wt=700,
         sc=1.0, rot=0, padx=26, h=None, op=1.0):
    if sc <= 0.001 or op <= 0.001: return ""
    w = tw(text, size, font, wt) + 2 * padx
    h = h or size * 1.55
    ff = "Inter" if font == "i" else "Rubik"
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot:.1f}) scale({sc:.3f})" opacity="{op:.3f}">'
            f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{bg}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>'
            f'<text x="0" y="{size*0.36:.1f}" text-anchor="middle" font-family="{ff}" font-weight="{wt}" '
            f'font-size="{size}" fill="{fg}">{esc(text)}</text></g>')

def sticker(cx, cy, text, sc, rot=-8, size=110, fill="#FFC83B", op=1.0):
    if sc <= 0.001 or op <= 0.01: return ""
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot:.1f}) scale({sc:.3f})" opacity="{op:.2f}">'
            f'<text x="6" y="{size*0.36+8:.1f}" text-anchor="middle" font-family="Rubik" font-weight="900" '
            f'font-size="{size}" fill="#0A1C54" opacity="0.35">{esc(text)}</text>'
            f'<text x="0" y="{size*0.36:.1f}" text-anchor="middle" font-family="Rubik" font-weight="900" '
            f'font-size="{size}" fill="{fill}" stroke="#0A1C54" stroke-width="16" paint-order="stroke" '
            f'stroke-linejoin="round">{esc(text)}</text></g>')

def check(cx, cy, sc, r=46):
    if sc <= 0.001: return ""
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sc:.3f})"><circle r="{r}" fill="#22AA64" stroke="#fff" stroke-width="8"/>'
            f'<path d="M{-r*.45},{r*.02} L{-r*.1},{r*.36} L{r*.48},{-r*.3}" fill="none" stroke="#fff" stroke-width="{r*.24:.0f}" '
            f'stroke-linecap="round" stroke-linejoin="round"/></g>')

def xmark(cx, cy, sc, r=46):
    if sc <= 0.001: return ""
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sc:.3f})"><circle r="{r}" fill="#E8263A" stroke="#fff" stroke-width="8"/>'
            f'<path d="M{-r*.35},{-r*.35} L{r*.35},{r*.35} M{r*.35},{-r*.35} L{-r*.35},{r*.35}" stroke="#fff" '
            f'stroke-width="{r*.24:.0f}" stroke-linecap="round"/></g>')

def callout(px, py, lx, ly, text, bg, sc, op=1.0):
    if sc <= 0.001: return ""
    return (f'<g opacity="{op:.2f}"><path d="M{px:.0f},{py:.0f} L{lx:.0f},{ly:.0f}" stroke="#fff" stroke-width="5" opacity="{min(1,sc):.2f}"/>'
            f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{11*min(1.2,sc):.1f}" fill="#fff"/><circle cx="{px:.0f}" cy="{py:.0f}" r="{6*min(1.2,sc):.1f}" fill="{bg}"/>'
            + pill(lx, ly, text, 34, bg, "#FFFFFF", "#FFFFFF", 5, "r", 800, sc) + "</g>")

def timer(cx, cy, frac, label, sub, sc=1.0, r=70):
    if sc <= 0.001: return ""
    L = 2 * math.pi * (r - 10)
    return (f'<g transform="translate({cx:.0f},{cy:.0f}) scale({sc:.3f})"><circle r="{r}" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/>'
            f'<circle r="{r-10}" fill="none" stroke="#DCE6FA" stroke-width="12"/>'
            f'<circle r="{r-10}" fill="none" stroke="#F07918" stroke-width="12" stroke-linecap="round" stroke-dasharray="{L*clamp(frac):.1f} {L:.1f}" transform="rotate(-90)"/>'
            f'<text y="{r*0.22:.0f}" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="{r*0.78:.0f}" fill="#0A1C54">{label}</text>'
            f'<text y="{r*0.58:.0f}" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="{r*0.22:.0f}" fill="#0A1C54">{sub}</text></g>')

def burst(cx, cy, dt, n=14, col=("#FFFFFF", "#BFE9FF"), dist=220, seed=1, size=12, dur=0.6):
    if dt < 0 or dt > dur: return ""
    rnd = random.Random(seed); s = []
    k = dt / dur
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-.2, .2); d = dist * rnd.uniform(.6, 1.1) * eoc(k)
        r = size * rnd.uniform(.6, 1.3) * (1 - k)
        s.append(f'<circle cx="{cx+d*math.cos(a):.1f}" cy="{cy+d*math.sin(a):.1f}" r="{max(0,r):.1f}" fill="{col[i%len(col)]}"/>')
    return "".join(s)

def zigzags(cx, cy, t, sc=1.0, op=1.0, n=3):
    if op <= 0.01: return ""
    s = []
    for i in range(n):
        a = -math.pi / 2 + (i - (n - 1) / 2) * 0.75
        j = 1 + 0.12 * math.sin(t * 18 + i * 2)
        x0, y0 = cx + 60 * sc * math.cos(a), cy + 60 * sc * math.sin(a)
        dx, dy = math.cos(a) * 22 * sc * j, math.sin(a) * 22 * sc * j
        px, py = -dy * 0.6, dx * 0.6
        s.append(f'<path d="M{x0:.0f},{y0:.0f} l{dx+px:.0f},{dy+py:.0f} l{dx-2*px:.0f},{dy-2*py:.0f} l{dx+2*px:.0f},{dy+2*py:.0f}" '
                 f'fill="none" stroke="#FFFFFF" stroke-width="{8*sc:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')
    return f'<g opacity="{op:.2f}">' + "".join(s) + "</g>"

def glow(cx, cy, r, col, op):
    if op <= 0.01: return ""
    return (f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="{col}" opacity="{0.22*op:.2f}"/>'
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r*0.68:.0f}" fill="{col}" opacity="{0.35*op:.2f}"/>'
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r*0.38:.0f}" fill="{col}" opacity="{0.6*op:.2f}"/>')

# ======================= A TIA (código da skill) =======================
SHADOW = '<ellipse cx="200" cy="866" rx="120" ry="12" fill="#000" opacity="0.18"/>'
def tia(vista, pose=None, expr="feliz", x=540, y=1600, s=1.4, mouth=None, flip=False, rot=0.0, sy=1.0,
        shadow=True, extra_local=""):
    _STATE["ab"] = mouth if vista == "lado" else None
    svg = T.tia_svg(vista, pose, expr, abertura=mouth if vista == "frente" else None)
    inner = svg[svg.index(">") + 1: svg.rindex("</svg>")].replace(SHADOW, "")
    sh = (f'<ellipse cx="{x:.1f}" cy="{y+12:.1f}" rx="{130*s:.1f}" ry="{15*s:.1f}" fill="#0A1C54" opacity="0.28"/>'
          if shadow else "")
    return (sh + f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.2f}) scale({s*(-1 if flip else 1):.4f},{s*sy:.4f}) '
            f'translate(-200,-850)">{inner}{extra_local}</g>')

def to_screen(px, py, x, y, s, flip=False, rot=0.0):
    """ponto do viewBox da Tia -> tela."""
    dx, dy = (px - 200) * s * (-1 if flip else 1), (py - 850) * s
    r = math.radians(rot)
    return x + dx * math.cos(r) - dy * math.sin(r), y + dx * math.sin(r) + dy * math.cos(r)

def breath(t): return 1 + 0.007 * math.sin(2 * math.pi * t / 3.3)

def beats_in(t0, t1, gap=0.6):
    out, last = [], -9
    for i, w in enumerate(WORDS):
        if t0 <= w["s"] < t1 and w["s"] - last >= gap:
            out.append((w["s"], i)); last = w["s"]
    return out

def talk_front(t, t0, t1, base=None, arms=True, amp=1.0):
    """pose de frente falando: gestos alternados no ritmo das palavras, respiração e peso."""
    p = dict(ombro_e=9, cotovelo_e=6, ombro_d=9, cotovelo_d=6, perna_e=3, perna_d=3)
    if base: p.update(base)
    ge = gd = 0.0
    for k, (s, i) in enumerate(beats_in(t0, t1)):
        g = gest(t - s) * (1.0 if WORDS[i]["txt"].lower() in KEY else 0.7) * amp
        if k % 2 == 0: gd = max(gd, g) if g >= 0 else min(gd, g)
        else: ge = max(ge, g) if g >= 0 else min(ge, g)
    sway = math.sin(2 * math.pi * t / 4.1)
    if arms:
        p["ombro_d"] += 16 * gd + 2 * sway; p["cotovelo_d"] += 78 * gd
        p["ombro_e"] += 16 * ge - 2 * sway; p["cotovelo_e"] += 78 * ge
    em = max(abs(ge), abs(gd))
    return p, em, sway

def talk_side(t, t0, t1, base=None, amp=1.0):
    p = dict(T.POSE_LADO); p.update(dict(ombro_f=4, cotovelo_f=14, ombro_t=-4, cotovelo_t=12, tronco=2))
    if base: p.update(base)
    g = 0.0
    for s, i in beats_in(t0, t1, 0.7):
        v = gest(t - s) * amp
        g = max(g, v) if v >= 0 else min(g, v)
    p["tronco"] += 3 * g + 1.0 * math.sin(2 * math.pi * t / 3.3)
    p["ombro_f"] += 26 * g; p["cotovelo_f"] += 62 * g
    return p, g

# ======================= CENÁRIO =======================
BG = ('<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/>'
      '<stop offset="1" stop-color="#1847A7"/></linearGradient>'
      '<radialGradient id="vg" cx="0.5" cy="0.45" r="0.75"><stop offset="0.6" stop-color="#000" stop-opacity="0"/>'
      '<stop offset="1" stop-color="#06143F" stop-opacity="0.45"/></radialGradient>'
      '<radialGradient id="spot" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#5C93F5" stop-opacity="0.55"/>'
      '<stop offset="1" stop-color="#5C93F5" stop-opacity="0"/></radialGradient></defs>')

def background(horizon=883, floor=True, spot=(540, 900, 520)):
    s = f'<rect x="-400" y="-400" width="{W+800}" height="{H+800}" fill="url(#bg)"/>'
    if spot: s += f'<circle cx="{spot[0]}" cy="{spot[1]}" r="{spot[2]}" fill="url(#spot)"/>'
    if floor:
        s += (f'<rect x="-400" y="{horizon}" width="{W+800}" height="{H}" fill="#1A4BB0" opacity="0.55"/>'
              f'<rect x="-400" y="{horizon-3}" width="{W+800}" height="6" fill="#346ACE"/>')
    return s

# ======================= OBJETOS =======================
SOLA, SOLA_S, SOLA_B = "#E39463", "#C9713F", "#F6C29C"
def foot(x, y, s=1.0, rot=0, wig=0.0, t=0.0, flip=False, cold=0.0):
    """pé visto pela sola (vinil inflado, paleta da Tia), dedão à esquerda."""
    c = T.C
    toes = [(-110, -268, 56, 68), (-22, -306, 33, 42), (38, -300, 29, 37), (92, -280, 26, 32), (136, -248, 22, 27)]
    tt = ""
    for i, (tx, ty, rx, ry) in enumerate(toes):
        a = wig * math.sin(t * 40 + i * 1.3) * (4 if i else 2)
        tt += (f'<g transform="rotate({a:.1f},{tx},{ty+ry})"><ellipse cx="{tx}" cy="{ty}" rx="{rx}" ry="{ry}" fill="{SOLA_S}" stroke="{c["contorno"]}" stroke-width="6"/>'
               f'<ellipse cx="{tx-rx*0.12:.0f}" cy="{ty-ry*0.08:.0f}" rx="{rx*0.72:.0f}" ry="{ry*0.74:.0f}" fill="{SOLA}"/>'
               f'<ellipse cx="{tx-rx*0.3:.0f}" cy="{ty-ry*0.35:.0f}" rx="{rx*0.18:.0f}" ry="{ry*0.28:.0f}" fill="{SOLA_B}"/></g>')
    sole = ("M-168,-196 C-178,-92 -140,0 -122,82 C-112,164 -134,232 -94,292 C-44,346 62,346 104,292 "
            "C134,240 118,160 124,80 C138,0 174,-104 164,-196 C150,-270 -152,-272 -168,-196 Z")
    frost = (f'<path d="{sole}" fill="#BFE9FF" opacity="{0.35*cold:.2f}"/>' if cold > 0.01 else "")
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s*(-1 if flip else 1):.3f},{s:.3f})">'
            f'<path d="{sole}" fill="{SOLA_S}" stroke="{c["contorno"]}" stroke-width="7" stroke-linejoin="round"/>'
            f'<path d="M-150,-190 C-160,-92 -120,0 -102,82 C-92,164 -110,226 -76,280 C-30,320 50,320 84,280 C104,200 96,150 102,80 C116,0 150,-104 146,-190 Z" fill="{SOLA}"/>'
            f'<ellipse cx="-70" cy="-120" rx="20" ry="70" fill="{SOLA_B}" opacity="0.8"/><ellipse cx="-40" cy="200" rx="16" ry="44" fill="{SOLA_B}" opacity="0.7"/>'
            f'<path d="M-40,-60 Q0,-40 40,-70 M-30,60 Q10,80 50,50" fill="none" stroke="{SOLA_S}" stroke-width="5" stroke-linecap="round"/>'
            f'{frost}{tt}</g>')

def ice(x, y, sz, rot=0.0, sc=1.0, op=1.0, melt=0.0):
    if sc <= 0.001: return ""
    h = sz * (1 - 0.18 * melt)
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({sc:.3f})" opacity="{op:.2f}">'
            f'<rect x="{-sz/2:.1f}" y="{-h/2:.1f}" width="{sz:.1f}" height="{h:.1f}" rx="{sz*0.22:.1f}" fill="#BFE9FF" stroke="#3E8FD0" stroke-width="{sz*0.07:.1f}"/>'
            f'<rect x="{-sz*0.32:.1f}" y="{-h*0.32:.1f}" width="{sz*0.64:.1f}" height="{h*0.64:.1f}" rx="{sz*0.14:.1f}" fill="#E4F6FF"/>'
            f'<path d="M{-sz*0.28:.1f},{-h*0.18:.1f} L{-sz*0.28:.1f},{h*0.1:.1f}" stroke="#FFFFFF" stroke-width="{sz*0.09:.1f}" stroke-linecap="round"/>'
            f'<circle cx="{sz*0.22:.1f}" cy="{-h*0.22:.1f}" r="{sz*0.06:.1f}" fill="#FFFFFF"/></g>')

def snowflake(x, y, r, rot, op=1.0, col="#FFFFFF"):
    if op <= 0.01: return ""
    arms = "".join(f'<g transform="rotate({k*60})"><path d="M0,0 L0,{-r} M0,{-r*0.55} L{-r*0.22},{-r*0.78} M0,{-r*0.55} L{r*0.22},{-r*0.78}" '
                   f'stroke="{col}" stroke-width="{r*0.13:.1f}" stroke-linecap="round" fill="none"/></g>' for k in range(6))
    return f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f})" opacity="{op:.2f}">{arms}</g>'

def card(x, y, w, h, sc=1.0, rot=0.0, fill="#FFFFFF", inner=""):
    if sc <= 0.001: return ""
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({sc:.3f})">'
            f'<rect x="{-w/2+8}" y="{-h/2+12}" width="{w}" height="{h}" rx="30" fill="#0A1C54" opacity="0.25"/>'
            f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="30" fill="{fill}" stroke="#0A1C54" stroke-width="5"/>{inner}</g>')

def pills_pack(x, y, sc, rot=0):
    if sc <= 0.001: return ""
    caps = "".join(f'<rect x="{-150+k%4*78}" y="{-62+k//4*68}" width="62" height="44" rx="22" fill="#FFFFFF" stroke="#B9C3D6" stroke-width="4"/>'
                   f'<rect x="{-150+k%4*78}" y="{-62+k//4*68}" width="31" height="44" rx="22" fill="#E8556A"/>' for k in range(8))
    return (f'<g transform="translate({x:.0f},{y:.0f}) rotate({rot:.1f}) scale({sc:.3f})"><rect x="-175" y="-95" width="350" height="190" rx="26" fill="#D9E2F2" stroke="#0A1C54" stroke-width="5"/>{caps}</g>')

def chair(hx, hy, s):
    """cadeira em tons de azul para a Tia sentada (coords do viewBox da Tia → tela via s)."""
    def P(px, py): return to_screen(px, py, hx, hy, s)
    x0, y0 = P(95, 545); x1, y1 = P(330, 575); bx, by = P(95, 330); fx, fy = P(330, 690); lx, ly = P(110, 690)
    return (f'<rect x="{bx:.0f}" y="{by:.0f}" width="{26*s:.0f}" height="{y1-by:.0f}" rx="{12*s:.0f}" fill="#0A2A72" stroke="#071A4A" stroke-width="5"/>'
            f'<rect x="{x0:.0f}" y="{y0:.0f}" width="{x1-x0:.0f}" height="{y1-y0:.0f}" rx="{12*s:.0f}" fill="#3C7BEA" stroke="#0A2A72" stroke-width="6"/>'
            f'<rect x="{lx:.0f}" y="{y1:.0f}" width="{16*s:.0f}" height="{fy-y1:.0f}" fill="#0A2A72"/>'
            f'<rect x="{fx-16*s:.0f}" y="{y1:.0f}" width="{16*s:.0f}" height="{fy-y1:.0f}" fill="#0A2A72"/>')

def bed(x, y, w=860):
    return (f'<g transform="translate({x:.0f},{y:.0f})">'
            f'<rect x="{-w/2-20}" y="-210" width="40" height="330" rx="16" fill="#0A2A72" stroke="#071A4A" stroke-width="5"/>'
            f'<rect x="{-w/2}" y="-40" width="{w}" height="90" rx="22" fill="#E8EEF9" stroke="#0A2A72" stroke-width="6"/>'
            f'<rect x="{-w/2}" y="40" width="{w}" height="40" rx="10" fill="#3C7BEA" stroke="#0A2A72" stroke-width="6"/>'
            f'<rect x="{-w/2+10}" y="80" width="24" height="70" fill="#0A2A72"/><rect x="{w/2-34}" y="80" width="24" height="70" fill="#0A2A72"/></g>')

def blanket(x, y, w, h, op=1.0):
    return (f'<path d="M{x},{y} q{w*0.25},-24 {w*0.5},-8 q{w*0.25},16 {w*0.5},-6 l0,{h} l{-w},0 Z" fill="#7B5CD6" stroke="#3B2A80" stroke-width="6" opacity="{op}"/>'
            f'<path d="M{x+20},{y+20} q{w*0.25},-20 {w*0.5},-6" stroke="#9C82EA" stroke-width="10" fill="none" stroke-linecap="round" opacity="{op}"/>')

def people(cx, cy, t, t_on, n_red=8):
    s = card(cx, cy, 700, 400)
    for k in range(10):
        px, py = cx - 260 + (k % 5) * 130, cy - 80 + (k // 5) * 165
        on = k < n_red and t >= t_on[k]
        sc = 1 + (0.22 * math.sin(math.pi * clamp((t - t_on[k]) / 0.25)) if on else 0)
        col, dk = ("#E8263A", "#8E1020") if on else ("#A9BCE4", "#6D84B8")
        s += (f'<g transform="translate({px},{py}) scale({sc:.3f})"><rect x="-34" y="-6" width="68" height="84" rx="30" fill="{col}" stroke="{dk}" stroke-width="5"/>'
              f'<circle cx="0" cy="-40" r="28" fill="{col}" stroke="{dk}" stroke-width="5"/>'
              + (f'<circle cx="0" cy="40" r="9" fill="#FFF"/>' if on else "") + '</g>')
    return s

def hotbag(x, y, sc, rot=0):
    if sc <= 0.001: return ""
    return (f'<g transform="translate({x:.0f},{y:.0f}) rotate({rot:.1f}) scale({sc:.3f})">'
            f'<rect x="-120" y="-62" width="240" height="124" rx="56" fill="#F07918" stroke="#8A3A05" stroke-width="7"/>'
            + "".join(f'<path d="M{-90+k*30},-40 L{-90+k*30},40" stroke="#D45F08" stroke-width="7" stroke-linecap="round"/>' for k in range(7))
            + '<rect x="110" y="-22" width="40" height="44" rx="10" fill="#0A2A72" stroke="#071A4A" stroke-width="5"/>'
              '<ellipse cx="-60" cy="-34" rx="38" ry="9" fill="#FFB067"/></g>')

def heatwaves(x, y, t, op=1.0, n=3, sp=60):
    if op <= 0.01: return ""
    s = ""
    for k in range(n):
        ph = (t * 0.9 + k / n) % 1
        yy = y - ph * 160; o = op * math.sin(math.pi * ph)
        xx = x + (k - (n - 1) / 2) * sp
        s += (f'<path d="M{xx},{yy} q-16,-20 0,-40 q16,-20 0,-40" fill="none" stroke="#FFB067" stroke-width="9" '
              f'stroke-linecap="round" opacity="{o:.2f}"/>')
    return s

def hourglass(x, y, rot, sand):
    return (f'<g transform="translate({x:.0f},{y:.0f}) rotate({rot:.1f})">'
            f'<rect x="-80" y="-150" width="160" height="24" rx="10" fill="#8A4B1F" stroke="#4A2208" stroke-width="5"/>'
            f'<rect x="-80" y="126" width="160" height="24" rx="10" fill="#8A4B1F" stroke="#4A2208" stroke-width="5"/>'
            f'<path d="M-60,-126 L60,-126 Q60,-40 10,0 Q60,40 60,126 L-60,126 Q-60,40 -10,0 Q-60,-40 -60,-126 Z" fill="#DDF1FF" fill-opacity="0.7" stroke="#0A1C54" stroke-width="5"/>'
            f'<path d="M{-50*(1-sand)+-6},{-120+100*sand} L{50*(1-sand)+6},{-120+100*sand} L8,-8 L-8,-8 Z" fill="#FFC83B"/>'
            f'<path d="M-52,122 L52,122 L{30*(1-sand)+8},{122-90*sand} L{-30*(1-sand)-8},{122-90*sand} Z" fill="#FFC83B"/>'
            f'<rect x="-3" y="-8" width="6" height="128" fill="#FFC83B" opacity="{0.9 if 0.02<sand<0.98 else 0}"/></g>')

def scroll(x, y, sc, t):
    if sc <= 0.001: return ""
    pt = 0.6 + 0.4 * math.sin(t * 6)
    return (f'<g transform="translate({x:.0f},{y:.0f}) rotate(6) scale({sc:.3f})">'
            f'<rect x="-130" y="-170" width="260" height="340" fill="#F2DFB2" stroke="#8A6A2A" stroke-width="6"/>'
            f'<rect x="-145" y="-185" width="290" height="30" rx="15" fill="#D9BE84" stroke="#8A6A2A" stroke-width="6"/>'
            f'<rect x="-145" y="155" width="290" height="30" rx="15" fill="#D9BE84" stroke="#8A6A2A" stroke-width="6"/>'
            f'<g transform="scale(0.36) translate(0,40)"><path d="M-168,-196 C-178,-92 -140,0 -122,82 C-112,164 -134,232 -94,292 C-44,346 62,346 104,292 C134,240 118,160 124,80 C138,0 174,-104 164,-196 C150,-270 -152,-272 -168,-196 Z" fill="none" stroke="#7A4A1A" stroke-width="10"/>'
            + "".join(f'<circle cx="{a}" cy="{b}" r="{c}" fill="none" stroke="#7A4A1A" stroke-width="10"/>' for a, b, c in [(-110, -268, 56), (-22, -306, 36), (38, -300, 32), (92, -280, 28), (136, -248, 24)])
            + f'<circle cx="-64" cy="-250" r="{18+10*pt:.0f}" fill="#E8263A" opacity="0.9"/></g></g>')

def books(x, y):
    cols = ["#E8263A", "#22AA64", "#F07918", "#7B5CD6", "#0A2A72"]
    s = f'<rect x="{x-150}" y="{y}" width="300" height="20" rx="6" fill="#8A4B1F"/>'
    for k, c in enumerate(cols):
        h = 150 + (k * 37) % 60
        s += f'<rect x="{x-140+k*56}" y="{y-h}" width="48" height="{h}" rx="6" fill="{c}" stroke="#0A1C54" stroke-width="4"/><rect x="{x-132+k*56}" y="{y-h+20}" width="32" height="10" fill="#FFC83B"/>'
    return s

def phone(x, y, sc, rot, t):
    if sc <= 0.001: return ""
    return (f'<g transform="translate({x:.0f},{y:.0f}) rotate({rot:.1f}) scale({sc:.3f})">'
            f'<rect x="-110" y="-200" width="220" height="400" rx="34" fill="#0A1C54" stroke="#FFFFFF" stroke-width="6"/>'
            f'<rect x="-92" y="-170" width="184" height="330" rx="14" fill="#F4F1E8"/>'
            + "".join(f'<rect x="-76" y="{-150+k*80+(t*60)%80:.0f}" width="152" height="60" rx="10" fill="{c}"/>' for k, c in enumerate(["#C9D3E8", "#E8B4BC", "#C9D3E8"]))
            + '<text x="0" y="20" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="33" fill="#E8263A" transform="rotate(-14)">BESTEIRA</text>'
              '<circle cx="0" cy="182" r="10" fill="#33334A"/></g>')

def stethoscope(x, y, sc):
    if sc <= 0.001: return ""
    return (f'<g transform="translate({x:.0f},{y:.0f}) scale({sc:.3f})"><rect x="-70" y="-70" width="140" height="140" rx="30" fill="#FFF" stroke="#0A1C54" stroke-width="5"/>'
            f'<path d="M-30,-40 L-30,0 Q-30,30 0,30 Q30,30 30,0 L30,-40" fill="none" stroke="#0A1C54" stroke-width="9" stroke-linecap="round"/>'
            f'<path d="M0,30 L0,46" stroke="#0A1C54" stroke-width="9"/><circle cx="0" cy="54" r="14" fill="#7FB2FF" stroke="#0A1C54" stroke-width="6"/></g>')

def confetti(t, t0, n=70, seed=7):
    if t < t0: return ""
    rnd = random.Random(seed); s = ""
    cols = ["#FFC83B", "#E8263A", "#22AA64", "#FFFFFF", "#F07918", "#7FB2FF"]
    for i in range(n):
        x0 = rnd.uniform(-50, W + 50); vx = rnd.uniform(-120, 120); vy = rnd.uniform(-900, -300)
        d = t - t0 - rnd.uniform(0, 0.4)
        if d < 0: continue
        x = x0 + vx * d + 40 * math.sin(d * 5 + i); y = 600 + vy * d + 900 * d * d
        if y > H + 40: continue
        r = d * rnd.uniform(200, 700)
        s += (f'<rect x="-12" y="-6" width="24" height="12" rx="3" fill="{cols[i%len(cols)]}" '
              f'transform="translate({x:.0f},{y:.0f}) rotate({r:.0f}) scale(1,{abs(math.cos(d*8+i)):.2f})"/>')
    return s

def arrow_curve(x, y, r, a0, a1, col="#FFC83B", w=12):
    p0 = (x + r * math.cos(a0), y + r * math.sin(a0)); p1 = (x + r * math.cos(a1), y + r * math.sin(a1))
    large = 1 if abs(a1 - a0) > math.pi else 0
    ang = a1 + math.pi / 2
    hx, hy = p1
    head = (f'<path d="M{hx+22*math.cos(ang):.0f},{hy+22*math.sin(ang):.0f} L{hx+18*math.cos(ang+2.4):.0f},{hy+18*math.sin(ang+2.4):.0f} '
            f'L{hx+18*math.cos(ang-2.4):.0f},{hy+18*math.sin(ang-2.4):.0f} Z" fill="{col}"/>')
    return (f'<path d="M{p0[0]:.0f},{p0[1]:.0f} A{r},{r} 0 {large} 1 {p1[0]:.0f},{p1[1]:.0f}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>' + head)

# ======================= EFEITOS SONOROS (lista, preenchida pelas cenas) =======================
SFX = []
def sfx(t, name, db=0.0): SFX.append((t, name, db))

# ======================= CENAS =======================
# cada cena: (inicio, fim, função(t, lt) -> (svg_camera, svg_overlay, cam))
SCENES = []
def scene(t0, t1):
    def deco(f): SCENES.append((t0, t1, f)); return f
    return deco

def titles(lt, main, sub=None, sub_t=None, sub_bg="#E8263A", main_bg="#FFFFFF", main_fg="#111111"):
    s = pill(540, 172, main, 40, main_bg, main_fg, "#111111", 3, "i", 700, pop(lt - 0.05, 0.3))
    if sub and sub_t is not None:
        s += pill(540, 246, sub, 34, sub_bg, "#FFFFFF", "#FFFFFF", 4, "i", 700, pop(lt - sub_t, 0.3))
    return s

# --- 1. GANCHO: gelo cai entre os dedos ---
@scene(0.0, 5.97)
def s_hook(t, lt):
    imp = ws(3)  # "gelo"
    ft = foot(540, 1120 + 60 * (1 - eoc(t / 0.35)), 1.9, -4 + 2 * math.sin(t * 1.3),
              wig=clamp(1 - (t - imp) / 0.8) if t > imp else 0, t=t, cold=clamp((t - imp) / 0.6) * 0.8)
    gx, gy = 540 + (-55 * 1.9), 1120 + (-290 * 1.9)
    if t < imp:
        k = t / imp; iy = lerp(330, gy, k * k); rot = 260 * (1 - k)
        streak = f'<path d="M{gx-30:.0f},{iy-60-260*k:.0f} L{gx-30:.0f},{iy-60:.0f} M{gx+30:.0f},{iy-80-220*k:.0f} L{gx+30:.0f},{iy-60:.0f}" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round" opacity="0.6"/>'
        ic = streak + ice(gx, iy, 150, rot, 1.0)
    else:
        sq = 1 - 0.18 * math.exp(-(t - imp) * 9) * math.cos((t - imp) * 30)
        ic = (f'<g transform="translate({gx:.0f},{gy:.0f}) scale({2-sq:.3f},{sq:.3f})">' + ice(0, 0, 150, 8, 1.0) + "</g>")
    fx = burst(gx, gy, t - imp, 18, ("#FFFFFF", "#BFE9FF", "#7FD0FF"), 300, 3, 16, 0.7)
    flakes = "".join(snowflake(gx + 230 * math.cos(k * 2.1 + t), gy + 120 + 200 * math.sin(k * 1.7 + t * 0.7), 26, t * 90 + k * 40,
                               clamp((t - imp - 0.1) / 0.3) * 0.85) for k in range(4))
    br = sticker(800, 520, "BRRR!", pop(t - imp - 0.05, 0.35, 2.6) * (1 + 0.04 * math.sin(t * 30)), -12, 120, "#BFE9FF")
    flash = f'<rect width="{W}" height="{H}" fill="#FFFFFF" opacity="{0.7*clamp(1-(t-imp)/0.12):.2f}"/>' if t >= imp else ""
    # seta amarela para o dedão
    da = ws(7)
    arr = ""
    if t > da:
        k = pop(t - da, 0.3); bx, by = 540 - 110 * 1.9, 1120 - 268 * 1.9
        arr = callout(bx - 20, by + 60, bx + 10, by + 420, "DEDÃO", "#F07918", k)
    # 3 segundos
    tm = ws(14); tl = ""
    if t > tm:
        n = 3 - min(2, int((t - ws(15)) / 0.42)) if t > ws(15) else 3
        frac = clamp((t - ws(15)) / 1.2)
        tl = timer(860, 1080, 1 - frac, str(max(1, n)), "SEG", pop(t - tm, 0.3) * (1 + 0.08 * math.sin(clamp(frac) * math.pi * 6)), 95)
    cam = dict(z=1.0 + 0.03 * eoc(t / 5) + 0.05 * math.exp(-max(0, t - imp) * 6) * (t > imp),
               shake=14 * math.exp(-max(0, t - imp) * 10) if t > imp else 0, cx=540, cy=900)
    cam_svg = background(1450, True, (540, 900, 560)) + ft + ic + fx + flakes + arr
    over = titles(lt, "GELO ENTRE OS DEDOS", "SÓ 3 SEGUNDOS", tm, "#E8263A") + tl + br + flash
    return cam_svg, over, cam

sfx(0.0, "boom", -2); sfx(0.05, "whoosh_down", -6); sfx(ws(3), "ice_hit", -2); sfx(ws(3) + 0.05, "freeze", -8)
sfx(ws(3) + 0.1, "boing", -12); sfx(ws(7), "pop", -10); sfx(ws(14), "pop", -10)
for k in range(3): sfx(ws(15) + 0.42 * k, "tick", -8)
sfx(ws(16) + 0.35, "ding", -10)

# --- 2. "Isso o seu médico nunca vai te ensinar" ---
@scene(5.97, 8.47)
def s_segredo(t, lt):
    p, em, sw = talk_front(t, 5.97, 8.47)
    nunca = ws(21)
    # inclina para a câmera (cochicho) e dá zoom dramático no "nunca"
    z = 1.0 + 0.25 * eoc((t - nunca) / 0.22) if t > nunca else 1.0 + 0.02 * eoc(lt / 1)
    fig = tia("frente", p, "feliz", 540, 1620, 1.4 * breath(t), ab(t), rot=0.8 * sw, sy=1 - 0.012 * em)
    stk = sticker(250, 400, "PSIU!", pop(lt - 0.12, 0.35) * (1 + 0.05 * math.sin(t * 9)), -10, 110, "#FFC83B")
    nun = ""
    if t > nunca:
        k = pop(t - nunca, 0.25, 3)
        nun = (f'<g transform="translate(680,400) rotate(-9) scale({k:.3f})"><rect x="-210" y="-70" width="420" height="140" rx="20" fill="none" stroke="#E8263A" stroke-width="12"/>'
               f'<text y="40" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="110" fill="#E8263A">NUNCA</text></g>')
    cam = dict(z=z, shake=10 * math.exp(-(t - nunca) * 9) if t > nunca else 0, cx=540, cy=760 if t > nunca else 960)
    return background() + fig, titles(lt, "O QUE O MÉDICO NÃO CONTA") + stk + nun, cam

sfx(5.97, "whoosh", -8); sfx(6.1, "pop", -12); sfx(ws(21), "sting", -4)

# --- 3. Ficha: CURADO -> CLIENTE PERDIDO ---
@scene(8.47, 11.83)
def s_ficha(t, lt):
    cur, cli = ws(28), ws(31)
    board = card(540, 900, 560, 700, pop(lt, 0.35), -3 + 1.5 * math.sin(t * 1.4), "#C9894A",
                 '<rect x="-230" y="-300" width="460" height="600" rx="12" fill="#FFFFFF"/>'
                 '<rect x="-80" y="-370" width="160" height="70" rx="16" fill="#9AA7BF" stroke="#0A1C54" stroke-width="5"/>'
                 '<text x="-190" y="-215" font-family="Rubik" font-weight="900" font-size="54" fill="#0A1C54">FICHA</text>'
                 + "".join(f'<rect x="-190" y="{-170+k*56}" width="{380-(k*67)%140}" height="16" rx="8" fill="#DCE3F0"/>' for k in range(5))
                 + '<circle cx="140" cy="-230" r="44" fill="#DCE6FA"/><circle cx="140" cy="-244" r="16" fill="#7FB2FF"/><path d="M110,-200 Q140,-222 170,-200" fill="#7FB2FF"/>')
    st = ""
    if t > cur - 0.35:
        d = t - (cur - 0.35)
        hy = 900 + 120 - 520 * (1 - eioc(d / 0.35)) if d < 0.35 else 1020 - 300 * eoc((d - 0.55) / 0.3)
        if d > 0.35:
            k = clamp((d - 0.35) / 0.08)
            st += (f'<g transform="translate(540,1090) rotate(-12) scale({lerp(1.4,1,k):.2f})" opacity="{k:.2f}"><rect x="-200" y="-62" width="400" height="124" rx="16" fill="none" stroke="#E8263A" stroke-width="12"/>'
                   f'<text y="36" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="96" fill="#E8263A">CURADO</text></g>')
        st += (f'<g transform="translate(560,{hy:.0f})"><rect x="-110" y="-26" width="220" height="52" rx="10" fill="#8A4B1F" stroke="#4A2208" stroke-width="5"/>'
               f'<rect x="-34" y="-170" width="68" height="150" rx="20" fill="#5A2E10" stroke="#2A1206" stroke-width="5"/>'
               f'<circle cx="0" cy="-180" r="46" fill="#7A3E16" stroke="#2A1206" stroke-width="5"/></g>')
    cl = ""
    if t > cli:
        k = pop(t - cli, 0.3)
        cl = pill(540, 1260, "CLIENTE PERDIDO", 46, "#E8263A", "#FFFFFF", "#FFFFFF", 5, "r", 900, k, -4)
        d = t - cli  # moeda fugindo
        cx, cy = 760 + 500 * d, 760 - 600 * d + 500 * d * d
        cl += (f'<g transform="translate({cx:.0f},{cy:.0f}) scale({abs(math.cos(d*10)):.2f},1)"><circle r="54" fill="#FFC83B" stroke="#B88A0E" stroke-width="8"/>'
               f'<text y="26" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="72" fill="#B88A0E">$</text></g>')
        cl += sticker(800, 600, "KA-CHING!", pop(d - 0.05, 0.3), 10, 80, "#FFC83B")
    cam = dict(z=1.02 + 0.04 * eoc(lt / 3.3), shake=12 * math.exp(-(t - cur) * 10) if t > cur else 0, cx=540, cy=960)
    return background() + board + st, titles(lt, "PACIENTE CURADO", "= CLIENTE PERDIDO", cli - 8.47) + cl, cam

sfx(8.47, "whoosh", -8); sfx(ws(28), "stamp", -3); sfx(ws(31), "register", -5)

# --- 4a. Ponto Fígado 1 no pé ---
@scene(11.83, 14.47)
def s_ponto(t, lt):
    pt = ws(34); fg = ws(39)
    ft = foot(540, 1080, 1.6, 3, t=t)
    px, py = 540 + (-62 * 1.6), 1080 + (-250 * 1.6)
    pulse = 0.5 + 0.5 * math.sin((t - pt) * 9)
    dot = ""
    if t > pt:
        k = pop(t - pt, 0.3)
        dot = (f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{(40+26*pulse)*k:.0f}" fill="#E8263A" opacity="{0.25*k:.2f}"/>'
               f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{24*k:.0f}" fill="#E8263A" stroke="#FFFFFF" stroke-width="7"/>')
    lab = callout(px, py, 820, 560, "FÍGADO 1", "#E8263A", pop(t - fg, 0.3)) if t > fg else ""
    spark = burst(px, py, t - fg, 10, ("#FFC83B", "#FFFFFF"), 160, 5, 12, 0.5)
    z = 1.0 + 0.35 * eioc((t - pt) / 0.5) if t > pt else 1.0
    cam = dict(z=z, shake=0, cx=lerp(540, px, eioc((t - pt) / 0.5)) if t > pt else 540,
               cy=lerp(960, py + 200, eioc((t - pt) / 0.5)) if t > pt else 960)
    return background(1450) + ft + dot + spark, titles(lt, "PONTO DE PRESSÃO", "FÍGADO 1", fg - 11.83, "#7B5CD6") + lab, cam

sfx(11.83, "whoosh", -8); sfx(ws(34), "zoom", -8); sfx(ws(34) + 0.3, "heartbeat", -10); sfx(ws(39), "sparkle", -8)

# --- 4b. Do pé até a cabeça (Tia de frente, linha subindo) ---
@scene(14.47, 17.17)
def s_linha(t, lt):
    p, em, sw = talk_front(t, 14.47, 17.17, amp=0.8)
    X, Y, S = 540, 1640, 1.4
    fig = tia("frente", p, "feliz", X, Y, S * breath(t), ab(t), rot=0.6 * sw, sy=1 - 0.01 * em)
    # caminho no viewBox da Tia: pé esquerdo dela (direita da tela) -> perna -> tronco -> cabeça
    path = [(262, 840), (258, 700), (250, 560), (236, 420), (232, 330), (276, 250), (252, 116)]
    pts = [to_screen(a, b, X, Y, S) for a, b in path]
    k = eioc((t - ws(44)) / (ws(50) - ws(44)))
    seglen = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    tot = sum(seglen); dl = tot * k
    d = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts)
    line = (f'<path d="{d}" fill="none" stroke="#0A1C54" stroke-width="20" stroke-linecap="round" opacity="0.35" stroke-dasharray="{dl:.0f} {tot:.0f}"/>'
            f'<path d="{d}" fill="none" stroke="#FFC83B" stroke-width="12" stroke-linecap="round" stroke-dasharray="{dl:.0f} {tot:.0f}"/>'
            f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" stroke-dasharray="16 26" stroke-dashoffset="{-t*120:.0f}" opacity="{0.8 if k>0 else 0}"/>')
    # ponta brilhante
    acc, hx, hy = 0, *pts[0]
    for i, L in enumerate(seglen):
        if acc + L >= dl:
            f = (dl - acc) / L if L else 0
            hx, hy = lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f); break
        acc += L; hx, hy = pts[i + 1]
    tip = glow(hx, hy, 46, "#FFC83B", 1 if k > 0 else 0)
    head = burst(pts[-1][0], pts[-1][1] - 30, t - ws(50), 14, ("#FFC83B", "#FFFFFF"), 200, 9, 14, 0.6)
    cam = dict(z=1.0 + 0.03 * eoc(lt / 2.7), shake=0, cx=540, cy=980)
    return background() + fig + line + tip + head, titles(lt, "PONTO FÍGADO 1", "DO PÉ ATÉ A CABEÇA", ws(44) - 14.47, "#7B5CD6"), cam

sfx(14.47, "whoosh", -8); sfx(ws(44), "riser", -8); sfx(ws(50), "ding", -6)

# --- 5. O frio interrompe a dor / tira a dor lombar / sem remédio ---
@scene(17.17, 23.67)
def s_dor(t, lt):
    X, Y, S = 470, 1640, 1.4
    p, g = talk_side(t, 17.17, 23.67)
    rel = ws(60)
    expr = "satisfeita" if ws(64) < t < ws(67) else "feliz"
    fig = tia("lado", p, expr, X, Y, S * breath(t), ab(t), sy=1)
    lx, ly = to_screen(128, 440, X, Y, S)                     # lombar
    sx_, sy_ = to_screen(150, 280, X, Y, S)                   # meio das costas
    hx_, hy_ = to_screen(180, 160, X, Y, S)                   # cabeça
    red = 1 - clamp((t - rel) / (ws(66) - rel))
    gl_ = glow(lx, ly, 120 + 10 * math.sin(t * 8), "#E8263A", red * 0.8) + zigzags(lx - 40, ly, t, 1.0, red)
    gl_ += glow(lx, ly, 110, "#22AA64", clamp((t - ws(66)) / 0.3) * 0.7)
    s = ""
    # sinais de dor subindo (raios) e a barreira de gelo
    cut = ws(53)
    for k in range(5):
        ph = ((t * 1.1) + k / 5) % 1
        if t > rel: break
        bx, by = lerp(lx, hx_, ph), lerp(ly, hy_, ph)
        if t > cut and by < sy_ + 20:
            continue  # bloqueado pelo gelo
        s += (f'<path d="M{bx:.0f},{by:.0f} l-14,26 l16,0 l-12,28 l30,-38 l-16,0 l12,-22 Z" fill="#FFC83B" stroke="#E8263A" stroke-width="4"/>')
    if t > cut:
        k = pop(t - cut, 0.3)
        o = 1 - clamp((t - rel) / 0.6)
        s += (f'<g opacity="{o:.2f}"><rect x="{sx_-110:.0f}" y="{sy_-14:.0f}" width="{220*k:.0f}" height="28" rx="14" fill="#BFE9FF" stroke="#3E8FD0" stroke-width="5"/>'
              + snowflake(sx_ + 130, sy_, 44 * k, t * 60, o) + "</g>")
        s += burst(sx_, sy_, t - cut, 12, ("#BFE9FF", "#FFFFFF"), 180, 11, 12, 0.5)
    ok = check(lx - 150, ly - 120, pop(t - ws(66), 0.3)) if t > ws(66) else ""
    aah = sticker(780, 650, "AAAH...", pop(t - ws(64), 0.4), -6, 90, "#9FF0C0") if ws(64) < t < ws(68) else ""
    # sem remédio
    rm = ""
    if t > ws(68) - 0.15:
        rm = pills_pack(800, 900, pop(t - ws(68) + 0.15, 0.3), 8) + xmark(820, 880, pop(t - ws(69), 0.25, 3), 70)
    lab = callout(lx, ly, 860, 1180, "DOR LOMBAR", "#E8263A", pop(t - ws(62), 0.3), red) if ws(62) < t < ws(66) + 0.3 else ""
    cam = dict(z=1.04 + 0.04 * eoc(lt / 6), shake=8 * math.exp(-(t - ws(69)) * 10) if t > ws(69) else 0, cx=520, cy=1000)
    sub = ("SEM REMÉDIO!" if t > ws(68) else None)
    over = titles(lt, "INTERROMPE A DOR") + (pill(540, 246, "SEM REMÉDIO!", 34, "#22AA64", "#FFF", "#FFF", 4, "i", 700, pop(t - ws(68), 0.3)) if sub else "")
    return background() + s + fig + gl_ + ok + rm + lab, over + aah, cam

sfx(17.17, "swipe", -8); sfx(ws(52), "zap", -10); sfx(ws(53), "ice_crack", -5); sfx(ws(62), "pop", -12)
sfx(ws(64), "shimmer", -8); sfx(ws(66), "ding", -6); sfx(ws(68), "pop", -10); sfx(ws(69), "buzzer", -9)

# --- 6. Sentada, gelo entre os dedos, aperta 3 s ---
@scene(23.67, 29.17)
def s_sentada(t, lt):
    X, Y, S = 450, 1731, 1.4
    p, g = talk_side(t, 23.67, 29.17,
                     dict(coxa_f=88, joelho_f=-88, coxa_t=86, joelho_t=-86, ombro_f=36, cotovelo_f=34, ombro_t=30, cotovelo_t=36, tronco=6), 0.6)
    ap = ws(80)
    if t > ap:  # inclina e aperta de leve, em repetição
        q = 0.5 - 0.5 * math.cos(2 * math.pi * clamp(t - ap, 0, 9) / 0.62)
        p["tronco"] += 8 * q; p["ombro_f"] += 10 * q
    hx, hy = to_screen(200, 685, X, Y, S)  # chão na sola sentada
    fig = tia("lado", p, "feliz", X, Y, S * breath(t), ab(t), shadow=False) + f'<ellipse cx="{hx+60:.0f}" cy="{hy+12:.0f}" rx="230" ry="18" fill="#0A1C54" opacity="0.28"/>'
    ch = chair(X, Y, S)
    # cartão com o pé e o gelo
    cp = pop(t - ws(73), 0.35)
    press = 0.5 - 0.5 * math.cos(2 * math.pi * clamp(t - ap, 0, 9) / 0.62) if t > ap else 0
    inner = (f'<g transform="scale(0.42) translate(0,60)">{foot(0, 0, 1.0, 0)}</g>'
             f'<g transform="translate({-62*0.42:.0f},{-292*0.42+25:.0f}) scale({1+0.12*press:.2f},{1-0.18*press:.2f})">{ice(0,0,50,0)}</g>')
    cd = card(830, 640, 280, 380, cp, 4, "#FFFFFF", inner)
    tm = ""
    if t > ap:
        frac = clamp((t - ws(84)) / 0.9); n = 3 - min(2, int(frac * 3))
        tm = timer(830, 920, 1 - frac, str(n), "SEG", pop(t - ap, 0.3), 62)
    cam = dict(z=1.04 + 0.03 * eoc(lt / 5.5), shake=0, cx=560, cy=1000)
    floor = f'<rect x="-400" y="{hy+10:.0f}" width="{W+800}" height="{H}" fill="#163F98" opacity="0.6"/><rect x="-400" y="{hy+8:.0f}" width="{W+800}" height="6" fill="#346ACE"/>'
    return (background(floor=False) + floor + fig.split("<g transform")[0] + ch + "<g transform" + fig.split("<g transform", 1)[1] + cd + tm,
            titles(lt, "SENTADA", "APERTA DE LEVE: 3 S", ap - 23.67, "#7B5CD6"), cam)

sfx(23.67, "whoosh", -8); sfx(ws(72), "pop", -12); sfx(ws(73), "pop", -10); sfx(ws(80), "pop", -12)
for k in range(3): sfx(ws(84) + 0.3 * k, "click", -8)

# --- 7. Paninho fininho / nos dois pés ---
@scene(29.17, 34.77)
def s_paninho(t, lt):
    pan, dois = ws(90), ws(98)
    s = ""; over = titles(lt, "GELO NUM PANINHO", "NOS DOIS PÉS", ws(99) - 29.17, "#22AA64")
    if t < dois - 0.05:
        cx, cy = 540, 950
        wrap = eioc((t - ws(91)) / 0.45)
        cloth_in = pop(t - pan, 0.35)
        s += glow(cx, cy, 260, "#BFE9FF", 0.6)
        if cloth_in > 0.001:
            s += (f'<g transform="translate({cx},{cy+60}) scale({cloth_in:.3f})"><path d="M-230,-40 Q0,-70 230,-40 L250,90 Q0,120 -250,90 Z" fill="#FBF7E9" stroke="#B5AF9A" stroke-width="7"/>'
                  + "".join(f'<path d="M{-200+k*80},-40 L{-210+k*84},95" stroke="#7FB2FF" stroke-width="10"/>' for k in range(6)) + "</g>")
        s += ice(cx, cy - 20 + 10 * math.sin(t * 3), 200, 4)
        if wrap > 0:  # aba do pano dobrando por cima do gelo
            s += (f'<g transform="translate({cx},{cy+20}) scale(1,{-wrap:.3f})"><path d="M-170,0 Q0,-40 170,0 L180,170 Q0,200 -180,170 Z" fill="#F2EEDF" stroke="#B5AF9A" stroke-width="7"/>'
                  + "".join(f'<path d="M{-140+k*70},10 L{-148+k*74},170" stroke="#7FB2FF" stroke-width="10"/>' for k in range(5)) + "</g>")
        if t > ws(94):
            s += callout(cx + 120, cy - 120, 820, 620, "PROTEGE A PELE", "#22AA64", pop(t - ws(94), 0.3))
        if t > ws(91):
            over += sticker(300, 640, "FININHO!", pop(t - ws(91), 0.3), -8, 90, "#FFFFFF")
    else:
        for i, (fx_, fl) in enumerate(((330, True), (750, False))):
            k = pop(t - dois - i * 0.12, 0.35)
            px = fx_ + (62 if fl else -62) * 1.05
            s += f'<g transform="translate({fx_},{1000}) scale({k:.3f}) translate({-fx_},{-1000})">' + foot(fx_, 1000, 1.05, -6 if fl else 6, flip=fl, t=t)
            s += (f'<g transform="translate({px:.0f},{1000-292*1.05+10:.0f})"><rect x="-44" y="-34" width="88" height="68" rx="20" fill="#FBF7E9" stroke="#B5AF9A" stroke-width="6"/>'
                  f'<path d="M-30,-30 L-34,30 M0,-32 L-2,32 M30,-30 L32,30" stroke="#7FB2FF" stroke-width="8"/></g></g>')
        s += check(540, 1290, pop(t - ws(101), 0.3), 56)
    cam = dict(z=1.02 + 0.04 * eoc(lt / 5.5), shake=0, cx=540, cy=960)
    return background(1450) + s, over, cam

sfx(29.17, "whoosh", -8); sfx(ws(90), "rustle", -6); sfx(ws(91), "swoosh_up", -8); sfx(ws(94), "pop", -12)
sfx(ws(98), "pop", -10); sfx(ws(98) + 0.12, "pop", -10); sfx(ws(101), "ding", -6)

# --- 8a. A dor lombar é muito comum (Tia de costas) ---
@scene(34.77, 36.87)
def s_comum(t, lt):
    X, Y, S = 540, 1640, 1.4
    p = dict(ombro_e=12 + 3 * math.sin(t * 2), cotovelo_e=-40, ombro_d=12 - 3 * math.sin(t * 2), cotovelo_d=-40, perna_e=3, perna_d=3)
    fig = tia("costas", p, "feliz", X, Y, S * breath(t), rot=1.2 * math.sin(2 * math.pi * t / 2.2))
    lx, ly = to_screen(200, 470, X, Y, S)
    s = glow(lx, ly, 150 + 14 * math.sin(t * 9), "#E8263A", 1) + zigzags(lx, ly - 20, t, 1.3, 1, 3)
    lab = callout(lx + 60, ly, 880, ly - 330, "LOMBAR", "#E8263A", pop(t - ws(104), 0.3))
    cam = dict(z=1.0 + 0.10 * eoc(lt / 2), shake=6 * math.exp(-(t - ws(103)) * 8) if t > ws(103) else 0, cx=540, cy=1150)
    return background() + fig + s + lab, titles(lt, "DOR LOMBAR É COMUM"), cam

sfx(34.77, "swipe", -8); sfx(ws(103), "crack", -8); sfx(ws(104), "pop", -12)

# --- 8b. 8 em cada 10 ---
@scene(36.87, 40.87)
def s_oito(t, lt):
    ons = [ws(108) + k * (ws(112) - ws(108)) / 7 for k in range(10)]
    s = people(540, 880, t, ons)
    big = ""
    if t > ws(111):
        k = pop(t - ws(111), 0.35)
        big = (f'<g transform="translate(540,1190) scale({k:.3f})"><text y="30" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="96" '
               f'fill="#FFC83B" stroke="#0A1C54" stroke-width="14" paint-order="stroke">8 EM CADA 10</text></g>')
    cam = dict(z=1.0 + 0.04 * eoc(lt / 4), shake=0, cx=540, cy=960)
    return background(1450) + s + big, titles(lt, "DOR LOMBAR É COMUM", "PELO MENOS 1 VEZ NA VIDA", ws(115) - 36.87, "#F07918"), cam

for k in range(8): sfx(ws(108) + k * (ws(112) - ws(108)) / 7, "blip", -12 + k * 0.3)
sfx(ws(111), "ding", -6)

# --- 9. Ficar parada na cama piora ---
@scene(40.87, 43.57)
def s_cama(t, lt):
    bx, by = 560, 1060
    p = dict(T.POSE_LADO); p.update(dict(ombro_f=-6, cotovelo_f=10, ombro_t=-4, cotovelo_t=8, tronco=0))
    # deitada de barriga para cima: gira a vista de lado -90° (cabeça à esquerda, rosto para cima)
    breathe = 1 + 0.02 * math.sin(2 * math.pi * t / 2.4)
    fig = tia("lado", p, "satisfeita", bx + 520, by - 60, 1.08, ab(t), rot=-90, sy=breathe, shadow=False)
    s = bed(bx, by) + f'<rect x="{bx-400}" y="{by-95}" width="170" height="70" rx="30" fill="#FFFFFF" stroke="#0A2A72" stroke-width="6"/>' + fig + blanket(bx - 120, by - 120, 560, 150)
    zz = ""
    for k in range(3):
        ph = (t * 0.7 + k / 3) % 1
        zz += (f'<text x="{bx-260+ph*120+k*10:.0f}" y="{by-260-ph*220:.0f}" font-family="Rubik" font-weight="900" font-size="{50+30*ph:.0f}" '
               f'fill="#FFFFFF" opacity="{math.sin(math.pi*ph):.2f}">Z</text>')
    x = xmark(840, 700, pop(t - ws(127), 0.25, 3), 70)
    cam = dict(z=1.02 + 0.05 * eoc(lt / 2.7), shake=10 * math.exp(-(t - ws(127)) * 10) if t > ws(127) else 0, cx=560, cy=960)
    return background() + s + zz + x, titles(lt, "CAMA DEMAIS PIORA", "PIORA!", ws(127) - 40.87, "#E8263A"), cam

sfx(40.87, "whoosh", -8); sfx(ws(122) + 0.1, "snore", -8); sfx(ws(127), "buzzer", -8)

# --- 10. Se mexer de leve ajuda (caminhando) ---
@scene(43.57, 47.15)
def s_andar(t, lt):
    X, S = 540, 1.4
    ph = 2 * math.pi * (t - 43.57) / 1.05
    sn = math.sin(ph)
    def leg(phase):
        c = 24 * math.sin(phase)
        kn = -6 - 38 * max(0, math.cos(phase)) ** 1.6
        return c, kn
    cf, kf = leg(ph); ct, kt = leg(ph + math.pi)
    p = dict(tronco=5, coxa_f=cf, joelho_f=kf, coxa_t=ct, joelho_t=kt,
             ombro_f=-22 * sn, cotovelo_f=40 + 18 * max(0, -sn), ombro_t=22 * sn, cotovelo_t=40 + 18 * max(0, sn))
    # pé de apoio sempre no chão (física): calcula a altura do tornozelo mais baixo
    def ank(c, k): return 165 * math.cos(math.radians(c)) + 160 * math.cos(math.radians(c + k))
    low = max(ank(cf, kf), ank(ct, kt))
    yoff = (325 - low) * S
    floor_y = 1640
    fig = tia("lado", p, "feliz", X, floor_y - yoff, S * breath(t), ab(t))
    # chão andando
    gl = "".join(f'<rect x="{((k*260 - (t-43.57)*420) % 1400) - 160:.0f}" y="{floor_y+30}" width="120" height="12" rx="6" fill="#346ACE"/>' for k in range(6))
    bushes = "".join(f'<circle cx="{((k*380 - (t-43.57)*160) % 1500) - 200:.0f}" cy="880" r="{90+k%2*40}" fill="#2457C2" opacity="0.7"/>' for k in range(5))
    ok = check(860, 760, pop(t - ws(132), 0.3), 60)
    cam = dict(z=1.02, shake=0, cx=540, cy=980)
    return (background() + bushes + gl + fig + ok,
            titles(lt, "SE MEXER AJUDA", "MELHORA MAIS RÁPIDO", ws(136) - 43.57, "#22AA64"), cam)

sfx(43.57, "swipe", -8)
for k in range(7): sfx(43.57 + 0.26 + 0.525 * k, "step", -16)
sfx(ws(132), "ding", -6)

# --- 11. Bolsa morninha 20 min (de costas) ---
@scene(47.15, 52.3)
def s_bolsa(t, lt):
    X, Y, S = 540, 1640, 1.4
    relax = clamp((t - ws(151)) / 0.6)
    p = dict(ombro_e=10 + 4 * relax, cotovelo_e=-30, ombro_d=10 + 4 * relax, cotovelo_d=-30, perna_e=3, perna_d=3)
    fig = tia("costas", p, "feliz", X, Y, S * (1 + 0.012 * math.sin(2 * math.pi * t / 3.0)), rot=0.8 * math.sin(2 * math.pi * t / 3.6))
    lx, ly = to_screen(200, 470, X, Y, S)
    s = glow(lx, ly, 130, "#E8263A", 1 - relax) + zigzags(lx, ly - 30, t, 1.2, 1 - relax)
    bag_t = ws(140)
    bk = pop(t - bag_t, 0.35)
    by_ = ly + 10 - 260 * (1 - eoc((t - bag_t) / 0.35)) if t > bag_t else -999
    s += hotbag(lx, by_, bk, 2 * math.sin(t * 2)) + heatwaves(lx, ly - 70, t, clamp((t - ws(141)) / 0.4), 3, 70)
    s += glow(lx, ly, 120, "#22AA64", relax * 0.7)
    tm = timer(860, 640, clamp((t - ws(146)) / 2.8), "20", "MIN", pop(t - ws(146), 0.3), 80) if t > ws(146) else ""
    lab = callout(lx + 80, ly + 40, 250, ly - 380, "MORNINHA", "#F07918", pop(t - ws(141), 0.3)) if t > ws(141) else ""
    sh = burst(lx, ly, t - ws(151), 14, ("#22AA64", "#FFFFFF", "#9FF0C0"), 220, 13, 12, 0.7)
    cam = dict(z=1.0 + 0.10 * eoc(lt / 1.2), shake=0, cx=540, cy=1150)
    return background() + fig + s + lab + sh + tm, titles(lt, "BOLSA MORNINHA", "SOLTA A MUSCULATURA", ws(151) - 47.15, "#22AA64"), cam

sfx(47.15, "whoosh", -8); sfx(ws(140), "pop", -9); sfx(ws(141), "sizzle", -12); sfx(ws(146), "tick", -8)
sfx(ws(146) + 0.5, "tick", -10); sfx(ws(151), "shimmer", -7)

# --- 12. Para levantar da cama ---
@scene(52.3, 57.25)
def s_levantar(t, lt):
    c1, c2 = ws(159), ws(164)
    def mini(tr, push, rolled):
        p = dict(T.POSE_LADO); p.update(dict(tronco=tr, ombro_f=-30 * push - 6, cotovelo_f=10 + 50 * push, ombro_t=-4, cotovelo_t=8))
        return tia("lado", p, "feliz", 0, 0, 0.36, ab(t), rot=-90 + 0 * rolled, shadow=False)
    def cardin(n, txt, body):
        return (f'<circle cx="-250" cy="-150" r="30" fill="#0A2A72"/><text x="-250" y="-138" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="36" fill="#fff">{n}</text>'
                f'<text x="-200" y="-138" font-family="Rubik" font-weight="900" font-size="31" fill="#0A1C54">{txt}</text>'
                f'<rect x="-260" y="60" width="520" height="34" rx="10" fill="#E8EEF9" stroke="#0A2A72" stroke-width="5"/>'
                f'<rect x="-262" y="-40" width="18" height="150" rx="8" fill="#0A2A72"/>{body}')
    k1 = eoc((t - c1 - 0.2) / 0.5)
    body1 = (f'<g transform="translate(110,58) rotate({-20*k1:.1f},-160,0)">{mini(0, 0, k1)}</g>'
             + arrow_curve(-60, -20, 80, -2.6, -2.6 + 2.2 * clamp((t - c1) / 0.5), "#F07918", 10))
    s = card(540, 700, 600, 380, pop(t - c1, 0.35), -2, "#FFFFFF", cardin(1, "VIRA DE LADO", body1))
    if t > c2:
        k2 = 0.5 - 0.5 * math.cos(2 * math.pi * clamp(t - c2, 0, 5) / 1.3)
        body2 = (f'<g transform="translate(110,58)">{mini(38 * k2, k2, 0)}</g>'
                 + "".join(f'<path d="M{x},{-60+12*k2:.0f} l0,70 m-18,-20 l18,22 l18,-22" fill="none" stroke="#2A69DF" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>' for x in (-40, 20)))
        s += card(540, 1130, 600, 380, pop(t - c2, 0.35), 2, "#FFFFFF", cardin(2, "EMPURRA COM OS BRAÇOS", body2))
    cam = dict(z=1.0 + 0.03 * eoc(lt / 4.9), shake=0, cx=540, cy=960)
    return background(1450) + s, titles(lt, "PRA LEVANTAR DA CAMA"), cam

sfx(52.3, "whoosh", -8); sfx(ws(159), "pop", -8); sfx(ws(159) + 0.2, "swoosh_up", -10); sfx(ws(164), "pop", -8); sfx(ws(166), "thud", -10)

# --- 13a. Sinais de alerta ---
@scene(57.25, 62.2)
def s_alerta(t, lt):
    rows = [(ws(176), "FEBRE", "therm"), (ws(177), "FORMIGAMENTO", "zap"), (ws(178), "PERNA FRACA", "leg"), (ws(181), "NÃO PASSA", "clock")]
    inner = (f'<g transform="translate(0,-250) scale({1+0.08*math.sin(t*8):.3f})"><path d="M0,-50 L52,42 L-52,42 Z" fill="#FFC83B" stroke="#0A1C54" stroke-width="6" stroke-linejoin="round"/>'
             f'<text y="32" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="64" fill="#0A1C54">!</text></g>')
    for i, (ts, txt, ic) in enumerate(rows):
        k = pop(t - ts, 0.3)
        if k <= 0.001: continue
        y = -120 + i * 110
        icon = {"therm": '<rect x="-8" y="-34" width="16" height="50" rx="8" fill="#fff" stroke="#E8263A" stroke-width="5"/><circle cy="22" r="16" fill="#E8263A"/>',
                "zap": '<path d="M6,-36 L-16,4 L0,4 L-8,36 L18,-8 L2,-8 Z" fill="#FFC83B" stroke="#0A1C54" stroke-width="4"/>',
                "leg": '<path d="M-6,-36 L-4,10 L-14,34 L18,34" fill="none" stroke="#D1631E" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>',
                "clock": '<circle r="30" fill="#fff" stroke="#0A1C54" stroke-width="6"/><path d="M0,-18 L0,0 L14,8" stroke="#0A1C54" stroke-width="6" fill="none" stroke-linecap="round"/>'}[ic]
        inner += (f'<g transform="translate(0,{y}) scale({k:.3f})"><rect x="-250" y="-44" width="500" height="88" rx="20" fill="#FDEBEC" stroke="#E8263A" stroke-width="4"/>'
                  f'<g transform="translate(-200,0)">{icon}</g><text x="-150" y="15" font-family="Rubik" font-weight="900" font-size="42" fill="#0A1C54">{txt}</text></g>')
    s = card(540, 900, 600, 660, pop(lt, 0.35), 0, "#FFFFFF", inner)
    cam = dict(z=1.0 + 0.04 * eoc(lt / 5), shake=0, cx=540, cy=960)
    return background(1450) + s, titles(lt, "SINAIS DE ALERTA", main_bg="#E8263A", main_fg="#FFFFFF"), cam

sfx(57.25, "alert", -9)
for i in (176, 177, 178, 181): sfx(ws(i), "pop", -9)

# --- 13b. Procure uma médica (Tia de frente, mão na cintura) ---
@scene(62.2, 63.55)
def s_medica(t, lt):
    k = eob((t - 62.2) / 0.35, 1.5)
    p, em, sw = talk_front(t, 62.2, 63.55, dict(ombro_e=lerp(9, 42, k), cotovelo_e=lerp(6, -100, k), ombro_d=lerp(9, 42, k), cotovelo_d=lerp(6, -100, k)), arms=False)
    fig = tia("frente", p, "feliz", 540, 1640, 1.4 * breath(t), ab(t), rot=0.8 * sw)
    st = stethoscope(860, 700, pop(t - ws(183), 0.3))
    cam = dict(z=1.0 + 0.06 * eoc(lt / 1.3), shake=0, cx=540, cy=980)
    return background() + fig + st, titles(lt, "SINAIS DE ALERTA", "PROCURE UMA MÉDICA", 0.05, "#0A2A72", "#E8263A", "#FFFFFF"), cam

sfx(62.2, "whoosh", -8); sfx(ws(183), "ding", -8)

# --- 14. Séculos de história ---
@scene(63.55, 67.7)
def s_historia(t, lt):
    p, em, sw = talk_front(t, 63.55, 67.7)
    fig = tia("frente", p, "feliz", 540, 1640, 1.35 * breath(t), ab(t), rot=0.8 * sw, sy=1 - 0.012 * em)
    fl = clamp((t - 63.7) / 0.45)
    hg = hourglass(200, 820, 180 * eioc(fl) + 4 * math.sin(t * 1.5), clamp((t - 64.2) / 3.2))
    sc = scroll(880, 820, pop(t - ws(190), 0.35), t)
    bk = books(200, 1090)
    seg = ""
    if t > ws(195):
        kk = pop(t - ws(195), 0.25, 3)
        seg = (f'<g transform="translate(540,400) rotate(-10) scale({kk:.3f})"><rect x="-230" y="-66" width="460" height="132" rx="18" fill="#FFFFFF" fill-opacity="0.15" stroke="#FFC83B" stroke-width="12"/>'
               f'<text y="36" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="96" fill="#FFC83B">SEGREDO</text></g>')
    cam = dict(z=1.0 + 0.03 * eoc(lt / 4), shake=8 * math.exp(-(t - ws(195)) * 10) if t > ws(195) else 0, cx=540, cy=960)
    return background() + hg + bk + fig + sc, titles(lt, "SÉCULOS DE HISTÓRIA", "QUASE NINGUÉM CONHECE", ws(193) - 63.55, "#7B5CD6") + seg, cam

sfx(63.55, "whoosh", -8); sfx(63.7, "swoosh_up", -10); sfx(ws(190), "pop", -10); sfx(ws(195), "stamp", -6)

# --- 15. CTA ---
@scene(67.7, 99)
def s_cta(t, lt):
    sg = ws(203)
    if t < sg:
        p, em, sw = talk_front(t, 67.7, sg)
        fig = tia("frente", p, "feliz", 540, 1640, 1.35 * breath(t), ab(t), rot=0.8 * sw, sy=1 - 0.012 * em)
        ph = phone(850, 780, pop(t - ws(199), 0.35), 8 + 3 * math.sin(t * 3), t) + xmark(900, 620, pop(t - ws(202), 0.25, 3), 60)
        over = titles(lt, "CANSADA DE BESTEIRA?")
        cam = dict(z=1.0 + 0.03 * eoc(lt / 2.5), shake=0, cx=540, cy=960)
        return background() + fig + ph, over, cam
    k = clamp((t - sg + 0.08) / 0.45)
    # antecipação (desce os braços) -> duplo bíceps com overshoot -> repete no ritmo
    a = -0.15 * math.sin(math.pi * clamp(k / 0.25)) if k < 0.25 else eob((k - 0.25) / 0.75, 1.7)
    flex = 0.5 + 0.5 * math.cos(2 * math.pi * max(0, t - sg - 0.6) / 0.7) if t > sg + 0.6 else 1
    p, em, sw = talk_front(t, sg, 99, dict(ombro_e=lerp(9, 90, a), cotovelo_e=lerp(6, 90 + 20 * (1 - flex), a),
                                          ombro_d=lerp(9, 90, a), cotovelo_d=lerp(6, 90 + 20 * (1 - flex), a)), arms=False)
    fig = tia("frente", p, "feliz", 540, 1640, 1.35 * breath(t) * (1 + 0.01 * (1 - flex)), ab(t), rot=0.6 * sw)
    ban = pill(540, 196, "SIGA A TIA NASTÁCIA", 46, "#FFC83B", "#0A1C54", "#FFFFFF", 6, "r", 900,
               pop(t - sg, 0.35) * (1 + 0.03 * math.sin(t * 6)))
    cam = dict(z=1.0 + 0.06 * eoc((t - sg) / 0.4), shake=8 * math.exp(-(t - sg) * 9), cx=540, cy=1000)
    return background() + fig, ban + confetti(t, sg), cam

sfx(67.7, "whoosh", -8); sfx(ws(199), "pop", -10); sfx(ws(200), "wahwah", -7); sfx(ws(202), "buzzer", -12)
sfx(ws(203) - 0.05, "confetti", -5); sfx(ws(203) + 0.05, "fanfare", -7)

# ======================= LEGENDA =======================
def caption(t):
    idx = None
    for i, w in enumerate(WORDS):
        if w["s"] <= t + 1e-6: idx = i
        else: break
    if idx is None: return ""
    w = WORDS[idx]; txt = w["txt"]; txt = txt[0].upper() + txt[1:]
    col = "#E4830E" if w["txt"].lower().strip("?") in KEY else "#1F2730"
    sc = lerp(0.9, 1.0, eoc((t - w["s"]) / 0.1))
    size = 65.3; wd = tw(txt, size) + 48; h = 76
    return (f'<g transform="translate(540,1398) scale({sc:.3f})"><rect x="{-wd/2:.1f}" y="{-h/2}" width="{wd:.1f}" height="{h}" rx="14" fill="#FFFFFF"/>'
            f'<text x="0" y="{size*0.355:.1f}" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="{size}" fill="{col}">{esc(txt)}</text></g>')

# ======================= QUADRO =======================
def frame_svg(n):
    t = n / FPS
    for i, (t0, t1, f) in enumerate(SCENES):
        if t0 <= t < t1 or i == len(SCENES) - 1: break
    T._id[0] = 0
    lt = t - t0
    cam_svg, over, cam = f(t, lt)
    # entrada de cena: corte + leve zoom de impacto (0,22 s) — nada congelado: deriva contínua
    zin = 1 + 0.07 * (1 - eoc(lt / 0.22)) if i > 0 else 1
    z = cam["z"] * zin
    drift_x = 6 * math.sin(t * 0.7); drift_y = 5 * math.sin(t * 0.53 + 1)
    sh = cam.get("shake", 0)
    rnd = random.Random(n)
    shx, shy = (rnd.uniform(-sh, sh), rnd.uniform(-sh, sh)) if sh > 0.3 else (0, 0)
    cx, cy = cam.get("cx", 540), cam.get("cy", 960)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{BG}'
            f'<g transform="translate({540+drift_x+shx:.1f},{960+drift_y+shy:.1f}) scale({z:.4f}) translate({-cx:.1f},{-cy:.1f})">{cam_svg}</g>'
            f'<rect width="{W}" height="{H}" fill="url(#vg)"/>{over}{caption(t)}</svg>')

def render(n):
    svg = frame_svg(n)
    return subprocess.run(["rsvg-convert", "-f", "png"], input=svg.encode(), capture_output=True, check=True).stdout

# ======================= SÍNTESE: MÚSICA =======================
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
def env_exp(n, d): return np.exp(-np.arange(n) / (d * SR))
def lp(x, fc):
    a = math.exp(-2 * math.pi * fc / SR); y = np.empty_like(x); s = 0.0
    # filtro de 1 polo vetorizado em blocos (rápido o suficiente)
    from scipy.signal import lfilter  # noqa
    return lfilter([1 - a], [1, -a], x)

def music(dur):
    rng = np.random.default_rng(3)
    N = int(dur * SR); L = np.zeros(N); R = np.zeros(N)
    bpm = 92; beat = 60 / bpm; bar = 4 * beat
    chords = [[62, 65, 69], [58, 62, 65], [60, 65, 69], [60, 64, 67]]  # Dm Bb F C
    roots = [38, 34, 41, 36]
    mel = [74, 77, 79, 81, 84, 81, 79, 77]
    def add(buf, t, sig, g=1.0):
        i = int(t * SR)
        if i < 0: sig, i = sig[-i:], 0
        if i >= N: return
        e = min(N, i + len(sig)); buf[i:e] += g * sig[:e - i]
    def pluck(f, d=0.5, bright=1.0):
        n = int(d * SR); tt = np.arange(n) / SR
        mod = np.sin(2 * np.pi * f * 2 * tt) * 1.2 * bright * np.exp(-tt * 18)
        return np.sin(2 * np.pi * f * tt + mod) * env_exp(n, d / 4) * np.minimum(1, tt / 0.003)
    def marimba(f, d=0.6):
        n = int(d * SR); tt = np.arange(n) / SR
        return (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * f * 4 * tt) * np.exp(-tt * 30)) * env_exp(n, 0.16) * np.minimum(1, tt / 0.002)
    def kick():
        n = int(0.35 * SR); tt = np.arange(n) / SR
        f = 48 + 70 * np.exp(-tt * 28)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.12)
    def shaker():
        n = int(0.07 * SR); x = rng.standard_normal(n)
        x = x - lp(x, 5000)
        return x * env_exp(n, 0.018)
    def rim():
        n = int(0.09 * SR); tt = np.arange(n) / SR
        x = rng.standard_normal(n); x = x - lp(x, 1500)
        return (0.6 * x + np.sin(2 * np.pi * 1700 * tt)) * env_exp(n, 0.02)
    def bass(f, d):
        n = int(d * SR); tt = np.arange(n) / SR
        x = np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)
        return np.tanh(1.5 * x) * np.minimum(1, tt / 0.01) * np.minimum(1, (d - tt) / 0.05)
    nb = int(dur / bar) + 2
    for b in range(nb):
        t0 = b * bar; ch = chords[b % 4]; rt = roots[b % 4]
        for k in range(8):  # pluck nos contratempos (estilo ukulele leve)
            tt = t0 + k * beat / 2 + (0.035 if k % 2 else 0) + rng.uniform(-0.006, 0.006)
            if k % 2 == 1 or k in (0,):
                for j, m in enumerate(ch):
                    sg = pluck(mtof(m), 0.45, 0.8 + 0.2 * (k % 2))
                    g = 0.16 * (0.8 + 0.2 * rng.random())
                    add(L, tt + j * 0.008, sg, g * (1.0 if j != 2 else 0.6)); add(R, tt + j * 0.008 + 0.011, sg, g * (0.6 if j != 2 else 1.0))
        for k, (bt, dd) in enumerate([(0, 0.9), (1.5, 0.45), (2, 0.9), (3.5, 0.45)]):
            f = mtof(rt + (7 if k == 2 else 0))
            sg = bass(f, dd * beat); add(L, t0 + bt * beat, sg, 0.22); add(R, t0 + bt * beat, sg, 0.22)
        for bt in (0, 2, 2.75 if b % 2 else 9):
            if bt < 4: add(L, t0 + bt * beat, kick(), 0.5); add(R, t0 + bt * beat, kick(), 0.5)
        for bt in (1, 3):
            add(L, t0 + bt * beat, rim(), 0.12); add(R, t0 + bt * beat, rim(), 0.10)
        for k in range(8):
            tt = t0 + k * beat / 2 + (0.06 if k % 2 else 0)
            g = 0.07 if k % 2 == 0 else 0.045
            add(L, tt, shaker(), g * 0.7); add(R, tt, shaker(), g)
        if b % 2 == 1:  # frase de marimba bem discreta
            for k in range(4):
                m = mel[(b * 3 + k * 2) % len(mel)]
                add(L, t0 + (k * 0.75 + 0.5) * beat, marimba(mtof(m)), 0.10); add(R, t0 + (k * 0.75 + 0.5) * beat + 0.015, marimba(mtof(m)), 0.10)
    L, R = lp(L, 6500), lp(R, 6500)
    fo = int(0.5 * SR); w = np.linspace(1, 0, fo)
    L[-fo:] *= w; R[-fo:] *= w
    return np.stack([L, R])

# ======================= SÍNTESE: EFEITOS =======================
def make_sfx(name):
    rng = np.random.default_rng(abs(hash(name)) % 2 ** 32)
    def tt(d): return np.arange(int(d * SR)) / SR
    def noise(d): return rng.standard_normal(int(d * SR))
    def bp(x, lo, hi): return lp(x, hi) - lp(x, lo)
    if name == "pop":
        t = tt(0.09); f = 900 * np.exp(-t * 30) + 300
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 45)
    if name == "blip":
        t = tt(0.12); f = 600 + 900 * t / 0.12
        return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4 * np.exp(-t * 25)
    if name in ("whoosh", "swipe", "whoosh_down", "swoosh_up", "zoom"):
        d = {"whoosh": 0.35, "swipe": 0.22, "whoosh_down": 0.8, "swoosh_up": 0.4, "zoom": 0.5}[name]
        t = tt(d); x = noise(d)
        e = np.sin(np.pi * t / d) ** 2
        lo = bp(x, 400, 1400); hi = bp(x, 1500, 6000)
        k = t / d if name != "whoosh_down" else 1 - t / d
        return (lo * (1 - k) + hi * k) * e * 1.5
    if name == "riser":
        d = 1.6; t = tt(d); f = 200 * 2 ** (3 * t / d)
        return (0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * bp(noise(d), 2000, 7000) * t / d) * (t / d) ** 1.5
    if name == "ding":
        t = tt(0.9)
        return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dcy) for f, a, dcy in [(1760, 1, 5), (2637, .5, 7), (3520, .25, 9)]) * np.minimum(1, t / 0.002)
    if name in ("sparkle", "shimmer", "freeze"):
        d = 0.9 if name != "shimmer" else 1.2; out = np.zeros(int(d * SR))
        for k in range(14 if name != "freeze" else 18):
            st = int(rng.uniform(0, d * 0.6) * SR); f = rng.uniform(2500, 6000)
            t = tt(0.25); s = np.sin(2 * np.pi * f * t) * np.exp(-t * 25)
            e = min(len(out), st + len(s)); out[st:e] += s[:e - st] * 0.4
        if name == "freeze": out += bp(noise(d), 4000, 9000) * np.exp(-tt(d) * 4) * 0.4
        return out
    if name == "boom":
        t = tt(1.0); f = 40 + 80 * np.exp(-t * 12)
        return np.tanh(2 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3)) + 0.4 * lp(noise(1.0), 300) * np.exp(-t * 10)
    if name == "ice_hit":
        t = tt(0.5)
        clink = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 18) for f in (2100, 3300, 4700)) * 0.4
        crunch = bp(noise(0.5), 1500, 8000) * np.exp(-t * 20)
        thump = np.sin(2 * np.pi * 90 * t) * np.exp(-t * 18)
        return clink + crunch + thump
    if name == "boing":
        t = tt(0.6); f = 220 + 120 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 4) + 100 * t
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)
    if name == "tick":
        t = tt(0.05); return np.sin(2 * np.pi * 3000 * t) * np.exp(-t * 120) + 0.3 * noise(0.05) * np.exp(-t * 200)
    if name == "click":
        t = tt(0.04); return np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 150)
    if name == "step":
        t = tt(0.08); return lp(noise(0.08), 900) * np.exp(-t * 60) * 2
    if name == "sting":  # "dun-dun-DUN" dramático
        out = np.zeros(int(1.3 * SR))
        for k, (st, f, d) in enumerate([(0, 110, .18), (0.2, 104, .18), (0.42, 98, .85)]):
            t = tt(d); s = sum(np.sign(np.sin(2 * np.pi * f * m * t)) / m for m in (1, 1.5, 2)) * np.exp(-t * (6 if k < 2 else 2.5))
            s = lp(s, 2500); i = int(st * SR); out[i:i + len(s)] += s[:len(out) - i]
        return out
    if name == "stamp" or name == "thud":
        t = tt(0.4)
        return np.sin(2 * np.pi * 70 * t) * np.exp(-t * 14) + lp(noise(0.4), 1200) * np.exp(-t * 30) * 1.2
    if name == "register":
        out = np.zeros(int(1.0 * SR))
        rt = tt(0.2); rat = bp(noise(0.2), 2000, 6000) * (np.sin(2 * np.pi * 30 * rt) > 0) * 0.6
        out[:len(rat)] += rat
        bt = tt(0.8); bell = sum(a * np.sin(2 * np.pi * f * bt) * np.exp(-bt * 4) for f, a in [(2093, 1), (2637, .7), (4186, .3)])
        i = int(0.18 * SR); out[i:i + len(bell)] += bell[:len(out) - i]
        return out
    if name == "heartbeat":
        out = np.zeros(int(1.2 * SR))
        for st in (0, 0.22, 0.75, 0.97):
            t = tt(0.15); s = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 25)
            i = int(st * SR); out[i:i + len(s)] += s
        return out
    if name == "zap":
        t = tt(0.5); x = np.sign(np.sin(2 * np.pi * (120 + 60 * rng.standard_normal(len(t)).cumsum() / 400) * t))
        return bp(x, 300, 4000) * np.exp(-t * 5) * (np.sin(2 * np.pi * 14 * t) > -0.2)
    if name in ("ice_crack", "crack"):
        t = tt(0.35); x = noise(0.35) * (rng.random(len(t)) > 0.97) * 3 + bp(noise(0.35), 2000, 8000) * 0.5
        return x * np.exp(-t * 14)
    if name == "buzzer":
        t = tt(0.35); return lp(np.sign(np.sin(2 * np.pi * 140 * t)) + 0.5 * np.sign(np.sin(2 * np.pi * 147 * t)), 2500) * 0.5 * np.minimum(1, (0.35 - t) / 0.03)
    if name == "rustle":
        d = 0.7; t = tt(d); return bp(noise(d), 1500, 6000) * (0.5 + 0.5 * np.sin(2 * np.pi * 11 * t)) * np.sin(np.pi * t / d)
    if name == "sizzle":
        d = 1.2; t = tt(d); return bp(noise(d), 4000, 9000) * 0.4 * np.sin(np.pi * t / d)
    if name == "snore":
        d = 1.4; t = tt(d); e = np.sin(np.pi * np.clip(t / 0.9, 0, 1)) ** 2
        buzz = np.sign(np.sin(2 * np.pi * 38 * t)) * (0.5 + 0.5 * np.sin(2 * np.pi * 38 * t))
        return lp(buzz + 0.3 * noise(d), 900) * e
    if name == "alert":
        out = np.zeros(int(0.7 * SR))
        for k in range(2):
            t = tt(0.22); s = np.sin(2 * np.pi * (880 if k == 0 else 660) * t) * np.exp(-t * 6)
            i = int(k * 0.25 * SR); out[i:i + len(s)] += s
        return out
    if name == "wahwah":  # trombone triste
        out = np.zeros(int(1.6 * SR))
        for k, (f, d) in enumerate([(392, .3), (370, .3), (349, .3), (330, .7)]):
            t = tt(d); vib = 1 + (0.02 * np.sin(2 * np.pi * 6 * t) if k == 3 else 0)
            s = sum(np.sin(2 * np.pi * f * vib * m * t) / m for m in (1, 2, 3, 4)) * np.minimum(1, t / 0.03) * np.minimum(1, (d - t) / 0.05)
            s = lp(s, 1200 + 800 * np.sin(np.pi * k / 4)); i = int(k * 0.3 * SR); out[i:i + len(s)] += s[:len(out) - i]
        return out
    if name == "confetti":
        d = 0.6; t = tt(d); return bp(noise(d), 1500, 9000) * np.exp(-t * 8) + np.sin(2 * np.pi * 120 * t) * np.exp(-t * 30)
    if name == "fanfare":
        out = np.zeros(int(1.5 * SR))
        for k, (m, st, d) in enumerate([(67, 0, .12), (72, .13, .12), (76, .26, .12), (79, .39, .9)]):
            t = tt(d); f = mtof(m)
            s = sum(np.sin(2 * np.pi * f * h * t) / h for h in (1, 2, 3)) * np.minimum(1, t / 0.01) * np.exp(-t * (2 if k == 3 else 8))
            i = int(st * SR); out[i:i + len(s)] += s[:len(out) - i]
        return out
    raise ValueError(name)

def build_audio(path):
    v = VOICE[:int(DUR * SR)]
    v = np.pad(v, (0, int(DUR * SR) - len(v)))
    act = v[np.abs(v) > 0]
    hop = SR // 20; fr = np.array([np.sqrt(np.mean(v[i:i + hop] ** 2)) for i in range(0, len(v) - hop, hop)])
    vr = np.sqrt(np.mean(fr[fr > np.percentile(fr, 40)] ** 2))   # RMS da voz falando
    vpk = np.max(np.abs(v))
    m = music(DUR)
    mr = np.sqrt(np.mean(m ** 2))
    m *= vr * 10 ** (-14 / 20) / mr                              # música 14 dB abaixo da voz
    fx = np.zeros(len(v))
    for t, name, db in SFX:
        s = make_sfx(name); s = s / (np.max(np.abs(s)) + 1e-9) * vpk * 10 ** ((db - 6) / 20)
        i = int(t * SR); e = min(len(fx), i + len(s)); fx[i:e] += s[:e - i]
    L = v + fx + m[0, :len(v)]; R = v + fx + m[1, :len(v)]
    fo = int(0.2 * SR); L[-fo:] *= np.linspace(1, 0, fo); R[-fo:] *= np.linspace(1, 0, fo)
    st = np.stack([L, R], 1).astype(np.float32)
    st /= max(1.0, np.max(np.abs(st)) / 0.95)
    open(path, "wb").write(st.tobytes())
    print(f"voz RMS {20*np.log10(vr):.1f} dBFS | música {20*np.log10(np.sqrt(np.mean(m**2))):.1f} dBFS | {len(SFX)} efeitos")

# ======================= MAIN =======================
if __name__ == "__main__":
    a = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
    b = float(sys.argv[5]) if len(sys.argv) > 5 else DUR
    frames = list(range(int(a * FPS), min(NF, int(b * FPS))))
    raw = os.path.splitext(OUT)[0] + "_mix.f32"
    build_audio(raw)
    vid = os.path.splitext(OUT)[0] + "_v.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for k, png in enumerate(pool.imap(render, frames, chunksize=4)):
            ff.stdin.write(png)
            if k % 150 == 0: print(f"quadro {k}/{len(frames)}", flush=True)
    ff.stdin.close(); ff.wait()
    # loudnorm em 2 passadas: -14 LUFS, pico -1 dBTP; AAC 48 kHz 192 kbps
    common = ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-ss", str(a), "-t", str(len(frames) / FPS), "-i", raw]
    meas = subprocess.run(["ffmpeg", "-hide_banner", *common, "-af", "loudnorm=I=-14:TP=-1:LRA=4:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    j = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1:LRA=4:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
          f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, *common, "-af", ln + ",aresample=48000", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", OUT], check=True)
    os.remove(vid); os.remove(raw)
    print("OK", OUT)
