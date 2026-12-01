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


def _chat_id(destino: str, headers: dict) -> str | None:
    """Pergunta ao WhatsApp qual é o endereço certo do número.

    No Brasil, muitos celulares estão no WhatsApp sem o 9 extra (ex.: 55 31 9800-8712);
    mandar para o formato errado "dá certo" mas a mensagem não chega.
    """
    if destino in _CHAT_IDS:
        return _CHAT_IDS[destino]
    try:
        r = httpx.get(f"{config.WHATSAPP_API_URL.rstrip('/')}/api/contacts/check-exists",
                      params={"phone": destino, "session": config.WHATSAPP_SESSAO}, headers=headers, timeout=20)
        if r.status_code < 300:
            dados = r.json()
            if not dados.get("numberExists"):
                return None
            chat = dados.get("chatId") or f"{destino}@c.us"
            _CHAT_IDS[destino] = chat
            return chat
    except (httpx.HTTPError, ValueError):
        pass
    return f"{destino}@c.us"  # sem resposta da verificação: tenta o formato padrão


def enviar_whatsapp(numero: str, texto: str) -> tuple[bool, str]:
    destino = normalizar_whatsapp(numero)
    if not destino:
        return False, "sem número"
    if not config.WHATSAPP_API_URL:
        log.info("WhatsApp desligado; mensagem para %s não enviada.", destino[-4:])
        return False, "whatsapp não configurado"
    headers = {"X-Api-Key": config.WHATSAPP_API_KEY} if config.WHATSAPP_API_KEY else {}
    chat = _chat_id(destino, headers)
    if chat is None:
        return False, "número sem WhatsApp"
    try:
        r = httpx.post(
            f"{config.WHATSAPP_API_URL.rstrip('/')}/api/sendText",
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
        "risco": f"Rede Nexo · ALERTA: sinal de risco num registro do diário de {nome}. Veja com cuidado: {config.SITE_URL}/admin",
        "compartilhado": f"Rede Nexo: {nome} compartilhou um registro com você. Veja em {config.SITE_URL}/admin/pacientes/{usuario.id}",
        "primeira": f"Rede Nexo: {nome} marcou a primeira sessão pelo site. Veja em {config.SITE_URL}/admin/pacientes/{usuario.id}",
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
                ok, detalhe = enviar_email(destino, f"Rede Nexo · {assunto}", texto) if destino else (False, "sem e-mail")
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
            itens.append((u.id, u.whatsapp, texto))

    def _enviar() -> None:
        from app.database import SessionLocal

        with SessionLocal() as db:
            for uid, numero, texto in itens:
                ok, detalhe = enviar_whatsapp(numero, texto)
                _registrar(db, uid, "whatsapp", "aviso_desmarcada" if motivo == "avulsa" else "aviso_folga",
                          normalizar_whatsapp(numero), ok, detalhe)
            db.commit()

    if itens:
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


def texto_lembrete(sessao: Sessao, tipo: str, para: Usuario | None = None) -> str:
    inicio = local(sessao.inicio)
    nome = (para or sessao.paciente).primeiro_nome
    prof = sessao.profissional.nome_curto
    quando = f"{DIAS[inicio.weekday()]}, {inicio.strftime('%d/%m')}, às {inicio.strftime('%H:%M')}"
    link = sessao.link_meet or f"{config.SITE_URL}/minhas-sessoes"
    if tipo == "24h":
        return (f"Olá, {nome}! Lembrete da sua sessão com {prof} amanhã, {quando}.\n"
                f"Link da videochamada: {link}\n"
                "Escolha um lugar reservado, onde possa falar à vontade.\n"
                "Rede Nexo · escutanexo.com")
    return (f"{nome}, sua sessão com {prof} começa em 30 minutos ({inicio.strftime('%H:%M')}).\n"
            f"Entre pelo link: {link}\nRede Nexo")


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
        destinos = [u for u in (paciente, paciente.casal_com) if u and u.aceita_whatsapp and u.whatsapp]
        if not destinos:
            continue
        for tipo, campo, janela in (("24h", "lembrete_24h_em", timedelta(hours=24)),
                                    ("30min", "lembrete_30min_em", timedelta(minutes=30))):
            if getattr(s, campo) is not None or falta > janela:
                continue
            if tipo == "24h" and falta <= timedelta(hours=2):
                setattr(s, campo, agora)  # tarde demais para o de 24h: não manda
                continue
            marcar = False
            for u in destinos:
                ok, detalhe = enviar_whatsapp(u.whatsapp, texto_lembrete(s, tipo, u))
                _registrar(db, u.id, "whatsapp", f"lembrete_{tipo}", normalizar_whatsapp(u.whatsapp), ok, detalhe)
                marcar = marcar or ok or detalhe == "whatsapp não configurado"
                enviados += int(ok)
            if marcar:
                setattr(s, campo, agora)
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
    feitas = dict(db.execute(
        select(Sessao.paciente_id, func.count(Sessao.id))
        .where(Sessao.status.in_(("realizada", "agendada")), Sessao.fim < agora - timedelta(hours=2))
        .group_by(Sessao.paciente_id)).all())
    enviados = 0
    for paciente_id, n in feitas.items():
        if n < config.SESSOES_ANTES_DE_PEDIR_AVALIACAO:
            continue
        p = db.get(Usuario, paciente_id)
        if not p or p.papel != "paciente" or p.avaliacao_parar or p.situacao != "ativo":
            continue
        slug = p.profissional.slug if p.profissional else None
        link = config.link_avaliacao(slug)
        if not link:
            continue
        prof = p.profissional.nome_curto if p.profissional else "a Rede Nexo"
        if p.avaliacao_pedida_em is None:
            if p.whatsapp and p.aceita_whatsapp:
                texto = (f"Olá, {p.primeiro_nome}! Se fizer sentido para você, sua avaliação sobre o atendimento com {prof} "
                         f"ajuda outras pessoas a encontrarem terapia. Leva 1 minuto. Ela fica pública com o nome da sua "
                         f"conta Google, então escreva só o que quiser mostrar (não precisa contar nada do seu processo):\n{link}")
                ok, detalhe = enviar_whatsapp(p.whatsapp, texto)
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
                 f"Se você ainda não avaliou e fizer sentido para você, sua avaliação sobre o atendimento com {prof} "
                 f"ajuda outras pessoas a encontrarem terapia:\n{link}\n\n"
                 "A avaliação fica pública com o nome da sua conta Google. Escreva só o que quiser mostrar; "
                 "não é preciso contar nada sobre o seu processo. Se já avaliou, obrigado, e pode ignorar este e-mail.\n\n"
                 f"Não quer mais receber este pedido? Clique aqui: {link_parar_avaliacao(p)}\n\n"
                 "Rede Nexo · escutanexo.com")
        ok, detalhe = enviar_email(p.email, "Sua opinião sobre o atendimento", texto)
        _registrar(db, p.id, "email", f"pedido_avaliacao_{p.avaliacao_emails + 1}", p.email, ok, detalhe)
        if ok or detalhe == "email não configurado":
            p.avaliacao_emails += 1
        enviados += int(ok)
    db.commit()
    return enviados
