"""Área interna de Guilherme e Gisele.

Regra central: cada profissional vê e mexe só nos próprios pacientes, sessões e
pagamentos. Os dois administram juntos a biblioteca e os programas.
"""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app import config, google_agenda
from app.agenda import (
    DIAS_SEMANA,
    DURACAO,
    agora_utc,
    combinar_local,
    descrever_fixo,
    encerrar_horario_fixo,
    gerar_sessoes,
    horario_esta_livre_para_fixo,
    local,
    utc,
)
from app.database import get_db
from app.importacao import importar_doctoralia_csv, importar_theravus, ler_theravus
from app.models import (
    Artigo,
    Disponibilidade,
    EntradaDiario,
    HorarioFixo,
    MensagemEnviada,
    Newsletter,
    Pagamento,
    Profissional,
    RespostaPrograma,
    Sessao,
    Usuario,
)
from app.notificacoes import normalizar_whatsapp
from app.routers.conta import EMAIL_RE, cpf_valido, criar_link_acesso
from app.security import csrf_confere
from app.web import exigir_admin, pagina, paciente_do_admin, registrar_acesso

router = APIRouter(prefix="/admin")


async def _form(request: Request):
    form = await request.form()
    if not csrf_confere(request, form.get("csrf")):
        raise HTTPException(400, "O formulário expirou. Volte, recarregue e tente de novo.")
    return form


def _minhas_sessoes(db: Session, admin: Usuario, de: datetime, ate: datetime):
    return db.scalars(select(Sessao).where(
        Sessao.profissional_id == admin.profissional_id, Sessao.inicio >= de, Sessao.inicio < ate,
        Sessao.status != "desmarcada").order_by(Sessao.inicio)).all()


# --- Início -------------------------------------------------------------------

@router.get("")
def inicio(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    hoje = local(agora_utc()).date()
    de = utc(combinar_local(hoje, time(0)))
    sessoes = _minhas_sessoes(db, admin, de, de + timedelta(days=7))
    hoje_lista = [s for s in sessoes if local(s.inicio).date() == hoje]
    ativos = db.scalar(select(func.count(Usuario.id)).where(
        Usuario.profissional_id == admin.profissional_id, Usuario.papel == "paciente", Usuario.situacao == "ativo"))
    meus = select(Usuario.id).where(Usuario.profissional_id == admin.profissional_id)
    alertas = db.scalars(select(EntradaDiario).where(EntradaDiario.usuario_id.in_(meus), EntradaDiario.alerta_risco.is_(True),
                                                     EntradaDiario.criado_em > agora_utc() - timedelta(days=14))
                         .order_by(EntradaDiario.criado_em.desc())).all()
    compartilhados = db.scalars(select(EntradaDiario).where(EntradaDiario.usuario_id.in_(meus), EntradaDiario.compartilhar.is_(True))
                                .order_by(EntradaDiario.criado_em.desc()).limit(5)).all()
    inicio_mes = hoje.replace(day=1)
    recebido_mes = db.scalar(select(func.coalesce(func.sum(Pagamento.valor), 0)).where(
        Pagamento.profissional_id == admin.profissional_id, Pagamento.data >= inicio_mes))
    return pagina(request, "admin/inicio.html", {
        "hoje_lista": hoje_lista, "semana": sessoes, "ativos": ativos, "alertas": alertas,
        "compartilhados": compartilhados, "recebido_mes": recebido_mes, "aba": "inicio",
        "newsletter": db.scalar(select(func.count(Newsletter.id)).where(Newsletter.descadastrado_em.is_(None))),
        "ia_gasto": _gasto_ia(),
    })


def _gasto_ia():
    from app import config
    from app.ia import gasto_do_mes, ia_disponivel

    if not ia_disponivel():
        return None
    gasto, chamadas = gasto_do_mes()
    return {"gasto": gasto, "chamadas": chamadas, "teto": config.TETO_IA_REAIS_MES}


# --- WhatsApp (conectar o número dos lembretes) ---------------------------------

def _linha(request: Request, admin: Usuario) -> str:
    pedida = request.query_params.get("linha") or ""
    if pedida in config.WHATSAPP_LINHAS:
        return pedida
    return admin.profissional.slug if admin.profissional and admin.profissional.slug in config.WHATSAPP_LINHAS \
        else "guilhermesteves"


@router.get("/whatsapp")
def whatsapp(request: Request, admin: Usuario = Depends(exigir_admin)):
    from app import whatsapp_conexao

    linha = _linha(request, admin)
    return pagina(request, "admin/whatsapp.html", {"st": whatsapp_conexao.status(linha), "aba": "whatsapp", "linha": linha,
                                                    "nome_linha": {"guilhermesteves": "Guilherme", "giselesteves": "Gisele"}.get(linha, linha),
                                                    "enviado": request.query_params.get("teste")})


@router.post("/whatsapp")
async def whatsapp_acao(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    from app import whatsapp_conexao
    from app.notificacoes import enviar_whatsapp

    form = await _form(request)
    linha = form.get("linha") if form.get("linha") in config.WHATSAPP_LINHAS else _linha(request, admin)
    if form.get("acao") == "teste":
        prof = admin.profissional
        ok, _ = enviar_whatsapp(prof.whatsapp if prof else "", "Grupo Nexo: teste dos lembretes. Se chegou, está tudo certo.", linha)
        return RedirectResponse(f"/admin/whatsapp?linha={linha}&teste={'ok' if ok else 'falhou'}", status_code=303)
    if form.get("acao") == "novo_qr":
        whatsapp_conexao.refazer(linha)
        registrar_acesso(db, request, admin, "whatsapp_novo_qr", linha)
        db.commit()
        return RedirectResponse(f"/admin/whatsapp?linha={linha}", status_code=303)
    if form.get("acao") == "desconectar":
        whatsapp_conexao.desconectar(linha)
        registrar_acesso(db, request, admin, "whatsapp_desconectado", linha)
        db.commit()
    return RedirectResponse(f"/admin/whatsapp?linha={linha}", status_code=303)


# --- Agenda --------------------------------------------------------------------

@router.get("/agenda")
def agenda(request: Request, inicio: str = "", db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    hoje = local(agora_utc()).date()
    try:
        base = date.fromisoformat(inicio) if inicio else hoje
    except ValueError:
        base = hoje
    segunda = base - timedelta(days=base.weekday())
    de = utc(combinar_local(segunda, time(0)))
    sessoes = _minhas_sessoes(db, admin, de, de + timedelta(days=7))
    from app.agenda import dias_bloqueados, possiveis_duplicadas
    from app.models import Bloqueio
    folgas = dias_bloqueados(db, admin.profissional_id, segunda, segunda + timedelta(days=6))
    bloqueios = db.scalars(select(Bloqueio).where(Bloqueio.profissional_id == admin.profissional_id,
                                                  Bloqueio.hora_inicio.is_not(None), Bloqueio.fim >= segunda,
                                                  Bloqueio.inicio <= segunda + timedelta(days=6))).all()
    dias = []
    for n in range(6):
        d = segunda + timedelta(days=n)
        trechos = [f"{b.hora_inicio.strftime('%H:%M')}–{b.hora_fim.strftime('%H:%M')}" + (f" · {b.motivo}" if b.motivo else "")
                   for b in sorted(bloqueios, key=lambda b: b.hora_inicio)
                   if b.inicio <= d <= b.fim and (not b.semanal or d.weekday() == b.inicio.weekday())]
        dias.append((d, [s for s in sessoes if local(s.inicio).date() == d], trechos, d in folgas))
    pacientes = db.scalars(select(Usuario).where(Usuario.papel == "paciente", Usuario.profissional_id == admin.profissional_id,
                                                 Usuario.situacao == "ativo").order_by(Usuario.nome)).all()
    return pagina(request, "admin/agenda.html", {
        "dias": dias, "segunda": segunda, "anterior": segunda - timedelta(days=7), "proxima": segunda + timedelta(days=7),
        "hoje": hoje, "aba": "agenda", "pacientes": pacientes, "erro": request.query_params.get("erro"),
        "msg": (request.query_params.get("msg") or "")[:200],
        "duplicadas": possiveis_duplicadas(db, admin.profissional_id),
        "novo": (request.query_params.get("novo") or "") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", request.query_params.get("novo") or "") else "",
        "ok": request.query_params.get("ok")})


@router.post("/agenda/nova")
async def agenda_nova(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    """O botão + da agenda: marca uma sessão avulsa para um paciente, em qualquer horário."""
    from app.agenda import horario_ocupado

    form = await _form(request)
    semana = form.get("semana") or ""
    voltar = f"/admin/agenda?inicio={semana}" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", semana) else "/admin/agenda"
    p = db.get(Usuario, int(form.get("paciente_id") or 0))
    if not p or p.papel != "paciente" or p.profissional_id != admin.profissional_id:
        return RedirectResponse(voltar + ("&" if "?" in voltar else "?") + "erro=paciente", status_code=303)
    try:
        quando = datetime.combine(date.fromisoformat(form.get("data") or ""), time.fromisoformat(form.get("hora") or ""))
    except ValueError:
        return RedirectResponse(voltar + ("&" if "?" in voltar else "?") + "erro=hora", status_code=303)
    inicio = utc(combinar_local(quando.date(), quando.time()))
    if not form.get("forcar") and horario_ocupado(db, admin.profissional_id, inicio):
        return RedirectResponse(voltar + ("&" if "?" in voltar else "?") + "erro=ocupado", status_code=303)
    db.add(Sessao(paciente_id=p.id, profissional_id=admin.profissional_id, inicio=inicio, fim=inicio + DURACAO, origem="admin"))
    registrar_acesso(db, request, admin, "sessao_nova_agenda", f"usuario:{p.id}")
    db.commit()
    return RedirectResponse(voltar + ("&" if "?" in voltar else "?") + "ok=1", status_code=303)


@router.post("/sessoes/{sessao_id}")
async def sessao_atualizar(sessao_id: int, request: Request, db: Session = Depends(get_db),
                           admin: Usuario = Depends(exigir_admin)):
    form = await _form(request)
    s = db.get(Sessao, sessao_id)
    if not s or s.profissional_id != admin.profissional_id:
        raise HTTPException(404)
    acao = form.get("acao")
    if acao in ("realizada", "falta", "agendada"):
        s.status = acao
    elif acao == "desmarcar":
        # Desmarca só esta sessão. O horário fixo continua e não recria a sessão deste dia.
        if s.status == "desmarcada":
            return RedirectResponse(form.get("voltar") or "/admin/agenda", status_code=303)
        s.status = "desmarcada"
        google_agenda.cancelar_evento(s)
        if form.get("avisar"):
            from app.notificacoes import avisar_folga
            avisar_folga([s], motivo="avulsa")
    elif acao == "remarcar":
        from app.agenda import AgendaErro, remarcar_sessao
        voltar = form.get("voltar") or "/admin/agenda"
        sep = "&" if "?" in voltar else "?"
        try:
            novo = datetime.fromisoformat(form.get("novo_inicio") or "").replace(tzinfo=None)
        except ValueError:
            return RedirectResponse(f"{voltar}{sep}erro=hora#s{s.id}", status_code=303)
        novo = utc(combinar_local(novo.date(), novo.time()))
        try:
            antes = remarcar_sessao(db, s, novo, forcar=bool(form.get("forcar")))
        except AgendaErro as e:
            return RedirectResponse(f"{voltar}{sep}erro=remarcar&msg={quote(str(e))}#s{s.id}", status_code=303)
        registrar_acesso(db, request, admin, "sessao_remarcada", f"sessao:{s.id}")
        db.commit()
        if form.get("avisar") and antes != utc(s.inicio):
            from app.notificacoes import avisar_remarcacao
            avisar_remarcacao(s, antes)
        semana = local(s.inicio).date()
        destino = (f"/admin/agenda?inicio={(semana - timedelta(days=semana.weekday())).isoformat()}&ok=remarcada"
                   if voltar.startswith("/admin/agenda") else f"{voltar}{sep}ok=remarcada")
        return RedirectResponse(destino, status_code=303)
    elif acao == "link":
        s.link_meet = (form.get("link_meet") or "").strip()[:255]
    registrar_acesso(db, request, admin, f"sessao_{acao}", f"sessao:{s.id}")
    db.commit()
    return RedirectResponse(form.get("voltar") or "/admin/agenda", status_code=303)


# --- Pacientes ---------------------------------------------------------------

@router.get("/pacientes")
def pacientes(request: Request, q: str = "", situacao: str = "ativo", db: Session = Depends(get_db),
              admin: Usuario = Depends(exigir_admin)):
    consulta = select(Usuario).where(Usuario.papel == "paciente", Usuario.profissional_id == admin.profissional_id)
    if situacao in ("ativo", "contato_antigo", "inativo"):
        consulta = consulta.where(Usuario.situacao == situacao)
    if q:
        termo = f"%{q.strip()}%"
        digitos = re.sub(r"\D", "", q)
        filtros = [Usuario.nome.ilike(termo), Usuario.email.ilike(termo)]
        if digitos:
            filtros.append(Usuario.whatsapp.like(f"%{digitos}%"))
        consulta = consulta.where(or_(*filtros))
    lista = db.scalars(consulta.order_by(Usuario.nome).limit(500)).all()
    fixos = {hf.paciente_id: descrever_fixo(hf) for hf in db.scalars(select(HorarioFixo).where(
        HorarioFixo.profissional_id == admin.profissional_id, HorarioFixo.ativo.is_(True)))}
    contagem = dict(db.execute(select(Usuario.situacao, func.count(Usuario.id)).where(
        Usuario.papel == "paciente", Usuario.profissional_id == admin.profissional_id).group_by(Usuario.situacao)).all())
    return pagina(request, "admin/pacientes.html", {"lista": lista, "fixos": fixos, "q": q, "situacao": situacao,
                                                    "contagem": contagem, "aba": "pacientes"})


@router.get("/pacientes/novo")
def paciente_novo(request: Request, admin: Usuario = Depends(exigir_admin)):
    return pagina(request, "admin/paciente_novo.html", {"aba": "pacientes", "f": {}})


@router.post("/pacientes/novo")
async def paciente_novo_salvar(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    form = await _form(request)
    f = {k: (form.get(k) or "").strip() for k in ("nome", "email", "whatsapp", "cpf")}
    f["email"] = f["email"].lower()
    erro = None
    if len(f["nome"]) < 3:
        erro = "Informe o nome."
    elif f["email"] and (not EMAIL_RE.fullmatch(f["email"]) or db.scalar(select(Usuario).where(Usuario.email == f["email"]))):
        erro = "E-mail inválido ou já usado em outra conta."
    elif f["cpf"] and not cpf_valido(f["cpf"]):
        erro = "CPF inválido."
    if erro:
        return pagina(request, "admin/paciente_novo.html", {"aba": "pacientes", "f": f, "erro": erro}, status_code=400)
    p = Usuario(nome=f["nome"], email=f["email"] or None, whatsapp=normalizar_whatsapp(f["whatsapp"]),
                cpf=re.sub(r"\D", "", f["cpf"]), profissional_id=admin.profissional_id, origem="admin")
    db.add(p)
    registrar_acesso(db, request, admin, "paciente_criado", p.nome)
    db.commit()
    return RedirectResponse(f"/admin/pacientes/{p.id}?novo=1", status_code=303)


@router.get("/pacientes/{paciente_id}")
def paciente(paciente_id: int, request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    p = paciente_do_admin(db, admin, paciente_id)
    fixos = db.scalars(select(HorarioFixo).where(HorarioFixo.paciente_id == p.id, HorarioFixo.ativo.is_(True))).all()
    futuras = db.scalars(select(Sessao).where(Sessao.paciente_id == p.id, Sessao.inicio >= agora_utc(),
                                              Sessao.status == "agendada").order_by(Sessao.inicio).limit(8)).all()
    passadas = db.scalars(select(Sessao).where(Sessao.paciente_id == p.id, Sessao.inicio < agora_utc())
                          .order_by(Sessao.inicio.desc()).limit(12)).all()
    pagamentos = db.scalars(select(Pagamento).where(Pagamento.paciente_id == p.id).order_by(Pagamento.data.desc()).limit(12)).all()
    diario = db.scalars(select(EntradaDiario).where(EntradaDiario.usuario_id == p.id, EntradaDiario.compartilhar.is_(True))
                        .order_by(EntradaDiario.criado_em.desc()).limit(20)).all()
    alertas = db.scalars(select(EntradaDiario).where(EntradaDiario.usuario_id == p.id, EntradaDiario.alerta_risco.is_(True),
                                                     EntradaDiario.compartilhar.is_(False)).order_by(EntradaDiario.criado_em.desc()).limit(5)).all()
    respostas = [(r, json.loads(r.dados)) for r in db.scalars(
        select(RespostaPrograma).where(RespostaPrograma.usuario_id == p.id, RespostaPrograma.compartilhar.is_(True))
        .order_by(RespostaPrograma.criado_em.desc()).limit(20))]
    registrar_acesso(db, request, admin, "paciente_visto", f"usuario:{p.id}")
    db.commit()
    return pagina(request, "admin/paciente.html", {
        "p": p, "fixos": [(f, descrever_fixo(f)) for f in fixos], "futuras": futuras, "passadas": passadas,
        "pagamentos": pagamentos, "diario": diario, "alertas": alertas, "respostas": respostas,
        "dias_semana": DIAS_SEMANA, "link": request.query_params.get("link"), "aba": "pacientes",
        "hoje": local(agora_utc()).date(), "juntado": request.query_params.get("juntado"),
        "duplicado": (lambda d: d if d and d.profissional_id in (None, admin.profissional_id) and not d.senha_hash else None)(
            db.get(Usuario, p.possivel_duplicado_de) if p.possivel_duplicado_de else None),
        "outros": db.scalars(select(Usuario).where(Usuario.papel == "paciente", Usuario.id != p.id,
                                                   Usuario.profissional_id == admin.profissional_id,
                                                   Usuario.situacao == "ativo").order_by(Usuario.nome)).all()})


@router.post("/pacientes/{paciente_id}")
async def paciente_acao(paciente_id: int, request: Request, db: Session = Depends(get_db),
                        admin: Usuario = Depends(exigir_admin)):
    form = await _form(request)
    p = paciente_do_admin(db, admin, paciente_id)
    acao = form.get("acao")
    destino = f"/admin/pacientes/{p.id}"
    if acao == "juntar":
        outro = db.get(Usuario, int(form.get("outro_id") or 0))
        if not outro or outro.papel != "paciente" or outro.id == p.id or outro.senha_hash:
            raise HTTPException(400, "Não dá para juntar esses dois registros.")
        juntar_pacientes(db, manter=p, apagar=outro)
        db.commit()
        return RedirectResponse(f"/admin/pacientes/{p.id}?juntado=1", status_code=303)
    if acao == "nao_duplicado":
        p.possivel_duplicado_de = None
        db.commit()
        return RedirectResponse(f"/admin/pacientes/{p.id}", status_code=303)
    if acao == "dados":
        email = (form.get("email") or "").strip().lower() or None
        if email and (not EMAIL_RE.fullmatch(email) or db.scalar(select(Usuario).where(Usuario.email == email, Usuario.id != p.id))):
            raise HTTPException(400, "E-mail inválido ou já usado em outra conta.")
        cpf = re.sub(r"\D", "", form.get("cpf") or "")
        if cpf and not cpf_valido(cpf):
            raise HTTPException(400, "CPF inválido.")
        p.nome = (form.get("nome") or p.nome).strip()[:160]
        p.email, p.cpf = email, cpf
        p.whatsapp = normalizar_whatsapp(form.get("whatsapp") or "")
        p.situacao = form.get("situacao") if form.get("situacao") in ("ativo", "contato_antigo", "inativo") else p.situacao
        p.observacao_admin = (form.get("observacao_admin") or "")[:1000]
        p.aceita_whatsapp = bool(form.get("aceita_whatsapp"))
        p.convite_agenda = bool(form.get("convite_agenda"))
        resp_cpf = re.sub(r"\D", "", form.get("resp_cpf") or "")
        if resp_cpf and not cpf_valido(resp_cpf):
            raise HTTPException(400, "CPF do responsável financeiro inválido.")
        p.resp_nome = (form.get("resp_nome") or "").strip()[:160]
        p.resp_parentesco = (form.get("resp_parentesco") or "").strip()[:40]
        p.resp_cpf = resp_cpf
        p.resp_email = (form.get("resp_email") or "").strip().lower()[:255]
        p.resp_whatsapp = normalizar_whatsapp(form.get("resp_whatsapp") or "")
    elif acao == "fixo":
        try:
            dia = date.fromisoformat(form.get("data_inicio") or "")
            hora = time.fromisoformat(form.get("hora") or "")
            freq = int(form.get("frequencia") or 7)
        except ValueError:
            raise HTTPException(400, "Preencha a data e a hora.")
        if freq not in (7, 14):
            raise HTTPException(400, "Frequência inválida.")
        prof = db.get(Profissional, admin.profissional_id)
        inicio = combinar_local(dia, hora)
        if not form.get("forcar") and not horario_esta_livre_para_fixo(db, prof, inicio, freq, so_no_expediente=False):
            raise HTTPException(400, "Esse horário conflita com outro paciente. "
                                     "Para casal ou exceção, marque 'marcar mesmo assim'.")
        for antigo in db.scalars(select(HorarioFixo).where(HorarioFixo.paciente_id == p.id, HorarioFixo.ativo.is_(True))):
            encerrar_horario_fixo(db, antigo)
        hf = HorarioFixo(paciente_id=p.id, profissional_id=prof.id, dia_semana=dia.weekday(), hora=hora,
                         frequencia_dias=freq, data_inicio=dia)
        db.add(hf)
        db.flush()
        gerar_sessoes(db, hf, origem="admin")
        p.situacao = "ativo"
    elif acao == "encerrar_fixo":
        hf = db.get(HorarioFixo, int(form.get("fixo_id") or 0))
        if not hf or hf.paciente_id != p.id:
            raise HTTPException(404)
        encerrar_horario_fixo(db, hf)
    elif acao == "avulsa":
        try:
            quando = datetime.fromisoformat(form.get("quando") or "")
        except ValueError:
            raise HTTPException(400, "Data e hora inválidas.")
        inicio = utc(combinar_local(quando.date(), quando.time()))
        from app.agenda import horario_ocupado

        if not form.get("forcar") and horario_ocupado(db, admin.profissional_id, inicio):
            raise HTTPException(400, "Já existe sessão nesse horário. Para marcar mesmo assim, marque 'marcar mesmo assim'.")
        db.add(Sessao(paciente_id=p.id, profissional_id=admin.profissional_id, inicio=inicio, fim=inicio + DURACAO,
                      origem="admin"))
    elif acao == "pagamento":
        try:
            valor = Decimal((form.get("valor") or "0").replace(".", "").replace(",", "."))
            dia = date.fromisoformat(form.get("data") or "")
        except (InvalidOperation, ValueError):
            raise HTTPException(400, "Valor ou data inválidos.")
        db.add(Pagamento(paciente_id=p.id, profissional_id=admin.profissional_id, data=dia, valor=valor,
                         forma=(form.get("forma") or "pix")[:30], referencia=(form.get("referencia") or "")[:160],
                         nota_fiscal_emitida=bool(form.get("nf"))))
    elif acao == "casal":
        antigo = p.casal_com
        if antigo is not None:
            antigo.casal_com_id = None
            p.casal_com_id = None
        parceiro_id = int(form.get("parceiro_id") or 0)
        if parceiro_id:
            parceiro = paciente_do_admin(db, admin, parceiro_id)
            if parceiro.id == p.id:
                raise HTTPException(400, "Escolha outra pessoa.")
            if parceiro.casal_com is not None:
                parceiro.casal_com.casal_com_id = None
            p.casal_com_id, parceiro.casal_com_id = parceiro.id, p.id
    elif acao == "link":
        link = criar_link_acesso(db, p, "senha", horas=72)
        registrar_acesso(db, request, admin, "link_acesso", f"usuario:{p.id}")
        db.commit()
        return RedirectResponse(f"{destino}?link={quote(link)}#acesso", status_code=303)
    registrar_acesso(db, request, admin, f"paciente_{acao}", f"usuario:{p.id}")
    db.commit()
    return RedirectResponse(destino + "?ok=" + (acao or ""), status_code=303)


# --- Pagamentos ----------------------------------------------------------------

@router.get("/pagamentos")
def pagamentos(request: Request, mes: str = "", db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    hoje = local(agora_utc()).date()
    try:
        ano, m = (int(x) for x in mes.split("-")) if mes else (hoje.year, hoje.month)
        inicio = date(ano, m, 1)
    except ValueError:
        inicio = hoje.replace(day=1)
    fim = (inicio + timedelta(days=32)).replace(day=1)
    lista = db.scalars(select(Pagamento).where(Pagamento.profissional_id == admin.profissional_id,
                                               Pagamento.data >= inicio, Pagamento.data < fim)
                       .order_by(Pagamento.data.desc())).all()
    total = sum((x.valor for x in lista), Decimal(0))
    sem_nf = [x for x in lista if not x.nota_fiscal_emitida]
    anterior = (inicio - timedelta(days=1)).replace(day=1)
    return pagina(request, "admin/pagamentos.html", {"lista": lista, "total": total, "inicio": inicio, "sem_nf": len(sem_nf),
                                                     "anterior": anterior, "proximo": fim, "aba": "pagamentos"})


@router.post("/pagamentos/{pagamento_id}")
async def pagamento_nf(pagamento_id: int, request: Request, db: Session = Depends(get_db),
                       admin: Usuario = Depends(exigir_admin)):
    form = await _form(request)
    pg = db.get(Pagamento, pagamento_id)
    if not pg or pg.profissional_id != admin.profissional_id:
        raise HTTPException(404)
    if form.get("acao") == "excluir":
        db.delete(pg)
    else:
        pg.nota_fiscal_emitida = not pg.nota_fiscal_emitida
    db.commit()
    return RedirectResponse(form.get("voltar") or "/admin/pagamentos", status_code=303)


# --- Newsletter ----------------------------------------------------------------

@router.get("/newsletter")
def newsletter(request: Request, formato: str = "", db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    lista = db.scalars(select(Newsletter).where(Newsletter.descadastrado_em.is_(None)).order_by(Newsletter.criado_em.desc())).all()
    if formato == "csv":
        saida = io.StringIO()
        w = csv.writer(saida)
        w.writerow(["email", "nome", "origem", "cadastrado_em"])
        for n in lista:
            w.writerow([n.email, n.nome, n.origem, local(n.criado_em).strftime("%d/%m/%Y %H:%M")])
        return Response(saida.getvalue(), media_type="text/csv",
                        headers={"Content-Disposition": "attachment; filename=newsletter-grupo-nexo.csv"})
    return pagina(request, "admin/newsletter.html", {"lista": lista, "aba": "newsletter"})


# --- Biblioteca ----------------------------------------------------------------

def _slugificar(texto: str) -> str:
    import unicodedata

    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:150] or "texto"


@router.get("/biblioteca")
def biblioteca(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    lista = db.scalars(select(Artigo).order_by(Artigo.criado_em.desc())).all()
    return pagina(request, "admin/biblioteca.html", {"lista": lista, "aba": "biblioteca"})


@router.get("/biblioteca/{artigo_id}")
def biblioteca_editar(artigo_id: str, request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    a = None if artigo_id == "novo" else db.get(Artigo, int(artigo_id) if artigo_id.isdigit() else 0)
    if artigo_id != "novo" and not a:
        raise HTTPException(404)
    return pagina(request, "admin/biblioteca_editar.html", {"a": a, "aba": "biblioteca"})


@router.post("/biblioteca/{artigo_id}")
async def biblioteca_salvar(artigo_id: str, request: Request, db: Session = Depends(get_db),
                            admin: Usuario = Depends(exigir_admin)):
    form = await _form(request)
    a = Artigo(autor_id=admin.profissional_id, slug="", titulo="", corpo="") if artigo_id == "novo" else db.get(
        Artigo, int(artigo_id) if artigo_id.isdigit() else 0)
    if not a:
        raise HTTPException(404)
    if form.get("acao") == "excluir" and a.id:
        db.delete(a)
        db.commit()
        return RedirectResponse("/admin/biblioteca", status_code=303)
    a.titulo = (form.get("titulo") or "").strip()[:200]
    a.resumo = (form.get("resumo") or "").strip()[:300]
    a.corpo = (form.get("corpo") or "").strip()
    link_video = (form.get("video") or "").strip()
    a.video_youtube = codigo_youtube(link_video) if link_video else ""
    if link_video and not a.video_youtube:
        raise HTTPException(400, "Não reconheci esse link do YouTube. Copie o endereço do vídeo e cole de novo.")
    a.tema = _slugificar(form.get("tema") or "geral")[:40]
    a.publico = True  # decisão: todos os textos são públicos
    a.publicado = bool(form.get("publicado"))
    if not a.titulo or not (a.corpo or a.video_youtube):
        raise HTTPException(400, "Coloque um título e um texto ou um vídeo.")
    if not a.slug:
        base = _slugificar(a.titulo)
        slug, n = base, 2
        while db.scalar(select(Artigo).where(Artigo.slug == slug)):
            slug, n = f"{base}-{n}", n + 1
        a.slug = slug
        db.add(a)
    db.commit()
    return RedirectResponse("/admin/biblioteca?ok=1", status_code=303)


def codigo_youtube(link: str) -> str:
    """Aceita youtu.be/X, youtube.com/watch?v=X, /shorts/X, /embed/X, /live/X ou o próprio código."""
    m = re.search(r"(?:youtu\.be/|youtube(?:-nocookie)?\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/|live/))([A-Za-z0-9_-]{11})", link)
    if m:
        return m.group(1)
    return link if re.fullmatch(r"[A-Za-z0-9_-]{11}", link) else ""


# --- Importar ------------------------------------------------------------------

@router.get("/importar")
def importar(request: Request, admin: Usuario = Depends(exigir_admin)):
    return pagina(request, "admin/importar.html", {"aba": "importar"})


@router.post("/importar")
async def importar_enviar(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    form = await _form(request)
    arquivo: UploadFile | None = form.get("arquivo")
    tipo = form.get("tipo")
    if not arquivo or not getattr(arquivo, "filename", ""):
        return pagina(request, "admin/importar.html", {"aba": "importar", "erro": "Escolha o arquivo."}, status_code=400)
    conteudo = await arquivo.read()
    if len(conteudo) > 50 * 1024 * 1024:
        return pagina(request, "admin/importar.html", {"aba": "importar", "erro": "Arquivo maior que 50 MB."}, status_code=400)
    prof = db.get(Profissional, admin.profissional_id)
    try:
        if tipo == "theravus":
            rel = importar_theravus(db, ler_theravus(conteudo), prof)
        elif tipo == "doctoralia":
            rel = importar_doctoralia_csv(db, conteudo, prof)
        else:
            raise ValueError("Escolha a origem do arquivo.")
    except (ValueError, KeyError, json.JSONDecodeError) as erro:
        db.rollback()
        return pagina(request, "admin/importar.html", {"aba": "importar", "erro": f"Não consegui ler o arquivo: {erro}"},
                      status_code=400)
    registrar_acesso(db, request, admin, f"importacao_{tipo}", arquivo.filename[:100])
    db.commit()
    return pagina(request, "admin/importar.html", {"aba": "importar", "rel": rel, "tipo": tipo})


# --- Folgas: férias, feriados e dias sem atendimento -------------------------------

@router.get("/folgas")
def folgas(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    from app.models import Bloqueio

    hoje = local(agora_utc()).date()
    lista = db.scalars(select(Bloqueio).where(Bloqueio.profissional_id == admin.profissional_id, Bloqueio.fim >= hoje)
                       .order_by(Bloqueio.inicio)).all()
    return pagina(request, "admin/folgas.html", {"lista": lista, "aba": "folgas", "hoje": hoje,
                                                 "n": request.query_params.get("n"),
                                                 "bloq": request.query_params.get("bloq"),
                                                 "conflitos": request.query_params.get("conflitos", ""),
                                                 "dia": q if re.fullmatch(r"\d{4}-\d{2}-\d{2}", q := request.query_params.get("dia") or "") else ""})


@router.post("/folgas")
async def folgas_acao(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    from datetime import date as _date

    from app.agenda import AgendaErro, criar_bloqueio, remover_bloqueio
    from app.models import Bloqueio
    from app.notificacoes import avisar_folga

    form = await _form(request)
    prof = db.get(Profissional, admin.profissional_id)
    if form.get("acao") == "remover":
        b = db.get(Bloqueio, int(form.get("id") or 0))
        if not b or b.profissional_id != prof.id:
            raise HTTPException(404)
        voltam = remover_bloqueio(db, b)
        registrar_acesso(db, request, admin, "folga_removida")
        db.commit()
        if form.get("avisar"):
            avisar_folga(voltam, mantida=True)
        return RedirectResponse("/admin/folgas", status_code=303)
    if form.get("acao") == "horario":
        from datetime import time as _time
        from urllib.parse import quote

        from app.agenda import criar_bloqueio_horario
        try:
            inicio = _date.fromisoformat(form.get("dia") or "")
            semanal = bool(form.get("semanal"))
            fim = _date.fromisoformat(form.get("ate")) if semanal and form.get("ate") else (
                inicio + timedelta(days=364) if semanal else inicio)
            b, no_trecho = criar_bloqueio_horario(
                db, prof, inicio, fim, _time.fromisoformat(form.get("das") or ""), _time.fromisoformat(form.get("as") or ""),
                semanal, (form.get("motivo") or "").strip())
        except (ValueError, AgendaErro) as e:
            db.rollback()
            raise HTTPException(400, str(e) if isinstance(e, AgendaErro) else "Confira o dia e os horários.")
        registrar_acesso(db, request, admin, "horario_bloqueado", f"{inicio} {b.hora_inicio}-{b.hora_fim}")
        db.commit()
        nomes = "; ".join(f"{local(s.inicio).strftime('%d/%m %H:%M')} {s.paciente.primeiro_nome}" for s in no_trecho[:8])
        return RedirectResponse(f"/admin/folgas?bloq=1&conflitos={quote(nomes)}", status_code=303)
    try:
        inicio = _date.fromisoformat(form.get("inicio") or "")
        fim = _date.fromisoformat(form.get("fim") or "") if form.get("fim") else inicio
        b, afetadas = criar_bloqueio(db, prof, inicio, fim, (form.get("motivo") or "").strip())
    except (ValueError, AgendaErro) as e:
        db.rollback()
        raise HTTPException(400, str(e) if isinstance(e, AgendaErro) else "Confira as datas.")
    registrar_acesso(db, request, admin, "folga_criada", f"{inicio}..{fim}")
    db.commit()
    if form.get("avisar"):
        avisar_folga(afetadas)
    return RedirectResponse(f"/admin/folgas?n={len(afetadas)}", status_code=303)


def juntar_pacientes(db: Session, manter: Usuario, apagar: Usuario) -> None:
    """Passa sessões, pagamentos, horários e tudo o mais de um registro para o outro e apaga o vazio."""
    from sqlalchemy import update

    from app.database import Base

    for tabela in Base.metadata.sorted_tables:
        for col in tabela.columns:
            if any(fk.column.table.name == "usuarios" for fk in col.foreign_keys):
                db.execute(update(tabela).where(col == apagar.id).values({col.name: manter.id}))
    for campo in ("cpf", "origem_id", "resp_nome", "resp_parentesco", "resp_cpf", "resp_email", "resp_whatsapp"):
        if not getattr(manter, campo) and getattr(apagar, campo):
            setattr(manter, campo, getattr(apagar, campo))
    if apagar.observacao_admin:
        manter.observacao_admin = (manter.observacao_admin + "\n" + apagar.observacao_admin).strip()[:1000]
    manter.profissional_id = manter.profissional_id or apagar.profissional_id
    manter.possivel_duplicado_de = None
    db.flush()
    db.delete(apagar)


# --- Visitas e buscas (medição própria, sem cookie) ----------------------------

@router.get("/visitas")
def visitas(request: Request, dias: int = 30, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    from collections import Counter
    from datetime import timedelta as _td

    from app.agenda import agora_utc, local
    from app.models import Visita

    dias = dias if dias in (7, 30, 90) else 30
    hoje = local(agora_utc()).date()
    desde = hoje - _td(days=dias - 1)
    linhas = db.scalars(select(Visita).where(Visita.dia >= desde)).all()
    vis = [v for v in linhas if v.tipo == "visita"]
    buscas = [v for v in linhas if v.tipo == "busca"]
    eve = [v for v in linhas if v.tipo == "evento"]

    def soma(lista, chave):
        c = Counter()
        for v in lista:
            c[chave(v)] += v.contagem
        return c.most_common()

    por_dia = dict(soma(vis, lambda v: v.dia))
    serie = [(desde + _td(days=i), por_dia.get(desde + _td(days=i), 0)) for i in range(dias)]
    externas = [v for v in vis if v.origem != "interno"]
    campanhas = [(f"{a} / {b}" + (f" / {c}" if c else ""), n) for (a, b, c), n in
                 soma([v for v in vis if v.utm_source], lambda v: (v.utm_source, v.utm_medium, v.utm_campaign))]
    inicio_utc = datetime.combine(desde, datetime.min.time()).replace(tzinfo=timezone.utc) - _td(hours=3)
    cadastros = db.scalars(select(Usuario).where(Usuario.papel == "paciente", Usuario.origem == "cadastro",
                                                 Usuario.criado_em >= inicio_utc)).all()
    primeiras = db.scalar(select(func.count(Sessao.id)).where(Sessao.origem == "primeira",
                                                               Sessao.criado_em >= inicio_utc)) or 0
    total_visitas = sum(n for _, n in serie)
    contatos = sum(v.contagem for v in eve if v.evento in ("whatsapp", "telefone"))
    agendar = sum(v.contagem for v in eve if v.evento.startswith("agendar"))
    return pagina(request, "admin/visitas.html", {
        "aba": "visitas", "dias": dias, "serie": serie, "maximo": max([n for _, n in serie] + [1]),
        "total_visitas": total_visitas, "entradas": sum(v.contagem for v in externas),
        "contatos": contatos, "agendar": agendar, "cadastros": len(cadastros), "primeiras": primeiras,
        "origens": soma(externas, lambda v: v.origem)[:12],
        "paginas": soma(externas, lambda v: v.caminho)[:15],
        "todas_paginas": soma(vis, lambda v: v.caminho)[:15],
        "eventos": soma(eve, lambda v: v.evento),
        "eventos_paginas": soma([v for v in eve if v.evento in ("whatsapp", "telefone") or v.evento.startswith("agendar")],
                                lambda v: v.caminho)[:10],
        "dispositivos": soma(vis, lambda v: v.dispositivo or "não informado"),
        "campanhas": campanhas[:10],
        "como_conheceu": Counter(u.como_conheceu or "Não respondeu" for u in cadastros).most_common(),
        "buscas": soma(buscas, lambda v: v.caminho)[:15],
        "buscas_sem": soma([v for v in buscas if v.evento == "sem_resultado"], lambda v: v.caminho)[:10],
    })


# --- Textos e fotos do site -------------------------------------------------

@router.get("/textos")
def textos_ver(request: Request, admin: Usuario = Depends(exigir_admin)):
    from app import textos as tx
    alterados = tx._alterados()
    grupos: dict[str, list] = {}
    for t in tx.TEXTOS:
        grupos.setdefault(t.pagina, []).append((t, alterados.get("texto." + t.chave) or t.padrao,
                                                bool(alterados.get("texto." + t.chave))))
    fotos = [(f, tx.FOTO(f.chave), bool(alterados.get("foto." + f.chave))) for f in tx.FOTOS]
    return pagina(request, "admin/textos.html", {"grupos": grupos, "fotos": fotos, "aba": "textos",
                                                 "ok": request.query_params.get("ok")})


@router.post("/textos")
async def textos_salvar(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    from app import ajustes
    from app import textos as tx
    form = await _form(request)
    acao = form.get("acao")
    if acao == "textos":
        mudou = 0
        for t in tx.TEXTOS:
            if f"t.{t.chave}" not in form:
                continue
            novo = str(form.get(f"t.{t.chave}") or "").replace("\r\n", "\n").strip()[:4000]
            if not t.longo:
                novo = " ".join(novo.split())
            valor = "" if (not novo or novo == t.padrao) else novo
            if valor != (tx._alterados().get("texto." + t.chave) or ""):
                ajustes.gravar(db, "texto." + t.chave, valor)
                mudou += 1
        tx.limpar_cache()
        registrar_acesso(db, request, admin, "textos_site", f"{mudou} texto(s)")
        db.commit()
        return RedirectResponse(f"/admin/textos?ok=textos#{form.get('ancora') or ''}", status_code=303)
    chave = form.get("foto")
    if chave not in tx.FOTOS_POR_CHAVE:
        raise HTTPException(400)
    if acao == "foto_original":
        ajustes.gravar(db, "foto." + chave, "")
    elif acao == "foto":
        arquivo: UploadFile | None = form.get("arquivo")
        dados = await arquivo.read() if arquivo and getattr(arquivo, "filename", "") else b""
        if not dados:
            raise HTTPException(400, "Escolha a foto.")
        if len(dados) > 15 * 1024 * 1024:
            raise HTTPException(400, "Foto maior que 15 MB.")
        try:
            nome = tx.salvar_foto(chave, dados)
        except Exception:
            raise HTTPException(400, "Não consegui abrir essa imagem. Envie uma foto JPG, PNG ou WEBP.")
        ajustes.gravar(db, "foto." + chave, nome)
    else:
        raise HTTPException(400)
    tx.limpar_cache()
    registrar_acesso(db, request, admin, "foto_site", f"{acao} {chave}")
    db.commit()
    return RedirectResponse("/admin/textos?ok=foto#fotos", status_code=303)


@router.get("/textos/{tipo}")
def textos_lista(tipo: str, request: Request, admin: Usuario = Depends(exigir_admin)):
    from app import textos as tx
    if tipo not in tx.TIPOS:
        raise HTTPException(404)
    return pagina(request, "admin/textos_lista.html", {"tipo": tipo, "nome_tipo": tx.TIPOS[tipo][0],
                                                       "itens": tx.itens(tipo), "aba": "textos"})


@router.get("/textos/{tipo}/{slug}")
def textos_item(tipo: str, slug: str, request: Request, admin: Usuario = Depends(exigir_admin)):
    from app import textos as tx
    it = tx.item(tipo, slug) if tipo in tx.TIPOS else None
    if not it:
        raise HTTPException(404)
    return pagina(request, "admin/textos_item.html", {
        "tipo": tipo, "nome_tipo": tx.TIPOS[tipo][0], "endereco": tx.TIPOS[tipo][1] + slug, "it": it,
        "orig": tx.original(tipo, slug), "campos": tx.campos(tipo, slug), "aba": "textos",
        "ok": request.query_params.get("ok")})


@router.post("/textos/{tipo}/{slug}")
async def textos_item_salvar(tipo: str, slug: str, request: Request, db: Session = Depends(get_db),
                             admin: Usuario = Depends(exigir_admin)):
    from app import ajustes
    from app import textos as tx
    orig = tx.original(tipo, slug) if tipo in tx.TIPOS else None
    if not orig:
        raise HTTPException(404)
    form = await _form(request)
    acao = form.get("acao")
    volta = f"/admin/textos/{tipo}/{slug}"
    if acao == "textos":
        mudou = 0
        for c in tx.campos(tipo, slug):
            chave = tx.chave_item(tipo, slug, c.nome)
            valor = tx.para_guardar(c, tx.ler_formulario(c, form), orig.get(c.nome))
            if valor != (tx._alterados().get(chave) or ""):
                ajustes.gravar(db, chave, valor)
                mudou += 1
        ok = "textos"
        registrar_acesso(db, request, admin, "textos_site", f"{tipo} {slug}: {mudou} campo(s)")
    elif acao == "original":
        for c in tx.campos(tipo, slug):
            ajustes.gravar(db, tx.chave_item(tipo, slug, c.nome), "")
        ok = "original"
        registrar_acesso(db, request, admin, "textos_site", f"{tipo} {slug}: original")
    elif acao == "foto":
        arquivo: UploadFile | None = form.get("arquivo")
        dados = await arquivo.read() if arquivo and getattr(arquivo, "filename", "") else b""
        if not dados:
            raise HTTPException(400, "Escolha a foto.")
        if len(dados) > 15 * 1024 * 1024:
            raise HTTPException(400, "Foto maior que 15 MB.")
        try:
            nome = tx.salvar_foto(f"{tipo}.{slug}", dados)
        except Exception:
            raise HTTPException(400, "Não consegui abrir essa imagem. Envie uma foto JPG, PNG ou WEBP.")
        ajustes.gravar(db, tx.chave_item(tipo, slug), nome)
        ok = "foto"
        registrar_acesso(db, request, admin, "foto_site", f"{tipo} {slug}")
    elif acao == "foto_tirar":
        ajustes.gravar(db, tx.chave_item(tipo, slug), "")
        ok = "foto_tirada"
        registrar_acesso(db, request, admin, "foto_site", f"{tipo} {slug}: tirada")
    else:
        raise HTTPException(400)
    tx.limpar_cache()
    db.commit()
    return RedirectResponse(f"{volta}?ok={ok}", status_code=303)


# --- Ajustes (chave da devolutiva, link de avaliação) -------------------------

@router.get("/ajustes")
def ajustes_ver(request: Request, admin: Usuario = Depends(exigir_admin)):
    from app import ajustes
    from app.ia import gasto_do_mes

    prof = admin.profissional
    chave = ajustes.ler("anthropic_chave")
    gasto, chamadas = gasto_do_mes()
    return pagina(request, "admin/ajustes.html", {
        "aba": "ajustes", "tem_chave": bool(chave), "fim_chave": chave[-4:] if chave else "",
        "link_avaliacao": __import__("app.config", fromlist=["link_avaliacao"]).link_avaliacao(prof.slug) if prof else "",
        "link_doctoralia": ajustes.ler(f"link_avaliacao_doctoralia_{prof.slug}") if prof else "",
        "destino_avaliacao": ajustes.ler(f"avaliacao_destino_{prof.slug}", "google") if prof else "google",
        "sala_meet": config.sala_meet(prof.slug) if prof else "",
        "lembrete_prof": __import__("app.notificacoes", fromlist=["x"]).avisa_sessoes_ao_profissional(prof.slug) if prof else False,
        "gasto": gasto, "chamadas": chamadas, "ok": request.query_params.get("ok"),
        "rep": __import__("app.reputacao", fromlist=["de"]).de(prof.slug) if prof else {},
        "tags": {k: ajustes.ler(k) for k in ("tag_gtm", "tag_ga4", "tag_ads", "tag_ads_whatsapp", "tag_ads_agendar",
                                              "tag_meta", "tag_google_verif", "tag_meta_verif")}})


@router.post("/ajustes")
async def ajustes_salvar(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    from app import ajustes

    form = await _form(request)
    acao = form.get("acao")
    if acao == "chave":
        chave = (form.get("anthropic_chave") or "").strip()
        if chave and not chave.startswith("sk-ant-"):
            raise HTTPException(400, "Essa não parece uma chave da Anthropic (ela começa com sk-ant-).")
        ajustes.gravar(db, "anthropic_chave", chave)
        registrar_acesso(db, request, admin, "ajuste_chave_ia", "removida" if not chave else "alterada")
    elif acao == "avaliacao" and admin.profissional:
        link = (form.get("link_avaliacao") or "").strip()
        if link and not link.startswith("https://"):
            raise HTTPException(400, "Cole o link completo, começando com https://")
        doc = (form.get("link_doctoralia") or "").strip()
        if doc and not doc.startswith("https://"):
            raise HTTPException(400, "Cole o link completo do Doctoralia, começando com https://")
        slug = admin.profissional.slug
        ajustes.gravar(db, f"link_avaliacao_{slug}", link[:500])
        ajustes.gravar(db, f"link_avaliacao_doctoralia_{slug}", doc[:500])
        ajustes.gravar(db, f"avaliacao_destino_{slug}", "doctoralia" if form.get("avaliacao_destino") == "doctoralia" else "google")
        registrar_acesso(db, request, admin, "ajuste_link_avaliacao")
    elif acao == "avisos_prof" and admin.profissional:
        ajustes.gravar(db, f"lembrete_prof_{admin.profissional.slug}", "sim" if form.get("lembrete_prof") else "nao")
        registrar_acesso(db, request, admin, "ajuste_lembrete_prof")
    elif acao == "sala" and admin.profissional:
        sala = (form.get("sala_meet") or "").strip()
        if sala and not sala.startswith("https://meet.google.com/"):
            raise HTTPException(400, "Use um link do Google Meet (https://meet.google.com/…).")
        ajustes.gravar(db, f"sala_meet_{admin.profissional.slug}", sala[:200])
        registrar_acesso(db, request, admin, "ajuste_sala_meet")
    elif acao == "tags":
        import re as _re
        formatos = {"tag_gtm": r"GTM-[A-Z0-9]+", "tag_ga4": r"G-[A-Z0-9]+", "tag_ads": r"AW-\d+",
                    "tag_ads_whatsapp": r"[A-Za-z0-9_\-]+", "tag_ads_agendar": r"[A-Za-z0-9_\-]+", "tag_meta": r"\d{6,20}",
                    "tag_google_verif": r"[A-Za-z0-9_\-]+", "tag_meta_verif": r"[a-z0-9]+"}
        for chave, formato in formatos.items():
            v = (form.get(chave) or "").strip()
            if v and not _re.fullmatch(formato, v):
                raise HTTPException(400, f"O código em '{chave.replace('tag_', '')}' não está no formato esperado. Confira e cole de novo.")
            ajustes.gravar(db, chave, v)
        registrar_acesso(db, request, admin, "ajuste_tags")
    elif acao == "reputacao" and admin.profissional:
        from app.reputacao import CAMPOS
        for c in CAMPOS:
            v = (form.get(c) or "").strip()[:300]
            if c.endswith("_url") and v and not v.startswith("https://"):
                raise HTTPException(400, "Os links precisam começar com https://")
            ajustes.gravar(db, f"rep_{c}_{admin.profissional.slug}", v)
        registrar_acesso(db, request, admin, "ajuste_reputacao")
    db.commit()
    return RedirectResponse("/admin/ajustes?ok=1", status_code=303)


# --- Ponte com o Google (agenda com Meet e e-mails) ------------------------------

@router.get("/google")
def ponte_ver(request: Request, admin: Usuario = Depends(exigir_admin)):
    from datetime import datetime, timedelta, timezone

    from app import ajustes, ponte_google

    pendente = ajustes.ler("ponte_pendente_hash")
    em = ajustes.ler("ponte_pendente_em")
    if pendente and em and datetime.now(timezone.utc) - datetime.fromisoformat(em) > timedelta(hours=2):
        pendente = ""
    return pagina(request, "admin/google.html", {
        "aba": "google", "ativa": ponte_google.ativa(), "ultimo": ajustes.ler("ponte_ultimo_contato"),
        "erros": ajustes.ler("ponte_ultimos_erros"), "codigo": ponte_google.codigo_script(),
        "pendente": ponte_google.codigo_de(pendente) if pendente else "", "aprovada": bool(ajustes.ler("ponte_chave_hash"))})


@router.post("/google")
async def ponte_aprovar(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    from app import ponte_google

    form = await _form(request)
    if form.get("acao") == "aprovar" and ponte_google.aprovar_pendente(db):
        registrar_acesso(db, request, admin, "ponte_google_aprovada")
        db.commit()
        return RedirectResponse("/admin/google?aprovada=1", status_code=303)
    raise HTTPException(400, "Não há pedido de ligação recente. Rode a função instalar no Google de novo.")


# --- Horários de atendimento e mensagens --------------------------------------

@router.get("/horarios")
def horarios(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    prof = db.get(Profissional, admin.profissional_id)
    por_dia = {d.dia_semana: d for d in prof.disponibilidades}
    return pagina(request, "admin/horarios.html", {"prof": prof, "por_dia": por_dia, "dias": DIAS_SEMANA, "aba": "horarios"})


@router.post("/horarios")
async def horarios_salvar(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    form = await _form(request)
    prof = db.get(Profissional, admin.profissional_id)
    novas = []
    for d in range(7):
        if form.get(f"ativo{d}"):
            try:
                ini, fim = time.fromisoformat(form.get(f"inicio{d}") or ""), time.fromisoformat(form.get(f"fim{d}") or "")
            except ValueError:
                raise HTTPException(400, f"Horário inválido na {DIAS_SEMANA[d]}.")
            if fim <= ini:
                raise HTTPException(400, f"Na {DIAS_SEMANA[d]}, o fim precisa ser depois do início.")
            novas.append(Disponibilidade(dia_semana=d, inicio=ini, fim=fim))
    prof.disponibilidades.clear()
    prof.disponibilidades.extend(novas)
    prof.google_agenda_id = (form.get("google_agenda_id") or "").strip()[:255]
    db.commit()
    return RedirectResponse("/admin/horarios?ok=1", status_code=303)


@router.get("/mensagens")
def mensagens(request: Request, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_admin)):
    meus = select(Usuario.id).where(Usuario.profissional_id == admin.profissional_id)
    lista = db.scalars(select(MensagemEnviada).where(MensagemEnviada.usuario_id.in_(meus))
                       .order_by(MensagemEnviada.criado_em.desc()).limit(200)).all()
    nomes = {u.id: u.nome for u in db.scalars(select(Usuario).where(Usuario.id.in_({m.usuario_id for m in lista})))}
    return pagina(request, "admin/mensagens.html", {"lista": lista, "nomes": nomes, "aba": "mensagens"})
