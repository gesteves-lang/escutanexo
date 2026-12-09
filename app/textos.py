"""Textos e fotos do site que o Guilherme e a Gisele trocam pela administração ("Textos e fotos do site").

Cada texto tem uma chave, a página onde aparece, um rótulo (o que a pessoa vê no admin) e o texto original.
Nos modelos: {{ T('inicio.titulo') }}. Fotos: {{ FOTO('inicio_dupla') }} devolve o endereço da foto atual.
O que for alterado fica guardado no banco (tabela de ajustes, chaves "texto.*" e "foto.*");
"Voltar ao original" apaga a alteração. As fotos enviadas ficam na pasta de dados do servidor (/data/midia).
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path

from markupsafe import Markup, escape



@dataclass(frozen=True)
class Texto:
    chave: str
    pagina: str
    rotulo: str
    padrao: str
    longo: bool = False


def _t(chave, pagina, rotulo, padrao, longo=False):
    return Texto(chave, pagina, rotulo, padrao, longo)


INICIO, GUI, GI, AGENDA, RODAPE = "Página inicial", "Página do Guilherme", "Página da Gisele", "Agendamento", "Rodapé (todas as páginas)"
TEMAS_PG, PROG_PG = "Página de temas", "Página de programas"

TEXTOS: list[Texto] = [
    # Página inicial
    _t("inicio.etiqueta", INICIO, "Etiqueta acima do título", "Atendimento on-line no Brasil e exterior"),
    _t("inicio.titulo", INICIO, "Título principal", "Um lugar para falar do que se repete nas suas relações."),
    _t("inicio.texto", INICIO, "Texto abaixo do título",
       "Terapia on-line para adultos e casais, por videochamada. Com Guilherme Esteves e Gisele Miranda Esteves.", True),
    _t("inicio.botao1", INICIO, "Botão principal", "Ver horários livres"),
    _t("inicio.botao2", INICIO, "Segundo botão", "Conheça quem atende"),
    _t("inicio.quem.titulo", INICIO, "\"Quem atende\": título", "Quem atende"),
    _t("inicio.quem.texto", INICIO, "\"Quem atende\": texto", "Cada profissional tem sua agenda e cuida dos próprios pacientes.", True),
    _t("inicio.temas.titulo", INICIO, "Temas: título", "O que traz as pessoas à terapia"),
    _t("inicio.temas.texto", INICIO, "Temas: texto",
       "O Guilherme e a Gisele atendem adultos e casais; a Gisele tem um olhar especial para as mulheres. "
       "Estes são alguns dos motivos mais comuns; toque para saber mais.", True),
    _t("inicio.como.titulo", INICIO, "\"Como funciona\": título", "Como funciona"),
    _t("inicio.como.p1t", INICIO, "Passo 1: título", "Crie sua conta"),
    _t("inicio.como.p1", INICIO, "Passo 1: texto", "Com seu e-mail, em menos de um minuto.", True),
    _t("inicio.como.p2t", INICIO, "Passo 2: título", "Marque a primeira sessão"),
    _t("inicio.como.p2", INICIO, "Passo 2: texto",
       "Uma sessão para nos conhecermos. Depois dela, combinamos o seu horário fixo, semanal ou quinzenal.", True),
    _t("inicio.como.p3t", INICIO, "Passo 3: título", "Receba os lembretes"),
    _t("inicio.como.p3", INICIO, "Passo 3: texto",
       "Um dia antes, um lembrete com a data e a hora. Trinta minutos antes, o link da videochamada. Pelo WhatsApp e pelo e-mail.", True),
    _t("inicio.como.p4t", INICIO, "Passo 4: título", "Entre na sessão"),
    _t("inicio.como.p4", INICIO, "Passo 4: texto", "De um lugar reservado, pelo celular ou computador. Sessões de 50 minutos.", True),
    _t("inicio.programas.titulo", INICIO, "Programas: título", "Programas entre as sessões"),
    _t("inicio.programas.texto", INICIO, "Programas: texto",
       "Ferramentas discretas para você escrever, registrar e pensar sobre si. Não substituem a sessão: acompanham o caminho.", True),
    _t("inicio.chamada.titulo", INICIO, "Faixa final: título", "Pronto para começar?"),
    _t("inicio.chamada.texto", INICIO, "Faixa final: texto",
       "Veja os horários livres e marque a primeira sessão pelo site. Prefere conversar antes, ou saber os valores? "
       "Fale pelo WhatsApp de cada profissional.", True),

    # Página do Guilherme
    _t("gui.chamada", GUI, "Texto abaixo do nome", "Terapia on-line para adultos e casais, por videochamada, no Brasil e no exterior.", True),
    _t("gui.sobre1", GUI, "Sobre o meu trabalho: 1º parágrafo",
       "A terapia é um espaço para falar do que se repete nas relações, dos conflitos de casal, da ansiedade, do luto e das "
       "escolhas, a partir das suas próprias palavras e no seu tempo.", True),
    _t("gui.sobre2", GUI, "Sobre o meu trabalho: 2º parágrafo",
       "Meu trabalho tem orientação psicanalítica lacaniana, com atenção especial à linguagem: à palavra que cada pessoa "
       "escolhe e ao sentido que ela tem na sua história.", True),
    _t("gui.sobre3", GUI, "Sobre o meu trabalho: 3º parágrafo",
       "Atendo desde 2020, com base em Belo Horizonte. Também ofereço supervisão clínica e ensino de psicanálise.", True),
    _t("gui.at1t", GUI, "Atendimento 1: título", "Terapia individual"),
    _t("gui.at1", GUI, "Atendimento 1: descrição",
       "Um espaço de escuta e acolhimento para compreender suas emoções, elaborar experiências, reconhecer padrões e "
       "encontrar novas formas de lidar com os desafios da vida.", True),
    _t("gui.at2t", GUI, "Atendimento 2: título", "Terapia de casal"),
    _t("gui.at2", GUI, "Atendimento 2: descrição",
       "Para casais que desejam compreender os conflitos, identificar padrões que se repetem e melhorar a comunicação. "
       "Um espaço em que ambos podem expressar suas perspectivas e construir novas possibilidades para a relação.", True),
    _t("gui.at3t", GUI, "Atendimento 3: título", "Supervisão clínica"),
    _t("gui.at3", GUI, "Atendimento 3: descrição",
       "Um espaço de troca e reflexão para profissionais que desejam aprofundar a compreensão dos casos clínicos, refletir "
       "sobre suas intervenções e desenvolver sua prática profissional.", True),
    _t("gui.at4t", GUI, "Atendimento 4: título", "Ensino de psicanálise"),
    _t("gui.at4", GUI, "Atendimento 4: descrição",
       "Aulas e grupos de estudo voltados ao aprofundamento dos conceitos psicanalíticos, articulando teoria, reflexão e "
       "prática clínica.", True),

    # Página da Gisele
    _t("gi.chamada", GI, "Texto abaixo do nome",
       "Atendimento psicanalítico on-line para adultos e casais, com foco em mulheres, por videochamada, no Brasil e no exterior.", True),
    _t("gi.sobre1", GI, "Sobre o meu trabalho: 1º parágrafo",
       "Atendo adultos e casais, com um foco especial nas mulheres, e uma escuta voltada a autoconhecimento, autoestima, "
       "limites, escolhas e relacionamentos.", True),
    _t("gi.sobre2", GI, "Sobre o meu trabalho: 2º parágrafo",
       "A análise é um espaço para escutar a própria história com calma, a partir das suas palavras e no seu tempo, sem julgamento.", True),
    _t("gi.at1t", GI, "Atendimento 1: título", "Análise para mulheres"),
    _t("gi.at1", GI, "Atendimento 1: descrição",
       "Um espaço de escuta e acolhimento para compreender suas emoções, reconhecer suas necessidades e olhar com mais "
       "atenção para a própria história.", True),
    _t("gi.at2t", GI, "Atendimento 2: título", "Autoestima e limites"),
    _t("gi.at2", GI, "Atendimento 2: descrição",
       "Para mulheres que desejam fortalecer a autoestima, reconhecer seu próprio valor e aprender a estabelecer limites "
       "sem culpa, respeitando suas necessidades e sentimentos.", True),
    _t("gi.at3t", GI, "Atendimento 3: título", "Relacionamentos"),
    _t("gi.at3", GI, "Atendimento 3: descrição",
       "Um espaço para compreender seus vínculos, identificar padrões que se repetem e refletir sobre suas escolhas, "
       "expectativas e formas de se relacionar.", True),
    _t("gi.at4t", GI, "Atendimento 4: título", "Casais"),
    _t("gi.at4", GI, "Atendimento 4: descrição",
       "Para compreender os conflitos, melhorar a comunicação e reconhecer os padrões que interferem na relação, "
       "construindo novas possibilidades de diálogo e convivência.", True),

    # Agendamento
    _t("agenda.aviso", AGENDA, "Aviso para quem ainda não tem conta",
       "Veja os horários livres à vontade. Para agendar, crie sua conta em menos de um minuto, é rápido e fácil.", True),
    _t("agenda.titulo", AGENDA, "Título da escolha do profissional", "Por quem você quer ser atendido(a)?"),
    _t("agenda.subtitulo", AGENDA, "Texto abaixo do título", "Depois você escolhe o dia e a hora."),
    _t("agenda.ajuda.titulo", AGENDA, "Caixa de ajuda: título", "Não sabe com quem marcar?"),
    _t("agenda.ajuda.texto", AGENDA, "Caixa de ajuda: texto",
       "Os dois atendem adultos e casais, por videochamada. O Guilherme é psicólogo e psicanalista; a Gisele é psicanalista, "
       "com um foco especial no atendimento de mulheres. Se ficar em dúvida, mande uma mensagem que a gente ajuda a escolher.", True),

    # Página de temas e partes iguais em todas as páginas de tema
    _t("temas.etiqueta", TEMAS_PG, "Etiqueta acima do título", "Atendimento on-line · adultos e casais"),
    _t("temas.titulo", TEMAS_PG, "Título", "Terapia on-line para o que você estiver vivendo"),
    _t("temas.texto", TEMAS_PG, "Texto abaixo da busca",
       "Atendemos adultos em todas as demandas de terapia. Abaixo estão os motivos mais comuns que levam as pessoas a "
       "procurar ajuda. Se o seu não estiver aqui, ele também cabe numa sessão.", True),
    _t("temas.guias.titulo", TEMAS_PG, "Título da parte dos guias", "Dúvidas de quem está começando"),
    _t("temas.pagina.quem", TEMAS_PG, "Em cada tema: texto de \"Quem atende\"",
       "Atendimento 100% on-line, por videochamada, para adultos no Brasil e no exterior.", True),
    _t("temas.pagina.chamada.titulo", TEMAS_PG, "Em cada tema: faixa final, título", "Quer conversar sobre isso?"),
    _t("temas.pagina.chamada.texto", TEMAS_PG, "Em cada tema: faixa final, texto",
       "A primeira sessão é para nos conhecermos. Valores e horários são combinados antes de começar.", True),

    # Página de programas e partes iguais em todas as páginas de programa
    _t("programas.etiqueta", PROG_PG, "Etiqueta acima do título", "Para usar entre as sessões"),
    _t("programas.titulo", PROG_PG, "Título", "Programas de autoconhecimento"),
    _t("programas.texto", PROG_PG, "Texto abaixo do título",
       "Cada programa é uma ferramenta simples para registrar, escrever e pensar sobre você. Seus registros são privados: "
       "só você vê, a não ser que escolha compartilhar com seu/sua profissional.", True),
    _t("programas.importante", PROG_PG, "Caixa \"Importante\"",
       "Os programas não são terapia, não fazem diagnóstico e não substituem o atendimento com um profissional. "
       "Em crise, ligue 188 (CVV, 24h, gratuito) ou 192 (SAMU).", True),
    _t("programas.cartao1t", PROG_PG, "Em cada programa: 1º quadro, título", "Privado"),
    _t("programas.cartao1", PROG_PG, "Em cada programa: 1º quadro, texto",
       "O que você escreve fica só com você. Você decide, registro por registro, se quer compartilhar com seu/sua profissional.", True),
    _t("programas.cartao2t", PROG_PG, "Em cada programa: 2º quadro, título", "No seu ritmo"),
    _t("programas.cartao2", PROG_PG, "Em cada programa: 2º quadro, texto", "Sem metas obrigatórias, sem pontuação. Use quando fizer sentido.", True),
    _t("programas.cartao3t", PROG_PG, "Em cada programa: 3º quadro, título", "Junto com a terapia"),
    _t("programas.cartao3", PROG_PG, "Em cada programa: 3º quadro, texto",
       "Os programas ajudam a levar temas para a sessão. Não substituem o atendimento.", True),
    _t("programas.chamada.titulo", PROG_PG, "Em cada programa: faixa final, título", "Quer conversar com alguém sobre isso?"),
    _t("programas.chamada.texto", PROG_PG, "Em cada programa: faixa final, texto",
       "Os programas são um apoio entre as sessões. A terapia on-line com Guilherme ou Gisele é o lugar para aprofundar.", True),

    # Rodapé
    _t("rodape.texto", RODAPE, "Texto do rodapé",
       "Terapia on-line para adultos e casais, no Brasil e no exterior, com base em Belo Horizonte.", True),
]
POR_CHAVE = {t.chave: t for t in TEXTOS}


@dataclass(frozen=True)
class Foto:
    chave: str
    rotulo: str
    padrao: str  # arquivo em /static/img
    largura: int
    altura: int


FOTOS: list[Foto] = [
    Foto("inicio_dupla", "Página inicial: foto do topo (vocês dois)", "inicio-dupla.webp", 1400, 1120),
    Foto("casal", "Página inicial: foto de \"Como funciona\" (terapia de casal)", "casal-2026.webp", 1400, 900),
    Foto("guilherme", "Foto do Guilherme (página dele e cartões)", "guilherme-foto-2026.webp", 800, 1000),
    Foto("gisele", "Foto da Gisele (página dela e cartões)", "gisele-foto-2026.webp", 800, 1000),
    Foto("temas_topo", "Página de temas: foto do topo (opcional)", "", 1200, 800),
    Foto("programas_topo", "Página de programas: foto do topo (opcional)", "", 1200, 800),
]
FOTOS_POR_CHAVE = {f.chave: f for f in FOTOS}

PASTA_MIDIA = Path(os.environ.get("PASTA_DADOS", "/data")) / "midia"

_cache: tuple[float, dict[str, str]] = (0.0, {})
VALIDADE = 30


def _alterados() -> dict[str, str]:
    """Tudo o que foi alterado no admin (uma consulta só, guardada por 30 s)."""
    global _cache
    agora = time.monotonic()
    if agora - _cache[0] < VALIDADE:
        return _cache[1]
    from sqlalchemy import or_, select

    from app.database import SessionLocal
    from app.models import Ajuste
    try:
        with SessionLocal() as db:
            valores = {a.chave: a.valor for a in db.scalars(select(Ajuste).where(
                or_(Ajuste.chave.like("texto.%"), Ajuste.chave.like("foto.%")))) if a.valor}
    except Exception:
        valores = {}
    _cache = (agora, valores)
    return valores


def limpar_cache() -> None:
    global _cache
    _cache = (0.0, {})


def texto_bruto(chave: str) -> str:
    t = POR_CHAVE[chave]
    return _alterados().get("texto." + chave) or t.padrao


def T(chave: str) -> Markup:
    """Texto para a página: escapado, com as quebras de linha mantidas."""
    return Markup("<br>".join(str(escape(linha)) for linha in texto_bruto(chave).split("\n")))


def FOTO(chave: str, pequena: bool = False) -> str:
    f = FOTOS_POR_CHAVE[chave]
    nome = _alterados().get("foto." + chave)
    if nome:
        return f"/midia/{nome.replace('.webp', '-p.webp') if pequena else nome}"
    if not f.padrao:  # foto opcional: sem foto enviada, a página fica sem ela
        return ""
    if pequena:
        return {"guilherme": "/static/img/guilherme-foto-2026-300.webp", "gisele": "/static/img/gisele-foto-2026-300.webp",
                "inicio_dupla": "/static/img/inicio-dupla-800.webp", "casal": "/static/img/casal-2026-800.webp"}[chave]
    return "/static/img/" + f.padrao


def salvar_foto(chave: str, dados: bytes) -> str:
    """Recebe a foto enviada, recorta no formato do lugar e guarda em duas medidas (grande e pequena)."""
    import io
    import secrets

    from PIL import Image, ImageOps

    f = FOTOS_POR_CHAVE.get(chave) or Foto(chave, "", "", *TAMANHO_ITEM)
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(dados))).convert("RGB")
    im = ImageOps.fit(im, (f.largura, f.altura), Image.LANCZOS, centering=(0.5, 0.35))
    PASTA_MIDIA.mkdir(parents=True, exist_ok=True)
    nome = f"{chave.replace('.', '-')}-{secrets.token_hex(4)}.webp"
    im.save(PASTA_MIDIA / nome, quality=82)
    pequena = 300 if f.largura < f.altura else 800
    im.resize((pequena, round(pequena * f.altura / f.largura)), Image.LANCZOS).save(
        PASTA_MIDIA / nome.replace(".webp", "-p.webp"), quality=80)
    return nome


# --- Temas, guias e programas ------------------------------------------------------------------
# Cada tema, guia e programa tem seus campos; o que for alterado no admin fica em
# "texto.<tipo>.<slug>.<campo>" (listas guardadas como JSON) e a foto opcional em "foto.<tipo>.<slug>".

TAMANHO_ITEM = (1200, 800)


@dataclass(frozen=True)
class Campo:
    nome: str
    rotulo: str
    tipo: str  # linha, texto, paragrafos, lista, faq, secoes
    ajuda: str = ""


_PARAG = "Separe os parágrafos com uma linha em branco."
CAMPOS: dict[str, list[Campo]] = {
    "tema": [
        Campo("nome", "Nome curto (aparece nos cartões e nos botões)", "linha"),
        Campo("h1", "Título da página", "linha"),
        Campo("title", "Título que aparece no Google e na aba do navegador", "linha"),
        Campo("descricao", "Resumo (aparece no cartão e no Google)", "texto"),
        Campo("intro", "Abertura (logo abaixo do título)", "paragrafos", _PARAG),
        Campo("aparece", "\"Como costuma aparecer\"", "lista", "Um item por linha."),
        Campo("ajuda", "\"Como a terapia trabalha\"", "paragrafos", _PARAG),
        Campo("urgente", "Caixa \"Importante\" (aviso em destaque)", "texto"),
        Campo("faq", "Perguntas frequentes", "faq", "Para tirar uma pergunta, apague a pergunta e a resposta."),
    ],
    "guia": [
        Campo("h1", "Título da página", "linha"),
        Campo("title", "Título que aparece no Google e na aba do navegador", "linha"),
        Campo("descricao", "Resumo (abaixo do título e no Google)", "texto"),
        Campo("secoes", "Partes do texto", "secoes", "Cada parte tem um subtítulo e o texto. " + _PARAG
              + " Para tirar uma parte, apague o subtítulo e o texto."),
        Campo("faq", "Perguntas frequentes", "faq", "Para tirar uma pergunta, apague a pergunta e a resposta."),
    ],
    "programa": [
        Campo("nome", "Nome do programa (aparece no menu e nos cartões)", "linha"),
        Campo("resumo", "Resumo (cartões e abaixo do título)", "texto"),
        Campo("para", "\"Para quem é\"", "texto"),
        Campo("como", "\"Como funciona\" (passos)", "lista", "Um passo por linha."),
    ],
}
TIPOS = {"tema": ("Temas", "/terapia-online/"), "guia": ("Guias", "/guia/"), "programa": ("Programas", "/programas/")}
_LISTAS = {"paragrafos", "lista", "faq", "secoes"}


def _originais(tipo: str) -> list[dict]:
    if tipo == "tema":
        from app.conteudo_temas import TEMAS
        return TEMAS
    if tipo == "guia":
        from app.conteudo_temas import GUIAS
        return GUIAS
    from app.conteudo import DETALHES_PROGRAMAS, PROGRAMAS
    return [{**p, **DETALHES_PROGRAMAS.get(p["slug"], {})} for p in PROGRAMAS]


def campos(tipo: str, slug: str) -> list[Campo]:
    if tipo == "programa" and slug == "biblioteca":  # a biblioteca não tem página de programa própria
        return CAMPOS[tipo][:2]
    return CAMPOS[tipo]


def chave_item(tipo: str, slug: str, campo: str = "") -> str:
    return f"texto.{tipo}.{slug}.{campo}" if campo else f"foto.{tipo}.{slug}"


def _ler(campo: Campo, valor: str):
    import json
    if campo.tipo not in _LISTAS:
        return valor
    dados = json.loads(valor)
    return [tuple(x) for x in dados] if campo.tipo in ("faq", "secoes") else dados


def foto_item(tipo: str, slug: str, pequena: bool = False) -> str:
    nome = _alterados().get(chave_item(tipo, slug))
    if not nome:
        return ""
    return f"/midia/{nome.replace('.webp', '-p.webp') if pequena else nome}"


def _mesclar(tipo: str, item: dict, alt: dict[str, str]) -> dict:
    novo = dict(item)
    alterados = []
    for c in campos(tipo, item["slug"]):
        v = alt.get(chave_item(tipo, item["slug"], c.nome))
        if v:
            try:
                novo[c.nome] = _ler(c, v)
                alterados.append(c.nome)
            except ValueError:
                pass
    novo["alterados"] = alterados
    novo["foto"] = foto_item(tipo, item["slug"])
    novo["foto_p"] = foto_item(tipo, item["slug"], True)
    return novo


def itens(tipo: str) -> list[dict]:
    """Temas, guias ou programas já com o que foi alterado no admin."""
    alt = _alterados()
    return [_mesclar(tipo, i, alt) for i in _originais(tipo)]


def item(tipo: str, slug: str) -> dict | None:
    return next((i for i in itens(tipo) if i["slug"] == slug), None)


def original(tipo: str, slug: str) -> dict | None:
    return next((i for i in _originais(tipo) if i["slug"] == slug), None)


def ler_formulario(campo: Campo, form) -> object:
    """Converte o que veio do formulário do admin para o formato do campo."""
    import re

    def limpo(nome):
        return str(form.get(nome) or "").replace("\r\n", "\n").strip()

    def paragrafos(txt):
        return [" ".join(p.split()) for p in re.split(r"\n\s*\n", txt) if p.strip()]

    n = campo.nome
    if campo.tipo == "linha":
        return " ".join(limpo(n).split())[:300]
    if campo.tipo == "texto":
        return limpo(n)[:3000]
    if campo.tipo == "paragrafos":
        return paragrafos(limpo(n)[:12000])
    if campo.tipo == "lista":
        return [" ".join(x.split()) for x in limpo(n)[:6000].split("\n") if x.strip()]
    pares = []
    for i in range(60):
        a, b = f"{n}.a{i}", f"{n}.b{i}"
        if a not in form and b not in form:
            continue
        x, y = " ".join(limpo(a).split())[:400], limpo(b)[:6000]
        if campo.tipo == "faq":
            y = " ".join(y.split())
        else:
            y = paragrafos(y)
        if x and y:
            pares.append((x, y))
    return pares


def para_guardar(campo: Campo, valor, padrao) -> str:
    """Texto a guardar no banco: vazio (= original) quando ficou igual ao original ou em branco."""
    import json
    if not valor:
        return ""
    if campo.tipo in ("faq", "secoes"):
        igual = [list(x) for x in valor] == [list(x) for x in (padrao or [])]
    else:
        igual = valor == padrao
    if igual:
        return ""
    if campo.tipo in _LISTAS:
        return json.dumps([list(x) for x in valor] if campo.tipo in ("faq", "secoes") else valor, ensure_ascii=False)
    return valor
