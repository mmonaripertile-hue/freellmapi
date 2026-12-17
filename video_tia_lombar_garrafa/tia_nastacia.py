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


def peca(x, y, a, L, frente, tras, cores, extra_dentro="", brilhos=((0.42, 0.22), )):
    """Peça inflada: sombra no lado de trás, cor principal, brilhos longos, contorno escuro."""
    cor, sombra, brilho = cores
    d = _forma(L, frente, tras)
    d_luz = _forma(L, frente, lambda t: tras(t) * 0.45)
    cid = _uid("c")
    w = (frente(0.4) + tras(0.4))
    s = [f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.1f})">',
         f'<clipPath id="{cid}"><path d="{d}"/></clipPath>',
         f'<path d="{d}" fill="{sombra}"/>',
         f'<g clip-path="url(#{cid})"><path d="{d_luz}" fill="{cor}"/>']
    for pos, comp in brilhos:
        s.append(f'<ellipse cx="{frente(pos)*0.42:.1f}" cy="{L*pos:.1f}" rx="{max(3, w*0.07):.1f}" ry="{L*comp/2:.1f}" fill="{brilho}" opacity="0.9"/>')
    s.append(extra_dentro + '</g>')
    s.append(f'<path d="{d}" fill="none" stroke="{C["contorno"]}" stroke-width="{SW}" stroke-linejoin="round"/></g>')
    return "".join(s)


# ---------------- PERFIS DAS PEÇAS (meia-largura frente/trás) ----------------
# braço: topo largo arredondado (ombro) afinando até o cotovelo
BRACO = (lambda t: _lerp(38, 25, t ** 0.8), lambda t: _lerp(38, 26, t ** 0.8))
# antebraço: leve barriga perto do cotovelo, afina até o pulso
ANTEBRACO = (lambda t: 25 + 4 * math.sin(math.pi * min(1, t * 1.6)) * (1 - t) - 7 * t,
             lambda t: 25 + 3 * math.sin(math.pi * min(1, t * 1.6)) * (1 - t) - 7 * t)
# coxa: gota grossa no quadril afinando até o joelho
COXA = (lambda t: _lerp(64, 36, t ** 1.1) + 8 * math.sin(math.pi * t) * (1 - t),
        lambda t: _lerp(62, 34, t ** 1.2))
# canela: joelho arredondado, panturrilha grande atrás (fica na parte de cima), afina no tornozelo
CANELA = (lambda t: _lerp(34, 19, t),
          lambda t: _lerp(34, 19, t) + 26 * math.sin(math.pi * min(1, t / 0.75)) * (1 - t * 0.6))
SHORT_ATE = 0.47  # o short cobre a coxa até quase a metade


def mao(x, y, a, cores):
    """Punho fechado: oval pequeno, só um pouco mais largo que o pulso."""
    cor, sombra, brilho = cores
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.1f})">'
            f'<ellipse cx="0" cy="10" rx="22" ry="24" fill="{sombra}" stroke="{C["contorno"]}" stroke-width="{SW}"/>'
            f'<ellipse cx="4" cy="8" rx="14" ry="18" fill="{cor}"/>'
            f'<ellipse cx="5" cy="4" rx="4" ry="6" fill="{brilho}" opacity="0.9"/></g>')


def braco(x, y, ombro, cotovelo, atras=False):
    cores = (C["pele_tras"], C["pele_tras_sombra"], C["pele_tras_brilho"]) if atras else (C["pele"], C["pele_sombra"], C["pele_brilho"])
    ex, ey = _pt(x, y, ombro, 118)
    fa = ombro + cotovelo
    hx, hy = _pt(ex, ey, fa, 108)
    return (peca(ex, ey, fa, 108, *ANTEBRACO, cores, brilhos=((0.35, 0.4),)) +
            mao(hx, hy, fa, cores) +
            peca(x, y, ombro, 118, *BRACO, cores, brilhos=((0.08, 0.06), (0.5, 0.45))))


def tenis_lado(x, y, inc):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({-inc:.1f})">'
            f'<path d="M-24,-14 Q-34,2 -30,18 L66,20 Q78,18 72,6 Q62,-6 40,-8 Q20,-12 8,-20 Z" fill="{C["tenis"]}" stroke="{C["contorno_tenis"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
            f'<path d="M-29,13 L72,15" stroke="{C["sola"]}" stroke-width="8" stroke-linecap="round"/>'
            f'<path d="M4,4 L44,-4" stroke="{C["tenis_risco"]}" stroke-width="6" stroke-linecap="round"/></g>')


def perna(x, y, coxa, joelho, atras=False, pe=None):
    joelho = min(joelho, 0)  # joelho só dobra para trás
    cores = (C["pele_tras"], C["pele_tras_sombra"], C["pele_tras_brilho"]) if atras else (C["pele"], C["pele_sombra"], C["pele_brilho"])
    kx, ky = _pt(x, y, coxa, 165)
    ca = coxa + joelho
    ax, ay = _pt(kx, ky, ca, 160)
    L = 165
    short = (f'<rect x="-80" y="-80" width="160" height="{80 + L*SHORT_ATE:.0f}" fill="{C["short"]}"/>'
             f'<ellipse cx="-14" cy="{L*0.22:.0f}" rx="7" ry="26" fill="{C["short_luz"]}"/>'
             f'<path d="M-6,-40 L22,{L*SHORT_ATE:.0f}" stroke="{C["faixa"]}" stroke-width="10"/>'
             f'<path d="M-80,{L*SHORT_ATE+4:.0f} L80,{L*SHORT_ATE-6:.0f}" stroke="{C["contorno_short"]}" stroke-width="5"/>')
    return (peca(kx, ky, ca, 160, *CANELA, cores, brilhos=((0.3, 0.3), (0.72, 0.2))) +
            tenis_lado(ax, ay, max(-20, min(20, ca * 0.35)) if pe is None else pe) +  # ADAPTAÇÃO: pe = pé flexionado (ponta para cima)
            peca(x, y, coxa, L, *COXA, cores, extra_dentro=short, brilhos=((0.72, 0.28),)))


# ---------------- CABEÇA ----------------
def olho(x, y, expressao):
    if expressao == "satisfeita":
        return f'<path d="M{x-10},{y+3} Q{x},{y-8} {x+10},{y+3}" fill="none" stroke="{C["olho"]}" stroke-width="5" stroke-linecap="round"/>'
    return (f'<ellipse cx="{x}" cy="{y}" rx="7" ry="10" fill="{C["olho"]}"/>'
            f'<circle cx="{x+2}" cy="{y-4}" r="3" fill="#FFFFFF"/>')


def boca(x, y, expressao, w=10, abertura=None):
    if abertura is not None:  # ADAPTAÇÃO: boca de perfil = bolinha que cresce e diminui no ritmo da fala
        a = max(0.0, min(1.0, abertura))
        return f'<circle cx="{x-1}" cy="{y+1}" r="{2.6 + 4.2*a:.1f}" fill="{C["boca"]}"/>'
    if expressao == "falando":
        return f'<ellipse cx="{x}" cy="{y+2}" rx="6" ry="8" fill="{C["boca"]}"/>'
    return f'<path d="M{x-w},{y} Q{x-2},{y+9} {x+w*0.6},{y-3}" fill="none" stroke="{C["boca"]}" stroke-width="4.5" stroke-linecap="round"/>'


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
    s.append(boca(x + 42, y + 34, expressao, abertura=abertura))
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
POSE_LADO = dict(tronco=6, coxa_f=22, joelho_f=-10, coxa_t=-12, joelho_t=-26,
                 ombro_f=14, cotovelo_f=95, ombro_t=-22, cotovelo_t=45)
POSE_FRENTE = dict(ombro_e=8, cotovelo_e=0, ombro_d=8, cotovelo_d=0, perna_e=3, perna_d=3)


def _lado(p, expressao, abertura=None):
    hx, hy = 200, 505
    tr = p["tronco"]
    sx, sy = _pt(hx, hy, 180 - tr, 200)
    s = [braco(sx - 6, sy + 4, p["ombro_t"], p["cotovelo_t"], atras=True),
         perna(hx - 4, hy - 6, p["coxa_t"], p["joelho_t"], atras=True, pe=p.get("pe_t"))]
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
        # cós do short
        f'<path d="M-48,-46 Q0,-36 48,-46 L48,-34 Q0,-26 -48,-34 Z" fill="#2A2A38" stroke="{C["contorno_short"]}" stroke-width="4"/>'
    )
    s.append(f'<g transform="translate({hx},{hy}) rotate({tr}) scale(1.35,1)">{tronco}</g>')
    # quadril/short: glúteo arredondado e proporcional (sem "morro"), desenhado antes da coxa da frente
    quadril = (f'<path d="M-44,-46 L42,-46 Q50,-12 44,20 Q22,32 0,30 Q-26,32 -44,22 Q-58,4 -54,-22 Q-52,-38 -44,-46 Z" '
               f'fill="{C["short"]}" stroke="{C["contorno_short"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
               f'<ellipse cx="-36" cy="-8" rx="6" ry="15" fill="{C["short_luz"]}"/>'
               f'<path d="M6,-40 L10,26" stroke="{C["faixa"]}" stroke-width="10"/>'
               f'<path d="M-46,-48 Q0,-38 44,-48 L44,-36 Q0,-28 -46,-36 Z" fill="#2A2A38" stroke="{C["contorno_short"]}" stroke-width="4"/>')
    s.append(f'<g transform="translate({hx},{hy}) rotate({tr}) scale(1.3,1)">{quadril}</g>')
    # coxa da frente encaixa logo abaixo do cós (não sobe acima do quadril)
    s.append(perna(hx + 10, hy + 6, p["coxa_f"], p["joelho_f"], pe=p.get("pe_f")))
    nx, ny = _pt(hx, hy, 180 - tr, 318)
    s.append(f'<g transform="translate({nx+4:.1f},{ny:.1f}) scale(1.3)">{cabeca_lado(0, 0, expressao, abertura)}</g>')
    s.append(braco(sx + 4, sy + 8, p["ombro_f"], p["cotovelo_f"]))
    return "".join(s)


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
    short = (f'<rect x="-90" y="-80" width="180" height="{80 + L*SHORT_ATE:.0f}" fill="{C["short"]}"/>'
             f'<rect x="{-66 if lado == "e" else 52}" y="-80" width="14" height="{80 + L*SHORT_ATE:.0f}" fill="{C["faixa"]}"/>'
             f'<path d="M-80,{L*SHORT_ATE:.0f} L80,{L*SHORT_ATE:.0f}" stroke="{C["contorno_short"]}" stroke-width="5"/>')
    if costas:
        t = (f'<path d="M-24,-12 Q-30,16 0,22 Q30,16 24,-12 Q0,-20 -24,-12 Z" fill="{C["tenis"]}" stroke="{C["contorno_tenis"]}" stroke-width="{SW}"/>'
             f'<path d="M-26,12 Q0,22 26,12" fill="none" stroke="{C["sola"]}" stroke-width="7"/>'
             f'<path d="M-10,2 L10,2" stroke="{C["tenis_risco"]}" stroke-width="5" stroke-linecap="round"/>')
    else:
        dd = -1 if lado == "e" else 1
        t = (f'<path d="M-26,-10 Q-32,22 0,26 Q32,22 26,-10 Q0,-22 -26,-10 Z" fill="{C["tenis"]}" stroke="{C["contorno_tenis"]}" stroke-width="{SW}"/>'
             f'<path d="M-28,16 Q0,26 28,16" fill="none" stroke="{C["sola"]}" stroke-width="7"/>'
             f'<path d="M{dd*4},2 L{dd*22},-4" stroke="{C["tenis_risco"]}" stroke-width="5" stroke-linecap="round"/>')
    return (peca(kx, ky, sa, 160, fr, tr, cores, brilhos=((0.3, 0.3), (0.72, 0.2))) +
            f'<g transform="translate({ax:.1f},{ay+6:.1f})">{t}</g>' +
            peca(x, y, ang, L, coxa_lat, coxa_lat, cores, extra_dentro=short, brilhos=((0.72, 0.26),)))


def _frente_costas(p, expressao, costas):
    hx, hy = 200, 505
    s = [_perna_frente(hx - 50, hy - 6, p["perna_e"], costas, "e"),
         _perna_frente(hx + 50, hy - 6, -p["perna_d"], costas, "d")]
    tr = (f'<path d="M-10,-262 L-12,-196 L12,-196 L10,-262 Z" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}"/>'
          f'<path d="M-84,-44 L84,-44 Q92,0 80,30 L-80,30 Q-92,0 -84,-44 Z" fill="{C["short"]}" stroke="{C["contorno_short"]}" stroke-width="{SW}"/>'
          f'<path d="M-82,-40 L-88,26 M82,-40 L88,26" stroke="{C["faixa"]}" stroke-width="12"/>'
          f'<path d="M-72,-40 Q-80,-130 -78,-190 Q-70,-212 -40,-214 L40,-214 Q70,-212 78,-190 Q80,-130 72,-40 Z" '
          f'fill="{C["regata"]}" stroke="{C["contorno_regata"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
          f'<path d="M-66,-44 Q-72,-130 -70,-186 Q-52,-120 -50,-44 Z" fill="{C["regata_sombra"]}"/>'
          f'<path d="M-86,-46 Q0,-36 86,-46 L86,-34 Q0,-26 -86,-34 Z" fill="#2A2A38" stroke="{C["contorno_short"]}" stroke-width="4"/>')
    if costas:
        tr += (f'<path d="M-30,-214 Q-4,-176 0,-140 Q4,-176 30,-214 Z" fill="{C["pele"]}" stroke="{C["vies"]}" stroke-width="7" stroke-linejoin="round"/>'
               f'<path d="M0,-130 L0,-52" stroke="{C["regata_sombra"]}" stroke-width="4"/>'
               f'<path d="M0,-22 L0,28" stroke="#33334A" stroke-width="4"/>')
    else:
        tr += (f'<path d="M-30,-214 Q0,-172 30,-214 Z" fill="{C["pele"]}" stroke="{C["vies"]}" stroke-width="7" stroke-linejoin="round"/>'
               f'<path d="M-50,-150 Q-26,-128 -4,-148 M4,-148 Q26,-128 50,-150" fill="none" stroke="{C["regata_sombra"]}" stroke-width="4"/>'
               f'<ellipse cx="-30" cy="-168" rx="8" ry="16" fill="{C["regata_brilho"]}"/>')
    tr += (f'<path d="M-46,-214 L-62,-206" stroke="{C["vies"]}" stroke-width="8" stroke-linecap="round"/>'
           f'<path d="M46,-214 L62,-206" stroke="{C["vies"]}" stroke-width="8" stroke-linecap="round"/>')
    s.append(f'<g transform="translate({hx},{hy}) scale(1.22,1)">{tr}</g>')
    cores = (C["pele"], C["pele_sombra"], C["pele_brilho"])
    for lado, sx, sgn in (("e", hx - 102, -1), ("d", hx + 102, 1)):
        # ombro + = abre o braço para fora/para cima (90 = horizontal, 170 = para o alto)
        # cotovelo + = antebraço sobe por fora (pose de bíceps); cotovelo - = cruza para dentro (mão na barriga)
        o = p["ombro_" + lado] * sgn
        c = max(-120, min(150, p["cotovelo_" + lado])) * sgn
        sy = hy - 196
        ex, ey = _pt(sx, sy, o, 118)
        hx2, hy2 = _pt(ex, ey, o + c, 108)
        s.append(peca(ex, ey, o + c, 108, *ANTEBRACO, cores, brilhos=((0.35, 0.4),)))
        s.append(mao(hx2, hy2, o + c, cores))
        s.append(peca(sx, sy, o, 118, *BRACO, cores, brilhos=((0.08, 0.06), (0.5, 0.45))))
    s.append(f'<g transform="translate({hx},{hy - 318}) scale(1.3)">{cabeca_frente(0, 0, expressao, costas)}</g>')
    return "".join(s)


# ---------------- VISTA DE FRENTE (Tia do vídeo, rosto com sobrancelhas; boca em arquinho/bolinha) ----------------
def laco_frente(bx, by):
    """Laço do lenço no topo, lado direito da tela (esquerdo dela): duas alças para cima/direita + nó + ponta caída."""
    L, S, k = C["lenco"], C["lenco_sombra"], C["contorno_lenco"]
    return (f'<path d="M{bx},{by} Q{bx+6},{by+22} {bx+14},{by+42} L{bx+28},{by+34} Q{bx+22},{by+14} {bx},{by} Z" fill="{L}" stroke="{k}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M{bx},{by} Q{bx+10},{by-34} {bx+34},{by-40} Q{bx+50},{by-38} {bx+40},{by-20} Q{bx+26},{by-4} {bx},{by} Z" fill="{L}" stroke="{k}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M{bx},{by} Q{bx+30},{by-14} {bx+52},{by-4} Q{bx+62},{by+8} {bx+46},{by+12} Q{bx+24},{by+16} {bx},{by} Z" fill="{L}" stroke="{k}" stroke-width="4" stroke-linejoin="round"/>'
            f'<circle cx="{bx}" cy="{by}" r="10" fill="{L}" stroke="{k}" stroke-width="4"/>'
            + margarida(bx + 34, by - 22, 5) + margarida(bx + 40, by - 2, 5))


def boca_frente(x, y, abertura=None):
    """abertura None = calada (arquinho); 0..1 = falando (bolinha: 0 pequena, 1 grande)."""
    if abertura is None:
        return f'<path d="M{x-12},{y-2} Q{x},{y+5} {x+12},{y-2}" fill="none" stroke="{C["boca"]}" stroke-width="4.5" stroke-linecap="round"/>'
    r = 3.5 + 6.5 * max(0.0, min(1.0, abertura))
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
    # pescoço por cima do cabelo (cabelo fica para trás, sem cortar o pescoço)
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


def mao_frente(x, y, a, cores):
    """Punho fechado de frente: oval com 3 linhas de dedos e polegar (como no vídeo)."""
    cor, sombra, brilho = cores
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.1f})">'
            f'<ellipse cx="0" cy="12" rx="23" ry="25" fill="{sombra}" stroke="{C["contorno"]}" stroke-width="{SW}"/>'
            f'<ellipse cx="3" cy="10" rx="15" ry="19" fill="{cor}"/>'
            f'<path d="M-14,2 L14,2 M-15,13 L15,13 M-13,24 L13,24" stroke="{C["contorno"]}" stroke-width="2.5" stroke-linecap="round"/>'
            f'<ellipse cx="6" cy="4" rx="4" ry="6" fill="{brilho}" opacity="0.9"/></g>')


def _frente_nova(p, expressao, abertura=None):
    hx, hy = 200, 505
    s = [_perna_frente(hx - 50, hy - 6, p["perna_e"], False, "e"),
         _perna_frente(hx + 50, hy - 6, -p["perna_d"], False, "d")]
    tr = (
        f'<path d="M-32,-270 L-36,-196 L36,-196 L32,-270 Z" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
        f'<path d="M-30,-250 Q0,-226 30,-250 L32,-270 L-32,-270 Z" fill="{C["pele_sombra"]}" opacity="0.5"/>'
        # shorts: cós cinza-escuro com friso dourado, faixas vermelhas laterais
        f'<path d="M-84,-44 L84,-44 Q94,0 82,34 L-82,34 Q-94,0 -84,-44 Z" fill="{C["short"]}" stroke="{C["contorno_short"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
        f'<path d="M-80,-36 Q-90,0 -80,30 M80,-36 Q90,0 80,30" fill="none" stroke="{C["faixa"]}" stroke-width="11"/>'
        f'<ellipse cx="-26" cy="0" rx="14" ry="22" fill="{C["short_luz"]}" opacity="0.7"/><ellipse cx="26" cy="0" rx="14" ry="22" fill="{C["short_luz"]}" opacity="0.7"/>'
        f'<path d="M-84,-48 Q0,-38 84,-48 L84,-30 Q0,-22 -84,-30 Z" fill="#2A2A38" stroke="{C["contorno_short"]}" stroke-width="4"/>'
        f'<path d="M-82,-30 Q0,-22 82,-30" fill="none" stroke="#9A7A12" stroke-width="3"/>'
        # pescoço e regata amarela, decote em V, alças com viés branco
        f'<path d="M-72,-40 Q-80,-130 -76,-190 Q-66,-210 -40,-214 L40,-214 Q66,-210 76,-190 Q80,-130 72,-40 Z" fill="{C["regata"]}" stroke="{C["contorno_regata"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
        f'<path d="M-66,-44 Q-72,-130 -70,-186 Q-52,-120 -50,-44 Z" fill="{C["regata_sombra"]}"/>'
        f'<path d="M-24,-212 Q0,-150 24,-212 Z" fill="{C["pele"]}"/>'
        f'<path d="M-40,-214 L-52,-130 Q-50,-96 -72,-82" fill="none" stroke="{C["vies"]}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M40,-214 L52,-130 Q50,-96 72,-82" fill="none" stroke="{C["vies"]}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M-40,-214 Q-30,-170 0,-150 Q30,-170 40,-214" fill="none" stroke="{C["vies"]}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M-50,-100 Q0,-84 50,-100" fill="none" stroke="{C["regata_sombra"]}" stroke-width="3"/>'
        f'<ellipse cx="-30" cy="-168" rx="8" ry="16" fill="{C["regata_brilho"]}"/>')
    s.append(f'<g transform="translate({hx},{hy}) scale(1.22,1)">{tr}</g>')
    cores = (C["pele"], C["pele_sombra"], C["pele_brilho"])
    for lado, sx, sgn in (("e", hx - 102, -1), ("d", hx + 102, 1)):
        o = p["ombro_" + lado] * sgn
        c = max(-120, min(150, p["cotovelo_" + lado])) * sgn
        sy = hy - 196
        ex, ey = _pt(sx, sy, o, 118)
        hx2, hy2 = _pt(ex, ey, o + c, 108)
        s.append(peca(ex, ey, o + c, 108, *ANTEBRACO, cores, brilhos=((0.35, 0.4),)))
        s.append(mao_frente(hx2, hy2, o + c, cores))
        s.append(peca(sx, sy, o, 118, *BRACO, cores, brilhos=((0.08, 0.06), (0.5, 0.45))))
    s.append(f'<g transform="translate({hx},{hy - 318}) scale(1.3)">{cabeca_frente_nova(0, 0, expressao, abertura)}</g>')
    return "".join(s)



# ---------------- VISTA DE CIMA (ADAPTAÇÃO: câmera bem em cima, ela sentada no chão) ----------------
# Mesma Tia, mesmas peças infladas, cores e acabamento. Ela olha para o alto da tela: pernas para a
# frente (para cima), cabeça embaixo. Do alto aparecem o topo do lenço, os ombros largos, o colo,
# um joelho dobrado com as duas mãos apoiadas e a perna esticada no chão, que abre para o lado.
POSE_CIMA = dict(abre=0.0, sobe=0.0, respira=0.0)


def _tenis_cima(x, y, a, deitado):
    """tênis visto de cima. deitado = pé apoiado no chão (comprido); senão ponta para cima (curto)."""
    ry = 46 if deitado else 24
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({-a:.1f})">'
            f'<ellipse cx="0" cy="{ry*0.6:.1f}" rx="26" ry="{ry:.1f}" fill="{C["sola"]}" transform="translate(0,4)"/>'
            f'<ellipse cx="0" cy="{ry*0.6:.1f}" rx="25" ry="{ry:.1f}" fill="{C["tenis"]}" stroke="{C["contorno_tenis"]}" stroke-width="{SW}"/>'
            + (f'<path d="M-9,{ry*0.35:.1f} L9,{ry*0.35:.1f} M-9,{ry*0.6:.1f} L9,{ry*0.6:.1f} M-9,{ry*0.85:.1f} L9,{ry*0.85:.1f}" stroke="{C["contorno_tenis"]}" stroke-width="3" stroke-linecap="round"/>' if deitado else
               f'<ellipse cx="0" cy="{ry*0.6:.1f}" rx="13" ry="{ry*0.5:.1f}" fill="{C["sola"]}" opacity="0.6"/>')
            + f'<path d="M17,{ry*0.2:.1f} L20,{ry*1.0:.1f}" stroke="{C["tenis_risco"]}" stroke-width="5" stroke-linecap="round"/></g>')


def _short_cima(L, fora):
    return (f'<rect x="-100" y="-80" width="200" height="{80 + L*0.42:.0f}" fill="{C["short"]}"/>'
            f'<rect x="{-66 if fora > 0 else 52}" y="-80" width="14" height="{80 + L*0.42:.0f}" fill="{C["faixa"]}"/>'
            f'<path d="M-90,{L*0.42:.0f} L90,{L*0.42:.0f}" stroke="{C["contorno_short"]}" stroke-width="5"/>')


def _ik_cima(sx, sy, tx, ty, fora, L1=118, L2=108):
    dx, dy = tx - sx, ty - sy
    d = max(abs(L1 - L2) + 1, min(math.hypot(dx, dy), L1 + L2 - 1))
    base = math.degrees(math.atan2(dx, dy))
    a1 = math.degrees(math.acos((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)))
    best = None
    for sgn in (1, -1):
        o = base + sgn * a1
        ex, ey = _pt(sx, sy, o, L1)
        if best is None or (ex - sx) * fora > (best[1] - sx) * fora:
            best = (o, ex, ey)
    o, ex, ey = best
    return o, math.degrees(math.atan2(tx - ex, ty - ey))


def _cima(p, expressao=None, abertura=None):
    hx, hy = 200, 560
    ab, sobe, rs = p["abre"], p["sobe"], p["respira"]
    cores = (C["pele"], C["pele_sombra"], C["pele_brilho"])
    s = []
    # sombra do corpo no chão
    s.append(f'<ellipse cx="{hx+8}" cy="{hy+30}" rx="150" ry="120" fill="#000" opacity="0.16"/>')
    # ---- perna esticada (direita da tela): no chão, para a frente; abre para fora por cima da garrafa
    jx, jy = hx + 50, hy - 40
    a = 180 - ab
    mx, my = _pt(jx, jy, a, 170)
    s.append(f'<ellipse cx="{mx + 14*sobe:.1f}" cy="{my + 18*sobe:.1f}" rx="40" ry="180" transform="rotate({-a:.1f},{mx + 14*sobe:.1f},{my + 18*sobe:.1f})" fill="#000" opacity="{0.14 + 0.14*sobe:.2f}"/>')
    kx, ky = _pt(jx, jy, a, 165)
    axx, ayy = _pt(kx, ky, a, 160)
    canela = (lambda t: _lerp(31, 19, t) + 4 * math.sin(math.pi * min(1, t / 0.75)) * (1 - t),) * 2
    coxa = (lambda t: _lerp(62, 35, t ** 1.1),) * 2
    perna = (peca(kx, ky, a, 160, *canela, cores, brilhos=((0.35, 0.35),)) +
             _tenis_cima(axx, ayy - 4, a + 180, False) +
             peca(jx, jy, a, 165, *coxa, cores, extra_dentro=_short_cima(165, 1), brilhos=((0.72, 0.26),)))
    g = 1 + 0.07 * sobe  # subindo: fica mais perto da câmera
    s.append(f'<g transform="translate({jx},{jy}) scale({g:.3f}) translate({-jx},{-jy})">{perna}</g>')
    # ---- perna dobrada (esquerda da tela): coxa sobe para a câmera, pé apoiado logo à frente do joelho
    bx, by = hx - 50, hy - 40
    knx, kny = _pt(bx, by, 181, 132)
    s.append(_tenis_cima(knx - 2, kny - 70, 0, True))
    # quadril / short visto de cima (embaixo do tronco)
    s.append(f'<path d="M{hx-108},{hy-50} Q{hx-118},{hy+20} {hx-92},{hy+40} L{hx+92},{hy+40} Q{hx+118},{hy+20} {hx+108},{hy-50} Q{hx},{hy-86} {hx-108},{hy-50} Z" '
             f'fill="{C["short"]}" stroke="{C["contorno_short"]}" stroke-width="{SW}" stroke-linejoin="round"/>'
             f'<path d="M{hx-104},{hy-40} L{hx-100},{hy+30} M{hx+104},{hy-40} L{hx+100},{hy+30}" stroke="{C["faixa"]}" stroke-width="12"/>')
    s.append(peca(bx, by, 181, 132, lambda t: _lerp(68, 44, t), lambda t: _lerp(68, 44, t), cores,
                  extra_dentro=_short_cima(132, -1), brilhos=((0.68, 0.3),)))
    # ---- tronco: ombros largos e o colo da regata aparecendo à frente da cabeça
    ts = 1 + 0.012 * rs
    tronco = (f'<ellipse cx="0" cy="0" rx="134" ry="64" fill="{C["regata"]}" stroke="{C["contorno_regata"]}" stroke-width="{SW}"/>'
              f'<path d="M-128,14 Q0,96 128,14 Q70,60 0,62 Q-70,60 -128,14 Z" fill="{C["regata_sombra"]}"/>'
              f'<path d="M-60,-56 Q0,-80 60,-56 Q30,-40 0,-38 Q-30,-40 -60,-56 Z" fill="{C["pele"]}" stroke="{C["vies"]}" stroke-width="7" stroke-linejoin="round"/>'
              f'<ellipse cx="-46" cy="-30" rx="30" ry="9" fill="{C["regata_brilho"]}"/>'
              f'<path d="M-84,-46 Q-92,0 -80,48 M84,-46 Q92,0 80,48" fill="none" stroke="{C["vies"]}" stroke-width="9" stroke-linecap="round"/>')
    s.append(f'<g transform="translate({hx},{hy+36}) scale({ts:.4f})">{tronco}</g>')
    # ---- cabeça vista do alto: topo do lenço com margaridas, cachos atrás, laço do lado esquerdo dela
    cx, cy = hx, hy + 84
    for dx, dy in ((-44, 62), (0, 74), (44, 62), (-68, 34), (68, 34)):
        s.append(f'<circle cx="{cx+dx}" cy="{cy+dy}" r="18" fill="{C["cabelo"]}" stroke="#1A100A" stroke-width="3"/>')
    s.append(laco(cx - 64, cy + 40, -1))
    for dx in (-76, 76):
        s.append(f'<ellipse cx="{cx+dx}" cy="{cy-2}" rx="12" ry="16" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}"/>')
        s.append(f'<ellipse cx="{cx+dx*1.1:.1f}" cy="{cy+12}" rx="6" ry="17" fill="none" stroke="{C["contorno_ouro"]}" stroke-width="8"/>'
                 f'<ellipse cx="{cx+dx*1.1:.1f}" cy="{cy+12}" rx="6" ry="17" fill="none" stroke="{C["ouro"]}" stroke-width="4"/>')
    s.append(f'<ellipse cx="{cx}" cy="{cy-78}" rx="12" ry="11" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}"/>')  # ponta do nariz
    s.append(f'<circle cx="{cx}" cy="{cy}" r="74" fill="{C["pele"]}" stroke="{C["contorno"]}" stroke-width="{SW}"/>')
    s.append(f'<ellipse cx="{cx}" cy="{cy-60}" rx="26" ry="7" fill="{C["pele_brilho"]}" opacity="0.7"/>')
    s.append(f'<path d="M{cx-76},{cy-8} Q{cx-74},{cy-52} {cx},{cy-50} Q{cx+74},{cy-52} {cx+76},{cy-8} Q{cx+80},{cy+70} {cx},{cy+78} Q{cx-80},{cy+70} {cx-76},{cy-8} Z" '
             f'fill="{C["lenco"]}" stroke="{C["contorno_lenco"]}" stroke-width="{SW}" stroke-linejoin="round"/>')
    s.append(f'<path d="M{cx-64},{cy+26} Q{cx},{cy+80} {cx+64},{cy+26}" fill="none" stroke="{C["lenco_sombra"]}" stroke-width="7"/>')
    for mx, my in ((-40, -26), (-10, -34), (22, -32), (50, -16), (-54, 6), (-22, -4), (10, -2), (42, 12), (-36, 32), (-4, 28), (28, 40), (56, 40), (-14, 56), (16, 62)):
        s.append(margarida(cx + mx, cy + my, 7))
    s.append(f'<ellipse cx="{cx-18}" cy="{cy-22}" rx="24" ry="9" fill="#FF6A5A" opacity="0.45"/>')
    # ---- braços por cima de tudo: dos ombros até o joelho dobrado, cotovelos para fora
    for sx, tx, ty, fora in ((hx - 116, knx - 22, kny + 26, -1), (hx + 116, knx + 22, kny + 20, 1)):
        sy = hy + 26
        o, fa = _ik_cima(sx, sy, tx, ty, fora)
        ex, ey = _pt(sx, sy, o, 118)
        mx2, my2 = _pt(ex, ey, fa, 108)
        s.append(peca(ex, ey, fa, 108, *ANTEBRACO, cores, brilhos=((0.35, 0.4),)))
        s.append(mao_frente(mx2, my2, fa, cores))
        s.append(peca(sx, sy, o, 118, *BRACO, cores, brilhos=((0.08, 0.06), (0.5, 0.45))))
    return "".join(s)


def tia_svg(vista="lado", pose=None, expressao="feliz", fundo=None, tamanho=(600, 900), abertura=None):
    base = POSE_LADO if vista == "lado" else POSE_CIMA if vista == "cima" else POSE_FRENTE
    p = dict(base, **(pose or {}))
    if abertura is None and expressao == "falando" and vista == "frente":
        abertura = 1.0
    corpo = (_lado(p, expressao, abertura) if vista == "lado" else _cima(p, expressao, abertura) if vista == "cima" else _frente_nova(p, expressao, abertura) if vista == "frente"
             else _frente_costas(p, expressao, True))
    bg = f'<rect x="-100" width="600" height="900" fill="{fundo}"/>' if fundo else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-100 0 600 900" width="{tamanho[0]}" height="{tamanho[1]}">'
            f'{bg}<ellipse cx="200" cy="866" rx="120" ry="12" fill="#000" opacity="0.18"/>'
            f'<g stroke-linecap="round">{corpo}</g></svg>')


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for v in ("lado", "frente", "costas"):
        open(f"{out}/tia_{v}.svg", "w").write(tia_svg(v, fundo="#2A66D6"))
