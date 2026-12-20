# Adaptação única sobre a skill: boca de perfil que abre e fecha (mesmo estilo vetorial inflado).
import tia_nastacia as tn
tn.ABERTURA_LADO = None
_boca_orig = tn.boca
def _boca_perfil(x, y, expressao, w=10):
    a = tn.ABERTURA_LADO
    if a is None or expressao == "satisfeita":
        return _boca_orig(x, y, "feliz" if expressao == "falando" else expressao, w)
    a = max(0.0, min(1.0, a)); d = 3 + 15 * a; C = tn.C
    return (f'<path d="M{x-10},{y+1} Q{x},{y-5} {x+11},{y-3} Q{x+13},{y+d*0.5} {x+7},{y+d} '
            f'Q{x-2},{y+d+3} {x-10},{y+1} Z" fill="{C["boca"]}" stroke="{C["contorno"]}" stroke-width="2.5" stroke-linejoin="round"/>'
            + (f'<ellipse cx="{x+1}" cy="{y+d*0.72}" rx="{3+2*a:.1f}" ry="{1+2*a:.1f}" fill="#C8463C"/>' if a > 0.25 else ""))
tn.boca = _boca_perfil
from tia_nastacia import tia_svg, pose_caminhada, CHAO
