from tests.conftest import cadastrar, csrf_de, entrar, sair


PAGINAS = ["/", "/guilhermesteves", "/giselesteves", "/programas", "/programas/checkin", "/biblioteca",
           "/biblioteca/dizer-nao-tambem-e-cuidado", "/privacidade", "/termos", "/entrar", "/cadastro",
           "/esqueci-senha", "/robots.txt", "/sitemap.xml", "/saude"]


def test_paginas_publicas_abrem(client):
    for url in PAGINAS:
        assert client.get(url).status_code == 200, url


def test_perfis_tem_informacoes_corretas(client):
    g = client.get("/guilhermesteves").text
    assert "CRP 04/40972" in g and "PUC Minas" in g and "wa.me/5531998008712" in g
    gi = client.get("/giselesteves").text
    assert "Psicanalista" in gi and "mulheres" in gi and "wa.me/5531971967177" in gi
    assert "CRP" not in gi.split("<main")[1].split("</main>")[0].replace("CRP 04/40972", "")


def test_pagina_inexistente_404(client):
    assert client.get("/nao-existe").status_code == 404


def test_cadastro_e_login(client):
    r = cadastrar(client)
    assert r.status_code == 303 and r.headers["location"].startswith("/painel")
    assert "Olá, Ana" in client.get("/painel").text
    sair(client)
    assert client.get("/painel", follow_redirects=False).status_code == 303
    assert entrar(client, "ana@exemplo.com", "errada123").status_code == 400
    r = entrar(client, "ANA@exemplo.com", "abc12345")
    assert r.status_code == 303 and r.headers["location"] == "/painel"


def test_cadastro_valida_campos(client):
    assert cadastrar(client, cpf="11111111111").status_code == 400  # CPF inválido
    assert cadastrar(client, email="sem-arroba").status_code == 400
    assert cadastrar(client).status_code == 303
    sair(client)
    assert cadastrar(client).status_code == 400  # e-mail repetido


def test_formulario_sem_csrf_e_recusado(client):
    r = client.post("/entrar", data={"email": "x@y.com", "senha": "abc12345"})
    assert r.status_code == 400


def test_limite_de_tentativas_de_login(client):
    for _ in range(8):
        entrar(client, "ninguem@exemplo.com", "errada123")
    r = entrar(client, "ninguem@exemplo.com", "errada123")
    assert "Muitas tentativas" in r.text


def test_admin_entra_na_area_interna(client):
    r = entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    assert r.headers["location"] == "/admin"
    assert "Olá, Guilherme" in client.get("/admin").text


def test_paciente_nao_acessa_admin(client):
    cadastrar(client)
    assert client.get("/admin").status_code == 403


def test_trocar_senha_derruba_sessao_antiga(client):
    cadastrar(client)
    antigo = dict(client.cookies)
    token = csrf_de(client, "/conta")
    r = client.post("/conta", data={"csrf": token, "acao": "senha", "atual": "abc12345", "nova": "nova12345",
                                    "confirmar": "nova12345"}, follow_redirects=False)
    assert r.status_code == 303
    client.cookies.clear()
    for k, v in antigo.items():
        client.cookies.set(k, v)
    assert client.get("/painel", follow_redirects=False).status_code == 303  # sessão antiga caiu


def test_newsletter(client, db):
    from app.models import Newsletter
    token = csrf_de(client, "/")
    r = client.post("/newsletter", data={"csrf": token, "email": "leitor@exemplo.com", "consentimento": "1", "voltar": "/"},
                    follow_redirects=False)
    assert "news=ok" in r.headers["location"]
    r = client.post("/newsletter", data={"csrf": token, "email": "leitor2@exemplo.com", "voltar": "/"}, follow_redirects=False)
    assert "news=invalido" in r.headers["location"]  # sem consentimento
    assert db.query(Newsletter).count() == 1


def test_esqueci_senha_nao_revela_emails(client):
    token = csrf_de(client, "/esqueci-senha")
    r1 = client.post("/esqueci-senha", data={"csrf": token, "email": "nao@existe.com"})
    r2 = client.post("/esqueci-senha", data={"csrf": token, "email": "gesteves@escutanexo.com"})
    assert "Se este e-mail tiver conta" in r1.text and "Se este e-mail tiver conta" in r2.text


def test_link_de_acesso_cria_senha_e_entra(client, db):
    from app.models import Usuario
    from app.routers.conta import criar_link_acesso
    u = Usuario(nome="Paulo Importado", papel="paciente", whatsapp="5531900000000", origem="theravus")
    db.add(u)
    db.commit()
    link = criar_link_acesso(db, u, "senha")
    caminho = link.split("escutanexo.com")[1]
    pagina = client.get(caminho)
    assert "Olá, Paulo" in pagina.text and 'name="email"' in pagina.text
    token = csrf_de(client, caminho)
    r = client.post(caminho, data={"csrf": token, "email": "paulo@exemplo.com", "senha": "abc12345",
                                   "confirmar": "abc12345", "termos": "1"}, follow_redirects=False)
    assert r.status_code == 303
    assert client.get(caminho).status_code == 400  # uso único
    sair(client)
    assert entrar(client, "paulo@exemplo.com", "abc12345").status_code == 303


def test_entrar_por_link_no_email(client, db):
    from app.models import Usuario
    from app.routers.conta import criar_link_acesso
    u = db.query(Usuario).filter_by(email="gesteves@escutanexo.com").one()
    link = criar_link_acesso(db, u, "entrar", horas=2)
    r = client.get(link.split("escutanexo.com")[1], follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/admin"


def test_cpf_valido():
    from app.routers.conta import cpf_valido
    assert cpf_valido("529.982.247-25") and not cpf_valido("529.982.247-24") and not cpf_valido("000.000.000-00")


def test_paginas_privadas_nao_indexadas(client):
    cadastrar(client)
    r = client.get("/painel")
    assert r.headers.get("x-robots-tag") == "noindex" and r.headers.get("cache-control") == "no-store"


def test_aplicativo_instalavel(client):
    assert client.get("/manifest.webmanifest").json()["short_name"] == "Grupo Nexo"
    sw = client.get("/sw.js")
    assert sw.status_code == 200 and sw.headers["service-worker-allowed"] == "/"
    assert client.get("/offline").status_code == 200
    assert "Adicionar à Tela de Início" in client.get("/instalar").text
    assert 'rel="manifest"' in client.get("/").text
    for f in ("icone-192.png", "icone-512.png", "apple-touch-icon.png"):
        assert client.get(f"/static/img/{f}").status_code == 200


def test_paginas_de_temas_e_guias_para_o_google(client):
    import json, re
    from app.conteudo_temas import GUIAS, TEMAS
    assert len(TEMAS) >= 20
    hub = client.get("/terapia-online")
    assert hub.status_code == 200
    for t in TEMAS:
        r = client.get(f"/terapia-online/{t['slug']}")
        assert r.status_code == 200, t["slug"]
        assert f"<title>{t['title']}</title>" in r.text.replace("&amp;", "&")
        blocos = re.findall(r'<script type="application/ld\+json">(.*?)</script>', r.text, re.S)
        dados = json.loads(blocos[0])
        tipos = {g["@type"] for g in dados["@graph"]}
        assert {"WebPage", "BreadcrumbList", "FAQPage"} <= tipos
        assert f'href="/terapia-online/{t["slug"]}"' in hub.text
        # regras do CFP: sem promessas de cura
        texto = " ".join(t["intro"] + t["ajuda"] + [r for _, r in t["faq"]]).lower()
        for proibido in ("garantimos", "cura garantida", "resultado garantido", "100%"):
            assert proibido not in texto, (t["slug"], proibido)
    for g in GUIAS:
        r = client.get(f"/guia/{g['slug']}")
        assert r.status_code == 200
        json.loads(re.findall(r'<script type="application/ld\+json">(.*?)</script>', r.text, re.S)[0])
    assert client.get("/terapia-online/nao-existe").status_code == 404
    mapa = client.get("/sitemap.xml").text
    assert "/terapia-online/ansiedade" in mapa and "/guia/como-funciona-a-terapia-online" in mapa and "<lastmod>" in mapa
    inicio = client.get("/").text
    json.loads(re.findall(r'<script type="application/ld\+json">(.*?)</script>', inicio, re.S)[0])
    assert 'href="/terapia-online/terapia-de-casal"' in inicio
    for tema, quem in (("terapia-de-casal", "Guilherme"), ("maternidade", "Gisele")):
        assert quem in client.get(f"/terapia-online/{tema}").text
