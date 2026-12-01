"""Medição própria do site: conta visitas e cliques sem cookie e sem guardar IP.

Serve para saber de onde as pessoas chegam (Google, Instagram, WhatsApp...), quais páginas
mais ajudam e quantas viram contato, respeitando a LGPD sem precisar de consentimento.
"""
from __future__ import annotations

import re
import time
from collections import defaultdict
from datetime import date
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agenda import agora_utc, local
from app.database import get_db
from app.models import Visita
from app.security import ip_do_pedido

router = APIRouter()
EVENTOS = {"whatsapp", "agendar", "agendar_tema", "agendar_temas", "agendar_guia", "telefone", "instalar", "ver_doctoralia", "ver_google", "baixar_ebook"}
ROBOS = re.compile(r"bot|crawl|spider|slurp|preview|monitor|headless|lighthouse|curl|python|wget", re.I)
_janela: dict[str, list[float]] = defaultdict(list)

ORIGENS = [
    ("google", re.compile(r"(^|\.)google\.")), ("bing", re.compile(r"(^|\.)bing\.com$")),
    ("instagram", re.compile(r"instagram\.com$")), ("facebook", re.compile(r"(facebook|fb)\.com$|fb\.me$")),
    ("whatsapp", re.compile(r"whatsapp\.(com|net)$|wa\.me$")), ("doctoralia", re.compile(r"doctoralia\.")),
    ("youtube", re.compile(r"youtube\.com$|youtu\.be$")), ("chatgpt e IAs", re.compile(r"chatgpt\.com$|openai\.com$|perplexity\.ai$|claude\.ai$|gemini\.google")),
]


def origem_de(referrer: str, host_site: str, utm_source: str = "") -> str:
    if utm_source:
        return utm_source.lower()[:60]
    host = (urlparse(referrer).hostname or "").lower() if referrer else ""
    if not host:
        return "direto"
    if host == host_site or host.endswith("." + host_site):
        return "interno"
    for nome, padrao in ORIGENS:
        if padrao.search(host):
            return nome
    return host[:60]


def _limpar(texto, n):
    return re.sub(r"[^\w\-./ ]", "", str(texto or ""))[:n]


@router.post("/api/v")
async def registrar(request: Request, db: Session = Depends(get_db)):
    if ROBOS.search(request.headers.get("user-agent", "")):
        return Response(status_code=204)
    ip = ip_do_pedido(request)  # usado só em memória, por 1 minuto, contra abuso
    agora = time.monotonic()
    _janela[ip] = [t for t in _janela[ip] if agora - t < 60] + [agora]
    if len(_janela[ip]) > 60:
        return Response(status_code=204)
    try:
        d = await request.json()
    except Exception:
        return Response(status_code=204)
    tipo = d.get("t")
    if tipo not in ("visita", "evento"):
        return Response(status_code=204)
    evento = _limpar(d.get("e"), 40) if tipo == "evento" else ""
    if tipo == "evento" and evento not in EVENTOS:
        return Response(status_code=204)
    caminho = _limpar(d.get("p"), 200) or "/"
    us, um, uc = _limpar(d.get("us"), 60).lower(), _limpar(d.get("um"), 60).lower(), _limpar(d.get("uc"), 80)
    origem = origem_de(str(d.get("r") or "")[:500], request.url.hostname or "", us) if tipo == "visita" else ""
    if origem == "interno":
        us = um = uc = ""
    largura = d.get("w") if isinstance(d.get("w"), int) else 0
    dispositivo = "celular" if 0 < largura < 768 else ("computador" if largura else "")
    dia: date = local(agora_utc()).date()
    chave = dict(dia=dia, tipo=tipo, caminho=caminho, origem=origem, utm_source=us if tipo == "visita" else "",
                 utm_medium=um if tipo == "visita" else "", utm_campaign=uc if tipo == "visita" else "",
                 evento=evento, dispositivo=dispositivo)
    v = db.scalar(select(Visita).filter_by(**chave))
    if v:
        v.contagem += 1
    else:
        db.add(Visita(**chave, contagem=1))
    try:
        db.commit()
    except Exception:
        db.rollback()
    return Response(status_code=204)
