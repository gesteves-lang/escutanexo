from app.models import Artigo
from app.seed import semear


def test_texto_excluido_nao_volta_quando_o_site_reinicia(client, db):
    assert db.query(Artigo).count() > 0
    db.query(Artigo).delete()
    db.commit()
    semear(db)
    assert db.query(Artigo).count() == 0


def test_site_sem_textos_na_biblioteca(client, db):
    db.query(Artigo).delete()
    db.commit()
    assert client.get("/").status_code == 200
    r = client.get("/biblioteca")
    assert r.status_code == 200
    assert "Da biblioteca" not in client.get("/").text
