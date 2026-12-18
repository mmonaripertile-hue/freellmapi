import math, tia_nastacia as tn
def hand(p, lado):
    sgn = -1 if lado=="e" else 1
    sx = 200 + 96*sgn; sy = 505-178
    o = p["ombro_"+lado]*sgn; c = max(-120,min(150,p["cotovelo_"+lado]))*sgn
    ex,ey = tn._pt(sx,sy,o,118); hx,hy = tn._pt(ex,ey,o+c,108)
    pp = dict(tn.POSE_FRENTE, **p)
    return hx, hy + tn._dy_chao(pp,505)
def solve(lado, target, prefer=(0,0)):
    best=None
    for o in range(-40,181,2):
        for c in range(-120,151,2):
            h=hand({"ombro_"+lado:o,"cotovelo_"+lado:c},lado)
            d=math.dist(h,target)+0.05*abs(o-prefer[0])+0.02*abs(c-prefer[1])
            if best is None or d<best[0]: best=(d,o,c)
    return best
