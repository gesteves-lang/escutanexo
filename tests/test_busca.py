from app.models import Visita


def test_busca_por_sinonimo_e_sem_acento(client):
    r = client.get("/busca?q=nao consigo dormir")
    assert r.status_code == 200 and "/terapia-online/insonia" in r.text
    assert "/terapia-online/fim-de-relacionamento" in client.get("/busca?q=separação").text
    assert "/terapia-online/ciume-e-inseguranca" in client.get("/busca?q=ciumes").text
    assert "noindex" in r.text


def test_busca_com_risco_mostra_cvv_e_nao_guarda_termo(client, db):
    r = client.get("/busca?q=quero me matar")
    assert "188" in r.text and "cvv.org.br" in r.text
    db.expire_all()
    assert db.query(Visita).filter_by(tipo="busca").count() == 0


def test_busca_conta_termo_generico_e_nao_guarda_numeros(client, db):
    client.get("/busca?q=ansiedade")
    client.get("/busca?q=ansiedade")
    client.get("/busca?q=meu telefone 31999998888")
    db.expire_all()
    vs = db.query(Visita).filter_by(tipo="busca").all()
    assert len(vs) == 1 and vs[0].caminho == "ansiedade" and vs[0].contagem == 2


def test_lupa_no_menu_e_searchaction(client):
    html = client.get("/").text
    assert 'href="/busca"' in html and "SearchAction" in html


def test_ebook_da_gisele_na_biblioteca(client):
    r = client.get("/biblioteca")
    assert "Manual das emoções" in r.text and "e-book grátis" in r.text
    a = client.get("/biblioteca/manual-das-emocoes")
    assert a.status_code == 200 and "/static/ebooks/manual-das-emocoes-gisele-miranda.pdf" in a.text and '"Book"' in a.text
    assert client.get("/static/ebooks/manual-das-emocoes-gisele-miranda.pdf").status_code == 200
    assert "manual-das-emocoes" in client.get("/busca?q=emoções").text
