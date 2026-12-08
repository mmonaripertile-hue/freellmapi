"""Triângulo da morte — Tia Nastácia 2D vetorial inflado.
Um único script: lê o MP3 + tempos das palavras, desenha cada quadro (Tia pelo código da skill),
sintetiza trilha e efeitos, mixa e junta tudo no ffmpeg.
Uso: python3 render.py voz.mp3 words.json saida.mp4
"""
import sys, os, json, math, random, io, subprocess
import numpy as np
from scipy.signal import lfilter, butter
from multiprocessing import Pool
from PIL import Image, ImageFont, ImageFilter
import cairosvg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tia_nastacia as tn

VOZ, WORDS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FPS, W, H, SR = 30, 1080, 1920, 48000
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
_fcache = {}


def tw(text, size):
    if size not in _fcache:
        _fcache[size] = ImageFont.truetype(FONT, size)
    return _fcache[size].getlength(text)


# ======================= ÁUDIO DA VOZ / PALAVRAS =======================
def load_audio(path, sr=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


voz = load_audio(VOZ)
words = json.load(open(WORDS))
# correções de grafia da transcrição (a fala não muda): nome da Tia e "inchaço"
fixed = []
for w, s, e in words:
    if w.lower().startswith("tianast"):
        m = (s + e) / 2
        fixed += [["Tia", s, m], ["Nastácia", m, e]]
    elif w.lower().startswith("enchaço"):
        fixed.append(["inchaço" + w[7:], s, e])
    else:
        fixed.append([w, s, e])
words = fixed
END = words[-1][2] + 1.0
NF = int(round(END * FPS))

# envelope de fala (100 Hz) -> boca abre/fecha no ritmo das sílabas e fecha nas pausas
hop = SR // 100
nfr = len(voz) // hop
rms = np.array([np.sqrt(np.mean(voz[i * hop:i * hop + int(SR * 0.025)] ** 2) + 1e-12) for i in range(nfr)])
db = 20 * np.log10(rms)
ref = np.percentile(db, 97)
env = np.clip((db - (ref - 32)) / 28, 0, 1)
sm = np.zeros_like(env)  # ataque rápido, soltura curta
for i in range(1, len(env)):
    k = 0.75 if env[i] > sm[i - 1] else 0.45
    sm[i] = sm[i - 1] + k * (env[i] - sm[i - 1])
voiced = env > 0.12
# fecha buracos menores que 0,12 s (entre sílabas a boca fica quase fechada, não some)
idx = np.where(voiced)[0]
for a, b in zip(idx[:-1], idx[1:]):
    if 1 < b - a <= 12:
        voiced[a:b] = True
slow = np.convolve(sm, np.ones(25) / 25, "same")  # gesto/aceno de cabeça


def env_at(t):
    i = int(t * 100)
    return float(sm[i]) if 0 <= i < len(sm) else 0.0


def boca_ab(t):
    i = int((t + 0.03) * 100)  # leve antecipação visual
    if i < 0 or i >= len(sm) or not voiced[i]:
        return None
    return float(min(1, sm[i] ** 0.8 * 1.15))


def slow_at(t):
    i = int(t * 100)
    return float(slow[i]) if 0 <= i < len(slow) else 0.0


def wt(i):
    return words[i][1]


# ======================= EASING / ANIMAÇÃO =======================
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, t):
    return a + (b - a) * t


def ease_io(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def out_back(x, s=1.9):
    x = clamp(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def anticip(x, s=1.4):
    """antecipação (recua um pouco) + overshoot no fim"""
    x = clamp(x)
    a = x * x * ((s + 1) * x - s)  # in-back
    return a if x < 0.5 else out_back(x)


def pop(t, t0, d=0.28):
    return out_back((t - t0) / d) if t >= t0 else 0.0


def alpha(t, t0, t1, fi=0.12, fo=0.2):
    if t < t0 or t > t1 + fo:
        return 0.0
    return clamp((t - t0) / fi) * clamp((t1 + fo - t) / fo)


def kick(t, t0, f=11, dmp=7):
    """impulso amortecido (punch com overshoot)"""
    if t < t0:
        return 0.0
    x = t - t0
    return math.exp(-dmp * x) * math.sin(f * x * 2)


def window(t, a, b):
    return a <= t < b


# ======================= CÂMERA =======================
WIDE = (200, 470, 1.30)
CTA = (200, 410, 1.36)
MED = (200, 300, 2.45)
FACE = (200, 205, 6.1)
# (início, duração, alvo, easing); duração 0 = corte seco
MOVES = [
    (0.00, 0, (214, 224, 10.5), None),
    (0.00, 1.4, (212, 220, 8.6), ease_io),
    (1.56, 0.42, (200, 214, 5.6), anticip),      # puxa para o rosto: triângulo
    (3.06, 6.4, (200, 345, 1.9), ease_io),         # 1ª CTA: zoom-out lento e contínuo (mesma cena)
    (9.62, 0.6, FACE, ease_io),                    # volta suave para o rosto
    (13.5, 1.6, (200, 214, 6.5), ease_io),
    (15.62, 0.45, (205, 222, 7.2), out_back),       # veias perto do nariz
    (18.0, 0.5, (200, 194, 6.6), out_back),        # olhos
    (19.9, 0.55, (200, 170, 5.0), anticip),        # cérebro
    (22.55, 0.4, (208, 214, 6.6), out_back),       # espremer
    (25.6, 0.9, (204, 196, 5.4), ease_io),         # bactérias sobem
    (28.4, 0.6, (200, 182, 5.1), ease_io),
    (31.5, 0.35, (200, 186, 5.9), out_back),       # inchaço
    (35.05, 0, MED, None),                         # corte: fatal
    (37.2, 0.25, (200, 270, 2.9), out_back),
    (38.0, 0, WIDE, None),                         # gráfico antes/hoje (Tia fora)
    (45.8, 0, (206, 212, 6.3), None),              # o que fazer
    (48.7, 0.4, (208, 218, 6.9), out_back),
    (52.1, 0, MED, None),
    (54.9, 0.4, (210, 255, 3.0), out_back),        # febre
    (55.9, 0.4, MED, out_back),
    (57.7, 0, CTA, None),
]


def precompute_camera():
    cams = []
    state = list(MOVES[0][2])
    starts = {}
    for n in range(NF):
        t = n / FPS
        st = list(MOVES[0][2])
        for k, (t0, d, tgt, ez) in enumerate(MOVES):
            if t < t0:
                break
            if k not in starts:
                starts[k] = list(st)
            if d == 0:
                st = list(tgt)
            else:
                p = (t - t0) / d
                e = ez(p)
                if p < 1:
                    st = [lerp(starts[k][0], tgt[0], e), lerp(starts[k][1], tgt[1], e),
                          starts[k][2] * (tgt[2] / starts[k][2]) ** e]
                else:
                    st = list(tgt)
        cams.append(st)
    return cams


PUNCH = [14.58, 21.74, 23.1, 30.64, 31.96, 37.26, 46.56, 55.98, 60.36]


def camera(n, cams):
    t = n / FPS
    cx, cy, z = cams[n]
    z *= 1 + sum(0.03 * math.sin(math.pi * (t - p) / 0.4) ** 2 for p in PUNCH if 0 <= t - p < 0.4)
    return cx, cy, z, 0.0, 0.0


# ======================= TIA (pelo código da skill) =======================
# ÚNICA adaptação: boca de perfil animada (a skill só tem boca em O fixa de lado).
_SIDE_AB = [None]
_boca_orig = tn.boca


def _boca_perfil(x, y, expressao, w=10):
    ab = _SIDE_AB[0]
    if expressao != "falando":
        return _boca_orig(x, y, expressao, w)
    if ab is None:  # calada de perfil: sorriso curto da skill
        return _boca_orig(x, y, "feliz", w)
    ry = 1.8 + 7.2 * ab
    rx = 5.5 + 1.5 * ab
    return (f'<ellipse cx="{x - 1:.1f}" cy="{y + 2:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{tn.C["boca"]}"/>'
            f'<ellipse cx="{x - 1:.1f}" cy="{y + 2 + ry * 0.45:.1f}" rx="{rx * 0.55:.1f}" ry="{ry * 0.35:.1f}" fill="#B5443A" opacity="{0.9 * ab:.2f}"/>')


tn.boca = _boca_perfil


def tia_inner(vista, pose, expr, ab):
    if vista == "lado":
        _SIDE_AB[0] = ab
        s = tn.tia_svg("lado", pose, "falando")
    elif vista == "frente":
        e = expr if expr == "satisfeita" else ("falando" if ab is not None else "feliz")
        s = tn.tia_svg("frente", pose, e, abertura=ab)
    else:
        s = tn.tia_svg("costas", pose)
    return s[s.index(">") + 1:s.rindex("</svg>")]


def blink(t):
    for b in [1.2, 4.6, 8.1, 11.7, 16.9, 20.8, 24.4, 28.9, 33.0, 36.4, 46.9, 50.2, 53.6, 58.9, 62.7]:
        if b <= t < b + 0.13:
            return True
    return False


def mix_pose(a, b, w):
    return {k: lerp(a.get(k, 0), b.get(k, 0), w) for k in set(a) | set(b)}


def ramp(t, t0, t1, din=0.3, dout=0.35, fn=out_back):
    """peso 0->1->0 para uma pose especial (com overshoot na entrada)"""
    if t < t0 or t > t1 + dout:
        return 0.0
    if t < t0 + din:
        return fn((t - t0) / din)
    if t <= t1:
        return 1.0
    return 1 - ease_io((t - t1) / dout)


def talk_front(t):
    s = slow_at(t)
    return dict(ombro_e=11 + 1.5 * math.sin(t * 0.8) + 3 * s, cotovelo_e=22 + 6 * math.sin(t * 0.7 + 0.5) * (0.5 + s),
                ombro_d=11 + 1.5 * math.sin(t * 0.75 + 1.3) + 3 * s, cotovelo_d=24 + 6 * math.sin(t * 0.65 + 2) * (0.5 + s),
                perna_e=3, perna_d=3)


BICEPS = dict(ombro_e=90, cotovelo_e=95, ombro_d=90, cotovelo_d=95, perna_e=5, perna_d=5)
SUSTO = dict(ombro_e=32, cotovelo_e=140, ombro_d=32, cotovelo_d=140, perna_e=4, perna_d=4)
ACENO = dict(ombro_e=10, cotovelo_e=10, ombro_d=150, cotovelo_d=20, perna_e=3, perna_d=3)
APONTA = dict(ombro_e=12, cotovelo_e=20, ombro_d=128, cotovelo_d=-15, perna_e=3, perna_d=3)


def tia_state(t):
    """devolve (vista, pose, expr, tx, ty, escala_x) ou None"""
    ab = boca_ab(t)
    expr = "satisfeita" if blink(t) else "feliz"
    if t < 35.05 or 45.8 <= t < 52.1:
        return "frente", talk_front(t), expr, 0, 0, 1, ab
    if 35.05 <= t < 38.0:
        p = mix_pose(talk_front(t), SUSTO, ramp(t, 36.9, 38.5, 0.25))
        return "frente", p, expr, 0, 0, 1, ab
    if 52.1 <= t < 57.7:
        return "frente", talk_front(t), expr, 0, 0, 1, ab
    if t >= 57.7:
        p = talk_front(t)
        p = mix_pose(p, APONTA, ramp(t, 59.9, 61.0, 0.3))
        p = mix_pose(p, BICEPS, ramp(t, 61.75, 99, 0.32))
        return "frente", p, expr, 0, 0, 1, ab
    return None


def tia_group(t, st):
    vista, pose, expr, tx, ty, sx, ab = st
    inner = tia_inner(vista, pose, expr, ab)
    # Tia firme: sem respiração, balanço ou aceno de cabeça (só boca, piscadas e gestos lentos)
    return f'<g transform="translate({tx:.1f},{ty:.1f}) translate(200,850) scale({sx:.3f},1) translate(-200,-850)">{inner}</g>'


def HW(lx, ly):
    """cabeça de frente: coordenada local -> mundo"""
    return 200 + 1.3 * lx, 187 + 1.3 * ly


# ======================= OVERLAYS NO MUNDO (rosto) =======================
PIMPLE = HW(6, 23)
APEX, CL, CR = HW(0, 9), HW(-16, 43), HW(16, 43)


def catmull(pts, n=14):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            u = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u * u +
                                    (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * u ** 3) for j in range(2)))
    out.append(pts[-1])
    return out


VEIA_D = catmull([CR, HW(13, 28), HW(10, 12), HW(12, -2), HW(24, -10), HW(14, -18), HW(0, -20)])
VEIA_E = catmull([CL, HW(-13, 28), HW(-10, 12), HW(-12, -2), HW(-24, -10), HW(-14, -18), HW(0, -20)])
BACT = catmull([PIMPLE, HW(10, 16), HW(10, 8), HW(12, -2), HW(24, -10), HW(14, -18), HW(0, -20)])
BACT_E = catmull([HW(0, -20), HW(-14, -18), HW(-24, -10), HW(-12, -2)])
CAV = HW(0, -20)


def plen(pts):
    return sum(math.dist(a, b) for a, b in zip(pts[:-1], pts[1:]))


def path_at(pts, u):
    L = plen(pts) * clamp(u)
    for a, b in zip(pts[:-1], pts[1:]):
        d = math.dist(a, b)
        if L <= d:
            return lerp(a[0], b[0], L / d if d else 0), lerp(a[1], b[1], L / d if d else 0)
        L -= d
    return pts[-1]


def poly(pts):
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def draw_vein(pts, prog, col, wid, op=1.0, t=0):
    L = plen(pts)
    d = poly(pts)
    return (f'<path d="{d}" fill="none" stroke="#0A1C54" stroke-width="{wid + 1.6}" stroke-linecap="round" stroke-dasharray="{L * prog:.1f} 999" opacity="{op:.2f}"/>'
            f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{wid}" stroke-linecap="round" stroke-dasharray="{L * prog:.1f} 999" opacity="{op:.2f}"/>'
            f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="{wid * 0.3:.2f}" stroke-dasharray="1.2 3.5" stroke-dashoffset="{-t * 14:.1f}" '
            f'opacity="{0.8 * op * (1 if prog >= 1 else 0):.2f}"/>')


def espinha(t, squash=0.0, red=1.0):
    x, y = PIMPLE
    pul = 1 + 0.08 * math.sin(t * 9)
    sx, sy = (1 + 0.5 * squash) * pul, (1 - 0.35 * squash) * pul
    return (f'<g transform="translate({x:.2f},{y:.2f}) scale({sx:.3f},{sy:.3f})">'
            f'<circle r="7" fill="#E8263A" opacity="{0.35 * red:.2f}"/>'
            f'<circle r="4.6" fill="#E04B3A" stroke="#7A140C" stroke-width="0.9"/>'
            f'<circle cx="-0.6" cy="-0.9" r="2.1" fill="#FFF3C8"/><circle cx="-1.3" cy="-1.6" r="0.7" fill="#FFFFFF"/></g>')


def braco_mundo(base, alvo, cores=None, esc=1.0):
    """antebraço + punho da skill (mão de frente), saindo de base até alvo"""
    cores = cores or (tn.C["pele"], tn.C["pele_sombra"], tn.C["pele_brilho"])
    dx, dy = alvo[0] - base[0], alvo[1] - base[1]
    a = math.degrees(math.atan2(dx, dy))
    L = math.hypot(dx, dy) / esc - 20
    return (f'<g transform="translate({base[0]:.1f},{base[1]:.1f}) scale({esc})">'
            + tn.peca(0, 0, a, L, *tn.BRACO, cores, brilhos=((0.5, 0.45),))
            + tn.mao_frente(*tn._pt(0, 0, a, L), a, cores) + '</g>')


def bacteria(x, y, t, k, r=3.6):
    wob = 1 + 0.12 * math.sin(t * 14 + k)
    return (f'<g transform="translate({x:.2f},{y:.2f}) rotate({12 * math.sin(t * 6 + k):.1f}) scale({wob:.3f},{2 - wob:.3f})">'
            f'<circle r="{r}" fill="#5BC236" stroke="#1F5E12" stroke-width="0.8"/>'
            f'<circle cx="{-r * 0.8}" cy="{r * 0.3}" r="{r * 0.35}" fill="#5BC236" stroke="#1F5E12" stroke-width="0.6"/>'
            f'<circle cx="{r * 0.75}" cy="{-r * 0.5}" r="{r * 0.3}" fill="#5BC236" stroke="#1F5E12" stroke-width="0.6"/>'
            f'<circle cx="{-r * 0.3}" cy="{-r * 0.15}" r="{r * 0.28}" fill="#fff"/><circle cx="{r * 0.35}" cy="{-r * 0.15}" r="{r * 0.28}" fill="#fff"/>'
            f'<circle cx="{-r * 0.25}" cy="{-r * 0.1}" r="{r * 0.13}" fill="#111"/><circle cx="{r * 0.4}" cy="{-r * 0.1}" r="{r * 0.13}" fill="#111"/>'
            f'<path d="M{-r * 0.6},{-r * 0.55} L{-r * 0.05},{-r * 0.35} M{r * 0.7},{-r * 0.55} L{r * 0.15},{-r * 0.35}" stroke="#111" stroke-width="0.6" stroke-linecap="round"/>'
            f'<path d="M{-r * 0.3},{r * 0.4} Q0,{r * 0.7} {r * 0.35},{r * 0.4}" fill="none" stroke="#111" stroke-width="0.5"/></g>')


def cerebro(op, t):
    x, y = HW(0, -60)
    s = 1 + 0.015 * math.sin(t * 3)
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" opacity="{op:.2f}">'
            f'<path d="M-70,10 Q-78,-22 -50,-34 Q-36,-52 -10,-44 Q0,-54 14,-46 Q40,-56 54,-34 Q80,-24 72,8 Q74,30 48,32 Q20,40 0,30 Q-24,40 -48,32 Q-74,30 -70,10 Z" '
            f'fill="#E58AA6" stroke="#8E2E52" stroke-width="2.4"/>'
            f'<path d="M0,-44 Q-6,-8 0,28" fill="none" stroke="#8E2E52" stroke-width="2"/>'
            f'<path d="M-52,-14 Q-40,-24 -30,-12 Q-20,0 -34,8 M-58,14 Q-46,4 -36,18 M26,-30 Q38,-20 30,-8 Q22,4 36,10 M44,-14 Q56,-4 50,10 M-22,-32 Q-14,-20 -24,-12 M14,-20 Q8,-8 18,0" '
            f'fill="none" stroke="#B4507A" stroke-width="1.8" stroke-linecap="round"/>'
            f'<ellipse cx="-30" cy="-26" rx="12" ry="5" fill="#FFFFFF" opacity="0.35"/></g>')


def inchaco(t, t0):
    s = pop(t, t0, 0.4)
    if s <= 0:
        return ""
    out = ""
    for lx in (-22, 22):
        x, y = HW(lx, 4)
        w = s * (1 + 0.05 * math.sin(t * 7 + lx))
        out += (f'<g transform="translate({x:.1f},{y:.1f}) scale({w:.3f})">'
                f'<ellipse rx="19" ry="15" fill="#F08A3C" opacity="0.78" stroke="#B5501A" stroke-width="1.6"/>'
                f'<ellipse cx="-5" cy="-6" rx="7" ry="3" fill="#FFD2A0" opacity="0.8"/></g>')
    return out


def zigue(x, y, t, s=1.0, col="#FFFFFF"):
    o = ""
    for k, (dx, dy, r) in enumerate([(-1, -1, -30), (1, -1, 30), (1.2, 0.2, 75)]):
        jit = 1.5 * math.sin(t * 25 + k)
        o += (f'<g transform="translate({x + dx * 30 * s + jit:.1f},{y + dy * 26 * s:.1f}) rotate({r}) scale({s})">'
              f'<path d="M-12,0 L-6,-6 L0,0 L6,-6 L12,0" fill="none" stroke="#0A1C54" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
              f'<path d="M-12,0 L-6,-6 L0,0 L6,-6 L12,0" fill="none" stroke="{col}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return o


def compressa(t, t0, t1):
    if t < t0 or t > t1 + 0.4:
        return ""
    x, y = PIMPLE
    p = anticip((t - t0) / 0.4)
    q = ease_io((t - t1) / 0.35) if t > t1 else 0
    ox = (1 - p) * 120 + q * 140
    s = ""
    for k in range(3):
        ph = (t * 0.9 + k / 3) % 1
        s += (f'<path d="M{-10 + k * 10},{-12 - ph * 26} q-4,-5 0,-10 q4,-5 0,-10" fill="none" stroke="#FFFFFF" stroke-width="1.8" '
              f'stroke-linecap="round" opacity="{math.sin(ph * math.pi) * 0.9:.2f}"/>')
    return (f'<g transform="translate({x + ox:.1f},{y:.1f}) rotate({-8 + 3 * math.sin(t * 2):.1f})">'
            f'<rect x="-24" y="-14" width="48" height="28" rx="6" fill="#9FD3F5" stroke="#0A1C54" stroke-width="1.8"/>'
            f'<path d="M-24,-5 L24,-5 M-24,4 L24,4" stroke="#5FA8DB" stroke-width="2.4"/>'
            f'<rect x="-20" y="-11" width="14" height="4" rx="2" fill="#FFFFFF" opacity="0.6"/>{s}</g>')


def adesivo(t, t0):
    if t < t0:
        return ""
    x, y = PIMPLE
    s = pop(t, t0, 0.3)
    drop = (1 - ease_out((t - t0) / 0.18)) * -30
    return (f'<g transform="translate({x:.1f},{y + drop:.1f}) scale({s:.3f},{s * (1 + 0.15 * kick(t, t0 + 0.18)):.3f})">'
            f'<circle r="8.5" fill="#F3D9BA" opacity="0.95" stroke="#B88E62" stroke-width="1.2"/>'
            f'<circle r="5.5" fill="none" stroke="#E2C29C" stroke-width="1" stroke-dasharray="1.5 1.5"/>'
            f'<ellipse cx="-3" cy="-3.5" rx="2.6" ry="1.3" fill="#FFFFFF" opacity="0.8"/></g>')


def termometro(t, t0):
    if t < t0:
        return ""
    s = pop(t, t0, 0.35)
    lvl = ease_io((t - t0 - 0.2) / 1.0)
    x, y = 268, 226
    return (f'<g transform="translate({x},{y}) rotate({24 + 4 * math.sin(t * 3):.1f}) scale({s:.3f})">'
            f'<rect x="-7" y="-60" width="14" height="70" rx="7" fill="#FFFFFF" stroke="#0A1C54" stroke-width="2.6"/>'
            f'<circle cx="0" cy="14" r="11" fill="#E8263A" stroke="#0A1C54" stroke-width="2.6"/>'
            f'<rect x="-3" y="{10 - 64 * lvl:.1f}" width="6" height="{64 * lvl + 4:.1f}" rx="3" fill="#E8263A"/>'
            f'<path d="M3,-50 L7,-50 M3,-38 L7,-38 M3,-26 L7,-26 M3,-14 L7,-14" stroke="#0A1C54" stroke-width="1.6"/></g>')


def tontura(t, t0, t1):
    a = alpha(t, t0, t1)
    if a <= 0:
        return ""
    x, y = HW(0, -40)
    o = f'<g opacity="{a:.2f}">'
    for k in range(4):
        ang = t * 4 + k * math.pi / 2
        sx, sy = x + 62 * math.cos(ang), y + 14 * math.sin(ang)
        o += (f'<g transform="translate({sx:.1f},{sy:.1f}) rotate({t * 200 % 360:.0f})">'
              f'<path d="M0,-9 L2.6,-2.6 L9,0 L2.6,2.6 L0,9 L-2.6,2.6 L-9,0 L-2.6,-2.6 Z" fill="#FFC83B" stroke="#0A1C54" stroke-width="1.5"/></g>')
    return o + "</g>"


def mundo_overlays(t):
    o = []
    # ---- gancho: espinha + mão espremendo + triângulo piscando
    if t < 9.62:
        sq = 0
        for t0 in (0.34, 0.62, 0.9):
            sq = max(sq, math.exp(-12 * max(0, t - t0)) * (1 if t >= t0 else 0))
        o.append(espinha(t, sq))
        p = ease_out(t / 0.3)
        far = (1 - p) * 60
        base = (PIMPLE[0] + 70 + far, PIMPLE[1] + 120 + far)
        alvo = (PIMPLE[0] + 24 - 6 * sq, PIMPLE[1] + 20 - 6 * sq)
        if t < 1.5:
            o.append(braco_mundo(base, alvo))
        elif t < 1.82:
            q = ease_io((t - 1.5) / 0.3)
            o.append(braco_mundo((base[0] + 80 * q, base[1] + 120 * q), (alvo[0] + 80 * q, alvo[1] + 120 * q)))
        if t >= 1.6:
            a = alpha(t, 1.6, 2.9) * (0.55 + 0.35 * (math.sin(t * 16) > 0))
            o.append(f'<path d="M{APEX[0]},{APEX[1]} L{CR[0]},{CR[1]} L{CL[0]},{CL[1]} Z" fill="#E8263A" fill-opacity="{0.35 * a:.2f}" '
                     f'stroke="#E8263A" stroke-width="3" stroke-dasharray="6 4" stroke-linejoin="round" opacity="{a:.2f}"/>')
    # ---- triângulo da morte
    if 10.3 <= t < 35.05:
        o.append(espinha(t, 0, 0.7))
        a = alpha(t, 10.9, 35.0)
        pts = [(APEX, wt(32)), (CL, wt(35)), (CR, wt(36))]
        for (x, y), t0 in pts:
            s = pop(t, t0, 0.3)
            if s > 0:
                o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4.2 * s:.2f}" fill="#FFC83B" stroke="#0A1C54" stroke-width="1.6"/>')
        dl = clamp((t - wt(35)) / 0.5)
        dl2 = clamp((t - wt(36) - 0.1) / 0.5)
        dl3 = clamp((t - 13.2) / 0.5)
        segs = [(APEX, CL, dl), (APEX, CR, dl2), (CL, CR, dl3)]
        for (a1, b1, p) in segs:
            if p > 0:
                ex, ey = lerp(a1[0], b1[0], p), lerp(a1[1], b1[1], p)
                o.append(f'<path d="M{a1[0]:.1f},{a1[1]:.1f} L{ex:.1f},{ey:.1f}" stroke="#E8263A" stroke-width="2.6" stroke-dasharray="5 3" stroke-linecap="round"/>')
        if t >= wt(41):
            fa = 0.22 + 0.16 * math.sin(t * 8) if t < 15.6 else 0.12
            o.append(f'<path d="M{APEX[0]},{APEX[1]} L{CR[0]},{CR[1]} L{CL[0]},{CL[1]} Z" fill="#E8263A" fill-opacity="{fa:.2f}" stroke="#E8263A" stroke-width="2.6" stroke-linejoin="round"/>')
        # veias, olhos, cavidade, cérebro
        if t >= 15.66:
            pv = ease_io((t - 15.75) / 2.3)
            o.append(draw_vein(VEIA_D, pv, "#3D63D8", 4.2, 1, t))
            o.append(draw_vein(VEIA_E, pv, "#3D63D8", 4.2, 1, t))
        if t >= 18.06:
            s = pop(t, 18.4, 0.35)
            for lx in (-22, 22):
                x, y = HW(lx, 2)
                o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{17 * s:.1f}" fill="#5C7BE8" fill-opacity="0.28" stroke="#3D63D8" stroke-width="2.4"/>')
        if t >= 19.96:
            o.append(cerebro(ease_out((t - 21.6) / 0.5) * 0.85, t))
            s = pop(t, 20.56, 0.35)
            o.append(f'<ellipse cx="{CAV[0]}" cy="{CAV[1]:.1f}" rx="{16 * s:.1f}" ry="{9 * s:.1f}" fill="#8A5CD6" fill-opacity="0.75" stroke="#3B1F7A" stroke-width="2"/>')
        # espremer (mão entra com antecipação)
        if 22.55 <= t < 24.9:
            p = anticip((t - 22.55) / 0.35)
            sq = max([math.exp(-10 * (t - x0)) if t >= x0 else 0 for x0 in (22.75, 23.1, 23.4)])
            q = ease_io((t - 24.4) / 0.45) if t > 24.4 else 0
            far = (1 - p) * 90 + q * 120
            base = (PIMPLE[0] + 75 + far, PIMPLE[1] + 125 + far)
            alvo = (PIMPLE[0] + 14 - 7 * sq + far, PIMPLE[1] + 22 - 7 * sq + far)
            o.insert(0, espinha(t, sq))
            o.append(braco_mundo(base, alvo))
        # bactérias
        if t >= 25.68:
            n = 6 if t < 28.5 else 12
            for k in range(n):
                t0 = 25.75 + k * 0.22 if k < 6 else 28.6 + (k - 6) * 0.2
                if t < t0:
                    continue
                u = ease_io((t - t0) / 2.6)
                if k % 2 == 1 and t > 28.5 and k >= 6:
                    # espalha para o outro olho
                    u2 = ease_io((t - t0) / 1.6)
                    x, y = path_at(BACT_E, u2) if u >= 1 or k >= 6 else path_at(BACT, u)
                else:
                    x, y = path_at(BACT, min(u, 0.97 - 0.03 * (k % 4)))
                s = pop(t, t0, 0.25)
                o.append(f'<g transform="translate({x:.2f},{y:.2f}) scale({s:.2f})">{bacteria(0, 0, t, k)}</g>')
        if t >= 28.52:  # infecção: veia avermelha
            a = ease_out((t - 28.52) / 0.6)
            o.append(draw_vein(VEIA_D, 1, "#E8263A", 4.2, 0.55 * a, t))
            o.append(draw_vein(VEIA_E, ease_io((t - 29.3) / 0.9), "#E8263A", 4.2, 0.55 * a, t))
        if t >= 30.64:  # coágulo
            s = pop(t, 30.64, 0.4)
            pul = 1 + 0.08 * math.sin(t * 7)
            o.append(f'<g transform="translate({CAV[0]},{CAV[1]:.1f}) scale({s * pul:.3f})">'
                     f'<path d="M-9,-2 Q-10,-9 -2,-9 Q4,-12 8,-6 Q13,-1 8,5 Q3,10 -3,8 Q-11,7 -9,-2 Z" fill="#8E1020" stroke="#3A0610" stroke-width="1.6"/>'
                     f'<ellipse cx="-3" cy="-4" rx="3" ry="1.6" fill="#E06070" opacity="0.8"/></g>'
                     f'<circle cx="{CAV[0]}" cy="{CAV[1]:.1f}" r="{(14 + 2 * math.sin(t * 9)) * s:.1f}" fill="none" stroke="#E8263A" stroke-width="2.4"/>')
        o.append(inchaco(t, 31.96))
        if t >= 31.96:
            o.append(zigue(*HW(0, -2), t, 0.35 * pop(t, 32.1)))
        o.append(tontura(t, 33.5, 35.0))
    # ---- o que fazer
    if 45.8 <= t < 52.1:
        o.append(espinha(t, 0, 0.8 if t < 50.6 else 0.3))
        if 46.0 <= t < 47.4:
            p = anticip((t - 46.0) / 0.32)
            far = (1 - p) * 90
            hit = t >= 46.62
            fly = ease_out((t - 46.62) / 0.35) if hit else 0
            base = (PIMPLE[0] + 75 + far + 140 * fly, PIMPLE[1] + 125 + far + 60 * fly)
            alvo = (PIMPLE[0] + 16 + far + 150 * fly, PIMPLE[1] + 24 + far + 40 * fly)
            o.append(braco_mundo(base, alvo))
            # a outra mão dá um tapa e tira a mão de lá
            if t >= 46.4:
                sw = anticip((t - 46.4) / 0.25)
                back = ease_io((t - 46.95) / 0.4) if t > 46.95 else 0
                hx = lerp(70, PIMPLE[0] + 36, sw) - back * 120
                o.append(braco_mundo((hx - 90, PIMPLE[1] + 110 + back * 80), (hx, PIMPLE[1] + 34 + back * 80)))
        if t >= 46.98:  # X vermelho
            s = pop(t, 46.98, 0.3)
            a = alpha(t, 46.98, 48.6)
            x, y = PIMPLE
            o.append(f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f}) rotate({-6 + 3 * math.sin(t * 5):.1f})" opacity="{a:.2f}">'
                     f'<path d="M-14,-14 L14,14 M14,-14 L-14,14" stroke="#FFFFFF" stroke-width="10" stroke-linecap="round"/>'
                     f'<path d="M-14,-14 L14,14 M14,-14 L-14,14" stroke="#E8263A" stroke-width="6" stroke-linecap="round"/></g>')
        o.append(compressa(t, 49.36, 50.5))
        o.append(adesivo(t, 50.66))
    # ---- inchaço + febre (plano médio)
    if 52.1 <= t < 57.7:
        o.append(inchaco(t, 53.22))
        if t >= 55.0:
            a = ease_out((t - 55.0) / 0.5)
            fx, fy = HW(0, 10)
            o.append(f'<ellipse cx="{fx:.1f}" cy="{fy:.1f}" rx="{70 + 4 * math.sin(t * 6):.1f}" ry="80" fill="#E8263A" opacity="{(0.18 + 0.06 * math.sin(t * 6)) * a:.2f}"/>')
            for k in range(3):
                ph = (t * 0.8 + k / 3) % 1
                o.append(f'<path d="M{150 + k * 50},{110 - ph * 40:.1f} q-8,-8 0,-16 q8,-8 0,-16" fill="none" stroke="#FF8A3C" stroke-width="4" '
                         f'stroke-linecap="round" opacity="{math.sin(ph * math.pi) * a:.2f}"/>')
        o.append(termometro(t, 55.0))
    # ---- susto (fatal)
    if 36.9 <= t < 38.0:
        s = pop(t, 37.0, 0.25)
        for k, (x, y, r) in enumerate([(95, 80, -18), (305, 80, 18)]):
            o.append(f'<g transform="translate({x},{y + 4 * math.sin(t * 20 + k)}) rotate({r}) scale({s:.2f})">'
                     f'<text x="0" y="0" font-family="Inter" font-weight="900" font-size="52" text-anchor="middle" fill="#FFC83B" stroke="#0A1C54" stroke-width="3">!</text></g>')
        o.append(f'<g transform="translate(275,120) scale({s:.2f})"><path d="M0,-12 Q8,0 0,8 Q-8,0 0,-12 Z" fill="#9FD3F5" stroke="#0A1C54" stroke-width="2"/></g>')
    return "".join(o)


# ======================= TELA (rótulos, título, legenda, gráficos) =======================
def pill(cx, cy, text, fill, size=34, tcol="#FFFFFF", border="#FFFFFF", bw=5, s=1.0, op=1.0, rot=0, pad=26, h=None):
    w = tw(text, size) + 2 * pad
    h = h or size * 1.7
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot:.1f}) scale({s:.3f})" opacity="{op:.2f}">'
            f'<rect x="{-w / 2 - 2:.1f}" y="{-h / 2 + 5:.1f}" width="{w + 4:.1f}" height="{h:.1f}" rx="{h / 2:.1f}" fill="#0A1C54" opacity="0.35"/>'
            f'<rect x="{-w / 2:.1f}" y="{-h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h / 2:.1f}" fill="{fill}" stroke="{border}" stroke-width="{bw}"/>'
            f'<text x="0" y="{size * 0.36:.1f}" font-family="Inter" font-weight="bold" font-size="{size}" text-anchor="middle" fill="{tcol}">{text}</text></g>')


# rótulos: (t0, t1, texto, cor, ponto no mundo ou None, posição na tela)
LABELS = [
    (0.36, 2.6, "PERIGO", "#E8263A", None, (540, 560)),
    (14.0, 15.5, "TRIÂNGULO DA MORTE", "#E8263A", None, (540, 520)),
    (15.95, 20.3, "VEIAS", "#3D63D8", HW(-11, 18), (250, 1120)),
    (20.6, 22.4, "CAVIDADE", "#8A5CD6", CAV, (820, 760)),
    (21.74, 22.4, "CÉREBRO", "#D94F86", HW(-40, -64), (270, 480)),
    (25.75, 28.0, "BACTÉRIAS", "#E8263A", PIMPLE, (800, 1180)),
    (27.44, 28.4, "CASOS RAROS", "#F07918", None, (540, 470)),
    (28.55, 30.5, "INFECÇÃO", "#E8263A", HW(14, -12), (830, 620)),
    (30.7, 33.4, "COÁGULO", "#E8263A", CAV, (300, 520)),
    (32.0, 34.9, "INCHAÇO", "#F07918", HW(22, 6), (820, 1150)),
    (33.7, 34.9, "VISÃO", "#E8263A", None, (300, 1150)),
    (49.5, 50.5, "COMPRESSA MORNA", "#22AA64", None, (540, 560)),
    (50.75, 52.1, "ADESIVO", "#22AA64", None, (540, 560)),
    (53.3, 57.7, "INCHAÇO NOS OLHOS", "#F07918", None, (540, 1180)),
    (55.05, 57.7, "FEBRE", "#E8263A", None, (860, 760)),
]


def labels(t, cam):
    cx, cy, z, ox, oy = cam
    o = []
    for t0, t1, txt, col, pw, (lx, ly) in LABELS:
        a = alpha(t, t0, t1)
        if a <= 0:
            continue
        s = pop(t, t0, 0.3)
        bob = 4 * math.sin(t * 3 + t0)
        if pw:
            px, py = (pw[0] - cx) * z + 540 + ox, (pw[1] - cy) * z + 960 + oy
            o.append(f'<g opacity="{a:.2f}"><path d="M{lx:.0f},{ly + bob:.0f} L{px:.0f},{py:.0f}" stroke="#FFFFFF" stroke-width="4"/>'
                     f'<circle cx="{px:.0f}" cy="{py:.0f}" r="{9 * s:.1f}" fill="{col}" stroke="#FFFFFF" stroke-width="4"/></g>')
        o.append(pill(lx, ly + bob, txt, col, 40 if pw is None else 34, s=s, op=a, rot=(-3 if pw is None else 0)))
    # checks verdes
    for t0, t1 in ((50.0, 50.6), (51.1, 52.1)):
        a = alpha(t, t0, t1)
        if a > 0:
            s = pop(t, t0, 0.3)
            o.append(f'<g transform="translate(850,560) scale({s:.2f})" opacity="{a:.2f}"><circle r="44" fill="#22AA64" stroke="#FFF" stroke-width="6"/>'
                     f'<path d="M-20,2 L-6,16 L22,-14" fill="none" stroke="#FFF" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return "".join(o)


TITLES = [(10.3, 35.0, "Triângulo da morte"), (35.05, 38.0, "Complicação"), (45.8, 57.7, "O que fazer")]


def titulo(t):
    for t0, t1, txt in TITLES:
        a = alpha(t, t0, t1, 0.1, 0.1)
        if a > 0:
            s = pop(t, t0, 0.3)
            w = tw(txt, 40) + 56
            return (f'<g transform="translate(540,172) scale({s:.3f})" opacity="{a:.2f}"><rect x="{-w / 2:.0f}" y="-34" width="{w:.0f}" height="68" rx="34" fill="#FFFFFF" stroke="#0B0B13" stroke-width="3"/>'
                    f'<text y="14" font-family="Inter" font-weight="bold" font-size="40" text-anchor="middle" fill="#0B0B13">{txt}</text></g>')
    return ""


def splat(t, t0, txt, x, y, col="#FFC83B", tcol="#E8263A", rot=-10, size=74):
    a = alpha(t, t0, t0 + 0.7, 0.05, 0.25)
    if a <= 0:
        return ""
    s = pop(t, t0, 0.22) * (1 + 0.04 * math.sin(t * 30))
    pts = []
    for k in range(24):
        r = (170 if k % 2 == 0 else 118) + (12 if k % 4 == 0 else 0)
        an = k * math.pi / 12
        pts.append(f"{r * math.cos(an) * 1.25:.0f},{r * math.sin(an) * 0.75:.0f}")
    return (f'<g transform="translate({x},{y}) rotate({rot}) scale({s:.3f})" opacity="{a:.2f}">'
            f'<polygon points="{" ".join(pts)}" fill="{col}" stroke="#0A1C54" stroke-width="7" stroke-linejoin="round"/>'
            f'<text y="{size * 0.35:.0f}" font-family="Inter" font-weight="900" font-size="{size}" text-anchor="middle" fill="{tcol}" stroke="#0A1C54" stroke-width="3">{txt}</text></g>')


def caveira(t, t0, t1, x, y):
    a = alpha(t, t0, t1)
    if a <= 0:
        return ""
    s = pop(t, t0, 0.35) * (1 + 0.05 * math.sin(t * 10))
    jaw = 6 * max(0, math.sin(t * 14))
    return (f'<g transform="translate({x},{y}) rotate({8 * math.sin(t * 6):.1f}) scale({s:.3f})" opacity="{a:.2f}">'
            f'<path d="M-46,-10 Q-48,-60 0,-62 Q48,-60 46,-10 Q46,14 30,20 L-30,20 Q-46,14 -46,-10 Z" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/>'
            f'<g transform="translate(0,{jaw:.1f})"><rect x="-26" y="16" width="52" height="24" rx="8" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/>'
            f'<path d="M-9,18 L-9,38 M9,18 L9,38" stroke="#0A1C54" stroke-width="4"/></g>'
            f'<ellipse cx="-18" cy="-18" rx="13" ry="15" fill="#0A1C54"/><ellipse cx="18" cy="-18" rx="13" ry="15" fill="#0A1C54"/>'
            f'<path d="M0,0 L-6,10 L6,10 Z" fill="#0A1C54"/></g>')


def alerta(t, t0, t1, x, y, sc=1.0):
    a = alpha(t, t0, t1)
    if a <= 0:
        return ""
    s = pop(t, t0, 0.3) * sc * (1 + 0.06 * math.sin(t * 12))
    return (f'<g transform="translate({x},{y}) scale({s:.3f}) rotate({5 * math.sin(t * 7):.1f})" opacity="{a:.2f}">'
            f'<path d="M0,-60 L56,42 L-56,42 Z" fill="#FFC83B" stroke="#0A1C54" stroke-width="8" stroke-linejoin="round"/>'
            f'<rect x="-6" y="-26" width="12" height="40" rx="6" fill="#0A1C54"/><circle cx="0" cy="28" r="7" fill="#0A1C54"/></g>')


# -------- gráfico ANTES / HOJE --------
PCOR = ["#F07918", "#F0BB26", "#22AA64", "#3D63D8", "#E58AA6"]
PELE = ["#D1631E", "#F0A06A", "#A8431F", "#E8A070", "#8A4A2A"]


def pessoa(x, y, k, t, grey=0.0, fall=0.0):
    col = PCOR[k % 5] if grey < 0.5 else "#9AA3B5"
    skin = PELE[(k * 3) % 5] if grey < 0.5 else "#C3C9D6"
    bob = 3 * math.sin(t * 4 + k) * (1 - fall)
    ang = 88 * out_back(fall, 1.2) * (1 if k % 2 else -1)
    face = ('<circle cx="-9" cy="-82" r="4" fill="#0A1C54"/><circle cx="9" cy="-82" r="4" fill="#0A1C54"/>'
            '<path d="M-8,-70 Q0,-64 8,-70" fill="none" stroke="#0A1C54" stroke-width="3" stroke-linecap="round"/>') if grey < 0.5 else \
        ('<path d="M-13,-86 L-5,-78 M-5,-86 L-13,-78 M5,-86 L13,-78 M13,-86 L5,-78" stroke="#5A6378" stroke-width="3" stroke-linecap="round"/>')
    return (f'<g transform="translate({x},{y + bob:.1f}) rotate({ang:.1f})">'
            f'<rect x="-34" y="-50" width="68" height="74" rx="30" fill="{col}" stroke="#0A1C54" stroke-width="5"/>'
            f'<ellipse cx="-14" cy="-30" rx="7" ry="14" fill="#FFFFFF" opacity="0.35"/>'
            f'<circle cx="0" cy="-80" r="30" fill="{skin}" stroke="#0A1C54" stroke-width="5"/>'
            f'<ellipse cx="-10" cy="-92" rx="8" ry="5" fill="#FFFFFF" opacity="0.35"/>{face}</g>')


def capsula(x, y, s, rot, t):
    return (f'<g transform="translate({x},{y}) rotate({rot:.1f}) scale({s:.3f})">'
            f'<path d="M-70,-30 L0,-30 L0,30 L-70,30 A30,30 0 0 1 -70,-30 Z" fill="#E8263A" stroke="#0A1C54" stroke-width="6"/>'
            f'<path d="M0,-30 L70,-30 A30,30 0 0 1 70,30 L0,30 Z" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/>'
            f'<rect x="-76" y="-18" width="50" height="9" rx="4" fill="#FFFFFF" opacity="0.5"/></g>')


def grafico(t):
    if not (38.0 <= t < 45.8):
        return ""
    hoje = t >= 42.44
    o = []
    # fundo de "cartão"
    o.append('<rect x="70" y="560" width="940" height="660" rx="48" fill="#1847A7" stroke="#FFFFFF" stroke-width="6" opacity="0.92"/>')
    tag = "HOJE" if hoje else "ANTES"
    t0 = 42.44 if hoje else 38.04
    o.append(pill(260, 650, tag, "#22AA64" if hoje else "#F07918", 46, s=pop(t, t0, 0.3)))
    sub = "com antibióticos" if hoje else "sem antibióticos"
    o.append(f'<text x="390" y="666" font-family="Inter" font-weight="bold" font-size="36" fill="#FFFFFF" opacity="{clamp((t - t0 - 0.2) / 0.2):.2f}">{sub}</text>')
    for k in range(10):
        r, c = divmod(k, 5)
        x, y = 200 + c * 170, 870 + r * 260
        if not hoje:
            s = pop(t, 38.1 + k * 0.07, 0.3)
            dead = k not in (2, 7)
            f0 = 40.25 + [0, 1, 0, 2, 3, 4, 5, 0, 6, 7][k] * 0.11
            fall = clamp((t - f0) / 0.35) if dead else 0
            grey = 1.0 if dead and t >= f0 else 0
        else:
            s = pop(t, 42.5 + k * 0.05, 0.3)
            fall, grey = 0, 0
            if k == 7 and t < 43.9:  # só 1 de 10 com problema, rarííssimo
                pass
        if s > 0:
            o.append(f'<g transform="translate({x},{y}) scale({s:.3f}) translate({-x},{-y})">{pessoa(x, y, k, t, grey, fall)}</g>')
    # cápsula
    if not hoje:
        if t >= 38.48:
            s = pop(t, 38.48, 0.35)
            o.append(capsula(870, 420, s * 0.9, -20 + 4 * math.sin(t * 3), t))
            a = pop(t, 38.9, 0.25)
            o.append(f'<g transform="translate(870,420) scale({a:.2f})"><path d="M-80,-80 L80,80 M80,-80 L-80,80" stroke="#FFFFFF" stroke-width="22" stroke-linecap="round"/>'
                     f'<path d="M-80,-80 L80,80 M80,-80 L-80,80" stroke="#E8263A" stroke-width="13" stroke-linecap="round"/></g>')
        if t >= 40.22:
            o.append(pill(540, 1290, "POUCOS SOBREVIVIAM", "#E8263A", 38, s=pop(t, 40.22, 0.3)))
    else:
        s = pop(t, 42.5, 0.4)
        o.append(capsula(870, 420 + 12 * math.sin(t * 5), s * 0.9, -20 + 10 * math.sin(t * 2.5), t))
        for k in range(5):
            an = t * 2 + k * 1.256
            o.append(f'<circle cx="{870 + 130 * math.cos(an):.0f}" cy="{420 + 70 * math.sin(an):.0f}" r="7" fill="#FFC83B" opacity="{s:.2f}"/>')
        if t >= 43.9:
            o.append(pill(540, 1290, "EXTREMAMENTE RARA", "#F07918", 38, s=pop(t, 43.9, 0.3)))
        if t >= 45.06:
            s2 = pop(t, 45.06, 0.3)
            o.append(f'<g transform="translate(220,420) scale({s2:.2f})"><circle r="60" fill="#22AA64" stroke="#FFF" stroke-width="7"/>'
                     f'<path d="M-28,2 L-8,22 L30,-18" fill="none" stroke="#FFF" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/></g>')
            o.append(pill(220, 520, "TEM TRATAMENTO", "#22AA64", 30, s=s2))
    return "".join(o)


# -------- seguir (intro e CTA) --------
def perfil_pic(x, y, r):
    head = tn.cabeca_frente_nova(0, 0, "feliz")
    return (f'<clipPath id="pf"><circle cx="{x}" cy="{y}" r="{r}"/></clipPath>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#2A69DF"/>'
            f'<g clip-path="url(#pf)"><g transform="translate({x},{y + r * 0.25:.1f}) scale({r / 80:.3f})">{head}</g></g>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="#FFFFFF" stroke-width="5"/>')


def seguir_card(t, t0, tclick, y, t1=99):
    if t < t0 or t > t1 + 0.25:
        return ""
    s = pop(t, t0, 0.35) * (1 - ease_io((t - t1) / 0.25) if t > t1 else 1)
    clicked = t >= tclick
    bs = 1 - 0.12 * math.exp(-14 * (t - tclick)) * (1 if clicked else 0)
    btxt, bcol = ("Seguindo", "#8A8FA0") if clicked else ("Seguir", "#E8263A")
    o = (f'<g transform="translate(540,{y}) scale({s:.3f})">'
         f'<rect x="-420" y="-62" width="840" height="124" rx="62" fill="#0A1C54" stroke="#FFFFFF" stroke-width="5"/>'
         + perfil_pic(-352, 0, 48) +
         f'<text x="-286" y="14" font-family="Inter" font-weight="bold" font-size="40" fill="#FFFFFF">@tianastacia.dicas</text>'
         f'<g transform="translate(296,0) scale({bs:.3f})"><rect x="-104" y="-38" width="208" height="76" rx="38" fill="{bcol}"/>'
         f'<text y="14" font-family="Inter" font-weight="bold" font-size="36" text-anchor="middle" fill="#FFFFFF">{btxt}</text></g>')
    if clicked and t - tclick < 0.6:
        r = 30 + 160 * ease_out((t - tclick) / 0.6)
        o += f'<circle cx="296" cy="0" r="{r:.0f}" fill="none" stroke="#FFFFFF" stroke-width="6" opacity="{1 - (t - tclick) / 0.6:.2f}"/>'
    # dedinho (cursor) clicando
    if tclick - 0.5 <= t < tclick + 0.5:
        p = ease_out((t - tclick + 0.5) / 0.45)
        press = 8 * math.exp(-12 * max(0, t - tclick)) if clicked else 0
        o += (f'<g transform="translate({296 + 80 * (1 - p):.0f},{40 + 60 * (1 - p) + press:.0f})">'
              f'<path d="M0,0 L0,-34 Q0,-42 8,-42 Q16,-42 16,-34 L16,-12 L34,-10 Q46,-8 44,6 L40,36 L4,36 L-14,10 Q-18,2 -10,0 Z" fill="#FFFFFF" stroke="#0A1C54" stroke-width="5" stroke-linejoin="round"/></g>')
    return o + "</g>"


CONF = [(random.Random(k).uniform(-1, 1), random.Random(k + 99).uniform(0.6, 1.4), k) for k in range(70)]
CCOR = ["#FFC83B", "#E8263A", "#22AA64", "#FFFFFF", "#F07918", "#8A5CD6"]


def confete(t, t0):
    if t < t0:
        return ""
    o = []
    for vx, vs, k in CONF:
        dt = t - t0
        x = 540 + vx * 620 * dt * vs
        y = 380 - 900 * vs * dt + 1100 * dt * dt
        if y > 2000:
            continue
        rot = (k * 47 + dt * 540 * vs) % 360
        o.append(f'<rect x="{x - 10:.0f}" y="{y - 5:.0f}" width="20" height="10" rx="2" fill="{CCOR[k % 6]}" '
                 f'transform="rotate({rot:.0f},{x:.0f},{y:.0f}) " opacity="{clamp(2.6 - dt):.2f}"/>')
    return "".join(o)


def faixa_cta(t):
    if t < 57.7:
        return ""
    s = pop(t, 57.75, 0.35)
    w = tw("SIGA A TIA NASTÁCIA", 46) + 70
    return (f'<g transform="translate(540,196) scale({s:.3f}) rotate({-2 + 1.2 * math.sin(t * 2.4):.1f})">'
            f'<rect x="{-w / 2:.0f}" y="-44" width="{w:.0f}" height="88" rx="18" fill="#FFC83B" stroke="#0A1C54" stroke-width="6"/>'
            f'<text y="16" font-family="Inter" font-weight="900" font-size="46" text-anchor="middle" fill="#0A1C54">SIGA A TIA NASTÁCIA</text></g>')


# -------- legenda palavra a palavra --------
KEY = {"nunca", "espinha", "rosto", "corpo", "nastácia", "bora", "nariz", "boca", "triângulo", "morte", "veias", "olhos",
       "cérebro", "espremer", "bactérias", "raros", "infecção", "coágulo", "inchaço", "visão", "fatal", "antibióticos",
       "sobreviviam", "hoje", "rara", "tratada", "evite", "compressa", "morna", "adesivo", "febre", "emergência", "besteira", "cavidade"}


def clean(w):
    return w.strip(".,!?;:")


def legenda(t):
    for i, (w, s, e) in enumerate(words):
        nxt = words[i + 1][1] if i + 1 < len(words) else e + 0.3
        fim = nxt if nxt - e < 0.25 else e + 0.08
        if s <= t < fim:
            txt = clean(w)
            txt = txt[:1].upper() + txt[1:]
            cor = "#DE7800" if clean(w).lower() in KEY else "#0B0B13"
            sc = lerp(0.9, 1.0, ease_out((t - s) / 0.1))
            wd = tw(txt, 62) + 48
            return (f'<g transform="translate(540,1398) scale({sc:.3f})"><rect x="{-wd / 2:.1f}" y="-38" width="{wd:.1f}" height="76" rx="14" fill="#ECEBEE"/>'
                    f'<text y="22" font-family="Inter" font-weight="bold" font-size="62" text-anchor="middle" fill="{cor}">{txt}</text></g>')
    return ""


# ======================= QUADRO =======================
FUNDO = ('<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
         '<radialGradient id="vg" cx="0.5" cy="0.45" r="0.75"><stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.35"/></radialGradient>'
         '<radialGradient id="rv" cx="0.5" cy="0.5" r="0.7"><stop offset="0.45" stop-color="#E8263A" stop-opacity="0"/><stop offset="1" stop-color="#E8263A" stop-opacity="0.6"/></radialGradient></defs>'
         f'<rect width="{W}" height="{H}" fill="url(#bg)"/>'
         '<rect y="883" width="1080" height="1037" fill="#1A4DB5" opacity="0.55"/><path d="M0,883 L1080,883" stroke="#346ACE" stroke-width="4"/>')


def frame_svg(n, cams):
    t = n / FPS
    cam = camera(n, cams)
    cx, cy, z, ox, oy = cam
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', FUNDO]
    # número gigante translúcido nas etapas "o que fazer"
    if 45.8 <= t < 52.1:
        num = "1" if t < 48.7 else "2"
        o.append(f'<text x="540" y="700" font-family="Inter" font-weight="900" font-size="560" text-anchor="middle" fill="#FFFFFF" opacity="0.10">{num}</text>')
    world = []
    st = tia_state(t)
    if st:
        world.append(tia_group(t, st))
    world.append(mundo_overlays(t))
    o.append(f'<g transform="translate({540 + ox:.2f},{960 + oy:.2f}) scale({z:.4f}) translate({-cx:.3f},{-cy:.3f})">{"".join(world)}</g>')
    # efeitos de tela
    if 35.05 <= t < 38.0 or 56.0 <= t < 57.7:
        o.append(f'<rect width="{W}" height="{H}" fill="url(#rv)" opacity="{0.55 + 0.35 * math.sin(t * 9):.2f}"/>')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#vg)"/>')
    o.append(grafico(t))
    o.append(titulo(t))
    o.append(labels(t, cam))
    o.append(alerta(t, 1.7, 2.85, 820, 470, 1.2))
    o.append(caveira(t, 14.6, 15.55, 820, 760))
    o.append(splat(t, 23.1, "SPLOT!", 760, 1130))
    o.append(splat(t, 46.62, "PÁ!", 300, 1100, "#FFFFFF", "#E8263A", 8, 96))
    if 37.26 <= t < 38.0:
        o.append(pill(540, 470, "PODE SER FATAL", "#E8263A", 52, s=pop(t, 37.26, 0.25), rot=-4))
    if 55.98 <= t < 57.7:
        s = pop(t, 55.98, 0.3) * (1 + 0.04 * math.sin(t * 16))
        o.append(f'<g transform="translate(540,480) scale({s:.3f})">{pill(36, 0, "EMERGÊNCIA", "#E8263A", 50, pad=40)}'
                 f'<g transform="translate(-200,0)"><rect x="-44" y="-44" width="88" height="88" rx="20" fill="#FFFFFF" stroke="#E8263A" stroke-width="6"/>'
                 f'<path d="M-12,-30 L12,-30 L12,-12 L30,-12 L30,12 L12,12 L12,30 L-12,30 L-12,12 L-30,12 L-30,-12 L-12,-12 Z" fill="#E8263A"/></g></g>')
    o.append(seguir_card(t, 58.2, 60.36, 330))
    o.append(faixa_cta(t))
    o.append(confete(t, 60.4))
    # flash branco nos cortes fortes
    for tf in (0.0, 35.05, 38.0, 42.44, 45.8, 57.7):
        if 0 <= t - tf < 0.12:
            o.append(f'<rect width="{W}" height="{H}" fill="#FFFFFF" opacity="{0.45 * (1 - (t - tf) / 0.12):.2f}"/>')
    o.append(legenda(t))
    o.append("</svg>")
    return "".join(o)


_CAMS = None


def render(n):
    t = n / FPS
    svg = frame_svg(n, _CAMS)
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=W, output_height=H)
    im = Image.open(io.BytesIO(png)).convert("RGB")
    b = 0.0
    if 33.6 <= t < 35.05:
        b = 9 * ease_io((t - 33.6) / 0.5) * (1 - ease_io((t - 34.75) / 0.3))
    if b > 0.3:
        # visão embaçada (legenda continua nítida)
        top = im.crop((0, 0, W, 1340)).filter(ImageFilter.GaussianBlur(b))
        im.paste(top, (0, 0))
    return im.tobytes()


# ======================= SÍNTESE: MÚSICA E EFEITOS =======================
def tt(d):
    return np.arange(int(d * SR)) / SR


def adsr(n, a=0.005, r=0.1):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr and nr < n:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def lp(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), "low")
    return lfilter(b, a, x)


def hp(x, fc, order=2):
    b, a = butter(order, fc / (SR / 2), "high")
    return lfilter(b, a, x)


def bp(x, f1, f2):
    b, a = butter(2, [f1 / (SR / 2), f2 / (SR / 2)], "band")
    return lfilter(b, a, x)


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def pluck(f, d=0.45, bright=1.0):
    t = tt(d)
    y = sum((0.6 ** k) * np.sin(2 * np.pi * f * (k + 1) * t) * np.exp(-t * (7 + 5 * k) * bright) for k in range(5))
    return y * adsr(len(t), 0.002, 0.03)


def ks(f, d, bright=0.6, decay=0.996, rng=None):
    """corda dedilhada (Karplus-Strong) vetorizada via lfilter"""
    n = int(d * SR)
    N = max(2, int(SR / f))
    rng = rng or np.random.default_rng()
    exc = np.zeros(n)
    burst = rng.uniform(-1, 1, N)
    burst = lfilter([bright, 1 - bright], [1], burst)  # excitação mais macia
    exc[:N] = burst
    a = np.zeros(N + 2)
    a[0] = 1
    a[N] = -decay * 0.5
    a[N + 1] = -decay * 0.5
    y = lfilter([1], a, exc)
    return y * adsr(n, 0.001, 0.04)


def marimba(f, d=0.5):
    t = tt(d)
    y = np.sin(2 * np.pi * f * t) * np.exp(-t * 7) + 0.25 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 25) \
        + 0.08 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 60)
    return y * adsr(len(t), 0.002, 0.03)


def musica(dur):
    """Ré menor, 112 bpm, Dm-Bb-Gm-A (como a trilha do 3º vídeo).
    Violão dedilhado (Karplus-Strong) com swing e dinâmica humana, baixo quente, marimba de resposta,
    bumbo macio, vassourinha, shaker em semicolcheias, pad discreto e sala para colar tudo."""
    rng = np.random.default_rng(11)
    n_tot = int(dur * SR) + 2 * SR
    L = np.zeros(n_tot)
    R = np.zeros(n_tot)

    def add(y, at, gl=1.0, gr=1.0):
        s = int(at * SR)
        if s < 0:
            return
        e = min(n_tot, s + len(y))
        if e > s:
            L[s:e] += y[:e - s] * gl
            R[s:e] += y[:e - s] * gr

    beat = 60 / 112
    chords = [(62, [62, 65, 69]), (58, [58, 62, 65]), (55, [55, 58, 62]), (57, [57, 61, 64])]
    pats = [[0, 2, 1, 2, 3, 2, 1, 2], [0, 1, 2, 3, 2, 1, 2, 1]]
    bars = int(dur / (4 * beat)) + 2
    for b in range(bars):
        root, tri = chords[b % 4]
        t0 = b * 4 * beat
        notes = [tri[0] + 12, tri[1] + 12, tri[2] + 12, tri[0] + 24]
        pat = pats[(b // 4) % 2]
        for k, p in enumerate(pat):
            at = t0 + k * beat / 2 + (0.028 if k % 2 else 0) + rng.normal(0, 0.004)
            vel = (0.9 if k % 4 == 0 else 0.7 if k % 2 == 0 else 0.55) * rng.uniform(0.88, 1.05)
            y = ks(hz(notes[p]), 0.9, 0.55, 0.995, rng) * vel * 0.5
            pn = -0.25 + 0.5 * (p / 3)
            add(y, at, 1 - pn * 0.5, 1 + pn * 0.5)
        # marimba responde no fim de cada 2 compassos
        if b % 2 == 1:
            for k, m in enumerate([tri[2] + 24, tri[1] + 24, tri[0] + 24]):
                at = t0 + 3 * beat + k * beat / 2 + (0.028 if k % 2 else 0)
                add(marimba(hz(m)) * 0.16 * rng.uniform(0.85, 1.0), at, 0.7, 1.0)
        # baixo quente (seno + triângulo, filtrado)
        for pos, dd, m in ((0, 1.3, root - 24), (1.5, 0.45, root - 24), (2, 0.9, root - 17), (3.5, 0.45, root - 24)):
            t = tt(dd * beat)
            f = hz(m)
            y = np.sin(2 * np.pi * f * t) + 0.35 * (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * f * t))
            y = lp(y * np.exp(-t * 1.8) * adsr(len(t), 0.006, 0.06), 500) * 0.4 * rng.uniform(0.9, 1.0)
            add(y, t0 + pos * beat)
        # pad discreto (serras desafinadas, filtro fechado, ataque lento)
        t = tt(4 * beat + 0.3)
        y = sum(saw(hz(m) * dt, t, 6) for m in tri for dt in (0.997, 1.003)) * 0.012
        y = lp(y, 900) * adsr(len(t), 0.5, 0.6)
        add(y, t0, 1.0, 0.0)
        add(np.roll(y, 420), t0, 0.0, 1.0)
        # bateria leve
        for q in range(4):
            at = t0 + q * beat
            if q in (0, 2):
                t = tt(0.3)
                y = np.sin(2 * np.pi * (52 * t + 70 * (1 - np.exp(-t * 35)) / 35)) * np.exp(-t * 11) * 0.5
                y[:60] += hp(rng.standard_normal(60), 3000) * 0.05
                add(y, at)
            else:
                t = tt(0.22)
                y = bp(rng.standard_normal(len(t)), 1200, 5000) * np.exp(-t * 16) * 0.14 * rng.uniform(0.85, 1.0)
                add(y, at + 0.005, 0.9, 1.0)
            for h in range(4):
                sh = at + h * beat / 4 + (0.012 if h % 2 else 0)
                t = tt(0.06)
                y = hp(rng.standard_normal(len(t)), 7000) * np.exp(-t * 60) * (0.05 if h == 2 else 0.028) * rng.uniform(0.7, 1.0)
                add(y, sh, 1.0, 0.55)
    # sala para a música (curta, escura) + acabamento
    from scipy.signal import fftconvolve
    ir_t = tt(1.4)
    irL = lp(rng.standard_normal(len(ir_t)), 4500) * np.exp(-ir_t * 4.2) * 0.025
    irR = lp(rng.standard_normal(len(ir_t)), 4500) * np.exp(-ir_t * 4.2) * 0.025
    L = L + fftconvolve(L, irL)[:n_tot] * 0.8
    R = R + fftconvolve(R, irR)[:n_tot] * 0.8
    L, R = hp(lp(L, 8500), 40), hp(lp(R, 8500), 40)
    n = int(dur * SR)
    m = np.stack([L[:n], R[:n]], 1)
    m[-int(0.5 * SR):] *= np.linspace(1, 0, int(0.5 * SR))[:, None]
    m[:int(0.03 * SR)] *= np.linspace(0, 1, int(0.03 * SR))[:, None]
    return m


_rng = np.random.default_rng(3)


def noise(d):
    return _rng.standard_normal(int(d * SR))


def sweep(f0, f1, d, shape="sin"):
    t = tt(d)
    f = f0 * (f1 / f0) ** (t / d)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) if shape == "sin" else np.sign(np.sin(ph)) * 0.6


def pan(y, p=0.0):
    """pan de potência constante; p pode ser número ou vetor (-1 esq ... +1 dir)"""
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.stack([y * np.cos(a), y * np.sin(a)], 1)


def svf(x, fc, q=0.6):
    """filtro passa-banda de estado variável com corte variando amostra a amostra"""
    fc = np.broadcast_to(np.asarray(fc, float), x.shape)
    g = 2 * np.sin(np.pi * np.minimum(fc, SR / 6) / SR)
    y = np.empty_like(x)
    lo = bd = 0.0
    for i in range(len(x)):
        hi = x[i] - lo - q * bd
        bd += g[i] * hi
        lo += g[i] * bd
        y[i] = bd
    return y


def env_ad(n, a, d_rate):
    t = np.arange(n) / SR
    e = np.exp(-t * d_rate)
    na = max(1, int(a * SR))
    e[:na] *= np.linspace(0, 1, na)
    return e


def place(out, y, at):
    s = int(at * SR)
    e = min(len(out), s + len(y))
    if e > s:
        out[s:e] += y[:e - s]


def saw(f, t, nh=10):
    return sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, nh + 1))


def fx(name):
    """efeitos sintetizados; devolve (n,2) estéreo"""
    r = _rng
    if name == "pop":  # bolha estourando: transiente + corpo que sobe de tom
        t = tt(0.1)
        f = 420 + 1000 * (1 - np.exp(-t * 90))
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), 0.001, 48)
        tr = np.zeros(len(t))
        tr[:200] = hp(noise(200 / SR), 2500) * np.linspace(1, 0, 200) * 0.35
        return pan(body + tr, r.uniform(-0.25, 0.25))
    if name in ("whoosh", "swish"):
        d = 0.55 if name == "whoosh" else 0.24
        n = int(d * SR)
        x = np.linspace(0, 1, n)
        src = lp(noise(d), 9000)
        shape = np.sin(np.pi * x ** 0.8) ** 2
        fc = (350 + 4200 * shape) if name == "whoosh" else (1500 + 6000 * shape)
        y = svf(src, fc, 0.45) * shape * 2.2 + svf(src, fc * 2.1, 0.9) * shape * 0.5
        side = r.choice([-1, 1])
        return pan(y, side * (x * 1.4 - 0.7))
    if name == "zoomout":  # ar suave que "abre" junto com o zoom-out
        d = 3.0
        n = int(d * SR)
        x = np.linspace(0, 1, n)
        y = svf(lp(noise(d), 7000), 2600 * (1 - x) ** 1.5 + 450, 0.7) * np.sin(np.pi * x) ** 1.6
        t = tt(d)
        sh = sum(np.sin(2 * np.pi * hz(m) * t + k) for k, m in enumerate((74, 81, 86))) * 0.05 * np.sin(np.pi * x) ** 2
        st = np.stack([y + sh, np.roll(y, 480) + np.roll(sh, 240)], 1)
        return st
    if name in ("ding", "sparkle"):
        out = np.zeros((int(1.6 * SR), 2))
        notes = [(0, 91)] if name == "ding" else [(k * 0.055, m) for k, m in enumerate((93, 96, 98, 100, 103))]
        for k, (st, m) in enumerate(notes):
            t = tt(1.3)
            f0 = hz(m)
            y = sum(a * np.sin(2 * np.pi * f0 * rr * t) * np.exp(-t * dd) for rr, a, dd in
                    ((1, 1, 2.6), (2.0, 0.45, 4), (2.76, 0.35, 6), (4.07, 0.2, 9), (5.4, 0.12, 12)))
            y[:96] *= np.linspace(0, 1, 96)
            y2 = sum(a * np.sin(2 * np.pi * f0 * 1.003 * rr * t) * np.exp(-t * dd) for rr, a, dd in ((1, 1, 2.6), (2.76, 0.3, 6)))
            p = 0 if name == "ding" else (-0.6 + 1.2 * k / 4)
            s = int(st * SR)
            out[s:s + len(y)] += pan(0.8 * y + 0.2 * y2, p)
        return out
    if name == "click":  # aperta e solta o botão
        out = np.zeros(int(0.15 * SR))
        for at, g in ((0, 1.0), (0.07, 0.55)):
            t = tt(0.012)
            c = (bp(noise(0.012), 1800, 6500) * 0.7 + np.sin(2 * np.pi * 2400 * t) * 0.5) * np.exp(-t * 420) * g
            place(out, c, at)
        return pan(out, 0.15)
    if name == "squish":  # espremer: molhado e borrachudo
        d = 0.32
        t = tt(d)
        x = t / d
        wet = svf(lp(noise(d), 2500), 700 - 420 * x + 120 * np.sin(2 * np.pi * 18 * t), 1.2) * 2.2
        f = 330 - 180 * x + 25 * np.sin(2 * np.pi * 22 * t)
        tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.6
        return pan((wet + tone) * env_ad(len(t), 0.006, 9), r.uniform(-0.2, 0.2))
    if name == "splat":
        out = np.zeros(int(0.7 * SR))
        d = 0.35
        t = tt(d)
        place(out, svf(noise(d), 3200 * np.exp(-t * 9) + 300, 0.8) * env_ad(len(t), 0.002, 11) * 2.5, 0)
        place(out, sweep(140, 45, d) * env_ad(len(t), 0.002, 10), 0)
        st = np.stack([out, out], 1)
        for k in range(5):  # gotinhas
            dt = tt(0.05)
            g = np.sin(2 * np.pi * np.cumsum(r.uniform(700, 1100) + 2500 * dt) / SR) * np.exp(-dt * 70) * 0.35
            s = int(r.uniform(0.09, 0.4) * SR)
            st[s:s + len(g)] += pan(g, r.uniform(-0.8, 0.8))
        return st
    if name == "boing":  # mola
        t = tt(0.8)
        f = 175 * (1 + 0.55 * np.exp(-t * 2.8) * np.sin(2 * np.pi * 10.5 * t)) + 60 * (1 - np.exp(-t * 5))
        ph = 2 * np.pi * np.cumsum(f) / SR
        y = (np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * env_ad(len(t), 0.003, 3.6)
        return pan(y, 0)
    if name == "thud":
        t = tt(0.5)
        y = sweep(85, 38, 0.5) * env_ad(len(t), 0.002, 8) * 1.4 + lp(noise(0.5), 400) * env_ad(len(t), 0.001, 22) * 0.7
        return pan(y, 0)
    if name == "dundun":  # "tchan tchan tchaaan" de metais + tímpano
        out = np.zeros(int(1.9 * SR))
        for st, d, ms in ((0, 0.2, (50, 57, 62)), (0.26, 0.2, (49, 56, 61)), (0.52, 1.2, (48, 55, 60))):
            t = tt(d)
            vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t) * (t > 0.25)
            y = sum(saw(hz(m) * vib, t, 8) for m in ms)
            bright = lp(y, 2600) * np.exp(-t * 6)
            dark = lp(y, 900)
            y = (bright + dark) * adsr(len(t), 0.012, min(0.15, d * 0.4))
            place(out, y * 0.5, st)
            tim = sweep(hz(ms[0] - 12) * 1.3, hz(ms[0] - 12), 0.5) * np.exp(-tt(0.5) * 5)
            place(out, tim * 0.7, st)
        return np.stack([out, np.roll(out, 350)], 1)
    if name == "blip":  # bactéria fofinha
        t = tt(0.08)
        k = r.uniform(0.85, 1.3)
        f = (480 + 900 * (t / 0.08)) * k
        return pan(np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), 0.003, 40), r.uniform(-0.5, 0.5))
    if name == "wobble":  # tontura
        t = tt(1.1)
        f = 560 - 220 * t / 1.1 + 45 * np.sin(2 * np.pi * 7 * t)
        y = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.6 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR)
        y *= np.sin(np.pi * t / 1.1) ** 0.7
        return pan(y, np.sin(2 * np.pi * 1.6 * t) * 0.6)
    if name == "smack":  # tapa
        t = tt(0.18)
        y = hp(noise(0.18), 1500) * env_ad(len(t), 0.0005, 55) * 1.6 + bp(noise(0.18), 150, 500) * env_ad(len(t), 0.001, 30) * 1.2
        return pan(y, -0.2)
    if name == "buzz":  # "nã-não": dois toques graves
        out = np.zeros(int(0.42 * SR))
        for at, f in ((0, 196), (0.2, 165)):
            t = tt(0.16)
            y = lp(np.sign(np.sin(2 * np.pi * f * t)) * 0.6 + saw(f, t, 6) * 0.4, 1600) * adsr(len(t), 0.006, 0.05)
            place(out, y, at)
        return pan(out, 0)
    if name == "alerta":
        out = np.zeros(int(0.5 * SR))
        for at, f in ((0, 988), (0.2, 740)):
            t = tt(0.17)
            tri = 2 / np.pi * np.arcsin(np.sin(2 * np.pi * f * t))
            place(out, tri * adsr(len(t), 0.01, 0.05), at)
        return pan(out, 0)
    if name == "flip":  # virada de página
        out = np.zeros(int(0.4 * SR))
        for k, at in enumerate((0, 0.05, 0.09, 0.12, 0.14)):
            d = 0.05
            t = tt(d)
            place(out, bp(noise(d), 2000, 7500) * np.sin(np.pi * t / d) * (0.6 + 0.1 * k), at)
        place(out, lp(noise(0.08), 500) * np.exp(-tt(0.08) * 40) * 0.6, 0.17)
        return pan(out, np.linspace(-0.5, 0.5, len(out)))
    if name == "plop":  # gota / adesivo grudando
        t = tt(0.12)
        f = 260 + 1100 * (1 - np.exp(-t * 60))
        return pan(np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), 0.001, 32), r.uniform(-0.4, 0.4))
    if name == "confete":  # lança-confete
        out = np.zeros((int(1.0 * SR), 2))
        t = tt(0.12)
        b = (lp(noise(0.12), 5000) * 1.2 + sweep(160, 60, 0.12)) * env_ad(len(t), 0.001, 30)
        out[:len(b)] += pan(b, 0)
        for k in range(22):
            c = hp(noise(0.012), 3000) * np.exp(-tt(0.012) * 250) * r.uniform(0.2, 0.5)
            s = int(r.uniform(0.08, 0.9) * SR)
            out[s:s + len(c)] += pan(c, r.uniform(-1, 1))
        return out
    if name == "fanfarra":
        out = np.zeros(int(1.4 * SR))
        for st, d, m in ((0, 0.11, 74), (0.12, 0.11, 78), (0.24, 0.11, 81), (0.36, 0.85, 86)):
            t = tt(d)
            vib = 1 + 0.005 * np.sin(2 * np.pi * 5.5 * t) * (t > 0.2)
            y = lp(saw(hz(m) * vib, t, 9), 3200) * adsr(len(t), 0.012, 0.1)
            place(out, y, st)
            if d > 0.5:
                place(out, lp(saw(hz(m - 9), t, 9), 2500) * adsr(len(t), 0.02, 0.2) * 0.6, st)
        return np.stack([out, np.roll(out, 300)], 1)
    if name == "impacto":
        t = tt(1.0)
        y = sweep(110, 30, 1.0) * env_ad(len(t), 0.002, 4.5) * 1.5 + lp(noise(1.0), 700) * env_ad(len(t), 0.001, 8)
        return np.stack([y, np.roll(y, 240)], 1)
    if name == "sizzle":
        d = 1.2
        t = tt(d)
        y = bp(noise(d), 2500, 8500) * adsr(len(t), 0.25, 0.5) * (0.7 + 0.3 * np.abs(np.sin(2 * np.pi * 7 * t)))
        return np.stack([y, np.roll(y, 600)], 1)
    raise KeyError(name)


# (tempo, efeito, dB relativo ao nível de efeitos)
SFX = [
    (0.0, "impacto", 1), (0.0, "whoosh", -5), (0.34, "squish", 0), (0.62, "squish", -3), (0.9, "squish", -4),
    (1.55, "whoosh", -3), (1.7, "alerta", -5),
    (3.0, "zoomout", -7), (9.55, "whoosh", -3),
    (wt(32), "pop", -3), (wt(35), "pop", -3), (wt(36), "pop", -3), (13.2, "swish", -7),
    (14.58, "dundun", -1), (15.62, "swish", -5), (15.95, "pop", -3), (18.0, "swish", -6), (18.4, "blip", -6),
    (19.9, "whoosh", -4), (20.6, "pop", -3), (21.74, "boing", -7), (21.74, "pop", -3),
    (22.55, "swish", -4), (22.75, "squish", 0), (23.1, "splat", 1), (23.4, "squish", -3),
    *[(25.75 + k * 0.22, "blip", -7) for k in range(6)], (25.75, "pop", -4), (27.44, "pop", -3),
    *[(28.6 + k * 0.2, "blip", -9) for k in range(6)], (28.55, "pop", -4),
    (30.64, "thud", 0), (30.7, "pop", -5), (31.96, "boing", -2), (32.0, "pop", -5), (33.6, "wobble", -4),
    (35.05, "impacto", -4), (37.0, "swish", -6), (37.26, "dundun", -2), (38.0, "flip", -1), (38.1, "pop", -9),
    (38.48, "pop", -3), (38.9, "buzz", -6), *[(40.25 + j * 0.11, "plop", -7) for j in range(8)], (40.22, "pop", -5),
    (42.44, "flip", -1), (42.5, "sparkle", -4), (43.9, "pop", -4), (45.06, "ding", -4), (45.8, "swish", -4),
    (46.0, "swish", -5), (46.62, "smack", 2), (46.98, "buzz", -4), (48.7, "swish", -5), (49.36, "swish", -3),
    (49.5, "sizzle", -10), (50.0, "ding", -5), (50.7, "plop", -1), (51.1, "ding", -5), (52.1, "swish", -4),
    (53.25, "boing", -4), (53.3, "pop", -5), (54.9, "swish", -6), (55.0, "pop", -4), (55.4, "sizzle", -11),
    (55.98, "alerta", -3), (57.7, "swish", -2), (57.75, "pop", -3), (58.2, "pop", -4), (60.36, "click", 2),
    (60.4, "confete", -1), (60.45, "fanfarra", -4), (61.8, "sparkle", -4), (61.85, "boing", -8),
]


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)


def sala_ir(d=0.9):
    """resposta de sala curta e escura (cola os efeitos no mesmo espaço)"""
    t = tt(d)
    return np.stack([lp(noise(d), 5000) * np.exp(-t * 7), lp(noise(d), 5000) * np.exp(-t * 7)], 1) * 0.04


def mix_audio(path):
    from scipy.signal import fftconvolve
    n = int(END * SR)
    v = np.zeros(n)
    v[:min(n, len(voz))] = voz[:n]
    vi = np.array([np.sqrt(np.mean(v[i:i + 4800] ** 2)) for i in range(0, n - 4800, 4800)])
    v_db = 20 * np.log10(np.mean(vi[vi > np.percentile(vi, 40)]) + 1e-12)  # nível da voz falando
    mus = musica(END)
    mus *= 10 ** ((v_db - 17 - rms_db(mus)) / 20)  # música 17 dB abaixo da voz, do começo ao fim
    # ducking suave: a música desce mais 2 dB enquanto a Tia fala (ataque 60 ms, soltura 350 ms)
    act = np.repeat(voiced.astype(float), SR // 100)[:n]
    act = np.pad(act, (0, max(0, n - len(act))))
    duck = np.empty(n)
    g, up, dn = 0.0, 1 - math.exp(-1 / (0.06 * SR)), 1 - math.exp(-1 / (0.35 * SR))
    for i in range(0, n, 48):
        tgt = act[i]
        g += ((up if tgt > g else dn) * 48) * (tgt - g)
        duck[i:i + 48] = g
    mus *= (10 ** (-2 * duck / 20))[:, None]
    fxbus = np.zeros((n, 2))
    for t0, name, g in SFX:
        y = fx(name)
        y = y / (np.max(np.abs(y)) + 1e-9)
        y *= 10 ** ((v_db - 9 + g) / 20) * 1.8  # efeitos ~10 dB abaixo da voz (acima da música)
        s = int(t0 * SR)
        e = min(n, s + len(y))
        fxbus[s:e] += y[:e - s]
    ir = sala_ir()
    wet = np.stack([fftconvolve(fxbus[:, c], ir[:, c])[:n] for c in range(2)], 1)
    fxbus = fxbus + wet * 0.9
    out = v[:, None] + mus[:n] + fxbus
    out[-int(0.2 * SR):] *= np.linspace(1, 0, int(0.2 * SR))[:, None]
    out /= max(1.0, np.max(np.abs(out)) / 0.95)
    out.astype(np.float32).tofile(path)
    print(f"voz {v_db:.1f} dBFS | música {rms_db(mus):.1f} dBFS (−17 dB, −2 dB sob a fala) | efeitos {len(SFX)}")


# ======================= MAIN =======================
if __name__ == "__main__":
    tmp = OUT + ".mix.f32"
    mix_audio(tmp)
    # loudnorm em 2 passadas: −14 LUFS, pico −1 dBTP
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", tmp,
                           "-af", "loudnorm=I=-14:TP=-1.5:LRA=4:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    js = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=4:linear=true:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}")
    _CAMS = precompute_camera()
    only = os.environ.get("FRAMES")  # ex.: FRAMES=0,300,900 -> só PNGs de teste
    if only:
        for n in map(int, only.split(",")):
            Image.frombytes("RGB", (W, H), render(n)).save(f"{OUT}_{n:05d}.png")
        sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", tmp, "-af", ln + ",aresample=48000",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high",
                           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", OUT],
                          stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for k, buf in enumerate(pool.imap(render, range(NF), chunksize=4)):
            ff.stdin.write(buf)
            if k % 150 == 0:
                print(f"quadro {k}/{NF}", flush=True)
    ff.stdin.close()
    ff.wait()
    os.remove(tmp)
    print("ok", OUT)
