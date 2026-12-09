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
from app.agenda import agora_utc, local
from app.database import get_db
from app.models import EmailFila, Sessao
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


EMAIL_AGENDA_PADRAO = {"giselesteves": "contatogiselemiranda@gmail.com"}


def email_agenda_profissional(slug: str) -> str:
    """E-mail pessoal onde o/a profissional quer receber as próprias sessões e lembretes do Google Agenda."""
    return ajustes.ler(f"email_agenda_{slug}") or EMAIL_AGENDA_PADRAO.get(slug, "")


def _convidados(s: Sessao) -> list[str]:
    emails = []
    for u in (s.paciente, s.paciente.casal_com):
        if u and u.email and u.convite_agenda is not False and u.email not in emails:
            emails.append(u.email)
    prof = email_agenda_profissional(s.profissional.slug) if s.profissional else ""
    if prof and prof not in emails:
        emails.append(prof)
    return emails


@router.post("/parear")
async def parear(request: Request, db: Session = Depends(get_db)):
    """O script do Google se apresenta com uma chave que ele mesmo criou; um admin aprova no site."""
    dados = await request.json()
    chave = str(dados.get("chave", ""))
    if len(chave) < 40:
        raise HTTPException(400, "Chave curta demais.")
    h = hash_token(chave)
    ajustes.gravar(db, "ponte_pendente_hash", h)
    ajustes.gravar(db, "ponte_pendente_em", datetime.now(timezone.utc).isoformat())
    return {"codigo": codigo_de(h)}


def codigo_de(h: str) -> str:
    return h[:6].upper()


def aprovar_pendente(db: Session) -> bool:
    h = ajustes.ler("ponte_pendente_hash")
    em = ajustes.ler("ponte_pendente_em")
    if not h or not em:
        return False
    if datetime.now(timezone.utc) - datetime.fromisoformat(em) > timedelta(hours=2):
        return False
    ajustes.gravar(db, "ponte_chave_hash", h)
    ajustes.gravar(db, "ponte_pendente_hash", "")
    return True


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
            "titulo": f"Sessão Grupo Nexo · {s.paciente.primeiro_nome} com {prof.nome_curto}",
            "descricao": (f"Sessão online com {prof.nome} ({prof.titulo}).\n"
                          "Entre pelo botão do Google Meet deste convite, de um lugar reservado.\n"
                          f"Para mudar ou faltar, avise {prof.nome_curto} pelo WhatsApp: https://wa.me/{prof.whatsapp}\n"
                          f"Suas sessões: {config.SITE_URL}/minhas-sessoes"),
            "convidados": _convidados(s),
            "meet": s.link_meet or "",
        })
    # Remarcadas: o mesmo evento muda de horário (mesmo convite e mesmo link do Meet).
    mover = [{"id": s.id, "prof": s.profissional.slug, "evento": s.google_evento_id,
              "inicio": local(s.inicio).isoformat(), "fim": local(s.fim).isoformat()}
             for s in db.scalars(select(Sessao).where(
                 Sessao.google_mover.is_(True), Sessao.google_evento_id != "", Sessao.status == "agendada").limit(40))]
    cancelar = [{"id": s.id, "prof": s.profissional.slug, "evento": s.google_cancelar or s.google_evento_id}
                for s in db.scalars(select(Sessao).where(or_(
                    Sessao.google_cancelar != "",
                    (Sessao.status == "desmarcada") & (Sessao.google_evento_id != ""))).limit(40))]
    emails = [{"id": e.id, "para": e.para, "assunto": e.assunto, "texto": e.texto}
              for e in db.scalars(select(EmailFila).where(EmailFila.enviado_em.is_(None)).order_by(EmailFila.id).limit(30))]
    salas = {slug: config.sala_meet(slug) for slug in config.SALAS_MEET_PADRAO}
    return {"criar": criar, "mover": mover, "cancelar": cancelar, "emails": emails, "salas_fixas": salas}


@router.get("/copia")
def copia(request: Request):
    """Entrega à ponte a cópia mais recente do banco, trancada com a chave BACKUP_CHAVE."""
    from fastapi.responses import Response

    from app import copia_seguranca

    _conferir(request)
    c = copia_seguranca.trancada()
    if not c:
        raise HTTPException(404, "Sem cópia ou sem chave.")
    nome, dados = c
    return Response(content=dados, media_type="application/octet-stream", headers={"X-Arquivo": nome})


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
    for sid in dados.get("movidos", []):
        s = db.get(Sessao, int(sid))
        if s:
            s.google_mover = False
    for sid in dados.get("perdidos", []):  # o evento não existe mais no Google: cria de novo, com o mesmo link
        s = db.get(Sessao, int(sid))
        if s:
            s.google_mover = False
            s.google_evento_id = ""
    if dados.get("versao"):
        ajustes.gravar(db, "ponte_versao", str(dados["versao"])[:10])
    for r in dados.get("renovados", []):
        s = db.scalar(select(Sessao).where(Sessao.google_evento_id == str(r.get("evento", ""))))
        if s and str(r.get("meet", "")).startswith("https://meet.google.com/"):
            s.link_meet = str(r["meet"])[:255]
    if str(dados.get("sala_gisele", "")).startswith("https://meet.google.com/"):
        ajustes.gravar(db, "sala_meet_giselesteves", str(dados["sala_gisele"])[:255])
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
    elif (dados.get("criados") or dados.get("emails") or dados.get("cancelados") or dados.get("renovados")
          or dados.get("movidos")):
        ajustes.gravar(db, "ponte_ultimos_erros", "")
    _marcar_contato(db)
    db.commit()
    return {"ok": True}


def codigo_script() -> str:
    return SCRIPT.replace("{{SITE}}", config.SITE_URL)


SCRIPT = r"""/* Ponte Grupo Nexo <-> Google: sessões na agenda com Meet (convite ao paciente) e e-mails do site.
   Roda na conta gesteves@escutanexo.com. Não guarda nenhuma senha: na primeira vez, cria uma chave própria
   e pede aprovação na administração do site (Google Agenda e e-mail). */
var SITE = '{{SITE}}';
var AGENDA_GISELE = 'Gisele Miranda · Atendimentos';
var EMAIL_GISELE = 'contatogiselemiranda@gmail.com';
var API = 'https://www.googleapis.com/calendar/v3';

/* Rode esta função UMA vez (botão Executar). */
function instalar() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('sincronizar').timeBased().everyMinutes(5).create();
  var props = PropertiesService.getScriptProperties();
  var chave = props.getProperty('chave');
  if (!chave) {
    chave = Utilities.getUuid().replace(/-/g, '') + Utilities.getUuid().replace(/-/g, '');
    props.setProperty('chave', chave);
  }
  var r = UrlFetchApp.fetch(SITE + '/api/ponte/parear', {method: 'post', contentType: 'application/json',
    payload: JSON.stringify({chave: chave}), muteHttpExceptions: true});
  agendaDe('giselesteves');
  Logger.log('Pedido de ligação enviado. Código para conferir no site: ' + r.getContentText());
}

function chave() { return PropertiesService.getScriptProperties().getProperty('chave'); }

function google(metodo, caminho, corpo, params) {
  var url = API + caminho + (params ? '?' + Object.keys(params).map(function (k) { return k + '=' + encodeURIComponent(params[k]); }).join('&') : '');
  var op = {method: metodo, headers: {Authorization: 'Bearer ' + ScriptApp.getOAuthToken()}, muteHttpExceptions: true, contentType: 'application/json'};
  if (corpo) op.payload = JSON.stringify(corpo);
  var r = UrlFetchApp.fetch(url, op);
  if (r.getResponseCode() >= 300 && r.getResponseCode() !== 404 && r.getResponseCode() !== 410) throw new Error('Google ' + r.getResponseCode() + ': ' + r.getContentText().slice(0, 200));
  return r.getContentText() ? JSON.parse(r.getContentText()) : {};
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
  try { google('post', '/calendars/' + encodeURIComponent(id) + '/acl', {role: 'writer', scope: {type: 'user', value: EMAIL_GISELE}}); } catch (e) {}
  return id;
}

/* Rode UMA vez depois de abrir as salas no painel do Workspace (Meet > Tipo de acesso: Aberto):
   troca o link do Meet das sessões já marcadas da Gisele (e da sala fixa dela) por um link novo, que já nasce
   aberto. O paciente não recebe e-mail; o evento só passa a mostrar o link novo, e o site também. */
var SALA_FIXA_GISELE = 'wcb-taha-ujw';
function novoMeet(agenda, ev) {
  google('patch', '/calendars/' + encodeURIComponent(agenda) + '/events/' + encodeURIComponent(ev.id),
    {conferenceData: null}, {conferenceDataVersion: 1, sendUpdates: 'none'});
  var novo = google('patch', '/calendars/' + encodeURIComponent(agenda) + '/events/' + encodeURIComponent(ev.id),
    {conferenceData: {createRequest: {requestId: 'nexo-renova-' + ev.id + '-' + Date.now(), conferenceSolutionKey: {type: 'hangoutsMeet'}}}},
    {conferenceDataVersion: 1, sendUpdates: 'none'});
  return novo.hangoutLink || '';
}
function renovarSalasGisele() {
  var agenda = agendaDe('giselesteves');
  var agora = new Date(), fim = new Date(agora.getTime() + 180 * 864e5);
  var res = {criados: [], cancelados: [], emails: [], erros: [], renovados: []}, token = '';
  do {
    var params = {timeMin: agora.toISOString(), timeMax: fim.toISOString(), singleEvents: 'true', maxResults: '250'};
    if (token) params.pageToken = token;
    var lista = google('get', '/calendars/' + encodeURIComponent(agenda) + '/events', null, params);
    (lista.items || []).forEach(function (ev) {
      if (!ev.hangoutLink) return;
      try { res.renovados.push({evento: ev.id, meet: novoMeet(agenda, ev)}); } catch (e) { res.erros.push('renovar ' + ev.id + ': ' + e.message); }
    });
    token = lista.nextPageToken || '';
  } while (token);
  var fixa = google('get', '/calendars/primary/events', null, {q: 'Gisele', timeMin: '2027-12-30T00:00:00Z', timeMax: '2028-01-02T00:00:00Z', singleEvents: 'true'});
  (fixa.items || []).forEach(function (ev) {
    if (ev.hangoutLink && ev.hangoutLink.indexOf(SALA_FIXA_GISELE) >= 0) {
      try { res.sala_gisele = novoMeet('primary', ev); } catch (e) { res.erros.push('sala fixa: ' + e.message); }
    }
  });
  site('/api/ponte/confirmar', res);
  Logger.log('Links novos: ' + res.renovados.length + ' sessões' + (res.sala_gisele ? ' + sala fixa ' + res.sala_gisele : '') +
    (res.erros.length ? ' | erros: ' + res.erros.slice(0, 3).join(' / ') : ''));
}

/* Teste: cria agora uma sessão de 30 min na agenda da Gisele, com convite para ela, e mostra o link no registro. */
function testeMeetGisele() {
  var inicio = new Date(Date.now() + 2 * 60000), fim = new Date(inicio.getTime() + 30 * 60000);
  var ev = google('post', '/calendars/' + encodeURIComponent(agendaDe('giselesteves')) + '/events', {
    summary: 'Teste do Meet · Gisele', description: 'Teste: a sala deve abrir direto, sem pedir para participar.',
    start: {dateTime: inicio.toISOString()}, end: {dateTime: fim.toISOString()},
    attendees: [{email: EMAIL_GISELE}],
    conferenceData: {createRequest: {requestId: 'nexo-teste-' + Date.now(), conferenceSolutionKey: {type: 'hangoutsMeet'}}}
  }, {conferenceDataVersion: 1, sendUpdates: 'all'});
  ajustarSala(ev.hangoutLink, 'OPEN');
  var codigo = ev.hangoutLink.split('/').pop();
  Logger.log('Link do teste: ' + ev.hangoutLink + ' | acesso: ' + JSON.stringify(meet('get', 'spaces/' + codigo).config));
}

/* Quem entra na sala do Meet (precisa do projeto do Google Cloud com a "Google Meet API" ligada).
   As salas do Guilherme e da Gisele são ABERTAS: quem tem o link entra direto, sem esperar aceitação
   (decisão do Guilherme em 08/12/2026, depois de pacientes ficarem presos na porta). */
var ACESSO = {giselesteves: 'OPEN', guilhermesteves: 'OPEN'};
function acessoDe(slug) { return ACESSO[slug] || 'OPEN'; }
function meet(metodo, caminho, corpo) {
  var op = {method: metodo, headers: {Authorization: 'Bearer ' + ScriptApp.getOAuthToken()}, muteHttpExceptions: true, contentType: 'application/json'};
  if (corpo) op.payload = JSON.stringify(corpo);
  var r = UrlFetchApp.fetch('https://meet.googleapis.com/v2/' + caminho, op);
  if (r.getResponseCode() >= 300) throw new Error('Meet ' + r.getResponseCode() + ': ' + r.getContentText().slice(0, 300));
  return JSON.parse(r.getContentText() || '{}');
}
function ajustarSala(link, tipo) {
  var codigo = String(link).split('?')[0].split('/').pop();
  var sala = meet('get', 'spaces/' + codigo);
  if (sala.config && sala.config.accessType === tipo) return false;
  meet('patch', sala.name + '?updateMask=config.accessType', {config: {accessType: tipo}});
  return true;
}
/* Rode UMA vez: acerta as salas de todas as sessões já marcadas (6 meses) e as salas fixas. */
function ajustarSalas() {
  var n = 0, erros = [];
  ['guilhermesteves', 'giselesteves'].forEach(function (slug) {
    var agenda = agendaDe(slug), agora = new Date(), fim = new Date(agora.getTime() + 180 * 864e5), token = '';
    do {
      var params = {timeMin: agora.toISOString(), timeMax: fim.toISOString(), singleEvents: 'true', maxResults: '250', q: 'Nexo'};
      if (token) params.pageToken = token;
      var lista = google('get', '/calendars/' + encodeURIComponent(agenda) + '/events', null, params);
      (lista.items || []).forEach(function (ev) {
        if (!ev.hangoutLink) return;
        try { if (ajustarSala(ev.hangoutLink, acessoDe(slug))) n++; } catch (e) { erros.push(slug + ' ' + ev.id + ': ' + e.message); }
        Utilities.sleep(150);
      });
      token = lista.nextPageToken || '';
    } while (token);
  });
  var p = site('/api/ponte/pendentes') || {};
  Object.keys(p.salas_fixas || {}).forEach(function (slug) {
    try { if (ajustarSala(p.salas_fixas[slug], acessoDe(slug))) n++; } catch (e) { erros.push('sala fixa ' + slug + ': ' + e.message); }
  });
  Logger.log('Salas acertadas: ' + n + (erros.length ? ' | erros (' + erros.length + '): ' + erros.slice(0, 3).join(' / ') : ''));
}
/* Teste rápido: mostra o tipo de acesso das salas fixas. */
function verSalas() {
  var p = site('/api/ponte/pendentes') || {};
  Object.keys(p.salas_fixas || {}).forEach(function (slug) {
    var codigo = String(p.salas_fixas[slug]).split('/').pop();
    try { Logger.log(slug + ' ' + codigo + ': ' + JSON.stringify(meet('get', 'spaces/' + codigo).config)); } catch (e) { Logger.log(slug + ': ' + e.message); }
  });
}

/* Cópia do banco no Drive (trancada). Rode instalarCopia() UMA vez: ela agenda copiarBanco() todo dia às 4h. */
var PASTA_COPIAS = 'Rede Nexo · Cópias do banco (trancadas)';
function instalarCopia() {
  ScriptApp.getProjectTriggers().forEach(function (t) { if (t.getHandlerFunction() === 'copiarBanco') ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('copiarBanco').timeBased().atHour(4).everyDays(1).inTimezone('America/Sao_Paulo').create();
  copiarBanco();
}
function copiarBanco() {
  var r = UrlFetchApp.fetch(SITE + '/api/ponte/copia', {headers: {'X-Ponte': chave()}, muteHttpExceptions: true});
  if (r.getResponseCode() !== 200) { Logger.log('Sem cópia nova: ' + r.getResponseCode()); return; }
  var h = r.getAllHeaders(), nome = h['x-arquivo'] || h['X-Arquivo'] || ('nexo-' + new Date().toISOString().slice(0, 10) + '.trancado');
  var pastas = DriveApp.getFoldersByName(PASTA_COPIAS);
  var pasta = pastas.hasNext() ? pastas.next() : DriveApp.createFolder(PASTA_COPIAS);
  if (pasta.getFilesByName(nome).hasNext()) { Logger.log('Já guardada: ' + nome); return; }
  pasta.createFile(r.getBlob().setName(nome));
  var todos = [], it = pasta.getFiles();
  while (it.hasNext()) todos.push(it.next());
  todos.sort(function (a, b) { return b.getName() < a.getName() ? -1 : 1; });
  todos.slice(30).forEach(function (f) { f.setTrashed(true); });
  Logger.log('Cópia guardada no Drive: ' + nome);
}

function site(caminho, corpo) {
  var op = {method: corpo ? 'post' : 'get', headers: {'X-Ponte': chave()}, muteHttpExceptions: true, contentType: 'application/json'};
  if (corpo) op.payload = JSON.stringify(corpo);
  var r = UrlFetchApp.fetch(SITE + caminho, op);
  if (r.getResponseCode() === 403) return null;  /* ainda não aprovado no site */
  if (r.getResponseCode() >= 300) throw new Error('O site respondeu ' + r.getResponseCode());
  return JSON.parse(r.getContentText());
}

function sincronizar() {
  var p = site('/api/ponte/pendentes');
  if (!p) return;
  var res = {versao: 2, criados: [], movidos: [], perdidos: [], cancelados: [], emails: [], erros: []};
  /* Remarcada: muda só o horário do mesmo evento (o paciente recebe a atualização do convite, e o link continua o mesmo). */
  (p.mover || []).forEach(function (m) {
    try {
      var r = google('patch', '/calendars/' + encodeURIComponent(agendaDe(m.prof)) + '/events/' + encodeURIComponent(m.evento),
        {start: {dateTime: m.inicio, timeZone: 'America/Sao_Paulo'}, end: {dateTime: m.fim, timeZone: 'America/Sao_Paulo'}, status: 'confirmed'},
        {sendUpdates: 'all'});
      if (r && r.id) res.movidos.push(m.id); else res.perdidos.push(m.id);
    } catch (e) { res.erros.push('remarcar ' + m.id + ': ' + e.message); }
  });
  p.criar.forEach(function (s) {
    try {
      var ev = {
        summary: s.titulo, description: s.descricao,
        start: {dateTime: s.inicio, timeZone: 'America/Sao_Paulo'},
        end: {dateTime: s.fim, timeZone: 'America/Sao_Paulo'},
        attendees: s.convidados.map(function (e) { return {email: e}; }),
        visibility: 'private', guestsCanSeeOtherGuests: false, guestsCanInviteOthers: false,
        reminders: {useDefault: false, overrides: [{method: 'popup', minutes: 10}]}
      };
      /* Um link só por sessão: se o paciente já recebeu um link, o evento usa esse mesmo link. */
      if (s.meet) {
        ev.location = s.meet;
        ev.description = 'Link da sessão (Google Meet): ' + s.meet + '\n\n' + s.descricao;
      } else {
        ev.conferenceData = {createRequest: {requestId: 'nexo-' + s.id + '-' + Date.now(), conferenceSolutionKey: {type: 'hangoutsMeet'}}};
      }
      var criado = google('post', '/calendars/' + encodeURIComponent(agendaDe(s.prof)) + '/events', ev,
        {conferenceDataVersion: 1, sendUpdates: s.convidados.length ? 'all' : 'none'});
      var link = s.meet || criado.hangoutLink || '';
      if (link) {
        try { ajustarSala(link, acessoDe(s.prof)); } catch (e) { res.erros.push('sala ' + s.id + ': ' + e.message); }
      }
      res.criados.push({id: s.id, evento: criado.id, meet: link});
    } catch (e) { res.erros.push('agenda ' + s.id + ': ' + e.message); }
  });
  p.cancelar.forEach(function (c) {
    try { google('delete', '/calendars/' + encodeURIComponent(agendaDe(c.prof)) + '/events/' + encodeURIComponent(c.evento), null, {sendUpdates: 'all'}); } catch (e) {}
    res.cancelados.push(c.id);
  });
  p.emails.forEach(function (m) {
    try { MailApp.sendEmail({to: m.para, subject: m.assunto, body: m.texto, name: 'Grupo Nexo'}); res.emails.push(m.id); }
    catch (e) { res.erros.push('email ' + m.id + ': ' + e.message); }
  });
  site('/api/ponte/confirmar', res);
}
"""
