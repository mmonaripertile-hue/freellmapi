/* Redator de legendas da Intrafocun. Roda no aparelho, sem internet.
   Regra principal: fato só sai dos slides. O repertório abaixo traz ganchos, comentários e fechos que não afirmam nada de novo sobre a notícia. */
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

/* ruim: aumento do que faz mal, perda, ameaça. bom: sinais claros de avanço. Sem sinal claro, o texto fica neutro */
const RUIM = re('aument\\p{L}*|cresce\\p{L}*|pior\\p{L}*|ameaç\\p{L}*|extin\\p{L}*|destru\\p{L}*|incêndios?|queimadas?|crises?|recorde de calor|fome|golpes?|fraudes?|pres[oa]s?|perdeu|perderam|perda|multad\\p{L}*|proibiu livros|contamin\\p{L}*|falsific\\p{L}*|mentiu|enganad\\p{L}*|demitid\\p{L}*|risco');
const BOM = re('aprov\\p{L}*|caiu|caíram|reduz\\p{L}*|desenvolv\\p{L}*|descobr\\p{L}*|elimin\\p{L}*|cri(?:ou|aram|a|am)|salv\\p{L}*|recuper\\p{L}*|cura|curou|curad\\p{L}*|plant\\p{L}*|menor nível|primeir[oa]|volt(?:ou|aram)|proteg\\p{L}*|transform\\p{L}*|test(?:a|am|ando|ou|aram)|congel\\p{L}*|detect\\p{L}*|ajud\\p{L}*|do(?:ou|aram|a|am|ação|ações)|arrecad\\p{L}*|resgat\\p{L}*|constru\\p{L}*|gratuit\\p{L}*|grátis|inaugur\\p{L}*|limp\\p{L}*|cuid\\p{L}*|voluntári\\p{L}*|gentileza|adotad\\p{L}*|reconhec\\p{L}*|troc\\p{L}*|rejeit\\p{L}*');
const PESSOAL = re('você|vocês|seus?|suas?|a gente|quem|se');
const PEDE_BOM = new Set(['natureza', 'saude', 'bondade', 'cidade']), PEDE_VOCE = new Set(['mente', 'relacoes']);
const cabe = (tema, t, boas) => !(PEDE_BOM.has(tema) && !boas && !BOM.test(t)) && !(PEDE_VOCE.has(tema) && !PESSOAL.test(t)) && !(!PEDE_VOCE.has(tema) && !boas && RUIM.test(t) && !ALIVIO.test(t));
/* ---------- comentários: só entram quando o slide fala daquilo ---------- */
const COM = [
 ['animais', 'lei|leis|proíb\\p{L}*|proib\\p{L}*|aprov\\p{L}*|reconhec\\p{L}*', ['Quem convive com um bicho já sabia disso. A diferença é ver a lei começando a enxergar também.', 'Para quem já foi recebido na porta por um rabo abanando, nem precisava estar escrito. Mas é bom que esteja.', 'Leis assim mudam a forma como uma sociedade inteira olha para quem não pode se defender falando.']],
 ['animais', 'esper\\p{L}*', ['Tem lealdade que a gente não consegue explicar, só consegue respeitar.', 'Os animais não medem o tempo como a gente. Talvez por isso não saibam desistir de quem amam.']],
 ['animais', 'salv\\p{L}*|resgat\\p{L}*|adot\\p{L}*|abrigos?|presentes?|natal', ['Para quem vive num abrigo, um gesto desses é a prova de que alguém lembrou.', 'Um animal não sabe agradecer com palavras. Ainda assim, quem já ajudou um sabe exatamente como é o agradecimento.', 'Nenhum deles pediu nada. Alguém simplesmente decidiu se importar.']],
 ['animais', '', ['Quanto mais a gente presta atenção nos animais, mais difícil fica achar que só nós sentimos o mundo.', 'Os animais seguem ensinando muito para quem para e observa.']],
 ['natureza', 'desmatamento|florestas?|amazônia|árvores?|reflorest\\p{L}*', ['Floresta em pé não faz barulho. Talvez por isso a gente precise falar dela quando a notícia é boa.', 'Uma árvore leva décadas para crescer e minutos para cair. Por isso cada avanço nessa área pesa tanto.', 'É o tipo de mudança que quase ninguém percebe no dia a dia, mas que os nossos filhos vão sentir.']],
 ['natureza', 'plásticos?|recicl\\p{L}*|poluição|oceanos?|mar|mares|praias?', ['O que a gente joga fora não desaparece, só muda de lugar. Por isso ideias assim importam.', 'O mar devolve tudo o que recebe. É bom ver gente trabalhando para que ele receba coisa melhor.']],
 ['natureza', '', ['A natureza costuma responder rápido quando a gente dá uma chance a ela.', 'Cuidar do lugar onde se vive deveria ser a coisa mais óbvia do mundo. Aos poucos, vai voltando a ser.']],
 ['saude', 'exames?|detect\\p{L}*|sintomas?|diagnóstic\\p{L}*', ['Quem já viu a doença chegar em alguém da família sabe o valor de descobrir cedo.', 'Em saúde, tempo é quase tudo. Descobrir antes pode mudar o rumo de uma família inteira.']],
 ['saude', 'cirurgia\\p{L}*|quimioterapia|tumor\\p{L}*|câncer|tratamentos?', ['Para quem já acompanhou um tratamento de perto, menos sofrimento já é uma notícia enorme.', 'Por trás de cada avanço desses existe muita gente que não aceitou que "sempre foi assim".']],
 ['saude', 'mãe para filho', ['São crianças que começam a vida com uma preocupação a menos, e pais que podem respirar.', 'É o resultado de anos de um trabalho que quase nunca aparece na capa do jornal.']],
 ['saude', 'elimin\\p{L}*|vacinas?|erradic\\p{L}*', ['Prevenir não rende manchete. Mas é o que evita que muita história termine cedo demais.', 'Por trás disso há anos de um trabalho que quase nunca aparece na capa do jornal.']],
 ['saude', '', ['Enquanto a gente toca a vida, tem gente em laboratórios e hospitais trabalhando para que ela dure mais e doa menos.', 'Cada passo da medicina tem um rosto por trás: o de alguém que estava esperando por ele.']],
 ['educacao', 'bullying', ['Por muito tempo, quem machucava seguia em frente e quem era machucado carregava a marca. A mensagem aqui é outra: caráter também conta.', 'Nota alta mostra o que alguém sabe. A forma como trata os outros mostra quem a pessoa é.', 'Quem já passou por isso na escola sabe que não era "só brincadeira".']],
 ['educacao', 'livros?|leitura|bibliotecas?', ['Um livro na mão certa, na hora certa, muda o tamanho do mundo de uma criança.', 'Tem presente que acaba no dia seguinte. E tem livro.']],
 ['educacao', '', ['O que acontece numa sala de aula hoje aparece no mundo inteiro daqui a alguns anos.', 'Educação demora para dar resultado. É justamente por isso que vale começar logo.']],
 ['cidade', 'pedestres?|faixas? separadas?', ['Quem anda com pressa e quem anda sem pressa cabem na mesma cidade. Só precisava alguém pensar nos dois.', 'Às vezes, melhorar a vida de todo mundo começa por algo simples como a calçada.']],
 ['cidade', '', ['Uma cidade boa se mede pelo quanto ela facilita o dia de quem vive nela.', 'Mudanças pequenas na rua viram mudanças grandes na rotina.']],
 ['bondade', 'voluntári\\p{L}*|arrecad\\p{L}*|doou|doação|doações|doaram', ['Ninguém tinha obrigação nenhuma. Bastou alguém se importar e começar.', 'É fácil achar que um gesto só não faz diferença. Histórias assim lembram o contrário.']],
 ['bondade', 'salvou|salvaram|resgat\\p{L}*|herói|heróis', ['Coragem, muitas vezes, é só alguém que decidiu não olhar para o outro lado.', 'Tem gente que passa. E tem gente que para e ajuda.']],
 ['bondade', '', ['A maioria dos gestos bons acontece sem câmera. Ainda bem que alguns chegam até a gente.', 'Gentileza é uma dessas coisas que crescem quando alguém divide.']],
 ['familia', 'avós?|avôs?|idos[oa]s?', ['Quem cuidou da gente a vida inteira também merece ser cuidado com calma e dignidade.', 'O tempo passa para todo mundo. O jeito como tratamos os mais velhos diz muito sobre o futuro que queremos ter.']],
 ['familia', 'adotad[oa]s?|adotou (?:um|uma|o|a) (?:menin|crian|filh|bebê)\\p{L}*', ['Família também é uma escolha que se renova todos os dias.', 'Às vezes, o lugar onde a gente pertence só aparece quando alguém abre a porta.']],
 ['familia', 'crianças?|bebês?', ['Tudo o que se faz bem por uma criança continua fazendo efeito muito depois.', 'Uma criança não esquece quem fez ela se sentir segura.']],
 ['familia', '', ['No fim das contas, quase tudo o que importa de verdade tem nome e senta à mesa com a gente.', 'Família nem sempre é simples. Mas costuma ser para onde a gente volta.']],
 ['trabalho', 'demissão|demitiu\\p{L}*|largou|deixou o emprego', ['Mudar de vida assusta. Ficar onde já não faz sentido também, só que mais devagar.', 'Nem todo recomeço parece bonito no primeiro dia. Alguns só fazem sentido olhando para trás.']],
 ['trabalho', 'jornada|semana de quatro dias|férias|descans\\p{L}*', ['Trabalhar melhor não precisa significar viver menos.', 'Descanso não é prêmio por bom comportamento. É parte do que faz o resto funcionar.']],
 ['trabalho', '', ['Trabalho ocupa boa parte da vida. Vale pensar em como e por que a gente entrega esse tempo.', 'Dinheiro resolve muita coisa. Só não escolhe por nós o que fazer com o tempo.']],
 ['espaco', '', ['Olhar para o espaço tem esse efeito: nossos problemas não somem, mas voltam ao tamanho certo.', 'Quanto mais longe a gente enxerga, mais percebe o quanto ainda não sabe.']],
 ['historia', '', ['O passado não está tão longe quanto parece. Às vezes está só esperando alguém prestar atenção.', 'Gente de outra época, com medos e sonhos bem parecidos com os nossos.']],
 ['tela', '', ['Depois de saber disso, fica difícil assistir com os mesmos olhos.', 'Boa parte da magia acontece longe da câmera.']],
 ['mente', 'cansad\\p{L}*|cansaço|estresse|descans\\p{L}*|sono|dormir', ['Descansar também é uma decisão. E, muitas vezes, a mais difícil de tomar.', 'O corpo costuma avisar antes. A gente é que aprendeu a não escutar.']],
 ['mente', 'foco|celular|dopamina|atividades?|distra\\p{L}*', ['A atenção virou uma das coisas mais disputadas que você tem. Vale escolher para onde ela vai.', 'Fazer uma coisa de cada vez parece pouco. Tente por um dia e veja o que muda.']],
 ['mente', 'disciplina|hábitos?|rotina|procrastin\\p{L}*', ['Ninguém muda de um dia para o outro. Muda de um dia depois do outro.', 'Motivação aparece quando quer. O que sustenta é o que você faz nos dias em que ela não vem.']],
 ['mente', 'medos?|ansiedade|ansios\\p{L}*|coragem', ['Sentir medo não significa que você está no caminho errado. Às vezes, significa que o passo importa.', 'Dar nome ao que se sente já deixa o peso um pouco menor.']],
 ['mente', '', ['Muita coisa muda por fora quando a gente finalmente arruma por dentro.', 'Você não precisa resolver tudo hoje. Precisa só não se abandonar no caminho.']],
 ['relacoes', 'solidão|sozinh[oa]s?|términos?|traição|saudade', ['Tem fim que dói e, ainda assim, abre espaço.', 'Nem toda ausência é vazio. Algumas viram lugar para a gente se encontrar.']],
 ['relacoes', '', ['Quem gosta de você de verdade deixa o seu dia mais leve, e não mais confuso.', 'Relações boas são feitas de detalhes que ninguém publica.']],
 ['ciencia', '', ['Muita coisa que hoje é comum já foi, um dia, uma ideia que pareceu absurda.', 'Curiosidade continua sendo uma das forças mais poderosas que a gente tem.']]
].map(([t, q, c]) => ({ t, q: q ? re(q) : null, c }));

/* ---------- ganchos (primeira linha, a que aparece antes do "mais") ---------- */
const GANCHO = {
  boas: ['As melhores notícias do mundo quase nunca são as que fazem mais barulho.', 'Enquanto o noticiário falava de problemas, isto aqui também estava acontecendo.', 'Se o mundo anda parecendo pesado demais, leia isto antes de continuar o seu dia.', 'Muita coisa boa aconteceu e passou direto pelo seu feed.', 'Nem tudo está piorando. Só que isso raramente vira manchete.'],
  lista: ['Algumas coisas a gente só entende quando vê reunidas.', 'Separadas, parecem só curiosidades. Juntas, contam uma história bem maior.', 'O mundo é bem mais interessante do que parece na correria do dia.', 'Você provavelmente não ouviu falar de tudo isto. E vale a pena saber.'],
  animais: ['Eles não falam. Mas quem presta atenção entende.', 'Tem gente que chama de "só um bicho". Quem convive com um sabe que nunca foi só isso.', 'Se você já amou um animal, esta aqui vai te pegar.', 'A forma como tratamos os animais diz muito sobre quem somos.'],
  natureza: ['O planeta também tem notícia boa para dar.', 'Dá para mudar o rumo das coisas. E isto aqui é um sinal.', 'A gente se acostumou a ouvir só o pior sobre o meio ambiente. Hoje a conversa é outra.', 'Cuidar da natureza parece papo antigo, até o resultado aparecer.'],
  saude: ['Tem notícia que muda a vida de quem estava só esperando por ela.', 'Isto aqui pode parecer distante, até ser com alguém que você ama.', 'A medicina deu mais um passo, e ele merece a sua atenção.', 'Por trás desta notícia existem famílias inteiras respirando um pouco melhor.'],
  ciencia: ['Parece coisa de filme, mas está acontecendo.', 'Alguém fez uma pergunta que ninguém estava fazendo. E olha no que deu.', 'O futuro costuma chegar assim: sem avisar.', 'De vez em quando, a ciência entrega algo que faz a gente parar para ler duas vezes.'],
  espaco: ['Olhe para cima por um minuto.', 'Existe muito mais lá fora do que cabe na nossa rotina.', 'O universo tem um jeito de deixar qualquer um sem palavras.'],
  educacao: ['O que se ensina numa escola vai muito além da matéria.', 'Existe uma lição aqui que não cai na prova.', 'Aprender muda a gente. E, às vezes, muda o mundo em volta também.'],
  bondade: ['Ainda tem muita gente boa no mundo. Esta é uma prova.', 'Um gesto, uma pessoa, e o dia de muita gente mudou.', 'Quando parecer que ninguém se importa, lembre desta história.', 'Ninguém era obrigado a fazer isto. E mesmo assim alguém fez.'],
  familia: ['Algumas coisas valem mais do que qualquer conquista.', 'Leia pensando em alguém da sua família.', 'Tem cuidado que não aparece em foto nenhuma, mas sustenta tudo.'],
  cidade: ['E se a cidade fosse pensada para quem vive nela?', 'Uma ideia simples, daquelas que fazem a gente perguntar: por que ninguém fez isso antes?', 'Tem solução que começa na calçada.'],
  trabalho: ['Quanto do seu tempo ainda é realmente seu?', 'Trabalhar é preciso. Viver também.', 'Nem todo mundo mede sucesso do mesmo jeito.'],
  mente: ['Talvez você precise ler isto com calma.', 'Isto aqui não é sobre fazer mais. É sobre se entender melhor.', 'Tem coisa que a gente sente há tempos e só entende quando alguém coloca em palavras.', 'Pare um minuto. Este é para você.'],
  relacoes: ['Tem gente que passa pela nossa vida. E tem gente que fica no jeito como a gente vive.', 'Você merece relações em que não precise se diminuir para caber.', 'Isto aqui é sobre o que a gente sente e quase nunca diz.'],
  tela: ['Você viu na tela. Mas esta parte pouca gente conhece.', 'Por trás de toda grande cena existe uma história que não aparece nos créditos.', 'Aposto que você não sabia deste detalhe.'],
  historia: ['Tem história que parece inventada. Esta não é.', 'O passado ainda guarda muita coisa para contar.', 'Volte no tempo por um minuto.'],
  grave: ['Esta não é uma leitura fácil. Mas é uma leitura necessária.', 'Algumas histórias precisam ser contadas com cuidado.', 'Antes de seguir em frente, vale parar aqui um instante.'],
  serio: ['Isto aqui pede a nossa atenção.', 'Tem notícia que incomoda. E é bom que incomode.', 'Vale parar um minuto para isto.', 'Nem tudo o que importa é fácil de ler.'],
  geral: ['Tem coisa que a gente lê e fica pensando o resto do dia.', 'Vale parar um minuto para isto.', 'O mundo ainda consegue surpreender quem presta atenção.', 'Parece um detalhe pequeno. Olhe de novo.']
};

/* ---------- fechos: terminam a ideia, sem pedir nada ---------- */
const FECHO = {
  boas: ['O mundo continua cheio de problemas. Mas também continua cheio de gente tentando resolver.', 'Saber do que dá certo não é ignorar o que está errado. É lembrar que vale a pena continuar.', 'Que hoje sobre um pouco mais de espaço para a esperança.', 'Coisas boas acontecem todos os dias. Às vezes, só falta alguém contar.'],
  lista: ['No fim, curiosidade é isso: sair um pouco diferente de como você entrou.', 'O mundo fica maior cada vez que a gente aprende uma coisa nova.', 'Tem sempre mais para descobrir do que a gente imagina.'],
  animais: ['Se eles sentem, a responsabilidade é nossa.', 'Um mundo mais gentil com os animais acaba sendo mais gentil com todo mundo.', 'Eles nos dão tanto sem pedir quase nada. O mínimo é cuidar.', 'No fundo, respeitar quem não tem voz é uma das formas mais bonitas de ser humano.'],
  natureza: ['Quando a gente cuida, ela responde.', 'O futuro também é feito das coisas que decidimos não destruir.', 'Ainda há muito a fazer. Mas agora há também um motivo a mais para continuar.'],
  saude: ['Um dia, isto pode fazer diferença para alguém que você ama.', 'Esperança, às vezes, tem jaleco e passa noites sem dormir.', 'Que chegue logo a quem mais precisa.'],
  ciencia: ['E pensar que tudo começou com alguém curioso.', 'O impossível costuma ser só o que ainda não tentaram direito.', 'O amanhã está sendo construído agora, por gente que resolveu perguntar "e se?".'],
  espaco: ['Somos pequenos. E, ainda assim, capazes de olhar para tudo isso e nos encantar.', 'Tem noite em que vale a pena só olhar para o céu.'],
  educacao: ['Porque formar pessoas é bem mais do que aprovar alunos.', 'O mundo que a gente quer começa bem antes da vida adulta.', 'Conhecimento abre portas. Caráter decide o que se faz depois delas.'],
  bondade: ['O bem que a gente faz quase nunca termina onde a gente vê.', 'Talvez a gente não consiga mudar o mundo inteiro. Mas o de alguém, quase sempre dá.', 'Que não falte gente assim. E que, quando der, a gente seja uma delas.'],
  familia: ['Se der, abrace alguém da sua família hoje.', 'O tempo com quem a gente ama nunca parece muito. Porque nunca é.', 'Cuidar de quem é nosso continua sendo uma das coisas mais importantes que existem.'],
  cidade: ['Boas ideias nem sempre são grandes. Mas fazem muita gente caminhar melhor.', 'No fim, uma cidade é feita de pessoas, e não de prédios.'],
  trabalho: ['Que o trabalho caiba na vida, e não o contrário.', 'Tempo é a única coisa que ninguém consegue ganhar de volta.'],
  mente: ['Vá no seu ritmo. Mas vá.', 'Seja paciente com quem você está se tornando.', 'Um passo pequeno, dado hoje, ainda é um passo.', 'Dias difíceis também passam.'],
  relacoes: ['Escolha ficar perto de quem faz bem para a sua paz.', 'Amor de verdade não deixa a gente em dúvida o tempo todo.', 'Cuide de quem cuida de você. E não se esqueça de se incluir nisso.'],
  tela: ['Algumas histórias continuam muito depois que a tela apaga.', 'É por detalhes assim que certas obras nunca saem da nossa cabeça.'],
  historia: ['Conhecer o que veio antes ajuda a entender o que somos agora.', 'O tempo passa. As boas histórias ficam.'],
  grave: ['Falar sobre isso, com respeito, também é uma forma de cuidado.', 'Fica o respeito por quem viveu isto.', 'Que exista mais cuidado e mais humanidade daqui para a frente.'],
  serio: ['Olhar para o problema é o primeiro passo para mudar alguma coisa.', 'Saber também é uma forma de não aceitar como normal.', 'Que isso não passe batido.', 'Incomodar-se também é um começo.'],
  geral: ['Fica a reflexão.', 'Às vezes, é o detalhe que muda o jeito como a gente vê o resto.', 'O mundo fica mais interessante quando a gente presta atenção.']
};
const SOLTOS = ['É o tipo de coisa que parece pequena, mas diz muito sobre como as pessoas vivem.', 'Detalhes assim lembram que quase sempre existe mais de um jeito de fazer as coisas.', 'Nem tudo precisa ser enorme para merecer a nossa atenção.', 'A gente passa por tanta informação todo dia que quase esquece de se espantar.'];
const LIGA = { boas: ['Para começar: ', '', 'Outra que merece atenção: ', '', 'Tem mais: ', '', 'E ainda: ', ''], lista: ['', '', 'Tem mais: ', '', '', 'E ainda: ', ''] };
const ULTIMA = { boas: ['E, para fechar: ', 'E a que mais aquece o coração ficou para o fim: ', 'Por último: '], lista: ['E, para fechar: ', 'Por último: '] };

/* ---------- tira o texto do modo TUDO MAIÚSCULO sem perder os nomes ---------- */
const SIGLAS = 'EUA|UE|ONU|OMS|NASA|HIV|AIDS|DNA|RNA|IA|SUS|USP|HBO|BBC|CNN|FBI|CIA|OTAN|UNESCO|UNICEF|TDAH|TEA|TV|CEO|PIB|IBGE|QI|3D|4K|UTI|SAMU|FIFA|NBA|WWF|MIT|RJ|SP|MG'.split('|');
const NOMES = 'Coreia do Sul|Coreia do Norte|Nova Zelândia|Nova York|Nova Iorque|Nova Délhi|Los Angeles|São Francisco|São Paulo|Rio de Janeiro|Minas Gerais|Belo Horizonte|Porto Alegre|Estados Unidos|Reino Unido|União Europeia|Emirados Árabes Unidos|Emirados Árabes|Arábia Saudita|África do Sul|Costa Rica|Costa do Marfim|Porto Rico|Hong Kong|Sri Lanka|República Tcheca|República Dominicana|El Salvador|Buenos Aires|Cidade do México|Las Vegas|Monte Everest|Machu Picchu|Torre Eiffel|Estátua da Liberdade|Muralha da China|Oriente Médio|América do Sul|América do Norte|América Latina|América Central|Oceano Pacífico|Oceano Atlântico|Oceano Índico|Segunda Guerra Mundial|Primeira Guerra Mundial|Copa do Mundo|Jogos Olímpicos|Papai Noel|Harry Potter|Star Wars|Game of Thrones|Taylor Swift|Leonardo da Vinci|Van Gogh|Albert Einstein|Steve Jobs|Elon Musk|Keanu Reeves|Brasil|Brasília|Bahia|Salvador|Recife|Fortaleza|Ceará|Pernambuco|Paraná|Curitiba|Manaus|Amazonas|Pantanal|Argentina|Chile|Peru|Bolívia|Paraguai|Uruguai|Colômbia|Venezuela|Equador|México|Cuba|Panamá|Guatemala|Honduras|Nicarágua|Jamaica|Haiti|Canadá|Portugal|Lisboa|Espanha|Madri|Barcelona|França|Paris|Itália|Roma|Veneza|Milão|Nápoles|Alemanha|Berlim|Munique|Áustria|Viena|Suíça|Bélgica|Bruxelas|Holanda|Amsterdã|Dinamarca|Copenhague|Suécia|Estocolmo|Noruega|Oslo|Finlândia|Helsinque|Islândia|Irlanda|Escócia|Inglaterra|Londres|Polônia|Varsóvia|Ucrânia|Rússia|Moscou|Hungria|Romênia|Grécia|Atenas|Turquia|Istambul|Croácia|Sérvia|Japão|Tóquio|Quioto|Osaka|China|Pequim|Xangai|Taiwan|Coreia|Seul|Índia|Mumbai|Indonésia|Jacarta|Jakarta|Bali|Sumatra|Tailândia|Bangkok|Vietnã|Filipinas|Malásia|Singapura|Austrália|Sydney|Melbourne|Tasmânia|Irã|Teerã|Iraque|Israel|Jerusalém|Palestina|Gaza|Síria|Líbano|Jordânia|Dubai|Catar|Egito|Cairo|Marrocos|Nigéria|Quênia|Etiópia|Angola|Moçambique|Gana|Uganda|Ruanda|Tanzânia|Madagascar|Europa|Ásia|África|América|Américas|Oceania|Antártida|Ártico|Amazônia|Himalaia|Everest|Maryland|Califórnia|Texas|Flórida|Chicago|Boston|Washington|Havaí|Alasca|Nevada|Ohio|Miami|Alzheimer|Parkinson|Matrix|Instagram|Facebook|YouTube|Google|Apple|Amazon|Netflix|Disney|Tesla|Samsung|Microsoft|Lego|Nokia|Oscar|Hollywood|Marte|Vênus|Júpiter|Saturno|Netuno|Plutão|Via Láctea|Natal|Páscoa|Deus|Jesus|Titanic|Batman|Superman|Marvel|Shakespeare|Einstein|Picasso|Hachiko|Intrafocun'.split('|').sort((a, b) => b.length - a.length);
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
const COMUM = /^(o|a|os|as|um|uma|uns|umas|em|no|na|nos|nas|de|do|da|por|para|com|depois|quando|desde|este|esta|esse|essa|ele|ela|eles|elas|cientistas|pesquisadores|médicos|voluntários|moradores|estudantes|alunos|crianças|professores|uma?|mais|todos|todas|cada|há|existe|existem|agora|hoje|seu|sua|você)(?!\p{L})/iu;
const minus = t => { if (!COMUM.test(t)) return t; const p = t.match(/^[\p{L}\p{N}]+/u)?.[0] || ''; const q = t.slice(0, 40).match(QN); if (q && t.toLowerCase().startsWith(q[0].toLowerCase()) || /^\p{Lu}{2,}/u.test(p) && p.length > 1) return t; return t[0].toLowerCase() + t.slice(1) };

/* ---------- entende o post ---------- */
const QT = Object.entries(TEMAS).map(([k, q]) => [k, new RegExp(`(?<!${L})(?:${q})(?!${L})`, 'giu')]);
const notas = t => { const N = {}; for (const [k, q] of QT) { const n = new Set((t.match(q) || []).map(x => x.toLowerCase())).size; if (n) N[k] = n } return N };
const melhor = N => Object.entries(N).sort((a, b) => b[1] - a[1] || PRIO.indexOf(a[0]) - PRIO.indexOf(b[0]))[0]?.[0] || '';
const PRIO = ['animais', 'saude', 'natureza', 'espaco', 'bondade', 'educacao', 'mente', 'tela', 'historia', 'cidade', 'relacoes', 'familia', 'trabalho', 'ciencia'];
const ARRASTA = /arrast|deslize|(?:para|pro) o? ?lado|swipe|@\w/i;
export function entende(slides) {
  const T = slides.map(calmo).filter(t => /\p{L}{2}/u.test(t) && !(ARRASTA.test(t) && t.length < 60));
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

/* ---------- escreve ---------- */
const roda = (A, v, k = 0) => A[((v * (k ? k : 1)) % A.length + A.length) % A.length];
const sem = t => { let h = 7; for (const c of t) h = (h * 31 + c.codePointAt(0)) >>> 0; return h };
function comenta(t, v, usados, grave, boas) {
  if (grave) return '';
  const N = notas(t), ordem = Object.keys(N).filter(k => cabe(k, t, boas)).sort((a, b) => N[b] - N[a] || PRIO.indexOf(a) - PRIO.indexOf(b));
  const nivel = q => { for (const k of ordem) for (const o of COM) if (o.t === k && !!o.q === q && (!q || o.q.test(t))) { for (let i = 0; i < o.c.length; i++) { const c = o.c[(v + i) % o.c.length]; if (!usados.has(c)) { usados.add(c); return c } } } return '' };
  return nivel(true) || nivel(false);
}
const semNumero = t => t.replace(/^\s*(?:\d{1,2}\s*[.)º°-]\s+|\d{1,2}\.\s*)(?=\p{L})/u, '');
const pergunta = t => /\?["”»)]?$/.test(t);
export function legenda(slides, v = 0, tam = 'completa') {
  const e = entende(slides); if (!e) return '';
  const s = sem(e.tudo), n = s % 97 + v, usados = new Set(), curta = tam === 'curta';
  const serio = !e.lista && !PEDE_VOCE.has(e.tema) && RUIM.test(e.tudo) && !ALIVIO.test(e.tudo);
  const chave = e.grave ? 'grave' : serio ? 'serio' : e.boas ? 'boas' : e.lista && e.tema !== 'mente' && e.tema !== 'relacoes' ? 'lista' : GANCHO[e.tema] && cabe(e.tema, e.tudo, e.boas) ? e.tema : 'geral';
  const P = [roda(GANCHO[chave], n)], fecho = roda(FECHO[chave], n + Math.floor(v / GANCHO[chave].length));
  if (e.lista) {
    const F = e.resto.map(semNumero).map(ponto), miudos = F.every(f => f.length < 75) && F.length > 2;
    if (!e.boas) { const c = e.capa.replace(/[.:]+$/, ''); P.push(pergunta(c) ? c : c + ':') }
    if (miudos) P.push((curta ? F.slice(0, 4) : F).map(f => '• ' + f.replace(/\.$/, '')).join('\n'));
    else {
      const K = e.boas ? 'boas' : 'lista', G = curta ? F.slice(0, 2) : F, pula = G.length > 4 ? 2 : 1;
      G.forEach((f, i) => { const fim = i === G.length - 1 && i > 1; let l = curta ? '' : e.grave ? '' : fim ? roda(ULTIMA[K], n) : LIGA[K][(i + (i ? n % 2 * 2 : 0)) % LIGA[K].length]; if (K === 'boas' && !i && !curta) l = roda(['Para começar: ', ''], n); if (/coração/.test(l) && !/bondade|animais|familia/.test(melhor(notas(f)))) l = 'E, para fechar: '; const c = !curta && (i % pula === 0 || fim) ? comenta(f, n, usados, e.grave, e.boas) : ''; P.push((l ? l + minus(f) : f) + (c ? ' ' + c : '')) });
      if (curta && F.length > 2) P.push(F.length === 3 ? 'E tem mais uma no carrossel.' : `E tem mais ${F.length - 2} no carrossel.`);
    }
  } else {
    const F = e.T.map(ponto), q = pergunta(e.capa) || e.resto.length && e.capa.length < 28;
    if (q && e.resto.length) { P[0] = ponto(e.capa); F.shift() }
    const U = F.filter((f, i) => !F.slice(0, i).some(g => g.toLowerCase().includes(f.toLowerCase().replace(/[.!?]$/, '')))), G = curta ? U.slice(0, 2) : U;
    if (G.length < 3) P.push(G.join(' ')); else { let b = ''; for (const [i, f] of G.entries()) { b += (b ? ' ' : '') + f; if (b.length > 170 || i === G.length - 1) { P.push(b); b = '' } } }
    if (!curta) { const a = comenta(e.tudo, n, usados, e.grave, e.boas), b = G.join(' ').length < 220 ? comenta(e.tudo, n + 1, usados, e.grave, e.boas) : ''; if (a) P.push(a + (b ? '\n\n' + b : '')); else if (chave === 'geral') P.push(roda(SOLTOS, n)) }
  }
  P.push(fecho);
  return P.join('\n\n');
}
