"""Cópia de segurança fora do servidor.

O serviço "backup" grava todo dia às 3h uma cópia do banco em /backups. Aqui o site entrega a cópia mais recente,
trancada com a chave BACKUP_CHAVE, para a ponte do Google guardar no Drive da conta gesteves@escutanexo.com.
Sem a chave, o arquivo no Drive não pode ser lido. A chave fica só no servidor e com o Guilherme.
"""
from __future__ import annotations

import os
from pathlib import Path

PASTA = Path(os.environ.get("PASTA_COPIAS", "/backups"))


def chave() -> str:
    return os.environ.get("BACKUP_CHAVE", "").strip()


def ultima() -> Path | None:
    if not PASTA.is_dir():
        return None
    arquivos = sorted(PASTA.glob("nexo-*.sql.gz"), key=lambda p: p.name, reverse=True)
    return arquivos[0] if arquivos else None


def trancada() -> tuple[str, bytes] | None:
    """(nome, conteúdo trancado) da cópia mais recente, ou None se não houver cópia ou chave."""
    from cryptography.fernet import Fernet

    arq, k = ultima(), chave()
    if not arq or not k:
        return None
    return arq.name + ".trancado", Fernet(k.encode()).encrypt(arq.read_bytes())


def destrancar(conteudo: bytes, k: str) -> bytes:
    from cryptography.fernet import Fernet

    return Fernet(k.encode()).decrypt(conteudo)
