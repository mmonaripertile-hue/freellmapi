# -*- coding: utf-8 -*-
"""Homem moreno de terno, no mesmo estilo 2D vetorial inflado da Tia (peças em gota, contorno grosso, sombra em 2 tons, brilhos de vinil).
Mesmo sistema de coordenadas da skill: viewBox -100 0 600 900, quadril em (200, 495), sola em y = 860."""
import math
import tia_nastacia as tn
from tia_nastacia import peca, _pt, _lerp, SW, CHAO

H = dict(pele="#D1631E", pele_s="#A8431F", pele_b="#F0A06A", cont="#6E2A10",  # mesmo tom de pele da Tia
         pele_t="#A9481A", pele_ts="#86361A", pele_tb="#C8703C",
         terno="#22305A", terno_s="#172246", terno_b="#3D5394", cont_t="#0A1230",
         terno_t="#1A2549", terno_ts="#111A38", terno_tb="#2E3F73",
         camisa="#F6F3EA", cont_c="#A9A390", grav="#A11F37", grav_s="#78152A",
         cabelo="#1E130D", barba="#2C1C12", sapato="#4A2A16", sapato_b="#80522F", sola="#1E1209",
         olho="#140C0C", blush="#E8553A", ouro="#F3CD25")
HX, HY = 200, 495


def _pc(cont, *a, **k):
    old = tn.C["contorno"]; tn.C["contorno"] = cont
    try:
        return peca(*a, **k)
    finally:
        tn.C["contorno"] = old


def _mao(x, y, a, atras=False, dir=1):
    cores = (H["pele_t"], H["pele_ts"], H["pele_tb"]) if atras else (H["pele"], H["pele_s"], H["pele_b"])
    old = tn.C["contorno"]; tn.C["contorno"] = H["cont"]
    try:
        m = tn.mao_real(x, y, a, cores, dir)
    finally:
        tn.C["contorno"] = old
    # punho da camisa
    return m + (f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.1f})"><rect x="-19" y="-14" width="38" height="13" rx="5" '
                f'fill="{H["camisa"]}" stroke="{H["cont_c"]}" stroke-width="3"/></g>')


MANGA = (lambda t: _lerp(31, 23, t ** 0.8) + 2 * math.sin(math.pi * t), lambda t: _lerp(31, 24, t ** 0.8) + 2 * math.sin(math.pi * t))
ANTM = (lambda t: _lerp(24, 19, t), lambda t: _lerp(24, 19, t))
CXC = (lambda t: _lerp(46, 33, t), lambda t: _lerp(46, 33, t))
CNC = (lambda t: _lerp(33, 28, t), lambda t: _lerp(33, 29, t))


def braco_terno(x, y, o, c, atras=False, dir=1):
    cores = (H["terno_t"], H["terno_ts"], H["terno_tb"]) if atras else (H["terno"], H["terno_s"], H["terno_b"])
    ex, ey = _pt(x, y, o, 120)
    hx, hy = _pt(ex, ey, o + c, 112)
    s = ""
    for m in ("c", "s", "l"):
        s += _pc(H["cont_t"], ex, ey, o + c, 104, *ANTM, cores, brilhos=((0.4, 0.4),), modo=m)
        if m == "l":
            s += _mao(hx, hy, o + c, atras, dir)
        s += _pc(H["cont_t"], x, y, o, 120, *MANGA, cores, brilhos=((0.1, 0.06), (0.5, 0.45)), modo=m)
    return s


def mao_no_ombro(x, y, a=-28):
    """Antebraço + mão saindo de trás (para o abraço por cima do ombro da Tia)."""
    cores = (H["terno"], H["terno_s"], H["terno_b"])
    bx, by = _pt(x, y, a + 180, 70)
    return (_pc(H["cont_t"], bx, by, a, 66, *ANTM, cores, brilhos=((0.4, 0.4),)) + _mao(x, y, a, False, 1))


# ---------------- cabeça ----------------
def _olhos_frente(x, y, expr):
    s = ""
    for ex in (-21, 21):
        if expr == "satisfeita":
            s += f'<path d="M{x+ex-10},{y+3} Q{x+ex},{y-8} {x+ex+10},{y+3}" fill="none" stroke="{H["olho"]}" stroke-width="5" stroke-linecap="round"/>'
        else:
            s += (f'<ellipse cx="{x+ex}" cy="{y+2}" rx="8.5" ry="11.5" fill="{H["olho"]}"/>'
                  f'<circle cx="{x+ex-3}" cy="{y-3}" r="3.2" fill="#FFFFFF"/><circle cx="{x+ex+3}" cy="{y+7}" r="1.6" fill="#FFFFFF"/>')
    return s


def cabeca_frente(expr="feliz"):
    s = [f'<path d="M-24,30 L-26,92 L26,92 L24,30 Z" fill="{H["pele_s"]}" stroke="{H["cont"]}" stroke-width="{SW}" stroke-linejoin="round"/>']
    for sx in (-56, 56):
        s.append(f'<circle cx="{sx}" cy="8" r="13" fill="{H["pele"]}" stroke="{H["cont"]}" stroke-width="{SW}"/>'
                 f'<circle cx="{sx}" cy="8" r="5" fill="{H["pele_s"]}"/>')
    face = "M-52,-38 L52,-38 L54,20 Q52,60 0,66 Q-52,60 -54,20 Z"
    s.append(f'<path d="{face}" fill="{H["pele"]}" stroke="{H["cont"]}" stroke-width="{SW}" stroke-linejoin="round"/>')
    s.append(f'<ellipse cx="-6" cy="-18" rx="26" ry="9" fill="{H["pele_b"]}" opacity=".35"/>')
    # barba bem aparada + bigode
    s.append(f'<path d="M-53,8 Q-52,62 0,68 Q52,62 53,8 Q46,40 24,44 Q8,38 0,40 Q-8,38 -24,44 Q-46,40 -53,8 Z" fill="{H["barba"]}"/>')
    s.append(f'<path d="M-18,32 Q0,24 18,32 Q10,36 0,34 Q-10,36 -18,32 Z" fill="{H["barba"]}"/>')
    # cabelo: topete curto
    s.append(f'<path d="M-58,-4 Q-66,-62 -10,-72 Q30,-82 56,-52 Q64,-30 58,-4 Q52,-28 40,-36 Q10,-30 -20,-40 Q-44,-34 -50,-20 Z" '
             f'fill="{H["cabelo"]}" stroke="#0E0805" stroke-width="3" stroke-linejoin="round"/>')
    s.append('<path d="M-30,-58 Q0,-72 30,-62" fill="none" stroke="#4A3526" stroke-width="4" stroke-linecap="round"/>')
    # sobrancelhas grossas, olhos, nariz, blush
    s.append(f'<path d="M-38,-18 Q-24,-26 -8,-20 M38,-18 Q24,-26 8,-20" fill="none" stroke="{H["cabelo"]}" stroke-width="6.5" stroke-linecap="round"/>')
    s.append(_olhos_frente(0, 0, expr))
    s.append(f'<ellipse cx="-34" cy="22" rx="11" ry="7" fill="{H["blush"]}" opacity=".55"/><ellipse cx="34" cy="22" rx="11" ry="7" fill="{H["blush"]}" opacity=".55"/>')
    s.append(f'<path d="M-8,18 Q-10,27 -2,27 L2,27 Q10,27 8,18" fill="none" stroke="{H["cont"]}" stroke-width="3" stroke-linecap="round"/>')
    s.append(f'<path d="M-11,44 Q0,51 11,44" fill="none" stroke="#7A3A22" stroke-width="4" stroke-linecap="round"/>')
    return "".join(s)


def cabeca_lado(expr="feliz"):
    s = [f'<path d="M-6,30 L-8,92 L30,92 L28,30 Z" fill="{H["pele_s"]}" stroke="{H["cont"]}" stroke-width="{SW}" stroke-linejoin="round"/>']
    face = ("M-48,6 Q-52,-52 0,-54 Q44,-52 48,-16 Q50,-6 58,2 Q63,12 52,16 Q53,26 50,34 Q46,54 22,56 Q-4,58 -22,44 Z")
    s.append(f'<path d="{face}" fill="{H["pele"]}" stroke="{H["cont"]}" stroke-width="{SW}" stroke-linejoin="round"/>')
    s.append(f'<path d="M-12,20 Q-6,52 22,58 Q46,56 51,34 Q42,44 26,40 Q10,38 -12,20 Z" fill="{H["barba"]}"/>')
    s.append(f'<path d="M36,26 Q46,22 54,26 Q46,30 36,28 Z" fill="{H["barba"]}"/>')
    s.append(f'<path d="M-50,8 Q-60,-50 -6,-62 Q40,-70 54,-34 Q40,-42 20,-40 Q-4,-34 -14,-18 Q-26,-6 -30,18 Q-40,18 -50,8 Z" '
             f'fill="{H["cabelo"]}" stroke="#0E0805" stroke-width="3" stroke-linejoin="round"/>')
    s.append(f'<circle cx="-12" cy="8" r="13" fill="{H["pele"]}" stroke="{H["cont"]}" stroke-width="{SW}"/><circle cx="-12" cy="8" r="5" fill="{H["pele_s"]}"/>')
    s.append(f'<path d="M20,-20 Q30,-26 42,-20" fill="none" stroke="{H["cabelo"]}" stroke-width="6" stroke-linecap="round"/>')
    if expr == "satisfeita":
        s.append(f'<path d="M24,-4 Q32,-13 40,-4" fill="none" stroke="{H["olho"]}" stroke-width="5" stroke-linecap="round"/>')
    else:
        s.append(f'<ellipse cx="33" cy="-5" rx="6.5" ry="9.5" fill="{H["olho"]}"/><circle cx="35" cy="-9" r="2.8" fill="#FFFFFF"/>')
    s.append(f'<ellipse cx="28" cy="18" rx="10" ry="7" fill="{H["blush"]}" opacity=".5"/>')
    s.append(f'<path d="M38,36 Q45,39 50,35" fill="none" stroke="#7A3A22" stroke-width="4" stroke-linecap="round"/>')
    return "".join(s)


def _cheiro(k):
    if k <= 0.01:
        return ""
    return "".join(f'<path d="M{-66-i*14},{14+i*10} q-8,-6 -4,-14 q4,-8 -4,-14" fill="none" stroke="#FFFFFF" stroke-width="3.5" '
                   f'stroke-linecap="round" opacity="{k*(1-i*0.25):.2f}"/>' for i in range(3))


# ---------------- vistas ----------------
def _sapato_frente():
    return (f'<path d="M-30,-2 Q-32,-30 -14,-34 L14,-34 Q32,-30 30,-2 Z" fill="{H["sapato"]}" stroke="{H["sola"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
            f'<ellipse cx="-8" cy="-22" rx="9" ry="5" fill="{H["sapato_b"]}"/><rect x="-32" y="-6" width="64" height="9" rx="4" fill="{H["sola"]}"/>')


def frente(p=None, expr="feliz", tilt=0.0, cheiro=0.0):
    p = dict(dict(ombro_e=6, cotovelo_e=6, ombro_d=6, cotovelo_d=6), **(p or {}))
    s = []
    cores = (H["terno"], H["terno_s"], H["terno_b"])
    for sg in (-1, 1):
        x = HX + sg * 38
        kx, ky = _pt(x, HY, 0, 178)
        ax, ay = _pt(kx, ky, 0, 160)
        for m in ("c", "s", "l"):
            s.append(_pc(H["cont_t"], kx, ky, 0, 160, *CNC, cores, brilhos=((0.4, 0.4),), modo=m))
            s.append(_pc(H["cont_t"], x, HY, 0, 178, *CXC, cores, brilhos=((0.5, 0.4),), modo=m))
        s.append(f'<g transform="translate({ax:.1f},{CHAO:.1f})">{_sapato_frente()}</g>')
    # paletó
    y = HY
    jac = (f"M{HX-60},{y-224} L{HX-104},{y-208} Q{HX-116},{y-190} {HX-106},{y-150} L{HX-86},{y-60} L{HX-90},{y+40} "
           f"Q{HX},{y+54} {HX+90},{y+40} L{HX+86},{y-60} L{HX+106},{y-150} Q{HX+116},{y-190} {HX+104},{y-208} L{HX+60},{y-224} Z")
    cid = tn._uid("jk")
    s.append(f'<clipPath id="{cid}"><path d="{jac}"/></clipPath><path d="{jac}" fill="{H["terno"]}"/>'
             f'<g clip-path="url(#{cid})"><path d="M{HX-130},{y-230} L{HX-80},{y-230} Q{HX-70},{y-80} {HX-70},{y+60} L{HX-130},{y+60} Z" fill="{H["terno_s"]}"/>'
             f'<ellipse cx="{HX+60}" cy="{y-150}" rx="9" ry="34" fill="{H["terno_b"]}" opacity=".7"/>'
             f'<path d="M{HX},{y+60} L{HX},{y+14} L{HX-10},{y+60}" fill="{H["terno_s"]}"/></g>'
             f'<path d="{jac}" fill="none" stroke="{H["cont_t"]}" stroke-width="{SW}" stroke-linejoin="round"/>')
    # camisa, colarinho, gravata, lapelas, botões, lenço de bolso
    s.append(f'<path d="M{HX-36},{y-224} L{HX},{y-104} L{HX+36},{y-224} Z" fill="{H["camisa"]}" stroke="{H["cont_c"]}" stroke-width="3"/>')
    s.append(f'<path d="M{HX-8},{y-214} L{HX+8},{y-214} L{HX+12},{y-196} L{HX},{y-112} L{HX-12},{y-196} Z" fill="{H["grav"]}" stroke="{H["grav_s"]}" stroke-width="3" stroke-linejoin="round"/>'
             f'<path d="M{HX-9},{y-216} L{HX+9},{y-216} L{HX+6},{y-200} L{HX-6},{y-200} Z" fill="{H["grav_s"]}"/>')
    s.append(f'<path d="M{HX-30},{y-228} L{HX-6},{y-212} L{HX-24},{y-200} Z M{HX+30},{y-228} L{HX+6},{y-212} L{HX+24},{y-200} Z" fill="{H["camisa"]}" stroke="{H["cont_c"]}" stroke-width="3" stroke-linejoin="round"/>')
    for sg in (-1, 1):
        s.append(f'<path d="M{HX+sg*38},{y-224} L{HX+sg*4},{y-104} L{HX+sg*26},{y-150} L{HX+sg*64},{y-176} L{HX+sg*60},{y-222} Z" '
                 f'fill="{H["terno_s"]}" stroke="{H["cont_t"]}" stroke-width="3.5" stroke-linejoin="round"/>')
    s.append(f'<circle cx="{HX+4}" cy="{y-82}" r="5" fill="{H["cont_t"]}"/><circle cx="{HX+4}" cy="{y-46}" r="5" fill="{H["cont_t"]}"/>')
    s.append(f'<path d="M{HX+50},{y-158} L{HX+84},{y-160}" stroke="{H["cont_t"]}" stroke-width="3"/>'
             f'<path d="M{HX+54},{y-158} L{HX+62},{y-174} L{HX+70},{y-162} L{HX+78},{y-172} L{HX+82},{y-159} Z" fill="{H["ouro"]}" stroke="#8A5A08" stroke-width="2.5"/>')
    # braços
    for lado, sg in (("e", -1), ("d", 1)):
        o = p["ombro_" + lado] * sg
        c = max(-130, min(150, p["cotovelo_" + lado])) * sg
        s.append(braco_terno(HX + sg * 100, y - 196, o, c, dir=-sg))
    s.append(f'<g transform="rotate({tilt:.1f} {HX} {y-262})"><g transform="translate({HX},{y-330}) scale(1.3)">{cabeca_frente(expr)}{_cheiro(cheiro)}</g></g>')
    return "".join(s)


def _sapato_lado(x, y, inc, cor=None):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({-inc:.1f})">'
            f'<path d="M-26,18 Q-30,-6 -18,-14 L6,-14 Q28,-8 50,0 Q68,4 68,16 L68,18 Z" fill="{cor or H["sapato"]}" stroke="{H["sola"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
            f'<path d="M4,-10 Q16,-2 22,6" fill="none" stroke="{H["sola"]}" stroke-width="3"/>'
            f'<ellipse cx="44" cy="4" rx="10" ry="4" fill="{H["sapato_b"]}"/>'
            f'<path d="M-28,16 L68,16 Q68,24 60,24 L-24,24 Q-28,24 -28,20 Z" fill="{H["sola"]}"/></g>')


def lado(p, expr="feliz", tilt=0.0):
    """De perfil, virado para a direita (espelhar para a esquerda). p = pose da Tia (pose_caminhada) reaproveitada."""
    p = dict(dict(tronco=0, coxa_f=0, joelho_f=0, coxa_t=0, joelho_t=0, ombro_f=0, cotovelo_f=10, ombro_t=0, cotovelo_t=10), **p)
    def perna(coxa, joelho, pe, atras):
        cores = (H["terno_t"], H["terno_ts"], H["terno_tb"]) if atras else (H["terno"], H["terno_s"], H["terno_b"])
        x, y = HX + (0 if atras else 6), HY + 4
        joelho = min(joelho, 0)
        kx, ky = _pt(x, y, coxa, 178); ax, ay = _pt(kx, ky, coxa + joelho, 160)
        inc = pe if pe is not None else 0
        out = ""
        for m in ("c", "s", "l"):
            out += _pc(H["cont_t"], kx, ky, coxa + joelho, 160, *CNC, cores, brilhos=((0.4, 0.4),), modo=m)
            out += _pc(H["cont_t"], x, y, coxa, 178, *CXC, cores, brilhos=((0.5, 0.4),), modo=m)
        r = math.radians(inc)
        low = max(ay + 24 * math.cos(r) + px * math.sin(r) for px in (-28, 68))
        return out + _sapato_lado(ax, ay, inc, H["sapato"] if not atras else "#3A2010"), low
    pt_, lt = perna(p["coxa_t"], p["joelho_t"], p.get("pe_t"), True)
    pf_, lf = perna(p["coxa_f"], p["joelho_f"], p.get("pe_f"), False)
    dy = CHAO - max(lt, lf)
    tr = p["tronco"]
    sx, sy = _pt(HX, HY, 180 - tr, 200)
    s = [braco_terno(sx - 4, sy + 6, p["ombro_t"], max(0, p["cotovelo_t"]), atras=True), pt_, pf_]
    torso = (f'<path d="M-42,-224 Q-54,-120 -46,40 L54,40 Q50,-60 46,-110 Q62,-150 54,-200 Q42,-226 10,-228 Z" fill="{H["terno"]}" stroke="{H["cont_t"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
             f'<path d="M-38,-216 Q-48,-120 -42,36 L-24,36 Q-30,-120 -22,-216 Z" fill="{H["terno_s"]}"/>'
             f'<path d="M30,-226 L50,-200 L40,-150 L30,-176 Z" fill="{H["terno_s"]}" stroke="{H["cont_t"]}" stroke-width="3"/>'
             f'<path d="M18,-232 L44,-224 L34,-206 Z" fill="{H["camisa"]}" stroke="{H["cont_c"]}" stroke-width="3" stroke-linejoin="round"/>'
             f'<path d="M44,-214 L52,-206 L50,-130 L44,-124 Z" fill="{H["grav"]}" stroke="{H["grav_s"]}" stroke-width="2.5"/>'
             f'<path d="M8,-160 L34,-162 L30,-176 L22,-166 L14,-176 Z" fill="{H["ouro"]}" stroke="#8A5A08" stroke-width="2.5"/>'
             f'<ellipse cx="14" cy="-110" rx="8" ry="30" fill="{H["terno_b"]}" opacity=".7"/>')
    s.append(f'<g transform="translate({HX},{HY}) rotate({tr}) scale(1.25,1)">{torso}</g>')
    nx, ny = _pt(HX, HY, 180 - tr, 330)
    s.append(f'<g transform="rotate({tilt:.1f} {nx:.1f} {ny+68:.1f})"><g transform="translate({nx+6:.1f},{ny:.1f}) scale(1.3)">{cabeca_lado(expr)}</g></g>')
    s.append(braco_terno(sx + 6, sy + 10, p["ombro_f"], max(0, p["cotovelo_f"])))
    return f'<g transform="translate(0,{dy:.2f})">' + "".join(s) + '</g>'


def sombra():
    return f'<ellipse cx="200" cy="{CHAO}" rx="120" ry="12" fill="#000" opacity="0.18"/>'


if __name__ == "__main__":
    import subprocess
    for nome, g in (("h_frente", frente(expr="feliz")), ("h_lado", lado(tn.pose_caminhada(1.0, 1.0))), ("h_abraco", frente(dict(ombro_e=60, cotovelo_e=-60), "satisfeita", -10))):
        open(nome + ".svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-100 0 600 900" width="400" height="600"><rect x="-100" width="600" height="900" fill="#2A69DF"/>{sombra()}<g stroke-linecap="round">{g}</g></svg>')
        subprocess.run(["rsvg-convert", nome + ".svg", "-o", nome + ".png"])
