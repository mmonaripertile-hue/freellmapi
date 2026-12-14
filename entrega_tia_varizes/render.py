"""Tia Nastácia — "Trabalhar em pé e varizes". Script único: transcreve o MP3, anima,
sintetiza música + efeitos, mixa e junta no ffmpeg.  Uso: python3 render.py voz.mp3 saida.mp4"""
import math, json, os, sys, io, subprocess, random
import numpy as np, cairosvg
from PIL import Image, ImageFont
from scipy.signal import butter, lfilter
import tia_nastacia as tn

FPS, W, H, SR = 30, 1080, 1920, 48000
VOZ = sys.argv[1] if len(sys.argv) > 1 else "voz.mp3"
OUT = sys.argv[2] if len(sys.argv) > 2 else "tia_varizes.mp4"
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 100)

# ============================ 1. TRANSCRIÇÃO ============================
def transcrever():
    cache = os.path.join(HERE, "words.json")
    if os.path.exists(cache):
        return json.load(open(cache))
    from faster_whisper import WhisperModel
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", VOZ, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                                     capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    m = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(a, language="pt", word_timestamps=True, beam_size=5)
    Wd = [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in segs for w in s.words]
    json.dump(Wd, open(cache, "w"), ensure_ascii=False)
    return Wd

def limpar(Wd):
    """Só corrige a grafia do reconhecimento (a fala do MP3 não muda)."""
    out = []
    for w, a, b in Wd:
        if w.startswith("-") and out:
            out[-1][0] += w[1:]; out[-1][2] = b; continue
        out.append([w, a, b])
    fix = {"movemente": "movimente", "panto": "panturrilha"}
    for o in out:
        k = o[0].lower().strip(".,:;!?")
        if k in fix: o[0] = fix[k]
        if o[0].lower().startswith("pant"): o[0] = "panturrilha."
    return out

WORDS = limpar(transcrever())
T_END = WORDS[-1][2] + 1.0
NF = int(round(T_END * FPS))
KEYS = {"pé", "dobrar", "risco", "varizes", "garçons", "cabeleireiros", "enfermeiros", "cozinheiros", "horas",
        "surpreender", "sangue", "coração", "gravidade", "panturrilha", "bomba", "cima", "parado", "menos",
        "acumular", "pressão", "veias", "problema", "imóvel", "caminhe", "movimente", "ponta", "nastácia", "corpo"}

def wt(palavra, n=1):
    """Início da n-ésima ocorrência de uma palavra."""
    c = 0
    for w, a, b in WORDS:
        if w.lower().strip(".,:;!?") == palavra:
            c += 1
            if c == n: return a
    raise KeyError(palavra)

# ============================ 2. BOCA (ritmo das sílabas) ============================
def curva_boca():
    a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", VOZ, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                                     capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    b, c = butter(2, [250 / 8000, 3500 / 8000], "band"); a = lfilter(b, c, a)
    hop = 160; n = len(a) // hop
    env = np.sqrt(np.array([np.mean(a[i * hop:(i + 1) * hop + 240] ** 2) for i in range(n)]) + 1e-10)  # 100 Hz
    db = 20 * np.log10(env); pk = np.percentile(db, 98)
    lvl = np.clip((db - (pk - 32)) / 26, 0, 1)
    slow = np.convolve(lvl, np.ones(15) / 15, "same")
    syl = np.clip((lvl - slow) * 3 + 0.5, 0, 1)            # realça o pulso de cada sílaba
    op = np.clip(lvl * (0.45 + 0.55 * syl), 0, 1)
    res = []
    prev = 0
    for f in range(NF):
        t = f / FPS
        falando = any(w[1] - 0.03 <= t <= w[2] + 0.02 for w in WORDS)
        gap = any(WORDS[i][2] < t < WORDS[i + 1][1] and WORDS[i + 1][1] - WORDS[i][2] < 0.14 for i in range(len(WORDS) - 1))
        i = min(n - 1, int(t * 100))
        v = float(op[max(0, i - 1):i + 2].max())
        if not (falando or gap) or v < 0.05:
            res.append(None); prev = 0; continue
        v = prev + (v - prev) * (0.85 if v > prev else 0.6)   # abre rápido, fecha macio
        prev = v; res.append(v)
    return res

BOCA = curva_boca()

# ============================ 3. ADAPTAÇÕES MÍNIMAS DA SKILL ============================
_MOUTH = {"ab": None}
_boca_orig = tn.boca
def _boca_perfil(x, y, expressao, w=10):
    """Boca de perfil animada (adaptação pedida): fechada = sorriso curto da skill; falando = abre/fecha."""
    ab = _MOUTH["ab"]
    if ab is None: return _boca_orig(x, y, "feliz", w)
    a = max(0.0, min(1.0, ab)); rx, ry = 4.5 + 2.8 * a, 1.6 + 7.8 * a
    return (f'<ellipse cx="{x + 1:.1f}" cy="{y + 1 + ry * 0.35:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{tn.C["boca"]}" '
            f'stroke="{tn.C["contorno"]}" stroke-width="1.5"/>')
tn.boca = _boca_perfil


# ---- pés juntos e chapados no chão (vista de lado) ----
_G = {"ground": 836.0, "contato": 0.0, "calca": None, "cab": None}
_perna_orig = tn.perna
def _perna(x, y, coxa, joelho, atras=False):
    """A perna de trás nasce na mesma altura do quadril da perna da frente (6 un. atrás):
    os dois pés pisam no mesmo chão e ficam colados quando ela está parada."""
    if atras: x += 8; y += 12
    k = _pt(x, y, coxa, 165); a = _pt(*k, coxa + min(0, joelho), 160)
    _G["contato"] = _cl(1 - (_G["ground"] - a[1]) / 22)
    r = _perna_orig(x, y, coxa, joelho, atras)
    _G["contato"] = 0.0
    return r
tn.perna = _perna
_peca_orig = tn.peca
def _peca(x, y, a, L, frente, tras, cores, *aa, **kw):
    if _G["calca"] and L == 160: cores = _G["calca"]        # canela coberta pela calça (só profissionais)
    return _peca_orig(x, y, a, L, frente, tras, cores, *aa, **kw)
tn.peca = _peca
_HEEL = {"h": 0.0}
_ten_orig = tn.tenis_lado
def _tenis(x, y, inc):
    """Ponta dos pés: o tênis gira no tornozelo (dedos para baixo) — o corpo sobe na mesma medida."""
    s = _ten_orig(x, y, inc * (1 - _G["contato"]))   # pé de apoio fica chapado no chão
    if _HEEL["h"] <= 0: return s
    i = s.index(">") + 1
    return s[:i] + f'<g transform="rotate({_HEEL["h"]:.1f})">' + s[i:-4] + "</g></g>"
tn.tenis_lado = _tenis
def heel_lift(h):
    r = math.radians(h); return 66 * math.sin(r) + 18 * math.cos(r) - 18

def _cl(x, a=0.0, b=1.0): return max(a, min(b, x))
# ============================ 4. MATEMÁTICA DE ANIMAÇÃO ============================
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_io(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x, s=1.9): x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def pop(t, t0, d=0.28, t1=None, fo=0.2):
    """Escala de entrada com overshoot e saída em fade. Retorna (escala, opacidade)."""
    if t < t0: return 0.0, 0.0
    sc = back((t - t0) / d)
    op = clamp((t - t0) / 0.08)
    if t1 is not None:
        if t >= t1 + fo: return 0.0, 0.0
        if t > t1: op *= 1 - (t - t1) / fo
    return sc, op
def impulso(t, t0, dur=0.55):
    """Gesto: antecipação (-), golpe com overshoot e acomodação."""
    u = t - t0
    if u < -0.12 or u > dur + 0.4: return 0.0
    if u < 0: return -0.25 * math.sin(math.pi * (u + 0.12) / 0.12)
    return math.exp(-u / dur * 2.2) * math.sin(min(u / 0.16, 1) * math.pi / 2) * (1 + 0.18 * math.sin(u * 18) * math.exp(-u * 6))
def lerp(a, b, x): return a + (b - a) * x
def respira(t): return math.sin(2 * math.pi * t / 3.4)

def cam(t, keys):
    """keys: [(t, cx, cy, z, ease)] — ease 'io' suave, 'back' com overshoot, 'cut' corte seco."""
    if t <= keys[0][0]: return keys[0][1:4]
    for (t0, x0, y0, z0, _), (t1, x1, y1, z1, e) in zip(keys, keys[1:]):
        if t < t1:
            if e == "cut": return x0, y0, z0
            u = (t - t0) / (t1 - t0); k = back(u, 1.2) if e == "back" else ease_io(u)
            return lerp(x0, x1, k), lerp(y0, y1, k), lerp(z0, z1, k)
    return keys[-1][1:4]

# ============================ 5. TIA (código da skill) ============================
def _pt(x, y, a, L): return tn._pt(x, y, a, L)
STAND = dict(tronco=4, coxa_f=0, joelho_f=0, coxa_t=0, joelho_t=0, ombro_f=6, cotovelo_f=18, ombro_t=-6, cotovelo_t=14)

def ground_dy(p):
    k1 = _pt(210, 511, p["coxa_f"], 165); a1 = _pt(*k1, p["coxa_f"] + min(0, p["joelho_f"]), 160)
    k2 = _pt(204, 511, p["coxa_t"], 165); a2 = _pt(*k2, p["coxa_t"] + min(0, p["joelho_t"]), 160)
    return 836 - max(a1[1], a2[1]), (k1, a1)

class Tia:
    """Uma Tia posicionada no mundo. X,Y = ponto entre os pés no chão; s = escala."""
    def __init__(s, vista, pose, X=540, Y=1700, sc=1.55, expr="feliz", ab=None, heel=0.0, flip=False, sway=0.0, squash=0.0, quem=None):
        s.vista, s.X, s.Y, s.sc, s.heel, s.flip = vista, X, Y, sc, heel, flip
        base = tn.POSE_LADO if vista == "lado" else tn.POSE_FRENTE
        s.p = dict(base, **pose)
        s.dy = 0.0
        if vista == "lado":
            s.dy, (s.knee, s.ankle) = ground_dy(s.p)
        _G["ground"] = 836 - s.dy
        s.dy -= heel_lift(heel) if heel > 0 else 0
        _MOUTH["ab"] = ab; _HEEL["h"] = heel
        if quem: body = profissional(quem, s.p, expr)
        elif vista == "lado": body = tn._lado(s.p, expr)
        elif vista == "frente": body = tn._frente_nova(s.p, expr if expr == "satisfeita" else ("falando" if ab is not None else expr), ab)
        else: body = tn._frente_costas(s.p, expr, True)
        _HEEL["h"] = 0
        fl = -1 if flip else 1
        s.sway, s.squash = sway, squash
        s.tf = (f'translate({X:.1f},{Y:.1f}) rotate({sway:.2f}) scale({s.sc * fl * (1 - squash * 0.5):.4f},{s.sc * (1 + squash):.4f}) '
                f'translate(-200,{-850 + s.dy:.1f})')
        s.body = body
    def svg(s, extra=""):
        sh = f'<ellipse cx="{s.X}" cy="{s.Y + 16 * s.sc}" rx="{120 * s.sc}" ry="{12 * s.sc}" fill="#061a52" opacity="0.28"/>'
        return sh + f'<g transform="{s.tf}" stroke-linecap="round">{s.body}{extra}</g>'
    def w(s, lx, ly):
        """Ponto local da Tia -> mundo (aproximação sem sway/squash, suficiente para rótulos)."""
        fl = -1 if s.flip else 1
        return s.X + s.sc * fl * (lx - 200), s.Y + s.sc * (ly - 850 + s.dy)
    def canela_frame(s):
        k, a = s.knee, s.ankle
        ca = s.p["coxa_f"] + min(0, s.p["joelho_f"])
        return f'translate({k[0]:.1f},{k[1]:.1f}) rotate({-ca:.1f})'
    def calf_world(s):
        k, a = s.knee, s.ankle
        return s.w(lerp(k[0], a[0], 0.38) - 18, lerp(k[1], a[1], 0.38))

def piscar(t):
    for t0 in (1.9, 5.2, 8.7, 12.1, 15.6, 20.3, 24.0, 29.4, 33.8, 37.9, 41.2, 46.1, 50.4, 54.2):
        if t0 <= t < t0 + 0.11: return True
    return False

# ---- poses em movimento ----
def pose_parada(t, cansada=0.0):
    p = dict(STAND); b = respira(t)
    p["tronco"] = 4 + 1.2 * b
    p["ombro_f"] += 2 * b; p["ombro_t"] -= 2 * b
    ws = math.sin(2 * math.pi * t / 2.6)                  # troca de peso de uma perna para outra
    p["tronco"] += cansada * (3 + 1.5 * ws)                 # cansaço: inclina e balança o tronco, pés parados
    p["ombro_f"] += cansada * 4; p["cotovelo_f"] -= cansada * 6
    return p

BEAT = 60 / 103
def pose_andar(t, amp=1.0, joelho_alto=0.0):
    ph = 2 * math.pi * t / (2 * BEAT)
    sn, cs = math.sin(ph), math.cos(ph)
    p = dict(STAND)
    A = 24 * amp
    p["coxa_f"] = 4 + A * sn + joelho_alto * 50 * max(0, sn)
    p["coxa_t"] = 2 - A * sn + joelho_alto * 50 * max(0, -sn)
    p["joelho_f"] = -6 - 42 * amp * max(0, cs) ** 1.3 - joelho_alto * 70 * max(0, sn)
    p["joelho_t"] = -6 - 42 * amp * max(0, -cs) ** 1.3 - joelho_alto * 70 * max(0, -sn)
    p["ombro_f"] = 4 - 24 * amp * sn; p["ombro_t"] = -4 + 24 * amp * sn
    p["cotovelo_f"] = 30 + 14 * max(0, -sn); p["cotovelo_t"] = 30 + 14 * max(0, sn)
    p["tronco"] = 7 + 2 * abs(sn) * amp
    return p

def gestos(t, ts, base=None):
    """Braços de frente: batidas no ritmo da fala (palavras-chave), alternando lados."""
    p = dict(tn.POSE_FRENTE, **(base or {}))
    b = respira(t)
    p["ombro_e"] += 3 * b; p["ombro_d"] += 3 * b
    for i, t0 in enumerate(ts):
        g = impulso(t, t0)
        if g == 0: continue
        lado = "d" if i % 2 == 0 else "e"
        p["ombro_" + lado] += 34 * g; p["cotovelo_" + lado] += 70 * g
    return p


# ============================ 5b. PROFISSIONAIS (mesmo estilo inflado, outras pessoas) ============================
def _tom(h, k):
    c = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(clamp(v * k if k < 1 else v + (255 - v) * (k - 1), 0, 255)):02X}" for v in c)
PROF = {
    "garcom":       dict(pele="#E3A47A", camisa="#F5F5F8", vies="#F5F5F8", calca="#24242E", sapato="#2B2B33", cabelo="#2A1A10", homem=True),
    "cabeleireira": dict(pele="#C07A4E", camisa="#E8268A", vies="#FFFFFF", calca="#5B3FA8", sapato="#FFFFFF", cabelo="#3A2416", homem=False),
    "enfermeiro":   dict(pele="#7A4024", camisa="#2FB37A", vies="#2FB37A", calca="#2FB37A", sapato="#F4F1E8", cabelo="#1E140E", homem=True),
    "cozinheiro":   dict(pele="#F0B88E", camisa="#FFFFFF", vies="#FFFFFF", calca="#5E6478", sapato="#2B2B33", cabelo="#5A3A1E", homem=True),
}
def _cabeca_prof(x, y, expressao):
    k = _G["cab"]; P = PROF[k]; C = tn.C; s = []
    hair = P["cabelo"]
    if k == "cabeleireira":   # cabelo comprido caindo nas costas
        s.append(f'<path d="M{x-40},{y-30} Q{x-76},{y+10} {x-64},{y+96} Q{x-40},{y+108} {x-22},{y+70} Q{x-26},{y+20} {x-10},{y-20} Z" fill="{hair}" stroke="#1A0E08" stroke-width="4"/>')
    s.append(f'<path d="M{x-48},{y+6} Q{x-52},{y-50} {x},{y-52} Q{x+44},{y-50} {x+48},{y-14} '
             f'Q{x+50},{y-4} {x+58},{y+4} Q{x+62},{y+12} {x+52},{y+16} Q{x+52},{y+26} {x+50},{y+32} '
             f'Q{x+46},{y+50} {x+24},{y+52} Q{x-4},{y+54} {x-24},{y+42} Z" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{tn.SW}" stroke-linejoin="round"/>')
    s.append(tn.orelha(x - 4, y + 6))
    s.append(tn.olho(x + 32, y - 6, expressao))
    s.append(f'<ellipse cx="{x+30}" cy="{y+20}" rx="11" ry="8" fill="{C["blush"]}" opacity="{0.45 if P["homem"] else 0.85}"/>')
    s.append(tn.boca(x + 42, y + 34, expressao))
    if k == "garcom":     # cabelo curto penteado + gravata-borboleta
        s.append(f'<path d="M{x-52},{y+18} Q{x-62},{y-60} {x+6},{y-62} Q{x+50},{y-60} {x+52},{y-22} Q{x+30},{y-40} {x+4},{y-30} Q{x-22},{y-22} {x-30},{y+18} Z" fill="{hair}" stroke="#120A06" stroke-width="4" stroke-linejoin="round"/>')
        s.append(f'<path d="M{x+10},{y+64} L{x-6},{y+54} L{x-6},{y+74} Z M{x+10},{y+64} L{x+26},{y+54} L{x+26},{y+74} Z" fill="#141418" stroke="#000" stroke-width="2"/><circle cx="{x+10}" cy="{y+64}" r="5" fill="#141418"/>')
    elif k == "cabeleireira":   # topo + coque com presilha
        s.append(f'<path d="M{x-56},{y+16} Q{x-66},{y-64} {x+4},{y-64} Q{x+52},{y-62} {x+52},{y-20} Q{x+28},{y-44} {x},{y-30} Q{x-24},{y-20} {x-34},{y+16} Z" fill="{hair}" stroke="#1A0E08" stroke-width="4" stroke-linejoin="round"/>')
        s.append(f'<circle cx="{x-30}" cy="{y-70}" r="24" fill="{hair}" stroke="#1A0E08" stroke-width="4"/><rect x="{x-14}" y="{y-66}" width="22" height="9" rx="4" fill="#FFC83B" stroke="#B88A0E" stroke-width="2"/>')
        s.append(tn.argola(x - 4, y + 34, 10))
    elif k == "enfermeiro":     # touca cirúrgica verde
        s.append(f'<path d="M{x-54},{y+12} Q{x-64},{y-66} {x+4},{y-66} Q{x+54},{y-64} {x+52},{y-18} Q{x+20},{y-30} {x-20},{y-26} Q{x-40},{y-18} {x-54},{y+12} Z" fill="#2FB37A" stroke="#17704A" stroke-width="4" stroke-linejoin="round"/>')
        s.append(f'<path d="M{x-30},{y-50} Q{x},{y-60} {x+34},{y-40}" fill="none" stroke="#7FE0B0" stroke-width="4" stroke-linecap="round"/>')
    else:                        # cozinheiro: bigode, chapéu de chef e lenço vermelho
        s.append(f'<path d="M{x-50},{y+16} Q{x-56},{y-20} {x-40},{y-30} L{x-34},{y+12} Z" fill="{hair}"/>')
        s.append(f'<path d="M{x+34},{y+26} Q{x+48},{y+16} {x+60},{y+26} Q{x+50},{y+30} {x+34},{y+26} Z" fill="{hair}" stroke="#2A1A0E" stroke-width="2"/>')
        s.append(f'<path d="M{x-46},{y-28} L{x+46},{y-34} L{x+44},{y-56} L{x-46},{y-50} Z" fill="#FFFFFF" stroke="#B5AF9A" stroke-width="4" stroke-linejoin="round"/>')
        s.append(f'<path d="M{x-44},{y-50} Q{x-70},{y-90} {x-34},{y-108} Q{x-20},{y-140} {x+8},{y-122} Q{x+40},{y-140} {x+50},{y-100} Q{x+72},{y-80} {x+44},{y-56} Z" fill="#FFFFFF" stroke="#B5AF9A" stroke-width="4" stroke-linejoin="round"/>')
        s.append(f'<path d="M{x-6},{y+58} L{x+30},{y+60} L{x+14},{y+80} Z" fill="#E8263A" stroke="#7A140C" stroke-width="3" stroke-linejoin="round"/>')
    return "".join(s)

_BUSTO = "Q34,-210 38,-190 Q58,-176 58,-146 Q56,-118 40,-108 Q42,-74 46,-40 Z"
def profissional(k, p, expr):
    P = PROF[k]; C = tn.C; salvo = dict(C); s_ate = tn.SHORT_ATE; cab = tn.cabeca_lado
    pele, cam, cal, sap = P["pele"], P["camisa"], P["calca"], P["sapato"]
    C.update(pele=pele, pele_sombra=_tom(pele, 0.8), pele_brilho=_tom(pele, 1.35), pele_tras=_tom(pele, 0.82),
             pele_tras_sombra=_tom(pele, 0.68), pele_tras_brilho=_tom(pele, 1.0), contorno=_tom(pele, 0.42), blush=_tom(pele, 0.95) if P["homem"] else "#E8553A",
             regata=cam, regata_sombra=_tom(cam, 0.85), regata_brilho=_tom(cam, 1.25), vies=P["vies"], contorno_regata=_tom(cam, 0.55),
             short=cal, short_luz=_tom(cal, 1.25), faixa=_tom(cal, 0.8), contorno_short=_tom(cal, 0.45),
             tenis=sap, sola=_tom(sap, 0.75), tenis_risco=_tom(sap, 0.8), contorno_tenis=_tom(sap, 0.55))
    _G["calca"] = (cal, _tom(cal, 0.8), _tom(cal, 1.3)); _G["cab"] = k
    tn.SHORT_ATE = 1.08; tn.cabeca_lado = _cabeca_prof
    try:
        body = tn._lado(p, expr)
    finally:
        C.clear(); C.update(salvo); tn.SHORT_ATE = s_ate; tn.cabeca_lado = cab; _G["calca"] = None
    if P["homem"]: body = body.replace(_BUSTO, "Q34,-210 40,-190 Q50,-150 46,-110 Q44,-74 46,-40 Z")
    return body

# ============================ 6. ELEMENTOS GRÁFICOS ============================
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def tw(text, size): return FONT.getlength(text) * size / 100

def pill(x, y, text, bg, fg="#FFFFFF", size=34, border="#FFFFFF", bw=4, sc=1.0, op=1.0, padx=22, h=None, r=None, rot=0):
    if op <= 0 or sc <= 0: return ""
    w = tw(text, size) + 2 * padx; h = h or size * 1.75; r = r if r is not None else h / 2
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot}) scale({sc:.3f})" opacity="{op:.3f}">'
            f'<rect x="{-w / 2:.1f}" y="{-h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r:.1f}" fill="{bg}" '
            f'{"" if not border else f"stroke=\"{border}\" stroke-width=\"{bw}\""}/>'
            f'<text x="0" y="{size * 0.36:.1f}" font-family="Inter" font-weight="700" font-size="{size}" text-anchor="middle" fill="{fg}">{esc(text)}</text></g>')

def callout(t, t0, px, py, x, y, text, cor, t1=None):
    sc, op = pop(t, t0, 0.3, t1)
    if op <= 0: return ""
    ln = clamp((t - t0) / 0.18)
    ex, ey = lerp(x, px, ln), lerp(y, py, ln)
    return (f'<g opacity="{op:.3f}"><line x1="{x}" y1="{y}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="#FFFFFF" stroke-width="4"/>'
            f'<circle cx="{px}" cy="{py}" r="{9 * ln:.1f}" fill="#FFFFFF" stroke="{cor}" stroke-width="4"/></g>'
            + pill(x, y, text.upper(), cor, sc=sc, op=op))

def titulo(t, text, t0, t1=None):
    sc, op = pop(t, t0, 0.3, t1)
    return pill(540, 172, text, "#FFFFFF", "#0B0B13", 40, "#0B0B13", 3, sc, op, 28)

def legenda(t):
    cur = None
    for i, (w, a, b) in enumerate(WORDS):
        if a <= t + 1e-6: cur = i
    if cur is None: return ""
    w, a, b = WORDS[cur]
    txt = w.strip(".,:;!?\"'")
    txt = txt[:1].upper() + txt[1:]
    key = txt.lower() in KEYS
    sc = lerp(0.9, 1.0, ease_out((t - a) / 0.1))
    size = 62; wd = tw(txt, size) + 48
    return (f'<g transform="translate(540,1398) scale({sc:.3f})"><rect x="{-wd / 2:.1f}" y="-38" width="{wd:.1f}" height="76" rx="14" fill="#ECEBEE"/>'
            f'<text x="0" y="22" font-family="Inter" font-weight="700" font-size="{size}" text-anchor="middle" fill="{"#DE7800" if key else "#0B0B13"}">{esc(txt)}</text></g>')

def relogio(x, y, r, ang_m, sc=1.0, op=1.0):
    if op <= 0: return ""
    s = [f'<g transform="translate({x},{y}) scale({sc:.3f})" opacity="{op:.3f}">',
         f'<circle r="{r + 10}" fill="#0A1C54"/><circle r="{r}" fill="#FFFFFF"/>']
    for k in range(12):
        a = k * math.pi / 6
        s.append(f'<line x1="{0.82 * r * math.sin(a):.1f}" y1="{-0.82 * r * math.cos(a):.1f}" x2="{0.95 * r * math.sin(a):.1f}" y2="{-0.95 * r * math.cos(a):.1f}" stroke="#0A1C54" stroke-width="{6 if k % 3 == 0 else 3}"/>')
    ah = ang_m / 12
    for a, L, wd in ((ah, 0.5, 10), (ang_m, 0.78, 6)):
        rr = math.radians(a)
        s.append(f'<line x1="0" y1="0" x2="{L * r * math.sin(rr):.1f}" y2="{-L * r * math.cos(rr):.1f}" stroke="#0A1C54" stroke-width="{wd}" stroke-linecap="round"/>')
    s.append(f'<circle r="8" fill="#E8263A"/></g>')
    return "".join(s)

def selo(x, y, text, t, t0, rot=-8, cor="#E8263A", size=64):
    if t < t0: return ""
    u = (t - t0) / 0.22
    sc = lerp(2.4, 1.0, ease_out(u)) if u < 1 else 1.0 + 0.04 * math.sin((t - t0) * 9) * math.exp(-(t - t0) * 2)
    return pill(x, y, text, cor, "#FFFFFF", size, "#FFFFFF", 7, sc, clamp(u * 3), 30, rot=rot, r=22)

def interrog(t, t0, x, y, cor, rot=0):
    sc, op = pop(t, t0, 0.3)
    if op <= 0: return ""
    y += 8 * math.sin((t - t0) * 5)
    return (f'<g transform="translate({x},{y:.1f}) rotate({rot + 6 * math.sin((t - t0) * 3)}) scale({sc:.3f})" opacity="{op:.3f}">'
            f'<circle r="40" fill="{cor}" stroke="#FFFFFF" stroke-width="6"/>'
            f'<text y="23" font-family="Inter" font-weight="700" font-size="62" text-anchor="middle" fill="#FFFFFF">?</text></g>')

def check(x, y, sc, op, ok=True):
    if op <= 0: return ""
    cor = "#22AA64" if ok else "#E8263A"
    sym = ('<path d="M-20,2 L-6,16 L22,-14" fill="none" stroke="#FFF" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>' if ok else
           '<path d="M-16,-16 L16,16 M16,-16 L-16,16" stroke="#FFF" stroke-width="10" stroke-linecap="round"/>')
    return f'<g transform="translate({x},{y}) scale({sc:.3f})" opacity="{op:.3f}"><circle r="40" fill="{cor}" stroke="#FFF" stroke-width="6"/>{sym}</g>'

def chevrons(x, y0, y1, t, desce, cor, op=1.0, n=7, wd=26):
    if op <= 0: return ""
    s = []; span = y1 - y0
    for i in range(n):
        f = ((i / n) + t * (0.45 if desce else 0.6)) % 1.0
        yy = y0 + (f if desce else 1 - f) * span
        a = op * math.sin(math.pi * f)
        d = wd if desce else -wd
        s.append(f'<path d="M{x - wd},{yy - d / 2:.1f} L{x},{yy + d / 2:.1f} L{x + wd},{yy - d / 2:.1f}" fill="none" stroke="{cor}" '
                 f'stroke-width="9" stroke-linecap="round" stroke-linejoin="round" opacity="{a:.2f}"/>')
    return "".join(s)

def bateria(x, y, nivel, sc, op, t):
    if op <= 0: return ""
    cor = "#22AA64" if nivel > 0.5 else "#FFC83B" if nivel > 0.25 else "#E8263A"
    blink = 1.0 if nivel > 0.25 else (0.35 + 0.65 * (math.sin(t * 14) > 0))
    w = 150 * nivel
    return (f'<g transform="translate({x},{y}) scale({sc:.3f})" opacity="{op:.3f}">'
            f'<rect x="-90" y="-46" width="180" height="92" rx="18" fill="#0A1C54" stroke="#FFFFFF" stroke-width="7"/>'
            f'<rect x="92" y="-18" width="16" height="36" rx="5" fill="#FFFFFF"/>'
            f'<rect x="-75" y="-31" width="{w:.1f}" height="62" rx="8" fill="{cor}" opacity="{blink:.2f}"/>'
            f'<text x="0" y="86" font-family="Inter" font-weight="700" font-size="34" text-anchor="middle" fill="#FFFFFF">{int(round(nivel * 100))}%</text></g>')

def manometro(x, y, val, sc, op):
    if op <= 0: return ""
    s = [f'<g transform="translate({x},{y}) scale({sc:.3f})" opacity="{op:.3f}"><path d="M-120,0 A120,120 0 0 1 120,0 Z" fill="#0A1C54" stroke="#FFFFFF" stroke-width="6"/>']
    for i, cor in enumerate(("#22AA64", "#FFC83B", "#E8263A")):
        a0, a1 = math.pi * (1 - i / 3), math.pi * (1 - (i + 1) / 3)
        s.append(f'<path d="M{96 * math.cos(a0):.1f},{-96 * math.sin(a0):.1f} A96,96 0 0 1 {96 * math.cos(a1):.1f},{-96 * math.sin(a1):.1f}" fill="none" stroke="{cor}" stroke-width="22"/>')
    a = math.pi * (1 - val)
    s.append(f'<line x1="0" y1="0" x2="{80 * math.cos(a):.1f}" y2="{-80 * math.sin(a):.1f}" stroke="#FFFFFF" stroke-width="9" stroke-linecap="round"/><circle r="12" fill="#FFFFFF"/>')
    s.append(f'<text y="48" font-family="Inter" font-weight="700" font-size="30" text-anchor="middle" fill="#FFFFFF">PRESSÃO</text></g>')
    return "".join(s)

def gotas_suor(t, t0, x, y, n=3):
    s = []
    for i in range(n):
        u = ((t - t0) * 0.9 + i / n) % 1.0
        if t < t0: break
        yy = y + u * 120; a = math.sin(math.pi * u)
        xx = x + 22 * i
        s.append(f'<path d="M{xx},{yy - 16:.1f} Q{xx + 11},{yy:.1f} {xx},{yy + 8:.1f} Q{xx - 11},{yy:.1f} {xx},{yy - 16:.1f} Z" fill="#9FD3FF" stroke="#FFFFFF" stroke-width="2.5" opacity="{a:.2f}"/>')
    return "".join(s)

random.seed(7)
CONF = [(random.uniform(-60, 1140), random.uniform(-900, -40), random.uniform(-90, 90), random.uniform(200, 420),
         random.choice(["#FFC83B", "#E8263A", "#22AA64", "#FFFFFF", "#F07918", "#9B6BFF"]), random.uniform(0, 6), random.uniform(3, 9))
        for _ in range(150)]
def confete(t, t0):
    if t < t0: return ""
    u = t - t0; s = []
    for x, y, vx, vy, cor, ph, sp in CONF:
        yy = y + vy * u + 140 * u * u * 0.5 + 900 * min(u, 0.35)
        xx = x + vx * u + 30 * math.sin(ph + u * sp * 0.6)
        if yy > 1950: continue
        r = 70 * math.sin(ph + u * sp)
        s.append(f'<rect x="{xx:.1f}" y="{yy:.1f}" width="16" height="{9 + 5 * abs(math.sin(ph + u * sp)):.1f}" fill="{cor}" transform="rotate({r:.1f},{xx:.1f},{yy:.1f})"/>')
    return "".join(s)

# ---- anatomia (raio-x) ----
VARIZ = ["M-30,18 Q-42,40 -28,58 Q-14,76 -34,96 Q-48,116 -30,140",
         "M-28,58 Q-6,66 -8,88 Q-10,110 4,126",
         "M-34,96 Q-52,100 -50,118",
         "M-8,30 Q4,46 -6,60"]
def varizes_svg(tia, prog, pulso=0.0):
    if prog <= 0: return ""
    cid = f"cv{random.randint(0, 1 << 30)}"
    d = tn._forma(160, *tn.CANELA)
    s = [f'<g transform="{tia.canela_frame()}"><clipPath id="{cid}"><path d="{d}"/></clipPath><g clip-path="url(#{cid})">']
    for i, v in enumerate(VARIZ):
        L = 170; p = clamp(prog * 1.4 - i * 0.12)
        wd = 7 + 2.5 * pulso
        s.append(f'<path d="{v}" fill="none" stroke="#3E1F6E" stroke-width="{wd + 5:.1f}" stroke-dasharray="{L} {L}" stroke-dashoffset="{L * (1 - p):.1f}" stroke-linecap="round"/>'
                 f'<path d="{v}" fill="none" stroke="#8D5BD6" stroke-width="{wd:.1f}" stroke-dasharray="{L} {L}" stroke-dashoffset="{L * (1 - p):.1f}" stroke-linecap="round"/>')
    s.append("</g></g>")
    return "".join(s)

def musculo_svg(tia, op, aperto=0.0, cinza=0.0):
    if op <= 0: return ""
    sq = 1 + 0.22 * aperto
    cor = "#E8263A" if cinza < 0.5 else "#8A6F78"
    cor = _mix("#E8263A", "#7B6670", cinza)
    lines = "".join(f'<path d="M{-40 + 9 * i},{20 + 4 * abs(i - 3)} Q{-30 + 7 * i},{62} {-28 + 6 * i},{108 - 4 * abs(i - 3)}" fill="none" stroke="#A8121F" stroke-width="3" opacity="0.8"/>' for i in range(7))
    tr = tn.CANELA[1]
    bk = [(-(tr(y / 160) - 7), y) for y in range(14, 124, 8)]
    d = "M-6,12 " + " ".join(f"L{x:.1f},{y}" for x, y in bk) + " Q-8,120 -6,110 Q-2,60 -6,12 Z"
    lines = "".join(f'<path d="M{-8 - 7 * i},{24 + 3 * i} Q{-14 - 8 * i},{64} {-8 - 6 * i},{104 - 3 * i}" fill="none" stroke="#A8121F" stroke-width="3" opacity="0.8"/>' for i in range(5))
    return (f'<g transform="{tia.canela_frame()}" opacity="{op:.2f}"><g transform="translate(-6,62) scale({sq:.3f},{1 - 0.1 * aperto:.3f}) translate(6,-62)">'
            f'<path d="{d}" fill="{cor}" stroke="#FFFFFF" stroke-width="5" stroke-linejoin="round"/>{lines}</g></g>')

def _mix(a, b, x):
    a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(lerp(p, q, clamp(x))):02X}" for p, q in zip(a, b))

def raiox_svg(tia, t, vel=1.0, fluxo=1.0, acumulo=0.0, coracao=0.0):
    """Esqueleto branco + veia vermelha com sangue subindo, em coordenadas locais da Tia."""
    p = tia.p
    k1 = tia.knee; a1 = tia.ankle; hip = (205, 505)
    s = [f'<g transform="{tia.tf}">']
    # coluna e ossos da perna da frente
    for i in range(11):
        yy = 480 - i * 17
        s.append(f'<rect x="{186 + i * 0.8:.1f}" y="{yy:.1f}" width="18" height="12" rx="4" fill="#FFFFFF" opacity="0.92"/>')
    s.append(f'<line x1="{hip[0]}" y1="{hip[1]}" x2="{k1[0]:.1f}" y2="{k1[1]:.1f}" stroke="#FFFFFF" stroke-width="15" opacity="0.92"/>')
    s.append(f'<line x1="{k1[0]:.1f}" y1="{k1[1]:.1f}" x2="{a1[0]:.1f}" y2="{a1[1]:.1f}" stroke="#FFFFFF" stroke-width="12" opacity="0.92"/>')
    s.append(f'<circle cx="{k1[0]:.1f}" cy="{k1[1]:.1f}" r="11" fill="#FFFFFF"/>')
    # veia: tornozelo -> joelho -> quadril -> coração
    pts = [(a1[0] - 14, a1[1] - 6), (lerp(a1[0], k1[0], .5) - 22, lerp(a1[1], k1[1], .5)), (k1[0] - 14, k1[1]),
           (lerp(k1[0], hip[0], .5) - 18, lerp(k1[1], hip[1], .5)), (hip[0] - 8, hip[1] - 20), (212, 430), (218, 368)]
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    largura = 13 + 10 * acumulo
    s.append(f'<path d="{d}" fill="none" stroke="#5A0610" stroke-width="{largura + 6:.1f}" stroke-linejoin="round"/>')
    s.append(f'<path d="{d}" fill="none" stroke="#E8263A" stroke-width="{largura:.1f}" stroke-linejoin="round"/>')
    if acumulo > 0:  # sangue empoçado embaixo
        s.append(f'<ellipse cx="{pts[1][0]:.1f}" cy="{pts[1][1] + 10:.1f}" rx="{14 + 16 * acumulo:.1f}" ry="{26 + 30 * acumulo:.1f}" fill="#C0101E" stroke="#5A0610" stroke-width="4" opacity="{0.9 * acumulo:.2f}"/>')
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; tot = sum(seg)
    def at(u):
        u *= tot
        for i, L in enumerate(seg):
            if u <= L: x = u / L; return lerp(pts[i][0], pts[i + 1][0], x), lerp(pts[i][1], pts[i + 1][1], x)
            u -= L
        return pts[-1]
    n = 14
    for i in range(n):
        u = (i / n + fluxo) % 1.0
        if acumulo > 0: u = u ** (1 + 2.5 * acumulo)
        x, y = at(u)
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{5.5 + 2 * acumulo:.1f}" fill="#FFD0D4"/>')
    if coracao > 0:
        bt = 1 + 0.18 * max(0, math.sin(t * 2 * math.pi * 1.3)) ** 8
        sc = coracao * bt
        s.append(f'<g transform="translate(218,362) scale({sc * 1.2:.3f})"><path d="M0,14 C-30,-6 -22,-30 -10,-30 C-4,-30 0,-24 0,-20 C0,-24 4,-30 10,-30 C22,-30 30,-6 0,14 Z" '
                 f'fill="#FF2D46" stroke="#FFFFFF" stroke-width="4"/><circle cx="-9" cy="-19" r="4" fill="#FFFFFF" opacity="0.8"/></g>')
    s.append("</g>")
    return "".join(s)

# ============================ 7. CENAS ============================
T = {k: wt(k) for k in ["dia", "dobrar", "varizes", "garçons", "cabeleireiros", "enfermeiros", "cozinheiros", "horas",
                        "explicação", "surpreender", "sangue", "coração", "contra", "quem", "panturrilha", "cada", "bomba",
                        "empurrando", "mas", "parado", "essa", "menos", "acumular", "pressão", "problema", "ficar",
                        "imóvel", "caminhe", "movimente", "fique", "ponta", "você", "nastácia", "siga"]}
T["varizes2"] = wt("varizes", 2); T["sangue2"] = wt("sangue", 2); T["bomba2"] = wt("bomba", 2); T["você2"] = wt("você", 3)
CUTS = [0, 5.60, 11.25, 14.05, 19.15, 22.25, 27.15, 32.30, 39.35, 44.35, 49.05, T_END]

def cena(f):
    t = f / FPS; ab = BOCA[f]
    expr_l = "satisfeita" if piscar(t) else "feliz"
    back_, front, ui, tia_layer, tint = "", "", "", "", None
    keys = [(0, 540, 960, 1, "io")]; shake = 0.0
    sc_i = max(i for i, c in enumerate(CUTS) if t >= c)
    def w2s(p):
        cx, cy, z = cam(t, keys); return 540 + z * (p[0] - cx), 960 + z * (p[1] - cy)

    if sc_i == 0:  # GANCHO: perna com varizes -> zoom out -> x2 risco
        tia = Tia("lado", pose_parada(t, 1.0), ab=ab, expr=expr_l)
        cw = tia.calf_world()
        keys = [(0, cw[0] + 10, cw[1] + 30, 2.7, "io"), (T["dia"] - 0.05, cw[0], cw[1] + 10, 2.55, "io"), (T["dia"] + 0.45, 540, 980, 1.0, "back")]
        pulse = max(0, math.sin(t * 7)) if t > T["varizes"] else 0.0
        tia_layer = tia.svg(varizes_svg(tia, 1.0, pulse))
        front += gotas_suor(t, 2.0, *tia.w(285, 150))
        ui += titulo(t, "Em pé o dia todo?", T["dia"] + 0.3)
        ui += selo(800, 1050, "×2 RISCO", t, T["dobrar"])
        if t >= T["dobrar"]: shake = 14 * math.exp(-(t - T["dobrar"]) * 9)
        if t >= T["varizes"]:
            ui += callout(t, T["varizes"], *w2s(cw), 250, 1120, "Varizes", "#E8263A")

    elif sc_i == 1:  # PROFISSÕES em fila
        xs = [150, 372, 594, 816]
        props = ["bandeja", "tesoura", "prancheta", "panela"]
        quem = ["garcom", "cabeleireira", "enfermeiro", "cozinheiro"]
        ts = [T["garçons"], T["cabeleireiros"], T["enfermeiros"], T["cozinheiros"]]
        nomes = ["GARÇOM", "CABELEIREIRA", "ENFERMEIRO", "COZINHEIRO"]
        cores = ["#9B6BFF", "#E8268A", "#22AA64", "#F07918"]
        cansaco = clamp((t - T["horas"]) / 0.8)
        for i in range(4):
            sc, op = pop(t, ts[i] - 0.05, 0.32)
            if op <= 0: continue
            pz = pose_parada(t + i * 0.7, cansaco)
            pz["ombro_f"] = 26; pz["cotovelo_f"] = 68
            tia = Tia("lado", pz, X=xs[i], Y=1290 + 40 * (1 - sc), sc=0.74 * sc, expr="satisfeita" if piscar(t + i * 0.9) else "feliz", quem=quem[i])
            shx, shy = _pt(200, 505, 180 - pz["tronco"], 200)
            ex = _pt(*_pt(shx + 4, shy + 8, 26, 118), 94, 108)
            tia_layer += tia.svg(prop_svg(props[i], ex))
            hx, hy = tia.w(230, 120)
            ui += pill(xs[i] + 10, 560 + (i % 2) * 62, nomes[i], cores[i], size=25, sc=sc, op=op, padx=14)
            if cansaco > 0: front += gotas_suor(t, T["horas"] + i * 0.2, hx + 30, hy, 2)
        ui += titulo(t, "Quem trabalha em pé", 5.62)
        sc, op = pop(t, T["horas"], 0.3)
        ui += relogio(540, 380, 100, (t - T["horas"]) * 1400 if t > T["horas"] else 0, sc, op)
        if t > T["horas"] + 0.3: ui += pill(760, 290, "+8 HORAS", "#E8263A", size=36, sc=pop(t, T["horas"] + 0.3)[0])

    elif sc_i == 2:  # "E a explicação pode te surpreender" — frente, close dramático
        tia = Tia("frente", gestos(t, [T["explicação"], T["surpreender"]]), ab=ab, expr="satisfeita" if piscar(t) else "feliz",
                  sway=1.2 * math.sin(t * 2.1), squash=0.01 * respira(t))
        keys = [(CUTS[2], 540, 900, 1.3, "io"), (T["surpreender"], 540, 860, 1.45, "io"), (T["surpreender"] + 0.25, 540, 760, 2.0, "back")]
        tia_layer = tia.svg()
        front += interrog(t, T["explicação"], 330, 560, "#9B6BFF", -12) + interrog(t, T["explicação"] + 0.25, 760, 520, "#F07918", 10)
        front += interrog(t, T["surpreender"] - 0.1, 790, 700, "#22AA64", 14)

    elif sc_i == 3:  # RAIO-X: sangue sobe até o coração contra a gravidade
        tia = Tia("lado", pose_parada(t), ab=ab, expr=expr_l)
        tia_layer = tia.svg(); tint = "xray"
        lento = 1.0 if t < T["contra"] else 0.55
        fl = (t - CUTS[3]) * 0.22 * lento - (0.03 * math.sin(t * 6) if t > T["contra"] else 0)
        front += raiox_svg(tia, t, fluxo=fl, coracao=pop(t, T["coração"] - 0.05, 0.35)[0])
        keys = [(CUTS[3], 540, 980, 1.0, "io"), (CUTS[4], 540, 1000, 1.08, "io")]
        ui += titulo(t, "Fluxo de sangue", CUTS[3] + 0.05)
        op = clamp((t - T["contra"]) / 0.25)
        ui += chevrons(190, 420, 1280, t, True, "#FFC83B", op) + chevrons(890, 420, 1280, t + 0.3, True, "#FFC83B", op)
        if t >= T["coração"]: ui += callout(t, T["coração"], *w2s(tia.w(220, 360)), 830, 560, "Coração", "#E8263A")
        if t >= T["contra"]: ui += pill(540, 1240, "GRAVIDADE", "#F07918", size=40, sc=pop(t, T["contra"] + 0.3)[0])

    elif sc_i == 4:  # zoom na panturrilha
        tia = Tia("lado", pose_parada(t), ab=ab, expr=expr_l)
        cw = tia.calf_world()
        keys = [(CUTS[4], 540, 1000, 1.08, "io"), (CUTS[4] + 0.35, cw[0], cw[1] - 60, 2.3, "back")]
        tia_layer = tia.svg(); tint = "xray"
        mus = clamp((t - T["panturrilha"] + 0.1) / 0.3)
        front += raiox_svg(tia, t, fluxo=(t - CUTS[3]) * 0.12)
        if mus > 0: front += f'<g transform="{tia.tf}">{musculo_svg(tia, mus)}</g>'
        ui += interrog(t, T["quem"], 820, 560, "#9B6BFF", 8)
        if t >= T["panturrilha"]:
            ui += pill(540, 1180, "PANTURRILHA", "#22AA64", size=46, sc=pop(t, T["panturrilha"])[0])
        ui += titulo(t, "O coração da perna", T["panturrilha"] + 0.2)

    elif sc_i == 5:  # andar: bomba empurra o sangue
        tt = t - CUTS[5]
        tia = Tia("lado", pose_andar(tt), ab=ab, expr=expr_l)
        ph = 2 * math.pi * tt / (2 * BEAT)
        aperto = max(0, math.sin(ph)) ** 2   # contrai quando a perna da frente apoia e empurra
        keys = [(CUTS[5], 540, 1330, 1.45, "io"), (CUTS[6], 540, 1300, 1.5, "io")]
        tia_layer = tia.svg(); tint = "xray"
        front += raiox_svg(tia, t, fluxo=tt * 0.42 + 0.05 * aperto)
        front += f'<g transform="{tia.tf}">{musculo_svg(tia, 1, aperto)}</g>'
        cw = tia.calf_world()
        ui += chevrons(840, 560, 1250, tt * 1.6, False, "#FFFFFF", 0.4 + 0.6 * aperto, 6)
        ui += titulo(t, "Bomba da panturrilha", CUTS[5] + 0.05)
        if t >= T["bomba"]: ui += pill(250, 520, "BOMBA", "#FFC83B", "#0A1C54", 54, "#FFFFFF", 6, pop(t, T["bomba"])[0], rot=-6)
        if t >= T["empurrando"]: ui += pill(800, 360, "SANGUE PRA CIMA", "#22AA64", size=34, sc=pop(t, T["empurrando"])[0])

    elif sc_i == 6:  # "Mas..." para — bomba fraca (bateria)
        tt = t - CUTS[6]
        trava = ease_out(tt / 0.35)
        pa = pose_andar(CUTS[6] - CUTS[5])
        pp = pose_parada(t)
        pz = {k: lerp(pa[k], pp[k], back(tt / 0.45, 2.4)) for k in pp}
        tia = Tia("lado", pz, ab=ab, expr=expr_l)
        keys = [(CUTS[6], 540, 1300, 1.5, "io"), (CUTS[6] + 0.3, 540, 1180, 1.15, "back")]
        tia_layer = tia.svg(); tint = "xray"
        cinza = clamp((t - T["essa"]) / 0.8)
        vel = lerp(0.42, 0.08, clamp((t - T["parado"]) / 1.2))
        front += raiox_svg(tia, t, fluxo=CUTS[6] * 0.42 + (t - CUTS[6]) * vel)
        front += f'<g transform="{tia.tf}">{musculo_svg(tia, 1, 0, cinza)}</g>'
        if t < CUTS[6] + 0.5: shake = 10 * math.exp(-tt * 8)
        sc, op = pop(t, T["parado"], 0.3)
        ui += relogio(830, 420, 80, (t - T["parado"]) * 1600 if t > T["parado"] else 0, sc, op)
        nivel = lerp(0.95, 0.08, ease_io((t - T["essa"]) / 1.3))
        sc, op = pop(t, T["essa"] - 0.1, 0.3)
        ui += bateria(260, 520, nivel, sc, op, t)
        if t >= T["menos"]: ui += pill(260, 380, "BOMBA FRACA", "#E8263A", size=34, sc=pop(t, T["menos"])[0])
        ui += titulo(t, "Ficar parado", T["mas"] + 0.1)

    elif sc_i == 7:  # acúmulo -> pressão -> varizes
        tia = Tia("lado", pose_parada(t), ab=ab, expr=expr_l)
        cw = tia.calf_world()
        keys = [(CUTS[7], cw[0], cw[1] - 120, 1.9, "io"), (T["varizes2"] - 0.2, cw[0], cw[1] - 100, 2.2, "io"),
                (T["varizes2"] + 0.1, cw[0], cw[1] - 90, 2.6, "back")]
        ac = ease_io((t - T["acumular"]) / 1.6)
        if t < T["varizes2"]:
            tia_layer = tia.svg(); tint = "xray"
            front += raiox_svg(tia, t, fluxo=(t - CUTS[7]) * 0.05, acumulo=ac)
        else:
            u = (t - T["varizes2"]) / 0.7
            tia_layer = tia.svg(varizes_svg(tia, ease_out(u), max(0, math.sin(t * 7))))
            shake = 12 * math.exp(-(t - T["varizes2"]) * 8)
            ui += callout(t, T["varizes2"], *w2s(cw), 270, 1180, "Varizes", "#E8263A")
        if T["acumular"] <= t < T["varizes2"]: ui += pill(280, 560, "SANGUE PARADO", "#E8263A", size=34, sc=pop(t, T["acumular"])[0])
        val = lerp(0.12, 0.92, ease_io((t - T["pressão"]) / 1.0)) + 0.03 * math.sin(t * 30) * (t > T["pressão"] + 1)
        sc, op = pop(t, T["pressão"] - 0.15, 0.3)
        ui += manometro(800, 560, val, sc, op)
        ui += titulo(t, "Sangue acumulado", CUTS[7] + 0.05)

    elif sc_i == 8:  # o problema é ficar IMÓVEL (vira estátua)
        tia = Tia("frente", gestos(t, [T["problema"], T["ficar"]]) if t < T["imóvel"] else dict(tn.POSE_FRENTE),
                  ab=ab, expr="satisfeita" if piscar(t) else "feliz",
                  sway=(1.0 * math.sin(t * 2.0) if t < T["imóvel"] else 0), squash=0.01 * respira(t) if t < T["imóvel"] else 0)
        keys = [(CUTS[8], 540, 1000, 1.15, "io"), (T["imóvel"], 540, 960, 1.2, "io"), (T["imóvel"] + 0.15, 540, 980, 1.32, "back")]
        tia_layer = tia.svg()
        if t >= T["imóvel"]:
            tint = "pedra"; shake = 16 * math.exp(-(t - T["imóvel"]) * 7)
            front += f'<g transform="{tia.tf}" opacity="{clamp((t - T["imóvel"]) / 0.15):.2f}">' + \
                     '<path d="M150,250 L172,290 L158,320 L184,370 M250,560 L232,600 L252,640 M120,330 L96,372" fill="none" stroke="#3A3A44" stroke-width="5" stroke-linejoin="round"/></g>'
            ui += pill(540, 300, "IMÓVEL", "#E8263A", size=64, sc=pop(t, T["imóvel"])[0], rot=-4)
            ui += check(800, 290, *pop(t, T["imóvel"] + 0.12), ok=False)
        if t >= T["ficar"]:
            sc, op = pop(t, T["ficar"], 0.3, T["imóvel"] - 0.1)
            ui += pill(540, 300, "EM PÉ", "#2A69DF", size=52, sc=sc, op=op)
        ui += titulo(t, "O vilão de verdade", CUTS[8] + 0.05)

    elif sc_i == 9:  # o que fazer: caminhar, mexer as pernas, ponta dos pés
        tt = t - CUTS[9]
        heel = 0.0
        if t < T["movimente"]:
            pz = pose_andar(tt)
        elif t < T["fique"]:
            pz = pose_andar(tt, 0.6, 0.6)
        else:
            u = (t - T["fique"]) / 0.62
            heel = 28 * (0.5 - 0.5 * math.cos(2 * math.pi * u))
            pz = dict(STAND, ombro_f=6 + heel * 0.3, ombro_t=-6 - heel * 0.2, tronco=4 + 0.05 * heel)
            # transição suave da marcha para o apoio
            if t < T["fique"] + 0.15:
                pa = pose_andar(tt, 0.6, 0.6); k = ease_io((t - T["fique"]) / 0.15)
                pz = {k2: lerp(pa[k2], pz[k2], k) for k2 in pz}
        tia = Tia("lado", pz, Y=1640, sc=1.4, ab=ab, expr=expr_l, heel=heel)
        keys = [(CUTS[9], 450, 1150, 1.1, "io"), (CUTS[10], 450, 1170, 1.15, "io")]
        tia_layer = tia.svg()
        ui += titulo(t, "O que fazer", CUTS[9] + 0.05)
        for i, (tk, txt) in enumerate([(T["caminhe"], "CAMINHE"), (T["movimente"], "MEXA AS PERNAS"), (T["ponta"], "PONTA DOS PÉS")]):
            sc, op = pop(t, tk, 0.3)
            if op <= 0: continue
            y = 330 + i * 120
            ui += check(150, y, sc, op) + pill(220 + tw(txt, 38) / 2 + 22, y, txt, "#22AA64", size=38, sc=sc, op=op)
        if t >= T["fique"] + 0.31:
            reps = int((t - T["fique"]) / 0.62 + 0.5)
            ui += (f'<g transform="translate(900,1180) scale({lerp(1.25, 1, clamp(((t - T["fique"]) / 0.62 + 0.5) % 1 / 0.25)):.3f})">'
                   f'<text y="0" font-family="Inter" font-weight="700" font-size="130" text-anchor="middle" fill="#FFC83B" stroke="#0A1C54" stroke-width="10" paint-order="stroke">{reps}</text>'
                   f'<text y="48" font-family="Inter" font-weight="700" font-size="30" text-anchor="middle" fill="#FFFFFF">REPS</text></g>')

    else:  # CTA
        tt = t - CUTS[10]
        bic = back(tt / 0.45, 2.2)
        flex = 12 * math.sin(2 * math.pi * t / (2 * BEAT)) * (t > T["nastácia"])
        pz = dict(ombro_e=lerp(8, 90, bic), cotovelo_e=lerp(0, 92, bic) + flex, ombro_d=lerp(8, 90, bic), cotovelo_d=lerp(0, 92, bic) - flex)
        tia = Tia("frente", pz, ab=ab, expr="satisfeita" if piscar(t) else "feliz", sway=1.0 * math.sin(t * 2.2), squash=0.012 * respira(t))
        keys = [(CUTS[10], 540, 1020, 1.15, "io"), (CUTS[10] + 0.4, 540, 1000, 1.0, "back")]
        tia_layer = tia.svg()
        sc, op = pop(t, CUTS[10] + 0.1, 0.3)
        ui += pill(540, 196, "SIGA A TIA NASTÁCIA", "#FFC83B", "#0A1C54", 46, "#FFFFFF", 6, sc, op, 30)
        ui += confete(t, T["nastácia"])

    return dict(keys=keys, shake=shake, tia=tia_layer, tint=tint, front=front, ui=ui, t=t)

def prop_svg(kind, hand):
    x, y = hand
    if kind == "bandeja":
        return (f'<g transform="translate({x:.1f},{y - 26:.1f})"><rect x="-16" y="-58" width="20" height="52" rx="4" fill="#BFE6FF" stroke="#0A1C54" stroke-width="4"/>'
                f'<rect x="12" y="-46" width="20" height="40" rx="4" fill="#FFC83B" stroke="#0A1C54" stroke-width="4"/>'
                f'<ellipse cx="0" cy="0" rx="62" ry="11" fill="#D9DDE6" stroke="#0A1C54" stroke-width="5"/></g>')
    if kind == "tesoura":
        return (f'<g transform="translate({x + 22:.1f},{y:.1f}) rotate(-20)"><circle cx="-14" cy="10" r="11" fill="none" stroke="#E8268A" stroke-width="7"/>'
                f'<circle cx="10" cy="12" r="11" fill="none" stroke="#E8268A" stroke-width="7"/>'
                f'<path d="M-8,0 L40,-46 M4,0 L46,-38" stroke="#E6EAF2" stroke-width="8" stroke-linecap="round"/></g>')
    if kind == "prancheta":
        return (f'<g transform="translate({x + 34:.1f},{y - 30:.1f}) rotate(8)"><rect x="-30" y="-42" width="62" height="84" rx="6" fill="#B07A3A" stroke="#5A3A12" stroke-width="4"/>'
                f'<rect x="-22" y="-32" width="46" height="66" fill="#FFFFFF"/><path d="M1,-22 L1,2 M-11,-10 L13,-10" stroke="#E8263A" stroke-width="8"/></g>')
    return (f'<g transform="translate({x + 8:.1f},{y:.1f})"><path d="M0,0 L58,-8" stroke="#2B2B33" stroke-width="12" stroke-linecap="round"/>'
            f'<ellipse cx="96" cy="-12" rx="46" ry="13" fill="#2B2B33" stroke="#0A0A10" stroke-width="4"/><ellipse cx="96" cy="-16" rx="34" ry="6" fill="#FFC83B"/></g>')

# ============================ 8. COMPOSIÇÃO DO QUADRO ============================
FUNDO = ('<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A69DF"/><stop offset="1" stop-color="#1847A7"/></linearGradient></defs>'
         '<rect width="1080" height="1920" fill="url(#g)"/>')
def svgdoc(inner, bg=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{bg}{inner}</svg>'
def rgba(svg):
    return np.asarray(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert("RGBA"), np.float32) / 255
def over(dst, src):
    a = src[..., 3:4]
    dst[..., :3] = src[..., :3] * a + dst[..., :3] * (1 - a)
    return dst

def quadro(f):
    c = cena(f); t = c["t"]
    cx, cy, z = cam(t, c["keys"])
    sx = c["shake"] * math.sin(t * 91); sy = c["shake"] * math.cos(t * 77)
    camtf = f'translate({540 + sx:.1f},{960 + sy:.1f}) scale({z:.4f}) translate({-cx:.1f},{-cy:.1f})'
    piso = (f'<g transform="{camtf}"><rect x="-3000" y="883" width="7000" height="4000" fill="#1A4AB0" opacity="0.55"/>'
            f'<rect x="-3000" y="881" width="7000" height="4" fill="#346ACE"/></g>')
    if c["tint"] is None:
        img = rgba(svgdoc(piso + f'<g transform="{camtf}">{c["tia"]}</g>', FUNDO))
    else:
        img = rgba(svgdoc(piso, FUNDO))
        tl = rgba(svgdoc(f'<g transform="{camtf}">{c["tia"]}</g>'))
        L = (0.3 * tl[..., 0] + 0.59 * tl[..., 1] + 0.11 * tl[..., 2])[..., None]
        if c["tint"] == "xray":
            dark, light = np.array([0.10, 0.30, 0.75]), np.array([0.62, 0.82, 1.0])
            tl[..., :3] = dark + (light - dark) * np.clip(L * 1.6, 0, 1)
            tl[..., 3] *= 0.62
        else:
            g = np.clip(L * 0.85 + 0.22, 0, 1)
            tl[..., :3] = np.concatenate([g * 0.95, g * 0.96, g * 1.02], -1).clip(0, 1)
        img = over(img, tl)
    top = f'<g transform="{camtf}">{c["front"]}</g>' + c["ui"] + legenda(t)
    img = over(img, rgba(svgdoc(top)))
    return (img[..., :3] * 255 + 0.5).astype(np.uint8).tobytes()

# ============================ 9. ÁUDIO: MÚSICA + EFEITOS ============================
def lp(x, fc, o=2): b, a = butter(o, fc / (SR / 2)); return lfilter(b, a, x)
def hp(x, fc, o=2): b, a = butter(o, fc / (SR / 2), "high"); return lfilter(b, a, x)
def bp(x, f1, f2): b, a = butter(2, [f1 / (SR / 2), f2 / (SR / 2)], "band"); return lfilter(b, a, x)
def tvec(d): return np.arange(int(d * SR)) / SR
def env(d, a=0.005, r=None):
    t = tvec(d); r = r or d
    return np.minimum(1, t / a) * np.exp(-t / (r / 5))
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
rng = np.random.default_rng(3)

def musica(dur):
    """Pop leve ~103 BPM em ré menor (Dm–B♭–F–C), mesmo clima da trilha do 3º vídeo: bumbo, palmas, chimbal,
    baixo redondo e marimba sincopada, médios em destaque, sem melodia cantada."""
    n = int(dur * SR) + SR; L = np.zeros(n); R = np.zeros(n)
    bar = 4 * BEAT
    prog = [(38, [62, 65, 69]), (34, [58, 62, 65]), (41, [60, 65, 69]), (36, [60, 64, 67])]
    def add(sig, t0, pan=0.0, g=1.0):
        i = int(t0 * SR); j = min(n, i + len(sig))
        if i >= n: return
        L[i:j] += sig[:j - i] * g * (1 - pan) ; R[i:j] += sig[:j - i] * g * (1 + pan)
    kick = np.sin(2 * np.pi * np.cumsum(45 + 90 * np.exp(-tvec(0.35) / 0.04)) / SR) * env(0.35, 0.002, 0.3)
    clap = bp(rng.standard_normal(int(0.16 * SR)), 900, 3500) * env(0.16, 0.001, 0.12) * 1.6
    hat = hp(rng.standard_normal(int(0.05 * SR)), 7000) * env(0.05, 0.001, 0.04)
    def marimba(m, d=0.45):
        t = tvec(d); f = mtof(m)
        return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.03)) * env(d, 0.002, 0.35)
    def baixo(m, d):
        t = tvec(d); f = mtof(m); s = np.sin(2 * np.pi * f * t) + 0.25 * np.tanh(3 * np.sin(2 * np.pi * f * t))
        return lp(s, 600) * np.minimum(1, t / 0.01) * np.minimum(1, (d - t) / 0.04)
    def pad(ms, d):
        t = tvec(d); s = sum(np.sign(np.sin(2 * np.pi * mtof(m) * t * (1 + dt))) for m in ms for dt in (-0.003, 0.003))
        return lp(s, 1200) * np.minimum(1, t / 0.3) * np.minimum(1, (d - t) / 0.3) * 0.06
    k = 0; tb = 0.0
    while tb < dur:
        root, ch = prog[k % 4]
        for b in range(4):
            tt = tb + b * BEAT
            if b in (0, 2): add(kick, tt, 0, 0.9)
            if b == 2 and k % 2: add(kick, tt + BEAT * 0.5, 0, 0.5)
            if b in (1, 3): add(clap, tt, 0.05, 0.35)
            for h in (0, 0.5): add(hat, tt + h * BEAT, 0.3, 0.18 if h == 0 else 0.28)
        for off, m, d in ((0, root, 0.7), (1.5, root, 0.35), (2, root + 7, 0.6), (3.5, root + 12, 0.3)):
            add(baixo(m, d * BEAT * 1.6), tb + off * BEAT, 0, 0.5)
        patt = [(0, 0), (0.75, 1), (1.5, 2), (2.5, 1), (3, 0), (3.5, 2)]
        for off, idx in patt:
            add(marimba(ch[idx] + (12 if k % 4 == 3 and off == 3.5 else 0)), tb + off * BEAT, -0.35, 0.28)
        add(pad(ch, bar), tb, 0, 1.0)
        tb += bar; k += 1
    st = np.stack([L, R], 1)[:int(dur * SR)]
    fade = np.minimum(1, (dur - np.arange(len(st)) / SR) / 0.5)[:, None]
    return st * np.clip(fade, 0, 1)

def sfx_bank():
    S = {}
    t = tvec(0.9); S["boom"] = np.sin(2 * np.pi * np.cumsum(32 + 70 * np.exp(-t / 0.08)) / SR) * env(0.9, 0.002, 0.8) + lp(rng.standard_normal(len(t)), 300) * env(0.9, 0.001, 0.15)
    def whoosh(d=0.45, up=True):
        n = rng.standard_normal(int(d * SR)); t = tvec(d); out = np.zeros_like(n); y = 0.0
        fc = (300 + 4500 * (t / d if up else 1 - t / d)); a = 1 - np.exp(-2 * np.pi * fc / SR)
        for i in range(len(n)): y += a[i] * (n[i] - y); out[i] = y
        return out * np.sin(np.pi * t / d) ** 2 * 2.2
    S["whoosh"] = whoosh(); S["whoosh_d"] = whoosh(0.6, False)
    t = tvec(0.09); S["pop"] = np.sin(2 * np.pi * np.cumsum(260 + 700 * np.exp(-t / 0.015)) / SR) * env(0.09, 0.001, 0.08)
    t = tvec(1.0); S["ding"] = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((1568, 1), (3136, .4), (4704, .15))) * env(1.0, 0.002, 0.9) * 0.7
    t = tvec(0.28); S["buzz"] = lp(np.sign(np.sin(2 * np.pi * 150 * t)) + 0.5 * np.sign(np.sin(2 * np.pi * 157 * t)), 1800) * np.minimum(1, (0.28 - t) / 0.03) * 0.45
    t = tvec(0.5); S["stamp"] = (np.sin(2 * np.pi * np.cumsum(50 + 120 * np.exp(-t / 0.03)) / SR) * env(0.5, 0.001, 0.35)
                                 + bp(rng.standard_normal(len(t)), 400, 2500) * env(0.5, 0.001, 0.06) * 1.5)
    t = tvec(0.04); S["tick"] = bp(rng.standard_normal(len(t)), 2500, 6000) * env(0.04, 0.0005, 0.03) * 1.5
    S["tock"] = bp(rng.standard_normal(len(t)), 1200, 3000) * env(0.04, 0.0005, 0.03) * 1.5
    t = tvec(0.7)
    th = lambda d: np.sin(2 * np.pi * 52 * tvec(d)) * env(d, 0.004, d)
    hb = np.zeros(len(t)); hb[:len(th(0.18))] += th(0.18); i = int(0.22 * SR); hb[i:i + len(th(0.2))] += 0.8 * th(0.2); S["heart"] = lp(hb, 200) * 2.2
    t = tvec(0.42); f = 300 + 900 * np.abs(np.sin(2 * np.pi * 6 * t)) * np.exp(-t / 0.3)
    S["scratch"] = (bp(rng.standard_normal(len(t)), 600, 4000) * 0.8 + np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3) * env(0.42, 0.002, 0.4)
    def nota(m, d, vib=False):
        t = tvec(d); fr = mtof(m) * (1 + (0.012 * np.sin(2 * np.pi * 6 * t) * np.minimum(1, t / 0.2) if vib else 0))
        s = 2 * ((np.cumsum(fr) / SR) % 1) - 1
        wah = 0.5 + 0.5 * np.sin(np.pi * np.minimum(1, t / d))
        return lp(s * wah, 1400) * np.minimum(1, t / 0.02) * np.minimum(1, (d - t) / 0.05)
    S["sad"] = np.concatenate([nota(58, .32), nota(57, .32), nota(56, .32), nota(55, 1.0, True)]) * 0.5
    t = tvec(1.2); S["riser"] = (bp(rng.standard_normal(len(t)), 800, 6000) * 0.5 + 0.3 * np.sin(2 * np.pi * np.cumsum(200 + 1400 * (t / 1.2) ** 2) / SR)) * (t / 1.2) ** 2
    t = tvec(0.16); S["squish"] = lp(rng.standard_normal(len(t)), 900) * env(0.16, 0.005, 0.12) * 1.4 + 0.4 * np.sin(2 * np.pi * np.cumsum(180 - 100 * t / 0.16) / SR) * env(0.16, 0.003, 0.12)
    t = tvec(0.6); cr = np.zeros(len(t))
    for k in range(7):
        i = int(rng.uniform(0, 0.25) * SR); b = hp(rng.standard_normal(int(0.03 * SR)), 1500) * env(0.03, 0.0005, 0.02); cr[i:i + len(b)] += b
    cr *= 1.4; cr[:len(S["stamp"])] += S["stamp"] * 0.7; S["crack"] = cr
    t = tvec(1.0); sp = np.zeros(len(t))
    for k in range(14):
        i = int(rng.uniform(0, 0.6) * SR); fr = rng.uniform(2500, 6000); b = np.sin(2 * np.pi * fr * tvec(0.12)) * env(0.12, 0.001, 0.1); sp[i:i + len(b)] += b * 0.35
    S["sparkle"] = sp
    S["confete"] = hp(rng.standard_normal(int(0.25 * SR)), 1500) * env(0.25, 0.001, 0.1) * 1.2
    S["confete"] = np.concatenate([S["confete"], np.zeros(SR)]) + np.concatenate([np.zeros(int(0.05 * SR)), sp, np.zeros(int(0.2 * SR))])[:len(S["confete"]) + SR]
    fan = np.zeros(int(1.4 * SR))
    for off, ms, d in ((0, [72], .12), (.13, [72], .12), (.26, [72], .12), (.4, [76, 79, 84], .9)):
        i = int(off * SR); s = sum(nota(m - 12, d) for m in ms); fan[i:i + len(s)] += s
    S["fanfarra"] = fan * 0.7
    t = tvec(0.5); S["gloop"] = sum(np.sin(2 * np.pi * np.cumsum(200 + 500 * ((t - o) % 0.17) / 0.17) / SR) * (((t - o) % 0.17) < 0.08) for o in (0,)) * env(0.5, 0.003, 0.5) * 0.5
    bl = np.zeros(int(0.9 * SR))
    for k in range(6):
        i = int(k * 0.13 * SR); b = np.sin(2 * np.pi * (500 + 160 * k) * tvec(0.07)) * env(0.07, 0.001, 0.06); bl[i:i + len(b)] += b
    S["blips"] = bl * 0.6
    t = tvec(0.5); S["zap"] = np.sin(2 * np.pi * np.cumsum(300 + 2600 * t / 0.5) / SR) * np.sin(2 * np.pi * 40 * t) * env(0.5, 0.01, 0.45) * 0.5
    t = tvec(0.6); S["dundun"] = sum(nota(m, d) for m, d in ((38, 0.6),)) * 1.3
    t = tvec(0.03); S["click"] = hp(rng.standard_normal(len(t)), 3000) * env(0.03, 0.0005, 0.02) * 1.2
    t = tvec(0.5); S["rattle"] = bp(rng.standard_normal(len(t)), 1500, 5000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 22 * t))) * env(0.5, 0.005, 0.45) * 0.8
    return S

def eventos():
    E = [(0.0, "boom", 1.0), (T["dia"] - 0.1, "whoosh", 0.8), (T["dobrar"], "stamp", 1.0), (T["varizes"], "buzz", 0.5),
         (CUTS[1] - 0.05, "whoosh", 0.6)]
    E += [(T[k] - 0.05, "pop", 0.8) for k in ("garçons", "cabeleireiros", "enfermeiros", "cozinheiros")]
    E += [(T["horas"] + i * 0.12, "tick" if i % 2 == 0 else "tock", 0.6) for i in range(12)]
    E += [(CUTS[2] - 0.05, "whoosh", 0.6), (T["explicação"], "pop", 0.7), (T["explicação"] + 0.25, "pop", 0.7),
          (T["surpreender"] + 0.05, "dundun", 0.9), (T["surpreender"] + 0.4, "dundun", 1.0),
          (CUTS[3], "zap", 0.8), (T["coração"], "heart", 1.0), (T["coração"] + 0.75, "heart", 0.8), (T["contra"], "whoosh_d", 0.8),
          (CUTS[4], "whoosh", 0.6), (T["quem"], "pop", 0.6), (T["panturrilha"], "ding", 0.6)]
    k = 0
    while CUTS[5] + k * BEAT < CUTS[6]:
        E.append((CUTS[5] + (k + 0.25) * BEAT, "squish", 0.7)); k += 1
    E += [(T["bomba"], "sparkle", 0.6), (T["empurrando"], "pop", 0.5),
          (T["mas"] - 0.05, "scratch", 0.9)]
    E += [(T["parado"] + i * 0.1, "tick" if i % 2 == 0 else "tock", 0.5) for i in range(14)]
    E += [(T["essa"], "pop", 0.5), (T["menos"] + 0.1, "sad", 0.75),
          (CUTS[7] - 0.05, "whoosh", 0.6), (T["acumular"], "gloop", 0.8), (T["pressão"], "blips", 0.6),
          (T["varizes2"], "buzz", 0.6), (T["varizes2"], "stamp", 0.6),
          (CUTS[8] - 0.05, "whoosh", 0.6), (T["ficar"], "pop", 0.6), (T["imóvel"], "crack", 1.0), (CUTS[9] - 0.25, "rattle", 0.7),
          (T["caminhe"], "ding", 0.55), (T["movimente"], "ding", 0.55), (T["ponta"], "ding", 0.55)]
    k = 0
    while T["fique"] + (k + 0.5) * 0.62 < CUTS[10]:
        E.append((T["fique"] + (k + 0.5) * 0.62, "click", 0.8)); k += 1
    E += [(CUTS[10] - 1.1, "riser", 0.45), (CUTS[10], "pop", 0.6), (T["nastácia"], "confete", 0.9), (T["nastácia"], "fanfarra", 0.55)]
    return E

def audio(path):
    voz = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", VOZ, "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"],
                                       capture_output=True).stdout, np.int16).reshape(-1, 2).astype(np.float64) / 32768
    n = int(T_END * SR); mix = np.zeros((n, 2)); mix[:min(n, len(voz))] += voz[:n]
    # nível da voz medido só nos trechos falados
    seg = np.concatenate([voz[int(a * SR):int(b * SR), 0] for _, a, b in WORDS])
    vr = np.sqrt(np.mean(seg ** 2))
    mus = musica(T_END)
    mr = np.sqrt(np.mean(mus[:, 0] ** 2))
    mix += mus * (vr * 10 ** (-14 / 20) / mr)                        # música 14 dB abaixo da voz, constante
    S = sfx_bank()
    for t0, k, g in eventos():
        s = S[k]; s = s / (np.max(np.abs(s)) + 1e-9) * np.max(np.abs(seg)) * 10 ** (-9 / 20) * g   # efeitos ~9 dB abaixo do pico da voz
        i = int(t0 * SR); j = min(n, i + len(s))
        if i < n: mix[i:j] += s[:j - i, None]
    mix *= np.minimum(1, (T_END - np.arange(n) / SR) / 0.2)[:, None]
    mix /= max(1.0, np.max(np.abs(mix)) / 0.95)
    import wave
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()

# ============================ 10. RENDER + FFMPEG ============================
if __name__ == "__main__":
    from multiprocessing import Pool
    tmpv, tmpa = OUT + ".video.mp4", OUT + ".mix.wav"
    audio(tmpa)
    print("áudio ok", flush=True)
    frames = [int(x) for x in os.environ.get("ONLY", "").split(",") if x] or None
    if frames:
        with Pool(4) as pool:
            for f, raw in zip(frames, pool.map(quadro, frames)):
                Image.frombytes("RGB", (W, H), raw).save(f"{OUT}.f{f}.png")
        sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", tmpv], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for i, raw in enumerate(pool.imap(quadro, range(NF), chunksize=4)):
            ff.stdin.write(raw)
            if i % 150 == 0: print(f"quadro {i}/{NF}", flush=True)
    ff.stdin.close(); ff.wait()
    # loudnorm em 2 passagens: -14 LUFS, pico -1 dBTP
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmpa, "-af", "loudnorm=I=-14:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1:LRA=7:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmpv, "-i", tmpa, "-af", ln + ",aresample=48000", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", OUT], check=True)
    os.remove(tmpv); os.remove(tmpa)
    print("pronto:", OUT)
