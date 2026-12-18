# -*- coding: utf-8 -*-
"""Tia Nastácia — 5 lugares para passar perfume. Um script: quadros (SVG->PNG), música e efeitos por síntese, mix e ffmpeg."""
import math, json, re, random, subprocess, sys, os
import numpy as np
from multiprocessing import Pool
import tia_nastacia as tn
import ik
import homem
from PIL import ImageFont

MP3 = sys.argv[1]
OUT = sys.argv[2]
FPS, DUR = 30, 72.0
N = int(round(DUR * FPS))
W, H = 1080, 1920
K = 1.45
AX, AY = 540, 900
ONLY = os.environ.get("ONLY")  # quadros de teste: "30,300,900"

# ---------------- palavras ----------------
if not os.path.exists("words.json"):  # transcrição com tempo de cada palavra (faster-whisper)
    from faster_whisper import WhisperModel
    _a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", MP3, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    _segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(_a, language="pt", word_timestamps=True, beam_size=5)
    json.dump([[w.word.strip(), round(w.start, 3), round(w.end, 3)] for sg in _segs for w in sg.words], open("words.json", "w"), ensure_ascii=False)
RAW = json.load(open("words.json"))
WORDS = []
for w, s, e in RAW:
    if w.startswith("-") and WORDS:
        WORDS[-1][0] += w; WORDS[-1][2] = e
    else:
        WORDS.append([w, s, e])
NUM = {"nove": "9", "dez": "10", "cinco": "5"}
KEY = set("""nove dez mulheres piores ninguém evite decote pescoço sol irritações manchas cinco aroma primeiro nuca rastro
segundo ombros abraço terceiro pulsos esfregar quarto cabelos fios pontas raiz quinto seios roupa duração frasco
desaparece minutos seguir""".split())

def clean(w):
    return re.sub(r"[.,!?;:]", "", w)

def disp(w):
    c = clean(w); l = c.lower()
    if l in NUM: return NUM[l]
    return c[:1].upper() + c[1:]

def is_key(w, i):
    return clean(w).lower() in KEY

CAP = [(disp(w), s, e, is_key(w, i)) for i, (w, s, e) in enumerate(WORDS)]

def caption_at(t):
    cur = None
    for i, (d, s, e, k) in enumerate(CAP):
        if t + 1e-6 >= s: cur = (i, d, s, k)
        else: break
    return cur

# boca: abre/fecha por sílaba, fecha nas pausas
def syl(w):
    return max(1, len(re.findall(r"[aeiouáéíóúâêôãõàü]+", clean(w).lower())))

def abertura(t):
    for i, (w, s, e) in enumerate(WORDS):
        e2 = min(e, WORDS[i + 1][1]) if i + 1 < len(WORDS) else e
        if s <= t < e2:
            n = syl(w); d = (e2 - s) / n
            k = int((t - s) / d); ph = (t - s - k * d) / d
            amp = 0.7 + 0.3 * ((hash(w) + k * 7) % 5) / 4
            return amp * math.sin(math.pi * ph) ** 0.8
        if i + 1 < len(WORDS) and e2 <= t < WORDS[i + 1][1]:
            return 0.04 if WORDS[i + 1][1] - e2 < 0.14 else None
    return None

# ---------------- easing ----------------
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = cl(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eback(x, s=1.9):
    x = cl(x); x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def antic(x):  # antecipação curta + overshoot
    if x <= 0: return 0.0
    if x < 0.18: return -0.07 * math.sin(math.pi * x / 0.18)
    return eback((x - 0.18) / 0.82)
def pop(t, t0, d=0.28):
    if t < t0: return 0.0
    return eback((t - t0) / d, 2.4)
def beat(x):  # mola: antecipação + pico + overshoot amortecido
    if x < -0.1 or x > 0.9: return 0.0
    if x < 0: return -0.25 * math.sin(math.pi * (x + 0.1) / 0.1)
    return 1.3 * math.exp(-x * 5) * math.sin(x * 14)

KEYTIMES = [s for (d, s, e, k) in CAP if k]

# ---------------- cenas ----------------
SC = [(0, "frente"), (19.9, "frasco"), (24.88, "costas"), (27.82, "andando"), (30.52, "frente"), (41.86, "lado"),
      (49.92, "frente"), (62.3, "frasco2"), (64.22, "frente")]
def scene(t):
    v = SC[0]
    for s in SC:
        if t >= s[0]: v = s
    return v

# câmera: (t, u, v, z, transição(s), deriva de zoom por s)
CAM = [(0, 200, 240, 1.7, 0, .03), (2.62, 200, 318, 2.75, 0, .02), (5.14, 317, 468, 0.98, 0, .004), (8.25, 200, 225, 2.1, .55, .02), (9.12, 200, 335, 1.75, 0, .01),
       (12.98, 200, 300, 2.1, .45, .02), (15.74, 200, 295, 2.6, 0, .03), (24.88, 200, 255, 2.5, 0, .03), (27.82, 200, 430, 1.3, 0, 0),
       (30.52, 200, 350, 1.85, 0, .01), (32.64, 290, 450, 1.0, 0, .004), (34.2, 290, 330, 1.42, .45, .01), (35.76, 200, 300, 1.6, 0, .01), (41.86, 222, 212, 2.55, 0, .02),
       (46.3, 205, 222, 2.3, .5, .01), (49.92, 200, 385, 2.35, 0, .02), (56.3, 200, 420, 1.22, 0, .005), (60.5, 200, 340, 1.6, .5, .01),
       (64.22, 200, 270, 2.3, 0, .03), (67.08, 200, 290, 2.85, 0, 0), (67.5, 200, 480, 1.0, 1.9, 0), (69.55, 200, 360, 1.6, .42, .02)]

def walk_dx(t):
    if 27.82 <= t < 30.52: return (t - 27.82) * 300 - 380
    if 5.14 <= t < 9.12: return -170.0   # cena do homem passando
    if 32.64 <= t < 35.76: return -130.0  # cena do abraço
    return 0.0

def eout(x): x = cl(x); return 1 - (1 - x) ** 2

def man_state(t):
    """(vista, x no mundo, virado p/ esquerda?, pose, expressão, inclinação da cabeça, escala, chão, cheiro, squash)"""
    if 5.14 <= t < 9.12:
        x = 1350 - max(0, t - 5.3) * 470
        p = tn.pose_caminhada(2 * math.pi * (t - 5.3) / 0.9, 1.0)
        return ("lado", x, True, p, "feliz", -6 * eback((t - 6.0) / .4), 0.94, 1598, 0, 1)
    if 32.64 <= t < 35.76:
        if t < 33.92:
            x = 1400 - 730 * eout((t - 32.64) / 1.21)
            amp = 1 - cl((t - 33.45) / .4)
            p = tn.pose_caminhada(2 * math.pi * (t - 32.64) / 0.9, amp)
            sq = 1 - cl((t - 33.85) / .07) * .85
            return ("lado", x, True, p, "feliz", 0, 1.0, 1628, 0, sq)
        e = antic((t - 34.1) / .45)
        p = dict(ombro_e=6 + 52 * e, cotovelo_e=6 - 56 * e, ombro_d=6 + 2 * math.sin(t * 1.6), cotovelo_d=8)
        ex = "satisfeita" if t > 34.5 else "feliz"
        ch = cl((t - 34.5) / .2) * (0.6 + 0.4 * math.sin(t * 14))
        return ("frente", 670, False, p, ex, -9 * eio((t - 34.2) / .4), 1.0, 1628, ch, .15 + .85 * cl((t - 33.92) / .08))
    return None

def man_svg(t):
    st = man_state(t)
    if not st: return "", ""
    v, x, left, p, ex, tilt, sc, gy, ch, sq = st
    body = homem.lado(p, ex, tilt) if v == "lado" else homem.frente(p, ex, tilt, ch)
    body = homem.sombra() + body
    if left: body = f'<g transform="translate(400,0) scale(-1,1)">{body}</g>'
    k = K * sc
    br = 0.006 * math.sin(2 * math.pi * t / 3.1)
    g = (f'<g transform="translate({x:.1f},{gy}) scale({sq:.3f},{1 + br:.4f}) translate({-x:.1f},{-gy})">'
         f'<g transform="translate({x - 200 * k:.1f},{gy - 860 * k:.1f}) scale({k:.4f})">{body}</g></g>')
    post = ""
    if v == "frente" and t > 34.35:  # mão dele no ombro dela (braço passando por trás)
        tx, ty = 540 + walk_dx(t) - 200 * K, 1640 - 860 * K
        s_ = eback((t - 34.35) / .25)
        post = (f'<g transform="translate({tx:.1f},{ty:.1f}) scale({K})"><g transform="translate(302,300) scale({s_:.3f}) translate(-302,-300)">'
                f'{homem.mao_no_ombro(302, 300, -30)}</g></g>')
    return g, post

def cam_at(t):
    def val(i, tt):
        t0, u, v, z, tr, dr = CAM[i]
        z2 = z * (1 + dr * max(0, tt - t0 - tr))
        if tr > 0 and tt < t0 + tr and i > 0:
            pu, pv, pz = val(i - 1, t0)
            e = eio((tt - t0) / tr) if i != len(CAM) - 1 else antic((tt - t0) / tr)
            return pu + (u - pu) * e, pv + (v - pv) * e, pz + (z - pz) * e
        return u, v, z2
    i = max(j for j in range(len(CAM)) if CAM[j][0] <= t)
    u, v, z = val(i, t)
    t0, tr = CAM[i][0], CAM[i][4]
    if tr == 0: z *= 1 + 0.07 * math.exp(-(t - t0) / 0.11)  # punch-in no corte
    dx = walk_dx(t)
    fx = 540 + dx + (u - 200) * K + 3 * math.sin(t * .9) + 2 * math.sin(t * 2.3)
    fy = 1640 + (v - 860) * K + 3 * math.sin(t * .7 + 1)
    z *= 1 + 0.006 * math.sin(t * .5)
    return fx, fy, z

def W_(u, v, dx=0.0): return 540 + dx + (u - 200) * K, 1640 + (v - 860) * K
def S_(wx, wy, c): return (wx - c[0]) * c[2] + AX, (wy - c[1]) * c[2] + AY

# ---------------- poses ----------------
IDLE = dict(ombro_e=8, cotovelo_e=0, ombro_d=8, cotovelo_d=0, perna_e=3, perna_d=3)
HOLD = dict(ombro_d=8, cotovelo_d=-120)
HUG = dict(ombro_e=-20, cotovelo_e=-110, ombro_d=-20, cotovelo_d=-110)
RUB = dict(ombro_e=8, cotovelo_e=-118, ombro_d=8, cotovelo_d=-118)
WRIST = dict(ombro_e=45, cotovelo_e=110, ombro_d=45, cotovelo_d=110)
POINT = dict(ombro_d=150, cotovelo_d=20)
WAVE = dict(ombro_d=125, cotovelo_d=30)
BIC = dict(ombro_e=90, cotovelo_e=90, ombro_d=90, cotovelo_d=90)
# (t, pose, corte?)
PTRACK = [(0, HOLD, 1), (2.62, {}, 1), (9.12, HOLD, 1), (12.98, {}, 0), (30.52, {}, 1), (32.64, {}, 1), (34.15, dict(ombro_d=26, cotovelo_d=34), 0), (35.76, WRIST, 1),
          (37.9, RUB, 0), (39.45, WRIST, 0), (40.9, {}, 0), (49.92, {}, 1), (56.3, {}, 1), (56.4, POINT, 0), (57.9, {}, 0),
          (60.55, WAVE, 0), (62.0, {}, 0), (64.22, RUB, 1), (67.08, {}, 1), (69.5, BIC, 0)]

def full(p): return dict(IDLE, **p)

def pose_frente(t):
    i = max(j for j in range(len(PTRACK)) if PTRACK[j][0] <= t + 0.08)
    t0, p, cut = PTRACK[i]
    tgt = full(p)
    if cut or i == 0:
        cur = tgt
    else:
        prev = full(PTRACK[i - 1][1]); e = antic((t - (t0 - 0.08)) / 0.42)
        cur = {k: prev[k] + (tgt[k] - prev[k]) * e for k in tgt}
    # gestos de fala nas palavras-chave (braços livres)
    g = [0.0, 0.0]
    for j, kt in enumerate(KEYTIMES):
        if kt - 0.1 < t < kt + 0.9: g[j % 2] += beat(t - kt)
    for side, gi in (("e", 0), ("d", 1)):
        free = abs(cur["cotovelo_" + side]) < 40 and cur["ombro_" + side] < 30
        f = 1.0 if free else 0.3
        cur["ombro_" + side] += f * 6 * g[gi] + 1.5 * math.sin(t * 1.7 + gi)
        cur["cotovelo_" + side] += f * 18 * g[gi]
    if 38.25 < t < 39.2:  # esfregando
        r = 12 * math.sin((t - 38.25) * 2 * math.pi * 5.5)
        cur["cotovelo_e"] += r; cur["cotovelo_d"] -= r
    if 60.6 < t < 61.95:  # tchauzinho
        cur["cotovelo_d"] += 22 * math.sin((t - 60.6) * 2 * math.pi * 2.6)
    if t >= 69.95:  # bíceps pulsando
        b = 7 * math.sin((t - 69.95) * 2 * math.pi * 1.6)
        cur["cotovelo_e"] += b; cur["cotovelo_d"] += b
    return cur

def pose_lado(t):
    p = dict(tn.POSE_LADO)
    g = sum(beat(t - kt) for kt in KEYTIMES if kt - .1 < t < kt + .9)
    p["ombro_f"] = 6 * g + 2 * math.sin(t * 1.5); p["cotovelo_f"] = 14 + 22 * g
    p["ombro_t"] = -2 + 1.5 * math.sin(t * 1.3)
    return p

random.seed(7)
BLINKS = []
_t = 1.3
while _t < DUR:
    BLINKS.append(_t); _t += random.uniform(2.4, 4.2)
def blink(t): return any(b <= t < b + 0.1 for b in BLINKS)

def expr(t):
    if 34.55 < t < 35.7 or 28.15 < t < 28.9: return "satisfeita"
    return "satisfeita" if blink(t) else "feliz"

def tia_group(t, view):
    a = abertura(t)
    zc = cam_at(t)[2]
    tn.BOCA[0] = 1.45 if zc < 1.3 else 1.2 if zc < 1.8 else 1.0
    tilt = 0.0
    if view == "andando":
        p = tn.pose_caminhada(2 * math.pi * (t - 27.82) / 1.05, 0.85); svg = tn.tia_svg("lado", p, expr(t), abertura=a, roupa="vestido")
    elif view == "lado":
        p = pose_lado(t); svg = tn.tia_svg("lado", p, expr(t), abertura=a, roupa="vestido")
    elif view == "costas":
        p = full({}); p["ombro_e"] += 2 * math.sin(t * 1.4); p["ombro_d"] += 2 * math.sin(t * 1.4 + 1)
        svg = tn.tia_svg("costas", p, "feliz", roupa="vestido")
        tilt = 2.5 * math.sin((t - 24.88) * 1.6)
    else:
        p = pose_frente(t); svg = tn.tia_svg("frente", p, expr(t), abertura=a, roupa="vestido")
        if 5.9 < t < 8.9: tilt = 5 * eback((t - 5.9) / .5) * (1 - eio((t - 8.3) / .5))  # "ninguém pergunta" — cabeça de lado
    inner = svg[svg.index(">") + 1: svg.rindex("</svg>")]
    dx = walk_dx(t)
    br = 0.007 * math.sin(2 * math.pi * t / 3.4)
    bob = -2.5 * (a or 0)
    sway = 0.5 * math.sin(t * 1.25) + tilt
    tx, ty = 540 + dx - 200 * K, 1640 - 860 * K
    fx, fy = 540 + dx, 1640
    return (f'<g transform="translate({fx:.1f},{fy + bob:.1f}) rotate({sway:.2f}) scale({1 - br * .4:.4f},{1 + br:.4f}) translate({-fx:.1f},{-fy:.1f})">'
            f'<g transform="translate({tx:.1f},{ty:.1f}) scale({K})">{inner}</g></g>'), p

# ---------------- primitivas ----------------
FONTS = {}
def font(sz):
    if sz not in FONTS:
        f = ImageFont.truetype(os.path.expanduser("~/.fonts/Rubik.ttf"), sz)
        try: f.set_variation_by_axes([800])
        except Exception: pass
        FONTS[sz] = f
    return FONTS[sz]
def text(x, y, s, sz, fill, anchor="middle", stroke=None, sw=0, op=1):
    b = font(int(sz)).getbbox(s, anchor="ls")
    by = y - (b[1] + b[3]) / 2
    st = f' stroke="{stroke}" stroke-width="{sw}" paint-order="stroke" stroke-linejoin="round"' if stroke else ""
    return (f'<text x="{x:.1f}" y="{by:.1f}" font-family="Rubik" font-weight="800" font-size="{sz}" fill="{fill}" '
            f'text-anchor="{anchor}" opacity="{op:.2f}"{st}>{s}</text>')
def tw(s, sz): return font(int(sz)).getlength(s)

def G(x, y, s, body, op=1.0, rot=0):
    if s <= 0.001 or op <= 0.001: return ""
    return f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s:.3f})" opacity="{cl(op):.2f}">{body}</g>'

def pill(x, y, s, label, fill, sz=40, tc="#FFFFFF", border="#FFFFFF", line=None, op=1):
    w = tw(label, sz) + 52; h = sz * 1.55
    x = min(max(x, w / 2 + 24), 1056 - w / 2)
    out = ""
    if line and s > 0.05:
        px, py = line
        out += (f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{px:.1f}" y2="{py:.1f}" stroke="#FFFFFF" stroke-width="5" opacity="{op*.95:.2f}"/>'
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{11*min(1,s):.1f}" fill="{fill}" stroke="#FFFFFF" stroke-width="4" opacity="{op:.2f}"/>')
    body = (f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{fill}" stroke="{border}" stroke-width="6"/>'
            + text(0, 0, label, sz, tc))
    return out + G(x, y, s, body, op)

def star(r, fill="#FFF6C8"):
    return f'<path d="M0,{-r} Q0,0 {r},0 Q0,0 0,{r} Q0,0 {-r},0 Q0,0 0,{-r} Z" fill="{fill}"/>'

def sparkles(x, y, t, t0, rad=90, n=7, seed=1, size=1.0):
    if t < t0: return ""
    rnd = random.Random(seed); out = ""
    for i in range(n):
        a = rnd.uniform(0, 6.28); d = rnd.uniform(.3, 1) * rad; ph = rnd.uniform(0, 6.28); sp = rnd.uniform(3, 6)
        tw_ = 0.5 + 0.5 * math.sin((t - t0) * sp + ph)
        s = min(1, (t - t0) * 4) * (0.4 + 0.8 * tw_) * size
        out += G(x + math.cos(a) * d, y + math.sin(a) * d - (t - t0) * 12, s, star(16 * rnd.uniform(.7, 1.3)), 0.5 + 0.5 * tw_)
    return out

def glow(x, y, r, op, gid="gGold"):
    if op <= 0.01: return ""
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="url(#{gid})" opacity="{cl(op):.2f}"/>'

def qbadge():
    return ('<circle r="58" fill="#F6C343" stroke="#8A5A08" stroke-width="5"/><circle r="47" fill="#E8263A"/>'
            '<ellipse cx="-14" cy="-22" rx="16" ry="9" fill="#FFFFFF" opacity=".35"/>' + text(0, 2, "?", 70, "#FFFFFF"))
def xmark():
    return ('<circle r="52" fill="#FFFFFF"/><circle r="44" fill="#E8263A"/>'
            '<path d="M-20,-20 L20,20 M20,-20 L-20,20" stroke="#FFFFFF" stroke-width="14" stroke-linecap="round"/>')
def check():
    return ('<circle r="52" fill="#FFFFFF"/><circle r="44" fill="#22AA64"/>'
            '<path d="M-21,2 L-6,17 L22,-15" fill="none" stroke="#FFFFFF" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>')
def numbub(n):
    return ('<circle r="50" fill="#F6C343"/><circle r="42" fill="#0A1C54"/>' + text(0, 2, str(n), 54, "#FFFFFF"))
def stepbadge(n, rot):
    rays = "".join(f'<path d="M0,0 L{170*math.cos(math.radians(a+rot)):.1f},{170*math.sin(math.radians(a+rot)):.1f} '
                   f'L{170*math.cos(math.radians(a+rot+9)):.1f},{170*math.sin(math.radians(a+rot+9)):.1f} Z" fill="#FFE27A" opacity=".55"/>' for a in range(0, 360, 30))
    return (rays + '<circle r="128" fill="#F6C343" stroke="#8A5A08" stroke-width="6"/><circle r="108" fill="#E8263A"/>'
            '<circle r="108" fill="none" stroke="#B51E14" stroke-width="8"/><ellipse cx="-38" cy="-52" rx="40" ry="20" fill="#FFFFFF" opacity=".3"/>'
            + text(0, 4, str(n), 150, "#FFC83B", stroke="#7A140C", sw=10))
def heart(c="#E8263A"):
    return (f'<path d="M0,22 C-34,-2 -30,-30 -14,-30 C-6,-30 -2,-24 0,-18 C2,-24 6,-30 14,-30 C30,-30 34,-2 0,22 Z" fill="{c}" stroke="#FFFFFF" stroke-width="4"/>'
            '<ellipse cx="-14" cy="-18" rx="6" ry="4" fill="#FFFFFF" opacity=".6"/>')
def stopwatch(ang, label):
    hx, hy = 44 * math.sin(math.radians(ang)), -44 * math.cos(math.radians(ang))
    return ('<rect x="-10" y="-88" width="20" height="18" rx="4" fill="#0A1C54"/><circle r="66" fill="#FFFFFF" stroke="#0A1C54" stroke-width="9"/>'
            + "".join(f'<line x1="0" y1="-54" x2="0" y2="-46" transform="rotate({a})" stroke="#0A1C54" stroke-width="5"/>' for a in range(0, 360, 45))
            + f'<line x1="0" y1="0" x2="{hx:.1f}" y2="{hy:.1f}" stroke="#E8263A" stroke-width="7" stroke-linecap="round"/><circle r="7" fill="#0A1C54"/>'
            + (text(0, 102, label, 34, "#FFFFFF", stroke="#0A1C54", sw=8) if label else ""))
def sun(rot):
    rays = "".join(f'<path d="M-14,-86 L0,-130 L14,-86 Z" fill="#FFC83B" transform="rotate({a+rot:.1f})"/>' for a in range(0, 360, 30))
    return rays + '<circle r="80" fill="#FFB21E" stroke="#F07918" stroke-width="6"/><circle cx="-22" cy="-24" r="24" fill="#FFE58A" opacity=".7"/>'
def zig():
    return '<path d="M-30,0 L-15,-16 L0,0 L15,-16 L30,0" fill="none" stroke="#FFFFFF" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
def arrow_up(c="#FFC83B"):
    return f'<path d="M0,-30 L22,0 L9,0 L9,28 L-9,28 L-9,0 L-22,0 Z" fill="{c}" stroke="#FFFFFF" stroke-width="4" stroke-linejoin="round"/>'

def bottle(level=1.0, label="TIA", liquid="#F59FB8", glass="#CFE6FF", cap="#F3CD25"):
    """Frasco no estilo inflado: altura ~ 240 (de -170 a 70)."""
    lv = cl(level); top = 60 - 180 * lv
    cid = "bcl"
    return (f'<rect x="-22" y="-205" width="44" height="34" rx="8" fill="{cap}" stroke="#8A5A08" stroke-width="5"/>'
            f'<rect x="-10" y="-222" width="20" height="20" rx="5" fill="#9AA6B8" stroke="#4A5468" stroke-width="4"/>'
            f'<rect x="-30" y="-176" width="60" height="24" rx="6" fill="#B9C9E6" stroke="#4A5468" stroke-width="5"/>'
            f'<clipPath id="{cid}"><rect x="-86" y="-150" width="172" height="216" rx="58"/></clipPath>'
            f'<rect x="-86" y="-150" width="172" height="216" rx="58" fill="{glass}" opacity=".55"/>'
            f'<g clip-path="url(#{cid})"><rect x="-90" y="{top:.1f}" width="180" height="240" fill="{liquid}"/>'
            f'<ellipse cx="0" cy="{top:.1f}" rx="90" ry="8" fill="#FFFFFF" opacity=".45"/></g>'
            f'<rect x="-86" y="-150" width="172" height="216" rx="58" fill="none" stroke="#2F4C86" stroke-width="7"/>'
            f'<path d="M-60,-120 Q-70,-40 -58,30" fill="none" stroke="#FFFFFF" stroke-width="12" stroke-linecap="round" opacity=".65"/>'
            f'<rect x="-50" y="-40" width="100" height="40" rx="10" fill="#FFFFFF" stroke="#2F4C86" stroke-width="4"/>'
            + text(0, -20, label, 26, "#0A1C54"))

def mist(x0, y0, x1, y1, t, t0, seed, n=16, dur=0.7):
    if not (t0 <= t < t0 + dur + 0.6): return ""
    rnd = random.Random(seed); out = ""
    for i in range(n):
        st = t0 + rnd.uniform(0, dur * .5); age = t - st
        if age < 0 or age > 0.75: continue
        k = eio(age / 0.55)
        sx = x0 + (x1 - x0) * k + rnd.uniform(-1, 1) * 40 * k; sy = y0 + (y1 - y0) * k + rnd.uniform(-1, 1) * 40 * k
        r = (6 + 18 * k) * rnd.uniform(.6, 1.2)
        out += f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r:.1f}" fill="#FFFFFF" opacity="{.75*(1-age/0.75):.2f}"/>'
    return out

def trail(x, y, t, length, amp, op, seed=0, dirx=-1):
    out = ""
    for s_ in range(3):
        pts = []
        for i in range(26):
            f = i / 25
            px = x + dirx * f * length
            py = y + amp * math.sin(f * 7 + t * 5 + s_ * 2.1) * f + s_ * 14 - f * 30
            pts.append(f"{px:.1f},{py:.1f}")
        for i in range(0, 25, 2):
            seg = " ".join(pts[i:i + 3])
            out += (f'<polyline points="{seg}" fill="none" stroke="#FFD34E" stroke-width="{(10 - s_*3)*(1 - i/30):.1f}" '
                    f'stroke-linecap="round" opacity="{op*(1 - i/26):.2f}"/>')
    return out

# ---------------- fundo ----------------
rb = random.Random(3)
BOKEH = [(rb.uniform(-600, 1700), rb.uniform(-200, 2100), rb.uniform(10, 46), rb.uniform(0, 6.28), rb.choice(["#FFE27A", "#FFFFFF", "#9CC0FF"])) for _ in range(46)]
DEFS = ('<defs>'
        '<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
        '<linearGradient id="fl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2159C4"/><stop offset="1" stop-color="#143C92"/></linearGradient>'
        '<radialGradient id="gGold"><stop offset="0" stop-color="#FFF1A8" stop-opacity=".95"/><stop offset=".45" stop-color="#FFC83B" stop-opacity=".55"/><stop offset="1" stop-color="#FFC83B" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="gRed"><stop offset="0" stop-color="#FF5A3A" stop-opacity=".85"/><stop offset=".5" stop-color="#E8263A" stop-opacity=".45"/><stop offset="1" stop-color="#E8263A" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="gSpot"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".22"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="vig" cx=".5" cy=".45" r=".75"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#061440" stop-opacity=".5"/></radialGradient>'
        '</defs>')

def background(t, c):
    fx, fy, z = c
    zf = 1 + (z - 1) * 0.22
    ffx, ffy = 540 + (fx - 540) * .3, 960 + (fy - 1000) * .3
    def P(x, y): return (x - ffx) * zf + 540, (y - ffy) * zf + 960
    out = '<rect width="1080" height="1920" fill="url(#bg)"/>'
    for ax_, wd in ((-120, 330), (540, 420), (1200, 330)):
        x0, y0 = P(ax_ - wd / 2, 1250); x1, y1 = P(ax_ + wd / 2, 160)
        r = (x1 - x0) / 2
        out += (f'<path d="M{x0:.1f},{y0:.1f} L{x0:.1f},{y1 + r:.1f} A{r:.1f},{r:.1f} 0 0 1 {x1:.1f},{y1 + r:.1f} L{x1:.1f},{y0:.1f}" '
                f'fill="#2F70E6" fill-opacity=".35" stroke="#6E9CF2" stroke-opacity=".45" stroke-width="{5*zf:.1f}"/>')
        for i in range(9):
            a = math.pi * (i + .5) / 9
            lx, ly = (x0 + x1) / 2 - r * math.cos(a), y1 + r - r * math.sin(a)
            out += f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{5*zf:.1f}" fill="#FFE27A" opacity="{.45+.4*math.sin(t*3+i+ax_):.2f}"/>'
    for (bx, by, r, ph, col) in BOKEH:
        x, y = P(bx + 18 * math.sin(t * .3 + ph), by - 10 * t % 2300)
        out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*zf:.1f}" fill="{col}" opacity="{.10+.07*math.sin(t*.8+ph):.2f}"/>'
    out += '<ellipse cx="540" cy="700" rx="560" ry="760" fill="url(#gSpot)"/>'
    return out

def floor_world(t, dx):
    out = ('<rect x="-4000" y="923" width="9000" height="5000" fill="url(#fl)"/>'
           '<rect x="-4000" y="921" width="9000" height="5" fill="#346ACE"/>')
    if 27.0 < t < 31:
        for i in range(-6, 14):
            x = i * 260
            out += f'<rect x="{x}" y="1700" width="120" height="10" rx="5" fill="#346ACE" opacity=".8"/>'
    return out

# ---------------- quadro ----------------
STEPS = [(24.88, 1, "NUCA"), (30.52, 2, "OMBROS"), (35.76, 3, "PULSOS"), (41.86, 4, "CABELOS"), (49.92, 5, "ABAIXO DOS SEIOS")]

def frame(n):
    t = n / FPS
    c = cam_at(t)
    st0, view = scene(t)
    def SU(u, v): return S_(*W_(u, v, walk_dx(t)), c)
    scr = []    # camada de tela (por cima)
    back = []   # tela, atrás da Tia
    wpre, wpost = [], []  # mundo, antes/depois da Tia

    # ---------- elementos por cena ----------
    tiag, pose = ("", None)
    if view not in ("frasco", "frasco2"):
        tiag, pose = tia_group(t, view)

    # gancho
    if t < 2.62:
        s = pop(t, 0.0, .3)
        scr.append(G(540, 250, s, text(0, 0, "9 DE CADA 10", 118, "#FFC83B", stroke="#0A1C54", sw=14), rot=-3 * math.sin(t * 9) * math.exp(-t * 3)))
        for i in range(10):
            ti = 0.38 + i * 0.08
            col = "#FFFFFF" if t < 1.24 else ("#E8263A" if i < 9 else "#22AA64")
            ic = f'<circle cy="-26" r="13" fill="{col}" stroke="#0A1C54" stroke-width="4"/><path d="M-17,18 Q-17,-10 0,-10 Q17,-10 17,18 Z" fill="{col}" stroke="#0A1C54" stroke-width="4"/>'
            scr.append(G(225 + i * 70, 380, pop(t, ti, .22) * (1 + .25 * beat(t - 1.24) * (i < 9)), ic))
        scr.append(G(540, 462, pop(t, 1.24), text(0, 0, "MULHERES", 56, "#FFFFFF", stroke="#0A1C54", sw=10)))
    # frasco na mão (frente)
    if view == "frente" and pose is not None and pose["cotovelo_d"] < -90 and (t < 2.62 or 9.12 <= t < 12.98):
        hx, hy = ik.hand(pose, "d"); bx, by = W_(hx, hy)
        rot = -8 + 4 * math.sin(t * 2)
        wpost.append(G(bx - 4, by - 6, 0.36, bottle(0.8), rot=rot))
        nzx, nzy = bx - 4 + 0.36 * 210 * math.sin(math.radians(rot)), by - 6 - 0.36 * 214
        tx_, ty_ = W_(200, 290)
        for k_, ts in enumerate((1.75, 2.3, 9.62)):
            wpost.append(mist(nzx, nzy, tx_, ty_, t, ts, 10 + k_))
    if 2.62 <= t < 5.14:
        for k_, (u, v, ts) in enumerate(((172, 268, 2.92), (232, 340, 3.24))):
            x, y = SU(u, v); scr.append(G(x, y, pop(t, ts) * (1 + .06 * math.sin(t * 6 + k_)), qbadge(), rot=8 * math.sin(t * 4 + k_)))
        scr.append(pill(540, 330, pop(t, 3.8), "PIORES LUGARES", "#E8263A", 46))
    if 5.14 <= t < 9.12:
        x, y = SU(262, 120)
        for k_ in range(3):
            ts = 6.0 + k_ * .35
            scr.append(G(x + k_ * 70, y - 40 * math.sin(t * 2 + k_), pop(t, ts) * .8, text(0, 0, "?", 110, ["#FFC83B", "#FFFFFF", "#E4830E"][k_], stroke="#0A1C54", sw=10), rot=15 * math.sin(t * 3 + k_)))
        bx_, by_ = SU(118, 135)
        b = ('<ellipse rx="95" ry="62" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/><circle cx="62" cy="62" r="14" fill="#FFFFFF" stroke="#0A1C54" stroke-width="5"/>'
             + "".join(f'<circle cx="{-36+i*36}" cy="0" r="11" fill="#0A1C54" opacity="{.3+.7*(int(t*4)%3>=i)}"/>' for i in range(3)))
        scr.append(G(bx_, by_, pop(t, 6.3) * .9, b))
    if 9.12 <= t < 12.98:
        scr.append(pill(540, 330, pop(t, 9.12), "EVITE", "#E8263A", 52))
        for (u, v, ts, lab, lx) in ((200, 345, 10.82, "DECOTE", 820), (200, 268, 12.12, "PESCOÇO", 250)):
            x, y = SU(u, v)
            scr.append(pill(lx, y - 150, pop(t, ts + .05), lab, "#E8263A", 40, line=(x, y)))
            scr.append(G(x, y, pop(t, ts), xmark()))
    if 12.98 <= t < 15.74:
        su = eio((t - 13.2) / .9)
        scr.append(G(170, 560 - 240 * su, su, sun(t * 25)))
        ht = cl((t - 14.92) / .4)
        for (u, v) in ((200, 270), (200, 335)):
            x, y = SU(u, v); wpost.append("")
            scr.append(glow(x, y, 150 + 20 * math.sin(t * 9), ht * .8, "gRed"))
        if ht > 0:
            for k_ in range(3):
                x, y = SU(160 + k_ * 40, 230)
                scr.append(G(x, y - 30 * ((t * 1.5 + k_ * .3) % 1), ht * .9, zig(), 1 - ((t * 1.5 + k_ * .3) % 1)))
        scr.append(pill(540, 330, pop(t, 14.92), "SOL + PERFUME", "#E8263A", 44))
    if 15.74 <= t < 19.9:
        x, y = SU(200, 300)
        scr.append(glow(x, y, 330, cl((t - 17.5) / .4) * .75, "gRed"))
        if t > 17.5:
            for k_ in range(4):
                ph = (t * 1.3 + k_ * .25) % 1
                zx, zy = SU(150 + k_ * 34, 250 + (k_ % 2) * 50)
                scr.append(G(zx, zy - 50 * ph, 1.2, zig(), 1 - ph))
        for k_, (u, v) in enumerate(((182, 300), (220, 318), (196, 338), (232, 290), (170, 330))):
            ts = 18.4 + k_ * .12
            x, y = SU(u, v); s = pop(t, ts) * c[2] / 3
            scr.append(G(x, y, s, f'<ellipse rx="{14+k_%3*4}" ry="{11+k_%2*4}" fill="#7A2A12" opacity=".75"/>'))
        lx, ly = SU(250, 255); scr.append(pill(800, 520, pop(t, 17.5), "IRRITAÇÃO", "#E8263A", 42, line=(lx, ly)))
        lx, ly = SU(195, 335); scr.append(pill(270, 1180, pop(t, 18.4), "MANCHAS", "#E8263A", 42, line=(lx, ly)))
    # cena do frasco (cinco lugares)
    if view == "frasco":
        tt = t - 19.9; zz = 1 + .05 * tt
        body = ('<ellipse cx="0" cy="250" rx="300" ry="60" fill="#0A1C54"/><rect x="-300" y="190" width="600" height="60" fill="#12307A"/>'
                '<ellipse cx="0" cy="190" rx="300" ry="60" fill="#2050B8" stroke="#F6C343" stroke-width="6"/>' + glow(0, -20, 330, .55))
        body += G(0, 120 + 6 * math.sin(t * 2.2), 2.4 * pop(t, 19.9, .35), bottle(0.85, "AROMA"), rot=2 * math.sin(t * 1.7))
        for i in range(5):
            a = math.radians(-150 + i * 30); ts = 21.04 + i * .16
            body += G(390 * math.cos(a), -170 + 390 * math.sin(a) + 12 * math.sin(t * 3 + i), pop(t, ts), numbub(i + 1))
        if t > 22.94:
            k_ = cl((t - 22.94) / .8)
            for d_ in (-1, 1):
                body += trail(d_ * 40, -280, t, 480 * k_, 40, .9, dirx=d_)
            body += sparkles(0, -100, t, 22.94, 420, 14, 5, 1.4)
        scr.append(G(540, 880, zz, body))
    # passos
    for (ts, nn, lab) in STEPS:
        if ts <= t < 56.3 and (nn == 5 or t < [s_[0] for s_ in STEPS][nn]):
            back.append(G(540, 640, pop(t, ts + .3, .4), text(0, 0, str(nn), 640, "#FFFFFF", op=.16)))
            if t < ts + 0.95:
                fly = eio((t - ts - .75) / .2)
                scr.append(G(540 + (300 - 540) * fly, 1100 + (330 - 1100) * fly, pop(t, ts, .32) * (1 - .7 * fly), stepbadge(nn, t * 40), 1 - fly))
            lab2 = f"{nn} · {lab}"; wl = tw(lab2, 42) + 52
            scr.append(pill(48 + wl / 2, 330, pop(t, ts + .85), lab2, "#F07918", 42))
    if view == "costas":
        x, y = SU(200, 262)
        k_ = cl((t - 25.9) / .5)
        scr.append(glow(x, y, 210 + 15 * math.sin(t * 5), k_ * .9) + sparkles(x, y, t, 25.9, 160, 9, 2))
    if view == "andando":
        dx = walk_dx(t); nx, ny = W_(150, 240, dx)
        k_ = cl((t - 27.95) / .5)
        wpre.append(trail(nx, ny, t, 900 * k_, 45, .95) + trail(nx, ny + 60, t + .7, 700 * k_, 35, .7))
        wpre.append(sparkles(nx - 300, ny, t, 28.0, 280, 10, 3, 1.3))
        scr.append(pill(540, 560, pop(t, 27.82), "RASTRO SUAVE", "#22AA64", 46))
    if 30.52 <= t < 35.76:
        for (u, v) in ((112, 320), (288, 320)):
            x, y = SU(u, v)
            scr.append(glow(x, y, 170 + 15 * math.sin(t * 5), cl((t - 31.7) / .4) * .9) + sparkles(x, y, t, 31.7, 120, 6, int(u)))
        if t > 34.58:
            for k_ in range(5):
                hx_, hy_ = SU(250 + k_ * 45, 95)
                ph = (t - 34.58 - k_ * .1)
                scr.append(G(hx_, hy_ - 60 * ph, pop(t, 34.58 + k_ * .1) * (1.1 + .15 * math.sin(t * 8 + k_)), heart(), rot=-20 + k_ * 10))
            scr.append(pill(540, 1180, pop(t, 34.6), "NO ABRAÇO", "#22AA64", 46))
    if 35.76 <= t < 41.86 and pose:
        for sd in ("e", "d"):
            hx, hy = ik.hand(pose, sd); x, y = SU(hx, hy + 6)
            scr.append(glow(x, y, 120, cl((t - 36.82) / .4) * (0 if 38.0 < t < 39.4 else .9)))
            if t > 39.6: scr.append(sparkles(x, y, t, 39.6, 90, 6, 9 if sd == "e" else 11))
        x, y = SU(200, 400)
        scr.append(G(x, y - 60, pop(t, 38.68) * (t < 39.5), xmark()))
        scr.append(pill(540, 520, pop(t, 38.68) * (1 if t < 39.5 else 1 - cl((t - 39.5) / .15)), "SEM ESFREGAR", "#E8263A", 46))
        x, y = SU(200, 150)
        scr.append(G(x, y - 120, pop(t, 39.6), check()))
    if view == "lado":
        cx_, cy_ = SU(160, 232)
        scr.append(glow(cx_, cy_, 190, cl((t - 42.8) / .4) * .7 * (1 - .4 * (t > 48.4))))
        if 44.34 < t:
            mx, my = SU(320, 140)
            scr.append(G(mx, my + 8 * math.sin(t * 2), pop(t, 44.34) * .55, bottle(1, "FIOS", liquid="#B99CFF"), rot=-25))
            scr.append(mist(mx - 70, my - 60, cx_, cy_, t, 45.45, 33))
            scr.append(pill(mx, my - 210, pop(t, 44.5), "PRÓPRIO P/ FIOS", "#7B4CE0", 38))
        if t > 46.54:
            k_ = eio((t - 46.54) / .7)
            x0, y0 = SU(150, 214); x1, y1 = SU(162, 262)
            xe, ye = x0 + (x1 - x0) * k_, y0 + (y1 - y0) * k_
            ang = math.degrees(math.atan2(y1 - y0, x1 - x0)) - 90
            scr.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{xe:.1f}" y2="{ye:.1f}" stroke="#22AA64" stroke-width="16" stroke-linecap="round"/>'
                       + G(xe, ye, 1.2 * (k_ > .05), '<path d="M0,22 L-22,-8 L22,-8 Z" fill="#22AA64" stroke="#FFFFFF" stroke-width="4"/>', rot=ang))
            scr.append(pill(250, 1180, pop(t, 46.6), "MEIO → PONTAS", "#22AA64", 42))
            scr.append(sparkles(x1, y1, t, 47.5, 90, 6, 21))
        if t > 48.44:
            rx, ry = SU(150, 180)
            scr.append(G(rx, ry, pop(t, 48.44), xmark()))
            scr.append(pill(rx + 40, ry - 160, pop(t, 48.5), "RAIZ NÃO", "#E8263A", 42))
    if 49.92 <= t < 56.3:
        k_ = cl((t - 51.16) / .5)
        for u in (150, 200, 250):
            x, y = SU(u, 412)
            scr.append(glow(x, y, 120, k_ * .85))
        x0, y0 = SU(130, 412); x1, y1 = SU(270, 412)
        if k_ > 0:
            pts = " ".join(f"{x0 + (x1-x0)*i/20:.1f},{y0 + 10*math.sin(i*1.2 + t*8):.1f}" for i in range(21))
            scr.append(f'<polyline points="{pts}" fill="none" stroke="#FFE27A" stroke-width="8" stroke-linecap="round" opacity="{k_:.2f}"/>')
            for k2, u in enumerate((165, 235)):
                x, y = SU(u, 470)
                scr.append(G(x, y - 25 * ((t * 1.4 + k2 * .5) % 1), k_ * 1.3, arrow_up(), 1 - .6 * ((t * 1.4 + k2 * .5) % 1)))
            scr.append(sparkles((x0 + x1) / 2, y0, t, 51.2, 220, 10, 41))
        scr.append(pill(540, 1190, pop(t, 52.78) * (t < 54.65), "SÓ SOBRE A ROUPA", "#22AA64", 46))
        scr.append(G(540, 1060, pop(t, 52.78), check()))
        scr.append(pill(540, 1190, pop(t, 54.7), "SEM IRRITAÇÃO", "#22AA64", 44))
    if 56.3 <= t < 62.3:
        if t < 60.5:
            scr.append(G(850, 520, pop(t, 57.42) * .9, stopwatch((t - 57.42) * 160, "DURAÇÃO")))
            scr.append(pill(290, 1190, pop(t, 58.5), "FRAGRÂNCIA", "#7B4CE0", 42))
            scr.append(G(540, 1190, pop(t, 59.3), text(0, 0, "+", 80, "#FFC83B", stroke="#0A1C54", sw=8)))
            scr.append(pill(800, 1190, pop(t, 59.7), "SUA PELE", "#E4830E", 42))
        else:
            k_ = eio((t - 60.65) / 1.2)
            px_, py_ = 380 + 600 * k_, 700 - 520 * k_ + 60 * math.sin(k_ * 6)
            plane = '<path d="M-50,10 L50,-30 L-10,40 L-14,18 Z" fill="#FFFFFF" stroke="#0A1C54" stroke-width="5" stroke-linejoin="round"/><path d="M-14,18 L50,-30" stroke="#0A1C54" stroke-width="4"/>'
            scr.append(G(px_, py_, pop(t, 60.6) * 1.4, plane, rot=-15))
            scr.append(pill(540, 520, pop(t, 61.6), "MANDA PRA ELA", "#22AA64", 46))
    if view == "frasco2":
        tt = t - 62.3
        lv = 1 - .5 * eio((t - 62.45) / 1.3)
        shake = sum(beat(t - s_) for s_ in (62.5, 62.85, 63.2, 63.55))
        body = glow(0, 0, 420, .45) + G(0, 60, 2.3 * pop(t, 62.3, .3), bottle(lv, "PERFUME", liquid="#7FB3FF"), rot=6 * shake)
        for k2, s_ in enumerate((62.5, 62.85, 63.2, 63.55)):
            body += mist(30, -440, 380 - k2 * 60, -560 + k2 * 80, t, s_, 50 + k2, 20, .35)
        scr.append(G(540, 860, 1 + .04 * tt, body))
        scr.append(pill(540, 330, pop(t, 62.5), "MEIO FRASCO?!", "#E8263A", 52))
        scr.append(G(860, 1180, pop(t, 63.0) * 1.1, text(0, 0, "-50%", 90, "#FFC83B", stroke="#0A1C54", sw=10), rot=-8))
    if 64.22 <= t < 67.08:
        x, y = SU(200, 300)
        aura = 1 - cl((t - 65.12) / .25)
        scr.append(glow(x, y, 420 + 30 * math.sin(t * 4), .55 * aura) + (sparkles(x, y, t, 64.22, 300, 10, 61) if aura > .5 else ""))
        if t > 65.12:
            k_ = cl((t - 65.12) / .7)
            rnd = random.Random(4)
            for i in range(9):
                a = rnd.uniform(0, 6.28); d = 60 + 260 * eio(k_)
                scr.append(f'<circle cx="{x + math.cos(a)*d:.1f}" cy="{y + math.sin(a)*d*.7:.1f}" r="{(40 + 30*rnd.random())*(1-k_*.4):.1f}" fill="#FFFFFF" opacity="{.9*(1-k_):.2f}"/>')
        scr.append(G(860, 720, pop(t, 65.76), stopwatch((t - 65.76) * 300, "5 MIN")))
        scr.append(G(930, 650, pop(t, 66.0) * .7, xmark()))
        scr.append(pill(540, 1190, pop(t, 64.3), "RECLAMA...", "#7B4CE0", 44))
    # CTA
    if t >= 67.08:
        s = eback((t - 67.08) / .35)
        band = ('<rect x="-470" y="-62" width="940" height="124" rx="22" fill="#FFC83B" stroke="#FFFFFF" stroke-width="7"/>'
                + text(0, 0, "SIGA A TIA NASTÁCIA", 62, "#0A1C54"))
        scr.append(G(540, 196, s, band, rot=-2))
        if t > 69.7:
            rnd = random.Random(8); out = ""
            for i in range(70):
                x0 = rnd.uniform(0, 1080); vy = rnd.uniform(500, 900); vx = rnd.uniform(-120, 120)
                tt = t - 69.7 - rnd.uniform(0, .5)
                if tt < 0: continue
                col = rnd.choice(["#FFC83B", "#E8263A", "#22AA64", "#FFFFFF", "#F07918", "#7B4CE0"])
                y = -40 + vy * tt; x = x0 + vx * tt + 25 * math.sin(tt * 6 + i)
                out += f'<rect x="-9" y="-5" width="18" height="10" fill="{col}" transform="translate({x:.1f},{y:.1f}) rotate({tt*400+i*30:.0f})"/>'
            scr.append(out)
    # ---------- montagem ----------
    fx, fy, z = c
    camT = f'translate({AX},{AY}) scale({z:.4f}) translate({-fx:.2f},{-fy:.2f})'
    mpre, mpost = man_svg(t)
    world = "" if view in ("frasco", "frasco2") else (
        f'<g transform="{camT}">{floor_world(t, walk_dx(t))}{"".join(wpre)}{mpre}{tiag}{mpost}{"".join(wpost)}</g>')
    # título fixo
    title = None
    if 2.62 <= t < 19.9: title = "O ERRO DO PERFUME"
    elif 19.9 <= t < 67.08: title = "ONDE PASSAR PERFUME"
    tt_ = ""
    if title and c[2] < 2.25:
        wt = tw(title, 40) + 56
        tt_ = (f'<rect x="{540-wt/2:.1f}" y="140" width="{wt:.1f}" height="64" rx="32" fill="#FFFFFF" stroke="#1F2730" stroke-width="3"/>'
               + text(540, 172, title, 40, "#1F2730"))
    cap = caption_at(t)
    capsvg = ""
    if cap:
        i, d, s, k = cap
        sc = 0.9 + 0.1 * eback((t - s) / 0.1, 1.2)
        wd = tw(d, 65) + 48
        capsvg = G(540, 1398, sc, f'<rect x="{-wd/2:.1f}" y="-38" width="{wd:.1f}" height="76" rx="14" fill="#FFFFFF"/>' + text(0, 0, d, 65.3, "#E4830E" if k else "#1F2730"))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}'
            f'{background(t, c)}{"".join(back)}{world}{"".join(scr)}<rect width="1080" height="1920" fill="url(#vig)"/>{tt_}{capsvg}</svg>')

def render(n):
    svg = frame(n).encode()
    return subprocess.run(["rsvg-convert", "-f", "png"], input=svg, capture_output=True, check=True).stdout

# ---------------- áudio ----------------
SR = 48000
def sfx_bank():
    rng = np.random.default_rng(1)
    from scipy.signal import butter, sosfilt
    def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x)
    def hp(x, f): return sosfilt(butter(2, f, "highpass", fs=SR, output="sos"), x)
    def lp(x, f): return sosfilt(butter(2, f, "lowpass", fs=SR, output="sos"), x)
    def tl(d): return np.arange(int(d * SR)) / SR
    def sine_sweep(f0, f1, d, curve=1.0):
        t = tl(d); f = f0 + (f1 - f0) * (t / d) ** curve
        return np.sin(2 * np.pi * np.cumsum(f) / SR)
    B = {}
    t = tl(0.9); B["boom"] = sine_sweep(110, 38, .9, .4) * np.exp(-t * 5) + lp(rng.normal(0, 1, len(t)), 300) * np.exp(-t * 25) * .6
    n = rng.normal(0, 1, int(.4 * SR)); t = tl(.4)
    env = np.sin(np.pi * t / .4) ** 2
    w = np.concatenate([bp(n[i:i + 2400], 300 + 3000 * i / len(n), 900 + 6000 * i / len(n)) for i in range(0, len(n), 2400)])
    B["whoosh"] = w[:len(env)] * env
    t = tl(.09); B["pop"] = sine_sweep(900, 320, .09, .5) * np.exp(-t * 40)
    t = tl(.8); B["ding"] = (np.sin(2 * np.pi * 1318 * t) + .5 * np.sin(2 * np.pi * 2637 * t) + .25 * np.sin(2 * np.pi * 3950 * t)) * np.exp(-t * 6)
    t = tl(.32); B["buzz"] = lp(np.sign(np.sin(2 * np.pi * 120 * t)) + .5 * np.sign(np.sin(2 * np.pi * 181 * t)), 1600) * np.minimum(1, (.32 - t) * 30)
    t = tl(1.0); cr = hp(rng.normal(0, 1, len(t)), 3000) * (rng.random(len(t)) > .992) * 4 + hp(rng.normal(0, 1, len(t)), 5000) * .3
    B["sizzle"] = cr * np.minimum(1, t * 10) * np.exp(-t * 1.5)
    t = tl(2.6); chirp = np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 30 * t) > 0) * ((t * 2.2) % 1 < .28)
    B["crickets"] = chirp * np.minimum(1, t * 3) * np.minimum(1, (2.6 - t) * 2)
    t = tl(.3); B["spray"] = hp(rng.normal(0, 1, len(t)), 3500) * np.minimum(1, t * 80) * np.exp(-t * 5)
    t = tl(1.0); sh = np.zeros(len(t))
    for k in range(14):
        st = rng.uniform(0, .5); f = rng.uniform(2500, 6000); tt = np.clip(t - st, 0, None)
        sh += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 9) * (t > st)
    B["shimmer"] = sh
    t = tl(1.0); B["riser"] = (sine_sweep(200, 1400, 1.0, 2) * .5 + bp(rng.normal(0, 1, len(t)), 1500, 5000) * .5) * (t / 1.0) ** 2
    t = tl(.04); B["tick"] = hp(rng.normal(0, 1, len(t)), 2000) * np.exp(-t * 150)
    t = tl(.5); B["boing"] = np.sin(2 * np.pi * np.cumsum(300 + 120 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 4) + 200 * t) / SR) * np.exp(-t * 6)
    t = tl(.6)
    sc = bp(rng.normal(0, 1, len(t)), 400, 3000) * np.abs(np.sin(2 * np.pi * 3.5 * t)) ** .5
    B["scratch"] = sc * np.exp(-t * 3) + .5 * sine_sweep(900, 150, .6, .7) * np.exp(-t * 4)
    def tone(f, d, vib=0):
        tt = tl(d); ph = 2 * np.pi * np.cumsum(f * (1 + vib * np.sin(2 * np.pi * 5.5 * tt))) / SR
        s = sum(np.sin(k * ph) / k for k in range(1, 8))
        return lp(s, 1800) * np.minimum(1, tt * 30) * np.minimum(1, (d - tt) * 12)
    B["wahwah"] = np.concatenate([tone(311, .28), tone(277, .55, .02)])
    fan = np.zeros(int(1.2 * SR))
    for k, (f, st) in enumerate(((523, 0), (659, .1), (784, .2), (1046, .3))):
        x = tone(f, 1.2 - st) * (1 if k < 3 else 1.2); i0 = int(st * SR); fan[i0:i0 + len(x)] += x
    B["fanfare"] = fan * np.exp(-np.arange(len(fan)) / SR * 1.2)
    t = tl(.6); B["confetti"] = hp(rng.normal(0, 1, len(t)), 1500) * np.exp(-t * 18) + .3 * hp(rng.normal(0, 1, len(t)), 4000) * (rng.random(len(t)) > .995) * 3
    t = tl(.6); B["poof"] = lp(rng.normal(0, 1, len(t)), 1200) * np.exp(-t * 7) + .7 * sine_sweep(90, 40, .6) * np.exp(-t * 8)
    t = tl(1.3); tk = np.zeros(len(t))
    for k in range(5):
        i0 = int(k * .26 * SR); c_ = B["tick"] * (1 if k % 2 else .7); tk[i0:i0 + len(c_)] += c_
    B["ticktock"] = tk
    t = tl(.45); B["rub"] = bp(rng.normal(0, 1, len(t)), 800, 4000) * np.abs(np.sin(2 * np.pi * 5.5 * t))
    t = tl(.3); B["hit"] = sine_sweep(160, 50, .3, .5) * np.exp(-t * 12) + bp(rng.normal(0, 1, len(t)), 2000, 8000) * np.exp(-t * 40) * .4
    t = tl(.09); B["step"] = bp(rng.normal(0, 1, len(t)), 300, 3000) * np.exp(-t * 60) + .6 * np.sin(2 * np.pi * 110 * t) * np.exp(-t * 50)
    t = tl(.22); B["sniff"] = bp(rng.normal(0, 1, len(t)), 1200, 6000) * np.sin(np.pi * t / .22) ** 2
    t = tl(.12); B["blip"] = sine_sweep(500, 1400, .12) * np.exp(-t * 15)
    return B

SFX = [(0.0, "boom", -6), (0.02, "whoosh", -10)] + [(0.38 + i * .08, "tick", -10) for i in range(10)] + [
    (1.24, "pop", -10), (1.75, "spray", -9), (2.3, "spray", -9), (2.62, "whoosh", -12), (2.92, "boing", -10), (3.24, "boing", -9),
    (3.8, "pop", -12), (5.14, "whoosh", -12), (6.0, "crickets", -14), (9.12, "scratch", -9), (9.62, "spray", -10), (10.82, "buzz", -12),
    (12.12, "buzz", -12), (12.98, "whoosh", -14), (13.25, "shimmer", -14), (14.92, "sizzle", -10), (15.74, "whoosh", -12),
    (17.5, "sizzle", -12), (18.4, "pop", -12), (18.52, "pop", -12), (18.64, "pop", -12), (19.9, "whoosh", -10), (19.95, "shimmer", -12)] + [
    (21.04 + i * .16, "ding", -16 + i) for i in range(5)] + [(22.94, "shimmer", -11), (23.88, "riser", -14)] + [
    x for ts in (24.88, 30.52, 35.76, 41.86, 49.92) for x in ((ts, "hit", -8), (ts + .05, "ding", -14))] + [
    (25.9, "shimmer", -13), (27.82, "whoosh", -11), (28.0, "shimmer", -12), (31.7, "shimmer", -13), (34.58, "boing", -10),
    (34.7, "ding", -16), (36.82, "shimmer", -13), (38.25, "rub", -12), (38.68, "buzz", -12), (39.6, "ding", -11), (42.8, "shimmer", -13),
    (44.34, "pop", -11), (45.45, "spray", -11), (46.54, "blip", -12), (46.7, "blip", -12), (48.44, "buzz", -12), (51.16, "shimmer", -12),
    (51.3, "blip", -12), (52.78, "ding", -11), (54.7, "pop", -13), (56.3, "whoosh", -12), (56.42, "pop", -12), (57.42, "ticktock", -12),
    (58.5, "pop", -12), (59.7, "pop", -12), (60.6, "whoosh", -10), (61.6, "pop", -12), (62.3, "whoosh", -12), (62.5, "spray", -9),
    (62.85, "spray", -9), (63.2, "spray", -9), (63.55, "spray", -8), (63.0, "pop", -12), (64.22, "whoosh", -12), (65.12, "poof", -9),
    (65.76, "ticktock", -14), (66.0, "buzz", -15), (66.42, "wahwah", -9), (67.08, "whoosh", -11), (69.55, "whoosh", -11),
    (69.7, "confetti", -9), (69.72, "fanfare", -13)] + [
    (5.3 + i * .45, "step", -17) for i in range(8)] + [(32.64 + i * .45, "step", -16) for i in range(3)] + [
    (33.86, "whoosh", -17), (34.5, "sniff", -12), (34.78, "sniff", -12), (35.05, "sniff", -13)]

def music(n):
    rng = np.random.default_rng(5)
    from scipy.signal import butter, sosfilt
    lp = lambda x, f: sosfilt(butter(2, f, "lowpass", fs=SR, output="sos"), x)
    hp = lambda x, f: sosfilt(butter(2, f, "highpass", fs=SR, output="sos"), x)
    L = np.zeros(n); R = np.zeros(n)
    bpm = 122; bt = 60 / bpm
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [(62, 65, 69), (58, 62, 65), (65, 69, 72), (60, 64, 67)]  # Dm Bb F C
    roots = [38, 34, 41, 36]
    def add(buf, x, i0):
        i0 = int(i0)
        if i0 >= n: return
        x = x[:n - i0]; buf[i0:i0 + len(x)] += x
    tt = lambda d: np.arange(int(d * SR)) / SR
    t = tt(.3); kick = np.sin(2 * np.pi * np.cumsum(45 + 80 * np.exp(-t * 30)) / SR) * np.exp(-t * 9)
    t = tt(.18); clap = hp(rng.normal(0, 1, len(t)), 900) * np.exp(-t * 22)
    t = tt(.05); hat = hp(rng.normal(0, 1, len(t)), 7000) * np.exp(-t * 90)
    def pluck(f, d=.35):
        t = tt(d); s = np.zeros(len(t))
        for det in (-.004, .004):
            ph = (f * (1 + det) * t) % 1; s += 2 * ph - 1
        return lp(s, 2400) * np.exp(-t * 9) * np.minimum(1, t * 200)
    def mar(f, d=.5):
        t = tt(d); return (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 20)) * np.exp(-t * 7)
    beats = int(n / SR / bt) + 2
    duck = np.ones(n)
    for b in range(beats):
        i0 = b * bt * SR
        bar = (b // 4) % 4; pos = b % 4
        add(L, kick * .9, i0); add(R, kick * .9, i0)
        a = int(i0); m = min(n, a + int(.25 * SR))
        if a < n: duck[a:m] = 1 - .45 * np.exp(-np.arange(m - a) / SR / .09)
        if pos in (1, 3): add(L, clap * .35, i0); add(R, clap * .45, i0)
        add(R, hat * .25, i0 + bt * SR / 2); add(L, hat * .12, i0 + bt * SR / 2)
        bf = hz(roots[bar]); t = tt(bt / 2 * .9)
        bass = (np.sin(2 * np.pi * bf * t) + .3 * np.sin(4 * np.pi * bf * t)) * np.minimum(1, t * 300) * np.exp(-t * 4)
        add(L, bass * .55, i0 + bt * SR / 2); add(R, bass * .55, i0 + bt * SR / 2)
        if pos in (1, 3) or (pos == 2 and b % 8 == 6):
            for k_, m_ in enumerate(chords[bar]):
                p = pluck(hz(m_)) * .16
                add(L if k_ % 2 else R, p, i0 + bt * SR / 2); add(R if k_ % 2 else L, p * .6, i0 + bt * SR / 2 + 240)
        if b % 2 == 0:
            arp = chords[bar][(b // 2) % 3] + 12
            add(L, mar(hz(arp)) * .1, i0 + bt * SR * .75); add(R, mar(hz(arp)) * .14, i0 + bt * SR * .75)
    # pad suave
    t = np.arange(n) / SR
    for bar in range(int(n / SR / (4 * bt)) + 1):
        i0 = int(bar * 4 * bt * SR); d = int(4 * bt * SR); seg = np.arange(d) / SR
        env = np.minimum(1, seg * 4) * np.minimum(1, (4 * bt - seg) * 4)
        pad = sum(np.sin(2 * np.pi * hz(m_ - 12) * seg) for m_ in chords[bar % 4]) * env * .05
        add(L, pad, i0); add(R, pad, i0)
    L *= np.where(duck < 1, duck, 1) ** .6; R *= np.where(duck < 1, duck, 1) ** .6
    fade = np.ones(n); f = int(.5 * SR); fade[-f:] = np.linspace(1, 0, f)
    return lp(L, 9000) * fade, lp(R, 9000) * fade

def build_audio(path):
    import pyloudnorm as pyln
    n = int(DUR * SR)
    v = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", MP3, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).astype(np.float64)
    voice = np.zeros(n); voice[:min(n, len(v))] = v[:n]
    meter = pyln.Meter(SR)
    lv = meter.integrated_loudness(voice)
    act = voice[np.abs(voice) > 0.02]; vrms = np.sqrt(np.mean(act ** 2))
    mL, mR = music(n)
    lm = meter.integrated_loudness(np.stack([mL, mR], 1))
    g = 10 ** ((lv - 14 - lm) / 20); mL *= g; mR *= g
    B = sfx_bank(); sL = np.zeros(n); sR = np.zeros(n)
    rng = np.random.default_rng(2)
    for ts, name, db in SFX:
        x = B[name].astype(np.float64)
        nz = x[np.abs(x) > 1e-4 * np.max(np.abs(x))]
        r = np.sqrt(np.mean(nz ** 2)) if len(nz) else 1
        x = x / r * vrms * 10 ** (db / 20)
        cap = 0.6 * np.max(np.abs(voice)) * 10 ** ((db + 6) / 20)  # efeitos esparsos não estouram o pico
        if np.max(np.abs(x)) > cap: x *= cap / np.max(np.abs(x))
        i0 = int(ts * SR); x = x[:n - i0]
        pan = rng.uniform(-.25, .25)
        sL[i0:i0 + len(x)] += x * (1 - pan); sR[i0:i0 + len(x)] += x * (1 + pan)
    L = voice + mL + sL; R = voice + mR + sR
    mix = np.stack([L, R], 1)
    f = int(.2 * SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]
    lm = meter.integrated_loudness(mix); mix *= 10 ** ((-14 - lm) / 20)
    print("voz LUFS", round(lv, 1), "mix LUFS antes limiter", round(meter.integrated_loudness(mix), 1))
    import wave
    pk = np.max(np.abs(mix)); print("pico", 20 * np.log10(pk))
    raw = path + ".f32"
    mix.astype(np.float32).tofile(raw)
    # limitador de pico real (-1 dBTP) e AAC
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", raw,
                    "-af", "alimiter=limit=0.85:attack=3:release=60:level=disabled", "-ar", str(SR), path], check=True)

if __name__ == "__main__":
    if ONLY:
        for n in map(int, ONLY.split(",")):
            open(f"f{n}.png", "wb").write(render(n))
        sys.exit()
    build_audio("mix.wav")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-", "-i", "mix.wav",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-ar", "48000", "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for i, png in enumerate(pool.imap(render, range(N), chunksize=4)):
            ff.stdin.write(png)
            if i % 300 == 0: print("quadro", i, flush=True)
    ff.stdin.close(); ff.wait()
    print("ok", OUT)
