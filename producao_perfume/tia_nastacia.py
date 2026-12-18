"""Tia Nastácia — boneco 2D vetorial inflado, fiel ao vídeo de referência (SVG).

Uso:
    from tia_nastacia import tia_svg
    svg = tia_svg(vista="lado", pose={...}, expressao="feliz")

vista: "lado" (virada para a direita), "frente" ou "costas".
expressao: "feliz" | "satisfeita" (olho fechado em arco) | "falando" (boca em O).
Virar para a esquerda: envolver em <g transform="scale(-1,1)">.
Tela: viewBox -100 0 600 900. Quadril em (200, 505), sola dos pés em y ≈ 850.

Construção (igual ao vídeo): cada membro é UMA peça afinada (gota/coxinha) com pontas
arredondadas. Peças se sobrepõem nas articulações. NÃO existe bola no cotovelo, no joelho
nem no punho. O ombro é só a ponta de cima, arredondada e mais larga, do braço.
A mão é um oval pequeno (punho fechado), pouco mais largo que o pulso.
"""
import math

C = {
    "pele": "#D1631E", "pele_sombra": "#A8431F", "pele_brilho": "#F0A06A",
    "pele_tras": "#A9481A", "pele_tras_sombra": "#86361A", "pele_tras_brilho": "#C8703C",
    "contorno": "#6E2A10",
    "blush": "#E8553A",
    "cabelo": "#2D1D14",
    "lenco": "#E8261A", "lenco_sombra": "#B51E14", "contorno_lenco": "#7A140C",
    "margarida": "#FFFFFF", "miolo": "#F3CD25",
    "ouro": "#F3CD25", "ouro_brilho": "#FEF6C7", "contorno_ouro": "#B88A0E",
    "regata": "#F0BB26", "regata_sombra": "#D99A1A", "regata_brilho": "#F8D66A", "vies": "#FBF7E9", "contorno_regata": "#9A6A0A",
    "short": "#1C1C28", "short_luz": "#33334A", "faixa": "#E8261A", "contorno_short": "#0A0A10",
    "tenis": "#F4F1E8", "sola": "#CFCBC0", "tenis_risco": "#F0BB26", "contorno_tenis": "#B5AF9A",
    "olho": "#140C0C", "boca": "#6E2A10",
}
SW = 5
CHAO = 860  # linha do chão: a sola do tênis sempre encosta aqui, em todas as vistas
_id = [0]


def _uid(p):
    _id[0] += 1
    return f"{p}{_id[0]}"


def _pt(x, y, a, L):
    """Ponta do segmento que sai de (x,y) com ângulo a (graus; 0 = para baixo, + = para a frente/direita)."""
    r = math.radians(a)
    return x + L * math.sin(r), y + L * math.cos(r)


def _forma(L, frente, tras, n=28):
    """Contorno de uma peça afinada no eixo local (y ao longo da peça, x+ = frente).
    frente(t)/tras(t) = meia-largura de cada lado, t de 0 (topo) a 1 (ponta)."""
    pts = [(frente(i / n), L * i / n) for i in range(n + 1)]
    f1, b1 = frente(1), tras(1)
    cx, r = (f1 - b1) / 2, (f1 + b1) / 2
    pts += [(cx + r * math.cos(math.pi * k / 12), L + r * math.sin(math.pi * k / 12)) for k in range(1, 12)]
    pts += [(-tras(i / n), L * i / n) for i in range(n, -1, -1)]
    f0, b0 = frente(0), tras(0)
    cx, r = (f0 - b0) / 2, (f0 + b0) / 2
    pts += [(cx + r * math.cos(math.pi + math.pi * k / 12), -r * math.sin(math.pi * k / 12)) for k in range(1, 12)]
    return "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts) + " Z"


def _lerp(a, b, t):
    return a + (b - a) * t


def peca(x, y, a, L, frente, tras, cores, extra_dentro="", brilhos=((0.42, 0.22), ), modo="ambos"):
    """Peça inflada: sombra no lado de trás, cor principal, brilhos longos, contorno escuro."""
    cor, sombra, brilho = cores
    d = _forma(L, frente, tras)
    if modo == "c":  # só o contorno (peças unidas sem linha de junta)
        return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.1f})"><path d="{d}" fill="{C["contorno"]}" stroke="{C["contorno"]}" stroke-width="{SW*2}" stroke-linejoin="round"/></g>')
    d_luz = _forma(L, frente, lambda t: tras(t) * 0.45)
    cid = _uid("c")
    w = (frente(0.4) + tras(0.4))
    if modo == "s":  # só a base de sombra
        return f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.1f})"><path d="{d}" fill="{sombra}"/></g>'
    s = [f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.1f})">',
         f'<clipPath id="{cid}"><path d="{d}"/></clipPath>']
    if modo != "l":
        s.append(f'<path d="{d}" fill="{sombra}"/>')
    s.append(f'<g clip-path="url(#{cid})"><path d="{d_luz}" fill="{cor}"/>')
    for pos, comp in brilhos:
        s.append(f'<ellipse cx="{frente(pos)*0.42:.1f}" cy="{L*pos:.1f}" rx="{max(3, w*0.07):.1f}" ry="{L*comp/2:.1f}" fill="{brilho}" opacity="0.9"/>')
    s.append(extra_dentro + '</g>')
    if modo == "ambos":
        s.append(f'<path d="{d}" fill="none" stroke="{C["contorno"]}" stroke-width="{SW}" stroke-linejoin="round"/>')
    s.append('</g>')
    return "".join(s)


# ---------------- PERFIS DAS PEÇAS (meia-largura frente/trás) ----------------
# braço: topo largo arredondado (ombro) afinando até o cotovelo
BRACO = (lambda t: _lerp(30, 21, t ** 0.8) + 3 * math.sin(math.pi * min(1, t * 1.15)) ** 1.5,
         lambda t: _lerp(30, 22, t ** 0.8) + 2 * math.sin(math.pi * min(1, t * 1.15)) ** 1.5)
# antebraço: leve barriga perto do cotovelo, afina até o pulso
ANTEBRACO = (lambda t: 21 + 3 * math.sin(math.pi * min(1, t * 1.6)) * (1 - t) - 5 * t,
             lambda t: 21 + 2 * math.sin(math.pi * min(1, t * 1.6)) * (1 - t) - 7 * t)
MUS_BRACO = ('<path d="M-24,14 Q2,46 26,16" fill="none" stroke="#A8431F" stroke-width="3.2" stroke-linecap="round" opacity="0.45"/>'
             '<path d="M4,52 Q10,80 3,104" fill="none" stroke="#A8431F" stroke-width="2.4" stroke-linecap="round" opacity="0.4"/>')
MUS_ANT = ('<path d="M-4,14 Q4,48 0,88" fill="none" stroke="#A8431F" stroke-width="2.4" stroke-linecap="round" opacity="0.4"/>')
MUS_COXA = ('<path d="M8,86 Q16,120 8,156" fill="none" stroke="#A8431F" stroke-width="2.6" stroke-linecap="round" opacity="0.4"/>'
            '<path d="M-10,128 Q0,142 12,150" fill="none" stroke="#A8431F" stroke-width="2.4" stroke-linecap="round" opacity="0.35"/>')
# coxa: gota grossa no quadril afinando até o joelho
COXA = (lambda t: (_lerp(64, 36, t ** 1.1) + 3 * math.sin(math.pi * t) * (1 - t)) * (0.8 + 0.2 * min(1, t / 0.4)),
        lambda t: _lerp(62, 34, t ** 1.2) * (0.8 + 0.2 * min(1, t / 0.4)))
# canela: joelho arredondado, panturrilha grande atrás (fica na parte de cima), afina no tornozelo
CANELA = (lambda t: _lerp(34, 19, t) + 3 * math.sin(math.pi * t),
          lambda t: _lerp(34, 19, t) + 30 * math.sin(math.pi * min(1, t / 0.75)) * (1 - t * 0.6))
SHORT_ATE = 0.47  # o short cobre a coxa até quase a metade


def mao_real(x, y, a, cores, dir=1, modo="ambos"):
    """Mão: quadradinho de bordas redondas, na largura do pulso, alinhada com o antebraço; dedão fechadinho."""
    cor, sombra, brilho = cores
    g = f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.1f})">'
    if modo == "s":
        return ""
    if modo == "l":
        modo = "f"
    if modo == "c":
        return g + f'<rect x="-17" y="-6" width="34" height="38" rx="12" fill="{C["contorno"]}" stroke="{C["contorno"]}" stroke-width="{SW*2}" stroke-linejoin="round"/></g>'
    st = f'stroke="{C["contorno"]}" stroke-width="{SW}"' if modo == "ambos" else ""
    return (g + f'<rect x="-17" y="-6" width="34" height="38" rx="12" fill="{sombra}" {st} stroke-linejoin="round"/>'
            f'<rect x="-13" y="-4" width="24" height="34" rx="10" fill="{cor}"/>'
            f'<ellipse cx="{dir*11}" cy="9" rx="9" ry="13" transform="rotate({dir*-12} {dir*11} 9)" fill="{cor}" stroke="{C["contorno"]}" stroke-width="{SW*0.8}"/>'
            f'<ellipse cx="{-dir*5}" cy="6" rx="3" ry="6" fill="{brilho}" opacity="0.9"/></g>')


def mao(x, y, a, cores, dir=1, modo="ambos"):
    return mao_real(x, y, a, cores, dir, modo)


def braco(x, y, ombro, cotovelo, atras=False):
    cores = (C["pele_tras"], C["pele_tras_sombra"], C["pele_tras_brilho"]) if atras else (C["pele"], C["pele_sombra"], C["pele_brilho"])
    ex, ey = _pt(x, y, ombro, 118)
    cotovelo = max(0, min(150, cotovelo))  # cotovelo só dobra para a frente (nunca para trás)
    fa = ombro + cotovelo
    hx, hy = _pt(ex, ey, fa, 108)
    return "".join(peca(ex, ey, fa, 108, *ANTEBRACO, cores, brilhos=((0.35, 0.4),), extra_dentro=MUS_ANT, modo=m) +
                   mao(hx, hy, fa, cores, 1, modo=m) +
                   peca(x, y, ombro, 118, *BRACO, cores, brilhos=((0.08, 0.06), (0.5, 0.45)), extra_dentro=MUS_BRACO, modo=m) for m in ("c", "s", "l"))


def tenis_lado(x, y, inc):
    """Tênis de perfil (x,y = tornozelo; inc = ângulo do pé no mundo, + = ponta para cima). Sola fica a 24 abaixo do tornozelo."""
    cont, sw = C["contorno_tenis"], SW
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({-inc:.1f})">'
            # cabedal: calcanhar, boca do tênis, língua/cadarço descendo até a biqueira redonda
            f'<path d="M-26,14 Q-31,-4 -25,-17 Q-14,-22 -5,-16 L6,-19 Q22,-9 44,-1 Q66,3 73,13 L73,16 Z" fill="{C["tenis"]}" stroke="{cont}" stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<path d="M52,0 Q60,6 59,14" fill="none" stroke="{cont}" stroke-width="3" stroke-linecap="round"/>'
            f'<path d="M9,-13 L14,-7 M19,-9 L24,-3 M29,-5 L34,1" fill="none" stroke="{cont}" stroke-width="3" stroke-linecap="round"/>'
            f'<path d="M-17,10 Q6,2 32,3" fill="none" stroke="{C["tenis_risco"]}" stroke-width="5" stroke-linecap="round"/>'
            # entressola e sola, com a ponta levemente curvada para cima
            f'<path d="M-27,13 L-27,21 Q-27,24 -23,24 L50,24 Q66,24 73,17 L73,13 Z" fill="{C["tenis"]}" stroke="{cont}" stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<path d="M-24,21 L50,21 Q64,21 70,16" fill="none" stroke="{C["sola"]}" stroke-width="4" stroke-linecap="round"/></g>')


def _pe_info(x, y, coxa, joelho, pe=None):
    """Tornozelo, ângulo do pé e o ponto mais baixo da sola (para encostar no chão)."""
    joelho = min(joelho, 0)
    kx, ky = _pt(x, y, coxa, 165)
    ca = coxa + joelho
    ax, ay = _pt(kx, ky, ca, 160)
    inc = pe if pe is not None else max(-20, min(20, ca * 0.35))
    r = math.radians(-inc)
    baixo = max(ay + px * math.sin(r) + py * math.cos(r) for px, py in ((-26, 24), (50, 24), (70, 20)))
    return ax, ay, inc, baixo


def _tubo_short(x, y, coxa, atras=False):
    """Pernina do calção presa à coxa: mesma cor do calção, contorno escuro (sem contorno marrom por cima)."""
    L, T = 165, SHORT_ATE
    n = 12
    pts = [(52, -6)] + [(COXA[0](T * i / n), L * T * i / n) for i in range(n + 1)]
    pts += [(-COXA[1](T * i / n), L * T * i / n) for i in range(n, -1, -1)] + [(-50, -6)]
    d = "M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in pts) + " Z"
    hem = ""
    cid = _uid("tb")
    return (f'<clipPath id="{cid}"><rect x="-200" y="457" width="900" height="400"/></clipPath><g clip-path="url(#{cid})">'
            f'<g transform="translate({x:.1f},{y:.1f}) rotate({-coxa:.1f})">'
            f'<path d="{d}" fill="{C["short"]}" stroke="{C["short"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
            f'<path d="{hem}" fill="none" stroke="{C["short"]}" stroke-width="{SW}"/></g></g>')


def short_frente(hx, hy, costas=False):
    """Calção de frente/costas: UMA peça só (cós, faixa vermelha lateral contínua, barra reta), sem cortes."""
    T, L = SHORT_ATE, 165
    cl = lambda t: _lerp(66, 34, t ** 1.1)
    ts = [T * i / 8 for i in range(9)]
    yh = hy - 6 + L * T
    def lado_(sg):
        return [(sg * (50 + cl(t)), hy - 6 + L * t) for t in ts]
    esq, dir_ = lado_(-1), lado_(1)
    d = (f"M{hx-102},{hy-44} Q{hx-118},{hy-28} {hx+esq[0][0]},{esq[0][1]} " + " ".join(f"L{hx+x:.1f},{y:.1f}" for x, y in esq) +
         f" Q{hx},{yh+14} {hx+dir_[-1][0]:.1f},{dir_[-1][1]:.1f} " +
         " ".join(f"L{hx+x:.1f},{y:.1f}" for x, y in reversed(dir_)) + f" Q{hx+118},{hy-28} {hx+102},{hy-44} Z")
    cid = _uid("sf")
    faixa = "".join(f'<path d="M{hx+sg*96},{hy-40} Q{hx+sg*108},{hy-22} ' + " L".join(f"{hx+sg*(50+cl(t)-8):.1f},{hy-6+L*t:.1f}" for t in ts) + f'" fill="none" stroke="{C["faixa"]}" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>' for sg in (-1, 1))
    cent = ""
    return (f'<clipPath id="{cid}"><path d="{d}"/></clipPath>'
            f'<path d="{d}" fill="{C["short"]}" stroke="{C["contorno_short"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
            f'<g clip-path="url(#{cid})">{faixa}{cent}</g>'
            f'<path d="M{hx-104},{hy-42} Q{hx},{hy-32} {hx+104},{hy-42}" fill="none" stroke="#2A2A38" stroke-width="13" stroke-linecap="round"/>')


def perna(x, y, coxa, joelho, atras=False, pe=None):
    joelho = min(joelho, 0)  # joelho só dobra para trás
    cores = (C["pele_tras"], C["pele_tras_sombra"], C["pele_tras_brilho"]) if atras else (C["pele"], C["pele_sombra"], C["pele_brilho"])
    kx, ky = _pt(x, y, coxa, 165)
    ca = coxa + joelho
    ax, ay = _pt(kx, ky, ca, 160)
    L = 165
    cid = _uid("pc")
    return (f'<clipPath id="{cid}"><rect x="-200" y="463" width="900" height="500"/></clipPath><g clip-path="url(#{cid})">' + peca(kx, ky, ca, 160, *CANELA, cores, brilhos=((0.3, 0.3), (0.72, 0.2))) +
            tenis_lado(ax, ay, _pe_info(x, y, coxa, joelho, pe)[2]) +
            peca(x, y, coxa, L, *COXA, cores, extra_dentro=MUS_COXA, brilhos=((0.72, 0.28),)) +
            _tubo_short(x, y, coxa) + '</g>')


# ---------------- CABEÇA ----------------
def olho(x, y, expressao):
    if expressao == "satisfeita":
        return f'<path d="M{x-10},{y+3} Q{x},{y-8} {x+10},{y+3}" fill="none" stroke="{C["olho"]}" stroke-width="5" stroke-linecap="round"/>'
    return (f'<ellipse cx="{x}" cy="{y}" rx="7" ry="10" fill="{C["olho"]}"/>'
            f'<circle cx="{x+2}" cy="{y-4}" r="3" fill="#FFFFFF"/>')


def boca(x, y, expressao, w=10):
    if expressao == "falando":
        return f'<ellipse cx="{x}" cy="{y+2}" rx="6" ry="8" fill="{C["boca"]}"/>'
    return f'<path d="M{x-w},{y} Q{x-2},{y+9} {x+w*0.6},{y-3}" fill="none" stroke="{C["boca"]}" stroke-width="4.5" stroke-linecap="round"/>'


def boca_lado(x, y, expressao, abertura=None):
    """Boca de perfil animada (adaptação): None = boca da expressão; 0..1 = boca abrindo/fechando de perfil."""
    if abertura is None:
        return boca(x, y, expressao)
    a = max(0.0, min(1.0, abertura)); k = BOCA[0]
    if a < 0.06:
        return f'<path d="M{x-8},{y+1} Q{x-1},{y+5} {x+6},{y-1}" fill="none" stroke="{C["boca"]}" stroke-width="4.5" stroke-linecap="round"/>'
    return f'<ellipse cx="{x+1}" cy="{y+2}" rx="{(4.5+1.5*a)*k:.1f}" ry="{(1.8+6.4*a)*k:.1f}" fill="{C["boca"]}"/>'


def argola(x, y, r=16):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{C["contorno_ouro"]}" stroke-width="10"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{C["ouro"]}" stroke-width="5.5"/>'
            f'<path d="M{x-r*0.8},{y-r*0.5} A{r},{r} 0 0 1 {x},{y-r}" fill="none" stroke="{C["ouro_brilho"]}" stroke-width="2.5"/>')


def orelha(x, y):
    """Orelha redonda com contorno grosso (como no vídeo), parece um aro de pele."""
    return (f'<circle cx="{x}" cy="{y}" r="15" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}"/>'
            f'<circle cx="{x+1}" cy="{y+1}" r="8" fill="none" stroke="{C["pele_sombra"]}" stroke-width="3"/>')


def margarida(x, y, r=6.5):
    p = "".join(f'<circle cx="{x + r*0.95*math.cos(k*math.pi/3):.1f}" cy="{y + r*0.95*math.sin(k*math.pi/3):.1f}" r="{r*0.55:.1f}" fill="{C["margarida"]}"/>' for k in range(6))
    return p + f'<circle cx="{x}" cy="{y}" r="{r*0.42:.1f}" fill="{C["miolo"]}"/>'


def laco(bx, by, d):
    """Laço do lenço: duas alças grandes + duas pontas caídas. d = -1 aponta para a esquerda da tela."""
    L, k = C["lenco"], C["contorno_lenco"]
    return (f'<path d="M{bx},{by} Q{bx+d*12},{by+30} {bx+d*4},{by+52} L{bx+d*16},{by+48} Q{bx+d*20},{by+24} {bx},{by} Z" fill="{C["lenco_sombra"]}" stroke="{k}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M{bx},{by} Q{bx+d*30},{by+22} {bx+d*30},{by+42} L{bx+d*40},{by+36} Q{bx+d*34},{by+16} {bx},{by} Z" fill="{C["lenco_sombra"]}" stroke="{k}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M{bx},{by} Q{bx+d*40},{by-38} {bx+d*42},{by-6} Q{bx+d*40},{by+10} {bx},{by} Z" fill="{L}" stroke="{k}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M{bx},{by} Q{bx+d*44},{by+4} {bx+d*34},{by+24} Q{bx+d*18},{by+26} {bx},{by} Z" fill="{L}" stroke="{k}" stroke-width="4" stroke-linejoin="round"/>'
            f'<ellipse cx="{bx}" cy="{by}" rx="10" ry="11" fill="{L}" stroke="{k}" stroke-width="4"/>')


def cabeca_lado(x, y, expressao, abertura=None):
    s = [f'<circle cx="{x-36}" cy="{y+36}" r="15" fill="{C["cabelo"]}"/>',
         f'<circle cx="{x-20}" cy="{y+46}" r="13" fill="{C["cabelo"]}"/>',
         f'<circle cx="{x-46}" cy="{y+18}" r="14" fill="{C["cabelo"]}"/>']
    # crânio + rosto de perfil (testa, nariz arredondado, boca, queixo)
    s.append(f'<path d="M{x-48},{y+6} Q{x-52},{y-50} {x},{y-52} Q{x+44},{y-50} {x+48},{y-14} '
             f'Q{x+50},{y-4} {x+58},{y+4} Q{x+62},{y+12} {x+52},{y+16} Q{x+52},{y+26} {x+50},{y+32} '
             f'Q{x+46},{y+50} {x+24},{y+52} Q{x-4},{y+54} {x-24},{y+42} Z" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}" stroke-linejoin="round"/>')
    s.append(orelha(x - 4, y + 6))
    s.append(argola(x - 4, y + 38))
    s.append(olho(x + 32, y - 6, expressao))
    s.append(f'<ellipse cx="{x+30}" cy="{y+20}" rx="12" ry="9" fill="{C["blush"]}" opacity="0.9"/>')
    s.append(boca_lado(x + 42, y + 34, expressao, abertura))
    # lenço: cobre topo e nuca, borda na testa
    s.append(f'<path d="M{x-56},{y+24} Q{x-66},{y-62} {x+2},{y-66} Q{x+50},{y-66} {x+52},{y-22} '
             f'Q{x+24},{y-36} {x-4},{y-26} Q{x-30},{y-14} {x-36},{y+24} Z" fill="{C["lenco"]}" stroke="{C["contorno_lenco"]}" stroke-width="{SW}" stroke-linejoin="round"/>')
    s.append(f'<path d="M{x-30},{y-22} Q{x+6},{y-44} {x+46},{y-30}" fill="none" stroke="{C["lenco_sombra"]}" stroke-width="5"/>')
    for mx, my in [(x-38, y-36), (x-20, y-52), (x+2, y-56), (x+24, y-54), (x+40, y-40), (x-8, y-40), (x+16, y-40), (x-44, y-12), (x-30, y-20)]:
        s.append(margarida(mx, my))
    s.append(laco(x - 58, y - 18, -1))
    return "".join(s)


def cabeca_frente(x, y, expressao, costas=False):
    s = [laco(x + 40, y - 30, 1) if not costas else laco(x - 40, y - 30, -1)]  # laço atrás da cabeça, lado esquerdo DELA
    for dx in (-44, 44):
        s.append(f'<circle cx="{x+dx}" cy="{y+28}" r="14" fill="{C["cabelo"]}"/>')
    s.append(orelha(x - 52, y + 8) + orelha(x + 52, y + 8))
    s.append(argola(x - 52, y + 40) + argola(x + 52, y + 40))
    if costas:
        for dx, dy in [(-30, 30), (-10, 38), (10, 38), (30, 30), (-20, 50), (0, 54), (20, 50)]:
            s.append(f'<circle cx="{x+dx}" cy="{y+dy}" r="15" fill="{C["cabelo"]}"/>')
        s.append(f'<ellipse cx="{x}" cy="{y-8}" rx="54" ry="52" fill="{C["lenco"]}" stroke="{C["contorno_lenco"]}" stroke-width="{SW}"/>')
        s.append(f'<path d="M{x-40},{y+18} Q{x},{y+34} {x+40},{y+18}" fill="none" stroke="{C["lenco_sombra"]}" stroke-width="5"/>')
        for mx, my in [(x-26, y+2), (x, y-4), (x+26, y+2), (x-14, y+20), (x+14, y+20)]:
            s.append(margarida(mx, my))
    else:
        s.append(f'<path d="M{x-50},{y-10} Q{x-50},{y-44} {x},{y-46} Q{x+50},{y-44} {x+50},{y-10} Q{x+52},{y+40} {x+20},{y+54} Q{x},{y+60} {x-20},{y+54} Q{x-52},{y+40} {x-50},{y-10} Z" '
                 f'fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}" stroke-linejoin="round"/>')
        s.append(olho(x - 18, y + 2, expressao) + olho(x + 18, y + 2, expressao))
        s.append(f'<ellipse cx="{x-30}" cy="{y+24}" rx="11" ry="8" fill="{C["blush"]}" opacity="0.9"/>')
        s.append(f'<ellipse cx="{x+30}" cy="{y+24}" rx="11" ry="8" fill="{C["blush"]}" opacity="0.9"/>')
        s.append(f'<path d="M{x-3},{y+16} Q{x},{y+22} {x+3},{y+16}" fill="none" stroke="{C["pele_sombra"]}" stroke-width="3"/>')
        s.append(boca(x + 4, y + 34, expressao, 11))
    s.append(f'<path d="M{x-56},{y+4} Q{x-62},{y-66} {x},{y-68} Q{x+62},{y-66} {x+56},{y+4} Q{x+40},{y-30} {x},{y-32} Q{x-40},{y-30} {x-56},{y+4} Z" '
             f'fill="{C["lenco"]}" stroke="{C["contorno_lenco"]}" stroke-width="{SW}" stroke-linejoin="round"/>')
    for mx, my in [(x-34, y-40), (x-14, y-54), (x+10, y-56), (x+32, y-44), (x, y-42), (x-44, y-16), (x+44, y-18), (x+20, y-40), (x-22, y-46)]:
        s.append(margarida(mx, my))
    return "".join(s)


# ---------------- VISTAS ----------------
# pose principal de lado: parada, com os dois pés juntos e apoiados no chão
POSE_LADO = dict(tronco=0, coxa_f=0, joelho_f=0, coxa_t=0, joelho_t=0,
                 ombro_f=0, cotovelo_f=10, ombro_t=0, cotovelo_t=10)
# pose parada no meio do passo (opcional, passar pose="andando")
POSE_LADO_ANDANDO = dict(tronco=6, coxa_f=22, joelho_f=-10, coxa_t=-12, joelho_t=-26,
                         ombro_f=14, cotovelo_f=95, ombro_t=-22, cotovelo_t=45)


def _suave(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def pe_caminhada(f):
    """Ângulo do pé (+ = ponta para cima) na fase f (radianos) do passo: calcanhar toca, pé assenta, calcanhar sobe, pé balança."""
    t = f % (2 * math.pi)
    if math.pi / 2 <= t < math.pi / 2 + 0.5:
        return 14 * (1 - _suave((t - math.pi / 2) / 0.5))
    if math.pi / 2 + 0.5 <= t < math.pi + 0.35:
        return 0.0
    if math.pi + 0.35 <= t < 1.5 * math.pi:
        return -30 * _suave((t - math.pi - 0.35) / (0.5 * math.pi - 0.35))
    u = ((t - 1.5 * math.pi) % (2 * math.pi)) / math.pi
    return -30 + 27 * _suave(u / 0.5) if u < 0.5 else -3 + 17 * _suave((u - 0.5) / 0.5)


def pose_caminhada(f, amp=1.0):
    """Pose de lado no ciclo de caminhada. f = fase em radianos (2*pi = um passo duplo); amp 0..1 (0 = parada). Um SVG por quadro."""
    def perna_(f):
        sw = max(0.0, math.cos(f))
        return 26 * math.sin(f) * amp, -50 * sw ** 1.5 * amp, pe_caminhada(f) * amp
    cf, jf, pf = perna_(f)
    ct, jt, pt = perna_(f + math.pi)
    return dict(tronco=3 * amp, coxa_f=cf, joelho_f=jf, pe_f=pf, coxa_t=ct, joelho_t=jt, pe_t=pt,
                ombro_f=-0.72 * cf, cotovelo_f=12 + 30 * amp * max(0, -math.sin(f)),
                ombro_t=-0.72 * ct, cotovelo_t=12 + 30 * amp * max(0, math.sin(f)))
POSE_FRENTE = dict(ombro_e=8, cotovelo_e=0, ombro_d=8, cotovelo_d=0, perna_e=3, perna_d=3)


def _gluteo(px, py, coxa, brilho=False, k=0.35):
    """Glúteo+calção preso à perna: gira em volta do quadril junto com a coxa (k = quanto acompanha), na cor do calção, sem contorno."""
    d = ("M-44,-46 L50,-46 Q58,-12 52,20 Q26,34 0,30 Q-26,32 -44,22 Q-58,4 -54,-22 Q-52,-38 -44,-46 Z")
    luz = f'<ellipse cx="-36" cy="-8" rx="6" ry="15" fill="{C["short_luz"]}"/>' if brilho else ""
    return (f'<g transform="rotate({-k * coxa:.1f} {px} {py}) translate(200,505) scale(1.12,1)">'
            f'<path d="{d}" fill="{C["short"]}" stroke="{C["short"]}" stroke-width="{SW}" stroke-linejoin="round"/>{luz}</g>')


# ---------------- ROUPA OPCIONAL: VESTIDO (mesmo estilo inflado; rosto, corpo e acessórios iguais) ----------------
_ROUPA = ["regata"]
VESTIDO = {"regata": "#14876A", "regata_sombra": "#0E6650", "regata_brilho": "#5CCBA3", "vies": "#F3CD25",
           "contorno_regata": "#063F31", "short": "#0E6650", "short_luz": "#14876A", "faixa": "#0E6650",
           "contorno_short": "#063F31", "tenis": "#F3CD25", "sola": "#B88A0E", "tenis_risco": "#FEF6C7",
           "contorno_tenis": "#8A5A08"}


def _cinto(x0, x1, y, rot=0, cx=0, cy=0):
    m = (x0 + x1) / 2
    return (f'<g transform="rotate({rot:.1f} {cx} {cy})"><path d="M{x0},{y} Q{m},{y+8} {x1},{y}" fill="none" stroke="#8A5A08" stroke-width="17" stroke-linecap="round"/>'
            f'<path d="M{x0},{y} Q{m},{y+8} {x1},{y}" fill="none" stroke="#F3CD25" stroke-width="10" stroke-linecap="round"/>'
            f'<rect x="{m-13}" y="{y-7}" width="26" height="20" rx="6" fill="#F3CD25" stroke="#8A5A08" stroke-width="4"/></g>')


def saia_frente(hx, hy, costas=False):
    """Saia evasê até o joelho, de frente/costas."""
    y0, y1 = hy - 46, hy + 152
    d = (f"M{hx-92},{y0} C{hx-100},{y0+70} {hx-128},{y1-60} {hx-140},{y1} Q{hx-70},{y1+16} {hx},{y1+6} "
         f"Q{hx+70},{y1+16} {hx+140},{y1} C{hx+128},{y1-60} {hx+100},{y0+70} {hx+92},{y0} Z")
    cid = _uid("sa")
    dob = "".join(f'<path d="M{hx+dx*0.5},{y0+30} Q{hx+dx*0.8},{y1-60} {hx+dx},{y1+6}" fill="none" stroke="{C["regata_sombra"]}" stroke-width="5" stroke-linecap="round"/>' for dx in (-70, -18, 34, 86))
    return (f'<clipPath id="{cid}"><path d="{d}"/></clipPath><path d="{d}" fill="{C["regata"]}"/>'
            f'<g clip-path="url(#{cid})"><path d="M{hx-150},{y0} L{hx-84},{y0} Q{hx-104},{y1-40} {hx-96},{y1+30} L{hx-160},{y1+30} Z" fill="{C["regata_sombra"]}"/>'
            f'{dob}<ellipse cx="{hx-40}" cy="{y0+70}" rx="10" ry="40" fill="{C["regata_brilho"]}" opacity=".8"/>'
            f'<path d="M{hx-150},{y1-4} Q{hx},{y1+14} {hx+150},{y1-4}" fill="none" stroke="{C["regata_sombra"]}" stroke-width="10"/></g>'
            f'<path d="{d}" fill="none" stroke="{C["contorno_regata"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
            + _cinto(hx - 94, hx + 94, y0 - 2))


def saia_lado(p, hx, hy):
    """Saia de perfil: acompanha a abertura das pernas (barra entre os joelhos)."""
    kf = _pt(hx + 8, hy + 6, p["coxa_f"], 165)[0]
    kt = _pt(hx + 2, hy + 6, p["coxa_t"], 165)[0]
    y0, y1 = hy - 46, hy + 152
    fr = max(hx + 86, max(kf, kt) + 46)
    bk = min(hx - 92, min(kf, kt) - 46)
    d = (f"M{hx-58},{y0} C{hx-86},{y0+30} {hx-92},{hy+30} {(hx-90+bk)/2:.1f},{hy+80} L{bk:.1f},{y1} "
         f"Q{(bk+fr)/2:.1f},{y1+16} {fr:.1f},{y1} C{(fr+hx+60)/2:.1f},{hy+60} {hx+64},{y0+50} {hx+60},{y0} Z")
    cid = _uid("sl")
    return (f'<clipPath id="{cid}"><path d="{d}"/></clipPath><path d="{d}" fill="{C["regata"]}"/>'
            f'<g clip-path="url(#{cid})"><path d="M{hx-130},{y0} L{hx-40},{y0} Q{hx-60},{hy+60} {bk+30:.1f},{y1+20} L{hx-200},{y1+20} Z" fill="{C["regata_sombra"]}"/>'
            f'<path d="M{hx},{y0+30} Q{hx+10},{hy+80} {(hx+fr)/2:.1f},{y1+8}" fill="none" stroke="{C["regata_sombra"]}" stroke-width="5" stroke-linecap="round"/>'
            f'<ellipse cx="{hx+28}" cy="{y0+70}" rx="9" ry="38" fill="{C["regata_brilho"]}" opacity=".8"/>'
            f'<path d="M{bk-20:.1f},{y1-4} Q{(bk+fr)/2:.1f},{y1+14} {fr+20:.1f},{y1-4}" fill="none" stroke="{C["regata_sombra"]}" stroke-width="10"/></g>'
            f'<path d="{d}" fill="none" stroke="{C["contorno_regata"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
            + _cinto(hx - 60, hx + 62, y0 - 2, p["tronco"], hx, hy))


def colar(hx, y0):
    return (f'<path d="M{hx-30},{y0} Q{hx},{y0+42} {hx+30},{y0}" fill="none" stroke="#B88A0E" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M{hx-30},{y0} Q{hx},{y0+42} {hx+30},{y0}" fill="none" stroke="#F3CD25" stroke-width="2.5" stroke-linecap="round"/>'
            f'<path d="M{hx},{y0+19} Q{hx+9},{y0+30} {hx},{y0+38} Q{hx-9},{y0+30} {hx},{y0+19} Z" fill="#F3CD25" stroke="#8A5A08" stroke-width="3"/>')


def _lado(p, expressao, abertura=None):
    hx, hy = 200, 505
    tr = p["tronco"]
    sx, sy = _pt(hx, hy, 180 - tr, 200)
    s = [braco(sx - 6, sy + 4, p["ombro_t"], p["cotovelo_t"], atras=True),
         perna(hx + 2, hy + 6, p["coxa_t"], p["joelho_t"], atras=True, pe=p.get("pe_t"))]
    tronco = (
        # pescoço
        f'<path d="M-8,-258 L-10,-196 L24,-196 L22,-258 Z" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
        # regata (costas retas, busto marcado na frente)
        f'<path d="M-44,-40 Q-52,-130 -40,-196 Q-34,-212 -10,-214 L18,-214 Q34,-210 38,-190 Q58,-176 58,-146 Q56,-118 40,-108 Q42,-74 46,-40 Z" '
        f'fill="{C["regata"]}" stroke="{C["contorno_regata"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
        f'<path d="M-40,-44 Q-46,-130 -36,-190 Q-26,-120 -24,-44 Z" fill="{C["regata_sombra"]}"/>'
        f'<ellipse cx="24" cy="-160" rx="9" ry="20" fill="{C["regata_brilho"]}"/>'
        f'<path d="M-6,-214 Q-4,-196 -2,-176" stroke="{C["vies"]}" stroke-width="8" stroke-linecap="round"/>'
        f'<path d="M20,-212 Q30,-198 36,-186" stroke="{C["vies"]}" stroke-width="6" stroke-linecap="round"/>'
    )
    s.append(f'<g transform="translate({hx},{hy}) rotate({tr}) scale(1.35,1)">{tronco}</g>')
    # coxa da frente encaixa logo abaixo do cós (não sobe acima do quadril)
    # glúteo + calção fazem parte das pernas: cada perna leva o seu, e ele acompanha o movimento da coxa
    cidg = _uid("gl")
    s.append(f'<clipPath id="{cidg}"><rect x="-200" y="461" width="900" height="400"/></clipPath>')
    gl = lambda px, py, c, br: f'<g transform="rotate({tr} {hx} {hy})"><g clip-path="url(#{cidg})">{_gluteo(px, py, c, br, 0.25)}</g></g>'
    s.append(perna(hx + 8, hy + 6, p["coxa_f"], p["joelho_f"], pe=p.get("pe_f")))
    s.insert(1, gl(hx + 2, hy + 3, p["coxa_t"], False))   # glúteo da perna de trás, logo depois dela
    s.append(gl(hx + 8, hy + 6, p["coxa_f"], True))        # glúteo da perna da frente, por cima da coxa
    s.append(f'<g transform="translate({hx},{hy}) rotate({tr}) scale(1.3,1)"><path d="M-46,-48 Q0,-38 44,-48 L44,-36 Q0,-28 -46,-36 Z" fill="#2A2A38"/></g>')
    if _ROUPA[0] == "vestido":
        s.append(saia_lado(p, hx, hy))
    nx, ny = _pt(hx, hy, 180 - tr, 318)
    s.append(f'<g transform="translate({nx+4:.1f},{ny:.1f}) scale(1.3)">{cabeca_lado(0, 0, expressao, abertura)}</g>')
    s.append(braco(sx + 4, sy + 8, p["ombro_f"], p["cotovelo_f"]))
    # pés bem no chão: o corpo todo sobe/desce até o ponto mais baixo das duas solas tocar a linha do chão
    bf = _pe_info(hx + 8, hy + 6, p["coxa_f"], p["joelho_f"], p.get("pe_f"))[3]
    bt = _pe_info(hx + 2, hy + 6, p["coxa_t"], p["joelho_t"], p.get("pe_t"))[3]
    dy = CHAO - max(bf, bt) if p.get("chao", True) else 0
    return f'<g transform="translate(0,{dy:.2f})">' + "".join(s) + '</g>'


def _perna_frente(x, y, ang, costas, lado):
    cores = (C["pele"], C["pele_sombra"], C["pele_brilho"])
    kx, ky = _pt(x, y, ang, 165)
    sa = ang * 0.5
    ax, ay = _pt(kx, ky, sa, 160)
    # vista de frente/costas: panturrilha aparece dos dois lados (mais por dentro)
    ext = lambda t: _lerp(32, 18, t) + (10 if costas else 5) * math.sin(math.pi * min(1, t / 0.75)) * (1 - t * 0.6)
    inn = lambda t: _lerp(32, 18, t) + (18 if costas else 13) * math.sin(math.pi * min(1, t / 0.7)) * (1 - t * 0.6)
    fr, tr = (inn, ext) if lado == "e" else (ext, inn)
    coxa_lat = lambda t: _lerp(66, 34, t ** 1.1)
    L = 165
    short = ''
    cont = C["contorno_tenis"]
    base = (
        f'<rect x="-31" y="-12" width="62" height="12" rx="5" fill="{C["tenis"]}" stroke="{cont}" stroke-width="{SW}" stroke-linejoin="round"/>'
        f'<path d="M-26,-3 L26,-3" stroke="{C["sola"]}" stroke-width="4" stroke-linecap="round"/>')
    if costas:
        t = (f'<path d="M-25,-11 Q-28,-28 -19,-37 L-19,-41 Q0,-38 19,-41 L19,-37 Q28,-28 25,-11 Z" fill="{C["tenis"]}" stroke="{cont}" stroke-width="{SW}" stroke-linejoin="round"/>'
             f'<path d="M-5,-37 L5,-37 Q4,-25 0,-22 Q-4,-25 -5,-37 Z" fill="{C["tenis_risco"]}"/>' + base)
    else:
        dd = -1 if lado == "e" else 1
        t = (f'<path d="M-27,-11 Q-30,-28 -20,-37 L-19,-41 Q0,-38 19,-41 L20,-37 Q30,-28 27,-11 Z" fill="{C["tenis"]}" stroke="{cont}" stroke-width="{SW}" stroke-linejoin="round"/>'
             f'<path d="M-24,-12 Q0,-25 24,-12" fill="none" stroke="{cont}" stroke-width="3" stroke-linecap="round"/>'
             f'<path d="M-8,-35 L8,-30 M-8,-28 L8,-23" fill="none" stroke="{cont}" stroke-width="3" stroke-linecap="round"/>'
             f'<path d="M{dd*21},-17 L{dd*17},-30" stroke="{C["tenis_risco"]}" stroke-width="5" stroke-linecap="round"/>' + base)
    return (peca(kx, ky, sa, 160, fr, tr, cores, brilhos=((0.3, 0.3), (0.72, 0.2)), modo="c") +
            peca(x, y, ang, L, coxa_lat, coxa_lat, cores, modo="c") +
            peca(kx, ky, sa, 160, fr, tr, cores, brilhos=((0.3, 0.3), (0.72, 0.2)), modo="f") +
            f'<g transform="translate({ax:.1f},{ay+36:.1f})">{t}</g>' +
            peca(x, y, ang, L, coxa_lat, coxa_lat, cores, extra_dentro=short + MUS_COXA, brilhos=((0.72, 0.26),), modo="f"))


def _dy_chao(p, hy):
    """Quanto subir/descer o corpo para a sola mais baixa tocar o chão (frente/costas)."""
    ay = lambda ang: hy - 6 + 165 * math.cos(math.radians(ang)) + 160 * math.cos(math.radians(ang * 0.5))
    return CHAO - (max(ay(p["perna_e"]), ay(-p["perna_d"])) + 36)


def _frente_costas(p, expressao, costas):
    hx, hy = 200, 505
    s = [_perna_frente(hx - 50, hy - 6, p["perna_e"], costas, "e"),
         _perna_frente(hx + 50, hy - 6, -p["perna_d"], costas, "d")]
    tr = (f'<path d="M-10,-262 L-12,-196 L12,-196 L10,-262 Z" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}"/>'
          f'<path d="M-72,-40 Q-80,-130 -78,-190 Q-70,-212 -40,-214 L40,-214 Q70,-212 78,-190 Q80,-130 72,-40 Z" '
          f'fill="{C["regata"]}" stroke="{C["contorno_regata"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
          f'<path d="M-66,-44 Q-72,-130 -70,-186 Q-52,-120 -50,-44 Z" fill="{C["regata_sombra"]}"/>'
          )
    if costas:
        tr += (f'<path d="M-30,-214 Q-4,-176 0,-140 Q4,-176 30,-214 Z" fill="{C["pele"]}" stroke="{C["vies"]}" stroke-width="7" stroke-linejoin="round"/>'
               f'<path d="M0,-130 L0,-52" stroke="{C["regata_sombra"]}" stroke-width="4"/>'
               )
    else:
        tr += (f'<path d="M-30,-214 Q0,-172 30,-214 Z" fill="{C["pele"]}" stroke="{C["vies"]}" stroke-width="7" stroke-linejoin="round"/>'
               f'<path d="M-50,-150 Q-26,-128 -4,-148 M4,-148 Q26,-128 50,-150" fill="none" stroke="{C["regata_sombra"]}" stroke-width="4"/>'
               f'<ellipse cx="-30" cy="-168" rx="8" ry="16" fill="{C["regata_brilho"]}"/>')
    tr += (f'<path d="M-46,-214 L-62,-206" stroke="{C["vies"]}" stroke-width="8" stroke-linecap="round"/>'
           f'<path d="M46,-214 L62,-206" stroke="{C["vies"]}" stroke-width="8" stroke-linecap="round"/>')
    s.append(short_frente(hx, hy, True))
    s.append(f'<g transform="translate({hx},{hy}) scale(1.22,1)">{tr}</g>')
    if _ROUPA[0] == "vestido":
        s.append(saia_frente(hx, hy, True))
    cores = (C["pele"], C["pele_sombra"], C["pele_brilho"])
    for lado, sx, sgn in (("e", hx - 96, -1), ("d", hx + 96, 1)):
        # ombro + = abre o braço para fora/para cima (90 = horizontal, 170 = para o alto)
        # cotovelo + = antebraço sobe por fora (pose de bíceps); cotovelo - = cruza para dentro (mão na barriga)
        o = p["ombro_" + lado] * sgn
        c = max(-120, min(150, p["cotovelo_" + lado])) * sgn
        sy = hy - 178
        ex, ey = _pt(sx, sy, o, 118)
        hx2, hy2 = _pt(ex, ey, o + c, 108)
        for m in ("c", "s", "l"):
            s.append(peca(ex, ey, o + c, 108, *ANTEBRACO, cores, brilhos=((0.35, 0.4),), extra_dentro=MUS_ANT, modo=m))
            s.append(mao(hx2, hy2, o + c, cores, -sgn, modo=m))
            s.append(peca(sx, sy, o, 118, *BRACO, cores, brilhos=((0.08, 0.06), (0.5, 0.45)), extra_dentro=MUS_BRACO, modo=m))
    s.append(f'<g transform="translate({hx},{hy - 318}) scale(1.3)">{cabeca_frente(0, 0, expressao, costas)}</g>')
    return f'<g transform="translate(0,{_dy_chao(p, hy):.2f})">' + "".join(s) + '</g>'


# ---------------- VISTA DE FRENTE (Tia do vídeo, rosto com sobrancelhas; boca em arquinho/bolinha) ----------------
def laco_frente(bx, by):
    """Laço do lenço no topo, lado direito da tela (esquerdo dela): duas alças para cima/direita + nó + ponta caída."""
    L, S, k = C["lenco"], C["lenco_sombra"], C["contorno_lenco"]
    return (f'<path d="M{bx},{by} Q{bx+6},{by+22} {bx+14},{by+42} L{bx+28},{by+34} Q{bx+22},{by+14} {bx},{by} Z" fill="{L}" stroke="{k}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M{bx},{by} Q{bx+10},{by-34} {bx+34},{by-40} Q{bx+50},{by-38} {bx+40},{by-20} Q{bx+26},{by-4} {bx},{by} Z" fill="{L}" stroke="{k}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M{bx},{by} Q{bx+30},{by-14} {bx+52},{by-4} Q{bx+62},{by+8} {bx+46},{by+12} Q{bx+24},{by+16} {bx},{by} Z" fill="{L}" stroke="{k}" stroke-width="4" stroke-linejoin="round"/>'
            f'<circle cx="{bx}" cy="{by}" r="10" fill="{L}" stroke="{k}" stroke-width="4"/>'
            + margarida(bx + 34, by - 22, 5) + margarida(bx + 40, by - 2, 5))


BOCA = [1.0]  # escala da boca (maior em planos abertos, para a fala ficar bem marcada)


def boca_frente(x, y, abertura=None):
    """abertura None = calada (arquinho); 0..1 = falando (bolinha: 0 pequena, 1 grande)."""
    k = BOCA[0]
    if abertura is None:
        return f'<path d="M{x-12*k:.1f},{y-2} Q{x},{y+5*k:.1f} {x+12*k:.1f},{y-2}" fill="none" stroke="{C["boca"]}" stroke-width="{4.5*min(k,1.3):.1f}" stroke-linecap="round"/>'
    r = (3.5 + 6.5 * max(0.0, min(1.0, abertura))) * k
    return f'<circle cx="{x}" cy="{y+1}" r="{r:.1f}" fill="{C["boca"]}"/>'


def abertura_fala(t, palavras, emenda=0.35):
    """Abertura da boca no instante t (s). palavras = [(inicio, fim), ...] em ordem.
    Cada palavra faz a bolinha crescer e diminuir. Pausa curta (< emenda) = bolinha pequena.
    Pausa longa ou fim da fala = None (arquinho)."""
    for i, (ini, fim) in enumerate(palavras):
        if ini <= t < fim:
            return math.sin(math.pi * (t - ini) / (fim - ini))
        if i + 1 < len(palavras):
            prox = palavras[i + 1][0]
            if fim <= t < prox and prox - fim < emenda:
                return 0.0
    return None


def cabeca_frente_nova(x, y, expressao, abertura=None):
    s = []
    # cabelo: cachos grandes emoldurando o rosto
    s.append(f'<path d="M{x-66},{y-20} Q{x-84},{y+20} {x-62},{y+50} Q{x-34},{y+40} {x},{y+40} Q{x+34},{y+40} {x+62},{y+50} Q{x+84},{y+20} {x+66},{y-20} Q{x+40},{y-60} {x},{y-60} Q{x-40},{y-60} {x-66},{y-20} Z" fill="{C["cabelo"]}" stroke="#1A100A" stroke-width="3" stroke-linejoin="round"/>')
    for cx_, cy_ in [(-68, -6), (-72, 20), (-66, 40), (-52, 36), (68, -6), (72, 20), (66, 40), (52, 36), (-60, -28), (60, -28)]:
        s.append(f'<circle cx="{x+cx_}" cy="{y+cy_}" r="15" fill="{C["cabelo"]}" stroke="#1A100A" stroke-width="3"/>')
        s.append(f'<path d="M{x+cx_-6},{y+cy_-2} Q{x+cx_},{y+cy_-8} {x+cx_+6},{y+cy_-2}" fill="none" stroke="#4A3526" stroke-width="2.5" stroke-linecap="round"/>')
    # pescoço por cima do cabelo (cabelo fica para trás)
    s.append(f'<path d="M{x-27},{y+30} L{x-29},{y+88} L{x+29},{y+88} L{x+27},{y+30} Z" fill="{C["pele"]}"/><path d="M{x-27},{y+30} L{x-29},{y+88} M{x+27},{y+30} L{x+29},{y+88}" fill="none" stroke="{C["contorno"]}" stroke-width="{SW}" stroke-linecap="round"/>')
    s.append(f'<path d="M{x-27},{y+62} Q{x},{y+80} {x+27},{y+62} L{x+27},{y+40} L{x-27},{y+40} Z" fill="{C["pele_sombra"]}" opacity="0.5"/>')
    # rosto: testa reta, laterais retas, queixo arredondado
    s.append(f'<path d="M{x-50},{y-34} L{x+50},{y-34} L{x+51},{y+20} Q{x+48},{y+54} {x},{y+58} Q{x-48},{y+54} {x-51},{y+20} Z" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}" stroke-linejoin="round"/>')
    s.append(f'<ellipse cx="{x-4}" cy="{y-14}" rx="26" ry="10" fill="{C["pele_brilho"]}" opacity="0.35"/>')
    # sobrancelhas
    s.append(f'<path d="M{x-40},{y-17} Q{x-26},{y-28} {x-8},{y-20}" fill="none" stroke="#2D1D14" stroke-width="5" stroke-linecap="round"/>')
    s.append(f'<path d="M{x+40},{y-17} Q{x+26},{y-28} {x+8},{y-20}" fill="none" stroke="#2D1D14" stroke-width="5" stroke-linecap="round"/>')
    # olhos
    for ex in (-22, 22):
        if expressao == "satisfeita":
            s.append(f'<path d="M{x+ex-10},{y+2} Q{x+ex},{y-10} {x+ex+10},{y+2}" fill="none" stroke="{C["olho"]}" stroke-width="5" stroke-linecap="round"/>')
        else:
            s.append(f'<path d="M{x+ex-13},{y-8} Q{x+ex},{y-14} {x+ex+13},{y-8}" fill="none" stroke="#4A2010" stroke-width="3" stroke-linecap="round"/>')
            s.append(f'<ellipse cx="{x+ex}" cy="{y+2}" rx="9.5" ry="13" fill="{C["olho"]}"/>')
            s.append(f'<circle cx="{x+ex-3}" cy="{y-4}" r="3.6" fill="#FFFFFF"/><circle cx="{x+ex+3}" cy="{y+8}" r="1.8" fill="#FFFFFF"/>')
    # blush e nariz
    s.append(f'<ellipse cx="{x-34}" cy="{y+26}" rx="14" ry="10" fill="{C["blush"]}" opacity="0.85"/>')
    s.append(f'<ellipse cx="{x+34}" cy="{y+26}" rx="14" ry="10" fill="{C["blush"]}" opacity="0.85"/>')
    s.append(f'<path d="M{x-9},{y+22} Q{x-10},{y+30} {x-2},{y+30} L{x+2},{y+30} Q{x+10},{y+30} {x+9},{y+22}" fill="none" stroke="{C["contorno"]}" stroke-width="3" stroke-linecap="round"/>')
    # boca: calada = só um arquinho; falando = bolinha que cresce e diminui (SEM sorriso aberto, SEM dentes)
    s.append(boca_frente(x, y + 42, abertura))
    # argolas sobre o cabelo, na altura do queixo-bochecha
    s.append(argola(x - 62, y + 30, 15) + argola(x + 62, y + 30, 15))
    # lenço (bandana) na testa + margaridas
    s.append(f'<path d="M{x-56},{y-30} Q{x-62},{y-72} {x},{y-76} Q{x+62},{y-72} {x+56},{y-34} Q{x},{y-42} {x-56},{y-30} Z" fill="{C["lenco"]}" stroke="{C["contorno_lenco"]}" stroke-width="{SW}" stroke-linejoin="round"/>')
    s.append(f'<path d="M{x-44},{y-44} Q{x-30},{y-58} {x-10},{y-60} M{x+12},{y-60} Q{x+34},{y-58} {x+46},{y-44}" fill="none" stroke="{C["lenco_sombra"]}" stroke-width="3"/>')
    for mx, my in [(x-38, y-50), (x-20, y-60), (x+2, y-56), (x+24, y-60), (x+38, y-48), (x-10, y-46), (x+14, y-46), (x-30, y-38), (x+30, y-38)]:
        s.append(margarida(mx, my, 6))
    s.append(laco_frente(x + 40, y - 62))
    return "".join(s)


def mao_frente(x, y, a, cores, dir=1, modo="ambos"):
    return mao_real(x, y, a, cores, dir, modo)


def _frente_nova(p, expressao, abertura=None):
    hx, hy = 200, 505
    s = [_perna_frente(hx - 50, hy - 6, p["perna_e"], False, "e"),
         _perna_frente(hx + 50, hy - 6, -p["perna_d"], False, "d")]
    tr = (
        f'<path d="M-32,-270 L-36,-196 L36,-196 L32,-270 Z" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
        f'<path d="M-30,-250 Q0,-226 30,-250 L32,-270 L-32,-270 Z" fill="{C["pele_sombra"]}" opacity="0.5"/>'
        # pescoço e regata amarela, decote em V, alças com viés branco
        f'<path d="M-72,-40 Q-80,-130 -76,-190 Q-66,-210 -40,-214 L40,-214 Q66,-210 76,-190 Q80,-130 72,-40 Z" fill="{C["regata"]}" stroke="{C["contorno_regata"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
        f'<path d="M-66,-44 Q-72,-130 -70,-186 Q-52,-120 -50,-44 Z" fill="{C["regata_sombra"]}"/>'
        f'<path d="M-24,-212 Q0,-150 24,-212 Z" fill="{C["pele"]}"/>'
        f'<path d="M-40,-214 L-52,-130 Q-50,-96 -72,-82" fill="none" stroke="{C["vies"]}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M40,-214 L52,-130 Q50,-96 72,-82" fill="none" stroke="{C["vies"]}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M-40,-214 Q-30,-170 0,-150 Q30,-170 40,-214" fill="none" stroke="{C["vies"]}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M-50,-100 Q0,-84 50,-100" fill="none" stroke="{C["regata_sombra"]}" stroke-width="3"/>'
        f'<ellipse cx="-30" cy="-168" rx="8" ry="16" fill="{C["regata_brilho"]}"/>')
    s.append(short_frente(hx, hy, False))
    s.append(f'<g transform="translate({hx},{hy}) scale(1.22,1)">{tr}</g>')
    if _ROUPA[0] == "vestido":
        s.append(saia_frente(hx, hy))
    cores = (C["pele"], C["pele_sombra"], C["pele_brilho"])
    for lado, sx, sgn in (("e", hx - 96, -1), ("d", hx + 96, 1)):
        o = p["ombro_" + lado] * sgn
        c = max(-120, min(150, p["cotovelo_" + lado])) * sgn
        sy = hy - 178
        ex, ey = _pt(sx, sy, o, 118)
        hx2, hy2 = _pt(ex, ey, o + c, 108)
        for m in ("c", "s", "l"):
            s.append(peca(ex, ey, o + c, 108, *ANTEBRACO, cores, brilhos=((0.35, 0.4),), extra_dentro=MUS_ANT, modo=m))
            s.append(mao_frente(hx2, hy2, o + c, cores, -sgn, modo=m))
            s.append(peca(sx, sy, o, 118, *BRACO, cores, brilhos=((0.08, 0.06), (0.5, 0.45)), extra_dentro=MUS_BRACO, modo=m))
    s.append(f'<g transform="translate({hx},{hy - 318}) scale(1.3)">{cabeca_frente_nova(0, 0, expressao, abertura)}</g>')
    if _ROUPA[0] == "vestido":
        s.append(colar(hx, hy - 212))
    return f'<g transform="translate(0,{_dy_chao(p, hy):.2f})">' + "".join(s) + '</g>'


def tia_svg(vista="lado", pose=None, expressao="feliz", fundo=None, tamanho=(600, 900), abertura=None, roupa="regata"):
    """roupa: "regata" (padrão) ou "vestido" (vestido evasê verde-esmeralda com alças e cinto dourados, colar e sapatilha dourada)."""
    if roupa == "vestido":
        antigo = dict(C)
        C.update(VESTIDO); _ROUPA[0] = "vestido"
        try:
            out = tia_svg(vista, pose, expressao, fundo, tamanho, abertura)
        finally:
            C.clear(); C.update(antigo); _ROUPA[0] = "regata"
        return out.replace("#2A2A38", "#0E6650")
    base = POSE_LADO if vista == "lado" else POSE_FRENTE
    if pose == "andando":
        pose = POSE_LADO_ANDANDO
    p = dict(base, **(pose or {}))
    if abertura is None and expressao == "falando":
        abertura = 1.0
    corpo = (_lado(p, expressao, abertura) if vista == "lado" else _frente_nova(p, expressao, abertura) if vista == "frente"
             else _frente_costas(p, expressao, True))
    bg = f'<rect x="-100" width="600" height="900" fill="{fundo}"/>' if fundo else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-100 0 600 900" width="{tamanho[0]}" height="{tamanho[1]}">'
            f'{bg}<ellipse cx="200" cy="{CHAO}" rx="120" ry="12" fill="#000" opacity="0.18"/>'
            f'<g stroke-linecap="round">{corpo}</g></svg>')


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for v in ("lado", "frente", "costas"):
        open(f"{out}/tia_{v}.svg", "w").write(tia_svg(v, fundo="#2A66D6"))
