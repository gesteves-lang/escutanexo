"""Busca interna do site: acha temas, guias, textos da biblioteca e páginas do site pelo que a pessoa digita.

Entende sinônimos do dia a dia ("triste", "separação", "ciúmes", "não consigo dormir") e ignora acentos.
Quando o texto sugere risco, mostra primeiro os contatos de ajuda imediata.
"""
from __future__ import annotations

import re
import unicodedata

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Artigo

RISCO = re.compile(r"suicid|me matar|tirar (a|minha) (propria )?vida|nao quero (mais )?viver|vontade de morrer|"
                   r"quero morrer|me cortar|automutila|autolesa|me machucar|nao aguento mais viver")

# Palavras do dia a dia -> temas do site
SINONIMOS = {
    "ansiedade": "ansiedade ansioso ansiosa preocupacao nervoso nervosismo agonia aperto no peito angustia tensao",
    "crise-de-ansiedade-e-panico": "panico crise falta de ar coracao disparado medo de morrer ataque",
    "depressao": "depressao triste tristeza desanimo sem vontade vazio choro chorar apatia deprimido deprimida",
    "burnout": "burnout esgotamento exaustao cansaco estresse estressado trabalho demais",
    "trabalho-e-carreira": "trabalho carreira emprego chefe demissao profissao vocacao orientacao profissional",
    "insonia": "insonia dormir sono nao durmo acordar de madrugada pesadelo",
    "luto": "luto perda morte falecimento saudade perdi",
    "fim-de-relacionamento": "separacao divorcio termino fim de namoro fim do casamento ex terminar",
    "terapia-de-casal": "casal casamento marido esposa namorado namorada brigas relacionamento conjugal",
    "ciume-e-inseguranca": "ciume ciumes inseguranca desconfianca possessivo",
    "traicao": "traicao infidelidade trai traiu amante",
    "dependencia-emocional": "dependencia emocional apego carencia medo de ficar sozinho",
    "relacoes-que-machucam": "relacionamento abusivo abuso narcisista manipulacao humilhacao violencia",
    "autoestima": "autoestima autoconfianca inseguranca feio feia nao me acho bom suficiente",
    "dificuldade-em-dizer-nao": "dizer nao limites agradar todo mundo culpa",
    "conflitos-familiares": "familia mae pai irmao irma sogra filhos conflitos familiares",
    "procrastinacao-e-foco": "procrastinacao foco concentracao tdah atencao produtividade adiar",
    "timidez-e-ansiedade-social": "timidez timido vergonha falar em publico ansiedade social",
    "trauma": "trauma traumatico abuso acidente violencia stress pos traumatico",
    "mudancas-e-decisoes": "decisao decisoes mudanca escolha duvida mudar de cidade",
    "maternidade": "maternidade gravidez gestante puerperio pos parto bebe mae",
    "compulsoes-e-habitos": "compulsao vicio alcool bebida jogo celular compras habito",
    "sexualidade": "sexualidade sexo desejo libido orientacao sexual",
    "autoconhecimento": "autoconhecimento quem sou proposito sentido da vida crescimento pessoal",
}

PAGINAS = [
    ("Agendar uma sessão", "/agendar", "agendar marcar consulta horario sessao primeira consulta valor preco"),
    ("Guilherme Esteves Sacramento, psicólogo e psicanalista", "/guilhermesteves", "guilherme psicologo crp casal"),
    ("Gisele Miranda Esteves, psicanalista", "/giselesteves", "gisele psicanalista mulheres"),
    ("Programas: diário, check-in de emoções e hábitos", "/programas", "diario emocoes check-in habitos programa app"),
    ("Biblioteca de textos e vídeos", "/biblioteca", "texto artigo video leitura biblioteca"),
    ("Instalar o app no celular", "/instalar", "app aplicativo instalar celular"),
]


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFD", (texto or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]+", " ", t).strip()


PARADAS = set("a o as os de da do das dos e em no na nos nas um uma para por com que eu me meu minha sobre como "
              "ter tenho estou esta muito mais quando porque".split())


def _palavras(q: str) -> list[str]:
    return [p for p in normalizar(q).split() if len(p) > 2 and p not in PARADAS]


def _pontos(palavras: list[str], frase: str, campos: list[tuple[str, int]]) -> int:
    total = 0
    for texto, peso in campos:
        t = normalizar(texto)
        if frase and frase in t:
            total += peso * 3
        total += sum(peso for p in palavras if p in t)
    return total


def buscar(db: Session, q: str, limite: int = 12) -> dict:
    frase = normalizar(q)
    palavras = _palavras(q)
    risco = bool(RISCO.search(frase))
    if not palavras and not frase:
        return {"q": q, "risco": risco, "resultados": []}
    res = []
    from app import textos as tx
    for t in tx.itens("tema"):
        extra = SINONIMOS.get(t["slug"], "")
        texto = " ".join(t.get("intro", []) + t.get("aparece", []) + t.get("ajuda", []))
        faq = " ".join(p + " " + r for p, r in t.get("faq", []))
        n = _pontos(palavras, frase, [(t["nome"], 6), (t["h1"], 4), (extra, 5), (t["descricao"], 2), (texto, 1), (faq, 1)])
        if n:
            res.append({"tipo": "Tema", "titulo": t["h1"], "url": f"/terapia-online/{t['slug']}", "resumo": t["descricao"], "n": n + 2})
    for g in tx.itens("guia"):
        texto = " ".join(" ".join(ps) if isinstance(ps, list) else str(ps) for _, ps in g.get("secoes", []))
        n = _pontos(palavras, frase, [(g["h1"], 5), (g["descricao"], 2), (texto, 1)])
        if n:
            res.append({"tipo": "Guia", "titulo": g["h1"], "url": f"/guia/{g['slug']}", "resumo": g["descricao"], "n": n + 1})
    for a in db.scalars(select(Artigo).where(Artigo.publicado.is_(True))).all():
        n = _pontos(palavras, frase, [(a.titulo, 5), (a.resumo, 2), (a.tema, 2), (a.corpo, 1)])
        if n:
            res.append({"tipo": "Texto" if not a.video_youtube else "Vídeo", "titulo": a.titulo,
                        "url": f"/biblioteca/{a.slug}", "resumo": a.resumo, "n": n})
    for titulo, url, chaves in PAGINAS:
        n = _pontos(palavras, frase, [(titulo, 4), (chaves, 4)])
        if n:
            res.append({"tipo": "Página", "titulo": titulo, "url": url, "resumo": "", "n": n})
    res.sort(key=lambda r: -r["n"])
    return {"q": q, "risco": risco, "resultados": res[:limite]}


def termo_para_contar(q: str) -> str:
    """Guarda só buscas curtas e genéricas (nunca nomes, números, e-mails ou textos de risco)."""
    t = normalizar(q)
    if not t or len(t) > 40 or len(t.split()) > 4 or re.search(r"\d", q or "") or "@" in (q or "") or RISCO.search(t):
        return ""
    return t
