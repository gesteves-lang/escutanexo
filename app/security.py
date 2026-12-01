"""Senhas, sessão de login, proteção de formulários e limite de tentativas."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Request, Response
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.config import PRODUCAO, SECRET_KEY

COOKIE_SESSAO = "nexo_sessao"
COOKIE_CSRF = "nexo_csrf"
DURACAO_SESSAO = 60 * 60 * 24 * 14  # 14 dias

_assinador = URLSafeTimedSerializer(SECRET_KEY, salt="sessao")


# --- Senhas -----------------------------------------------------------------

def hash_senha(senha: str) -> str:
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode()


def verificar_senha(senha: str, senha_hash: str | None) -> bool:
    if not senha_hash:
        return False
    try:
        return bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode())
    except ValueError:
        return False


def senha_fraca(senha: str) -> str | None:
    if len(senha) < 8:
        return "A senha precisa ter pelo menos 8 caracteres."
    if senha.isdigit() or senha.isalpha():
        return "Use letras e números na senha."
    return None


def _impressao_senha(senha_hash: str | None) -> str:
    """Trecho derivado da senha: se a senha muda, sessões antigas caem."""
    return hashlib.sha256((senha_hash or "sem-senha").encode()).hexdigest()[:12]


# --- Sessão de login ---------------------------------------------------------

def iniciar_sessao(response: Response, usuario) -> None:
    token = _assinador.dumps({"u": usuario.id, "s": _impressao_senha(usuario.senha_hash)})
    response.set_cookie(
        COOKIE_SESSAO,
        token,
        max_age=DURACAO_SESSAO,
        httponly=True,
        samesite="lax",
        secure=PRODUCAO,
    )


def encerrar_sessao(response: Response) -> None:
    response.delete_cookie(COOKIE_SESSAO)


def ler_sessao(request: Request) -> dict | None:
    token = request.cookies.get(COOKIE_SESSAO)
    if not token:
        return None
    try:
        return _assinador.loads(token, max_age=DURACAO_SESSAO)
    except (BadSignature, SignatureExpired):
        return None


def sessao_valida_para(dados: dict, usuario) -> bool:
    return dados.get("s") == _impressao_senha(usuario.senha_hash)


# --- Proteção de formulários (CSRF) -----------------------------------------

def obter_csrf(request: Request) -> str:
    token = request.cookies.get(COOKIE_CSRF)
    if not token:
        token = getattr(request.state, "csrf_novo", None) or secrets.token_urlsafe(24)
        request.state.csrf_novo = token
    return token


def gravar_csrf_se_novo(request: Request, response: Response) -> None:
    novo = getattr(request.state, "csrf_novo", None)
    if novo and not request.cookies.get(COOKIE_CSRF):
        response.set_cookie(COOKIE_CSRF, novo, httponly=True, samesite="lax", secure=PRODUCAO)


def csrf_confere(request: Request, enviado: str | None) -> bool:
    cookie = request.cookies.get(COOKIE_CSRF)
    return bool(cookie and enviado and hmac.compare_digest(cookie, enviado))


# --- Links de uso único ------------------------------------------------------

def novo_token() -> tuple[str, str]:
    """Devolve (token para o link, hash para guardar no banco)."""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256((SECRET_KEY + token).encode()).hexdigest()


def expira_em(horas: int) -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=horas)


# --- Limite de tentativas (login, cadastro, newsletter) ---------------------

class LimitadorTentativas:
    def __init__(self, maximo: int, janela_segundos: int):
        self.maximo = maximo
        self.janela = janela_segundos
        self._eventos: dict[str, deque] = defaultdict(deque)

    def permitido(self, chave: str) -> bool:
        agora = time.monotonic()
        fila = self._eventos[chave]
        while fila and agora - fila[0] > self.janela:
            fila.popleft()
        if len(fila) >= self.maximo:
            return False
        fila.append(agora)
        return True

    def limpar(self) -> None:
        self._eventos.clear()


limite_login = LimitadorTentativas(maximo=8, janela_segundos=15 * 60)
limite_formularios = LimitadorTentativas(maximo=20, janela_segundos=60 * 60)


def ip_do_pedido(request: Request) -> str:
    encaminhado = request.headers.get("x-forwarded-for", "")
    if encaminhado:
        return encaminhado.split(",")[0].strip()
    return request.client.host if request.client else "?"
