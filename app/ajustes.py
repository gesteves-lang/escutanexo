"""Ajustes guardados no banco (preenchidos na tela "Ajustes" da administração).

Têm prioridade sobre as variáveis do servidor. Lidos com um cache curto para não pesar.
"""
from __future__ import annotations

import time

_cache: dict[str, tuple[float, str]] = {}
VALIDADE = 30  # segundos


def ler(chave: str, padrao: str = "") -> str:
    agora = time.monotonic()
    if chave in _cache and agora - _cache[chave][0] < VALIDADE:
        return _cache[chave][1] or padrao
    from app.database import SessionLocal
    from app.models import Ajuste

    try:
        with SessionLocal() as db:
            a = db.get(Ajuste, chave)
            valor = a.valor if a else ""
    except Exception:  # banco indisponível: usa o padrão
        valor = ""
    _cache[chave] = (agora, valor)
    return valor or padrao


def gravar(db, chave: str, valor: str) -> None:
    from app.models import Ajuste

    a = db.get(Ajuste, chave)
    if a:
        a.valor = valor
    else:
        db.add(Ajuste(chave=chave, valor=valor))
    db.commit()
    _cache.pop(chave, None)


def limpar_cache() -> None:
    _cache.clear()
