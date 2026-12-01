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
