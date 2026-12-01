# escutanexo.com

Site da **Rede Nexo — Psicologia, Psicanálise e Tecnologia** (Guilherme Esteves Sacramento, psicólogo e psicanalista, CRP 04/40972, e Gisele Miranda Esteves, psicanalista).

## O que tem
- Páginas públicas: início, `/guilhermesteves`, `/giselesteves`, programas, biblioteca, privacidade e termos.
- Conta própria por e-mail (cadastro, entrar, esqueci a senha, link de acesso por e-mail).
- Agenda: horário fixo semanal ou quinzenal, sessões de 50 min + 10 min de intervalo, seg–sex 9h–19h e sáb 9h–17h.
- Lembretes no WhatsApp 24h e 30min antes (WAHA), evento no Google Agenda com link do Meet.
- Área do paciente com abas: Diário MeEscuto, Check-in de emoções, Hábitos e desafios, Habilidades emocionais (com modo de linguagem direta), Área do casal, Orientação profissional, Mentoria de vida e Biblioteca.
- Administração (Guilherme e Gisele): agenda, pacientes (cada um vê só os seus), pagamentos (só controle), newsletter, biblioteca, importação Theravus/Doctoralia, horários e registro de lembretes.

## Regras de privacidade
- Prontuário não fica no site.
- O que o paciente escreve é privado; só aparece para o profissional se ele marcar "compartilhar".
- Marcadores do Google/Meta só carregam com consentimento e nunca nas áreas logadas.
- Dados de pacientes nunca entram neste repositório: a importação é feita pela tela de administração.

## Rodar localmente
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
python -m pytest -q          # 57 testes
```
Dados de demonstração (inventados): `DATABASE_URL=sqlite:///demo.db python -m scripts.demo`.

## Produção
`docker-compose.yml` (app + PostgreSQL + cópia diária do banco), atrás do Traefik da VPS.
Variáveis em `.env.example`; os valores ficam só no servidor.
Na primeira subida, os links de primeiro acesso das duas contas de administração aparecem no log do projeto.
