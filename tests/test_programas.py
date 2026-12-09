import re
from datetime import timedelta

from app.conteudo import CASAIS, QUESTIONARIO_CARREIRA, TRILHAS
from app.ia import tem_sinal_de_risco
from app.models import DesafioProgresso, EntradaDiario, Habito, HabitoRegistro, RespostaPrograma, Usuario
from tests.conftest import cadastrar, csrf_de, sair


def test_visitante_usa_programas_sem_conta(client):
    urls = ["/app/meescuto", "/app/habitos", "/app/habilidades", "/app/casais", "/app/carreira",
            "/app/mentoria", "/app/biblioteca"]
    urls += [f"/app/habilidades/{t}/{v['licoes'][0]['id']}" for t, v in TRILHAS.items()]
    urls += [f"/app/casais/{c['id']}" for c in CASAIS]
    for url in urls:
        r = client.get(url, follow_redirects=False)
        assert r.status_code == 200, url
        assert "Você está usando sem conta" in r.text, url
    # o que é pessoal continua exigindo conta
    for url in ["/painel", "/minhas-sessoes", "/conta", "/app/meescuto/1"]:
        r = client.get(url, follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"].startswith("/entrar"), url
    # agendar: o visitante vê os profissionais sem conta; a conta só é pedida ao confirmar o horário
    assert client.get("/agendar", follow_redirects=False).status_code == 200


def test_visitante_escreve_cria_conta_e_guarda(client, db):
    token = csrf_de(client, "/app/meescuto")
    r = client.post("/app/meescuto", data={"csrf": token, "conteudo": "Escrevi antes de ter conta.", "emocao": "calma"},
                    follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/cadastro?proximo=/app/meescuto&guardar=1")
    assert db.query(EntradaDiario).count() == 0
    pagina = client.get(r.headers["location"]).text
    assert "Para guardar o que você preencheu" in pagina and 'name="proximo" value="/app/meescuto"' in pagina
    token = csrf_de(client, "/cadastro")
    r = client.post("/cadastro", data={"csrf": token, "nome": "Ana Exemplo", "email": "ana@exemplo.com",
                                       "whatsapp": "31988887777", "senha": "abc12345", "confirmar": "abc12345",
                                       "maior_idade": "1", "termos": "1", "proximo": "/app/meescuto"},
                    follow_redirects=False)
    assert r.headers["location"] == "/app/meescuto"
    pagina = client.get("/app/meescuto").text
    assert "Quer guardar agora?" in pagina and "Escrevi antes de ter conta." in pagina
    token = csrf_de(client, "/app/checkin")
    client.post("/app/meescuto", data={"csrf": token, "conteudo": "Escrevi antes de ter conta.", "emocao": "calma"})
    assert db.query(EntradaDiario).one().conteudo == "Escrevi antes de ter conta."
    # o rascunho foi apagado e não aparece de novo
    from app.models import Rascunho
    assert db.query(Rascunho).count() == 0
    assert "Quer guardar agora?" not in client.get("/app/meescuto").text


def test_visitante_nao_ve_texto_exclusivo(client, db):
    from app.models import Artigo
    db.add(Artigo(titulo="Só para pacientes", slug="so-pacientes", resumo="", corpo="x", tema="geral",
                  publicado=True, publico=False))
    db.commit()
    assert "Só para pacientes" not in client.get("/app/biblioteca").text
    cadastrar(client)
    assert "Só para pacientes" in client.get("/app/biblioteca").text


def test_redirecionamento_seguro(client):
    r = client.get("/entrar?proximo=/%5Cexemplo.com", follow_redirects=False)
    assert r.status_code == 200
    cadastrar(client)
    r = client.get("/entrar?proximo=/%5Cexemplo.com", follow_redirects=False)
    assert r.headers["location"] in ("/painel", "/admin")


def test_todas_as_abas_abrem_para_o_paciente(client):
    cadastrar(client)
    urls = ["/painel", "/agendar", "/minhas-sessoes", "/conta", "/app/meescuto", "/app/checkin", "/app/habitos",
            "/app/habilidades", "/app/casais", "/app/carreira", "/app/mentoria", "/app/biblioteca"]
    urls += [f"/app/habilidades/{t}/{l['id']}" for t, v in TRILHAS.items() for l in v["licoes"]]
    urls += [f"/app/habilidades/{t}/{v['licoes'][0]['id']}?direto=1" for t, v in TRILHAS.items()]
    urls += [f"/app/casais/{c['id']}" for c in CASAIS]
    for url in urls:
        r = client.get(url)
        assert r.status_code == 200, url
        assert "Traceback" not in r.text


def test_diario_salva_e_mostra(client, db):
    cadastrar(client)
    token = csrf_de(client, "/app/meescuto")
    r = client.post("/app/meescuto", data={"csrf": token, "conteudo": "Hoje a reunião me deixou inquieta.",
                                           "emocao": "ansiedade", "intensidade": "4"})
    assert r.status_code == 200 and "reunião me deixou inquieta" in r.text
    e = db.query(EntradaDiario).one()
    assert e.compartilhar is False and e.alerta_risco is False
    assert "reunião" in client.get("/app/meescuto").text


def test_diario_vazio_nao_salva(client, db):
    cadastrar(client)
    token = csrf_de(client, "/app/meescuto")
    client.post("/app/meescuto", data={"csrf": token, "conteudo": "   "})
    assert db.query(EntradaDiario).count() == 0


def test_diario_de_outra_pessoa_nao_abre(client, db):
    cadastrar(client)
    token = csrf_de(client, "/app/meescuto")
    client.post("/app/meescuto", data={"csrf": token, "conteudo": "Só meu"})
    eid = db.query(EntradaDiario).one().id
    sair(client)
    cadastrar(client, email="outra@exemplo.com", nome="Outra Pessoa")
    assert client.get(f"/app/meescuto/{eid}").status_code == 404
    token = csrf_de(client, "/app/meescuto")
    assert client.post(f"/app/meescuto/{eid}/compartilhar", data={"csrf": token}).status_code == 404


def test_compartilhar_depois(client, db):
    cadastrar(client)
    token = csrf_de(client, "/app/meescuto")
    client.post("/app/meescuto", data={"csrf": token, "conteudo": "Levar para a sessão"})
    e = db.query(EntradaDiario).one()
    client.post(f"/app/meescuto/{e.id}/compartilhar", data={"csrf": token, "valor": "1"})
    db.refresh(e)
    assert e.compartilhar is True
    client.post(f"/app/meescuto/{e.id}/compartilhar", data={"csrf": token, "valor": "0"})
    db.refresh(e)
    assert e.compartilhar is False


def test_detector_de_risco():
    sim = ["quero morrer", "Penso em suicídio", "vou me matar", "não aguento mais viver", "quero me cortar",
           "ele me bateu ontem", "tenho medo dele me machucar"]
    nao = ["morri de rir no trabalho", "matei a saudade da minha mãe", "a reunião foi difícil", "cortei o cabelo"]
    for t in sim:
        assert tem_sinal_de_risco(t), t
    for t in nao:
        assert not tem_sinal_de_risco(t), t


def test_risco_mostra_contatos_sem_ia(client, db):
    cadastrar(client)
    token = csrf_de(client, "/app/meescuto")
    r = client.post("/app/meescuto", data={"csrf": token, "conteudo": "não aguento mais viver"})
    assert "188" in r.text and "192" in r.text
    assert db.query(EntradaDiario).one().alerta_risco is True


def test_checkin_saiu_e_diario_tem_escala_de_0_a_10(client, db):
    cadastrar(client)
    assert client.get("/app/checkin", follow_redirects=False).headers["location"] == "/app/meescuto"
    assert client.get("/programas/checkin", follow_redirects=False).status_code == 301
    pagina = client.get("/app/meescuto").text
    assert "Como você está se sentindo?" in pagina and "O que sentiu no corpo?" in pagina
    assert "Compartilhar registro com meu terapeuta" in pagina and 'value="10"' in pagina and 'value="0"' in pagina
    token = csrf_de(client, "/app/meescuto")
    client.post("/app/meescuto", data={"csrf": token, "emocao": "alegria", "intensidade": "8", "conteudo": "Um dia bom."})
    e = db.query(EntradaDiario).one()
    assert e.intensidade == 8 and e.escala == 10
    assert "(8/10)" in client.get("/app/meescuto").text
    assert "Alegria" in client.get("/painel").text


def test_habitos_e_desafios(client, db):
    cadastrar(client)
    token = csrf_de(client, "/app/habitos")
    client.post("/app/habitos", data={"csrf": token, "acao": "novo", "nome": "Caminhar 20 minutos"})
    h = db.query(Habito).one()
    client.post("/app/habitos", data={"csrf": token, "acao": "marcar", "habito_id": h.id})
    assert db.query(HabitoRegistro).count() == 1
    client.post("/app/habitos", data={"csrf": token, "acao": "marcar", "habito_id": h.id})
    assert db.query(HabitoRegistro).count() == 0  # desmarca
    from datetime import date
    antigo = (date.today() - timedelta(days=30)).isoformat()
    assert client.post("/app/habitos", data={"csrf": token, "acao": "marcar", "habito_id": h.id, "dia": antigo}).status_code == 400
    client.post("/app/habitos", data={"csrf": token, "acao": "desafio", "desafio": "caminhada-7", "dia": "1"})
    client.post("/app/habitos", data={"csrf": token, "acao": "desafio", "desafio": "caminhada-7", "dia": "1"})
    assert db.query(DesafioProgresso).count() == 1
    assert client.post("/app/habitos", data={"csrf": token, "acao": "desafio", "desafio": "caminhada-7", "dia": "99"}).status_code == 400


def test_licao_e_casal_salvam_respostas(client, db):
    cadastrar(client)
    t, licao = "resiliencia", TRILHAS["resiliencia"]["licoes"][0]
    token = csrf_de(client, f"/app/habilidades/{t}/{licao['id']}")
    client.post(f"/app/habilidades/{t}/{licao['id']}", data={"csrf": token, "r0": "Prazo do projeto", "r1": "7"})
    ex = CASAIS[0]
    client.post(f"/app/casais/{ex['id']}", data={"csrf": token, "r0": "Uma resposta", "compartilhar": "1"})
    programas = {r.programa: r.compartilhar for r in db.query(RespostaPrograma)}
    assert programas == {"habilidades": False, "casais": True}
    assert "Prazo do projeto" in client.get(f"/app/habilidades/{t}/{licao['id']}").text


def test_modo_linguagem_direta(client):
    cadastrar(client)
    licao = TRILHAS["resiliencia"]["licoes"][0]
    r = client.get(f"/app/habilidades/resiliencia/{licao['id']}?direto=1")
    assert licao["direto"][:30] in r.text


def test_carreira_calcula_resultado(client, db):
    cadastrar(client)
    token = csrf_de(client, "/app/carreira")
    dados = {"csrf": token}
    for i, (area, _) in enumerate(QUESTIONARIO_CARREIRA):
        dados[f"q{i}"] = "4" if area == "pratica" else "0"
    r = client.post("/app/carreira", data=dados)
    assert r.status_code == 200
    import json
    res = json.loads(db.query(RespostaPrograma).one().dados)
    assert max(res["pontos"], key=res["pontos"].get) == "pratica"
    # incompleto não salva
    client.post("/app/carreira", data={"csrf": token, "q0": "3"})
    assert db.query(RespostaPrograma).count() == 1


def test_mentoria_roda_metas_revisao(client, db):
    cadastrar(client)
    token = csrf_de(client, "/app/mentoria")
    client.post("/app/mentoria", data={"csrf": token, "acao": "roda", "saude": "7", "trabalho": "15"})
    client.post("/app/mentoria", data={"csrf": token, "acao": "metas", "meta0": "Dormir melhor", "passo0": "Celular fora do quarto"})
    client.post("/app/mentoria", data={"csrf": token, "acao": "revisao", "r0": "Consegui caminhar"})
    import json
    itens = {r.item: json.loads(r.dados) for r in db.query(RespostaPrograma)}
    assert itens["roda"]["saude"] == 7 and itens["roda"]["trabalho"] == 10
    assert itens["metas"]["metas"][0]["meta"] == "Dormir melhor"
    assert "Dormir melhor" in client.get("/app/mentoria").text


def test_visitante_em_risco_ve_contatos_na_hora(client):
    token = csrf_de(client, "/app/meescuto")
    r = client.post("/app/meescuto", data={"csrf": token, "conteudo": "não aguento mais viver"}, follow_redirects=False)
    assert r.status_code == 200 and "188" in r.text and "192" in r.text and "Isso pode esperar" in r.text


def test_pagina_publica_do_programa_tem_detalhes_e_biblioteca_redireciona(client):
    r = client.get("/programas/casais")
    assert r.status_code == 200 and "Para quem é" in r.text and "/terapia-online/terapia-de-casal" in r.text
    r = client.get("/programas/biblioteca", follow_redirects=False)
    assert r.status_code == 301 and r.headers["location"] == "/biblioteca"
    assert "/programas/biblioteca<" not in client.get("/sitemap.xml").text
