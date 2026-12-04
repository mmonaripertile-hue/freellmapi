# Tia Nastácia — "A ordem importa" (diabetes) — script único: áudio, música, SFX, quadros e render
import sys, os, json, math, subprocess, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tia_nastacia as TN
from PIL import ImageFont

W, H, FPS, SR = 1080, 1920, 30, 48000
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
_fc = {}
def tw(txt, size):
    if size not in _fc: _fc[size] = ImageFont.truetype(FONT, size)
    return _fc[size].getlength(txt)

# ---------------------------------------------------------------- áudio da voz
def load_f32(path, ch=1):
    raw = subprocess.run(['ffmpeg','-v','error','-i',path,'-f','f32le','-ac',str(ch),'-ar',str(SR),'-'],capture_output=True).stdout
    a = np.frombuffer(raw, np.float32).copy()
    return a if ch == 1 else a.reshape(-1, ch)
VOZ = load_f32(os.path.join(HERE, 'voz_trim.wav'))
VDUR = len(VOZ) / SR
DUR = VDUR + 1.0
NF = int(DUR * FPS)

# palavras
WORDS = json.load(open(os.path.join(HERE, 'words.json')))
FIX = {'diadetes': 'diabetes', 'nastásia': 'Nastácia', 'três': '3', 'quatro': '4'}
merged = []
for w, s, e in WORDS:
    if w.startswith('-') and merged:
        merged[-1][0] += w; merged[-1][2] = e
    else:
        merged.append([w, s, e])
KEY = {'diabetes','arroz','salada','diferença','amido','glicose','açúcar','sangue','fibras','retardar','absorção',
       'calorias','pico','menor','recém-preparado','requentado','anterior','geladeira','esfria','resistente','benefício',
       'permanece','batata','macarrão','suco','inteira','3','4','fruta','saciedade','ordem','nastácia','subir',
       'rapidamente','como','besteira'}
CAPS = []
for w, s, e in merged:
    core = w.strip('.,?!')
    low = core.lower()
    core = FIX.get(low, core)
    title = '-'.join(p[:1].upper() + p[1:] for p in core.split('-'))
    CAPS.append((title, s, e, core.lower() in KEY))

# envelope -> boca (usa as expressões já existentes: "falando" / "feliz")
hop = SR // FPS
nfr = len(VOZ) // hop + 1
rms = np.array([np.sqrt(np.mean(VOZ[i*hop:(i+1)*hop]**2) + 1e-12) for i in range(nfr)])
db = 20*np.log10(rms/rms.max())
op = db > -28
for i in range(2, nfr-2):
    if op[i] and rms[i] < 0.62*max(rms[i-2], rms[i+2]) and rms[i] < rms[i-1] and rms[i] <= rms[i+1]:
        op[i] = False   # vale entre sílabas fecha a boca
# runs mínimos de 2 quadros
for i in range(1, nfr-1):
    if op[i] != op[i-1] and op[i] != op[i+1]: op[i] = op[i-1]
def mouth_open(T):
    i = int(T*FPS)
    return bool(op[i]) if 0 <= i < nfr else False

# ---------------------------------------------------------------- easing
def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def smooth(x): x = clamp(x); return x*x*(3-2*x)
def eo_cubic(x): x = clamp(x); return 1-(1-x)**3
def ei_cubic(x): x = clamp(x); return x**3
def eio_cubic(x): x = clamp(x); return 4*x**3 if x < .5 else 1-(-2*x+2)**3/2
def eo_back(x, s=1.9): x = clamp(x); return 1+(s+1)*(x-1)**3+s*(x-1)**2
def eio_back(x, s=1.1):
    x = clamp(x); c2 = s*1.525
    return ((2*x)**2*((c2+1)*2*x-c2))/2 if x < .5 else ((2*x-2)**2*((c2+1)*(2*x-2)+c2)+2)/2
def lerp(a, b, t): return a+(b-a)*t
def rnd(i, k=0): return (math.sin(i*12.9898+k*78.233)*43758.5453) % 1.0
def sw(T, f, ph=0): return math.sin(2*math.pi*f*T+ph)

# ---------------------------------------------------------------- primitivas SVG
def g(c, x=0, y=0, s=1, o=1, r=0, sy=None):
    if o <= 0.001: return ''
    sc = f'{s:.4f}' if sy is None else f'{s:.4f},{sy:.4f}'
    return f'<g transform="translate({x:.1f},{y:.1f}) rotate({r:.2f}) scale({sc})" opacity="{clamp(o):.3f}">{c}</g>'
def pop(T, t0, t1=None, d=.38):
    if T < t0: return 0, 0
    s = eo_back((T-t0)/d); o = clamp((T-t0)/.12)
    if t1 is not None and T > t1: o *= clamp(1-(T-t1)/.22); s *= lerp(1, .9, clamp((T-t1)/.22))
    return s, o
def popg(c, x, y, T, t0, t1=None, base=1., d=.38):
    s, o = pop(T, t0, t1, d)
    return g(c, x, y, s*base, o) if o > 0 else ''
def text(x, y, t, size, fill, anchor='middle', weight=700, extra=''):
    t = t.replace('&', '&amp;')
    return f'<text x="{x:.1f}" y="{y+size*.36:.1f}" font-family="Inter" font-weight="{weight}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{t}</text>'
def pill(txt, color, size=40, tcol='#FFFFFF', border='#FFFFFF', bw=5):
    w = tw(txt, size)+56; h = size+32
    return (f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{color}" stroke="{border}" stroke-width="{bw}"/>'
            + text(0, 0, txt, size, tcol))
def label(txt, color, x, y, T, t0, t1=None, tcol='#FFFFFF', to=None, size=40):
    s, o = pop(T, t0, t1)
    if o <= 0: return ''
    ln = ''
    if to:
        k = eo_cubic((T-t0)/.3)
        ln = (f'<g opacity="{o:.2f}"><line x1="{x:.1f}" y1="{y:.1f}" x2="{lerp(x,to[0],k):.1f}" y2="{lerp(y,to[1],k):.1f}" stroke="#FFFFFF" stroke-width="4"/>'
              f'<circle cx="{to[0]}" cy="{to[1]}" r="{9*k:.1f}" fill="#FFFFFF"/></g>')
    return ln + g(pill(txt.upper(), color, size, tcol), x, y, s, o)
def hexa(r, fill='#FFC83B', stroke='#A87A08', sw_=4):
    pts = ' '.join(f'{r*math.cos(math.pi/3*k+math.pi/6):.1f},{r*math.sin(math.pi/3*k+math.pi/6):.1f}' for k in range(6))
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw_}" stroke-linejoin="round"/>'
def snow(r, col='#FFFFFF', w=5):
    s = ''
    for k in range(3):
        a = math.pi/3*k
        dx, dy = r*math.cos(a), r*math.sin(a)
        s += f'<line x1="{-dx:.1f}" y1="{-dy:.1f}" x2="{dx:.1f}" y2="{dy:.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>'
        for sg in (-1, 1):
            bx, by = sg*dx*.6, sg*dy*.6
            for b in (-1, 1):
                aa = a + b*math.pi/4 + (math.pi if sg < 0 else 0)
                s += f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx+r*.32*math.cos(aa):.1f}" y2="{by+r*.32*math.sin(aa):.1f}" stroke="{col}" stroke-width="{w*.8:.1f}" stroke-linecap="round"/>'
    return s
def check(r=40):
    return (f'<circle r="{r}" fill="#22AA64" stroke="#FFFFFF" stroke-width="6"/>'
            f'<path d="M{-r*.45:.1f},{r*.02:.1f} L{-r*.1:.1f},{r*.35:.1f} L{r*.48:.1f},{-r*.32:.1f}" fill="none" stroke="#FFFFFF" stroke-width="{r*.22:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')
def xmark(r=40):
    return (f'<circle r="{r}" fill="#E8263A" stroke="#FFFFFF" stroke-width="6"/>'
            f'<path d="M{-r*.36:.1f},{-r*.36:.1f} L{r*.36:.1f},{r*.36:.1f} M{r*.36:.1f},{-r*.36:.1f} L{-r*.36:.1f},{r*.36:.1f}" stroke="#FFFFFF" stroke-width="{r*.22:.1f}" stroke-linecap="round"/>')
def qmark(r, col):
    return f'<circle r="{r}" fill="{col}" stroke="#FFFFFF" stroke-width="5"/>' + text(0, 2, '?', int(r*1.3), '#FFFFFF')

# ---------------------------------------------------------------- objetos (azul/marinho + comida)
def table(x0, x1, y, floor):
    return (f'<rect x="{x0+30}" y="{y+20}" width="22" height="{floor-y-20}" fill="#0F2A6B"/>'
            f'<rect x="{x1-52}" y="{y+20}" width="22" height="{floor-y-20}" fill="#0F2A6B"/>'
            f'<rect x="{x0}" y="{y}" width="{x1-x0}" height="30" rx="8" fill="#16408F" stroke="#0A1C54" stroke-width="5"/>'
            f'<rect x="{x0+10}" y="{y+4}" width="{x1-x0-20}" height="7" rx="3" fill="#3A6FD8"/>')
def bowl(kind='arroz', T=0):
    s = ''
    if kind == 'arroz':
        s += '<path d="M-96,0 Q-90,-62 0,-70 Q90,-62 96,0 Z" fill="#FBFAF4" stroke="#C9C3B0" stroke-width="5"/>'
        for i in range(26):
            gx, gy = (rnd(i,1)-.5)*160, -rnd(i,2)*52*(1-abs(rnd(i,1)-.5)*1.2)-6
            s += f'<ellipse cx="{gx:.1f}" cy="{gy:.1f}" rx="9" ry="4.5" fill="#FFFFFF" stroke="#D8D2C0" stroke-width="2" transform="rotate({rnd(i,3)*180:.0f} {gx:.1f} {gy:.1f})"/>'
    elif kind == 'salada':
        for i, (cx, cy, r, c) in enumerate([(-60,-18,34,'#2E8B3E'),(50,-20,36,'#3DAA4C'),(-10,-44,40,'#4CC35A'),(-40,-50,28,'#7BD66B'),(36,-52,30,'#2E9E47'),(0,-16,34,'#5BBF4E')]):
            s += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{c}" stroke="#1E6B2C" stroke-width="4"/>'
            s += f'<path d="M{cx-r*.5},{cy} Q{cx},{cy-r*.3} {cx+r*.5},{cy}" fill="none" stroke="#1E6B2C" stroke-width="3"/>'
        for cx, cy in [(-30,-30),(26,-36),(60,-14)]:
            s += f'<circle cx="{cx}" cy="{cy}" r="13" fill="#E8263A" stroke="#9E1422" stroke-width="3"/><circle cx="{cx-4}" cy="{cy-4}" r="4" fill="#FF8A8A"/>'
    elif kind == 'misto':
        s += bowl('salada').replace('<path d="M-110','<path d="M-999')  # placeholder overwritten below
        s = ''
        s += '<path d="M-100,0 Q-96,-56 -10,-62 Q0,-30 -4,0 Z" fill="#FBFAF4" stroke="#C9C3B0" stroke-width="5"/>'
        for i, (cx, cy, r, c) in enumerate([(30,-20,30,'#3DAA4C'),(64,-30,26,'#2E8B3E'),(40,-48,26,'#4CC35A'),(80,-12,22,'#5BBF4E')]):
            s += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{c}" stroke="#1E6B2C" stroke-width="4"/>'
        s += '<circle cx="52" cy="-22" r="11" fill="#E8263A" stroke="#9E1422" stroke-width="3"/>'
    s += ('<path d="M-112,-4 Q-104,84 0,90 Q104,84 112,-4 Z" fill="#F4F1E8" stroke="#8C98B8" stroke-width="5" stroke-linejoin="round"/>'
          '<path d="M-104,22 Q0,36 104,22" fill="none" stroke="#2A69DF" stroke-width="9"/>'
          '<ellipse cx="-60" cy="40" rx="8" ry="20" fill="#FFFFFF" opacity=".8"/>'
          '<ellipse cx="0" cy="-4" rx="112" ry="10" fill="none" stroke="#8C98B8" stroke-width="5"/>')
    return s
def steam(T, n=3, h=120):
    s = ''
    for k in range(n):
        ph = (T*.7 + k/n) % 1.0
        x = (k-(n-1)/2)*46
        y0 = -40 - ph*h
        o = math.sin(ph*math.pi)*.85
        wob = 14
        s += (f'<path d="M{x:.1f},{y0:.1f} q{wob},-20 0,-40 q-{wob},-20 0,-40" fill="none" stroke="#FFFFFF" stroke-width="9" stroke-linecap="round" opacity="{o:.2f}" '
              f'transform="translate({sw(T,1.3,k)*6:.1f},0)"/>')
    return s
def pote(lid_col='#3FA7F5'):
    s = ('<rect x="-110" y="-70" width="220" height="140" rx="22" fill="#FFFFFF" fill-opacity=".35" stroke="#DDE8FF" stroke-width="6"/>'
         '<path d="M-96,-6 Q0,-40 96,-6 L96,52 Q96,58 90,58 L-90,58 Q-96,58 -96,52 Z" fill="#FBFAF4" stroke="#C9C3B0" stroke-width="3"/>')
    for i in range(18):
        gx, gy = (rnd(i,5)-.5)*170, 14+rnd(i,6)*36
        s += f'<ellipse cx="{gx:.1f}" cy="{gy:.1f}" rx="8" ry="4" fill="#FFFFFF" stroke="#D8D2C0" stroke-width="2"/>'
    s += (f'<rect x="-122" y="-96" width="244" height="34" rx="12" fill="{lid_col}" stroke="#0A1C54" stroke-width="5"/>'
          '<rect x="-80" y="-88" width="80" height="8" rx="4" fill="#FFFFFF" opacity=".55"/>'
          '<ellipse cx="-78" cy="0" rx="9" ry="34" fill="#FFFFFF" opacity=".55"/>')
    return s
def glass(fill=1.0, col='#FF9F1C'):
    hh = 260; top = -hh
    y_f = lerp(0, top+26, clamp(fill))
    s = (f'<clipPath id="gl{_cid()}"><path d="M-84,{top} L-66,0 L66,0 L84,{top} Z"/></clipPath>')
    cid = _last()
    s += (f'<path d="M-84,{top} L-66,0 L66,0 L84,{top} Z" fill="#FFFFFF" fill-opacity=".22"/>'
          f'<g clip-path="url(#{cid})"><rect x="-100" y="{y_f:.1f}" width="200" height="{-y_f+4:.1f}" fill="{col}"/>'
          f'<rect x="-100" y="{y_f:.1f}" width="200" height="12" fill="#FFC15A"/></g>'
          f'<path d="M-84,{top} L-66,0 L66,0 L84,{top} Z" fill="none" stroke="#FFFFFF" stroke-width="7" stroke-linejoin="round"/>'
          f'<path d="M-62,{top+30} L-50,-24" stroke="#FFFFFF" stroke-width="10" stroke-linecap="round" opacity=".7"/>')
    return s
_cc = [0]
def _cid(): _cc[0] += 1; return _cc[0]
def _last(): return f'gl{_cc[0]}'
def orange(r=70, rot=0):
    s = (f'<circle r="{r}" fill="#F7931E" stroke="#B95A06" stroke-width="5"/>'
         f'<circle r="{r*.82:.1f}" cx="{r*.08:.1f}" cy="{r*.08:.1f}" fill="#E07A10" opacity=".45"/>'
         f'<ellipse cx="{-r*.35:.1f}" cy="{-r*.38:.1f}" rx="{r*.22:.1f}" ry="{r*.13:.1f}" fill="#FFD08A" transform="rotate(-35 {-r*.35:.1f} {-r*.38:.1f})"/>')
    for i in range(7):
        a = rnd(i, 9)*6.28; d = r*.55*rnd(i, 8)
        s += f'<circle cx="{d*math.cos(a):.1f}" cy="{d*math.sin(a):.1f}" r="2.5" fill="#C96A0A"/>'
    s += (f'<path d="M0,{-r} q4,-14 0,-22" stroke="#6B3A10" stroke-width="6" stroke-linecap="round" fill="none"/>'
          f'<path d="M2,{-r-14} q30,-26 52,-8 q-26,20 -52,8 Z" fill="#3DAA4C" stroke="#1E6B2C" stroke-width="4"/>')
    return g(s, r=rot)
def orange_half(r=200, T=0, fib=1.0):
    s = f'<circle r="{r+14}" fill="#F7931E" stroke="#B95A06" stroke-width="7"/><circle r="{r}" fill="#FFE3A8"/>'
    for k in range(10):
        a0, a1 = 2*math.pi*k/10+.06, 2*math.pi*(k+1)/10-.06
        rr = r*.92
        s += (f'<path d="M{6*math.cos((a0+a1)/2):.1f},{6*math.sin((a0+a1)/2):.1f} L{rr*math.cos(a0):.1f},{rr*math.sin(a0):.1f} '
              f'A{rr},{rr} 0 0 1 {rr*math.cos(a1):.1f},{rr*math.sin(a1):.1f} Z" fill="#FFA62B" stroke="#FFF1CF" stroke-width="5"/>')
    if fib > 0:
        ff = ''
        for k in range(10):
            a = 2*math.pi*k/10
            ff += f'<path d="M0,0 L{r*.95*math.cos(a):.1f},{r*.95*math.sin(a):.1f}" stroke="#2FBF63" stroke-width="7" stroke-linecap="round"/>'
        for rr_ in (r*.38, r*.68):
            ff += f'<circle r="{rr_:.1f}" fill="none" stroke="#2FBF63" stroke-width="6" stroke-dasharray="18 10" transform="rotate({T*8:.1f})"/>'
        s += f'<g opacity="{fib:.2f}">{ff}</g>'
    s += '<circle r="10" fill="#FFF1CF"/>'
    return s
def potato():
    s = ('<path d="M-90,-10 Q-86,-62 -20,-64 Q60,-70 88,-24 Q104,22 54,48 Q-10,70 -60,44 Q-96,24 -90,-10 Z" fill="#C8914E" stroke="#7A4E1C" stroke-width="6"/>'
         '<ellipse cx="-30" cy="-34" rx="26" ry="10" fill="#E2B479" opacity=".8"/>')
    for cx, cy in [(-40,10),(10,-20),(40,18),(66,-14),(-10,30)]:
        s += f'<ellipse cx="{cx}" cy="{cy}" rx="6" ry="4" fill="#8C5A24"/>'
    return s
def pasta():
    s = ''
    for k in range(6):
        y = -14 - k*9
        s += f'<path d="M{-80+k*6},{y} q20,-22 40,0 t40,0 t40,0 t40,0" fill="none" stroke="#F3C94B" stroke-width="10" stroke-linecap="round"/>'
    s += bowl('none')
    return s
def fiber_icon():
    s = ''
    for k in range(5):
        s += f'<path d="M{-80},{-50+k*25} q40,-24 80,0 t80,0" fill="none" stroke="#2FBF63" stroke-width="9" stroke-linecap="round"/>'
    for k in range(4):
        s += f'<path d="M{-60+k*40},-70 q-20,60 0,140" fill="none" stroke="#1E9A4B" stroke-width="7" stroke-linecap="round"/>'
    return s
def chain(T, n=7, r=34, brk=0.0, ice=0.0, x_sp=62):
    s = ''
    pos = []
    for i in range(n):
        x = (i-(n-1)/2)*x_sp; y = math.sin(i*1.1)*10
        a = rnd(i, 4)*6.28
        d = brk*(140+rnd(i, 7)*120)
        x += math.cos(a)*d; y += math.sin(a)*d*.8 - brk*40
        pos.append((x, y))
    if brk < 1:
        for i in range(n-1):
            s += f'<line x1="{pos[i][0]:.1f}" y1="{pos[i][1]:.1f}" x2="{pos[i+1][0]:.1f}" y2="{pos[i+1][1]:.1f}" stroke="#FFFFFF" stroke-width="8" opacity="{1-brk:.2f}"/>'
    for i, (x, y) in enumerate(pos):
        fill = '#FFC83B' if ice < .5 else '#8FD8FF'
        stroke = '#A87A08' if ice < .5 else '#2F7FC0'
        if brk > 0:
            # rastros de velocidade
            s += f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x-(x/(abs(x)+1))*brk*60:.1f}" y2="{y+brk*30:.1f}" stroke="#FFFFFF" stroke-width="5" opacity="{.6*(1-brk*.5):.2f}" stroke-linecap="round"/>'
        s += g(hexa(r, fill, stroke), x, y, 1+.08*ice*sw(T, 2, i), r=brk*90*(rnd(i, 3)-.5))
    if ice > 0:
        w_ = (n-1)*x_sp+2*r+40
        s += (f'<rect x="{-w_/2:.1f}" y="{-r-30}" width="{w_:.1f}" height="{2*r+60}" rx="30" fill="#BFE9FF" fill-opacity="{.25*ice:.2f}" '
              f'stroke="#E6F7FF" stroke-width="6" stroke-dasharray="20 12" opacity="{ice:.2f}"/>')
        for k in range(3):
            s += g(snow(16, '#E6F7FF', 4), -w_/2+30+k*(w_-60)/2, -r-34, 1, ice, r=T*40)
    return s
def graph(w, h, T, curves, title='AÇÚCAR NO SANGUE'):
    s = (f'<rect x="0" y="0" width="{w}" height="{h}" rx="26" fill="#0A1C54" fill-opacity=".9" stroke="#6E9BFF" stroke-width="5"/>'
         + text(w/2, 40, title, 32, '#FFFFFF'))
    x0, y0, x1, y1 = 50, h-50, w-40, 90
    s += f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y0}" stroke="#6E9BFF" stroke-width="4"/><line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y1}" stroke="#6E9BFF" stroke-width="4"/>'
    for k in (1, 2, 3):
        yy = lerp(y0, y1, k/3.5)
        s += f'<line x1="{x0}" y1="{yy:.1f}" x2="{x1}" y2="{yy:.1f}" stroke="#2A4A9F" stroke-width="2" stroke-dasharray="10 10"/>'
    for c in curves:
        p = clamp((T-c['t0'])/c.get('d', 1.2))
        p = eio_cubic(p) if not c.get('fast') else max(.38, eo_cubic(p))
        if p <= 0: continue
        pk, tp, kk, col = c['peak'], c['tp'], c.get('k', 2.), c['col']
        pts = []
        N = 60
        for i in range(int(N*p)+1):
            u = i/N
            v = pk*((u/tp)**kk)*math.exp(kk*(1-u/tp)) if u > 0 else 0
            pts.append((lerp(x0, x1, u), lerp(y0, y1, v)))
        d = 'M' + ' L'.join(f'{a:.1f},{b:.1f}' for a, b in pts)
        s += f'<path d="{d}" fill="none" stroke="{col}" stroke-width="22" stroke-opacity=".25" stroke-linecap="round" stroke-linejoin="round"/>'
        s += f'<path d="{d}" fill="none" stroke="{col}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>'
        hx, hy = pts[-1]
        s += f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{12+3*sw(T,3):.1f}" fill="{col}" stroke="#FFFFFF" stroke-width="4"/>'
        if c.get('lab'):
            lw = tw(c['lab'], 26)+56
            s += g(pill(c['lab'], col, 26, '#FFFFFF', '#FFFFFF', 3), lerp(x0, x1, tp)+lw/2+26+c.get('lx', 0), lerp(y0, y1, pk)+c.get('ly', 0), 1, clamp((p-.6)/.3))
    return s
def vs_cards(T, t0, l_txt, l_col, l_icon, r_txt, r_col, r_icon, y=300):
    s = ''
    for k, (tx, col, ic, x) in enumerate([(l_txt, l_col, l_icon, 290), (r_txt, r_col, r_icon, 790)]):
        c = (f'<rect x="-215" y="-30" width="430" height="370" rx="28" fill="#0A1C54" stroke="#FFFFFF" stroke-width="6"/>'
             f'<rect x="-215" y="-30" width="430" height="92" rx="28" fill="{col}"/><rect x="-215" y="30" width="430" height="32" fill="{col}"/>'
             + text(0, 16, tx, 38 if tw(tx, 38) < 390 else 32, '#FFFFFF') + g(ic, 0, 215, .95))
        sc, o = pop(T, t0+k*.13, d=.42)
        s += g(c, x, y, sc, o)
    sc, o = pop(T, t0+.3, d=.45)
    s += g('<circle r="58" fill="#FFC83B" stroke="#FFFFFF" stroke-width="7"/>' + text(0, 0, 'VS', 46, '#0A1C54'), 540, y+170, sc*(1+.05*sw(T, 2)), o)
    return s
def fridge(T, door):
    s = ('<rect x="-180" y="-860" width="360" height="860" rx="30" fill="#163C8C" stroke="#0A1C54" stroke-width="7"/>'
         '<rect x="-160" y="-840" width="320" height="820" rx="20" fill="#BFE6FF"/>'
         '<rect x="-160" y="-560" width="320" height="14" fill="#8EC4EA"/><rect x="-160" y="-300" width="320" height="14" fill="#8EC4EA"/>'
         '<rect x="-150" y="-840" width="300" height="60" fill="#FFFFFF" opacity=".5"/>')
    s += g(pote(), 0, -386, .95)
    s += g(bowl('none'), -60, -612, .5) + g(orange(36), 90, -600)
    for i in range(7):
        ph = (T*.25 + rnd(i, 3)) % 1
        s += g(snow(14, '#FFFFFF', 4), -130+rnd(i, 2)*260, -800+ph*720, 1, math.sin(ph*math.pi)*.9, r=T*60+i*20)
    dw = 360*(1-door)
    if dw > 4:
        s += (f'<rect x="{180-dw:.1f}" y="-860" width="{dw:.1f}" height="860" rx="26" fill="#1E4FB0" stroke="#0A1C54" stroke-width="7"/>'
              f'<rect x="{180-dw+dw*.1:.1f}" y="-700" width="16" height="200" rx="8" fill="#DDE8FF"/>'
              f'<rect x="{180-dw+12:.1f}" y="-840" width="{max(1,dw*.18):.1f}" height="800" rx="8" fill="#3A6FD8" opacity=".6"/>')
    else:
        pass
    if door > 0:
        dv = 120*door
        s += (f'<path d="M180,-860 L{180+dv:.1f},-830 L{180+dv:.1f},-30 L180,0 Z" fill="#1E4FB0" stroke="#0A1C54" stroke-width="7" stroke-linejoin="round"/>'
              f'<rect x="{180+dv*.4:.1f}" y="-640" width="12" height="160" rx="6" fill="#DDE8FF"/>')
    return s
def microwave(T, on, timer, done):
    s = ('<rect x="-210" y="-260" width="420" height="260" rx="22" fill="#163C8C" stroke="#0A1C54" stroke-width="7"/>'
         '<rect x="-186" y="-232" width="280" height="204" rx="14" fill="#0A1C54"/>')
    glow = on*(.75+.25*sw(T, 3))
    s += f'<rect x="-186" y="-232" width="280" height="204" rx="14" fill="#FFB347" opacity="{glow*.75:.2f}"/>'
    s += g(pote('#3FA7F5'), -46, -104, .62, 1, r=on*T*40 % 360 if on > .5 else 0, sy=.62)
    s += f'<rect x="-186" y="-232" width="280" height="204" rx="14" fill="none" stroke="#3A6FD8" stroke-width="6"/>'
    s += '<rect x="-180" y="-226" width="60" height="190" fill="#FFFFFF" opacity=".12"/>'
    s += (f'<rect x="112" y="-232" width="80" height="50" rx="8" fill="#06102F"/>' + text(152, -207, timer, 28, '#7CFF9E' if not done else '#FFC83B'))
    for k in range(3):
        s += f'<circle cx="152" cy="{-150+k*44}" r="13" fill="#3A6FD8" stroke="#0A1C54" stroke-width="3"/>'
    return s
def phone(T, scroll, xed):
    s = ('<rect x="-150" y="-280" width="300" height="560" rx="44" fill="#0B0B13" stroke="#FFFFFF" stroke-width="5"/>'
         '<rect x="-132" y="-256" width="264" height="512" rx="30" fill="#E9EEF7"/>'
         f'<clipPath id="ph{_cid()}"><rect x="-132" y="-256" width="264" height="512" rx="30"/></clipPath>')
    cid = f'ph{_cc[0]}'
    feed = ''
    for k in range(8):
        y = -240 + k*150 - (scroll % 150) - (scroll//150 % 1)*0
        feed += (f'<rect x="-116" y="{y:.1f}" width="232" height="132" rx="16" fill="#FFFFFF" stroke="#C9D2E6" stroke-width="3"/>'
                 f'<g transform="translate(-60,{y+66:.1f})">{trash(30)}</g>'
                 f'<rect x="-10" y="{y+40:.1f}" width="100" height="14" rx="7" fill="#C9D2E6"/><rect x="-10" y="{y+76:.1f}" width="70" height="14" rx="7" fill="#C9D2E6"/>')
    s += f'<g clip-path="url(#{cid})">{feed}</g><rect x="-40" y="-246" width="80" height="16" rx="8" fill="#0B0B13"/>'
    if xed > 0: s += g(xmark(90), 0, 0, eo_back(xed), clamp(xed*3))
    return s
def trash(r=30):
    return (f'<rect x="{-r*.7:.1f}" y="{-r*.6:.1f}" width="{r*1.4:.1f}" height="{r*1.5:.1f}" rx="6" fill="#8C98B8"/>'
            f'<rect x="{-r*.9:.1f}" y="{-r*.85:.1f}" width="{r*1.8:.1f}" height="{r*.3:.1f}" rx="4" fill="#5C6A90"/>'
            f'<line x1="{-r*.3:.1f}" y1="{-r*.3:.1f}" x2="{-r*.3:.1f}" y2="{r*.7:.1f}" stroke="#E9EEF7" stroke-width="4"/><line x1="{r*.3:.1f}" y1="{-r*.3:.1f}" x2="{r*.3:.1f}" y2="{r*.7:.1f}" stroke="#E9EEF7" stroke-width="4"/>')
def calendar(txt='ONTEM', flip=1.0):
    c = ('<rect x="-90" y="-90" width="180" height="180" rx="18" fill="#FFFFFF" stroke="#0A1C54" stroke-width="6"/>'
         '<rect x="-90" y="-90" width="180" height="56" rx="18" fill="#E8263A"/><rect x="-90" y="-52" width="180" height="18" fill="#E8263A"/>'
         + text(0, -62, 'DIA', 28, '#FFFFFF') + text(0, 26, txt, 40, '#0A1C54'))
    for x in (-50, 50):
        c += f'<rect x="{x-7}" y="-106" width="14" height="36" rx="7" fill="#0A1C54"/>'
    return g(c, 0, 0, 1, 1, sy=max(.02, abs(flip)))
def meter(T, lev, title='SACIEDADE'):
    w_ = 420
    return (f'<rect x="{-w_/2}" y="-40" width="{w_}" height="80" rx="40" fill="#0A1C54" stroke="#FFFFFF" stroke-width="5"/>'
            f'<rect x="{-w_/2+10}" y="-30" width="{(w_-20)*clamp(lev):.1f}" height="60" rx="30" fill="#22AA64"/>'
            + text(0, 0, title, 34, '#FFFFFF'))
def intestine(T, w, h, slow):
    s = (f'<rect x="0" y="0" width="{w}" height="{h}" rx="26" fill="#0A1C54" fill-opacity=".92" stroke="#6E9BFF" stroke-width="5"/>'
         f'<rect x="20" y="40" width="{w-40}" height="120" rx="20" fill="#B3202E"/>' + text(40, 66, 'SANGUE', 26, '#FFD7DC', 'start')
         + f'<rect x="20" y="{h-200}" width="{w-40}" height="180" rx="20" fill="#F08AA0"/>' + text(40, h-174, 'INTESTINO', 26, '#7A1E34', 'start'))
    for k in range(int((w-40)/40)):
        s += f'<path d="M{24+k*40},{h-200} q20,-30 40,0" fill="#F08AA0" stroke="#C85A74" stroke-width="3"/>'
    # parede
    s += f'<rect x="20" y="170" width="{w-40}" height="{h-380}" fill="#14306E"/>'
    yb, yi = 110, h-100
    dist_fast = 300*T
    dist = dist_fast - 230*(max(0, min(T, 18.2)-17.3)*.5 + max(0, T-18.2))
    for i in range(16):
        ph = rnd(i, 11)
        x = 40 + ((ph*(w-80) + dist*(.8+.4*rnd(i, 12))) % (w-80))
        u = (x-40)/(w-80)
        rise_k = lerp(1.0, .22, slow)
        rf = clamp((u - .15*rnd(i, 13))/.6)*rise_k
        y = lerp(yi + (rnd(i, 14)-.5)*70, yb + (rnd(i, 15)-.5)*50, eio_cubic(rf))
        o = clamp(u*8)*clamp((1-u)*8)
        s += g(hexa(17), x, y, 1, o, r=T*90*(1-slow*.7)+i*20)
    if slow > 0:
        mesh = ''
        for k in range(14):
            x0 = 30+k*(w-60)/13
            mesh += f'<path d="M{x0:.1f},{h-196} L{x0+60:.1f},{h-24}" stroke="#2FBF63" stroke-width="7" stroke-linecap="round"/>'
            mesh += f'<path d="M{x0+60:.1f},{h-196} L{x0:.1f},{h-24}" stroke="#2FBF63" stroke-width="7" stroke-linecap="round"/>'
        mesh += f'<path d="M24,{h-200} L{w-24},{h-200}" stroke="#2FBF63" stroke-width="10"/>'
        s += f'<g opacity="{slow:.2f}">{mesh}</g>'
    return s
def cursor():
    return ('<path d="M0,0 L0,64 L16,50 L28,76 L40,70 L28,46 L48,46 Z" fill="#FFFFFF" stroke="#0B0B13" stroke-width="5" stroke-linejoin="round"/>')
def blood_drop():
    return '<path d="M0,-34 Q24,0 22,12 Q20,34 0,34 Q-20,34 -22,12 Q-24,0 0,-34 Z" fill="#E8263A" stroke="#FFFFFF" stroke-width="5"/><ellipse cx="-8" cy="10" rx="5" ry="9" fill="#FF9AA6"/>'


# ---------------------------------------------------------------- boca de frente: bolinha por palavra / arquinho em repouso
import re as _re
_ORIG_HEAD = TN.cabeca_frente_nova
_MOUTH = [0.0]
def _head_bola(x, y, expressao):
    svg = _ORIG_HEAD(x, y, 'satisfeita' if expressao == 'satisfeita' else 'feliz')
    svg = _re.sub(r'<path d="[^"]*" fill="#B8452A"[^>]*/>', '', svg)   # lábios do sorriso
    svg = _re.sub(r'<path d="[^"]*Z" fill="#FFFFFF"/>', '', svg)        # dentes
    svg = _re.sub(r'<path d="[^"]*" fill="#D9705A"/>', '', svg)         # língua
    lv = _MOUTH[0]; _MOUTH[0] = 0.0
    if lv > 0.001:
        r = lerp(3.5, 11.5, lv)
        mouth = f'<circle cx="{x}" cy="{y+42}" r="{r:.2f}" fill="#5A1E0C"/>'
    else:
        mouth = f'<path d="M{x-9},{y+40} Q{x},{y+47} {x+9},{y+40}" fill="none" stroke="#5A1E0C" stroke-width="4" stroke-linecap="round"/>'
    return svg.replace('<path d="M' + str(x - 9) + ',' + str(y + 22), mouth + '<path d="M' + str(x - 9) + ',' + str(y + 22), 1) if False else svg + mouth
TN.cabeca_frente_nova = _head_bola
# nível da bolinha: um "cresce e diminui" por palavra, ligado ao volume dessa palavra
_wl = []
for w, s0, e0 in merged:
    seg = VOZ[int(s0*SR):int(e0*SR)]
    _wl.append((s0, e0, float(np.sqrt(np.mean(seg**2))) if len(seg) else 0.))
_wmax = max(v for _, _, v in _wl)
def mouth_level(T):
    lv = 0.
    for i, (s0, e0, v) in enumerate(_wl):
        if s0 - .03 <= T <= e0 + .03:
            u = clamp((T - s0 + .03)/(e0 - s0 + .06))
            lv = max(lv, (math.sin(math.pi*u)**.8)*lerp(.55, 1., v/_wmax))
        nxt = _wl[i+1][0] if i+1 < len(_wl) else 1e9
        if e0 < T < nxt and nxt - e0 < .25:
            lv = max(lv, .12)   # fala contínua: a bolinha não some entre palavras
    return lv

# ---------------------------------------------------------------- Tia (código da skill, sem alterar)
FLOOR = 1330
def tia(vista, pose, T, cx, h, floor=FLOOR, flip=False, ph=0.0, talk=True):
    base = TN.POSE_LADO if vista == 'lado' else TN.POSE_FRENTE
    p = dict(base); p.update(pose)
    # micro-movimento contínuo (respiração e peso) — nada congelado
    if vista == 'lado':
        p['tronco'] += 1.2*sw(T, .27, ph)
        p['ombro_f'] += 2.5*sw(T, .41, ph+1); p['ombro_t'] -= 2.5*sw(T, .41, ph+1)
        p['cotovelo_f'] = max(0, p['cotovelo_f'] + 3*sw(T, .53, ph+2)); p['cotovelo_t'] = max(0, p['cotovelo_t'])
    else:
        p['ombro_e'] += 2.2*sw(T, .37, ph); p['ombro_d'] += 2.2*sw(T, .37, ph+2.1)
        p['cotovelo_e'] += 3*sw(T, .49, ph+1); p['cotovelo_d'] += 3*sw(T, .49, ph+3)
    expr = 'feliz'
    if ((T + ph*1.7) % 3.9) < .1: expr = 'satisfeita'   # piscar
    _MOUTH[0] = mouth_level(T) if talk else 0.0
    if vista == 'lado': body = TN._lado(p, expr)
    elif vista == 'frente': body = TN._frente_nova(p, expr)
    else: body = TN._frente_costas(p, expr, True)
    s = h/780
    breath = 1 + .007*sw(T, .26, ph)
    sway = .5*sw(T, .19, ph+.5)
    fx = -1 if flip else 1
    return (f'<g transform="translate({cx:.1f},{floor:.1f}) rotate({sway:.2f}) scale({fx*s:.4f},{s*breath:.4f}) translate(-200,-850)">'
            f'<ellipse cx="200" cy="862" rx="125" ry="13" fill="#000" opacity=".2"/><g stroke-linecap="round">{body}</g></g>')
def hip_y(h, floor=FLOOR): return floor - 345*h/780
def track(T, moves, base=None):
    """moves: [(t0, dur, {pose})] em ordem; interpolação com antecipação/overshoot (eio_back)."""
    cur = dict(base or {})
    for t0, d, tgt in moves:
        if T < t0: break
        u = clamp((T-t0)/d)
        e = eio_back(u, 1.0)
        prev = dict(cur)
        for k, v in tgt.items():
            a = prev.get(k, TN.POSE_FRENTE.get(k, TN.POSE_LADO.get(k, 0)))
            cur[k] = lerp(a, v, e)
    return cur
STAND_L = dict(tronco=4, coxa_f=6, joelho_f=-3, coxa_t=-5, joelho_t=-4, ombro_f=8, cotovelo_f=22, ombro_t=-8, cotovelo_t=16)
REL_F = dict(ombro_e=10, cotovelo_e=6, ombro_d=10, cotovelo_d=6, perna_e=3, perna_d=3)
SHRUG = dict(ombro_e=38, cotovelo_e=78, ombro_d=38, cotovelo_d=78)
PRESENT = dict(ombro_e=48, cotovelo_e=36, ombro_d=48, cotovelo_d=36)
CROSS = dict(ombro_e=22, cotovelo_e=-112, ombro_d=22, cotovelo_d=-104)
FLEX = dict(ombro_e=92, cotovelo_e=100, ombro_d=92, cotovelo_d=100)

# ---------------------------------------------------------------- cenas
# ---------------------------------------------------------------- cenas (estrutura, elementos e movimentos do vídeo original)
BG_DARK = ('<defs><linearGradient id="bgd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#10224F"/><stop offset="1" stop-color="#050C26"/></linearGradient></defs>'
           f'<rect width="{W}" height="{H}" fill="url(#bgd)"/>'
           + ''.join(f'<path d="M{80+k*170},0 L{40+k*170},860" stroke="#1A2E63" stroke-width="3" opacity=".5"/>' for k in range(7)))
COUNTER = 880
def counter():
    s = (f'<rect x="0" y="{COUNTER-14}" width="{W}" height="40" fill="#2A54B0"/><rect x="0" y="{COUNTER-14}" width="{W}" height="8" fill="#4A7FE0"/>'
         f'<rect x="0" y="{COUNTER+26}" width="{W}" height="110" fill="#163677"/>')
    for k in range(6):
        s += f'<line x1="{k*200+60}" y1="{COUNTER+26}" x2="{k*200+60}" y2="{COUNTER+136}" stroke="#0F2A62" stroke-width="5"/>'
    return s + f'<rect x="0" y="{COUNTER+130}" width="{W}" height="8" fill="#0A1C54"/>'
YB, YI = 1065, 1185
def bands(T, flow, mesh=0., resist=0., mesh_col='#2FBF63'):
    s = (f'<rect x="0" y="1010" width="{W}" height="340" fill="#070F2C"/><rect x="0" y="1020" width="{W}" height="92" fill="#7E1626"/><rect x="0" y="1026" width="{W}" height="10" fill="#B3202E"/>'
         f'<rect x="0" y="1098" width="{W}" height="8" fill="#B3202E"/>' + text(16, 1046, 'SANGUE', 22, '#FFD7DC', 'start')
         + f'<rect x="0" y="1120" width="{W}" height="128" fill="#F08AA0"/>' + text(16, 1140, 'INTESTINO', 22, '#8E2A44', 'start'))
    for k in range(28):
        s += f'<path d="M{k*40},1120 q20,22 40,0" fill="#F7A9BB" stroke="#D86C88" stroke-width="3"/>'
    if mesh > 0:
        m = ''
        for k in range(-2, 30):
            x0 = k*40
            m += f'<path d="M{x0},1124 L{x0+60},1244 M{x0+60},1124 L{x0},1244" stroke="{mesh_col}" stroke-width="4"/>'
        s += f'<g opacity="{mesh:.2f}">{m}</g>'
    for i in range(60):
        sp = .045+.03*rnd(i, 1)
        u = (T*sp + rnd(i, 2)) % 1
        x = -40 + u*1160
        part = clamp((flow - rnd(i, 3))*6)
        a = .15+.55*rnd(i, 4)
        r = clamp((u-a)/.07)*part
        if part <= 0 and rnd(i, 5) > .4: continue
        y = lerp(YI+(rnd(i, 6)-.5)*80, YB+(rnd(i, 7)-.5)*44, eio_cubic(r))
        s += f'<rect x="{x-8:.1f}" y="{y-8:.1f}" width="16" height="16" rx="3" fill="#FFFFFF" transform="rotate({(T*40+i*25)%360:.0f} {x:.1f} {y:.1f})"/>'
    if resist > 0:
        for i in range(26):
            u = (T*.03 + rnd(i, 8)) % 1
            x = -30+u*1140; y = YI+(rnd(i, 9)-.5)*90
            s += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#8FD8FF" opacity="{resist*.95:.2f}"/>'
    return s
def graph2(w, h, T, curves, bcol, title='AÇÚCAR NO SANGUE'):
    s = graph(w, h, T, curves, title)
    return s.replace('stroke="#6E9BFF" stroke-width="5"', f'stroke="{bcol}" stroke-width="6"', 1)
def arrow(col, up=True, sc=1.):
    a = '<path d="M0,-70 L46,-10 L18,-10 L18,60 L-18,60 L-18,-10 L-46,-10 Z" fill="%s" stroke="#FFFFFF" stroke-width="6" stroke-linejoin="round"/>' % col
    return g(a, 0, 0, sc, 1, r=0 if up else 180)
def subtitle(T, txt, col, t0, t1=None):
    o = clamp((T-t0)/.2)*(1 if t1 is None else clamp((t1-T)/.2))
    return g(text(0, 0, txt, 38, col), 540, 1505, 1, o) if o > 0 else ''
def rug():
    return ('<ellipse cx="540" cy="1336" rx="250" ry="44" fill="#8E1420"/><ellipse cx="540" cy="1332" rx="236" ry="36" fill="#C8202E"/>'
            '<ellipse cx="540" cy="1332" rx="206" ry="26" fill="none" stroke="#F0A3A9" stroke-width="4" stroke-dasharray="14 9"/>')
def window_moon():
    s = ('<rect x="-100" y="-100" width="200" height="200" rx="8" fill="#0A1C54" stroke="#DDE8FF" stroke-width="10"/>'
         '<line x1="0" y1="-100" x2="0" y2="100" stroke="#DDE8FF" stroke-width="8"/><line x1="-100" y1="0" x2="100" y2="0" stroke="#DDE8FF" stroke-width="8"/>'
         '<circle cx="52" cy="-50" r="24" fill="#FFE9A8"/><circle cx="62" cy="-58" r="22" fill="#0A1C54"/>')
    for x, y in [(-60, -60), (-30, -30), (40, 40), (-50, 50), (70, 70), (-70, 20)]:
        s += f'<circle cx="{x}" cy="{y}" r="3.5" fill="#FFFFFF"/>'
    return s
def card_vs(T, l, lc, li, r, rc, ri, lit, y=170):
    s = ''
    for k, (tx, col, ic, x) in enumerate([(l, lc, li, 290), (r, rc, ri, 790)]):
        on = 1. if k == 0 else smooth((T-lit)/.25)
        bump = 1 + (.08*math.sin(clamp((T-lit)/.35)*math.pi) if k == 1 else 0)
        c = (f'<rect x="-215" y="-30" width="430" height="380" rx="22" fill="#F3E9D2"/>'
             f'<rect x="-200" y="-18" width="400" height="90" rx="14" fill="{col}"/>'
             + text(0, 27, tx, 36 if tw(tx, 36) < 380 else 30, '#FFFFFF')
             + '<rect x="-192" y="84" width="384" height="250" rx="16" fill="#0A1C54" stroke="#C9B48A" stroke-width="5"/>'
             + g(ic, 0, 210, .85)
             + f'<rect x="-215" y="-30" width="430" height="380" rx="22" fill="#050C26" opacity="{.6*(1-on):.2f}"/>')
        sc, o = pop(T, -.4 + k*.12, d=.42)
        s += g(c, x, y, sc*bump, o)
    s += g('<circle r="46" fill="#FFC83B" stroke="#0A1C54" stroke-width="6"/>' + text(0, 0, 'VS', 36, '#0A1C54'), 540, y+200, 1+.06*sw(T, 1.6), 1)
    return s
def qbubble():
    return '<circle r="44" fill="#F3E9D2" stroke="#C9B48A" stroke-width="5"/>' + text(0, 2, '?', 58, '#C8202E')
UP_E = dict(ombro_e=150, cotovelo_e=16, ombro_d=24, cotovelo_d=8)
UP_D = dict(ombro_d=150, cotovelo_d=16, ombro_e=24, cotovelo_e=8)
OPEN = dict(ombro_e=82, cotovelo_e=6, ombro_d=82, cotovelo_d=6)
EAT = dict(ombro_d=-28, cotovelo_d=-120, ombro_e=12, cotovelo_e=6)
CHIN = dict(ombro_d=-24, cotovelo_d=-120, ombro_e=12, cotovelo_e=6)
DOWN = dict(ombro_e=14, cotovelo_e=6, ombro_d=14, cotovelo_d=6)
def presenter_tia(T, moves, wave=True):
    pose = track(T, moves, DOWN)
    if wave:   # mão levantada acompanha a fala, como o apresentador do original
        for k in ('e', 'd'):
            if pose.get('ombro_'+k, 0) > 110: pose['cotovelo_'+k] = pose['cotovelo_'+k] + 9*sw(T, 1.4)*(.4+.6*mouth_level(T))
    return rug() + tia('frente', pose, T, 540, 720, ph=.3)
def A_vs(l, lc, li, r, rc, ri, t0, lit, t_r, t_q):
    def f(T, lt):
        s = card_vs(T-t0, l, lc, li, r, rc, ri, lit-t0)
        s += presenter_tia(T, [(t0, .01, UP_E), (t_r, .5, UP_D), (t_q, .45, OPEN)])
        if T > t_q: s += popg(qbubble(), 790, 690+6*sw(T, 1.3), T, t_q+.05)
        return s
    return f
def tia_counter(T, moves, x=300):
    h = 860
    floor = COUNTER + 20 + 345*h/780
    return tia('frente', track(T, moves, DOWN), T, x, h, floor=floor, ph=.6)
def on_counter(obj, x, base=90, sc=1.):
    return g(obj, x, COUNTER-6-base*sc, sc)
def B_rice(T, lt):
    s = BG_DARK + tia_counter(T, [(8.5, .45, EAT), (9.7, .45, DOWN), (13.5, .45, dict(ombro_d=70, cotovelo_d=20))])
    s += g(graph2(470, 400, T, [dict(t0=10.3, d=2.2, peak=.95, tp=.33, k=3, col='#E8263A')], '#E8263A'), 570, 330)
    if T > 14.24: s += g(arrow('#E8263A', True), 765, 470-20*eo_cubic((T-14.24)/.4), eo_back((T-14.24)/.35), 1)
    s += counter() + on_counter(bowl('arroz'), 470, 90, .9)
    flow = .08 + .92*smooth((T-10.8)/1.6)
    s += bands(T, flow)
    s += subtitle(T, 'ARROZ PRIMEIRO: O AÇÚCAR DISPARA', '#FF5A6A', 8.5)
    return s
def B_salad(T, lt):
    s = BG_DARK + tia_counter(T, [(15.7, .45, EAT), (16.8, .45, DOWN), (20.3, .45, dict(ombro_d=55, cotovelo_d=30, ombro_e=55, cotovelo_e=30)), (22.7, .45, DOWN), (24.9, .45, dict(ombro_d=70, cotovelo_d=20))])
    ghost = dict(t0=0, d=.01, peak=.95, tp=.33, k=3, col='#5A6787')
    s += g(graph2(470, 400, T, [ghost, dict(t0=17.6, d=2.4, peak=.5, tp=.5, k=1.6, col='#22AA64')], '#22AA64'), 570, 330)
    if T > 23.04: s += g(arrow('#22AA64', False), 800, 520+20*eo_cubic((T-23.04)/.4), eo_back((T-23.04)/.35), 1)
    s += counter() + on_counter(bowl('salada'), 470, 90, .9)
    mesh = smooth((T-17.3)/.6)
    s += bands(T, lerp(.5, .22, mesh), mesh)
    s += subtitle(T, 'SALADA PRIMEIRO: A FIBRA FREIA', '#3EE08A', 15.6)
    if T > 24.92: s += popg(check(40), 470, 700, T, 24.92)
    return s
def fridge2(frost, door):
    s = ('<rect x="-110" y="-440" width="220" height="440" rx="16" fill="#DCE6F5" stroke="#8C98B8" stroke-width="6"/>'
         f'<rect x="-110" y="-440" width="220" height="440" rx="16" fill="#9FD0F5" opacity="{frost:.2f}"/>'
         '<line x1="-110" y1="-300" x2="110" y2="-300" stroke="#8C98B8" stroke-width="5"/>'
         '<rect x="72" y="-270" width="12" height="90" rx="6" fill="#8C98B8"/><rect x="72" y="-420" width="12" height="70" rx="6" fill="#8C98B8"/>'
         '<rect x="-92" y="-430" width="40" height="420" rx="10" fill="#FFFFFF" opacity=".35"/>')
    if frost > 0:
        for i in range(7):
            s += g(snow(12, '#FFFFFF', 4), -80+rnd(i, 40)*160, -410+rnd(i, 41)*380, 1, frost)
    if door > 0:
        s += (f'<rect x="-110" y="-440" width="220" height="440" rx="16" fill="#BFE6FF" opacity="{door:.2f}"/>'
              f'<rect x="-110" y="-300" width="220" height="10" fill="#8EC4EA" opacity="{door:.2f}"/>'
              f'<path d="M110,-440 L{110+70*door:.1f},-420 L{110+70*door:.1f},-20 L110,0 Z" fill="#DCE6F5" stroke="#8C98B8" stroke-width="5"/>')
    return s
def B_fridge(T, lt):
    s = BG_DARK + tia_counter(T, [(33.4, .45, dict(ombro_d=88, cotovelo_d=10)), (34.8, .45, DOWN), (41.4, .45, dict(ombro_d=70, cotovelo_d=20)), (42.8, .45, DOWN), (46.3, .45, dict(ombro_d=88, cotovelo_d=12)), (47.8, .45, DOWN)])
    door = smooth((T-33.3)/.25)*(1-smooth((T-34.15)/.25))
    frost = smooth((T-34.42)/.6)
    s += g(fridge2(frost, door), 920, COUNTER-6)
    u = eio_cubic((T-33.55)/.55)
    if u < 1:
        s += on_counter(bowl('arroz'), lerp(500, 900, u), 90, lerp(.8, .45, u))
    if T > 34.42: s += popg(snow(34, '#BFE9FF', 8), 920, 360, T, 34.42)
    if T > 41.52:
        on = clamp((T-41.7)/.2)*(1 if T < 42.44 else 0)
        secs = max(0, int(math.ceil((42.44-T)*8)))
        s += popg(microwave(T, on, f'0:{secs:02d}' if T < 42.44 else 'OK', T >= 42.44), 610, COUNTER-6, T, 41.52, base=.62)
    s += counter()
    s += popg(potato(), 790, COUNTER+0-60, T, 46.38, base=.6) if T > 46.38 else ''
    s += popg(pasta(), 990, COUNTER-60, T, 47.18, base=.55) if T > 47.18 else ''
    res = smooth((T-35.74)/.8)
    s += bands(T, lerp(.6, .08, res), 0, res)
    s += subtitle(T, 'RECÉM-FEITO: VIRA AÇÚCAR', '#FFA24A', 33.3, 35.3)
    s += subtitle(T, 'FRIO: AMIDO RESISTENTE', '#8FD8FF', 35.32)
    return s
def jar(fill):
    hh = 230
    return (f'<path d="M-70,{-hh} L-56,0 L56,0 L70,{-hh} Z" fill="#2B2F3A" stroke="#8C98B8" stroke-width="5"/>'
            f'<path d="M-60,{-hh*fill*.9:.1f} L-56,0 L56,0 L{-60+120:.0f},{-hh*fill*.9:.1f} Z" fill="#FF9F1C" opacity="{.9 if fill>0 else 0}"/>'
            f'<rect x="-80" y="0" width="160" height="40" rx="10" fill="#3A3F4D" stroke="#8C98B8" stroke-width="5"/>'
            f'<circle cx="0" cy="20" r="9" fill="#E8263A"/>')
def B_juice(T, lt):
    s = BG_DARK + tia_counter(T, [(54.6, .5, CHIN), (58.7, .45, DOWN), (60.2, .45, dict(ombro_d=60, cotovelo_d=30))])
    drops = [56.2, 56.6, 57.0, 57.52]
    jx = 900
    n = sum(1 for d in drops if T > d+.5)
    if T > 55.26:
        o_j = 1-smooth((T-58.8)/.3)
        s += g(jar(n/4), jx, COUNTER-46, eo_back((T-55.26)/.35), o_j)
        if T > 58.8:
            s += g(glass(.9), jx, COUNTER-6, .95, smooth((T-58.8)/.3))
    for i, d0 in enumerate(drops):
        x0 = 520+i*70
        if T < d0:
            s += on_counter(orange(36), x0, 36, 1)
        else:
            u = (T-d0)/.5
            if u < 1:
                x = lerp(x0, jx, u); y = lerp(COUNTER-42, COUNTER-300, u) - 220*math.sin(u*math.pi)*1 + 260*u*u
                s += g(orange(36, u*360), x, y, 1-.3*u)
    if T > 58.8:
        s += popg(text(0, 0, f'{n}', 90, '#FFC83B', extra='stroke="#0A1C54" stroke-width="7" paint-order="stroke"'), 1010, 560, T, 58.8, 60.1)
    if n > 0 and T < 58.8:
        s += g(text(0, 0, str(n), 110, '#FFC83B', extra='stroke="#0A1C54" stroke-width="8" paint-order="stroke"'), 720, 520, 1+.25*math.exp(-(T-drops[n-1]-.5)*8), 1)
    if T > 59.0:
        for k in range(6):
            u = clamp((T-59.0-k*.12)/.9)
            if 0 < u < 1:
                s += g('<path d="M-40,0 q20,-20 40,0 t40,0" fill="none" stroke="#2FBF63" stroke-width="9" stroke-linecap="round"/>', lerp(jx, 1000+k*10, u), lerp(COUNTER-260, 330, u), 1, 1-u*.6, r=u*300)
    if T > 60.3: s += popg(xmark(40), 1000, 380, T, 60.3) + label('SEM FIBRAS', '#E8263A', 790, 380, T, 60.3)
    s += counter()
    flow = .1 + .9*smooth((T-58.9)/.8)
    s += bands(T, flow)
    s += subtitle(T, 'SUCO: AÇÚCAR DE UMA VEZ', '#FFA24A', 54.5)
    return s
def B_whole(T, lt):
    s = BG_DARK + tia_counter(T, [(61.4, .45, dict(ombro_d=118, cotovelo_d=14)), (63.0, .45, CHIN), (64.8, .45, FLEX)])
    s += popg(orange_half(150, T, 0), 830, 500, T, 61.58)
    if T > 65.08: s += popg(meter(T, eio_cubic((T-65.2)/.9)*.9), 760, 760, T, 65.08, base=.9)
    s += counter() + on_counter(orange(46), 560, 46, 1)
    if T > 62.32: s += popg(check(42), 450, 820, T, 62.32)
    s += bands(T, .2, smooth((T-61.6)/.6))
    s += subtitle(T, 'COMA A FRUTA, NÃO BEBA', '#3EE08A', 61.3)
    return s
def A_summary(T, lt):
    s = g(window_moon(), 880, 780)
    c = ('<rect x="-420" y="0" width="840" height="400" rx="26" fill="#F3E9D2" stroke="#C9B48A" stroke-width="8"/>'
         + text(0, 55, 'NO DIABETES IMPORTA', 40, '#0A1C54'))
    s += popg(c, 540, 150, T, 66.64)
    s += popg(text(0, 0, 'NÃO SÓ O QUE', 34, '#5C6A90'), 540, 262, T, 69.66)
    s += popg(text(0, 0, 'COMO VOCÊ COME', 64, '#C8202E'), 540, 350, T, 71.62)
    s += popg(text(0, 0, 'E EM QUE ORDEM', 52, '#1E8B4C'), 540, 455, T, 72.48)
    s += presenter_tia(T, [(66.7, .01, DOWN), (67.3, .5, UP_E), (69.6, .45, DOWN), (71.2, .45, OPEN), (72.8, .45, UP_D)])
    return s
def A_cta(T, lt):
    s = g(window_moon(), 880, 780, 1, 1-smooth((T-73.9)/.3))
    pose_moves = [(73.82, .01, UP_D), (73.9, .5, CROSS), (76.5, .45, dict(DOWN, ombro_d=150, cotovelo_d=12)), (77.9, .5, FLEX)]
    if T < 76.9:
        c = ('<rect x="-420" y="0" width="840" height="400" rx="26" fill="#F3E9D2" stroke="#C9B48A" stroke-width="8"/>'
             + text(0, 55, 'NO DIABETES IMPORTA', 40, '#0A1C54') + text(0, 112, 'NÃO SÓ O QUE', 34, '#5C6A90') + text(0, 200, 'COMO VOCÊ COME', 64, '#C8202E') + text(0, 305, 'E EM QUE ORDEM', 52, '#1E8B4C'))
        s += g(c, 540, 150 - 700*ei_cubic((T-76.3)/.4))
        slide = eo_cubic((T-73.85)/.4) * (1-ei_cubic((T-76.45)/.4))
        s += g(phone(T, (T-73.8)*260, clamp((T-74.98)/.35)), lerp(1300, 880, slide), 860, .75)
        s += label('BESTEIRA', '#E8263A', 880, 1150, T, 74.98, 76.4)
    s += presenter_tia(T, pose_moves, wave=False)
    if T > 77.22:
        u = T-77.22
        for i in range(70):
            a = -math.pi/2 + (rnd(i, 21)-.5)*2.4
            v = 900+rnd(i, 22)*900
            x = 540 + math.cos(a)*v*u*.9 + (rnd(i, 23)-.5)*60
            y = 360 + math.sin(a)*v*u + 1300*u*u
            col = ['#FFC83B', '#E8263A', '#22AA64', '#FFFFFF', '#F07918', '#3FA7F5'][i % 6]
            s += f'<rect x="{x-9:.1f}" y="{y-5:.1f}" width="18" height="10" fill="{col}" transform="rotate({u*400*(rnd(i,24)-.5)+i*30:.0f} {x:.1f} {y:.1f})" opacity="{clamp(2.6-u):.2f}"/>'
    return s

def cta_ui(T):
    if T < 76.5: return ''
    s = ''
    k = eo_back((T-76.5)/.45)
    band = f'<rect x="-360" y="-48" width="720" height="96" rx="20" fill="#FFC83B" stroke="#FFFFFF" stroke-width="6"/>' + text(0, 0, 'SIGA A TIA NASTÁCIA', 48, '#0A1C54')
    s += g(band, 540, lerp(-80, 196, eo_back((T-76.5)/.4)), 1, 1)
    clicked = T >= 77.22
    pres = 1 - .12*math.exp(-((T-77.22)/.06)**2) if T > 77.1 else 1
    bcol, btx = ('#8C8C96', 'Seguindo') if clicked else ('#E8263A', 'Seguir')
    av = g(TN.cabeca_frente_nova(0, 0, 'feliz'), 0, 6, .42)
    pil = (f'<rect x="-380" y="-60" width="760" height="120" rx="60" fill="#0A1C54" stroke="#FFFFFF" stroke-width="5"/>'
           f'<clipPath id="av{_cid()}"><circle cx="-310" cy="0" r="44"/></clipPath>'
           f'<circle cx="-310" cy="0" r="46" fill="#2A69DF" stroke="#FFFFFF" stroke-width="4"/><g clip-path="url(#av{_cc[0]})">{g(av, -310, 4)}</g>'
           + text(-245, 0, '@tianastacia.dicas', 38, '#FFFFFF', 'start')
           + g(f'<rect x="-100" y="-38" width="200" height="76" rx="38" fill="{bcol}"/>' + text(0, 0, btx, 34, '#FFFFFF'), 250, 0, pres))
    s += g(pil, 540, 340, k, clamp((T-76.5)/.15))
    if 76.8 < T < 78.2:
        u = eio_cubic((T-76.8)/.42)
        s += g(cursor(), lerp(980, 800, u), lerp(620, 352, u), pres, clamp((78.2-T)/.2))
    return s

SCENES = [
    (0.00, 8.36, A_vs('ARROZ PRIMEIRO', '#D9661A', bowl('arroz'), 'SALADA PRIMEIRO', '#1E8B4C', bowl('salada'), 0.0, 5.82, 4.02, 7.18), None, True),
    (8.36, 15.46, B_rice, None, True),
    (15.46, 25.92, B_salad, None, True),
    (25.92, 33.24, A_vs('ARROZ RECÉM-FEITO', '#D9661A', bowl('arroz'), 'ARROZ REQUENTADO', '#2F7FC0', snow(70, '#FFFFFF', 9), 25.92, 29.72, 28.14, 32.18), None, True),
    (33.24, 48.24, B_fridge, None, True),
    (48.24, 54.32, A_vs('SUCO DE LARANJA', '#D9661A', g(glass(.85), 0, 120, .75), 'LARANJA INTEIRA', '#1E8B4C', orange(80), 48.24, 51.76, 50.88, 53.56), None, True),
    (54.32, 61.20, B_juice, None, True),
    (61.20, 66.64, B_whole, None, True),
    (66.64, 73.82, A_summary, None, True),
    (73.82, 99.0, A_cta, None, True),
]
BG = ('<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient>'
      '<radialGradient id="vig" cx=".5" cy=".5" r=".75"><stop offset=".55" stop-color="#E8263A" stop-opacity="0"/><stop offset="1" stop-color="#E8263A" stop-opacity=".55"/></radialGradient></defs>'
      f'<rect width="{W}" height="{H}" fill="url(#bg)"/><rect y="883" width="{W}" height="{H-883}" fill="#0A1C54" opacity=".13"/>'
      f'<rect y="881" width="{W}" height="4" fill="#346ACE"/>')

def caption(T):
    cur = None
    for i, (w, s, e, k) in enumerate(CAPS):
        nxt = CAPS[i+1][1] if i+1 < len(CAPS) else e+.3
        end = nxt if nxt - e < .25 else e+.12
        if s <= T < end: cur = (w, s, k); break
    if not cur: return ''
    w, s, k = cur
    sc = lerp(.9, 1, eo_cubic((T-s)/.1))
    wd = tw(w, 62)+48
    c = (f'<rect x="{-wd/2:.1f}" y="-38" width="{wd:.1f}" height="76" rx="14" fill="#ECEBEE"/>'
         + text(0, 0, w, 62, '#DE7800' if k else '#0B0B13'))
    return g(c, 540, 1398, sc)
def title_ui(T, txt, t0):
    if not txt: return ''
    s, o = pop(T, t0, d=.3)
    wd = tw(txt, 40)+60
    c = f'<rect x="{-wd/2:.1f}" y="-34" width="{wd:.1f}" height="68" rx="34" fill="#FFFFFF" stroke="#0B0B13" stroke-width="3"/>' + text(0, 0, txt, 40, '#0B0B13')
    return g(c, 540, 172, s, o)

def frame_svg(fi):
    T = fi/FPS
    for idx, (a, b, fn, ttl, punch) in enumerate(SCENES):
        if a <= T < b: break
    lt = T - a
    world = fn(T, lt)
    dur = min(b, DUR) - a
    z = 1 + .035*smooth(lt/max(dur, .1))
    if punch: z += .06*(1-eo_cubic(lt/.32))
    if idx == 0: z += .12*(1-eo_cubic(lt/.5))
    cam = f'<g transform="translate(540,960) scale({z:.4f}) translate(-540,-960)">{world}</g>'
    extra = ''
    if idx == 0:
        pulse = .5*clamp((1.2-T)/.6)
        extra += f'<rect width="{W}" height="{H}" fill="url(#vig)" opacity="{pulse:.2f}"/>'
    ui = title_ui(T, ttl, a) + cta_ui(T) + caption(T)
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{BG}{cam}{extra}{ui}</svg>'

def render_png(fi):
    import cairosvg
    return cairosvg.svg2png(bytestring=frame_svg(fi).encode('utf-8'), output_width=W, output_height=H)

# ---------------------------------------------------------------- SFX (síntese)
rng = np.random.default_rng(7)
def env(n, a=.002, r=.2):
    t = np.arange(n)/SR
    return np.minimum(1, t/max(a, 1e-4))*np.exp(-t/max(r, 1e-4))
def lp(x, fc):
    a = math.exp(-2*math.pi*fc/SR); y = np.zeros_like(x); acc = 0.
    from scipy.signal import lfilter
    return lfilter([1-a], [1, -a], x)
def bp(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def hp(x, fc):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, fc, 'high', fs=SR, output='sos'), x)
def sweep(f0, f1, d, curve=2.0, wave='sin'):
    n = int(d*SR); t = np.linspace(0, 1, n)
    f = f0*(f1/f0)**(t**(1/curve)) if f0 > 0 and f1 > 0 else np.linspace(f0, f1, n)
    ph = 2*np.pi*np.cumsum(f)/SR
    return np.sin(ph) if wave == 'sin' else np.sign(np.sin(ph))*.6
def nz(d): return rng.standard_normal(int(d*SR))
def norm(x, pk=1.): return x/(np.abs(x).max()+1e-9)*pk
def sfx(name):
    if name == 'boom':
        x = sweep(160, 42, 1.4, 3)*env(int(1.4*SR), .003, .45); x = np.tanh(x*3)
        x[:int(.06*SR)] += bp(nz(.06), 1500, 6000)*env(int(.06*SR), .001, .015)*.6
        return norm(lp(x, 1800))
    if name == 'whoosh':
        d = .42; n = int(d*SR); t = np.linspace(0, 1, n)
        x = nz(d); y = np.zeros(n)
        for k in range(0, n, 1200):
            c = 400+3600*math.sin(math.pi*t[k])**2
            seg = bp(x[max(0, k-2400):k+1200], c*.7, c*1.3)[-min(1200, n-k):]
            y[k:k+len(seg)] = seg
        return norm(y*np.sin(np.pi*t)**1.5)
    if name == 'swoosh':
        x = sfx('whoosh'); return x[::1][:int(.25*SR)]*np.linspace(1, 0, int(.25*SR))**.5
    if name == 'pop':
        x = sweep(900, 260, .07, 1)*env(int(.07*SR), .001, .025)
        return norm(x)
    if name == 'pop2':
        x = sweep(1400, 500, .05, 1)*env(int(.05*SR), .001, .018); return norm(x)
    if name == 'ding':
        d = 1.3; n = int(d*SR); t = np.arange(n)/SR; x = np.zeros(n)
        for f, a, r in [(1760, 1, .5), (2640, .5, .3), (3520, .3, .25), (5280, .15, .12)]:
            x += a*np.sin(2*np.pi*f*t)*np.exp(-t/r)
        return norm(x*np.minimum(1, t/.002))
    if name == 'sparkle':
        out = np.zeros(int(.9*SR))
        for k, f in enumerate([2093, 2637, 3136, 4186, 3520]):
            n = int(.35*SR); t = np.arange(n)/SR
            s = np.sin(2*np.pi*f*t)*np.exp(-t/.09); o = int(k*.07*SR); out[o:o+n] += s[:len(out)-o]
        return norm(out)
    if name == 'buzzer':
        d = .38; t = np.arange(int(d*SR))/SR
        x = np.sign(np.sin(2*np.pi*150*t))+.5*np.sign(np.sin(2*np.pi*226*t))
        return norm(lp(x, 2500)*np.minimum(1, t/.005)*np.minimum(1, (d-t)/.03))
    if name == 'alarm':
        out = np.zeros(int(.5*SR))
        for k in range(2):
            n = int(.14*SR); t = np.arange(n)/SR
            s = (np.sin(2*np.pi*1050*t)+.4*np.sin(2*np.pi*2100*t))*np.minimum(1, t/.004)*np.minimum(1, (0.14-t)/.01)
            o = int(k*.2*SR); out[o:o+n] += s
        return norm(out)
    if name == 'scratch':
        d = .5; n = int(d*SR); t = np.arange(n)/SR
        x = nz(d); y = np.zeros(n)
        lfo = 900+700*np.sin(2*np.pi*7*t)*np.exp(-t*2)
        for k in range(0, n, 600):
            seg = bp(x[k:k+600], max(100, lfo[k]*.6), lfo[k]*1.6); y[k:k+len(seg)] = seg
        y += .5*sweep(600, 90, d, 1)*np.exp(-t*4)
        return norm(y*np.exp(-t*3.5)*np.minimum(1, t/.004))
    if name == 'boing':
        d = .6; t = np.arange(int(d*SR))/SR
        f = 260+240*t/d + 60*np.sin(2*np.pi*14*t)*np.exp(-t*3)
        return norm(np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*4.5)*np.minimum(1, t/.003))
    if name == 'riser':
        d = 1.3; t = np.linspace(0, 1, int(d*SR))
        x = bp(nz(d), 800, 6000)*t**2*.6 + sweep(200, 1200, d, 1, 'sin')*t**2*.4
        return norm(x)
    if name == 'crunch':
        out = np.zeros(int(.35*SR))
        for k in range(7):
            n = int(.03*SR); s = bp(nz(.03), 1500, 7000)*env(n, .001, .008); o = int(rnd(k, 30)*.28*SR); out[o:o+n] += s*(.5+rnd(k, 31)*.5)
        return norm(out)
    if name == 'hiss':
        d = .9; t = np.linspace(0, 1, int(d*SR)); return norm(bp(nz(d), 3000, 9000)*np.sin(np.pi*t)**.7)
    if name == 'freeze':
        out = np.zeros(int(1.0*SR))
        for k, f in enumerate([4186, 3951, 3520, 3136, 2794, 2637]):
            n = int(.4*SR); t = np.arange(n)/SR; s = np.sin(2*np.pi*f*t)*np.exp(-t/.12); o = int(k*.06*SR); out[o:o+n] += s
        out += bp(nz(1.0), 5000, 10000)*np.linspace(.4, 0, len(out))
        return norm(out)
    if name == 'flip':
        out = np.zeros(int(.3*SR))
        for k in range(3):
            n = int(.05*SR); s = bp(nz(.05), 800, 5000)*env(n, .002, .015); o = int(k*.06*SR); out[o:o+n] += s
        return norm(out)
    if name == 'tapestop':
        d = .8; t = np.arange(int(d*SR))/SR
        f = 420*(1-t/d)**1.5+30
        x = np.sin(2*np.pi*np.cumsum(f)/SR)+.4*np.sin(4*np.pi*np.cumsum(f)/SR)
        return norm(x*np.minimum(1, t/.01)*np.minimum(1, (d-t)/.05))
    if name == 'hum':
        d = 1.1; t = np.arange(int(d*SR))/SR
        x = np.sin(2*np.pi*120*t)+.5*np.sin(2*np.pi*240*t)+.15*bp(nz(d), 300, 1200)
        return norm(x*np.minimum(1, t/.05)*np.minimum(1, (d-t)/.08))
    if name == 'plop':
        x = sweep(380, 120, .16, 1)*env(int(.16*SR), .002, .05) + bp(nz(.16), 300, 2000)*env(int(.16*SR), .001, .02)*.4
        return norm(x)
    if name == 'pour':
        d = .9; t = np.arange(int(d*SR))/SR
        x = bp(nz(d), 500, 2200)*(0.6+.4*np.sin(2*np.pi*11*t)) ; return norm(x*np.sin(np.pi*t/d))
    if name == 'roll':
        d = .85; t = np.arange(int(d*SR))/SR
        return norm(lp(nz(d), 300)*(.6+.4*np.sin(2*np.pi*9*t))*np.sin(np.pi*t/d))
    if name == 'click':
        n = int(.03*SR); return norm(bp(nz(.03), 1500, 6000)*env(n, .0005, .004) + sweep(2200, 1500, .03, 1)*env(n, .0005, .006))
    if name == 'confetti':
        out = bp(nz(.5), 2000, 9000)*env(int(.5*SR), .001, .12)
        n = int(.06*SR); out[:n] += sweep(300, 80, .06, 1)*env(n, .001, .02)*1.5
        return norm(out)
    if name == 'fanfare':
        out = np.zeros(int(1.3*SR))
        for k, (f, st, d) in enumerate([(523, 0, .14), (659, .13, .14), (784, .26, .14), (1047, .39, .8)]):
            n = int(d*SR); t = np.arange(n)/SR
            s = sum(np.sin(2*np.pi*f*h_*t)/h_ for h_ in range(1, 6))*np.minimum(1, t/.01)*np.exp(-t/(d*.8))
            o = int(st*SR); out[o:o+n] += s
        return norm(lp(out, 5000))
    raise KeyError(name)
SFX = [
    (0.00, 'boom', .95), (0.02, 'whoosh', .5), (0.15, 'pop', .5), (0.30, 'pop2', .45), (1.28, 'pop2', .35), (4.02, 'swoosh', .4), (5.82, 'pop', .55), (5.86, 'sparkle', .35),
    (6.82, 'scratch', .7), (7.20, 'boing', .5),
    (8.36, 'whoosh', .55), (8.75, 'crunch', .45), (10.30, 'riser', .35), (11.50, 'pop2', .4), (12.30, 'pop2', .4), (14.24, 'boom', .8), (14.30, 'alarm', .4),
    (15.46, 'whoosh', .55), (15.85, 'crunch', .45), (17.30, 'sparkle', .4), (18.46, 'tapestop', .45), (20.28, 'pop', .45), (21.42, 'pop2', .4), (23.04, 'swoosh', .45), (24.92, 'ding', .5), (24.95, 'sparkle', .35),
    (25.92, 'whoosh', .55), (26.64, 'pop2', .4), (28.14, 'swoosh', .4), (29.72, 'pop', .5), (29.75, 'freeze', .3), (31.84, 'scratch', .7), (32.20, 'boing', .5),
    (33.24, 'whoosh', .55), (33.30, 'flip', .35), (33.60, 'swoosh', .4), (34.42, 'freeze', .5), (35.32, 'pop2', .4), (35.74, 'pop', .45), (37.26, 'freeze', .35), (40.24, 'ding', .45),
    (41.52, 'pop', .5), (41.70, 'hum', .3), (42.44, 'ding', .55), (43.42, 'sparkle', .4), (46.38, 'boing', .45), (46.40, 'pop', .45), (47.18, 'boing', .45), (47.20, 'pop', .45),
    (48.24, 'whoosh', .55), (49.44, 'pop2', .4), (50.88, 'swoosh', .4), (51.76, 'pop', .55), (51.80, 'sparkle', .35), (53.20, 'scratch', .7), (53.58, 'boing', .5),
    (54.32, 'whoosh', .55), (55.26, 'pop', .5), (58.80, 'pour', .45), (58.90, 'riser', .3), (60.30, 'buzzer', .5),
    (61.20, 'whoosh', .55), (61.58, 'pop', .5), (62.32, 'ding', .5), (63.04, 'tapestop', .4), (65.08, 'riser', .3), (65.66, 'ding', .5),
    (66.64, 'whoosh', .55), (66.70, 'pop', .45), (69.66, 'pop2', .4), (71.62, 'pop', .55), (72.48, 'pop', .55), (72.84, 'sparkle', .4),
    (73.82, 'whoosh', .55), (74.98, 'buzzer', .5), (76.45, 'swoosh', .5), (76.55, 'pop', .5), (77.22, 'click', .7), (77.24, 'confetti', .5), (77.30, 'fanfare', .4),
] + [(d+.5, 'plop', .5) for d in (56.2, 56.6, 57.0, 57.52)]

# ---------------------------------------------------------------- música (síntese, Ré menor ~117 BPM, igual à referência)
def music(dur):
    bpm = 117.5; beat = 60/bpm; n = int(dur*SR)
    L = np.zeros(n); R = np.zeros(n)
    prog = [('D', [62, 65, 69], 38), ('Bb', [58, 62, 65], 34), ('Gm', [55, 58, 62], 31), ('A', [57, 61, 64], 33)]
    mid = lambda m: 440*2**((m-69)/12)
    def add(buf, x, t0, g_=1.):
        o = int(t0*SR)
        if o >= n: return
        e = min(n, o+len(x)); buf[o:e] += x[:e-o]*g_
    nb = int(dur/beat)+2
    kick = np.sin(2*np.pi*np.cumsum(np.linspace(110, 45, int(.25*SR)))/SR)*np.exp(-np.arange(int(.25*SR))/SR/.09)
    clap = bp(nz(.15), 900, 4000)*env(int(.15*SR), .001, .04)
    hat = hp(nz(.05), 7000)*env(int(.05*SR), .0005, .012)
    for b in range(nb):
        t = b*beat
        bar = b//4; ch = prog[(bar//2) % 4]
        add(L, kick, t, .9); add(R, kick, t, .9)
        if b % 2 == 1: add(L, clap, t, .35); add(R, clap, t, .35)
        for hh in (0, .5):
            add(L, hat, t+hh*beat, .10 if hh else .06); add(R, hat, t+hh*beat, .12 if hh else .07)
        # baixo em colcheias
        for hh in (0, .5):
            d = beat*.45; tt = np.arange(int(d*SR))/SR
            f = mid(ch[2]-12 if hh == 0 else ch[2])
            x = (np.sin(2*np.pi*f*tt)+.3*np.sin(4*np.pi*f*tt))*np.minimum(1, tt/.005)*np.exp(-tt/.25)
            add(L, x, t+hh*beat, .5); add(R, x, t+hh*beat, .5)
        # pluck arpejado em semicolcheias
        for q in range(4):
            notes = ch[1] + [ch[1][0]+12]
            m = notes[(b*4+q) % 4] + 12
            d = .22; tt = np.arange(int(d*SR))/SR; f = mid(m)
            x = (2*((f*tt) % 1)-1)*np.exp(-tt/.07)
            x = lp(x, 2600)*np.minimum(1, tt/.002)
            pan = .5+.25*math.sin(b*.7+q)
            add(L, x, t+q*beat/4, .22*(1-pan)*2*(.8 if q % 2 else 1)); add(R, x, t+q*beat/4, .22*pan*2*(.8 if q % 2 else 1))
    # pad por acorde (2 compassos)
    seg = beat*8
    for k in range(int(dur/seg)+1):
        ch = prog[k % 4]; d = seg+.3; tt = np.arange(int(d*SR))/SR
        xl = np.zeros(len(tt)); xr = np.zeros(len(tt))
        for m in ch[1]:
            f = mid(m)
            xl += 2*((f*1.003*tt) % 1)-1; xr += 2*((f*.997*tt) % 1)-1
        envp = np.minimum(1, tt/.4)*np.minimum(1, (d-tt)/.4)
        add(L, lp(xl, 1100)*envp, k*seg, .08); add(R, lp(xr, 1100)*envp, k*seg, .08)
    m = np.stack([L, R], 1)
    m = lp(m.T, 7000).T  # agudos suaves
    fade = np.ones(n); fo = int(.5*SR); fade[-fo:] = np.linspace(1, 0, fo); fade[:int(.02*SR)] = np.linspace(0, 1, int(.02*SR))
    return m*fade[:, None]

def build_audio():
    import pyloudnorm as pyln
    n = int(DUR*SR)
    voice = np.zeros(n); voice[:len(VOZ)] = VOZ
    meter_ = pyln.Meter(SR)
    lv = meter_.integrated_loudness(np.stack([voice, voice], 1))
    mus = music(DUR)
    lm = meter_.integrated_loudness(mus)
    mus *= 10**(((lv-14)-lm)/20)   # música 14 dB abaixo da voz
    fx = np.zeros((n, 2))
    vpk = np.abs(voice).max()
    for t0, name, gain in SFX:
        x = sfx(name)*gain*vpk*.62
        o = int(t0*SR); e = min(n, o+len(x))
        pan = .5 + .15*math.sin(t0*3.1)
        fx[o:e, 0] += x[:e-o]*(1-pan)*1.4; fx[o:e, 1] += x[:e-o]*pan*1.4
    mix = np.stack([voice, voice], 1) + mus + fx
    fo = int(.2*SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
    mix = mix.astype(np.float32)
    mix.tofile(os.path.join(HERE, 'mix.f32'))
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i',os.path.join(HERE,'mix.f32'),
                    '-af','loudnorm=I=-14:TP=-1.5:LRA=7:linear=true,alimiter=limit=0.84:level=false','-ar','48000',os.path.join(HERE,'mix.wav')], check=True)
    print('voz LUFS', round(lv, 1), 'musica LUFS', round(meter_.integrated_loudness(mus), 1))

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        import cairosvg
        for t in map(float, sys.argv[2].split(',')):
            fi = int(t*FPS)
            open(os.path.join(HERE, f'still_{t:05.2f}.png'), 'wb').write(render_png(fi))
        sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == 'audio':
        build_audio(); sys.exit()
    build_audio()
    from multiprocessing import Pool
    out = os.path.join(HERE, 'tia_ordem_importa.mp4')
    ff = subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate',str(FPS),'-c:v','png','-i','-',
                           '-i',os.path.join(HERE,'mix.wav'),'-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p',
                           '-c:a','aac','-b:a','192k','-ar','48000','-shortest','-movflags','+faststart',out], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for i, png in enumerate(pool.imap(render_png, range(NF), chunksize=6)):
            ff.stdin.write(png)
            if i % 300 == 0: print('frame', i, '/', NF, flush=True)
    ff.stdin.close(); ff.wait()
    print('ok', out)
