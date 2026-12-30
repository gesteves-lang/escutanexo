from app import whatsapp_conexao


class _R:
    def __init__(self, code=200, dados=None):
        self.status_code = code
        self._d = dados or {}

    def json(self):
        return self._d


def test_sessao_que_falhou_e_reiniciada(monkeypatch):
    chamadas = []
    monkeypatch.setattr(whatsapp_conexao, "base_da_linha", lambda linha: "http://waha")
    monkeypatch.setattr(whatsapp_conexao.httpx, "get", lambda url, **k: _R(200, {"status": "FAILED"}))
    monkeypatch.setattr(whatsapp_conexao.httpx, "post", lambda url, **k: chamadas.append(url) or _R(201))
    st = whatsapp_conexao.status("giselesteves")
    assert st["estado"] == "STARTING"
    assert chamadas and chamadas[0].endswith("/restart")


def test_sessao_presa_iniciando_e_refeita_para_dar_qr_novo(monkeypatch):
    posts, deletes = [], []
    monkeypatch.setattr(whatsapp_conexao, "base_da_linha", lambda linha: "http://waha")
    monkeypatch.setattr(whatsapp_conexao.httpx, "get", lambda url, **k: _R(200, {"status": "STARTING"}))
    monkeypatch.setattr(whatsapp_conexao.httpx, "post", lambda url, **k: posts.append(url) or _R(201))
    monkeypatch.setattr(whatsapp_conexao.httpx, "delete", lambda url, **k: deletes.append(url) or _R(200))
    whatsapp_conexao._iniciando_desde.clear()
    relogio = [1000.0]
    monkeypatch.setattr(whatsapp_conexao.time, "monotonic", lambda: relogio[0])
    whatsapp_conexao.status("giselesteves")
    assert not deletes  # acabou de começar: só espera
    relogio[0] += 200  # mais de 2 minutos iniciando: travou
    whatsapp_conexao.status("giselesteves")
    assert deletes == ["http://waha/api/sessions/default"]
    assert posts[-1] == "http://waha/api/sessions"


def test_botao_gerar_qr_novo(client, monkeypatch):
    from tests.conftest import csrf_de, entrar
    feitos = []
    monkeypatch.setattr(whatsapp_conexao, "status", lambda linha=None: {"estado": "STARTING", "qr": None, "numero": None, "erro": None})
    monkeypatch.setattr(whatsapp_conexao, "refazer", lambda linha=None: feitos.append(linha) or True)
    entrar(client, "contatogiselemiranda@gmail.com", "SenhaGi123")
    pagina = client.get("/admin/whatsapp?linha=giselesteves").text
    assert "Gerar um QR Code novo" in pagina
    token = csrf_de(client, "/admin/whatsapp?linha=giselesteves")
    client.post("/admin/whatsapp", data={"csrf": token, "acao": "novo_qr", "linha": "giselesteves"})
    assert feitos == ["giselesteves"]
