import os
import re
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/teste.db"
os.environ["PASTA_DADOS"] = _tmp
os.environ["SENHA_INICIAL_GUILHERMESTEVES"] = "SenhaGui123"
os.environ["SENHA_INICIAL_GISELESTEVES"] = "SenhaGi123"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, SessionLocal, engine
from app.main import app
from app.security import limite_formularios, limite_login


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    limite_login.limpar()
    limite_formularios.limpar()
    from app import ajustes
    ajustes.limpar_cache()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db():
    with SessionLocal() as s:
        yield s


def csrf_de(client, url="/entrar"):
    r = client.get(url)
    m = re.search(r'name="csrf" value="([^"]+)"', r.text)
    assert m, f"sem csrf em {url}"
    return m.group(1)


def entrar(client, email, senha):
    token = csrf_de(client, "/entrar")
    return client.post("/entrar", data={"csrf": token, "email": email, "senha": senha}, follow_redirects=False)


def cadastrar(client, email="ana@exemplo.com", nome="Ana Teste", profissional="guilhermesteves", cpf="52998224725"):
    token = csrf_de(client, "/cadastro")
    return client.post("/cadastro", data={
        "csrf": token, "nome": nome, "email": email, "whatsapp": "(31) 98888-7777", "cpf": cpf,
        "profissional": profissional, "senha": "abc12345", "confirmar": "abc12345", "maior_idade": "1", "termos": "1",
    }, follow_redirects=False)


def sair(client):
    token = csrf_de(client, "/")
    client.post("/sair", data={"csrf": token})
    client.cookies.clear()
