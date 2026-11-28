"""Tia Nastácia — 'Toalha no joelho 30 dias'. Um único script: anima, sintetiza som, renderiza e junta no ffmpeg.
Uso: python3 make_video.py <pasta_trabalho> [teste t1,t2,...]"""
import sys, os, json, math, re, random, subprocess, wave
import numpy as np
from multiprocessing import Pool
from PIL import ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tia_nastacia as T

WD = sys.argv[1]
FPS, WID, HEI = 30, 1080, 1920
WORDS = json.load(open(f"{WD}/words.json"))
TEND = round(WORDS[-1]["e"] + 1.0, 2)
NF = int(TEND * FPS)
SR = 48000

# ======================= BOCA ANIMADA (única adaptação no código da Tia) =======================
MOUTH = [0.0]; BLINK = [0.0]; FOOT = [0.0]; _CUR_FOOT = [0.0]
_boca0 = T.boca
def _boca_anim(x, y, expressao, w=10):
    o = MOUTH[0]
    if o < 0.07:
        return _boca0(x, y, "feliz", w)
    h = 2.5 + 8 * o
    # boca de perfil: fica DENTRO do rosto (borda do perfil em ~x+8), maxilar desce com a sílaba, sem língua
    return (f'<path d="M{x-8},{y-1} Q{x-1},{y-4} {x+6},{y-2} Q{x+6.5},{y+h*0.6:.1f} {x+2},{y+h:.1f} '
            f'Q{x-4},{y+h:.1f} {x-8},{y-1} Z" fill="#4A140A" stroke="{T.C["contorno"]}" stroke-width="3" stroke-linejoin="round"/>'
            + (f'<path d="M{x-4},{y-2} L{x+5},{y-2.5} L{x+5},{y+1} L{x-3},{y+1} Z" fill="#FFFFFF"/>' if o > 0.35 else ""))
T.boca = _boca_anim
_FRENTE_FALANDO = ('<ellipse cx="0" cy="42" rx="14" ry="12" fill="#7A2A1A" stroke="#6A2010" stroke-width="3"/>'
                   '<path d="M-9,34 Q0,38 9,34 L8,40 Q0,42 -8,40 Z" fill="#FFFFFF"/>')
def _frente_boca(o):
    if o < 0.07:
        return ('<path d="M-12,40 Q0,46 12,40" fill="none" stroke="#7A2A18" stroke-width="4" stroke-linecap="round"/>'
                '<path d="M-14,39 Q0,37 14,39" fill="none" stroke="#B8452A" stroke-width="2"/>')
    ry = 2.5 + 8 * o; rx = 10 + 4 * o
    s = f'<ellipse cx="0" cy="{35+ry:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="#4A140A" stroke="#6A2010" stroke-width="3"/>'
    if o > 0.3:  # só os dentes de cima, sem língua
        s += f'<path d="M-{rx*0.62:.1f},36 Q0,38.5 {rx*0.62:.1f},36 L{rx*0.55:.1f},{36+ry*0.35:.1f} Q0,{37+ry*0.4:.1f} -{rx*0.55:.1f},{36+ry*0.35:.1f} Z" fill="#FFFFFF"/>'
    return s
_tenis0 = T.tenis_lado
T.tenis_lado = lambda x, y, inc: _tenis0(x, y, inc + _CUR_FOOT[0])
_perna0 = T.perna
TOWEL_LOCAL = [""]
def _perna(x, y, coxa, joelho, atras=False):
    _CUR_FOOT[0] = 0 if atras else FOOT[0]
    pre = "" if atras else TOWEL_LOCAL[0]
    return pre + _perna0(x, y, coxa, joelho, atras)
T.perna = _perna

def tia(vista, pose, mouth, blink=0.0, foot=0.0, sombra=True):
    MOUTH[0], BLINK[0], FOOT[0] = mouth, blink, foot
    expr = "falando" if vista == "frente" else "feliz"
    svg = T.tia_svg(vista, pose, expr)
    if vista == "frente":
        assert _FRENTE_FALANDO in svg
        svg = svg.replace(_FRENTE_FALANDO, _frente_boca(mouth))
    if blink > 0.05:
        k = max(0.12, 1 - blink)
        svg = re.sub(r'(<ellipse cx="[-\d.]+" cy="[-\d.]+" rx="(?:9\.5|7)" ry=")([\d.]+)(")',
                     lambda m: f'{m.group(1)}{float(m.group(2))*k:.1f}{m.group(3)}', svg)
        if blink > 0.5:
            svg = re.sub(r'<circle cx="[-\d.]+" cy="[-\d.]+" r="(?:3\.6|1\.8|3)" fill="#FFFFFF"/>', '', svg)
    if not sombra: svg = svg.replace('<ellipse cx="200" cy="866" rx="120" ry="12" fill="#000" opacity="0.18"/>', "")
    inner = svg[svg.index('>') + 1: svg.rindex('</svg>')]
    return inner  # coordenadas do viewBox da skill (-100..500, 0..900)

# ======================= EASING / TRILHAS =======================
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def back_out(x, s=1.6): x = clamp(x) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def track(t, init, keys, ease=back_out):
    v = init
    for ts, d, tgt in keys:
        if t >= ts: v = lerp(v, tgt, ease((t - ts) / d) if d > 0 else 1)
    return v
def pop(t, t0, t1=1e9, d=0.28, fo=0.25):
    """escala (com overshoot) e opacidade de um elemento que entra em t0 e sai em t1"""
    if t < t0 or t > t1 + fo: return 0, 0
    sc = back_out((t - t0) / d, 2.2)
    op = clamp((t - t0) / 0.08) * (1 - clamp((t - t1) / fo))
    return sc, op

# ======================= TEMPOS DA FALA =======================
def wt(i): return WORDS[i]["s"]
SC_LY1, SC_ST1, SC_LY2, SC_EST, SC_ST2, SC_CTA = 0.0, wt(103), wt(123), wt(141), wt(163), wt(180)
def scene(t):
    if t < SC_ST1: return "ly1"
    if t < SC_LY2: return "st1"
    if t < SC_EST: return "ly2"
    if t < SC_ST2: return "est"
    if t < SC_CTA: return "st2"
    return "cta"

# envelope da voz -> abertura da boca (ritmo das sílabas, fecha nas pausas)
def load_wav(p):
    with wave.open(p) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        return a.reshape(-1, w.getnchannels()).mean(1)
def mouth_curve():
    a = load_wav(f"{WD}/voz48.wav")
    pre = np.append(a[0], a[1:] - 0.9 * a[:-1])
    hop = SR // FPS
    n = len(pre) // hop
    e = np.array([np.sqrt(np.mean(pre[i*hop:(i+1)*hop] ** 2) + 1e-9) for i in range(n)])
    db = 20 * np.log10(e)
    ref = np.percentile(db[db > -60], 95)
    raw = np.clip((db - (ref - 26)) / 20, 0, 1) ** 0.9
    talk = np.zeros(n)
    for w in WORDS:
        talk[int(w["s"] * FPS):int(w["e"] * FPS) + 1] = 1
    raw *= talk
    out = np.zeros(NF); v = 0
    for i in range(NF):
        x = raw[i] if i < n else 0
        v = v + (x - v) * (0.75 if x > v else 0.5)
        out[i] = v
    return out
MCURVE = None

def blink_at(t):
    random.seed(7)
    b = 0.0; tt = 1.3
    while tt < TEND:
        if tt <= t < tt + 0.16: b = math.sin(math.pi * (t - tt) / 0.16)
        tt += random.uniform(2.6, 4.2)
    return b

# fala "ativa" suavizada (para gestos)
def talk_energy(t):
    i = int(t * FPS)
    lo, hi = max(0, i - 6), min(NF, i + 6)
    return float(np.mean(MCURVE[lo:hi])) if hi > lo else 0

# ======================= PRIMITIVAS GRÁFICAS =======================
FONT = "Inter"
_PF = {w: ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{n}.otf", 100) for w, n in ((700, "Bold"), (800, "ExtraBold"), (900, "Black"))}
def tw(text, size, weight=800): return _PF[weight].getlength(text) * size / 100
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")

def pill(cx, cy, text, bg, fg="#FFFFFF", size=34, sc=1, op=1, border="#FFFFFF", bw=5, weight=800, padx=26, h=None):
    if op <= 0: return ""
    w = tw(text, size, weight) + 2 * padx; h = h or size * 1.75
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sc:.3f})" opacity="{op:.2f}">'
            f'<rect x="{-w/2+3:.1f}" y="{-h/2+6:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="#0A1C54" opacity="0.35"/>'
            f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{bg}" stroke="{border}" stroke-width="{bw}"/>'
            f'<text x="0" y="{size*0.36:.1f}" font-family="{FONT}" font-weight="{weight}" font-size="{size}" fill="{fg}" text-anchor="middle">{esc(text)}</text></g>')

def callout(t, t0, t1, text, bg, lx, ly, ax=None, ay=None, size=34):
    sc, op = pop(t, t0, t1)
    if op <= 0: return ""
    s = ""
    if ax is not None:
        lp = clamp((t - t0) / 0.3)
        ex, ey = lerp(lx, ax, ease_out(lp)), lerp(ly, ay, ease_out(lp))
        s += (f'<g opacity="{op:.2f}"><line x1="{lx:.0f}" y1="{ly:.0f}" x2="{ex:.0f}" y2="{ey:.0f}" stroke="#FFFFFF" stroke-width="4"/>'
              f'<circle cx="{ex:.0f}" cy="{ey:.0f}" r="{9*clamp(lp*1.2):.1f}" fill="{bg}" stroke="#FFFFFF" stroke-width="4"/></g>')
    return s + pill(lx, ly, text, bg, size=size, sc=sc, op=op)

def check(cx, cy, sc, op, r=34):
    if op <= 0: return ""
    return (f'<g transform="translate({cx:.0f},{cy:.0f}) scale({sc:.3f})" opacity="{op:.2f}"><circle r="{r}" fill="#22AA64" stroke="#FFFFFF" stroke-width="6"/>'
            f'<path d="M{-r*0.45:.0f},0 L{-r*0.1:.0f},{r*0.35:.0f} L{r*0.5:.0f},{-r*0.35:.0f}" fill="none" stroke="#FFFFFF" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/></g>')
def xmark(cx, cy, sc, op, r=34):
    if op <= 0: return ""
    return (f'<g transform="translate({cx:.0f},{cy:.0f}) scale({sc:.3f})" opacity="{op:.2f}"><circle r="{r}" fill="#E8263A" stroke="#FFFFFF" stroke-width="6"/>'
            f'<path d="M{-r*0.38:.0f},{-r*0.38:.0f} L{r*0.38:.0f},{r*0.38:.0f} M{r*0.38:.0f},{-r*0.38:.0f} L{-r*0.38:.0f},{r*0.38:.0f}" stroke="#FFFFFF" stroke-width="9" stroke-linecap="round"/></g>')

def burst(cx, cy, r, sc, op, fill="#FFC83B", stroke="#E8263A", n=12, text="", tsize=60, rot=0):
    if op <= 0: return ""
    pts = []
    for k in range(2 * n):
        rr = r if k % 2 == 0 else r * 0.68
        a = math.pi * k / n
        pts.append(f"{rr*math.cos(a):.1f},{rr*math.sin(a):.1f}")
    s = (f'<g transform="translate({cx:.0f},{cy:.0f}) rotate({rot:.1f}) scale({sc:.3f})" opacity="{op:.2f}">'
         f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="{stroke}" stroke-width="8" stroke-linejoin="round"/>')
    if text:
        s += (f'<text x="0" y="{tsize*0.36:.0f}" font-family="{FONT}" font-weight="900" font-size="{tsize}" text-anchor="middle" '
              f'fill="#FFFFFF" stroke="#0A1C54" stroke-width="10" paint-order="stroke" stroke-linejoin="round">{esc(text)}</text>')
    return s + "</g>"

def arrow(x1, y1, x2, y2, op, col="#FFC83B", w=16):
    if op <= 0: return ""
    a = math.atan2(y2 - y1, x2 - x1); hl = w * 2.2
    bx, by = x2 - hl * math.cos(a), y2 - hl * math.sin(a)
    px, py = -math.sin(a) * w * 1.5, math.cos(a) * w * 1.5
    return (f'<g opacity="{op:.2f}"><line x1="{x1:.0f}" y1="{y1:.0f}" x2="{bx:.0f}" y2="{by:.0f}" stroke="#0A1C54" stroke-width="{w+8}" stroke-linecap="round"/>'
            f'<polygon points="{x2:.0f},{y2:.0f} {bx+px:.0f},{by+py:.0f} {bx-px:.0f},{by-py:.0f}" fill="{col}" stroke="#0A1C54" stroke-width="6" stroke-linejoin="round"/>'
            f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{bx:.0f}" y2="{by:.0f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/></g>')

def glow(cx, cy, r, t, op=1, col="#E8263A"):
    if op <= 0: return ""
    p = 0.5 + 0.5 * math.sin(t * 9)
    rays = "".join(f'<line x1="{cx+(r+12)*math.cos(k*math.pi/4):.0f}" y1="{cy+(r+12)*math.sin(k*math.pi/4):.0f}" x2="{cx+(r+30+10*p)*math.cos(k*math.pi/4):.0f}" y2="{cy+(r+30+10*p)*math.sin(k*math.pi/4):.0f}" stroke="{col}" stroke-width="6" stroke-linecap="round"/>' for k in range(8))
    return (f'<g opacity="{op:.2f}"><circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r*(1+0.08*p):.1f}" fill="{col}" opacity="{0.25+0.15*p:.2f}"/>'
            f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r*(1+0.08*p):.1f}" fill="none" stroke="{col}" stroke-width="7"/>{rays}</g>')

def fundo():
    return ('<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
            '<radialGradient id="vg" cx="0.5" cy="0.45" r="0.75"><stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.28"/></radialGradient></defs>'
            f'<rect x="-600" y="-600" width="{WID+1200}" height="{HEI+1200}" fill="url(#bg)"/>'
            f'<rect x="-600" y="883" width="{WID+1200}" height="{HEI}" fill="#1D4FB8" opacity="0.55"/>'
            f'<line x1="-600" y1="883" x2="{WID+600}" y2="883" stroke="#346ACE" stroke-width="5"/>')

# ======================= CENA DEITADA =======================
LY_S, LY_X, LY_Y = 1.22, 548, 1088
MAT_Y = 1178
def ly_xy(px, py):  # ponto do viewBox da Tia -> tela (Tia deitada de barriga para cima)
    return LY_X + LY_S * (py - 505), LY_Y - LY_S * (px - 200)
KNEE_W = ly_xy(*T._pt(210, 511, 5, 165))
TOWEL_CY = KNEE_W[1] + 34 * 1.22 + 44 - 6
FOOT_W = ly_xy(*T._pt(210, 511, 0, 330))
THIGH_W = ly_xy(*T._pt(210, 511, 6, 110))

def press_val(t, t0, P=2.0, amp=1.0):
    """1 repetição = antecipação (joelho sobe) -> aperta com overshoot -> segura -> solta."""
    if t < t0: return 0.0, -1, 0.0
    u = ((t - t0) / P) % 1; n = int((t - t0) / P)
    if u < 0.12: v = -0.18 * math.sin(math.pi * u / 0.12)
    elif u < 0.34: v = back_out((u - 0.12) / 0.22, 2.0)
    elif u < 0.74: v = 1 + 0.015 * math.sin((u - 0.34) * 40)
    else: v = 1 - ease_io((u - 0.74) / 0.26)
    hold = clamp((u - 0.34) / 0.4) if u >= 0.34 else 0.0
    return v * amp, n, hold

def lying_state(t):
    sc = scene(t)
    st = dict(press=0.0, rep=-1, foot=0.0, bend=0.0, towel=1.0, hold=0.0)
    if sc == "ly1":
        if t < 7.5:
            st["press"], st["rep"], st["hold"] = press_val(t, 0.25, 1.9)
        bend = 0.0
        if 7.5 <= t < wt(22): bend = back_out((t - 7.5) / 0.55, 1.2)
        elif t >= wt(22): bend = 1 - back_out((t - wt(22)) / 0.6, 1.5)
        st["bend"] = bend
        st["towel"] = 0.0 if 7.75 <= t < wt(27) else 1.0
        if wt(33) <= t:
            amp = 0.45 if t < wt(57) else 1.0
            st["press"], st["rep"], st["hold"] = press_val(t, wt(33) - 0.1, 2.0, amp)
        st["foot"] = track(t, 0, [(wt(59), 0.5, 24)])
    else:  # ly2 (semana 4)
        st["press"], st["rep"], st["hold"] = press_val(t, SC_LY2 + 0.1, 2.0)
        st["foot"] = 24
    return st

def lying_pose(t, st):
    v = st["press"]; b = st["bend"]
    cf, jf = lerp(5, 0, v), lerp(-15, 0, v)
    if not st["towel"]: cf, jf = 0, 0
    if b > 0: cf, jf = lerp(cf, 48, b), lerp(jf, -96, b)
    ct, jt = lerp(-3, 46, b), lerp(-8, -94, b)  # perna de lá desce e encosta no colchonete
    if scene(t) == "ly2" and wt(137) <= t < wt(139):  # coxa tremendo antes de "já não treme"
        cf += 1.6 * math.sin(t * 2 * math.pi * 14)
    br = math.sin(t * 2 * math.pi / 3.6)
    return dict(tronco=0.6 * br, coxa_f=cf, joelho_f=jf, coxa_t=ct, joelho_t=jt,
                ombro_f=4 + 1.2 * br, cotovelo_f=6, ombro_t=-3, cotovelo_t=4)

def towel_svg(x, y, r, sc=1, op=1, sq=1.0):
    if op <= 0: return ""
    # amassa a partir da base (apoiada no colchonete)
    return (f'<g transform="translate(0,{y+r:.1f}) scale(1,{sq:.3f}) translate(0,{-(y+r):.1f})">' + _towel(x, y, r, sc, op) + '</g>')
def _towel(x, y, r, sc, op):
    sp = " ".join(f"{x + r*0.85*(1-k/40)*math.cos(k*0.55):.1f},{y + r*0.85*(1-k/40)*math.sin(k*0.55):.1f}" for k in range(40))
    return (f'<g transform="translate({x:.0f},{y+r:.0f}) scale({sc:.3f}) translate({-x:.0f},{-y-r:.0f})" opacity="{op:.2f}">'
            f'<ellipse cx="{x:.0f}" cy="{y+r-4:.0f}" rx="{r*1.25:.0f}" ry="10" fill="#0A1C54" opacity="0.3"/>'
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" fill="#DCE8FF" stroke="#0A1C54" stroke-width="5"/>'
            f'<polyline points="{sp}" fill="none" stroke="#7FA2E8" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M{x-r*0.55:.0f},{y-r*0.62:.0f} A{r*0.85:.0f},{r*0.85:.0f} 0 0 1 {x+r*0.3:.0f},{y-r*0.8:.0f}" fill="none" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" opacity="0.9"/></g>')

def muscle_quad(op, cf, sleepy):
    """quadríceps vermelho estriado desenhado sobre a coxa (coordenadas da Tia)"""
    if op <= 0: return ""
    x0, y0 = 210, 511
    stripes = "".join(f'<path d="M{-14+k*10},{82} Q{-6+k*10},{122} {-12+k*9},{158}" stroke="#B51E2E" stroke-width="3" fill="none"/>' for k in range(5))
    eyes = ""
    if sleepy:
        eyes = ('<path d="M18,108 Q24,102 30,108 M18,128 Q24,122 30,128" stroke="#FFFFFF" stroke-width="4" fill="none" stroke-linecap="round"/>')
    return (f'<g transform="translate({x0},{y0}) rotate({-cf:.1f})" opacity="{op:.2f}">'
            f'<path d="M-24,80 Q8,70 40,84 Q46,124 30,166 Q6,176 -18,164 Q-30,122 -24,80 Z" fill="#E8263A" stroke="#FFFFFF" stroke-width="5"/>'
            f'{stripes}{eyes}</g>')

def bandage(op, cf):
    if op <= 0: return ""
    return (f'<g transform="translate(210,511) rotate({-cf:.1f}) translate(0,165)" opacity="{op:.2f}">'
            '<rect x="-48" y="-34" width="96" height="20" rx="6" fill="#FFFFFF" stroke="#C9D3E6" stroke-width="3" transform="rotate(-14)"/>'
            '<rect x="-48" y="-6" width="96" height="20" rx="6" fill="#FFFFFF" stroke="#C9D3E6" stroke-width="3" transform="rotate(10)"/>'
            '<rect x="-48" y="20" width="96" height="20" rx="6" fill="#FFFFFF" stroke="#C9D3E6" stroke-width="3" transform="rotate(-8)"/></g>')

def scene_lying(t, mouth, blink):
    st = lying_state(t); p = lying_pose(t, st)
    s = (f'<path d="M-400,{MAT_Y-88} L{WID+400},{MAT_Y-88} L{WID+400},{MAT_Y} L-400,{MAT_Y} Z" fill="#3F7BE8" stroke="#0A1C54" stroke-width="5"/>'
         f'<path d="M-400,{MAT_Y-80} L{WID+400},{MAT_Y-80}" stroke="#6FA0F5" stroke-width="6"/>'
         f'<rect x="-400" y="{MAT_Y}" width="{WID+800}" height="34" fill="#0A1C54"/>'
         f'<ellipse cx="{LY_X-40}" cy="{MAT_Y-40}" rx="520" ry="26" fill="#0A1C54" opacity="0.22"/>')
    # toalha: sai deslizando e volta quicando
    tx, ty, tr_ = KNEE_W[0] + 4, TOWEL_CY, 44
    if scene(t) == "ly1" and 7.75 <= t < wt(27) + 0.5:
        if t < 8.15: tx += 900 * ease_io((t - 7.75) / 0.4)
        elif t < wt(27): tx = -999
        else: ty -= 140 * (1 - back_out((t - wt(27)) / 0.45, 2.5))
    tsc = 1 - 0.16 * max(0, st["press"])  # toalha amassa no aperto
    # toalha (tela) convertida para as coordenadas da Tia e inserida antes da perna da frente
    tw_ = towel_svg(tx, ty, tr_, 1, 1, tsc) if tx > -500 else ""
    TOWEL_LOCAL[0] = f'<g transform="translate(200,505) rotate(90) scale({1/LY_S:.5f}) translate({-LY_X},{-LY_Y})">{tw_}</g>' if tw_ else ""
    body = tia("lado", p, mouth, blink, st["foot"], sombra=False)
    TOWEL_LOCAL[0] = ""
    extra = ""
    if scene(t) == "ly1":
        sc_, op_ = pop(t, wt(53), wt(57) - 0.2)
        extra += muscle_quad(op_, p["coxa_f"], True)
        extra += bandage(pop(t, wt(88), wt(94) - 0.3)[1], p["coxa_f"])
    else:
        extra += muscle_quad(pop(t, wt(136), SC_EST)[1], p["coxa_f"], False)
    breath = 1 + 0.006 * math.sin(t * 2 * math.pi / 3.6)
    s += (f'<g transform="translate({LY_X},{LY_Y}) scale({LY_S}) rotate(-90) scale({breath:.4f},1) translate(-200,-505)">'
          f'<ellipse cx="200" cy="505" rx="1" ry="1" fill="none"/>{body}{extra}</g>')
    return s, st, p

# ======================= CENA ESCADA =======================
ST_S, ST_HX, ST_HY = 1.0, 470, 880
P_ST = 1.25
LAND = (20, -15); STAN = (30, -85)
def leg_cycle(ph):
    if ph < 0.5:
        u = ease_io(ph / 0.5); return lerp(LAND[0], STAN[0], u), lerp(LAND[1], STAN[1], u)
    u = (ph - 0.5) / 0.5
    if u < 0.4:
        k = ease_out(u / 0.4); return lerp(STAN[0], 48, k), lerp(STAN[1], -105, k)
    k = back_out((u - 0.4) / 0.6, 1.3); return lerp(48, LAND[0], k), lerp(-105, LAND[1], k)
def foot_rel(c, j):
    kx, ky = T._pt(0, 0, c, 165); ax, ay = T._pt(kx, ky, c + j, 160); return ax, ay
LX, LY_ = foot_rel(*LAND); SX, SY_ = foot_rel(*STAN)
RUN, RISE = (LX - SX) * ST_S, (LY_ - SY_) * ST_S

def scene_stairs(t, t0, mouth, blink):
    o = (t - t0) / (P_ST / 2)
    phA = (o / 2) % 1; phB = (phA + 0.5) % 1
    cf, jf = leg_cycle(phA); ct, jt = leg_cycle(phB)
    hipdrop = 6 * math.sin(2 * math.pi * o)  # leve sobe-e-desce do peso
    sw = math.sin(2 * math.pi * phA)
    p = dict(tronco=5, coxa_f=cf, joelho_f=jf, coxa_t=ct, joelho_t=jt,
             ombro_f=8 - 16 * sw, cotovelo_f=38, ombro_t=-6 + 16 * sw, cotovelo_t=32)
    hx, hy = ST_HX, ST_HY + abs(hipdrop)
    # degraus (azuis) rolando: o pé de apoio fica plantado
    bx = hx + LX * ST_S + 10; by = hy + (LY_ + 22) * ST_S
    fo = o % 1; base_k = int(math.floor(o))
    steps = ""
    for k in range(-8, 9):
        x0 = bx + (k - fo) * RUN - RUN * 0.55; y0 = by + (k - fo) * RISE
        steps += (f'<path d="M{x0:.1f},{y0:.1f} L{x0+RUN:.1f},{y0:.1f} L{x0+RUN:.1f},{y0+RISE:.1f} L{x0+RUN+2000:.1f},{y0+RISE+2000:.1f} L{x0-2000:.1f},{y0+2000:.1f} Z" fill="#163F96"/>'
                  f'<rect x="{x0-6:.1f}" y="{y0-10:.1f}" width="{RUN+12:.1f}" height="26" rx="7" fill="#6FA0F5" stroke="#0A1C54" stroke-width="4"/>'
                  f'<rect x="{x0:.1f}" y="{y0+16:.1f}" width="{RUN:.1f}" height="12" fill="#0A1C54" opacity="0.35"/>'
                  f'<line x1="{x0+RUN:.1f}" y1="{y0+8:.1f}" x2="{x0+RUN:.1f}" y2="{y0+RISE-8:.1f}" stroke="#163F96" stroke-width="6"/>')
    # corrimão
    hyl = lambda x: by - 330 + (x - bx) * RISE / RUN - fo * 0
    rail = (f'<line x1="-200" y1="{hyl(-200):.0f}" x2="1300" y2="{hyl(1300):.0f}" stroke="#0A1C54" stroke-width="22" stroke-linecap="round"/>'
            f'<line x1="-200" y1="{hyl(-200)-4:.0f}" x2="1300" y2="{hyl(1300)-4:.0f}" stroke="#4F8BF0" stroke-width="9"/>')
    for k in range(-8, 9):
        px = bx + (k - fo) * RUN
        rail += f'<line x1="{px:.0f}" y1="{by + (k-fo)*RISE - 8:.0f}" x2="{px:.0f}" y2="{hyl(px):.0f}" stroke="#163F96" stroke-width="10"/>'
    body = tia("lado", p, mouth, blink, 0, sombra=False)
    s = steps + rail + (f'<g transform="translate({hx-200*ST_S:.1f},{hy-505*ST_S:.1f}) scale({ST_S})">{body}</g>')
    knee = (hx + (T._pt(210, 511, cf, 165)[0] - 200) * ST_S, hy + (T._pt(210, 511, cf, 165)[1] - 505) * ST_S)
    return s, knee

# ======================= CENA DE FRENTE =======================
def front_pose(t, cta=False):
    e = talk_energy(t); br = math.sin(t * 2 * math.pi / 3.4)
    g = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 0.7)
    p = dict(ombro_e=24 + 2 * br, cotovelo_e=-78, ombro_d=22 + 18 * e * g + 2 * br, cotovelo_d=60 + 40 * e * g,
             perna_e=3, perna_d=3)
    if not cta:
        a = track(t, 0, [(wt(160), 0.45, 1), (wt(162) + 0.7, 0.5, 0)])  # comemora quando a dor cai para 1
        p["ombro_e"] = lerp(p["ombro_e"], 150, a); p["cotovelo_e"] = lerp(p["cotovelo_e"], 30, a)
        p["ombro_d"] = lerp(p["ombro_d"], 150, a); p["cotovelo_d"] = lerp(p["cotovelo_d"], 30, a)
    else:
        a = track(t, 0, [(wt(186) - 0.15, 0.4, 1), (wt(190), 0.3, 0)])  # aponta para o botão
        p["ombro_e"] = lerp(p["ombro_e"], 145, a); p["cotovelo_e"] = lerp(p["cotovelo_e"], 8, a)
        b = track(t, 0, [(wt(191), 0.45, 1)])  # duplo bíceps no "ajudar"
        for k in "ed":
            p["ombro_" + k] = lerp(p["ombro_" + k], 90, b); p["cotovelo_" + k] = lerp(p["cotovelo_" + k], 95, b)
    return p, br

def scene_front(t, mouth, blink, s_, cx, foot_y, cta=False):
    p, br = front_pose(t, cta)
    bob = 3 * br
    body = tia("frente", p, mouth, blink)
    sway = 1.2 * math.sin(t * 2 * math.pi / 5.0)
    X0, Y0 = cx - 200 * s_, foot_y - 850 * s_
    return (f'<g transform="translate({X0:.1f},{Y0+bob:.1f}) scale({s_}) rotate({sway:.2f},200,850) translate(200,850) scale(1,{1+0.004*br:.4f}) translate(-200,-850)">{body}</g>'), (X0, Y0 + bob)

# ======================= HUD =======================
def calendar(day, flip, op=1):
    if op <= 0: return ""
    x, y = 58, 262
    s = (f'<g opacity="{op:.2f}"><rect x="{x+4}" y="{y+8}" width="128" height="136" rx="18" fill="#0A1C54" opacity="0.35"/>'
         f'<rect x="{x}" y="{y}" width="128" height="136" rx="18" fill="#FFFFFF" stroke="#0A1C54" stroke-width="5"/>'
         f'<path d="M{x},{y+18} Q{x},{y} {x+18},{y} L{x+110},{y} Q{x+128},{y} {x+128},{y+18} L{x+128},{y+40} L{x},{y+40} Z" fill="#E8263A" stroke="#0A1C54" stroke-width="5"/>'
         f'<text x="{x+64}" y="{y+30}" font-family="{FONT}" font-weight="900" font-size="22" fill="#FFFFFF" text-anchor="middle">30 DIAS</text>'
         f'<circle cx="{x+32}" cy="{y}" r="7" fill="#0A1C54"/><circle cx="{x+96}" cy="{y}" r="7" fill="#0A1C54"/>')
    sq = 1 - 0.25 * math.sin(math.pi * clamp(flip))
    s += (f'<g transform="translate({x+64},{y+92}) scale(1,{sq:.3f})"><text x="0" y="24" font-family="{FONT}" font-weight="900" font-size="68" '
          f'fill="#0A1C54" text-anchor="middle">{day}</text></g></g>')
    return s

def reps_box(t, target, rep, hold_s, hold, t0, show_timer):
    sc, op = pop(t, t0)
    if op <= 0: return ""
    x, y = 905, 300
    s = (f'<g transform="translate({x},{y}) scale({sc:.3f})" opacity="{op:.2f}">'
         f'<rect x="-104" y="-44" width="208" height="88" rx="24" fill="#FFFFFF" stroke="#0A1C54" stroke-width="5"/>'
         f'<text x="0" y="22" font-family="{FONT}" font-weight="900" font-size="60" fill="#DE7800" text-anchor="middle">×{target}</text>')
    n = min(target, max(0, rep + 1))
    s += f'<rect x="-84" y="52" width="168" height="14" rx="7" fill="#0A1C54" opacity="0.5"/><rect x="-84" y="52" width="{168*n/target:.1f}" height="14" rx="7" fill="#FFC83B"/>'
    if show_timer:
        sec = int(hold * hold_s + 0.0001)
        s += (f'<rect x="-84" y="80" width="168" height="62" rx="20" fill="#0A1C54" stroke="#FFFFFF" stroke-width="4"/>'
              f'<circle cx="-50" cy="111" r="16" fill="none" stroke="#FFC83B" stroke-width="5"/><line x1="-50" y1="111" x2="{-50+11*math.sin(hold*6.28):.1f}" y2="{111-11*math.cos(hold*6.28):.1f}" stroke="#FFC83B" stroke-width="4" stroke-linecap="round"/>'
              f'<text x="18" y="126" font-family="{FONT}" font-weight="900" font-size="42" fill="#FFC83B" text-anchor="middle">0:{sec:02d}</text>')
    return s + "</g>"

def title(text, op=1, sc=1):
    if op <= 0 or not text: return ""
    return pill(540, 172, text, "#FFFFFF", "#0B0B13", size=40, border="#0B0B13", bw=3, weight=700, padx=34, sc=sc, op=op)

# ======================= LEGENDA PALAVRA A PALAVRA =======================
HL = {6, 12, 15, 20, 21, 22, 28, 33, 38, 39, 40, 44, 45, 50, 52, 54, 56, 57, 58, 61, 70, 79, 88, 93, 94, 95, 96, 101, 110,
      118, 119, 122, 125, 128, 129, 130, 137, 140, 147, 150, 151, 158, 160, 162, 168, 171, 179, 183, 189}
def cap_words():
    out = []; i = 0
    while i < len(WORDS):
        w = dict(WORDS[i]); txt = w["w"]
        if i + 1 < len(WORDS) and WORDS[i + 1]["w"].startswith("-"):
            txt += WORDS[i + 1]["w"]; w["e"] = WORDS[i + 1]["e"]; i += 1
        txt = txt.replace("Anastácia", "Nastácia").strip(",.;:")
        txt = txt[:1].upper() + txt[1:]
        txt = re.sub(r"-a$", "-a", txt)
        out.append((w["s"], w["e"], txt, i in HL or (i - 1) in HL and "-" in txt))
        i += 1
    return out
CAPS = cap_words()
def caption(t):
    cur = None
    for k, (s, e, txt, hl) in enumerate(CAPS):
        nxt = CAPS[k + 1][0] if k + 1 < len(CAPS) else e + 0.3
        end = min(nxt, e + 0.35)
        if s - 0.02 <= t < end: cur = (s, txt, hl)
    if not cur: return ""
    s, txt, hl = cur
    sc = lerp(0.9, 1.0, ease_out((t - s) / 0.1))
    w = tw(txt, 62, 700) + 48; h = 82
    return (f'<g transform="translate(540,1398) scale({sc:.3f})"><rect x="{-w/2:.1f}" y="{-h/2}" width="{w:.1f}" height="{h}" rx="14" fill="#ECEBEE"/>'
            f'<text x="0" y="22" font-family="{FONT}" font-weight="700" font-size="62" fill="{"#DE7800" if hl else "#0B0B13"}" text-anchor="middle">{esc(txt)}</text></g>')

# ======================= CÂMERA =======================
def cam_keys():
    K, F, T_ = KNEE_W, FOOT_W, THIGH_W
    W = (540, 1000)
    ly1 = [(0, 0, (1.75, *K)), (wt(8) - 0.1, 0.5, (1.0, *W)), (wt(12), 0.4, (1.12, K[0] - 60, 1040)), (wt(16), 0.5, (1.0, *W)),
           (wt(22), 0.35, (1.08, 540, 1040)), (wt(27), 0.4, (1.45, *K)), (wt(33), 0.4, (1.25, K[0], 1060)), (wt(38), 0.3, (1.0, *W)),
           (wt(48) - 0.1, 0.4, (1.5, K[0], 1080)), (wt(53), 0.35, (1.4, *T_)), (wt(57), 0.3, (1.0, *W)), (wt(59), 0.4, (1.5, F[0] - 40, 1020)),
           (wt(67), 0.35, (1.35, F[0] - 80, 1040)), (wt(74), 0.35, (1.03, *W)), (wt(85), 0.4, (1.5, *K)), (wt(94), 0.3, (1.0, *W)),
           (wt(98), 0.6, (1.12, 540, 1030))]
    return ly1
CAMK = cam_keys()
def camera(t):
    sc = scene(t)
    if sc == "ly1":
        z = cx = cy = None
        v = (1.0, 540, 1000)
        for ts, d, tgt in CAMK:
            if t >= ts: v = tuple(lerp(a, b, back_out((t - ts) / d, 1.1) if d > 0 else 1) for a, b in zip(v, tgt))
        z, cx, cy = v
    elif sc == "ly2":
        v = (1.0, 540, 1000)
        for ts, d, tgt in [(SC_LY2, 0, (1.0, 540, 1000)), (wt(130), 0.5, (1.12, 560, 1030)), (wt(136), 0.35, (1.45, *THIGH_W))]:
            if t >= ts: v = tuple(lerp(a, b, back_out((t - ts) / d, 1.1) if d > 0 else 1) for a, b in zip(v, tgt))
        z, cx, cy = v
    elif sc in ("st1", "st2"):
        z = track(t, 1.0, [(wt(113), 0.4, 1.22), (wt(123) - 0.01, 0, 1.0)] if sc == "st1" else [(wt(170), 0.35, 1.25)])
        cx, cy = 540, 1000
    else:
        z = 1.0 + 0.04 * ease_io((t - (SC_EST if sc == "est" else SC_CTA)) / 5); cx, cy = 540, 960
    z *= 1 + 0.008 * math.sin(t * 0.9)
    return z, cx, cy

SHAKES = []  # (t0, força)
def shake(t):
    dx = dy = 0
    for t0, a in SHAKES:
        if 0 <= t - t0 < 0.35:
            k = a * (1 - (t - t0) / 0.35) ** 2
            dx += k * math.sin((t - t0) * 95); dy += k * math.cos((t - t0) * 77)
    return dx, dy

def cam_apply(z, cx, cy, x, y, sh):
    return 540 + z * (x - cx) + sh[0], 960 + z * (y - cy) + sh[1]

# ======================= EVENTOS (efeitos sonoros) =======================
SFX = []
def sfx(name, t, g=1.0): SFX.append((name, t, g))

def build_events():
    SHAKES.extend([(wt(20), 14), (wt(118), 10), (wt(119) + 0.1, 12), (wt(121) + 0.1, 16), (wt(171), 18), (wt(160) + 0.4, 6)])
    sfx("whoosh_in", 0.0, 0.9); sfx("boing", 0.32, 0.6); sfx("pop", wt(6), 0.7); sfx("whoosh", wt(8) - 0.1)
    sfx("pop", wt(12));
    for k in range(10): sfx("tick", 6.05 + k * 0.1, 0.55)
    sfx("stamp", wt(20)); sfx("whoosh", 7.75, 0.8); sfx("stretch", wt(22), 0.8); sfx("whoosh", wt(27) - 0.1); sfx("thud_soft", wt(27) + 0.4)
    sfx("pop", wt(28)); sfx("pop", wt(33)); sfx("page", wt(38)); sfx("pop", wt(40), 0.8)
    sfx("crickets", wt(52), 0.8); sfx("buzzer", wt(50), 0.6); sfx("whoosh", wt(53) - 0.1, 0.7); sfx("snore", wt(55), 0.9)
    sfx("page", wt(57)); sfx("whoosh", wt(59) - 0.1, 0.7); sfx("pop", wt(61)); sfx("ding", wt(70) + 0.1)
    sfx("whoosh", wt(85) - 0.1, 0.7); sfx("beep", wt(88)); sfx("pop", wt(83)); sfx("sparkle", wt(83) + 0.1, 0.7); sfx("stamp", wt(92), 0.8)
    sfx("page", wt(94)); sfx("pop", wt(96)); sfx("tick_run", wt(101), 0.5)
    sfx("whoosh", SC_ST1 - 0.05); sfx("pop", wt(109))
    sfx("thud", wt(118)); sfx("thud", wt(119) + 0.1); sfx("thud", wt(121) + 0.1); sfx("pop", wt(116))
    sfx("whoosh", SC_LY2 - 0.05); sfx("page", wt(128)); sfx("pop", wt(130)); sfx("wobble", wt(137)); sfx("ding", wt(140)); sfx("stamp", wt(140) + 0.05, 0.6)
    sfx("whoosh", SC_EST - 0.05); sfx("pop", wt(143)); sfx("pop", wt(147)); sfx("pop", wt(151)); sfx("slide_down", wt(160) - 0.1); sfx("ding", wt(162) + 0.1); sfx("confetti", wt(162) + 0.2, 0.5)
    sfx("whoosh", SC_ST2 - 0.05); sfx("pop", wt(168)); sfx("crack", wt(171)); sfx("ding", wt(178)); sfx("sparkle", wt(178) + 0.1, 0.6)
    sfx("whoosh", SC_CTA - 0.05); sfx("buzzer", wt(183), 0.55); sfx("pop", wt(186) - 0.3); sfx("click", wt(187) + 0.05)
    sfx("confetti", wt(191)); sfx("fanfare", wt(191), 0.8)
    # chamadas gigantes de semana (impacto) e suspense antes da semana 4
    for t0, txt, col in ((wt(38), "SEMANA 1", "#F07918"), (wt(57), "SEMANA 2", "#F07918"), (wt(94), "SEMANA 3", "#F07918"), (wt(128) - 0.05, "SEMANA 4", "#E8263A")):
        SLAMS.append((t0, txt, None, col)); sfx("riser", t0 - 0.55, 0.6); sfx("impact", t0)
    SLAMS.append((wt(20) + 0.9, "", None, "#F07918"))
    sfx("drumroll", wt(123) + 0.05, 0.8)
    # emojis e balões
    # efeitos extras ligados ao que acontece na tela
    for k, t0 in enumerate((wt(118), wt(119) + 0.1, wt(121) + 0.1)):
        sfx("fall", t0 - 0.36, 0.45)                      # peso caindo antes do baque
    sfx("tape", wt(88) + 0.05, 0.6)                        # curativo no joelho
    sfx("sparkle", wt(139) + 0.1, 0.5)                     # FIRME!
    sfx("pop", wt(50) + 0.2, 0.6); sfx("pop", wt(70) + 0.15, 0.6); sfx("pop", wt(140), 0.6); sfx("pop", wt(178) + 0.12, 0.6)
    sfx("heartbeat", 0.12, 0.55)                           # joelho pulsando no gancho
    sfx("stretch", 7.5, 0.5)                               # pernas dobrando antes de esticar
    sfx("whoosh", wt(150), 0.35); sfx("pop", wt(158) - 0.3, 0.6)
    last = None; tt = 0
    while tt < SC_EST:                                     # tique suave a cada dia que vira no calendário
        d = day_at(tt)[0] if scene(tt) in ("ly1", "ly2") and tt > wt(38) else None
        if d is not None and last is not None and d != last: sfx("tick", tt, 0.35)
        last = d; tt += 1 / FPS
    # whoosh em cada movimento de câmera
    for ts, d, _ in CAMK[1:]:
        sfx("whoosh", ts - 0.05, 0.4)
    sfx("whoosh", wt(130) - 0.05, 0.4); sfx("whoosh", wt(136) - 0.05, 0.4); sfx("whoosh", wt(113) - 0.05, 0.4); sfx("whoosh", wt(170) - 0.05, 0.4)
    sfx("kaching", wt(162) + 0.15, 0.5); sfx("alarm", wt(56), 0.5); sfx("phone", wt(165), 0.5)
    # clique a cada repetição contada
    tt = 0
    while tt < SC_EST:
        if scene(tt) in ("ly1", "ly2"):
            st = lying_state(tt); st2 = lying_state(tt - 1 / FPS)
            if st["rep"] != st2["rep"] and st["rep"] >= 0 and tt > wt(38): sfx("click_rep", tt + 0.2, 0.45)
        tt += 1 / FPS
    for k in range(12):  # passos na escada
        sfx("step", SC_ST1 + 0.3 + k * P_ST / 2, 0.35); sfx("step", SC_ST2 + 0.3 + k * P_ST / 2, 0.35)

# ======================= QUADRO =======================
def day_at(t):
    sc = scene(t)
    if sc == "ly1":
        if t < 6.0: return 1, 0
        if t < 7.05: d = 1 + int(29 * clamp((t - 6.0) / 1.0)); return d, ((t - 6.0) * 10) % 1
        if t < wt(38): return 30 if t < wt(22) else 1, clamp((t - wt(22)) / 0.2) if t < wt(22) + 0.2 else 0
        for t0, t1, a in ((wt(38), wt(57), 1), (wt(57), wt(94), 8), (wt(94), SC_ST1, 15)):
            if t0 <= t < t1:
                f = clamp((t - t0) / (t1 - t0)) * 6.999; return a + int(f), (f % 1) * 4 if f % 1 < 0.25 else 0
    if sc == "st1": return 21, 0
    if sc == "ly2": f = clamp((t - SC_LY2) / (SC_EST - SC_LY2)) * 6.999; return 22 + int(f), 0
    return 30, 0

def week_at(t):
    if t < wt(38): return None
    if t < wt(57): return "SEMANA 1", wt(38)
    if t < wt(94): return "SEMANA 2", wt(57)
    if t < SC_ST1 + 99 and scene(t) in ("ly1", "st1"): return "SEMANA 3", wt(94)
    if scene(t) == "ly2": return "SEMANA 4", wt(128) if t >= wt(128) else SC_LY2
    return None

CONF = [(random.Random(i).uniform(-1, 1), random.Random(i + 99).uniform(0.6, 1.4), random.Random(i + 7).choice(["#FFC83B", "#E8263A", "#22AA64", "#FFFFFF", "#F07918", "#9B6CF0"])) for i in range(70)]
def confetti(t, t0, cx, cy):
    if not (t0 <= t < t0 + 2.2): return ""
    s = ""; u = t - t0
    for k, (a, v, c) in enumerate(CONF):
        ang = -math.pi / 2 + a * 1.2
        x = cx + math.cos(ang) * v * 900 * u; y = cy + math.sin(ang) * v * 1100 * u + 1300 * u * u
        r = (k * 37 + u * 600 * v) % 360
        s += f'<rect x="{x:.0f}" y="{y:.0f}" width="18" height="10" fill="{c}" transform="rotate({r:.0f},{x:.0f},{y:.0f})" opacity="{1-clamp((u-1.6)/0.6):.2f}"/>'
    return s

def zzz(t, t0, t1, x, y):
    s = ""
    if not (t0 <= t < t1 + 0.3): return ""
    for k in range(3):
        u = ((t - t0) * 0.7 + k / 3) % 1
        op = math.sin(math.pi * u) * (1 - clamp((t - t1) / 0.3))
        s += (f'<text x="{x + 60*u + 25*math.sin(u*6):.0f}" y="{y - 170*u:.0f}" font-family="{FONT}" font-weight="900" font-size="{40+34*u:.0f}" '
              f'fill="#FFFFFF" stroke="#0A1C54" stroke-width="8" paint-order="stroke" opacity="{op:.2f}">Z</text>')
    return s

def weights(t, x, y):
    s = ""
    for k, t0 in enumerate((wt(118), wt(119) + 0.1, wt(121) + 0.1)):
        if t < t0 - 0.35 or t > SC_LY2: continue
        u = clamp((t - (t0 - 0.35)) / 0.35)
        yy = lerp(y - 700, y, u * u); sq = 1 - 0.18 * math.sin(math.pi * clamp((t - t0) / 0.18)) if t >= t0 else 1
        xx = x + (k - 1) * 105
        s += (f'<g transform="translate({xx:.0f},{yy:.0f}) scale({2-sq:.3f},{sq:.3f})">'
              f'<path d="M-26,-62 Q-26,-88 0,-88 Q26,-88 26,-62" fill="none" stroke="#0A1C54" stroke-width="14"/>'
              f'<circle cx="0" cy="-20" r="46" fill="#163F96" stroke="#0A1C54" stroke-width="6"/>'
              f'<ellipse cx="-16" cy="-38" rx="10" ry="16" fill="#4F8BF0"/>'
              f'<text x="0" y="-6" font-family="{FONT}" font-weight="900" font-size="30" fill="#FFFFFF" text-anchor="middle">KG</text></g>')
    return s

def pain_meter(t, x, y):
    sc, op = pop(t, wt(158) - 0.3)
    if op <= 0: return ""
    v = lerp(6, 1, ease_io((t - wt(160)) / 0.55))
    h = 420
    col = "#E8263A" if v > 4 else ("#FFC83B" if v > 2.2 else "#22AA64")
    s = (f'<g transform="translate({x},{y}) scale({sc:.3f})" opacity="{op:.2f}">'
         f'<rect x="-50" y="{-h/2-70}" width="100" height="{h+150}" rx="40" fill="#FFFFFF" stroke="#0A1C54" stroke-width="5"/>'
         f'<text x="0" y="{-h/2-28}" font-family="{FONT}" font-weight="900" font-size="32" fill="#0A1C54" text-anchor="middle">DOR</text>'
         f'<rect x="-22" y="{-h/2}" width="44" height="{h}" rx="22" fill="#D7DEEE"/>'
         f'<rect x="-22" y="{h/2 - h*v/10:.1f}" width="44" height="{h*v/10:.1f}" rx="22" fill="{col}"/>'
         f'<text x="0" y="{h/2+62}" font-family="{FONT}" font-weight="900" font-size="54" fill="{col}" text-anchor="middle" stroke="#0A1C54" stroke-width="3">{round(v)}</text></g>')
    return s

def follow_card(t):
    sc, op = pop(t, SC_CTA + 0.15)
    if op <= 0: return ""
    clicked = t >= wt(187) + 0.05
    bsc = 1 - 0.15 * math.sin(math.pi * clamp((t - wt(187) + 0.05) / 0.2)) if t >= wt(187) - 0.15 else 1
    head = T.cabeca_frente_nova(0, 0, "feliz")
    s = (f'<g transform="translate(540,370) scale({sc:.3f})" opacity="{op:.2f}">'
         f'<rect x="-430" y="-78" width="860" height="156" rx="78" fill="#0A1C54" stroke="#FFFFFF" stroke-width="5"/>'
         f'<clipPath id="av"><circle cx="-352" cy="0" r="56"/></clipPath><circle cx="-352" cy="0" r="58" fill="#2A69DF" stroke="#FFFFFF" stroke-width="5"/>'
         f'<g clip-path="url(#av)"><g transform="translate(-352,14) scale(0.72)">{head}</g></g>'
         f'<text x="-276" y="-8" font-family="{FONT}" font-weight="800" font-size="38" fill="#FFFFFF">@tianastacia.dicas</text>'
         f'<text x="-276" y="38" font-family="{FONT}" font-weight="600" font-size="28" fill="#A9C3F5">Exercícios sem academia</text>'
         f'<g transform="translate(310,0) scale({bsc:.3f})"><rect x="-96" y="-38" width="192" height="76" rx="38" fill="{"#8A8F9E" if clicked else "#E8263A"}" stroke="#FFFFFF" stroke-width="4"/>'
         f'<text x="0" y="13" font-family="{FONT}" font-weight="800" font-size="{32 if clicked else 36}" fill="#FFFFFF" text-anchor="middle">{"Seguindo" if clicked else "Seguir"}</text></g>')
    if wt(187) - 0.6 <= t < wt(187) + 0.6:  # dedo tocando o botão
        u = clamp((t - (wt(187) - 0.6)) / 0.6)
        px, py = lerp(520, 330, ease_out(u)), lerp(220, 30, ease_out(u))
        rip = clamp((t - wt(187)) / 0.4)
        s += (f'<circle cx="310" cy="0" r="{40+80*rip:.0f}" fill="none" stroke="#FFFFFF" stroke-width="6" opacity="{(1-rip)*(t>=wt(187)):.2f}"/>'
              f'<circle cx="{px:.0f}" cy="{py:.0f}" r="26" fill="#FFFFFF" stroke="#0A1C54" stroke-width="5" opacity="0.95"/>')
    return s + "</g>"

def phone_trash(t):
    sc, op = pop(t, wt(182) - 0.1, wt(186) - 0.2)
    if op <= 0: return ""
    xs, xo = pop(t, wt(183), wt(186) - 0.2)
    return (f'<g transform="translate(850,760) rotate(8) scale({sc:.3f})" opacity="{op:.2f}">'
            f'<rect x="-80" y="-140" width="160" height="280" rx="26" fill="#0A1C54" stroke="#FFFFFF" stroke-width="6"/>'
            f'<rect x="-64" y="-112" width="128" height="220" rx="12" fill="#4F8BF0"/>'
            + "".join(f'<rect x="-50" y="{-96+k*40}" width="{100-(k%2)*30}" height="16" rx="8" fill="#A9C3F5"/>' for k in range(5)) +
            f'</g>' + xmark(850, 760, xs * 1.8, xo, 40) + callout(t, wt(183), wt(186) - 0.2, "BESTEIRA", "#E8263A", 850, 560))

import base64, io
from PIL import Image, ImageDraw
_EF = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
_EMO = {}
def emo_uri(ch):
    if ch not in _EMO:
        im = Image.new("RGBA", (160, 160), (0, 0, 0, 0)); ImageDraw.Draw(im).text((8, 12), ch, font=_EF, embedded_color=True)
        im = im.crop(im.getbbox()); b = io.BytesIO(); im.save(b, "PNG")
        _EMO[ch] = "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
    return _EMO[ch]
def emoji(t, t0, t1, ch, x, y, size=150):
    sc, op = pop(t, t0, t1, d=0.3)
    if op <= 0: return ""
    u = t - t0; rot = 12 * math.sin(u * 7) * math.exp(-u * 1.5); fy = -18 * u
    return (f'<g transform="translate({x:.0f},{y+fy:.0f}) rotate({rot:.1f}) scale({sc:.3f})" opacity="{op:.2f}">'
            f'<image href="{emo_uri(ch)}" x="{-size/2:.0f}" y="{-size/2:.0f}" width="{size}" height="{size}"/></g>')
def bubble(t, t0, t1, text, x, y, tx, ty, ch=None):
    """balão de fala em quadrinho, com rabinho apontando para a cabeça da Tia"""
    sc, op = pop(t, t0, t1, d=0.3)
    if op <= 0: return ""
    w = tw(text, 46, 900) + 60 + (70 if ch else 0); h = 96
    x = clamp(x, w / 2 + 24, WID - w / 2 - 24)
    dx, dy = tx - x, ty - y
    wob = 1 + 0.03 * math.sin((t - t0) * 12) * math.exp(-(t - t0) * 2)
    s_ = (f'<g transform="translate({x:.0f},{y:.0f}) scale({sc*wob:.3f})" opacity="{op:.2f}">'
          f'<path d="M-24,{h/2-6} L{dx*0.55:.0f},{dy*0.55:.0f} L24,{h/2-6} Z" fill="#FFFFFF" stroke="#0A1C54" stroke-width="7" stroke-linejoin="round"/>'
          f'<rect x="{-w/2:.0f}" y="{-h/2}" width="{w:.0f}" height="{h}" rx="34" fill="#FFFFFF" stroke="#0A1C54" stroke-width="7"/>'
          f'<path d="M-22,{h/2-10} L22,{h/2-10}" stroke="#FFFFFF" stroke-width="10"/>'
          f'<text x="{-35 if ch else 0}" y="16" font-family="{FONT}" font-weight="900" font-size="46" fill="#0A1C54" text-anchor="middle">{esc(text)}</text>')
    if ch: s_ += f'<image href="{emo_uri(ch)}" x="{w/2-92:.0f}" y="-32" width="64" height="64"/>'
    return s_ + "</g>"
def slam(t, t0, text, sub=None, dur=0.95, col="#F07918"):
    if not (t0 <= t < t0 + dur + 0.2): return ""
    u = t - t0; sc = lerp(2.6, 1.0, back_out(u / 0.22, 1.8)); op = 1 - clamp((u - dur) / 0.2)
    s_ = (f'<g transform="translate(540,740) rotate(-4) scale({sc:.3f})" opacity="{op:.2f}">'
          f'<text x="8" y="12" font-family="{FONT}" font-weight="900" font-size="150" fill="#0A1C54" text-anchor="middle">{esc(text)}</text>'
          f'<text x="0" y="0" font-family="{FONT}" font-weight="900" font-size="150" fill="{col}" stroke="#FFFFFF" stroke-width="10" paint-order="stroke" text-anchor="middle">{esc(text)}</text>')
    if sub: s_ += f'<text x="0" y="90" font-family="{FONT}" font-weight="900" font-size="58" fill="#FFFFFF" stroke="#0A1C54" stroke-width="10" paint-order="stroke" text-anchor="middle">{esc(sub)}</text>'
    return s_ + "</g>"
SLAMS = []  # (t0, texto, sub, cor)
def hooks(t, sc, head):
    """emojis, balões e chamadas gigantes por cima de tudo (ganchos visuais)"""
    hx, hy = head
    o = ""
    E = [(0.35, 2.0, "😱", 860, 560), (wt(7), wt(9), "👀", 880, 620), (wt(52), wt(53) + 0.4, "😐", 860, 640),
         (wt(55), wt(57) - 0.2, "😴", 900, 760), (wt(71), wt(74) + 0.5, "😮", 880, 600), (wt(88), wt(94) - 0.3, "🏥", 880, 520),
         (wt(109), wt(111) + 0.4, "😬", 860, 760), (wt(118), SC_LY2 - 0.05, "😱", 300, 520), (wt(139), SC_EST, "💪", 880, 650),
         (wt(160), SC_ST2 - 0.05, "🎉", 900, 330), (wt(171), wt(174) + 0.3, "😂", 860, 420), (wt(178), SC_CTA - 0.05, "🚀", 900, 860),
         (wt(183), wt(186) - 0.2, "🤦‍♀️", 230, 700), (wt(191), TEND, "❤️", 870, 640)]

    B = [("ly1", wt(39), wt(42), "BORA!", "🔥"), ("ly1", wt(56), wt(57) - 0.1, "ACORDA, COXA!", "⏰"),
         ("ly1", wt(73), wt(76), "OLHA SÓ!", "🤩"), ("st1", wt(103) + 0.1, wt(106), "DESCENDO...", None),
         ("ly2", wt(130) + 0.3, wt(133), "MOLEZA!", "😎"), ("est", wt(141) + 0.1, wt(143), "LÁ VEM CIÊNCIA", "🤓"),
         ("st2", wt(163) + 0.1, wt(166), "MANDA LÁ!", "📲"), ("cta", wt(180) + 0.1, wt(182), "ÔXE!", None)]
    for scn, t0, t1, text, ch in []:
        if sc == scn:
            bx = clamp(hx + 230, 260, 820); by = hy - 250 if sc in ("ly1", "ly2") else hy - 190
            o += bubble(t, t0, t1, text, bx, by, hx + 20, hy - 60, ch)
    for t0, text, sub, col in SLAMS:
        o += slam(t, t0, text, sub, col=col)
    if wt(123) <= t < wt(128):  # "Mas o melhor chega..." suspense
        u = t - wt(123); sc_ = 1 + 0.04 * math.sin(u * 30) * clamp(u)
        o += (f'<rect width="{WID}" height="{HEI}" fill="#0A1C54" opacity="{0.35*clamp(u/0.2):.2f}"/>'
              f'<g transform="translate(540,760) scale({back_out(u/0.25,1.6)*sc_:.3f})"><text x="0" y="0" font-family="{FONT}" font-weight="900" font-size="96" fill="#FFC83B" '
              f'stroke="#0A1C54" stroke-width="12" paint-order="stroke" text-anchor="middle">O MELHOR...</text></g>')
    return o

def progress(t):
    return (f'<rect x="0" y="0" width="{WID}" height="12" fill="#0A1C54" opacity="0.35"/>'
            f'<rect x="0" y="0" width="{WID*t/TEND:.1f}" height="12" fill="#FFC83B"/>')

def frame_svg(t, fi):
    mouth = float(MCURVE[fi]) if fi < len(MCURVE) else 0
    blink = blink_at(t)
    sc = scene(t)
    z, cx, cy = camera(t); sh = shake(t)
    C2 = lambda x, y: cam_apply(z, cx, cy, x, y, sh)
    world = ""; over = ""; ttl = None
    if sc in ("ly1", "ly2"):
        w, st, p = scene_lying(t, mouth, blink); world += w
        kx, ky = ly_xy(*T._pt(210, 511, p["coxa_f"], 165)); K = C2(kx, ky - 30)
        fx, fy = ly_xy(*T._pt(*T._pt(210, 511, p["coxa_f"], 165), p["coxa_f"] + p["joelho_f"], 160)); F = C2(fx + 20, fy - 40)
        th = C2(*ly_xy(*T._pt(210, 511, p["coxa_f"], 120))); TW = C2(KNEE_W[0] + 4, TOWEL_CY)
        ttl = "Toalha no Joelho"
        if sc == "ly1":
            # gancho
            g1 = pop(t, 0.12, wt(8))
            over += glow(K[0], K[1] + 20, 70 * z / 1.75, t, g1[1])
            for k, (qx, qy, qt) in enumerate(((-210, -250, 0.3), (190, -300, 0.55), (300, -140, 0.8))):
                s_, o_ = pop(t, qt, 2.0)
                over += burst(K[0] + qx * 0.7, K[1] + qy * 0.7, 62, s_, o_, "#FFC83B", "#0A1C54", 10, "?", 70, rot=10 * math.sin(t * 5 + k))
            over += callout(t, wt(6), wt(8) + 0.5, "SEU JOELHO", "#E8263A", K[0] - 230, K[1] - 330, K[0], K[1])
            over += callout(t, wt(12), wt(16) + 0.4, "TOALHA", "#9B6CF0", TW[0] + 150, TW[1] - 300, TW[0], TW[1])
            s_, o_ = pop(t, wt(20), wt(22) - 0.6, 0.3)
            if o_ > 0: over += burst(540, 700, 150, lerp(2.4, 1, back_out((t - wt(20)) / 0.3, 1.5)) * (s_ > 0), o_, "#FFC83B", "#E8263A", 14, "30 DIAS", 64, rot=-8)
            over += callout(t, wt(22), wt(25), "PERNAS ESTICADAS", "#2A9BF0", 540, 680)
            over += callout(t, wt(28), wt(33), "TOALHA ENROLADA", "#9B6CF0", TW[0] + 60, TW[1] + 120 if TW[1] < 1240 else TW[1] - 300, TW[0], TW[1])
            ap = pop(t, wt(33), wt(38) - 0.2)[1]
            for k in range(3):
                bob = 16 * math.sin(t * 10 + k)
                over += arrow(K[0] - 60 + 60 * k, K[1] - 220 + bob, K[0] - 50 + 50 * k, K[1] - 110 + bob, ap)
            over += callout(t, wt(33), wt(38) - 0.2, "APERTA!", "#F07918", K[0] + 170, K[1] - 230)
            # semana 1
            over += callout(t, wt(50), wt(53) - 0.15, "NEM SE MEXE", "#E8263A", TW[0] + 20, TW[1] - 260, TW[0], TW[1] - 10)
            s_, o_ = pop(t, wt(50) + 0.2, wt(53) - 0.2); over += xmark(TW[0] - 190, TW[1] - 260, s_, o_)
            over += callout(t, wt(54), wt(56) - 0.05, "QUADRÍCEPS", "#E8263A", th[0] - 40, th[1] - 300, th[0], th[1] - 40)
            over += zzz(t, wt(55), wt(57) - 0.2, th[0] + 80, th[1] - 80)
            # semana 2
            fp = pop(t, wt(59), wt(67))[1]
            over += arrow(F[0] + 40, F[1] - 140, F[0] - 90, F[1] - 170, fp)
            over += callout(t, wt(59), wt(67), "PONTA PRA VOCÊ", "#F07918", F[0] - 160, F[1] - 290)
            over += callout(t, wt(70), wt(74) + 0.6, "CALCANHAR SOBE", "#22AA64", F[0] - 170, F[1] - 300, F[0] - 10, F[1] + 30)
            s_, o_ = pop(t, wt(70) + 0.15, wt(74) + 0.6); over += check(F[0] + 60, F[1] - 120, s_, o_)
            over += callout(t, wt(83), wt(88) - 0.3, "RECOMENDADO", "#22AA64", 540, 640)
            s_, o_ = pop(t, wt(83) + 0.1, wt(88) - 0.3); over += burst(330, 640, 40, s_, o_, "#FFC83B", "#0A1C54", 5)
            over += callout(t, wt(88), wt(94) - 0.3, "PÓS-CIRURGIA", "#E8263A", K[0] - 200, K[1] - 330, K[0], K[1] + 20)
            s_, o_ = pop(t, wt(88) + 0.1, wt(94) - 0.3)
            if o_ > 0:
                over += (f'<g transform="translate({K[0]+190:.0f},{K[1]-330:.0f}) scale({s_:.3f})" opacity="{o_:.2f}"><circle r="46" fill="#FFFFFF" stroke="#0A1C54" stroke-width="5"/>'
                         f'<path d="M-12,-30 h24 v18 h18 v24 h-18 v18 h-24 v-18 h-18 v-24 h18 Z" fill="#E8263A"/></g>')
            over += callout(t, wt(92), wt(94) - 0.3, "NO MESMO DIA!", "#F07918", K[0], K[1] - 200)
        else:
            s_, o_ = pop(t, wt(137) - 0.1, wt(139))
            if o_ > 0: over += burst(th[0] + 120, th[1] - 210, 70, s_, o_, "#FFFFFF", "#0A1C54", 10, "?", 70, rot=8 * math.sin(t * 30))
            over += callout(t, wt(139), SC_EST, "FIRME!", "#22AA64", th[0] - 40, th[1] - 300, th[0], th[1] - 40)
            s_, o_ = pop(t, wt(140), SC_EST); over += check(th[0] + 170, th[1] - 300, s_, o_)
        # HUD de treino
        wk = week_at(t)
        if wk:
            s_, o_ = pop(t, wk[1]); over += pill(318, 300, wk[0], "#F07918", size=36, sc=s_, op=o_)
        seg = [(wt(40), 10, 5, wt(42)), (wt(96), 15, 10, wt(99))] if sc == "ly1" else [(wt(130), 20, 10, wt(130))]
        for k, (t0, n, hs, tts) in enumerate(seg):
            tend = (wt(57) if k == 0 else SC_ST1) if sc == "ly1" else SC_EST
            if t0 <= t < tend:
                rep0 = lying_state(t0)["rep"]
                over += reps_box(t, n, st["rep"] - rep0, hs, st["hold"], t0, t >= tts)
        if sc == "ly1" and wt(57) <= t < wt(94):
            pass
    elif sc in ("st1", "st2"):
        w, knee = scene_stairs(t, SC_ST1 if sc == "st1" else SC_ST2, mouth, blink); world += w
        K = C2(*knee); ttl = "Toalha no Joelho" if sc == "st1" else None
        if sc == "st1":
            wk = week_at(t); over += pill(318, 300, "SEMANA 3", "#F07918", size=36)
            over += callout(t, wt(109), wt(111) + 0.5, "DESCER ESCADA", "#2A9BF0", 760, 560, K[0], K[1])
            over += glow(K[0], K[1], 60, t, pop(t, wt(114), SC_LY2)[1])
            over += callout(t, wt(115), SC_LY2, "3× SEU PESO", "#E8263A", 760, 520, K[0] + 30, K[1])
            world += weights(t, 800, 900)
        else:
            over += callout(t, wt(167), wt(171) - 0.1, "AQUELA AMIGA", "#9B6CF0", 770, 520)
            s_, o_ = pop(t, wt(171), wt(175) - 0.2, 0.2)
            over += burst(K[0] + 40, K[1], 130, s_, o_, "#FFC83B", "#E8263A", 12, "CREC!", 50, rot=-12 + 4 * math.sin(t * 40))
            over += callout(t, wt(178), TEND, "COMECE HOJE", "#22AA64", 760, 540, K[0], K[1])
            s_, o_ = pop(t, wt(178) + 0.12); over += check(K[0], K[1], s_, o_, 40)
    elif sc == "est":
        w, (X0, Y0) = scene_front(t, mouth, blink, 1.22, 600, 1300); world += w
        kn = lambda px, py: C2(X0 + 1.22 * px, Y0 + 1.22 * py)
        k1 = kn(*T._pt(150, 499, 3, 165)); k2 = kn(*T._pt(250, 499, -3, 165))
        ttl = "Estudo Científico"
        o = pop(t, wt(147), SC_ST2)[1]
        over += glow(k1[0], k1[1], 46, t, o) + glow(k2[0], k2[1], 46, t + 0.4, o)
        over += callout(t, wt(143), wt(147), "ESTUDO", "#2A9BF0", 300, 470)
        over += callout(t, wt(147), SC_ST2, "ARTROSE NO JOELHO", "#E8263A", 800, 1250, k2[0] + 30, k2[1] + 10)
        s_, o_ = pop(t, wt(150), SC_ST2); over += pill(880, 470, "5 SEMANAS", "#F07918", size=34, sc=s_, op=o_)
        over += pain_meter(t, 150, 820)
        over += confetti(t, wt(162) + 0.2, 540, 900)
    else:  # CTA
        w, _ = scene_front(t, mouth, blink, 1.14, 540, 1325, cta=True); world += w
        s_, o_ = pop(t, SC_CTA, d=0.35)
        over += (f'<g transform="translate(540,196) scale({s_:.3f})" opacity="{o_:.2f}"><rect x="-470" y="-56" width="940" height="112" rx="22" fill="#FFC83B" stroke="#0A1C54" stroke-width="6"/>'
                 f'<text x="0" y="22" font-family="{FONT}" font-weight="900" font-size="58" fill="#0A1C54" text-anchor="middle">SIGA A TIA NASTÁCIA</text></g>')
        over += follow_card(t) + phone_trash(t) + confetti(t, wt(191), 540, 700)
    if sc in ("ly1", "ly2"): head = C2(*ly_xy(204, 187))
    elif sc in ("st1", "st2"): head = C2(ST_HX + 4, ST_HY - 318 * ST_S)
    elif sc == "est": head = (600, 1300 - 663 * 1.22)
    else: head = (540, 1325 - 663 * 1.14)
    over += hooks(t, sc, head)
    if sc in ("ly1", "st1", "ly2") or sc == "est":
        d, fl = day_at(t); over = calendar(d, fl) + over
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WID}" height="{HEI}" viewBox="0 0 {WID} {HEI}">'
         f'<g transform="translate({540+sh[0]:.1f},{960+sh[1]:.1f}) scale({z:.4f}) translate({-cx:.1f},{-cy:.1f})">{fundo()}{world}</g>'
         f'<rect width="{WID}" height="{HEI}" fill="url(#vg)"/>'
         f'{title(ttl)}{over}{caption(t)}')
    # flash branco curto nos cortes de cena
    for tc in (SC_ST1, SC_LY2, SC_EST, SC_ST2, SC_CTA):
        if 0 <= t - tc < 0.12: s += f'<rect width="{WID}" height="{HEI}" fill="#FFFFFF" opacity="{0.35*(1-(t-tc)/0.12):.2f}"/>'
    return s + progress(t) + "</svg>"

# ======================= SOM (síntese) =======================
def env_exp(n, tau): return np.exp(-np.arange(n) / (tau * SR))
def noise(n, seed=0): return np.random.default_rng(seed).standard_normal(n)
def lp(x, a):
    y = np.zeros_like(x); v = 0.0
    a = np.broadcast_to(a, x.shape)
    for i in range(len(x)): v += a[i] * (x[i] - v); y[i] = v
    return y
def tone(f, d, kind="sin"):
    t = np.arange(int(d * SR)) / SR
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / SR if np.ndim(f) else 2 * np.pi * f * t
    if kind == "sin": return np.sin(ph)
    if kind == "tri": return 2 / np.pi * np.arcsin(np.sin(ph))
    if kind == "sq": return np.sign(np.sin(ph)) * 0.6
    if kind == "saw": return 2 * ((ph / (2 * np.pi)) % 1) - 1
def synth(name):
    n = lambda d: int(d * SR)
    if name == "pop":
        d = 0.09; f = np.linspace(900, 260, n(d)); return tone(f, d) * env_exp(n(d), 0.025) * 0.9
    if name in ("whoosh", "whoosh_in"):
        d = 0.45 if name == "whoosh" else 0.7; x = noise(n(d), 3); u = np.linspace(0, 1, n(d))
        e = np.sin(np.pi * u) ** 2; a = 0.02 + 0.25 * e
        return lp(x, a) * e * 1.6
    if name == "ding":
        d = 1.1; return (tone(1318, d) + 0.5 * tone(2637, d) + 0.25 * tone(3951, d)) * env_exp(n(d), 0.28) * 0.45
    if name == "sparkle":
        out = np.zeros(n(0.7))
        for k, f in enumerate((2093, 2637, 3136, 4186)):
            s = tone(f, 0.25) * env_exp(n(0.25), 0.06) * 0.3; i = n(0.07 * k); out[i:i + len(s)] += s
        return out
    if name == "buzzer":
        d = 0.32; x = tone(110, d, "saw") + tone(116, d, "saw"); return lp(x, 0.2) * np.minimum(1, (n(d) - np.arange(n(d))) / 800) * 0.5
    if name in ("click", "click_rep", "step"):
        d = 0.05 if name != "step" else 0.12
        x = noise(n(d), 5) * env_exp(n(d), 0.004 if name != "step" else 0.02)
        if name == "step": return lp(x, 0.08) * 2.2 + tone(90, d) * env_exp(n(d), 0.03) * 0.6
        return x * 0.6 + tone(2400 if name == "click" else 1800, d) * env_exp(n(d), 0.008) * 0.6
    if name == "tick":
        d = 0.04; return tone(3200, d) * env_exp(n(d), 0.006) * 0.6
    if name == "tick_run":
        out = np.zeros(n(2.0))
        for k in range(4):
            s = synth("tick"); i = n(0.5 * k); out[i:i + len(s)] += s
        return out
    if name == "page":
        d = 0.3; x = noise(n(d), 9); u = np.linspace(0, 1, n(d))
        return lp(x, 0.35) * (np.sin(np.pi * u) ** 0.5) * (0.6 + 0.4 * np.sin(u * 60)) * 0.6
    if name in ("thud", "thud_soft"):
        d = 0.5; f = np.linspace(110, 42, n(d)); s = tone(f, d) * env_exp(n(d), 0.12)
        s += lp(noise(n(d), 4), 0.1) * env_exp(n(d), 0.02)
        return s * (1.1 if name == "thud" else 0.5)
    if name == "stamp":
        return synth("thud") * 0.8 + np.pad(synth("click"), (0, n(0.45))) * 1.0
    if name == "boing":
        d = 0.6; t_ = np.arange(n(d)) / SR; f = 260 + 120 * np.sin(2 * np.pi * 9 * t_) * np.exp(-t_ * 5) + 80 * t_
        return tone(f, d) * env_exp(n(d), 0.2) * 0.6
    if name == "snore":
        d = 2.2; x = noise(n(d), 11); t_ = np.arange(n(d)) / SR
        e = np.clip(np.sin(np.pi * ((t_ % 1.1) / 1.1)), 0, 1) ** 2
        buzz = (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 38 * t_)))
        return lp(x, 0.05) * e * buzz * 3.0
    if name == "crickets":
        d = 1.6; t_ = np.arange(n(d)) / SR; out = tone(4600, d)
        gate = ((t_ % 0.4) < 0.12) * (np.sin(2 * np.pi * 30 * t_) > 0)
        return out * gate * 0.25
    if name == "beep":
        out = np.zeros(n(0.7))
        for k in range(2):
            s = tone(1000, 0.12) * 0.35; i = n(0.3 * k); out[i:i + len(s)] += s
        return out
    if name == "crack":
        out = np.zeros(n(0.5))
        for k, (dt, g) in enumerate(((0, 1), (0.035, 0.7), (0.07, 0.5), (0.12, 0.35))):
            s = noise(n(0.03), 20 + k) * env_exp(n(0.03), 0.003) * g; i = n(dt); out[i:i + len(s)] += s
        return out * 1.4 + np.pad(synth("thud_soft")[:n(0.3)], (0, n(0.2)))
    if name == "slide_down":
        d = 0.75; t_ = np.arange(n(d)) / SR; f = 1500 * (0.28 ** (t_ / d)) * (1 + 0.02 * np.sin(2 * np.pi * 6 * t_))
        return tone(f, d) * np.minimum(1, t_ * 30) * np.minimum(1, (d - t_) * 20) * 0.35
    if name == "wobble":
        d = 0.65; t_ = np.arange(n(d)) / SR
        return tone(140 + 30 * np.sin(2 * np.pi * 14 * t_), d, "tri") * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t_)) * env_exp(n(d), 0.35) * 0.6
    if name == "stretch":
        d = 0.6; t_ = np.arange(n(d)) / SR; f = 220 + 400 * t_ / d
        return tone(f, d, "tri") * np.sin(np.pi * t_ / d) * 0.3
    if name == "confetti":
        d = 1.0; x = noise(n(d), 31); g = (noise(n(d), 32) > 2.2).astype(float)
        return lp(x * g, 0.6) * env_exp(n(d), 0.35) * 1.5 + np.pad(synth("pop"), (0, n(d) - n(0.09)))
    if name == "riser":
        d = 0.55; t_ = np.arange(n(d)) / SR; x = noise(n(d), 70)
        return lp(x, 0.02 + 0.3 * (t_ / d) ** 2) * (t_ / d) ** 2 * 1.5 + tone(200 + 900 * (t_ / d) ** 2, d) * (t_ / d) ** 3 * 0.15
    if name == "impact":
        d = 0.8; f = np.linspace(90, 35, n(d))
        return tone(f, d) * env_exp(n(d), 0.18) * 1.2 + lp(noise(n(d), 71), 0.25) * env_exp(n(d), 0.06) * 0.8
    if name == "drumroll":
        d = 1.15; out = np.zeros(n(d + 0.3)); k = 0; tt = 0.0
        while tt < d:
            hit = lp(noise(n(0.05), 80 + k), 0.4) * env_exp(n(0.05), 0.012) * (0.3 + 0.7 * tt / d)
            i = n(tt); out[i:i + len(hit)] += hit; tt += 0.042; k += 1
        cr = lp(noise(n(0.3), 99), 0.7) * env_exp(n(0.3), 0.12); i = n(d); out[i:i + len(cr)] += cr * 1.2
        return out
    if name == "boop":
        d = 0.16; f = np.linspace(500, 1100, n(d)); return tone(f, d) * env_exp(n(d), 0.05) * 0.8
    if name == "swish_up":
        d = 0.25; x = noise(n(d), 77); u = np.linspace(0, 1, n(d))
        return lp(x, 0.05 + 0.4 * u) * np.sin(np.pi * u) * 1.2 + tone(600 + 900 * u, d) * np.sin(np.pi * u) * 0.12
    if name == "kaching":
        out = np.zeros(n(0.9)); s1 = synth("click"); out[:len(s1)] += s1
        s2 = (tone(2093, 0.8) + tone(3136, 0.8) * 0.6) * env_exp(n(0.8), 0.25) * 0.4; out[n(0.08):n(0.08) + len(s2)] += s2
        return out
    if name == "alarm":
        d = 0.6; t_ = np.arange(n(d)) / SR
        return tone(2200, d) * (np.sin(2 * np.pi * 16 * t_) > 0) * 0.3 * np.minimum(1, (d - t_) * 10)
    if name == "phone":
        out = np.zeros(n(0.5))
        for k in range(2):
            s1 = tone(1400, 0.08) * env_exp(n(0.08), 0.03) * 0.5; i = n(0.14 * k); out[i:i + len(s1)] += s1
        return out
    if name == "fall":
        d = 0.36; t_ = np.arange(n(d)) / SR; f = 1400 - 900 * t_ / d
        return tone(f, d) * np.minimum(1, t_ * 20) * 0.25
    if name == "tape":
        d = 0.35; x = noise(n(d), 88); u = np.linspace(0, 1, n(d))
        return lp(x, 0.6) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 70 * u * d))) * np.sin(np.pi * u) * 0.7
    if name == "heartbeat":
        out = np.zeros(n(1.9))
        for k, dt in enumerate((0, 0.22, 0.9, 1.12)):
            s1 = tone(np.linspace(70, 45, n(0.18)), 0.18) * env_exp(n(0.18), 0.05) * (1 if k % 2 == 0 else 0.7); i = n(dt); out[i:i + len(s1)] += s1
        return out
    if name == "fanfare":
        out = np.zeros(n(1.2))
        for k, f in enumerate((523, 659, 784, 1046)):
            d = 0.16 if k < 3 else 0.7
            s = (tone(f, d, "saw") * 0.5 + tone(f * 1.005, d, "saw") * 0.5); s = lp(s, 0.18) * np.minimum(1, np.arange(len(s)) / 300) * env_exp(len(s), 0.4 if k == 3 else 0.12)
            i = n(0.12 * k); out[i:i + len(s)] += s * 0.4
        return out
    raise ValueError(name)

def music(N):
    """trilha leve e animada na medida (100 bpm): pluck, baixo, kick suave e chocalho"""
    bpm = 100; beat = 60 / bpm; out = np.zeros((N, 2))
    chords = [(60, 64, 67, 71), (57, 60, 64, 67), (53, 57, 60, 64), (55, 59, 62, 65)]  # Cmaj7 Am7 Fmaj7 G7
    mf = lambda m: 440 * 2 ** ((m - 69) / 12)
    nbar = int(N / SR / (4 * beat)) + 2
    def add(sig, t0, pan=0.0):
        i = int(t0 * SR)
        if i >= N: return
        sig = sig[:N - i]
        out[i:i + len(sig), 0] += sig * (1 - pan) ; out[i:i + len(sig), 1] += sig * (1 + pan)
    pl = {}
    for b in range(nbar):
        ch = chords[b % 4]; tb = b * 4 * beat
        # pad
        for m in ch:
            key = ("pad", m)
            if key not in pl:
                d = 4 * beat; t_ = np.arange(int(d * SR)) / SR
                pl[key] = lp(tone(mf(m), d, "saw") + tone(mf(m) * 1.004, d, "saw"), 0.03) * np.sin(np.pi * t_ / d) ** 0.7 * 0.05
            add(pl[key], tb, 0.2 if m % 2 else -0.2)
        # baixo
        for k, off in enumerate((0, 1.5, 2, 3.5)):
            m = ch[0] - 24 + (7 if k == 3 else 0); key = ("bass", m)
            if key not in pl:
                d = beat * 0.9; pl[key] = lp(tone(mf(m), d, "tri"), 0.2) * env_exp(int(d * SR), 0.25) * 0.35
            add(pl[key], tb + off * beat)
        # pluck arpejado em colcheias
        seq = [0, 2, 1, 3, 2, 1, 3, 2]
        for k in range(8):
            m = ch[seq[k]] + 12; key = ("pl", m)
            if key not in pl:
                d = 0.35; pl[key] = (tone(mf(m), d, "tri") + 0.3 * tone(mf(m) * 2, d)) * env_exp(int(d * SR), 0.09) * 0.11
            add(pl[key], tb + k * beat / 2, 0.35 if k % 2 else -0.35)
        for k in range(4):
            if "kick" not in pl:
                d = 0.25; f = np.linspace(120, 48, int(d * SR)); pl["kick"] = tone(f, d) * env_exp(int(d * SR), 0.07) * 0.5
            if k in (0, 2): add(pl["kick"], tb + k * beat)
            if "snap" not in pl:
                d = 0.12; pl["snap"] = lp(noise(int(d * SR), 50), 0.5) * env_exp(int(d * SR), 0.03) * 0.18
            if k in (1, 3): add(pl["snap"], tb + k * beat)
        for k in range(16):
            if "hat" not in pl:
                x = noise(int(0.05 * SR), 60); pl["hat"] = (x - lp(x, 0.3)) * env_exp(len(x), 0.012) * 0.12
            add(pl["hat"] * (1 if k % 2 else 0.55), tb + k * beat / 4, 0.4)
    return out

def make_audio():
    voz = load_wav(f"{WD}/voz48.wav")
    N = int(TEND * SR)
    v = np.zeros(N); v[:min(N, len(voz))] = voz[:N]
    talk = np.zeros(N, bool)
    for w in WORDS: talk[int(w["s"] * SR):int(w["e"] * SR)] = True
    vr = np.sqrt(np.mean(v[talk] ** 2))
    m = music(N); mr = np.sqrt(np.mean(m ** 2))
    m *= vr * 10 ** (-30 / 20) / mr  # música 30 dB abaixo da voz
    fade = np.ones(N); fade[-int(0.5 * SR):] = np.linspace(1, 0, int(0.5 * SR)); fade[:int(0.03 * SR)] = np.linspace(0, 1, int(0.03 * SR))
    m *= fade[:, None]
    fx = np.zeros(N); cache = {}
    for name, t0, g in SFX:
        if name not in cache:
            s = synth(name); pk = np.sqrt(np.mean(s[np.abs(s) > 0.02 * np.abs(s).max()] ** 2)) + 1e-9
            cache[name] = s / pk
        s = cache[name] * g * vr * 10 ** (-11 / 20); i = int(max(0, t0) * SR)
        if i < N: fx[i:i + len(s)] += s[:N - i]
    mix = np.stack([v + fx, v + fx], 1) + m
    mix *= 0.5 / max(1e-9, np.abs(mix).max())
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    with wave.open(f"{WD}/mix_raw.wav", "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

# ======================= RENDER =======================
def render_chunk(args):
    k, f0, f1 = args
    out = f"{WD}/part{k}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS), out], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        svg = frame_svg(fi / FPS, fi)
        png = subprocess.run(["rsvg-convert", "-w", str(WID), "-h", str(HEI)], input=svg.encode(), capture_output=True, check=True).stdout
        ff.stdin.write(png)
    ff.stdin.close(); ff.wait()
    return out

if __name__ == "__main__":
    if not os.path.exists(f"{WD}/voz48.wav"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{WD}/voz.mp3", "-ar", str(SR), "-ac", "1", f"{WD}/voz48.wav"], check=True)
    MCURVE = mouth_curve()
    build_events()
    if len(sys.argv) > 2 and sys.argv[2] == "teste":
        for tt in map(float, sys.argv[3].split(",")):
            fi = int(tt * FPS); svg = frame_svg(fi / FPS, fi)
            subprocess.run(["rsvg-convert", "-w", "540", "-h", "960", "-o", f"{WD}/test_{tt:05.2f}.png"], input=svg.encode(), check=True)
        sys.exit()
    make_audio()
    nw = 4; cuts = [NF * k // nw for k in range(nw + 1)]
    with Pool(nw) as pool:
        parts = pool.map(render_chunk, [(k, cuts[k], cuts[k + 1]) for k in range(nw)])
    open(f"{WD}/parts.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{WD}/parts.txt", "-i", f"{WD}/mix_raw.wav",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-2:LRA=4,alimiter=limit=0.72:level=false,afade=t=out:st=" + str(TEND - 0.2) + ":d=0.2",
                    "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-t", str(TEND), "-movflags", "+faststart", f"{WD}/tia_toalha_joelho.mp4"], check=True)
    print("ok", TEND)
