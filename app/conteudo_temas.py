"""Páginas de temas (o que leva as pessoas à terapia) e guias — base do SEO orgânico.

Escritas seguindo as regras do CFP: sem promessa de resultado, sem diagnóstico pela internet,
sem depoimentos, sem sensacionalismo. Linguagem do dia a dia, com a escuta psicanalítica como fio.
"""
from __future__ import annotations

ATUALIZADO = "dezembro de 2026"

# Cada tema: slug, nome curto, h1, title (aba do Google), descricao (meta), grupo,
# intro (parágrafos), aparece (como costuma aparecer no dia a dia), ajuda (como a terapia trabalha),
# urgente (quando buscar ajuda imediata, opcional), faq [(pergunta, resposta)], relacionados [slugs], quem (slugs)
TEMAS: list[dict] = [
    {
        "slug": "ansiedade", "nome": "Ansiedade", "grupo": "Emoções e sintomas",
        "h1": "Terapia online para ansiedade",
        "title": "Terapia online para ansiedade · Psicólogo e psicanalista",
        "descricao": "Preocupação que não desliga, aperto no peito, mente acelerada. Terapia online para ansiedade com psicólogo e psicanalista, por videochamada, de qualquer lugar do Brasil.",
        "intro": [
            "A ansiedade costuma chegar antes de qualquer explicação: o coração acelera, o pensamento corre para o pior cenário, o corpo não relaxa nem na hora de dormir. Muita gente passa anos tentando \"controlar\" isso sozinha, com força de vontade, e se culpa quando não consegue.",
            "Na terapia, a ansiedade não é tratada como um defeito a ser eliminado a qualquer custo, mas como um sinal que vale escutar. Ela costuma falar de alguma coisa: uma cobrança antiga, um medo que não ganhou palavras, um lugar difícil numa relação ou no trabalho.",
        ],
        "aparece": [
            "Preocupação constante, mesmo quando \"está tudo bem\"",
            "Aperto no peito, falta de ar, tremor ou suor sem motivo aparente",
            "Dificuldade para dormir ou acordar já cansado(a)",
            "Necessidade de controlar tudo e medo de errar",
            "Irritação, impaciência e sensação de estar sempre atrasado(a)",
        ],
        "ajuda": [
            "Nas sessões, você fala do jeito que der: de uma crise, de uma cena do dia, de uma lembrança. Aos poucos, vamos percebendo em que situações a ansiedade aparece, que palavras ela traz e o que se repete.",
            "Entender a própria história não é um exercício teórico: costuma abrir espaço para escolhas novas, para pedir ajuda, para dizer não e para lidar com o que antes paralisava. O ritmo é seu.",
            "Quando é importante, conversamos também sobre avaliação médica ou psiquiátrica. Terapia e acompanhamento médico podem caminhar juntos.",
        ],
        "urgente": "Se a falta de ar, a dor no peito ou o mal-estar forem fortes ou diferentes do habitual, procure um pronto atendimento: alguns sintomas físicos precisam ser avaliados por um médico.",
        "faq": [
            ("Terapia online funciona para ansiedade?", "A terapia por videochamada segue as mesmas regras éticas e o mesmo cuidado da presencial. Para muitas pessoas, falar de casa, num lugar reservado, até facilita. O que faz diferença é o vínculo com o profissional e a regularidade das sessões."),
            ("Preciso tomar remédio?", "Quem indica medicação é o médico, geralmente o psiquiatra. A terapia não depende de remédio e, quando há acompanhamento médico, os dois trabalhos podem caminhar juntos."),
            ("Quanto tempo leva?", "Não há prazo fixo: cada história tem seu tempo. Na primeira sessão, conversamos sobre o que trouxe você e sobre a frequência que faz sentido."),
        ],
        "relacionados": ["crise-de-ansiedade-e-panico", "insonia", "burnout", "autoestima"],
    },
    {
        "slug": "crise-de-ansiedade-e-panico", "nome": "Crises de ansiedade e pânico", "grupo": "Emoções e sintomas",
        "h1": "Crises de ansiedade e síndrome do pânico: terapia online",
        "title": "Crise de ansiedade e pânico · Terapia online",
        "descricao": "Crises de pânico, medo de ter outra crise, evitar lugares. Entenda como a terapia online ajuda a lidar com crises de ansiedade, com escuta cuidadosa e sem julgamento.",
        "intro": [
            "Uma crise de pânico costuma vir de repente: coração disparado, sensação de desmaio, medo de morrer ou de enlouquecer. Depois que passa, fica o medo de que volte, e a vida começa a encolher: evitar o ônibus, o shopping, ficar sozinho(a).",
            "Na terapia, olhamos para as crises sem pressa e sem julgamento. Elas não aparecem do nada para sempre: costumam ter uma história, momentos em que ficam mais fortes, situações que as anunciam.",
        ],
        "aparece": [
            "Crises intensas de medo, com sintomas no corpo",
            "Medo de ter uma nova crise, especialmente em lugares públicos",
            "Evitar sair, dirigir ou ficar sozinho(a)",
            "Idas repetidas ao pronto-socorro com exames normais",
        ],
        "ajuda": [
            "Começamos pelo que está acontecendo agora: quando as crises aparecem, o que você pensa e faz, o que ajuda e o que atrapalha. Isso já costuma trazer algum alívio, porque a crise deixa de ser um mistério total.",
            "Com o tempo, a conversa vai além da crise: o que ela interrompe, o que ela protege, o que ficou sem lugar na sua vida. É esse trabalho que costuma ampliar de novo o seu espaço.",
        ],
        "urgente": "Na primeira vez que sintomas assim acontecem, ou se forem diferentes do habitual, procure um pronto atendimento para descartar causas físicas.",
        "faq": [
            ("Como lidar com uma crise na hora?", "Respirar devagar, apoiar os pés no chão e lembrar que a crise passa ajudam muitas pessoas. Mas cada um descobre o que funciona para si, e isso é algo que trabalhamos juntos nas sessões."),
            ("Dá para fazer terapia online tendo crises?", "Sim. Inclusive, para quem evita sair de casa, a terapia online costuma ser um primeiro passo possível."),
            ("Pânico tem a ver com algo do passado?", "Às vezes sim, às vezes tem mais a ver com o momento atual. Não partimos de uma explicação pronta: construímos o sentido a partir do que você conta."),
        ],
        "relacionados": ["ansiedade", "trauma", "insonia"],
    },
    {
        "slug": "depressao", "nome": "Depressão e desânimo", "grupo": "Emoções e sintomas",
        "h1": "Terapia online para depressão e desânimo",
        "title": "Terapia online para depressão · Psicólogo e psicanalista",
        "descricao": "Tristeza que não passa, falta de energia, perda de interesse pelas coisas. Terapia online para depressão e desânimo, com escuta acolhedora e sem julgamento.",
        "intro": [
            "Há tristezas que passam com o tempo e há outras que vão tomando o espaço: o que antes dava prazer perde a graça, levantar da cama vira um esforço, a sensação é de estar no automático ou sem saída.",
            "Muita gente demora a buscar ajuda porque acha que \"não tem motivo\" para estar assim, ou que deveria dar conta sozinha. A terapia é um lugar para falar disso sem precisar justificar o que sente.",
        ],
        "aparece": [
            "Tristeza ou vazio na maior parte dos dias",
            "Cansaço, falta de energia e de vontade",
            "Perda de interesse por coisas que antes faziam sentido",
            "Culpa, sensação de inutilidade ou de ser um peso",
            "Mudanças no sono e no apetite",
        ],
        "ajuda": [
            "No início, o mais importante é ter um espaço regular, onde você é escutado(a) sem cobrança. Às vezes, só conseguir falar já é um movimento.",
            "Aos poucos, vamos entendendo o que pesa: perdas, frustrações, relações, exigências consigo mesmo(a). A terapia não promete apagar a tristeza, mas costuma ajudar a encontrar outros caminhos para ela.",
            "Em muitos casos, o acompanhamento com psiquiatra é importante. Conversamos sobre isso com cuidado, quando for o caso.",
        ],
        "urgente": "Se você tem pensado em morrer ou em se machucar, fale com alguém agora: CVV, ligação gratuita no 188, 24 horas, ou chat em cvv.org.br. Em emergência, SAMU 192. Você não precisa passar por isso sozinho(a).",
        "faq": [
            ("Como saber se é depressão ou uma fase triste?", "O diagnóstico é feito por um profissional, numa avaliação cuidadosa. Se a tristeza dura semanas, atrapalha a rotina ou você não se reconhece mais, vale buscar ajuda, seja qual for o nome."),
            ("A terapia substitui o remédio?", "Não necessariamente: são cuidados diferentes, que podem caminhar juntos. Quem avalia a medicação é o médico."),
            ("E se eu não conseguir falar na sessão?", "Tudo bem. O silêncio também faz parte. Vamos no seu ritmo, e não há forma certa de começar."),
        ],
        "relacionados": ["burnout", "luto", "autoestima", "ansiedade"],
    },
    {
        "slug": "burnout", "nome": "Burnout e esgotamento", "grupo": "Trabalho e vida",
        "h1": "Burnout e esgotamento: terapia online",
        "title": "Burnout e esgotamento no trabalho · Terapia online",
        "descricao": "Cansaço que não passa nem nas férias, irritação, sensação de não dar conta. Terapia online para burnout e esgotamento profissional.",
        "intro": [
            "O esgotamento raramente aparece de uma vez. Ele vai chegando: o fim de semana deixa de descansar, o domingo à noite pesa, o corpo dá sinais e a cabeça continua no trabalho mesmo de folga.",
            "Na terapia, olhamos para o trabalho e também para o que está por trás dele: a dificuldade de dizer não, a cobrança por desempenho, o lugar que o trabalho ocupa na sua vida e na sua história.",
        ],
        "aparece": [
            "Cansaço que não melhora com descanso",
            "Irritação, impaciência e sensação de estar no limite",
            "Dificuldade de concentração e esquecimentos",
            "Distanciamento das pessoas e do próprio trabalho",
            "Sintomas físicos: dores, insônia, problemas digestivos",
        ],
        "ajuda": [
            "Primeiro, abrir espaço para reconhecer o tamanho do cansaço, sem minimizar. Depois, entender as cobranças que você carrega: as que vêm de fora e as que vêm de dentro.",
            "A terapia costuma ajudar a recolocar limites, a rever escolhas e a pensar no que você quer para o seu trabalho, sem fórmulas prontas.",
        ],
        "urgente": None,
        "faq": [
            ("Burnout é a mesma coisa que estresse?", "O estresse faz parte da vida. O esgotamento é quando o desgaste se acumula e o descanso já não recupera. O diagnóstico é feito por profissional de saúde."),
            ("Preciso sair do emprego?", "Não há resposta pronta. A terapia é um lugar para pensar com calma sobre isso, sem decidir no impulso."),
            ("Atendem em horário que não atrapalha o trabalho?", "Atendemos online, de segunda a sábado, inclusive no começo da manhã e no fim da tarde."),
        ],
        "relacionados": ["ansiedade", "trabalho-e-carreira", "dificuldade-em-dizer-nao", "insonia"],
    },
    {
        "slug": "trabalho-e-carreira", "nome": "Trabalho e carreira", "grupo": "Trabalho e vida",
        "h1": "Terapia online para questões de trabalho e carreira",
        "title": "Trabalho, carreira e decisões profissionais · Terapia online",
        "descricao": "Dúvidas de carreira, conflitos no trabalho, medo de mudar, insegurança profissional. Terapia online para pensar o trabalho a partir da sua história.",
        "intro": [
            "O trabalho ocupa boa parte da vida, e muitas angústias aparecem nele: conflitos com chefes e colegas, medo de se expor, insatisfação que não tem nome, a dúvida entre ficar e mudar.",
            "Na terapia, o trabalho entra como mais uma cena da sua vida, ligada às outras: o que você aprendeu sobre esforço, valor e reconhecimento costuma aparecer ali também.",
        ],
        "aparece": [
            "Insatisfação com o trabalho, sem saber o que mudar",
            "Medo de errar, de ser avaliado(a) ou de se expor",
            "Conflitos repetidos com chefias ou colegas",
            "Dúvidas na transição de carreira ou na aposentadoria",
        ],
        "ajuda": [
            "Conversamos sobre as situações concretas e sobre o que se repete nelas. Muitas vezes, uma dificuldade no trabalho é parecida com outras da vida, e entender isso ajuda a agir de outro jeito.",
            "No site, há também o programa de Orientação profissional, que pode complementar as sessões.",
        ],
        "urgente": None,
        "faq": [
            ("Terapia ajuda a decidir sobre carreira?", "A terapia não decide por você, mas ajuda a separar o seu desejo das expectativas dos outros, o que costuma tornar a escolha mais clara."),
            ("Isso é o mesmo que coaching?", "Não. A terapia é um trabalho clínico, conduzido por profissional da área, que considera sua história e suas emoções, não só metas."),
        ],
        "relacionados": ["burnout", "autoestima", "mudancas-e-decisoes"],
    },
    {
        "slug": "insonia", "nome": "Insônia e sono agitado", "grupo": "Emoções e sintomas",
        "h1": "Insônia, ansiedade e sono agitado: terapia online",
        "title": "Insônia e ansiedade · Terapia online",
        "descricao": "Dificuldade para dormir, acordar de madrugada com a cabeça a mil, sono que não descansa. Como a terapia online pode ajudar quando a insônia vem com ansiedade.",
        "intro": [
            "Deitar e não conseguir desligar. Acordar às três da manhã repassando conversas, contas, problemas. A insônia costuma vir junto com preocupações que não encontraram outro lugar para aparecer durante o dia.",
            "A terapia não substitui a avaliação médica do sono, mas é um espaço importante para escutar o que a noite está trazendo.",
        ],
        "aparece": [
            "Demorar muito para pegar no sono",
            "Acordar de madrugada e não voltar a dormir",
            "Pensamentos acelerados na hora de deitar",
            "Cansaço e irritação durante o dia",
        ],
        "ajuda": [
            "Falar durante o dia do que insiste em aparecer à noite costuma diminuir o peso desses pensamentos. Também conversamos sobre a rotina e sobre o que acontece antes de dormir.",
            "Quando a insônia é persistente, é importante uma avaliação médica. Os dois cuidados se somam.",
        ],
        "urgente": None,
        "faq": [
            ("Insônia tem a ver com ansiedade?", "Muitas vezes sim, mas não sempre. Por isso a avaliação médica é importante, especialmente se a insônia é antiga ou intensa."),
            ("Posso fazer a sessão à noite?", "Os horários vão até as 19h de segunda a sexta. Sessões no fim do dia podem ser combinadas."),
        ],
        "relacionados": ["ansiedade", "crise-de-ansiedade-e-panico", "burnout"],
    },
    {
        "slug": "luto", "nome": "Luto e perdas", "grupo": "Perdas e mudanças",
        "h1": "Terapia online para luto e perdas",
        "title": "Luto e perdas · Terapia online com psicólogo e psicanalista",
        "descricao": "A morte de alguém querido, o fim de um projeto, uma perda difícil de explicar. Terapia online para atravessar o luto no seu tempo, com escuta cuidadosa.",
        "intro": [
            "O luto não segue um roteiro. Há dias de saudade, de raiva, de culpa, de vazio, e também dias em que parece que nada aconteceu. Muitas vezes, as pessoas em volta esperam que você \"supere\" mais rápido do que é possível.",
            "Na terapia, a perda pode ser falada com calma, quantas vezes for preciso. Não para esquecer, mas para encontrar um jeito de seguir com ela.",
        ],
        "aparece": [
            "Saudade intensa e pensamentos repetidos sobre quem se foi",
            "Culpa pelo que foi dito ou não dito",
            "Dificuldade de retomar a rotina",
            "Perdas que não são morte: separações, mudanças, saúde, emprego",
        ],
        "ajuda": [
            "Escutamos a sua história com quem ou com o que foi perdido: as lembranças, as palavras, o que ficou em aberto. Esse trabalho costuma dar ao luto um lugar, em vez de deixá-lo apenas doer.",
            "O luto é uma perda que se escuta como perda: não esperamos que você encontre um lado bom nela.",
        ],
        "urgente": "Se a dor vier junto com pensamentos de morrer, ligue para o CVV no 188 (gratuito, 24 horas) ou procure alguém de confiança agora.",
        "faq": [
            ("Quanto tempo dura o luto?", "Não existe prazo certo. Se a dor impede de viver por muito tempo ou fica cada vez mais pesada, vale buscar ajuda."),
            ("Faz sentido procurar terapia muito tempo depois da perda?", "Sim. Há lutos que só conseguem ser falados anos depois."),
        ],
        "relacionados": ["depressao", "fim-de-relacionamento", "mudancas-e-decisoes"],
    },
    {
        "slug": "fim-de-relacionamento", "nome": "Término de relacionamento", "grupo": "Relacionamentos",
        "h1": "Término de relacionamento: terapia online para atravessar o fim",
        "title": "Término de relacionamento e separação · Terapia online",
        "descricao": "Separação, divórcio, fim de namoro. Terapia online para lidar com a dor do término, a saudade, a raiva e a reconstrução da vida.",
        "intro": [
            "Um término mexe com muita coisa ao mesmo tempo: a rotina, os planos, a autoestima, as amizades, às vezes a casa e os filhos. É comum oscilar entre alívio, saudade, raiva e culpa num mesmo dia.",
            "A terapia oferece um lugar para falar de tudo isso sem precisar escolher um lado ou parecer forte.",
        ],
        "aparece": [
            "Pensar o tempo todo na pessoa e no que deu errado",
            "Vontade de voltar ou de entender \"por quê\"",
            "Medo de ficar só ou de não encontrar ninguém",
            "Repetir o mesmo tipo de relação",
        ],
        "ajuda": [
            "No começo, a terapia acolhe a dor. Depois, costuma ajudar a perceber o que se repete nas suas escolhas amorosas e o que você quer construir dali para frente.",
        ],
        "urgente": None,
        "faq": [
            ("Faço terapia individual ou de casal?", "Se a decisão de separar já foi tomada, normalmente é individual. Se o casal quer entender se continua, a terapia de casal pode ajudar."),
            ("Isso pode ajudar a não repetir os mesmos erros?", "A terapia não garante resultados, mas é um espaço para perceber padrões que se repetem, o que costuma abrir novas escolhas."),
        ],
        "relacionados": ["dependencia-emocional", "luto", "autoestima", "terapia-de-casal"],
    },
    {
        "slug": "terapia-de-casal", "nome": "Terapia de casal", "grupo": "Relacionamentos",
        "h1": "Terapia de casal online",
        "title": "Terapia de casal online · Rede Nexo",
        "descricao": "Brigas que se repetem, distância, falta de diálogo, crise de confiança. Terapia de casal online por videochamada, com psicólogo e psicanalista.",
        "intro": [
            "Muitos casais chegam à terapia dizendo que \"a mesma briga volta sempre\". O assunto muda, mas a cena é parecida: um cobra, o outro se fecha; um fala alto, o outro some.",
            "Na terapia de casal, cada um tem espaço para contar a sua versão. O objetivo não é decidir quem tem razão, mas entender o que está acontecendo entre vocês e o que cada um traz para a relação.",
        ],
        "aparece": [
            "Brigas repetidas pelos mesmos motivos",
            "Distância, falta de diálogo ou de intimidade",
            "Crise de confiança, ciúme ou traição",
            "Dúvida sobre continuar ou separar",
            "Mudanças grandes: filhos, mudança de cidade, perda de emprego",
        ],
        "ajuda": [
            "As sessões são com os dois, por videochamada, cada um de onde estiver ou juntos. Escutamos as duas versões de cada episódio, sem tomar partido.",
            "Com o tempo, o casal costuma conseguir conversar de outro jeito, inclusive sobre decisões difíceis. Em alguns momentos, pode ser útil combinar sessões individuais.",
            "No site, a Área do casal tem exercícios para fazer entre as sessões, se vocês quiserem.",
        ],
        "urgente": "Se houver medo, ameaça ou agressão na relação, a prioridade é a segurança: terapia de casal não é indicada nessas situações. Ligue 180 (Central de Atendimento à Mulher) ou 190 em perigo imediato.",
        "faq": [
            ("Os dois precisam estar no mesmo lugar?", "Não. Cada um pode entrar de um lugar diferente, desde que esteja num ambiente reservado."),
            ("E se só um de nós quiser fazer?", "É comum que um chegue primeiro. Vale conversar: às vezes a terapia individual é o melhor começo."),
            ("Quem atende casais?", "Os dois atendem casais: Guilherme Esteves, psicólogo e psicanalista (CRP 04/40972), e Gisele Miranda Esteves, psicanalista."),
        ],
        "relacionados": ["ciume-e-inseguranca", "traicao", "fim-de-relacionamento", "conflitos-familiares"],
    },
    {
        "slug": "ciume-e-inseguranca", "nome": "Ciúme e insegurança", "grupo": "Relacionamentos",
        "h1": "Ciúme e insegurança no relacionamento: terapia online",
        "title": "Ciúme excessivo e insegurança · Terapia online",
        "descricao": "Ciúme que machuca, medo de ser trocado(a), necessidade de checar o celular. Terapia online para entender o que o ciúme está dizendo.",
        "intro": [
            "O ciúme costuma vir acompanhado de vergonha: a pessoa sabe que está exagerando, mas não consegue parar de imaginar, perguntar, conferir. E cada briga deixa a relação mais tensa.",
            "Na terapia, o ciúme é escutado como uma pergunta, e não só como um problema: o que ele tenta proteger? Que medo ele carrega?",
        ],
        "aparece": [
            "Desconfiança constante, mesmo sem motivos concretos",
            "Necessidade de controlar, checar ou perguntar",
            "Comparação com outras pessoas",
            "Brigas que deixam culpa e cansaço",
        ],
        "ajuda": [
            "Conversamos sobre as cenas de ciúme, o que vem antes e o que acontece depois, e sobre a sua história com o amor e com o medo de perder. Esse trabalho costuma diminuir a urgência de controlar e abrir espaço para outras formas de se sentir seguro(a).",
        ],
        "urgente": "Se o ciúme na relação vem junto com controle, ameaças ou agressão, procure ajuda: Central de Atendimento à Mulher, 180; perigo imediato, 190.",
        "faq": [
            ("Ciúme é sinal de amor?", "O ciúme faz parte das relações, mas quando machuca ou controla, vale olhar para ele com cuidado."),
            ("Posso fazer terapia sozinho(a) sobre isso?", "Sim. Muitas pessoas começam pela terapia individual."),
        ],
        "relacionados": ["dependencia-emocional", "terapia-de-casal", "autoestima", "traicao"],
    },
    {
        "slug": "traicao", "nome": "Traição e crise de confiança", "grupo": "Relacionamentos",
        "h1": "Traição e crise de confiança: terapia online",
        "title": "Traição e infidelidade · Terapia individual e de casal online",
        "descricao": "Descobrir ou cometer uma traição abala tudo. Terapia online, individual ou de casal, para atravessar a crise de confiança e decidir com calma.",
        "intro": [
            "Depois de uma traição, a cabeça costuma girar em torno de perguntas sem fim: por quê, desde quando, o que eu fiz, dá para confiar de novo? Quem traiu também pode viver culpa, confusão e medo.",
            "A terapia, individual ou de casal, é um espaço para falar disso sem que a decisão precise ser tomada no calor da descoberta.",
        ],
        "aparece": [
            "Pensamentos repetitivos e necessidade de saber detalhes",
            "Raiva, humilhação, tristeza e dúvida",
            "Dificuldade de decidir entre continuar ou separar",
            "Culpa e confusão em quem traiu",
        ],
        "ajuda": [
            "Na terapia de casal, cada um conta a sua versão, e o que aconteceu pode ser falado com algum cuidado. Na individual, há espaço para entender o que você sente e o que deseja, sem pressa.",
        ],
        "urgente": None,
        "faq": [
            ("Dá para reconstruir a confiança?", "Alguns casais conseguem, outros decidem seguir caminhos diferentes. A terapia não define o resultado, mas ajuda a decidir com mais clareza."),
            ("Devo fazer terapia individual ou de casal?", "Depende do momento. Podemos conversar sobre isso na primeira sessão."),
        ],
        "relacionados": ["terapia-de-casal", "ciume-e-inseguranca", "fim-de-relacionamento"],
    },
    {
        "slug": "dependencia-emocional", "nome": "Dependência emocional", "grupo": "Relacionamentos",
        "h1": "Dependência emocional: terapia online",
        "title": "Dependência emocional · Terapia online",
        "descricao": "Medo de ficar só, aceitar o que machuca para não perder, viver em função do outro. Terapia online para dependência emocional.",
        "intro": [
            "Há relações em que a gente se esquece de si: tudo gira em torno do humor, das mensagens e das vontades do outro. A ideia de perder a pessoa parece insuportável, mesmo quando a relação faz mal.",
            "Na terapia, essa forma de amar pode ser olhada com calma, sem julgamento: de onde ela vem, o que ela garante e o que ela custa.",
        ],
        "aparece": [
            "Medo intenso de abandono ou de ficar só",
            "Dificuldade de dizer não ou de discordar",
            "Aceitar situações que machucam para manter a relação",
            "Perder o interesse por amigos, projetos e por si",
        ],
        "ajuda": [
            "Exploramos com cuidado o que você aprendeu a chamar de amor e de cuidado, e como isso aparece nas relações importantes. Aos poucos, outras formas de se relacionar podem se tornar possíveis.",
        ],
        "urgente": "Se você sente medo da pessoa com quem se relaciona, ou sofre ameaças ou agressões, procure ajuda: 180 (Central de Atendimento à Mulher) ou 190 em perigo imediato.",
        "faq": [
            ("Dependência emocional tem cura?", "Não usamos essa palavra na terapia. O trabalho costuma ampliar a liberdade de escolha, no ritmo de cada pessoa."),
            ("A Gisele atende esse tema?", "Sim. A Gisele atende adultos e casais, com foco em mulheres, inclusive em questões de limites, autoestima e relações. O Guilherme também atende adultos e casais."),
        ],
        "relacionados": ["relacoes-que-machucam", "autoestima", "dificuldade-em-dizer-nao", "fim-de-relacionamento"],
    },
    {
        "slug": "relacoes-que-machucam", "nome": "Relações que machucam", "grupo": "Relacionamentos",
        "h1": "Relacionamento abusivo e relações que machucam: apoio online",
        "title": "Relacionamento abusivo · Apoio psicológico online",
        "descricao": "Controle, humilhação, medo do parceiro ou da parceira. Informações de segurança e terapia online para quem vive ou viveu uma relação que machuca.",
        "intro": [
            "Nem toda violência deixa marcas visíveis. Controle do celular e do dinheiro, humilhações, ameaças, isolamento dos amigos e da família também machucam, e muitas vezes a pessoa demora a reconhecer o que está vivendo.",
            "Se você está nessa situação, a sua segurança vem primeiro. A terapia pode ser um apoio importante, junto com a rede de proteção.",
        ],
        "aparece": [
            "Medo da reação do outro",
            "Controle sobre roupas, saídas, dinheiro ou celular",
            "Humilhações, xingamentos ou ameaças",
            "Afastamento de amigos e família",
        ],
        "ajuda": [
            "Na terapia individual, há espaço para falar com segurança, entender o que está acontecendo e pensar, no seu tempo, nos próximos passos. A terapia de casal não é indicada quando há violência.",
        ],
        "urgente": "Em perigo imediato, ligue 190. Central de Atendimento à Mulher: 180 (gratuito, 24 horas, também pelo WhatsApp (61) 9610-0180). Se puder, avise uma pessoa de confiança.",
        "faq": [
            ("A sessão online é segura?", "Escolha um momento e um lugar em que você esteja sozinha(o) e possa falar. Se for arriscado, podemos combinar outro horário."),
            ("Homens também podem buscar ajuda?", "Sim. Qualquer pessoa que sofre violência numa relação pode e deve buscar apoio."),
        ],
        "relacionados": ["dependencia-emocional", "trauma", "autoestima"],
    },
    {
        "slug": "autoestima", "nome": "Autoestima e autocrítica", "grupo": "Você consigo",
        "h1": "Autoestima e autocrítica: terapia online",
        "title": "Baixa autoestima e autocrítica · Terapia online",
        "descricao": "Sentir que nunca é suficiente, comparar-se o tempo todo, ser duro(a) consigo. Terapia online para autoestima, com escuta psicanalítica.",
        "intro": [
            "Autoestima não é se achar perfeito(a): é conseguir se tratar com algum respeito, inclusive nos dias difíceis. Para muita gente, a voz interna é mais dura do que qualquer crítica de fora.",
            "Na terapia, essa voz pode ser escutada: de onde vem, com quem se parece, o que ela exige e o que ela cala.",
        ],
        "aparece": [
            "Comparação constante com os outros",
            "Medo de errar e de ser julgado(a)",
            "Dificuldade de aceitar elogios",
            "Cobrança excessiva e culpa",
        ],
        "ajuda": [
            "Ao falar das cenas em que você se sente menor, vamos percebendo as palavras que se repetem. Muitas vezes, elas foram ditas por alguém um dia e continuaram sendo repetidas por dentro. Reconhecer isso costuma abrir espaço para outra forma de olhar para si.",
            "No site, as trilhas de Habilidades emocionais e o Diário podem acompanhar o processo.",
        ],
        "urgente": None,
        "faq": [
            ("Terapia aumenta a autoestima?", "A terapia não promete resultados, mas é um lugar para entender a própria cobrança e construir uma relação mais gentil consigo."),
            ("A Gisele atende autoestima?", "Sim. A Gisele atende adultos e casais, com foco em mulheres, e trabalha muito com autoestima, limites e escolhas. O Guilherme também atende adultos e casais."),
        ],
        "relacionados": ["dificuldade-em-dizer-nao", "ansiedade", "timidez-e-ansiedade-social"],
    },
    {
        "slug": "dificuldade-em-dizer-nao", "nome": "Limites e dificuldade de dizer não", "grupo": "Você consigo",
        "h1": "Dificuldade de dizer não e de colocar limites: terapia online",
        "title": "Dificuldade em dizer não · Terapia online",
        "descricao": "Dar conta de tudo e de todos, menos de si. Terapia online para quem tem dificuldade de dizer não e de colocar limites.",
        "intro": [
            "Dizer sim para não decepcionar, para evitar conflito, para ser querido(a). No fim do dia, sobra pouco tempo e pouca energia para perguntar como você está.",
            "O \"não\" guardado costuma virar cansaço, irritação ou culpa. Na terapia, ele pode ganhar palavras.",
        ],
        "aparece": [
            "Assumir responsabilidades demais",
            "Culpa ao recusar um pedido",
            "Medo de desagradar ou de ser rejeitado(a)",
            "Sentir-se usado(a) ou invisível",
        ],
        "ajuda": [
            "Olhamos para as situações em que o não ficou preso e para o que você aprendeu sobre cuidar e ser cuidado(a). Colocar limites costuma ficar mais possível quando entendemos o que está em jogo em cada sim.",
        ],
        "urgente": None,
        "faq": [
            ("Dizer não é egoísmo?", "Não necessariamente. Limites também são uma forma de cuidar das relações."),
        ],
        "relacionados": ["autoestima", "burnout", "dependencia-emocional"],
    },
    {
        "slug": "conflitos-familiares", "nome": "Conflitos familiares", "grupo": "Relacionamentos",
        "h1": "Conflitos familiares: terapia online",
        "title": "Conflitos familiares · Terapia online para adultos",
        "descricao": "Brigas com pais, irmãos ou filhos adultos, mágoas antigas, cuidado de pais idosos. Terapia online para conflitos familiares.",
        "intro": [
            "A família é onde aprendemos as primeiras formas de amar, brigar e pedir. Por isso, os conflitos familiares costumam mexer tão fundo, mesmo na vida adulta.",
            "Na terapia, você pode falar dessas relações sem precisar defender ou acusar ninguém.",
        ],
        "aparece": [
            "Brigas que se repetem nas datas de família",
            "Mágoas antigas que voltam",
            "Sobrecarga no cuidado de pais idosos",
            "Dificuldade de conviver com escolhas dos filhos adultos",
        ],
        "ajuda": [
            "Escutamos a sua posição na família e o que se repete entre as gerações. Isso costuma ajudar a sair de lugares fixos e a decidir como você quer estar nessas relações.",
        ],
        "urgente": None,
        "faq": [
            ("Vocês fazem terapia familiar?", "Atendemos adultos individualmente e casais. Questões familiares são muito trabalhadas na terapia individual."),
        ],
        "relacionados": ["terapia-de-casal", "luto", "dificuldade-em-dizer-nao"],
    },
    {
        "slug": "procrastinacao-e-foco", "nome": "Procrastinação e foco", "grupo": "Você consigo",
        "h1": "Procrastinação, falta de foco e suspeita de TDAH em adultos",
        "title": "Procrastinação e falta de foco · Terapia online para adultos",
        "descricao": "Deixar tudo para depois, dificuldade de concentração, suspeita de TDAH. Como a terapia online pode ajudar adultos com procrastinação e foco.",
        "intro": [
            "Procrastinar não é preguiça. Muitas vezes, adiar é um jeito de fugir de algo que pesa: medo de errar, de ser avaliado(a), de não estar à altura.",
            "Há também quem desconfie de TDAH. O diagnóstico é feito por avaliação especializada (médica e neuropsicológica). A terapia pode acompanhar esse caminho e ajudar no dia a dia.",
        ],
        "aparece": [
            "Deixar tarefas importantes para a última hora",
            "Começar muitas coisas e não terminar",
            "Dificuldade de concentração e esquecimentos",
            "Culpa e autocrítica por não render",
        ],
        "ajuda": [
            "Conversamos sobre o que está por trás do adiamento e sobre a sua rotina concreta. No site, o programa de Hábitos e desafios pode ajudar com pequenos passos entre as sessões.",
            "Se houver suspeita de TDAH, orientamos sobre a avaliação adequada.",
        ],
        "urgente": None,
        "faq": [
            ("Vocês diagnosticam TDAH?", "Não pela internet nem numa sessão. O diagnóstico exige avaliação especializada; podemos orientar sobre esse caminho."),
            ("A linguagem do site é adaptada?", "Sim: as trilhas de Habilidades emocionais têm um modo de linguagem direta, pensado também para pessoas autistas e neurodivergentes."),
        ],
        "relacionados": ["autoestima", "ansiedade", "trabalho-e-carreira"],
    },
    {
        "slug": "timidez-e-ansiedade-social", "nome": "Timidez e ansiedade social", "grupo": "Você consigo",
        "h1": "Timidez e ansiedade social: terapia online",
        "title": "Timidez, vergonha e ansiedade social · Terapia online",
        "descricao": "Medo de falar em público, de ser julgado(a), de puxar conversa. Terapia online para timidez e ansiedade social, a partir de casa.",
        "intro": [
            "Para algumas pessoas, situações sociais simples custam muito: falar numa reunião, ligar para alguém, entrar numa festa. O medo de ser julgado(a) faz evitar, e evitar faz o medo crescer.",
            "Começar a terapia online, de casa, costuma ser um primeiro passo mais possível.",
        ],
        "aparece": [
            "Medo de falar em público ou em grupo",
            "Ensaiar conversas e repassá-las depois",
            "Evitar eventos e convites",
            "Sintomas físicos: rubor, tremor, voz falhando",
        ],
        "ajuda": [
            "Falamos das cenas que mais assustam e do olhar que você teme. Entender de quem é esse olhar costuma tirar parte do seu poder.",
        ],
        "urgente": None,
        "faq": [
            ("Vou ter que ligar a câmera?", "A videochamada é o formato combinado, mas podemos ir no seu ritmo nas primeiras sessões."),
        ],
        "relacionados": ["ansiedade", "autoestima", "crise-de-ansiedade-e-panico"],
    },
    {
        "slug": "trauma", "nome": "Traumas e experiências difíceis", "grupo": "Perdas e mudanças",
        "h1": "Traumas e experiências difíceis: terapia online",
        "title": "Trauma e experiências difíceis · Terapia online",
        "descricao": "Lembranças que voltam, sustos, sensação de alerta constante depois de algo difícil. Terapia online com escuta cuidadosa para experiências traumáticas.",
        "intro": [
            "Depois de uma experiência muito difícil, é comum que as lembranças voltem sem aviso, que o corpo fique em alerta e que certas situações sejam evitadas.",
            "Na terapia, nada precisa ser contado antes da hora. O trabalho começa pela segurança e pelo que você consegue e quer falar.",
        ],
        "aparece": [
            "Lembranças e imagens que voltam sem querer",
            "Pesadelos e sono agitado",
            "Sustos, irritação e sensação de alerta",
            "Evitar lugares, pessoas ou assuntos",
        ],
        "ajuda": [
            "Vamos no seu ritmo. Com o tempo, o que ficou sem palavras pode encontrar algum lugar na sua história, o que costuma diminuir o peso das lembranças.",
        ],
        "urgente": "Se você está em perigo ou pensando em se machucar, ligue 190 (polícia), 192 (SAMU) ou 188 (CVV, 24 horas).",
        "faq": [
            ("Preciso contar tudo na primeira sessão?", "Não. Você decide o que e quando falar."),
        ],
        "relacionados": ["crise-de-ansiedade-e-panico", "relacoes-que-machucam", "luto"],
    },
    {
        "slug": "mudancas-e-decisoes", "nome": "Mudanças e decisões difíceis", "grupo": "Perdas e mudanças",
        "h1": "Mudanças, decisões difíceis e crise de sentido: terapia online",
        "title": "Mudanças de vida e decisões difíceis · Terapia online",
        "descricao": "Mudança de cidade ou de país, filhos saindo de casa, aposentadoria, sensação de vazio. Terapia online para atravessar mudanças e decidir com calma.",
        "intro": [
            "Mudanças, mesmo as desejadas, costumam abalar: o que era familiar some e ainda não há um novo lugar. Também há fases em que tudo parece certo por fora, mas falta sentido por dentro.",
            "A terapia é um tempo para pensar sem pressa, com alguém que escuta sem decidir por você.",
        ],
        "aparece": [
            "Dúvida entre caminhos diferentes",
            "Sensação de estar perdido(a) ou sem propósito",
            "Saudade e estranhamento após mudar de cidade ou de país",
            "Fim de uma fase: filhos crescendo, aposentadoria",
        ],
        "ajuda": [
            "Falamos das escolhas que estão em jogo e da sua história com elas. No site, a Mentoria de vida (roda da vida, metas e revisão semanal) pode acompanhar esse momento.",
        ],
        "urgente": None,
        "faq": [
            ("Brasileiros que moram fora podem fazer terapia?", "Sim. O atendimento online é feito em português, de qualquer lugar do mundo, respeitando o fuso de Brasília."),
        ],
        "relacionados": ["trabalho-e-carreira", "luto", "autoconhecimento"],
    },
    {
        "slug": "maternidade", "nome": "Maternidade e puerpério", "grupo": "Perdas e mudanças",
        "h1": "Maternidade, puerpério e sobrecarga: terapia online para mulheres",
        "title": "Maternidade e puerpério · Terapia online com Gisele Miranda",
        "descricao": "Sobrecarga, culpa, solidão e mudanças depois de ter filhos. Terapia online para mães, com escuta psicanalítica.",
        "intro": [
            "A maternidade muda tudo: o corpo, o sono, o trabalho, o casal, a relação com a própria mãe. Junto com o amor, podem vir cansaço, solidão, culpa e a sensação de ter perdido a si mesma.",
            "A terapia é um lugar para falar disso sem precisar dar conta da imagem de mãe perfeita.",
        ],
        "aparece": [
            "Cansaço extremo e sobrecarga",
            "Culpa por sentir raiva ou vontade de estar só",
            "Tristeza persistente depois do parto",
            "Dificuldade de dividir tarefas e de pedir ajuda",
        ],
        "ajuda": [
            "Escutamos a sua experiência como ela é, sem idealizações. Muitas mulheres encontram na terapia um tempo só seu, no meio da rotina.",
        ],
        "urgente": "Se depois do parto a tristeza for intensa, ou surgirem pensamentos de se machucar ou machucar o bebê, procure ajuda médica imediatamente: SAMU 192 ou CVV 188.",
        "faq": [
            ("Posso fazer a sessão com o bebê por perto?", "Pode acontecer, e tudo bem. O ideal é um momento em que você consiga falar com alguma tranquilidade."),
        ],
        "relacionados": ["depressao", "dificuldade-em-dizer-nao", "conflitos-familiares"],
        "quem": ["giselesteves"],
    },
    {
        "slug": "compulsoes-e-habitos", "nome": "Compulsões e hábitos", "grupo": "Emoções e sintomas",
        "h1": "Compulsões e hábitos que fogem do controle: terapia online",
        "title": "Compulsões (álcool, compras, celular, jogos) · Terapia online",
        "descricao": "Beber, comprar, jogar ou ficar no celular mais do que gostaria. Terapia online para compulsões e hábitos que fogem do controle.",
        "intro": [
            "Às vezes, um hábito que começou como alívio vira um problema: beber para relaxar, comprar para se sentir melhor, jogar ou rolar a tela até tarde. A promessa de parar se repete, e a culpa também.",
            "Na terapia, olhamos para o hábito e para o que ele faz por você: que angústia ele acalma, que vazio ele preenche.",
        ],
        "aparece": [
            "Fazer mais do que planejava e se arrepender",
            "Esconder o hábito de quem está perto",
            "Prejuízos no dinheiro, no trabalho ou nas relações",
            "Tentativas repetidas de parar",
        ],
        "ajuda": [
            "Sem julgamento, falamos das situações em que a compulsão aparece. Quando é importante, orientamos sobre acompanhamento médico e grupos de apoio, que somam ao trabalho terapêutico.",
        ],
        "urgente": "Em caso de intoxicação ou sinais de abstinência intensa, procure atendimento médico: SAMU 192.",
        "faq": [
            ("Vocês atendem dependência química?", "Atendemos adultos com questões ligadas ao uso de álcool e outros hábitos. Em casos graves, o cuidado precisa envolver também a equipe médica."),
        ],
        "relacionados": ["ansiedade", "depressao", "autoestima"],
    },
    {
        "slug": "sexualidade", "nome": "Sexualidade e vida íntima", "grupo": "Relacionamentos",
        "h1": "Sexualidade e vida íntima: terapia online",
        "title": "Sexualidade, desejo e vida íntima · Terapia online",
        "descricao": "Falta de desejo, dúvidas sobre a própria sexualidade, dificuldades na vida íntima do casal. Terapia online com escuta respeitosa e sem julgamentos.",
        "intro": [
            "A sexualidade é parte da vida e costuma ser um dos assuntos mais difíceis de falar. Falta de desejo, inseguranças, dúvidas sobre orientação ou identidade, diferenças no casal: tudo isso pode ser conversado na terapia.",
        ],
        "aparece": [
            "Queda do desejo ou do prazer",
            "Ansiedade ou vergonha na intimidade",
            "Dúvidas sobre a própria sexualidade",
            "Diferenças de desejo no casal",
        ],
        "ajuda": [
            "A terapia oferece um lugar sigiloso e respeitoso para falar de si sem rótulos prontos. Quando há sintomas físicos, orientamos também a buscar avaliação médica.",
        ],
        "urgente": None,
        "faq": [
            ("Vocês atendem pessoas LGBTQIA+?", "Sim. Atendemos todas as pessoas adultas com respeito à sua orientação e identidade."),
        ],
        "relacionados": ["terapia-de-casal", "autoestima", "ansiedade"],
    },
    {
        "slug": "autoconhecimento", "nome": "Autoconhecimento", "grupo": "Você consigo",
        "h1": "Terapia online para autoconhecimento",
        "title": "Autoconhecimento e psicanálise · Terapia online",
        "descricao": "Você não precisa estar em crise para fazer terapia. Psicanálise e terapia online para quem quer se conhecer melhor e entender o que se repete na própria vida.",
        "intro": [
            "Nem todo mundo chega à terapia por um sintoma. Muitas pessoas chegam porque percebem que algo se repete: o mesmo tipo de relação, o mesmo conflito, a mesma sensação de estar no lugar errado.",
            "A psicanálise parte das suas palavras para que você possa se escutar de outro jeito.",
        ],
        "aparece": [
            "Vontade de entender as próprias escolhas",
            "Padrões que se repetem em relações e no trabalho",
            "Curiosidade sobre a própria história",
        ],
        "ajuda": [
            "As sessões são um espaço para falar livremente. Aos poucos, palavras e cenas que se repetem começam a chamar atenção, e isso costuma abrir perguntas novas sobre o que você deseja.",
            "No site, o Diário MeEscuto acompanha o processo entre as sessões.",
        ],
        "urgente": None,
        "faq": [
            ("Qual a diferença entre psicologia e psicanálise?", "A psicologia é a profissão; a psicanálise é uma forma de escuta clínica, que dá atenção às palavras, à história e ao que se repete. O Guilherme é psicólogo e psicanalista; a Gisele, psicanalista."),
        ],
        "relacionados": ["mudancas-e-decisoes", "autoestima", "trabalho-e-carreira"],
    },
]

TEMAS_POR_SLUG = {t["slug"]: t for t in TEMAS}
GRUPOS = ["Emoções e sintomas", "Relacionamentos", "Você consigo", "Trabalho e vida", "Perdas e mudanças"]

# Guias: respostas às perguntas de quem está pensando em começar
GUIAS: list[dict] = [
    {
        "slug": "como-saber-se-preciso-de-terapia",
        "h1": "Como saber se preciso de terapia?",
        "title": "Como saber se preciso de terapia? Sinais e dúvidas comuns",
        "descricao": "Você não precisa estar no limite para começar. Sinais de que pode ser hora de procurar um psicólogo, e como dar o primeiro passo.",
        "secoes": [
            ("Não existe um \"motivo suficiente\"", ["Muita gente adia a terapia achando que o próprio sofrimento \"não é grave o bastante\". Mas a terapia não é só para crises: é um lugar para falar do que pesa, do que se repete e do que você quer entender."]),
            ("Alguns sinais comuns", ["Quando um sentimento dura semanas e atrapalha a rotina; quando o mesmo problema volta em relações diferentes; quando você não se reconhece mais; quando o corpo dá sinais (sono, apetite, dores) e os exames não explicam; quando você sente que não tem com quem falar."]),
            ("Como começar", ["Escolha um profissional com registro e uma abordagem com a qual você se identifique. Na primeira sessão, você conta o que trouxe você e tira dúvidas sobre o funcionamento: frequência, horários e valores, que são combinados antes de começar."]),
        ],
        "faq": [
            ("Preciso estar mal para fazer terapia?", "Não. Muitas pessoas procuram terapia para se conhecer melhor ou atravessar uma fase de mudanças."),
            ("O que eu falo na primeira sessão?", "O que vier. Não existe jeito certo de começar; o profissional ajuda a conduzir a conversa."),
        ],
    },
    {
        "slug": "como-funciona-a-terapia-online",
        "h1": "Como funciona a terapia online?",
        "title": "Como funciona a terapia online? Passo a passo",
        "descricao": "Videochamada, sigilo, horários, primeira sessão: tudo o que você precisa saber antes de começar a terapia online.",
        "secoes": [
            ("Por videochamada, de onde você estiver", ["A sessão acontece por videochamada (Google Meet), com duração de 50 minutos. Você precisa de um celular ou computador com internet e de um lugar reservado, onde possa falar à vontade."]),
            ("Regulamentada e com sigilo", ["O atendimento psicológico online é regulamentado pelo Conselho Federal de Psicologia e segue as mesmas regras de ética e sigilo do presencial."]),
            ("Como marcar na Rede Nexo", ["Você cria sua conta, marca a primeira sessão para nos conhecermos e, depois dela, combinamos um horário fixo, semanal ou quinzenal. O link chega pelo WhatsApp e no Google Agenda."]),
        ],
        "faq": [
            ("Terapia online funciona?", "Para a maioria das pessoas e demandas, sim. O vínculo e a regularidade são o que mais fazem diferença."),
            ("E se a internet cair?", "Reconectamos pelo mesmo link. Se não der, combinamos pelo WhatsApp."),
        ],
    },
    {
        "slug": "psicologo-psicanalista-ou-psiquiatra",
        "h1": "Psicólogo, psicanalista ou psiquiatra: qual procurar?",
        "title": "Psicólogo, psicanalista ou psiquiatra? Entenda as diferenças",
        "descricao": "Entenda a diferença entre psicólogo, psicanalista e psiquiatra e quando procurar cada um. Explicação simples, sem jargão.",
        "secoes": [
            ("Psicólogo", ["Profissional formado em Psicologia e registrado no Conselho Regional de Psicologia (CRP). Faz psicoterapia e avaliação psicológica. Não prescreve remédios."]),
            ("Psicanalista", ["A psicanálise é uma forma de escuta clínica, que dá atenção às palavras, à história e ao que se repete. Psicanalistas fazem uma longa formação própria. Um psicólogo pode ser também psicanalista, como o Guilherme."]),
            ("Psiquiatra", ["Médico especializado em saúde mental. Faz diagnóstico médico e, quando necessário, prescreve medicação. Muitas pessoas fazem terapia e acompanhamento psiquiátrico ao mesmo tempo."]),
        ],
        "faq": [
            ("Por onde começar?", "Se você não sabe, comece por quem escuta: um psicólogo ou psicanalista. Se for importante, ele orienta sobre a avaliação psiquiátrica."),
        ],
    },
    {
        "slug": "primeira-sessao-de-terapia",
        "h1": "Primeira sessão de terapia: o que esperar",
        "title": "Primeira sessão de terapia: o que esperar e o que falar",
        "descricao": "Nervoso(a) com a primeira sessão? Veja como ela costuma ser, o que falar e quais perguntas fazer ao psicólogo.",
        "secoes": [
            ("Como costuma ser", ["Na primeira sessão, você conta o que trouxe você até ali, do seu jeito. O profissional escuta, faz algumas perguntas e explica como trabalha."]),
            ("Perguntas que você pode fazer", ["Como funciona a frequência? Quanto tempo dura cada sessão? Qual o valor e a forma de pagamento? O que acontece se eu precisar faltar?"]),
            ("Na Rede Nexo", ["A primeira sessão é para nos conhecermos. Depois dela, combinamos se e como seguir, e o seu horário fixo."]),
        ],
        "faq": [
            ("E se eu não gostar do profissional?", "Tudo bem. O vínculo é importante; você pode procurar outra pessoa."),
        ],
    },
    {
        "slug": "como-escolher-um-psicologo",
        "h1": "Como escolher um psicólogo online",
        "title": "Como escolher um psicólogo online com segurança",
        "descricao": "Registro no CRP, abordagem, horários e vínculo: um guia simples para escolher um psicólogo online com segurança.",
        "secoes": [
            ("Confira o registro", ["Todo psicólogo tem registro no Conselho Regional de Psicologia. Você pode consultar no Cadastro Nacional de Psicólogos, no site do CFP. O Guilherme é CRP 04/40972."]),
            ("Conheça a abordagem", ["Cada profissional trabalha de um jeito. Na Rede Nexo, a escuta é psicanalítica: partimos das suas palavras e da sua história."]),
            ("Combine o prático", ["Horários, frequência, valores e forma de pagamento devem ser combinados antes de começar."]),
        ],
        "faq": [
            ("Desconfie de promessas", "Profissionais sérios não prometem cura nem prazo de melhora. Isso é uma regra do Código de Ética."),
        ],
    },
    {
        "slug": "psicologo-em-belo-horizonte",
        "h1": "Psicólogo em Belo Horizonte, com atendimento online",
        "title": "Psicólogo em Belo Horizonte (BH) · Terapia online",
        "descricao": "Psicólogo e psicanalista em Belo Horizonte com atendimento 100% online para adultos e casais de BH, de Minas e de todo o Brasil.",
        "secoes": [
            ("De BH para onde você estiver", ["A Rede Nexo é de Belo Horizonte e atende 100% online, por videochamada. Você pode estar em BH, na região metropolitana, em outra cidade ou fora do Brasil."]),
            ("Quem atende", ["Guilherme Esteves Sacramento, psicólogo e psicanalista (CRP 04/40972), atende adultos e casais. Gisele Miranda Esteves, psicanalista, atende adultos e casais, com foco em mulheres."]),
            ("Horários", ["Segunda a sexta, das 9h às 19h, e sábado, das 9h às 17h (horário de Brasília). Sessões de 50 minutos."]),
        ],
        "faq": [
            ("Vocês atendem presencialmente em BH?", "No momento, o atendimento é apenas online."),
        ],
    },
]
GUIAS_POR_SLUG = {g["slug"]: g for g in GUIAS}
