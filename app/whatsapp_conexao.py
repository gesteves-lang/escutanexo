"""Conexão do WhatsApp (WAHA) pela tela de administração: status, QR code e mensagem de teste."""
from __future__ import annotations

import httpx

from app import config


def _cab() -> dict:
    return {"X-Api-Key": config.WHATSAPP_API_KEY, "Accept": "application/json"} if config.WHATSAPP_API_KEY else {
        "Accept": "application/json"}


def base_da_linha(linha: str | None) -> str:
    return (config.WHATSAPP_LINHAS.get(linha or "") or config.WHATSAPP_API_URL or "").rstrip("/")


def status(linha: str | None = None) -> dict:
    """Devolve {'estado': ..., 'qr': data-uri|None, 'numero': str|None, 'erro': str|None}."""
    base = base_da_linha(linha)

    def _url(caminho: str) -> str:
        return f"{base}{caminho}"

    if not base:
        return {"estado": "DESLIGADO", "qr": None, "numero": None, "erro": None}
    s = config.WHATSAPP_SESSAO
    try:
        r = httpx.get(_url(f"/api/sessions/{s}"), headers=_cab(), timeout=15)
        if r.status_code == 404:
            httpx.post(_url("/api/sessions"), json={"name": s, "start": True}, headers=_cab(), timeout=30)
            r = httpx.get(_url(f"/api/sessions/{s}"), headers=_cab(), timeout=15)
        dados = r.json() if r.status_code < 300 else {}
        estado = dados.get("status", "DESCONHECIDO")
        if estado == "STOPPED":
            httpx.post(_url(f"/api/sessions/{s}/start"), headers=_cab(), timeout=30)
            estado = "STARTING"
        elif estado == "FAILED":
            # Sessão que falhou (por exemplo, o QR expirou sem ninguém ler) continua "rodando" para o WAHA:
            # só "start" não adianta. Reinicia para gerar um QR novo.
            r2 = httpx.post(_url(f"/api/sessions/{s}/restart"), headers=_cab(), timeout=30)
            if r2.status_code >= 400:
                httpx.post(_url(f"/api/sessions/{s}/stop"), headers=_cab(), timeout=30)
                httpx.post(_url(f"/api/sessions/{s}/start"), headers=_cab(), timeout=30)
            estado = "STARTING"
        qr = None
        if estado == "SCAN_QR_CODE":
            q = httpx.get(_url(f"/api/{s}/auth/qr"), params={"format": "image"}, headers=_cab(), timeout=15)
            if q.status_code < 300:
                j = q.json()
                qr = f"data:{j.get('mimetype', 'image/png')};base64,{j.get('data', '')}"
        me = (dados.get("me") or {}).get("id", "") if isinstance(dados.get("me"), dict) else ""
        return {"estado": estado, "qr": qr, "numero": me.split("@")[0] or None, "erro": None}
    except (httpx.HTTPError, ValueError) as e:
        return {"estado": "ERRO", "qr": None, "numero": None, "erro": e.__class__.__name__}


def desconectar(linha: str | None = None) -> None:
    base = base_da_linha(linha)
    if base:
        try:
            httpx.post(f"{base}/api/sessions/{config.WHATSAPP_SESSAO}/logout", headers=_cab(), timeout=20)
        except httpx.HTTPError:
            pass
