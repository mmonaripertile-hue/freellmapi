import math, tia_nastacia as tn
TALK=[None]   # abertura atual para boca de perfil
HEADROT=[0.0]
_orig_boca=tn.boca
def boca_lado(x,y,expressao,w=10):
    a=TALK[0]
    if a is None: return _orig_boca(x,y,"feliz",w)
    a=max(0,min(1,a))
    # boca de perfil abrindo/fechando: lábio de cima fixo, maxilar desce
    x-=3; y-=2
    h=1.5+12*a; ww=8+3*a
    lingua = f'<ellipse cx="{x-1:.1f}" cy="{y+h*0.72:.1f}" rx="{ww*0.45:.1f}" ry="{h*0.22:.1f}" fill="#E8553A"/>' if a>0.35 else ""
    return (f'<path d="M{x-ww},{y-1} Q{x-1},{y-3} {x+ww*0.7},{y-2} Q{x+ww*0.55},{y+h} {x-ww*0.2},{y+h*0.95} Q{x-ww},{y+h*0.6} {x-ww},{y-1} Z" '
            f'fill="{tn.C["boca"]}" stroke="{tn.C["boca"]}" stroke-width="2.5" stroke-linejoin="round"/>{lingua}')
tn.boca=boca_lado
_orig_cf=tn.cabeca_frente_nova
tn.cabeca_frente_nova=lambda x,y,e,a=None: f'<g transform="rotate({HEADROT[0]:.1f})">{_orig_cf(x,y,e,a)}</g>'
_orig_cl=tn.cabeca_lado
tn.cabeca_lado=lambda x,y,e: f'<g transform="rotate({HEADROT[0]:.1f})">{_orig_cl(x,y,e)}</g>'

def tia(vista="lado",pose=None,expr="feliz",ab=None,headrot=0.0):
    """grupo SVG da Tia (coords da skill: viewBox -100..500 x 0..900, sola em CHAO=860)"""
    TALK[0]=ab; HEADROT[0]=headrot
    base=tn.POSE_LADO if vista=="lado" else tn.POSE_FRENTE
    p=dict(base,**(pose or {}))
    if vista=="lado": c=tn._lado(p,expr)
    elif vista=="frente": c=tn._frente_nova(p,expr,ab)
    else: c=tn._frente_costas(p,expr,True)
    TALK[0]=None; HEADROT[0]=0
    return f'<g stroke-linecap="round">{c}</g>'

def ang(vx,vy): return math.degrees(math.atan2(vx,vy))
def rot(px,py,cx,cy,phi):
    r=math.radians(phi); dx,dy=px-cx,py-cy
    return cx+dx*math.cos(r)-dy*math.sin(r), cy+dx*math.sin(r)+dy*math.cos(r)
def ik(hx,hy,fx,fy,L1=165,L2=160,up=True):
    dx,dy=fx-hx,fy-hy; d=min(math.hypot(dx,dy),L1+L2-1)
    a=math.atan2(dy,dx); c=math.acos((L1*L1+d*d-L2*L2)/(2*L1*d))
    a1=a-c if up else a+c
    kx,ky=hx+L1*math.cos(a1),hy+L1*math.sin(a1)
    return (kx,ky)


def ponte(lift,ab=None,expr="feliz"):
    """deitada de barriga para cima, cabeça à esquerda, joelhos dobrados; lift 0..1 sobe o quadril. Coords de mundo da skill (chão=860)."""
    S=(190,240); phi=-90-24*lift
    FLOOR=860; Sw=(-25,FLOOR-60)
    foot=(Sw[0]+470, FLOOR-24)
    p={}
    for k,hx,off in (("f",208,0),("t",202,-10)):
        H=rot(hx,511,S[0],S[1],phi); H=(H[0]-S[0]+Sw[0],H[1]-S[1]+Sw[1])
        Kp=ik(H[0],H[1],foot[0]+off,foot[1],up=True)
        tv=rot(Kp[0]-H[0],Kp[1]-H[1],0,0,-phi); sv=rot(foot[0]+off-Kp[0],foot[1]-Kp[1],0,0,-phi)
        cx=ang(*tv); ca=ang(*sv)
        if ca-cx>0:
            Kp=ik(H[0],H[1],foot[0]+off,foot[1],up=False)
            tv=rot(Kp[0]-H[0],Kp[1]-H[1],0,0,-phi); sv=rot(foot[0]+off-Kp[0],foot[1]-Kp[1],0,0,-phi)
            cx=ang(*tv); ca=ang(*sv)
        p["coxa_"+k]=cx; p["joelho_"+k]=min(0,ca-cx); p["pe_"+k]=phi+90
    p.update(ombro_f=-12-24*lift, cotovelo_f=0, ombro_t=-18-24*lift, cotovelo_t=0, tronco=0, chao=False)
    g=tia("lado",p,expr,ab,headrot=20*lift)
    return f'<g transform="translate({Sw[0]-S[0]},{Sw[1]-S[1]}) rotate({phi:.2f} {S[0]} {S[1]})">{g}</g>'

def quatro(k=0.0,ab=None,expr="feliz"):
    """quatro apoios de lado (virada p/ direita). k 0..1 = abre o joelho (hidrante)."""
    cf=-2-48*k
    p=dict(tronco=72,coxa_f=cf,joelho_f=-90-cf,coxa_t=2,joelho_t=-92,pe_f=0,pe_t=0,
           ombro_f=4,cotovelo_f=0,ombro_t=-4,cotovelo_t=0,chao=False)
    return f'<g transform="translate(0,150)">{tia("lado",p,expr,ab)}</g>'

def lateral(k=0.0,ab=None,expr="feliz"):
    """deitada de lado (de frente p/ câmera), apoiada no cotovelo; k 0..1 sobe a perna de cima."""
    p=dict(ombro_e=168,cotovelo_e=62,ombro_d=18,cotovelo_d=-72,perna_e=0,perna_d=-46*k)
    return f'<g transform="translate(60,250) rotate(-82 200 505)">{tia("frente",p,expr,ab,headrot=66)}</g>'
