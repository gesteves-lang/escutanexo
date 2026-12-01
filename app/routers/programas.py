"""Programas de autoconhecimento e saúde mental (abas laterais da área logada)."""
from __future__ import annotations

import json
from collections import Counter
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agenda import agora_utc, local
from app.conteudo import (
    AREAS_INTERESSE,
    AREAS_RODA,
    CASAIS,
    CASAIS_AVISO,
    DESAFIOS,
    EMOCOES,
    EMOCOES_POR_SLUG,
    HABITOS_SUGERIDOS,
    PERGUNTAS_REVISAO_SEMANAL,
    QUESTIONARIO_CARREIRA,
    TRILHAS,
    VALORES_TRABALHO,
)
from app.database import get_db
from app.ia import gerar_devolutiva, ia_disponivel, tem_sinal_de_risco
from app.models import (
    Artigo,
    CheckIn,
    DesafioProgresso,
    EntradaDiario,
    Habito,
    HabitoRegistro,
    RespostaPrograma,
    Usuario,
)
from app.security import csrf_confere
from app.notificacoes import avisar_profissional
from app.web import exigir_login, oferecer_rascunho, pagina, usuario_ou_guardar, usuario_ou_visitante

router = APIRouter(prefix="/app", dependencies=[Depends(oferecer_rascunho)])


async def _form(request: Request) -> dict:
    form = await request.form()
    if not csrf_confere(request, form.get("csrf")):
        raise HTTPException(400, "O formulário expirou. Volte e tente de novo.")
    return form


def _hoje() -> date:
    return local(agora_utc()).date()


def _salvar_resposta(db: Session, usuario: Usuario, programa: str, item: str, dados: dict, compartilhar: bool) -> None:
    db.add(RespostaPrograma(usuario_id=usuario.id, programa=programa, item=item,
                            dados=json.dumps(dados, ensure_ascii=False), compartilhar=compartilhar))
    db.commit()
    if compartilhar:
        avisar_profissional(usuario, "compartilhado")


def _respostas(db: Session, usuario: Usuario, programa: str, item: str | None = None, limite: int = 20):
    q = select(RespostaPrograma).where(RespostaPrograma.usuario_id == usuario.id, RespostaPrograma.programa == programa)
    if item:
        q = q.where(RespostaPrograma.item == item)
    linhas = db.scalars(q.order_by(RespostaPrograma.criado_em.desc()).limit(limite)).all()
    return [(r, json.loads(r.dados)) for r in linhas]


# --- Diário MeEscuto ---------------------------------------------------------

@router.get("/meescuto")
def diario(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_visitante)):
    entradas = db.scalars(select(EntradaDiario).where(EntradaDiario.usuario_id == usuario.id)
                          .order_by(EntradaDiario.criado_em.desc()).limit(50)).all()
    return pagina(request, "programas/meescuto.html", {"entradas": entradas, "emocoes": EMOCOES,
                                                        "ia": ia_disponivel(), "aba": "meescuto"})


@router.post("/meescuto")
async def diario_salvar(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_guardar)):
    form = await _form(request)
    conteudo = (form.get("conteudo") or "").strip()
    if not conteudo:
        return RedirectResponse("/app/meescuto?vazio=1", status_code=303)
    emocao = form.get("emocao") if form.get("emocao") in EMOCOES_POR_SLUG else ""
    intensidade = int(form.get("intensidade")) if (form.get("intensidade") or "").isdigit() else None
    e = EntradaDiario(usuario_id=usuario.id, emocao=emocao, intensidade=intensidade, conteudo=conteudo[:20000],
                      compartilhar=bool(form.get("compartilhar")), alerta_risco=tem_sinal_de_risco(conteudo))
    if form.get("devolutiva") or e.alerta_risco:
        e.reflexao_ia = gerar_devolutiva(conteudo, EMOCOES_POR_SLUG.get(emocao, ("", ""))[1])
    db.add(e)
    db.commit()
    if e.alerta_risco:
        avisar_profissional(usuario, "risco")
    elif e.compartilhar:
        avisar_profissional(usuario, "compartilhado")
    return RedirectResponse(f"/app/meescuto/{e.id}", status_code=303)


@router.get("/meescuto/{entrada_id}")
def diario_ver(entrada_id: int, request: Request, db: Session = Depends(get_db),
               usuario: Usuario = Depends(exigir_login)):
    e = db.get(EntradaDiario, entrada_id)
    if not e or e.usuario_id != usuario.id:
        raise HTTPException(404)
    return pagina(request, "programas/meescuto_ver.html", {"e": e, "aba": "meescuto"})


@router.post("/meescuto/{entrada_id}/compartilhar")
async def diario_compartilhar(entrada_id: int, request: Request, db: Session = Depends(get_db),
                              usuario: Usuario = Depends(exigir_login)):
    form = await _form(request)
    e = db.get(EntradaDiario, entrada_id)
    if not e or e.usuario_id != usuario.id:
        raise HTTPException(404)
    antes = e.compartilhar
    e.compartilhar = form.get("valor") == "1"
    db.commit()
    if e.compartilhar and not antes:
        avisar_profissional(usuario, "compartilhado")
    return RedirectResponse(f"/app/meescuto/{e.id}", status_code=303)


# --- Check-in de emoções -----------------------------------------------------

@router.get("/checkin")
def checkin(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_visitante)):
    registros = db.scalars(select(CheckIn).where(CheckIn.usuario_id == usuario.id)
                           .order_by(CheckIn.criado_em.desc()).limit(60)).all()
    ultimos14 = [r for r in registros if local(r.criado_em).date() >= _hoje() - timedelta(days=13)]
    contagem = Counter(r.emocao for r in ultimos14)
    return pagina(request, "programas/checkin.html", {
        "emocoes": EMOCOES, "registros": registros[:20], "contagem": contagem.most_common(),
        "serie": list(reversed(ultimos14)), "aba": "checkin"})


@router.post("/checkin")
async def checkin_salvar(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_guardar)):
    form = await _form(request)
    emocao = form.get("emocao")
    if emocao not in EMOCOES_POR_SLUG:
        return RedirectResponse("/app/checkin?erro=emocao", status_code=303)

    def nota(campo, padrao=None):
        v = form.get(campo) or ""
        return max(1, min(5, int(v))) if v.isdigit() else padrao

    db.add(CheckIn(usuario_id=usuario.id, emocao=emocao, intensidade=nota("intensidade", 3),
                   energia=nota("energia"), sono=nota("sono"), nota=(form.get("nota") or "")[:280]))
    db.commit()
    return RedirectResponse("/app/checkin?ok=1", status_code=303)


# --- Hábitos e desafios -----------------------------------------------------

@router.get("/habitos")
def habitos(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_visitante)):
    hoje = _hoje()
    semana = [hoje - timedelta(days=i) for i in range(6, -1, -1)]
    lista = db.scalars(select(Habito).where(Habito.usuario_id == usuario.id, Habito.ativo.is_(True))
                       .order_by(Habito.criado_em)).all()
    feitos = {(r.habito_id, r.dia) for h in lista for r in h.registros}
    progresso = {}
    for p in db.scalars(select(DesafioProgresso).where(DesafioProgresso.usuario_id == usuario.id)):
        progresso.setdefault(p.desafio, set()).add(p.dia)
    return pagina(request, "programas/habitos.html", {
        "habitos": lista, "semana": semana, "feitos": feitos, "hoje": hoje, "sugeridos": HABITOS_SUGERIDOS,
        "desafios": DESAFIOS, "progresso": progresso, "aba": "habitos"})


@router.post("/habitos")
async def habitos_acao(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_guardar)):
    form = await _form(request)
    acao = form.get("acao")
    if acao == "novo":
        nome = (form.get("nome") or "").strip()[:80]
        total = len(db.scalars(select(Habito.id).where(Habito.usuario_id == usuario.id, Habito.ativo.is_(True))).all())
        if nome and total < 8:
            db.add(Habito(usuario_id=usuario.id, nome=nome, motivo=(form.get("motivo") or "")[:200]))
    elif acao in ("marcar", "remover"):
        h = db.get(Habito, int(form.get("habito_id") or 0))
        if not h or h.usuario_id != usuario.id:
            raise HTTPException(404)
        if acao == "remover":
            h.ativo = False
        else:
            dia = date.fromisoformat(form.get("dia") or _hoje().isoformat())
            if dia > _hoje() or dia < _hoje() - timedelta(days=6):
                raise HTTPException(400, "Só dá para marcar os últimos 7 dias.")
            reg = db.scalar(select(HabitoRegistro).where(HabitoRegistro.habito_id == h.id, HabitoRegistro.dia == dia))
            if reg:
                db.delete(reg)
            else:
                db.add(HabitoRegistro(habito_id=h.id, dia=dia))
    elif acao == "desafio":
        chave, dia = form.get("desafio"), int(form.get("dia") or 0)
        if chave not in DESAFIOS or not 1 <= dia <= len(DESAFIOS[chave]["dias"]):
            raise HTTPException(400)
        if not db.scalar(select(DesafioProgresso).where(DesafioProgresso.usuario_id == usuario.id,
                                                        DesafioProgresso.desafio == chave, DesafioProgresso.dia == dia)):
            db.add(DesafioProgresso(usuario_id=usuario.id, desafio=chave, dia=dia,
                                    anotacao=(form.get("anotacao") or "")[:2000]))
    db.commit()
    return RedirectResponse("/app/habitos" + ("#desafios" if acao == "desafio" else ""), status_code=303)


# --- Habilidades emocionais --------------------------------------------------

@router.get("/habilidades")
def habilidades(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_visitante)):
    feitas = {r.item for r, _ in _respostas(db, usuario, "habilidades", limite=200)}
    return pagina(request, "programas/habilidades.html", {"trilhas": TRILHAS, "feitas": feitas, "aba": "habilidades"})


@router.get("/habilidades/{trilha}/{licao}")
def licao(trilha: str, licao: str, request: Request, direto: int = 0, db: Session = Depends(get_db),
          usuario: Usuario = Depends(usuario_ou_visitante)):
    t = TRILHAS.get(trilha)
    item = next((l for l in (t or {}).get("licoes", []) if l["id"] == licao), None)
    if not item:
        raise HTTPException(404)
    anteriores = _respostas(db, usuario, "habilidades", licao, limite=5)
    return pagina(request, "programas/licao.html", {"trilha_slug": trilha, "trilha": t, "licao": item,
                                                    "direto": bool(direto), "anteriores": anteriores, "aba": "habilidades"})


@router.post("/habilidades/{trilha}/{licao}")
async def licao_salvar(trilha: str, licao: str, request: Request, db: Session = Depends(get_db),
                       usuario: Usuario = Depends(usuario_ou_guardar)):
    form = await _form(request)
    t = TRILHAS.get(trilha)
    item = next((l for l in (t or {}).get("licoes", []) if l["id"] == licao), None)
    if not item:
        raise HTTPException(404)
    respostas = {p: (form.get(f"r{i}") or "").strip()[:3000] for i, p in enumerate(item["perguntas"])}
    if any(respostas.values()):
        _salvar_resposta(db, usuario, "habilidades", licao, respostas, bool(form.get("compartilhar")))
    return RedirectResponse(f"/app/habilidades/{trilha}/{licao}?salvo=1", status_code=303)


# --- Área do casal -------------------------------------------------------------

@router.get("/casais")
def casais(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_visitante)):
    feitas = {r.item for r, _ in _respostas(db, usuario, "casais", limite=200)}
    return pagina(request, "programas/casais.html", {"exercicios": CASAIS, "aviso": CASAIS_AVISO,
                                                     "feitas": feitas, "aba": "casais"})


@router.get("/casais/{item}")
def casal_exercicio(item: str, request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_visitante)):
    ex = next((c for c in CASAIS if c["id"] == item), None)
    if not ex:
        raise HTTPException(404)
    return pagina(request, "programas/casal_exercicio.html", {
        "ex": ex, "aviso": CASAIS_AVISO, "anteriores": _respostas(db, usuario, "casais", item, 5), "aba": "casais"})


@router.post("/casais/{item}")
async def casal_salvar(item: str, request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_guardar)):
    form = await _form(request)
    ex = next((c for c in CASAIS if c["id"] == item), None)
    if not ex:
        raise HTTPException(404)
    respostas = {p: (form.get(f"r{i}") or "").strip()[:3000] for i, p in enumerate(ex["perguntas"])}
    if any(respostas.values()):
        _salvar_resposta(db, usuario, "casais", item, respostas, bool(form.get("compartilhar")))
    return RedirectResponse(f"/app/casais/{item}?salvo=1", status_code=303)


# --- Orientação profissional ------------------------------------------------

@router.get("/carreira")
def carreira(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_visitante)):
    ultimo = _respostas(db, usuario, "carreira", "questionario", 1)
    resultado = None
    if ultimo:
        dados = ultimo[0][1]
        resultado = [(AREAS_INTERESSE[a], pts) for a, pts in sorted(dados["pontos"].items(), key=lambda x: -x[1])]
        resultado = {"areas": resultado, "valores": dados.get("valores", []), "quando": ultimo[0][0].criado_em}
    return pagina(request, "programas/carreira.html", {"perguntas": QUESTIONARIO_CARREIRA, "valores": VALORES_TRABALHO,
                                                       "resultado": resultado, "refazer": request.query_params.get("refazer"),
                                                       "aba": "carreira"})


@router.post("/carreira")
async def carreira_salvar(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_guardar)):
    form = await _form(request)
    pontos = {a: 0 for a in AREAS_INTERESSE}
    respondidas = 0
    for i, (area, _) in enumerate(QUESTIONARIO_CARREIRA):
        v = form.get(f"q{i}") or ""
        if v.isdigit():
            pontos[area] += max(0, min(4, int(v)))
            respondidas += 1
    if respondidas < len(QUESTIONARIO_CARREIRA) // 2:
        return RedirectResponse("/app/carreira?refazer=1&incompleto=1", status_code=303)
    valores = [v for v in form.getlist("valores") if v in VALORES_TRABALHO][:3]
    _salvar_resposta(db, usuario, "carreira", "questionario", {"pontos": pontos, "valores": valores},
                     bool(form.get("compartilhar")))
    return RedirectResponse("/app/carreira", status_code=303)


# --- Mentoria de vida ----------------------------------------------------------

@router.get("/mentoria")
def mentoria(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_visitante)):
    roda = _respostas(db, usuario, "mentoria", "roda", 2)
    metas = _respostas(db, usuario, "mentoria", "metas", 1)
    revisoes = _respostas(db, usuario, "mentoria", "revisao", 4)
    return pagina(request, "programas/mentoria.html", {
        "areas": AREAS_RODA, "roda": roda[0][1] if roda else None, "roda_anterior": roda[1][1] if len(roda) > 1 else None,
        "metas": metas[0][1] if metas else None, "revisoes": revisoes, "perguntas_revisao": PERGUNTAS_REVISAO_SEMANAL,
        "aba": "mentoria"})


@router.post("/mentoria")
async def mentoria_salvar(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_guardar)):
    form = await _form(request)
    acao = form.get("acao")
    if acao == "roda":
        dados = {a: max(0, min(10, int(form.get(a) or 0))) for a, _ in AREAS_RODA if (form.get(a) or "").isdigit()}
        if dados:
            _salvar_resposta(db, usuario, "mentoria", "roda", dados, bool(form.get("compartilhar")))
    elif acao == "metas":
        metas = [{"meta": (form.get(f"meta{i}") or "").strip()[:200], "passo": (form.get(f"passo{i}") or "").strip()[:200]}
                 for i in range(3)]
        metas = [m for m in metas if m["meta"]]
        if metas:
            _salvar_resposta(db, usuario, "mentoria", "metas", {"metas": metas}, bool(form.get("compartilhar")))
    elif acao == "revisao":
        dados = {p: (form.get(f"r{i}") or "").strip()[:1000] for i, p in enumerate(PERGUNTAS_REVISAO_SEMANAL)}
        if any(dados.values()):
            _salvar_resposta(db, usuario, "mentoria", "revisao", dados, bool(form.get("compartilhar")))
    return RedirectResponse("/app/mentoria?salvo=" + (acao or ""), status_code=303)


# --- Biblioteca (versão da área logada) --------------------------------------

@router.get("/biblioteca")
def biblioteca_logada(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_ou_visitante)):
    q = select(Artigo).where(Artigo.publicado.is_(True))
    if usuario.id < 0:
        q = q.where(Artigo.publico.is_(True))
    artigos = db.scalars(q.order_by(Artigo.criado_em.desc())).all()
    return pagina(request, "programas/biblioteca.html", {"artigos": artigos, "aba": "biblioteca"})
