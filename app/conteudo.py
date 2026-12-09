"""Conteúdo fixo dos programas (abas laterais).

Escrito para não prometer resultado, não diagnosticar e não substituir a
sessão. Cada lição tem uma versão em "linguagem direta" (frases literais,
passo a passo, sem metáforas), pensada também para pessoas autistas.
"""

PROGRAMAS = [
    {"slug": "meescuto", "nome": "Diário MeEscuto", "icone": "diario",
     "resumo": "Escreva como você está se sentindo: a emoção, a intensidade de 0 a 10, o que aconteceu, o que pensou e o que sentiu no corpo."},
    {"slug": "habitos", "nome": "Hábitos e desafios", "icone": "folha",
     "resumo": "Pequenas práticas diárias e desafios de 7 a 21 dias, com uma anotação por dia."},
    {"slug": "habilidades", "nome": "Habilidades emocionais", "icone": "trilha",
     "resumo": "Trilhas curtas de resiliência, empatia, conversas difíceis e regulação das emoções. Com modo de linguagem direta."},
    {"slug": "casais", "nome": "Área do casal", "icone": "casal",
     "resumo": "Exercícios para conversar melhor: o mapa das brigas, necessidades por trás das cobranças e acordos possíveis."},
    {"slug": "carreira", "nome": "Orientação profissional", "icone": "bussola",
     "resumo": "Um questionário de interesses e valores para pensar caminhos de trabalho e estudo."},
    {"slug": "mentoria", "nome": "Mentoria de vida", "icone": "roda",
     "resumo": "Roda da vida, metas de 90 dias e revisão semanal, no seu ritmo, para escolher onde colocar sua energia."},
    {"slug": "biblioteca", "nome": "Biblioteca", "icone": "livro",
     "resumo": "Textos de Guilherme e Gisele sobre relacionamentos, ansiedade, limites e escolhas."},
]
PROGRAMAS_POR_SLUG = {p["slug"]: p for p in PROGRAMAS}

# Detalhes mostrados na página pública de cada programa (/programas/<slug>).
DETALHES_PROGRAMAS = {
    "meescuto": {
        "para": "Para quem quer colocar em palavras o que viveu entre uma sessão e outra, sem esquecer o que pareceu importante.",
        "como": ["Abra o diário e responda: como você está se sentindo?",
                 "Escreva do seu jeito, com a história que quiser contar.",
                 "Se fizer sentido, leve o registro para a próxima sessão."],
        "temas": ["ansiedade", "autoconhecimento", "autoestima"]},
    "habitos": {
        "para": "Para quem quer criar pequenas rotinas de cuidado, sem cobrança e sem pontuação.",
        "como": ["Escolha um hábito simples ou um desafio de 7 a 21 dias.",
                 "Faça uma anotação curta por dia.",
                 "Observe o que ajudou e o que atrapalhou, e leve para a sessão se quiser."],
        "temas": ["procrastinacao-e-foco", "compulsoes-e-habitos", "burnout"]},
    "habilidades": {
        "para": "Para quem quer treinar, aos poucos, jeitos de lidar com conversas difíceis e emoções intensas.",
        "como": ["Escolha uma trilha: resiliência, empatia, conversas difíceis ou regulação das emoções.",
                 "Faça um passo curto por vez, no seu ritmo.",
                 "Se preferir, use o modo de linguagem direta, mais objetivo."],
        "temas": ["dificuldade-em-dizer-nao", "timidez-e-ansiedade-social", "conflitos-familiares"]},
    "casais": {
        "para": "Para casais que querem conversar melhor e entender por que as brigas sempre terminam do mesmo jeito.",
        "como": ["Monte o mapa das brigas: onde começam e como terminam.",
                 "Descubra as necessidades por trás das cobranças.",
                 "Anote acordos possíveis para levar para a conversa ou para a terapia de casal."],
        "temas": ["terapia-de-casal", "ciume-e-inseguranca", "traicao"]},
    "carreira": {
        "para": "Para quem está em dúvida sobre trabalho, estudo ou uma mudança de rumo.",
        "como": ["Responda a um questionário de interesses e valores.",
                 "Veja os caminhos que combinam mais com você.",
                 "Use o resultado como ponto de partida para pensar, sozinho ou na sessão."],
        "temas": ["trabalho-e-carreira", "mudancas-e-decisoes", "burnout"]},
    "mentoria": {
        "para": "Para quem quer olhar a vida como um todo e escolher onde colocar energia nos próximos meses.",
        "como": ["Preencha a roda da vida e veja as áreas que pedem atenção.",
                 "Escolha metas para os próximos 90 dias.",
                 "Faça uma revisão rápida a cada semana."],
        "temas": ["mudancas-e-decisoes", "autoconhecimento", "procrastinacao-e-foco"]},
}

EMOCOES = [
    ("alegria", "Alegria", "#e9b949"),
    ("calma", "Calma", "#3cc4cf"),
    ("gratidao", "Gratidão", "#7bbf6a"),
    ("esperanca", "Esperança", "#9fd3a8"),
    ("cansaco", "Cansaço", "#a59fb8"),
    ("ansiedade", "Ansiedade", "#e08a4f"),
    ("tristeza", "Tristeza", "#5b7fb3"),
    ("raiva", "Raiva", "#c8553d"),
    ("medo", "Medo", "#8a6fb0"),
    ("culpa", "Culpa", "#9a8c7a"),
    ("solidao", "Solidão", "#6c8a99"),
    ("confusao", "Confusão", "#b5a24d"),
]
EMOCOES_POR_SLUG = {e[0]: e for e in EMOCOES}

# ---------------------------------------------------------------------------
# Hábitos e desafios
# ---------------------------------------------------------------------------

HABITOS_SUGERIDOS = [
    "Beber água ao acordar",
    "Caminhar 15 minutos",
    "Dormir no mesmo horário",
    "Ficar 30 minutos sem celular antes de dormir",
    "Escrever três linhas no diário",
    "Fazer uma pausa de 5 minutos à tarde",
]

DESAFIOS = {
    "caminhada-7": {
        "nome": "7 dias de caminhada consciente",
        "descricao": "Pode ajudar a reduzir a ansiedade e estar mais conectado com o momento presente.",
        "orientacao": ("Reserve de 10 a 20 minutos por dia para essa prática. Não se preocupe em executá-la perfeitamente. "
                       "O exercício consiste em perceber quando sua atenção se dispersa e direcioná-la novamente ao presente."),
        "dias": [
            "Observe o ambiente|Preste atenção às árvores, às cores, às formas e aos pequenos detalhes que normalmente passam despercebidos.",
            "Perceba sua respiração|Observe o ritmo natural da sua respiração enquanto caminha, sem tentar controlá-la.",
            "Escute os sons|Direcione sua atenção aos sons da natureza e do ambiente à sua volta.",
            "Sinta seu corpo|Perceba o contato dos pés com o chão, o movimento dos braços e as sensações do seu corpo.",
            "Observe seus pensamentos|Perceba os pensamentos que surgem, sem a necessidade de respondê-los ou resolvê-los.",
            "Desacelere|Diminua o ritmo dos seus passos. Experimente caminhar sem pressa e sem se preocupar com o destino.",
            "Experimente o presente|Integre todas as práticas anteriores. Observe, escute, respire e perceba o que está acontecendo aqui e agora.",
        ],
    },
    "limites-14b": {
        "nome": "14 dias de limites",
        "descricao": "Exercícios práticos para perceber onde você se sobrecarrega, reconhecer suas necessidades e treinar o “não”.",
        "dias": [
            "Liste tudo o que você fez hoje para outras pessoas.",
            "Identifique quais dessas coisas você fez por vontade e quais fez por obrigação.",
            "Observe em quais situações você diz “sim” querendo dizer “não”.",
            "Identifique o que você teme que aconteça quando diz “não”.",
            "Liste as responsabilidades que você assumiu, mas que não são suas.",
            "Antes de aceitar um pedido, diga: “Vou pensar e depois te respondo”.",
            "Reserve um tempo do seu dia exclusivamente para você.",
            "Diga “não” a um pequeno pedido que você não deseja atender.",
            "Experimente dizer “não” sem apresentar justificativas excessivas.",
            "Comunique uma necessidade sua de forma clara e respeitosa.",
            "Peça ajuda em algo que você costuma fazer sozinho.",
            "Identifique uma situação em que você ultrapassa seus limites para não desagradar alguém.",
            "Observe como você se sente ao priorizar suas próprias necessidades, sem tentar compensar o outro.",
            "Escreva três limites que você deseja estabelecer e respeitar daqui em diante.",
        ],
    },
    "escrita-terapeutica-21": {
        "nome": "21 dias de escrita terapêutica",
        "descricao": "Pode ajudar a organizar os pensamentos, compreender suas emoções e reconhecer padrões de comportamento.",
        "dias": [
            "O que ocupou sua cabeça hoje?",
            "Qual emoção esteve mais presente no seu dia?",
            "O que tem consumido a sua energia ultimamente?",
            "O que você gostaria de dizer, mas tem guardado para si?",
            "O que você tem tentado controlar que não depende de você?",
            "Em quais situações você sente dificuldade de dizer não?",
            "O que tem exigido demais de você?",
            "Qual situação costuma despertar sua ansiedade?",
            "O que você tem evitado enfrentar?",
            "O que você costuma fazer quando se sente frustrado?",
            "Quais pensamentos têm se repetido na sua rotina?",
            "O que você teme que aconteça se mudar?",
            "Qual comportamento você repete mesmo sabendo que lhe faz mal?",
            "O que você espera dos outros que poderia oferecer a si mesmo?",
            "Em quais situações você deixa de respeitar seus próprios limites?",
            "O que você tem feito apenas para corresponder às expectativas dos outros?",
            "O que você precisa aprender a aceitar?",
            "O que significa ter uma vida mais leve para você?",
            "O que você gostaria de fazer diferente, mas continua adiando?",
            "Qual pequena mudança depende exclusivamente de você?",
            "O que você descobriu sobre si ao longo desses dias?",
        ],
    },
}

# Desafios usados até 12/2026: só aparecem para quem já tinha começado (as anotações continuam).
DESAFIOS_ANTIGOS = {
    "pausas-7": {
        "nome": "7 dias de pausas",
        "descricao": "Uma pausa curta por dia para perceber como você está.",
        "dias": [
            "Pare 3 minutos. Repare na respiração, sem tentar mudar nada.",
            "Anote uma coisa que você sentiu hoje e em que momento.",
            "Faça uma refeição sem tela.",
            "Saia 10 minutos ao ar livre e observe o que tem em volta.",
            "Escreva uma frase que você disse a si mesmo hoje. Ela foi gentil?",
            "Desligue as notificações por 1 hora.",
            "Releia a semana: qual pausa fez mais diferença?",
        ],
    },
    "escrita-21": {
        "nome": "21 dias de escrita",
        "descricao": "Uma pergunta por dia para escrever sobre você. Sem certo ou errado.",
        "dias": [
            "O que ocupou sua cabeça hoje?",
            "Uma conversa que ficou na memória. O que foi dito?",
            "Do que você sente falta?",
            "Quando você se sentiu à vontade esta semana?",
            "Uma palavra que você repete muito. Onde ela aparece?",
            "O que você adiou e por quê?",
            "Uma lembrança de infância que voltou recentemente.",
            "O que te irrita nos outros e talvez também em você?",
            "Uma escolha difícil que você fez. Como foi?",
            "Quem você procura quando as coisas apertam?",
            "O que você gostaria de dizer e ainda não disse?",
            "Um lugar onde você se sente em casa.",
            "O que você aprendeu a chamar de amor?",
            "Do que você abriu mão para agradar alguém?",
            "O que te descansa de verdade?",
            "Uma crítica que doeu. O que ela tocou?",
            "Um pequeno orgulho desta semana.",
            "O que você espera dos próximos meses?",
            "Qual pergunta você levaria para a sua sessão?",
            "Releia o que escreveu. O que se repete?",
            "Escreva uma carta curta para você daqui a um ano.",
        ],
    },
    "limites-14": {
        "nome": "14 dias de limites",
        "descricao": "Exercícios práticos para perceber onde você se sobrecarrega e treinar o 'não'.",
        "dias": [
            "Liste tudo o que você fez hoje para outras pessoas.",
            "Em qual desses momentos você queria ter dito não?",
            "Pratique: responda a um pedido com 'vou ver e te falo'.",
            "Perceba no corpo: onde aparece o incômodo quando você cede?",
            "Diga um 'não' pequeno, a algo de pouco risco.",
            "Escreva como foi. O que você temia que acontecesse?",
            "Reserve 30 minutos só seus e proteja esse tempo.",
            "Peça uma ajuda concreta a alguém.",
            "Releia: quais pedidos te cansam mais?",
            "Ensaie por escrito uma conversa sobre um limite.",
            "Recuse um compromisso que você não quer.",
            "Repare em quem respeitou seus limites esta semana.",
            "Escreva um limite que você quer manter daqui para frente.",
            "Releia os 14 dias. O que mudou na forma de dizer não?",
        ],
    },
}

# ---------------------------------------------------------------------------
# Habilidades emocionais (trilhas)
# ---------------------------------------------------------------------------

TRILHAS = {
    "resiliencia": {
        "nome": "Resiliência",
        "descricao": "Atravessar momentos difíceis sem precisar fingir que está tudo bem.",
        "licoes": [
            {"id": "r1", "titulo": "O que pesa agora",
             "texto": "Resiliência não é aguentar tudo calado. Começa por nomear o que está pesando, sem diminuir nem exagerar.",
             "direto": "Passo 1: escreva o problema principal desta semana em uma frase. Passo 2: dê uma nota de 0 a 10 para o quanto ele pesa. Passo 3: escreva uma coisa que já ajudou antes em uma situação parecida.",
             "perguntas": ["Qual é o problema principal desta semana?", "De 0 a 10, quanto ele pesa hoje?", "O que já te ajudou antes em algo parecido?"]},
            {"id": "r2", "titulo": "Sua rede de apoio",
             "texto": "Ninguém atravessa tudo sozinho. Saber a quem recorrer, e para quê, faz diferença nos dias ruins.",
             "direto": "Escreva o nome de 3 pessoas. Ao lado de cada uma, escreva para que você pode procurá-la: conversar, pedir ajuda prática ou se distrair.",
             "perguntas": ["Pessoa 1 e para que você pode procurá-la", "Pessoa 2 e para quê", "Pessoa 3 e para quê"]},
            {"id": "r3", "titulo": "Depois da tempestade",
             "texto": "Olhar para uma dificuldade que passou ajuda a reconhecer recursos que você já tem.",
             "direto": "Lembre de uma situação difícil que já terminou. Escreva: o que aconteceu, o que você fez e o que aprendeu.",
             "perguntas": ["O que aconteceu?", "O que você fez para atravessar?", "O que você leva disso?"]},
        ],
    },
    "empatia": {
        "nome": "Empatia",
        "descricao": "Entender o outro sem se perder de si.",
        "licoes": [
            {"id": "e1", "titulo": "Duas versões",
             "texto": "Toda conversa difícil tem pelo menos duas versões. Escutar a do outro não significa concordar com ela.",
             "direto": "Pense em um desentendimento recente. Escreva a sua versão em 2 frases. Depois escreva como a outra pessoa contaria, também em 2 frases.",
             "perguntas": ["Sua versão", "Como a outra pessoa contaria"]},
            {"id": "e2", "titulo": "O que a pessoa precisava",
             "texto": "Por trás de uma reação forte costuma existir uma necessidade: ser ouvido, ter segurança, ser reconhecido.",
             "direto": "Escolha uma reação de alguém que te incomodou. Escreva qual necessidade aquela pessoa podia estar tentando atender.",
             "perguntas": ["Qual reação te incomodou?", "Que necessidade pode estar por trás dela?"]},
        ],
    },
    "conversas": {
        "nome": "Conversas difíceis",
        "descricao": "Falar do que incomoda com mais clareza e menos acusação.",
        "licoes": [
            {"id": "c1", "titulo": "Fato, sentimento, pedido",
             "texto": "Uma forma simples de organizar a fala: o que aconteceu (sem julgamento), como você se sentiu e o que você pede.",
             "direto": "Complete as três frases: 1) 'Quando aconteceu...' 2) 'Eu me senti...' 3) 'Eu gostaria que...'",
             "perguntas": ["Quando aconteceu...", "Eu me senti...", "Eu gostaria que..."]},
            {"id": "c2", "titulo": "Ensaiar antes",
             "texto": "Escrever antes ajuda a perceber o tom e a escolher as palavras.",
             "direto": "Escreva a primeira frase que você vai dizer. Leia em voz alta. Mude o que soar como acusação.",
             "perguntas": ["Primeira versão da frase", "Versão revisada"]},
        ],
    },
    "regulacao": {
        "nome": "Regulação das emoções",
        "descricao": "Perceber a emoção no corpo e ganhar alguns segundos antes de reagir.",
        "licoes": [
            {"id": "g1", "titulo": "Onde a emoção aparece",
             "texto": "Antes de virar pensamento, a emoção costuma aparecer no corpo: aperto, calor, tremor, cansaço.",
             "direto": "Na próxima vez que sentir uma emoção forte, anote: 1) o nome da emoção, 2) o lugar do corpo onde sentiu, 3) o que estava acontecendo.",
             "perguntas": ["Nome da emoção", "Onde no corpo", "O que estava acontecendo"]},
            {"id": "g2", "titulo": "Plano para momentos de crise",
             "texto": "Ter um plano escrito, feito com calma, ajuda quando a cabeça está a mil.",
             "direto": "Escreva: 1) sinais de que você está ficando sobrecarregado, 2) duas coisas que te acalmam, 3) uma pessoa para avisar. Em perigo, ligue 188 (CVV) ou 192 (SAMU).",
             "perguntas": ["Meus sinais de sobrecarga", "Duas coisas que me acalmam", "Pessoa para avisar"]},
        ],
    },
}

# ---------------------------------------------------------------------------
# Área do casal
# ---------------------------------------------------------------------------

CASAIS = [
    {"id": "mapa-brigas", "titulo": "O mapa das brigas",
     "texto": "Muitas brigas têm assuntos diferentes e o mesmo roteiro: alguém fala mais alto, alguém se cala. Mapear o roteiro ajuda a sair dele.",
     "perguntas": ["Sobre o que foi a última discussão?", "Como ela começou?", "O que cada um fez (falou alto, se calou, saiu)?", "Como terminou?"]},
    {"id": "necessidades", "titulo": "A necessidade por trás da cobrança",
     "texto": "'Você nunca me ajuda' pode querer dizer 'estou cansada e preciso sentir que não estou sozinha'. Traduzir a cobrança muda a conversa.",
     "perguntas": ["Uma cobrança que você costuma fazer", "Qual necessidade está por trás dela?", "Como pedir isso de outra forma?"]},
    {"id": "perguntas-conversar", "titulo": "Perguntas para conversar a dois",
     "texto": "Escolham um momento calmo. Cada um responde, o outro só escuta, sem corrigir.",
     "perguntas": ["Quando você se sentiu mais perto de mim este mês?", "O que eu faço que te faz bem?", "O que você gostaria que fizéssemos mais juntos?"]},
    {"id": "acordos", "titulo": "Acordos possíveis",
     "texto": "Acordos funcionam melhor quando são pequenos, concretos e revisados depois.",
     "perguntas": ["Um acordo que queremos testar por 2 semanas", "Como vamos saber se funcionou?", "Data para conversarmos de novo"]},
]
CASAIS_AVISO = ("Se houver ameaça, controle, agressão ou medo do(a) parceiro(a), a prioridade é a sua segurança: "
                "estes exercícios não são indicados para essa situação. Violência contra a mulher: ligue 180. Perigo imediato: 190.")

# ---------------------------------------------------------------------------
# Orientação profissional
# ---------------------------------------------------------------------------

AREAS_INTERESSE = {
    "pratica": ("Mãos à obra", "Gosta de fazer, consertar, construir e ver o resultado concreto.",
                ["Técnico(a) em manutenção", "Engenharia", "Gastronomia", "Agronomia", "Fisioterapia"]),
    "investigativa": ("Investigar e entender", "Gosta de pesquisar, analisar e resolver problemas complexos.",
                      ["Pesquisa", "Análise de dados", "Medicina", "Programação", "Psicologia"]),
    "artistica": ("Criar e expressar", "Gosta de criar, imaginar e se expressar com liberdade.",
                  ["Design", "Arquitetura", "Comunicação", "Música", "Escrita"]),
    "social": ("Cuidar e ensinar", "Gosta de ajudar, orientar e conviver com pessoas.",
               ["Educação", "Saúde", "Serviço social", "Recursos humanos", "Psicologia"]),
    "empreendedora": ("Liderar e empreender", "Gosta de convencer, organizar equipes e assumir riscos.",
                      ["Gestão", "Vendas", "Direito", "Empreendedorismo", "Marketing"]),
    "organizadora": ("Organizar e planejar", "Gosta de ordem, processos claros e precisão.",
                     ["Contabilidade", "Administração", "Logística", "Finanças", "Gestão pública"]),
}

QUESTIONARIO_CARREIRA = [
    ("pratica", "Consertar ou montar coisas me dá satisfação."),
    ("pratica", "Prefiro aprender fazendo do que lendo."),
    ("pratica", "Gosto de atividades ao ar livre ou com o corpo."),
    ("pratica", "Ver um resultado concreto do meu trabalho é importante."),
    ("investigativa", "Gosto de entender como as coisas funcionam por dentro."),
    ("investigativa", "Resolver um problema difícil me anima."),
    ("investigativa", "Leio ou assisto conteúdos para aprender por conta própria."),
    ("investigativa", "Prefiro analisar antes de decidir."),
    ("artistica", "Tenho ideias novas com facilidade."),
    ("artistica", "Gosto de me expressar escrevendo, desenhando ou criando."),
    ("artistica", "Rotinas muito fixas me cansam."),
    ("artistica", "Valorizo beleza e originalidade no que faço."),
    ("social", "As pessoas costumam me procurar para desabafar."),
    ("social", "Gosto de ensinar o que sei."),
    ("social", "Trabalhar em equipe me motiva."),
    ("social", "Me importo em fazer diferença na vida de alguém."),
    ("empreendedora", "Gosto de liderar e tomar a frente."),
    ("empreendedora", "Convencer alguém de uma ideia me anima."),
    ("empreendedora", "Assumir riscos calculados não me assusta."),
    ("empreendedora", "Penso em ter o meu próprio negócio."),
    ("organizadora", "Gosto de planejar com antecedência."),
    ("organizadora", "Organizar informações e números me agrada."),
    ("organizadora", "Prefiro tarefas com passos claros."),
    ("organizadora", "Sou atento(a) a detalhes."),
]

VALORES_TRABALHO = [
    "Estabilidade", "Autonomia", "Criatividade", "Ajudar pessoas", "Reconhecimento",
    "Renda alta", "Tempo para a família", "Aprender sempre", "Trabalhar de casa", "Propósito",
]

# ---------------------------------------------------------------------------
# Mentoria de vida
# ---------------------------------------------------------------------------

AREAS_RODA = [
    ("saude", "Saúde"), ("relacionamentos", "Relacionamentos"), ("familia", "Família"),
    ("trabalho", "Trabalho"), ("financas", "Finanças"), ("lazer", "Lazer"),
    ("crescimento", "Crescimento pessoal"), ("espiritualidade", "Espiritualidade e sentido"),
]

PERGUNTAS_REVISAO_SEMANAL = [
    "O que deu certo nesta semana?",
    "O que ficou pelo caminho?",
    "Qual é o primeiro passo da próxima semana?",
]
