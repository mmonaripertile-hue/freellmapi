"""Tia Nastácia · Alongamento do sofá 30 dias — um script renderiza tudo e junta no ffmpeg.
Uso: python3 make_video.py voz.mp3 saida.mp4
Personagem: tia_nastacia.py (código da skill). Única adaptação: boca de perfil animada (boca_lado).
"""
import math, json, os, sys, subprocess, random
import numpy as np
from multiprocessing import Pool
from PIL import ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tia_nastacia as tn

VOZ, OUT = sys.argv[1], sys.argv[2]
W, H, FPS, SR = 1080, 1920, 30, 48000
FY = 1290                       # chão (sola dos pés)
FONT = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
F62, F34 = ImageFont.truetype(FONT, 62), ImageFont.truetype(FONT, 34)
TMP = os.path.splitext(OUT)[0] + '_tmp'; os.makedirs(TMP, exist_ok=True)

# ------------------------------------------------------------ áudio da voz + palavras
f32 = f'{TMP}/voz16k.f32'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VOZ, '-ac', '1', '-ar', '16000', '-f', 'f32le', f32], check=True)
v16 = np.fromfile(f32, np.float32)
WJ = f'{TMP}/palavras.json'
if not os.path.exists(WJ):
    os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
    from faster_whisper import WhisperModel
    segs, _ = WhisperModel('small', device='cpu', compute_type='int8').transcribe(v16, language='pt', word_timestamps=True)
    json.dump([[w.start, w.end, w.word.strip()] for s in segs for w in s.words], open(WJ, 'w'), ensure_ascii=False)
RAW = json.load(open(WJ))
WORDS = []
for s, e, w in RAW:
    if w.startswith('-') and WORDS:
        WORDS[-1][1], WORDS[-1][2] = e, WORDS[-1][2] + w; continue
    WORDS.append([s, e, w])
FIX = {'abdomen': 'abdômen'}
KEY = set('lombar alongamento 30 dias sentado encurtar flexores quadril tensão almofada sofá joelho chão canela 20 segundos '
          'glúteos abdômen ereto arquear coxa 45 mãos peito fortalecimento perna levante 10 15 alongar fortalecer controle '
          'aliviar nastácia exercício academia aparelho semana'.split())
SUBS = []
for s, e, w in WORDS:
    b = w.strip(',.!').lower(); b = FIX.get(b, b)
    d = b if b[0].isdigit() else b[0].upper() + b[1:]
    SUBS.append((s, d, b.strip('?') in KEY))
DUR_VOZ = len(v16) / 16000
T_END = WORDS[-1][1] + 1.05
NF = int(round(T_END * FPS))

# envelope da fala -> abertura da boca (sílabas), fecha nas pausas
hop = 160; nwin = 512
fr = np.array([np.abs(np.fft.rfft(v16[i:i + nwin] * np.hanning(nwin))) for i in range(0, len(v16) - nwin, hop)])
fq = np.fft.rfftfreq(nwin, 1 / 16000)
db = 10 * np.log10((fr[:, (fq > 250) & (fq < 3500)] ** 2).sum(1) + 1e-9)
hi = np.percentile(db, 96); lo = hi - 26


def speaking(t, gap=0.22):
    for i, (s, e, _) in enumerate(WORDS):
        if s - 0.03 <= t <= e: return True
        if i + 1 < len(WORDS) and e < t < WORDS[i + 1][0] and WORDS[i + 1][0] - e < gap: return True
    return False


MOUTH = []
m = 0.0
for n in range(NF):
    t = n / FPS
    k = int(t * 100)
    raw = max(0, min(1, (db[max(0, k - 2):k + 3].max() - lo) / (hi - lo))) if k < len(db) else 0
    m = m + (raw - m) * (0.75 if raw > m else 0.55)        # ataque rápido, soltura suave
    MOUTH.append(m if speaking(t) else None)


# ------------------------------------------------------------ easing / movimento
def cl(x, a=0., b=1.): return max(a, min(b, x))
def eio(x): x = cl(x); return x * x * (3 - 2 * x)
def eob(x, s=1.7): x = cl(x) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def eiob(x, s=1.1):          # antecipação + overshoot
    x = cl(x); c = s * 1.525
    return ((2 * x) ** 2 * ((c + 1) * 2 * x - c)) / 2 if x < .5 else ((2 * x - 2) ** 2 * ((c + 1) * (2 * x - 2) + c) + 2) / 2
def spring(u):                # resposta de mola amortecida (leve overshoot)
    return 0 if u < 0 else math.exp(-6 * u) * math.sin(13 * u)
KEY_ON = [s for s, _, k in SUBS if k]
def beat(t): return sum(spring(t - s) for s in KEY_ON if -0.1 < t - s < 1.2)
def wbeat(t): return sum(spring(t - s) * 0.6 for s, _, _ in WORDS if -0.1 < t - s < 0.9)


def track(t, keys, D=0.45):
    i = 0
    while i + 1 < len(keys) and keys[i + 1][0] <= t: i += 1
    if i == 0: return dict(keys[0][1])
    a, b = keys[i - 1][1], keys[i][1]; d = keys[i][2] if len(keys[i]) > 2 else D
    u = eiob((t - keys[i][0]) / d)
    return {k: a[k] + (b.get(k, a[k]) - a[k]) * u for k in a}


BL = dict(tronco=6, coxa_f=4, joelho_f=0, coxa_t=-4, joelho_t=0, ombro_f=6, cotovelo_f=25, ombro_t=-8, cotovelo_t=25, h=345)
def P(**k): return dict(BL, **k)
BF = dict(ombro_e=10, cotovelo_e=0, ombro_d=10, cotovelo_d=0, perna_e=3, perna_d=3, h=345)
def PF(**k): return dict(BF, **k)
KNEEL = P(tronco=3, coxa_f=-12, joelho_f=-150, coxa_t=84, joelho_t=-84, ombro_f=30, cotovelo_f=10, ombro_t=24, cotovelo_t=12, h=196)


# ------------------------------------------------------------ Tia (código da skill) + boca de perfil animada
_MO = [None]
def boca_lado(x, y, expressao, w=10):
    a = _MO[0]
    if a is None:
        return f'<path d="M{x-w},{y} Q{x-2},{y+9} {x+w*0.6},{y-3}" fill="none" stroke="{tn.C["boca"]}" stroke-width="4.5" stroke-linecap="round"/>'
    ry, rx = 1.6 + 8.0 * a, 4.6 + 2.6 * a
    return f'<ellipse cx="{x-1}" cy="{y+2+ry*0.25:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{tn.C["boca"]}"/>'
tn.boca = boca_lado


def blink(t): return (t % 3.7) < 0.11 or abs(t - 11.95) < 0.06


def tia(t, n, vista, pose, hx, s, flip=1.0):
    p = {k: v for k, v in pose.items() if k != 'h'}
    a = MOUTH[n] if n < len(MOUTH) else None
    expr = 'satisfeita' if blink(t) else 'feliz'
    if vista == 'lado':
        _MO[0] = a; svg = tn.tia_svg('lado', p, expr)
    else:
        svg = tn.tia_svg(vista, p, expr, abertura=a)
    inner = svg[svg.index('<g stroke-linecap'):svg.rindex('</svg>')]
    ty = FY - s * (505 + pose['h'])
    sh = f'<ellipse cx="{hx}" cy="{FY+8}" rx="{150*s*(1.25 if pose["h"]<250 else 1)}" ry="{14*s}" fill="#0A1C54" opacity="0.28"/>'
    return sh + f'<g transform="translate({hx},0) scale({flip},1) translate({-hx},0) translate({hx-200*s:.1f},{ty:.1f}) scale({s})">{inner}</g>'


def body_pt(pose, hx, s, part, flip=1.0):
    """Pontos do corpo (vista de lado) em coordenadas de tela."""
    tr = math.radians(pose['tronco'])
    def torso(x, y, sx=1.35):
        x *= sx; return 200 + x * math.cos(tr) - y * math.sin(tr), 505 + x * math.sin(tr) + y * math.cos(tr)
    kx, ky = tn._pt(210, 511, pose['coxa_f'], 165)
    mx, my = tn._pt(210, 511, pose['coxa_f'], 80)
    u = {'lombar': torso(-40, -75), 'gluteo': torso(-48, -6, 1.3), 'barriga': torso(34, -95), 'quadril': torso(34, -24),
         'coxa_mid': (mx, my), 'joelho': (kx, ky), 'joelho_t': tn._pt(196, 499, pose['coxa_t'], 165), 'peito': torso(30, -170), 'costas': torso(-38, -150)}[part]
    ux = 200 + (u[0] - 200) * flip
    return hx + (ux - 200) * s, FY - s * (505 + pose['h']) + u[1] * s


# ------------------------------------------------------------ gráficos
def esc(x): return x.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def popk(t, t0, d=0.28): return eob((t - t0) / d) if t >= t0 else 0.
def fade(t, t1, d=0.2): return 1 - eio((t - t1) / d) if t1 is not None else 1.


def pill(cx, cy, text, fill, tc='#FFFFFF', font=F34, size=34, border='#FFFFFF', bw=5, h=64, sc=1., op=1., padx=26):
    if sc <= 0.01 or op <= 0.01: return ''
    w = font.getlength(text) + 2 * padx
    return (f'<g opacity="{op:.2f}" transform="translate({cx:.1f},{cy:.1f}) scale({sc:.3f})">'
            f'<rect x="{-w/2:.1f}" y="{-h/2}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{fill}" stroke="{border}" stroke-width="{bw}"/>'
            f'<text x="0" y="{size*0.36:.1f}" font-family="Inter" font-weight="700" font-size="{size}" fill="{tc}" text-anchor="middle">{esc(text)}</text></g>')


def label(t, t0, t1, text, color, at, anchor):
    """Rótulo colorido com linha até o corpo. at=(x,y) do rótulo, anchor=(x,y) no corpo."""
    if t < t0 or (t1 and t > t1 + 0.2): return ''
    sc, op = popk(t, t0), fade(t, t1)
    ln = eio((t - t0) / 0.3)
    ax, ay = anchor; x2, y2 = at[0] + (ax - at[0]) * ln, at[1] + (ay - at[1]) * ln
    if at[1] > 1460: return pill(at[0], at[1], text.upper(), color, sc=sc, op=op)
    return (f'<g opacity="{op:.2f}"><line x1="{at[0]}" y1="{at[1]}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#FFFFFF" stroke-width="4"/>'
            f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="{9*ln:.1f}" fill="#FFFFFF" stroke="{color}" stroke-width="4"/></g>'
            + pill(at[0], at[1], text.upper(), color, sc=sc, op=op))


def glow(x, y, r, color, t, t0, t1=None, zig=True):
    if t < t0 or (t1 and t > t1 + 0.3): return ''
    a = popk(t, t0, 0.35) * fade(t, t1, 0.3); pu = 1 + 0.08 * math.sin(t * 9)
    g = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*a*pu:.1f}" fill="url(#{color})" opacity="{0.95*min(1,a):.2f}"/>'
    if zig and color == 'gR':
        for k in range(3):
            ang = -0.9 + k * 0.9 + 0.1 * math.sin(t * 7 + k); d0 = r * 0.75; L = r * 0.55 * a
            pts = []
            for j in range(5):
                rr = d0 + L * j / 4; off = (12 if j % 2 else -12)
                pts.append(f'{x + rr*math.cos(ang) - off*math.sin(ang):.1f},{y + rr*math.sin(ang) + off*math.cos(ang):.1f}')
            g += f'<polyline points="{" ".join(pts)}" fill="none" stroke="#FFFFFF" stroke-width="7" stroke-linejoin="round" stroke-linecap="round" opacity="{min(1,a):.2f}"/>'
    return g


def muscle(A, B, wd, t, t0, t1=None, color='#E8263A', squash=1.0):
    if t < t0 or (t1 and t > t1 + 0.3): return ''
    a = eob((t - t0) / 0.35) * fade(t, t1, 0.3)
    (x1, y1), (x2, y2) = A, B
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    x1, y1 = cx + (x1 - cx) * squash, cy + (y1 - cy) * squash
    x2, y2 = cx + (x2 - cx) * squash, cy + (y2 - cy) * squash
    dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L, dx / L
    w = wd * a / squash ** 0.5
    d = (f'M{x1:.1f},{y1:.1f} Q{cx+nx*w*1.3:.1f},{cy+ny*w*1.3:.1f} {x2:.1f},{y2:.1f} '
         f'Q{cx-nx*w*1.3:.1f},{cy-ny*w*1.3:.1f} {x1:.1f},{y1:.1f} Z')
    st = ''.join(f'<path d="M{x1+dx*f:.1f},{y1+dy*f:.1f} Q{x1+dx*(f+.18)+nx*w*.15:.1f},{y1+dy*(f+.18)+ny*w*.15:.1f} {x1+dx*(f+.36):.1f},{y1+dy*(f+.36):.1f}" '
                 f'fill="none" stroke="#FF8A8A" stroke-width="3.5" transform="translate({nx*w*o:.1f},{ny*w*o:.1f})"/>'
                 for f, o in ((.2, -.3), (.32, .25), (.42, 0), (.5, -.15)))
    return f'<g opacity="{min(1,a):.2f}"><path d="{d}" fill="{color}" stroke="#FFFFFF" stroke-width="5"/>{st}</g>'


def icon_check(x, y, sc, ok=True):
    if sc <= 0.01: return ''
    c = '#22AA64' if ok else '#E8263A'
    mark = ('<path d="M-17,1 L-5,13 L18,-12" fill="none" stroke="#FFF" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>' if ok else
            '<path d="M-13,-13 L13,13 M13,-13 L-13,13" stroke="#FFF" stroke-width="9" stroke-linecap="round"/>')
    return f'<g transform="translate({x:.1f},{y:.1f}) scale({sc:.3f})"><circle r="38" fill="{c}" stroke="#FFF" stroke-width="6"/>{mark}</g>'


def sparkle(x, y, r, t, t0, n=5, seed=1):
    if t < t0 or t > t0 + 1.4: return ''
    rnd = random.Random(seed); g = ''
    for k in range(n):
        dx, dy, dl = rnd.uniform(-r, r), rnd.uniform(-r, r), rnd.uniform(0, 0.4)
        u = (t - t0 - dl) / 0.8
        if 0 < u < 1:
            s = math.sin(math.pi * u) * rnd.uniform(14, 26)
            g += (f'<path transform="translate({x+dx:.1f},{y+dy:.1f}) rotate({u*90:.0f})" d="M0,{-s:.1f} Q{s*.18:.1f},{-s*.18:.1f} {s:.1f},0 Q{s*.18:.1f},{s*.18:.1f} 0,{s:.1f} '
                  f'Q{-s*.18:.1f},{s*.18:.1f} {-s:.1f},0 Q{-s*.18:.1f},{-s*.18:.1f} 0,{-s:.1f} Z" fill="#FFC83B" stroke="#FFF" stroke-width="2"/>')
    return g


def calendar(t, day, t_flip, x=930, y=380):
    if t < 4.56: return ''
    sc = popk(t, 4.56 if t_flip is None else min(t_flip, 99))
    sq = abs(math.cos(min(1, (t - t_flip) / 0.25) * math.pi)) if t_flip and t - t_flip < 0.25 else 1
    return (f'<g transform="translate({x},{y}) scale({sc:.3f}) rotate({4*math.sin(t*1.3):.1f})">'
            f'<rect x="-82" y="-80" width="164" height="168" rx="20" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/>'
            f'<path d="M-82,-38 L-82,-60 Q-82,-80 -62,-80 L62,-80 Q82,-80 82,-60 L82,-38 Z" fill="#E8263A" stroke="#0A1C54" stroke-width="6"/>'
            f'<text x="0" y="-48" font-family="Inter" font-weight="700" font-size="30" fill="#FFF" text-anchor="middle">DIA</text>'
            f'<circle cx="-44" cy="-84" r="9" fill="#0A1C54"/><circle cx="44" cy="-84" r="9" fill="#0A1C54"/>'
            f'<g transform="translate(0,30) scale(1,{sq:.2f})"><text x="0" y="34" font-family="Inter" font-weight="700" font-size="96" fill="#0A1C54" text-anchor="middle">{day}</text></g></g>')


def timer(t, t0, t1, secs, x=880, y=640):
    if t < t0 or t > t1 + 0.25: return ''
    sc, op = popk(t, t0), fade(t, t1)
    u = cl((t - t0) / max(0.5, (t1 - t0 - 0.2)))
    v = int(round(u * secs)); a = u * 2 * math.pi
    ex, ey = 70 * math.sin(a), -70 * math.cos(a)
    arc = f'<path d="M0,-70 A70,70 0 {1 if u > .5 else 0} 1 {ex:.1f},{ey:.1f}" fill="none" stroke="#FFC83B" stroke-width="14" stroke-linecap="round"/>' if u > 0.01 else ''
    return (f'<g opacity="{op:.2f}" transform="translate({x},{y}) scale({sc:.3f})"><circle r="88" fill="#0A1C54" stroke="#FFF" stroke-width="6"/>'
            f'<circle r="70" fill="none" stroke="#2A69DF" stroke-width="14"/>{arc}'
            f'<text x="0" y="20" font-family="Inter" font-weight="700" font-size="56" fill="#FFF" text-anchor="middle">{v}s</text></g>')


def week(t, n, t0):
    sc = popk(t, t0)
    return pill(165, 330, f'SEMANA {n}', '#F07918', sc=sc, size=38, font=ImageFont.truetype(FONT, 38), h=72)


def title(text, t, t0):
    sc = popk(t, t0, 0.22)
    return pill(540, 172, text, '#FFFFFF', tc='#0B0B13', border='#0B0B13', bw=3, size=40, font=ImageFont.truetype(FONT, 40), h=74, sc=sc)


def subtitle(t):
    cur = None
    for s, d, k in SUBS:
        if s <= t + 1e-6: cur = (s, d, k)
        else: break
    if not cur: return ''
    s, d, k = cur
    sc = 0.9 + 0.1 * eio((t - s) / 0.1)
    w = F62.getlength(d) + 48
    return (f'<g transform="translate(540,1398) scale({sc:.3f})"><rect x="{-w/2:.1f}" y="-38" width="{w:.1f}" height="76" rx="14" fill="#ECEBEE"/>'
            f'<text x="0" y="22" font-family="Inter" font-weight="700" font-size="62" fill="{"#DE7800" if k else "#0B0B13"}" text-anchor="middle">{esc(d)}</text></g>')


def couch(x, flip_c=540):
    """Sofá de perfil (frente do assento em x), em tons de azul/marinho."""
    sy = FY - 170 * 1.6
    return (f'<rect x="{x-700}" y="{sy:.0f}" width="700" height="{FY-sy:.0f}" rx="26" fill="#173E96" stroke="#0A1C54" stroke-width="7"/>'
            f'<rect x="{x-700}" y="{sy-26:.0f}" width="700" height="62" rx="28" fill="#2C5BC4" stroke="#0A1C54" stroke-width="7"/>'
            f'<rect x="{x-420}" y="{sy-330:.0f}" width="120" height="340" rx="40" fill="#1E4BB0" stroke="#0A1C54" stroke-width="7"/>'
            f'<rect x="{x-40}" y="{FY-14}" width="26" height="22" fill="#0A1C54"/>')


def cushion(x, y, sc=1.):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({sc:.3f},{2-sc:.3f})"><rect x="-95" y="-38" width="190" height="44" rx="22" fill="#7FB2FF" stroke="#0A1C54" stroke-width="6"/>'
            f'<path d="M-70,-22 Q0,-32 70,-22" stroke="#B9D6FF" stroke-width="6" fill="none" stroke-linecap="round"/></g>')


def chair_desk(hx, s):
    seat = FY - 134 * s
    top = FY - 262 * s
    return (f'<rect x="{hx-95*s:.0f}" y="{seat:.0f}" width="{190*s:.0f}" height="22" rx="10" fill="#0A1C54"/>'
            f'<rect x="{hx-100*s:.0f}" y="{seat-300:.0f}" width="26" height="{FY-seat+300:.0f}" rx="12" fill="#0A1C54"/>'
            f'<rect x="{hx+70*s:.0f}" y="{seat:.0f}" width="20" height="{FY-seat:.0f}" fill="#0A1C54"/>'
            f'<rect x="{hx+150*s:.0f}" y="{top:.0f}" width="{300*s:.0f}" height="24" rx="8" fill="#173E96" stroke="#0A1C54" stroke-width="6"/>'
            f'<rect x="{hx+420*s:.0f}" y="{top:.0f}" width="22" height="{FY-top:.0f}" fill="#0A1C54"/>'
            f'<g transform="translate({hx+250*s:.0f},{top:.0f})"><rect x="0" y="-12" width="120" height="12" rx="4" fill="#C9D8F5"/>'
            f'<rect x="96" y="-120" width="14" height="112" rx="6" fill="#C9D8F5" transform="rotate(-12 103 -10)"/></g>')


def web(x, y, a):
    if a <= 0: return ''
    g = f'<g opacity="{a:.2f}" transform="translate({x},{y}) scale({a:.2f})" stroke="#E6EEFF" stroke-width="3" fill="none">'
    for k in range(5): g += f'<line x1="0" y1="0" x2="{110*math.cos(k*0.39):.0f}" y2="{110*math.sin(k*0.39):.0f}"/>'
    for r in (35, 65, 95): g += '<polyline points="' + ' '.join(f'{r*math.cos(k*0.39):.0f},{r*math.sin(k*0.39):.0f}' for k in range(5)) + '"/>'
    return g + '<line x1="70" y1="55" x2="70" y2="120"/><circle cx="70" cy="128" r="10" fill="#0A1C54"/></g>'


def clock(x, y, t, t0, t1):
    if t < t0 or t > t1 + 0.2: return ''
    sc, op = popk(t, t0), fade(t, t1); a = (t - t0) * 720
    return (f'<g opacity="{op:.2f}" transform="translate({x},{y}) scale({sc:.3f})"><circle r="74" fill="#FFF" stroke="#0A1C54" stroke-width="8"/>'
            f'<line x1="0" y1="0" x2="0" y2="-54" stroke="#0A1C54" stroke-width="8" stroke-linecap="round" transform="rotate({a:.0f})"/>'
            f'<line x1="0" y1="0" x2="0" y2="-34" stroke="#E8263A" stroke-width="9" stroke-linecap="round" transform="rotate({a/12:.0f})"/>'
            f'<circle r="8" fill="#0A1C54"/></g>')


def dumbbell(x, y, ang):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang:.1f})"><rect x="-90" y="-12" width="180" height="24" rx="10" fill="#C9D8F5" stroke="#0A1C54" stroke-width="6"/>'
            + ''.join(f'<rect x="{dx}" y="-48" width="34" height="96" rx="12" fill="#0A1C54" stroke="#FFF" stroke-width="4"/>' for dx in (-104, -70, 36, 70)) + '</g>')


def burst(x, y, text, sc, rot=-8):
    if sc <= 0.01: return ''
    pts = ' '.join(f'{(150 if k % 2 == 0 else 112)*math.cos(k*math.pi/10):.0f},{(105 if k % 2 == 0 else 80)*math.sin(k*math.pi/10):.0f}' for k in range(20))
    return (f'<g transform="translate({x},{y}) rotate({rot}) scale({sc:.3f})"><polygon points="{pts}" fill="#FFC83B" stroke="#0A1C54" stroke-width="7" stroke-linejoin="round"/>'
            f'<text x="0" y="16" font-family="Inter" font-weight="900" font-size="46" fill="#0A1C54" text-anchor="middle">{esc(text)}</text></g>')


CONF = [(random.Random(i).uniform(-1, 1), random.Random(i * 7).uniform(0.6, 1.3), random.Random(i * 3).choice(['#FFC83B', '#E8263A', '#22AA64', '#FFFFFF', '#F07918', '#7FB2FF']),
         random.Random(i * 5).uniform(0, 360)) for i in range(70)]
def confetti(t, t0):
    if t < t0 or t > t0 + 4: return ''
    u = t - t0; g = ''
    for vx, vy, c, r0 in CONF:
        x = 540 + vx * 900 * u * 0.9; y = 820 - vy * 1500 * u + 1300 * u * u
        if y < 1900: g += f'<rect x="-9" y="-5" width="18" height="10" fill="{c}" transform="translate({x:.0f},{y:.0f}) rotate({r0+u*500*vx:.0f})"/>'
    return g


# ------------------------------------------------------------ câmera
DEFS = ('<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
        '<radialGradient id="gR"><stop offset="0" stop-color="#FF4A3A" stop-opacity="0.95"/><stop offset="0.55" stop-color="#E8263A" stop-opacity="0.55"/><stop offset="1" stop-color="#E8263A" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="gG"><stop offset="0" stop-color="#4BE08F" stop-opacity="0.9"/><stop offset="0.55" stop-color="#22AA64" stop-opacity="0.5"/><stop offset="1" stop-color="#22AA64" stop-opacity="0"/></radialGradient></defs>')


# ============================================================ v2: cópia plano a plano da referência
OFF = 230           # desloca o quadro da referência para cima (legenda do estilo fica livre a 1398 px)
SH = -165           # canela de trás apoiada no banco (aponta para cima)
C = tn.C


def perna_ok(x, y, coxa, joelho, atras=False):
    """perna() da skill, com uma única correção física: quando a canela aponta para cima (pé no banco),
    o tênis acompanha a canela (peito do pé apoiado, sola para cima) em vez de ficar travado a ±20°."""
    joelho = min(joelho, 0)
    cores = (C["pele_tras"], C["pele_tras_sombra"], C["pele_tras_brilho"]) if atras else (C["pele"], C["pele_sombra"], C["pele_brilho"])
    kx, ky = tn._pt(x, y, coxa, 165)
    ca = coxa + joelho
    ax, ay = tn._pt(kx, ky, ca, 160)
    L = 165; SA = tn.SHORT_ATE
    short = (f'<rect x="-80" y="-80" width="160" height="{80 + L*SA:.0f}" fill="{C["short"]}"/>'
             f'<ellipse cx="-14" cy="{L*0.22:.0f}" rx="7" ry="26" fill="{C["short_luz"]}"/>'
             f'<path d="M-6,-40 L22,{L*SA:.0f}" stroke="{C["faixa"]}" stroke-width="10"/>'
             f'<path d="M-80,{L*SA+4:.0f} L80,{L*SA-6:.0f}" stroke="{C["contorno_short"]}" stroke-width="5"/>')
    inc = ca if ca < -100 else max(-20, min(20, ca * 0.35))
    return (tn.peca(kx, ky, ca, 160, *tn.CANELA, cores, brilhos=((0.3, 0.3), (0.72, 0.2))) +
            tn.tenis_lado(ax, ay, inc) +
            tn.peca(x, y, coxa, L, *tn.COXA, cores, extra_dentro=short, brilhos=((0.72, 0.28),)))
tn.perna = perna_ok


# ------------------------------------------------------------ cinemática (unidades da skill)
def fk(p):
    tr = p['tronco']; r = math.radians(tr)
    def T(x, y, sx=1.25):
        x *= sx; return (200 + x * math.cos(r) - y * math.sin(r), 505 + x * math.sin(r) + y * math.cos(r))
    sx_, sy_ = tn._pt(200, 505, 180 - tr, 200)
    H = (210, 511); K = tn._pt(*H, p['coxa_f'], 165); A = tn._pt(*K, p['coxa_f'] + p['joelho_f'], 160)
    Hf = (196, 499); Kf = tn._pt(*Hf, p['coxa_t'], 165); Af = tn._pt(*Kf, p['coxa_t'] + p['joelho_t'], 160)
    hx, hy = tn._pt(200, 505, 180 - tr, 318)
    return dict(T=T, Sn=(sx_ + 4, sy_ + 8), Sf=(sx_ - 6, sy_ + 4), H=H, K=K, A=A, Hf=Hf, Kf=Kf, Af=Af, head=(hx + 4, hy))


def ik(S, T, L1=118, L2=116):
    dx, dy = T[0] - S[0], T[1] - S[1]
    d = max(abs(L1 - L2) + 2, min(math.hypot(dx, dy), L1 + L2 - 2))
    th = math.degrees(math.atan2(dx, dy))
    a = math.degrees(math.acos((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)))
    e = 180 - math.degrees(math.acos((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2)))
    return th - a, e


def plant(p, Hf, ct, floor_u):
    """Resolve o joelho da perna da frente para o pé ficar apoiado no chão."""
    Kf = tn._pt(*Hf, ct, 165)
    phi = math.degrees(math.acos(cl((floor_u - 22 - Kf[1]) / 160, -1, 1)))
    return min(0, phi - ct)


def kpose(tr, cf, ct, fn, ff):
    """Pose ajoelhada da referência: joelho de trás na almofada, canela de trás no banco, pé da frente plantado,
    mãos na coxa/joelho da frente por cinemática inversa (cotovelo só dobra para a frente)."""
    p = dict(tronco=tr, coxa_f=cf, joelho_f=SH - cf, coxa_t=ct, joelho_t=0, ombro_f=0, cotovelo_f=0, ombro_t=0, cotovelo_t=0)
    K = tn._pt(210, 511, cf, 165); FLu = K[1] + 32
    p['joelho_t'] = plant(p, (196, 499), ct, FLu)
    g = fk(p)
    def on(f): return (g['Hf'][0] + (g['Kf'][0] - g['Hf'][0]) * f, g['Hf'][1] + (g['Kf'][1] - g['Hf'][1]) * f - 22)
    p['ombro_f'], p['cotovelo_f'] = ik(g['Sn'], on(fn))
    p['ombro_t'], p['cotovelo_t'] = ik(g['Sf'], on(ff))
    return p, K, FLu


KP = {  # (tronco, coxa de trás, coxa da frente, mão perto, mão longe) — copiadas dos quadros da referência
    'up': (0, -14, 80, 0.38, 0.28), 'lean': (30, -8, 76, 0.96, 0.86), 'tall': (-3, -12, 80, 0.4, 0.3),
    'arch': (-14, -24, 84, 0.42, 0.32), 'hands': (18, -10, 78, 1.0, 0.92), 'chest': (2, -14, 80, 0.98, 0.9),
    'cta': (16, -10, 78, 1.0, 0.92)}


def kblend(tau, keys):
    """keys = [(tau, nome)], transição com antecipação + overshoot."""
    i = 0
    while i + 1 < len(keys) and keys[i + 1][0] <= tau: i += 1
    a = KP[keys[max(0, i - 1)][1]]; b = KP[keys[i][1]]
    u = eiob((tau - keys[i][0]) / 0.5) if i > 0 else 1
    return [x + (y - x) * u for x, y in zip(a, b)]


def tia_g(t, n, vista, p, s, tx, ty, extra='', mirror=None):
    a = MOUTH[n] if n < len(MOUTH) else None
    expr = 'satisfeita' if blink(t) else 'feliz'
    if vista == 'lado': _MO[0] = a; svg = tn.tia_svg('lado', p, expr)
    else: svg = tn.tia_svg(vista, p, expr, abertura=a)
    inner = svg[svg.index('<g stroke-linecap'):svg.rindex('</svg>')]
    g = f'<g transform="translate({tx:.1f},{ty:.1f}) scale({s:.4f})">{inner}{extra}</g>'
    if mirror is not None: g = f'<g transform="translate({mirror:.1f},0) scale(-1,1) translate({-mirror:.1f},0)">{g}</g>'
    return g


# ------------------------------------------------------------ anatomia (raio-X), em unidades da skill
CR, CRD, DISC = '#F3E6C8', '#B99D6E', '#8CC8F0'
def _ln(P, Q, w, c, op=1, cap='round', dash=''):
    return (f'<line x1="{P[0]:.1f}" y1="{P[1]:.1f}" x2="{Q[0]:.1f}" y2="{Q[1]:.1f}" stroke="{c}" stroke-width="{w:.1f}" '
            f'stroke-linecap="{cap}" opacity="{op:.2f}"{dash}/>')
def _pa(pts):
    d = f'M{pts[0][0]:.1f},{pts[0][1]:.1f}'
    for i in range(1, len(pts) - 1):
        m = ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)
        d += f' Q{pts[i][0]:.1f},{pts[i][1]:.1f} {m[0]:.1f},{m[1]:.1f}'
    return d + f' L{pts[-1][0]:.1f},{pts[-1][1]:.1f}'
def bone(P, Q, w, r0=0, r1=0):
    s = _ln(P, Q, w + 6, CRD) + _ln(P, Q, w, CR)
    for R, r in ((P, r0), (Q, r1)):
        if r: s += f'<circle cx="{R[0]:.1f}" cy="{R[1]:.1f}" r="{r}" fill="{CR}" stroke="{CRD}" stroke-width="3"/>'
    return s
def _spl(pts, n=36):
    """Curva suave (Catmull-Rom) pelos pontos."""
    P = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n // (len(P) - 3) + 1):
            u = k / (n // (len(P) - 3) + 1)
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u * u
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * u ** 3) for j in (0, 1)))
    return out + [pts[-1]]
def mus(pts, w, c='#E8263A', op=1.0, dark='#8E0F1C'):
    """Músculo fusiforme (barriga no meio, tendões finos nas pontas) com estrias claras e contorno escuro."""
    q = _spl(pts); N = len(q); L_, R_, mid = [], [], []
    for i in range(N):
        a, b = q[max(0, i - 1)], q[min(N - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1; nx, ny = -dy / d, dx / d
        u = i / (N - 1); hw = w * 0.5 * (0.18 + 0.82 * math.sin(math.pi * u) ** 0.8)
        L_.append((q[i][0] + nx * hw, q[i][1] + ny * hw)); R_.append((q[i][0] - nx * hw, q[i][1] - ny * hw)); mid.append((nx, ny, hw))
    poly = ' '.join(f'{x:.1f},{y:.1f}' for x, y in L_ + R_[::-1])
    st = ''
    for f in (-0.45, 0, 0.45):
        pl = ' '.join(f'{q[i][0]+mid[i][0]*mid[i][2]*f:.1f},{q[i][1]+mid[i][1]*mid[i][2]*f:.1f}' for i in range(2, N - 2))
        st += f'<polyline points="{pl}" fill="none" stroke="#FF9A9A" stroke-opacity="0.75" stroke-width="{max(1.5, w*0.07):.1f}" stroke-linecap="round"/>'
    return (f'<g opacity="{op:.2f}"><polygon points="{poly}" fill="{c}" stroke="{dark}" stroke-width="3.5" stroke-linejoin="round"/>{st}'
            f'<polygon points="{poly}" fill="none" stroke="#FFFFFF" stroke-opacity="0.8" stroke-width="1.5" stroke-linejoin="round"/></g>')
def V(P, u, k): return (P[0] + u[0] * k, P[1] + u[1] * k)
def VV(P, u, a, n, b): return (P[0] + u[0] * a + n[0] * b, P[1] + u[1] * a + n[1] * b)


def pelvis_spine(g, spine=True):
    T = g['T']; s = ''
    if spine:
        for k in range(5):
            y = -84 - 25 * k
            c = [T(-38, y), T(-14, y), T(-14, y - 17), T(-38, y - 17)]
            s += f'<polygon points="{" ".join(f"{x:.1f},{yy:.1f}" for x, yy in c)}" fill="{CR}" stroke="{CRD}" stroke-width="3" stroke-linejoin="round"/>'
            s += _ln(T(-38, y - 20), T(-14, y - 20), 5, DISC)
            s += _ln(T(-40, y - 8), T(-56, y - 4), 7, CR) + _ln(T(-40, y - 8), T(-56, y - 4), 2, CRD)
    sac = [T(-36, -60), T(-50, -26), T(-46, 2), T(-30, -8), T(-24, -56)]
    il = [T(-34, -14), T(-44, -50), T(-30, -84), T(0, -92), T(28, -76), T(36, -48), T(24, -30), T(16, -8), T(6, 16), T(-12, 22), T(-24, 8)]
    s += f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in sac)}" fill="#E5D3AA" stroke="{CRD}" stroke-width="3" stroke-linejoin="round"/>'
    s += f'<path d="{_pa(il + [il[0]])} Z" fill="{CR}" stroke="{CRD}" stroke-width="3.5" stroke-linejoin="round"/>'
    s += f'<ellipse cx="{T(4,-2)[0]:.1f}" cy="{T(4,-2)[1]:.1f}" rx="11" ry="13" fill="#D9C49A"/>'
    s += f'<circle cx="{T(-6,10)[0]:.1f}" cy="{T(-6,10)[1]:.1f}" r="6" fill="#0A1C54" opacity="0.5"/>'
    return s


def xray(p, a, parts='all', green=False):
    """Raio-X da perna de trás (joelho na almofada, pé no banco): pelve, coluna, fêmur, patela, tíbia, fíbula,
    pé e músculos (psoas, ilíaco, reto femoral, vasto, glúteo, posteriores, panturrilha, tibial)."""
    if a <= 0.01: return ''
    g = fk(p); T = g['T']; H, K, A = g['H'], g['K'], g['A']
    cf = math.radians(p['coxa_f']); u = (math.sin(cf), math.cos(cf)); nn = (math.cos(cf), -math.sin(cf))
    cs = math.radians(p['coxa_f'] + p['joelho_f']); us = (math.sin(cs), math.cos(cs)); ns = (math.cos(cs), -math.sin(cs))
    ca = p['coxa_f'] + p['joelho_f']; inc = ca if ca < -100 else max(-20, min(20, ca * 0.35))
    th = math.radians(-inc); td = (math.cos(th), math.sin(th)); tp = (-td[1], td[0])
    full = parts == 'all'
    cx, cy = T(-4, -62)
    s = f'<g opacity="{min(1, a):.2f}">'
    s += (f'<g opacity="0.62"><ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{86*a:.1f}" ry="{128*a:.1f}" fill="#0A1C54" transform="rotate({p["tronco"]:.1f} {cx:.1f} {cy:.1f})"/>'
          + ((_ln(H, K, 118 * a, '#0A1C54') + _ln(K, A, 92 * a, '#0A1C54') + _ln(A, V(A, td, 55), 52 * a, '#0A1C54')) if full else '') + '</g>')
    s += pelvis_spine(g)
    s += bone(V(H, u, 8), V(K, u, -10), 17, 15, 16)                                  # fêmur
    s += f'<circle cx="{VV(H,u,16,nn,-15)[0]:.1f}" cy="{VV(H,u,16,nn,-15)[1]:.1f}" r="11" fill="{CR}" stroke="{CRD}" stroke-width="3"/>'
    if full:
        P = VV(K, u, 0, nn, 27); s += f'<ellipse cx="{P[0]:.1f}" cy="{P[1]:.1f}" rx="10" ry="13" fill="{CR}" stroke="{CRD}" stroke-width="3"/>'   # patela
        s += bone(VV(K, us, 12, ns, 6), V(A, us, -8), 15, 13, 9)                          # tíbia
        s += bone(VV(K, us, 24, ns, -12), VV(A, us, -14, ns, -8), 7)                       # fíbula
        s += f'<circle cx="{V(A,td,4)[0]:.1f}" cy="{V(A,td,4)[1]:.1f}" r="10" fill="{CR}" stroke="{CRD}" stroke-width="3"/>'
        s += bone(VV(A, td, -16, tp, 6), VV(A, td, -4, tp, 8), 12)                          # calcâneo
        for k in (-7, 0, 7): s += bone(VV(A, td, 18, tp, k * 0.6), VV(A, td, 52, tp, k), 5)  # metatarsos
    R, G = ('#22AA64', '#0E5E35') if green else ('#E8263A', '#8E0F1C')
    if full:
        s += mus([VV(H, u, 40, nn, 0), V(K, u, -26)], 40, '#C81E2E', 0.8)                      # vasto
        s += mus([T(-46, -52), T(-48, -4), VV(H, u, 46, nn, -24)], 30, '#C81E2E', 0.85)          # glúteo
        s += mus([T(-10, 20), VV(H, u, 70, nn, -26), VV(K, u, -14, nn, -22)], 18, '#C81E2E', 0.85)  # posteriores
        s += mus([VV(K, us, 14, ns, -18), VV(K, us, 62, ns, -30), VV(K, us, 112, ns, -14)], 24, '#C81E2E', 0.85)  # panturrilha
        s += mus([VV(K, us, 18, ns, 15), VV(A, us, -18, ns, 11)], 11, '#C81E2E', 0.9)          # tibial anterior
    s += mus([T(12, -70), T(24, -34), VV(H, u, 32, nn, -4)], 12, R, 0.95, G)                   # ilíaco
    s += mus([T(-22, -186), T(-4, -124), T(20, -44), VV(H, u, 34, nn, -6)], 16, R, 1, G)       # psoas
    s += mus([T(30, -30), VV(H, u, 44, nn, 26), VV(H, u, 118, nn, 30), VV(K, u, -2, nn, 24)], 19, R, 1, G)  # reto femoral
    return s + '</g>'


def mus_only(p, a, which=('psoas', 'reto'), color='#E8263A', dark='#8E0F1C', w=1.0):
    if a <= 0.01: return ''
    g = fk(p); T = g['T']; H, K = g['H'], g['K']
    cf = math.radians(p['coxa_f']); u = (math.sin(cf), math.cos(cf)); nn = (math.cos(cf), -math.sin(cf))
    s = f'<g opacity="{min(1,a):.2f}">'
    if 'psoas' in which: s += mus([T(-22, -186), T(-4, -124), T(20, -44), VV(H, u, 34, nn, -6)], 14 * w, color, 1, dark)
    if 'reto' in which: s += mus([T(30, -30), VV(H, u, 44, nn, 26), VV(H, u, 118, nn, 30), VV(K, u, -2, nn, 24)], 16 * w, color, 1, dark)
    if 'gluteo' in which: s += mus([T(-46, -56), T(-52, -10), VV(H, u, 40, nn, -26)], 34 * w, color, 1, dark)
    if 'abd' in which: s += mus([T(46, -40), T(50, -100), T(44, -160)], 20 * w, color, 1, dark)
    return s + '</g>'


def arrow_curve(P, r, a0, a1, a, color='#FFFFFF'):
    if a <= 0.01: return ''
    x0, y0 = P[0] + r * math.cos(math.radians(a0)), P[1] + r * math.sin(math.radians(a0))
    x1, y1 = P[0] + r * math.cos(math.radians(a1)), P[1] + r * math.sin(math.radians(a1))
    ang = math.radians(a1 + (90 if a1 > a0 else -90)); hx, hy = math.cos(ang), math.sin(ang)
    return (f'<g opacity="{a:.2f}" fill="none" stroke="{color}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M{x0:.1f},{y0:.1f} A{r},{r} 0 0 {1 if a1 > a0 else 0} {x1:.1f},{y1:.1f}"/>'
            f'<path d="M{x1-14*hx+9*hy:.1f},{y1-14*hy-9*hx:.1f} L{x1:.1f},{y1:.1f} L{x1-14*hx-9*hy:.1f},{y1-14*hy+9*hx:.1f}"/></g>')


def arrow_line(P, Q, a, color='#FFFFFF', w=6):
    if a <= 0.01: return ''
    dx, dy = Q[0] - P[0], Q[1] - P[1]; L = math.hypot(dx, dy) or 1; ux, uy = dx / L, dy / L
    return (f'<g opacity="{a:.2f}" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" fill="none">'
            f'<path d="M{P[0]:.1f},{P[1]:.1f} L{Q[0]:.1f},{Q[1]:.1f}"/>'
            f'<path d="M{Q[0]-16*ux+11*uy:.1f},{Q[1]-16*uy-11*ux:.1f} L{Q[0]:.1f},{Q[1]:.1f} L{Q[0]-16*ux-11*uy:.1f},{Q[1]-16*uy+11*ux:.1f}"/></g>')


def win(tau, a, b, fi=0.25, fo=0.25):
    if tau < a or tau > b: return 0.
    return min(eob((tau - a) / fi, 1.0), 1 - eio((tau - (b - fo)) / fo) if tau > b - fo else 1)


# ------------------------------------------------------------ tempo: narração -> referência
TMAP = [(0, 0), (1.22, 1.0), (2.64, 2.1), (4.56, 3.4), (6.45, 4.35), (7.62, 4.79), (7.7, 4.85), (9.72, 6.1), (11.4, 8.4),
        (11.84, 8.88), (11.86, 8.95), (13.9, 13.9), (13.95, 14.0), (14.54, 14.5), (15.58, 15.2), (16.44, 15.8),
        (18.16, 16.3), (19.6, 17.7), (20.5, 18.2), (21.54, 19.1), (22.4, 19.7), (24.98, 23.25), (25.0, 27.8),
        (26.56, 28.5), (28.68, 29.8), (30.1, 31.0), (30.98, 31.6), (31.46, 32.9), (32.8, 33.85), (32.82, 37.9),
        (34.36, 40.9), (34.38, 33.9), (36.02, 36.2), (38.2, 37.4), (38.22, 42.4), (39.64, 43.1), (42.48, 44.5),
        (43.2, 45.4), (44.32, 46.1), (45.6, 46.85), (45.62, 53.0), (46.48, 53.6), (47.16, 53.9), (48.28, 55.0),
        (48.3, 59.6), (49.7, 62.1), (50.96, 62.7), (52.58, 63.9), (53.38, 64.4), (55.58, 66.25), (55.6, 55.0),
        (57.12, 56.3), (62.6, 58.95), (62.62, 66.33), (65.22, 68.4), (66.2, 71.05), (66.22, 71.15), (80.0, 73.8)]
def tau_of(t):
    for (a, x), (b, y) in zip(TMAP[:-1], TMAP[1:]):
        if a <= t < b: return x + (y - x) * (t - a) / (b - a)
    return TMAP[-1][1]
def t_of(tau, lo=0., hi=None):
    hi = hi or T_END
    for n in range(int(lo * FPS), int(hi * FPS) + 1):
        if tau_of(n / FPS) >= tau: return n / FPS
    return hi


# ------------------------------------------------------------ planos (tempos da referência)
# câmera: (tau, zoom, x da âncora na tela [fração], y da âncora [fração]) — medidos quadro a quadro na referência
SHOTS = [
    dict(a=0, b=4.8, kind='k', mir=False, poses=[(0, 'up')], cam=[(0, 1, .396, .795), (0.3, 1.9, .30, .833), (0.6, 1.9, .33, .836),
         (0.9, 1.9, .36, .873), (1.2, 1.9, .37, .903), (1.5, 1.64, .40, .861), (1.8, 1.1, .39, .79), (3.0, 1.05, .38, .775),
         (3.4, 1.38, .28, .80), (4.8, 1.38, .28, .805)]),
    dict(a=4.8, b=8.9, kind='desk', cam=[(4.8, 1, .66, .775), (6.2, 1, .66, .775), (6.5, 1.05, .64, .775), (7.0, 1.18, .62, .75),
         (7.5, 1.27, .62, .73), (8.9, 1.27, .62, .73)]),
    dict(a=8.9, b=13.97, kind='stand', cam=[(8.9, 1, .5, .92), (10.6, 1, .5, .93), (10.9, 1.45, .47, 1.21), (12.2, 1.45, .47, 1.21),
         (12.5, 1.5, .48, 1.22), (12.85, 1.0, .5, .92), (13.97, 1.0, .5, .92)]),
    dict(a=13.97, b=19.43, kind='k', mir=False, poses=[(0, 'up')], cam=[(14.0, .67, .31, .772), (14.35, 2.7, .47, .64),
         (15.6, 2.7, .47, .646), (15.9, 2.3, .5, .69), (16.2, 2.0, .53, .737), (16.5, 1.83, .5, .756), (17.4, 1.83, .5, .767),
         (18.0, 1.83, .49, .767), (18.3, 2.2, -.6, .72), (18.6, 2.2, -.6, .677), (19.43, 2.2, -.62, .674)]),
    dict(a=19.43, b=20.6, kind='k', mir=False, poses=[(0, 'up'), (19.85, 'lean')], cam=[(19.45, 1.5, .17, .77), (19.8, 1.3, .24, .772), (20.6, 1.3, .24, .772)]),
    dict(a=20.6, b=23.3, kind='k', mir=True, poses=[(0, 'lean')], cam=[(20.6, 1.25, .62, .773), (23.3, 1.25, .62, .776)]),
    dict(a=27.8, b=42.37, kind='k', mir=True, poses=[(0, 'lean'), (32.0, 'tall'), (37.9, 'arch'), (40.9, 'tall')],
         cam=[(27.8, .95, .65, .783), (28.5, 1.0, .6, .78), (29.0, 1.07, .55, .775), (30.0, 1.19, .58, .77), (30.5, 1.19, .62, .768),
              (31.0, 1.15, .68, .769), (31.5, 1.15, .66, .772), (32.0, 1.15, .58, .775), (33.0, 1.1, .62, .78), (33.5, 1.07, .65, .78),
              (34.0, 1.07, .65, .778), (34.5, 1.12, .6, .775), (35.0, 1.33, .6, .772), (36.0, 1.33, .56, .769), (36.5, 1.17, .6, .772),
              (37.5, 1.17, .6, .777), (38.0, 1.31, .6, .776), (38.5, 1.38, .52, .777), (39.5, 1.38, .52, .773), (40.0, 1.6, .52, .773),
              (40.5, 1.6, .52, .77), (41.0, 1.4, .55, .77), (41.5, 1.1, .55, .774), (42.37, 1.1, .55, .777)]),
    dict(a=42.37, b=46.9, kind='k', mir=False, poses=[(0, 'up'), (44.9, 'hands'), (45.9, 'chest')],
         cam=[(42.4, 1.0, .3, .777), (43.0, 1.05, .3, .778), (43.5, 1.17, .28, .781), (44.0, 1.17, .25, .78), (44.5, 1.26, .2, .778),
              (45.0, 1.38, .2, .775), (45.5, 1.3, .22, .772), (46.9, 1.3, .22, .769)]),
    dict(a=53.0, b=59.0, kind='k', mir=False, poses=[(0, 'tall')], cam=[(53.0, 1.02, .3, .777), (53.5, 1.07, .32, .778), (54.0, 1.17, .28, .778),
         (54.5, 1.26, .3, .778), (55.5, 1.29, .3, .777), (56.0, 1.43, .3, .772), (59.0, 1.5, .3, .773)]),
    dict(a=59.0, b=66.3, kind='seat', cam=[(59.0, 1, .36, .656), (61.8, 1, .36, .656), (62.4, 1.08, .35, .667), (62.9, 1.5, .02, .68), (66.3, 1.5, .02, .684)]),
    dict(a=66.3, b=74.0, kind='k', mir=False, poses=[(0, 'cta')], cam=[(66.33, 2.0, .12, .852), (67.5, 1.8, .1, .84), (68.0, 1.6, .08, .834),
         (68.5, 1.45, .12, .832), (69.0, 1.25, .25, .823), (69.5, .95, .33, .813), (70.0, .8, .35, .804), (70.5, .73, .35, .8),
         (71.1, .68, .33, .78), (74.0, .68, .33, .78)]),
]
ANCH = {'k': (151, 1536), 'desk': (713, 1488), 'stand': (540, 1766), 'seat': (302, 1260)}


def offy(sy):
    """Sobe o quadro só o necessário para o chão ficar acima da faixa da legenda (planos fechados quase não sobem)."""
    return cl(sy * H - 1290, 0, OFF)


def shot_at(tau):
    for s in SHOTS:
        if s['a'] <= tau < s['b']: return s
    return SHOTS[-1]


def camk(sh, tau):
    c = sh['cam']; i = 0
    while i + 1 < len(c) and c[i + 1][0] <= tau: i += 1
    if i + 1 >= len(c) or tau <= c[0][0]: return c[min(i, len(c) - 1)][1:]
    a, b = c[i], c[i + 1]; u = eio((tau - a[0]) / (b[0] - a[0]))
    return tuple(x + (y - x) * u for x, y in zip(a[1:], b[1:]))


def world_to_screen(sh, tau, x, y):
    k, sx, sy = camk(sh, tau); AX, AY = ANCH[sh['kind']]
    return sx * W + (x - AX) * k, sy * H + (y - AY) * k - offy(sy)


# ------------------------------------------------------------ cenários (tons de azul, formas da referência)
def mat(x0, x1, y):
    return f'<rect x="{x0}" y="{y}" width="{x1-x0}" height="16" rx="8" fill="#4B4FD6" stroke="#0A1C54" stroke-width="3"/>'


def box_couch(rx, top, floor):
    h = floor - top
    return (f'<rect x="{rx-2600:.0f}" y="{top:.0f}" width="2600" height="{h-16:.0f}" rx="14" fill="#3557B8" stroke="#0A1C54" stroke-width="6"/>'
            f'<rect x="{rx-2600:.0f}" y="{top:.0f}" width="2600" height="{h*0.14:.0f}" rx="12" fill="#5578D2" stroke="#0A1C54" stroke-width="6"/>'
            f'<line x1="{rx-2600:.0f}" y1="{top+h*0.32:.0f}" x2="{rx-8:.0f}" y2="{top+h*0.32:.0f}" stroke="#2A4699" stroke-width="5"/>'
            f'<rect x="{rx-58:.0f}" y="{floor-18:.0f}" width="40" height="18" fill="#0A1C54"/>')


def cushion2(cx, top, w):
    return f'<rect x="{cx-w/2:.1f}" y="{top:.1f}" width="{w:.1f}" height="24" rx="12" fill="#1B2A66" stroke="#0A1C54" stroke-width="4"/><path d="M{cx-w/2+16:.1f},{top+7:.1f} L{cx+w/2-16:.1f},{top+7:.1f}" stroke="#3A4C96" stroke-width="5" stroke-linecap="round"/>'


def desk_set():
    dt, fl = 1066, 1488
    return (f'<line x1="-400" y1="{fl}" x2="1500" y2="{fl}" stroke="#346ACE" stroke-width="6"/>'
            f'<rect x="-40" y="{dt}" width="400" height="26" rx="8" fill="#5578D2" stroke="#0A1C54" stroke-width="6"/>'
            + ''.join(f'<rect x="{x}" y="{dt+20}" width="20" height="{fl-dt-20}" fill="#0A1C54"/>' for x in (40, 316)) +
            f'<rect x="210" y="{dt-12}" width="150" height="14" rx="5" fill="#C9D8F5" stroke="#0A1C54" stroke-width="3"/>'
            f'<rect x="214" y="{dt-226}" width="16" height="216" rx="7" fill="#C9D8F5" stroke="#0A1C54" stroke-width="3" transform="rotate(-10 222 {dt-10})"/>'
            f'<rect x="572" y="1261" width="300" height="24" rx="8" fill="#5578D2" stroke="#0A1C54" stroke-width="6"/>'
            + ''.join(f'<rect x="{x}" y="1282" width="18" height="{fl-1282}" fill="#0A1C54"/>' for x in (592, 836)) +
            f'<rect x="832" y="864" width="26" height="{fl-864}" rx="10" fill="#0A1C54"/>')


# ------------------------------------------------------------ montagem de um quadro
S_K = None
def kneel_scale():
    global S_K
    if S_K is None:
        p, K, FL = kpose(*KP['up'])
        top = fk(p)['head'][1] - 88
        S_K = 774 / (FL - top)
    return S_K


def scene2(t, n):
    tau = tau_of(t); sh = shot_at(tau); kind = sh['kind']
    k, sx, sy = camk(sh, tau); AX, AY = ANCH[kind]
    br = math.sin(t * 2 * math.pi * 0.28); bt = beat(t)
    w, ui, xtra = [], [], ''
    lab = None
    if kind == 'k':
        s = kneel_scale()
        tr, cf, ct, fn, ff = kblend(tau, sh['poses'])
        tr += 1.2 * br + 1.5 * bt; cf += 1.5 * br
        p, K, FL = kpose(tr, cf, ct, fn, ff)
        tx = AX - s * K[0]; ty = (AY - 20) - s * FL
        A = (K[0] + 160 * math.sin(math.radians(SH)), K[1] + 160 * math.cos(math.radians(SH)))
        bx, btop = tx + s * (A[0] + 30), ty + s * (A[1] + 17)
        wo = [mat(AX - 195, AX + 900, AY), box_couch(bx, btop, AY), cushion2(AX, AY - 22, 108 * s / 1.3)]
        # sobreposições anatômicas (seguem a pose)
        if sh['a'] == 0:
            xtra += xray(p, eob(cl((tau - 0.05) / 0.35), 1.0))
            ra = win(tau, 0.3, 1.45)
            if ra:
                g = fk(p); c = g['T'](-52, -96)
                xtra += f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{74*ra:.1f}" fill="#E8263A" opacity="{0.42*ra:.2f}" stroke="#E8263A" stroke-width="4"/>'
                xtra += mus_only(p, ra, ('psoas',), w=1.1)
        elif sh['a'] in (19.43, 20.6):
            xtra += mus_only(p, win(tau, 19.9, 23.3), ('psoas', 'reto'))
            xtra += mus_only(p, win(tau, 22.0, 23.3) * 0.9, ('psoas',), '#22AA64', '#0E5E35', 1.5)
        elif sh['a'] == 27.8:
            xtra += mus_only(p, win(tau, 29.9, 33.6), ('gluteo',), '#22AA64', '#0E5E35')
            xtra += mus_only(p, win(tau, 31.2, 33.6), ('abd',), '#22AA64', '#0E5E35')
            g = fk(p)
            xtra += arrow_curve(g['T'](-20, 10), 70, 200, 130, win(tau, 32.0, 33.3))
            xtra += mus_only(p, win(tau, 33.9, 41.2), ('psoas', 'reto'))
            ca_ = win(tau, 40.3, 41.2)
            if ca_: xtra += arrow_line(g['T'](-70, -150), g['T'](-70, -110), ca_) + arrow_line(g['T'](-70, -20), g['T'](-70, -60), ca_)
            xs = win(tau, 38.3, 41.4)
            if xs:
                hx_, hy_ = g['head']
                ui.append(('xicon', (hx_ + 95, hy_ - 40), xs))
        elif sh['a'] == 53.0:
            xtra += mus_only(p, win(tau, 55.3, 59.0), ('psoas', 'reto'), w=0.7)
        elif sh['a'] == 66.3:
            pass
        wo.append(tia_g(t, n, 'lado', p, s, tx, ty, xtra))
        body = ''.join(wo)
        if sh.get('mir'): body = f'<g transform="translate({AX},0) scale(-1,1) translate({-AX},0)">{body}</g>'
        w.append(body)
        # posição de itens de UI presos ao corpo
        def to_scr(P):
            X, Y = tx + s * P[0], ty + s * P[1]
            if sh.get('mir'): X = 2 * AX - X
            return world_to_screen(sh, tau, X, Y)
        for it in [u for u in ui if isinstance(u, tuple)]:
            ui.remove(it); X, Y = to_scr(it[1]); ui.append(icon_check(X, Y, it[2] * 0.9, ok=False))
    elif kind == 'desk':
        s, FLu = 1.37, 700
        tr = 12 + br + 1.5 * bt
        p = dict(tronco=tr, coxa_f=86, joelho_f=-72, coxa_t=84, joelho_t=-70, ombro_f=0, cotovelo_f=0, ombro_t=0, cotovelo_t=0)
        tx, ty = 713 - 200 * s, 1488 - FLu * s
        g = fk(p); typ = 6 * math.sin(t * 19) if tau < 6.4 else 0
        tgt = ((2 * 713 - 330 - tx) / s, (1046 + typ - ty) / s)
        p['ombro_f'], p['cotovelo_f'] = ik(g['Sn'], tgt)
        p['ombro_t'], p['cotovelo_t'] = ik(g['Sf'], (tgt[0] - 10, tgt[1] - 4 - typ / s))
        a = win(tau, 6.2, 8.95)
        xtra = xray(p, a, parts='hip') if a else ''
        w.append(desk_set()); w.append(f'<ellipse cx="713" cy="1494" rx="160" ry="12" fill="#0A1C54" opacity="0.22"/>')
        w.append(tia_g(t, n, 'lado', p, s, tx, ty, xtra, mirror=713))
    elif kind == 'stand':
        s = 1.66
        arch = eiob((tau - 9.3) / 1.2)
        p = dict(tronco=2 - 8 * arch + br, coxa_f=5 + 3 * arch, joelho_f=0, coxa_t=-3 + 3 * arch, joelho_t=0,
                 ombro_f=4 + 2 * br, cotovelo_f=14, ombro_t=-6, cotovelo_t=14)
        tx, ty = 540 - 200 * s, 1766 - 850 * s
        g = fk(p); T = g['T']
        pa = win(tau, 8.95, 14.0, 0.5)
        xtra = ''
        if pa:
            hp = T(-4, -30); xtra += f'<g opacity="{pa*0.95:.2f}" transform="translate({hp[0]:.1f},{hp[1]:.1f}) scale(1.55) translate({-hp[0]:.1f},{-hp[1]:.1f})">{pelvis_spine(g, spine=False)}</g>'
            la = win(tau, 9.4, 14.0)
            P1, P2 = T(40, -52), T(-52, -60)
            xtra += _ln((P1[0] + (P1[0] - P2[0]) * 0.3, P1[1] + (P1[1] - P2[1]) * 0.3), (P2[0] - (P1[0] - P2[0]) * 0.3, P2[1] - (P1[1] - P2[1]) * 0.3), 4, '#FFFFFF', la, dash=' stroke-dasharray="12 9"')
            xtra += arrow_curve(T(-6, -40), 78, 150, 215, win(tau, 9.4, 10.9))
            xtra += mus_only(p, win(tau, 9.4, 14.0), ('reto',), w=0.8)
            ar = win(tau, 10.4, 14.0)
            if ar:
                for k_, r_ in enumerate((60, 84)):
                    c = T(-40, -100)
                    xtra += f'<path d="M{c[0]-r_*0.5:.1f},{c[1]-r_*0.85:.1f} Q{c[0]-r_*1.05:.1f},{c[1]:.1f} {c[0]-r_*0.5:.1f},{c[1]+r_*0.85:.1f}" fill="none" stroke="#E8263A" stroke-width="6" stroke-linecap="round" opacity="{ar:.2f}"/>'
            gl = win(tau, 12.4, 14.0)
            if gl:
                c = T(-40, -100)
                xtra += f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{95*gl:.1f}" fill="#E8263A" opacity="{0.4*gl:.2f}"/>'
        w.append(f'<line x1="-400" y1="1766" x2="1500" y2="1766" stroke="#346ACE" stroke-width="6"/><ellipse cx="540" cy="1772" rx="150" ry="14" fill="#0A1C54" opacity="0.22"/>')
        w.append(tia_g(t, n, 'lado', p, s, tx, ty, xtra, mirror=540))
    else:  # seat
        s, FLu = 1.29, 565
        lift = 0.
        if t >= 50.96:
            ph = ((t - 50.96) / 1.1) % 1
            lift = eob(ph / 0.35, 1.0) if ph < 0.35 else (1 if ph < 0.6 else 1 - eio((ph - 0.6) / 0.4))
        tr = -17 + 1.2 * br
        p = dict(tronco=tr, coxa_f=88 + 13 * lift, joelho_f=0, coxa_t=118, joelho_t=0, ombro_f=0, cotovelo_f=0, ombro_t=0, cotovelo_t=0)
        p['joelho_t'] = plant(p, (196, 499), 118, FLu)
        g = fk(p); kf = (g['Kf'][0] - 8, g['Kf'][1] + 6)
        p['ombro_f'], p['cotovelo_f'] = ik(g['Sn'], kf); p['ombro_t'], p['cotovelo_t'] = ik(g['Sf'], (kf[0] + 6, kf[1] - 10))
        tx, ty = 302 - 200 * s, 1260 - FLu * s
        ga = win(tau, 59.9, 66.3)
        xtra = mus_only(p, ga, ('reto',), '#22AA64', '#0E5E35', 1.3)
        w.append(mat(-40, 950, 1260)); w.append(tia_g(t, n, 'lado', p, s, tx, ty, xtra))
        if t >= 50.96 or tau >= 59.0:
            A = g['A']; X, Y = tx + s * A[0], ty + s * A[1]
            aa = 0.6 + 0.4 * math.sin(t * 6)
            w.append(arrow_line((X + 50, Y - 10), (X + 50, Y - 120), aa * win(tau, 59.0, 66.3), '#22AA64', 9))
    # câmera aplicada ao mundo
    cam_t = f'translate({sx*W - AX*k:.1f},{sy*H - AY*k - offy(sy):.1f}) scale({k:.4f})'
    world = f'<g transform="{cam_t}">{"".join(w)}</g>'
    ui = [u for u in ui if isinstance(u, str)]
    ui += ui2(t, tau, sh)
    return world, ''.join(ui)


LABELS = [  # (tau0, tau1, texto, cor) — mesmas posições/tempos dos rótulos da referência
    (5.0, 6.9, 'Sentada o dia todo', '#E8263A'), (7.3, 8.9, 'Flexores encurtam', '#E8263A'), (9.0, 10.4, 'Pelve inclina', '#E8263A'),
    (10.5, 12.4, 'Lombar arqueia', '#E8263A'), (12.45, 13.95, 'Tensão na lombar', '#E8263A'), (14.0, 15.75, 'Almofada perto do sofá', '#2A69DF'),
    (15.8, 18.1, 'Canela contra o sofá', '#2A69DF'), (18.2, 19.4, 'Outro pé à frente', '#2A69DF'), (19.7, 23.3, '20 segundos cada lado', '#2A69DF'),
    (28.9, 29.85, '30 segundos cada lado', '#2A69DF'), (29.9, 31.0, 'Contraia os glúteos', '#22AA64'), (31.05, 32.85, 'Ative o abdômen', '#22AA64'),
    (32.9, 33.9, 'Tronco ereto', '#22AA64'), (35.9, 37.4, 'Frente do quadril e coxa', '#E8263A'), (37.9, 40.95, 'Não arqueie a lombar', '#E8263A'),
    (43.3, 44.45, '45 segundos cada lado', '#2A69DF'), (44.5, 45.95, 'Mãos no joelho da frente', '#2A69DF'), (46.0, 46.9, 'Peito erguido', '#2A69DF'),
    (53.9, 55.0, '+ Fortalecimento', '#2A69DF'), (55.0, 56.6, 'Alongar ajuda', '#22AA64'), (56.6, 59.0, 'Fortalecer é importante', '#E8263A'),
    (59.6, 62.6, 'Fortaleça os flexores', '#22AA64'), (62.7, 64.3, 'Levante alguns centímetros', '#22AA64'), (64.35, 66.3, '10 a 15 vezes por lado', '#2A69DF'),
    (67.4, 69.3, 'Mais um vídeo da Tia', '#5A6478'), (69.35, 71.1, 'Um exercício por dia', '#22AA64')]


def ui2(t, tau, sh):
    u = []
    for a, b, txt, c in LABELS:
        if a <= tau <= b:
            u.append(pill(540, 1560, txt.upper(), c, sc=popk(tau, a, 0.22), op=fade(tau, b - 0.18, 0.18)))
    # calendário e semana
    def cal(day, a, b, x=930, y=380, flip=None):
        if not (a <= tau <= b): return ''
        sc = popk(tau, a, 0.3) * fade(tau, b - 0.25, 0.25)
        return (f'<g opacity="{fade(tau, b-0.25, 0.25):.2f}" transform="translate({x},{y}) scale({max(0.01,sc):.3f}) rotate({4*math.sin(t*1.3):.1f})">'
                f'<rect x="-82" y="-80" width="164" height="168" rx="20" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/>'
                f'<path d="M-82,-38 L-82,-60 Q-82,-80 -62,-80 L62,-80 Q82,-80 82,-60 L82,-38 Z" fill="#E8263A" stroke="#0A1C54" stroke-width="6"/>'
                f'<text x="0" y="-48" font-family="Inter" font-weight="700" font-size="30" fill="#FFF" text-anchor="middle">DIA</text>'
                f'<circle cx="-44" cy="-84" r="9" fill="#0A1C54"/><circle cx="44" cy="-84" r="9" fill="#0A1C54"/>'
                f'<text x="0" y="64" font-family="Inter" font-weight="700" font-size="96" fill="#0A1C54" text-anchor="middle">{day}</text></g>')
    if 2.4 <= tau < 4.4 and sh['a'] == 0:
        u.append(cal(max(1, min(30, int(1 + (tau - 2.4) / 1.1 * 29))), 2.4, 4.4))
    u.append(cal(1, 4.4, 6.9) if (sh['a'] in (0, 4.8)) else '')
    for a, b, d, wk in ((27.8, 30.6, 8, 2), (42.4, 45.0, 15, 3), (53.0, 55.4, 22, 4)):
        if a <= tau <= b: u.append(cal(d, a, b))
    for a, b, wk in ((4.4, 6.9, 1), (27.8, 30.6, 2), (42.4, 45.0, 3), (53.0, 55.4, 4)):
        if a <= tau <= b and (wk != 1 or sh['a'] in (0, 4.8)):
            u.append(pill(165, 330, f'SEMANA {wk}', '#F07918', sc=popk(tau, a, 0.25), op=fade(tau, b - 0.25, 0.25), size=38, font=ImageFont.truetype(FONT, 38), h=72))
    # cronômetros (contando como na referência)
    for a, b, secs, x, y in ((19.7, 23.3, 20, 540, 400), (28.9, 31.0, 30, 905, 640), (43.4, 46.0, 45, 160, 560)):
        if a <= tau <= b:
            v = int(cl((tau - a) / (b - a - 0.3)) * secs); uu = v / secs
            ex, ey = 70 * math.sin(uu * 2 * math.pi), -70 * math.cos(uu * 2 * math.pi)
            arc = f'<path d="M0,-70 A70,70 0 {1 if uu > .5 else 0} 1 {ex:.1f},{ey:.1f}" fill="none" stroke="#FFC83B" stroke-width="14" stroke-linecap="round"/>' if uu > 0.01 else ''
            sc = popk(tau, a, 0.25); op = fade(tau, b - 0.2)
            u.append(f'<g opacity="{op:.2f}" transform="translate({x},{y}) scale({sc:.3f})"><circle r="88" fill="#0A1C54" stroke="#FFF" stroke-width="6"/>'
                     f'<circle r="70" fill="none" stroke="#2A69DF" stroke-width="14"/>{arc}'
                     f'<text x="0" y="20" font-family="Inter" font-weight="700" font-size="56" fill="#FFF" text-anchor="middle">{v}s</text></g>')
    # títulos fixos (estilo)
    ttl = {0: 'Alongamento do sofá', 4.8: 'Flexores do quadril', 8.9: 'Flexores do quadril', 59.0: 'Elevação de perna'}.get(sh['a'], 'Alongamento do sofá')
    if t < 62.62: u.append(title(ttl, t, 0.1))
    # CTA
    if t >= 62.62:
        u.append(pill(540, 196, 'SIGA A TIA NASTÁCIA', '#FFC83B', tc='#0A1C54', border='#FFFFFF', size=46, font=ImageFont.truetype(FONT, 46), h=92, sc=popk(t, 62.66)))
    if tau >= 71.1 and t >= 66.0:
        a = eio((t - 66.2) / 0.35)
        on = t >= 66.75
        cardy = 660 + 60 * (1 - eob((t - 66.2) / 0.4, 1.2))
        av = tn.cabeca_frente_nova(0, 0, 'feliz', None)
        u.append(f'<rect width="{W}" height="{H}" fill="#0A1C54" opacity="{0.5*a:.2f}"/>')
        u.append(f'<g opacity="{a:.2f}" transform="translate(540,{cardy:.1f})">'
                 f'<rect x="-430" y="-130" width="860" height="260" rx="34" fill="#FFFFFF" stroke="#0A1C54" stroke-width="4"/>'
                 f'<circle cx="-330" cy="0" r="78" fill="#2A69DF"/><g transform="translate(-330,14) scale(0.72)">{av}</g>'
                 f'<text x="-220" y="-22" font-family="Inter" font-weight="700" font-size="46" fill="#0B0B13">Tia Nastácia</text>'
                 f'<text x="-220" y="30" font-family="Inter" font-weight="500" font-size="32" fill="#5A6478">1 exercício por dia · sem academia</text>'
                 + pill(-100 + 0, 84, 'SEGUINDO ✓'.replace(' ✓', '') if on else 'SEGUIR', '#22AA64' if on else '#2A69DF', size=34, h=62,
                        sc=1 - 0.1 * math.exp(-(t - 66.75) * 12) if on else 1) + '</g>')
        if on:
            hp = popk(t, 66.8, 0.3)
            u.append(f'<g transform="translate(820,{cardy-60:.0f}) scale({hp:.2f})"><path d="M0,14 C-30,-8 -22,-34 0,-18 C22,-34 30,-8 0,14 Z" fill="#E8263A"/></g>')
        cu = eio((t - 66.25) / 0.45)
        if t < 67.6:
            hx2, hy2 = 900 - 450 * cu, 1100 - 300 * cu + (12 if 66.68 < t < 66.82 else 0)
            u.append(f'<g transform="translate({hx2:.0f},{hy2:.0f}) rotate(-20) scale(1.4)"><path d="M0,0 L0,-30 Q0,-40 9,-40 Q18,-40 18,-30 L18,-6 L34,-4 Q46,-2 44,12 L40,40 L4,40 Z" fill="#FFF" stroke="#0A1C54" stroke-width="5" stroke-linejoin="round"/></g>')
    return u


CUTS2 = [7.66, 11.85, 13.93, 25.0, 32.81, 34.37, 38.21, 45.61, 48.29, 55.59, 62.61]


def frame(n):
    t = n / FPS
    world, ui = scene2(t, n)
    flash = max([0] + [1 - (t - c) / 0.1 for c in CUTS2 if 0 <= t - c < 0.1])
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}'
           f'<rect width="{W}" height="{H}" fill="url(#bg)"/>'
           f'<rect x="0" y="883" width="{W}" height="{H-883}" fill="#0A1C54" opacity="0.12"/><line x1="0" y1="883" x2="{W}" y2="883" stroke="#346ACE" stroke-width="4"/>'
           f'{world}{ui}{subtitle(t)}'
           + (f'<rect width="{W}" height="{H}" fill="#FFFFFF" opacity="{0.18*flash:.2f}"/>' if flash > 0 else '') + '</svg>')
    return subprocess.run(['rsvg-convert', '-f', 'png'], input=svg.encode(), capture_output=True, check=True).stdout


# ------------------------------------------------------------ som: música (síntese) + efeitos
def synth_audio():
    N = int(T_END * SR); tt = np.arange(N) / SR
    rng = np.random.default_rng(7)
    def env(n, a=0.005, d=0.3):
        x = np.arange(n) / SR; return np.minimum(1, x / a) * np.exp(-x / d)
    def put(buf, t0, sig, g=1.0):
        i = int(t0 * SR)
        if i >= len(buf): return
        j = min(len(buf), i + len(sig)); buf[i:j] += sig[:j - i] * g
    def nf(f): return 440 * 2 ** ((f - 69) / 12)
    # música lo-fi em Ré menor, 92 BPM, 1 acorde por compasso (como a ref. 3)
    mus = np.zeros(N); bpm = 92; beat_s = 60 / bpm; bar = 4 * beat_s
    prog = [(43, [55, 58, 62, 65]), (46, [57, 58, 62, 65]), (45, [57, 61, 64, 67]), (50, [57, 60, 62, 65])]   # Gm7 Bbmaj7 A7 Dm9
    nb = int(T_END / bar) + 1
    for b in range(nb):
        t0 = b * bar; root, ch = prog[b % 4]
        L = int(bar * SR); x = np.arange(L) / SR
        for m_ in ch:                                  # e-piano macio com tremolo
            f = nf(m_)
            sig = (np.sin(2 * np.pi * f * x) + 0.25 * np.sin(4 * np.pi * f * x) * np.exp(-x / 0.4)) * np.exp(-x / 1.6) * (1 + 0.15 * np.sin(2 * np.pi * 4.5 * x))
            put(mus, t0, sig * np.minimum(1, x / 0.02), 0.11)
        for k, (st, d) in enumerate(((0, 1.6), (2.5 * beat_s, 0.9))):   # baixo grave com decaimento longo
            f = nf(root - 12 + 12); n_ = int(1.8 * SR); xx = np.arange(n_) / SR
            put(mus, t0 + st, np.sin(2 * np.pi * f * xx) * env(n_, 0.01, d) + 0.3 * np.sin(4 * np.pi * f * xx) * env(n_, 0.01, d / 2), 0.55)
        for k in range(8):                              # arpejo marimba em colcheias
            if k in (3, 7): continue
            f = nf(ch[[0, 2, 1, 3, 2, 3, 1, 0][k]] + 12); n_ = int(0.5 * SR); xx = np.arange(n_) / SR
            put(mus, t0 + k * beat_s / 2, (np.sin(2 * np.pi * f * xx) + 0.3 * np.sin(2 * np.pi * 4 * f * xx) * np.exp(-xx / 0.03)) * env(n_, 0.002, 0.18), 0.09)
        for k in range(4):                              # kick suave + shaker
            n_ = int(0.35 * SR); xx = np.arange(n_) / SR
            if k in (0, 2): put(mus, t0 + k * beat_s, np.sin(2 * np.pi * (50 + 70 * np.exp(-xx / 0.03)) * xx) * env(n_, 0.002, 0.12), 0.5)
            if k in (1, 3):
                sn = rng.standard_normal(int(0.2 * SR)); put(mus, t0 + k * beat_s, np.diff(sn, prepend=0) * env(len(sn), 0.002, 0.06), 0.06)
            sh_ = rng.standard_normal(int(0.08 * SR)); put(mus, t0 + (k + 0.5) * beat_s, np.diff(sh_, prepend=0) * env(len(sh_), 0.001, 0.02), 0.03)
    # efeitos
    def noise(d): return rng.standard_normal(int(d * SR))
    def sweep(f0, f1, d, dec=0.2):
        x = np.arange(int(d * SR)) / SR; f = f0 * (f1 / f0) ** (x / d); return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(x), 0.003, dec)
    def bp(sig, lo_, hi_):
        F = np.fft.rfft(sig); fq_ = np.fft.rfftfreq(len(sig), 1 / SR); F[(fq_ < lo_) | (fq_ > hi_)] = 0; return np.fft.irfft(F, len(sig))
    def whoosh(d=0.35):
        x = np.arange(int(d * SR)) / SR; s = bp(noise(d), 500, 5000) * np.sin(np.pi * x / d) ** 2; return s / (np.abs(s).max() + 1e-9)
    def ding(f=1568, d=0.9): x = np.arange(int(d * SR)) / SR; return (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(2 * np.pi * 2.76 * f * x) * np.exp(-x / 0.1)) * env(len(x), 0.002, 0.35)
    def pop(): return sweep(900, 300, 0.08, 0.03)
    def boom(): return sweep(110, 38, 0.9, 0.35) + 0.4 * bp(noise(0.9), 40, 300) * env(int(0.9 * SR), 0.002, 0.15)
    def thud(): return sweep(160, 50, 0.3, 0.09) + 0.3 * bp(noise(0.3), 80, 800) * env(int(0.3 * SR), 0.001, 0.04)
    def tick(): return bp(noise(0.03), 2500, 7000) * env(int(0.03 * SR), 0.0005, 0.006)
    def crack(): return bp(noise(0.25), 800, 6000) * env(int(0.25 * SR), 0.0005, 0.03) * (rng.random(int(0.25 * SR)) > 0.6)
    def squeak(up=True): return sweep(700, 1400, 0.18, 0.12) if up else sweep(1300, 500, 0.3, 0.2)
    def buzzer(): x = np.arange(int(0.35 * SR)) / SR; return np.sign(np.sin(2 * np.pi * 140 * x)) * 0.5 * env(len(x), 0.005, 0.25)
    def shimmer():
        s = np.zeros(int(1.0 * SR))
        for k, f in enumerate((2093, 2637, 3136, 4186)): put(s, k * 0.06, ding(f, 0.9) * 0.5, 1)
        return s
    def flip(): return bp(noise(0.18), 1200, 8000) * env(int(0.18 * SR), 0.01, 0.05)
    def scratch():
        x = np.arange(int(0.45 * SR)) / SR; f = 300 + 900 * np.abs(np.sin(2 * np.pi * 3.3 * x))
        return (bp(noise(0.45), 400, 4000) * 0.6 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5) * env(len(x), 0.005, 0.25)
    def whistle(): return sweep(2400, 700, 0.36, 1.0) * 0.6
    def fanfare():
        s = np.zeros(int(1.4 * SR))
        for k, m_ in enumerate((62, 66, 69, 74)):
            x = np.arange(int(0.6 * SR)) / SR; f = nf(m_)
            put(s, k * 0.11, (np.sign(np.sin(2 * np.pi * f * x)) * 0.25 + np.sin(2 * np.pi * f * x)) * env(len(x), 0.01, 0.35 if k < 3 else 0.7), 1)
        return s + 0.5 * bp(noise(1.4), 3000, 9000) * env(int(1.4 * SR), 0.001, 0.08)
    def boing(): x = np.arange(int(0.45 * SR)) / SR; return np.sin(2 * np.pi * np.cumsum(220 + 120 * np.sin(2 * np.pi * 14 * x) * np.exp(-x / 0.15)) / SR) * env(len(x), 0.003, 0.2)
    def riser(d=0.6): return sweep(300, 1800, d, 10) * np.linspace(0, 1, int(d * SR)) ** 2
    fx = np.zeros(N)
    E = [(0.0, boom(), 1.0), (0.02, whoosh(0.6), 0.5), (1.22, crack(), 0.8), (5.08, pop(), .7), (5.18, pop(), .7), (5.28, pop(), .7),
         (5.3, ding(2093), .5), (6.5, flip(), .7), (6.55, pop(), .6), (7.64, whoosh(), .6), (0.36, whoosh(0.3), .5), (7.88, pop(), .5), (8.96, ding(2637, .5), .4),
         (9.68, whoosh(), .6), (9.9, pop(), .5), (10.46, squeak(False), .55), (11.82, whoosh(), .6), (12.54, crack(), .9), (12.54, thud(), .7),
         (13.92, whoosh(), .6), (14.54, whistle(), .3), (14.89, thud(), .8), (15.58, boing(), .5), (16.9, thud(), .7), (16.88, pop(), .5),
         (17.4, ding(), .45), (18.3, pop(), .5), (19.7, thud(), .5), (20.72, pop(), .5), (21.15, thud(), .6), (23.04, ding(2093), .45),
         (24.04, whoosh(0.45), .7), (25.0, whoosh(), .6), (25.04, flip(), .7), (27.14, ding(2093), .45), (28.68, squeak(), .5), (29.05, squeak(), .5),
         (30.1, pop(), .5), (31.46, shimmer(), .3), (32.95, buzzer(), .45), (33.9, ding(), .45), (32.8, whoosh(), .6), (33.6, buzzer(), .4), (34.36, whoosh(), .6), (35.32, pop(), .5),
         (36.02, pop(), .5), (37.14, pop(), .5), (38.2, whoosh(), .6), (38.24, flip(), .7), (40.12, ding(2093), .45), (42.84, pop(), .5),
         (44.32, shimmer(), .35), (45.6, whoosh(), .6), (45.64, flip(), .7), (46.0, riser(0.48), .3), (46.48, scratch(), .6), (46.8, whistle(), .4),
         (47.16, boom(), .7), (47.16, thud(), .9), (48.3, whoosh(), .6), (49.7, whoosh(0.4), .4), (53.38, ding(2093), .45), (53.94, ding(2637), .45),
         (55.6, whoosh(), .6), (55.68, thud(), .7), (55.9, ding(), .45), (56.94, pop(), .5), (57.84, ding(2349), .45), (59.34, pop(), .5),
         (61.2, shimmer(), .35), (62.6, whoosh(), .6), (62.66, pop(), .5), (64.98, fanfare(), .45), (64.98, pop(), .6), (66.22, pop(), .5),
         (66.72, tick(), 1.0), (66.74, ding(2637), .45), (66.72, pop(), .6)]
    E += [(4.56 + k * 0.025, tick(), 0.6) for k in range(29)]
    E += [(7.72 + k * 0.25, tick(), 0.7) for k in range(8)]
    E += [(22.4 + k * 0.5, tick(), 0.6) for k in range(5)] + [(26.56 + k * 0.5, tick(), 0.6) for k in range(4)] + [(40.12 + k * 0.5, tick(), 0.6) for k in range(4)]
    c0 = 50.96
    for r in range(4): E.append((c0 + r * 1.1 + 0.36, tick(), 1.0)); E.append((c0 + r * 1.1 + 0.36, pop(), 0.35))
    for t0, sig, g in E: put(fx, t0, sig / (np.abs(sig).max() + 1e-9), g)
    # voz
    vw = f'{TMP}/voz48.f32'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VOZ, '-ac', '1', '-ar', str(SR), '-f', 'f32le', vw], check=True)
    voz = np.zeros(N); v = np.fromfile(vw, np.float32); voz[:min(N, len(v))] = v[:N]
    def rms(x): return np.sqrt(np.mean(x ** 2) + 1e-12)
    act = np.abs(voz) > 0.02
    vr = rms(voz[np.convolve(act, np.ones(2400), 'same') > 0])
    mus *= vr / rms(mus) * 10 ** (-14 / 20)                      # música 14 dB abaixo da voz
    fx *= (vr * 10 ** (-12 / 20)) / (rms(fx[np.abs(fx) > 1e-3]) + 1e-9)
    fade_ = np.ones(N); k = int(0.5 * SR); fade_[-k:] = np.linspace(1, 0, k); fade_[:int(0.01 * SR)] = np.linspace(0, 1, int(0.01 * SR))
    # estéreo: voz no centro, música larga, efeitos com leve pan
    d = int(0.012 * SR); musR = np.concatenate([np.zeros(d), mus[:-d]])
    L_ = voz + mus * fade_ + fx * 0.95; R_ = voz + musR * fade_ + fx * 0.95
    st = np.stack([L_, R_], 1); st /= np.abs(st).max() * 1.05
    wav = f'{TMP}/mix.wav'
    import wave
    with wave.open(wav, 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((st * 32767).astype(np.int16).tobytes())
    return wav


if __name__ == '__main__':
    if len(sys.argv) > 3:                       # prévia: quadros soltos
        for tx in sys.argv[3].split(','):
            open(f'{TMP}/prev_{tx}.png', 'wb').write(frame(int(float(tx) * FPS)))
        sys.exit()
    wav = synth_audio()
    m = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,alimiter=limit=0.89:level=false,afade=t=out:st={T_END-0.2:.2f}:d=0.2")
    frames = range(NF)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-i', '-', '-i', wav,
                           '-af', ln, '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', str(FPS),
                           '-c:a', 'aac', '-ar', '48000', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for i, png in enumerate(pool.imap(frame, frames, chunksize=8)):
            ff.stdin.write(png)
            if i % 150 == 0: print(f'quadro {i}/{NF}', flush=True)
    ff.stdin.close(); ff.wait()
    print('ok', OUT)
