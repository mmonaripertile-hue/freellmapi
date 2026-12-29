/* roda os modelos do leitor fora da tela principal */
import * as ort from './ort.wasm.min.mjs';
ort.env.wasm.wasmPaths = new URL('../', import.meta.url).href; ort.env.wasm.numThreads = 1; ort.env.logLevel = 'error';
const S = {}, D = {};
const baixa = async n => { const r = await fetch(new URL(n, import.meta.url), { cache: 'force-cache' }); if (!r.ok) throw new Error('leitor ' + n); return r };
const sess = n => S[n] ??= baixa(n + '.onnx').then(r => r.arrayBuffer()).then(b => ort.InferenceSession.create(new Uint8Array(b), { executionProviders: ['wasm'], logSeverityLevel: 3 })).catch(e => { delete S[n]; throw e });
const dic = n => D[n] ??= baixa(n + '.json').then(r => r.json()).catch(e => { delete D[n]; throw e });
const M = [.485, .456, .406], V = [.229, .224, .225];
/* acha todas as linhas de texto da imagem */
async function acha({ d, w, h }) {
  const N = w * h, f = new Float32Array(N * 3);
  for (let i = 0; i < N; i++) for (let k = 0; k < 3; k++) f[k * N + i] = (d[i * 4 + 2 - k] / 255 - M[k]) / V[k];
  const s = await sess('acha'), x = new ort.Tensor('float32', f, [1, 3, h, w]), o = await s.run({ [s.inputNames[0]]: x }), p = o[s.outputNames[0]].data;
  const lab = new Uint8Array(N), st = new Int32Array(N), B = [];
  for (let i = 0; i < N; i++) {
    if (lab[i] || p[i] < .25) continue; let q = 0, t = 0, x0 = w, x1 = 0, y0 = h, y1 = 0, sm = 0, n = 0; st[t++] = i; lab[i] = 1;
    while (q < t) { const j = st[q++], X = j % w, Y = j / w | 0; if (X < x0) x0 = X; if (X > x1) x1 = X; if (Y < y0) y0 = Y; if (Y > y1) y1 = Y; sm += p[j]; n++;
      for (const z of [X + 1 < w ? j + 1 : -1, X ? j - 1 : -1, Y + 1 < h ? j + w : -1, Y ? j - w : -1]) if (z >= 0 && !lab[z] && p[z] >= .25) { lab[z] = 1; st[t++] = z } }
    const W = x1 - x0 + 1, H = y1 - y0 + 1; if (n < 10 || sm / n < .42 || H < 3) continue;
    const g = W * H * 1.5 / (2 * (W + H)); B.push([(x0 - g) / w, (y0 - g) / h, (x1 + 1 + g) / w, (y1 + 1 + g) / h, sm / n]);
  }
  return B;
}
/* lê uma linha recortada (48 pontos de altura) */
async function le({ d, w, h, m }) {
  const N = w * h, f = new Float32Array(N * 3); for (let i = 0; i < N; i++) for (let k = 0; k < 3; k++) f[k * N + i] = d[i * 4 + 2 - k] / 127.5 - 1;
  const s = await sess(m), C = await dic(m), r = (await s.run({ [s.inputNames[0]]: new ort.Tensor('float32', f, [1, 3, h, w]) }))[s.outputNames[0]], [, T, K] = r.dims, p = r.data;
  let t = '', last = -1, cf = 0, n = 0, min = 1;
  for (let i = 0; i < T; i++) { let a = 0, v = -1; for (let k = 0, o = i * K; k < K; k++) if (p[o + k] > v) { v = p[o + k]; a = k } if (a && a !== last) { t += C[a - 1] ?? ' '; cf += v; n++; if (v < min) min = v } last = a }
  return { t, conf: n ? cf / n * 100 : 0, min: n ? min * 100 : 0 };
}
self.onmessage = async e => { const { id, f, a } = e.data; try { self.postMessage({ id, r: await ({ acha, le, pronto: async () => { await Promise.all([sess('acha'), sess('le'), dic('le')]); return 1 } })[f](a) }) } catch (x) { self.postMessage({ id, e: String(x && x.message || x) }) } };
