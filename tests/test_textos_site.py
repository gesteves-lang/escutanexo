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
    entrar(client, "giselesteves@escutanexo.com", "SenhaGi123")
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
