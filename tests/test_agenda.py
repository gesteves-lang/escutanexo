import re
from datetime import timedelta

from app.agenda import DIAS_SEMANA, horarios_livres, local, reservar_horario_fixo, AgendaErro
from app.models import HorarioFixo, Profissional, Sessao, Usuario
from tests.conftest import cadastrar, csrf_de, entrar, sair


def _prof(db, slug="guilhermesteves"):
    return db.query(Profissional).filter_by(slug=slug).one()


def test_horarios_respeitam_janelas_e_duracao(client, db):
    prof = _prof(db)
    dias = horarios_livres(db, prof, dias=14)
    assert dias
    for d in dias:
        assert d.dia.weekday() != 6  # domingo fechado
        for h in d.horarios:
            assert h.minute == 0
            if d.dia.weekday() == 5:
                assert 9 <= h.hour <= 16  # sábado 9h às 17h: última sessão às 16h
            else:
                assert 9 <= h.hour <= 18  # semana 9h às 19h: última sessão às 18h


def _escolher(client, slug="guilhermesteves", **extra):
    pagina = client.get(f"/agendar/{slug}").text
    horario = re.findall(r'name="horario" value="([^"]+)"', pagina)[0]
    token = csrf_de(client, f"/agendar/{slug}")
    dados = {"csrf": token, "horario": horario, "ciente": "1", **extra}
    return horario, client.post(f"/agendar/{slug}", data=dados, follow_redirects=False)


def test_pessoa_nova_marca_primeira_sessao_avulsa(client, db):
    cadastrar(client)
    pagina = client.get("/agendar/guilhermesteves").text
    assert "primeira sessão" in pagina and 'name="frequencia"' not in pagina
    horario, r = _escolher(client, frequencia="7")
    assert r.status_code == 303
    u = db.query(Usuario).filter_by(email="ana@exemplo.com").one()
    sessoes = db.query(Sessao).filter_by(paciente_id=u.id).all()
    assert len(sessoes) == 1 and sessoes[0].origem == "primeira" and sessoes[0].horario_fixo_id is None
    assert db.query(HorarioFixo).filter_by(paciente_id=u.id).count() == 0
    # enquanto a primeira não acontece, não escolhe fixo
    pagina = client.get("/agendar/guilhermesteves").text
    assert "Sua primeira sessão está marcada" in pagina and 'name="horario"' not in pagina
    r = client.post("/agendar/guilhermesteves", data={"csrf": csrf_de(client, "/agendar/guilhermesteves"),
                                                      "horario": horario, "ciente": "1", "frequencia": "7"})
    assert r.status_code == 400
    assert db.query(Sessao).filter_by(paciente_id=u.id).count() == 1


def test_depois_da_primeira_escolhe_horario_fixo_semanal(client, db):
    cadastrar(client)
    u = db.query(Usuario).filter_by(email="ana@exemplo.com").one()
    prof = _prof(db)
    from datetime import datetime, timezone
    passado = datetime.now(timezone.utc) - timedelta(days=3)
    db.add(Sessao(paciente_id=u.id, profissional_id=prof.id, inicio=passado, fim=passado + timedelta(minutes=50),
                  status="realizada", origem="primeira"))
    db.commit()
    assert 'name="frequencia"' in client.get("/agendar/guilhermesteves").text
    horario, r = _escolher(client, frequencia="7")
    assert r.status_code == 303 and "agendado=1" in r.headers["location"]
    db.expire_all()
    sessoes = db.query(Sessao).filter(Sessao.paciente_id == u.id, Sessao.horario_fixo_id.isnot(None)).order_by(Sessao.inicio).all()
    assert len(sessoes) >= 15
    intervalos = {(local(b.inicio).date() - local(a.inicio).date()).days for a, b in zip(sessoes, sessoes[1:])}
    assert intervalos == {7}
    assert all((s.fim - s.inicio) == timedelta(minutes=50) for s in sessoes)
    sair(client)
    cadastrar(client, email="bia@exemplo.com", nome="Bia Teste")
    assert horario not in client.get("/agendar/guilhermesteves").text


def test_quinzenal_e_nao_pode_ter_dois_fixos(client, db):
    prof = _prof(db)
    u = Usuario(nome="Carlos", papel="paciente", email="c@e.com", cpf="52998224725", whatsapp="5531988887777")
    db.add(u)
    db.commit()
    h = horarios_livres(db, prof, dias=14)[0].horarios[0]
    hf = reservar_horario_fixo(db, u, prof, h, 14)
    db.commit()
    datas = [local(s.inicio).date() for s in db.query(Sessao).filter_by(horario_fixo_id=hf.id).order_by(Sessao.inicio)]
    assert {(b - a).days for a, b in zip(datas, datas[1:])} == {14}
    outro = horarios_livres(db, prof, dias=14)[0].horarios[0]
    try:
        reservar_horario_fixo(db, u, prof, outro, 7)
        assert False, "devia recusar segundo horário fixo"
    except AgendaErro:
        db.rollback()


def test_conflito_bloqueia_reserva(client, db):
    prof = _prof(db)
    a = Usuario(nome="A", papel="paciente", email="a@e.com")
    b = Usuario(nome="B", papel="paciente", email="b@e.com")
    db.add_all([a, b])
    db.commit()
    h = horarios_livres(db, prof, dias=14)[0].horarios[0]
    reservar_horario_fixo(db, a, prof, h, 7)
    db.commit()
    try:
        reservar_horario_fixo(db, b, prof, h, 7)
        assert False, "devia recusar horário ocupado"
    except AgendaErro:
        db.rollback()


def test_agenda_do_guilherme_nao_afeta_a_da_gisele(client, db):
    g, gi = _prof(db), _prof(db, "giselesteves")
    a = Usuario(nome="A", papel="paciente", email="a@e.com")
    db.add(a)
    db.commit()
    h = horarios_livres(db, g, dias=14)[0].horarios[0]
    reservar_horario_fixo(db, a, g, h, 7)
    db.commit()
    livres_gisele = [x for d in horarios_livres(db, gi, dias=14) for x in d.horarios]
    assert h in livres_gisele


def test_agendar_pede_cpf_quando_falta(client, db):
    cadastrar(client, cpf="")
    pagina = client.get("/agendar/guilhermesteves").text
    assert 'name="cpf"' in pagina
    horario = re.findall(r'name="horario" value="([^"]+)"', pagina)[0]
    token = csrf_de(client, "/agendar/guilhermesteves")
    r = client.post("/agendar/guilhermesteves", data={"csrf": token, "horario": horario, "frequencia": "7", "ciente": "1",
                                                      "cpf": "123", "whatsapp": "31988887777"})
    assert r.status_code == 400 and "CPF" in r.text


def test_paciente_nao_desmarca_pelo_site(client, db):
    cadastrar(client)
    assert client.post("/admin/sessoes/1", data={"acao": "desmarcar"}).status_code in (400, 403)


def test_agenda_fechada_ate_importar(client, monkeypatch):
    from app import config
    monkeypatch.setattr(config, "AGENDA_ABERTA", False)
    cadastrar(client)
    pagina = client.get("/agendar/guilhermesteves").text
    assert "abre em breve" in pagina and 'name="horario"' not in pagina
    token = csrf_de(client, "/agendar/guilhermesteves")
    r = client.post("/agendar/guilhermesteves", data={"csrf": token, "horario": "2030-01-01T10:00:00-03:00",
                                                      "frequencia": "7", "ciente": "1"})
    assert r.status_code == 403


def test_folga_tira_horarios_e_desmarca_sessoes(client, db, monkeypatch):
    import threading
    import app.notificacoes as notif
    from app.agenda import criar_bloqueio, remover_bloqueio
    enviados = []
    monkeypatch.setattr(notif, "enviar_whatsapp", lambda n, t, *_: (enviados.append(t) or (True, "ok")))
    monkeypatch.setattr(threading, "Thread", lambda target, daemon: type("T", (), {"start": lambda s: target()})())
    prof = _prof(db)
    u = Usuario(nome="Fixo Exemplo", papel="paciente", whatsapp="31988880020", email="f@e.com")
    db.add(u)
    db.commit()
    h = horarios_livres(db, prof, dias=14)[0].horarios[0]
    reservar_horario_fixo(db, u, prof, h, 7)
    db.commit()
    dia = local(h).date()
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin/folgas")
    r = client.post("/admin/folgas", data={"csrf": token, "inicio": dia.isoformat(), "fim": (dia + timedelta(days=7)).isoformat(),
                                           "avisar": "1"}, follow_redirects=False)
    assert r.status_code == 303 and "n=2" in r.headers["location"]
    assert all(d.dia < dia or d.dia > dia + timedelta(days=7) for d in horarios_livres(db, prof, dias=21))
    db.expire_all()
    desmarcadas = db.query(Sessao).filter_by(paciente_id=u.id, status="desmarcada").count()
    assert desmarcadas == 2 and len(enviados) == 2 and "não vai acontecer" in enviados[0]
    from app.models import Bloqueio
    b = db.query(Bloqueio).one()
    client.post("/admin/folgas", data={"csrf": token, "acao": "remover", "id": b.id, "avisar": "1"})
    db.expire_all()
    assert db.query(Sessao).filter_by(paciente_id=u.id, status="desmarcada").count() == 0
    assert "mantida" in enviados[-1]


def test_folga_da_gisele_nao_mexe_no_guilherme(client, db):
    from app.agenda import criar_bloqueio, dias_bloqueados
    from datetime import date
    gi = _prof(db, "giselesteves")
    criar_bloqueio(db, gi, date(2030, 1, 1), date(2030, 1, 5))
    db.commit()
    assert dias_bloqueados(db, _prof(db).id, date(2030, 1, 1), date(2030, 1, 5)) == set()
    assert len(dias_bloqueados(db, gi.id, date(2030, 1, 1), date(2030, 1, 5))) == 5


def test_profissional_marca_fora_do_expediente_paciente_nao_ve(client, db):
    from datetime import date
    prof = _prof(db)
    p = Usuario(nome="Noite Exemplo", papel="paciente", profissional_id=prof.id)
    db.add(p)
    db.commit()
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin")
    dia = date.today() + timedelta(days=(2 - date.today().weekday()) % 7 or 7)
    r = client.post(f"/admin/pacientes/{p.id}", data={"csrf": token, "acao": "fixo", "data_inicio": dia.isoformat(),
                                                      "hora": "20:30", "frequencia": "7"}, follow_redirects=False)
    assert r.status_code == 303
    r = client.post(f"/admin/pacientes/{p.id}", data={"csrf": token, "acao": "avulsa", "quando": f"{dia.isoformat()}T07:00"},
                    follow_redirects=False)
    assert r.status_code == 303
    livres = [h.strftime("%H:%M") for d in horarios_livres(db, prof, dias=14) for h in d.horarios]
    assert "20:30" not in livres and "07:00" not in livres
    r = client.post(f"/admin/pacientes/{p.id}", data={"csrf": token, "acao": "avulsa", "quando": f"{dia.isoformat()}T07:00"})
    assert r.status_code == 400


def test_cancelar_so_uma_sessao_do_fixo(client, db):
    from datetime import date, timedelta
    from app.agenda import gerar_sessoes
    from app.models import HorarioFixo, Sessao, Usuario
    from tests.conftest import csrf_de, entrar
    gui = db.query(Usuario).filter_by(email="gesteves@escutanexo.com").one()
    pac = Usuario(nome="Rui Teste", papel="paciente", profissional_id=gui.profissional_id, whatsapp="")
    db.add(pac); db.commit()
    inicio = date.today() + timedelta(days=1)
    from datetime import time
    hf = HorarioFixo(profissional_id=gui.profissional_id, paciente_id=pac.id, dia_semana=inicio.weekday(),
                     hora=time(10, 0), frequencia_dias=7, data_inicio=inicio)
    db.add(hf); db.commit()
    gerar_sessoes(db, hf); db.commit()
    sessoes = db.query(Sessao).filter_by(paciente_id=pac.id).order_by(Sessao.inicio).all()
    assert len(sessoes) >= 2
    alvo_id, total = sessoes[0].id, len(sessoes)
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    assert "Cancelar só esta" in client.get(f"/admin/pacientes/{pac.id}").text
    token = csrf_de(client, f"/admin/pacientes/{pac.id}")
    r = client.post(f"/admin/sessoes/{alvo_id}", data={"csrf": token, "acao": "desmarcar", "avisar": "1",
                                                      "voltar": f"/admin/pacientes/{pac.id}?cancelada=1"}, follow_redirects=False)
    assert r.status_code == 303
    db.expire_all()
    gerar_sessoes(db, db.get(HorarioFixo, hf.id)); db.commit()
    sessoes = db.query(Sessao).filter_by(paciente_id=pac.id).order_by(Sessao.inicio).all()
    assert len(sessoes) == total
    assert sessoes[0].status == "desmarcada" and all(s.status == "agendada" for s in sessoes[1:])


def test_botao_mais_na_agenda_marca_sessao(client, db):
    from datetime import date, timedelta
    from app.models import Sessao, Usuario
    from tests.conftest import csrf_de, entrar
    gui = db.query(Usuario).filter_by(email="gesteves@escutanexo.com").one()
    pac = Usuario(nome="Bel Teste", papel="paciente", profissional_id=gui.profissional_id)
    db.add(pac); db.commit()
    pid = pac.id
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    html = client.get("/admin/agenda").text
    assert 'action="/admin/agenda/nova"' in html and "Bel Teste" in html
    token = csrf_de(client, "/admin/agenda")
    dia = (date.today() + timedelta(days=2)).isoformat()
    r = client.post("/admin/agenda/nova", data={"csrf": token, "data": dia, "hora": "21:30", "paciente_id": pid}, follow_redirects=False)
    assert r.status_code == 303 and "ok=1" in r.headers["location"]
    db.expire_all()
    assert db.query(Sessao).filter_by(paciente_id=pid, origem="admin").count() == 1
    r = client.post("/admin/agenda/nova", data={"csrf": token, "data": dia, "hora": "21:30", "paciente_id": pid}, follow_redirects=False)
    assert "erro=ocupado" in r.headers["location"]


def test_visitante_ve_horarios_e_cria_conta_para_confirmar(client, db):
    from app.models import Profissional
    from sqlalchemy import select
    prof = db.scalar(select(Profissional).where(Profissional.ativo.is_(True)))
    r = client.get(f"/agendar/{prof.slug}", follow_redirects=False)
    assert r.status_code == 200 and "Continuar: criar minha conta" in r.text
    r = client.post(f"/agendar/{prof.slug}", data={"horario": "2030-01-07T10:00:00-03:00"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/cadastro?proximo=%2Fagendar%2F")
    assert "horario%3D2030-01-07T10" in r.headers["location"]


def test_bloqueio_de_horario_tira_so_aquele_trecho(client, db):
    from app.models import Bloqueio
    prof = _prof(db)
    livres = horarios_livres(db, prof, dias=14)
    dia_livre = next(d for d in livres if len(d.horarios) >= 3)
    alvo = local(dia_livre.horarios[1])
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin/folgas")
    r = client.post("/admin/folgas", data={
        "csrf": token, "acao": "horario", "dia": alvo.date().isoformat(), "das": alvo.strftime("%H:%M"),
        "as": (alvo + timedelta(hours=1)).strftime("%H:%M"), "semanal": "1", "motivo": "supervisão"}, follow_redirects=False)
    assert r.status_code == 303 and "bloq=1" in r.headers["location"]
    depois = {d.dia: d.horarios for d in horarios_livres(db, prof, dias=21)}
    horas = [local(h) for h in depois[alvo.date()]]
    assert alvo not in horas and local(dia_livre.horarios[0]) in horas and local(dia_livre.horarios[2]) in horas
    semana_seguinte = alvo.date() + timedelta(days=7)
    if semana_seguinte in depois:
        assert alvo.time() not in [local(h).time() for h in depois[semana_seguinte]]
    pagina = client.get(f"/admin/agenda?inicio={alvo.date().isoformat()}").text
    assert "Bloqueado" in pagina and "supervisão" in pagina
    b = db.query(Bloqueio).one()
    assert b.semanal and b.so_horario
    client.post("/admin/folgas", data={"csrf": token, "acao": "remover", "id": b.id})
    assert alvo in [local(h) for d in horarios_livres(db, prof, dias=14) if d.dia == alvo.date() for h in d.horarios]
