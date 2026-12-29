import re

from app.models import EntradaDiario, Pagamento, Profissional, Sessao, Usuario
from tests.conftest import cadastrar, csrf_de, entrar, sair


def _paciente_de(db, slug, nome="Paciente X", email=None):
    prof = db.query(Profissional).filter_by(slug=slug).one()
    p = Usuario(nome=nome, papel="paciente", email=email, profissional_id=prof.id, whatsapp="5531977776666")
    db.add(p)
    db.commit()
    return p


def test_cada_profissional_ve_so_os_proprios_pacientes(client, db):
    do_gui = _paciente_de(db, "guilhermesteves", "Paciente do Guilherme")
    da_gi = _paciente_de(db, "giselesteves", "Paciente da Gisele")
    entrar(client, "contatogiselemiranda@gmail.com", "SenhaGi123")
    lista = client.get("/admin/pacientes?situacao=todos").text
    assert "Paciente da Gisele" in lista and "Paciente do Guilherme" not in lista
    assert client.get(f"/admin/pacientes/{do_gui.id}").status_code == 404
    assert client.get(f"/admin/pacientes/{da_gi.id}").status_code == 200


def test_admin_cria_paciente_marca_fixo_e_pagamento(client, db):
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin/pacientes/novo")
    r = client.post("/admin/pacientes/novo", data={"csrf": token, "nome": "Novo Paciente", "email": "novo@exemplo.com",
                                                   "whatsapp": "31 98888-1111", "cpf": "52998224725"}, follow_redirects=False)
    assert r.status_code == 303
    pid = int(re.search(r"/admin/pacientes/(\d+)", r.headers["location"]).group(1))
    url = f"/admin/pacientes/{pid}"
    from datetime import date, timedelta
    proxima_terca = date.today() + timedelta(days=(1 - date.today().weekday()) % 7 or 7)
    r = client.post(url, data={"csrf": token, "acao": "fixo", "data_inicio": proxima_terca.isoformat(), "hora": "10:00",
                               "frequencia": "7"}, follow_redirects=False)
    assert r.status_code == 303
    assert db.query(Sessao).filter_by(paciente_id=pid).count() >= 15
    r = client.post(url, data={"csrf": token, "acao": "pagamento", "data": date.today().isoformat(), "valor": "200,00",
                               "forma": "pix"}, follow_redirects=False)
    assert r.status_code == 303
    assert float(db.query(Pagamento).filter_by(paciente_id=pid).one().valor) == 200.0
    r = client.post(url, data={"csrf": token, "acao": "link"}, follow_redirects=False)
    assert "link=" in r.headers["location"]
    pagina = client.get(r.headers["location"]).text
    assert "Link de primeiro acesso" in pagina


def test_fixo_em_conflito_exige_confirmacao(client, db):
    p1 = _paciente_de(db, "guilhermesteves", "P1")
    p2 = _paciente_de(db, "guilhermesteves", "P2")
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin")
    from datetime import date, timedelta
    dia = date.today() + timedelta(days=(2 - date.today().weekday()) % 7 or 7)
    dados = {"csrf": token, "acao": "fixo", "data_inicio": dia.isoformat(), "hora": "15:00", "frequencia": "7"}
    assert client.post(f"/admin/pacientes/{p1.id}", data=dados, follow_redirects=False).status_code == 303
    assert client.post(f"/admin/pacientes/{p2.id}", data=dados, follow_redirects=False).status_code == 400
    assert client.post(f"/admin/pacientes/{p2.id}", data={**dados, "forcar": "1"}, follow_redirects=False).status_code == 303


def test_status_da_sessao_e_agenda(client, db):
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    p = _paciente_de(db, "guilhermesteves", "P Agenda")
    token = csrf_de(client, "/admin")
    from datetime import date, timedelta
    dia = date.today() + timedelta(days=1)
    client.post(f"/admin/pacientes/{p.id}", data={"csrf": token, "acao": "avulsa", "quando": f"{dia.isoformat()}T11:00"})
    s = db.query(Sessao).filter_by(paciente_id=p.id).one()
    assert client.get(f"/admin/agenda?inicio={dia.isoformat()}").status_code == 200
    client.post(f"/admin/sessoes/{s.id}", data={"csrf": token, "acao": "realizada"})
    db.expire_all()
    assert db.get(Sessao, s.id).status == "realizada"


def test_admin_ve_compartilhado_mas_nao_privado(client, db):
    cadastrar(client)
    token = csrf_de(client, "/app/meescuto")
    client.post("/app/meescuto", data={"csrf": token, "conteudo": "Texto PRIVADO do diário", "emocao": "calma"})
    client.post("/app/meescuto", data={"csrf": token, "conteudo": "Texto COMPARTILHADO", "emocao": "tristeza",
                                       "compartilhar": "1"})
    u = db.query(Usuario).filter_by(email="ana@exemplo.com").one()
    sair(client)
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    pagina = client.get(f"/admin/pacientes/{u.id}").text
    assert "Texto COMPARTILHADO" in pagina and "Texto PRIVADO" not in pagina


def test_alerta_de_risco_aparece_para_o_profissional_sem_o_texto(client, db):
    cadastrar(client)
    token = csrf_de(client, "/app/meescuto")
    r = client.post("/app/meescuto", data={"csrf": token, "conteudo": "Hoje pensei em me matar, segredo meu"})
    assert "188" in r.text
    sair(client)
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    inicio = client.get("/admin").text
    assert "Alertas de risco" in inicio and "segredo meu" not in inicio


def test_biblioteca_admin_cria_texto(client, db):
    entrar(client, "contatogiselemiranda@gmail.com", "SenhaGi123")
    token = csrf_de(client, "/admin/biblioteca/novo")
    r = client.post("/admin/biblioteca/novo", data={"csrf": token, "titulo": "Sobre o cansaço", "resumo": "Resumo",
                                                    "corpo": "Parágrafo um.\n\nParágrafo dois.", "tema": "Autoestima",
                                                    "publicado": "1", "publico": "1"}, follow_redirects=False)
    assert r.status_code == 303
    sair(client)
    pagina = client.get("/biblioteca/sobre-o-cansaco")
    assert pagina.status_code == 200 and "Parágrafo dois." in pagina.text


def test_todo_texto_novo_e_publico(client, db):
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin/biblioteca/novo")
    client.post("/admin/biblioteca/novo", data={"csrf": token, "titulo": "Aberto", "corpo": "Para todos.",
                                                "tema": "geral", "publicado": "1"})
    sair(client)
    assert client.get("/biblioteca/aberto").status_code == 200


def test_newsletter_exporta_csv(client):
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    r = client.get("/admin/newsletter?formato=csv")
    assert r.status_code == 200 and r.text.startswith("email,nome")


def test_admin_altera_horarios(client, db):
    entrar(client, "contatogiselemiranda@gmail.com", "SenhaGi123")
    token = csrf_de(client, "/admin/horarios")
    r = client.post("/admin/horarios", data={"csrf": token, "ativo0": "1", "inicio0": "13:00", "fim0": "18:00"},
                    follow_redirects=False)
    assert r.status_code == 303
    prof = db.query(Profissional).filter_by(slug="giselesteves").one()
    db.refresh(prof)
    assert len(prof.disponibilidades) == 1 and prof.disponibilidades[0].inicio.hour == 13


def test_casal_duas_contas_mesma_sessao(client, db, monkeypatch):
    import app.notificacoes as notif
    from datetime import datetime, timedelta, timezone
    a = _paciente_de(db, "guilhermesteves", "Parceira Um", "um@exemplo.com")
    b = _paciente_de(db, "guilhermesteves", "Parceiro Dois", "dois@exemplo.com")
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, f"/admin/pacientes/{a.id}")
    assert client.post(f"/admin/pacientes/{a.id}", data={"csrf": token, "acao": "casal", "parceiro_id": b.id},
                       follow_redirects=False).status_code == 303
    db.expire_all()
    assert db.get(Usuario, a.id).casal_com_id == b.id and db.get(Usuario, b.id).casal_com_id == a.id
    inicio = datetime.now(timezone.utc) + timedelta(minutes=20)
    db.add(Sessao(paciente_id=a.id, profissional_id=a.profissional_id, inicio=inicio, fim=inicio + timedelta(minutes=50)))
    db.commit()
    enviados = []
    monkeypatch.setattr(notif, "enviar_whatsapp", lambda n, t, *_: (enviados.append(t) or (True, "ok")))
    notif.enviar_lembretes(db)
    assert len(enviados) == 2 and enviados[0].startswith("Parceira") and enviados[1].startswith("Parceiro")
    # desfazer
    client.post(f"/admin/pacientes/{a.id}", data={"csrf": token, "acao": "casal", "parceiro_id": "0"})
    db.expire_all()
    assert db.get(Usuario, a.id).casal_com_id is None and db.get(Usuario, b.id).casal_com_id is None


def test_nao_vincula_casal_com_paciente_de_outra_profissional(client, db):
    a = _paciente_de(db, "guilhermesteves", "Do Gui")
    b = _paciente_de(db, "giselesteves", "Da Gi")
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, f"/admin/pacientes/{a.id}")
    r = client.post(f"/admin/pacientes/{a.id}", data={"csrf": token, "acao": "casal", "parceiro_id": b.id})
    assert r.status_code == 404


def test_migracao_acrescenta_coluna_nova(tmp_path):
    from sqlalchemy import create_engine, inspect, text
    import app.database as banco
    eng = create_engine(f"sqlite:///{tmp_path}/velho.db")
    with eng.begin() as con:
        con.execute(text("CREATE TABLE usuarios (id INTEGER PRIMARY KEY, nome VARCHAR(160))"))
    antigo = banco.engine
    banco.engine = eng
    try:
        banco._acrescentar_colunas_novas()
    finally:
        banco.engine = antigo
    colunas = {c["name"] for c in inspect(eng).get_columns("usuarios")}
    assert {"casal_com_id", "situacao", "aceita_whatsapp"} <= colunas


def test_ajustes_chave_e_link(client, db):
    from app import ajustes, config
    from app.ia import ia_disponivel
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin/ajustes")
    assert client.post("/admin/ajustes", data={"csrf": token, "acao": "chave", "anthropic_chave": "errada"}).status_code == 400
    client.post("/admin/ajustes", data={"csrf": token, "acao": "chave", "anthropic_chave": "sk-ant-teste-1234"})
    ajustes.limpar_cache()
    assert ia_disponivel()
    pagina = client.get("/admin/ajustes").text
    assert "…1234" in pagina and "sk-ant-teste" not in pagina
    client.post("/admin/ajustes", data={"csrf": token, "acao": "avaliacao", "link_avaliacao": "https://g.page/r/gui/review"})
    ajustes.limpar_cache()
    assert config.link_avaliacao("guilhermesteves") == "https://g.page/r/gui/review"
    assert config.link_avaliacao("giselesteves") == config.LINKS_AVALIACAO_PADRAO["giselesteves"]
    client.post("/admin/ajustes", data={"csrf": token, "acao": "chave", "anthropic_chave": ""})
    ajustes.limpar_cache()
    assert not ia_disponivel()


def test_biblioteca_com_video_do_youtube(client, db):
    from app.routers.admin import codigo_youtube
    for link in ("https://youtu.be/dQw4w9WgXcQ", "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10",
                 "https://youtube.com/shorts/dQw4w9WgXcQ?si=x", "dQw4w9WgXcQ"):
        assert codigo_youtube(link) == "dQw4w9WgXcQ"
    assert codigo_youtube("https://vimeo.com/123") == ""
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin/biblioteca/novo")
    r = client.post("/admin/biblioteca/novo", data={"csrf": token, "titulo": "Vídeo sobre ciúme", "corpo": "",
                                                    "video": "https://youtu.be/dQw4w9WgXcQ", "tema": "relacionamentos",
                                                    "publicado": "1"}, follow_redirects=False)
    assert r.status_code == 303
    pagina = client.get("/biblioteca/video-sobre-ciume").text
    assert 'data-video="dQw4w9WgXcQ"' in pagina and "youtube-nocookie.com/embed/" in pagina
    assert "vídeo" in client.get("/biblioteca").text
    r = client.post("/admin/biblioteca/novo", data={"csrf": token, "titulo": "Errado", "video": "https://vimeo.com/1",
                                                    "tema": "geral", "publicado": "1"})
    assert r.status_code == 400


def test_ponte_google_agenda_e_emails(client, db):
    import json as _json
    from datetime import datetime, timedelta, timezone
    from app import ajustes, ponte_google
    from app.models import EmailFila
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin/google")
    assert "CHAVE" not in client.get("/admin/google").text  # o código não leva segredo
    chave = "c" * 64
    codigo = client.post("/api/ponte/parear", json={"chave": chave}).json()["codigo"]
    assert codigo in client.get("/admin/google").text
    assert client.get("/api/ponte/pendentes", headers={"X-Ponte": chave}).status_code == 403  # ainda não aprovado
    client.post("/admin/google", data={"csrf": token, "acao": "aprovar"})
    assert client.get("/api/ponte/pendentes", headers={"X-Ponte": "errada"}).status_code == 403
    p = _paciente_de(db, "giselesteves", "Paciente Agenda", "agenda@exemplo.com")
    inicio = datetime.now(timezone.utc) + timedelta(days=2)
    s = Sessao(paciente_id=p.id, profissional_id=p.profissional_id, inicio=inicio, fim=inicio + timedelta(minutes=50))
    longe = Sessao(paciente_id=p.id, profissional_id=p.profissional_id, inicio=inicio + timedelta(days=30),
                   fim=inicio + timedelta(days=30, minutes=50))
    db.add_all([s, longe])
    db.commit()
    r = client.get("/api/ponte/pendentes", headers={"X-Ponte": chave}).json()
    assert [c["id"] for c in r["criar"]] == [s.id]
    assert r["criar"][0]["prof"] == "giselesteves" and r["criar"][0]["convidados"] == ["agenda@exemplo.com", "contatogiselemiranda@gmail.com"]
    assert "Paciente Agenda" not in r["criar"][0]["titulo"]  # só o primeiro nome
    assert r["criar"][0]["meet"] == ""  # ainda sem link: a ponte cria a sala
    # um link só por sessão: o link entregue ao paciente fica gravado e vai para a ponte
    from app.notificacoes import link_da_sessao
    dado = link_da_sessao(s)
    db.commit()
    assert dado.startswith("https://meet.google.com/")
    assert client.get("/api/ponte/pendentes", headers={"X-Ponte": chave}).json()["criar"][0]["meet"] == dado
    s.link_meet = ""
    db.commit()
    assert ponte_google.ativa()
    client.post("/api/ponte/confirmar", headers={"X-Ponte": chave},
                content=_json.dumps({"criados": [{"id": s.id, "evento": "ev1", "meet": "https://meet.google.com/aaa-bbbb-ccc"}]}))
    db.refresh(s)
    assert s.google_evento_id == "ev1" and s.link_meet.startswith("https://meet.google.com/")
    # link renovado (sala aberta) substitui o antigo, e a sala fixa da Gisele também
    client.post("/api/ponte/confirmar", headers={"X-Ponte": chave}, content=_json.dumps(
        {"renovados": [{"evento": "ev1", "meet": "https://meet.google.com/nov-oooo-aaa"}],
         "sala_gisele": "https://meet.google.com/fix-aaaa-bbb"}))
    db.refresh(s)
    assert s.link_meet == "https://meet.google.com/nov-oooo-aaa"
    from app import config as _cfg
    assert _cfg.sala_meet("giselesteves") == "https://meet.google.com/fix-aaaa-bbb"
    # desmarcar -> vai para a lista de cancelar
    client.post(f"/admin/sessoes/{s.id}", data={"csrf": token, "acao": "desmarcar"})
    entrar(client, "contatogiselemiranda@gmail.com", "SenhaGi123")
    token2 = csrf_de(client, "/admin")
    client.post(f"/admin/sessoes/{s.id}", data={"csrf": token2, "acao": "desmarcar"})
    r = client.get("/api/ponte/pendentes", headers={"X-Ponte": chave}).json()
    assert r["cancelar"] == [{"id": s.id, "prof": "giselesteves", "evento": "ev1"}]
    client.post("/api/ponte/confirmar", headers={"X-Ponte": chave}, content=_json.dumps({"cancelados": [s.id]}))
    assert client.get("/api/ponte/pendentes", headers={"X-Ponte": chave}).json()["cancelar"] == []
    # e-mail sai pela ponte quando não há senha de e-mail
    from app.notificacoes import enviar_email
    assert enviar_email("x@exemplo.com", "Assunto", "Texto")[0]
    r = client.get("/api/ponte/pendentes", headers={"X-Ponte": chave}).json()
    assert r["emails"][0]["para"] == "x@exemplo.com"
    client.post("/api/ponte/confirmar", headers={"X-Ponte": chave}, content=_json.dumps({"emails": [r["emails"][0]["id"]]}))
    assert db.query(EmailFila).filter(EmailFila.enviado_em.is_(None)).count() == 0


def test_login_antigo_da_gisele_vira_o_gmail_dela(client, db):
    from app.models import Usuario
    from app.seed import _trocar_login_gisele
    from tests.conftest import entrar
    gi = db.query(Usuario).filter_by(email="contatogiselemiranda@gmail.com").one()
    gi.email = "giselesteves@escutanexo.com"
    db.commit()
    _trocar_login_gisele(db)
    db.expire_all()
    assert db.get(Usuario, gi.id).email == "contatogiselemiranda@gmail.com"
    assert entrar(client, "contatogiselemiranda@gmail.com", "SenhaGi123").status_code == 303
