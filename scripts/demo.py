"""Preenche um banco de DEMONSTRAÇÃO com pessoas e dados 100% inventados.

Uso: DATABASE_URL=sqlite:///demo.db SENHA_INICIAL_GUILHERMESTEVES=... python -m scripts.demo
Serve para gerar as imagens de como cada área fica. Nunca rode em produção.
"""
from __future__ import annotations

import json
import random
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select

from app import config
from app.agenda import horarios_livres, reservar_horario_fixo, utc
from app.database import SessionLocal, init_db
from app.models import (CheckIn, DesafioProgresso, EntradaDiario, Habito, HabitoRegistro, Newsletter, Pagamento,
                        Profissional, RespostaPrograma, Sessao, Usuario)
from app.security import hash_senha
from app.seed import semear

random.seed(7)
FICTICIOS_GUI = ["Ana Exemplo", "Bruno Modelo", "Carla Teste", "Diego Ficticio", "Elisa Amostra", "Fábio Demo",
                 "Helena Simulada", "Igor Exemplar"]
FICTICIOS_GI = ["Júlia Exemplo", "Laura Modelo", "Marina Teste", "Natália Demo"]


def main() -> None:
    assert "postgres" not in config.DATABASE_URL, "Demo só em banco de teste."
    init_db()
    db = SessionLocal()
    semear(db)
    profs = {p.slug: p for p in db.scalars(select(Profissional))}
    agora = datetime.now(timezone.utc)
    pacientes = []
    for slug, nomes in (("guilhermesteves", FICTICIOS_GUI), ("giselesteves", FICTICIOS_GI)):
        prof = profs[slug]
        for i, nome in enumerate(nomes):
            email = nome.split()[0].lower().replace("ú", "u").replace("á", "a") + "@exemplo.com"
            u = Usuario(nome=nome, email=email, senha_hash=hash_senha("demo12345"), papel="paciente",
                        profissional_id=prof.id, whatsapp=f"55319{80000000 + i:08d}", cpf="52998224725",
                        situacao="ativo" if i < len(nomes) - 1 else "contato_antigo", origem="demo")
            db.add(u)
            db.flush()
            pacientes.append(u)
            if u.situacao != "ativo":
                continue
            dias = horarios_livres(db, prof, dias=14)
            dia = dias[(i * 2) % len(dias)]
            h = dia.horarios[(i * 3) % len(dia.horarios)]
            reservar_horario_fixo(db, u, prof, h, 7 if i % 3 else 14)
            for k in range(1, 8):  # sessões passadas
                inicio = utc(h) - timedelta(days=7 * k)
                if inicio > agora:
                    continue
                s = Sessao(paciente_id=u.id, profissional_id=prof.id, inicio=inicio, fim=inicio + timedelta(minutes=50),
                           status="realizada" if k != 3 or i % 4 else "falta", origem="demo")
                db.add(s)
            for k in range(3):
                db.add(Pagamento(paciente_id=u.id, profissional_id=prof.id, data=date.today() - timedelta(days=7 * k),
                                 valor=200 if slug == "guilhermesteves" else 180, forma=random.choice(["pix", "transferência"]),
                                 referencia="Sessão", nota_fiscal_emitida=k > 0))
    db.commit()

    ana = pacientes[0]
    textos = [
        ("ansiedade", 4, "A reunião de segunda me deixou inquieta. Fiquei repassando o que eu disse o dia inteiro.", True),
        ("calma", 2, "Caminhei depois do almoço e o dia ficou mais leve.", False),
        ("tristeza", 3, "Lembrei da casa da minha avó quando passei pela rua de sempre.", False),
        ("raiva", 4, "Discuti com meu irmão por causa da viagem. De novo a mesma conversa.", True),
    ]
    for d, (emo, inten, txt, comp) in enumerate(textos):
        db.add(EntradaDiario(usuario_id=ana.id, emocao=emo, intensidade=inten, conteudo=txt, compartilhar=comp,
                             reflexao_ia="Você escreveu \"de novo a mesma conversa\". O que costuma acontecer logo antes de ela começar?" if d == 3 else "",
                             criado_em=agora - timedelta(days=d * 2, hours=3)))
    emocoes = ["alegria", "calma", "ansiedade", "cansaco", "calma", "alegria", "tristeza", "calma", "gratidao",
               "ansiedade", "calma", "alegria", "cansaco", "calma"]
    for d, emo in enumerate(emocoes):
        db.add(CheckIn(usuario_id=ana.id, emocao=emo, intensidade=random.randint(2, 5), energia=random.randint(2, 5),
                       sono=random.randint(2, 5), criado_em=agora - timedelta(days=d, hours=2)))
    for nome in ("Caminhar 20 minutos", "Desligar o celular às 22h", "Beber água ao acordar"):
        h = Habito(usuario_id=ana.id, nome=nome)
        db.add(h)
        db.flush()
        for d in range(7):
            if random.random() < 0.65:
                db.add(HabitoRegistro(habito_id=h.id, dia=date.today() - timedelta(days=d)))
    for d in (1, 2, 3):
        db.add(DesafioProgresso(usuario_id=ana.id, desafio="pausas-7", dia=d))
    db.add(RespostaPrograma(usuario_id=ana.id, programa="mentoria", item="roda", compartilhar=False,
                            dados=json.dumps({"saude": 6, "trabalho": 7, "financas": 5, "relacionamentos": 8, "familia": 7,
                                              "lazer": 4, "crescimento": 6, "espiritualidade": 5})))
    db.add(RespostaPrograma(usuario_id=ana.id, programa="mentoria", item="metas", compartilhar=False,
                            dados=json.dumps({"metas": [{"meta": "Dormir antes da meia-noite", "passo": "Celular fora do quarto"},
                                                        {"meta": "Voltar a ler", "passo": "10 páginas no almoço"}]})))
    from app.conteudo import AREAS_INTERESSE
    pontos = {a: random.randint(3, 16) for a in AREAS_INTERESSE}
    db.add(RespostaPrograma(usuario_id=ana.id, programa="carreira", item="questionario", compartilhar=True,
                            dados=json.dumps({"pontos": pontos, "valores": []})))
    for e in ("leitora1@exemplo.com", "leitor2@exemplo.com", "leitora3@exemplo.com"):
        db.add(Newsletter(email=e, origem="rodape"))
    db.commit()
    print("Demo pronta. Paciente de exemplo: ana@exemplo.com / demo12345")


if __name__ == "__main__":
    main()
