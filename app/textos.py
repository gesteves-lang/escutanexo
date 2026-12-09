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
    if pequena:
        return {"guilherme": "/static/img/guilherme-foto-2026-300.webp", "gisele": "/static/img/gisele-foto-2026-300.webp",
                "inicio_dupla": "/static/img/inicio-dupla-800.webp", "casal": "/static/img/casal-2026-800.webp"}[chave]
    return "/static/img/" + f.padrao


def salvar_foto(chave: str, dados: bytes) -> str:
    """Recebe a foto enviada, recorta no formato do lugar e guarda em duas medidas (grande e pequena)."""
    import io
    import secrets

    from PIL import Image, ImageOps

    f = FOTOS_POR_CHAVE[chave]
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(dados))).convert("RGB")
    im = ImageOps.fit(im, (f.largura, f.altura), Image.LANCZOS, centering=(0.5, 0.35))
    PASTA_MIDIA.mkdir(parents=True, exist_ok=True)
    nome = f"{chave}-{secrets.token_hex(4)}.webp"
    im.save(PASTA_MIDIA / nome, quality=82)
    pequena = 300 if f.largura < f.altura else 800
    im.resize((pequena, round(pequena * f.altura / f.largura)), Image.LANCZOS).save(
        PASTA_MIDIA / nome.replace(".webp", "-p.webp"), quality=80)
    return nome
