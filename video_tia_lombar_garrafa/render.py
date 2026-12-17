"""Tia Nastácia — "Perna sobre a garrafa por 30 dias" (lombar).
Um único script: lê o MP3, alinha palavras, anima a Tia (skill tia_nastacia.py),
desenha cenas/legendas/efeitos, sintetiza trilha + efeitos sonoros, mixa e junta no ffmpeg.

Uso: python3 render.py VOZ.mp3 words.json SAIDA.mp4 [--frames t1,t2,...]
"""
import sys, os, re, json, math, subprocess, random
import numpy as np
from multiprocessing import Pool
from PIL import ImageFont
import tia_nastacia as T

W, H, FPS, SR = 1080, 1920, 30, 48000
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = '/root/.fonts/Rubik.ttf'
_F = {}


def text_w(s, size, weight=800):
    k = (size, weight)
    if k not in _F:
        f = ImageFont.truetype(FONT, int(round(size)))
        f.set_variation_by_axes([weight])
        _F[k] = f
    b = _F[k].getbbox(s)
    return b[2] - b[0]


# ======================= EASING / ANIMAÇÃO =======================
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, u):
    return a + (b - a) * u


def e_io(u):  # ease in-out cúbico
    u = clamp(u)
    return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2


def e_out(u):
    u = clamp(u)
    return 1 - (1 - u) ** 3


def e_in(u):
    u = clamp(u)
    return u ** 3


def e_back(u, s=1.9):  # leve overshoot
    u = clamp(u)
    return 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2


def e_antic(u, s=1.4):  # antecipação (recua antes de ir)
    u = clamp(u)
    return (s + 1) * u ** 3 - s * u ** 2


def win(t, a, b):
    return clamp((t - a) / (b - a)) if b > a else float(t >= a)


def spring(t, t0, amp=1.0, f=3.2, d=5.0):
    """oscilação amortecida que começa em t0 (para assentar com peso)."""
    if t < t0:
        return 0.0
    x = t - t0
    return amp * math.exp(-d * x) * math.sin(2 * math.pi * f * x)


def pop(t, t0, dur=.28):
    return e_back(win(t, t0, t0 + dur), 2.4)


def fade(t, t0, t1, fi=.12, fo=.18):
    if t < t0 or t > t1:
        return 0.0
    return min(clamp((t - t0) / fi), clamp((t1 - t) / fo))


def blend(p1, p2, u):
    return {k: lerp(p1[k], p2.get(k, p1[k]), u) for k in p1}


# ======================= ÁUDIO: VOZ, PALAVRAS, BOCA =======================
def load_voice(mp3):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp3, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def envelope(v):
    """envelope da fala a 100 Hz (banda 250–3500 Hz), em dB."""
    F = np.fft.rfft(v)
    fr = np.fft.rfftfreq(len(v), 1 / SR)
    F[(fr < 250) | (fr > 3500)] = 0
    b = np.fft.irfft(F, len(v))
    hop = SR // 100
    n = len(b) // hop
    e = np.sqrt(np.mean(b[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    e = np.convolve(e, np.ones(3) / 3, 'same')
    db = 20 * np.log10(e + 1e-9)
    return db - np.percentile(db, 98)


def mouth_track(db, nframes):
    """abertura por quadro: sílabas (picos do envelope) abrem, vales fecham; pausas = None."""
    on, off = -32.0, -38.0
    speaking = np.zeros(len(db), bool)
    st, quiet = False, 0
    for i, d in enumerate(db):
        if d > on:
            st, quiet = True, 0
        elif d < off:
            quiet += 1
            if quiet > 16:
                st = False
        speaking[i] = st
    # sílaba: envelope menos média lenta (realça o ritmo silábico)
    slow = np.convolve(db, np.ones(25) / 25, 'same')
    syl = np.clip((db - slow + 4) / 10, 0, 1)
    lvl = np.clip((db + 34) / 26, 0, 1)
    o = np.clip(0.15 * lvl + 0.95 * syl * lvl, 0, 1)
    # ataque rápido, soltura um pouco mais lenta
    sm = np.zeros_like(o)
    for i in range(len(o)):
        p = sm[i - 1] if i else 0
        sm[i] = p + (o[i] - p) * (0.75 if o[i] > p else 0.45)
    out = []
    for n in range(nframes):
        i = min(len(db) - 1, int(round(n / FPS * 100)))
        out.append(float(sm[i]) if speaking[i] else None)
    return out


def load_words(path, db):
    raw = json.load(open(path))
    ws = []
    for s, e, w in raw:
        w = w.strip()
        if w.startswith('-') and ws:  # "sente -se" -> "sente-se"
            ws[-1][1] = e
            ws[-1][2] += w
            continue
        ws.append([s, e, w])
    fix = {'almente': 'aumente'}
    for w in ws:
        core = re.sub(r'[^\wÀ-ú-]', '', w[2])
        w[2] = fix.get(core.lower(), core)
    # ajusta o início ao ataque real da voz depois de pausas (precisão de quadro)
    for i, w in enumerate(ws):
        if i == 0 or w[0] - ws[i - 1][1] > 0.12:
            a = int(max(0, (w[0] - 0.18)) * 100)
            b = int((w[0] + 0.30) * 100)
            for k in range(a, min(b, len(db))):
                if db[k] > -30:
                    w[0] = max(k / 100, ws[i - 1][1] if i else 0)
                    break
    return ws


KW = {'lombar', 'garrafa', '30', 'dias', 'primeira', 'chão', 'joelho', 'estendida', '5', 'repetições', 'flexores',
      'quadril', 'estabilizar', 'segunda', '10', 'ereto', 'arquear', 'terceira', 'duas', 'séries', 'abdômen',
      'coluna', 'quarta', 'segundo', 'alto', 'força', 'estabilidade', 'pelve', 'controle', 'sobrecarga',
      'costas', 'nastácia', 'siga'}


# ======================= DESENHO: PRIMITIVAS =======================
NAVY, ORANGE, YELLOW, RED, GREEN, WEEK = '#0A1C54', '#E4830E', '#FFC83B', '#E8263A', '#22AA64', '#F07918'
BLUEP, PURPLE = '#2F8BF5', '#8A4FE0'


def pill(cx, cy, txt, fill, s=1.0, op=1.0, size=34, fg='#FFFFFF', border='#FFFFFF', bw=5, weight=800):
    if op <= 0.01 or s <= 0.01:
        return ''
    tw = text_w(txt, size, weight)
    w, h = tw + 2 * size * 0.75, size * 1.75
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})" opacity="{op:.3f}">'
            f'<rect x="{-w/2:.1f}" y="{-h/2+5:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="#000" opacity="0.18"/>'
            f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{fill}" stroke="{border}" stroke-width="{bw}"/>'
            f'<text x="0" y="{size*0.36:.1f}" text-anchor="middle" font-family="Rubik" font-weight="{weight}" font-size="{size}" fill="{fg}">{txt}</text></g>')


def callout(t, t0, t1, anchor, pos, txt, color, icon=None):
    """rótulo com linha fina até o ponto do corpo; entra com pop, sai com fade."""
    if not (t0 <= t <= t1 + 0.2):
        return ''
    s = pop(t, t0)
    op = fade(t, t0, t1, 0.06, 0.2)
    ax, ay = anchor
    px, py = pos
    ln = e_out(win(t, t0, t0 + 0.22))
    ex, ey = lerp(px, ax, ln), lerp(py, ay, ln)
    out = (f'<g opacity="{op:.3f}"><line x1="{px:.1f}" y1="{py:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="#FFFFFF" stroke-width="4"/>'
           f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="{9*ln:.1f}" fill="#FFFFFF"/><circle cx="{ax:.1f}" cy="{ay:.1f}" r="{5*ln:.1f}" fill="{color}"/></g>')
    out += pill(px, py, txt, color, s, op)
    if icon:
        tw = text_w(txt, 34) + 2 * 34 * 0.75
        out += icon_badge(px - tw / 2 * s - 6, py - 30 * s, icon, s * pop(t, t0 + 0.1), op)
    return out


def icon_badge(x, y, kind, s=1.0, op=1.0):
    if s <= 0.01:
        return ''
    if kind == 'ok':
        body = (f'<circle r="30" fill="{GREEN}" stroke="#FFF" stroke-width="5"/>'
                f'<path d="M-13,1 L-3,11 L15,-10" fill="none" stroke="#FFF" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>')
    else:
        body = (f'<circle r="30" fill="{RED}" stroke="#FFF" stroke-width="5"/>'
                f'<path d="M-11,-11 L11,11 M11,-11 L-11,11" stroke="#FFF" stroke-width="8" stroke-linecap="round"/>')
    return f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" opacity="{op:.3f}">{body}</g>'


def big_x(cx, cy, s, op):
    if s <= 0.01:
        return ''
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) rotate(-8)" opacity="{op:.3f}">'
            f'<circle r="92" fill="{RED}" stroke="#FFF" stroke-width="10"/>'
            f'<path d="M-40,-40 L40,40 M40,-40 L-40,40" stroke="#FFF" stroke-width="24" stroke-linecap="round"/></g>')


def calendar(x, y, num, flip, s=1.0, label='DIA'):
    """folhinha: faixa vermelha 'DIA' + número; flip 0..1 = virada de página."""
    sy = abs(math.cos(math.pi * flip)) if flip > 0 else 1
    return (f'<g transform="translate({x},{y}) scale({s:.3f},{s*max(0.05, sy):.3f})">'
            f'<rect x="-82" y="-80" width="164" height="172" rx="20" fill="#000" opacity="0.2" transform="translate(0,8)"/>'
            f'<rect x="-82" y="-80" width="164" height="172" rx="20" fill="#FFF" stroke="{NAVY}" stroke-width="5"/>'
            f'<path d="M-82,-38 L-82,-60 Q-82,-80 -62,-80 L62,-80 Q82,-80 82,-60 L82,-38 Z" fill="{RED}" stroke="{NAVY}" stroke-width="5"/>'
            f'<rect x="-46" y="-96" width="12" height="30" rx="6" fill="{NAVY}"/><rect x="34" y="-96" width="12" height="30" rx="6" fill="{NAVY}"/>'
            f'<text x="0" y="-48" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="30" fill="#FFF">{label}</text>'
            f'<text x="0" y="56" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="{86 if len(str(num))<3 else 70}" fill="{NAVY}">{num}</text></g>')


def counter(x, y, n, total, s, op, label='REPS / LADO', bump=0.0):
    if op <= 0.01:
        return ''
    k = 1 + 0.18 * bump
    prog = clamp(n / total)
    return (f'<g transform="translate({x},{y}) scale({s:.3f})" opacity="{op:.3f}">'
            f'<rect x="-120" y="-92" width="240" height="190" rx="28" fill="{NAVY}" opacity="0.55"/>'
            f'<g transform="translate(0,-8) scale({k:.3f})"><text x="0" y="24" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="104" '
            f'fill="{YELLOW}" stroke="{NAVY}" stroke-width="10" paint-order="stroke">{n}<tspan font-size="50">/{total}</tspan></text></g>'
            f'<text x="0" y="52" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="26" fill="#FFF">{label}</text>'
            f'<rect x="-96" y="66" width="192" height="16" rx="8" fill="#FFF" opacity="0.35"/>'
            f'<rect x="-96" y="66" width="{192*prog:.1f}" height="16" rx="8" fill="{YELLOW}"/></g>')


def stopwatch(x, y, s, frac, op, txt=''):
    if op <= 0.01:
        return ''
    a = 2 * math.pi * frac
    ex, ey = 52 * math.sin(a), -52 * math.cos(a)
    large = 1 if frac % 1 > 0.5 else 0
    arc = (f'<path d="M0,-52 A52,52 0 {large} 1 {ex:.1f},{ey:.1f}" fill="none" stroke="{YELLOW}" stroke-width="14" stroke-linecap="round"/>'
           if 0.01 < frac % 1 < 0.999 else (f'<circle r="52" fill="none" stroke="{YELLOW}" stroke-width="14"/>' if frac >= 0.999 else ''))
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" opacity="{op:.3f}">'
            f'<rect x="-14" y="-92" width="28" height="20" rx="6" fill="#FFF"/>'
            f'<circle r="70" fill="#FFF" stroke="{NAVY}" stroke-width="6"/><circle r="52" fill="none" stroke="#DCE6FF" stroke-width="14"/>{arc}'
            f'<line x1="0" y1="0" x2="{0.8*ex:.1f}" y2="{0.8*ey:.1f}" stroke="{NAVY}" stroke-width="7" stroke-linecap="round"/><circle r="8" fill="{NAVY}"/>'
            + (f'<text x="0" y="112" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="44" fill="{YELLOW}" stroke="{NAVY}" stroke-width="8" paint-order="stroke">{txt}</text>' if txt else '')
            + '</g>')


def bottle(x, y, rot=0.0, s=1.0):
    """garrafinha de água em tons de azul (família do fundo)."""
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.2f}) scale({s})">'
            f'<ellipse cx="0" cy="2" rx="30" ry="7" fill="#000" opacity="0.25"/>'
            f'<path d="M-24,0 L-24,-78 Q-24,-96 -11,-104 L-11,-116 L11,-116 L11,-104 Q24,-96 24,-78 L24,0 Q0,6 -24,0 Z" fill="#9CCBFF" stroke="{NAVY}" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="M-20,-2 L-20,-52 Q0,-46 20,-52 L20,-2 Q0,3 -20,-2 Z" fill="#5DA6FF" opacity="0.9"/>'
            f'<rect x="-24" y="-74" width="48" height="20" fill="#FFFFFF" stroke="{NAVY}" stroke-width="4"/>'
            f'<rect x="-13" y="-128" width="26" height="16" rx="4" fill="#FFFFFF" stroke="{NAVY}" stroke-width="5"/>'
            f'<rect x="-15" y="-46" width="7" height="38" rx="3.5" fill="#FFFFFF" opacity="0.75"/></g>')


def striated(path_pts, width_fn, color, n=24, stripes=5):
    """músculo: forma estriada vermelha (ou verde) com contorno branco ao longo de uma curva."""
    pts = path_pts
    L = len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        x2, y2 = pts[min(L - 1, i + 1)]
        x1, y1 = pts[max(0, i - 1)]
        dx, dy = x2 - x1, y2 - y1
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d
        w = width_fn(i / (L - 1))
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    poly = left + right[::-1]
    d = 'M' + ' L'.join(f'{a:.1f},{b:.1f}' for a, b in poly) + ' Z'
    st = ''
    for k in range(1, stripes):
        f = k / stripes
        line = [(lerp(r[0], l[0], f), lerp(r[1], l[1], f)) for l, r in zip(left, right)]
        st += '<path d="M' + ' L'.join(f'{a:.1f},{b:.1f}' for a, b in line[2:-2]) + f'" fill="none" stroke="#FFFFFF" stroke-opacity="0.55" stroke-width="2.2"/>'
    dark = '#A8101F' if color == RED else '#137A45'
    return (f'<path d="{d}" fill="{color}" stroke="#FFFFFF" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{dark}" stroke-width="1.5"/>{st}')


def curve(p0, p1, p2, n=20):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in (i / (n - 1) for i in range(n))]


def glow(x, y, rx, ry, color, op):
    gid = T._uid('g')
    return (f'<radialGradient id="{gid}"><stop offset="0" stop-color="{color}" stop-opacity="{0.85*op:.3f}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
            f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="url(#{gid})"/>')


def zigzag(x, y, ang, s, op):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang:.1f}) scale({s:.3f})" opacity="{op:.3f}">'
            f'<path d="M0,0 L14,-10 L24,6 L38,-6 L50,8" fill="none" stroke="#FFF" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></g>')


def sparkle(x, y, s, op, color='#FFFFFF'):
    if s <= 0.01 or op <= 0.01:
        return ''
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" opacity="{op:.3f}">'
            f'<path d="M0,-26 Q4,-4 26,0 Q4,4 0,26 Q-4,4 -26,0 Q-4,-4 0,-26 Z" fill="{color}"/></g>')


# ======================= VISTA DE CIMA (cópia do quadro da referência) =======================
def topview(t, ab=None):
    """cartão escuro com a Tia vista de cima (vista 'cima' do módulo da personagem), sentada:
    a perna esticada passa por cima da garrafa para o lado e volta, como o boneco azul da referência."""
    o = fade(t, 13.92, 19.78, 0.12, 0.2)
    s = pop(t, 13.92, 0.35)
    if o <= 0.01:
        return ''
    u, k, done, blk = reps_at(t)
    sw = max(0.0, u)
    ang = 38 * sw
    p = dict(abre=ang, sobe=math.sin(math.pi * clamp(sw)), respira=math.sin(2 * math.pi * t / 3.4))
    tia = tia_inner('cima', p, 'feliz', None)
    sc, ox, oy = 1.12, -50, 140  # quadril (200,560) do desenho vai para (ox,oy) do cartão
    W_ = lambda lx, ly: (ox + (lx - 200) * sc, oy + (ly - 560) * sc)
    jx, jy = 250, 520  # articulação do quadril da perna esticada
    bl = W_(jx + 215 * math.sin(math.radians(19)), jy - 215 * math.cos(math.radians(19)))
    wob = 8 * spring(t, 14.45, 1, 3.0, 3.0) if t > 14.45 else 0
    bot = (f'<g transform="translate({bl[0]+wob:.1f},{bl[1]:.1f})"><circle r="40" fill="#000" opacity="0.28" cx="8" cy="10"/>'
           f'<circle r="38" fill="#9CCBFF" stroke="{NAVY}" stroke-width="5"/><circle r="27" fill="#5DA6FF"/>'
           f'<path d="M-20,-18 A27,27 0 0 1 8,-26" fill="none" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" opacity="0.8"/>'
           f'<circle r="15" fill="#FFFFFF" stroke="{NAVY}" stroke-width="4"/></g>')
    pts = [W_(jx + 395 * math.sin(math.radians(a)), jy - 395 * math.cos(math.radians(a))) for a in range(3, 44, 3)]
    arc = 'M' + ' L'.join(f'{a:.1f},{b:.1f}' for a, b in pts)
    ex, ey = pts[-1]
    arrow = (f'<path d="{arc}" fill="none" stroke="#3BE08A" stroke-width="7" stroke-linecap="round"/>'
             f'<path d="M{ex-26:.1f},{ey-6:.1f} L{ex:.1f},{ey:.1f} L{ex-4:.1f},{ey-26:.1f}" fill="none" stroke="#3BE08A" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>')
    out = (f'<g transform="translate(540,830) scale({0.94*s:.3f})" opacity="{o:.3f}">'
           f'<rect x="-312" y="-500" width="624" height="1000" rx="38" fill="#0B1D4F" opacity="0.94" stroke="#FFFFFF" stroke-width="6"/>'
           f'<text x="0" y="-452" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="30" fill="#9FC2FF">VISTA DE CIMA</text>'
           f'{bot}<g transform="translate({ox},{oy}) scale({sc}) translate(-200,-560)">{tia}</g>{arrow}')
    if 14.4 < t < 15.6:  # a garrafa quase cai: "!"
        s2 = pop(t, 14.45, 0.25) * (1 - win(t, 15.3, 15.6))
        out += f'<g transform="translate({bl[0]+70:.1f},{bl[1]-50:.1f}) scale({s2:.3f}) rotate({8*math.sin(t*20):.1f})"><text text-anchor="middle" font-family="Rubik" font-weight="900" font-size="100" fill="{RED}" stroke="#FFF" stroke-width="10" paint-order="stroke">!</text></g>'
    out += '</g>'
    if t >= 17.32:
        out += pill(540, 1250, '5 REPETIÇÕES POR LADO', BLUEP, pop(t, 17.32), o, 34)
        out += counter(330, 500, min(done, 5), 5, 0.75 * pop(t, 17.32), o)
    return out


# ======================= TIA NA CENA =======================
SHOULDER_F, SHOULDER_T = (4, 8), (-6, 4)


def rotp(px, py, ang, cx=200, cy=505):
    a = math.radians(ang)
    dx, dy = px - cx, py - cy
    return cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a)


def shoulder(tr, which):
    sx = 200 + 200 * math.sin(math.radians(tr))
    sy = 505 - 200 * math.cos(math.radians(tr))
    o = SHOULDER_F if which == 'f' else SHOULDER_T
    return sx + o[0], sy + o[1]


def ik(sx, sy, tx, ty, L1=118, L2=108):
    dx, dy = tx - sx, ty - sy
    d = clamp(math.hypot(dx, dy), abs(L1 - L2) + 1, L1 + L2 - 1)
    base = math.degrees(math.atan2(dx, dy))
    a1 = math.degrees(math.acos((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)))
    a2 = math.degrees(math.acos((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2)))
    return base - a1, 180 - a2


def seg_end(x, y, a, L):
    return T._pt(x, y, a, L)


def tia_inner(vista, pose, expr='feliz', ab=None):
    if vista == 'frente' and ab is not None:
        ab *= 0.7  # bolinha um pouco menor
    s = T.tia_svg(vista, pose, expr, abertura=ab)
    s = s[s.index('>') + 1:s.rindex('</svg>')]
    return re.sub(r'<ellipse cx="200" cy="866"[^>]*/>', '', s, count=1)


class Place:
    """local (viewBox da skill) -> mundo."""

    def __init__(self, wx, wfloor, s, cx, floor_local, sq=0.0, flip=False):
        self.wx, self.wf, self.s, self.cx, self.fl, self.sq = wx, wfloor, s, cx, floor_local, sq
        self.f = -1 if flip else 1

    def tf(self):
        sx, sy = self.s * (1 + 0.5 * self.sq), self.s * (1 - self.sq)
        return f'translate({self.wx:.2f},{self.wf:.2f}) scale({sx*self.f:.4f},{sy:.4f}) translate({-self.cx:.2f},{-self.fl:.2f})'

    def w(self, lx, ly):
        return (self.wx + self.f * (lx - self.cx) * self.s * (1 + 0.5 * self.sq), self.wf + (ly - self.fl) * self.s * (1 - self.sq))


class Cam:
    def __init__(self, fx, fy, z, sx=0.0, sy=0.0, rot=0.0):
        self.fx, self.fy, self.z, self.sx, self.sy, self.rot = fx, fy, z, sx, sy, rot

    def tf(self):
        return f'translate({540+self.sx:.2f},{960+self.sy:.2f}) rotate({self.rot:.3f}) scale({self.z:.4f}) translate({-self.fx:.2f},{-self.fy:.2f})'

    def sc(self, p):
        x, y = (p[0] - self.fx) * self.z, (p[1] - self.fy) * self.z
        a = math.radians(self.rot)
        return 540 + self.sx + x * math.cos(a) - y * math.sin(a), 960 + self.sy + x * math.sin(a) + y * math.cos(a)


FLOOR = 1290.0
SCALE = 1.4


# ======================= POSES =======================
FL_SIT, FL_LADO, FL_FRENTE, FL_COSTAS = 577.0, 856.0, 858.0, 854.0  # contato com o chão medido no SVG
STAND = dict(tronco=2, coxa_f=5, joelho_f=-2, coxa_t=-5, joelho_t=-4, ombro_f=8, cotovelo_f=22, ombro_t=-8, cotovelo_t=18)
SIT0 = dict(tronco=-3, coxa_f=88, joelho_f=-6, coxa_t=88, joelho_t=-10, ombro_f=20, cotovelo_f=60, ombro_t=14, cotovelo_t=60)
BENT = dict(coxa_t=128, joelho_t=-123)
KNEE_T = (326, 386)  # topo do joelho dobrado (perna de trás) para as mãos


def rep_u(t, t0, t1, period, hold=0.0):
    """perfil de uma repetição: antecipação, subida com overshoot, pausa, descida e assentamento."""
    if not (t0 <= t < t1):
        return 0.0, -1
    k = int((t - t0) // period)
    x = (t - t0 - k * period)
    up, top = 0.34 * (period - hold), 0.10 * (period - hold) + hold
    dn = 0.38 * (period - hold)
    if x < 0.08 * period:
        u = -0.05 * math.sin(math.pi * x / (0.08 * period))
    elif x < 0.08 * period + up:
        u = e_back((x - 0.08 * period) / up, 1.3)
    elif x < 0.08 * period + up + top:
        u = 1.0
    elif x < 0.08 * period + up + top + dn:
        u = 1 - e_io((x - 0.08 * period - up - top) / dn)
    else:
        u = -0.04 * math.sin(math.pi * clamp((x - 0.08 * period - up - top - dn) / (0.12 * period)))
    return u, k


REPS = [(0.0, 6.12, 1.3, 0.0), (13.92, 19.78, 1.15, 0.0), (19.78, 26.4, 1.25, 0.0), (27.9, 31.45, 1.15, 0.0), (31.6, 35.6, 1.7, 0.3),
        (35.9, 45.9, 1.25, 0.0), (47.18, 50.2, 2.6, 1.0), (50.3, 53.3, 1.3, 0.0), (54.9, 56.4, 1.3, 0.0)]


def reps_at(t):
    for a, b, p, h in REPS:
        if a <= t < b:
            u, k = rep_u(t, a, b, p, h)
            # repetições completas (topo atingido) desde o início do bloco
            x = t - a - k * p
            done = k + (1 if x >= 0.08 * p + 0.34 * (p - h) else 0)
            return u, k, done, (a, p, h)
    return 0.0, -1, 0, None


# ======================= LINHA DO TEMPO DAS CENAS =======================
SC = [  # (início, fim, nome)
    (0.0, 6.12, 'hook'), (6.12, 19.78, 'sem1'), (19.78, 26.4, 'flexor'), (26.4, 31.45, 'sem2'),
    (31.45, 35.62, 'erro'), (35.62, 39.45, 'sem3'), (39.45, 45.9, 'core'), (45.9, 50.12, 'sem4'),
    (50.12, 53.3, 'res1'), (53.3, 54.9, 'pelve'), (54.9, 56.32, 'res3'), (56.32, 59.55, 'costas'), (59.55, 99, 'cta')]


def scene_at(t):
    for a, b, n in SC:
        if a <= t < b:
            return a, b, n
    return SC[-1]


def week_info(t):
    if 6.12 <= t < 26.4:
        return 1, 1
    if 26.4 <= t < 35.62:
        return 2, 8
    if 35.62 <= t < 45.9:
        return 3, 15
    if 45.9 <= t < 50.12:
        return 4, 22
    return None


# ======================= QUADRO =======================
class Ctx:
    pass


CTX = Ctx()


def seated_pose(t, sc):
    u, k, done, blk = reps_at(t)
    p = dict(SIT0, **BENT)
    br = math.sin(2 * math.pi * t / 3.4)
    tr = -2 - 3 * u + 0.9 * br
    if sc == 'erro':  # inclina para trás e arqueia a lombar (o erro)
        lean = e_back(win(t, 31.55, 32.05), 1.6) - e_io(win(t, 34.9, 35.5))
        tr = lerp(tr, -33 - 2 * u, lean)
    if sc == 'sem2' and t > 29.86:  # tronco ereto
        tr = lerp(tr, 1.0 + 0.6 * br, e_io(win(t, 29.86, 30.2)))
    p['tronco'] = tr
    lift = 88 + 35 * u
    if sc == 'sem4' and blk:  # treme leve no topo (segurando 1 s)
        a, per, h = blk
        if u >= 0.999:
            lift += 0.9 * math.sin(t * 2 * math.pi * 9)
    p['coxa_f'] = lift
    p['joelho_f'] = -6 + 3 * clamp(u)
    return p, u, k, done


def arms_to_knee(p, amt=1.0):
    tr = p['tronco']
    for wch, tgt in (('f', (KNEE_T[0] - 6, KNEE_T[1] - 8)), ('t', (KNEE_T[0] + 10, KNEE_T[1] - 12))):
        sx, sy = shoulder(tr, wch)
        o, c = ik(sx, sy, *tgt)
        p['ombro_' + wch] = lerp(p['ombro_' + wch], o, amt)
        p['cotovelo_' + wch] = lerp(p['cotovelo_' + wch], c, amt)
    return p


def render_frame(n):
    t = n / FPS
    ab = CTX.mouth[n] if n < len(CTX.mouth) else None
    a0, a1, sc = scene_at(t)
    world_back, world_front, overlay = [], [], []
    cam = Cam(540, 960, 1.0)
    br = math.sin(2 * math.pi * t / 3.4)

    # ----------------------------------------------------------- cenas sentada (exercício)
    seated_scenes = ('hook', 'sem1', 'flexor', 'sem2', 'erro', 'sem3', 'core', 'sem4', 'res1', 'res3')
    if sc in seated_scenes:
        p, u, k, done = seated_pose(t, sc)
        sq = 0.0
        flocal = FL_SIT
        cxl = 330.0
        if sc == 'sem1':
            # como a referência: já sentada com as pernas esticadas; dobra um joelho e apoia as mãos nele
            bend = e_back(win(t, 8.78, 9.4), 1.2)
            p['coxa_t'] = lerp(SIT0['coxa_t'], BENT['coxa_t'], bend)
            p['joelho_t'] = lerp(SIT0['joelho_t'], BENT['joelho_t'], bend)
            if t < 13.92:
                p['coxa_f'], p['joelho_f'] = SIT0['coxa_f'], SIT0['joelho_f']
                # ajeita o tronco ao "sentar" (7.56): leve inclinação à frente e volta, sem sair do chão
                p['tronco'] += 5 * math.sin(math.pi * win(t, 7.56, 8.3))
            hands = e_back(win(t, 9.94, 10.4), 1.3) if t >= 9.94 else 0.0
            if hands > 0:
                p = arms_to_knee(p, hands)
            else:  # mãos apoiadas nas coxas
                for wch, tgt in (('f', (300, 520)), ('t', (318, 516))):
                    o, c = ik(*shoulder(p['tronco'], wch), *tgt)
                    p['ombro_' + wch], p['cotovelo_' + wch] = o, c
                b = e_back(win(t, 8.78, 9.4), 1.2)
                if b > 0:
                    p = arms_to_knee(p, 0.35 * b)
        else:
            p = arms_to_knee(p)
        # pé flexionado: ponta do tênis para cima, perpendicular à canela (como na referência)
        p['pe_f'] = p['coxa_f'] + p['joelho_f']
        p['pe_t'] = p['coxa_t'] + p['joelho_t']
        pl = Place(540, FLOOR, SCALE, cxl, flocal, sq, flip=(sc == 'sem3'))
        # garrafa: atrás/na frente da perna conforme o lado em que a perna está (passa por cima)
        bx, by = pl.w(462, FL_SIT + 1)
        wob = 0.0
        show_bottle = True
        bpop = 1.0
        u_, k_, done_, blk = reps_at(t)
        far = (done_ % 2 == 1) if blk else False
        bottle_svg = bottle(bx, by, wob, SCALE * 0.95 * bpop) if show_bottle else ''
        tia = f'<g transform="{pl.tf()}">{tia_inner("lado", p, "feliz", ab)}</g>'
        world_back.append(f'<ellipse cx="{pl.w(330,0)[0]:.1f}" cy="{FLOOR+3:.1f}" rx="{250*SCALE:.0f}" ry="13" fill="#071640" opacity="0.35"/>')
        if far:
            world_back.append(tia + bottle_svg)
        else:
            world_back.append(bottle_svg + tia)

        hip = (200, 505)
        tr = p['tronco']
        lumbar = rotp(150, 432, tr)
        # ------------- camera por cena
        center = pl.w(330, 400)
        if sc == 'hook':
            z0 = Cam(*pl.w(205, 400), 2.0)
            z1 = Cam(*pl.w(330, 420), 1.25)
            u2 = e_back(win(t, 2.1, 2.55), 1.2)
            cam = Cam(lerp(z0.fx, z1.fx, u2), lerp(z0.fy, z1.fy, u2), lerp(z0.z, z1.z, u2) - 0.04 * t * (1 - u2))
        elif sc == 'sem1':
            ws = Cam(*pl.w(cxl, 430), 1.05 + 0.2 * e_io(win(t, 8.6, 9.3)))
            if t >= 9.94:
                k2 = e_io(win(t, 9.94, 10.5)) - e_io(win(t, 11.9, 12.5))
                ws = Cam(lerp(ws.fx, pl.w(300, 420)[0], k2), lerp(ws.fy, pl.w(300, 420)[1], k2), ws.z + 0.25 * k2)
            cam = ws
        elif sc == 'flexor':
            zi = e_back(win(t, 19.78, 20.15), 1.3)
            zo = e_io(win(t, 22.6, 23.4))
            f1, f2 = pl.w(255, 525), pl.w(310, 440)
            cam = Cam(lerp(f1[0], f2[0], zo), lerp(f1[1], f2[1], zo), lerp(1.3, lerp(2.3, 1.35, zo), zi))
        elif sc == 'erro':
            zi = e_back(win(t, 31.5, 31.8), 1.5)
            f = pl.w(210, 400)
            cam = Cam(lerp(center[0], f[0], zi), lerp(center[1], f[1], zi), lerp(1.25, 1.45, zi))
        elif sc == 'core':
            zi = e_back(win(t, 42.8, 43.15), 1.3)
            f = pl.w(215, 470)
            cam = Cam(lerp(center[0], f[0], zi), lerp(center[1], f[1], zi), lerp(1.25, 1.9, zi))
        else:
            cam = Cam(center[0], center[1], 1.25 + 0.015 * math.sin(t * 0.7))
        # ------------- overlays no corpo (coordenadas locais)
        loc = []
        if sc == 'hook':
            g = 0.6 + 0.4 * math.sin(t * 9)
            loc.append(glow(*lumbar, 70, 95, '#FF5A2A', g * fade(t, 0.0, 2.4, 0.05, 0.3)))
            loc.append(f'<g transform="rotate({tr:.2f},200,505)">' + striated(curve((176, 470), (166, 420), (178, 330), 18), lambda q: 9 + 4 * math.sin(math.pi * q), RED, stripes=3) + '</g>'
                       if t < 2.3 else '')
        if sc in ('flexor',) or (sc == 'core' and False):
            ka = math.radians(p['coxa_f'])
            th = (210 + 70 * math.sin(ka), 511 + 70 * math.cos(ka))
            pth = curve(rotp(188, 400, tr), rotp(232, 470, tr), th, 22)
            m = e_out(win(t, 21.2, 21.6))
            loc.append(glow(*rotp(225, 470, tr), 110, 90, '#FF4040', 0.55 * m))
            if m > 0:
                loc.append(f'<g opacity="{m:.3f}">' + striated(pth, lambda q: 7 + 13 * math.sin(math.pi * min(1, q * 1.1)), RED, stripes=4) + '</g>')
        if sc == 'erro':
            h = e_out(win(t, 32.3, 32.7)) * (0.7 + 0.3 * math.sin(t * 11))
            loc.append(glow(*lumbar, 85, 110, '#FF5A1A', h))
            loc.append(f'<g transform="rotate({tr:.2f},200,505)" opacity="{e_out(win(t,32.3,32.6)):.3f}">' + striated(curve((178, 478), (162, 420), (176, 330), 18), lambda q: 9 + 4 * math.sin(math.pi * q), RED, stripes=3) + '</g>')
            for i in range(3):
                ph = (t * 1.6 + i / 3) % 1
                zx, zy = rotp(110 - 30 * ph, 380 + i * 45, tr)
                loc.append(zigzag(zx, zy, -20 + 20 * i, 1.0, h * math.sin(math.pi * ph)))
        if sc == 'sem2' and t > 29.86:
            m = e_out(win(t, 29.9, 30.3))
            a, b = rotp(132, 520, tr), rotp(132, 230, tr)
            loc.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{lerp(a[0],b[0],m):.1f}" y2="{lerp(a[1],b[1],m):.1f}" stroke="{GREEN}" stroke-width="7" stroke-dasharray="16 12" stroke-linecap="round"/>')
        if sc == 'sem1' and 11.96 <= t < 14.2:
            m = e_out(win(t, 12.0, 12.5)) * fade(t, 11.96, 14.2)
            ka = math.radians(p['coxa_f'])
            a = (215, 470)
            b = (210 + 345 * math.sin(ka), 470 + 345 * math.cos(ka))
            loc.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{lerp(a[0],b[0],m):.1f}" y2="{lerp(a[1],b[1],m):.1f}" stroke="{GREEN}" stroke-width="7" stroke-dasharray="16 12" stroke-linecap="round" opacity="{m:.3f}"/>')
        if sc == 'core':
            m = e_out(win(t, 43.3, 43.8))
            if m > 0:
                abs_ = (f'<g transform="translate(200,505) rotate({tr:.2f}) scale(1.35,1)" opacity="{m:.3f}">'
                        + striated(curve((36, -150), (52, -100), (40, -52), 16), lambda q: 8 + 6 * math.sin(math.pi * q), GREEN, stripes=3) + '</g>')
                loc.append(glow(*rotp(250, 400, tr), 70, 110, '#3BE08A', 0.5 * m))
                loc.append(abs_)
            s2 = e_out(win(t, 44.6, 45.0))
            if s2 > 0:
                vs = ''.join(f'<rect x="-50" y="{-205+i*19}" width="22" height="14" rx="5" fill="#FFFFFF" stroke="#9FC2FF" stroke-width="2"/>' for i in range(9))
                loc.append(f'<g transform="translate(200,505) rotate({tr:.2f}) scale(1.35,1)" opacity="{0.95*s2:.3f}">{vs}</g>')
        if sc == 'res1':  # flexor do quadril forte: linha verde sobre a coxa, como na referência
            m = e_out(win(t, 50.5, 51.0))
            ka = math.radians(p['coxa_f'])
            nx_, ny_ = -math.cos(ka), math.sin(ka)
            pts = [(210 + q * 165 * math.sin(ka) + 44 * nx_ * 0 - 40 * math.sin(math.radians(90)) * 0, 0) for q in ()]
            pts = [(210 + q * 165 * math.sin(ka) - 46 * math.cos(ka) * 0 + 0, 511 + q * 165 * math.cos(ka) - 44) for q in (0.05, 0.3, 0.55, 0.8)]
            pts = pts[:max(2, int(len(pts) * m + 0.5))]
            dd = 'M' + ' L'.join(f'{a:.1f},{b:.1f}' for a, b in pts)
            loc.append(f'<path d="{dd}" fill="none" stroke="#FFFFFF" stroke-width="22" stroke-linecap="round" opacity="{m:.3f}"/>'
                       f'<path d="{dd}" fill="none" stroke="{GREEN}" stroke-width="13" stroke-linecap="round" opacity="{m:.3f}"/>')
        if sc == 'res3':
            g = e_out(win(t, 55.0, 55.4))
            loc.append(glow(*lumbar, 75, 100, '#3BE08A', 0.6 * g))
        if sc == 'core' and 39.5 <= t < 42.8:  # suor saindo da cabeça (esforço, em tom leve)
            hx, hy = rotp(200, 170, tr)
            for i in range(5):
                ph = ((t - 39.6) * 1.4 + i * 0.21) % 1
                d = 1 if i % 2 else -1
                x = hx + d * (40 + 120 * ph) + 15 * i
                y = hy - 60 + 260 * ph * ph - 120 * ph
                loc.append(f'<path d="M{x:.1f},{y-16:.1f} Q{x+10:.1f},{y:.1f} {x:.1f},{y+8:.1f} Q{x-10:.1f},{y:.1f} {x:.1f},{y-16:.1f} Z" fill="#BFE6FF" stroke="#FFFFFF" stroke-width="2.5" opacity="{math.sin(math.pi*ph):.3f}"/>')
        if sc == 'sem4' and blk and u >= 0.999:
            ka = math.radians(p['coxa_f'])
            fx, fy = 210 + 335 * math.sin(ka), 511 + 335 * math.cos(ka)
            for i in range(2):
                loc.append(f'<path d="M{fx+30+12*i:.1f},{fy-30:.1f} q6,8 0,16 q-6,8 0,16" fill="none" stroke="#FFF" stroke-width="4" stroke-linecap="round" opacity="0.8"/>')
        world_front.append(f'<g transform="{pl.tf()}">{"".join(loc)}</g>')
        # arco pontilhado por cima da garrafa
        if sc == 'hook' and t > 3.2:
            m = e_out(win(t, 13.9 if sc != 'hook' else 3.26, (13.9 if sc != 'hook' else 3.26) + 0.4))
            q0, q1, q2 = pl.w(395, 520), pl.w(462, 330), pl.w(530, 520)
            pts = curve(q0, q1, q2, 30)[:max(2, int(30 * m))]
            dpath = 'M' + ' L'.join(f'{a:.1f},{b:.1f}' for a, b in pts)
            op = fade(t, 3.26 if sc == 'hook' else 13.9, 6.0 if sc == 'hook' else 19.6)
            world_front.append(f'<path d="{dpath}" fill="none" stroke="{YELLOW}" stroke-width="7" stroke-dasharray="14 12" stroke-linecap="round" opacity="{op:.3f}"/>')
            if m >= 1:
                ex, ey = q2
                world_front.append(f'<path d="M{ex-18:.1f},{ey-30:.1f} L{ex:.1f},{ey:.1f} L{ex+16:.1f},{ey-32:.1f}" fill="none" stroke="{YELLOW}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" opacity="{op:.3f}"/>')
        CTX_frame = dict(pl=pl, p=p, tr=tr, u=u, done=done)
        # --------- rótulos (tela)
        S = lambda lx, ly: cam.sc(pl.w(*rotp(lx, ly, tr)))
        if sc == 'hook':
            overlay.append(callout(t, 1.18, 2.15, S(150, 432), (780, 620), 'LOMBAR?', RED))
            for i, (qx, qy, rr) in enumerate([(330, -150, -14), (470, -10, 8), (350, 140, 16)]):
                hx, hy = S(205, 175)
                s = pop(t, 0.12 + 0.22 * i, 0.3) * (1 - win(t, 1.9, 2.1))
                wig = 6 * math.sin(t * 7 + i)
                if s > 0.01:
                    overlay.append(f'<g transform="translate({hx+qx:.1f},{hy+qy:.1f}) rotate({rr+wig:.1f}) scale({s:.3f})"><text x="0" y="0" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="120" fill="{YELLOW}" stroke="{NAVY}" stroke-width="12" paint-order="stroke">?</text></g>')
        if sc == 'sem1':
            overlay.append(callout(t, 10.36, 11.9, S(326, 380), (790, 700), 'MÃOS NO JOELHO', BLUEP))
            ka = math.radians(p['coxa_f'])
            overlay.append(callout(t, 12.6, 13.85, cam.sc(pl.w(210 + 250 * math.sin(ka), 520)), (760, 640), 'PERNA ESTICADA', GREEN, 'ok'))
            if 13.92 <= t < 19.9:
                overlay.append(topview(t, ab))
        if sc == 'flexor':
            overlay.append(callout(t, 21.3, 22.62, S(232, 470), (560, 560), 'FLEXORES DO QUADRIL', PURPLE))
            overlay.append(callout(t, 23.66, 26.3, S(262, 490), (790, 470), 'MOVE AS PERNAS', BLUEP))
            overlay.append(callout(t, 25.0, 26.3, S(205, 455), (790, 590), 'ESTABILIZA', GREEN, 'ok'))
            if 23.6 < t < 26.3:  # setas amarelas do movimento
                ka = math.radians(p['coxa_f'])
                fx, fy = S(210 + 300 * math.sin(ka), 511 + 300 * math.cos(ka))
                o = fade(t, 23.66, 26.3)
                overlay.append(f'<g opacity="{o:.3f}" transform="translate({fx+60:.1f},{fy:.1f})"><path d="M0,40 L0,-40 M-18,-20 L0,-42 L18,-20" fill="none" stroke="{YELLOW}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/></g>')
        if sc == 'res1':
            ka = math.radians(p['coxa_f'])
            overlay.append(callout(t, 52.14, 53.25, cam.sc(pl.w(210 + 80 * math.sin(ka), 511 + 80 * math.cos(ka) - 44)), (790, 560), 'FORÇA NO QUADRIL', GREEN, 'ok'))
            for i in range(4):
                ph = ((t - 50.3) * 0.9 + i * 0.25) % 1
                overlay.append(sparkle(900 + 70 * math.cos(i * 1.7), 350 + 70 * math.sin(i * 2.3), 0.8 * math.sin(math.pi * ph) * clamp((t - 50.3) * 4), 1, YELLOW))
        if sc == 'res3':
            ka = math.radians(p['coxa_f'])
            overlay.append(callout(t, 54.96, 56.3, cam.sc(pl.w(210 + 250 * math.sin(ka), 511 + 250 * math.cos(ka))), (790, 560), 'MAIS CONTROLE', GREEN, 'ok'))
        if sc == 'sem2':
            overlay.append(callout(t, 29.9, 31.4, S(255, 340), (790, 450), 'TRONCO ERETO', GREEN, 'ok'))
        if sc == 'erro':
            xs = pop(t, 32.32, 0.3) * fade(t, 32.32, 35.5, 0.01, 0.2)
            overlay.append(big_x(800, 600, xs, min(1, xs)))
            overlay.append(callout(t, 33.6, 35.5, S(150, 432), (300, 600), 'LOMBAR ARQUEADA', RED))
        if sc == 'sem3' and t > 37.28:
            s = pop(t, 37.28, 0.32) * fade(t, 37.28, 39.45, 0.01, 0.2)
            if s > 0:
                overlay.append(f'<g transform="translate(330,440) scale({0.8*s:.3f}) rotate({-4+2*math.sin(t*3):.1f})"><text x="0" y="40" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="150" fill="{YELLOW}" stroke="{NAVY}" stroke-width="16" paint-order="stroke">2 × 10</text>'
                               f'<text x="0" y="100" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="40" fill="#FFF" stroke="{NAVY}" stroke-width="8" paint-order="stroke">SÉRIES  ×  REPETIÇÕES</text></g>')
        if sc == 'core':
            o = fade(t, 41.8, 42.75, 0.08, 0.2)
            sp = (t - 41.8) * 2.2
            overlay.append(stopwatch(820, 620, pop(t, 41.8), sp, o, '+ TEMPO'))
            overlay.append(callout(t, 43.36, 45.85, S(250, 400), (780, 560), 'ABDÔMEN', GREEN))
            overlay.append(callout(t, 44.68, 45.85, S(140, 360), (280, 560), 'COLUNA ESTÁVEL', GREEN, 'ok'))
        if sc == 'sem4':
            a, per, h = (47.18, 2.6, 1.0)
            x = (t - a) % per
            hold0 = 0.08 * per + 0.34 * (per - h)
            frac = clamp((x - hold0) / h) if t >= a else 0
            o = fade(t, 47.25, 50.1)
            ka = math.radians(p['coxa_f'])
            fx_, fy_ = cam.sc(pl.w(210 + 330 * math.sin(ka), 511 + 330 * math.cos(ka)))
            overlay.append(stopwatch(fx_ + 40, fy_ - 190, 0.8 * pop(t, 47.3), frac, o, '1s'))
            overlay.append(callout(t, 47.6, 50.1, S(500, 420) if False else cam.sc(pl.w(210 + 300 * math.sin(math.radians(p['coxa_f'])), 500 + 300 * math.cos(math.radians(p['coxa_f'])))), (330, 470), 'SEGURE NO ALTO', BLUEP))
        # contador de repetições
        cnt = None
        if sc in ('sem2',) and t >= 28.3:
            cnt = (min(done, 10), 10, 28.3, 31.45)
        if cnt:
            nn, tot, c0, c1 = cnt
            u3, k3, d3, blk3 = reps_at(t)
            bump = 0.0
            if blk3:
                a, per, h = blk3
                x = t - a - k3 * per
                tt = 0.08 * per + 0.34 * (per - h)
                bump = max(0, 1 - abs(x - tt) / 0.12) if x > tt - 0.01 else 0
            overlay.append(counter(880, 640, nn, tot, pop(t, c0), fade(t, c0, c1, 0.08, 0.15), bump=bump))

    # ----------------------------------------------------------- pelve estável (em pé, de lado, como a referência)
    elif sc == 'pelve':
        p = dict(STAND)
        p['tronco'] += 0.8 * br
        g = e_back(win(t, 53.5, 53.85), 1.4) - e_io(win(t, 54.4, 54.8))  # mão vai ao quadril
        p['ombro_f'] = 8 + 4 * g
        p['cotovelo_f'] = 22 + 40 * g
        pl = Place(540, FLOOR, SCALE, 200, FL_LADO)
        world_back.append(f'<ellipse cx="{pl.w(215,0)[0]:.1f}" cy="{FLOOR+3:.1f}" rx="{120*SCALE:.0f}" ry="13" fill="#071640" opacity="0.35"/>')
        m = e_out(win(t, 53.44, 53.8))
        lvl = (f'{glow(200, 478, 120, 70, "#3BE08A", 0.6*m)}'
               f'<line x1="200" y1="478" x2="{200-170*m:.1f}" y2="478" stroke="#FFF" stroke-width="16" stroke-linecap="round"/>'
               f'<line x1="200" y1="478" x2="{200+170*m:.1f}" y2="478" stroke="#FFF" stroke-width="16" stroke-linecap="round"/>'
               f'<line x1="{200-170*m:.1f}" y1="478" x2="{200+170*m:.1f}" y2="478" stroke="{GREEN}" stroke-width="9" stroke-linecap="round"/>'
               f'<circle cx="200" cy="478" r="{12*m:.1f}" fill="{GREEN}" stroke="#FFF" stroke-width="4"/>') if m > 0 else ''
        world_back.append(f'<g transform="{pl.tf()}">{tia_inner("lado", p, "feliz", ab)}{lvl}</g>')
        cam = Cam(*pl.w(205, 560), 1.12 + 0.03 * e_io(win(t, 53.3, 54.9)))
        overlay.append(callout(t, 53.44, 54.85, cam.sc(pl.w(300, 478)), (800, 560), 'PELVE ESTÁVEL', GREEN, 'ok'))

    # ----------------------------------------------------------- costas: sobrecarga sai
    elif sc == 'costas':
        p = dict(T.POSE_FRENTE, ombro_e=14 + 2 * br, ombro_d=14 - 2 * br, cotovelo_e=6, cotovelo_d=6)
        pl = Place(540, FLOOR, SCALE, 200, FL_COSTAS)
        world_back.append(f'<ellipse cx="540" cy="{FLOOR+3:.1f}" rx="{120*SCALE:.0f}" ry="13" fill="#071640" opacity="0.35"/>')
        good = e_out(win(t, 57.62, 58.0))
        col = '#FF4A2A' if good < 0.5 else '#3BE08A'
        musc = ''.join(f'<g transform="translate({200+dx},{0})">' + striated(curve((0, 470), (dx * 0.1, 400), (0, 330), 16), lambda q: 8 + 5 * math.sin(math.pi * q), RED if good < 0.5 else GREEN, stripes=3) + '</g>' for dx in (-22, 22))
        wt = ''
        drop = win(t, 56.75, 57.08)
        if t < 57.62 + 0.05 and t > 56.7:
            wy = lerp(80, 405, e_in(drop)) + (6 * spring(t, 57.08, 1, 4, 7) if drop >= 1 else 0)
            wt = (f'<g transform="translate(200,{wy:.1f})"><path d="M-62,-6 Q-66,-66 0,-70 Q66,-66 62,-6 Q60,40 0,44 Q-60,40 -62,-6 Z" fill="{NAVY}" stroke="#FFF" stroke-width="5"/>'
                  f'<path d="M-30,-66 Q-32,-108 0,-108 Q32,-108 30,-66" fill="none" stroke="{NAVY}" stroke-width="16"/>'
                  f'<text x="0" y="16" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="40" fill="#FFF">20kg</text></g>')
        world_back.append(f'<g transform="{pl.tf()}">{tia_inner("costas", p, "feliz", None)}{glow(200, 410, 120, 120, col, 0.6*(0.8+0.2*math.sin(t*7)))}{musc}{wt}</g>')
        sq = 0.05 * spring(t, 57.08, 1, 3, 5)  # a Tia "afunda" com o peso
        pl.sq = sq
        cam = Cam(540, 840, 1.15 + 0.05 * e_io(win(t, 56.32, 59.5)), 0, 0)
        if 57.62 <= t < 58.3:  # puf!
            pu = win(t, 57.62, 58.3)
            cx_, cy_ = cam.sc(pl.w(200, 380))
            for i in range(8):
                a = i * math.pi / 4 + 0.3
                r = 40 + 120 * e_out(pu)
                overlay.append(f'<circle cx="{cx_+r*math.cos(a):.1f}" cy="{cy_+r*math.sin(a):.1f}" r="{(46-30*pu):.1f}" fill="#FFFFFF" opacity="{0.9*(1-pu):.3f}"/>')
        overlay.append(callout(t, 57.08, 57.6, cam.sc(pl.w(200, 405)), (300, 560), 'SOBRECARGA', RED))
        overlay.append(callout(t, 57.7, 59.5, cam.sc(pl.w(200, 405)), (760, 560), 'COSTAS LEVES', GREEN, 'ok'))

    # ----------------------------------------------------------- CTA
    elif sc == 'cta':
        p = dict(T.POSE_FRENTE)
        flex = e_back(win(t, 62.9, 63.35), 1.6)
        pulse = 8 * math.sin(2 * math.pi * (t - 63.35) / 0.58) * clamp((t - 63.35) * 3) if t > 63.35 else 0
        gest = e_back(win(t, 60.2, 60.6), 1.4) - e_io(win(t, 61.6, 62.0))
        p['ombro_e'] = lerp(10 - 2 * br + 40 * gest, 92, flex)
        p['cotovelo_e'] = lerp(-4 + 60 * gest, 92 + pulse, flex)
        p['ombro_d'] = lerp(10 + 2 * br, 92, flex)
        p['cotovelo_d'] = lerp(-4, 92 + pulse, flex)
        expr = 'feliz'
        pl = Place(540, FLOOR, SCALE, 200, FL_FRENTE)
        world_back.append(f'<ellipse cx="540" cy="{FLOOR+3:.1f}" rx="{120*SCALE:.0f}" ry="13" fill="#071640" opacity="0.35"/>')
        world_back.append(f'<g transform="{pl.tf()}">{tia_inner("frente", p, expr, ab)}</g>')
        # câmera: começa fechada no tronco e abre até corpo inteiro; no "me siga" aproxima no bíceps
        zo = e_io(win(t, 59.55, 62.2))
        torso = pl.w(200, 285)
        full = (540, 870)
        fx, fy, z = lerp(torso[0], full[0], zo), lerp(torso[1], full[1], zo), lerp(2.3, 1.0, zo)
        zi = e_back(win(t, 62.98, 63.55), 1.2)
        tf2 = pl.w(200, 250)
        fx, fy, z = lerp(fx, tf2[0], zi), lerp(fy, tf2[1], zi), lerp(z, 1.55, zi)
        cam = Cam(fx, fy, z + 0.01 * math.sin(t * 1.3))
        s = pop(t, 59.7, 0.35)
        overlay.append(pill(540, 196, 'SIGA A TIA NASTÁCIA', YELLOW, s, 1, 48, fg=NAVY, border='#FFFFFF', bw=6, weight=900))
        if t > 62.98:  # confete
            rnd = random.Random(7)
            for i in range(90):
                vx = rnd.uniform(-900, 900)
                vy = rnd.uniform(-1500, -500)
                tt = t - 62.98 - rnd.uniform(0, 0.15)
                if tt < 0:
                    continue
                x = 540 + vx * tt * 0.75
                y = 900 + vy * tt + 900 * tt * tt
                if y > 2000:
                    continue
                rot = rnd.uniform(0, 360) + 500 * tt
                c = rnd.choice([YELLOW, RED, GREEN, '#FFFFFF', ORANGE, '#5DA6FF'])
                overlay.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="18" height="10" fill="{c}" transform="rotate({rot:.1f},{x:.1f},{y:.1f})" opacity="{clamp(3-tt*0.6):.2f}"/>')

    # ======================================= HUD fixo (tela)
    hud = []
    if 6.12 <= t < 50.12:
        hide = max(fade(t, 19.78, 22.6, 0.12, 0.25), fade(t, 31.45, 35.62, 0.12, 0.2), fade(t, 42.75, 45.9, 0.12, 0.2))
        hud.append(pill(540, 172, 'Perna Sobre a Garrafa', '#FFFFFF', pop(t, 6.12, 0.3), 1 - hide, 40, fg='#111', border='#111', bw=3, weight=700))
    wk = week_info(t)
    # calendário: desafio 30 dias (hook) -> dia de cada semana -> dia 30 no resultado
    cal = None
    if 3.26 <= t < 6.12:
        cal = (str(int(round(lerp(1, 30, e_io(win(t, 3.3, 4.45)))))), 4.45, 'DIAS')
    elif wk:
        starts = {1: 6.12, 2: 26.4, 3: 35.62, 4: 45.9}
        cal = (str(wk[1]), starts[wk[0]], 'DIA')
    elif 50.12 <= t < 56.32:
        cal = ('30', 50.12, 'DIA')
    if cal:
        num, t0, lab = cal
        fl = win(t, t0, t0 + 0.3) if t0 > 6 else 0
        flip = fl if fl < 1 else 0
        sc_ = pop(t, t0, 0.3) if t0 in (4.45,) else 1.0
        if t0 == 4.45:  # entra com pop, conta os dias e bate no 30
            sc_ = pop(t, 3.26, 0.3) * (1 + 0.35 * math.exp(-8 * max(0, t - 4.45)) * (t >= 4.45))
        hud.append(calendar(900, 340, num, flip, sc_, lab))
    if wk:
        starts = {1: 6.12, 2: 26.4, 3: 35.62, 4: 45.9}
        s = pop(t, starts[wk[0]], 0.3)
        hud.append(pill(190, 300, f'SEMANA {wk[0]}', WEEK, s, 1, 40))
    # número gigante da semana atrás da Tia
    big = ''
    if wk:
        big = (f'<text x="540" y="860" text-anchor="middle" font-family="Rubik" font-weight="900" font-size="560" fill="#FFFFFF" opacity="0.13">{wk[0]}</text>')

    # ======================================= legenda palavra a palavra
    cap = ''
    cw = None
    for i, (ws, we, w) in enumerate(CTX.words):
        if t + 1e-6 >= ws:
            cw = i
    if cw is not None:
        ws, we, w = CTX.words[cw]
        txt = w[:1].upper() + w[1:]
        key = w.lower() in KW
        tw = text_w(txt, 65.3)
        pw, ph = tw + 48, 76
        s = lerp(0.9, 1.0, e_out(win(t, ws, ws + 0.1)))
        cap = (f'<g transform="translate(540,1398) scale({s:.3f})"><rect x="{-pw/2:.1f}" y="{-ph/2+6}" width="{pw:.1f}" height="{ph}" rx="14" fill="#000" opacity="0.15"/>'
               f'<rect x="{-pw/2:.1f}" y="{-ph/2}" width="{pw:.1f}" height="{ph}" rx="14" fill="#FFFFFF"/>'
               f'<text x="0" y="23" text-anchor="middle" font-family="Rubik" font-weight="800" font-size="65.3" fill="{ORANGE if key else "#1F2730"}">{txt}</text></g>')

    # tremor de câmera em impactos
    shake = 0.0
    for t0, a in ((0.0, 10), (4.45, 12), (32.32, 18), (57.08, 12)):
        if t0 <= t < t0 + 0.45:
            shake += a * math.exp(-9 * (t - t0)) * math.sin(70 * (t - t0))
    cam.sx += shake
    cam.sy += 0.6 * shake

    bg = ('<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient></defs>'
          '<rect width="1080" height="1920" fill="url(#bg)"/>')
    ground = (f'<rect x="-4000" y="{FLOOR:.0f}" width="9000" height="6000" fill="#1A4BAE"/>'
              f'<rect x="-4000" y="{FLOOR-4:.0f}" width="9000" height="12" rx="6" fill="#0E2C78"/>'
              f'<rect x="-4000" y="{FLOOR-4:.0f}" width="9000" height="3" fill="#3C74DA"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{bg}'
           f'<g transform="{cam.tf()}">{ground}</g>{big}'
           f'<g transform="{cam.tf()}">{"".join(world_back)}{"".join(world_front)}</g>'
           f'{"".join(overlay)}{"".join(hud)}{cap}</svg>')
    return svg


def rasterize(n):
    svg = render_frame(n)
    return subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-f', 'png'], input=svg.encode(),
                          capture_output=True, check=True).stdout


def init_worker(words, mouth):
    CTX.words, CTX.mouth = words, mouth


# ======================= SOM: TRILHA + EFEITOS =======================
def synth_music(dur):
    """lo-fi pop leve a 103 BPM em Si bemol (Bb–Gm–Eb–F): piano elétrico, baixo, kick suave, palmas e shaker."""
    rng = np.random.default_rng(3)
    n = int(dur * SR)
    L = np.zeros(n)
    R = np.zeros(n)
    bpm = 103
    beat = 60 / bpm
    f = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [[58, 62, 65, 69], [55, 58, 62, 65], [51, 55, 58, 62], [53, 57, 60, 63]]  # Bbmaj7 Gm7 Ebmaj7 F7
    roots = [46, 43, 39, 41]

    def add(sig, t0, pan=0.0, g=1.0):
        i = int(t0 * SR)
        if i >= n:
            return
        sig = sig[:n - i]
        L[i:i + len(sig)] += sig * g * (1 - pan) * 0.5 * 2 ** 0.5
        R[i:i + len(sig)] += sig * g * (1 + pan) * 0.5 * 2 ** 0.5

    def epiano(m, d):
        tt = np.arange(int(d * SR)) / SR
        fr = f(m)
        env = np.exp(-tt * 2.6) * np.minimum(1, tt / 0.006)
        s = np.sin(2 * np.pi * fr * tt + 0.6 * np.exp(-tt * 6) * np.sin(2 * np.pi * fr * 2 * tt))
        s += 0.18 * np.sin(2 * np.pi * fr * 3 * tt) * np.exp(-tt * 5)
        return s * env

    def pluck(m, d):
        tt = np.arange(int(d * SR)) / SR
        fr = f(m)
        return (np.sin(2 * np.pi * fr * tt) + 0.3 * np.sin(4 * np.pi * fr * tt)) * np.exp(-tt * 7) * np.minimum(1, tt / 0.003)

    def bass(m, d):
        tt = np.arange(int(d * SR)) / SR
        return np.tanh(1.6 * np.sin(2 * np.pi * f(m) * tt)) * np.exp(-tt * 1.8) * np.minimum(1, tt / 0.01)

    def kick():
        tt = np.arange(int(0.35 * SR)) / SR
        ph = 2 * np.pi * np.cumsum(48 + 90 * np.exp(-tt * 30)) / SR
        return np.sin(ph) * np.exp(-tt * 9)

    def noise_hit(d, dec, lo, hi):
        x = rng.standard_normal(int(d * SR))
        F = np.fft.rfft(x)
        fr = np.fft.rfftfreq(len(x), 1 / SR)
        F[(fr < lo) | (fr > hi)] = 0
        x = np.fft.irfft(F, len(x))
        x /= np.max(np.abs(x)) + 1e-9
        return x * np.exp(-np.arange(len(x)) / SR * dec)

    clap = noise_hit(0.25, 22, 900, 5000)
    shk = noise_hit(0.08, 60, 5000, 12000)
    k = kick()
    mel = [70, None, 72, 74, None, 77, 74, None, 72, None, 70, 69, None, 65, None, None]
    bar = 4 * beat
    nb = int(dur / bar) + 1
    for b in range(nb):
        t0 = b * bar
        ci = b % 4
        for bt in (0, 1.5, 2.5):  # acordes sincopados
            for j, m in enumerate(chords[ci]):
                add(epiano(m, 1.6), t0 + bt * beat + j * 0.008, pan=-0.3 + 0.2 * j, g=0.11)
        add(bass(roots[ci], beat * 1.4), t0, g=0.32)
        add(bass(roots[ci], beat * 0.9), t0 + 2.5 * beat, g=0.26)
        add(bass(roots[ci] + 7, beat * 0.6), t0 + 3.5 * beat, g=0.2)
        add(k, t0, g=0.42)
        add(k, t0 + 2 * beat, g=0.36)
        add(k, t0 + 2.75 * beat, g=0.2)
        add(clap, t0 + beat, pan=0.1, g=0.16)
        add(clap, t0 + 3 * beat, pan=0.1, g=0.16)
        for s8 in range(8):
            add(shk, t0 + s8 * beat / 2, pan=0.45, g=0.07 if s8 % 2 else 0.04)
        if b % 2 == 1:  # frase de marimba bem discreta a cada 2 compassos
            for s16, m in enumerate(mel):
                if m:
                    add(pluck(m + (0 if ci != 2 else -2), 0.5), t0 + s16 * beat / 4, pan=0.35, g=0.05)
    mus = np.stack([L, R], 1)
    # agudos suaves (passa-baixa leve)
    for c in range(2):
        F = np.fft.rfft(mus[:, c])
        fr = np.fft.rfftfreq(n, 1 / SR)
        F *= 1 / np.sqrt(1 + (fr / 6500) ** 4)
        mus[:, c] = np.fft.irfft(F, n)
    fi = np.minimum(1, np.arange(n) / (0.3 * SR))
    fo = np.minimum(1, (n - np.arange(n)) / (0.5 * SR))
    return mus * (fi * fo)[:, None]


def sfx_bank():
    rng = np.random.default_rng(11)
    tt = lambda d: np.arange(int(d * SR)) / SR

    def bp(x, lo, hi):
        F = np.fft.rfft(x)
        fr = np.fft.rfftfreq(len(x), 1 / SR)
        F[(fr < lo) | (fr > hi)] = 0
        return np.fft.irfft(F, len(x))

    def norm(x):
        return x / (np.max(np.abs(x)) + 1e-9)

    def sweep(f0, f1, d, dec=0.0, kind='sin'):
        t = tt(d)
        fr = f0 * (f1 / f0) ** (t / d)
        ph = 2 * np.pi * np.cumsum(fr) / SR
        s = np.sin(ph) if kind == 'sin' else np.sign(np.sin(ph)) * 0.5
        return s * np.exp(-t * dec)

    B = {}
    t = tt(0.9)
    B['boom'] = norm(sweep(110, 38, 0.9, 4.5) + 0.4 * bp(rng.standard_normal(len(t)), 40, 400) * np.exp(-t * 14))
    t = tt(0.12)
    B['pop'] = norm(sweep(380, 900, 0.12, 30) * np.minimum(1, t / 0.002))
    t = tt(0.45)
    w = bp(rng.standard_normal(len(t)), 500, 6000) * np.sin(np.pi * t / 0.45) ** 2
    B['whoosh'] = norm(w)
    B['whoosh_lo'] = norm(bp(rng.standard_normal(len(t)), 200, 2500) * np.sin(np.pi * t / 0.45) ** 2)

    def ding(f0, d=1.0):
        t = tt(d)
        return norm(sum(a * np.sin(2 * np.pi * f0 * m * t) * np.exp(-t * dd) for a, m, dd in ((1, 1, 4), (.4, 2.01, 6), (.25, 3.0, 9), (.12, 4.2, 12))) * np.minimum(1, t / 0.002))
    B['ding'] = ding(1568)
    B['ding2'] = ding(1760)
    B['ding3'] = ding(2093)
    B['ding_lo'] = ding(1175)
    t = tt(0.5)
    B['buzzer'] = norm(bp(np.sign(np.sin(2 * np.pi * 155 * t)) + np.sign(np.sin(2 * np.pi * 160 * t)), 80, 2500) * np.minimum(1, t / 0.01) * np.minimum(1, (0.5 - t) / 0.05))
    t = tt(0.55)
    fr = 900 * np.exp(-((t - 0.18) / 0.16) ** 2) + 200 + 600 * np.sin(np.pi * t / 0.55)
    scratch = bp(rng.standard_normal(len(t)), 300, 4000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * np.cumsum(fr / 400) / SR * 40)))
    B['scratch'] = norm(scratch * np.exp(-t * 2.5) + 0.5 * sweep(1200, 180, 0.55, 3, 'sq'))
    t = tt(0.32)
    flip = bp(rng.standard_normal(len(t)), 1500, 9000) * np.exp(-((t - 0.06) / 0.04) ** 2) + 0.6 * bp(rng.standard_normal(len(t)), 800, 5000) * np.exp(-((t - 0.17) / 0.03) ** 2)
    B['flip'] = norm(flip)
    t = tt(0.06)
    B['click'] = norm(bp(rng.standard_normal(len(t)), 2000, 9000) * np.exp(-t * 120))
    B['tick'] = norm(np.sin(2 * np.pi * 2600 * t) * np.exp(-t * 160))
    B['tock'] = norm(np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 160))
    t = tt(0.5)
    B['fall'] = norm(sweep(1800, 500, 0.5) * np.minimum(1, t / 0.03) * 0.6)
    t = tt(0.4)
    B['thud'] = norm(sweep(150, 45, 0.4, 12) + 0.6 * bp(rng.standard_normal(len(t)), 60, 600) * np.exp(-t * 30))
    t = tt(0.6)
    B['boing'] = norm(np.sin(2 * np.pi * np.cumsum(260 + 90 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 3)) / SR) * np.exp(-t * 4))
    t = tt(0.25)
    B['plip'] = norm(sweep(900, 1900, 0.25, 18))
    t = tt(0.9)
    B['shimmer'] = norm(sum(np.sin(2 * np.pi * (2000 + 400 * k) * t + k) * np.exp(-((t - 0.1 * k) / 0.12) ** 2) for k in range(7)) * np.exp(-t * 2))
    t = tt(0.6)
    B['sizzle'] = norm(bp(rng.standard_normal(len(t)), 3000, 10000) * (0.5 + 0.5 * rng.random(len(t))) * np.sin(np.pi * t / 0.6))
    t = tt(0.45)
    B['poof'] = norm(bp(rng.standard_normal(len(t)), 150, 3000) * np.exp(-t * 9) * np.minimum(1, t / 0.01))
    t = tt(0.9)
    B['riser'] = norm(sweep(300, 1400, 0.9) * (t / 0.9) ** 2 + 0.3 * bp(rng.standard_normal(len(t)), 2000, 8000) * (t / 0.9) ** 3)
    # fanfarra curta (arpejo Bb maior)
    fan = np.zeros(int(1.3 * SR))
    for i, m in enumerate([58, 62, 65, 70]):
        s = sum(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * h * tt(1.3 - i * 0.09)) / h for h in (1, 2, 3, 4)) * np.exp(-tt(1.3 - i * 0.09) * 2.5)
        fan[int(i * 0.09 * SR):] += s[:len(fan) - int(i * 0.09 * SR)] * (0.6 if i < 3 else 1)
    B['fanfare'] = norm(fan)
    t = tt(0.35)
    B['confetti'] = norm(bp(rng.standard_normal(len(t)), 1000, 8000) * np.exp(-t * 14) + 0.5 * sweep(200, 60, 0.35, 12))
    t = tt(0.3)
    B['swish'] = norm(bp(rng.standard_normal(len(t)), 900, 5000) * np.sin(np.pi * t / 0.3) ** 3)
    return B


SFX = [  # (tempo, nome, ganho dB relativo ao nível de efeitos)
    (0.0, 'boom', 0), (0.12, 'pop', -3), (0.34, 'pop', -3), (0.56, 'pop', -3),
    (1.18, 'sizzle', -6), (2.1, 'whoosh', -1), (3.26, 'swish', -4), (4.45, 'thud', -2), (4.5, 'ding', -5), (3.3, 'tick', -8), (3.55, 'tock', -8), (3.8, 'tick', -8), (4.05, 'tock', -8), (4.25, 'tick', -8),
    (6.12, 'flip', -2), (6.14, 'swish', -6), (7.6, 'swish', -10), (13.92, 'whoosh', -3),
    (8.78, 'boing', -9), (10.36, 'pop', -4), (12.6, 'ding_lo', -4), (14.42, 'boing', -4), (14.45, 'pop', -6),
    (19.78, 'whoosh', -2), (21.3, 'shimmer', -6), (21.32, 'pop', -4), (23.66, 'swish', -5), (25.0, 'ding', -4),
    (26.4, 'flip', -2), (26.42, 'swish', -6), (29.9, 'ding2', -4), (31.45, 'scratch', -1), (32.32, 'buzzer', -3),
    (33.6, 'sizzle', -7), (35.62, 'flip', -2), (35.64, 'swish', -6), (37.28, 'ding3', -3), (37.3, 'shimmer', -8),
    (39.7, 'plip', -8), (40.12, 'plip', -8), (40.55, 'plip', -8), (41.0, 'plip', -9),
    (42.8, 'whoosh', -3), (43.36, 'shimmer', -6), (44.68, 'ding', -4),
    (45.9, 'flip', -2), (45.92, 'swish', -6), (47.18, 'riser', -8), (48.9, 'ding2', -3),
    (50.12, 'whoosh_lo', -3), (50.3, 'shimmer', -6), (52.14, 'ding_lo', -3), (53.3, 'swish', -4), (53.44, 'ding', -3), (54.9, 'swish', -5), (54.96, 'ding2', -3),
    (56.32, 'swish', -3), (56.75, 'fall', -8), (57.08, 'thud', 0), (57.62, 'poof', -2), (57.7, 'shimmer', -5),
    (59.55, 'whoosh_lo', -3), (59.7, 'pop', -4), (62.98, 'confetti', -2), (63.0, 'fanfare', -4), (63.0, 'whoosh', -6),
]


def rep_clicks():
    out = []
    for c0, c1, a, p, h in ((17.32, 19.78, 13.92, 1.15, 0), (28.3, 31.45, 27.9, 1.15, 0), (37.9, 39.45, 35.9, 1.25, 0)):
        k = 0
        while True:
            tt = a + k * p + 0.08 * p + 0.34 * (p - h)
            if tt > c1:
                break
            if tt >= c0:
                out.append((tt, 'click', -3))
            k += 1
    # tique-taque do cronômetro
    for i in range(6):
        out.append((41.8 + i * 0.16, 'tick' if i % 2 == 0 else 'tock', -6))
    a, p, h = 47.18, 2.6, 1.0
    t0 = a + 0.08 * p + 0.34 * (p - h)
    for i in range(4):
        out.append((t0 + i * 0.25, 'tick' if i % 2 == 0 else 'tock', -5))
    # swish leve de perna em cada repetição (bem baixo)
    for a, b, p, h in REPS:
        k = 0
        while a + k * p < b:
            out.append((a + k * p + 0.08 * p, 'swish', -16))
            k += 1
    return out


def mix_audio(voice, dur, out_wav):
    import pyloudnorm as pyln
    meter = pyln.Meter(SR)
    n = int(dur * SR)
    v = np.zeros(n)
    v[:len(voice)] = voice[:n]
    vl = meter.integrated_loudness(v[:len(voice)])
    mus = synth_music(dur)
    ml = meter.integrated_loudness(mus)
    mus *= 10 ** (((vl - 14) - ml) / 20)  # música 14 dB abaixo da voz
    B = sfx_bank()
    fx = np.zeros((n, 2))
    vpk = np.max(np.abs(v))
    base = vpk * 10 ** (-9 / 20)  # pico dos efeitos ~9 dB abaixo do pico da voz (~12–15 LU abaixo em loudness)
    for t0, name, g in SFX + rep_clicks():
        s = B[name] * base * 10 ** (g / 20)
        i = int(t0 * SR)
        m = min(len(s), n - i)
        if m <= 0:
            continue
        pan = 0.15 * math.sin(t0 * 3.1)
        fx[i:i + m, 0] += s[:m] * (1 - pan)
        fx[i:i + m, 1] += s[:m] * (1 + pan)
    mix = np.stack([v, v], 1) + mus + fx
    end = np.minimum(1, (n - np.arange(n)) / (0.2 * SR))
    mix *= end[:, None]
    gl = meter.integrated_loudness(mix)
    mix *= 10 ** ((-14 - gl) / 20)
    # limitador suave para pico real <= -1 dBTP (checagem com sobreamostragem 4x)
    lim = 10 ** (-1.8 / 20)
    for _ in range(4):
        up = np.stack([np.interp(np.arange(n * 4) / 4, np.arange(n), mix[:, c]) for c in range(2)], 1)
        pk = np.max(np.abs(up))
        if pk <= lim:
            break
        a = np.abs(mix).max(1)
        g = np.where(a > lim * 0.8, (lim * 0.8 + (lim * 0.2) * np.tanh((a - lim * 0.8) / (lim * 0.2))) / np.maximum(a, 1e-9), 1)
        g = np.minimum.accumulate(np.concatenate([g, [1]]))[:-1] if False else g
        gs = np.convolve(g, np.ones(96) / 96, 'same')
        mix *= np.minimum(g, gs)[:, None]
        mix *= 10 ** ((-14 - meter.integrated_loudness(mix)) / 20)
    import wave
    pcm = (np.clip(mix, -1, 1) * 32767).astype('<i2')
    with wave.open(out_wav, 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f'voz {vl:.1f} LUFS | música {meter.integrated_loudness(mus):.1f} LUFS | final {meter.integrated_loudness(mix):.1f} LUFS')


# ======================= MAIN =======================
def main():
    mp3, wjson, out = sys.argv[1:4]
    voice = load_voice(mp3)
    db = envelope(voice)
    words = load_words(wjson, db)
    dur = words[-1][1] + 1.15
    nfr = int(math.ceil(dur * FPS))
    mouth = mouth_track(db, nfr)
    init_worker(words, mouth)
    if '--frames' in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
        for tt in ts:
            n = int(round(tt * FPS))
            png = rasterize(n)
            open(os.path.join(os.path.dirname(out), f'f_{tt:05.2f}.png'), 'wb').write(png)
        return
    tmp = out + '.tmp'
    os.makedirs(tmp, exist_ok=True)
    wav = os.path.join(tmp, 'mix.wav')
    mix_audio(voice, nfr / FPS, wav)
    json.dump(words, open(os.path.join(tmp, 'words_final.json'), 'w'), ensure_ascii=False)
    vid = os.path.join(tmp, 'video.mp4')
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'png', '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', str(FPS), vid],
                          stdin=subprocess.PIPE)
    with Pool(os.cpu_count(), initializer=init_worker, initargs=(words, mouth)) as pool:
        for i, png in enumerate(pool.imap(rasterize, range(nfr), chunksize=4)):
            ff.stdin.write(png)
            if i % 150 == 0:
                print(f'quadro {i}/{nfr}', flush=True)
    ff.stdin.close()
    ff.wait()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
                    '-shortest', '-movflags', '+faststart', out], check=True)
    print('ok', out)


if __name__ == '__main__':
    main()
