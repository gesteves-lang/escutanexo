"""Destranca uma cópia do banco baixada do Drive.

Uso: python -m scripts.destrancar_copia ARQUIVO.trancado CHAVE
Gera ARQUIVO.sql.gz ao lado, pronto para restaurar com: gunzip -c ARQUIVO.sql.gz | psql ...
"""
import sys
from pathlib import Path

from app.copia_seguranca import destrancar

arq, chave = Path(sys.argv[1]), sys.argv[2]
saida = arq.with_suffix("")
saida.write_bytes(destrancar(arq.read_bytes(), chave))
print("Pronto:", saida)
