import json, base64, numpy as np, re
C = json.load(open('/root/ref/caps.json'))
caps = C['caps']
out = []
i = 0
while i < len(caps):
    s, e, w = caps[i]
    lw = w.lower().strip('.,?!')
    if lw == 'para' and i + 1 < len(caps) and caps[i + 1][2].lower().strip('.,') == 'o' and abs(caps[i + 1][0] - e) < 0.05:
        out.append([s, caps[i + 1][1], 'pro']); i += 2; continue
    if lw == 'para': w = 'pra'
    out.append([s, e, w]); i += 1
KEY = {'gordura', 'glicogênio', 'músculo', 'músculos', 'musculação', 'terço', 'disputa', 'primeiro', 'metade', 'menos',
       'importante', 'adrenalina', 'sangue', 'bicicleta', 'cinco', 'trinta', 'caminhada', 'polichinelos', 'treino',
       'déficit', 'calórico', 'academia', 'aparelho', 'anastácia', 'cardio', 'bateria', 'energia', 'exercício'}
final = []
FIX={67.48:(67.48,67.70),67.76:(67.70,67.80),67.88:(67.80,68.0),67.94:(68.0,68.40)}
for s, e, w in out:
    t = re.sub(r'[.,?!;:]', '', w)
    t = t[0].upper() + t[1:]
    if round(s,2) in FIX: s,e=FIX[round(s,2)]
    final.append([round(s, 3), round(e, 3), t, 1 if t.lower() in KEY else 0])
db = np.load('/root/ref/db.npy')
F = 30; dur = 79.0; n = int(dur * F)
env = []
for f in range(n):
    c = int(f / F * 100); seg = db[max(c - 2, 0):c + 2]
    v = seg.max() if len(seg) else -90
    env.append(round(float(np.clip((v + 44) / 20, 0, 1) ** 0.8), 2))
font = base64.b64encode(open('/root/fonts/Rubik.ttf', 'rb').read()).decode()
head = (f"window.FONT64='{font}';\nwindow.CAPS={json.dumps(final, ensure_ascii=False)};\nwindow.ENV={json.dumps(env)};\n"
        f"window.SIL={json.dumps(C['sil'])};\n")
open('/root/tia2d/cena.js', 'w').write(head + open('/root/tia2d/nastacia_lado.js').read() + open('/root/tia2d/scene_src.js').read())
open('/root/tia2d/caps_final.txt', 'w').write('\n'.join(f'{s:6.2f}-{e:6.2f} {t}{" *" if k else ""}' for s, e, t, k in final))
print(len(final), 'captions;', 'cena.js built')
