"""escutanexo.com: site da Rede Nexo (Psicologia, Psicanálise e Tecnologia)."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, Request
from starlette.exceptions import HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.database import SessionLocal, init_db
from app.routers import admin, conta, paciente, programas, publico
from app.seed import semear
from app.web import BASE, PrecisaEntrar, pagina

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    init_db()
    with SessionLocal() as db:
        semear(db)
    agendador = None
    if config.PRODUCAO:
        from app.tarefas import iniciar_agendador

        agendador = iniciar_agendador()
    yield
    if agendador:
        agendador.shutdown(wait=False)


app = FastAPI(title="Rede Nexo", lifespan=ciclo_de_vida, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")

for r in (publico.router, conta.router, paciente.router, programas.router, admin.router):
    app.include_router(r)


@app.middleware("http")
async def cabecalhos_de_seguranca(request: Request, call_next):
    resposta = await call_next(request)
    resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
    resposta.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resposta.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    resposta.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.url.path.startswith(("/painel", "/app", "/admin", "/conta", "/minhas-sessoes", "/agendar")):
        resposta.headers["Cache-Control"] = "no-store"
        resposta.headers["X-Robots-Tag"] = "noindex"
    if config.PRODUCAO:
        resposta.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return resposta


@app.exception_handler(PrecisaEntrar)
async def ir_para_entrar(request: Request, exc: PrecisaEntrar):
    return RedirectResponse(f"/entrar?proximo={quote(exc.destino)}", status_code=303)


@app.exception_handler(HTTPException)
async def erro_http(request: Request, exc: HTTPException):
    titulo = {403: "Acesso restrito", 404: "Página não encontrada"}.get(exc.status_code, "Algo não deu certo")
    return pagina(request, "publico/erro.html", {"titulo": titulo, "mensagem": exc.detail, "codigo": exc.status_code},
                  status_code=exc.status_code)
