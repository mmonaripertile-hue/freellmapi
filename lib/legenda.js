/* Redator de legendas da Intrafocun. Roda no aparelho, sem internet.
   Escreve sobre o assunto do post: os fatos dos slides mais o que o acervo (saber.js) conhece daquele tema.
   Proibido: comentar o próprio carrossel, frase de efeito, conselho, lição de moral, pergunta retórica e chamada para ação. */
import { SABER } from './saber.js';
const L = '\\p{L}';
const re = s => new RegExp(`(?<!${L})(?:${s})(?!${L})`, 'iu');

/* ---------- temas: quem ganha é o que tiver mais palavras no texto ---------- */
const TEMAS = {
  animais: 'animal|animais|cachorr\\p{L}*|cão|cães|gat[oa]s?|gatinh\\p{L}*|filhotes?|pets?|bichos?|cavalos?|elefantes?|baleias?|golfinhos?|tartarugas?|aves?|pássaros?|leões|leão|tigres?|ursos?|macacos?|lobos?|pinguins?|abelhas?|onças?|corujas?|zoológicos?|veterinári\\p{L}*|abrigo',
  natureza: 'amazônia|desmatamento|florestas?|árvores?|rios|oceanos?|mar|mares|clima|climátic\\p{L}*|recicl\\p{L}*|plásticos?|poluição|natureza|ambiental|ambientais|reflorest\\p{L}*|energia solar|energia eólica|emissões|carbono|praias?|recifes?|corais|espécies?|ecossistemas?|parque nacional|parques nacionais',
  saude: 'saúde|médic\\p{L}*|doenças?|câncer|tumor\\p{L}*|vacinas?|alzheimer|hiv|sífilis|cirurgia\\p{L}*|hospita\\p{L}*|pacientes?|tratamentos?|cura|curou|exames?|remédios?|quimioterapia|diabetes|transplantes?|sangue|parkinson|autismo|próteses?|enfermeir\\p{L}*|bebês?|sintomas?',
  ciencia: 'cientistas?|pesquisador\\p{L}*|descobr\\p{L}*|estudos?|pesquisas?|tecnologia\\p{L}*|robôs?|inteligência artificial|laboratórios?|experimentos?|invent\\p{L}*|engenheir\\p{L}*|universidade de|aplicativos?|impressora 3d',
  espaco: 'no espaço|espaço sideral|espacial|espaciais|nasa|planetas?|lua|marte|astronautas?|estrelas?|galáxias?|telescópios?|asteroides?|foguetes?|satélites?|universo',
  educacao: 'escolas?|escolar\\p{L}*|alun[oa]s?|estudantes?|professor\\p{L}*|universidades?|faculdades?|bullying|educação|aulas?|livros?|bibliotecas?|leitura|crianças na escola',
  bondade: 'voluntári\\p{L}*|doou|doação|doações|doar|doaram|arrecad\\p{L}*|ajudou|ajudar|ajudaram|ajudam|gentileza|bondade|desconhecid\\p{L}*|solidári\\p{L}*|salvou|salvaram|resgat\\p{L}*|natal|moradores de rua|sem-teto|presentes?|caridade|refeições|herói|heróis',
  familia: 'avós?|avôs?|netos?|netas?|mães?|pais|pai|filh[oa]s?|famílias?|idos[oa]s?|irmãos?|irmãs?|casamento|casados|casal|adotad[oa]s?|crianças?',
  cidade: 'cidades?|pedestres?|ruas?|calçadas?|trânsito|ciclovias?|bicicletas?|metrô|ônibus|trens?|prédios?|urban\\p{L}*|moradia|praças?|faixas? separadas?',
  trabalho: 'empregos?|trabalho|trabalhador\\p{L}*|salários?|empresas?|dinheiro|jornada|chefes?|funcionári\\p{L}*|férias|semana de quatro dias|rico|ricos|bilionári\\p{L}*|milionári\\p{L}*|carreira|demissão|economia',
  mente: 'mente|mental|cérebro|foco|disciplina|ansiedade|ansios\\p{L}*|hábitos?|medos?|pensamentos?|emoções|emocional|autoestima|procrastin\\p{L}*|sono|dormir|silêncio|estresse|cansad\\p{L}*|cansaço|descans\\p{L}*|paciência|coragem|sucesso|fracasso|motivação|rotina|celular|dopamina|psicolog\\p{L}*|maturidade|evoluir|evolução',
  relacoes: 'amor|amar|ama|amam|amou|relacionamentos?|namor\\p{L}*|amizades?|amig[oa]s?|respeito|confiança|saudade|perdão|perdoar|traição|solidão|sozinh[oa]s?|términos?|carinho',
  tela: 'filmes?|séries?|ator|atores|atriz|atrizes|cinema|hollywood|netflix|hbo|disney|personage\\p{L}*|cantor\\p{L}*|músicas?|banda|shows?|oscar|elenco|temporadas?|artistas?|pintor|pinturas?',
  historia: 'século|séculos|antig[oa]s?|império|guerra mundial|arqueólog\\p{L}*|arqueológic\\p{L}*|faraó|pirâmides?|roma antiga|egito antigo|medieval|histórias? real|em 1[0-9]{3}|em 19[0-9]{2}|museus?|múmias?|castelos?'
};
const GRAVE = re('morreu|morreram|morre|mortes?|mort[oa]s?|matou|mataram|assassin\\p{L}*|tragédias?|acidentes?|guerra|vítimas?|terremotos?|estupr\\p{L}*|abus[oa]s? sexua\\p{L}*|abusad\\p{L}*|sequestr\\p{L}*|suicídios?|faleceu|faleceram|luto|massacres?|tortur\\p{L}*|agredid\\p{L}*|espancad\\p{L}*|desaparecid\\p{L}*|atentados?|racismo|enterr\\p{L}*|perdeu a vida');
const ALIVIO = re('reduz\\p{L}*|caiu|caíram|queda|elimin\\p{L}*|salv(?:ou|aram|a|am)|evit\\p{L}*|resgat\\p{L}*|cura|curou|curad\\p{L}*|sobreviv\\p{L}*|menor nível|proteg\\p{L}*|proíb\\p{L}*|proib\\p{L}*');

/* ---------- tira o texto do modo TUDO MAIÚSCULO sem perder os nomes ---------- */
const SIGLAS = 'EUA|UE|ONU|OMS|NASA|HIV|AIDS|DNA|RNA|IA|SUS|USP|HBO|BBC|CNN|FBI|CIA|OTAN|UNESCO|UNICEF|TDAH|TEA|TV|CEO|PIB|IBGE|QI|3D|4K|UTI|SAMU|FIFA|NBA|WWF|MIT|RJ|SP|MG'.split('|');
const NOMES = 'Coreia do Sul|Coreia do Norte|Nova Zelândia|Nova York|Nova Iorque|Nova Délhi|Los Angeles|São Francisco|São Paulo|Rio de Janeiro|Minas Gerais|Belo Horizonte|Porto Alegre|Estados Unidos|Reino Unido|União Europeia|Emirados Árabes Unidos|Emirados Árabes|Arábia Saudita|África do Sul|Costa Rica|Costa do Marfim|Porto Rico|Hong Kong|Sri Lanka|República Tcheca|República Dominicana|El Salvador|Buenos Aires|Cidade do México|Las Vegas|Monte Everest|Machu Picchu|Torre Eiffel|Estátua da Liberdade|Muralha da China|Oriente Médio|América do Sul|América do Norte|América Latina|América Central|Oceano Pacífico|Oceano Atlântico|Oceano Índico|Segunda Guerra Mundial|Primeira Guerra Mundial|Copa do Mundo|Jogos Olímpicos|Papai Noel|Harry Potter|Star Wars|Game of Thrones|Taylor Swift|Leonardo da Vinci|Van Gogh|Albert Einstein|Steve Jobs|Elon Musk|Keanu Reeves|Brasil|Brasília|Bahia|Salvador|Recife|Fortaleza|Ceará|Pernambuco|Paraná|Curitiba|Manaus|Amazonas|Pantanal|Argentina|Chile|Peru|Bolívia|Paraguai|Uruguai|Colômbia|Venezuela|Equador|México|Cuba|Panamá|Guatemala|Honduras|Nicarágua|Jamaica|Haiti|Canadá|Portugal|Lisboa|Espanha|Madri|Barcelona|França|Paris|Itália|Roma|Veneza|Milão|Nápoles|Alemanha|Berlim|Munique|Áustria|Viena|Suíça|Bélgica|Bruxelas|Holanda|Amsterdã|Dinamarca|Copenhague|Suécia|Estocolmo|Noruega|Oslo|Finlândia|Helsinque|Islândia|Irlanda|Escócia|Inglaterra|Londres|Polônia|Varsóvia|Ucrânia|Rússia|Moscou|Hungria|Romênia|Grécia|Atenas|Turquia|Istambul|Croácia|Sérvia|Japão|Tóquio|Quioto|Osaka|China|Pequim|Xangai|Taiwan|Coreia|Seul|Índia|Mumbai|Indonésia|Jacarta|Jakarta|Bali|Sumatra|Tailândia|Bangkok|Vietnã|Filipinas|Malásia|Singapura|Austrália|Sydney|Melbourne|Tasmânia|Irã|Teerã|Iraque|Israel|Jerusalém|Palestina|Gaza|Síria|Líbano|Jordânia|Dubai|Catar|Egito|Cairo|Marrocos|Nigéria|Quênia|Etiópia|Angola|Moçambique|Gana|Uganda|Ruanda|Tanzânia|Madagascar|Europa|Ásia|África|América|Américas|Oceania|Antártida|Ártico|Amazônia|Himalaia|Everest|Maryland|Califórnia|Texas|Flórida|Chicago|Boston|Washington|Havaí|Alasca|Nevada|Ohio|Miami|Alzheimer|Parkinson|Matrix|Instagram|Facebook|YouTube|Google|Apple|Amazon|Netflix|Disney|Tesla|Samsung|Microsoft|Lego|Nokia|Oscar|Hollywood|Marte|Vênus|Júpiter|Saturno|Netuno|Plutão|Via Láctea|Natal|Páscoa|Deus|Jesus|Titanic|Batman|Superman|Marvel|Shakespeare|Einstein|Picasso|Hachiko|Down|Pisa|Eiffel|Whanganui|Coliseu|Louvre|Pelé|Messi|Neymar|TikTok|Intrafocun'.split('|').sort((a, b) => b.length - a.length);
const MAPA = new Map([...SIGLAS, ...NOMES].map(n => [n.toLowerCase(), n]));
const QN = new RegExp(`(?<![${L}\\p{N}])(${[...MAPA.keys()].map(k => k.replace(/ /g, '\\s+')).join('|')})(?![${L}\\p{N}])`, 'giu');
const nome = m => MAPA.get(m.toLowerCase().replace(/\s+/g, ' '));
const grita = t => { const a = (t.match(/\p{L}/gu) || []).length, b = (t.match(/\p{Lu}/gu) || []).length; return a > 3 && b / a > .7 };
const AMBIG = /^(ia|sp|mg|tea|cia|mit|natal|gana|roma|salvador|fortaleza|recife|oscar|amazonas|apple|chile)$/;
export function calmo(t) {
  t = String(t || '').replace(/\*/g, '').replace(/\s+/g, ' ').trim(); if (!grita(t)) return t;
  t = t.toLowerCase().replace(QN, (m, _, i, s) => {
    const l = m.toLowerCase();
    if (AMBIG.test(l)) {
      const a = s.slice(0, i), ok = l === 'natal' ? !/(cidade|terra)\s$/.test(a) : l === 'ia' ? /(?<!\p{L})(a|da|de|na|com|por|pela|uma|usa|usando|usam)\s$/u.test(a) : l === 'gana' ? /(?<!\p{L})em\s$/u.test(a) : l === 'salvador' ? /(?<!\p{L})(em|de)\s$/u.test(a) : l === 'fortaleza' || l === 'recife' ? /(?<!\p{L})em\s$/u.test(a) : l === 'oscar' || l === 'chile' || l === 'roma' || l === 'amazonas' || l === 'apple' ? true : /^(sp|mg|tea|cia|mit)$/.test(l) ? /(?<!\p{L})(em|do|no|a|da|com)\s$/u.test(a) && l !== 'tea' : false;
      if (!ok) return m;
    }
    return nome(m);
  });
  t = t.replace(/(?<!\p{L})(chamad[oa]|batizad[oa] de|apelidad[oa] de|de nome)\s+(\p{Ll})/gu, (m, a, b) => a + ' ' + b.toUpperCase());
  t = t.replace(/(?<!\p{L})(us|r)\$/gu, m => m.toUpperCase());
  return t.replace(/(^|[.!?…]["”»)]?\s+|^["“«(]|[.!?…]\s+["“«(])(\p{Ll})/gu, (m, a, b) => a + b.toUpperCase());
}
const ponto = t => /[.!?…:]["”»)]?$/.test(t) ? t : t.replace(/[\s,;–—-]+$/, '') + '.';
/* ---------- entende o post ---------- */
const QT = Object.entries(TEMAS).map(([k, q]) => [k, new RegExp(`(?<!${L})(?:${q})(?!${L})`, 'giu')]);
const notas = t => { const N = {}; for (const [k, q] of QT) { const n = new Set((t.match(q) || []).map(x => x.toLowerCase())).size; if (n) N[k] = n } return N };
const melhor = N => Object.entries(N).sort((a, b) => b[1] - a[1] || PRIO.indexOf(a[0]) - PRIO.indexOf(b[0]))[0]?.[0] || '';
const PRIO = ['animais', 'saude', 'natureza', 'espaco', 'bondade', 'educacao', 'mente', 'tela', 'historia', 'cidade', 'relacoes', 'familia', 'trabalho', 'ciencia'];
const ARRASTA = /arrast|deslize|(?:para|pro) o? ?lado|swipe|@\w/i;
export function entende(slides) {
  const T = slides.map(t => String(t || '').split('\n').map(calmo).filter(Boolean).map((x, i, A) => i < A.length - 1 ? ponto(x) : x).join(' ')).filter(t => /\p{L}{2}/u.test(t) && !(ARRASTA.test(t) && t.length < 60));
  if (!T.length) return null;
  const capa = T[0], resto = T.slice(1), tudo = T.join(' ');
  const listada = /(?<!\p{L})(o que aconteceu|coisas|notícias?|fatos|curiosidades|motivos|sinais|hábitos|dicas|lugares|formas|maneiras|jeitos|frases|lições|invenções|descobertas|países que|filmes que|atores que|verdades|razões|regras|perguntas)(?!\p{L})/iu.test(capa);
  const temas = resto.map(t => melhor(notas(t))).filter(Boolean);
  const lista = resto.length >= 2 && (listada || resto.length >= 3 && new Set(temas).size >= 3 && new Set(temas).size > resto.length / 2);
  const boas = /(?<!\p{L})(bo[am]s?|melhores|felizes|esperança|positiv\p{L}*|incríve\p{L}*)(?!\p{L})/iu.test(capa) && /(?<!\p{L})(aconteceu|aconteceram|notícias?|coisas|mundo|semana)(?!\p{L})/iu.test(capa);
  const grave = T.some(t => GRAVE.test(t) && !ALIVIO.test(t));
  const N = {}; T.forEach((t, i) => { for (const [k, n] of Object.entries(notas(t))) N[k] = (N[k] || 0) + n * (i ? 1 : 1.5) });
  return { T, capa, resto, lista, boas: boas && !grave, grave, tema: melhor(N), listada, tudo };
}

const roda = (A, v) => A.map((_, i) => A[(i + v) % A.length]);
const semNumero = t => t.replace(/^\s*(?:\d{1,2}\s*[.)º°-]\s+|\d{1,2}\.\s*)(?=\p{L})/u, '');
const pergunta = t => /\?["”»)]?$/.test(t);

/* ---------- forma: de 3 a 6 parágrafos, cada um com 3 a 5 linhas na tela do celular ---------- */
const LARGURA = 46;
export const linhas = t => t.split('\n').reduce((n, p) => { let l = 1, u = 0; for (const w of p.split(' ')) { const c = [...w].length; if (u && u + 1 + c > LARGURA) { l++; u = c } else u += (u ? 1 : 0) + c } return n + l }, 0);
const MIN = 3, MAX = 5;
const frases = t => ponto(t.replace(/\s+/g, ' ').trim()).split(/(?<=[.!?…]["”»)]?)\s+(?=["“«(]?[\p{Lu}\d])/u);
/* frase comprida demais para um parágrafo: só separa onde a segunda parte se sustenta sozinha */
const parte = f => { if (linhas(f) <= MAX) return [f]; const C = [...f.matchAll(/(?:;\s+|,\s+(?=(?:mas|porém|e|porque|enquanto|já|então|assim)\s))/giu)].map(m => [m.index, m[0].length]).filter(([i]) => i > 50 && f.length - i > 30).sort((a, b) => Math.abs(a[0] - f.length / 2) - Math.abs(b[0] - f.length / 2)); if (!C.length) return [f]; const [i, n] = C[0], b = f.slice(i + n); return [...parte(ponto(f.slice(0, i))), ...parte(b[0].toUpperCase() + b.slice(1))] };
/* ---------- acervo: o que se sabe sobre o assunto deste texto ---------- */
const AMPLO = new Set(['especies', 'medicina', 'pesquisa', 'escola', 'trabalho', 'criancas', 'comida', 'invencao', 'espaco', 'decisao', 'idosos', 'imaginacao', 'voluntario', 'arvores', 'dinheiro', 'familia', 'corpo']);
const BICHO = re('animal|animais|cachorr\\p{L}*|cão|cães|gat[oa]s?|pets?|filhotes?');
const ACERVO = SABER.map(([k, q, p, f, sobrio]) => ({ k, q: new RegExp(`(?<!${L})(?:${q})(?!${L})`, 'giu'), p, f, sobrio }));
const chaves = t => new Set((t.toLowerCase().match(/[\p{L}\d]{5,}/gu) || []).map(w => w.slice(0, 6)));
function vale(x, t) { const m = /^\?(.+?)\? /.exec(x); if (m && !new RegExp(m[1], 'iu').test(t)) return ''; x = m ? x.slice(m[0].length) : x; const A = chaves(x), B = chaves(t); let n = 0; for (const w of A) if (B.has(w)) n++; return n > A.size * .6 ? '' : x }
function busca(t, grave) {
  return ACERVO.map(a => { const m = [...new Set((t.match(a.q) || []).map(x => x.toLowerCase()))], n = m.length; return { ...a, n: n && (n + m.join('').length * .02 + (AMPLO.has(a.k) ? 0 : 1.5)) } })
    .filter(a => a.n && (!grave || a.sobrio) && (a.k !== 'abrigo' || BICHO.test(t))).sort((a, b) => b.n - a.n)
    .map(a => ({ ...a, p: a.p.map(x => vale(x, t)).filter(Boolean), f: a.f.map(x => vale(x, t)).filter(Boolean) }));
}
/* o app avisa quando o assunto ainda não está no acervo */
export const conhece = slides => { const e = entende(slides); return !!e && busca(e.tudo, e.grave).some(a => a.p.length || a.f.length) };

/* capa que só fala do post ("você não ficou sabendo", "veja isto") não entra na legenda */
const SOBRE_POST = /(?<!\p{L})(você (não|nunca|provavelmente) (vai acreditar|sabia|ficou sabendo|viu|conhec\p{L}*)|não ficou sabendo|vej[ao]m?|olh[ae]m?|descubr\p{L}*|slides?|carross\p{L}*|post|prepare-se)(?!\p{L})/iu;
const TOTAL = 6;
export function legenda(slides, v = 0, tam = 'completa') {
  const e = entende(slides); if (!e) return '';
  const curta = tam === 'curta', usados = new Set(), cabe = (p, x) => linhas(p + ' ' + x) <= MAX;
  const A = busca(e.tudo, e.grave), pega = x => { usados.add(x); return x };
  /* frase curta sobre o mesmo assunto, para completar um parágrafo */
  const curtas = B => B.flatMap(a => roda(a.f, v % (a.f.length || 1))).filter(x => !usados.has(x));
  const completa = (p, B, min = MIN) => { for (const x of curtas(B)) { if (linhas(p) >= min) break; if (cabe(p, x)) p += ' ' + pega(x) } return p };
  const junta = Q => { const M = []; let p = ''; for (const f of Q) { if (p && !cabe(p, f)) { M.push(p); p = f } else p = p ? p + ' ' + f : f } if (p) M.push(p); return M };
  let M = [];

  if (e.lista) {
    const F = e.resto.map(semNumero), nomes = F.every(f => f.length < 34 && !/[.!?,]./.test(f)), titulo = e.boas || SOBRE_POST.test(e.capa) ? '' : e.capa.replace(/[.:]+$/, '');
    if (nomes) {
      const N = F.map((f, i) => { const t = f.replace(/[.\s]+$/, ''); return (i || titulo && !pergunta(titulo)) && /^(você|não|nunca|sempre)\s/iu.test(t) ? t[0].toLowerCase() + t.slice(1) : t });
      let p = titulo ? titulo + (pergunta(titulo) ? ' ' : ': ') : '', vazio = true;
      N.forEach((x, i) => { const fim = i === N.length - 1, y = p + (vazio ? '' : fim ? ' e ' : ', ') + x; if (!vazio && linhas(y + '.') > MAX) { M.push(p + '.'); p = x[0].toUpperCase() + x.slice(1) } else p = y; vazio = false }); M.push(p + '.');
      M[M.length - 1] = completa(M[M.length - 1], A);
    } else {
      /* um parágrafo por assunto; se passar do limite, junta os vizinhos mais curtos */
      let G = roda(F.map(f => ({ t: junta(frases(f).flatMap(parte)), de: f })), e.boas ? v % F.length : 0).flatMap(g => g.t.map(t => ({ t, de: g.de })));
      const teto = curta ? 3 : TOTAL;
      if (curta) G = G.slice(0, 5);
      while (G.length > teto) { let m = -1, b = 99; for (let i = 0; i + 1 < G.length; i++) { const n = linhas(G[i].t + ' ' + G[i + 1].t); if (n <= MAX && n < b) { b = n; m = i } } if (m < 0) { G = G.slice(0, teto); break } G.splice(m, 2, { t: G[m].t + ' ' + G[m + 1].t, de: G[m + 1].de }) }
      if (titulo) { const t = titulo + (pergunta(titulo) ? '' : '.'); if (cabe(t, G[0].t)) G[0].t = t + ' ' + G[0].t; else if (G.length < teto) G.unshift({ t, de: titulo }); }
      M = G.map(g => { const B = busca(g.de, e.grave); return completa(completa(g.t, B, MAX), A) });
      /* o que ainda ficou curto se junta ao vizinho */
      for (let i = 0; i < M.length && M.length > 1; i++) if (linhas(M[i]) < MIN) { const j = i + 1 < M.length && cabe(M[i], M[i + 1]) ? i : i && cabe(M[i - 1], M[i]) ? i - 1 : -1; if (j >= 0) { M.splice(j, 2, M[j] + ' ' + M[j + 1]); i = -1 } }
    }
  } else {
    let T = e.T.length > 1 && SOBRE_POST.test(e.capa) && !/^(el[ea]s?|iss[oa]|ess[ea]s?|dele|dela)(?!\p{L})/iu.test(e.resto[0]) ? e.resto : e.T;
    T = T.map(ponto).filter((f, i, B) => !B.slice(0, i).some(g => g.toLowerCase().includes(f.toLowerCase().replace(/[.!?]$/, ''))));
    M = junta(T.flatMap(frases).flatMap(parte)).slice(0, TOTAL);
    M[M.length - 1] = completa(M[M.length - 1], A);
  }

  /* contexto: primeiro o assunto principal, depois os que também aparecem no post */
  const alvo = curta ? 3 : Math.min(TOTAL, Math.max(3, e.lista && M.length > 3 ? M.length : M.length + 3)), C = [], perto = A.filter(a => e.lista || a.n > A[0].n * .7 && (!AMPLO.has(a.k) || AMPLO.has(A[0].k))), fila = perto.slice(0, 4).map((a, i) => ({ ...a, p: i ? a.p : roda(a.p, v % (a.p.length || 1)) }));
  if (fila.length > 1 && v % 2 && fila[1].n > fila[0].n * .6) fila.unshift(fila.splice(1, 1)[0]);
  for (let k = 0; k < fila.length && M.length + C.length < alvo; k++) { let n = 0; const lim = e.lista && fila.length > 1 ? 1 + !k : 3; for (const x of fila[k].p) { if (M.length + C.length >= alvo || n >= lim) break; if (![...usados].some(u => parecidas(u, x))) { C.push(pega(x)); n++ } } }
  for (const a of [...fila, ...A]) for (const x of a.p) if (M.length + C.length < (fila.includes(a) ? alvo : 3) && !usados.has(x) && ![...usados].some(u => parecidas(u, x))) C.push(pega(x));
  /* às vezes o texto começa pelo assunto e só depois chega ao fato do slide */
  if (!e.lista && !e.grave && M.length === 1 && C.length > 1 && v % 3 === 2) return [C[0], M[0], ...C.slice(1)].join('\n\n');
  return [...M, ...C].join('\n\n');
}
function parecidas(a, b) { if (a === b) return true; const A = chaves(a), B = chaves(b); let n = 0; for (const w of A) if (B.has(w)) n++; return n >= Math.min(A.size, B.size) * .55 }
