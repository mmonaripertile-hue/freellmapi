#!/usr/bin/env python3
"""Tia Nastácia — Agachamento sumô 30 dias. Script único: corte de pausas, sincronia por palavra,
música e efeitos por síntese, animação SVG quadro a quadro, mix -14 LUFS e exportação.
Uso: python3 make_video.py [--test t1,t2,...]"""
import sys, os, re, json, math, random, subprocess, importlib.util
import numpy as np, soundfile as sf, librosa, scipy.signal as ss
from multiprocessing import Pool
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = "/root/.claude/skills/synced/fbb2554b-8b42-43d1-9fc7-3516032fe5a0_465c458f-2a1e-44d2-b091-ab9eb10a7b5a/personagem-tia-nastacia-2d-vetorial-inflado/SKILL.md"
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
FPS, SR, W, H = 30, 48000, 1080, 1920

# ------------------------------------------------------------------ personagem (código da skill)
tp = os.path.join(HERE, "tia_nastacia.py")
if not os.path.exists(tp):
    md = open(SKILL, encoding="utf-8").read()
    code = [b for b in re.findall(r"```python\n(.*?)```", md, re.S) if b.startswith('"""Tia Nast')][0]
    open(tp, "w", encoding="utf-8").write(code)
spec = importlib.util.spec_from_file_location("tia_nastacia", tp)
tn = importlib.util.module_from_spec(spec); spec.loader.exec_module(tn)
C = tn.C

# pose extra (só ângulos, mesma construção): canela da vista de frente e inclinação do tênis de lado
FRONT_SHIN = {}
_orig_pf = tn._perna_frente
def _perna_frente_ik(x, y, ang, costas, lado):
    if lado not in FRONT_SHIN:
        return _orig_pf(x, y, ang, costas, lado)
    th, sa = FRONT_SHIN[lado]
    cores = (C["pele"], C["pele_sombra"], C["pele_brilho"])
    kx, ky = tn._pt(x, y, th, 165); ax, ay = tn._pt(kx, ky, sa, 160)
    ext = lambda t: tn._lerp(32, 18, t) + 5 * math.sin(math.pi * min(1, t / 0.75)) * (1 - t * 0.6)
    inn = lambda t: tn._lerp(32, 18, t) + 13 * math.sin(math.pi * min(1, t / 0.7)) * (1 - t * 0.6)
    fr, tr = (inn, ext) if lado == "e" else (ext, inn)
    coxa_lat = lambda t: tn._lerp(66, 34, t ** 1.1)
    L = 165
    short = (f'<rect x="-90" y="-80" width="180" height="{80 + L*tn.SHORT_ATE:.0f}" fill="{C["short"]}"/>'
             f'<rect x="{-66 if lado == "e" else 52}" y="-80" width="14" height="{80 + L*tn.SHORT_ATE:.0f}" fill="{C["faixa"]}"/>'
             f'<path d="M-80,{L*tn.SHORT_ATE:.0f} L80,{L*tn.SHORT_ATE:.0f}" stroke="{C["contorno_short"]}" stroke-width="5"/>')
    dd = -1 if lado == "e" else 1
    t = (f'<path d="M-26,-10 Q-32,22 0,26 Q32,22 26,-10 Q0,-22 -26,-10 Z" fill="{C["tenis"]}" stroke="{C["contorno_tenis"]}" stroke-width="{tn.SW}"/>'
         f'<path d="M-28,16 Q0,26 28,16" fill="none" stroke="{C["sola"]}" stroke-width="7"/>'
         f'<path d="M{dd*4},2 L{dd*22},-4" stroke="{C["tenis_risco"]}" stroke-width="5" stroke-linecap="round"/>')
    return (tn.peca(kx, ky, sa, 160, fr, tr, cores, brilhos=((0.3, 0.3), (0.72, 0.2))) +
            f'<g transform="translate({ax:.1f},{ay+6:.1f})">{t}</g>' +
            tn.peca(x, y, th, L, coxa_lat, coxa_lat, cores, extra_dentro=short, brilhos=((0.72, 0.26),)))
tn._perna_frente = _perna_frente_ik
FOOT_INC = []
_orig_tenis = tn.tenis_lado
tn.tenis_lado = lambda x, y, inc: _orig_tenis(x, y, FOOT_INC.pop(0) if FOOT_INC else inc)

# ------------------------------------------------------------------ util
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def sstep(t): t = clamp(t); return t * t * (3 - 2 * t)
def eio(t): t = clamp(t); return 0.5 - 0.5 * math.cos(math.pi * t)
def eout(t): t = clamp(t); return 1 - (1 - t) ** 3
def ein(t): t = clamp(t); return t ** 3
def eback(t, s=1.9): t = clamp(t) - 1; return 1 + (s + 1) * t ** 3 + s * t ** 2
def pop(t, d=0.22): return eback(t / d) if t >= 0 else 0.0

# ------------------------------------------------------------------ 1. áudio: corte das pausas > 0,6 s
v, _ = librosa.load(os.path.join(HERE, "voz.mp3"), sr=SR, mono=True)
hop = SR // 100
rms = np.sqrt(np.convolve(v ** 2, np.ones(hop) / hop, "same"))[::hop]
db = 20 * np.log10(rms + 1e-9)
thr = np.percentile(db, 95) - 38
sil = db < thr
runs, s0 = [], None
for i, q in enumerate(list(sil) + [False]):
    if q and s0 is None: s0 = i
    if not q and s0 is not None: runs.append((s0 / 100, i / 100)); s0 = None
dur0 = len(v) / SR
remove = []
for a, b in runs:
    if a <= 0.01: remove.append((0.0, max(0.0, b - 0.04)))          # fala no 1º quadro
    elif b >= dur0 - 0.01: remove.append((a + 0.30, dur0))
    elif b - a > 0.6: remove.append((a + 0.30, b - 0.30))              # pausa longa -> 0,6 s
keep, cur = [], 0.0
for a, b in remove:
    if a > cur: keep.append((cur, a))
    cur = b
if cur < dur0: keep.append((cur, dur0))
xf = int(0.008 * SR); parts = []
for a, b in keep:
    seg = v[int(a * SR):int(b * SR)].copy()
    seg[:xf] *= np.linspace(0, 1, xf); seg[-xf:] *= np.linspace(1, 0, xf)
    parts.append(seg)
voice = np.concatenate(parts)
def src2dst(t):
    acc = 0.0
    for a, b in keep:
        if t < a: return acc
        if t <= b: return acc + (t - a)
        acc += b - a
    return acc
VDUR = len(voice) / SR
DUR = VDUR + 0.9
NF = int(math.ceil(DUR * FPS))
print(f"voz {dur0:.2f}s -> {VDUR:.2f}s; {len(remove)} cortes; vídeo {DUR:.2f}s")

# ------------------------------------------------------------------ 2. palavras (tempos do alinhamento) + legenda
raw = json.load(open(os.path.join(HERE, "words_orig.json"), encoding="utf-8"))
FIX = {"treinem": "tremem", "anastácia": "Nastácia"}
WORDS = []
for s, e, w in raw:
    t = re.sub(r"[^\wÀ-ÿ%]", "", w)
    t = FIX.get(t.lower(), t)
    WORDS.append([src2dst(s), src2dst(e), t[:1].upper() + t[1:]])
for i in range(len(WORDS) - 1):
    WORDS[i][1] = min(WORDS[i][1], WORDS[i + 1][0])
def Wt(i): return WORDS[i][0]
KEY = {"Agachamento", "Sumô", "30", "Pernas", "Fora", "Cadeira", "Invisível", "Semana", "1", "15", "Devagar", "Rápido",
       "Interna", "Coxas", "Adutores", "Esquece", "2", "20", "3", "Segundos", "Tremem", "Glúteos", "Ponta", "Panturrilhas",
       "4", "Joelhos", "Coluna", "Reta", "Fortes", "Firmes", "Escadas", "Fácil", "Academia", "Equipamentos", "Nastácia",
       "Siga", "Exercício", "Aparelho"}
# atividade de voz (para a pílula sumir nas pausas e para a boca)
vh = SR // FPS
venv = np.array([np.sqrt(np.mean(voice[i * vh:(i + 1) * vh] ** 2)) if i * vh < len(voice) else 0 for i in range(NF)])
vdb = 20 * np.log10(venv + 1e-9); vref = np.percentile(vdb[vdb > -70], 90)
talk = vdb > vref - 24
# boca: abre nos picos de sílaba, nunca mais de 4 quadros aberta
mouth = np.zeros(NF, bool); run = 0
for i in range(NF):
    loc = vdb[max(0, i - 3):i + 4].mean() if talk[i] else -99
    op = talk[i] and (vdb[i] >= loc - 2.5)
    if op and run >= 4: op = False
    run = run + 1 if op else 0
    mouth[i] = op
def caption_at(t):
    for i, (s, e, w) in enumerate(WORDS):
        nxt = WORDS[i + 1][0] if i + 1 < len(WORDS) else e + 0.4
        if s <= t < nxt:
            if t > e + 0.12:
                f = int(t * FPS)
                if not talk[min(f, NF - 1)] and not talk[min(f + 2, NF - 1)]: return None
            return w, s
    return None

# ------------------------------------------------------------------ 3. cenas (tempos a partir das palavras)
B = lambda i: Wt(i) - 0.10
SC = [("hook", 0.0), ("stance", B(18)), ("chair", B(28)), ("w1", B(37)), ("w2", B(65)), ("glute2", B(78)),
      ("w3", B(83)), ("w4", B(100)), ("knees", B(104)), ("spine", B(111)), ("res", B(115)), ("glute7", B(124)),
      ("stairs", B(128)), ("nogym", B(136)), ("cta", B(143)), ("end", DUR + 1)]
def scene_at(t):
    for k in range(len(SC) - 1):
        if SC[k][1] <= t < SC[k + 1][1]: return SC[k][0], t - SC[k][1], SC[k][1], SC[k + 1][1]
    return SC[-2][0], t - SC[-2][1], SC[-2][1], DUR

class Reps:
    """Agenda de repetições: descida com antecipação, pausa embaixo, subida com leve passada e assentamento."""
    def __init__(self, t0, t1, down, hold, up, rest, first_down=None, extra=0.0):
        self.ev = []; t = t0 if first_down is None else first_down
        while t + down + hold + up <= t1 + 0.05:
            self.ev.append((t, down, hold, up, extra)); t += down + hold + up + extra + rest
    def depth(self, t):
        for (a, dn, hd, up, ex) in self.ev:
            if t < a: break
            u = t - a
            if u < dn:
                k = u / dn
                return eio(k) - 0.04 * math.sin(math.pi * clamp(k / 0.2)) * (k < 0.2), "down"
            u -= dn
            if u < hd: return 1.0, "hold"
            u -= hd
            if u < up: return 1 - eout(u / up), "up"
            u -= up
            if u < ex: return 0.0, ("extra", u / ex)
            u -= ex
            if u < 0.45: return -0.035 * math.sin(math.pi * u / 0.45) * (1 - u / 0.45), "rest"
        return 0.0, "rest"
    def count(self, t):
        return sum(1 for (a, dn, hd, up, ex) in self.ev if t >= a + dn + hd + up)
    def done_times(self): return [a + dn + hd + up for (a, dn, hd, up, ex) in self.ev]
    def hold_spans(self): return [(a + dn, a + dn + hd) for (a, dn, hd, up, ex) in self.ev if hd > 0.5]

R_HOOK = Reps(-0.85, B(18), 0.8, 0.15, 0.55, 0.2)
s1, s2 = SC[3][1], SC[4][1]
R_W1 = Reps(s1 + 0.15, s2, 0.75, 0.1, 0.5, 0.25, first_down=s1 + 0.25)
# "desça devagar e suba rápido": uma repetição exatamente na fala
ev = [e for e in R_W1.ev if e[0] + 2.0 < Wt(41)]
ev.append((Wt(41), Wt(44) - Wt(41), 0.0, 0.32, 0.0))
t = Wt(44) + 0.32 + 0.35
while t + 1.6 < s2: ev.append((t, 0.8, 0.1, 0.45, 0.0)); t += 1.6
R_W1.ev = ev
hs = Wt(69); he = min(hs + 3.0, SC[5][1] - 0.45)
R_W2 = Reps(SC[4][1], SC[5][1], 0.6, 0.1, 0.45, 0.2)
R_W2.ev = [(SC[4][1] + 0.2, 0.6, 0.1, 0.45, 0.0)] if SC[4][1] + 1.6 < hs - 0.6 else []
R_W2.ev.append((hs - 0.6, 0.6, he - hs, 0.45, 0.0))
R_G2 = Reps(SC[5][1], SC[6][1], 0.6, 0.05, 0.5, 0.15, first_down=SC[5][1] + 0.05)
R_W3 = Reps(SC[6][1], SC[7][1], 0.6, 0.05, 0.5, 0.15, first_down=SC[6][1] + 0.3, extra=0.9)
R_W4 = Reps(SC[7][1], SC[9][1], 0.5, 0.05, 0.4, 0.15, first_down=SC[7][1] + 0.25)

# ------------------------------------------------------------------ 4. cinemática (IK das pernas)
L1, L2 = 165.0, 160.0
def ik(H, A, knee_sign):
    dx, dy = A[0] - H[0], A[1] - H[1]
    d = clamp(math.hypot(dx, dy), 30, L1 + L2 - 0.5)
    base = math.degrees(math.atan2(dx, dy))
    al = math.degrees(math.acos(clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1)))
    th = base + knee_sign * al
    kx, ky = tn._pt(H[0], H[1], th, L1)
    sh = math.degrees(math.atan2(A[0] - kx, A[1] - ky))
    return th, sh, (kx, ky)

S = 1.38; FLOORY = 1320
def stage_tf(offx=0, sc=1.0): return f"translate({540+offx:.1f},{FLOORY}) scale({S*sc:.4f}) translate(-200,-850)"
def stage2world(p, offx=0, sc=1.0): return (540 + offx + (p[0] - 200) * S * sc, FLOORY + (p[1] - 850) * S * sc)

def front_body(feet, extra_drop, sway=0.0, arms=None, lifts=(0, 0)):
    """feet: x dos tornozelos (esq, dir) no palco. Calcula a altura do quadril para alcançar o chão e aplica o agachamento."""
    hx = 200 + sway
    need = 0.0
    for lado, fx, lift in (("e", feet[0], lifts[0]), ("d", feet[1], lifts[1])):
        att = hx - 50 if lado == "e" else hx + 50
        h = abs(fx - att); reach = L1 + L2 - 3
        if lift < 1: need = max(need, 822 - math.sqrt(max(1, reach * reach - h * h)) - 499)
    drop = need + extra_drop
    dx, dy = sway, drop
    info = {"dx": dx, "dy": dy, "knees": {}, "hips": {}}
    for lado, fx, lift in (("e", feet[0], lifts[0]), ("d", feet[1], lifts[1])):
        Hp = (150, 499) if lado == "e" else (250, 499)
        A = (fx - dx, 822 - lift - dy)
        th, sh, K = ik(Hp, A, -1 if lado == "e" else 1)
        FRONT_SHIN[lado] = (th, sh)
        info["knees"][lado] = (K[0] + dx, K[1] + dy); info["hips"][lado] = (Hp[0] + dx, Hp[1] + dy)
        info["ankle_" + lado] = (fx, 822 - lift)
    return info

def side_body(hip, ankles, incs=(0, 0)):
    """hip: posição do quadril no palco; ankles: (trás, frente). Retorna ângulos de perna e posições."""
    dx, dy = hip[0] - 200, hip[1] - 505
    p = {}
    out = {"dx": dx, "dy": dy}
    for key, att, A in (("t", (196, 499), ankles[0]), ("f", (210, 511), ankles[1])):
        th, sh, K = ik(att, (A[0] - dx, A[1] - dy), 1)
        p["coxa_" + key] = th; p["joelho_" + key] = min(0, sh - th)
        out["knee_" + key] = (K[0] + dx, K[1] + dy); out["ankle_" + key] = A
    FOOT_INC[:] = [incs[0], incs[1]]
    return p, out

# ------------------------------------------------------------------ 5. gráficos
FONT = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 62)
FONTB = {sz: ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", sz) for sz in (30, 34, 36, 40, 44, 46, 52)}
def tw(txt, sz, bold=True): return (FONTB[sz] if bold else FONT).getlength(txt)
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")

def pill(cx, cy, txt, fill, color="#FFFFFF", sz=36, border="#FFFFFF", bw=5, scale=1.0, op=1.0, h=None, anchor="c"):
    if scale <= 0.01 or op <= 0.01: return ""
    w = tw(txt, sz) + 2 * sz * 0.75; h = h or sz * 1.75
    x0 = cx - w / 2 if anchor == "c" else cx
    return (f'<g opacity="{op:.3f}" transform="translate({x0 + w/2:.1f},{cy:.1f}) scale({scale:.3f})">'
            f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{fill}" stroke="{border}" stroke-width="{bw}"/>'
            f'<text x="0" y="{sz*0.36:.1f}" font-family="Inter" font-weight="800" font-size="{sz}" fill="{color}" text-anchor="middle">{esc(txt)}</text></g>')

def callout(pt, cx, cy, txt, fill, t_in, t, t_out=None, sz=34):
    a = t - t_in
    if a < 0: return ""
    sc = pop(a); op = 1.0
    if t_out is not None and t > t_out: op = clamp(1 - (t - t_out) / 0.25)
    if op <= 0: return ""
    ln = clamp(a / 0.18)
    ex, ey = lerp(cx, pt[0], ln), lerp(cy, pt[1], ln)
    return (f'<g opacity="{op:.3f}"><line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="#FFFFFF" stroke-width="4"/>'
            f'<circle cx="{pt[0]:.1f}" cy="{pt[1]:.1f}" r="{9*ln:.1f}" fill="#FFFFFF" stroke="{fill}" stroke-width="4"/>'
            + pill(cx, cy, txt, fill, sz=sz, scale=sc) + '</g>')

def muscle(P, Q, w, side, off, k=1.0, op=0.95, col="#E8263A"):
    """Músculo estriado vermelho com contorno branco, entre P e Q (palco), deslocado para o lado."""
    ang = math.atan2(Q[1] - P[1], Q[0] - P[0]); Lm = math.hypot(Q[0] - P[0], Q[1] - P[1])
    n = 18; up, dn = [], []
    for i in range(n + 1):
        u = i / n; ww = w * k * (math.sin(math.pi * u) ** 0.75) + 1.5
        up.append((u * Lm, off * side - ww)); dn.append((u * Lm, off * side + ww))
    pts = up + dn[::-1]
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z"
    stripes = ""
    for j in (-0.55, -0.2, 0.15, 0.5):
        sp = [(u * Lm, off * side + j * w * k * (math.sin(math.pi * u) ** 0.75)) for u in np.linspace(0.12, 0.88, 9)]
        stripes += f'<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in sp) + f'" fill="none" stroke="#A9101F" stroke-width="3" stroke-linecap="round"/>'
    return (f'<g opacity="{op:.3f}" transform="translate({P[0]:.1f},{P[1]:.1f}) rotate({math.degrees(ang):.1f})">'
            f'<path d="{d}" fill="{col}" stroke="#FFFFFF" stroke-width="4.5" stroke-linejoin="round"/>{stripes}'
            f'<ellipse cx="{Lm*0.4:.1f}" cy="{off*side - w*k*0.35:.1f}" rx="{Lm*0.18:.1f}" ry="3" fill="#FF8A8A" opacity="0.8"/></g>')

def ellipse_muscle(c, rx, ry, rot, k=1.0, op=0.95):
    stripes = "".join(f'<path d="M{-rx*0.7*k:.1f},{j*ry*k:.1f} Q0,{j*ry*k - 10:.1f} {rx*0.7*k:.1f},{j*ry*k:.1f}" fill="none" stroke="#A9101F" stroke-width="3"/>' for j in (-0.45, -0.1, 0.25, 0.55))
    return (f'<g opacity="{op:.3f}" transform="translate({c[0]:.1f},{c[1]:.1f}) rotate({rot:.1f})">'
            f'<ellipse rx="{rx*k:.1f}" ry="{ry*k:.1f}" fill="#E8263A" stroke="#FFFFFF" stroke-width="4.5"/>{stripes}</g>')

def check_icon(cx, cy, r, sc, ok=True):
    if sc <= 0.01: return ""
    if ok:
        g = f'<circle r="{r}" fill="#22AA64" stroke="#FFFFFF" stroke-width="6"/><path d="M{-r*0.45:.1f},{0:.1f} L{-r*0.1:.1f},{r*0.35:.1f} L{r*0.5:.1f},{-r*0.35:.1f}" fill="none" stroke="#FFFFFF" stroke-width="{r*0.22:.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
    else:
        g = f'<circle r="{r}" fill="#E8263A" stroke="#FFFFFF" stroke-width="6"/><path d="M{-r*0.38:.1f},{-r*0.38:.1f} L{r*0.38:.1f},{r*0.38:.1f} M{r*0.38:.1f},{-r*0.38:.1f} L{-r*0.38:.1f},{r*0.38:.1f}" stroke="#FFFFFF" stroke-width="{r*0.22:.1f}" stroke-linecap="round"/>'
    return f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sc:.3f})">{g}</g>'

def arrow(p, q, col="#FFC83B", w=12, prog=1.0):
    if prog <= 0: return ""
    qx, qy = lerp(p[0], q[0], prog), lerp(p[1], q[1], prog)
    a = math.atan2(qy - p[1], qx - p[0]); hl = w * 2.4
    bx, by = qx - hl * 0.8 * math.cos(a), qy - hl * 0.8 * math.sin(a)
    h1 = (qx - hl * math.cos(a - 0.5), qy - hl * math.sin(a - 0.5)); h2 = (qx - hl * math.cos(a + 0.5), qy - hl * math.sin(a + 0.5))
    return (f'<line x1="{p[0]:.1f}" y1="{p[1]:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="#0A1C54" stroke-width="{w+8}" stroke-linecap="round"/>'
            f'<line x1="{p[0]:.1f}" y1="{p[1]:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>'
            f'<path d="M{qx:.1f},{qy:.1f} L{h1[0]:.1f},{h1[1]:.1f} L{h2[0]:.1f},{h2[1]:.1f} Z" fill="{col}" stroke="#0A1C54" stroke-width="5" stroke-linejoin="round"/>')

def calendar(cx, cy, n, sc=1.0, flip=1.0, label="DIA"):
    if sc <= 0.01: return ""
    sy = max(0.05, abs(math.cos(math.pi * (1 - flip))) if flip < 1 else 1)
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sc:.3f})">'
            f'<rect x="-78" y="-78" width="156" height="168" rx="20" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/>'
            f'<path d="M-78,-58 Q-78,-78 -58,-78 L58,-78 Q78,-78 78,-58 L78,-30 L-78,-30 Z" fill="#E8263A" stroke="#0A1C54" stroke-width="6"/>'
            f'<text x="0" y="-42" font-family="Inter" font-weight="800" font-size="30" fill="#FFFFFF" text-anchor="middle">{label}</text>'
            f'<g transform="translate(0,30) scale(1,{sy:.3f})"><text x="0" y="28" font-family="Inter" font-weight="900" font-size="84" fill="#0A1C54" text-anchor="middle">{n}</text></g>'
            f'<circle cx="-40" cy="-84" r="9" fill="#0A1C54"/><circle cx="40" cy="-84" r="9" fill="#0A1C54"/></g>')

def counter(cx, cy, n, tot, sc=1.0, bump=0.0):
    if sc <= 0.01: return ""
    k = 1 + 0.18 * bump
    prog = clamp(n / tot)
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sc:.3f})">'
            f'<rect x="-120" y="-100" width="240" height="210" rx="28" fill="#0A1C54" opacity="0.55"/>'
            f'<g transform="translate(0,-8) scale({k:.3f})"><text x="0" y="30" font-family="Inter" font-weight="900" font-size="104" fill="#FFC83B" stroke="#0A1C54" stroke-width="10" paint-order="stroke" text-anchor="middle">{n}</text></g>'
            f'<text x="0" y="62" font-family="Inter" font-weight="800" font-size="28" fill="#FFFFFF" text-anchor="middle">DE {tot} REPS</text>'
            f'<rect x="-92" y="78" width="184" height="16" rx="8" fill="#FFFFFF" opacity="0.3"/>'
            f'<rect x="-92" y="78" width="{184*prog:.1f}" height="16" rx="8" fill="#FFC83B"/></g>')

def timer_badge(cx, cy, secs, sc=1.0, frac=0.0):
    if sc <= 0.01: return ""
    a = 2 * math.pi * frac; r = 52
    x2, y2 = r * math.sin(a), -r * math.cos(a)
    large = 1 if frac > 0.5 else 0
    arc = f'<path d="M0,{-r} A{r},{r} 0 {large} 1 {x2:.1f},{y2:.1f}" fill="none" stroke="#FFC83B" stroke-width="12" stroke-linecap="round"/>' if frac > 0.01 else ""
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sc:.3f})"><circle r="70" fill="#0A1C54" stroke="#FFFFFF" stroke-width="6"/>'
            f'<circle r="{r}" fill="none" stroke="#FFFFFF" stroke-opacity="0.25" stroke-width="12"/>{arc}'
            f'<text x="0" y="16" font-family="Inter" font-weight="900" font-size="46" fill="#FFFFFF" text-anchor="middle">0:0{secs}</text></g>')

def heat_zig(c, t, r=60, op=1.0):
    s = f'<g opacity="{op:.3f}"><circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r*(1+0.08*math.sin(t*20)):.1f}" fill="#FF8A1F" opacity="0.35"/>'
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3
        r1, r2 = r * 0.9, r * 1.45 + 6 * math.sin(t * 25 + k)
        x1, y1 = c[0] + r1 * math.cos(a), c[1] + r1 * math.sin(a)
        mx, my = c[0] + (r1 + r2) / 2 * math.cos(a + 0.12), c[1] + (r1 + r2) / 2 * math.sin(a + 0.12)
        x2, y2 = c[0] + r2 * math.cos(a), c[1] + r2 * math.sin(a)
        s += f'<path d="M{x1:.1f},{y1:.1f} L{mx:.1f},{my:.1f} L{x2:.1f},{y2:.1f}" fill="none" stroke="#FFFFFF" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
    return s + "</g>"

def sparkles(c, t, n=5, rad=90, op=1.0):
    s = ""
    for k in range(n):
        ph = (t * 1.6 + k / n) % 1.0
        a = k * 2.4 + 0.5
        x, y = c[0] + rad * math.cos(a), c[1] + rad * 0.8 * math.sin(a)
        sz = 22 * math.sin(math.pi * ph)
        s += f'<path transform="translate({x:.1f},{y:.1f}) scale({sz/22:.3f})" d="M0,-22 Q3,-3 22,0 Q3,3 0,22 Q-3,3 -22,0 Q-3,-3 0,-22 Z" fill="#FFF6C7" opacity="{op:.2f}"/>'
    return s

def chair_outline(x, y, op):
    """Cadeira invisível: contorno branco tracejado (palco)."""
    if op <= 0: return ""
    return (f'<g opacity="{op:.3f}" fill="none" stroke="#FFFFFF" stroke-width="7" stroke-dasharray="18 12" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M{x-80},{y} L{x+70},{y} L{x+70},{y+18} L{x-80},{y+18} Z" fill="#FFFFFF" fill-opacity="0.12"/>'
            f'<path d="M{x-80},{y} L{x-96},{y-190}"/><path d="M{x-70},{y+18} L{x-74},{y+170}"/><path d="M{x+60},{y+18} L{x+64},{y+170}"/></g>')

def stairs_svg(x0, run, rise, n):
    s = ""
    for k in range(n, 0, -1):
        x = x0 + k * run; y = 850 - k * rise
        s += f'<path d="M{x},{y} L{x+run*(n-k+1)+600},{y} L{x+run*(n-k+1)+600},{850} L{x},{850} Z" fill="#1D4DB5" stroke="#0A1C54" stroke-width="5"/>'
        s += f'<path d="M{x},{y} L{x+run*(n-k+1)+600},{y}" stroke="#5B8DF0" stroke-width="7"/>'
    return s

def dumbbell(cx, cy, sc):
    if sc <= 0.01: return ""
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sc:.3f}) rotate(-15)">'
            f'<rect x="-70" y="-9" width="140" height="18" rx="6" fill="#C9D3E8" stroke="#0A1C54" stroke-width="5"/>'
            f'<rect x="-92" y="-40" width="30" height="80" rx="8" fill="#3A4A6E" stroke="#0A1C54" stroke-width="5"/>'
            f'<rect x="62" y="-40" width="30" height="80" rx="8" fill="#3A4A6E" stroke="#0A1C54" stroke-width="5"/>'
            f'<rect x="-112" y="-28" width="22" height="56" rx="6" fill="#56678F" stroke="#0A1C54" stroke-width="5"/>'
            f'<rect x="90" y="-28" width="22" height="56" rx="6" fill="#56678F" stroke="#0A1C54" stroke-width="5"/></g>')

def gym(cx, cy, sc):
    if sc <= 0.01: return ""
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sc:.3f})">'
            f'<path d="M-95,60 L-95,-30 L0,-85 L95,-30 L95,60 Z" fill="#C9D3E8" stroke="#0A1C54" stroke-width="6" stroke-linejoin="round"/>'
            f'<rect x="-30" y="5" width="60" height="55" fill="#3A4A6E" stroke="#0A1C54" stroke-width="5"/>'
            f'<rect x="-70" y="-30" width="140" height="26" rx="6" fill="#0A1C54"/>'
            f'<text x="0" y="-10" font-family="Inter" font-weight="900" font-size="22" fill="#FFC83B" text-anchor="middle">ACADEMIA</text></g>')

def avatar(cx, cy, r):
    head = tn.cabeca_frente_nova(0, 0, "feliz")
    cid = "av"
    return (f'<g transform="translate({cx:.1f},{cy:.1f})"><clipPath id="{cid}"><circle r="{r}"/></clipPath>'
            f'<circle r="{r}" fill="#2A69DF"/><g clip-path="url(#{cid})"><g transform="translate(0,{r*0.22:.1f}) scale({r/95:.3f})">{head}</g></g>'
            f'<circle r="{r}" fill="none" stroke="#FFFFFF" stroke-width="5"/></g>')

# confete (física simples)
random.seed(7)
CONF = [dict(x=540 + random.uniform(-60, 60), y=330, vx=random.uniform(-900, 900), vy=random.uniform(-1500, -500),
             rot=random.uniform(0, 360), vr=random.uniform(-720, 720), c=random.choice(["#FFC83B", "#E8263A", "#22AA64", "#FFFFFF", "#F07918", "#7B4DDB"]),
             w=random.uniform(14, 24), h=random.uniform(8, 14)) for _ in range(90)]
def confetti(a):
    if a < 0 or a > 3.2: return ""
    s = ""
    for p in CONF:
        drag = math.exp(-1.4 * a)
        x = p["x"] + p["vx"] * (1 - drag) / 1.4 + 30 * math.sin(a * 5 + p["rot"])
        y = p["y"] + p["vy"] * (1 - drag) / 1.4 + 0.5 * 900 * a * a * 0.55
        flip = abs(math.cos(math.radians(p["rot"] + p["vr"] * a * 1.5)))
        s += f'<rect x="{-p["w"]/2:.1f}" y="{-p["h"]/2:.1f}" width="{p["w"]:.1f}" height="{p["h"]*flip+1:.1f}" fill="{p["c"]}" transform="translate({x:.1f},{y:.1f}) rotate({p["rot"]+p["vr"]*a:.1f})"/>'
    return f'<g opacity="{clamp((3.2-a)/0.6):.3f}">{s}</g>'

# ------------------------------------------------------------------ 6. câmera
CAMK = []  # (t, fx, fy, z, trans)
def camk(t, fx, fy, z, tr=0.3): CAMK.append((t, fx, fy, z, tr))
camk(0, 540, 960, 1.0, 0)
camk(B(50) + 0.05, 540, 1140, 1.8)                 # close na parte interna das coxas
camk(SC[4][1], 540, 960, 1.0, 0)
camk(Wt(74), 540, 1250, 1.7, 0.35)                 # coxas tremem
camk(SC[5][1], 470, 1120, 1.7, 0)                  # glúteos de lado
camk(SC[6][1], 540, 960, 1.0, 0)
camk(B(95) + 0.05, 560, 1150, 2.0)                  # close na panturrilha
camk(SC[7][1], 540, 960, 1.0, 0)
camk(SC[9][1], 520, 1000, 1.1, 0)                   # coluna reta
camk(SC[10][1], 540, 960, 1.0, 0)
camk(SC[11][1], 460, 1110, 1.7, 0)                 # glúteos firmes
camk(SC[12][1], 540, 960, 1.0, 0)
camk(SC[13][1], 540, 960, 1.0, 0)
def camera(t):
    k = max(i for i, c in enumerate(CAMK) if c[0] <= t)
    c = CAMK[k]; p = CAMK[k - 1] if k > 0 else c
    if c[4] == 0 or k == 0: fx, fy, z = c[1], c[2], c[3]
    else:
        u = eio((t - c[0]) / c[4])
        fx, fy, z = lerp(p[1], c[1], u), lerp(p[2], c[2], u), lerp(p[3], c[3], u)
    return fx, fy, z

# ------------------------------------------------------------------ 7. eventos de som
SFX = []
def sfx(t, name, g=0.0):
    if 0 <= t < DUR: SFX.append((t, name, g))

# ------------------------------------------------------------------ 8. quadro
BG = ('<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1F55C4"/></linearGradient>'
      '<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1F55C4"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
      '<radialGradient id="vig" cx="0.5" cy="0.45" r="0.75"><stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.22"/></radialGradient></defs>')
def background():
    return (f'<rect x="-1600" y="-1600" width="{W+3200}" height="{883+1600}" fill="url(#sky)"/>'
            f'<rect x="-1600" y="883" width="{W+3200}" height="2600" fill="url(#floor)"/>'
            f'<rect x="-1600" y="881" width="{W+3200}" height="5" fill="#346ACE"/>')

def rays(t, op):
    if op <= 0: return ""
    s = f'<g opacity="{op:.3f}" transform="translate(540,900) rotate({t*25:.1f})">'
    for k in range(16):
        a0 = k * 2 * math.pi / 16; a1 = a0 + math.pi / 16
        s += f'<path d="M0,0 L{2000*math.cos(a0):.0f},{2000*math.sin(a0):.0f} L{2000*math.cos(a1):.0f},{2000*math.sin(a1):.0f} Z" fill="#5B8DF0" opacity="0.35"/>'
    return s + "</g>"

def blink(t):
    return t > 1.0 and (t % 3.7) < 0.1

def frame_svg(fi):
    t = fi / FPS
    name, lt, t0, t1 = scene_at(t)
    expr = "falando" if mouth[min(fi, NF - 1)] else ("satisfeita" if blink(t) and not talk[min(fi, NF - 1)] else "feliz")
    world, overlay_stage, hud = [], [], []
    stage_extra = ""; offx = 0.0; tia_sc = 1.0
    view = "frente"; pose = {}; info = None
    breath = math.sin(2 * math.pi * t / 3.2)

    def front_squat(d, wide=135, arms="clasp", sway_amp=4, extra=0.0):
        nonlocal pose, info
        sway = sway_amp * math.sin(2 * math.pi * t / 2.9)
        info = front_body((200 - wide, 200 + wide), 140 * max(0, d) - 10 * min(0, d) * (-1) + extra + 1.5 * breath, sway)
        if arms == "clasp":
            pose = dict(ombro_e=15 + 12 * d, cotovelo_e=-120, ombro_d=15 + 12 * d, cotovelo_d=-120)
        else:
            pose = arms

    def side_squat(d, back=45, lean=18, drop=140, arms=None, tip=0.0):
        nonlocal pose, info, view
        view = "lado"
        lift = 0.0; incf = 0.0; xs = 0.0
        if tip > 0:
            th = math.radians(34 * tip); incf = -34 * tip
            lift = 68 * math.sin(th) + 18 * math.cos(th) - 18; xs = 68 - (68 * math.cos(th) - 18 * math.sin(th))
        hip = (200 - back * d + xs * 0.6, 505 + drop * max(0, d) + 8 * min(0, d) - lift + 1.2 * breath)
        p, info = side_body(hip, ((205 + xs, 830 - lift), (218 + xs, 830 - lift)), (incf, incf))
        p["tronco"] = 6 + lean * max(0, d)
        p.update(arms or dict(ombro_f=32 + 20 * d, cotovelo_f=112, ombro_t=26 + 20 * d, cotovelo_t=112))
        pose = p

    # ---------------- cenas
    if name == "hook":
        d, _ = R_HOOK.depth(t)
        front_squat(d)
        world.append(rays(t, clamp(1 - (t - 1.2) / 0.6) * 0.9))
    elif name == "stance":
        # passo lateral: transfere o peso, levanta o pé com arco e apoia afastado; depois o outro
        a1, a2 = lt - 0.1, lt - 0.1 - 0.75
        def step(a):
            u = clamp(a / 0.55); return eio(u), math.sin(math.pi * u) * 30 if 0 < u < 1 else 0
        u1, l1 = step(a1); u2, l2 = step(a2)
        fe = lerp(150, 65, u1); fd = lerp(250, 335, u2)
        shift = 14 * math.sin(math.pi * clamp(a1 / 0.55)) - 14 * math.sin(math.pi * clamp(a2 / 0.55))
        info = front_body((fe, fd), 6 + 1.5 * breath + 4 * (u1 + u2), shift + 3 * math.sin(2 * math.pi * t / 2.9), lifts=(l1, l2))
        pose = dict(ombro_e=25, cotovelo_e=-55, ombro_d=25, cotovelo_d=-55)  # mãos na cintura
        wa = Wt(19)
        if t >= wa:
            lp = (info["ankle_e"][0] + 18, info["ankle_e"][1] + 6); rp = (info["ankle_d"][0] - 18, info["ankle_d"][1] + 6)
            hud.append(("arrowsw", lp, rp, clamp((t - wa) / 0.3)))
        hud.append(("call", None, 540, 252, "PERNAS BEM ABERTAS", "#7B4DDB", wa, Wt(22) - 0.05))
        hud.append(("call", None, 540, 252, "PÉS PARA FORA", "#7B4DDB", Wt(22), None))
        if t >= Wt(24) - 0.1:
            hud.append(("feetout", info, clamp((t - Wt(24) + 0.1) / 0.35)))
    elif name == "chair":
        dn0 = SC[2][1] + 0.15; up0 = SC[3][1] - 0.75
        if t < up0: d = eio((t - dn0) / 1.5) - 0.04 * math.sin(math.pi * clamp((t - dn0) / 0.25))
        else: d = 1 - eout((t - up0) / 0.6)
        d = clamp(d, -0.05, 1)
        side_squat(d, back=85, lean=30, drop=128, arms=dict(ombro_f=20 + 62 * d, cotovelo_f=18, ombro_t=16 + 60 * d, cotovelo_t=18))
        ch_op = clamp((t - Wt(35) + 0.1) / 0.35) * (1 - clamp((t - up0 - 0.2) / 0.4))
        overlay_stage.append(chair_outline(112, 668, ch_op))
        if ch_op > 0: overlay_stage.append(sparkles((112, 650), t, 5, 120, ch_op))
        hud.append(("call", None, 540, 252, "CADEIRA INVISÍVEL", "#7B4DDB", Wt(35), up0 + 0.2))
    elif name in ("w1",):
        d, ph = R_W1.depth(t)
        front_squat(d)
        if Wt(41) - 0.05 <= t < Wt(44):
            hud.append(("call", None, 540, 252, "DESÇA DEVAGAR ↓", "#7B4DDB", Wt(41), Wt(44) - 0.05))
        if Wt(44) <= t < Wt(46) + 0.2:
            hud.append(("call", None, 540, 252, "SUBA RÁPIDO ↑", "#22AA64", Wt(44), Wt(46)))
        if t >= Wt(50):
            k = 1 + 0.22 * clamp(1 - d) if ph in ("up", "rest") else 1 + 0.1 * (1 - d)
            for lado in ("e", "d"):
                Hh, K = info["hips"][lado], info["knees"][lado]
                P = (lerp(Hh[0], K[0], 0.05), lerp(Hh[1], K[1], 0.05)); Q = (lerp(Hh[0], K[0], 0.85), lerp(Hh[1], K[1], 0.85))
                side = -1 if lado == "e" else 1
                overlay_stage.append(muscle(P, Q, 17, side, 24, k, op=clamp((t - Wt(50)) / 0.25)))
            Pm = ((info["knees"]["e"][0] + info["hips"]["e"][0]) / 2 + 30, (info["knees"]["e"][1] + info["hips"]["e"][1]) / 2)
            hud.append(("callw", stage2world(Pm), 250, 640, "ADUTORES", "#E8263A", Wt(55), None))
            hud.append(("callw", stage2world((Pm[0] + 140, Pm[1] + 10)), 790, 780, "ESQUECIDOS", "#E8263A", Wt(62), None))
    elif name == "w2":
        d, ph = R_W2.depth(t)
        trem = 0.0
        if ph == "hold" and t >= Wt(74) - 0.1:
            trem = 2.4 * math.sin(t * 2 * math.pi * 9.5) + 1.2 * math.sin(t * 2 * math.pi * 13.7)
        front_squat(d, extra=trem)
        for a, b in R_W2.hold_spans():
            if a - 0.2 <= t < b + 0.35:
                secs = min(3, int((t - a) / ((b - a) / 3)) + 1) if t >= a else 0
                hud.append(("timer", secs, clamp((t - a) / (b - a)), pop(t - a + 0.2), b))
        if t >= Wt(74) - 0.1 and ph == "hold":
            for lado in ("e", "d"):
                Hh, K = info["hips"][lado], info["knees"][lado]
                overlay_stage.append(heat_zig((lerp(Hh[0], K[0], 0.55), lerp(Hh[1], K[1], 0.55)), t, 34, clamp((t - Wt(74) + 0.1) / 0.2)))
            hud.append(("callw", stage2world((info["knees"]["d"][0] - 20, info["knees"]["d"][1] - 40)), 800, 720, "TREMEM!", "#E8263A", Wt(75), None))
    elif name == "glute2":
        d, ph = R_G2.depth(t)
        side_squat(d)
        k = 1 + 0.25 * (1 - d) if ph in ("up", "rest") else 1.0
        gc = (info["dx"] + 200 - 54, info["dy"] + 505 - 4)
        overlay_stage.append(ellipse_muscle(gc, 36, 42, pose["tronco"], k, clamp(lt / 0.25)))
        hud.append(("callw", stage2world(gc), 250, 640, "GLÚTEOS", "#E8263A", SC[5][1] + 0.1, None))
    elif name == "w3":
        d, ph = R_W3.depth(t)
        tip = 0.0
        if isinstance(ph, tuple):
            u = ph[1]; tip = eout(u / 0.35) if u < 0.35 else (1.0 if u < 0.62 else 1 - eio((u - 0.62) / 0.38))
        side_squat(d, tip=tip)
        if t >= Wt(85):
            hud.append(("call", None, 540, 252, "PONTA DOS PÉS", "#7B4DDB", Wt(85), B(95) - 0.1))
        if t >= B(95):
            K, A = info["knee_f"], info["ankle_f"]
            P = (lerp(K[0], A[0], 0.08), lerp(K[1], A[1], 0.08)); Q = (lerp(K[0], A[0], 0.72), lerp(K[1], A[1], 0.72))
            overlay_stage.append(muscle(P, Q, 17, 1, 22, 0.9 + 0.3 * tip, op=clamp((t - B(95)) / 0.25)))
            hud.append(("callw", stage2world(((P[0] + Q[0]) / 2 - 30, (P[1] + Q[1]) / 2)), 270, 760, "PANTURRILHAS", "#E8263A", Wt(98), None))
    elif name in ("w4", "knees"):
        d, ph = R_W4.depth(t)
        front_squat(d)
        if name == "knees":
            pr = clamp((t - Wt(106)) / 0.35)
            for lado in ("e", "d"):
                K = info["knees"][lado]; A = info["ankle_" + lado]
                hud.append(("arrowstage", (K[0], K[1] + 30), (A[0] + (-1 if lado == "e" else 1) * 2, A[1] - 30), pr, "#22AA64"))
            hud.append(("call", None, 540, 252, "JOELHO NA DIREÇÃO DO PÉ", "#22AA64", Wt(106), None))
            hud.append(("check", 880, 640, Wt(110)))
    elif name == "spine":
        u = clamp(lt / 0.4)
        side_squat(0.55 * eio(u) + 0.02 * math.sin(t * 3))
        tr = math.radians(pose["tronco"])
        hip = (info["dx"] + 200, info["dy"] + 505)
        sh = (hip[0] + 205 * math.sin(tr), hip[1] - 205 * math.cos(tr))
        o = (-62 * math.cos(tr), -62 * math.sin(tr))
        p1 = stage2world((hip[0] + o[0], hip[1] + o[1])); p2 = stage2world((sh[0] + o[0], sh[1] + o[1]))
        hud.append(("line", p1, p2, clamp((t - Wt(113)) / 0.3)))
        hud.append(("call", None, 540, 252, "COLUNA RETA", "#22AA64", Wt(113), None))
        hud.append(("check", 880, 640, Wt(113) + 0.35))
    elif name == "res":
        g = eio((t - Wt(118)) / 0.6)
        d = 0.45 * g + 0.04 * math.sin(t * 2.2)
        arms = dict(ombro_e=lerp(15, 90, g), cotovelo_e=lerp(-120, 95, g), ombro_d=lerp(15, 90, g), cotovelo_d=lerp(-120, 95, g))
        front_squat(d, arms=arms)
        if t >= Wt(119):
            grow = 0.75 + 0.35 * eout((t - Wt(119)) / 0.9) + 0.04 * math.sin(t * 8)
            for lado in ("e", "d"):
                Hh, K = info["hips"][lado], info["knees"][lado]
                P = (lerp(Hh[0], K[0], 0.25), lerp(Hh[1], K[1], 0.25)); Q = (lerp(Hh[0], K[0], 1.02), lerp(Hh[1], K[1], 1.02))
                overlay_stage.append(muscle(P, Q, 24, 1, 0, grow, op=clamp((t - Wt(119)) / 0.25)))
            hud.append(("callw", stage2world(info["knees"]["d"]), 820, 760, "+ FORTES", "#22AA64", Wt(123), None))
            hud.append(("call", None, 540, 252, "PERNAS MAIS FORTES", "#22AA64", Wt(119), None))
    elif name == "glute7":
        sq = 0.12 + 0.1 * math.sin(t * 2 * math.pi * 1.1)
        side_squat(sq, arms=dict(ombro_f=-10, cotovelo_f=70, ombro_t=-14, cotovelo_t=70))
        gc = (info["dx"] + 200 - 54, info["dy"] + 505 - 4)
        firm = 0.85 + 0.2 * eout(lt / 0.6) + 0.05 * math.sin(t * 2 * math.pi * 2.2)
        overlay_stage.append(ellipse_muscle(gc, 36, 42, pose["tronco"], firm, clamp(lt / 0.2)))
        overlay_stage.append(sparkles(gc, t, 6, 70))
        hud.append(("callw", stage2world(gc), 260, 640, "MAIS FIRMES", "#22AA64", Wt(127), None))
    elif name == "stairs":
        view = "lado"
        run, rise, X0 = 120, 58, 160
        hdur = 0.62
        tau = 1.0 + max(0.0, (lt - 0.15) / hdur)
        tau = min(tau, 5.9)
        fxk = lambda k: X0 + k * run + 58
        ayk = lambda k: 830 - k * rise
        hipx = fxk(tau) - run / 2; hipy = ayk(tau - 1) - 312 + 7 * math.sin(2 * math.pi * tau)
        i = int(tau); u = tau - i
        feet = {}
        for foot, parity in (("A", 1), ("B", 0)):
            if (i % 2) == (parity % 2):   # pé de apoio no degrau i
                feet[foot] = (fxk(i), ayk(i))
            else:                         # pé em balanço: degrau i-1 -> i+1
                ux = sstep((u - 0.15) / 0.75); uy = sstep(u / 0.6)
                x = lerp(fxk(i - 1), fxk(i + 1), ux); y = lerp(ayk(i - 1), ayk(i + 1), uy) - 26 * math.sin(math.pi * clamp(u))
                feet[foot] = (x, y)
        p, info = side_body((hipx, hipy), (feet["B"], feet["A"]))
        ph = math.pi * tau
        p.update(tronco=12, ombro_f=-26 * math.cos(ph), cotovelo_f=55, ombro_t=26 * math.cos(ph), cotovelo_t=55)
        pose = p
        stage_extra = stairs_svg(X0 - 2, run, rise, 7)
        offx = -(hipx - 200) * S
        CAMY = (hipy - 505) * S
        world_shift_y = -CAMY * 0.85
        hud.append(("call", None, 540, 252, "SUBIR ESCADAS", "#22AA64", Wt(129), Wt(134) - 0.05))
        hud.append(("call", None, 540, 252, "MAIS FÁCIL", "#22AA64", Wt(134), None))
        hud.append(("check", 880, 640, Wt(135)))
    elif name == "nogym":
        g = 22 * math.sin(2 * math.pi * t / 1.6)
        info = front_body((150, 250), 6 + 1.5 * breath, 4 * math.sin(2 * math.pi * t / 2.6))
        pose = dict(ombro_e=30 + 0.6 * g, cotovelo_e=70 + g, ombro_d=30 - 0.6 * g, cotovelo_d=70 - g)
        hud.append(("icon", "gym", 240, 640, Wt(138)))
        hud.append(("icon", "dumb", 840, 640, Wt(141)))
    elif name == "cta":
        tc = Wt(155)
        g = clamp((t - tc + 0.4) / 0.35)
        if t < tc - 0.4:
            pz = 40 + 8 * math.sin(2 * math.pi * t / 1.4)
            pose = dict(ombro_e=20, cotovelo_e=-40, ombro_d=pz + 60 * eout(lt / 0.4), cotovelo_d=60 - 40 * eout(lt / 0.4))
        else:
            gg = eback(g, 1.3)
            pose = dict(ombro_e=lerp(20, 90, gg), cotovelo_e=lerp(-40, 95, gg), ombro_d=lerp(108, 90, gg), cotovelo_d=lerp(20, 95, gg))
        hop_ = 0.0
        if t >= tc: a = t - tc; hop_ = -18 * max(0, math.sin(math.pi * clamp(a / 0.45))) if a < 0.45 else 0
        info = front_body((150, 250), 6 + 1.5 * breath + hop_, 4 * math.sin(2 * math.pi * t / 2.6))
        tia_sc = 0.84
    else:
        front_squat(0)

    # ---------------- monta a Tia
    if view == "lado":
        if "tronco" not in pose: pose["tronco"] = 6
        body = tn._lado(dict(tn.POSE_LADO, **pose), expr)
    else:
        body = tn._frente_nova(dict(tn.POSE_FRENTE, **pose), expr)
    dx, dy = info["dx"], info["dy"]
    shadow_w = 120 if view == "frente" else 110
    shadow_x = 200 + dx if view == "frente" else (info["ankle_t"][0] + info["ankle_f"][0]) / 2 - 10
    shadow_y = 866
    if name == "stairs":
        shadow_y = min(info["ankle_t"][1], info["ankle_f"][1]) + 36
    stage = (f'<g transform="{stage_tf(offx if name != "stairs" else offx, tia_sc)}">{stage_extra}'
             f'<ellipse cx="{shadow_x:.1f}" cy="{shadow_y}" rx="{shadow_w + 0.15*abs(dy):.1f}" ry="13" fill="#000" opacity="0.2"/>'
             f'<g transform="translate({dx:.2f},{dy:.2f})"><g stroke-linecap="round">{body}</g></g>'
             + "".join(overlay_stage) + '</g>')

    # câmera + tremida de impacto
    fx, fy, z = camera(t)
    z *= 1 + 0.012 * math.sin(2 * math.pi * t / 7)
    shx = shy = 0.0
    if t < 0.5: z *= 1 + 0.38 * (1 - eout(t / 0.38)); shx = 14 * math.exp(-t * 9) * math.sin(t * 70); shy = 10 * math.exp(-t * 9) * math.cos(t * 60)
    if name == "stairs": fy += -world_shift_y / 1.0
    camtf = f"translate({540+shx:.1f},{960+shy:.1f}) scale({z:.4f}) translate({-fx:.1f},{-fy:.1f})"
    def w2s(p): return (540 + shx + (p[0] - fx) * z, 960 + shy + (p[1] - fy) * z)
    def st2s(p): return w2s(stage2world(p, offx, tia_sc))

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', BG,
           f'<g transform="{camtf}">', background(), *world, stage, '</g>',
           '<rect width="1080" height="1920" fill="url(#vig)"/>']

    # ---------------- HUD
    if Wt(10) - 0.05 <= t < SC[14][1]:
        out.append(pill(540, 172, "Agachamento Sumô", "#FFFFFF", "#0B0B13", sz=40, border="#0B0B13", bw=3, scale=pop(t - Wt(10) + 0.05)))
    weeks = [(Wt(37), "SEMANA 1"), (Wt(65), "SEMANA 2"), (Wt(83), "SEMANA 3"), (Wt(100), "SEMANA 4")]
    for k, (ws, lab) in enumerate(weeks):
        we = weeks[k + 1][0] if k + 1 < len(weeks) else SC[10][1]
        if ws - 0.05 <= t < we:
            out.append(pill(70, 330, lab, "#F07918", sz=44, bw=6, scale=pop(t - ws + 0.05), anchor="l"))
    # calendário
    cal = None
    if t < SC[1][1]:
        if t >= Wt(16) - 0.05: cal = (850, 470, "30", 1.25 * pop(t - Wt(16) + 0.05, 0.25), 1.0, "DIAS")
    elif t < SC[3][1]: cal = (900, 350, "30", 1.0, 1.0, "DIAS")
    elif t < SC[14][1]:
        spans = [(SC[3][1], SC[4][1], 1, 7), (SC[4][1], SC[6][1], 8, 14), (SC[6][1], SC[7][1], 15, 21), (SC[7][1], SC[10][1], 22, 29), (SC[10][1], SC[14][1], 30, 30)]
        for a, b, n0, n1 in spans:
            if a <= t < b:
                n = int(lerp(n0, n1 + 0.999, clamp((t - a) / max(0.1, (b - a) * 0.8))))
                n = min(n, n1); cal = (900, 350, str(n), 1.0, clamp((t - a) / 0.3), "DIA")
    if cal:
        out.append(calendar(cal[0], cal[1], cal[2], cal[3], cal[4], cal[5]))
    if name == "hook":
        qa = t - 0.0
        out.append(f'<g transform="translate(190,520) rotate({-12 + 6*math.sin(t*3):.1f}) scale({pop(qa, 0.3):.3f})">'
                   f'<text x="0" y="60" font-family="Inter" font-weight="900" font-size="200" fill="#FFC83B" stroke="#0A1C54" stroke-width="14" paint-order="stroke" text-anchor="middle">?</text></g>')
    # contador
    for R, a, b, tot in ((R_W1, SC[3][1], SC[4][1], 15), (R_W4, SC[7][1], SC[9][1], 30), (R_W2, SC[4][1], SC[5][1], 20)):
        if a <= t < b and Wt({15: 39, 30: 102, 20: 67}[tot]) - 0.05 <= t:
            n = R.count(t); last = max([x for x in R.done_times() if x <= t], default=-9)
            out.append(counter(905, 1170, n, tot, pop(t - Wt({15: 39, 30: 102, 20: 67}[tot]) + 0.05), clamp(1 - (t - last) / 0.2)))
    for item in hud:
        kind = item[0]
        if kind in ("call", "callw"):
            _, pt, cx, cy, txt, col, ti, to = item[:8]
            if kind == "callw": pt = w2s(pt)
            if pt is None:
                a = t - ti
                if a < 0: continue
                op = 1.0 if to is None else clamp(1 - (t - to) / 0.2)
                out.append(pill(cx, cy, txt, col, sz=36, bw=5, scale=pop(a), op=op))
            else:
                out.append(callout(pt, cx, cy, txt, col, ti, t, to))
        elif kind == "arrowsw":
            _, lp, rp, pr = item
            a, b = st2s(lp), st2s(rp); m = ((a[0] + b[0]) / 2, a[1] + 40)
            out.append(arrow(m, (a[0], m[1]), prog=pr) + arrow(m, (b[0], m[1]), prog=pr))
        elif kind == "feetout":
            _, inf, pr = item
            for lado, sg in (("e", -1), ("d", 1)):
                A = st2s(inf["ankle_" + lado]); out.append(arrow((A[0], A[1] + 20), (A[0] + sg * 110, A[1] - 50), w=10, prog=pr))
        elif kind == "arrowstage":
            _, p, q, pr, col = item
            out.append(arrow(st2s(p), st2s(q), col=col, w=10, prog=pr))
        elif kind == "check":
            _, cx, cy, ti = item
            out.append(check_icon(cx, cy, 52, pop(t - ti)))
        elif kind == "line":
            _, p1, p2, pr = item
            a, b = w2s(p1), w2s(p2)
            if pr > 0:
                out.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{lerp(a[0], b[0], pr):.1f}" y2="{lerp(a[1], b[1], pr):.1f}" stroke="#22AA64" stroke-width="14" stroke-linecap="round" stroke-dasharray="1 0"/>'
                           f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{lerp(a[0], b[0], pr):.1f}" y2="{lerp(a[1], b[1], pr):.1f}" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round"/>')
        elif kind == "timer":
            _, secs, frac, sc, b = item
            op = clamp(1 - (t - b) / 0.3)
            if secs > 0: out.append(f'<g opacity="{op:.3f}">' + timer_badge(880, 640, secs, sc, frac) + '</g>')
        elif kind == "icon":
            _, ic, cx, cy, ti = item
            a = t - ti
            if a >= -0.0:
                sc = pop(a, 0.25); bob = 6 * math.sin(t * 3 + cx)
                out.append(gym(cx, cy + bob, sc) if ic == "gym" else dumbbell(cx, cy + bob, sc))
                out.append(check_icon(cx + 70, cy - 60 + bob, 40, pop(a - 0.25), ok=False))
    if name == "cta":
        ta = SC[14][1]; tc = Wt(155)
        out.append(f'<g transform="translate(540,196) scale({pop(t - ta, 0.3):.3f})"><rect x="-430" y="-56" width="860" height="112" rx="18" fill="#FFC83B" stroke="#0A1C54" stroke-width="6"/>'
                   f'<text x="0" y="20" font-family="Inter" font-weight="900" font-size="58" fill="#0A1C54" text-anchor="middle">SIGA A TIA NASTÁCIA</text></g>')
        cs = pop(t - ta - 0.25, 0.3)
        if cs > 0.01:
            clicked = t >= tc
            press = 1 - 0.12 * math.sin(math.pi * clamp((t - tc + 0.08) / 0.2)) if tc - 0.08 <= t < tc + 0.12 else 1
            bcol, btx = ("#8C93A6", "Seguindo") if clicked else ("#E8263A", "Seguir")
            out.append(f'<g transform="translate(540,350) scale({cs:.3f})"><rect x="-400" y="-62" width="800" height="124" rx="62" fill="#0A1C54" stroke="#FFFFFF" stroke-width="5"/>'
                       + avatar(-335, 0, 48) +
                       f'<text x="-270" y="14" font-family="Inter" font-weight="800" font-size="40" fill="#FFFFFF">@tianastacia.dicas</text>'
                       f'<g transform="translate(270,0) scale({press:.3f})"><rect x="-105" y="-40" width="210" height="80" rx="40" fill="{bcol}"/>'
                       f'<text x="0" y="13" font-family="Inter" font-weight="800" font-size="36" fill="#FFFFFF" text-anchor="middle">{btx}</text></g></g>')
            # cursor de mão que clica
            ca = t - (tc - 0.7)
            if 0 <= ca < 1.3:
                u = eio(ca / 0.6)
                hx_, hy_ = lerp(900, 830, u), lerp(560, 372, u)
                pr = 0.88 if tc - 0.06 <= t < tc + 0.1 else 1.0
                op = clamp((1.3 - ca) / 0.3)
                out.append(f'<g opacity="{op:.3f}" transform="translate({hx_:.1f},{hy_:.1f}) scale({pr:.2f})"><path d="M0,0 L0,62 L15,48 L27,74 L39,68 L27,43 L47,43 Z" fill="#FFFFFF" stroke="#0A1C54" stroke-width="5" stroke-linejoin="round"/></g>')
        out.append(confetti(t - tc))
    # legenda palavra a palavra
    cap = caption_at(t)
    if cap:
        w, ws = cap
        col = "#DE7800" if w in KEY else "#0B0B13"
        wd = tw(w, 0, bold=False) + 48
        sc = 0.9 + 0.1 * eout((t - ws) / 0.1)
        out.append(f'<g transform="translate(540,1398) scale({sc:.3f})"><rect x="{-wd/2:.1f}" y="-38" width="{wd:.1f}" height="76" rx="14" fill="#ECEBEE"/>'
                   f'<text x="0" y="22" font-family="Inter" font-weight="700" font-size="62" fill="{col}" text-anchor="middle">{esc(w)}</text></g>')
    out.append("</svg>")
    return "".join(out)

# ------------------------------------------------------------------ 9. efeitos sonoros (eventos)
sfx(0.0, "impact", 3); sfx(0.0, "whoosh", 0)
sfx(Wt(10) - 0.05, "pop", -2); sfx(Wt(16) - 0.05, "slam", 0)
sfx(SC[1][1] + 0.1, "whoosh", -4)
sfx(Wt(19), "pop"); sfx(Wt(22), "pop"); sfx(Wt(24) - 0.1, "whoosh", -6)
sfx(SC[2][1], "whoosh", -5); sfx(Wt(35), "shimmer", -2); sfx(Wt(35), "pop", -4)
for ws in (Wt(37), Wt(65), Wt(83), Wt(100)): sfx(ws - 0.05, "page", 0); sfx(ws - 0.05, "pop", -5)
sfx(Wt(41), "pop", -5); sfx(Wt(44), "swoosh_up", -4)
sfx(B(50) + 0.05, "whoosh", -2); sfx(Wt(55), "pop"); sfx(Wt(62), "buzz", -3)
for R, lim in ((R_W1, SC[4][1]), (R_W4, SC[9][1]), (R_W2, SC[5][1])):
    for x in R.done_times():
        if x < lim: sfx(x, "click", -2)
for a, b in R_W2.hold_spans():
    for k in range(3): sfx(a + k * (b - a) / 3, "tick", 0)
sfx(Wt(74), "whoosh", -6); sfx(Wt(75), "sizzle", -2)
sfx(SC[5][1] + 0.1, "pop")
sfx(Wt(85), "pop", -4); sfx(B(95) + 0.05, "whoosh", -2); sfx(Wt(98), "pop")
for (a, dn, hd, up, ex) in R_W3.ev: sfx(a + dn + hd + up + 0.05, "tickup", -6)
sfx(Wt(106), "pop", -3); sfx(Wt(110), "ding"); sfx(SC[9][1], "whoosh", -6); sfx(Wt(113) + 0.35, "ding")
sfx(Wt(119), "grow", -1); sfx(Wt(123), "pop")
sfx(SC[11][1], "whoosh", -6); sfx(Wt(127), "shimmer", -1)
sfx(Wt(129), "pop", -3); sfx(Wt(135), "ding")
for k in range(5): sfx(SC[12][1] + 0.15 + 0.62 * k + 0.45, "step", -4)
sfx(Wt(138), "pop"); sfx(Wt(138) + 0.25, "buzz", -5); sfx(Wt(141), "pop"); sfx(Wt(141) + 0.25, "buzz", -5)
sfx(SC[14][1], "whoosh", -3); sfx(SC[14][1] + 0.05, "pop", -2)
sfx(Wt(155) - 0.02, "button", 0); sfx(Wt(155), "confetti", 0); sfx(Wt(155) + 0.05, "fanfare", -2)

# ------------------------------------------------------------------ 10. síntese: efeitos e música
rng = np.random.default_rng(3)
def env_exp(n, tau): return np.exp(-np.arange(n) / (tau * SR))
def tvf(x, f0, f1, kind="low"):
    """filtro de 2ª ordem com corte variando (blocos)."""
    y = np.zeros_like(x); zi = np.zeros(2); bl = 256; n = len(x)
    for i in range(0, n, bl):
        fc = np.clip(np.interp(i, [0, n], [f0, f1]) if np.isscalar(f0) else f0[i], 40, SR / 2 - 100)
        b, a = ss.butter(2, fc / (SR / 2), kind)
        if i == 0: zi = ss.lfilter_zi(b, a) * 0
        y[i:i + bl], zi = ss.lfilter(b, a, x[i:i + bl], zi=zi)
    return y
def synth(name):
    t = lambda d: np.arange(int(d * SR)) / SR
    if name == "whoosh":
        d = 0.42; n = int(d * SR); x = rng.standard_normal(n)
        fc = 300 + 4200 * np.sin(np.pi * np.linspace(0, 1, n)) ** 2
        y = tvf(x, fc, None, "low") - 0.5 * tvf(x, fc * 0.4, None, "low")
        return y * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    if name == "swoosh_up":
        d = 0.3; n = int(d * SR); x = rng.standard_normal(n)
        fc = np.linspace(500, 5000, n); return tvf(x, fc, None, "low") * np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    if name in ("impact", "slam"):
        d = 0.9 if name == "impact" else 0.45; tt = t(d)
        f = 38 + 70 * np.exp(-tt * 14); ph = 2 * np.pi * np.cumsum(f) / SR
        y = np.sin(ph) * env_exp(len(tt), 0.28 if name == "impact" else 0.12)
        nz = tvf(rng.standard_normal(len(tt)), 2500, 300) * env_exp(len(tt), 0.05)
        return y + 0.8 * nz
    if name == "pop":
        tt = t(0.09); f = 380 + 900 * (1 - np.exp(-tt * 60)); ph = 2 * np.pi * np.cumsum(f) / SR
        return np.sin(ph) * env_exp(len(tt), 0.025) * np.minimum(1, tt * 2000)
    if name == "ding":
        tt = t(1.2); return sum(a * np.sin(2 * np.pi * f * tt) * env_exp(len(tt), dcy) for f, a, dcy in ((1318.5, 1, 0.45), (2637, 0.4, 0.25), (3956, 0.15, 0.15), (1975.5, 0.3, 0.35)))
    if name == "buzz":
        tt = t(0.28); y = ss.square(2 * np.pi * 150 * tt) * 0.6 + ss.square(2 * np.pi * 157 * tt) * 0.4
        return tvf(y, 1800, 1200) * np.minimum(1, (0.28 - tt) * 40) * np.minimum(1, tt * 300)
    if name == "click":
        tt = t(0.04); return (tvf(rng.standard_normal(len(tt)), 3000, 3000, "high") * 0.5 + np.sin(2 * np.pi * 1800 * tt)) * env_exp(len(tt), 0.006)
    if name in ("tick", "tickup"):
        tt = t(0.05); f = 2600 if name == "tick" else 1900
        return np.sin(2 * np.pi * f * tt) * env_exp(len(tt), 0.008) + 0.3 * tvf(rng.standard_normal(len(tt)), 4000, 4000, "high") * env_exp(len(tt), 0.003)
    if name == "page":
        tt = t(0.32); x = tvf(rng.standard_normal(len(tt)), 3500, 1500)
        return x * (0.6 + 0.4 * np.sin(2 * np.pi * 34 * tt)) * np.sin(np.pi * tt / 0.32) ** 0.7
    if name == "sizzle":
        tt = t(0.9); x = tvf(rng.standard_normal(len(tt)), 5000, 5000, "high")
        cr = (rng.random(len(tt)) > 0.9985) * rng.standard_normal(len(tt)) * 4
        return (0.5 * x + cr) * np.sin(np.pi * tt / 0.9) ** 0.5
    if name == "shimmer":
        tt = t(1.0); y = np.zeros(len(tt))
        for k, f in enumerate((2093, 2637, 3136, 3951, 4186)):
            st = int(k * 0.07 * SR); seg = tt[:len(tt) - st]
            y[st:] += np.sin(2 * np.pi * f * seg) * env_exp(len(seg), 0.25) * 0.5
        return y
    if name == "grow":
        tt = t(0.8); f = 180 * 2 ** (tt / 0.8 * 1.6); ph = 2 * np.pi * np.cumsum(f) / SR
        return (np.sin(ph) + 0.4 * np.sin(2 * ph)) * np.sin(np.pi * tt / 0.8) ** 0.6
    if name == "step":
        tt = t(0.12); return tvf(rng.standard_normal(len(tt)), 900, 300) * env_exp(len(tt), 0.02) + 0.6 * np.sin(2 * np.pi * 90 * tt) * env_exp(len(tt), 0.03)
    if name == "button":
        tt = t(0.12); y = np.zeros(len(tt))
        for st in (0, int(0.06 * SR)):
            seg = tt[:len(tt) - st]; y[st:] += np.sin(2 * np.pi * 2400 * seg) * env_exp(len(seg), 0.004)
        return y
    if name == "confetti":
        tt = t(0.8); y = tvf(rng.standard_normal(len(tt)), 6000, 2000) * env_exp(len(tt), 0.08)
        for k in range(10):
            st = int(rng.uniform(0.02, 0.6) * SR); seg = tt[:len(tt) - st]
            y[st:] += 0.4 * tvf(rng.standard_normal(len(seg)), 5000, 5000, "high") * env_exp(len(seg), 0.004)
        return y
    if name == "fanfare":
        y = np.zeros(int(1.2 * SR))
        for st, notes, dd in ((0.0, (523.25,), 0.14), (0.15, (659.25,), 0.14), (0.3, (783.99,), 0.14), (0.45, (523.25, 659.25, 783.99, 1046.5), 0.7)):
            tt = t(dd); s = sum(ss.sawtooth(2 * np.pi * f * tt * (1 + 0.003 * np.sin(2 * np.pi * 5 * tt))) for f in notes) / len(notes)
            s = tvf(s, 2600, 1400) * np.minimum(1, tt * 60) * np.minimum(1, (dd - tt) * 20)
            i0 = int(st * SR); y[i0:i0 + len(s)] += s
        return y
    raise ValueError(name)

def music(dur):
    """Trilha calma: ~103 BPM, Fá maior (Fmaj7–Dm7–Sibmaj7–C6), piano elétrico FM suave, pad, baixo, kick e shaker discretos."""
    n = int(dur * SR); L = np.zeros(n); R = np.zeros(n)
    bpm = 103; beat = 60 / bpm; bar = 4 * beat
    chords = [(65.41 * 0 + 87.31, (174.61, 220.0, 261.63, 329.63)), (73.42, (174.61, 220.0, 261.63, 293.66)),
              (58.27, (174.61, 233.08, 293.66, 349.23)), (65.41, (196.0, 261.63, 329.63, 440.0))]
    def ep(f, d, vel):
        tt = np.arange(int(d * SR)) / SR
        mod = np.sin(2 * np.pi * f * tt) * (1.6 * np.exp(-tt * 6) + 0.25)
        return vel * np.sin(2 * np.pi * f * tt + mod) * np.exp(-tt * 1.4) * np.minimum(1, tt * 400) * np.minimum(1, (d - tt) * 30)
    def add(sig, t0, pan=0.0):
        i = int(t0 * SR)
        if i >= n: return
        sig = sig[:n - i]; L[i:i + len(sig)] += sig * (1 - pan) ; R[i:i + len(sig)] += sig * (1 + pan)
    nb = int(dur / bar) + 2
    for b in range(nb):
        root, notes = chords[b % 4]; t0 = b * bar
        for k, f in enumerate(notes):
            for hit, vel in ((0.0, 0.55), (1.5, 0.35), (2.5, 0.4)):
                add(ep(f, beat * 1.6, vel * (0.9 + 0.1 * k)), t0 + hit * beat + 0.012 * k, pan=0.25 * (k - 1.5) / 1.5)
        tt = np.arange(int(bar * SR)) / SR
        pad = sum(ss.sawtooth(2 * np.pi * f * dt * tt) for f in notes for dt in (0.997, 1.003)) / 8
        pad = tvf(pad, 900, 900) * np.minimum(1, tt / 0.6) * np.minimum(1, (bar - tt) / 0.6) * 0.28
        add(pad, t0)
        for bb in (0, 2.5):
            tb = np.arange(int(beat * 1.2 * SR)) / SR
            add(0.9 * np.sin(2 * np.pi * root * tb) * np.exp(-tb * 2.2) * np.minimum(1, tb * 200), t0 + bb * beat)
        for bb in (0, 2):
            tk = np.arange(int(0.3 * SR)) / SR; fk = 48 + 60 * np.exp(-tk * 30)
            add(0.8 * np.sin(2 * np.pi * np.cumsum(fk) / SR) * np.exp(-tk * 12), t0 + bb * beat)
        for e in range(8):
            ts = np.arange(int(0.06 * SR)) / SR
            sh = tvf(rng.standard_normal(len(ts)), 7000, 7000, "high") * np.exp(-ts * (60 if e % 2 else 40)) * (0.10 if e % 2 else 0.16)
            add(sh, t0 + e * beat / 2 + (0.012 if e % 2 else 0), pan=0.4)
        for bb in (1, 3):
            tr_ = np.arange(int(0.12 * SR)) / SR
            add(0.12 * tvf(rng.standard_normal(len(tr_)), 1800, 1800, "band" if False else "low") * np.exp(-tr_ * 30), t0 + bb * beat, pan=-0.1)
    m = np.stack([L, R], 1)
    b, a = ss.butter(2, 6500 / (SR / 2)); m = ss.lfilter(b, a, m, axis=0)
    fade = int(0.5 * SR); m[-fade:] *= np.linspace(1, 0, fade)[:, None]; m[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]
    return m

def build_audio():
    n = int(DUR * SR)
    vo = np.zeros(n); vo[:len(voice)] = voice
    act = []
    for i in range(0, len(voice) - 1024, 1024):
        r = np.sqrt(np.mean(voice[i:i + 1024] ** 2))
        if r > 10 ** ((vref - 24) / 20): act.append(r)
    vrms = np.sqrt(np.mean(np.array(act) ** 2))
    mu = music(DUR)[:n]
    murms = np.sqrt(np.mean(mu ** 2))
    mu *= vrms * 10 ** (-19 / 20) / murms
    fx = np.zeros(n)
    cache = {}
    for t0, nm, g in SFX:
        if nm not in cache:
            y = synth(nm); pk = np.max(np.abs(y)) + 1e-9
            y = y / pk; r = np.sqrt(np.mean(y[np.abs(y) > 0.05] ** 2)) if np.any(np.abs(y) > 0.05) else 0.3
            cache[nm] = y / r
        y = cache[nm] * vrms * 10 ** ((-13 + g) / 20)
        i = int(t0 * SR); y = y[:max(0, n - i)]; fx[i:i + len(y)] += y
    mix = np.stack([vo + fx, vo + fx], 1) + mu
    end = int(0.2 * SR); mix[-end:] *= np.linspace(1, 0, end)[:, None]
    p = os.path.join(OUT, "mix_raw.wav"); sf.write(p, mix, SR, subtype="FLOAT")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    js = json.loads(r[r.rfind("{"):r.rfind("}") + 1])
    flt = (f"loudnorm=I=-14:TP=-1.5:LRA=7:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
           f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true,alimiter=limit=0.89:level=false")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", p, "-af", flt, "-ar", str(SR), os.path.join(OUT, "mix.wav")], check=True)
    print("voz rms", 20 * np.log10(vrms), "música", 20 * np.log10(np.sqrt(np.mean(mu ** 2))))

# ------------------------------------------------------------------ 11. render
def render(fi):
    svg = frame_svg(fi)
    png = os.path.join(OUT, "frames", f"{fi:05d}.png")
    subprocess.run(["rsvg-convert", "-w", str(W), "-h", str(H), "-o", png], input=svg.encode(), check=True)
    return fi

if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[1] == "--test":
        for ts in sys.argv[2].split(","):
            fi = int(float(ts) * FPS) if not ts.startswith("w") else int((Wt(int(ts[1:])) + 0.15) * FPS)
            render(fi); print(ts, "->", os.path.join(OUT, "frames", f"{fi:05d}.png"), scene_at(fi / FPS)[0])
        sys.exit()
    json.dump({"words": WORDS, "scenes": SC, "sfx": SFX}, open(os.path.join(OUT, "timeline.json"), "w"), ensure_ascii=False, indent=0)
    rng_f = range(NF)
    if len(sys.argv) > 2 and sys.argv[1] == "--redo":
        a, b = [float(x) for x in sys.argv[2].split("-")]; rng_f = range(int(a * FPS), min(NF, int(b * FPS) + 1))
    else:
        build_audio()
    with Pool(4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, rng_f, chunksize=8)):
            if k % 300 == 0: print("quadro", k, "/", NF, flush=True)
    final = os.path.join(HERE, "tia_agachamento_sumo.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(OUT, "frames", "%05d.png"), "-i", os.path.join(OUT, "mix.wav"),
                    "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest", final], check=True)
    print("OK", final)
