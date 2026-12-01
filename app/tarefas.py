"""Tarefas automáticas que rodam no servidor."""
from __future__ import annotations

import logging
from datetime import timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import select

from app import google_agenda
from app.agenda import agora_utc, estender_todos_os_fixos
from app.database import SessionLocal
from app.models import Sessao
from app.notificacoes import enviar_lembretes, pedir_avaliacao_google, resumo_do_dia_profissionais

log = logging.getLogger(__name__)


def _com_banco(funcao):
    def executar():
        try:
            with SessionLocal() as db:
                funcao(db)
        except Exception:
            log.exception("Falha na tarefa %s", funcao.__name__)
    executar.__name__ = funcao.__name__
    return executar


def sincronizar_google(db) -> int:
    if not google_agenda.configurado():
        return 0
    n = 0
    for s in db.scalars(select(Sessao).where(
        Sessao.status == "agendada", Sessao.google_evento_id == "",
        Sessao.inicio > agora_utc(), Sessao.inicio < agora_utc() + timedelta(days=21),
    )).all():
        n += int(google_agenda.criar_evento(s))
    db.commit()
    return n


def iniciar_agendador() -> BackgroundScheduler:
    ag = BackgroundScheduler(timezone="America/Sao_Paulo")
    ag.add_job(_com_banco(enviar_lembretes), "interval", minutes=1, id="lembretes", max_instances=1, coalesce=True)
    ag.add_job(_com_banco(sincronizar_google), "interval", minutes=10, id="google", max_instances=1, coalesce=True)
    ag.add_job(_com_banco(estender_todos_os_fixos), "cron", hour=3, minute=10, id="fixos")
    ag.add_job(_com_banco(apagar_rascunhos_velhos), "interval", minutes=30, id="rascunhos", max_instances=1, coalesce=True)
    ag.add_job(_com_banco(pedir_avaliacao_google), "cron", hour=10, minute=30, id="avaliacao")
    ag.add_job(_com_banco(resumo_do_dia_profissionais), "cron", hour=7, minute=30, id="resumo_dia")
    ag.start()
    log.info("Agendador de tarefas iniciado.")
    return ag


def apagar_rascunhos_velhos(db) -> int:
    """O que visitantes preencheram e não guardaram some depois de 2 horas."""
    from datetime import datetime, timedelta, timezone

    from sqlalchemy import delete

    from app.models import Rascunho

    r = db.execute(delete(Rascunho).where(Rascunho.criado_em < datetime.now(timezone.utc) - timedelta(hours=2)))
    db.commit()
    return r.rowcount or 0
