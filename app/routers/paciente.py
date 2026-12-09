"""Área do paciente: painel, agendar horário fixo e minhas sessões."""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import google_agenda
from app.agenda import (AgendaErro, agora_utc, descrever_fixo, eh_pessoa_nova, horarios_livres, primeira_sessao_pendente,
                        reservar_horario_fixo, reservar_primeira_sessao)
from app import config
from app.config import FUSO
from app.database import get_db
from app.models import EntradaDiario, HorarioFixo, Profissional, Sessao, Usuario
from app.notificacoes import avisar_profissional, normalizar_whatsapp
from app.routers.conta import cpf_valido
from app.security import csrf_confere
from urllib.parse import quote

from app.web import exigir_login, pagina, profissionais, usuario_atual

router = APIRouter()


def _ids(usuario: Usuario) -> list[int]:
    return [usuario.id] + ([usuario.casal_com_id] if usuario.casal_com_id else [])


def _proximas(db: Session, usuario: Usuario, limite: int = 5):
    return db.scalars(select(Sessao).where(
        Sessao.paciente_id.in_(_ids(usuario)), Sessao.status == "agendada", Sessao.inicio > agora_utc() - timedelta(hours=1)
    ).order_by(Sessao.inicio).limit(limite)).all()


@router.get("/painel")
def painel(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(exigir_login)):
    if usuario.eh_admin:
        return RedirectResponse("/admin", status_code=303)
    fixos = db.scalars(select(HorarioFixo).where(HorarioFixo.paciente_id.in_(_ids(usuario)), HorarioFixo.ativo.is_(True))).all()
    ultimos = db.scalars(select(EntradaDiario).where(EntradaDiario.usuario_id == usuario.id, EntradaDiario.emocao != "")
                         .order_by(EntradaDiario.criado_em.desc()).limit(7)).all()
    n_diario = len(db.scalars(select(EntradaDiario.id).where(EntradaDiario.usuario_id == usuario.id)).all())
    return pagina(request, "paciente/painel.html", {
        "proximas": _proximas(db, usuario), "fixos": [(f, descrever_fixo(f)) for f in fixos],
        "registros": list(reversed(ultimos)), "n_diario": n_diario, "aba": "painel",
    })


@router.get("/agendar")
def agendar_escolher(request: Request, db: Session = Depends(get_db), usuario: Usuario | None = Depends(usuario_atual)):
    """Qualquer pessoa vê os profissionais e os horários livres; a conta só é pedida na hora de confirmar."""
    if usuario and usuario.profissional_id:
        prof = db.get(Profissional, usuario.profissional_id)
        return RedirectResponse(f"/agendar/{prof.slug}", status_code=303)
    return pagina(request, "paciente/agendar_escolher.html", {"profissionais": profissionais(db), "aba": "agendar"})


@router.get("/agendar/{slug}")
def agendar_horarios(slug: str, request: Request, horario: str = "", db: Session = Depends(get_db),
                     usuario: Usuario | None = Depends(usuario_atual)):
    prof = db.scalar(select(Profissional).where(Profissional.slug == slug, Profissional.ativo.is_(True)))
    if not prof:
        raise HTTPException(404)
    if usuario is None:
        dias = horarios_livres(db, prof, dias=config.DIAS_PARA_ESCOLHER) if config.AGENDA_ABERTA else []
        return pagina(request, "paciente/agendar.html", {
            "prof": prof, "dias": dias, "fixo": None, "fixo_texto": "", "nova": True, "pendente": None,
            "aba": "agendar", "precisa_dados": False, "agenda_aberta": config.AGENDA_ABERTA, "visitante": True})
    if usuario.profissional_id and usuario.profissional_id != prof.id:
        return RedirectResponse("/agendar", status_code=303)
    fixo = db.scalar(select(HorarioFixo).where(HorarioFixo.paciente_id.in_(_ids(usuario)), HorarioFixo.ativo.is_(True)))
    pendente = primeira_sessao_pendente(db, usuario, prof)
    dias = horarios_livres(db, prof, dias=config.DIAS_PARA_ESCOLHER) if not fixo and not pendente and config.AGENDA_ABERTA else []
    return pagina(request, "paciente/agendar.html", {
        "prof": prof, "dias": dias, "fixo": fixo, "fixo_texto": descrever_fixo(fixo) if fixo else "",
        "nova": eh_pessoa_nova(db, usuario, prof), "pendente": pendente,
        "aba": "agendar", "precisa_dados": not (usuario.cpf and usuario.whatsapp),
        "agenda_aberta": config.AGENDA_ABERTA, "escolhido": horario,
    })


@router.post("/agendar/{slug}")
async def agendar_reservar(slug: str, request: Request, db: Session = Depends(get_db),
                           usuario: Usuario | None = Depends(usuario_atual)):
    form = await request.form()
    prof = db.scalar(select(Profissional).where(Profissional.slug == slug, Profissional.ativo.is_(True)))
    if usuario is None:
        # Visitante escolheu o horário: cria a conta (ou entra) e volta com o horário já marcado para confirmar.
        if not prof:
            raise HTTPException(404)
        horario = form.get("horario") or ""
        try:
            datetime.fromisoformat(horario)
        except ValueError:
            horario = ""
        volta = f"/agendar/{prof.slug}" + (f"?horario={quote(horario)}" if horario else "")
        return RedirectResponse(f"/cadastro?proximo={quote(volta, safe='')}", status_code=303)
    if not prof or usuario.eh_admin:
        raise HTTPException(404)
    if not config.AGENDA_ABERTA:
        raise HTTPException(403, "O agendamento pelo site abre em breve. Por enquanto, fale pelo WhatsApp.")

    def erro(msg: str):
        dias = horarios_livres(db, prof, dias=config.DIAS_PARA_ESCOLHER)
        return pagina(request, "paciente/agendar.html", {
            "prof": prof, "dias": dias, "fixo": None, "erro": msg, "aba": "agendar",
            "nova": eh_pessoa_nova(db, usuario, prof), "pendente": None,
            "precisa_dados": not (usuario.cpf and usuario.whatsapp)}, status_code=400)

    if not csrf_confere(request, form.get("csrf")):
        return erro("O formulário expirou. Escolha o horário de novo.")
    if not usuario.cpf or not usuario.whatsapp:
        cpf, whats = form.get("cpf") or "", form.get("whatsapp") or ""
        if not cpf_valido(cpf):
            return erro("Para agendar, informe um CPF válido (usado na nota fiscal).")
        if len(re.sub(r"\D", "", whats)) < 10:
            return erro("Para agendar, informe seu WhatsApp com DDD (é por ele que chegam os lembretes).")
        usuario.cpf = re.sub(r"\D", "", cpf)
        usuario.whatsapp = normalizar_whatsapp(whats)
    if not form.get("ciente"):
        return erro("Confirme que você leu como funciona.")
    if primeira_sessao_pendente(db, usuario, prof):
        return erro("Sua primeira sessão já está marcada. O horário fixo é escolhido depois dela.")
    try:
        inicio = datetime.fromisoformat(form.get("horario") or "").astimezone(FUSO)
        if eh_pessoa_nova(db, usuario, prof):
            primeira = reservar_primeira_sessao(db, usuario, prof, inicio)
        else:
            frequencia = int(form.get("frequencia") or 7)
            hf = reservar_horario_fixo(db, usuario, prof, inicio, frequencia)
            primeira = None
    except (ValueError, AgendaErro) as e:
        db.rollback()
        return erro(str(e) if isinstance(e, AgendaErro) else "Escolha um horário da lista.")
    db.commit()
    if primeira is None:
        primeira = db.scalar(select(Sessao).where(Sessao.horario_fixo_id == hf.id).order_by(Sessao.inicio))
    elif primeira.origem == "primeira":
        avisar_profissional(usuario, "primeira")
    if primeira:
        google_agenda.criar_evento(primeira)
        db.commit()
    return RedirectResponse("/minhas-sessoes?agendado=1", status_code=303)


@router.get("/minhas-sessoes")
def minhas_sessoes(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(exigir_login)):
    if usuario.eh_admin:
        return RedirectResponse("/admin/agenda", status_code=303)
    futuras = _proximas(db, usuario, limite=12)
    passadas = db.scalars(select(Sessao).where(Sessao.paciente_id.in_(_ids(usuario)), Sessao.inicio <= agora_utc())
                          .order_by(Sessao.inicio.desc()).limit(10)).all()
    fixos = db.scalars(select(HorarioFixo).where(HorarioFixo.paciente_id.in_(_ids(usuario)), HorarioFixo.ativo.is_(True))).all()
    prof = db.get(Profissional, usuario.profissional_id) if usuario.profissional_id else None
    return pagina(request, "paciente/minhas_sessoes.html", {
        "futuras": futuras, "passadas": passadas, "fixos": [descrever_fixo(f) for f in fixos], "prof": prof,
        "aba": "sessoes"})
