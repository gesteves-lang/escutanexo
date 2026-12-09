"""Peças comuns das páginas: usuário logado, permissões, modelo de página."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, HTTPException, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.agenda import local
from app.conteudo import AREAS_INTERESSE, AREAS_RODA, EMOCOES_POR_SLUG
from app.database import get_db
from app.models import Profissional, RegistroAcesso, Usuario
from app.security import csrf_confere, ip_do_pedido, ler_sessao, obter_csrf, sessao_valida_para

BASE = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE / "templates"))

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
         "setembro", "outubro", "novembro", "dezembro"]
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def _f_data(dt, formato="curta"):
    if dt is None:
        return ""
    if isinstance(dt, datetime):
        dt = local(dt)
    if formato == "longa":
        return f"{DIAS[dt.weekday()]}, {dt.day} de {MESES[dt.month - 1]}"
    if formato == "dia_mes":
        return f"{dt.day:02d}/{dt.month:02d}"
    return dt.strftime("%d/%m/%Y")


def _f_hora(dt):
    return local(dt).strftime("%H:%M") if dt else ""


def _f_moeda(v):
    try:
        return f"R$ {float(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return "R$ 0,00"


def _f_whats(numero: str) -> str:
    d = "".join(c for c in (numero or "") if c.isdigit())
    if d.startswith("55") and len(d) in (12, 13):
        d = d[2:]
    if len(d) == 11:
        return f"({d[:2]}) {d[2:7]}-{d[7:]}"
    if len(d) == 10:
        return f"({d[:2]}) {d[2:6]}-{d[6:]}"
    return numero or ""


import math

templates.env.filters["cos"] = math.cos
templates.env.filters["sin"] = math.sin
templates.env.filters["data"] = _f_data
templates.env.filters["hora"] = _f_hora
# valor para <input type="datetime-local"> no horário de Brasília
templates.env.filters["data_iso"] = lambda dt: __import__("app.agenda", fromlist=["local"]).local(dt).strftime("%Y-%m-%dT%H:%M") if dt else ""
templates.env.filters["moeda"] = _f_moeda
templates.env.filters["whats"] = _f_whats
templates.env.filters["faq_ld"] = lambda qr: {"@type": "Question", "name": qr[0],
                                              "acceptedAnswer": {"@type": "Answer", "text": qr[1]}}
templates.env.filters["tema_ld"] = lambda t: {"@type": "WebPage", "name": t["h1"],
                                              "url": config.SITE_URL + "/terapia-online/" + t["slug"]}
def _id_tag(chave: str, padrao: str, formato: str) -> str:
    """ID de ferramenta de medição colado em Ajustes (ou do servidor), só se tiver o formato esperado."""
    import re as _re

    from app import ajustes as _aj
    valor = (_aj.ler(chave, padrao or "") or "").strip()
    return valor if _re.fullmatch(formato, valor) else ""


from app.textos import FOTO, T, itens as _itens  # noqa: E402


class _Programas:
    """Lista de programas com os nomes e resumos alterados no admin (lida a cada página)."""

    def __iter__(self):
        return iter(_itens("programa"))


templates.env.globals.update(
    T=T,
    FOTO=FOTO,
    PROGRAMAS=_Programas(),
    COMO_CONHECEU=config.COMO_CONHECEU,
    LINK_SESSAO=lambda s: __import__('app.notificacoes', fromlist=['link_da_sessao']).link_da_sessao(s),
    DADOS_NOTA=__import__('app.nota_fiscal', fromlist=['dados_nota']).dados_nota,
    TAGS=lambda: __import__('app.ajustes', fromlist=['ler']) and {
        "gtm": _id_tag("tag_gtm", config.GTM_ID, r"GTM-[A-Z0-9]+"),
        "ga4": _id_tag("tag_ga4", config.GA4_ID, r"G-[A-Z0-9]+"),
        "ads": _id_tag("tag_ads", "", r"AW-\d+"),
        "ads_whatsapp": _id_tag("tag_ads_whatsapp", "", r"[A-Za-z0-9_\-]+"),
        "ads_agendar": _id_tag("tag_ads_agendar", "", r"[A-Za-z0-9_\-]+"),
        "meta": _id_tag("tag_meta", config.META_PIXEL_ID, r"\d{6,20}"),
        "google_verif": _id_tag("tag_google_verif", config.GOOGLE_SITE_VERIFICATION, r"[A-Za-z0-9_\-]+"),
        "meta_verif": _id_tag("tag_meta_verif", "", r"[a-z0-9]+"),
    },
    REPUTACAO=__import__('app.reputacao', fromlist=['de']).de,
    EMOCOES_POR_SLUG=EMOCOES_POR_SLUG,
    SITE_URL=config.SITE_URL,
    GTM_ID=config.GTM_ID,
    GA4_ID=config.GA4_ID,
    META_PIXEL_ID=config.META_PIXEL_ID,
    GOOGLE_SITE_VERIFICATION=config.GOOGLE_SITE_VERIFICATION,
    set=set,
    AREAS_INTERESSE=AREAS_INTERESSE,
    AREAS_RODA=AREAS_RODA,
    ANO=lambda: datetime.now(timezone.utc).year,
)


class PrecisaEntrar(Exception):
    def __init__(self, destino: str):
        self.destino = destino


class GuardarDepoisDoCadastro(Exception):
    """Visitante tentou guardar algo: o rascunho fica reservado e ele vai criar a conta."""

    def __init__(self, destino: str, token: str, risco: bool = False):
        self.destino, self.token, self.risco = destino, token, risco


class TemRascunho(Exception):
    """Depois de entrar, a pessoa confirma se quer guardar o que preencheu como visitante."""

    def __init__(self, destino: str, campos: list[tuple[str, str]]):
        self.destino, self.campos = destino, campos


class Visitante:
    """Quem usa os programas sem conta: vê tudo, mas nada é guardado."""

    id = -1
    eh_admin = False
    nome = primeiro_nome = ""
    casal_com_id = profissional_id = None


VISITANTE = Visitante()
COOKIE_RASCUNHO = "nexo_rascunho"


def usuario_atual(request: Request, db: Session = Depends(get_db)) -> Usuario | None:
    dados = ler_sessao(request)
    if not dados:
        return None
    u = db.get(Usuario, dados.get("u"))
    if not u or not u.ativo or not sessao_valida_para(dados, u):
        return None
    request.state.usuario = u
    return u


def exigir_login(request: Request, usuario: Usuario | None = Depends(usuario_atual)) -> Usuario:
    if usuario is None:
        raise PrecisaEntrar(request.url.path)
    return usuario


def exigir_admin(usuario: Usuario = Depends(exigir_login)) -> Usuario:
    if not usuario.eh_admin:
        raise HTTPException(status_code=403, detail="Área restrita a Guilherme e Gisele.")
    return usuario


async def conferir_csrf(request: Request) -> None:
    if request.method != "POST":
        return
    form = await request.form()
    if not csrf_confere(request, form.get("csrf")):
        raise HTTPException(status_code=400, detail="O formulário expirou. Volte, recarregue a página e tente de novo.")


def pagina(request: Request, modelo: str, contexto: dict | None = None, status_code: int = 200):
    ctx = {"request": request, "usuario": getattr(request.state, "usuario", None), "csrf": obter_csrf(request)}
    ctx.update(contexto or {})
    resposta = templates.TemplateResponse(request, modelo, ctx, status_code=status_code)
    from app.security import gravar_csrf_se_novo

    gravar_csrf_se_novo(request, resposta)
    return resposta


def profissionais(db: Session) -> list[Profissional]:
    return list(db.scalars(select(Profissional).where(Profissional.ativo.is_(True)).order_by(Profissional.id)))


def registrar_acesso(db: Session, request: Request, usuario: Usuario | None, acao: str, alvo: str = "") -> None:
    db.add(RegistroAcesso(usuario_id=usuario.id if usuario else None, acao=acao, alvo=alvo,
                          ip=ip_do_pedido(request)[:64]))


def paciente_do_admin(db: Session, admin: Usuario, paciente_id: int) -> Usuario:
    """Garante a regra: cada profissional só vê os próprios pacientes."""
    p = db.get(Usuario, paciente_id)
    if not p or p.papel != "paciente" or p.profissional_id != admin.profissional_id:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")
    return p


def usuario_ou_visitante(usuario: Usuario | None = Depends(usuario_atual)):
    return usuario or VISITANTE


async def usuario_ou_guardar(request: Request, db: Session = Depends(get_db),
                             usuario: Usuario | None = Depends(usuario_atual)) -> Usuario:
    """Para os botões de guardar: sem conta, reserva o que foi preenchido e leva ao cadastro."""
    if usuario is not None:
        return usuario
    import json

    from app.models import Rascunho
    from app.security import novo_token

    form = await request.form()
    if not csrf_confere(request, form.get("csrf")):
        raise HTTPException(status_code=400, detail="O formulário expirou. Volte, recarregue a página e tente de novo.")
    campos = [(k[:60], v[:20000]) for k, v in form.multi_items() if k != "csrf" and isinstance(v, str)][:200]
    token, h = novo_token()
    db.add(Rascunho(token_hash=h, caminho=request.url.path[:200], dados=json.dumps(campos)))
    db.commit()
    from app.ia import tem_sinal_de_risco

    risco = any(tem_sinal_de_risco(v) for _, v in campos)
    raise GuardarDepoisDoCadastro(request.url.path, token, risco)


def oferecer_rascunho(request: Request, db: Session = Depends(get_db),
                      usuario: Usuario | None = Depends(usuario_atual)) -> None:
    """Ao voltar logado para a página onde preencheu algo como visitante, oferece guardar."""
    token = request.cookies.get(COOKIE_RASCUNHO)
    if request.method != "GET" or not token or usuario is None:
        return
    import json

    from app.models import Rascunho
    from app.security import hash_token

    r = db.scalar(select(Rascunho).where(Rascunho.token_hash == hash_token(token)))
    if not r or r.caminho != request.url.path:
        return
    campos = json.loads(r.dados)
    db.delete(r)
    db.commit()
    raise TemRascunho(r.caminho, campos)
