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


def test_paciente_agenda_horario_fixo_semanal(client, db):
    cadastrar(client)
    pagina = client.get("/agendar/guilhermesteves").text
    horario = re.findall(r'name="horario" value="([^"]+)"', pagina)[0]
    token = csrf_de(client, "/agendar/guilhermesteves")
    r = client.post("/agendar/guilhermesteves", data={"csrf": token, "horario": horario, "frequencia": "7", "ciente": "1"},
                    follow_redirects=False)
    assert r.status_code == 303 and "agendado=1" in r.headers["location"]
    db.expire_all()
    u = db.query(Usuario).filter_by(email="ana@exemplo.com").one()
    sessoes = db.query(Sessao).filter_by(paciente_id=u.id).order_by(Sessao.inicio).all()
    assert len(sessoes) >= 15
    intervalos = {(local(b.inicio).date() - local(a.inicio).date()).days for a, b in zip(sessoes, sessoes[1:])}
    assert intervalos == {7}
    assert all((s.fim - s.inicio) == timedelta(minutes=50) for s in sessoes)
    assert u.profissional_id == _prof(db).id
    # o horário some da lista para outra pessoa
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
