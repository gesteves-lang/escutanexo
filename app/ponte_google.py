"""Ponte com o Google de Guilherme (Apps Script rodando na conta gesteves@escutanexo.com).

A cada 5 minutos o script do Google pergunta ao site o que fazer:
- criar na agenda as sessões marcadas (com link do Meet e convite para o e-mail do paciente);
- apagar da agenda as sessões desmarcadas ou remarcadas;
- enviar os e-mails do site (esqueci a senha, link de acesso, pedidos de avaliação).
Assim nenhuma senha ou chave do Google precisa ficar no servidor.
"""
from __future__ import annotations

import hmac
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app import ajustes, config
from app.agenda import agora_utc, local, utc
from app.database import get_db
from app.models import EmailFila, Sessao, Usuario
from app.security import hash_token, novo_token

router = APIRouter(prefix="/api/ponte")
HORIZONTE_DIAS = 14  # cria na agenda as sessões das próximas 2 semanas (o resto entra aos poucos)


def nova_chave(db: Session) -> str:
    token, h = novo_token()
    ajustes.gravar(db, "ponte_chave_hash", h)
    return token


def ativa() -> bool:
    ultimo = ajustes.ler("ponte_ultimo_contato")
    if not ultimo:
        return False
    try:
        return datetime.now(timezone.utc) - datetime.fromisoformat(ultimo) < timedelta(minutes=30)
    except ValueError:
        return False


def enfileirar_email(para: str, assunto: str, texto: str) -> None:
    from app.database import SessionLocal

    with SessionLocal() as db:
        db.add(EmailFila(para=para[:255], assunto=assunto[:200], texto=texto))
        db.commit()


def _conferir(request: Request) -> None:
    esperado = ajustes.ler("ponte_chave_hash")
    recebido = request.headers.get("X-Ponte", "")
    if not esperado or not recebido or not hmac.compare_digest(hash_token(recebido), esperado):
        raise HTTPException(status_code=403, detail="Chave da ponte inválida.")


def _marcar_contato(db: Session) -> None:
    ajustes.gravar(db, "ponte_ultimo_contato", datetime.now(timezone.utc).isoformat())


def _convidados(s: Sessao) -> list[str]:
    emails = []
    for u in (s.paciente, s.paciente.casal_com):
        if u and u.email and u.email not in emails:
            emails.append(u.email)
    return emails


@router.get("/pendentes")
def pendentes(request: Request, db: Session = Depends(get_db)):
    _conferir(request)
    _marcar_contato(db)
    agora = agora_utc()
    criar = []
    for s in db.scalars(select(Sessao).where(
            Sessao.status == "agendada", Sessao.google_evento_id == "",
            Sessao.inicio > agora + timedelta(minutes=10), Sessao.inicio < agora + timedelta(days=HORIZONTE_DIAS))
            .order_by(Sessao.inicio).limit(40)):
        prof = s.profissional
        criar.append({
            "id": s.id, "prof": prof.slug,
            "inicio": local(s.inicio).isoformat(), "fim": local(s.fim).isoformat(),
            "titulo": f"Sessão Rede Nexo · {s.paciente.primeiro_nome} com {prof.nome_curto}",
            "descricao": (f"Sessão online com {prof.nome} ({prof.titulo}).\n"
                          "Entre pelo botão do Google Meet deste convite, de um lugar reservado.\n"
                          f"Para mudar ou faltar, avise {prof.nome_curto} pelo WhatsApp: https://wa.me/{prof.whatsapp}\n"
                          f"Suas sessões: {config.SITE_URL}/minhas-sessoes"),
            "convidados": _convidados(s),
        })
    cancelar = [{"id": s.id, "prof": s.profissional.slug, "evento": s.google_cancelar or s.google_evento_id}
                for s in db.scalars(select(Sessao).where(or_(
                    Sessao.google_cancelar != "",
                    (Sessao.status == "desmarcada") & (Sessao.google_evento_id != ""))).limit(40))]
    emails = [{"id": e.id, "para": e.para, "assunto": e.assunto, "texto": e.texto}
              for e in db.scalars(select(EmailFila).where(EmailFila.enviado_em.is_(None)).order_by(EmailFila.id).limit(30))]
    return {"criar": criar, "cancelar": cancelar, "emails": emails}


@router.post("/confirmar")
async def confirmar(request: Request, db: Session = Depends(get_db)):
    _conferir(request)
    dados = await request.json()
    for c in dados.get("criados", []):
        s = db.get(Sessao, int(c.get("id", 0)))
        if s and not s.google_evento_id:
            s.google_evento_id = str(c.get("evento", ""))[:255]
            if c.get("meet") and not s.link_meet:
                s.link_meet = str(c["meet"])[:255]
    for sid in dados.get("cancelados", []):
        s = db.get(Sessao, int(sid))
        if s:
            s.google_cancelar = ""
            if s.status == "desmarcada":
                s.google_evento_id = ""
    agora = datetime.now(timezone.utc)
    for eid in dados.get("emails", []):
        e = db.get(EmailFila, int(eid))
        if e:
            e.enviado_em = agora
    if dados.get("erros"):
        ajustes.gravar(db, "ponte_ultimos_erros", "\n".join(str(x)[:200] for x in dados["erros"][:10]))
    _marcar_contato(db)
    db.commit()
    return {"ok": True}


def codigo_script(chave: str) -> str:
    return SCRIPT.replace("{{SITE}}", config.SITE_URL).replace("{{CHAVE}}", chave)


SCRIPT = r"""/* Ponte Rede Nexo <-> Google (agenda com Meet e e-mails do site).
   Roda na conta gesteves@escutanexo.com. Não altere a CHAVE. */
const SITE = '{{SITE}}';
const CHAVE = '{{CHAVE}}';
const AGENDA_GISELE = 'Gisele Miranda · Atendimentos';
const EMAIL_GISELE = 'contatogiselemiranda@gmail.com';

/* Rode esta função UMA vez (botão Executar). Depois tudo funciona sozinho a cada 5 minutos. */
function instalar() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('sincronizar').timeBased().everyMinutes(5).create();
  agendaDe('giselesteves');
  sincronizar();
}

function agendaDe(slug) {
  if (slug !== 'giselesteves') return 'primary';
  var props = PropertiesService.getScriptProperties();
  var id = props.getProperty('agenda_gisele');
  if (id) return id;
  var existentes = CalendarApp.getCalendarsByName(AGENDA_GISELE);
  var cal = existentes.length ? existentes[0] : CalendarApp.createCalendar(AGENDA_GISELE, {timeZone: 'America/Sao_Paulo'});
  id = cal.getId();
  props.setProperty('agenda_gisele', id);
  try { Calendar.Acl.insert({role: 'writer', scope: {type: 'user', value: EMAIL_GISELE}}, id); } catch (e) {}
  return id;
}

function chamar(caminho, corpo) {
  var op = {method: corpo ? 'post' : 'get', headers: {'X-Ponte': CHAVE}, muteHttpExceptions: true, contentType: 'application/json'};
  if (corpo) op.payload = JSON.stringify(corpo);
  var r = UrlFetchApp.fetch(SITE + caminho, op);
  if (r.getResponseCode() >= 300) throw new Error('O site respondeu ' + r.getResponseCode());
  return JSON.parse(r.getContentText());
}

function sincronizar() {
  var p = chamar('/api/ponte/pendentes');
  var res = {criados: [], cancelados: [], emails: [], erros: []};
  p.criar.forEach(function (s) {
    try {
      var ev = {
        summary: s.titulo, description: s.descricao,
        start: {dateTime: s.inicio, timeZone: 'America/Sao_Paulo'},
        end: {dateTime: s.fim, timeZone: 'America/Sao_Paulo'},
        attendees: s.convidados.map(function (e) { return {email: e}; }),
        visibility: 'private', guestsCanSeeOtherGuests: false, guestsCanInviteOthers: false,
        conferenceData: {createRequest: {requestId: 'nexo-' + s.id + '-' + Date.now(), conferenceSolutionKey: {type: 'hangoutsMeet'}}},
        reminders: {useDefault: false, overrides: [{method: 'popup', minutes: 10}]}
      };
      var criado = Calendar.Events.insert(ev, agendaDe(s.prof), {conferenceDataVersion: 1, sendUpdates: s.convidados.length ? 'all' : 'none'});
      res.criados.push({id: s.id, evento: criado.id, meet: criado.hangoutLink || ''});
    } catch (e) { res.erros.push('agenda ' + s.id + ': ' + e.message); }
  });
  p.cancelar.forEach(function (c) {
    try { Calendar.Events.remove(agendaDe(c.prof), c.evento, {sendUpdates: 'all'}); } catch (e) {}
    res.cancelados.push(c.id);
  });
  p.emails.forEach(function (m) {
    try { MailApp.sendEmail({to: m.para, subject: m.assunto, body: m.texto, name: 'Rede Nexo'}); res.emails.push(m.id); }
    catch (e) { res.erros.push('email ' + m.id + ': ' + e.message); }
  });
  chamar('/api/ponte/confirmar', res);
}
"""
