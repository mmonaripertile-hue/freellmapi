# Script único: transcrição (words.json) -> cenas SVG da Tia (skill) -> PNG -> ffmpeg + áudio sintetizado
import json, math, random, sys, os, re, subprocess
import numpy as np, scipy.io.wavfile as wf
from multiprocessing import Pool
from PIL import ImageFont
import tiakit as K

FPS = 30
W, H = 1080, 1920
DUR = 77.25 + 0.75
WORDS = json.load(open("words.json"))
FONT = ImageFont.truetype("/root/.fonts/RubikXB.ttf", 65)

# ---------- legenda ----------
FIX = {"pele": "pelve", "dois": "2", "quatro": "4", "três": "3", "15": "15"}
KEY = set("bumbum grande redondo empinado máximo médio mínimo sequência erro 1 glúteos diferentes regiões primeiro maior "
          "volume ponte quadril 2 segundos segundo lateral estabilidade estendida lentamente girar terceiro abaixo 4 pelve "
          "firme 15 3 rodadas semana atenção não queimar controle desafio gradualmente nastácia siga".split())
CAP = []
for i, (w, s, e) in enumerate(WORDS):
    clean = re.sub(r"[^\wÀ-ÿ%]", "", w)
    low = clean.lower()
    low = FIX.get(low, low)
    if low == "um" and i + 1 < len(WORDS) and WORDS[i + 1][0].startswith("movimento"):
        low = "1"
    if low == "glúteos" and s > 20: pass
    txt = low[:1].upper() + low[1:]
    key = low in KEY and not (low == "glúteos" and s > 20) and not (low == "quadril" and s > 30) and not (low == "atenção" and s < 10)
    CAP.append((txt, s, key))

def cap_at(t):
    cur = None
    for c in CAP:
        if c[1] <= t: cur = c
        else: break
    return cur

# ---------- boca: sílabas + envelope da voz ----------
sr_v, vox16 = wf.read("voz16.wav")
vox16 = vox16.astype(np.float32) / 32768
hop = sr_v // FPS
ENV = np.array([np.sqrt(np.mean(vox16[i * hop:(i + 1) * hop] ** 2)) for i in range(len(vox16) // hop + 1)])
ENV = ENV / (np.percentile(ENV[ENV > 0.01], 90) + 1e-6)

def silabas(w):
    return max(1, len(re.findall(r"[aeiouáéíóúâêôãõà]+", w.lower())))

def abertura(t):
    for i, (w, s, e) in enumerate(WORDS):
        if s <= t < e:
            n = silabas(w)
            u = (t - s) / max(0.05, e - s)
            bump = math.sin(math.pi * ((u * n) % 1.0)) ** 0.7
            env = ENV[min(len(ENV) - 1, int(t * FPS))]
            return max(0.0, min(1.0, bump * min(1.0, 0.3 + 0.9 * env)))
        if i + 1 < len(WORDS) and e <= t < WORDS[i + 1][1]:
            return 0.0 if WORDS[i + 1][1] - e < 0.15 else None
    return None

# ---------- easing ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def back_out(x, s=1.7):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def spring(x, w=6.5, z=0.6):
    """resposta de mola: parte com velocidade zero, passa um pouco do ponto e assenta (sem trancos)"""
    if x <= 0: return 0.0
    wd = w * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * x) * (math.cos(wd * x) + z * w / wd * math.sin(wd * x))
def bump(x, a, b):
    """0 -> 1 -> 0 suave entre a e b (derivada zero nas pontas)"""
    if x <= a or x >= b: return 0.0
    return math.sin(math.pi * (x - a) / (b - a)) ** 2
def antic(x, a=0.08, s=None):
    """antecipação (recuo suave) + ida com leve overshoot por mola"""
    return -a * bump(x, 0, 0.32) + spring(x - 0.12)
def blend(p1, p2, k):
    return {kk: p1.get(kk, 0) + (p2.get(kk, p1.get(kk, 0)) - p1.get(kk, 0)) * k for kk in set(p1) | set(p2)}
def pop(t, t0, d=0.22): return back_out((t - t0) / d, 2.2) if t >= t0 else 0.0
def fade(t, t0, t1, fi=0.12, fo=0.18):
    if t < t0 or t > t1: return 0.0
    return clamp((t - t0) / fi) * clamp((t1 - t) / fo)
def rep(t, period, hold=None):
    """repetição contínua 0->1->0: senoide com repouso suave no topo e na base (peso), sem trancos"""
    c = 0.5 - 0.5 * math.cos(2 * math.pi * (t / period))
    return c * c * (3 - 2 * c)
def wordt(prefix, after=0):
    for w, s, e in WORDS:
        if s >= after and w.lower().startswith(prefix): return s
    raise KeyError(prefix)

# ---------- cores ----------
NAVY = "#0A1C54"; ORANGE = "#F07918"; YEL = "#FFC83B"; RED = "#E8263A"; GREEN = "#22AA64"; HL = "#E4830E"

def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")
def tw(txt, size):
    return FONT.getlength(txt) * size / 65.0

def pill(x, y, txt, fill, t, t0, t1=99, size=40, stroke="#FFFFFF", fg="#FFFFFF", rot=0, icon=""):
    a = fade(t, t0, t1)
    if a <= 0: return ""
    sc = pop(t, t0)
    w = tw(txt, size) + 2 * size * 0.6 + (size * 1.1 if icon else 0)
    h = size * 1.55
    ic = ""
    tx = 0
    if icon:
        ic = icon_svg(icon, -w / 2 + size * 0.95, 0, size * 0.42)
        tx = size * 0.5
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot}) scale({sc:.3f})" opacity="{a:.2f}">'
            f'<rect x="{-w/2:.1f}" y="{-h/2+5:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="#000" opacity="0.22"/>'
            f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="5"/>'
            f'{ic}<text x="{tx:.1f}" y="{size*0.36:.1f}" font-family="Rubik XB" font-size="{size}" fill="{fg}" text-anchor="middle">{esc(txt)}</text></g>')

def icon_svg(kind, x, y, r):
    if kind == "check":
        return f'<g transform="translate({x},{y})"><circle r="{r}" fill="#fff"/><path d="M{-r*.5},0 L{-r*.12},{r*.4} L{r*.55},{-r*.45}" stroke="{GREEN}" stroke-width="{r*.32}" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>'
    if kind == "x":
        return f'<g transform="translate({x},{y})"><circle r="{r}" fill="#fff"/><path d="M{-r*.42},{-r*.42} L{r*.42},{r*.42} M{r*.42},{-r*.42} L{-r*.42},{r*.42}" stroke="{RED}" stroke-width="{r*.32}" stroke-linecap="round"/></g>'
    if kind == "warn":
        return f'<g transform="translate({x},{y})"><path d="M0,{-r} L{r*1.05},{r*.8} L{-r*1.05},{r*.8} Z" fill="#fff" stroke-linejoin="round" stroke="#fff" stroke-width="3"/><path d="M0,{-r*.35} L0,{r*.25}" stroke="{RED}" stroke-width="{r*.25}" stroke-linecap="round"/><circle cy="{r*.58}" r="{r*.13}" fill="{RED}"/></g>'
    if kind == "lock":
        return f'<g transform="translate({x},{y})"><path d="M{-r*.5},{-r*.1} L{-r*.5},{-r*.5} A{r*.5},{r*.5} 0 0 1 {r*.5},{-r*.5} L{r*.5},{-r*.1}" fill="none" stroke="#fff" stroke-width="{r*.25}"/><rect x="{-r*.8}" y="{-r*.15}" width="{r*1.6}" height="{r*1.15}" rx="{r*.2}" fill="#fff"/></g>'
    if kind == "up":
        return f'<g transform="translate({x},{y})"><path d="M0,{-r} L{r*.8},0 L{r*.3},0 L{r*.3},{r} L{-r*.3},{r} L{-r*.3},0 L{-r*.8},0 Z" fill="#fff"/></g>'
    if kind == "eye":
        return f'<g transform="translate({x},{y})"><path d="M{-r},0 Q0,{-r*1.1} {r},0 Q0,{r*1.1} {-r},0 Z" fill="#fff"/><circle r="{r*.4}" fill="{NAVY}"/></g>'
    return ""

def numero_badge(x, y, n, color, t, t0, t1=99):
    a = fade(t, t0, t1)
    if a <= 0: return ""
    sc = pop(t, t0, 0.3)
    return (f'<g transform="translate({x},{y}) scale({sc:.3f}) rotate({-8*(1-clamp((t-t0)/0.4)):.1f})" opacity="{a:.2f}">'
            f'<circle r="58" fill="{color}" stroke="#fff" stroke-width="7"/>'
            f'<text y="26" font-family="Rubik XB" font-size="76" fill="#fff" text-anchor="middle">{n}</text></g>')

def big_word(x, y, txt, t, t0, t1, size=150, fill=YEL, rot=-6):
    a = fade(t, t0, t1, 0.05, 0.2)
    if a <= 0: return ""
    k = clamp((t - t0) / 0.28)
    sc = 1.0 + 1.4 * (1 - back_out(k, 2.5)) if k < 1 else 1.0
    wob = 1.5 * math.sin((t - t0) * 9) * (1 - clamp((t - t0) / 1.2))
    return (f'<g transform="translate({x},{y}) rotate({rot+wob:.2f}) scale({sc:.3f})" opacity="{a:.2f}">'
            f'<text y="{size*0.35+8}" font-family="Rubik XB" font-size="{size}" fill="{NAVY}" text-anchor="middle" stroke="{NAVY}" stroke-width="26" stroke-linejoin="round">{esc(txt)}</text>'
            f'<text y="{size*0.35}" font-family="Rubik XB" font-size="{size}" fill="{NAVY}" text-anchor="middle" stroke="{NAVY}" stroke-width="14" stroke-linejoin="round">{esc(txt)}</text>'
            f'<text y="{size*0.35}" font-family="Rubik XB" font-size="{size}" fill="{fill}" text-anchor="middle">{esc(txt)}</text></g>')

def titulo(txt, t, t0, t1):
    a = fade(t, t0, t1, 0.1, 0.1)
    if a <= 0: return ""
    w = tw(txt, 40) + 64
    sc = pop(t, t0, 0.2)
    return (f'<g transform="translate(540,172) scale({sc:.3f})" opacity="{a:.2f}"><rect x="{-w/2}" y="-32" width="{w}" height="64" rx="32" fill="#fff" stroke="#111" stroke-width="3"/>'
            f'<text y="14" font-family="Rubik XB" font-size="40" fill="#111" text-anchor="middle">{esc(txt)}</text></g>')

def numero_fundo(n, t, t0):
    sc = 0.9 + 0.1 * ease_out((t - t0) / 0.4)
    return (f'<g transform="translate(540,560) scale({sc:.3f})" opacity="0.18"><text y="200" font-family="Rubik XB" font-size="620" fill="#fff" text-anchor="middle">{n}</text></g>')

def callout_line(x1, y1, x2, y2, t, t0, color="#fff"):
    k = ease_out((t - t0) / 0.25)
    if k <= 0: return ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x1+(x2-x1)*k:.1f}" y2="{y1+(y2-y1)*k:.1f}" stroke="{color}" stroke-width="5" stroke-linecap="round"/>'
            f'<circle cx="{x2}" cy="{y2}" r="{10*k:.1f}" fill="{color}" stroke="{NAVY}" stroke-width="3"/>')

def sparkles(cx, cy, t, t0, n=6, rad=160, color=YEL):
    if t < t0 or t > t0 + 1.2: return ""
    u = (t - t0) / 1.2
    s = ""
    for i in range(n):
        a = i * 2 * math.pi / n + 0.4
        r = rad * ease_out(u)
        sz = 22 * math.sin(math.pi * u)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        s += f'<path transform="translate({x:.1f},{y:.1f}) rotate({u*90:.1f})" d="M0,{-sz} Q{sz*.15},{-sz*.15} {sz},0 Q{sz*.15},{sz*.15} 0,{sz} Q{-sz*.15},{sz*.15} {-sz},0 Q{-sz*.15},{-sz*.15} 0,{-sz} Z" fill="{color}"/>'
    return s

def impact_lines(cx, cy, t, t0, color="#fff"):
    if t < t0 or t > t0 + 0.35: return ""
    u = (t - t0) / 0.35
    s = ""
    for i in range(10):
        a = i * 2 * math.pi / 10
        r1, r2 = 150 + 90 * u, 190 + 130 * u
        s += f'<line x1="{cx+r1*math.cos(a):.1f}" y1="{cy+r1*math.sin(a):.1f}" x2="{cx+r2*math.cos(a):.1f}" y2="{cy+r2*math.sin(a):.1f}" stroke="{color}" stroke-width="{10*(1-u)+1:.1f}" stroke-linecap="round"/>'
    return s

def flame(x, y, s, t):
    f = 1 + 0.08 * math.sin(t * 25) + 0.05 * math.sin(t * 41)
    return (f'<g transform="translate({x},{y}) scale({s:.2f},{s*f:.2f})">'
            f'<path d="M0,0 C-40,-10 -50,-60 -20,-100 C-18,-70 0,-70 -4,-120 C30,-90 50,-50 40,-20 C36,-6 20,0 0,0 Z" fill="#FF7A1A" stroke="#C2410C" stroke-width="5"/>'
            f'<path d="M0,-8 C-20,-14 -22,-40 -6,-60 C-4,-44 10,-44 8,-70 C26,-48 28,-24 18,-12 C12,-6 6,-6 0,-8 Z" fill="{YEL}"/></g>')

def stamp(x, y, txt, t, t0, color=RED, rot=-12):
    if t < t0: return ""
    k = clamp((t - t0) / 0.18)
    sc = 2.4 - 1.4 * ease_out(k) + 0.06 * math.sin(clamp((t - t0 - 0.18) / 0.3) * math.pi)
    w = tw(txt, 110) + 80
    return (f'<g transform="translate({x},{y}) rotate({rot}) scale({sc:.3f})" opacity="{min(1,k*1.5):.2f}">'
            f'<rect x="{-w/2}" y="-80" width="{w}" height="160" rx="22" fill="none" stroke="{color}" stroke-width="16"/>'
            f'<text y="40" font-family="Rubik XB" font-size="110" fill="{color}" text-anchor="middle">{esc(txt)}</text></g>')

def big_x(cx, cy, r, t, t0):
    if t < t0: return ""
    k1 = ease_out((t - t0) / 0.15); k2 = ease_out((t - t0 - 0.12) / 0.15)
    s = f'<line x1="{cx-r}" y1="{cy-r}" x2="{cx-r+2*r*k1:.1f}" y2="{cy-r+2*r*k1:.1f}" stroke="{RED}" stroke-width="44" stroke-linecap="round"/>'
    if k2 > 0: s += f'<line x1="{cx+r}" y1="{cy-r}" x2="{cx+r-2*r*k2:.1f}" y2="{cy-r+2*r*k2:.1f}" stroke="{RED}" stroke-width="44" stroke-linecap="round"/>'
    return f'<g opacity="0.92">{s}</g>'

# ---------- músculos (vista de costas, coords da skill) ----------
def estrias(cx, cy, rx, ry, n=4):
    s = ""
    for i in range(n):
        yy = cy - ry * 0.55 + i * ry * 1.1 / (n - 1)
        s += f'<path d="M{cx-rx*0.6:.1f},{yy:.1f} Q{cx:.1f},{yy+ry*0.18:.1f} {cx+rx*0.6:.1f},{yy:.1f}" stroke="#fff" stroke-width="2.4" fill="none" opacity="0.55"/>'
    return s

def musculos_costas(on_max, on_med, on_min, med_alpha=1.0, pulse=0.0):
    """on_* 0..1 = quanto cada músculo está destacado (cor) x apagado (cinza)"""
    def cor(k, c): return c if k > 0.5 else "#B9C3D6"
    out = ""
    # mínimo (por baixo do médio)
    for sg in (-1, 1):
        cx = 200 + sg * 74; cy = 478
        out += (f'<g opacity="{0.35+0.65*on_min:.2f}"><ellipse cx="{cx}" cy="{cy}" rx="{30+3*pulse*on_min}" ry="22" fill="{cor(on_min,"#C0392B")}" stroke="#fff" stroke-width="4"/>{estrias(cx,cy,30,22,3)}</g>')
    # médio
    for sg in (-1, 1):
        cx = 200 + sg * 80; cy = 474
        d = f"M{cx-sg*34},{cy+28} Q{cx-sg*40},{cy-34} {cx+sg*6},{cy-40} Q{cx+sg*46},{cy-20} {cx+sg*44},{cy+22} Q{cx},{cy+46} {cx-sg*34},{cy+28} Z"
        out += (f'<g opacity="{med_alpha*(0.35+0.65*on_med):.2f}" transform="translate({cx},{cy}) scale({1+0.05*pulse*on_med:.3f}) translate({-cx},{-cy})"><path d="{d}" fill="{cor(on_med,"#E8263A")}" stroke="#fff" stroke-width="4"/>{estrias(cx,cy,36,30,3)}</g>')
    # máximo
    for sg in (-1, 1):
        cx = 200 + sg * 46; cy = 540
        out += (f'<g opacity="{0.45+0.55*on_max:.2f}" transform="translate({cx},{cy}) scale({1+0.05*pulse*on_max:.3f}) translate({-cx},{-cy})"><ellipse cx="{cx}" cy="{cy}" rx="52" ry="58" fill="{cor(on_max,"#E8263A")}" stroke="#fff" stroke-width="4.5"/>{estrias(cx,cy,52,58,5)}</g>')
    return out

def card_costas(t, t0, t1, on, med_alpha=1.0, label=None):
    """cartão branco com close no quadril (Tia de costas, da skill) e músculos por cima"""
    k = back_out((t - t0) / 0.32, 1.6)
    out_k = clamp((t1 - t) / 0.12)
    sc = max(0.01, k) * (0.97 + 0.03 * out_k)
    breath = 1 + 0.006 * math.sin(t * 2 * math.pi / 3.4)
    pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 2)
    inner = (f'<g transform="translate(380,330) scale({3.1*breath:.3f}) translate(-200,-515)">'
             f'{K.tia("costas")}{musculos_costas(*on, med_alpha=med_alpha, pulse=pulse)}</g>')
    return (f'<g transform="translate(540,800) rotate({-2+2*clamp((t-t0)/0.4):.2f}) scale({sc:.3f}) translate(-380,-380)">'
            f'<rect x="8" y="16" width="760" height="760" rx="44" fill="#000" opacity="0.25"/>'
            f'<clipPath id="cc"><rect width="760" height="760" rx="44"/></clipPath>'
            f'<g clip-path="url(#cc)"><rect width="760" height="760" fill="#F3E9DD"/>{inner}'
            f'<rect width="760" height="40" fill="{NAVY}"/></g>'
            f'<rect width="760" height="760" rx="44" fill="none" stroke="#fff" stroke-width="12"/></g>')

# ---------- cena ----------
SOLE = 1290
def place(g, cx, sole, s, flip=False):
    if flip:
        return f'<g transform="translate({cx+200*s:.1f},{sole-860*s:.1f}) scale({-s},{s})">{g}</g>'
    return f'<g transform="translate({cx-200*s:.1f},{sole-860*s:.1f}) scale({s})">{g}</g>'

def vida(t, amp=1.0):
    """respiração e peso: retorna (escala_y, balanço)"""
    return 1 + 0.005 * amp * math.sin(t * 2 * math.pi / 3.6), 0.18 * amp * math.sin(t * 2 * math.pi / 6.0)

def tia_em_pe(g, t, cx=540, sole=SOLE, s=1.32, extra=""):
    by, sw = vida(t)
    return f'<g transform="translate({cx},{sole}) rotate({sw:.2f}) scale(1,{by:.4f}) translate({-cx},{-sole})">{place(g, cx, sole, s)}{extra}</g>'

def tapete(y, x0=110, x1=970):
    return (f'<rect x="{x0}" y="{y-6}" width="{x1-x0}" height="30" rx="15" fill="#2B2A7A"/>'
            f'<rect x="{x0}" y="{y-6}" width="{x1-x0}" height="10" rx="5" fill="#4A4AB0"/>')

P_HIP = dict(ombro_e=38, cotovelo_e=-95, ombro_d=38, cotovelo_d=-95, perna_e=3, perna_d=3)   # mãos na cintura (repouso)
def gesto(t, t0, alvo, dur=1.0, t_volta=None):
    """sai do repouso e vai ao gesto com mola; volta suave se t_volta"""
    k = spring((t - t0) / dur)
    if t_volta is not None: k *= 1 - ease_io((t - t_volta) / 0.5)
    return blend(P_HIP, dict(P_HIP, **alvo), k)

SCENES = []
def scene(t0, t1):
    def deco(f):
        SCENES.append((t0, t1, f)); return f
    return deco

T = {k: wordt(k) for k in ["grande", "redondo", "empinado", "máximo", "médio", "mínimo", "preste", "sequência", "erro",
                            "apenas", "movimento", "para", "diferentes", "primeiro", "maior", "volume", "faça", "deitada",
                            "levante", "contraia", "dois", "segundo", "lateral", "estabilidade", "deite", "estendida",
                            "lentamente", "sem", "terceiro"]}
T["médio2"] = wordt("médio", 30); T["mínimo2"] = wordt("mínimo", 43); T["abaixo"] = wordt("abaixo")
T["estabilização"] = wordt("estabilização"); T["quatro"] = wordt("quatro"); T["abra"] = wordt("abra")
T["pelve"] = wordt("pele"); T["15"] = wordt("15"); T["rodadas"] = wordt("rodadas"); T["vezes"] = wordt("vezes")
T["semana"] = wordt("semana"); T["não"] = wordt("não"); T["queimar"] = wordt("queimar"); T["funcionar"] = wordt("funcionar")
T["importante"] = wordt("importante"); T["controle"] = wordt("controle"); T["desafio"] = wordt("desafio")
T["gradualmente"] = wordt("gradualmente"); T["você_cta"] = wordt("você", 68); T["nastácia"] = wordt("nastácia")
T["me"] = wordt("me", 72); T["siga"] = wordt("siga"); T["academia"] = wordt("academia"); T["aparelho"] = wordt("aparelho")
T["máximo2"] = wordt("máximo", 19); T["mínimo3"] = wordt("mínimo", 44); T["médio3"] = wordt("médio", 46)
T["girar"] = wordt("girar"); T["atenção2"] = wordt("atenção", 59); T["ponte"] = wordt("ponte")

CUTS = [0, 2.90, 6.15, 8.95, 13.45, 18.25, 20.65, 23.55, 31.65, 34.05, 37.70, 43.20, 45.55, 49.95, 54.55, 59.95, 64.10, 68.95, DUR]

# 1 · Gancho: começa no close do glúteo, abre o plano; GRANDE (cresce), REDONDO (contorno), EMPINADO (pulinho + seta)
@scene(CUTS[0], CUTS[1])
def s1(t, l):
    h = (t - T["empinado"]) / 0.85
    bend = 0.55 * bump(h, -0.05, 0.3) + 0.6 * bump(h, 0.62, 1.0)
    dy = -60 * math.sin(math.pi * clamp((h - 0.22) / 0.42)) if 0.22 < h < 0.64 else 0.0
    swing = bump(h, 0.0, 0.8)
    pose = dict(tronco=10 * bend, coxa_f=28 * bend, joelho_f=-48 * bend, coxa_t=26 * bend, joelho_t=-46 * bend,
                ombro_f=-38 * swing, cotovelo_f=10 + 12 * swing, ombro_t=-34 * swing, cotovelo_t=10 + 12 * swing)
    cres = 1 + 0.22 * spring((t - T["grande"]) / 0.6) + 0.035 * math.sin(t * 2 * math.pi / 1.2) * (t < T["grande"])
    g = K.tia("lado", pose, "falando", K_ab(t), over=lambda p: K.gluteo_lado(p, 1, cres))
    CX = 420; S = 1.32
    gx, gy = CX + (162 - 200) * S, SOLE + (514 - 860) * S
    world = sombra(CX, SOLE, 1 - abs(dy) / 200) + f'<g transform="translate(0,{dy:.1f})">{tia_em_pe(g, t, cx=CX)}</g>'
    # contorno "redondo" desenhado em volta do glúteo
    if t >= T["redondo"]:
        r = 72 * cres * S * 0.92; L = 2 * math.pi * r; k = ease_io((t - T["redondo"]) / 0.45)
        world += (f'<circle cx="{gx:.1f}" cy="{gy+dy:.1f}" r="{r:.1f}" fill="none" stroke="{YEL}" stroke-width="9" stroke-linecap="round" '
                  f'stroke-dasharray="{L:.1f} {L:.1f}" stroke-dashoffset="{L*(1-k):.1f}" transform="rotate(-90 {gx:.1f} {gy+dy:.1f})"/>')
    # seta curva "empinado"
    if t >= T["empinado"]:
        k = ease_io((t - T["empinado"]) / 0.4); L = 260
        world += (f'<path d="M{gx-20:.0f},{gy+150:.0f} Q{gx-150:.0f},{gy+40:.0f} {gx-70:.0f},{gy-110:.0f}" fill="none" stroke="{ORANGE}" stroke-width="14" stroke-linecap="round" '
                  f'stroke-dasharray="{L} {L}" stroke-dashoffset="{L*(1-k):.1f}"/>')
        if k > 0.95:
            world += f'<path d="M{gx-70},{gy-140} L{gx-38},{gy-92} L{gx-96},{gy-96} Z" fill="{ORANGE}" stroke="{ORANGE}" stroke-width="6" stroke-linejoin="round"/>'
    # câmera: close no glúteo no 1º quadro, abre suave
    kz = ease_io((t - 0.25) / 1.5)
    z = 1.75 + (1.0 - 1.75) * kz
    fx = gx + (540 - gx) * kz; fy = gy + (870 - gy) * kz
    sx, sy = 540 + z * (gx - fx), 960 + z * (gy - fy)
    hud = (pill(790, 560, "BUMBUM NA NUCA?", NAVY, t, -0.3, T["grande"], size=40, rot=4) +
           pill(sx + 250 - 60 * kz, sy - 170 + 40 * kz, "GLÚTEOS", RED, t, -0.3, T["grande"] - 0.05, size=44, rot=4) +
           big_word(790, 470, "GRANDE", t, T["grande"], 99, 108, YEL, -7) +
           big_word(800, 620, "REDONDO", t, T["redondo"], 99, 94, "#fff", 5) +
           big_word(790, 770, "EMPINADO", t, T["empinado"], 99, 90, ORANGE, -4) +
           impact_lines(790, 470, t, T["grande"]))
    return world, hud, (z, fx, fy)

def K_ab(t): return abertura(t)
def sombra(cx, y, k=1.0, rx=190):
    return f'<ellipse cx="{cx}" cy="{y}" rx="{rx*k:.1f}" ry="{18*k:.1f}" fill="#000" opacity="{0.22*k:.2f}"/>'

# 2 · Os três glúteos: cartão de costas
@scene(CUTS[1], CUTS[2])
def s2(t, l):
    on = (clamp((t - T["máximo"]) * 8) if t < T["médio"] else 0.0,
          clamp((t - T["médio"]) * 8) if t < T["mínimo"] else 0.0,
          clamp((t - T["mínimo"]) * 8))
    if t >= T["mínimo"] + 0.6: on = (1, 1, 1)
    hud = (card_costas(t, CUTS[1], CUTS[2], on, med_alpha=1 - 0.6 * clamp((t - T["mínimo"]) * 4) * (t < T["mínimo"] + 0.6)) +
           pill(250, 330, "MÁXIMO", RED, t, T["máximo"], size=44, rot=-4) +
           pill(830, 330, "MÉDIO", ORANGE, t, T["médio"], size=44, rot=4) +
           pill(540, 1250, "MÍNIMO", "#8E44AD", t, T["mínimo"], size=44, rot=-2) +
           titulo("Os 3 glúteos", t, CUTS[1] + 0.15, CUTS[2]))
    return "", hud, (1, 540, 960)

# 3 · "Então, preste atenção nesta sequência" — frente, mãos na cintura, chega perto
@scene(CUTS[2], CUTS[3])
def s3(t, l):
    lean = antic((t - T["preste"]) / 0.6, 0.08, 1.4)
    g = K.tia("frente", P_HIP, "falando", K_ab(t))
    world = sombra(540, SOLE) + tia_em_pe(g, t)
    hud = (pill(540, 1150, "PRESTA ATENÇÃO", RED, t, T["preste"], size=50, icon="eye", rot=-3) +
           pill(540, 1255, "NESTA SEQUÊNCIA", NAVY, t, T["sequência"], size=42, rot=2) +
           f'<g transform="translate(860,620)">{sparkles(0,0,t,T["sequência"],6,110)}</g>')
    z = 1.0 + 0.55 * lean
    return world, hud, (z, 540, 640)

# 4 · O erro: só agachamento (loop) + contador
SQ_P = 1.25
@scene(CUTS[3], CUTS[4])
def s4(t, l):
    k = rep(t - CUTS[3] + 0.3, SQ_P)
    karm = rep(t - CUTS[3] + 0.3 + 0.06, SQ_P)   # braço acompanha com leve atraso (contrapeso)
    pose = dict(tronco=42 * k, coxa_f=96 * k, joelho_f=-110 * k, coxa_t=94 * k, joelho_t=-108 * k,
                ombro_f=92 * karm, cotovelo_f=10 * (1 - karm), ombro_t=86 * karm, cotovelo_t=10 * (1 - karm))
    g = K.tia("lado", pose, "falando", K_ab(t), over=lambda p: K.gluteo_lado(p, 1, 1 + 0.08 * k))
    world = sombra(540, SOLE) + place(g, 520, SOLE, 1.32)
    n = int((t - CUTS[3] + 0.3 + SQ_P / 2) / SQ_P)
    shake = 0
    hud = (pill(270, 560, "O ERRO", RED, t, T["erro"], size=50, icon="warn", rot=-5) +
           pill(540, 255, "SÓ 1 MOVIMENTO", RED, t, T["apenas"], size=42, icon="x", rot=2) +
           titulo("Só agachamento?", t, CUTS[3] + 0.1, CUTS[4]) +
           contador(n, t, CUTS[3] + 0.2, "AGACHAMENTOS"))
    return world, hud, (1.0, 540, 960)

def contador(n, t, t0, lab, X=905, Y=1170):
    a = fade(t, t0, 999)
    if a <= 0: return ""
    sc = pop(t, t0)
    return (f'<g transform="translate({X},{Y}) scale({sc:.3f})" opacity="{a:.2f}">'
            f'<text y="20" font-family="Rubik XB" font-size="120" fill="{NAVY}" text-anchor="middle" stroke="{NAVY}" stroke-width="16" stroke-linejoin="round">{n}</text>'
            f'<text y="20" font-family="Rubik XB" font-size="120" fill="{YEL}" text-anchor="middle">{n}</text>'
            f'<text y="70" font-family="Rubik XB" font-size="26" fill="#fff" text-anchor="middle">{lab}</text></g>')

# 5 · Diferentes regiões — frente falando, 3 pontos
@scene(CUTS[4], CUTS[5])
def s5(t, l):
    g = K.tia("frente", gesto(t, T["diferentes"] - 0.5, dict(ombro_d=132, cotovelo_d=28)), "falando", K_ab(t))
    world = sombra(540, SOLE) + tia_em_pe(g, t)
    hud = (pill(540, 172, "DIFERENTES REGIÕES", GREEN, t, T["diferentes"], size=44, icon="check", rot=-2) +
           pill(190, 560, "MÁXIMO", RED, t, T["diferentes"] + 0.25, size=34, rot=-6) +
           pill(890, 500, "MÉDIO", ORANGE, t, T["diferentes"] + 0.45, size=34, rot=4) +
           pill(890, 640, "MÍNIMO", "#8E44AD", t, T["diferentes"] + 0.65, size=34, rot=6))
    z = 1.0 + 0.06 * ease_io((t - CUTS[4]) / 4)
    return world, hud, (z, 540, 870)

# 6/9/12 · cartões numerados
def cartao_num(n, t0, t1, on, nome, cor, tw0):
    def f(t, l):
        hud = (numero_badge(170, 330, n, cor, t, t0 + 0.05) + pill(560, 330, nome, cor, t, tw0, size=48) +
               card_costas(t, t0, t1, on))
        return "", hud, (1, 540, 960)
    return f
SCENES.append((CUTS[5], CUTS[6], cartao_num(1, CUTS[5], CUTS[6], (1, 0, 0), "GLÚTEO MÁXIMO", RED, T["máximo2"])))

# 7 · Maior músculo, volume — de lado, músculo inflando
@scene(CUTS[6], CUTS[7])
def s7(t, l):
    pump = sum(bump(t, T["volume"] + i * 0.28, T["volume"] + i * 0.28 + 0.34) for i in range(3))
    a = clamp((t - T["maior"]) * 5)
    g = K.tia("lado", dict(cotovelo_f=12, cotovelo_t=12), "falando", K_ab(t), over=lambda p: K.gluteo_lado(p, a, 1.05 + 0.15 * pump + 0.12 * spring((t - T["volume"]) / 0.8)))
    s = 1.32
    gx, gy = 540 + (162 - 200) * s, SOLE + (514 - 860) * s
    z = 1.0 + 0.5 * ease_io((t - T["maior"]) / 0.5); fx, fy = 600, 1000
    sx, sy = 540 + z * (gx - fx), 960 + z * (gy - fy)
    world = sombra(540, SOLE) + tia_em_pe(g, t)
    hud = (pill(250, 330, "MAIOR MÚSCULO", RED, t, T["maior"], size=38, rot=-3) + callout_line(250, 370, sx - 20, sy - 60, t, T["maior"] + 0.1) +
           big_word(850, 640, "VOLUME", t, T["volume"], 99, 96, YEL, 6) + impact_lines(850, 640, t, T["volume"]))
    return world, hud, (z, fx, fy)

# 8 · Ponte de glúteos
@scene(CUTS[7], CUTS[8])
def s8(t, l):
    t_up = T["levante"]
    down = T["segundo"] - 0.45
    lift = antic((t - t_up) / 0.9, 0.06) * (1 - ease_io((t - down) / 0.6))
    breath = 0.012 * math.sin(t * 2 * math.pi / 3.4) * (1 - clamp(lift))
    sq = bump(t, T["contraia"] - 0.1, down + 0.2) ** 0.5
    g = K.ponte(lift + breath, K_ab(t), over=lambda p: K.gluteo_lado(p, clamp((t - CUTS[7]) * 3), 1 + 0.18 * sq))
    s = 1.2; floor = 1180
    world = tapete(floor + 4) + f'<g transform="translate({540-165*s:.1f},{floor-860*s-14-22*clamp(lift):.1f}) scale({s})">{g}</g>'
    glx, gly = 540 + (205 - 165) * s, floor - 150 * s - 100 * clamp(lift)
    hud = (titulo("Ponte de glúteos", t, T["faça"], CUTS[8]) + numero_fundo(1, t, CUTS[7]) +
           pill(540, 330, "DEITADA", NAVY, t, T["deitada"], T["levante"], size=40) +
           pill(540, 330, "SOBE O QUADRIL", GREEN, t, T["levante"], CUTS[8], size=44, icon="up", rot=-2) +
           relogio(860, 520, t, T["contraia"] + 0.3, 2.0) +
           big_word(560, 470, "2 SEG", t, T["dois"], CUTS[8], 110, YEL, -5))
    z = 1.0 + 0.25 * ease_io((t - T["contraia"]) / 0.4) * (t < T["segundo"] - 0.2)
    return world, hud, (z, 560, 1000)

def glow(x, y, t, t0, t1):
    a = fade(t, t0, t1, 0.15, 0.2)
    if a <= 0: return ""
    r = 120 + 15 * math.sin(t * 14)
    return (f'<g opacity="{a*0.75:.2f}"><circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" fill="{RED}" opacity="0.35"/>'
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r*0.6:.0f}" fill="{RED}" opacity="0.45"/></g>')

def relogio(x, y, t, t0, d):
    if t < t0 - 0.1 or t > t0 + d + 0.6: return ""
    u = clamp((t - t0) / d); sc = pop(t, t0 - 0.1)
    a = 2 * math.pi * u
    big = 1 if u > 0.5 else 0
    ex, ey = 70 * math.sin(a), -70 * math.cos(a)
    arc = f'<path d="M0,-70 A70,70 0 {big} 1 {ex:.1f},{ey:.1f}" stroke="{YEL}" stroke-width="16" fill="none" stroke-linecap="round"/>' if u > 0.01 else ""
    return (f'<g transform="translate({x},{y}) scale({sc:.3f})"><circle r="88" fill="{NAVY}" stroke="#fff" stroke-width="7"/>{arc}'
            f'<text y="24" font-family="Rubik XB" font-size="66" fill="#fff" text-anchor="middle">{max(1,math.ceil(u*2-0.01))}s</text></g>')

SCENES.append((CUTS[8], CUTS[9], cartao_num(2, CUTS[8], CUTS[9], (0, 1, 0), "GLÚTEO MÉDIO", ORANGE, T["médio2"])))

# 10 · Médio na lateral + estabilidade (balança e firma)
@scene(CUTS[9], CUTS[10])
def s10(t, l):
    g = K.tia("frente", gesto(t, T["estabilidade"] - 0.35, dict(ombro_e=62, cotovelo_e=22, ombro_d=62, cotovelo_d=22), 0.9, T["estabilidade"] + 1.9), "falando", K_ab(t))
    s = 1.32
    m = ""
    a = clamp((t - T["lateral"]) * 5)
    if a > 0:
        for sg in (-1, 1):
            cx = 200 + sg * 108; cy = 470
            d = f"M{cx-sg*20},{cy+40} Q{cx-sg*26},{cy-30} {cx+sg*6},{cy-36} Q{cx+sg*34},{cy-16} {cx+sg*30},{cy+26} Q{cx},{cy+50} {cx-sg*20},{cy+40} Z"
            m += f'<path d="{d}" fill="{RED}" stroke="#fff" stroke-width="4" opacity="{a*0.92:.2f}"/>{estrias(cx,cy,24,30,3)}'
        m = f'<g transform="translate({540-200*s},{SOLE-860*s}) scale({s})">{m}</g>'
    wob_t = t - T["estabilidade"]
    wob = 7 * math.sin(wob_t * 11) * math.exp(-wob_t * 2.2) if wob_t > 0 else 0
    world = sombra(540, SOLE) + f'<g transform="rotate({wob:.2f} 540 {SOLE})">{tia_em_pe(g, t, extra=m)}</g>'
    hud = (pill(540, 1250, "LATERAL DO QUADRIL", ORANGE, t, T["lateral"], T["estabilidade"] + 0.45, size=40, rot=-3) +
           pill(540, 1250, "ESTABILIDADE", GREEN, t, T["estabilidade"] + 0.5, size=46, icon="check", rot=2) +
           sparkles(540, 1250, t, T["estabilidade"] + 0.5, 8, 260))
    z = 1.0 + 0.2 * ease_io((t - T["lateral"]) / 0.4) - 0.2 * ease_io((t - T["estabilidade"]) / 0.4)
    return world, hud, (z, 540, 1000)

# 11 · Elevação lateral deitada (repetições lentas)
@scene(CUTS[10], CUTS[11])
def s11(t, l):
    st = T["estendida"] - 0.2
    k = rep(t - st, 2.0) if t > st else 0.0
    g = K.lateral(k, K_ab(t), over=lambda p: K.medio_frente(1, 1))
    s = 1.18; floor = 1180
    world = tapete(floor + 4) + f'<g transform="translate({540-180*s:.1f},{floor-860*s:.1f}) scale({s})">{g}</g>'
    hud = (titulo("Elevação lateral", t, CUTS[10] + 0.1, CUTS[11]) + numero_fundo(2, t, CUTS[10]) +
           pill(540, 330, "PERNA ESTENDIDA", NAVY, t, T["estendida"], T["lentamente"], size=42) +
           pill(540, 330, "DEVAGAR", ORANGE, t, T["lentamente"], T["sem"], size=46) +
           pill(540, 330, "SEM GIRAR O CORPO", RED, t, T["sem"], CUTS[11], size=42, icon="x", rot=-2) +
           contador(int(max(0, t - st + 1.0) / 2.0), t, st, "REPETIÇÕES", 880, 560))
    return world, hud, (1.0, 540, 960)

SCENES.append((CUTS[11], CUTS[12], cartao_num(3, CUTS[11], CUTS[12], (0, 0, 1), "GLÚTEO MÍNIMO", "#8E44AD", T["mínimo3"])))

# 13 · Mínimo fica abaixo do médio: o médio fica transparente e revela o mínimo
@scene(CUTS[12], CUTS[13])
def s13(t, l):
    mal = 1 - 0.8 * ease_io((t - T["abaixo"]) / 0.5)
    hud = (card_costas(t, CUTS[12], CUTS[13], (0, 1 if t < T["abaixo"] else 0.2, 1), med_alpha=mal) +
           pill(540, 330, "ABAIXO DO MÉDIO", "#8E44AD", t, T["abaixo"], size=44, rot=-2) +
           pill(540, 1250, "ESTABILIZA O QUADRIL", GREEN, t, T["estabilização"], size=38, icon="check", rot=2))
    return "", hud, (1, 540, 960)

# 14 · Hidrante em 4 apoios
@scene(CUTS[13], CUTS[14])
def s14(t, l):
    st = T["abra"] - 0.15
    k = rep(t - st, 1.5) if t > st else 0.0
    g = K.quatro(k, K_ab(t), over=lambda p: K.gluteo_lado(p, 1, 1 + 0.1 * k))
    s = 1.35; floor = 1180
    world = tapete(floor + 4) + f'<g transform="translate({540-250*s:.1f},{floor-860*s:.1f}) scale({s})">{g}</g>'
    hud = (titulo("Hidrante", t, CUTS[13] + 0.1, CUTS[14]) + numero_fundo(3, t, CUTS[13]) +
           pill(540, 330, "4 APOIOS", NAVY, t, T["quatro"], T["abra"], size=44) +
           pill(540, 330, "JOELHO PARA O LADO", ORANGE, t, T["abra"], T["pelve"], size=40, rot=-2) +
           pill(540, 330, "PELVE FIRME", GREEN, t, T["pelve"], CUTS[14], size=46, icon="lock", rot=2) +
           contador(int(max(0, t - st + 0.75) / 1.5), t, st, "REPETIÇÕES", 190, 620))
    z = 1 + 0.2 * ease_io((t - T["pelve"]) / 0.4)
    return world, hud, (z, 540, 1000)

# 15 · 15 reps, 3 rodadas, 3x por semana
@scene(CUTS[14], CUTS[15])
def s15(t, l):
    g = K.tia("frente", gesto(t, T["15"] - 0.55, dict(ombro_d=112, cotovelo_d=12)), "falando", K_ab(t))
    world = sombra(340, SOLE) + tia_em_pe(g, t, cx=340)
    n15 = int(15 * ease_out((t - T["15"]) / 0.9)) if t > T["15"] else 0
    hud = (big_word(790, 430, f"{n15} REPS", t, T["15"], 99, 92, YEL, -5) +
           big_word(790, 610, "3 RODADAS", t, T["rodadas"] - 0.15, 99, 74, "#fff", 4) +
           big_word(790, 790, "3x/SEMANA", t, T["vezes"] - 0.2, 99, 74, ORANGE, -3) +
           impact_lines(790, 430, t, T["15"]))
    return world, hud, (1.0 + 0.04 * math.sin(t), 540, 960)

# 16 · Não precisa queimar — fogo no bumbum + carimbo MITO
@scene(CUTS[15], CUTS[16])
def s16(t, l):
    expr = "falando"
    g = K.tia("lado", dict(cotovelo_f=12, cotovelo_t=12), expr, K_ab(t))
    s = 1.32
    fx, fy = 540 + (150 - 200) * s, SOLE + (520 - 860) * s
    fire = ""
    if T["queimar"] - 0.1 < t < T["queimar"] + 0.65:
        k = ease_out((t - T["queimar"] + 0.1) / 0.25)
        fire = flame(fx - 30, fy + 20, 1.1 * k, t) + flame(fx + 25, fy + 30, 0.8 * k, t + 1)
    smoke = ""
    if t >= T["queimar"] + 0.65:
        u = clamp((t - T["queimar"] - 0.65) / 1.2)
        for i in range(4):
            smoke += f'<circle cx="{fx-40+i*25:.0f}" cy="{fy-u*160-i*20:.0f}" r="{18+30*u:.0f}" fill="#DCE4F2" opacity="{0.7*(1-u):.2f}"/>'
    world = sombra(540, SOLE) + tia_em_pe(g, t, extra=fire + smoke)
    hud = (pill(540, 1250, "ATENÇÃO", ORANGE, t, CUTS[15] + 0.05, T["não"], size=48, icon="warn") +
           pill(540, 1250, "NÃO PRECISA QUEIMAR", RED, t, T["não"], CUTS[16], size=42, rot=-2) +
           stamp(760, 640, "MITO", t, T["queimar"] + 0.65) +
           pill(780, 860, "FUNCIONA SIM", GREEN, t, T["funcionar"], size=36, icon="check", rot=5))
    z = 1 + 0.4 * ease_io((t - T["queimar"] + 0.15) / 0.3) - 0.4 * ease_io((t - T["queimar"] - 0.8) / 0.4)
    return world, hud, (z, 540, 1000)

# 17 · Controle e desafio gradual — ponte lenta + barras
@scene(CUTS[16], CUTS[17])
def s17(t, l):
    k = rep(t - CUTS[16] + 0.2, 2.6)
    g = K.ponte(k, K_ab(t), over=lambda p: K.gluteo_lado(p, 1, 1 + 0.12 * k))
    s = 1.2; floor = 1180
    world = tapete(floor + 4) + f'<g transform="translate({540-165*s:.1f},{floor-860*s-14-22*k:.1f}) scale({s})">{g}</g>'
    bars = ""
    if t > T["desafio"]:
        for i in range(4):
            h = 50 + 55 * i
            kk = back_out((t - T["desafio"] - i * 0.18) / 0.3, 1.8)
            if kk <= 0: continue
            bars += (f'<rect x="{360+i*100}" y="{720-h*kk:.1f}" width="74" height="{h*kk:.1f}" rx="10" fill="{GREEN if i==3 else "#fff"}" stroke="{NAVY}" stroke-width="5"/>')
        bars += pill(540, 790, "AOS POUCOS", GREEN, t, T["gradualmente"], size=36, icon="up")
    hud = (pill(540, 330, "COM CONTROLE", NAVY, t, T["controle"], size=48, rot=-2) + bars)
    return world, hud, (1.0, 540, 960)

# 18 · CTA: frente, zoom fechado no tronco -> corpo inteiro -> bíceps com zoom
@scene(CUTS[17], CUTS[18])
def s18(t, l):
    tb = T["me"] - 0.1
    bic = dict(ombro_e=90, cotovelo_e=92, ombro_d=90, cotovelo_d=92, perna_e=7, perna_d=7)
    k = antic((t - tb + 0.25) / 1.25, 0.06)
    pose = blend(P_HIP, bic, k)
    flex = 7 * math.sin((t - tb - 0.9) * 2 * math.pi / 1.4) * ease_io((t - tb - 0.9) / 0.5)
    pose["cotovelo_e"] += flex; pose["cotovelo_d"] += flex
    g = K.tia("frente", pose, "falando", K_ab(t))
    world = sombra(540, SOLE) + tia_em_pe(g, t)
    z0 = 2.3 - 1.3 * ease_io((t - CUTS[17]) / 2.2)
    z = z0 + 0.35 * ease_io((t - tb) / 0.5)
    fy = 720 + 240 * ease_io((t - CUTS[17]) / 2.2) - 120 * ease_io((t - tb) / 0.5)
    conf = confete(t, T["siga"])
    hud = (faixa_cta(t, CUTS[17] + 0.1) + conf + sparkles(540, 600, t, tb + 0.3, 8, 330))
    return world, hud, (z, 540, fy)

def faixa_cta(t, t0):
    sc = pop(t, t0, 0.3)
    w = tw("SIGA A TIA NASTÁCIA", 50) + 90
    return (f'<g transform="translate(540,196) scale({sc:.3f}) rotate({-2+math.sin(t*3)*0.8:.2f})"><rect x="{-w/2}" y="-46" width="{w}" height="92" rx="20" fill="{YEL}" stroke="{NAVY}" stroke-width="7"/>'
            f'<text y="18" font-family="Rubik XB" font-size="50" fill="{NAVY}" text-anchor="middle">SIGA A TIA NASTÁCIA</text></g>')

random.seed(7)
CONF = [(random.uniform(-1, 1), random.uniform(0.6, 1.4), random.choice([YEL, RED, GREEN, "#fff", ORANGE, "#5BC0FF"]), random.uniform(0, 6.28)) for _ in range(70)]
def confete(t, t0):
    if t < t0: return ""
    u = t - t0
    s = ""
    for vx, vy, c, ph in CONF:
        x = 540 + vx * 520 * min(1, u * 1.6) + 30 * math.sin(u * 3 + ph)
        y = 120 + (-300 * vy * u + 600 * u * u) + 200 * vy
        if y > 1900: continue
        s += f'<rect x="{x:.0f}" y="{y:.0f}" width="16" height="26" fill="{c}" transform="rotate({(u*300*vy+ph*57)%360:.0f} {x:.0f} {y:.0f})"/>'
    return s

# ---------- frame ----------
BG = ('<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient></defs>'
      '<rect width="1080" height="1920" fill="url(#bg)"/><rect y="883" width="1080" height="1037" fill="#1A4CB3" opacity="0.55"/>'
      '<rect y="881" width="1080" height="4" fill="#346ACE"/>')

def caption(t):
    c = cap_at(t)
    if not c: return ""
    txt, s, key = c
    sc = 0.9 + 0.1 * ease_out((t - s) / 0.1)
    w = tw(txt, 65.3) + 48
    return (f'<g transform="translate(540,1398) scale({sc:.3f})"><rect x="{-w/2:.1f}" y="-38" width="{w:.1f}" height="76" rx="14" fill="#fff"/>'
            f'<text y="23" font-family="Rubik XB" font-size="65.3" fill="{HL if key else "#1F2730"}" text-anchor="middle">{esc(txt)}</text></g>')

# micro-tremidas de câmera nos impactos
SHAKES = [T["grande"], T["queimar"] + 0.65, T["siga"]]
def shake(t):
    dx = dy = 0
    for s in SHAKES:
        u = t - s
        if 0 <= u < 0.35:
            a = 8 * (1 - u / 0.35) ** 2
            dx += a * math.sin(u * 90); dy += a * math.cos(u * 77)
    # câmera "na mão": deriva bem leve
    return dx, dy

def frame(n):
    t = n / FPS
    for t0, t1, f in SCENES:
        if t0 <= t < t1: break
    world, hud, (z, fx, fy) = f(t, t - t0)
    dx, dy = shake(t)
    # transição: pequeno "punch" de escala nos cortes
    pin = 1 + 0.04 * (1 - ease_out((t - t0) / 0.18)) if t0 > 0 else 1
    cam = f'translate({540+dx:.1f},{960+dy:.1f}) scale({z*pin:.4f}) translate({-fx},{-fy})'
    flash = ""
    if t - t0 < 0.06 and t0 > 0: flash = '<rect width="1080" height="1920" fill="#fff" opacity="0.25"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{BG}'
            f'<g transform="{cam}">{world}</g><g transform="translate({dx*0.5:.1f},{dy*0.5:.1f})">{hud}</g>{caption(t)}{flash}</svg>')

def render_png(n):
    import cairosvg
    return cairosvg.svg2png(bytestring=frame(n).encode())

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "video"
    if mode == "frames":
        import cairosvg
        for ts in sys.argv[2:]:
            cairosvg.svg2png(bytestring=frame(int(float(ts) * FPS)).encode(), write_to=f"f_{ts}.png", output_width=540, output_height=960)
    else:
        N = int(DUR * FPS)
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-",
                               "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "video_mudo.mp4"], stdin=subprocess.PIPE)
        with Pool(4) as p:
            for i, png in enumerate(p.imap(render_png, range(N), chunksize=8)):
                ff.stdin.write(png)
                if i % 300 == 0: print(i, "/", N, flush=True)
        ff.stdin.close(); ff.wait()
        print("ok video")
