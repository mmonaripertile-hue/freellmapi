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
    expr = 'falando' if (talk and mouth_open(T)) else 'feliz'
    # piscar (olho fechado da própria skill) só com boca fechada
    if expr == 'feliz' and ((T + ph*1.7) % 3.9) < .1: expr = 'satisfeita'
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
def S_hook(T, lt):
    h = 900; cx = 320; hy = hip_y(h)
    pose = track(T, [(0, .01, dict(REL_F, ombro_d=112, cotovelo_d=14)), (2.1, .45, dict(ombro_d=40, cotovelo_d=40)), (3.0, .4, dict(ombro_d=58, cotovelo_d=26))], REL_F)
    s = tia('frente', pose, T, cx, h, ph=0)
    s += table(60, 720, hy+30, FLOOR) + g(bowl('arroz'), 560, hy+8, 1.05+.04*(T > 3.02)*math.exp(-(T-3.02)*6))
    s += g(graph(430, 420, T, [dict(t0=0, d=1.3, peak=.95, tp=.32, k=3, col='#E8263A', lab='PICO', fast=1)]), 620, 400)
    # alerta piscando
    if T > .9: s += g('<path d="M0,-44 L44,36 L-44,36 Z" fill="#FFC83B" stroke="#0A1C54" stroke-width="6" stroke-linejoin="round"/>' + text(0, 8, '!', 52, '#0A1C54'), 980, 380, eo_back((T-.9)/.3)*(1+.08*sw(T, 4)), 1)
    s += label('DIABETES', '#E8263A', 330, 330, T, 1.28) + popg(blood_drop(), 180, 330, T, 1.35)
    s += label('1º ARROZ', '#F07918', 560, 850, T, 2.38, to=(560, hy-20))
    return s
def S_split(T, lt):
    s = ''
    k = eo_cubic(lt/.35)
    s += f'<line x1="540" y1="{260}" x2="540" y2="{lerp(260,1330,k):.0f}" stroke="#FFFFFF" stroke-width="6" opacity=".8"/>'
    for side, cx, kind, col, title, t0, ph in [(0, 270, 'arroz', '#E8263A', 'ARROZ 1º', 4.02, 0), (1, 810, 'salada', '#22AA64', 'SALADA 1º', 5.1, 2)]:
        h = 640; hy = hip_y(h)
        off = 0 if side == 0 else lerp(600, 0, eo_cubic((T-4.02)/.45))
        pose = REL_F if side == 0 else track(T, [(4.6, .45, dict(ombro_e=50, cotovelo_e=30))], REL_F)
        part = tia('frente', pose, T, cx, h, ph=ph, talk=(side == 1)) + table(cx-230, cx+230, hy+22, FLOOR) + g(bowl(kind), cx, hy+6, .8)
        part += g(graph(440, 330, T, [dict(t0=t0 if side else 0, d=1.3 if side else .01, peak=.95 if side == 0 else .45, tp=.32 if side == 0 else .5, k=3 if side == 0 else 1.6, col=col)], title), cx-220, 300)
        s += g(part, off, 0)
    s += label('ARROZ 1º', '#E8263A', 270, 700, T, 4.1) + label('SALADA 1º', '#22AA64', 810, 700, T, 5.82)
    return s
def S_vs(l, lc, li, r, rc, ri, t0):
    def f(T, lt):
        s = vs_cards(T, t0, l, lc, li, r, rc, ri, y=270)
        pose = track(T, [(t0+.05, .5, SHRUG)], REL_F)
        s += tia('frente', pose, T, 540, 660, ph=1)
        for k, (dx, dy, c) in enumerate([(-170, -40, '#F07918'), (170, -70, '#22AA64'), (0, -120, '#9B59D0')]):
            s += popg(qmark(40, c), 540+dx, 760+dy+6*sw(T, 1.5, k), T, t0+.36+k*.12)
        return s
    return f
def S_starch(T, lt):
    h = 860; cx = 230; hy = hip_y(h)
    pose = track(T, [(8.5, .45, dict(ombro_f=34, cotovelo_f=118)), (9.55, .4, STAND_L), (10.2, .45, dict(ombro_f=112, cotovelo_f=12))], STAND_L)
    s = tia('lado', pose, T, cx, h, ph=.3) + table(330, 640, hy+28, FLOOR) + g(bowl('arroz'), 500, hy+6, .95)
    lx, ly, lr = 720, 600, 270
    k = eo_back((T-8.6)/.45)
    if T > 8.6:
        s += f'<path d="M470,{hy-50} L{lx-lr*.7:.0f},{ly+lr*.7:.0f} M560,{hy-50} L{lx+lr*.3:.0f},{ly+lr*.95:.0f}" stroke="#FFFFFF" stroke-width="5" opacity="{clamp((T-8.6)/.3)*.6:.2f}" stroke-dasharray="14 10"/>'
        brk = eio_cubic((T-10.85)/1.2)
        inner = f'<circle r="{lr}" fill="#0A1C54"/>' + g(chain(T, 7, 30, brk, 0, 56), 0, 10, 1)
        s += g(inner + f'<circle r="{lr}" fill="none" stroke="#FFFFFF" stroke-width="10"/>', lx, ly, k, clamp((T-8.6)/.15))
    s += label('AMIDO', '#F07918', lx, ly-lr-10, T, 10.36, 12.1)
    s += label('GLICOSE', '#FFC83B', lx, ly-lr-10, T, 12.2, tcol='#0A1C54')
    if T > 10.8:
        s += g(text(0, 0, 'RÁPIDO!', 34, '#FFC83B'), lx, ly+lr-50, eo_back((T-10.8)/.3), clamp((T-10.8)/.2)*clamp((12.2-T)/.2))
    return s
def S_blood(T, lt):
    s = g(graph(640, 600, T, [dict(t0=13.2, d=1.5, peak=.98, tp=.36, k=3, col='#E8263A', lab='AÇÚCAR ↑')]), 60, 330)
    pose = track(T, [(13.15, .45, dict(REL_F, ombro_e=118, cotovelo_e=12)), (14.55, .4, dict(ombro_d=150, cotovelo_d=20, ombro_e=150, cotovelo_e=20))], REL_F)
    s += tia('frente', pose, T, 860, 800, ph=.8)
    if T > 14.58:
        k = eo_back((T-14.58)/.35)
        s += g('<path d="M0,-120 L70,-30 L28,-30 L28,90 L-28,90 L-28,-30 L-70,-30 Z" fill="#E8263A" stroke="#FFFFFF" stroke-width="7" stroke-linejoin="round"/>', 380, 1080-60*clamp((T-14.58)/.5), k, 1)
    return s
def S_fiber(T, lt):
    h = 800; cx = 190; hy = hip_y(h)
    pose = track(T, [(15.6, .4, dict(ombro_f=34, cotovelo_f=118)), (16.5, .4, STAND_L), (17.2, .45, dict(ombro_f=96, cotovelo_f=14))], STAND_L)
    s = tia('lado', pose, T, cx, h, ph=.6) + table(240, 470, hy+26, FLOOR) + g(bowl('salada'), 380, hy+6, .8)
    slow = smooth((T-17.3)/.8)
    s += g(intestine(T, 560, 620, slow), 490, 340)
    s += label('FIBRAS', '#22AA64', 770, 1010, T, 17.3, to=(770, 900))
    s += label('MAIS DEVAGAR', '#22AA64', 770, 300, T, 18.46)
    return s
def S_same(T, lt):
    s = ''
    if T < 22.7:
        o = clamp((22.7-T)/.2)
        s += g(popg(bowl('misto'), 290, 470, T, 20.3, base=1.1) + popg(bowl('misto'), 790, 470, T, 20.45, base=1.1)
               + popg(text(0, 0, '=', 130, '#FFFFFF'), 540, 450, T, 20.68), 0, 0, 1, o)
        s += g(label('KCAL', '#FFC83B', 290, 610, T, 21.5, tcol='#0A1C54') + label('KCAL', '#FFC83B', 790, 610, T, 21.6, tcol='#0A1C54')
               + label('MESMAS CALORIAS', '#F07918', 540, 300, T, 21.76), 0, 0, 1, o)
    else:
        k = eo_back((T-22.7)/.4)
        s += g(graph(900, 420, T, [dict(t0=22.7, d=.01, peak=.95, tp=.3, k=3, col='#E8263A', lab='ARROZ 1º'),
                                   dict(t0=23.04, d=1.4, peak=.5, tp=.5, k=1.6, col='#22AA64', lab='SALADA 1º', ly=-40)]), 90, 260, 1, clamp((T-22.7)/.15))
        if T > 24.92:
            s += popg(check(46), 960, 500, T, 24.92)
            s += label('PICO MENOR', '#22AA64', 540, 730, T, 24.92)
    pose = track(T, [(20.35, .45, PRESENT), (24.85, .45, FLEX)], REL_F)
    s += tia('frente', pose, T, 540, 640, ph=1.3)
    return s
def S_fresh(T, lt):
    h = 900; cx = 290; hy = hip_y(h)
    pose = track(T, [(26.1, .45, dict(ombro_f=72, cotovelo_f=16))], STAND_L)
    s = tia('lado', pose, T, cx, h, ph=.2) + table(380, 980, hy+28, FLOOR)
    s += g(steam(T, 3, 160), 690, hy-40, 1.2) + g(bowl('arroz'), 690, hy+6, 1.25)
    s += label('RECÉM-FEITO', '#F07918', 690, hy-300, T, 26.96)
    return s
def S_reheat(T, lt):
    h = 900; cx = 290; hy = hip_y(h)
    pose = track(T, [(0, .01, dict(ombro_f=72, cotovelo_f=16)), (30.4, .45, dict(ombro_f=118, cotovelo_f=14))], STAND_L)
    s = tia('lado', pose, T, cx, h, ph=.2) + table(380, 980, hy+28, FLOOR)
    s += popg(pote(), 690, hy-48, T, 28.2, base=1.15)
    s += label('REQUENTADO', '#3FA7F5', 690, hy-250, T, 29.72)
    if T > 30.5:
        fl = math.cos(min(1, (T-30.5)/.35)*math.pi*2) if T < 30.85 else 1
        s += popg(calendar('ONTEM', fl), 830, 470, T, 30.5)
    return s
def S_fridge(T, lt):
    if T < 35.32:
        pose = track(T, [(33.4, .45, dict(REL_F, ombro_d=88, cotovelo_d=14))], REL_F)
        s = tia('frente', pose, T, 290, 820, ph=.9)
        door = eio_cubic((T-33.35)/.55)
        s += g(fridge(T, door), 780, FLOOR)
        s += label('ESFRIA', '#3FA7F5', 780, 360, T, 33.82)
        if T > 33.82:
            s += g(snow(40, '#E6F7FF', 9), 600, 560, eo_back((T-33.82)/.4), 1, r=T*50)
        return s
    pose = track(T, [(35.35, .45, dict(REL_F, ombro_e=120, cotovelo_e=14))], REL_F)
    s = tia('frente', pose, T, 870, 560, ph=.9)
    lx, ly, lr = 470, 590, 300
    k = eo_back((T-35.32)/.4)
    ice = smooth((T-36.96)/.5)
    inner = f'<circle r="{lr}" fill="#0A1C54"/>' + g(chain(T, 7, 30, 0, ice, 56), 0, 20, 1)
    s += g(inner + f'<circle r="{lr}" fill="none" stroke="#FFFFFF" stroke-width="10"/>', lx, ly, k, 1)
    s += label('AMIDO', '#F07918', lx, ly-lr-6, T, 35.74, 36.95)
    s += label('AMIDO RESISTENTE', '#3FA7F5', lx, ly+lr+70, T, 37.26)
    return s
def S_like(T, lt):
    s = popg(chain(T, 4, 30, 0, 1, 56), 260, 470, T, 38.34) + popg(text(0, 0, '≈', 140, '#FFFFFF'), 540, 460, T, 39.36)
    s += popg(fiber_icon(), 820, 470, T, 40.24, base=1.2) + label('FIBRAS', '#22AA64', 820, 640, T, 40.24)
    s += label('AMIDO RESISTENTE', '#3FA7F5', 260, 640, T, 38.6, size=32)
    if T > 40.5: s += popg(check(40), 960, 360, T, 40.5)
    pose = track(T, [(38.4, .45, PRESENT), (40.2, .4, dict(ombro_d=120, cotovelo_d=16))], REL_F)
    s += tia('frente', pose, T, 540, 640, ph=.4)
    return s
def S_micro(T, lt):
    h = 860; cx = 230; hy = hip_y(h)
    pose = track(T, [(41.2, .45, dict(ombro_f=90, cotovelo_f=10)), (42.6, .4, dict(ombro_f=60, cotovelo_f=60)), (43.4, .45, dict(ombro_f=125, cotovelo_f=10))], STAND_L)
    s = tia('lado', pose, T, cx, h, ph=.2) + table(330, 1010, hy+28, FLOOR)
    on = clamp((T-41.3)/.2)*(1 if T < 42.44 else 0)
    secs = max(0, int(math.ceil((42.44-T)*8)))
    s += g(microwave(T, on, f'0:{secs:02d}' if T < 42.44 else 'OK', T >= 42.44), 690, hy+28)
    if T > 42.44: s += g(steam(T, 3, 120), 640, hy-240, 1)
    if T > 42.9:
        part = g(chain(T, 7, 26, 0, 0, 50), 0, 0)
        part += g(chain(T, 4, 26, 0, 1, 50), -75, 0) if T > 43.42 else ''
        s += popg(part, 690, 560, T, 42.9)
    s += label('BENEFÍCIO', '#22AA64', 690, 420, T, 43.42)
    if T > 43.98: s += popg(check(44), 940, 420, T, 43.98)
    return s
def S_same2(T, lt):
    pose = track(T, [(46.25, .45, dict(REL_F, ombro_e=62, cotovelo_e=24)), (47.05, .45, dict(ombro_d=62, cotovelo_d=24))], REL_F)
    s = tia('frente', pose, T, 540, 800, ph=.7)
    s += popg(potato(), 220, 520, T, 46.38, base=1.25) + popg(snow(26, '#E6F7FF', 6), 320, 430, T, 46.6)
    s += popg(pasta(), 860, 540, T, 47.18, base=1.1) + popg(snow(26, '#E6F7FF', 6), 980, 430, T, 47.4)
    s += label('BATATA', '#F07918', 220, 680, T, 46.5) + label('MACARRÃO', '#F07918', 860, 680, T, 47.3)
    return s
def S_juice(T, lt):
    h = 900; cx = 270; hy = hip_y(h)
    pose = track(T, [(48.6, .45, dict(ombro_f=70, cotovelo_f=16)), (51.6, .45, dict(ombro_f=96, cotovelo_f=10))], STAND_L)
    s = tia('lado', pose, T, cx, h, ph=.2) + table(360, 1040, hy+28, FLOOR)
    fill = eio_cubic((T-48.5)/.9)
    s += g(glass(fill), 610, hy+26)
    s += label('SUCO', '#F07918', 610, hy-330, T, 49.44)
    if T > 50.88:
        u = eo_cubic((T-50.9)/.85)
        x = lerp(1180, 860, u); rot = -(1180-x)/90*57.3
        s += g(orange(90, rot), x, hy-62+(-30*abs(math.sin(u*math.pi*2))*(1-u)))
        s += label('INTEIRA', '#22AA64', 860, hy-250, T, 52.2)
    return s
def S_squeeze(T, lt):
    pose = track(T, [(54.4, .45, dict(REL_F, ombro_d=70, cotovelo_d=20)), (58.9, .45, dict(ombro_d=95, cotovelo_d=12)), (60.2, .4, CROSS)], REL_F)
    s = tia('frente', pose, T, 250, 820, ph=.5)
    gx, gy = 740, 1240
    drops = [56.2, 56.6, 57.0, 57.52]
    n = sum(1 for d in drops if T > d+.45)
    for i, d0 in enumerate(drops):
        if T < d0: continue
        u = (T-d0)/.45
        if u < 1:
            y = lerp(220, gy-280, u*u)
            s += g(orange(62, u*200), gx+(i-1.5)*18, y)
    s += g(glass(n/4*.92), gx, gy, 1.3)
    if n > 0:
        s += g(text(0, 0, str(n), 120, '#FFC83B', extra='stroke="#0A1C54" stroke-width="8" paint-order="stroke"'), 950, 700, 1+.25*math.exp(-(T-drops[n-1]-.45)*8), 1)
    s += label('3 OU 4 LARANJAS', '#F07918', 690, 330, T, 57.88)
    if T > 58.96:
        for k in range(6):
            u = clamp((T-58.96-k*.12)/.9)
            x = lerp(gx, 1010, eio_cubic(u)); y = lerp(gy-360, 1150, u) - 260*math.sin(u*math.pi)
            if 0 < u < 1:
                s += g('<path d="M-40,0 q20,-20 40,0 t40,0" fill="none" stroke="#2FBF63" stroke-width="9" stroke-linecap="round"/>', x, y, 1, 1, r=u*300)
        s += popg(g(trash(60), 0, 0) , 1000, 1180, T, 58.96)
    s += label('SEM FIBRAS', '#E8263A', 740, 520, T, 60.3)
    if T > 60.3: s += popg(xmark(40), 930, 520, T, 60.4)
    return s
def S_whole(T, lt):
    pose = track(T, [(61.3, .45, dict(REL_F, ombro_d=90, cotovelo_d=16)), (65.0, .45, FLEX)], REL_F)
    s = tia('frente', pose, T, 260, 820, ph=1.1)
    fib = smooth((T-62.0)/.5)
    s += popg(orange_half(200, T, fib), 740, 600, T, 61.3)
    s += label('FIBRAS', '#22AA64', 740, 330, T, 62.0)
    s += label('ABSORÇÃO LENTA', '#22AA64', 740, 880, T, 63.76, 65.0, size=36)
    if T > 65.0:
        s += popg(meter(T, eio_cubic((T-65.1)/.9)*.9), 740, 900, T, 65.0)
        if T > 65.66: s += popg(check(38), 990, 900, T, 65.66)
    return s
def S_order(T, lt):
    s = ''
    c = (f'<rect x="-450" y="0" width="900" height="460" rx="30" fill="#0A1C54" stroke="#FFFFFF" stroke-width="6"/>'
         + text(0, 52, 'NO DIABETES IMPORTA', 40, '#FFFFFF'))
    s += popg(c, 540, 250, T, 67.36)
    rows = [(69.66, 'O QUE VOCÊ COME', '#ECEBEE', 380), (71.62, 'COMO', '#DE7800', 470), (72.68, 'EM QUE ORDEM', '#FFC83B', 560)]
    for t0, tx, col, y in rows:
        s += popg(text(0, 0, tx, 52, col), 400, y, T, t0)
    if T > 72.84:
        s += popg(g(bowl('salada'), 0, 0, .45) + text(0, -60, '1', 40, '#FFFFFF'), 790, 590, T, 72.84)
        s += popg(text(0, 0, '→', 50, '#FFFFFF'), 860, 590, T, 72.95)
        s += popg(g(bowl('arroz'), 0, 0, .45) + text(0, -60, '2', 40, '#FFFFFF'), 930, 590, T, 73.05)
    pose = track(T, [(66.8, .45, PRESENT), (69.6, .35, dict(ombro_d=110, cotovelo_d=20)), (71.55, .35, dict(ombro_d=60, cotovelo_d=40, ombro_e=110, cotovelo_e=20)), (72.8, .4, FLEX)], REL_F)
    s += tia('frente', pose, T, 540, 600, ph=.2)
    return s
def S_cta(T, lt):
    s = ''
    pose = track(T, [(73.9, .5, CROSS), (76.5, .45, dict(REL_F, ombro_d=150, cotovelo_d=12, ombro_e=12, cotovelo_e=6)), (77.9, .5, FLEX)], REL_F)
    s += tia('frente', pose, T, 540, 900, ph=0)
    if T < 76.9:
        slide = eo_cubic((T-73.85)/.4) * (1-ei_cubic((T-76.45)/.4))
        s += g(phone(T, (T-73.8)*260, clamp((T-74.98)/.35)), lerp(1300, 860, slide), 640, .9)
        s += label('BESTEIRA', '#E8263A', 860, 1010, T, 74.98, 76.4)
    # confete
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
    (0.00, 4.02, S_hook, 'Arroz primeiro', True),
    (4.02, 6.82, S_split, 'Arroz × Salada', True),
    (6.82, 8.36, S_vs('ARROZ PRIMEIRO', '#E8263A', bowl('arroz'), 'SALADA PRIMEIRO', '#22AA64', bowl('salada'), 6.82), None, True),
    (8.36, 13.12, S_starch, 'Amido vira glicose', True),
    (13.12, 15.46, S_blood, 'Açúcar no sangue', True),
    (15.46, 20.28, S_fiber, 'Fibras', True),
    (20.28, 25.92, S_same, 'Mesmo prato', True),
    (25.92, 28.14, S_fresh, 'Arroz recém-feito', True),
    (28.14, 31.84, S_reheat, 'Arroz requentado', False),
    (31.84, 33.24, S_vs('RECÉM-FEITO', '#F07918', bowl('arroz'), 'REQUENTADO', '#3FA7F5', pote(), 31.84), None, True),
    (33.24, 38.34, S_fridge, 'Amido resistente', True),
    (38.34, 41.10, S_like, 'Amido resistente', True),
    (41.10, 45.10, S_micro, 'Reaquecer', True),
    (45.10, 48.24, S_same2, 'Batata e macarrão', True),
    (48.24, 53.20, S_juice, 'Suco × Laranja', True),
    (53.20, 54.32, S_vs('SUCO', '#F07918', glass(.85).replace('','') , 'LARANJA INTEIRA', '#22AA64', orange(90), 53.2), None, True),
    (54.32, 61.20, S_squeeze, 'Suco de laranja', True),
    (61.20, 66.64, S_whole, 'Fruta inteira', True),
    (66.64, 73.82, S_order, 'A ordem importa', True),
    (73.82, 99.0, S_cta, None, True),
]
# o ícone do copo no VS precisa ficar mais baixo (base no 0)
SCENES[15] = (53.20, 54.32, S_vs('SUCO', '#F07918', g(glass(.85), 0, 120, .8), 'LARANJA INTEIRA', '#22AA64', orange(90), 53.2), None, True)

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
    if idx == 0: z += .1*(1-eo_cubic(lt/.5))
    cam = f'<g transform="translate(540,960) scale({z:.4f}) translate(-540,-960)">{world}</g>'
    extra = ''
    if idx == 0:
        pulse = clamp(T/.2)*clamp((2.6-T)/.5)*(.6+.4*sw(T, 2.2))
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
    (0.00, 'boom', .95), (0.02, 'riser', .25), (0.30, 'alarm', .45), (0.95, 'pop', .5), (1.28, 'pop', .55), (2.38, 'pop2', .5), (3.02, 'swoosh', .45),
    (4.02, 'whoosh', .6), (5.10, 'swoosh', .35), (5.82, 'pop', .5), (5.95, 'sparkle', .35),
    (6.82, 'scratch', .7), (7.18, 'boing', .5),
    (8.36, 'whoosh', .55), (8.70, 'crunch', .45), (10.36, 'pop', .5), (10.85, 'pop2', .45), (11.05, 'pop2', .45), (11.25, 'pop2', .45), (11.45, 'pop2', .45), (12.30, 'ding', .45),
    (13.12, 'whoosh', .55), (13.25, 'riser', .45), (14.58, 'boom', .8), (14.62, 'alarm', .4),
    (15.46, 'whoosh', .55), (15.75, 'crunch', .45), (17.30, 'pop', .5), (17.32, 'sparkle', .3), (18.46, 'tapestop', .45), (19.32, 'ding', .4),
    (20.28, 'whoosh', .55), (20.68, 'pop', .5), (21.50, 'pop2', .45), (21.76, 'pop', .5), (22.70, 'swoosh', .45), (24.92, 'ding', .5), (24.95, 'sparkle', .35),
    (25.92, 'whoosh', .55), (26.05, 'hiss', .3), (26.96, 'pop', .5),
    (28.14, 'swoosh', .5), (28.20, 'pop2', .45), (29.72, 'pop', .5), (30.50, 'flip', .55),
    (31.84, 'scratch', .7), (32.18, 'boing', .5),
    (33.24, 'whoosh', .5), (33.40, 'flip', .3), (33.82, 'freeze', .45), (35.32, 'whoosh', .55), (35.74, 'pop', .5), (36.96, 'freeze', .5), (37.26, 'pop', .5),
    (38.34, 'pop', .5), (39.36, 'pop2', .45), (40.24, 'pop', .5), (40.50, 'ding', .45),
    (41.10, 'whoosh', .5), (41.30, 'hum', .3), (42.44, 'ding', .55), (42.90, 'pop2', .45), (43.42, 'pop', .5), (43.98, 'sparkle', .4),
    (45.10, 'whoosh', .55), (46.38, 'boing', .45), (46.40, 'pop', .45), (47.18, 'boing', .45), (47.20, 'pop', .45),
    (48.24, 'whoosh', .5), (48.50, 'pour', .4), (49.44, 'pop', .5), (50.90, 'roll', .45), (51.76, 'plop', .5), (52.20, 'pop', .5),
    (53.20, 'scratch', .7), (53.56, 'boing', .5),
    (54.32, 'whoosh', .5), (56.60, 'plop', .5), (57.05, 'plop', .5), (57.45, 'plop', .5), (57.97, 'plop', .5), (57.88, 'pop', .45), (58.96, 'swoosh', .5), (60.30, 'buzzer', .5),
    (61.20, 'whoosh', .5), (61.30, 'pop', .45), (62.00, 'sparkle', .35), (63.04, 'tapestop', .4), (63.76, 'pop', .5), (65.00, 'riser', .3), (65.66, 'ding', .5),
    (66.64, 'whoosh', .5), (67.36, 'pop', .5), (69.66, 'pop', .5), (71.62, 'pop', .5), (72.68, 'pop', .5), (72.84, 'ding', .5), (72.90, 'sparkle', .35),
    (73.82, 'whoosh', .55), (74.98, 'buzzer', .5), (76.45, 'swoosh', .5), (76.55, 'pop', .5), (77.22, 'click', .7), (77.24, 'confetti', .5), (77.30, 'fanfare', .4),
]
# 4 laranjas caindo (tempo do impacto = drop + 0.45)
SFX = [x for x in SFX if x[1] != 'plop' or x[0] < 54] + [(d+.45, 'plop', .5) for d in (56.2, 56.6, 57.0, 57.52)]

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
