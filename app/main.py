"""escutanexo.com: site do Grupo Nexo (Psicologia, Psicanálise e Tecnologia)."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, Request
from starlette.exceptions import HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware

from app import config
from app.database import SessionLocal, init_db
from app.routers import admin, conta, paciente, programas, publico
from app import medicao, ponte_google
from app.seed import semear
from app.web import BASE, COOKIE_RASCUNHO, GuardarDepoisDoCadastro, PrecisaEntrar, TemRascunho, pagina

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


app = FastAPI(title="Grupo Nexo", lifespan=ciclo_de_vida, docs_url=None, redoc_url=None, openapi_url=None)
class _Estaticos(StaticFiles):
    """Arquivos fixos (fotos, CSS, ícones) ficam guardados no navegador por 7 dias: o site abre mais rápido."""

    async def get_response(self, path, scope):
        r = await super().get_response(path, scope)
        if r.status_code == 200:
            r.headers["Cache-Control"] = "public, max-age=604800"
        return r


app.mount("/static", _Estaticos(directory=str(BASE / "static")), name="static")
# Fotos trocadas pela administração (Textos e fotos do site). Cada envio tem um nome novo: pode guardar por muito tempo.
from app.textos import PASTA_MIDIA  # noqa: E402

PASTA_MIDIA.mkdir(parents=True, exist_ok=True)
app.mount("/midia", _Estaticos(directory=str(PASTA_MIDIA)), name="midia")
app.add_middleware(GZipMiddleware, minimum_size=800)

for r in (publico.router, conta.router, paciente.router, programas.router, admin.router, ponte_google.router, medicao.router):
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


@app.exception_handler(GuardarDepoisDoCadastro)
async def ir_para_cadastro(request: Request, exc: GuardarDepoisDoCadastro):
    if exc.risco:
        # Antes de qualquer cadastro: os contatos de ajuda aparecem na hora.
        from app.ia import RESPOSTA_RISCO

        resposta = pagina(request, "programas/risco_visitante.html", {"mensagem": RESPOSTA_RISCO, "destino": exc.destino})
    else:
        resposta = RedirectResponse(f"/cadastro?proximo={quote(exc.destino)}&guardar=1", status_code=303)
    resposta.set_cookie(COOKIE_RASCUNHO, exc.token, max_age=2 * 3600, httponly=True, samesite="lax",
                        secure=config.PRODUCAO)
    return resposta


@app.exception_handler(TemRascunho)
async def confirmar_rascunho(request: Request, exc: TemRascunho):
    resposta = pagina(request, "programas/rascunho.html", {"destino": exc.destino, "campos": exc.campos})
    resposta.delete_cookie(COOKIE_RASCUNHO)
    return resposta


@app.exception_handler(HTTPException)
async def erro_http(request: Request, exc: HTTPException):
    titulo = {403: "Acesso restrito", 404: "Página não encontrada"}.get(exc.status_code, "Algo não deu certo")
    return pagina(request, "publico/erro.html", {"titulo": titulo, "mensagem": exc.detail, "codigo": exc.status_code},
                  status_code=exc.status_code)
