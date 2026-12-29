import io

from PIL import Image

from app import textos
from tests.conftest import csrf_de, entrar


def _png():
    b = io.BytesIO()
    Image.new("RGB", (900, 600), (200, 30, 30)).save(b, "PNG")
    return b.getvalue()


def test_admin_troca_texto_e_volta_ao_original(client, db, tmp_path, monkeypatch):
    assert "Atendimento on-line no Brasil e exterior" in client.get("/").text
    entrar(client, "contatogiselemiranda@gmail.com", "SenhaGi123")
    token = csrf_de(client, "/admin/textos")
    r = client.post("/admin/textos", data={"csrf": token, "acao": "textos", "t.inicio.titulo": "Título novo\n<b>sem html</b>"},
                    follow_redirects=False)
    assert r.status_code == 303
    textos.limpar_cache()
    pagina = client.get("/").text
    assert "Título novo &lt;b&gt;sem html&lt;/b&gt;" in pagina  # texto curto vira uma linha e nunca vira código
    client.post("/admin/textos", data={"csrf": token, "acao": "textos", "t.inicio.titulo": ""})
    textos.limpar_cache()
    assert textos.texto_bruto("inicio.titulo") == textos.POR_CHAVE["inicio.titulo"].padrao


def test_admin_troca_foto(client, db, tmp_path, monkeypatch):
    monkeypatch.setattr(textos, "PASTA_MIDIA", tmp_path)
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin/textos")
    r = client.post("/admin/textos", data={"csrf": token, "acao": "foto", "foto": "guilherme"},
                    files={"arquivo": ("eu.png", _png(), "image/png")}, follow_redirects=False)
    assert r.status_code == 303
    textos.limpar_cache()
    url = textos.FOTO("guilherme")
    assert url.startswith("/midia/guilherme-")
    salva = Image.open(tmp_path / url.split("/")[-1])
    assert salva.size == (800, 1000)
    assert (tmp_path / url.split("/")[-1].replace(".webp", "-p.webp")).exists()
    assert url in client.get("/guilhermesteves").text
    client.post("/admin/textos", data={"csrf": token, "acao": "foto_original", "foto": "guilherme"})
    textos.limpar_cache()
    assert textos.FOTO("guilherme") == "/static/img/guilherme-foto-2026.webp"


def test_textos_novos_pedidos_em_09_12(client):
    assert "Terapia on-line para adultos e casais, por videochamada. Com Guilherme Esteves e Gisele Miranda Esteves." in client.get("/").text
    gi = client.get("/giselesteves").text
    assert "olhar com mais atenção para a própria história" in gi and "sem culpa" in gi
    gui = client.get("/guilhermesteves").text
    assert "articulando teoria, reflexão e prática clínica" in gui
    ag = client.get("/agendar").text
    assert "Por quem você quer ser atendido(a)?" in ag and "é rápido e fácil" in ag


def test_admin_edita_tema_com_perguntas_e_foto(client, db, tmp_path, monkeypatch):
    monkeypatch.setattr(textos, "PASTA_MIDIA", tmp_path)
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    token = csrf_de(client, "/admin/textos/tema/ansiedade")
    assert "Ansiedade" in client.get("/admin/textos/tema").text
    assert "Perguntas frequentes" in client.get("/admin/textos/tema/ansiedade").text
    assert client.get("/admin/textos/programa/biblioteca").status_code == 200
    r = client.post("/admin/textos/tema/ansiedade", data={
        "csrf": token, "acao": "textos",
        "h1": "Ansiedade: título novo",
        "intro": "Primeiro parágrafo novo.\n\nSegundo parágrafo novo.",
        "aparece": "Item A\nItem B",
        "faq.a0": "Pergunta nova?", "faq.b0": "Resposta nova.",
        "faq.a1": "", "faq.b1": "",
    }, follow_redirects=False)
    assert r.status_code == 303
    textos.limpar_cache()
    p = client.get("/terapia-online/ansiedade").text
    assert "Ansiedade: título novo" in p and "Segundo parágrafo novo." in p and "<li>Item B</li>" in p
    assert "Pergunta nova?" in p and "Terapia online funciona para ansiedade?" not in p
    assert "Ansiedade: título novo" in client.get("/busca?q=ansiedade").text
    # campo deixado em branco continua o original
    assert "Como a terapia trabalha" in p and "Nas sessões, você fala do jeito que der" in p
    client.post("/admin/textos/tema/ansiedade", data={"csrf": token, "acao": "foto"},
                files={"arquivo": ("f.png", _png(), "image/png")})
    textos.limpar_cache()
    t = textos.item("tema", "ansiedade")
    assert t["foto"].startswith("/midia/tema-ansiedade-") and Image.open(tmp_path / t["foto"].split("/")[-1]).size == (1200, 800)
    assert t["foto"] in client.get("/terapia-online/ansiedade").text
    assert t["foto_p"] in client.get("/terapia-online").text
    client.post("/admin/textos/tema/ansiedade", data={"csrf": token, "acao": "original"})
    client.post("/admin/textos/tema/ansiedade", data={"csrf": token, "acao": "foto_tirar"})
    textos.limpar_cache()
    t = textos.item("tema", "ansiedade")
    assert t["h1"] == "Terapia online para ansiedade" and not t["foto"] and not t["alterados"]


def test_admin_edita_programa_e_guia(client, db):
    entrar(client, "contatogiselemiranda@gmail.com", "SenhaGi123")
    token = csrf_de(client, "/admin/textos/programa/casais")
    client.post("/admin/textos/programa/casais", data={"csrf": token, "acao": "textos", "nome": "Espaço do casal",
                                                     "como": "Passo um\nPasso dois"})
    client.post("/admin/textos", data={"csrf": token, "acao": "textos", "t.programas.titulo": "Programas novos"})
    textos.limpar_cache()
    assert "Espaço do casal" in client.get("/admin").text  # menu lateral
    vitrine = client.get("/programas").text
    assert "Espaço do casal" in vitrine and "Programas novos" in vitrine
    g = client.get("/admin/textos/guia/como-saber-se-preciso-de-terapia").text
    assert "Partes do texto" in g
    client.post("/admin/textos/guia/como-saber-se-preciso-de-terapia", data={
        "csrf": token, "acao": "textos", "secoes.a0": "Parte nova", "secoes.b0": "Um.\n\nDois."})
    textos.limpar_cache()
    gp = client.get("/guia/como-saber-se-preciso-de-terapia").text
    assert "<h2>Parte nova</h2><p>Um.</p><p>Dois.</p>" in gp
    assert client.get("/admin/textos/qualquer").status_code == 404
