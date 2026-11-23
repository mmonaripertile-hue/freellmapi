import numpy as np, wave, subprocess, os
SR = 44100; D = os.path.dirname(os.path.abspath(__file__))
def load(p):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', p, '-f', 's16le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).reshape(-1, 2).astype(np.float64) / 32768
voice = load('/root/.claude/uploads/a0a6897e-ec9e-539d-92dc-9141a0f3e2b1/7cd28037-IMG_4911.mp3.mpeg')
DUR = 78.9; N = int(DUR * SR)
out = np.zeros((N, 2)); out[:min(N, len(voice))] += voice[:N]
# atividade de fala (para ducking da música)
mono = np.abs(voice[:, 0]); win = int(.05 * SR)
envv = np.convolve(mono, np.ones(win) / win, 'same')
speech = envv > np.percentile(envv, 35)
act = speech[::441]
vr = np.sqrt(np.mean(voice[speech] ** 2)); vpk = np.max(np.abs(voice))
print('voz rms', vr, 'pico', vpk)
# música: bem baixinha, abaixo da voz
mus = load(os.path.join(D, 'music.wav'))[:N]
mus = mus / np.sqrt(np.mean(mus ** 2)) * vr
ra=np.repeat(act,441);ra=np.concatenate([ra,np.zeros(max(0,len(mus)-len(ra)),bool)])[:len(mus)]
duck = np.where(ra, 0.10, 0.15)
duck = np.convolve(duck, np.ones(int(.15 * SR)) / int(.15 * SR), 'same')
out[:len(mus)] += mus * duck[:, None]
CUES = [  # (tempo, efeito, ganho)
 (0.0,'riser',.5),(0.05,'pop',.4),(0.35,'sparkle',.35),
 (2.6,'whoosh',.45),(2.98,'pop',.35),(3.34,'flame',.4),
 (4.05,'whoosh',.35),(4.5,'boop',.55),
 (5.3,'whoosh',.35),(6.06,'pop',.35),(6.2,'clank',.4),(7.25,'sparkle',.3),(7.9,'clank',.35),
 (8.82,'riser',.45),(8.9,'pop',.4),(9.82,'pop',.3),
 (13.16,'pop',.4),(13.28,'pop',.35),(13.44,'pop',.4),(13.56,'pop',.35),(13.72,'pop',.4),(13.84,'pop',.35),(14.0,'pop',.4),(14.12,'pop',.35),(13.3,'pop',.25),
 (14.9,'swish',.5),(16.02,'pop',.3),(17.2,'pop',.35),(17.84,'coin',.45),
 (18.55,'whoosh',.4),(18.9,'pop',.3),(19.0,'tick',.35),
 (21.15,'whoosh',.35),(22.46,'pop',.35),(23.68,'pop',.35),(24.05,'buzzer',.3),
 (24.66,'swish',.5),(25.3,'pop',.35),(27.72,'powerdown',.4),(28.58,'ring',.35),(29.1,'buzzer',.25),
 (29.8,'whoosh',.35),(31.14,'pop',.35),(32.0,'powerup',.4),(32.9,'pop',.3),
 (33.55,'swish',.5),(34.04,'bubbles',.35),(34.04,'pop',.3),(36.04,'bubbles',.3),(36.04,'pop',.3),
 (37.0,'whoosh',.4),(38.4,'pop',.35),(39.4,'pop',.25),(40.84,'dingup',.3),(42.38,'flame',.45),
 (43.1,'swish',.5),(43.58,'pop',.35),(47.1,'bubbles',.35),(47.1,'pop',.3),(47.95,'ding',.35),(49.06,'bubbles',.3),
 (50.2,'whoosh',.35),(50.52,'pop',.3),(50.96,'pop',.3),(51.4,'ding',.35),(52.38,'pop',.3),(52.5,'buzzer',.28),
 (53.0,'whoosh',.35),(53.44,'pop',.3),(54.5,'boing',.4),(54.82,'pop',.3),(55.3,'boing',.35),(55.92,'sparkle',.4),
 (57.85,'swish',.5),(58.34,'pop',.35),(61.06,'pop',.35),(62.98,'creak',.45),
 (65.2,'whoosh',.35),(66.0,'pop',.35),(67.5,'powerup',.35),
 (68.55,'whoosh',.35),(68.92,'pop',.3),
 (70.2,'whoosh',.35),(73.58,'whoosh',.35),(74.0,'pop',.35),(74.3,'sparkle',.35),(74.8,'pop',.3),(76.4,'dingup',.3)]
TREAD = [(2.6, 4.02), (18.55, 21.1), (37.0, 43.05), (53.05, 54.35), (68.55, 70.15)]
fx = {}
def getfx(n):
    if n not in fx:
        x = load(os.path.join(D, f'fx_{n}.wav')); a = np.abs(x[:, 0]) > 0.02
        r = np.sqrt(np.mean(x[a] ** 2)) if a.any() else 1
        fx[n] = x / r
    return fx[n]
def place(x, t0, g):
    x = x * vr * g
    pk = np.max(np.abs(x))
    if pk > 0.55 * vpk: x = x * (0.55 * vpk / pk)   # nunca acima da voz
    s = int(t0 * SR); e = min(N, s + len(x)); out[s:e] += x[:e - s]
for t, n, g in CUES: place(getfx(n), t, g)
tl = getfx('treadmill')
for a, b in TREAD:
    L = int((b - a) * SR); rep = np.tile(tl, (L // len(tl) + 1, 1))[:L]
    f = np.minimum(1, np.minimum(np.arange(L) / (.15 * SR), (L - np.arange(L)) / (.2 * SR)))
    place(rep * f[:, None], a, .22)
pk = np.max(np.abs(out)); print('pico mix', pk)
if pk > 0.97: out *= 0.97 / pk
with wave.open(os.path.join(D, 'mix.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())
print('ok mix.wav')
