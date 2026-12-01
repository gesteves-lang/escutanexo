"""Sobe o site na VPS sem precisar construir imagem.

Baixa a versão mais nova do GitHub (ramo main), instala as dependências e inicia.
Se o GitHub estiver fora do ar, usa a última versão baixada. Para atualizar o site:
reiniciar o projeto "nexo-app" no painel da Hostinger.
"""
import io
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

URL = "https://codeload.github.com/gesteves-lang/escutanexo/zip/refs/heads/main"
DESTINO = "/srv/site"

try:
    dados = urllib.request.urlopen(URL, timeout=60).read()
    tmp = "/srv/novo"
    shutil.rmtree(tmp, ignore_errors=True)
    zipfile.ZipFile(io.BytesIO(dados)).extractall(tmp)
    raiz = os.path.join(tmp, os.listdir(tmp)[0])
    shutil.rmtree(DESTINO, ignore_errors=True)
    shutil.move(raiz, DESTINO)
    print("Código atualizado a partir do GitHub.", flush=True)
except Exception as erro:  # noqa: BLE001
    if not os.path.isdir(DESTINO):
        raise
    print(f"GitHub indisponível ({erro}); usando a última versão baixada.", flush=True)

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check",
                "-r", f"{DESTINO}/requirements.txt"], check=True)
os.chdir(DESTINO)
os.execvp(sys.executable, [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000",
                           "--proxy-headers", "--forwarded-allow-ips", "*"])
