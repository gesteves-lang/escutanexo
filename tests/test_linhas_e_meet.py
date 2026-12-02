from datetime import datetime, timedelta, timezone

from app import config
from app.models import Sessao, Usuario


def test_lembrete_24h_sem_link_e_30min_com_link(db):
    from app.notificacoes import texto_lembrete
    gui = db.query(Usuario).filter_by(email="gesteves@escutanexo.com").one()
    pac = Usuario(nome="Ana Teste", papel="paciente", profissional_id=gui.profissional_id)
    db.add(pac); db.commit()
    ini = datetime.now(timezone.utc) + timedelta(hours=20)
    s = Sessao(paciente_id=pac.id, profissional_id=gui.profissional_id, inicio=ini, fim=ini + timedelta(minutes=50))
    db.add(s); db.commit(); db.refresh(s)
    t = texto_lembrete(s, "24h")
    assert "meet.google.com" not in t and "30 minutos antes" in t and "-feira" in t or "sábado" in t or "domingo" in t
    assert "*às " in t
    s.link_meet = "https://meet.google.com/abc-defg-hij"
    t30 = texto_lembrete(s, "30min")
    assert "Link: https://meet.google.com/abc-defg-hij" in t30 and "Ana, sua sessão começa em 30 minutos" in t30


def test_whatsapp_da_gisele_cai_no_principal_se_desconectado(monkeypatch):
    from app import notificacoes
    chamadas = []
    monkeypatch.setattr(config, "WHATSAPP_API_URL", "http://waha:3000")
    monkeypatch.setattr(config, "WHATSAPP_LINHAS", {"giselesteves": "http://waha-gisele:3000"})

    def falso(base, numero, texto):
        chamadas.append(base)
        return (False, "http 422") if "gisele" in base else (True, "ok")
    monkeypatch.setattr(notificacoes, "_enviar_por", falso)
    assert notificacoes.enviar_whatsapp("31988887777", "oi", "giselesteves") == (True, "ok")
    assert chamadas == ["http://waha-gisele:3000", "http://waha:3000"]


def test_gisele_convidada_nas_sessoes_dela(db):
    from app.models import Profissional
    from app.ponte_google import _convidados
    gi = db.query(Profissional).filter_by(slug="giselesteves").one()
    pac = Usuario(nome="Bia", papel="paciente", profissional_id=gi.id, email="bia@x.com")
    db.add(pac); db.commit()
    ini = datetime.now(timezone.utc) + timedelta(days=2)
    s = Sessao(paciente_id=pac.id, profissional_id=gi.id, inicio=ini, fim=ini + timedelta(minutes=50))
    db.add(s); db.commit(); db.refresh(s)
    assert _convidados(s) == ["bia@x.com", "contatogiselemiranda@gmail.com"]


def test_paciente_antigo_nao_recebe_pedido_de_avaliacao(db, monkeypatch):
    from app import notificacoes
    enviados = []
    monkeypatch.setattr(notificacoes, "enviar_whatsapp", lambda *a, **k: (enviados.append(a), (True, "ok"))[1])
    gui = db.query(Usuario).filter_by(email="gesteves@escutanexo.com").one()
    antigo = Usuario(nome="Velho", papel="paciente", profissional_id=gui.profissional_id, whatsapp="5531988887777", situacao="ativo")
    novo = Usuario(nome="Novo", papel="paciente", profissional_id=gui.profissional_id, whatsapp="5531977776666", situacao="ativo")
    db.add_all([antigo, novo]); db.commit()
    agora = datetime.now(timezone.utc)
    for u, dias in ((antigo, 60), (novo, 3)):
        ini = agora - timedelta(days=dias)
        db.add(Sessao(paciente_id=u.id, profissional_id=gui.profissional_id, inicio=ini, fim=ini + timedelta(minutes=50), status="realizada"))
    db.commit()
    notificacoes.pedir_avaliacao_google(db)
    assert [a[0] for a in enviados] == ["5531977776666"]


def test_gisele_recebe_aviso_da_sessao_e_guilherme_nao(db, monkeypatch):
    from app import notificacoes
    from app.models import Profissional
    enviados = []
    monkeypatch.setattr(notificacoes, "enviar_whatsapp", lambda n, t, *a: (enviados.append((n, t)), (True, "ok"))[1])
    agora = datetime.now(timezone.utc)
    for slug in ("giselesteves", "guilhermesteves"):
        prof = db.query(Profissional).filter_by(slug=slug).one()
        prof.whatsapp = "5531971967177" if slug == "giselesteves" else "5531998008712"
        pac = Usuario(nome=f"Pac {slug}", papel="paciente", profissional_id=prof.id)
        db.add(pac); db.commit()
        ini = agora + timedelta(minutes=25)
        db.add(Sessao(paciente_id=pac.id, profissional_id=prof.id, inicio=ini, fim=ini + timedelta(minutes=50)))
    db.commit()
    notificacoes.enviar_lembretes(db)
    profs = [n for n, t in enviados if "sua sessão com Pac" in t]
    assert profs == ["5531971967177"]


def test_login_de_paciente_importado_sem_senha_orienta_primeiro_acesso(client, db):
    from tests.conftest import csrf_de
    db.add(Usuario(nome="Lia", papel="paciente", email="lia@exemplo.com")); db.commit()
    token = csrf_de(client, "/entrar")
    r = client.post("/entrar", data={"csrf": token, "email": "Lia@Exemplo.com ", "senha": "qualquer1"})
    assert "ainda não criou uma senha" in r.text


def test_paciente_sem_convite_da_agenda_nao_e_convidado():
    from types import SimpleNamespace

    from app import ponte_google
    prof = SimpleNamespace(slug="guilhermesteves")
    p = SimpleNamespace(email="p@exemplo.com", convite_agenda=False, casal_com=None)
    s = SimpleNamespace(paciente=p, profissional=prof)
    assert "p@exemplo.com" not in ponte_google._convidados(s)
    p.convite_agenda = True
    assert "p@exemplo.com" in ponte_google._convidados(s)


def test_quem_tem_email_recebe_lembrete_por_whatsapp_e_email(db, monkeypatch):
    from app import notificacoes
    from app.models import Profissional
    whats, emails = [], []
    monkeypatch.setattr(notificacoes, "enviar_whatsapp", lambda n, t, *a: (whats.append(n), (True, "ok"))[1])
    monkeypatch.setattr(notificacoes, "enviar_email", lambda para, assunto, texto, *a, **k: (emails.append(para), (True, "ok"))[1])
    prof = db.query(Profissional).filter_by(slug="guilhermesteves").one()
    com = Usuario(nome="Ana", papel="paciente", profissional_id=prof.id, whatsapp="5531977770001", email="ana@exemplo.com")
    sem = Usuario(nome="Bia", papel="paciente", profissional_id=prof.id, whatsapp="5531977770002")
    db.add_all([com, sem]); db.commit()
    ini = datetime.now(timezone.utc) + timedelta(minutes=25)
    for u in (com, sem):
        db.add(Sessao(paciente_id=u.id, profissional_id=prof.id, inicio=ini, fim=ini + timedelta(minutes=50)))
    db.commit()
    notificacoes.enviar_lembretes(db)
    assert "5531977770001" in whats and "5531977770002" in whats
    assert emails == ["ana@exemplo.com"]
    notificacoes.enviar_lembretes(db)
    assert emails == ["ana@exemplo.com"]  # não repete
