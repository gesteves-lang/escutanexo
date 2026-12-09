"""Devolutiva do diário MeEscuto e detecção de sinais de risco.

Segue as regras do agente "Meu Atendimento":
- não é terapia, não diagnostica, não interpreta causas;
- uma pergunta por vez, retomando as palavras da própria pessoa;
- em sinal de risco, interrompe a exploração e indica ajuda imediata.
"""
from __future__ import annotations

import logging
import re
import unicodedata

from app.config import ANTHROPIC_API_KEY, ANTHROPIC_MODELO
from app import ajustes

log = logging.getLogger(__name__)

INSTRUCOES = """Você é a devolutiva do diário MeEscuto, um diário entre sessões de psicoterapia,
do Grupo Nexo (Guilherme Esteves, psicólogo e psicanalista, CRP 04/40972, e Gisele Miranda Esteves, psicanalista).

Como responder:
- Em português do Brasil, de 2 a 4 frases curtas, tom acolhedor e simples.
- Comece pelo ponto em que a pessoa está. Retome uma palavra ou expressão que ELA usou.
- Faça no máximo UMA pergunta aberta, que ajude a pessoa a continuar escrevendo ou a levar o tema para a sessão.
- Não diagnostique, não atribua causas, não interprete o inconsciente, não dê conselhos genéricos nem elogios automáticos.
- Não diga que o psicólogo vai ler ou responder. Não prometa sigilo.
- Não se ofereça como substituto da sessão. Se fizer sentido, sugira levar o tema para o próximo atendimento.
- Se houver qualquer sinal de risco (pensar em morrer, se ferir, ferir alguém, violência sofrida, perigo imediato),
  não explore o tema: responda em poucas frases acolhedoras, pergunte se a pessoa está em segurança agora e indique:
  CVV 188 (24 horas, gratuito), SAMU 192, Polícia 190, Central de Atendimento à Mulher 180.
"""

RESPOSTA_RISCO = (
    "Obrigado por escrever isso aqui. O que você contou é sério e você não precisa passar por isso sozinho(a). "
    "Você está em segurança agora? Se estiver em perigo, ligue já para o CVV no 188 (24 horas, gratuito) "
    "ou para o SAMU no 192. Em violência contra a mulher, 180; em perigo imediato, 190. "
    "Se puder, chame agora uma pessoa de confiança para ficar com você e avise seu/sua profissional."
)

_TERMOS_RISCO = [
    r"\bme matar\b", r"\bsuicid", r"\bquero morrer\b", r"\bvontade de morrer\b", r"\bpensei em morrer\b",
    r"\bnao quero (mais )?viver\b", r"\bnao aguento mais viver\b", r"\bnao vale a pena viver\b",
    r"\bdesistir de viver\b", r"\btirar (a )?minha (propria )?vida\b", r"\bacabar com (a )?minha vida\b", r"\bme cortar\b", r"\bme machucar\b",
    r"\bme ferir\b", r"\bautoles", r"\bsumir (de vez|pra sempre|para sempre)\b", r"\bmelhor sem mim\b",
    r"\bmatar (ele|ela|alguem)\b", r"\bme (bate|bateu|batendo|espanca|espancou|agride|agrediu|empurrou|enforcou|sufocou)\b", r"\bme ameac", r"\bestupr", r"\babus",
    r"\boverdose\b", r"\btomar todos os remedios\b",
]


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")


def tem_sinal_de_risco(texto: str) -> bool:
    t = _normalizar(texto)
    return any(re.search(p, t) for p in _TERMOS_RISCO)


def _chave() -> str:
    return ajustes.ler("anthropic_chave", ANTHROPIC_API_KEY)


def ia_disponivel() -> bool:
    return bool(_chave())


def _custo_reais(entrada: int, saida: int) -> float:
    from app import config

    usd = entrada / 1e6 * config.PRECO_USD_MTOK_ENTRADA + saida / 1e6 * config.PRECO_USD_MTOK_SAIDA
    return usd * config.DOLAR_REAIS


def gasto_do_mes() -> tuple[float, int]:
    from datetime import datetime

    from app import config
    from app.database import SessionLocal
    from app.models import UsoIA

    with SessionLocal() as db:
        u = db.get(UsoIA, datetime.now(config.FUSO).strftime("%Y-%m"))
        return (_custo_reais(u.tokens_entrada, u.tokens_saida), u.chamadas) if u else (0.0, 0)


def _registrar_uso(entrada: int, saida: int) -> None:
    from datetime import datetime

    from app import config
    from app.database import SessionLocal
    from app.models import UsoIA

    mes = datetime.now(config.FUSO).strftime("%Y-%m")
    with SessionLocal() as db:
        u = db.get(UsoIA, mes) or UsoIA(mes=mes, chamadas=0, tokens_entrada=0, tokens_saida=0)
        u.chamadas += 1
        u.tokens_entrada += entrada
        u.tokens_saida += saida
        db.add(u)
        db.commit()


MAX_SAIDA = 350


def gerar_devolutiva(texto: str, emocao: str = "") -> str:
    """Devolve a devolutiva. Em risco, devolve a mensagem de segurança fixa,
    sem depender da IA. Sem IA configurada, ou com o teto do mês atingido, devolve texto vazio."""
    from app import config

    if tem_sinal_de_risco(texto):
        return RESPOSTA_RISCO
    if not ia_disponivel():
        return ""
    conteudo = (f"Emoção escolhida: {emocao}\n\nTexto:\n{texto}" if emocao else texto)[:6000]
    # Estimativa pessimista do custo desta chamada (1 token a cada 3 caracteres, resposta no máximo).
    estimativa = _custo_reais((len(INSTRUCOES) + len(conteudo)) // 3 + 50, MAX_SAIDA)
    gasto, _ = gasto_do_mes()
    if gasto + estimativa > config.TETO_IA_REAIS_MES:
        log.info("Teto mensal da devolutiva atingido (R$ %.2f).", gasto)
        return ""
    try:
        import anthropic

        cliente = anthropic.Anthropic(api_key=_chave())
        resposta = cliente.messages.create(
            model=ANTHROPIC_MODELO,
            max_tokens=MAX_SAIDA,
            system=INSTRUCOES,
            messages=[{"role": "user", "content": conteudo}],
        )
        uso = getattr(resposta, "usage", None)
        _registrar_uso(getattr(uso, "input_tokens", 0) or 0, getattr(uso, "output_tokens", 0) or 0)
        partes = [b.text for b in resposta.content if getattr(b, "type", "") == "text"]
        return "\n".join(partes).strip()
    except Exception as erro:  # o diário continua funcionando sem a devolutiva
        log.warning("Falha na devolutiva de IA: %s", erro.__class__.__name__)
        return ""
