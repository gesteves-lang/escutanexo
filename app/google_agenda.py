"""Google Agenda + Meet.

Cada sessão vira um evento na agenda do(a) profissional (as duas agendas ficam
na conta gesteves@escutanexo.com), com link do Google Meet. Funciona quando a
conta de serviço do Google estiver configurada (GOOGLE_SERVICE_ACCOUNT_JSON).
Sem ela, o site funciona normalmente e só não cria o evento.
"""
from __future__ import annotations

import json
import logging
import uuid

from app import config
from app.agenda import utc
from app.models import Sessao

log = logging.getLogger(__name__)
ESCOPOS = ["https://www.googleapis.com/auth/calendar"]


def configurado() -> bool:
    return bool(config.GOOGLE_SERVICE_ACCOUNT_JSON)


def _servico():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build

    info = json.loads(config.GOOGLE_SERVICE_ACCOUNT_JSON)
    credenciais = service_account.Credentials.from_service_account_info(info, scopes=ESCOPOS).with_subject(
        config.GOOGLE_AGENDA_DONO
    )
    return build("calendar", "v3", credentials=credenciais, cache_discovery=False)


def criar_evento(sessao: Sessao) -> bool:
    if not configurado() or sessao.google_evento_id:
        return False
    agenda_id = sessao.profissional.google_agenda_id or "primary"
    corpo = {
        # O nome completo do paciente não vai para a agenda: só o primeiro nome.
        "summary": f"Sessão · {sessao.paciente.primeiro_nome}",
        "description": "Agendado pelo site escutanexo.com",
        "start": {"dateTime": utc(sessao.inicio).isoformat()},
        "end": {"dateTime": utc(sessao.fim).isoformat()},
        "conferenceData": {"createRequest": {"requestId": str(uuid.uuid4()),
                                             "conferenceSolutionKey": {"type": "hangoutsMeet"}}},
        "reminders": {"useDefault": False, "overrides": [{"method": "popup", "minutes": 10}]},
    }
    try:
        evento = _servico().events().insert(calendarId=agenda_id, body=corpo, conferenceDataVersion=1).execute()
        sessao.google_evento_id = evento.get("id", "")
        sessao.link_meet = evento.get("hangoutLink", "") or sessao.link_meet
        return True
    except Exception as erro:
        log.warning("Google Agenda: falha ao criar evento (%s)", erro.__class__.__name__)
        return False


def cancelar_evento(sessao: Sessao) -> bool:
    if not sessao.google_evento_id:
        return False
    if not configurado():
        # Sem conta de serviço: a ponte do Google (Apps Script) apaga o evento na próxima volta.
        sessao.google_cancelar = sessao.google_evento_id
        return False
    try:
        agenda_id = sessao.profissional.google_agenda_id or "primary"
        _servico().events().delete(calendarId=agenda_id, eventId=sessao.google_evento_id).execute()
        return True
    except Exception as erro:
        log.warning("Google Agenda: falha ao cancelar evento (%s)", erro.__class__.__name__)
        return False


def mover_evento(sessao: Sessao) -> bool:
    """Remarcação: muda só o horário do evento (o convite e o link do Meet continuam os mesmos)."""
    if not configurado() or not sessao.google_evento_id:
        return False
    try:
        agenda_id = sessao.profissional.google_agenda_id or "primary"
        _servico().events().patch(calendarId=agenda_id, eventId=sessao.google_evento_id, sendUpdates="all", body={
            "start": {"dateTime": utc(sessao.inicio).isoformat()}, "end": {"dateTime": utc(sessao.fim).isoformat()},
        }).execute()
        return True
    except Exception as erro:
        log.warning("Google Agenda: falha ao mudar o horário do evento (%s)", erro.__class__.__name__)
        sessao.google_mover = True
        return False
