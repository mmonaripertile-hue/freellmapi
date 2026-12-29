/* Acervo do redator: fatos gerais e estáveis por assunto. Cada linha: [assunto, palavras que ligam, parágrafos prontos (3 a 5 linhas), frases curtas].
   Regras para acrescentar: só o que é consenso; sujeito sempre escrito; sem conselho, sem lição de moral, sem falar do post. */
export const SABER = [
/* ---- animais ---- */
['senciencia', 'sencient\\p{L}*|senciência|capazes de sentir|direitos? dos animais|maus-tratos', [
 'Senciência é a capacidade de sentir dor, medo, prazer e apego. Em 2012, neurocientistas reunidos em Cambridge declararam que mamíferos e aves têm no cérebro as bases da consciência.',
 'Na prática, a palavra muda o tratamento jurídico. O animal deixa de ser visto só como propriedade e o sofrimento dele passa a contar em decisões sobre criação, transporte, abate e punição por maus-tratos.',
 'A União Europeia já trata os animais como seres sencientes em seu tratado desde 2009. No Brasil, a pena para maus-tratos a cães e gatos subiu em 2020 e pode chegar a cinco anos de prisão.'],
 ['Senciência é isso: sentir dor, medo, prazer e apego.', 'A União Europeia já reconhece isso em tratado desde 2009.']],
['cachorro', 'cachorr\\p{L}*|cão|cães|vira-latas?|hachiko|filhotes? de cachorro', [
 'O cachorro foi o primeiro animal domesticado pelo ser humano, há pelo menos 15 mil anos, antes mesmo da agricultura. Ele descende de lobos antigos que passaram a viver perto dos acampamentos.',
 'O olfato de um cão tem até 300 milhões de receptores, contra cerca de 6 milhões no nosso nariz. É por isso que alguns são treinados para encontrar pessoas soterradas, drogas e até certos tipos de doença.',
 'Quando um cão e o tutor se olham com calma, os dois liberam ocitocina, o mesmo hormônio envolvido no vínculo entre mãe e bebê. O efeito foi medido por pesquisadores japoneses em 2015.'],
 ['O cão convive com a gente há pelo menos 15 mil anos.', 'O faro de um cão tem dezenas de vezes mais receptores que o nosso.']],
['gato', 'gat[oa]s?|gatinh\\p{L}*|felinos?', [
 'Os gatos se aproximaram das pessoas há cerca de 10 mil anos, quando os primeiros estoques de grãos começaram a atrair ratos. Ninguém precisou capturar: eles vieram atrás da comida e foram ficando.',
 'Gatos adultos quase não miam entre si. O miado é usado principalmente com as pessoas, e muitos tutores aprendem a diferenciar o de fome, o de incômodo e o de quem só quer companhia.',
 'Um gato dorme de 12 a 16 horas por dia. É herança de caçador: ele guarda energia para picos curtos de esforço, principalmente no começo da manhã e no fim da tarde.'],
 ['Gatos adultos quase não miam entre si, só com as pessoas.']],
['abrigo', 'abrigos?|animais abandonad\\p{L}*|abandonad[oa]s?|adoção de animais|resgat\\p{L}* (?:de )?(?:animais|cães|gatos|cachorros)', [
 'Abrigos de animais costumam viver de doação e trabalho voluntário. A conta mais pesada é ração, vacina, castração e veterinário, e ela não para nem quando as adoções diminuem.',
 'Filhotes são adotados primeiro. Os adultos, os idosos e os de pelagem escura costumam esperar mais, mesmo quando já estão vacinados, castrados e acostumados com gente.',
 'Em alguns abrigos, voluntários leem em voz alta para os animais. A presença calma de uma pessoa ajuda os mais assustados a perder o medo, e isso aumenta a chance de adoção.'],
 ['Ração, vacina e veterinário são o maior gasto de um abrigo.', 'Os animais adultos são os que mais esperam por adoção.']],
['elefante', 'elefantes?', [
 'Elefantes vivem em grupos liderados pela fêmea mais velha, que guarda na memória onde há água e comida em época de seca. Quando ela morre cedo, o grupo inteiro fica mais vulnerável.',
 'A tromba de um elefante tem dezenas de milhares de feixes musculares e nenhum osso. Com ela, o animal arranca um galho pesado e também pega uma única folha do chão.',
 'A gestação de uma elefanta dura cerca de 22 meses, a mais longa entre os mamíferos terrestres. O filhote nasce com perto de 100 quilos e é cuidado por várias fêmeas do grupo.'],
 ['A gestação de uma elefanta dura cerca de 22 meses.']],
['baleia', 'baleias?|orcas?|jubarte\\p{L}*', [
 'A baleia-azul é o maior animal que já existiu, maior até do que os dinossauros conhecidos. Pode passar de 30 metros e se alimenta de krill, um crustáceo de poucos centímetros.',
 'O canto das baleias-jubarte atravessa muitos quilômetros debaixo d’água. Os machos de uma mesma região cantam a mesma música, e ela vai mudando aos poucos de uma temporada para outra.',
 'A caça comercial quase acabou com várias espécies no século 20. Desde a moratória internacional de 1986, algumas populações voltaram a crescer, e a jubarte do Atlântico Sul é um dos melhores exemplos.'],
 ['A jubarte do Atlântico Sul quase desapareceu e voltou a crescer.']],
['golfinho', 'golfinhos?|botos?', [
 'Cada golfinho desenvolve ainda filhote um assobio próprio, que funciona como um nome. Os outros membros do grupo imitam aquele som quando querem chamar por ele.',
 'Golfinhos dormem com metade do cérebro de cada vez. A outra metade continua acordada para subir à superfície, respirar e perceber a aproximação de um predador.',
 'Em Laguna, em Santa Catarina, botos e pescadores trabalham juntos há mais de um século. Os animais empurram os cardumes para perto da margem e sinalizam a hora de jogar a tarrafa.'],
 ['Cada golfinho tem um assobio próprio, que funciona como um nome.']],
['tartaruga', 'tartarugas?|jabutis?', [
 'Tartarugas marinhas voltam para desovar na mesma região em que nasceram, às vezes depois de décadas. Elas se orientam pelo campo magnético da Terra, que muda um pouco de um trecho da costa para outro.',
 'De cada mil filhotes de tartaruga marinha, estima-se que só um ou dois cheguem à vida adulta. O trecho entre o ninho e o mar é um dos momentos mais perigosos.',
 'A temperatura da areia define o sexo dos filhotes de tartaruga marinha. Quanto mais quente o ninho, mais fêmeas nascem, e por isso o aquecimento das praias preocupa os biólogos.'],
 ['Tartarugas marinhas voltam para desovar na região em que nasceram.']],
['abelha', 'abelhas?|polinizador\\p{L}*|colmeias?', [
 'Cerca de três em cada quatro tipos de cultivo que alimentam o mundo dependem, em alguma medida, de animais polinizadores. Café, maçã, melancia, maracujá e amêndoa estão nessa lista.',
 'Quando uma abelha encontra comida, ela volta para a colmeia e dança. O ângulo e a duração do movimento indicam às outras a direção e a distância das flores.',
 'Uma abelha operária produz, durante a vida toda, menos de uma colher de chá de mel. O pote que está na mesa é resultado do trabalho de milhares delas.'],
 ['Boa parte dos cultivos que comemos depende de polinizadores.']],
['polvo', 'polvos?|lulas?', [
 'O polvo tem três corações, sangue azul e a maior parte dos neurônios espalhada pelos braços. Cada braço consegue explorar e reagir ao que toca sem esperar uma ordem do cérebro.',
 'Em cativeiro, polvos já abriram potes, resolveram labirintos e escaparam de aquários por frestas minúsculas. O único limite é o bico, a única parte dura do corpo.',
 'A pele do polvo muda de cor e de textura em menos de um segundo. O curioso é que ele, ao que tudo indica, não enxerga as cores da mesma forma que a gente.'],
 ['O polvo tem três corações e neurônios espalhados pelos braços.']],
['aves', 'aves?|pássaros?|corvos?|papagai\\p{L}*|corujas?|araras?|pombos?', [
 'Aves são os únicos dinossauros que sobreviveram à extinção de 66 milhões de anos atrás. Uma galinha tem parentesco muito mais próximo com o tiranossauro do que um lagarto.',
 'Corvos reconhecem rostos humanos e guardam por anos a lembrança de quem os ameaçou. Eles também fabricam ferramentas simples e conseguem planejar alguns passos à frente.',
 'A andorinha-do-mar-ártica viaja todos os anos do Ártico à Antártida e volta. Em uma vida, a distância somada daria para ir e voltar da Lua mais de uma vez.'],
 ['Aves são os únicos dinossauros que sobreviveram até hoje.']],
['pinguim', 'pingui\\p{L}*', [
 'O pinguim-imperador se reproduz no inverno da Antártida, com temperaturas que passam de 40 graus negativos. Enquanto a fêmea busca comida, o macho segura o ovo sobre os pés por cerca de dois meses, sem se alimentar.',
 'Para enfrentar o vento, os pinguins formam um bloco compacto e vão trocando de lugar. Quem está na borda passa para o meio, e ninguém fica exposto ao frio o tempo todo.',
 'Pais e filhotes de pinguim se encontram pelo som. Em colônias com milhares de aves, cada um reconhece o chamado do outro no meio do barulho.'],
 ['Pinguins se revezam no grupo para ninguém ficar sempre no frio.']],
['felinos', 'leões|leão|leoas?|tigres?|onças?|guepardos?|leopardos?', [
 'A onça-pintada é o maior felino das Américas e tem uma das mordidas mais fortes entre os grandes gatos. As manchas funcionam como impressão digital: não existem duas onças iguais.',
 'Restam poucos milhares de tigres na natureza, uma fração do que havia há um século. Índia e Nepal conseguiram aumentar suas populações protegendo o território e combatendo a caça.',
 'Um grande felino precisa de muito espaço e de muita presa. Quando ele aparece numa região, é sinal de que o resto da cadeia, das plantas aos herbívoros, está funcionando.'],
 ['A presença de um grande felino indica um ambiente equilibrado.']],
['urso', 'ursos?|pandas?', [
 'Um urso pode passar meses sem comer, beber ou urinar durante a hibernação, e acorda quase sem perder músculo. Pesquisadores estudam esse mecanismo para tratar pessoas que ficam muito tempo acamadas.',
 'O panda-gigante come mais de 10 quilos de bambu por dia porque aproveita pouco do que ingere. Em 2016, ele deixou a categoria de espécie em perigo e passou à de vulnerável.',
 'A pele do urso-polar é preta, e o pelo é transparente. Ele parece branco pela forma como cada fio espalha a luz.'],
 ['O panda deixou a lista de espécies em perigo em 2016.']],
['cavalo', 'cavalos?|éguas?', [
 'Cavalos reconhecem expressões humanas. Em testes, eles reagem de forma diferente a fotos de pessoas sorrindo e de pessoas bravas, e lembram depois quem fez cada cara.',
 'Um cavalo consegue cochilar em pé graças a um sistema de tendões que trava as pernas. Para o sono profundo, porém, ele precisa deitar, e só faz isso quando se sente seguro.',
 'A equoterapia usa o movimento do cavalo na reabilitação de pessoas com deficiência. O passo do animal faz o corpo de quem monta reagir de um jeito muito parecido com o de caminhar.'],
 ['Cavalos reconhecem expressões no rosto das pessoas.']],
['primatas', 'macacos?|chimpanzés?|gorilas?|orangotangos?|primatas?|bonobos?', [
 'Chimpanzés e bonobos compartilham com a gente mais de 98% do DNA. Eles usam ferramentas, consolam companheiros depois de uma briga e passam técnicas de uma geração para outra.',
 'Um filhote de orangotango fica com a mãe por até oito anos, um dos períodos mais longos entre os animais. É o tempo de aprender o que comer, onde dormir e como atravessar a floresta.',
 'Gorilas constroem uma cama nova todas as noites, com galhos e folhas. Pela contagem desses ninhos, os pesquisadores conseguem estimar quantos animais vivem numa área.'],
 ['Chimpanzés compartilham com a gente mais de 98% do DNA.']],
['especies', 'extinç\\p{L}*|extint\\p{L}*|espécies? ameaçad\\p{L}*|espécies?|biodiversidade|parques? naciona\\p{L}*|zoológicos?', [
 'A ciência já descreveu cerca de 2 milhões de espécies, e a estimativa é que existam mais de 8 milhões. A maior parte do que vive no planeta ainda não tem nome.',
 'Espécies que pareciam condenadas já voltaram. O mico-leão-dourado tinha poucas centenas de indivíduos na natureza e hoje soma alguns milhares, graças a corredores de mata e reintrodução.',
 'Perder uma espécie mexe com as outras. Quando os lobos voltaram ao parque de Yellowstone, nos Estados Unidos, em 1995, o comportamento dos alces mudou e parte da vegetação se recuperou.'],
 ['O mico-leão-dourado quase sumiu e hoje soma alguns milhares.']],
/* ---- natureza ---- */
['amazonia', 'amazônia|desmatamento|floresta amazônica', [
 'A Amazônia se espalha por nove países, e cerca de 60% dela fica no Brasil. É a maior floresta tropical do mundo e abriga perto de 10% das espécies conhecidas.',
 'A floresta lança no ar uma quantidade enorme de vapor d’água. Esse vapor viaja nos chamados rios voadores e ajuda a formar a chuva que cai no Centro-Oeste, no Sudeste e no Sul do Brasil.',
 'O desmatamento da Amazônia brasileira é medido por satélite desde 1988 pelo Inpe. A série mostra que ele sobe e desce conforme a fiscalização, o preço da terra e as decisões de governo.',
 'Uma área desmatada fica mais quente e mais seca. Por isso os pesquisadores falam em ponto de não retorno, a partir do qual partes da floresta deixariam de se recuperar sozinhas.'],
 ['?1988? A medição por satélite começou justamente em 1988, com o Inpe.', 'O vapor da floresta ajuda a formar chuva no Sudeste e no Sul.']],
['arvores', 'árvores?|florestas?|reflorest\\p{L}*|plant(?:ou|aram|ar|io) de árvores', [
 'Uma árvore adulta refresca o ar ao redor porque solta vapor d’água pelas folhas. Em cidades, ruas arborizadas chegam a ficar alguns graus mais frescas do que ruas de puro asfalto.',
 'Muitas árvores trocam nutrientes com fungos ligados às raízes. O fungo recebe açúcar, a árvore recebe água e minerais, e essa rede pode se estender por boa parte da mata.',
 'Reflorestar funciona melhor com espécies nativas e variadas. Uma plantação de uma árvore só cresce rápido, mas abriga pouca vida e resiste menos a pragas e ao fogo.'],
 ['Ruas arborizadas ficam alguns graus mais frescas.']],
['oceano', 'oceanos?|mar|mares|fundo do mar|corais|recifes?', [
 'O oceano cobre cerca de 70% do planeta, e a maior parte do fundo nunca foi vista de perto. Há mapas mais detalhados da superfície de Marte do que do leito marinho.',
 'Pelo menos metade do oxigênio produzido na Terra vem do mar, feito por algas e bactérias microscópicas. Uma delas, a Prochlorococcus, só foi descoberta nos anos 1980.',
 'Recifes de coral ocupam menos de 1% do oceano e abrigam cerca de um quarto das espécies marinhas. O coral é um animal, e a cor dele vem de algas que vivem dentro do tecido.'],
 ['Pelo menos metade do oxigênio do planeta é produzida no mar.']],
['plastico', 'plásticos?|recicl\\p{L}*|lixo|poluição|garrafas? pet', [
 'Menos de 10% de todo o plástico já produzido no mundo foi reciclado. O restante foi para aterro, foi queimado ou acabou no ambiente, onde se quebra em pedaços cada vez menores.',
 'Boa parte do lixo que chega ao mar passa antes pelos rios. Por isso barreiras e barcos coletores instalados na foz conseguem segurar muita coisa gastando bem menos do que uma limpeza em alto-mar.',
 'O Brasil recicla quase todas as latas de alumínio que consome, um dos melhores índices do mundo. O trabalho depende principalmente dos catadores, que respondem pela maior parte da coleta.'],
 ['Boa parte do lixo do mar passa antes pelos rios.', 'Menos de 10% do plástico já produzido foi reciclado.']],
['clima', 'clima|climátic\\p{L}*|aquecimento global|emissões|carbono|geleiras?|gelo|recorde de calor', [
 'A temperatura média do planeta já subiu mais de 1 grau desde o fim do século 19. Parece pouco, mas basta para deixar ondas de calor, secas e chuvas fortes mais frequentes.',
 'Geleiras guardam a maior parte da água doce do planeta. Elas também guardam história: bolhas de ar presas no gelo da Antártida mostram como era a atmosfera há 800 mil anos.',
 'O buraco na camada de ozônio é um caso em que um acordo funcionou. Depois do Protocolo de Montreal, de 1987, os gases que causavam o problema foram cortados e a camada vem se recuperando.'],
 ['Geleiras guardam a maior parte da água doce do planeta.']],
['energia', 'energia solar|energia eólica|painéis? sola\\p{L}*|energia limpa|energia renovável|turbinas?', [
 'O preço dos painéis solares caiu cerca de 90% em pouco mais de uma década. Foi isso, mais do que qualquer campanha, que levou a energia solar para telhados do mundo todo.',
 'A luz do Sol que chega à Terra em cerca de uma hora equivale, em energia, a mais ou menos tudo o que a humanidade consome em um ano. O desafio é captar e armazenar.',
 'O Brasil tem uma das matrizes elétricas mais limpas entre os grandes países, com muita água, vento e sol. No Nordeste, há dias em que o vento sozinho dá conta de boa parte do consumo.'],
 ['O preço dos painéis solares caiu cerca de 90% em pouco mais de dez anos.']],
['terra', 'vulcões|vulcão|vulcânic\\p{L}*|terremotos?|tsunami\\p{L}*', [
 'A maioria dos terremotos e vulcões ativos fica no Círculo de Fogo, uma faixa ao redor do Oceano Pacífico. É ali que placas tectônicas se encontram e uma mergulha por baixo da outra.',
 'Ainda não existe forma confiável de prever o dia e a hora de um terremoto. O que alguns países têm é alerta rápido: sensores percebem a primeira onda e avisam segundos antes do tremor mais forte.',
 'Solos vulcânicos estão entre os mais férteis do mundo. É um dos motivos de tanta gente viver perto de vulcões, mesmo sabendo do risco.'],
 ['A maioria dos vulcões ativos fica ao redor do Pacífico.'], 1],
/* ---- saúde ---- */
['hiv', 'hiv|aids|sífilis|mãe para filho|transmissão vertical', [
 '?mãe|bebê|gravidez|grávida? A transmissão de mãe para filho pode acontecer na gravidez, no parto ou na amamentação. Com teste no pré-natal e tratamento na hora certa, o risco no caso do HIV cai para menos de 2%.',
 '?mãe|bebê|elimin? Cuba foi o primeiro país reconhecido pela OMS por eliminar a transmissão de HIV e sífilis de mãe para filho, em 2015. O caminho é parecido em todo lugar: pré-natal cedo, exame e remédio garantido.',
 'Quem vive com HIV, faz o tratamento e mantém a carga viral indetectável não transmite o vírus por via sexual. O remédio que permite isso é oferecido de graça pelo SUS.'],
 ['?mãe? O caminho é teste no pré-natal e tratamento na hora certa.', '?mãe? Com tratamento, o risco no caso do HIV cai para menos de 2%.']],
['alzheimer', 'alzheimer|demência', [
 'As alterações do Alzheimer começam no cérebro 15 a 20 anos antes dos primeiros esquecimentos. É por isso que tanta pesquisa tenta encontrar sinais da doença enquanto a pessoa ainda está bem.',
 'Até pouco tempo atrás, confirmar Alzheimer exigia exame de imagem caro ou punção na coluna. Os testes de sangue procuram proteínas ligadas à doença, como a tau, e podem deixar esse caminho mais simples.',
 'Mais de 55 milhões de pessoas vivem com algum tipo de demência no mundo, e o Alzheimer é a causa mais comum. Pressão alta, surdez não tratada e isolamento estão entre os riscos que dá para controlar.'],
 ['As alterações no cérebro começam 15 a 20 anos antes dos esquecimentos.']],
['cancer', 'câncer|tumor\\p{L}*|quimioterapia|oncolog\\p{L}*|crioablação|radioterapia', [
 '?congel|crio? Congelar tumores tem nome: crioablação. Uma agulha fina leva gás muito frio até o ponto exato, forma uma bolinha de gelo e destrói as células ali, enquanto o exame de imagem mostra tudo em tempo real.',
 'Câncer é o nome de mais de cem doenças diferentes. Por isso não existe um remédio único, e um tratamento que funciona muito bem para um tipo pode não fazer efeito em outro.',
 'Quando descobertos no começo, vários tipos de câncer têm mais de 90% de chance de cura. Mama, próstata, colo do útero e pele estão entre os que mais se beneficiam do exame em dia.'],
 ['?congel|crio? A técnica se chama crioablação e não serve para todo tipo de tumor.', 'Câncer é o nome de mais de cem doenças diferentes.']],
['vacina', 'vacin\\p{L}*|erradic\\p{L}*|varíola|poliomielite|pólio', [
 'A varíola matou cerca de 300 milhões de pessoas só no século 20 e foi declarada erradicada em 1980. É a única doença humana que a vacinação eliminou do planeta inteiro.',
 'O Brasil não registra casos de poliomielite desde 1989. O Zé Gotinha, criado em 1986, virou símbolo de uma campanha que levou a vacina até onde não chegava estrada.',
 'A palavra vacina vem de vaca. Em 1796, o médico inglês Edward Jenner percebeu que quem pegava a varíola bovina, bem mais leve, ficava protegido da versão humana.'],
 ['A varíola foi a única doença humana erradicada pela vacinação.']],
['diabetes', 'diabetes|insulina|açúcar', [
 'A insulina foi usada pela primeira vez em um paciente em 1922, no Canadá. Antes disso, o diagnóstico de diabetes tipo 1 em uma criança era quase sempre uma sentença.',
 'Os descobridores da insulina venderam a patente por um dólar canadense cada. Frederick Banting dizia que ela pertencia ao mundo.',
 'O diabetes tipo 2 costuma avançar por anos sem dar sinal. Muita gente só descobre em um exame de rotina, quando a glicose já está alta há bastante tempo.'],
 ['Os descobridores da insulina venderam a patente por um dólar cada.']],
['coracao', 'coração|cardíac\\p{L}*|infarto|pressão alta|cardiolog\\p{L}*', [
 'O coração bate cerca de 100 mil vezes por dia e tem um sistema elétrico próprio. É por isso que ele continua batendo por algum tempo mesmo fora do corpo, durante um transplante.',
 'Doenças do coração são a principal causa de morte no mundo. Pressão alta, cigarro, sedentarismo e diabetes explicam a maior parte dos casos, e quase todos dão para controlar.',
 'Nas mulheres, o infarto pode aparecer sem a dor clássica no peito. Cansaço fora do comum, falta de ar, enjoo e dor nas costas costumam ser confundidos com outra coisa.'],
 ['O coração bate cerca de 100 mil vezes por dia.']],
['transplante', 'transplant\\p{L}*|doador\\p{L}*|órgãos?|doação de sangue|doar sangue|doou sangue', [
 'Um único doador de órgãos pode salvar até oito vidas, e os tecidos ajudam dezenas de outras pessoas. No Brasil, quem autoriza é a família, por isso faz diferença ter avisado em vida.',
 'O Brasil tem o maior sistema público de transplantes do mundo. A maioria das cirurgias é paga pelo SUS, da fila até o remédio contra rejeição que o paciente toma para sempre.',
 'Uma bolsa de sangue pode atender até quatro pessoas, porque é separada em partes. O corpo repõe o volume de líquido em cerca de um dia.'],
 ['Um único doador de órgãos pode salvar até oito vidas.']],
['sono', 'sono|dormir|dorme[ms]?|insônia|cochil\\p{L}*', [
 'Durante o sono profundo, o cérebro faz uma espécie de faxina: o líquido que circula entre as células leva embora resíduos acumulados ao longo do dia. O mecanismo só foi descrito em 2012.',
 'Uma noite mal dormida deixa a amígdala, região do cérebro ligada ao medo e à raiva, bem mais reativa. Na prática, a mesma situação irrita mais do que irritaria depois de um bom descanso.',
 'É dormindo que o cérebro decide o que fica na memória. Estudar e depois dormir costuma render mais do que virar a noite, porque o conteúdo é reorganizado durante o sono.'],
 ['Dormir mal deixa o cérebro mais reativo no dia seguinte.']],
['exercicio', 'caminh(?:ar|am|ada|adas|ando)|exercícios?|atividade física|correr|corrida|academia|musculação', [
 'A meta de 10 mil passos nasceu de uma propaganda japonesa de pedômetro, nos anos 1960. Os estudos mostram que o benefício já aparece bem antes disso, na faixa de 4 mil a 8 mil.',
 'Uma caminhada curta depois de comer ajuda a controlar o açúcar no sangue. Os músculos das pernas usam a glicose como combustível, mesmo num passo tranquilo.',
 'O exercício aumenta a produção de substâncias que ajudam o cérebro a formar novas conexões. Em pessoas mais velhas, caminhar com regularidade está ligado a menos perda de memória.'],
 ['O benefício da caminhada já aparece bem antes dos 10 mil passos.']],
['longevidade', 'vivem? (?:tanto|mais)|longevidade|centenári\\p{L}*|mais velh[oa]s? do mundo|expectativa de vida|1[01]\\d anos', [
 '?1[0-9][0-9] anos|velh|centen|long? A pessoa que mais viveu, com registro confirmado, foi a francesa Jeanne Calment, que morreu em 1997 aos 122 anos. Entre quem passa dos 110, a grande maioria é mulher.',
 'O Japão tem mais de 90 mil pessoas com 100 anos ou mais. Comida com pouco excesso, movimento no dia a dia e convivência na velhice aparecem em quase todo estudo sobre o país.',
 '?japon|japão|okinawa|80%? Em Okinawa existe uma expressão para parar de comer antes de ficar cheio: hara hachi bu, algo como 80% satisfeito. O cérebro leva uns 20 minutos para registrar a saciedade.',
 'Um estudo de Harvard acompanha as mesmas famílias desde 1938. O fator que melhor previu saúde e satisfação na velhice foi a qualidade das relações, à frente de dinheiro e fama.'],
 ['O Japão tem mais de 90 mil pessoas com 100 anos ou mais.'], 1],
['bebes', 'bebês?|recém-nascid\\p{L}*|gravidez|grávidas?|parto|gestante\\p{L}*|prematur\\p{L}*', [
 'Bebês reconhecem a voz da mãe já no nascimento, porque passaram meses ouvindo de dentro da barriga. Em testes, eles sugam com mais força quando escutam aquela voz.',
 'O método canguru nasceu na Colômbia, em 1978, por falta de incubadoras. O contato pele a pele mantém o prematuro aquecido, estabiliza a respiração e hoje é recomendado no mundo todo.',
 'Um recém-nascido enxerga bem a uns 20 ou 30 centímetros. É mais ou menos a distância até o rosto de quem está segurando o bebê no colo.'],
 ['Bebês reconhecem a voz da mãe já no nascimento.']],
['autismo', 'autis\\p{L}*', [
 'O autismo é chamado de espectro porque aparece de formas muito diferentes. Há quem precise de apoio para tudo e há quem só receba o diagnóstico depois de adulto.',
 'Barulho, luz e toque podem chegar com muito mais intensidade para uma pessoa autista. Por isso cinemas, mercados e estádios vêm criando horários com menos estímulo.',
 'O cordão de girassol indica uma deficiência que não se vê, como o autismo. Ele surgiu em um aeroporto de Londres, em 2016, e hoje é reconhecido por lei no Brasil.'],
 ['O cordão de girassol indica uma deficiência que não se vê.']],
['parkinson', 'parkinson', [
 'O Parkinson aparece quando morrem neurônios que produzem dopamina, substância que ajuda a controlar os movimentos. Quando o tremor começa, boa parte dessas células já se perdeu.',
 'Perda de olfato, prisão de ventre e sono agitado podem surgir anos antes do primeiro tremor. São sinais comuns, com muitas causas, mas ajudam os médicos a investigar mais cedo.',
 'Atividade física é uma das poucas coisas que mostram efeito consistente em retardar os sintomas do Parkinson. Dança, boxe sem contato e bicicleta estão entre as mais estudadas.'],
 ['O olfato pode mudar anos antes do primeiro tremor.']],
['sentidos', 'enxerg\\p{L}*|visão|cego|cegos|cega|cegueira|surd[oa]s?|audição|aparelho auditivo|braille|óculos', [
 'O braille foi criado por Louis Braille aos 15 anos, na França. Ele perdeu a visão ainda criança e adaptou um código militar feito para ler no escuro.',
 'Mais de 2 bilhões de pessoas têm algum problema de visão, e quase metade dos casos poderia ter sido evitada ou ainda não foi tratada. Em muitos lugares, faltam óculos simples.',
 'Quando um sentido falta, o cérebro reaproveita a área. Em pessoas que nasceram cegas, a região que normalmente cuida da visão passa a ajudar no tato e na audição.'],
 ['O braille foi criado por um adolescente de 15 anos.']],
['medicina', 'cirurgi\\p{L}*|exames?|ressonância|remédios?|tratamentos?|hospita\\p{L}*|médic\\p{L}*|pacientes?|doenças?|raio-x|próteses?', [
 'A penicilina foi descoberta por acaso, em 1928, quando Alexander Fleming voltou de férias e viu que um mofo tinha matado as bactérias de uma placa esquecida no laboratório.',
 'Um tratamento novo costuma levar mais de dez anos entre a primeira ideia e a farmácia. No caminho, precisa provar que é seguro, que funciona e que é melhor do que o que já existe.',
 'A anestesia só chegou às cirurgias em 1846. Antes dela, o melhor cirurgião era o mais rápido, e algumas amputações eram feitas em menos de três minutos.'],
 ['Tratamentos novos costumam levar mais de dez anos até a farmácia.']],
/* ---- cidade, educação, trabalho ---- */
['pedestre', 'pedestres?|calçadas?|faixas? separadas?|andar na rua', [
 'Em multidão, as pessoas se organizam sozinhas em filas de ida e de volta, sem ninguém combinar. O problema é a diferença de velocidade: quem está com pressa desvia, freia e ultrapassa o tempo todo.',
 'Faixas para ritmos diferentes já foram testadas em cidades da China e da Bélgica, algumas só para quem anda olhando o celular. A ideia é a mesma da pista de ultrapassagem numa estrada.',
 'O ritmo de caminhada muda de cidade para cidade. Pesquisas que cronometram pedestres mostram que lugares maiores e mais ricos costumam ter gente andando mais depressa.'],
 ['A lógica é a mesma da faixa de ultrapassagem numa estrada.']],
['bicicleta', 'bicicletas?|ciclovias?|ciclistas?', [
 'A Holanda tem mais bicicletas do que habitantes. O país nem sempre foi assim: as ciclovias vieram depois de protestos nos anos 1970, quando muitas crianças morriam atropeladas.',
 'Em Copenhague, muita gente vai de bicicleta para o trabalho até no inverno. A prefeitura limpa a neve das ciclovias antes de limpar várias ruas de carro.',
 'A bicicleta é uma das formas mais eficientes de se mover que existem. Com a mesma energia, uma pessoa pedalando vai três a quatro vezes mais longe do que andando.'],
 ['A Holanda tem mais bicicletas do que habitantes.']],
['trem', 'trens?|trem-bala|metrô|ônibus|transporte público', [
 'O trem-bala japonês começou a rodar em 1964 e, desde então, nunca teve a morte de um passageiro por colisão ou descarrilamento. O atraso médio por viagem fica na casa de um minuto.',
 'O bico do trem-bala foi inspirado no martim-pescador. Um engenheiro que observava aves copiou o formato para acabar com o estrondo que o trem fazia ao sair dos túneis.',
 'O metrô mais antigo do mundo é o de Londres, aberto em 1863, com locomotivas a vapor. Os passageiros chegavam cobertos de fuligem, e mesmo assim foi um sucesso.'],
 ['O bico do trem-bala foi inspirado em um martim-pescador.']],
['moradia', 'moradia|moradores de rua|sem-teto|pessoas em situação de rua|aluguel', [
 'A Finlândia reduziu muito o número de pessoas nas ruas com uma inversão simples: primeiro a casa, depois o resto. Com endereço fixo, fica mais fácil tratar a saúde e conseguir emprego.',
 'Sem endereço, quase tudo trava: documento, conta no banco, entrevista de emprego, consulta. Por isso programas que começam pela moradia costumam ter resultado melhor do que os que deixam para o fim.'],
 ['Sem endereço fixo, até conseguir emprego fica mais difícil.']],
['bullying', 'bullying', [
 '?corei|corean? Na Coreia do Sul, a vida acadêmica é decidida por uma prova tão importante que aviões deixam de pousar durante o teste de inglês. Barrar alguém por violência escolar, mesmo com nota alta, tem um peso enorme ali.',
 '?corei|corean? O assunto ganhou força no país depois de denúncias contra atletas e artistas e da série A Lição, de 2022, sobre uma mulher marcada pela violência que sofreu na escola.',
 'Os efeitos do bullying aparecem muito depois da escola. Estudos que acompanharam crianças por décadas encontraram mais ansiedade e depressão na vida adulta de quem foi alvo.',
 'No Brasil, uma lei de janeiro de 2024 incluiu bullying e cyberbullying no Código Penal. No caso do ambiente virtual, a pena pode chegar a quatro anos de reclusão.'],
 ['No Brasil, bullying entrou no Código Penal em 2024.', '?corei|corean? Na Coreia, uma única prova define boa parte do futuro do estudante.']],
['leitura', 'livros?|leitura|bibliotecas?|leitor\\p{L}*|leem|escritor\\p{L}*', [
 'Seis minutos de leitura já foram suficientes para reduzir a tensão muscular e os batimentos em um pequeno estudo inglês. O corpo acompanha a atenção quando ela para em um lugar só.',
 'Ler ficção exercita a parte do cérebro que imagina o que os outros pensam e sentem. É o mesmo recurso que a gente usa para entender alguém numa conversa.',
 'Na Islândia existe uma tradição de dar livros na véspera de Natal e passar a noite lendo. O país é um dos que mais publicam livros por habitante no mundo.',
 'Crianças que crescem com livros em casa tendem a ir mais longe nos estudos, mesmo quando os pais têm pouca escolaridade. Ouvir histórias já amplia bastante o vocabulário.'],
 ['Crianças com livros em casa tendem a ir mais longe nos estudos.']],
['merenda', 'merenda|comida grátis|almoço escolar|refeições|comida (?:na|nas) escolas?', [
 'No Japão, o almoço faz parte da aula. Os alunos servem os colegas, comem juntos na sala com o professor e limpam tudo depois, desde os primeiros anos.',
 'O cardápio das escolas japonesas é montado por nutricionistas e quase todo preparado no dia. O país tem uma das menores taxas de obesidade infantil entre os países ricos.',
 'O Brasil tem um dos maiores programas de alimentação escolar do mundo, com cerca de 40 milhões de estudantes atendidos. Parte da comida precisa ser comprada da agricultura familiar.'],
 ['No Japão, os próprios alunos servem o almoço e limpam a sala.']],
['escola', 'escolas?|escolar\\p{L}*|alun[oa]s?|estudantes?|professor\\p{L}*|universidades?|faculdades?|educação', [
 'Na Finlândia, as crianças só começam a escola formal aos 7 anos, têm pouca lição de casa e quase nenhuma prova padronizada. Os professores precisam de mestrado, e a carreira é disputada.',
 'Um bom professor pesa mais no aprendizado do que o tamanho da turma ou a tecnologia da sala. Estudos encontram efeito na renda dos alunos até décadas depois.',
 'Lembrar sem consultar fixa mais do que reler. Tentar explicar a matéria com as próprias palavras, mesmo errando no começo, é uma das técnicas de estudo com melhor resultado.'],
 ['Na Finlândia, a escola formal só começa aos 7 anos.']],
['semana4', 'semana de quatro dias|quatro dias (?:de trabalho|por semana)|jornada|6x1|horas extras?|excesso de trabalho', [
 'A semana de cinco dias só virou padrão no século 20. Henry Ford adotou o sábado e o domingo livres em 1926, porque percebeu que a produção se mantinha e os funcionários faltavam menos.',
 'Em 2022, 61 empresas do Reino Unido testaram a semana de quatro dias sem cortar salário. A receita ficou praticamente estável, o cansaço caiu e mais de 90% decidiram continuar.',
 'Depois de umas 50 horas por semana, a produção por hora despenca. Quem trabalha 70 horas acaba entregando quase o mesmo que quem trabalha 55.'],
 ['O fim de semana de dois dias só virou padrão no século 20.']],
['dinheiro', 'dinheiro|salários?|ric[oa]s?|bilionári\\p{L}*|milionári\\p{L}*|economia|loteria|fortuna', [
 'Dinheiro aumenta a sensação de bem-estar principalmente quando resolve aperto. Depois das contas pagas, cada aumento continua fazendo diferença, só que uma diferença cada vez menor.',
 'Gastar com experiências costuma render satisfação por mais tempo do que gastar com objetos. A gente se acostuma rápido com a coisa nova, e a lembrança de uma viagem não perde a graça.',
 'Um milhão de segundos são uns 11 dias. Um bilhão de segundos são quase 32 anos. A comparação ajuda a entender o tamanho da diferença entre um milionário e um bilionário.'],
 ['Um milhão de segundos são 11 dias; um bilhão, quase 32 anos.']],
['trabalho', 'trabalhador\\p{L}*|empregos?|funcionári\\p{L}*|chefes?|demissão|demiti\\p{L}*|carreira|férias|empresas?', [
 'O Brasil garante 30 dias de férias por ano, um dos maiores períodos do mundo. Nos Estados Unidos, nenhuma lei federal obriga a empresa a dar férias pagas.',
 'A síndrome de burnout entrou na classificação internacional de doenças da OMS como um fenômeno ligado ao trabalho. Os sinais são exaustão, distanciamento e sensação de não dar conta.',
 'Cada interrupção no trabalho custa caro: depois de parar para responder uma mensagem, leva em média mais de 20 minutos para voltar à concentração de antes.'],
 ['O burnout é reconhecido pela OMS como fenômeno ligado ao trabalho.']],
/* ---- espaço, ciência e tecnologia ---- */
['lua', 'lua', [
 'A Lua se afasta da Terra quase 4 centímetros por ano. A distância é medida com laser, usando espelhos que os astronautas das missões Apollo deixaram na superfície.',
 'As pegadas deixadas na Lua ainda estão lá. Sem vento e sem chuva, podem durar milhões de anos. Só doze pessoas pisaram no solo lunar, todas entre 1969 e 1972.',
 'A gente vê sempre a mesma face da Lua porque ela leva o mesmo tempo para girar em torno de si e em torno da Terra. O lado oculto só foi fotografado em 1959.'],
 ['A Lua se afasta da Terra quase 4 centímetros por ano.']],
['marte', 'marte', [
 'Marte tem o maior vulcão conhecido do Sistema Solar, o Monte Olimpo, com mais de 20 quilômetros de altura. É mais que o dobro do Everest.',
 'Um dia em Marte dura 24 horas e 37 minutos, quase igual ao nosso. Já o ano é bem mais longo: 687 dias da Terra.',
 'Marte já teve rios e lagos. Os robôs encontraram leitos secos, pedras arredondadas pela água e minerais que só se formam em lugar molhado.'],
 ['Marte já teve rios e lagos na superfície.']],
['estrelas', 'estrelas?|galáxias?|universo|buracos? negros?|telescópios?|via láctea|sol', [
 'Olhar para o céu é olhar para o passado. A luz do Sol leva oito minutos para chegar aqui, e a de algumas estrelas visíveis a olho nu saiu de lá há milhares de anos.',
 'O cálcio dos ossos e o ferro do sangue foram formados dentro de estrelas que explodiram antes de o Sol existir. A frase de que somos poeira de estrelas é química, sem exagero.',
 'O telescópio James Webb fica a 1,5 milhão de quilômetros da Terra e enxerga calor. Com isso, já fotografou galáxias formadas poucas centenas de milhões de anos depois do Big Bang.'],
 ['A luz do Sol leva cerca de oito minutos para chegar à Terra.']],
['espaco', 'no espaço|espacia\\p{L}*|nasa|planetas?|astronautas?|asteroides?|foguetes?|satélites?|júpiter|saturno', [
 'A Estação Espacial Internacional dá uma volta na Terra a cada 90 minutos. Quem está a bordo vê cerca de 16 amanheceres por dia.',
 'Sem gravidade, a coluna se estica e os astronautas ficam até 5 centímetros mais altos. Na volta, a altura normaliza, mas os músculos e os ossos precisam de meses de recuperação.',
 'O GPS do celular depende de relógios atômicos em satélites. Lá em cima o tempo passa um pouco diferente, como Einstein previu, e o sistema precisa corrigir isso todos os dias.'],
 ['Da estação espacial dá para ver cerca de 16 amanheceres por dia.']],
['celular', 'celular\\p{L}*|smartphones?|nokia|telefones?|iphone', [
 '?nokia? O Nokia 1100 foi lançado em 2003 e vendeu mais de 250 milhões de unidades, mais do que qualquer iPhone. Tinha lanterna, teclado protegido contra poeira e bateria que durava dias.',
 'A primeira ligação de um celular foi feita em Nova York, em 1973. Martin Cooper, da Motorola, usou um aparelho de mais de um quilo para telefonar justamente para o concorrente.',
 '?celular|telefone|mensagem|smartphone|nokia? O primeiro SMS da história foi enviado em 3 de dezembro de 1992 e dizia só "Feliz Natal", em inglês. Saiu de um computador, porque o celular ainda não tinha como digitar.'],
 ['Hoje existem mais linhas de celular ativas do que pessoas no mundo.']],
['ia', 'inteligência artificial|robôs?|chatgpt|algoritmos?', [
 'A palavra robô vem do tcheco robota, que significa trabalho forçado. Ela apareceu em uma peça de teatro de 1920, décadas antes de existir uma máquina desse tipo.',
 'O termo inteligência artificial foi criado em 1955, no convite para um encontro de verão nos Estados Unidos. Os organizadores achavam que alguns meses bastariam para um grande avanço.',
 'Para uma máquina, dobrar uma toalha é mais difícil do que jogar xadrez. O que o corpo humano faz sem pensar, como andar em terreno irregular, ainda é um dos maiores desafios da robótica.'],
 ['Para um robô, dobrar uma toalha é mais difícil que jogar xadrez.']],
['rios', 'rios|(?:um|o|do|ao) rio(?! (?:de janeiro|grande))|limp\\p{L}* (?:o |os |de |do )?(?:rios?|praias?)|toneladas? de lixo', [
 '?direito|zelândia|sagrado|maori? A Nova Zelândia reconheceu o rio Whanganui como pessoa jurídica em 2017, depois de uma disputa de cerca de 140 anos do povo maori. Dois guardiões falam em nome dele.',
 '?direito|zelândia|sagrado|maori? O Equador foi o primeiro país a colocar os direitos da natureza na Constituição, em 2008. Rios da Colômbia e do Canadá também já receberam reconhecimento parecido.',
 'Limpar o rio funciona quando o lixo é barrado antes de chegar ao mar. Em Baltimore, nos Estados Unidos, uma roda movida pela própria correnteza já recolheu mais de 2 mil toneladas.',
 'O Tâmisa, em Londres, foi declarado biologicamente morto em 1957. Depois de décadas de tratamento de esgoto, voltou a ter mais de cem espécies de peixe e até focas.',
 'Cerca de mil rios respondem pela maior parte do plástico que chega ao oceano. Muitos são pequenos e cortam cidades grandes, então dá para agir em pontos bem definidos.'],
 ['O Tâmisa já foi considerado morto e hoje tem até focas.']],
['invencao', 'invent\\p{L}*|protótipo\\p{L}*|impressora 3d|patente|jovem de \\d+ anos', [
 'Muita invenção útil saiu de gente jovem. Louis Braille criou seu alfabeto aos 15 anos, e o picolé surgiu em 1905, quando um menino de 11 esqueceu um copo de refresco com um palito no frio.',
 'O velcro nasceu de um passeio com o cachorro. O engenheiro suíço George de Mestral voltou com carrapichos grudados na roupa, olhou no microscópio e viu pequenos ganchos.',
 'O micro-ondas foi descoberto por acaso. Em 1945, um engenheiro que trabalhava com radares percebeu que a barra de chocolate no bolso tinha derretido.'],
 ['O velcro foi inspirado em carrapichos presos no pelo de um cão.']],
['pesquisa', 'cientistas?|pesquisador\\p{L}*|estudos?|pesquisas?|laboratórios?|descobr\\p{L}*', [
 'Um resultado só ganha força quando outros grupos repetem o teste e chegam ao mesmo lugar. Um estudo sozinho é um começo, e é normal que o próximo corrija alguma coisa.',
 'Muita descoberta veio de um erro bem observado. A penicilina, o raio X e o adoçante apareceram enquanto alguém procurava outra coisa e resolveu investigar o que tinha saído estranho.'],
 ['O próximo passo é outros grupos repetirem o teste.']],
/* ---- cultura e história ---- */
['cinema', 'filmes?|séries?|cinema|hollywood|netflix|ator|atores|atriz|atrizes|oscar|elenco|personage\\p{L}*', [
 'O som de passos, portas e roupas nos filmes quase nunca é o gravado na cena. Ele é refeito em estúdio por artistas de foley, que usam sapatos velhos, vegetais e até luvas de couro.',
 'Boa parte de um filme é decidida na montagem. De um longa de duas horas, é comum existirem dezenas de horas gravadas, e uma cena inteira pode sumir porque quebrava o ritmo.',
 'Quando muita gente assiste ao mesmo filme numa sala, os batimentos e a atenção do público tendem a se sincronizar nas cenas mais fortes. O efeito já foi medido em laboratório.'],
 ['Quase todo som de passo no cinema é refeito em estúdio.']],
['belavida', 'a vida é bela|procura da felicidade|(?<!of )soul', [
 '?procura da felicidade? À Procura da Felicidade conta a história real de Chris Gardner, que morou na rua com o filho enquanto fazia estágio numa corretora. O menino do filme é Jaden, filho de Will Smith, e o verdadeiro Gardner aparece na cena final.',
 '?vida é bela? Roberto Benigni se inspirou no pai, que passou dois anos em um campo de trabalho na Alemanha, para fazer A Vida é Bela. O filme ganhou três Oscars, incluindo o de melhor ator.',
 '?soul? Soul foi o primeiro longa da Pixar com um protagonista negro. A equipe trabalhou com músicos de jazz, e os dedos de Joe no piano seguem as notas que Jon Batiste realmente tocou.'],
 ['?procura da felicidade? À Procura da Felicidade é baseado em uma história real.']],
['musica', 'músicas?|cantor\\p{L}*|bandas?|canç\\p{L}*|piano|violão|orquestra', [
 'O arrepio com música existe e aparece em exames: nesse momento o cérebro libera dopamina, a mesma substância ligada à comida e à recompensa. Nem todo mundo sente.',
 'Lembranças ligadas à música resistem mais do que outras. Pessoas com Alzheimer avançado, que já não reconhecem a família, às vezes cantam a letra inteira de uma canção da juventude.',
 'As músicas que a gente ouve entre os 12 e os 22 anos costumam ficar para sempre entre as preferidas. É a fase em que o cérebro guarda emoções com mais intensidade.'],
 ['O arrepio com música vem de uma descarga de dopamina.']],
['pintura', 'pintor\\p{L}*|pinturas?|quadros?|van gogh|mona lisa|leonardo da vinci|picasso|obras? de arte|museus?', [
 '?mona lisa|leonardo|museu|louvre|roub? A Mona Lisa ficou famosa no mundo todo depois de ser roubada, em 1911. Um ex-funcionário do Louvre saiu com o quadro debaixo do casaco, e a obra passou dois anos desaparecida.',
 '?van gogh|pintor|quadro? Van Gogh pintou quase 900 quadros em cerca de dez anos e vendeu muito pouco em vida. Quem tornou o nome dele conhecido foi a cunhada, Johanna, que guardou as obras e publicou as cartas.',
 'Cores antigas custavam caro. O azul ultramarino vinha de uma pedra do Afeganistão, o lápis-lazúli, e em certas épocas valia mais do que ouro.'],
 ['?mona lisa|leonardo|museu|louvre|roub? A Mona Lisa ficou famosa no mundo todo depois de ser roubada.']],
['egito', 'pirâmides?|faraó\\p{L}*|egito antigo|múmias?|cleópatra', [
 'As pirâmides de Gizé foram erguidas por trabalhadores pagos, que moravam em vilas ao lado, com padaria, cerveja e atendimento médico. As tumbas deles foram encontradas a partir de 1990.',
 'Cleópatra viveu mais perto do nosso tempo do que da construção da Grande Pirâmide. Quando ela nasceu, a pirâmide já tinha quase 2.500 anos.',
 'A Grande Pirâmide foi a construção mais alta feita por pessoas durante cerca de 3.800 anos. Só perdeu o posto para uma catedral inglesa, na Idade Média.'],
 ['As pirâmides foram erguidas por trabalhadores pagos.']],
['roma', 'roma antiga|império romano|gladiador\\p{L}*|coliseu|vikings?', [
 'O concreto romano resiste há 2 mil anos, inclusive debaixo do mar. Pesquisadores encontraram na mistura pedaços de cal que reagem com a água e fecham sozinhos pequenas rachaduras.',
 'O Coliseu recebia cerca de 50 mil pessoas, tinha entradas numeradas e um toldo enorme contra o sol. O público conseguia sair em poucos minutos, como num estádio de hoje.',
 'Os vikings não usavam capacete com chifre. A imagem foi popularizada por figurinos de ópera no século 19, quase mil anos depois da época deles.'],
 ['O concreto romano fecha sozinho pequenas rachaduras.']],
['titanic', 'titanic|naufrág\\p{L}*', [
 'O Titanic afundou em 1912, na primeira viagem, com botes para cerca de metade das pessoas a bordo. Ele cumpria a lei da época, que calculava os botes pelo peso do navio.',
 'O que restou do Titanic só foi encontrado em 1985, a 3.800 metros de profundidade. Bactérias que se alimentam de ferro estão consumindo o casco aos poucos.'],
 ['O Titanic só foi encontrado em 1985.'], 1],
['dna', 'dna|presos? injustamente|condenad\\p{L}* injustamente|inocent\\p{L}*', [
 '?dna|exame? O exame de DNA começou a ser usado em investigações nos anos 1980, na Inglaterra. Antes dele, muita condenação se apoiava só em reconhecimento por testemunha.',
 'O erro de testemunha é a causa mais comum nas condenações que o DNA derrubou nos Estados Unidos. A memória se altera a cada lembrança, e a pessoa pode ter certeza de algo que não viu.',
 'O Innocence Project, criado em 1992 em Nova York, já ajudou a libertar centenas de pessoas presas por engano. No Brasil, uma organização com o mesmo modelo atua desde 2016.'],
 ['O erro de testemunha é a causa mais comum desse tipo de condenação.'], 1],
['guerra', 'guerra mundial|holocausto|nazi\\p{L}*', [
 'A Segunda Guerra Mundial envolveu mais de 30 países e matou mais de 60 milhões de pessoas, a maioria civis. O Brasil enviou cerca de 25 mil soldados para combater na Itália.',
 'Muita coisa do dia a dia veio dessa época, do radar à produção de penicilina em larga escala. Em 1945, a experiência da guerra também levou à criação da ONU.'],
 [], 1],
/* ---- mente ---- */
['imaginacao', 'imagin\\p{L}*|cérebro', [
 'O cérebro gasta cerca de 20% da energia do corpo, mesmo pesando só 2% dele. Boa parte desse gasto continua quando a gente está parado, sem fazer nada.',
 'Imaginar um movimento ativa quase as mesmas áreas de fazer o movimento. Por isso atletas ensaiam mentalmente e a técnica também é usada na reabilitação depois de um derrame.',
 'Quando a atenção se solta, entra em ação uma rede do cérebro que revisita lembranças e simula conversas e problemas futuros. É dela que vem aquela sensação de mente que não desliga.'],
 ['O cérebro gasta cerca de 20% da energia do corpo.']],
['ansiedade', 'ansiedade|ansios\\p{L}*|preocupaç\\p{L}*|pensar demais|crise de pânico', [
 'A ansiedade usa o mesmo circuito de alarme que protegia nossos antepassados de um predador. O corpo acelera o coração e tensiona os músculos, mesmo quando a ameaça é um e-mail.',
 'Soltar o ar devagar, por mais tempo do que se puxa, reduz os batimentos. A expiração longa estimula o nervo vago, que liga o cérebro ao coração e ao intestino.',
 'O Brasil aparece no topo dos levantamentos da OMS sobre transtornos de ansiedade, com cerca de 9% da população. Terapia tem bom resultado na maioria dos casos.'],
 ['O corpo reage a uma preocupação como reagiria a um perigo real.']],
['estresse', 'estresse|estressad\\p{L}*|cortisol|cansaço|cansad[oa]s?|exaust\\p{L}*|esgotad\\p{L}*', [
 'O cortisol, hormônio do estresse, sobe naturalmente de manhã para tirar a gente da cama. O problema começa quando ele continua alto à noite, porque atrapalha o sono, a digestão e a imunidade.',
 'Vinte minutos em contato com a natureza já baixam o cortisol, segundo medições feitas com a saliva de voluntários. Nem precisa de trilha: vale parque, praça e quintal.',
 'Cansaço mental tem base física. Depois de horas de concentração, acumula-se glutamato em uma região da frente do cérebro, e decidir qualquer coisa fica mais trabalhoso.'],
 ['O estresse contínuo atrapalha o sono, a digestão e a imunidade.']],
['habito', 'hábitos?|rotina|disciplina|motivação', [
 'Um hábito novo leva em média 66 dias para ficar automático. No estudo inglês que mediu isso, o tempo variou de 18 a 254 dias, conforme a pessoa e a tarefa.',
 'Cerca de 40% do que a gente faz no dia é repetição, sem decisão consciente. O cérebro automatiza para economizar energia, e isso vale para o que ajuda e para o que atrapalha.',
 'Hábito precisa de gatilho. Ligar uma ação nova a algo que já acontece todo dia, como o café ou o banho, funciona melhor do que depender de vontade.'],
 ['Um hábito leva em média 66 dias para ficar automático.']],
['procrastinacao', 'procrastin\\p{L}*|preguiça|adiar|adiando|perfeccionis\\p{L}*', [
 'Procrastinar tem mais a ver com emoção do que com organização. O cérebro foge do desconforto que a tarefa provoca, sente alívio na hora e paga a conta mais tarde.',
 'Tarefa interrompida fica rodando na cabeça mais do que tarefa concluída. A psicóloga Bluma Zeigarnik descreveu isso nos anos 1920, depois de observar garçons que só lembravam dos pedidos em aberto.',
 'O começo é a parte mais pesada. Quando alguém se compromete com só cinco minutos, a resistência diminui, e na maioria das vezes a pessoa continua.'],
 ['O cérebro adia a tarefa para fugir do desconforto que ela provoca.']],
['foco', 'foco|falta de atenção|distra\\p{L}*|concentra\\p{L}*|multitarefas?|dopamina|redes sociais|notificaç\\p{L}*', [
 'O cérebro não faz duas tarefas que exigem atenção ao mesmo tempo. Ele alterna muito rápido entre uma e outra, e cada troca custa tempo e aumenta o número de erros.',
 'Só a presença do celular na mesa já ocupa parte da atenção, mesmo desligado. Em um experimento de 2017, quem deixou o aparelho em outra sala se saiu melhor nos testes.',
 'A dopamina tem mais a ver com expectativa do que com prazer. Ela sobe antes da recompensa, e é por isso que puxar a tela para atualizar prende tanto, mesmo sem nada de novo.'],
 ['A dopamina sobe antes da recompensa, com a expectativa.']],
['memoria', 'memórias?|lembranças?|lembrar|esquec\\p{L}*|nostalgia|saudade', [
 'Cada vez que uma lembrança é acessada, ela é reconstruída e pode mudar um pouco. Duas pessoas que viveram a mesma cena podem ter certeza de versões diferentes.',
 'Cheiro traz lembrança com uma força que foto não tem. O olfato chega quase direto às áreas do cérebro que cuidam da emoção e da memória, sem passar pela mesma triagem dos outros sentidos.',
 'A nostalgia já foi tratada como doença, no século 17. Hoje os estudos mostram que lembrar de bons momentos aumenta a sensação de pertencimento e até de calor físico.'],
 ['Uma lembrança é reconstruída a cada vez que é acessada.']],
['limites', 'diz(?:er)? não|limites?|sem culpa|se explic\\p{L}*|agradar|culpa', [
 'A dificuldade de dizer não costuma vir de longe. Quem cresceu tendo que agradar para evitar conflito aprende a ler o humor dos outros antes de perceber o próprio.',
 'A rejeição social ativa no cérebro regiões também envolvidas na dor física. Isso ajuda a entender por que desagradar alguém pode incomodar tanto, até quando o pedido era absurdo.',
 'Explicação longa costuma abrir espaço para negociação. Em conversas difíceis, uma resposta curta e educada tende a ser mais respeitada do que uma lista de justificativas.'],
 ['Rejeição ativa no cérebro áreas ligadas à dor física.']],
['autoestima', 'autoestima|autoconfiança|compara\\p{L}*|insegur\\p{L}*|orgulho de|aparência|espelho', [
 'As pessoas reparam bem menos na gente do que a gente imagina. A psicologia chama isso de efeito holofote: em um teste, estudantes com uma camiseta constrangedora acharam que o dobro de colegas tinha notado.',
 'A comparação é automática e quase sempre injusta: a pessoa mede a própria rotina inteira pela melhor parte da rotina dos outros. Nas redes, isso acontece dezenas de vezes por dia.',
 'Quem sabe pouco sobre um assunto tende a se avaliar melhor do que deveria, e quem sabe muito tende a duvidar de si. O padrão é conhecido como efeito Dunning-Kruger.'],
 ['As pessoas reparam bem menos na gente do que a gente imagina.']],
['emocoes', 'chorar|choro|lágrimas?|raiva|emoções|emocional|sentimentos?|tristeza|curando|cura emocional|paz', [
 'Dar nome ao que se sente diminui a intensidade. Em exames de imagem, colocar a emoção em palavras reduz a atividade da amígdala, a área do cérebro que dispara o alarme.',
 'A descarga química de uma emoção forte costuma passar em poucos minutos. O que estica a raiva ou a tristeza é ficar repassando a cena na cabeça, porque cada repetição dispara tudo de novo.',
 'O ser humano é o único animal que chora de emoção. A lágrima emocional tem composição diferente da que protege o olho, e chorar perto de alguém de confiança costuma aliviar mais do que sozinho.'],
 ['Dar nome ao que se sente diminui a intensidade da emoção.']],
['medo', 'medos?|coragem|corajos\\p{L}*|fobias?', [
 'O corpo reage ao medo antes de a pessoa entender o que está acontecendo. O susto passa por um atalho no cérebro, e a parte que analisa a situação chega frações de segundo depois.',
 'Medo e empolgação são quase iguais no corpo: coração acelerado, mão suada, respiração curta. Em testes de fala em público, quem disse a si mesmo que estava animado se saiu melhor do que quem tentou se acalmar.',
 'Evitar o que assusta alivia na hora e fortalece o medo com o tempo. O tratamento mais usado para fobias faz o contrário: aproxima a pessoa aos poucos, em um ritmo que ela aguenta.'],
 ['No corpo, medo e empolgação são quase iguais.']],
['solidao', 'solidão|solitári\\p{L}*|sozinh[oa]s?|isolamento', [
 'A solidão prolongada aumenta o risco de morte em um nível comparável ao de fumar. O Reino Unido nomeou uma ministra para cuidar do tema em 2018, e o Japão fez o mesmo em 2021.',
 'Ficar só e sentir solidão são coisas diferentes. Há quem more sozinho e se sinta bem acompanhado, e há quem se sinta só dentro de uma casa cheia.',
 'Conversas rápidas com desconhecidos, como o porteiro ou a pessoa do caixa, melhoram o humor mais do que a gente prevê. O efeito apareceu em estudos feitos em trens e cafeterias.'],
 ['O Reino Unido e o Japão já nomearam ministros para cuidar da solidão.']],
['relacao', 'relacionamentos?|namor\\p{L}*|amor|amam|amar|casal|casais|em dúvida|parceir[oa]s?|traição|términos?', [
 'O psicólogo John Gottman passou décadas filmando casais. Nos que ficavam juntos, havia cerca de cinco interações positivas para cada negativa, mesmo no meio de uma discussão.',
 'O sinal que mais apareceu antes das separações nos estudos de Gottman foi o desprezo: revirar os olhos, debochar, falar de cima. Pesava mais do que a quantidade de brigas.',
 'Incerteza prende. Quando o carinho vem de vez em quando e sem padrão, o cérebro fica esperando o próximo, um mecanismo parecido com o das máquinas de jogo.',
 'Quem se sente seguro numa relação costuma ficar mais independente. A teoria do apego mostra isso primeiro em bebês, que exploram mais quando a mãe está por perto.'],
 ['Carinho imprevisível prende como uma máquina de jogo.']],
['casamento', 'casad[oa]s? há|casamento|casaram|bodas|juntos há', [
 'Um casamento de 60 anos completa bodas de diamante. Chegar aos 80 é raro porque depende de casar cedo e de os dois passarem dos 95 ou 100 anos com saúde.',
 'Casais que envelhecem juntos acabam dividindo até a memória. Um lembra dos nomes, o outro das datas, e os dois recuperam conversando o que nenhum lembraria sozinho.',
 'Com décadas de convivência, a saúde de um passa a acompanhar a do outro. Pesquisas com casais idosos encontram pressão, sono e disposição variando juntos ao longo do tempo.'],
 ['Casais antigos dividem até a memória: um completa o outro.']],
['amizade', 'amizades?|amig[oa]s?', [
 'São necessárias cerca de 200 horas de convivência para um conhecido virar amigo próximo, segundo um estudo da Universidade do Kansas. Trabalhar junto conta menos do que tempo livre.',
 'O antropólogo Robin Dunbar estima que o cérebro dá conta de umas 150 relações com algum vínculo. As realmente próximas costumam ser cinco.',
 'A amizade alivia dor de um jeito literal. Pessoas com círculos maiores de amigos aguentaram mais tempo em testes de resistência, um efeito ligado à liberação de endorfina.'],
 ['Um conhecido leva cerca de 200 horas para virar amigo próximo.']],
['silencio', 'silêncio|respira\\p{L}*|medita\\p{L}*|calma', [
 'Dois minutos de silêncio entre músicas relaxaram mais do que qualquer faixa calma em um estudo de 2006. Os pesquisadores tinham incluído a pausa só para servir de comparação.',
 'Respirar perto de seis vezes por minuto coloca coração e respiração no mesmo ritmo. É mais ou menos a cadência de várias rezas e cantos tradicionais, de culturas bem diferentes.',
 'Barulho constante mantém o corpo em alerta mesmo quando a pessoa acha que se acostumou. Quem mora perto de aeroporto tem mais pressão alta do que quem vive em bairro tranquilo.'],
 ['O corpo reage ao barulho mesmo quando a gente acha que se acostumou.']],
['abraco', 'abraç\\p{L}*|carinho|toque|sorri\\p{L}*|riso|rir|gargalhad\\p{L}*', [
 'Um abraço de uns 20 segundos libera ocitocina e baixa a pressão. Em um experimento, pessoas que recebiam mais abraços ficaram menos doentes depois de expostas ao vírus do resfriado.',
 'A gente ri até 30 vezes mais acompanhado do que sozinho. O riso existia antes da fala e funciona como sinal de que está tudo bem naquele grupo. Chimpanzés e até ratos fazem algo parecido.'],
 ['A gente ri até 30 vezes mais acompanhado do que sozinho.']],
['decisao', 'decis\\p{L}*|escolhas?|escolher|intuição|arrepend\\p{L}*', [
 'Muita opção atrapalha. Em um teste famoso num mercado, a banca com 24 geleias atraiu mais curiosos, mas a banca com 6 vendeu muito mais.',
 'Com o tempo, as pessoas tendem a se arrepender mais do que deixaram de fazer do que daquilo que fizeram e deu errado. No curto prazo, costuma ser o contrário.',
 'Intuição é memória trabalhando rápido. Ela acerta bastante em áreas que a pessoa conhece bem, como um médico experiente numa emergência, e erra muito onde falta repertório.'],
 ['Com o tempo, pesa mais o que a gente deixou de fazer.']],
/* ---- gente ---- */
['voluntario', 'voluntári\\p{L}*|doou|doaram|doação|doações|arrecad\\p{L}*|caridade|vaquinha|solidári\\p{L}*|gentileza|bondade|ajudou|ajudar', [
 'Ajudar alguém ativa no cérebro o mesmo circuito de recompensa que comida e dinheiro. Em um experimento, quem recebeu uma nota para gastar com outra pessoa terminou o dia mais satisfeito do que quem gastou consigo.',
 'Gentileza se espalha. Em estudos com grupos, uma pessoa que recebe ajuda tende a ser mais generosa com a próxima, e o efeito chega até quem nunca viu a primeira.',
 'Quem faz trabalho voluntário com frequência relata menos solidão e menos sintomas de depressão, principalmente depois dos 60. Parte do efeito vem de ter um compromisso e gente esperando.'],
 ['Quem recebe ajuda tende a ser mais generoso com a próxima pessoa.', 'No cérebro, ajudar ativa o mesmo circuito de recompensa que comida.']],
['natal', 'natal|papai noel|presentes? de natal', [
 'O Papai Noel é inspirado em São Nicolau, um bispo que viveu no século 4 na região da atual Turquia. Ele ficou conhecido por deixar presentes em segredo para famílias pobres.',
 'O primeiro presépio é atribuído a São Francisco de Assis, em 1223, na Itália. Foi montado com pessoas e animais de verdade, para contar a história a quem não sabia ler.'],
 ['O Papai Noel é inspirado em um bispo do século 4.']],
['idosos', 'idos[oa]s?|avós?|avôs?|velhice|asilo|aposentad\\p{L}*', [
 'Avós que cuidam dos netos de vez em quando tendem a viver mais do que os que não cuidam de ninguém. A explicação mais aceita junta movimento, rotina e a sensação de fazer falta.',
 'Em Deventer, na Holanda, estudantes moram de graça em uma casa de repouso. Em troca, passam 30 horas por mês com os moradores, jantando, vendo jogo ou ensinando a usar o celular.',
 'Com a idade, o vocabulário e a capacidade de resolver conflitos continuam crescendo. Vários estudos também mostram gente mais velha dando menos peso às notícias ruins do que os jovens.'],
 ['O vocabulário continua crescendo mesmo depois dos 60.']],
['criancas', 'crianças?|infância|filh[oa]s?|adotad[oa]s?|brinca\\p{L}*', [
 'Nos primeiros anos de vida, o cérebro forma mais de um milhão de conexões por segundo. Conversa, colo e brincadeira são o que mais alimenta esse processo.',
 'Brincar livremente é treino para a vida adulta. É ali que a criança aprende a negociar regra, perder, esperar a vez e inventar solução sem um adulto dizer como.',
 'Crianças aprendem muito mais pelo que veem do que pelo que ouvem. Bebês de poucos meses já imitam expressões, e a forma como os adultos discutem em casa vira referência.'],
 ['O cérebro de uma criança pequena forma mais de um milhão de conexões por segundo.']],
['down', 'síndrome de down|deficiência|deficientes?|inclusão|cadeirante\\p{L}*', [
 '?down? A síndrome de Down ocorre quando a pessoa nasce com três cópias do cromossomo 21 em vez de duas. É uma condição genética, presente em cerca de 1 a cada 700 nascimentos.',
 '?down? A expectativa de vida de quem tem síndrome de Down passou de cerca de 25 anos, na década de 1980, para perto de 60 hoje. Cirurgia cardíaca na infância e estimulação precoce explicam boa parte do salto.',
 'No Brasil, empresas com 100 ou mais funcionários precisam reservar de 2% a 5% das vagas para pessoas com deficiência ou reabilitadas. A regra existe desde 1991.',
 'A rampa na calçada foi pensada para cadeira de rodas e hoje ajuda carrinho de bebê, mala, bicicleta e idoso. Quem estuda acessibilidade chama isso de efeito meio-fio.'],
 ['No Brasil, a reserva de vagas para pessoas com deficiência existe desde 1991.']],
['atracao', 'gosta de você|em segredo|apaixonad\\p{L}*|paixão|atração|paquera\\p{L}*|linguagem corporal|crush|flert\\p{L}*', [
 'Quando existe atração, o corpo costuma mostrar antes da fala. A pupila aumenta, o tom de voz muda e os gestos de um começam a acompanhar os do outro.',
 'Imitar a postura de alguém sem perceber tem nome na psicologia: efeito camaleão. Ele aumenta quando existe simpatia e costuma deixar a conversa mais fácil.',
 'No começo de uma paixão, os exames mostram o circuito de recompensa do cérebro muito ativo, como o de quem espera um prêmio. Isso ajuda a explicar a dificuldade de pensar em outra coisa.'],
 ['O corpo costuma mostrar a atração antes da fala.']],
['transito', 'trânsito|acidentes? de (?:carro|ônibus|moto|trânsito)|cinto de segurança|rodovias?|motoristas?|atropel\\p{L}*', [
 'O trânsito mata cerca de 1,2 milhão de pessoas por ano no mundo. Segundo a OMS, é a principal causa de morte entre crianças e jovens de 5 a 29 anos.',
 'A Suécia adotou em 1997 a meta de nenhuma morte no trânsito. As mudanças foram na pista: barreira entre os sentidos, rotatórias e velocidade menor onde há pedestres.',
 'O cinto de três pontos foi criado na Volvo, em 1959. A empresa abriu a patente para qualquer fabricante usar, e a estimativa é de mais de um milhão de vidas salvas.'],
 ['O trânsito mata cerca de 1,2 milhão de pessoas por ano no mundo.'], 1],
['monumentos', 'torres?|muralha|cristo redentor|monumentos?|catedra\\p{L}*|castelos?|estátuas?|igrejas?', [
 '?pisa? A Torre de Pisa levou quase 200 anos para ficar pronta. O solo macio cedeu ainda na fase dos primeiros andares, e os construtores tentaram compensar fazendo os de cima levemente tortos.',
 '?pisa? Uma obra concluída em 2001 retirou terra do lado mais alto da Torre de Pisa e reduziu a inclinação em cerca de 40 centímetros. Os engenheiros calcularam estabilidade por pelo menos 200 anos.',
 '?eiffel|paris|torre? A Torre Eiffel fica até 15 centímetros mais alta no verão, porque o ferro se expande com o calor. Ela deveria durar só 20 anos e escapou da demolição por servir de antena.',
 '?muralha|china? A Muralha da China é uma soma de muros erguidos ao longo de mais de 2 mil anos. Juntos, passam de 21 mil quilômetros. Da Lua, ao contrário do que se repete, ela não é visível.',
 '?cristo? O Cristo Redentor é coberto por pequenos triângulos de pedra-sabão. Voluntárias colaram as peças à mão, e muitas escreveram no verso o nome de pessoas queridas.'],
 []],
['esporte', 'futebol|copa do mundo|jogador\\p{L}*|atletas?|olimp\\p{L}*|olímpic\\p{L}*|campeã\\p{L}*|pelé|messi|neymar|basquete|esportes?', [
 '?futebol|copa|jogador|pelé|messi|neymar? Pelé foi campeão do mundo aos 17 anos, em 1958, e marcou dois gols na final contra a Suécia. Ele é o único jogador da história com três títulos de Copa.',
 'Dormir mais melhora o desempenho de um atleta. Jogadores de basquete de Stanford que passaram a ficar dez horas na cama correram mais rápido e acertaram mais arremessos em poucas semanas.',
 'Os aros olímpicos têm cinco cores e um fundo branco porque, em 1913, essa combinação permitia montar a bandeira de qualquer país. A ideia foi do próprio Pierre de Coubertin.'],
 ['Dormir mais melhora a velocidade e a precisão de um atleta.']],
['personalidade', 'introvertid\\p{L}*|extrovertid\\p{L}*|personalidade|tímid\\p{L}*|timidez|inteligentes?|quieta|quieto|quietas|quietos', [
 'Introversão e timidez são coisas diferentes. A pessoa introvertida se cansa com muito estímulo e recupera energia sozinha. A tímida quer se aproximar, mas tem receio de ser julgada.',
 'A personalidade muda mais do que parece. Com o passar dos anos, a maioria das pessoas fica mais responsável, mais estável emocionalmente e um pouco menos impulsiva.',
 'O teste de QI mede bem raciocínio e memória, mas deixa muita coisa de fora. Criatividade, persistência e habilidade para lidar com pessoas quase não aparecem na nota.'],
 ['Introversão e timidez são coisas diferentes.']],
['mentira', 'mentir\\p{L}*|mentiros\\p{L}*|narcisis\\p{L}*|manipul\\p{L}*|tóxic\\p{L}*|gaslighting|falsidade|falsas?', [
 'Não existe um sinal único de que alguém está mentindo. Desviar o olhar ou mexer no nariz engana, e nos testes as pessoas acertam pouco mais da metade das vezes, quase como num chute.',
 'Gaslighting é fazer alguém duvidar da própria memória. O nome vem de uma peça inglesa de 1938, em que o marido diminui a luz a gás da casa e diz que a esposa está imaginando.',
 'A manipulação costuma alternar carinho intenso e frieza. A fase inicial, de atenção exagerada, ganhou o nome de love bombing e acelera a intimidade antes de existir confiança.'],
 ['Nos testes, as pessoas acertam pouco mais da metade das mentiras.']],
['familia', 'mães?|pais|pai|irmãos?|irmãs?|famílias?', [
 'Durante a gravidez, células do bebê passam para o corpo da mãe e podem continuar ali por décadas. O fenômeno se chama microquimerismo e já foi encontrado até no cérebro.',
 'A relação com um irmão costuma ser a mais longa da vida, mais do que a com pais, filhos ou cônjuge. Entre idosos, ter um irmão próximo está ligado a menos solidão.',
 'A palavra mãe soa parecida em línguas sem nenhum parentesco. Uma das explicações é que o M está entre os primeiros sons que um bebê consegue fazer, com a boca ainda no peito.'],
 ['A relação com um irmão costuma ser a mais longa da vida.']],
['felicidade', 'felicidade|feliz|felizes|gratidão|satisfeit[oa]s? com a vida', [
 'Escrever algumas coisas boas da semana aumentou a satisfação de voluntários em um estudo de 2003. Eles também relataram menos queixas físicas e fizeram mais exercício.',
 'A Finlândia lidera há anos o ranking mundial de felicidade. Um dos itens que mais pesam é a confiança: lá, a maioria acredita que uma carteira perdida vai ser devolvida.',
 'As pessoas se adaptam a quase tudo. Depois de uma grande conquista ou de uma grande perda, o bem-estar tende a voltar, com o tempo, para perto do nível de antes.'],
 ['Confiança nas outras pessoas pesa muito nos rankings de felicidade.']],
['prisao', 'prisão|prisões|presídios?|penitenciári\\p{L}*|detent\\p{L}*', [
 'Na Noruega, cerca de 20% dos presos voltam a cometer crimes nos dois anos seguintes, um dos menores índices do mundo. As celas parecem quartos simples, e o foco é estudo e trabalho.',
 'No Brasil, a pessoa presa pode reduzir a pena lendo. Cada livro com resenha aprovada desconta quatro dias, com limite de doze livros por ano.'],
 [], 1],
['internet', 'internet|youtube|instagram|tiktok|memes?|influenciador\\p{L}*|wi-fi', [
 'A primeira mensagem entre computadores da rede que deu origem à internet foi enviada em 1969, na Califórnia. Era para ser login, mas o sistema caiu e só chegaram as letras L e O.',
 'O primeiro vídeo do YouTube tem 19 segundos e mostra um dos fundadores no zoológico, falando da tromba dos elefantes. Ele entrou no ar em abril de 2005.',
 'Quase todo o tráfego de dados entre continentes passa por cabos no fundo do mar, alguns da grossura de uma mangueira de jardim. Os satélites respondem por uma parte pequena.'],
 ['Quase toda a internet entre continentes passa por cabos no mar.']],
['corpo', 'corpo humano|ossos?|pele|músculos?|células?|bactérias?|intestino|dentes?', [
 'Um bebê nasce com perto de 300 ossos, e um adulto tem 206. Nenhum desaparece: vários começam separados, ainda em cartilagem, e se fundem durante o crescimento.',
 'A pele é o maior órgão do corpo, com cerca de 2 metros quadrados em um adulto. A camada de fora se renova mais ou menos uma vez por mês.',
 'O corpo carrega quase tantas bactérias quanto células humanas. A maioria vive no intestino, ajuda na digestão e conversa com o sistema imunológico.'],
 ['Um bebê nasce com perto de 300 ossos, e um adulto tem 206.']],
['hotelgelo', 'hotel|hotéis|geleira', [
 'O primeiro hotel de gelo foi construído em 1989 em Jukkasjärvi, no norte da Suécia. Ele derrete toda primavera e é refeito no inverno seguinte com blocos tirados do rio.',
 'Em um quarto de gelo, a temperatura fica em torno de 5 graus negativos, mesmo com 30 negativos do lado de fora. Neve compactada isola muito bem, o mesmo princípio dos iglus.'],
 ['O gelo isola tão bem que serve até de parede de quarto.']],
['comida', 'café|chocolate|pão|comida|frutas?|alimentação|comem|cozinh\\p{L}*', [
 'O café é uma das bebidas mais consumidas do mundo, e o Brasil é o maior produtor há mais de 150 anos. A lenda diz que ele foi descoberto por um pastor da Etiópia que viu as cabras agitadas.',
 'Grande parte do que a gente chama de gosto é cheiro. Com o nariz tampado, fica difícil diferenciar maçã de batata crua, porque a língua sozinha percebe só cinco sabores básicos.',
 'Comer acompanhado muda a refeição. Famílias que jantam juntas com frequência têm crianças com alimentação mais variada e adolescentes com menos sintomas de depressão.'],
 ['Boa parte do que a gente chama de gosto é, na verdade, cheiro.']]
];
