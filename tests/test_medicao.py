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
    assert "Como conheceu o Grupo Nexo" in r.text


def test_cadastro_grava_como_conheceu(client, db):
    from app.models import Usuario
    from tests.conftest import csrf_de
    token = csrf_de(client, "/cadastro")
    client.post("/cadastro", data={
        "csrf": token, "nome": "Bia", "email": "bia@exemplo.com", "whatsapp": "(31) 98888-7777", "cpf": "52998224725",
        "profissional": "guilhermesteves", "senha": "abc12345", "confirmar": "abc12345", "maior_idade": "1", "termos": "1",
        "como_conheceu": "Google"}, follow_redirects=False)
    assert db.query(Usuario).filter_by(email="bia@exemplo.com").one().como_conheceu == "Google"


def test_selo_doctoralia_na_home_e_perfil(client):
    r = client.get("/")
    assert "102 avaliações" in r.text and "doctoralia.com.br/perfil/guilherme-esteves" in r.text
    assert "102 avaliações" in client.get("/guilhermesteves").text
    assert "aggregateRating" not in r.text


def test_tags_coladas_em_ajustes(client, db):
    from app import ajustes
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    from tests.conftest import csrf_de
    token = csrf_de(client, "/admin/ajustes")
    r = client.post("/admin/ajustes", data={"csrf": token, "acao": "tags", "tag_ga4": "G-ABC123XYZ", "tag_ads": "AW-1234567",
                                            "tag_ads_whatsapp": "abcDEF_1", "tag_meta": "123456789012345"}, follow_redirects=False)
    assert r.status_code == 303
    ajustes.limpar_cache()
    html = client.get("/").text
    assert "G-ABC123XYZ" in html and "AW-1234567" in html and "fbq('init','123456789012345')" in html
    r = client.post("/admin/ajustes", data={"csrf": token, "acao": "tags", "tag_ga4": "<script>"}, follow_redirects=False)
    assert r.status_code == 400


def test_trechos_so_na_pagina_da_gisele(client):
    assert "me senti acolhida" in client.get("/giselesteves").text
    assert "Avaliações no Google</h2>" not in client.get("/guilhermesteves").text


def test_nota_com_responsavel_financeiro():
    from datetime import date
    from types import SimpleNamespace
    from app.nota_fiscal import dados_nota
    p = SimpleNamespace(nome="Lia Teste", cpf="", email="lia@x.com", resp_nome="Marta Teste", resp_parentesco="mãe",
                        resp_cpf="52998224725", resp_email="", profissional=SimpleNamespace(slug="guilhermesteves"))
    nf = dados_nota(SimpleNamespace(paciente=p, referencia="", data=date(2026, 12, 1)))
    assert nf["tomador"] == "Marta Teste" and nf["cpf"] == "529.982.247-25"
    assert "prestado a Lia Teste" in nf["descricao"] and "pago por Marta Teste (mãe), responsável financeiro" in nf["descricao"]
