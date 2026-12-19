"""Motor: Tia (só pelo código da skill) + IK + cena. Unidades da Tia = viewBox da skill."""
import math
import tia_nastacia as T

# ---------- boca de perfil animada (única adaptação na personagem) ----------
STATE = {"ab": None}
_boca_orig = T.boca


def _boca_lado(x, y, expressao, w=10):
    ab = STATE["ab"]
    if ab is None:                      # calada: o sorriso curto original da skill
        return _boca_orig(x, y, "feliz", w)
    a = max(0.0, min(1.0, ab))
    ry = 2.5 + 10.5 * a                  # abre para baixo (mandíbula), mesma cor/estilo vetorial
    rx = 7 + 3 * a
    cx, cy = x + 1, y + 1 + ry * 0.45
    return (f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{T.C["boca"]}"/>'
            f'<path d="M{cx-rx-1:.1f},{cy-ry*0.55:.1f} Q{cx:.1f},{cy-ry-2:.1f} {cx+rx+1:.1f},{cy-ry*0.6:.1f}" fill="none" '
            f'stroke="{T.C["contorno"]}" stroke-width="3" stroke-linecap="round"/>')


T.boca = _boca_lado

HX, HY = 200, 505
L_COXA, L_CANELA, L_BRACO, L_ANT = 165, 160, 118, 108


def ang(dx, dy):  # 0 = para baixo, + = para a frente (x+)
    return math.degrees(math.atan2(dx, dy))


def ik(ox, oy, tx, ty, L1, L2, bend):
    """2 elos. bend=+1: articulação fica à frente (joelho); -1: atrás (cotovelo de mergulho)."""
    dx, dy = tx - ox, ty - oy
    D = max(1e-3, min(L1 + L2 - 0.5, math.hypot(dx, dy)))
    a = ang(dx, dy)
    c = (L1 * L1 + D * D - L2 * L2) / (2 * L1 * D)
    al = math.degrees(math.acos(max(-1, min(1, c))))
    a1 = a + bend * al
    jx, jy = ox + L1 * math.sin(math.radians(a1)), oy + L1 * math.cos(math.radians(a1))
    a2 = ang(tx - jx, ty - jy)
    return a1, a2 - a1, (jx, jy)


def heel_off(inc):
    r = math.radians(-inc)
    return max(px * math.sin(r) + py * math.cos(r) for px, py in ((-26, 24), (50, 24), (70, 20)))


def pose_lado_ik(off, tronco, hands, feet):
    """off=(dx,dy) deslocamento do quadril; hands=((x,y)) alvo da mão da frente e de trás (mundo-Tia);
    feet = [(ax_tornozelo, inc_pe), ...] frente e trás (sola encosta no CHAO); ou ('livre', coxa, joelho, pe)."""
    dx, dy = off
    hx, hy = HX + dx, HY + dy
    sx, sy = hx + 200 * math.sin(math.radians(180 - tronco)), hy + 200 * math.cos(math.radians(180 - tronco))
    p = dict(tronco=tronco, chao=False)
    for suf, (ox, oy), tgt in (("f", (sx + 4, sy + 8), hands[0]), ("t", (sx - 6, sy + 4), hands[1])):
        o, c, _ = ik(ox, oy, tgt[0], tgt[1], L_BRACO, L_ANT, -1)
        p["ombro_" + suf], p["cotovelo_" + suf] = o, max(0, c)
    for suf, (ox, oy), ft in (("f", (hx + 8, hy + 6), feet[0]), ("t", (hx + 2, hy + 6), feet[1])):
        if ft[0] == "livre":
            p["coxa_" + suf], p["joelho_" + suf], p["pe_" + suf] = ft[1], ft[2], ft[3]
            continue
        axx, inc = ft
        ay = T.CHAO - heel_off(inc)
        cx, j, _ = ik(ox, oy, axx, ay, L_COXA, L_CANELA, +1)
        p["coxa_" + suf], p["joelho_" + suf], p["pe_" + suf] = cx, min(0, j), inc
    return p


def lado(p, off=(0, 0), ab=None):
    STATE["ab"] = ab
    s = T._lado(dict(T.POSE_LADO, **p), "feliz")
    STATE["ab"] = None
    # recorte das pernas/calção: a skill esconde tudo acima da cintura (y<463); aqui só esconde o que fica
    # ATRÁS da barriga (x<255). Na frente da barriga a coxa pode subir (agachamento fundo) sem ser cortada.
    extra = '<rect x="255" y="-300" width="900" height="1300"/>'
    for y_, h_ in (("463", "500"), ("457", "400"), ("461", "400")):
        r_ = f'<rect x="-200" y="{y_}" width="900" height="{h_}"/>'
        s = s.replace(r_, r_ + extra)
    return f'<g transform="translate({off[0]:.2f},{off[1]:.2f})">{s}</g>'


def frente(p, ab=None, expr="feliz"):
    return T._frente_nova(dict(T.POSE_FRENTE, **p), expr, ab)


def costas(p):
    return T._frente_costas(dict(T.POSE_FRENTE, **p), "feliz", True)


def sombra(x=200, rx=120, op=0.18):
    return f'<ellipse cx="{x}" cy="{T.CHAO}" rx="{rx}" ry="12" fill="#000" opacity="{op}"/>'


def shoulder_pts(off, tronco):
    hx, hy = HX + off[0], HY + off[1]
    sx, sy = hx + 200 * math.sin(math.radians(180 - tronco)), hy + 200 * math.cos(math.radians(180 - tronco))
    return sx + 4, sy + 8


def seg_end(x, y, a, L):
    return x + L * math.sin(math.radians(a)), y + L * math.cos(math.radians(a))


# ---------- cadeira (azul/marinho, família do fundo) ----------
def cadeira_lado(x_frente, assento_y, prof=190, encosto=300, cor="#173E9A", luz="#3F78E6", cont="#0A1C54"):
    """Cadeira de perfil: a frente do assento em x_frente, encosto do lado de trás (x menor)."""
    xa, xb = x_frente - prof, x_frente
    s = []
    leg = lambda x: f'<rect x="{x-9}" y="{assento_y}" width="18" height="{T.CHAO-assento_y}" rx="6" fill="{cor}" stroke="{cont}" stroke-width="5"/>'
    s.append(leg(xa + 14) + leg(xb - 14))
    s.append(f'<rect x="{xa+8}" y="{assento_y+120}" width="{prof-16}" height="12" rx="5" fill="{cor}" stroke="{cont}" stroke-width="4"/>')
    s.append(f'<rect x="{xa+2}" y="{assento_y-encosto}" width="20" height="{encosto+10}" rx="8" fill="{cor}" stroke="{cont}" stroke-width="5"/>')
    s.append(f'<rect x="{xa-4}" y="{assento_y-encosto}" width="30" height="64" rx="10" fill="{cor}" stroke="{cont}" stroke-width="5"/>')
    s.append(f'<rect x="{xa-8}" y="{assento_y-14}" width="{prof+16}" height="28" rx="10" fill="{cor}" stroke="{cont}" stroke-width="5"/>')
    s.append(f'<rect x="{xa+6}" y="{assento_y-8}" width="{prof-20}" height="6" rx="3" fill="{luz}" opacity="0.8"/>')
    s.append(f'<rect x="{xa+5}" y="{assento_y-encosto+8}" width="5" height="{encosto-30}" rx="2" fill="{luz}" opacity="0.6"/>')
    return "".join(s)


def cadeira_frente(cx, assento_y, larg=300, encosto=280, cor="#173E9A", luz="#3F78E6", cont="#0A1C54", parte="tras"):
    s = []
    if parte == "tras":
        s.append(f'<rect x="{cx-larg/2+6}" y="{assento_y-encosto}" width="{larg-12}" height="70" rx="14" fill="{cor}" stroke="{cont}" stroke-width="5"/>')
        for x in (cx - larg / 2 + 10, cx + larg / 2 - 30):
            s.append(f'<rect x="{x}" y="{assento_y-encosto}" width="20" height="{T.CHAO-assento_y+encosto-30}" rx="8" fill="{cor}" stroke="{cont}" stroke-width="5"/>')
        s.append(f'<rect x="{cx-larg/2}" y="{assento_y-16}" width="{larg}" height="30" rx="10" fill="{cor}" stroke="{cont}" stroke-width="5"/>')
        s.append(f'<rect x="{cx-larg/2+12}" y="{assento_y-10}" width="{larg-24}" height="6" rx="3" fill="{luz}" opacity="0.8"/>')
    else:
        for x in (cx - larg / 2 + 4, cx + larg / 2 - 24):
            s.append(f'<rect x="{x}" y="{assento_y+10}" width="20" height="{T.CHAO-assento_y-10}" rx="8" fill="{cor}" stroke="{cont}" stroke-width="5"/>')
    return "".join(s)


# ---------- músculo estriado (tríceps) ----------
def musculo(p0, p1, w, lado_sgn=-1, op=1.0, desloc=0.45):
    """Forma de músculo vermelha estriada com contorno branco sobre o segmento p0->p1, deslocada para um lado."""
    x0, y0 = p0
    x1, y1 = p1
    L = math.hypot(x1 - x0, y1 - y0)
    a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    ox = 0
    oy = lado_sgn * w * desloc
    d = (f"M{0.1*L:.1f},{oy:.1f} Q{0.45*L:.1f},{oy+lado_sgn*w*0.95:.1f} {0.85*L:.1f},{oy:.1f} "
         f"Q{0.45*L:.1f},{oy-lado_sgn*w*0.35:.1f} {0.1*L:.1f},{oy:.1f} Z")
    st = "".join(f'<path d="M{0.1*L+k*0.075*L:.1f},{oy+lado_sgn*1:.1f} Q{0.45*L:.1f},{oy+lado_sgn*w*(0.25+0.06*k):.1f} {0.85*L-k*0.02*L:.1f},{oy:.1f}" '
                 f'fill="none" stroke="#9E1020" stroke-width="2.2" opacity="0.7"/>' for k in range(1, 5))
    return (f'<g opacity="{op:.3f}" transform="translate({x0:.1f},{y0:.1f}) rotate({a:.1f})">'
            f'<path d="{d}" fill="#E8263A" stroke="#FFFFFF" stroke-width="4.5" stroke-linejoin="round"/>{st}</g>')


def frente_sentada(dip, erro, ab, seat_top=640):
    """Sentada de frente (peças da própria skill): coxa em escorço = T.peca(COXA) curta, canela+tênis = T._perna_frente
    (recortada do joelho para baixo), corpo de cima = T._frente_nova recortado no quadril. Mãos fixas na borda do assento (IK)."""
    knee_y = T.CHAO - 36 - 160
    hip_y = knee_y - 55 + 48 * dip                    # quadril desce no mergulho
    D = hip_y - HY
    cores = (T.C["pele"], T.C["pele_sombra"], T.C["pele_brilho"])
    p = {"perna_e": 4, "perna_d": 4}
    for lado_, sx_, sg in (("e", 104, -1), ("d", 296, 1)):
        tgt = (200 + sg * (128 + 10 * erro), seat_top + 2)
        oy = HY - 178 + D
        a1, rel, (ex_, ey_) = ik(sx_, oy, tgt[0], tgt[1], L_BRACO, L_ANT, sg)
        a1 = a1 + sg * 12 * erro
        ex_, ey_ = seg_end(sx_, oy, a1, L_BRACO)
        a2 = ang(tgt[0] - ex_, tgt[1] - ey_)
        p["ombro_" + lado_] = a1 * sg
        p["cotovelo_" + lado_] = (a2 - a1) * sg
    full = T._frente_nova(dict(T.POSE_FRENTE, **p), "feliz", ab)
    cid = _cid()
    up = (f'<clipPath id="{cid}"><rect x="-300" y="-300" width="1000" height="{HY + 26 + 300}"/></clipPath>'
          f'<g transform="translate(0,{D:.1f})"><g clip-path="url(#{cid})">{full}</g></g>')
    pernas = ""
    for lado_, x_, a_ in (("e", 150, 4), ("d", 250, -4)):
        cid = _cid()
        canela = (f'<clipPath id="{cid}"><rect x="-300" y="{knee_y - 12}" width="1000" height="600"/></clipPath>'
                  f'<g clip-path="url(#{cid})">{T._perna_frente(x_, knee_y - 165, a_, False, lado_)}</g>')
        Lc = knee_y + 26 - (hip_y + 6)
        coxa = T.peca(x_, hip_y + 6, 0, Lc, *T.COXA, cores, brilhos=((0.6, 0.3),))
        calcao = T.peca(x_, hip_y + 2, 0, Lc * 0.55, *T.COXA, (T.C["short"], T.C["short"], T.C["short_luz"]), brilhos=())
        pernas += canela + coxa + calcao
    faixa = (f'<g transform="translate(0,{D:.1f})"><path d="M{200-104},{HY-42} Q200,{HY-32} {200+104},{HY-42}" fill="none" stroke="#2A2A38" stroke-width="13" stroke-linecap="round"/></g>')
    return up + pernas + faixa, hip_y, p


_cc = [0]
def _cid():
    _cc[0] += 1
    return f"fs{_cc[0]}"
