"""Remarcar sessão: continua uma só (sem voltar no dia antigo) e com o mesmo link do Meet."""
from datetime import date, datetime, time, timedelta, timezone

from app import ajustes
from app.agenda import combinar_local, estender_todos_os_fixos, gerar_sessoes, horario_ocupado, local, possiveis_duplicadas, utc
from app.models import HorarioFixo, RegistroAcesso, Sessao, Usuario
from tests.conftest import csrf_de, entrar


def _fixo(db, dias=2, hora=10):
    gui = db.query(Usuario).filter_by(email="gesteves@escutanexo.com").one()
    pac = Usuario(nome="Rui Teste", papel="paciente", profissional_id=gui.profissional_id, whatsapp="")
    db.add(pac); db.commit()
    inicio = date.today() + timedelta(days=dias)
    if inicio.weekday() == 6:
        inicio += timedelta(days=1)
    hf = HorarioFixo(profissional_id=gui.profissional_id, paciente_id=pac.id, dia_semana=inicio.weekday(),
                     hora=time(hora, 0), frequencia_dias=7, data_inicio=inicio)
    db.add(hf); db.commit()
    gerar_sessoes(db, hf); db.commit()
    s = db.query(Sessao).filter_by(paciente_id=pac.id).order_by(Sessao.inicio).first()
    return gui, pac, hf, s


def _remarcar(client, s, novo_local: datetime, **extra):
    token = csrf_de(client, "/admin/agenda")
    return client.post(f"/admin/sessoes/{s.id}", data={"csrf": token, "acao": "remarcar", "voltar": "/admin/agenda",
                                                       "novo_inicio": novo_local.strftime("%Y-%m-%dT%H:%M"), **extra},
                       follow_redirects=False)


def test_remarcar_nao_recria_a_sessao_no_dia_antigo(client, db):
    gui, pac, hf, s = _fixo(db)
    antes, total = utc(s.inicio), db.query(Sessao).filter_by(paciente_id=pac.id).count()
    s.link_meet, s.google_evento_id = "https://meet.google.com/abc-defg-hij", "ev1"
    db.commit()
    ajustes.gravar(db, "ponte_versao", "2")
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    novo = local(antes).replace(hour=15)
    r = _remarcar(client, s, novo)
    assert r.status_code == 303 and "ok=remarcada" in r.headers["location"]
    db.expire_all()
    s = db.get(Sessao, s.id)
    assert utc(s.inicio) == utc(novo) and utc(s.remarcada_de) == antes and s.horario_fixo_id == hf.id
    assert s.link_meet == "https://meet.google.com/abc-defg-hij" and s.google_evento_id == "ev1" and s.google_mover
    # a rotina do horário fixo não cria outra sessão no dia antigo
    estender_todos_os_fixos(db)
    db.expire_all()
    assert db.query(Sessao).filter_by(paciente_id=pac.id).count() == total
    assert not db.query(Sessao).filter(Sessao.paciente_id == pac.id, Sessao.inicio == antes).count()
    # o horário antigo fica livre para outra pessoa
    assert not horario_ocupado(db, gui.profissional_id, antes)
    pagina = client.get(f"/admin/agenda?inicio={(local(novo).date() - timedelta(days=local(novo).weekday())).isoformat()}").text
    assert "remarcada de" in pagina


def test_ponte_muda_o_horario_do_mesmo_evento(client, db):
    gui, pac, hf, s = _fixo(db)
    s.link_meet, s.google_evento_id = "https://meet.google.com/abc-defg-hij", "ev1"
    db.commit()
    ajustes.gravar(db, "ponte_chave_hash", __import__("app.security", fromlist=["hash_token"]).hash_token("chave-teste"))
    ajustes.gravar(db, "ponte_versao", "2")
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    _remarcar(client, s, local(s.inicio).replace(hour=16))
    p = client.get("/api/ponte/pendentes", headers={"X-Ponte": "chave-teste"}).json()
    assert [m["evento"] for m in p["mover"]] == ["ev1"] and "T16:00" in p["mover"][0]["inicio"]
    assert not [c for c in p["criar"] if c["id"] == s.id] and not [c for c in p["cancelar"] if c["id"] == s.id]
    client.post("/api/ponte/confirmar", headers={"X-Ponte": "chave-teste"}, json={"versao": 2, "movidos": [s.id]})
    db.expire_all()
    s = db.get(Sessao, s.id)
    assert not s.google_mover and s.google_evento_id == "ev1"
    assert client.get("/api/ponte/pendentes", headers={"X-Ponte": "chave-teste"}).json()["mover"] == []


def test_ponte_antiga_recria_o_evento_com_o_mesmo_link(client, db):
    gui, pac, hf, s = _fixo(db)
    s.link_meet, s.google_evento_id = "https://meet.google.com/abc-defg-hij", "ev1"
    db.commit()
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    _remarcar(client, s, local(s.inicio).replace(hour=17))
    db.expire_all()
    s = db.get(Sessao, s.id)
    assert s.google_cancelar == "ev1" and s.google_evento_id == "" and s.link_meet.endswith("abc-defg-hij")


def test_nao_remarca_em_horario_ocupado_sem_confirmar(client, db):
    gui, pac, hf, s = _fixo(db)
    outro = Usuario(nome="Bia Teste", papel="paciente", profissional_id=gui.profissional_id, whatsapp="")
    db.add(outro); db.commit()
    ocupado = utc(s.inicio) + timedelta(hours=2)
    db.add(Sessao(paciente_id=outro.id, profissional_id=gui.profissional_id, inicio=ocupado, fim=ocupado + timedelta(minutes=50)))
    db.commit()
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    r = _remarcar(client, s, local(ocupado))
    assert "erro=remarcar" in r.headers["location"]
    r = _remarcar(client, s, local(ocupado), forcar="1")
    assert "ok=remarcada" in r.headers["location"]


def test_remarcar_de_volta_para_o_horario_original(client, db):
    gui, pac, hf, s = _fixo(db)
    antes = utc(s.inicio)
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    _remarcar(client, s, local(antes).replace(hour=15))
    _remarcar(client, s, local(antes))
    db.expire_all()
    s = db.get(Sessao, s.id)
    assert utc(s.inicio) == antes and s.remarcada_de is None


def test_aviso_de_sessoes_em_dobro_de_antes_da_correcao(client, db):
    gui, pac, hf, s = _fixo(db)
    # como era antes: a sessão perdia o horário fixo e o fixo recriava a do dia antigo
    antes = utc(s.inicio)
    s.horario_fixo_id = None
    s.inicio = antes + timedelta(hours=5)
    s.fim = s.inicio + timedelta(minutes=50)
    s.criado_em = datetime.now(timezone.utc) - timedelta(days=10)
    db.get(HorarioFixo, hf.id).criado_em = datetime.now(timezone.utc) - timedelta(days=20)
    db.add(RegistroAcesso(usuario_id=gui.id, acao="sessao_remarcar", alvo=f"sessao:{s.id}",
                          criado_em=datetime.now(timezone.utc) - timedelta(days=1)))
    db.commit()
    gerar_sessoes(db, db.get(HorarioFixo, hf.id)); db.commit()
    pares = possiveis_duplicadas(db, gui.profissional_id)
    assert len(pares) == 1 and utc(pares[0][1].inicio) == antes
    # um horário fixo novo (criado depois) não entra na conta
    outro = Usuario(nome="Bia Teste", papel="paciente", profissional_id=gui.profissional_id, whatsapp="")
    db.add(outro); db.commit()
    hf2 = HorarioFixo(profissional_id=gui.profissional_id, paciente_id=outro.id, dia_semana=hf.dia_semana,
                      hora=time(18, 0), frequencia_dias=7, data_inicio=hf.data_inicio)
    db.add(hf2); db.commit(); gerar_sessoes(db, hf2); db.commit()
    assert len(possiveis_duplicadas(db, gui.profissional_id)) == 1
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    assert "sessão(ões) em dobro" in client.get("/admin/agenda").text


def test_remarcar_pela_pagina_do_paciente(client, db):
    gui, pac, hf, s = _fixo(db)
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    pagina = client.get(f"/admin/pacientes/{pac.id}").text
    assert "Confirmar nova data" in pagina
    token = csrf_de(client, f"/admin/pacientes/{pac.id}")
    novo = local(s.inicio).replace(hour=14)
    r = client.post(f"/admin/sessoes/{s.id}", data={"csrf": token, "acao": "remarcar", "voltar": f"/admin/pacientes/{pac.id}",
                                                   "novo_inicio": novo.strftime("%Y-%m-%dT%H:%M")}, follow_redirects=False)
    assert r.headers["location"] == f"/admin/pacientes/{pac.id}?ok=remarcada"
    assert "Sessão remarcada" in client.get(r.headers["location"]).text
