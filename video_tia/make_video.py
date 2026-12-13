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
def cam(t):
    """(zoom, foco_x, foco_y, tremor) com cortes por cena."""
    def zin(t0, t1, z, fx, fy, d=0.32):
        if t0 <= t < t1:
            u = eob((t - t0) / d, 1.2); return 1 + (z - 1) * u, 540 + (fx - 540) * u, 960 + (fy - 960) * u
    shake = 0
    for ts, amp in ((0.0, 26), (1.22, 10), (12.54, 22), (47.16, 30), (55.68, 12), (64.98, 14)):
        if 0 <= t - ts < 0.45: shake = amp * math.exp(-(t - ts) * 9)
    if t < 1.1:
        u = eio(t / 1.1); z = 1.45 - 0.45 * u; return z, 420 + 120 * u, 980 - 20 * u, shake
    for a in (zin(9.72, 11.85, 1.75, 440, 1000), zin(34.4, 38.2, 1.4, 520, 1010), zin(51.0, 55.6, 1.15, 600, 1150)):
        if a: return (*a, shake)
    base = [0, 6.45, 11.85, 13.95, 25.0, 38.2, 45.6, 48.3, 55.6, 62.6]
    t0 = max(b for b in base if b <= t)
    z = 1.0 + 0.035 * eio((t - t0) / 6)            # dolly lento (nada parado)
    return z, 540, 1000, shake


# ------------------------------------------------------------ cenas
def scene(t, n):
    """Retorna (mundo, ui)."""
    w, ui = [], []
    br = math.sin(t * 2 * math.pi * 0.28)            # respiração
    bt, wb = beat(t), wbeat(t)

    # ---------- A · gancho: alongamento do sofá, lombar em brasa
    if t < 6.45:
        hx, s = 470, 1.6
        p = dict(KNEEL); p['tronco'] += 1.5 * br + 2 * bt; p['coxa_f'] += 2.5 * br; p['h'] += 3 * br
        p['ombro_f'] += 4 * wb; p['cotovelo_f'] += 6 * wb
        w.append(couch(hx - 100 * s)); w.append(cushion(hx - 24 * s, FY))
        w.append(tia(t, n, 'lado', p, hx, s))
        lx, ly = body_pt(p, hx, s, 'lombar')
        w.append(glow(lx, ly, 120, 'gR', t, 0.0))
        ui.append(title('Alongamento do sofá', t, 0.15))
        if t >= 4.56:
            day = min(30, 1 + int((t - 4.56) / 0.025)) if t < 5.3 else 30
            ui.append(calendar(t, day, None))
        for k, (qx, qy) in enumerate(((330, 470), (540, 400), (760, 470))):
            sc = popk(t, 5.08 + k * 0.1)
            if sc: ui.append(pill(qx, qy + 8 * math.sin(t * 6 + k), '?', ['#22AA64', '#F07918', '#7FB2FF'][k], size=60, font=ImageFont.truetype(FONT, 60), h=96, padx=30, sc=sc))
        ui.append(label(t, 1.22, 6.2, 'Lombar tensa', '#E8263A', (300, 1560), cam_pt(t, lx, ly)))

    # ---------- B · sentada o dia todo -> flexores encurtam
    elif t < 11.85:
        hx, s = 360, 1.4
        typ = math.sin(t * 22) * (1 if 6.6 < t < 9.6 else 0.2)
        p = P(tronco=-4 + br, coxa_f=85, joelho_f=-85, coxa_t=80, joelho_t=-82, ombro_f=48 + 3 * typ, cotovelo_f=72 - 4 * typ,
              ombro_t=40 - 3 * typ, cotovelo_t=62 + 4 * typ, h=194 + 2 * br)
        w.append(chair_desk(hx, s)); w.append(tia(t, n, 'lado', p, hx, s))
        w.append(web(hx - 230, FY - 300, popk(t, 8.96, 0.35)))
        ui.append(clock(860, 640, t, 7.72, 9.6))
        ui.append(label(t, 7.88, 9.6, 'Sentada o dia todo', '#E8263A', (540, 1560), cam_pt(t, hx, FY - 150)))
        if t >= 9.72:
            qx, qy = body_pt(p, hx, s, 'quadril'); mx, my = body_pt(p, hx, s, 'coxa_mid')
            sq = 1 - 0.3 * eiob((t - 10.46) / 0.5)
            w.append(muscle((qx - 30, qy - 60), (mx, my), 30, t, 9.9, squash=sq))
            ui.append(label(t, 10.46, None, 'Flexores encurtam', '#E8263A', (540, 1560), cam_pt(t, (qx + mx) / 2 - 10, (qy + my) / 2 - 20)))
        ui.append(title('Flexores do quadril', t, 6.5)); ui.append(week(t, 1, 6.5)); ui.append(calendar(t, 1, 6.62))

    # ---------- C · tensão na lombar (pelve inclinada)
    elif t < 13.95:
        hx, s = 540, 1.4
        arch = eiob((t - 12.3) / 0.4)
        p = P(tronco=2 - 10 * arch + br, coxa_f=6, coxa_t=-4, ombro_f=4, cotovelo_f=30, ombro_t=-10, cotovelo_t=30)
        w.append(tia(t, n, 'lado', p, hx, s))
        lx, ly = body_pt(p, hx, s, 'lombar')
        w.append(glow(lx, ly, 110, 'gR', t, 12.54))
        ui.append(label(t, 12.54, None, 'Tensão na lombar', '#E8263A', (720, 1560), cam_pt(t, lx, ly)))
        ui.append(title('Flexores do quadril', t, -1)); ui.append(week(t, 1, -1)); ui.append(calendar(t, 1, -9))

    # ---------- D · montagem do alongamento + segurar 20 s (troca de lado)
    elif t < 25.0:
        hx, s = 470, 1.6
        stand = P(tronco=4, coxa_f=8, coxa_t=-6, ombro_f=20, cotovelo_f=40)
        both = P(tronco=2, coxa_f=-10, joelho_f=-80, coxa_t=-6, joelho_t=-84, ombro_f=8, cotovelo_f=20, ombro_t=-6, cotovelo_t=20, h=196)
        shin = dict(both, joelho_f=-150, coxa_f=-12)
        lift = dict(shin, coxa_t=62, joelho_t=-112, h=200, ombro_f=30, cotovelo_f=40)
        p = track(t, [(0, stand), (16.44, both, 0.55), (19.3, shin, 0.5), (20.5, lift, 0.35), (20.9, KNEEL, 0.35)])
        if t > 21.3: p['tronco'] += 1.5 * br; p['coxa_f'] += 2 * br; p['h'] += 3 * br
        p['ombro_f'] += 5 * wb
        flip = 1.0
        if t >= 24.04:
            u = eiob((t - 24.04) / 0.45); flip = math.cos(u * math.pi)
        wo = [couch(hx - 100 * s)]
        cy = -400 + (FY + 400) * eio((t - 14.54) / 0.35) if t < 14.89 else FY
        if t >= 14.54:
            bounce = 1 + 0.25 * spring(t - 14.89) if t >= 14.89 else 1
            wo.append(cushion(hx - 24 * s, cy, bounce))
        wo.append(tia(t, n, 'lado', p, hx, s))
        w.append(f'<g transform="translate(540,0) scale({flip:.3f},1) translate(-540,0)">{"".join(wo)}</g>')
        kx, ky = body_pt(p, hx, s, 'joelho', 1)
        ui.append(label(t, 14.54, 16.3, 'Almofada perto do sofá', '#2A69DF', (540, 1560), cam_pt(t, hx - 24 * s, FY - 30)))
        ui.append(label(t, 16.88, 18.1, 'Joelho no chão', '#22AA64', (540, 1560), cam_pt(t, hx - 30 * s, FY - 20)))
        ui.append(label(t, 18.3, 20.4, 'Canela no sofá', '#22AA64', (540, 1560), cam_pt(t, hx - 85 * s, FY - 130 * s)))
        ui.append(label(t, 20.72, 22.3, 'Pé à frente', '#22AA64', (540, 1560), cam_pt(t, hx + 150 * s, FY - 20)))
        ui.append(icon_check(840, 900, popk(t, 17.4) * fade(t, 18.1)))
        ui.append(timer(t, 22.4, 24.9, 20))
        ui.append(label(t, 23.04, 24.9, '20 s cada lado', '#2A69DF', (540, 1560), (540, 1500)))
        ui.append(title('Alongamento do sofá', t, 13.98))
        ui.append(calendar(t, 1, -9)); ui.append(week(t, 1, -1))
    # ---------- E · semana 2
    elif t < 38.2:
        hx, s = 470, 1.6
        good = dict(KNEEL, ombro_f=8, cotovelo_f=30, ombro_t=-4, cotovelo_t=30)
        p = track(t, [(0, good), (31.46, dict(good, tronco=0)), (32.84, dict(good, tronco=-15, h=190), 0.4),
                      (33.75, dict(good, tronco=0), 0.4)])
        p['tronco'] += 1.2 * br; p['coxa_f'] += 2.5 * br; p['h'] += 3 * br; p['ombro_f'] += 4 * wb
        if 28.68 < t < 29.9: p['h'] += 4 * abs(math.sin((t - 28.68) * 8))          # aperta o glúteo
        w.append(couch(hx - 100 * s)); w.append(cushion(hx - 24 * s, FY))
        w.append(tia(t, n, 'lado', p, hx, s))
        gx, gy = body_pt(p, hx, s, 'gluteo'); bx, by = body_pt(p, hx, s, 'barriga'); lx, ly = body_pt(p, hx, s, 'lombar')
        w.append(glow(gx, gy, 95, 'gG', t, 28.68, 31.3, False)); w.append(glow(bx, by, 85, 'gG', t, 30.1, 31.3, False))
        if 31.46 <= t < 34.3:
            cx_, cy_ = body_pt(p, hx, s, 'costas'); a = popk(t, 31.46) * fade(t, 34.1)
            w.append(f'<line x1="{lx:.0f}" y1="{ly+60:.0f}" x2="{cx_:.0f}" y2="{cy_-110:.0f}" stroke="#22AA64" stroke-width="8" stroke-dasharray="18 14" opacity="{a:.2f}"/>')
        if 32.84 <= t < 33.75: w.append(glow(lx, ly, 90, 'gR', t, 32.84, 33.6))
        ui.append(icon_check(250, 760, popk(t, 32.95) * fade(t, 33.7), ok=False))
        ui.append(icon_check(250, 760, popk(t, 33.9) * fade(t, 34.4)))
        ui.append(label(t, 28.68, 30.0, 'Contraia os glúteos', '#22AA64', (540, 1560), cam_pt(t, gx, gy)))
        ui.append(label(t, 30.1, 31.4, 'Ative o abdômen', '#22AA64', (540, 1560), cam_pt(t, bx, by)))
        ui.append(label(t, 31.46, 32.8, 'Tronco ereto', '#22AA64', (540, 1560), cam_pt(t, *body_pt(p, hx, s, 'peito'))))
        ui.append(label(t, 32.84, 33.8, 'Não arqueie', '#E8263A', (540, 1560), cam_pt(t, lx, ly)))
        if t >= 34.4:
            qx, qy = body_pt(p, hx, s, 'quadril'); kx, ky = body_pt(p, hx, s, 'joelho', 1)
            sq = 1 + 0.04 * math.sin(t * 5)
            w.append(muscle((qx - 20, qy - 50), (kx + 10, ky - 10), 34, t, 35.32, squash=sq))
            ui.append(label(t, 36.02, None, 'Frente do quadril', '#E8263A', (300, 1560), cam_pt(t, qx, qy - 20)))
            ui.append(label(t, 37.14, None, 'Coxa', '#E8263A', (800, 1560), cam_pt(t, (qx + kx) / 2, (qy + ky) / 2)))
        ui.append(timer(t, 26.56, 28.6, 30))
        ui.append(title('Alongamento do sofá', t, -1)); ui.append(week(t, 2, 25.04)); ui.append(calendar(t, 8, 25.04))
    # ---------- F · semana 3
    elif t < 45.6:
        hx, s = 470, 1.6
        base = dict(KNEEL, ombro_f=8, cotovelo_f=30, ombro_t=-4, cotovelo_t=30)
        hands = dict(KNEEL)
        p = track(t, [(0, base), (42.48, hands, 0.5), (44.32, dict(hands, tronco=-3, h=202), 0.45)])
        p['tronco'] += 1.2 * br; p['coxa_f'] += 2.5 * br; p['h'] += 3 * br
        w.append(couch(hx - 100 * s)); w.append(cushion(hx - 24 * s, FY))
        w.append(tia(t, n, 'lado', p, hx, s))
        px_, py_ = body_pt(p, hx, s, 'peito')
        w.append(sparkle(px_, py_ - 40, 110, t, 44.4, 6, 3))
        ui.append(timer(t, 40.12, 42.3, 45))
        ui.append(label(t, 40.12, 42.3, '45 s cada lado', '#2A69DF', (540, 1560), (540, 1500)))
        ui.append(label(t, 42.84, 44.2, 'Mãos no joelho', '#22AA64', (540, 1560), cam_pt(t, *body_pt(p, hx, s, 'joelho_t', 1))))
        ui.append(label(t, 44.32, None, 'Peito erguido', '#22AA64', (540, 1560), cam_pt(t, px_, py_)))
        ui.append(title('Alongamento do sofá', t, -1)); ui.append(week(t, 3, 38.24)); ui.append(calendar(t, 15, 38.24))
    # ---------- G · reviravolta: fortalecimento
    elif t < 48.3:
        hx, s = 540, 1.3
        base = PF(ombro_e=20, cotovelo_e=-70, ombro_d=22, cotovelo_d=-70)
        surp = PF(ombro_e=150, cotovelo_e=20, ombro_d=150, cotovelo_d=20, h=352)
        flex = PF(ombro_e=20, cotovelo_e=-70, ombro_d=90, cotovelo_d=100)
        p = track(t, [(0, base), (46.48, surp, 0.35), (47.35, flex, 0.4)])
        p['h'] += 4 * br + 8 * bt
        if t > 47.5: p['cotovelo_d'] += 12 * math.sin((t - 47.5) * 9)
        w.append(tia(t, n, 'frente', p, hx, s))
        dy = -300 + (FY - 30 + 300) * eio((t - 46.8) / 0.36) ** 2 if t < 47.16 else FY - 30 - 30 * spring(t - 47.16)
        if t >= 46.8: w.append(dumbbell(hx + 300, dy, 12 if t < 47.16 else 0))
        ui.append(burst(540, 560, '+ FORÇA!', popk(t, 47.16, 0.3)))
        ui.append(burst(300, 470, 'E TEM MAIS!', popk(t, 46.48, 0.25) * fade(t, 47.1), 6))
        ui.append(week(t, 4, 45.64)); ui.append(calendar(t, 22, 45.64)); ui.append(title('Fortalecimento', t, 45.7))
    # ---------- H · elevação de perna sentada
    elif t < 55.6:
        hx, s = 330, 1.5
        bent = P(tronco=-2, coxa_f=128, joelho_f=-118, coxa_t=135, joelho_t=-125, ombro_f=-32, cotovelo_f=4, ombro_t=-36, cotovelo_t=4, h=62)
        ext = dict(bent, coxa_f=88, joelho_f=0)
        p = track(t, [(0, bent), (49.7, ext, 0.45)])
        reps = 0
        if t >= 50.96:
            c = (t - 50.96) / 1.1; reps = int(c) + (1 if c % 1 > 0.35 else 0)
            ph = c % 1
            lift = eob(ph / 0.35, 1.0) if ph < 0.35 else (1 if ph < 0.6 else 1 - eio((ph - 0.6) / 0.4))
            p['coxa_f'] = 88 + 11 * lift
        p['tronco'] += br; p['h'] += 1.5 * br
        w.append(f'<rect x="{hx-200}" y="{FY-4}" width="760" height="22" rx="11" fill="#0A1C54" opacity="0.8"/>')
        w.append(tia(t, n, 'lado', p, hx, s))
        if t >= 50.96:
            ax_, ay_ = tn._pt(210, 511, p['coxa_f'], 330)
            fx_, fy_ = hx + (ax_ - 200) * s, FY - s * (505 + p['h']) + ay_ * s
            a = popk(t, 50.96) * (0.6 + 0.4 * math.sin(t * 6))
            w.append(f'<g opacity="{min(1,a):.2f}" transform="translate({fx_+40:.0f},{fy_-70:.0f})"><path d="M0,40 L0,-30" stroke="#22AA64" stroke-width="12" stroke-linecap="round"/>'
                     f'<path d="M-24,-10 L0,-40 L24,-10" fill="none" stroke="#22AA64" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/></g>')
            ui.append(label(t, 51.0, 53.1, 'Levante uns centímetros', '#22AA64', (540, 1560), cam_pt(t, fx_, fy_)))
            cnt = min(15, reps)
            ui.append(f'<g transform="translate(905,1640) scale({popk(t,50.96):.3f})"><text x="0" y="0" font-family="Inter" font-weight="900" font-size="120" fill="#FFC83B" '
                      f'stroke="#0A1C54" stroke-width="8" paint-order="stroke" text-anchor="middle">{cnt}</text>'
                      f'<text x="0" y="48" font-family="Inter" font-weight="700" font-size="28" fill="#FFF" text-anchor="middle">REPS / PERNA</text>'
                      f'<rect x="-90" y="64" width="180" height="16" rx="8" fill="#0A1C54"/><rect x="-90" y="64" width="{180*cnt/15:.0f}" height="16" rx="8" fill="#FFC83B"/></g>')
        ui.append(label(t, 53.38, None, '10 a 15 por lado', '#2A69DF', (360, 1700), (360, 1640)))
        ui.append(label(t, 49.7, 50.9, 'Estenda uma perna', '#2A69DF', (540, 1560), cam_pt(t, hx + 260, FY - 90)))
        ui.append(week(t, 4, -1)); ui.append(calendar(t, 22, -9)); ui.append(title('Elevação de perna', t, 48.38))
    # ---------- I · alongar + fortalecer (frente)
    elif t < 62.6:
        hx, s = 540, 1.3
        p = PF(ombro_e=24 + 8 * bt, cotovelo_e=-80, ombro_d=30 + 30 * eio((t - 56.94) / 0.4) + 14 * bt, cotovelo_d=40 + 50 * eio((t - 56.94) / 0.4))
        if t >= 59.3: p['ombro_e'] = 60 + 10 * bt; p['cotovelo_e'] = 60
        p['h'] += 4 * br + 6 * wb
        w.append(tia(t, n, 'frente', p, hx + 10 * math.sin(t * 1.4), s))
        ui.append(pill(250, 1580, 'ALONGAR', '#2A69DF', sc=popk(t, 55.68), size=40, font=ImageFont.truetype(FONT, 40), h=80))
        ui.append(icon_check(250, 1680, popk(t, 55.9) * 0.8))
        ui.append(pill(510, 1580, '+', '#F07918', sc=popk(t, 56.94), size=50, font=ImageFont.truetype(FONT, 50), h=80, padx=24))
        ui.append(pill(790, 1580, 'FORTALECER', '#22AA64', sc=popk(t, 57.12), size=40, font=ImageFont.truetype(FONT, 40), h=80))
        ui.append(icon_check(790, 1680, popk(t, 57.84) * 0.8))
        ui.append(label(t, 59.34, None, 'Controle do quadril', '#22AA64', (300, 1800), cam_pt(t, hx - 60, FY - 480)))
        ui.append(label(t, 61.2, None, 'Menos tensão', '#22AA64', (790, 1800), cam_pt(t, hx + 60, FY - 560)))
        ui.append(sparkle(540, 760, 260, t, 61.3, 7, 9))
        st = popk(t, 55.68, 0.25)
        ui.append(calendar(t, 30, 55.68))
        if st: ui.append(f'<g transform="translate(900,580) rotate(-10) scale({st*1.0:.2f})"><rect x="-96" y="-30" width="192" height="60" rx="10" fill="none" stroke="#22AA64" stroke-width="7"/>'
                         f'<text x="0" y="13" font-family="Inter" font-weight="900" font-size="34" fill="#22AA64" text-anchor="middle">30 DIAS</text></g>')
        ui.append(title('Alongar + fortalecer', t, 55.68))
    # ---------- J · CTA
    else:
        hx, s = 540, 1.3
        talk = PF(ombro_e=22 + 10 * bt, cotovelo_e=-75, ombro_d=34 + 16 * bt, cotovelo_d=60 + 10 * wb)
        bic = PF(ombro_e=90, cotovelo_e=95, ombro_d=90, cotovelo_d=95, h=350)
        p = track(t, [(0, talk), (64.85, bic, 0.45)])
        if t > 65.3: p['cotovelo_e'] += 14 * math.sin((t - 65.3) * 5); p['cotovelo_d'] += 14 * math.sin((t - 65.3) * 5)
        p['h'] += 4 * br + 7 * wb
        w.append(tia(t, n, 'frente', p, hx + 8 * math.sin(t * 1.2), s))
        sc = popk(t, 62.66)
        ui.append(pill(540, 196, 'SIGA A TIA NASTÁCIA', '#FFC83B', tc='#0A1C54', border='#FFFFFF', size=46, font=ImageFont.truetype(FONT, 46), h=92, sc=sc))
        ui.append(confetti(t, 64.98))
        if t >= 66.22:
            on = t >= 66.72
            b = popk(t, 66.22) * (1 - 0.12 * math.exp(-(t - 66.72) * 10) if on else 1)
            ui.append(pill(540, 1600, 'SEGUINDO' if on else '+ SEGUIR', '#22AA64' if on else '#E8263A', size=40, font=ImageFont.truetype(FONT, 40), h=84, sc=b))
            cu = eio((t - 66.22) / 0.45)
            hx2, hy2 = 900 - 270 * cu, 1900 - 270 * cu + (14 if 66.66 < t < 66.8 else 0)
            if t < 67.6:
                ui.append(f'<g transform="translate({hx2:.0f},{hy2:.0f}) rotate(-20) scale(1.3)"><path d="M0,0 L0,-30 Q0,-40 9,-40 Q18,-40 18,-30 L18,-6 L34,-4 Q46,-2 44,12 L40,40 L4,40 Z" fill="#FFF" stroke="#0A1C54" stroke-width="5" stroke-linejoin="round"/></g>')
        ui.append(sparkle(540, 400, 300, t, 64.98, 8, 5))
    return ''.join(w), ''.join(ui)


def cam_pt(t, x, y):
    z, fx, fy, sh = cam(t)
    return (x - fx) * z + 540, (y - fy) * z + 960


DEFS = ('<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
        '<radialGradient id="gR"><stop offset="0" stop-color="#FF4A3A" stop-opacity="0.95"/><stop offset="0.55" stop-color="#E8263A" stop-opacity="0.55"/><stop offset="1" stop-color="#E8263A" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="gG"><stop offset="0" stop-color="#4BE08F" stop-opacity="0.9"/><stop offset="0.55" stop-color="#22AA64" stop-opacity="0.5"/><stop offset="1" stop-color="#22AA64" stop-opacity="0"/></radialGradient></defs>')
CUTS = [6.45, 11.85, 13.95, 25.0, 38.2, 45.6, 48.3, 55.6, 62.6]


def frame(n):
    t = n / FPS
    z, fx, fy, sh = cam(t)
    sx, sy = sh * math.sin(t * 61), sh * math.cos(t * 47)
    world, ui = scene(t, n)
    flash = max([0] + [1 - (t - c) / 0.12 for c in CUTS if 0 <= t - c < 0.12])
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{DEFS}'
           f'<rect width="{W}" height="{H}" fill="url(#bg)"/>'
           f'<g transform="translate({540+sx:.1f},{960+sy:.1f}) scale({z:.4f}) translate({-fx:.1f},{-fy:.1f})">'
           f'<rect x="-2000" y="883" width="5000" height="3000" fill="#0A1C54" opacity="0.13"/>'
           f'<line x1="-2000" y1="883" x2="3000" y2="883" stroke="#346ACE" stroke-width="4"/>{world}</g>'
           f'{ui}{subtitle(t)}'
           + (f'<rect width="{W}" height="{H}" fill="#FFFFFF" opacity="{0.22*flash:.2f}"/>' if flash > 0 else '') + '</svg>')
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
         (5.3, ding(2093), .5), (6.42, whoosh(), .6), (6.62, flip(), .7), (6.55, pop(), .6), (7.88, pop(), .5), (8.96, ding(2637, .5), .4),
         (9.68, whoosh(), .6), (9.9, pop(), .5), (10.46, squeak(False), .55), (11.82, whoosh(), .6), (12.54, crack(), .9), (12.54, thud(), .7),
         (13.92, whoosh(), .6), (14.54, whistle(), .3), (14.89, thud(), .8), (15.58, boing(), .5), (16.9, thud(), .7), (16.88, pop(), .5),
         (17.4, ding(), .45), (18.3, pop(), .5), (19.7, thud(), .5), (20.72, pop(), .5), (21.15, thud(), .6), (23.04, ding(2093), .45),
         (24.04, whoosh(0.45), .7), (25.0, whoosh(), .6), (25.04, flip(), .7), (27.14, ding(2093), .45), (28.68, squeak(), .5), (29.05, squeak(), .5),
         (30.1, pop(), .5), (31.46, shimmer(), .3), (32.95, buzzer(), .45), (33.9, ding(), .45), (34.36, whoosh(), .6), (35.32, pop(), .5),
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
