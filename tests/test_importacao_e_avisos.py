"""Importadores e lembretes, sempre com dados INVENTADOS (nunca dados reais de pacientes)."""
import io
import json
import zipfile
from datetime import datetime, timedelta, timezone

import app.notificacoes as notif
from app import config
from app.agenda import local
from app.importacao import importar_doctoralia_csv, importar_theravus, ler_theravus
from app.models import HorarioFixo, MensagemEnviada, Profissional, Sessao, Usuario
from tests.conftest import csrf_de, entrar


def _prof(db, slug="guilhermesteves"):
    return db.query(Profissional).filter_by(slug=slug).one()


def _futuras(dias_semana_offset: int, hora: int, passo: int, n: int):
    base = datetime.now(timezone.utc).astimezone(config.FUSO).replace(hour=hora, minute=0, second=0, microsecond=0)
    base += timedelta(days=dias_semana_offset)
    return [(base + timedelta(days=passo * i)).astimezone(timezone.utc).isoformat().replace("+00:00", "Z") for i in range(n)]


def _theravus_ficticio():
    return {
        "patients": [
            {"id": "p1", "name": "Joana", "lastName": "Ficticia", "phone": "(31) 98888-0001", "cpf": "529.982.247-25",
             "email": "joana@exemplo.com", "dateOfBirth": "1990-05-01"},
            {"id": "p2", "name": "Pedro", "lastName": "Inventado", "phone": "31988880002"},
            {"id": "p3", "name": "Lia", "lastName": "Semagenda", "phone": "31988880003"},
            {"id": "p4", "name": "Gisele Miranda", "lastName": "Esteves"},
        ],
        "appointments": (
            [{"patientId": "p1", "startTime": s, "status": "SCHEDULED"} for s in _futuras(3, 10, 7, 6)]
            + [{"patientId": "p2", "startTime": s, "status": "SCHEDULED"} for s in _futuras(4, 15, 14, 4)]
            + [{"patientId": "p2", "startTime": _futuras(5, 11, 7, 1)[0], "status": "CANCELED"}]
        ),
    }


def test_theravus_cria_pacientes_e_horarios_fixos(client, db):
    rel = importar_theravus(db, _theravus_ficticio(), _prof(db))
    assert rel.pacientes_novos == 3 and rel.ignorados == 1 and rel.horarios_fixos == 2
    joana = db.query(Usuario).filter_by(nome="Joana Ficticia").one()
    assert joana.cpf == "52998224725" and joana.situacao == "ativo" and joana.whatsapp
    hf = db.query(HorarioFixo).filter_by(paciente_id=joana.id).one()
    assert hf.frequencia_dias == 7 and hf.hora.hour == 10
    pedro_fixo = db.query(HorarioFixo).join(Usuario, Usuario.id == HorarioFixo.paciente_id).filter(Usuario.nome == "Pedro Inventado").one()
    assert pedro_fixo.frequencia_dias == 14
    lia = db.query(Usuario).filter_by(nome="Lia Semagenda").one()
    assert lia.situacao == "contato_antigo"
    assert db.query(Usuario).filter(Usuario.nome.like("Gisele Miranda%"), Usuario.papel == "paciente").count() == 0
    # rodar de novo não duplica
    rel2 = importar_theravus(db, _theravus_ficticio(), _prof(db))
    assert rel2.pacientes_novos == 0
    assert db.query(HorarioFixo).count() == 2
    inicios = [s.inicio for s in db.query(Sessao).filter_by(paciente_id=joana.id)]
    assert len(inicios) == len(set(inicios))


def test_theravus_aceita_zip(client):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("conta/dados-da-conta.json", json.dumps(_theravus_ficticio()))
    assert len(ler_theravus(buf.getvalue())["patients"]) == 4


def test_doctoralia_lista_sem_cabecalho_e_consultas(client, db):
    lista = "Maria,Exemplo,maria@exemplo.com,,31977770001,\nCarlos,Teste,,,,(31) 97777-0002\n".encode()
    rel = importar_doctoralia_csv(db, lista, _prof(db))
    assert rel.pacientes_novos == 2
    consultas = "patientId,first name,last name,date\n10,Maria,Exemplo,2020-01-01\n11,Ana,Nova,2021-02-02\n".encode()
    rel = importar_doctoralia_csv(db, consultas, _prof(db))
    assert rel.pacientes_novos == 1 and rel.pacientes_atualizados == 1
    assert all(u.situacao == "contato_antigo" for u in db.query(Usuario).filter_by(papel="paciente"))


def test_importar_pela_tela_do_admin(client, db):
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin/importar")
    r = client.post("/admin/importar", data={"csrf": token, "tipo": "theravus"},
                    files={"arquivo": ("dados-da-conta.json", json.dumps(_theravus_ficticio()).encode(), "application/json")})
    assert r.status_code == 200
    assert db.query(Usuario).filter_by(papel="paciente").count() == 3
    assert client.get("/admin/pacientes").text.count("Ficticia") >= 1


def _sessao_em(db, minutos: int, whatsapp="31988880009"):
    prof = _prof(db)
    p = Usuario(nome="Paciente Lembrete", papel="paciente", whatsapp=whatsapp, profissional_id=prof.id)
    db.add(p)
    db.flush()
    inicio = datetime.now(timezone.utc) + timedelta(minutes=minutos)
    s = Sessao(paciente_id=p.id, profissional_id=prof.id, inicio=inicio, fim=inicio + timedelta(minutes=50),
               link_meet="https://meet.google.com/abc-defg-hij")
    db.add(s)
    db.commit()
    return s


def test_lembretes_saem_uma_vez_so(client, db, monkeypatch):
    enviados = []
    monkeypatch.setattr(notif, "enviar_whatsapp", lambda n, t, *_: (enviados.append((n, t)) or (True, "ok")))
    s24 = _sessao_em(db, 23 * 60 + 50)
    s30 = _sessao_em(db, 25, whatsapp="31988880010")
    assert notif.enviar_lembretes(db) == 2
    assert notif.enviar_lembretes(db) == 0  # segunda rodada: nada de novo
    textos = " ".join(t for _, t in enviados)
    assert "30 minutos" in textos and "meet.google.com" in textos
    assert db.query(MensagemEnviada).count() == 2
    db.refresh(s24)
    assert s24.lembrete_24h_em is not None and s24.lembrete_30min_em is None


def test_sem_lembrete_de_24h_em_cima_da_hora(client, db, monkeypatch):
    enviados = []
    monkeypatch.setattr(notif, "enviar_whatsapp", lambda n, t, *_: (enviados.append(t) or (True, "ok")))
    _sessao_em(db, 90)
    notif.enviar_lembretes(db)
    assert enviados == []


def test_quem_recusou_whatsapp_nao_recebe(client, db, monkeypatch):
    enviados = []
    monkeypatch.setattr(notif, "enviar_whatsapp", lambda n, t, *_: (enviados.append(t) or (True, "ok")))
    s = _sessao_em(db, 20)
    s.paciente.aceita_whatsapp = False
    db.commit()
    notif.enviar_lembretes(db)
    assert enviados == []


def test_pedido_de_avaliacao_uma_unica_vez(client, db, monkeypatch):
    enviados = []
    monkeypatch.setattr(notif, "enviar_whatsapp", lambda n, t, *_: (enviados.append(t) or (True, "ok")))
    monkeypatch.setattr(config, "LINK_AVALIACAO_GOOGLE", "https://g.page/r/exemplo/review")
    s = _sessao_em(db, -60 * 24 * 7)
    pid = s.paciente_id
    for i in range(1, 3):
        inicio = datetime.now(timezone.utc) - timedelta(days=4 * i)
        db.add(Sessao(paciente_id=pid, profissional_id=s.profissional_id, inicio=inicio,
                      fim=inicio + timedelta(minutes=50), status="realizada"))
    db.commit()
    assert notif.pedir_avaliacao_google(db) == 1
    assert notif.pedir_avaliacao_google(db) == 0
    assert len(enviados) == 1 and "pública" in enviados[0]


def test_whatsapp_desligado_nao_quebra(client, db, monkeypatch):
    monkeypatch.setattr(config, "WHATSAPP_API_URL", "")
    assert notif.enviar_whatsapp("31988887777", "oi") == (False, "whatsapp não configurado")
    assert notif.normalizar_whatsapp("(31) 98888-7777") == "5531988887777"


def _sessao_passada(db, horas_atras=5, email="p@exemplo.com"):
    prof = _prof(db)
    p = Usuario(nome="Paula Exemplo", papel="paciente", whatsapp="31988880011", email=email, profissional_id=prof.id)
    db.add(p)
    db.flush()
    inicio = datetime.now(timezone.utc) - timedelta(hours=horas_atras)
    db.add(Sessao(paciente_id=p.id, profissional_id=prof.id, inicio=inicio, fim=inicio + timedelta(minutes=50),
                  origem="primeira"))
    db.commit()
    return p


def test_avaliacao_whatsapp_depois_da_primeira_e_quatro_emails(client, db, monkeypatch):
    whats, emails = [], []
    monkeypatch.setattr(notif, "enviar_whatsapp", lambda n, t, *_: (whats.append(t) or (True, "ok")))
    monkeypatch.setattr(notif, "enviar_email", lambda para, a, t: (emails.append(t) or (True, "ok")))
    monkeypatch.setattr(config, "LINK_AVALIACAO_GOOGLE", "https://g.page/r/exemplo/review")
    p = _sessao_passada(db)
    notif.pedir_avaliacao_google(db)
    notif.pedir_avaliacao_google(db)
    assert len(whats) == 1 and emails == []
    for dias in (8, 31, 61, 91, 200):
        p.avaliacao_pedida_em = datetime.now(timezone.utc) - timedelta(days=dias)
        db.commit()
        notif.pedir_avaliacao_google(db)
    assert len(emails) == 4 and len(whats) == 1
    assert "/avaliacao/parar/" in emails[0]


def test_parar_pedido_de_avaliacao(client, db, monkeypatch):
    emails = []
    monkeypatch.setattr(notif, "enviar_whatsapp", lambda n, t, *_: (True, "ok"))
    monkeypatch.setattr(notif, "enviar_email", lambda para, a, t: (emails.append(t) or (True, "ok")))
    monkeypatch.setattr(config, "LINK_AVALIACAO_GOOGLE", "https://g.page/r/exemplo/review")
    p = _sessao_passada(db)
    link = notif.link_parar_avaliacao(p)
    assert client.get(link.replace(config.SITE_URL, "")).status_code == 200
    db.refresh(p)
    assert p.avaliacao_parar is True
    p.avaliacao_pedida_em = datetime.now(timezone.utc) - timedelta(days=100)
    db.commit()
    notif.pedir_avaliacao_google(db)
    assert emails == []
    assert client.get("/avaliacao/parar/token-falso").status_code == 404


def test_profissional_recebe_aviso_sem_o_texto(client, db, monkeypatch):
    import threading
    enviados = []
    monkeypatch.setattr(notif, "enviar_whatsapp", lambda n, t, *_: (enviados.append((n, t)) or (True, "ok")))
    monkeypatch.setattr(threading, "Thread", lambda target, daemon: type("T", (), {"start": lambda s: target()})())
    from tests.conftest import cadastrar
    cadastrar(client)
    u = db.query(Usuario).filter_by(email="ana@exemplo.com").one()
    u.profissional_id = _prof(db).id
    db.commit()
    token = csrf_de(client, "/app/meescuto")
    client.post("/app/meescuto", data={"csrf": token, "conteudo": "Texto secreto compartilhado", "compartilhar": "1"})
    client.post("/app/meescuto", data={"csrf": token, "conteudo": "quero morrer, outro segredo"})
    emails = []
    assert enviados == []  # Guilherme recebe por e-mail (o WhatsApp é o número dele)
    monkeypatch.setattr(notif, "enviar_email", lambda para, a, t: (emails.append((para, a, t)) or (True, "ok")))
    client.post("/app/meescuto", data={"csrf": token, "conteudo": "Outro segredo", "compartilhar": "1"})
    client.post("/app/meescuto", data={"csrf": token, "conteudo": "quero morrer, mais um segredo"})
    assert [e[0] for e in emails] == ["gesteves@escutanexo.com"] * 2
    assert "compartilhou" in emails[0][2] and "ALERTA" in emails[1][1]
    assert not any("segredo" in e[2] for e in emails)
    # Gisele recebe por WhatsApp
    gi = db.query(Profissional).filter_by(slug="giselesteves").one()
    u.profissional_id = gi.id
    db.commit()
    client.post("/app/meescuto", data={"csrf": token, "conteudo": "Compartilho com a Gisele", "compartilhar": "1"})
    assert len(enviados) == 1 and enviados[0][0] == "5531971967177"


def test_teto_da_devolutiva(client, db, monkeypatch):
    import app.ia as ia
    from app.models import UsoIA
    monkeypatch.setattr(ia, "ANTHROPIC_API_KEY", "chave-de-teste")
    mes = datetime.now(config.FUSO).strftime("%Y-%m")
    db.add(UsoIA(mes=mes, chamadas=100, tokens_entrada=200_000, tokens_saida=40_000))  # ~R$ 2,60
    db.commit()
    chamou = []
    import types, sys
    falso = types.SimpleNamespace(Anthropic=lambda api_key: chamou.append(1))
    monkeypatch.setitem(sys.modules, "anthropic", falso)
    assert ia.gerar_devolutiva("Hoje foi um dia comum.") == ""
    assert chamou == []


def test_whatsapp_usa_o_endereco_certo_do_numero(monkeypatch):
    import httpx

    monkeypatch.setattr(config, "WHATSAPP_API_URL", "http://waha:3000")
    notif._CHAT_IDS.clear()
    enviados = []

    class R:
        def __init__(self, code, dados=None):
            self.status_code, self._d, self.text = code, dados or {}, ""

        def json(self):
            return self._d

    monkeypatch.setattr(httpx, "get", lambda url, **k: R(200, {"numberExists": True, "chatId": "553198008712@c.us"}))
    monkeypatch.setattr(httpx, "post", lambda url, json, **k: (enviados.append(json["chatId"]) or R(201)))
    ok, _ = notif.enviar_whatsapp("(31) 99800-8712", "oi")
    assert ok and enviados == ["553198008712@c.us"]
    monkeypatch.setattr(httpx, "get", lambda url, **k: R(200, {"numberExists": False}))
    notif._CHAT_IDS.clear()
    assert notif.enviar_whatsapp("31 90000-0000", "oi") == (False, "número sem WhatsApp")
