"""Páginas abertas a qualquer visitante."""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse, RedirectResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app import textos as tx
from app.database import get_db
from app.models import Artigo, Newsletter, Profissional, Usuario
from app.security import csrf_confere, ip_do_pedido, limite_formularios
from app.web import pagina, profissionais, usuario_atual

router = APIRouter()


@router.get("/")
def inicio(request: Request, db: Session = Depends(get_db), usuario: Usuario | None = Depends(usuario_atual)):
    artigos = db.scalars(select(Artigo).where(Artigo.publicado.is_(True), Artigo.publico.is_(True))
                         .order_by(Artigo.criado_em.desc()).limit(3)).all()
    return pagina(request, "publico/inicio.html", {"profissionais": profissionais(db), "artigos": artigos,
                                                   "temas": tx.itens("tema")})


@router.get("/guilhermesteves")
@router.get("/giselesteves")
def perfil(request: Request, db: Session = Depends(get_db), usuario: Usuario | None = Depends(usuario_atual)):
    slug = request.url.path.strip("/")
    prof = db.scalar(select(Profissional).where(Profissional.slug == slug))
    if not prof:
        raise HTTPException(404)
    artigos = db.scalars(select(Artigo).where(Artigo.autor_id == prof.id, Artigo.publicado.is_(True),
                                              Artigo.publico.is_(True)).order_by(Artigo.criado_em.desc()).limit(4)).all()
    temas = [t for t in tx.itens("tema") if not t.get("quem") or slug in t["quem"]]
    return pagina(request, f"publico/perfil_{slug}.html", {"prof": prof, "artigos": artigos, "temas": temas})


@router.get("/programas")
def programas_vitrine(request: Request, usuario: Usuario | None = Depends(usuario_atual)):
    return pagina(request, "publico/programas.html", {"programas": tx.itens("programa"), "foto_topo": tx.FOTO("programas_topo")})


@router.get("/programas/{slug}")
def programa_vitrine(slug: str, request: Request, usuario: Usuario | None = Depends(usuario_atual)):
    if slug == "biblioteca":  # a biblioteca pública já tem endereço próprio
        return RedirectResponse("/biblioteca", status_code=301)
    if slug == "checkin":  # o check-in saiu; o diário faz esse papel
        return RedirectResponse("/programas/meescuto", status_code=301)
    prog = tx.item("programa", slug)
    if not prog:
        raise HTTPException(404)
    if usuario:
        return RedirectResponse(f"/app/{slug}", status_code=303)
    por_slug = {t["slug"]: t for t in tx.itens("tema")}
    temas = [por_slug[t] for t in prog.get("temas", []) if t in por_slug]
    det = prog if prog.get("como") else {}
    return pagina(request, "publico/programa.html", {"prog": prog, "det": det, "temas": temas})


@router.get("/biblioteca")
def biblioteca(request: Request, tema: str = "", db: Session = Depends(get_db),
               usuario: Usuario | None = Depends(usuario_atual)):
    q = select(Artigo).where(Artigo.publicado.is_(True))
    if not usuario:
        q = q.where(Artigo.publico.is_(True))
    if tema:
        q = q.where(Artigo.tema == tema)
    artigos = db.scalars(q.order_by(Artigo.criado_em.desc())).all()
    temas = sorted({a.tema for a in db.scalars(select(Artigo).where(Artigo.publicado.is_(True)))})
    return pagina(request, "publico/biblioteca.html", {"artigos": artigos, "temas": temas, "tema": tema})


@router.get("/biblioteca/{slug}")
def artigo(slug: str, request: Request, db: Session = Depends(get_db),
           usuario: Usuario | None = Depends(usuario_atual)):
    a = db.scalar(select(Artigo).where(Artigo.slug == slug, Artigo.publicado.is_(True)))
    if not a or (not a.publico and not usuario):
        raise HTTPException(404)
    return pagina(request, "publico/artigo.html", {"artigo": a})


@router.post("/newsletter")
async def newsletter(request: Request, db: Session = Depends(get_db),
                     usuario: Usuario | None = Depends(usuario_atual)):
    form = await request.form()
    destino = form.get("voltar") or "/"
    if not destino.startswith("/"):
        destino = "/"
    if form.get("site"):  # campo-isca contra robôs
        return RedirectResponse(destino, status_code=303)
    if not csrf_confere(request, form.get("csrf")) or not limite_formularios.permitido("nl:" + ip_do_pedido(request)):
        return RedirectResponse(destino + "?news=erro#newsletter", status_code=303)
    email = (form.get("email") or "").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or not form.get("consentimento"):
        return RedirectResponse(destino + "?news=invalido#newsletter", status_code=303)
    existente = db.scalar(select(Newsletter).where(Newsletter.email == email))
    if existente:
        existente.descadastrado_em = None
    else:
        db.add(Newsletter(email=email, nome=(form.get("nome") or "").strip()[:160], origem=destino[:60]))
    db.commit()
    return RedirectResponse(destino + "?news=ok#newsletter", status_code=303)


@router.get("/privacidade")
def privacidade(request: Request, usuario: Usuario | None = Depends(usuario_atual)):
    return pagina(request, "publico/privacidade.html")


@router.get("/termos")
def termos(request: Request, usuario: Usuario | None = Depends(usuario_atual)):
    return pagina(request, "publico/termos.html")


@router.get("/robots.txt", response_class=PlainTextResponse)
def robots():
    return ("User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /app\nDisallow: /painel\nDisallow: /conta\n"
            f"Disallow: /acesso\nSitemap: {config.SITE_URL}/sitemap.xml\n")


# --- Busca interna --------------------------------------------------------------------------

@router.get("/busca")
def busca(request: Request, q: str = "", db: Session = Depends(get_db)):
    from app.busca import buscar, termo_para_contar
    TEMAS = tx.itens("tema")
    q = (q or "")[:120]
    r = buscar(db, q) if q.strip() else {"q": "", "risco": False, "resultados": []}
    termo = termo_para_contar(q)
    if termo:
        _contar_busca(db, termo, bool(r["resultados"]))
    sugestoes = [t for t in TEMAS if t["slug"] in ("ansiedade", "depressao", "terapia-de-casal", "luto",
                                                     "fim-de-relacionamento", "autoestima", "burnout", "trauma")]
    resposta = pagina(request, "publico/busca.html", {**r, "sugestoes": sugestoes})
    resposta.headers["X-Robots-Tag"] = "noindex, follow"
    return resposta


def _contar_busca(db: Session, termo: str, achou: bool) -> None:
    from app.agenda import agora_utc, local
    from app.models import Visita
    chave = dict(dia=local(agora_utc()).date(), tipo="busca", caminho=termo, origem="", utm_source="", utm_medium="",
                 utm_campaign="", evento="" if achou else "sem_resultado", dispositivo="")
    v = db.scalar(select(Visita).filter_by(**chave))
    if v:
        v.contagem += 1
    else:
        db.add(Visita(**chave, contagem=1))
    try:
        db.commit()
    except Exception:
        db.rollback()


# --- Temas (o que leva à terapia) e guias: páginas para quem pesquisa no Google ----------

@router.get("/terapia-online")
def temas(request: Request):
    from app.conteudo_temas import GRUPOS
    return pagina(request, "publico/temas.html", {"temas": tx.itens("tema"), "grupos": GRUPOS, "guias": tx.itens("guia"),
                                                  "foto_topo": tx.FOTO("temas_topo")})


@router.get("/terapia-online/{slug}")
def tema(slug: str, request: Request, db: Session = Depends(get_db)):
    from app.conteudo_temas import ATUALIZADO
    TEMAS_POR_SLUG = {x["slug"]: x for x in tx.itens("tema")}
    t = TEMAS_POR_SLUG.get(slug)
    if not t:
        raise HTTPException(404)
    profs = [p for p in profissionais(db) if not t.get("quem") or p.slug in t["quem"]]
    relacionados = [TEMAS_POR_SLUG[r] for r in t.get("relacionados", []) if r in TEMAS_POR_SLUG]
    return pagina(request, "publico/tema.html", {"t": t, "profs": profs, "relacionados": relacionados,
                                                 "atualizado": ATUALIZADO})


@router.get("/guia/{slug}")
def guia(slug: str, request: Request, db: Session = Depends(get_db)):
    from app.conteudo_temas import ATUALIZADO
    GUIAS, TEMAS = tx.itens("guia"), tx.itens("tema")
    g = next((x for x in GUIAS if x["slug"] == slug), None)
    if not g:
        raise HTTPException(404)
    outros = [x for x in GUIAS if x["slug"] != slug]
    return pagina(request, "publico/guia.html", {"g": g, "outros": outros, "temas": TEMAS[:10],
                                                 "profs": profissionais(db), "atualizado": ATUALIZADO})


SITEMAP_REVISADO = "2026-12-03"  # atualize quando revisar textos das páginas fixas


@router.get("/sitemap.xml")
def sitemap(db: Session = Depends(get_db)):
    from app.conteudo import PROGRAMAS
    from app.conteudo_temas import GUIAS, TEMAS
    urls = ["/", "/guilhermesteves", "/giselesteves", "/terapia-online", "/programas", "/biblioteca", "/instalar",
            "/privacidade", "/termos"]
    urls += [f"/terapia-online/{t['slug']}" for t in TEMAS] + [f"/guia/{g['slug']}" for g in GUIAS]
    urls += [f"/programas/{p['slug']}" for p in PROGRAMAS if p["slug"] != "biblioteca"]
    # lastmod real: data fixa da última revisão do conteúdo (Google ignora datas que mudam todo dia)
    datas = {u: SITEMAP_REVISADO for u in urls}
    for a in db.scalars(select(Artigo).where(Artigo.publicado.is_(True), Artigo.publico.is_(True))):
        datas[f"/biblioteca/{a.slug}"] = a.criado_em.date().isoformat()
    corpo = "".join(f"<url><loc>{config.SITE_URL}{u}</loc><lastmod>{d}</lastmod></url>" for u, d in datas.items())
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{corpo}</urlset>'
    return Response(xml, media_type="application/xml")


@router.get("/saude", response_class=PlainTextResponse)
def saude():
    return "ok"


@router.get("/avaliacao/parar/{token}")
def parar_avaliacao(token: str, request: Request, db: Session = Depends(get_db)):
    from itsdangerous import BadSignature, URLSafeSerializer

    from app import config
    from app.models import Usuario

    try:
        uid = URLSafeSerializer(config.SECRET_KEY, salt="avaliacao").loads(token)
    except BadSignature:
        raise HTTPException(404)
    u = db.get(Usuario, uid)
    if u:
        u.avaliacao_parar = True
        db.commit()
    return pagina(request, "publico/erro.html", {"titulo": "Pronto", "codigo": 200,
                                                 "mensagem": "Você não vai mais receber o pedido de avaliação. Obrigado."})


@router.get("/sw.js")
def service_worker():
    from fastapi.responses import FileResponse

    from app.web import BASE

    return FileResponse(BASE / "static" / "sw.js", media_type="application/javascript",
                        headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})


@router.get("/manifest.webmanifest")
def manifesto():
    from fastapi.responses import FileResponse

    from app.web import BASE

    return FileResponse(BASE / "static" / "manifest.webmanifest", media_type="application/manifest+json")


@router.get("/offline")
def offline(request: Request):
    return pagina(request, "publico/erro.html", {"titulo": "Sem internet agora", "codigo": 200,
                                                 "mensagem": "Parece que o aparelho está sem conexão. Quando a internet voltar, é só recarregar."})


@router.get("/instalar")
def instalar(request: Request):
    return pagina(request, "publico/instalar.html", {})
