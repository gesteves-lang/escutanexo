# Próxima programação do escutanexo.com

Lista pedida pelo Guilherme (04/12 e 08/12/2026).

**Situação em 09/12/2026 (noite):** itens 1 a 7, 9 e 10 estão no ar. Fica para depois só o item 8 (nota fiscal
automática, a partir de 05/01/2027, já com lembrete marcado). Também no ar desde 09/12: textos e fotos do site
editáveis no admin (páginas, temas, guias e programas).

## 1. Agenda
- Analisar a agenda a fundo e buscar soluções melhores.
- **Bloqueio de horário:** o profissional fecha um horário e nenhum paciente consegue marcar nele.

## 2. Nome: "Rede Nexo" vira "Grupo Nexo" em tudo
Título das sessões no Google Agenda/Meet, textos do site, rodapé, lembretes de WhatsApp e e-mail, títulos para o Google, nome do aplicativo, marcação para o Google (schema).

## 3. Meet do Guilherme: entrar sem aprovação
- Pedido: o paciente do Guilherme entra direto, sem precisar de aprovação (sala **aberta**, como as da Gisele).
- Problemas relatados: ele entrou na sala e o paciente não entrou; paciente entrou em **outro link**.
- O que fazer:
  - Na ponte (Apps Script), trocar `ACESSO` para `OPEN` também para `guilhermesteves` e rodar `ajustarSalas()`; no painel do Workspace, voltar o tipo de acesso padrão para "Aberto".
  - **Um link só por sessão, em todo lugar.** Hoje, enquanto a sessão não tem evento no Google (a ponte cria só as próximas 14 dias, 40 por vez), o site mostra a sala fixa do profissional; depois passa a mostrar o link do evento. Isso pode fazer paciente e profissional caírem em salas diferentes. Corrigir: a página "Minhas sessões" e os lembretes só mostram link quando o evento já existe (ou a sala fixa vira a única sala daquele paciente), e o evento do Google sempre usa o mesmo link que o paciente recebeu.
  - Conferir sessões remarcadas/canceladas: o link antigo não pode continuar valendo.

## 4. Programas
- **Remover o programa "Check-in das emoções"** (sair do menu, da página pública, do sitemap e da lista de programas; os dados já guardados continuam guardados).

### Diário MeEscuto
- Em vez de "Como você se sentiu?" → **"Como você está se sentindo?"**
- Emoções continuam como estão (Alegria, Calma, Tristeza etc.).
- **Intensidade de 0 a 10.**
- Em vez de "O que aconteceu? O que você pensou?" → **"O que aconteceu? O que você pensou? O que sentiu no corpo?"**
- Em vez de "Compartilhar registro com meu/minha profissional" → **"Compartilhar registro com meu terapeuta."** (também o botão "Compartilhar com meu/minha profissional" na tela do registro)
- Atualizar o texto do agente "Meu Atendimento" (modo teste do diário) para a nova pergunta.

### Hábitos e desafios
- Botão "Tirar" → **"Excluir"**.
- Quem já está no meio de um desafio antigo não perde o que escreveu (os antigos ficam escondidos, não apagados).

#### Desafio: 7 dias de caminhada consciente (substitui "7 dias de pausas")
Descrição: Pode ajudar a reduzir a ansiedade e estar mais conectado com o momento presente.
1. **Observe o ambiente.** Preste atenção às árvores, às cores, às formas e aos pequenos detalhes que normalmente passam despercebidos.
2. **Perceba sua respiração.** Observe o ritmo natural da sua respiração enquanto caminha, sem tentar controlá-la.
3. **Escute os sons.** Direcione sua atenção aos sons da natureza e do ambiente à sua volta.
4. **Sinta seu corpo.** Perceba o contato dos pés com o chão, o movimento dos braços e as sensações do seu corpo.
5. **Observe seus pensamentos.** Perceba os pensamentos que surgem, sem a necessidade de respondê-los ou resolvê-los.
6. **Desacelere.** Diminua o ritmo dos seus passos. Experimente caminhar sem pressa e sem se preocupar com o destino.
7. **Experimente o presente.** Integre todas as práticas anteriores. Observe, escute, respire e perceba o que está acontecendo aqui e agora.

Orientação: Reserve de 10 a 20 minutos por dia para essa prática. Não se preocupe em executá-la perfeitamente. O exercício consiste em perceber quando sua atenção se dispersa e direcioná-la novamente ao presente.

#### Desafio: 14 dias de limites (substitui o conteúdo atual)
Descrição: Exercícios práticos para perceber onde você se sobrecarrega, reconhecer suas necessidades e treinar o "não".
1. Liste tudo o que você fez hoje para outras pessoas.
2. Identifique quais dessas coisas você fez por vontade e quais fez por obrigação.
3. Observe em quais situações você diz "sim" querendo dizer "não".
4. Identifique o que você teme que aconteça quando diz "não".
5. Liste as responsabilidades que você assumiu, mas que não são suas.
6. Antes de aceitar um pedido, diga: "Vou pensar e depois te respondo".
7. Reserve um tempo do seu dia exclusivamente para você.
8. Diga "não" a um pequeno pedido que você não deseja atender.
9. Experimente dizer "não" sem apresentar justificativas excessivas.
10. Comunique uma necessidade sua de forma clara e respeitosa.
11. Peça ajuda em algo que você costuma fazer sozinho.
12. Identifique uma situação em que você ultrapassa seus limites para não desagradar alguém.
13. Observe como você se sente ao priorizar suas próprias necessidades, sem tentar compensar o outro.
14. Escreva três limites que você deseja estabelecer e respeitar daqui em diante.

#### Desafio: 21 dias de escrita terapêutica (substitui "21 dias de escrita")
Descrição: Pode ajudar a organizar os pensamentos, compreender suas emoções e reconhecer padrões de comportamento.
1. O que ocupou sua cabeça hoje?
2. Qual emoção esteve mais presente no seu dia?
3. O que tem consumido a sua energia ultimamente?
4. O que você gostaria de dizer, mas tem guardado para si?
5. O que você tem tentado controlar que não depende de você?
6. Em quais situações você sente dificuldade de dizer não?
7. O que tem exigido demais de você?
8. Qual situação costuma despertar sua ansiedade?
9. O que você tem evitado enfrentar?
10. O que você costuma fazer quando se sente frustrado?
11. Quais pensamentos têm se repetido na sua rotina?
12. O que você teme que aconteça se mudar?
13. Qual comportamento você repete mesmo sabendo que lhe faz mal?
14. O que você espera dos outros que poderia oferecer a si mesmo?
15. Em quais situações você deixa de respeitar seus próprios limites?
16. O que você tem feito apenas para corresponder às expectativas dos outros?
17. O que você precisa aprender a aceitar?
18. O que significa ter uma vida mais leve para você?
19. O que você gostaria de fazer diferente, mas continua adiando?
20. Qual pequena mudança depende exclusivamente de você?
21. O que você descobriu sobre si ao longo desses dias?

## 5. Administração: duas áreas, Guilherme e Gisele
- Os dois como administradores, com acesso a **Ajustes (configurações)** e **Biblioteca**.
- Situação hoje: a conta de administradora da Gisele já existe (desde 29/12/2026 o login é contatogiselemiranda@gmail.com; o giselesteves@escutanexo.com só repassava os e-mails e o link de senha não chegava) e enxerga as mesmas abas. Falta ela **conseguir entrar**: mandar um link de acesso para ela criar a senha e testar junto.
- Conferir que cada um vê os próprios pacientes e que Biblioteca e Ajustes são compartilhados.

## 6. Nova identidade visual
- Cores:
  - `#12273C` azul-marinho (cor principal: topo, títulos, botões escuros)
  - `#8FAFC9` azul-acinzentado claro (destaques, botões, ícones)
  - `#C5CDD4` cinza-azulado (fundos suaves, linhas, cartões)
- Novo logo "N" enviado em 08/12: `static/img/logo-n-novo.jpg` (263×265 px). Para o ícone do aplicativo e do navegador precisamos de uma versão maior (512 px ou mais, ou o arquivo original em vetor/PNG com fundo transparente).
- Trocar: cores do CSS, logo do topo e do rodapé, ícones do aplicativo (celular), imagem de compartilhamento, cor do tema do navegador, e-mails.
- Conferir contraste (texto claro sobre `#8FAFC9` pode ficar fraco: usar texto `#12273C` nos botões claros).

## 7. Fotos novas (enviadas em 08/12) — em `docs/fotos-novas/`
| Foto | Onde entra | Troca o quê |
|---|---|---|
| `inicio-do-site.jpg` (Guilherme e Gisele à mesa, notebook) | Topo da página inicial | os dois recortes `guilherme-recorte.webp` e `gisele-recorte.webp` |
| `apresentacao-guilherme.jpg` (Guilherme sentado na poltrona) | Página do Guilherme e o cartão dele na página inicial | `guilherme-retrato.webp`, `guilherme-retrato-300.webp`, `guilherme-retrato.jpg` (imagem de compartilhamento) |
| `apresentacao-gisele.jpg` (Gisele no sofá com notebook) | Página da Gisele e o cartão dela na página inicial | `gisele-retrato.webp`, `gisele-retrato-300.webp`, `gisele-retrato.jpg` |
| `terapia-de-casal.jpg` (os dois abraçados) | Faixa de casais da página inicial e topo da página "Terapia de casal" | `casal-poltronas.webp` / `casal-poltronas-800.webp` |

Observações para a hora de programar:
- Os nomes dos arquivos que vieram trocados (a "minha apresentação" era a da Gisele) já foram corrigidos aqui.
- Fotos originais grandes (2576 px de altura): gerar versões leves (.webp) em vários tamanhos e recortar o enquadramento de cada lugar (cartão da página inicial = rosto e tronco; na foto da Gisele, recortar acima dos pés).
- O topo da página inicial hoje é escuro com recortes; a foto nova tem fundo claro com a faixa laranja: ajustar o topo junto com as cores novas.
- `casal-poltronas.jpg` também é a imagem padrão de compartilhamento do site e dos textos da Biblioteca: decidir se troca também.

## 8. Nota fiscal automática
Adiada: o Guilherme vai mudar para o Simples Nacional e quer organizar a emissão automática a partir de **05/01/2027**.

## 9. Movimento de transição no site (pedido em 08/12)
- Trazer movimento suave: seções que aparecem devagar ao rolar a página, fotos que surgem com um leve deslizar, botões e cartões que reagem ao passar o mouse, troca de página mais suave.
- Cuidados: movimento curto e calmo (combina com terapia); nada piscando ou pulando; sem deixar o site mais lento; desligar sozinho para quem pede "reduzir movimento" no celular (acessibilidade); o conteúdo continua visível mesmo se a animação não rodar (o Google precisa ler tudo).
- Combinar com o Guilherme o "tanto" de movimento antes de programar: mostrar 2 ou 3 exemplos.

## 10. Agenda: problemas ao reagendar (pedido em 09/12, à noite)
Relato do Guilherme: quando ele reagenda uma sessão, **o link fica diferente** e, às vezes, **o paciente aparece duas vezes na agenda: na data antiga e na nova**. Quer aprimorar a agenda.

**Feito em 09/12:** remarcar agora muda a mesma sessão (continua ligada ao horário fixo e guarda a data original,
então o fixo não recria a do dia antigo, e o horário antigo fica livre); a ponte do Google muda o horário do mesmo
evento (mesmo convite, mesmo link do Meet; versão 2 do script); aviso ao paciente no WhatsApp (ou e-mail); "remarcada
de dd/mm" na agenda; não remarca em horário ocupado ou bloqueado sem confirmar; remarcar também pela página do
paciente; a agenda mostra as sessões que ficaram em dobro antes da correção, com botão para cancelar a que sobrou.

O que eu tinha encontrado olhando o código:
- **Sessão voltando na data antiga:** ao remarcar (`admin.py`, ação `remarcar`), a sessão é desligada do horário fixo (`horario_fixo_id = None`). Depois, a rotina que cria as sessões do horário fixo (`gerar_sessoes`, em `agenda.py`) não acha mais nenhuma sessão daquele horário fixo na data antiga e **cria de novo** a sessão no dia original. Resultado: duas sessões. Corrigir guardando a data original (ex.: um campo "remarcada de") ou mantendo o vínculo com o horário fixo, para a rotina saber que aquele dia já foi tratado.
- **Link diferente:** ao remarcar, o evento antigo do Google é cancelado e um novo é criado; conferir se o novo evento usa o mesmo link que o paciente já recebeu (`link_meet`) ou se nasce com outro Meet. Regra: um link só por sessão, e o paciente sempre recebe o link certo depois de remarcar.
- Aproveitar para: avisar o paciente da nova data (WhatsApp e e-mail), mostrar na agenda "remarcada de dd/mm", não deixar remarcar para horário bloqueado ou ocupado, e limpar as sessões duplicadas que já existem hoje.
