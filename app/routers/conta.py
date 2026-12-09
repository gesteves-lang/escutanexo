"""Cadastro, entrar, sair, recuperar senha, entrar por link e 'Minha conta'."""
from __future__ import annotations

import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import config
from app.database import get_db
from app.models import TokenAcesso, Usuario
from app.notificacoes import enviar_email, normalizar_whatsapp
from app.security import (
    csrf_confere,
    encerrar_sessao,
    expira_em,
    hash_senha,
    hash_token,
    iniciar_sessao,
    ip_do_pedido,
    limite_formularios,
    limite_login,
    novo_token,
    senha_fraca,
    verificar_senha,
)
from app.web import exigir_login, pagina, profissionais, usuario_atual

router = APIRouter()
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


from app.config import COMO_CONHECEU  # noqa: E402


def _sem_acento(texto: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", (texto or "").lower()) if unicodedata.category(c) != "Mn").strip()


def variantes_whatsapp(numero: str) -> set[str]:
    """O mesmo celular com e sem o 9 da frente (55 31 9xxxx-xxxx e 55 31 xxxx-xxxx)."""
    if not numero:
        return set()
    v = {numero}
    if numero.startswith("55") and len(numero) == 13 and numero[4] == "9":
        v.add(numero[:4] + numero[5:])
    elif numero.startswith("55") and len(numero) == 12:
        v.add(numero[:4] + "9" + numero[4:])
    return v


def paciente_ja_registrado(db: Session, whatsapp: str, email: str, nome: str):
    """Procura o paciente que já estava na base sem conta no site.

    Junta automaticamente quando o e-mail é o mesmo, ou quando o telefone é o mesmo e o primeiro nome
    confere. Se só o telefone bate, não junta (pode ser outra pessoa usando o mesmo número): devolve o
    registro parecido para o admin conferir.
    """
    sem_conta = (Usuario.papel == "paciente") & Usuario.senha_hash.is_(None)
    por_email = db.scalar(select(Usuario).where(sem_conta, func.lower(func.trim(Usuario.email)) == email)) if email else None
    if por_email:
        return por_email, None
    if not whatsapp:
        return None, None
    candidatos = db.scalars(select(Usuario).where(sem_conta, Usuario.whatsapp.in_(variantes_whatsapp(whatsapp)))).all()
    primeiro = _sem_acento(nome).split(" ")[0]
    for c in candidatos:
        if _sem_acento(c.nome).split(" ")[0] == primeiro and not c.email:
            return c, None
    return None, (candidatos[0] if candidatos else None)


def _destino_seguro(proximo: str | None, usuario: Usuario) -> str:
    if proximo and proximo.startswith("/") and not proximo.startswith("//") and "\\" not in proximo:
        return proximo
    return "/admin" if usuario.eh_admin else "/painel"


def cpf_valido(cpf: str) -> bool:
    d = re.sub(r"\D", "", cpf)
    if len(d) != 11 or d == d[0] * 11:
        return False
    for i in (9, 10):
        soma = sum(int(d[n]) * ((i + 1) - n) for n in range(i))
        digito = (soma * 10) % 11 % 10
        if digito != int(d[i]):
            return False
    return True


def criar_link_acesso(db: Session, usuario: Usuario, finalidade: str, horas: int = 24) -> str:
    token, h = novo_token()
    db.add(TokenAcesso(usuario_id=usuario.id, token_hash=h, finalidade=finalidade, expira_em=expira_em(horas)))
    db.commit()
    return f"{config.SITE_URL}/acesso/{token}"


# --- Cadastro ----------------------------------------------------------------

@router.get("/cadastro")
def cadastro_form(request: Request, para: str = "", proximo: str = "", guardar: int = 0, db: Session = Depends(get_db),
                  usuario: Usuario | None = Depends(usuario_atual)):
    if usuario:
        return RedirectResponse(_destino_seguro(proximo, usuario) if proximo else "/painel", status_code=303)
    return pagina(request, "conta/cadastro.html", {"profissionais": profissionais(db), "f": {"profissional": para},
                                                   "proximo": proximo, "guardar": guardar})


@router.post("/cadastro")
async def cadastro_enviar(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    f = {k: (form.get(k) or "").strip() for k in ("nome", "email", "whatsapp", "cpf", "profissional", "como_conheceu",
                                                  "tem_responsavel", "resp_nome", "resp_parentesco", "resp_cpf", "resp_whatsapp", "resp_email")}
    f["email"] = f["email"].lower()
    erro = None
    if form.get("site"):
        erro = "Não foi possível concluir o cadastro."
    elif not csrf_confere(request, form.get("csrf")):
        erro = "O formulário expirou. Tente de novo."
    elif not limite_formularios.permitido("cad:" + ip_do_pedido(request)):
        erro = "Muitas tentativas. Tente de novo mais tarde."
    elif len(f["nome"]) < 3:
        erro = "Escreva seu nome completo."
    elif not EMAIL_RE.fullmatch(f["email"]):
        erro = "Confira o e-mail."
    elif len(re.sub(r"\D", "", f["whatsapp"])) < 10:
        erro = "Informe o WhatsApp com DDD."
    elif f["cpf"] and not cpf_valido(f["cpf"]):
        erro = "O CPF não parece válido. Confira os números."
    elif (fraca := senha_fraca(form.get("senha") or "")):
        erro = fraca
    elif form.get("senha") != form.get("confirmar"):
        erro = "As duas senhas não são iguais."
    elif not form.get("maior_idade"):
        erro = "O atendimento do Grupo Nexo é para maiores de 18 anos."
    elif not form.get("termos"):
        erro = "Para criar a conta, é preciso concordar com os termos e a política de privacidade."
    elif db.scalar(select(Usuario).where(func.lower(Usuario.email) == f["email"], Usuario.senha_hash.is_not(None))):
        erro = "Já existe uma conta com este e-mail. Use 'Entrar' ou 'Esqueci minha senha'."
    elif form.get("tem_responsavel") and len((form.get("resp_nome") or "").strip()) < 3:
        erro = "Escreva o nome de quem paga as sessões."
    elif form.get("tem_responsavel") and form.get("resp_cpf") and not cpf_valido(form.get("resp_cpf")):
        erro = "O CPF de quem paga não parece válido."
    if erro:
        return pagina(request, "conta/cadastro.html", {"erro": erro, "f": f, "profissionais": profissionais(db),
                                                       "proximo": form.get("proximo") or ""}, status_code=400)

    prof_id = next((p.id for p in profissionais(db) if p.slug == f["profissional"]), None)
    whatsapp = normalizar_whatsapp(f["whatsapp"])
    como = (form.get("como_conheceu") or "")[:40] if (form.get("como_conheceu") or "") in COMO_CONHECEU else ""
    existente, parecido = paciente_ja_registrado(db, whatsapp, f["email"], f["nome"])
    if existente:
        # A pessoa já estava na base (Theravus, Doctoralia ou cadastrada pelo admin): a conta nova entra no
        # mesmo registro, com o histórico de sessões, em vez de criar outro paciente.
        u = existente
        u.email, u.senha_hash = f["email"], hash_senha(form["senha"])
        u.whatsapp = whatsapp or u.whatsapp
        u.cpf = re.sub(r"\D", "", f["cpf"]) or u.cpf
        u.profissional_id = u.profissional_id or prof_id
        u.aceitou_termos_em, u.aceita_novidades = datetime.now(timezone.utc), bool(form.get("novidades"))
        u.como_conheceu = u.como_conheceu or como
        if u.situacao != "ativo":
            u.situacao = "ativo"
    else:
        u = Usuario(nome=f["nome"], email=f["email"], senha_hash=hash_senha(form["senha"]), papel="paciente",
                    whatsapp=whatsapp, cpf=re.sub(r"\D", "", f["cpf"]),
                    profissional_id=prof_id, aceitou_termos_em=datetime.now(timezone.utc),
                    aceita_novidades=bool(form.get("novidades")), origem="cadastro", como_conheceu=como,
                    possivel_duplicado_de=parecido.id if parecido else None)
        db.add(u)
    if form.get("tem_responsavel"):
        u.resp_nome = (form.get("resp_nome") or "").strip()[:160]
        u.resp_parentesco = (form.get("resp_parentesco") or "").strip()[:40]
        u.resp_cpf = re.sub(r"\D", "", form.get("resp_cpf") or "")
        u.resp_email = (form.get("resp_email") or "").strip().lower()[:255]
        u.resp_whatsapp = normalizar_whatsapp(form.get("resp_whatsapp") or "")
    db.commit()
    proximo = form.get("proximo") or ""
    resposta = RedirectResponse(_destino_seguro(proximo, u) if proximo else "/painel?bemvindo=1", status_code=303)
    iniciar_sessao(resposta, u)
    return resposta


# --- Entrar / sair -------------------------------------------------------------

@router.get("/entrar")
def entrar_form(request: Request, proximo: str = "", usuario: Usuario | None = Depends(usuario_atual)):
    if usuario:
        return RedirectResponse(_destino_seguro(proximo, usuario), status_code=303)
    return pagina(request, "conta/entrar.html", {"proximo": proximo})


@router.post("/entrar")
async def entrar_enviar(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    email = (form.get("email") or "").strip().lower()
    proximo = form.get("proximo") or ""
    erro = None
    if not csrf_confere(request, form.get("csrf")):
        erro = "O formulário expirou. Tente de novo."
    elif not limite_login.permitido(ip_do_pedido(request)) or not limite_login.permitido("e:" + email):
        erro = "Muitas tentativas seguidas. Espere 15 minutos ou use 'Esqueci minha senha'."
    else:
        u = db.scalar(select(Usuario).where(func.lower(func.trim(Usuario.email)) == email, Usuario.ativo.is_(True)))
        if u and not u.senha_hash:
            erro = ("Você já é paciente e o seu e-mail está cadastrado, mas ainda não criou uma senha no site. "
                    "Toque em 'Primeiro acesso ou esqueci minha senha' logo abaixo: mandamos um link para você criar a senha.")
        elif not u or not verificar_senha(form.get("senha") or "", u.senha_hash):
            erro = "E-mail ou senha incorretos."
    if erro:
        return pagina(request, "conta/entrar.html", {"erro": erro, "email": email, "proximo": proximo},
                      status_code=400)
    u.ultimo_acesso_em = datetime.now(timezone.utc)
    db.commit()
    resposta = RedirectResponse(_destino_seguro(proximo, u), status_code=303)
    iniciar_sessao(resposta, u)
    return resposta


@router.post("/sair")
async def sair(request: Request):
    resposta = RedirectResponse("/", status_code=303)
    encerrar_sessao(resposta)
    return resposta


# --- Esqueci a senha / entrar por link no e-mail ----------------------------

@router.get("/esqueci-senha")
def esqueci_form(request: Request, usuario: Usuario | None = Depends(usuario_atual)):
    return pagina(request, "conta/esqueci.html")


@router.post("/esqueci-senha")
async def esqueci_enviar(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    email = (form.get("email") or "").strip().lower()
    finalidade = "entrar" if form.get("modo") == "link" else "senha"
    if csrf_confere(request, form.get("csrf")) and limite_formularios.permitido("esq:" + ip_do_pedido(request)):
        u = db.scalar(select(Usuario).where(func.lower(func.trim(Usuario.email)) == email, Usuario.ativo.is_(True)))
        if u:
            link = criar_link_acesso(db, u, finalidade, horas=2 if finalidade == "entrar" else 24)
            if finalidade == "entrar":
                assunto, texto = "Seu link para entrar no Grupo Nexo", (
                    f"Olá, {u.primeiro_nome}!\n\nUse este link para entrar (vale por 2 horas e só funciona uma vez):\n{link}\n\n"
                    "Se não foi você que pediu, ignore este e-mail.\n\nGrupo Nexo · escutanexo.com")
            else:
                assunto, texto = "Crie uma nova senha no Grupo Nexo", (
                    f"Olá, {u.primeiro_nome}!\n\nPara criar uma nova senha, abra este link (vale por 24 horas):\n{link}\n\n"
                    "Se não foi você que pediu, ignore este e-mail.\n\nGrupo Nexo · escutanexo.com")
            enviar_email(u.email, assunto, texto)
    # A mesma resposta para quem tem e quem não tem conta (não revela e-mails cadastrados)
    return pagina(request, "conta/esqueci.html", {"enviado": True})


@router.get("/acesso/{token}")
def acesso_form(token: str, request: Request, db: Session = Depends(get_db)):
    t = _token_valido(db, token)
    if not t:
        return pagina(request, "conta/acesso.html", {"invalido": True}, status_code=400)
    u = db.get(Usuario, t.usuario_id)
    if t.finalidade == "entrar":
        t.usado_em = datetime.now(timezone.utc)
        u.ultimo_acesso_em = t.usado_em
        db.commit()
        resposta = RedirectResponse(_destino_seguro(None, u), status_code=303)
        iniciar_sessao(resposta, u)
        return resposta
    return pagina(request, "conta/acesso.html", {"token": token, "nome": u.primeiro_nome, "sem_email": not u.email})


@router.post("/acesso/{token}")
async def acesso_enviar(token: str, request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    t = _token_valido(db, token)
    if not t or not csrf_confere(request, form.get("csrf")):
        return pagina(request, "conta/acesso.html", {"invalido": True}, status_code=400)
    u = db.get(Usuario, t.usuario_id)
    erro = senha_fraca(form.get("senha") or "")
    if not erro and form.get("senha") != form.get("confirmar"):
        erro = "As duas senhas não são iguais."
    email = (form.get("email") or "").strip().lower()
    if not erro and not u.email:
        if not EMAIL_RE.fullmatch(email):
            erro = "Informe um e-mail válido para entrar no site."
        elif db.scalar(select(Usuario).where(Usuario.email == email)):
            erro = "Este e-mail já está em uso em outra conta."
    if not erro and not u.aceitou_termos_em and not form.get("termos"):
        erro = "Para continuar, é preciso concordar com os termos e a política de privacidade."
    if erro:
        return pagina(request, "conta/acesso.html",
                      {"token": token, "nome": u.primeiro_nome, "sem_email": not u.email, "erro": erro}, status_code=400)
    if not u.email:
        u.email = email
    u.senha_hash = hash_senha(form["senha"])
    u.aceitou_termos_em = u.aceitou_termos_em or datetime.now(timezone.utc)
    t.usado_em = datetime.now(timezone.utc)
    db.commit()
    resposta = RedirectResponse(_destino_seguro(None, u) + "?senha=ok", status_code=303)
    iniciar_sessao(resposta, u)
    return resposta


def _token_valido(db: Session, token: str) -> TokenAcesso | None:
    t = db.scalar(select(TokenAcesso).where(TokenAcesso.token_hash == hash_token(token)))
    if not t or t.usado_em:
        return None
    expira = t.expira_em if t.expira_em.tzinfo else t.expira_em.replace(tzinfo=timezone.utc)
    return t if expira > datetime.now(timezone.utc) else None


# --- Minha conta -------------------------------------------------------------

@router.get("/conta")
def conta(request: Request, usuario: Usuario = Depends(exigir_login)):
    return pagina(request, "conta/minha_conta.html")


@router.post("/conta")
async def conta_salvar(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(exigir_login)):
    form = await request.form()
    if not csrf_confere(request, form.get("csrf")):
        return pagina(request, "conta/minha_conta.html", {"erro": "O formulário expirou."}, status_code=400)
    acao = form.get("acao")
    if acao == "senha":
        if not verificar_senha(form.get("atual") or "", usuario.senha_hash):
            return pagina(request, "conta/minha_conta.html", {"erro": "A senha atual não confere."}, status_code=400)
        erro = senha_fraca(form.get("nova") or "") or (
            "As duas senhas não são iguais." if form.get("nova") != form.get("confirmar") else None)
        if erro:
            return pagina(request, "conta/minha_conta.html", {"erro": erro}, status_code=400)
        usuario.senha_hash = hash_senha(form["nova"])
        db.commit()
        resposta = RedirectResponse("/conta?ok=senha", status_code=303)
        iniciar_sessao(resposta, usuario)
        return resposta
    whatsapp = form.get("whatsapp") or ""
    cpf = form.get("cpf") or ""
    if cpf and not cpf_valido(cpf):
        return pagina(request, "conta/minha_conta.html", {"erro": "O CPF não parece válido."}, status_code=400)
    if len(re.sub(r"\D", "", whatsapp)) < 10:
        return pagina(request, "conta/minha_conta.html", {"erro": "Informe o WhatsApp com DDD."}, status_code=400)
    usuario.nome = (form.get("nome") or usuario.nome).strip()[:160]
    usuario.whatsapp = normalizar_whatsapp(whatsapp)
    usuario.cpf = re.sub(r"\D", "", cpf)
    usuario.aceita_novidades = bool(form.get("novidades"))
    usuario.aceita_whatsapp = bool(form.get("lembretes"))
    db.commit()
    return RedirectResponse("/conta?ok=dados", status_code=303)
