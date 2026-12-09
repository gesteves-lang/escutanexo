"""Lembretes por WhatsApp (24 horas e 30 minutos antes) e e-mails do site.

WhatsApp: usa o WAHA (WhatsApp Web) rodando no próprio servidor, com um número
separado. Sem custo, mas o WhatsApp pode bloquear o número (risco aceito).
"""
from __future__ import annotations

import logging
import re
import smtplib
from datetime import timedelta
from email.message import EmailMessage

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.agenda import agora_utc, local, utc
from app.models import MensagemEnviada, Sessao, Usuario

log = logging.getLogger(__name__)

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def normalizar_whatsapp(numero: str) -> str:
    """Devolve só dígitos, com 55 na frente. Ex.: (31) 99800-8712 -> 5531998008712."""
    digitos = re.sub(r"\D", "", numero or "")
    if not digitos:
        return ""
    if len(digitos) in (10, 11):
        digitos = "55" + digitos
    return digitos


def _registrar(db: Session, usuario_id, canal, tipo, destino, sucesso, detalhe="") -> None:
    db.add(MensagemEnviada(usuario_id=usuario_id, canal=canal, tipo=tipo, destino=destino,
                           sucesso=sucesso, detalhe=detalhe[:500]))


_CHAT_IDS: dict[str, str] = {}


def _chat_id(destino: str, headers: dict, base: str = "") -> str | None:
    """Pergunta ao WhatsApp qual é o endereço certo do número.

    No Brasil, muitos celulares estão no WhatsApp sem o 9 extra (ex.: 55 31 9800-8712);
    mandar para o formato errado "dá certo" mas a mensagem não chega.
    """
    base = (base or config.WHATSAPP_API_URL).rstrip("/")
    chave = f"{base}|{destino}"
    if chave in _CHAT_IDS:
        return _CHAT_IDS[chave]
    try:
        r = httpx.get(f"{base}/api/contacts/check-exists",
                      params={"phone": destino, "session": config.WHATSAPP_SESSAO}, headers=headers, timeout=20)
        if r.status_code < 300:
            dados = r.json()
            if not dados.get("numberExists"):
                return None
            chat = dados.get("chatId") or f"{destino}@c.us"
            _CHAT_IDS[chave] = chat
            return chat
    except (httpx.HTTPError, ValueError):
        pass
    return f"{destino}@c.us"  # sem resposta da verificação: tenta o formato padrão


def enviar_whatsapp(numero: str, texto: str, linha: str | None = None) -> tuple[bool, str]:
    """Envia pelo WhatsApp da `linha` (slug do profissional). Se essa linha não estiver conectada,
    manda pelo WhatsApp principal, para o paciente nunca ficar sem o lembrete."""
    base = (config.WHATSAPP_LINHAS.get(linha or "") or "").rstrip("/")
    principal = (config.WHATSAPP_API_URL or "").rstrip("/")
    if base and base != principal:
        ok, detalhe = _enviar_por(base, numero, texto)
        if ok or detalhe in ("sem número", "número sem WhatsApp"):
            return ok, detalhe
        log.info("WhatsApp da linha %s indisponível (%s); usando o principal.", linha, detalhe)
    return _enviar_por(principal, numero, texto)


def _enviar_por(base: str, numero: str, texto: str) -> tuple[bool, str]:
    destino = normalizar_whatsapp(numero)
    if not destino:
        return False, "sem número"
    if not base:
        log.info("WhatsApp desligado; mensagem para %s não enviada.", destino[-4:])
        return False, "whatsapp não configurado"
    headers = {"X-Api-Key": config.WHATSAPP_API_KEY} if config.WHATSAPP_API_KEY else {}
    chat = _chat_id(destino, headers, base)
    if chat is None:
        return False, "número sem WhatsApp"
    try:
        r = httpx.post(
            f"{base}/api/sendText",
            json={"session": config.WHATSAPP_SESSAO, "chatId": chat, "text": texto},
            headers=headers,
            timeout=20,
        )
        if r.status_code >= 300:
            log.warning("WhatsApp recusou o envio: http %s %s", r.status_code, r.text[:200])
        return r.status_code < 300, f"http {r.status_code} {chat.split('@')[0][-4:]}"
    except httpx.HTTPError as erro:
        return False, erro.__class__.__name__


def avisar_profissional(usuario, motivo: str) -> None:
    """Aviso curto no WhatsApp do/da profissional responsável. Nunca leva o texto do paciente."""
    prof = getattr(usuario, "profissional", None)
    if not prof or not prof.whatsapp or getattr(usuario, "id", -1) < 0:
        return
    nome = usuario.primeiro_nome
    textos = {
        "risco": f"Grupo Nexo · ALERTA: sinal de risco num registro do diário de {nome}. Veja com cuidado: {config.SITE_URL}/admin",
        "compartilhado": f"Grupo Nexo: {nome} compartilhou um registro com você. Veja em {config.SITE_URL}/admin/pacientes/{usuario.id}",
        "primeira": f"Grupo Nexo: {nome} marcou a primeira sessão pelo site. Veja em {config.SITE_URL}/admin/pacientes/{usuario.id}",
    }
    texto, numero, uid, prof_id = textos[motivo], prof.whatsapp, usuario.id, prof.id
    from app import ajustes

    # O WhatsApp dos lembretes é o número do Guilherme: mensagem para si mesmo não toca o celular.
    # Por isso, por padrão, os avisos dele vão por e-mail.
    por_email = ajustes.ler(f"aviso_por_{prof.slug}", "email" if prof.slug == "guilhermesteves" else "whatsapp") == "email"

    def _enviar() -> None:
        from app.database import SessionLocal

        with SessionLocal() as db:
            if por_email:
                admin = db.scalar(select(Usuario).where(Usuario.papel == "admin", Usuario.profissional_id == prof_id))
                destino = admin.email if admin else ""
                assunto = {"risco": "ALERTA de risco no diário", "compartilhado": "Registro compartilhado",
                           "primeira": "Nova primeira sessão marcada"}[motivo]
                ok, detalhe = enviar_email(destino, f"Grupo Nexo · {assunto}", texto) if destino else (False, "sem e-mail")
                _registrar(db, uid, "email", f"aviso_{motivo}", destino, ok, detalhe)
            else:
                ok, detalhe = enviar_whatsapp(numero, texto)
                _registrar(db, uid, "whatsapp", f"aviso_{motivo}", normalizar_whatsapp(numero), ok, detalhe)
            db.commit()

    import threading

    threading.Thread(target=_enviar, daemon=True).start()


def avisar_folga(sessoes, mantida: bool = False, motivo: str = "folga") -> None:
    """Avisa no WhatsApp quem teve sessão desmarcada por folga (ou mantida, se a folga foi retirada)."""
    itens = []
    for s in sessoes:
        inicio = local(s.inicio)
        quando = f"{DIAS[inicio.weekday()]}, {inicio.strftime('%d/%m')}, às {inicio.strftime('%H:%M')}"
        prof = s.profissional.nome_curto
        for u in (s.paciente, s.paciente.casal_com):
            if not u or not u.whatsapp or not u.aceita_whatsapp:
                continue
            if mantida:
                texto = f"Olá, {u.primeiro_nome}! Sua sessão com {prof} de {quando} está mantida. Até lá!"
            elif motivo == "avulsa":
                fixo = " O seu horário fixo continua normalmente nas próximas semanas." if s.horario_fixo_id else ""
                texto = (f"Olá, {u.primeiro_nome}. A sua sessão com {prof} de {quando} foi desmarcada.{fixo} "
                         "Qualquer dúvida, é só responder aqui.")
            else:
                texto = (f"Olá, {u.primeiro_nome}. {prof} não vai atender nesse período, então a sua sessão de {quando} "
                         "não vai acontecer. O seu horário fixo continua normalmente depois disso. "
                         f"Qualquer dúvida, é só responder aqui.")
            itens.append((u.id, u.whatsapp, texto, s.profissional.slug))

    def _enviar() -> None:
        from app.database import SessionLocal

        with SessionLocal() as db:
            for uid, numero, texto, linha in itens:
                ok, detalhe = enviar_whatsapp(numero, texto, linha)
                _registrar(db, uid, "whatsapp", "aviso_desmarcada" if motivo == "avulsa" else "aviso_folga",
                          normalizar_whatsapp(numero), ok, detalhe)
            db.commit()

    if itens:
        import threading

        threading.Thread(target=_enviar, daemon=True).start()


def avisar_remarcacao(s, antes) -> None:
    """Avisa no WhatsApp (e por e-mail, para quem não recebe o convite do Google) a nova data da sessão."""
    def quando(dt):
        d = local(dt)
        return f"{DIAS[d.weekday()]}, {d.strftime('%d/%m')}, às {d.strftime('%H:%M')}"

    prof = s.profissional.nome_curto
    itens, emails = [], []
    for u in (s.paciente, s.paciente.casal_com):
        if not u:
            continue
        texto = (f"Olá, {u.primeiro_nome}! A sua sessão com {prof} de {quando(antes)} foi remarcada para "
                 f"{quando(s.inicio)}. "
                 + ("O link da videochamada continua o mesmo, e ele chega de novo 30 minutos antes. " if s.link_meet
                    else "O link da videochamada chega 30 minutos antes. ") +
                 "Qualquer dúvida, é só responder aqui.")
        if u.whatsapp and u.aceita_whatsapp:
            itens.append((u.id, u.whatsapp, texto, s.profissional.slug))
        elif u.email:
            emails.append((u.id, u.email, texto))

    def _enviar() -> None:
        from app.database import SessionLocal

        with SessionLocal() as db:
            for uid, numero, texto, linha in itens:
                ok, detalhe = enviar_whatsapp(numero, texto, linha)
                _registrar(db, uid, "whatsapp", "aviso_remarcada", normalizar_whatsapp(numero), ok, detalhe)
            for uid, email, texto in emails:
                ok, detalhe = enviar_email(email, "Sua sessão foi remarcada", texto)
                _registrar(db, uid, "email", "aviso_remarcada", email, ok, detalhe)
            db.commit()

    if itens or emails:
        import threading

        threading.Thread(target=_enviar, daemon=True).start()


def enviar_email(para: str, assunto: str, texto: str) -> tuple[bool, str]:
    if not (config.SMTP_USUARIO and config.SMTP_SENHA):
        from app import ponte_google

        if ponte_google.ativa():
            ponte_google.enfileirar_email(para, assunto, texto)
            return True, "na fila da ponte do Google"
        log.info("E-mail desligado; mensagem '%s' não enviada.", assunto)
        return False, "email não configurado"
    msg = EmailMessage()
    msg["From"] = config.EMAIL_REMETENTE
    msg["To"] = para
    msg["Subject"] = assunto
    msg.set_content(texto)
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORTA, timeout=20) as s:
            s.starttls()
            s.login(config.SMTP_USUARIO, config.SMTP_SENHA)
            s.send_message(msg)
        return True, "ok"
    except (smtplib.SMTPException, OSError) as erro:
        return False, erro.__class__.__name__


def link_da_sessao(sessao: Sessao) -> str:
    """Sempre um link do Google Meet: o do convite da sessão ou, se ainda não houver, a sala fixa do profissional.

    Um link só por sessão: o link entregue fica gravado na sessão, e a ponte do Google cria o evento com
    esse mesmo link. Assim paciente e profissional nunca caem em salas diferentes."""
    if not sessao.link_meet:
        sessao.link_meet = config.sala_meet(sessao.profissional.slug if sessao.profissional else "")[:255]
    return sessao.link_meet


def texto_lembrete(sessao: Sessao, tipo: str, para: Usuario | None = None) -> str:
    inicio = local(sessao.inicio)
    nome = (para or sessao.paciente).primeiro_nome
    prof = sessao.profissional.nome_curto
    hora = inicio.strftime("%H:%M")
    if tipo == "24h":
        # Sem link: o link chega no lembrete de 30 minutos. Ênfase na data e na hora.
        dias = (inicio.date() - local(agora_utc()).date()).days
        quando = "Hoje" if dias <= 0 else "Amanhã" if dias == 1 else "Em breve"
        dia = DIAS[inicio.weekday()] + ("-feira" if inicio.weekday() < 5 else "")
        return (f"Olá, {nome}!\n\n"
                f"Lembrete da sua próxima sessão com {prof}:\n\n"
                f"*{quando}, {dia}, {inicio.strftime('%d/%m')}*\n"
                f"*às {hora}*\n\n"
                "O link da chamada chega 30 minutos antes.\n\n"
                "Grupo Nexo · escutanexo.com")
    return (f"{nome}, sua sessão começa em 30 minutos ({hora}).\n\n"
            f"Link: {link_da_sessao(sessao)}\n\n"
            "Grupo Nexo")


def enviar_lembretes(db: Session) -> int:
    """Roda a cada minuto. Envia o lembrete de 24h e o de 30min uma única vez."""
    agora = agora_utc()
    enviados = 0
    candidatas = db.scalars(
        select(Sessao).where(
            Sessao.status == "agendada",
            Sessao.inicio > agora,
            Sessao.inicio <= agora + timedelta(hours=24, minutes=5),
        )
    ).all()
    for s in candidatas:
        falta = utc(s.inicio) - agora
        paciente: Usuario = s.paciente
        pessoas = [u for u in (paciente, paciente.casal_com) if u]
        if not pessoas:
            continue
        linha = s.profissional.slug if s.profissional else None
        for tipo, campo, janela in (("24h", "lembrete_24h_em", timedelta(hours=24)),
                                    ("30min", "lembrete_30min_em", timedelta(minutes=30))):
            if getattr(s, campo) is not None or falta > janela:
                continue
            if tipo == "24h" and falta <= timedelta(hours=2):
                setattr(s, campo, agora)  # tarde demais para o de 24h: não manda
                continue
            marcar = False
            for u in pessoas:
                ok, detalhe = False, "sem WhatsApp"
                if u.aceita_whatsapp and u.whatsapp:
                    ok, detalhe = enviar_whatsapp(u.whatsapp, texto_lembrete(s, tipo, u), linha)
                    _registrar(db, u.id, "whatsapp", f"lembrete_{tipo}", normalizar_whatsapp(u.whatsapp), ok, detalhe)
                definitivo = detalhe in ("sem número", "número sem WhatsApp", "sem WhatsApp", "whatsapp não configurado")
                if u.email:
                    # Quem tem e-mail recebe o lembrete também por e-mail (além do WhatsApp), uma vez só.
                    ok_e, det_e = enviar_email(u.email, "Lembrete da sua sessão no Grupo Nexo", texto_lembrete(s, tipo, u))
                    _registrar(db, u.id, "email", f"lembrete_{tipo}", u.email, ok_e, det_e)
                    ok = ok or ok_e
                # Falha que não se resolve tentando de novo: marca como tratado para não repetir a cada minuto.
                marcar = marcar or ok or definitivo
                enviados += int(ok)
            if marcar:
                setattr(s, campo, agora)
        enviados += _lembrete_ao_profissional(db, s, falta, agora)
    db.commit()
    return enviados


def avisa_sessoes_ao_profissional(slug: str) -> bool:
    """A Gisele quer receber no WhatsApp dela o aviso das próprias sessões; o Guilherme não."""
    from app import ajustes

    return ajustes.ler(f"lembrete_prof_{slug}", "sim" if slug == "giselesteves" else "nao") == "sim"


def _lembrete_ao_profissional(db: Session, s: Sessao, falta, agora) -> int:
    prof = s.profissional
    if (s.lembrete_prof_em is not None or falta > timedelta(minutes=30) or not prof or not prof.whatsapp
            or not avisa_sessoes_ao_profissional(prof.slug)):
        return 0
    inicio = local(s.inicio)
    texto = (f"{prof.nome_curto}, sua sessão com {s.paciente.primeiro_nome} começa às {inicio.strftime('%H:%M')}.\n"
             f"Google Meet: {link_da_sessao(s)}\nGrupo Nexo")
    # Vai pelo WhatsApp principal (outro número), para tocar no celular dela.
    ok, detalhe = enviar_whatsapp(prof.whatsapp, texto)
    _registrar(db, s.paciente_id, "whatsapp", "lembrete_profissional", normalizar_whatsapp(prof.whatsapp), ok, detalhe)
    s.lembrete_prof_em = agora
    return int(ok)


def resumo_do_dia_profissionais(db: Session) -> int:
    """De manhã, a lista das sessões do dia no WhatsApp de quem pediu (hoje, a Gisele)."""
    from app.models import Profissional

    agora = agora_utc()
    hoje = local(agora).date()
    enviados = 0
    for prof in db.scalars(select(Profissional)):
        if not prof.whatsapp or not avisa_sessoes_ao_profissional(prof.slug):
            continue
        sessoes = [x for x in db.scalars(select(Sessao).where(
            Sessao.profissional_id == prof.id, Sessao.status == "agendada", Sessao.inicio > agora,
            Sessao.inicio < agora + timedelta(hours=20)).order_by(Sessao.inicio)) if local(x.inicio).date() == hoje]
        if not sessoes:
            continue
        linhas = "\n".join(f"• {local(x.inicio).strftime('%H:%M')} {x.paciente.primeiro_nome}" for x in sessoes)
        texto = f"Bom dia, {prof.nome_curto}! Suas sessões de hoje:\n{linhas}\nAgenda: {config.SITE_URL}/admin/agenda"
        ok, detalhe = enviar_whatsapp(prof.whatsapp, texto)
        _registrar(db, None, "whatsapp", "resumo_do_dia", normalizar_whatsapp(prof.whatsapp), ok, detalhe)
        enviados += int(ok)
    db.commit()
    return enviados


def link_parar_avaliacao(p: Usuario) -> str:
    from itsdangerous import URLSafeSerializer

    token = URLSafeSerializer(config.SECRET_KEY, salt="avaliacao").dumps(p.id)
    return f"{config.SITE_URL}/avaliacao/parar/{token}"


def pedir_avaliacao_google(db: Session) -> int:
    """Pedido de avaliação: 1 WhatsApp depois da primeira sessão; depois até 4 e-mails espaçados.

    Para na hora se a pessoa clicar em "não quero mais receber".
    """
    from sqlalchemy import func

    agora = agora_utc()
    feitas = {pid: (n, primeira) for pid, n, primeira in db.execute(
        select(Sessao.paciente_id, func.count(Sessao.id), func.min(Sessao.fim))
        .where(Sessao.status.in_(("realizada", "agendada")), Sessao.fim < agora - timedelta(hours=2))
        .group_by(Sessao.paciente_id)).all()}
    enviados = 0
    for paciente_id, (n, primeira) in feitas.items():
        if n < config.SESSOES_ANTES_DE_PEDIR_AVALIACAO:
            continue
        p0 = db.get(Usuario, paciente_id)
        # Só quem começou agora (primeira sessão nos últimos 14 dias). Pacientes antigos, importados do
        # Theravus/Doctoralia, não recebem o pedido automático.
        if p0 and p0.avaliacao_pedida_em is None and utc(primeira) < agora - timedelta(days=14):
            continue
        p = db.get(Usuario, paciente_id)
        if not p or p.papel != "paciente" or p.avaliacao_parar or p.situacao != "ativo":
            continue
        slug = p.profissional.slug if p.profissional else None
        link, plataforma = config.destino_avaliacao(slug)
        if not link:
            continue
        conta = "conta Google" if plataforma == "google" else "conta no Doctoralia (você pode usar só as iniciais)"
        onde = "perfil do Google" if plataforma == "google" else "perfil no Doctoralia"
        assinatura = (" ".join(p.profissional.nome.split()[:2]) if p.profissional and p.profissional.nome
                      else "Grupo Nexo")
        if p.avaliacao_pedida_em is None:
            if p.whatsapp and p.aceita_whatsapp:
                texto = (f"Olá, {p.primeiro_nome}!\n\nSe você puder, eu agradeceria muito se deixasse uma avaliação no meu "
                         f"{onde}. Sua opinião ajuda outras pessoas a encontrarem o atendimento ideal.\n\n{link}\n\n"
                         f"Ela fica pública com o nome da sua {conta}, então escreva só o que quiser mostrar "
                         f"(não precisa contar nada do seu processo).\n\nObrigado e se cuide,\n{assinatura}")
                ok, detalhe = enviar_whatsapp(p.whatsapp, texto, slug)
                _registrar(db, p.id, "whatsapp", "pedido_avaliacao", normalizar_whatsapp(p.whatsapp), ok, detalhe)
                enviados += int(ok)
            p.avaliacao_pedida_em = agora  # mesmo sem WhatsApp, começa a contar para os e-mails
            continue
        if not p.email or p.avaliacao_emails >= len(config.DIAS_EMAILS_AVALIACAO):
            continue
        dias = config.DIAS_EMAILS_AVALIACAO[p.avaliacao_emails]
        if agora < utc(p.avaliacao_pedida_em) + timedelta(days=dias):
            continue
        texto = (f"Olá, {p.primeiro_nome}.\n\n"
                 f"Se você ainda não avaliou e puder, eu agradeceria muito se deixasse uma avaliação no meu {onde}. "
                 f"Sua opinião ajuda outras pessoas a encontrarem o atendimento ideal:\n{link}\n\n"
                 f"A avaliação fica pública com o nome da sua {conta}. Escreva só o que quiser mostrar; "
                 "não é preciso contar nada sobre o seu processo. Se já avaliou, obrigado, e pode ignorar este e-mail.\n\n"
                 f"Obrigado e se cuide,\n{assinatura}\n\n"
                 f"Não quer mais receber este pedido? Clique aqui: {link_parar_avaliacao(p)}\n\n"
                 "Grupo Nexo · escutanexo.com")
        ok, detalhe = enviar_email(p.email, "Sua opinião sobre o atendimento", texto)
        _registrar(db, p.id, "email", f"pedido_avaliacao_{p.avaliacao_emails + 1}", p.email, ok, detalhe)
        if ok or detalhe == "email não configurado":
            p.avaliacao_emails += 1
        enviados += int(ok)
    db.commit()
    return enviados
