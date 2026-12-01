from app.medicao import origem_de, _janela
from tests.conftest import cadastrar, entrar
from app.models import Visita


def test_origem_de():
    assert origem_de("https://www.google.com.br/", "escutanexo.com") == "google"
    assert origem_de("https://l.instagram.com/", "escutanexo.com") == "instagram"
    assert origem_de("", "escutanexo.com") == "direto"
    assert origem_de("https://escutanexo.com/temas", "escutanexo.com") == "interno"
    assert origem_de("https://x.com/a", "escutanexo.com", "Instagram") == "instagram"
    assert origem_de("https://chatgpt.com/", "escutanexo.com") == "chatgpt e IAs"


def test_contagem_sem_cookie(client, db):
    _janela.clear()
    h = {"user-agent": "Mozilla/5.0 (iPhone)"}
    r = client.post("/api/v", json={"t": "visita", "p": "/terapia-online/ansiedade", "r": "https://www.google.com/", "w": 390}, headers=h)
    assert r.status_code == 204
    assert "set-cookie" not in r.headers
    client.post("/api/v", json={"t": "visita", "p": "/terapia-online/ansiedade", "r": "https://www.google.com/", "w": 390}, headers=h)
    client.post("/api/v", json={"t": "evento", "e": "whatsapp", "p": "/terapia-online/ansiedade"}, headers=h)
    client.post("/api/v", json={"t": "evento", "e": "qualquer-coisa", "p": "/"}, headers=h)
    client.post("/api/v", json={"t": "visita", "p": "/"}, headers={"user-agent": "Googlebot/2.1"})
    db.expire_all()
    vs = db.query(Visita).all()
    visita = [v for v in vs if v.tipo == "visita"]
    assert len(visita) == 1 and visita[0].contagem == 2 and visita[0].origem == "google" and visita[0].dispositivo == "celular"
    assert [v.evento for v in vs if v.tipo == "evento"] == ["whatsapp"]


def test_painel_visitas(client, db):
    client.post("/api/v", json={"t": "visita", "p": "/guia/primeira-sessao-de-terapia", "r": "https://www.bing.com/", "w": 1200},
                headers={"user-agent": "Mozilla/5.0"})
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    r = client.get("/admin/visitas")
    assert r.status_code == 200
    assert "Busca do Bing" in r.text and "/guia/primeira-sessao-de-terapia" in r.text


def test_cadastro_como_conheceu(client):
    r = client.get("/cadastro")
    assert "Como conheceu a Rede Nexo" in r.text


def test_cadastro_grava_como_conheceu(client, db):
    from app.models import Usuario
    from tests.conftest import csrf_de
    token = csrf_de(client, "/cadastro")
    client.post("/cadastro", data={
        "csrf": token, "nome": "Bia", "email": "bia@exemplo.com", "whatsapp": "(31) 98888-7777", "cpf": "52998224725",
        "profissional": "guilhermesteves", "senha": "abc12345", "confirmar": "abc12345", "maior_idade": "1", "termos": "1",
        "como_conheceu": "Google"}, follow_redirects=False)
    assert db.query(Usuario).filter_by(email="bia@exemplo.com").one().como_conheceu == "Google"
