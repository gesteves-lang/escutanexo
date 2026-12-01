"""Importação de pacientes do Theravus e do Doctoralia.

Os arquivos são enviados pela área de administração do próprio site, direto
para o servidor: nunca passam pelo GitHub nem ficam guardados depois.

O que entra:
- Theravus: nome, e-mail, telefone, CPF, nascimento e os horários fixos futuros.
- Doctoralia: nome e contato, como "contato antigo" (sem agenda e sem login).
O que NÃO entra: prontuário, anotações de sessão, comentários (decisão de 30/11/2026).
"""
from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agenda import DURACAO, agora_utc, gerar_sessoes, local, utc
from app.models import HorarioFixo, Profissional, Sessao, Usuario

NOMES_IGNORADOS_PADRAO = {"gisele miranda esteves"}  # cadastro de teste no Theravus


@dataclass
class Relatorio:
    pacientes_novos: int = 0
    pacientes_atualizados: int = 0
    contatos_antigos: int = 0
    horarios_fixos: int = 0
    sessoes: int = 0
    ignorados: int = 0
    avisos: list[str] = field(default_factory=list)


def _limpar_telefone(t: str | None) -> str:
    d = re.sub(r"\D", "", t or "")
    return d if len(d) >= 10 else ""


def _limpar_cpf(c: str | None) -> str:
    d = re.sub(r"\D", "", c or "")
    return d if len(d) == 11 else ""


def _data(valor: str | None) -> date | None:
    if not valor:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(valor[:10], fmt).date()
        except ValueError:
            continue
    return None


def _email_livre(db: Session, email: str | None, usuario_id: int | None = None) -> str | None:
    if not email or "@" not in email:
        return None
    email = email.strip().lower()
    dono = db.scalar(select(Usuario).where(Usuario.email == email))
    if dono and dono.id != usuario_id:
        return None
    return email


def _achar_existente(db: Session, origem: str, origem_id: str, nome: str, telefone: str) -> Usuario | None:
    if origem_id:
        u = db.scalar(select(Usuario).where(Usuario.origem == origem, Usuario.origem_id == origem_id))
        if u:
            return u
    if telefone:
        for u in db.scalars(select(Usuario).where(Usuario.whatsapp == telefone, Usuario.papel == "paciente")):
            if u.nome.strip().lower() == nome.strip().lower():
                return u
    return None


def ler_theravus(conteudo: bytes) -> dict:
    """Aceita o .zip completo do Theravus ou só o dados-da-conta.json."""
    if conteudo[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
            nome = next((n for n in z.namelist() if n.endswith("dados-da-conta.json")), None)
            if not nome:
                raise ValueError("Não encontrei conta/dados-da-conta.json dentro do arquivo do Theravus.")
            return json.loads(z.read(nome).decode("utf-8-sig"))
    return json.loads(conteudo.decode("utf-8-sig"))


def importar_theravus(db: Session, dados: dict, profissional: Profissional,
                      nomes_ignorados: set[str] | None = None) -> Relatorio:
    rel = Relatorio()
    ignorar = {n.lower() for n in (nomes_ignorados or NOMES_IGNORADOS_PADRAO)}
    agora = agora_utc()

    consultas_por_paciente: dict[str, list[datetime]] = defaultdict(list)
    for c in dados.get("appointments", []):
        status = str(c.get("status", "")).upper()
        if "CANCEL" in status or not c.get("startTime"):
            continue
        inicio = utc(datetime.fromisoformat(c["startTime"].replace("Z", "+00:00")))
        if inicio > agora:
            consultas_por_paciente[c.get("patientId", "")].append(inicio)

    for p in dados.get("patients", []):
        nome = " ".join(x for x in [p.get("name"), p.get("lastName")] if x).strip()
        if not nome:
            continue
        if nome.lower() in ignorar:
            rel.ignorados += 1
            continue
        pid = str(p.get("id", ""))
        telefone = _limpar_telefone(p.get("phone"))
        futuras = sorted(consultas_por_paciente.get(pid, []))
        u = _achar_existente(db, "theravus", pid, nome, telefone)
        novo = u is None
        if novo:
            u = Usuario(nome=nome, papel="paciente", origem="theravus", origem_id=pid)
            db.add(u)
        u.whatsapp = telefone or u.whatsapp
        u.cpf = _limpar_cpf(p.get("cpf")) or u.cpf
        u.nascimento = _data(p.get("dateOfBirth")) or u.nascimento
        if not u.email:
            u.email = _email_livre(db, p.get("email"))
        u.situacao = "ativo" if futuras else (u.situacao if not novo else "contato_antigo")
        u.profissional_id = u.profissional_id or profissional.id
        db.flush()
        if novo:
            rel.pacientes_novos += 1
        else:
            rel.pacientes_atualizados += 1
        if not futuras:
            rel.contatos_antigos += int(u.situacao == "contato_antigo")
            continue
        rel.horarios_fixos += _criar_fixo_a_partir_de(db, u, profissional, futuras, rel)
    db.commit()
    return rel


def _criar_fixo_a_partir_de(db: Session, u: Usuario, prof: Profissional, futuras: list[datetime], rel: Relatorio) -> int:
    """Descobre o padrão (dia, hora, semanal/quinzenal) e cria o horário fixo."""
    locais = [local(x) for x in futuras]
    padrao, _ = Counter((x.weekday(), x.time()) for x in locais).most_common(1)[0]
    do_padrao = [x for x in locais if (x.weekday(), x.time()) == padrao]
    intervalos = Counter((b.date() - a.date()).days for a, b in zip(do_padrao, do_padrao[1:]))
    frequencia = 7 if intervalos.get(7, 0) >= intervalos.get(14, 0) else 14
    if not intervalos:
        frequencia = 7

    hf = db.scalar(select(HorarioFixo).where(HorarioFixo.paciente_id == u.id, HorarioFixo.ativo.is_(True)))
    criado = 0
    if hf is None:
        hf = HorarioFixo(paciente_id=u.id, profissional_id=prof.id, dia_semana=padrao[0], hora=padrao[1],
                         frequencia_dias=frequencia, data_inicio=do_padrao[0].date())
        db.add(hf)
        db.flush()
        criado = 1

    existentes = {utc(s.inicio) for s in db.scalars(select(Sessao).where(Sessao.paciente_id == u.id))}
    for x in locais:
        inicio = utc(x)
        if inicio in existentes:
            continue
        no_padrao = (x.weekday(), x.time()) == padrao and (x.date() - hf.data_inicio).days % hf.frequencia_dias == 0
        db.add(Sessao(paciente_id=u.id, profissional_id=prof.id, inicio=inicio, fim=inicio + DURACAO,
                      horario_fixo_id=hf.id if no_padrao else None, origem="theravus"))
        rel.sessoes += 1
    db.flush()
    rel.sessoes += len(gerar_sessoes(db, hf, origem="theravus"))
    return criado


def importar_doctoralia_csv(db: Session, conteudo: bytes, profissional: Profissional) -> Relatorio:
    """Aceita o CONSULTAS.csv (com cabeçalho) ou o PACIENTES.csv (sem cabeçalho:
    nome, sobrenome, e-mail, -, telefone, telefone 2). Entra como contato antigo."""
    rel = Relatorio()
    texto = conteudo.decode("utf-8-sig", errors="replace")
    linhas = list(csv.reader(io.StringIO(texto)))
    if not linhas:
        return rel
    cabecalho = [c.strip().lower() for c in linhas[0]]
    pessoas: dict[str, dict] = {}
    if "patientid" in cabecalho:
        idx = {c: i for i, c in enumerate(cabecalho)}
        for l in linhas[1:]:
            if len(l) < len(cabecalho):
                continue
            pid = l[idx["patientid"]].strip()
            nome = f"{l[idx['first name']]} {l[idx['last name']]}".strip()
            if pid and nome:
                pessoas.setdefault(pid, {"nome": nome, "email": "", "telefone": ""})
    else:
        for n, l in enumerate(linhas):
            l = (l + [""] * 6)[:6]
            nome = f"{l[0]} {l[1]}".strip()
            if not nome:
                continue
            telefone = _limpar_telefone(l[4]) or _limpar_telefone(l[5])
            chave = f"lista-{nome.lower()}-{telefone}"
            pessoas[chave] = {"nome": nome, "email": l[2].strip(), "telefone": telefone}

    for pid, info in pessoas.items():
        if info["nome"].lower() in NOMES_IGNORADOS_PADRAO:
            rel.ignorados += 1
            continue
        u = _achar_existente(db, "doctoralia", pid, info["nome"], info["telefone"])
        if u is None:
            # se já veio do Theravus com o mesmo nome, não duplica
            u = db.scalar(select(Usuario).where(Usuario.nome == info["nome"], Usuario.papel == "paciente"))
        if u is None:
            u = Usuario(nome=info["nome"], papel="paciente", origem="doctoralia", origem_id=pid,
                        situacao="contato_antigo", profissional_id=profissional.id)
            db.add(u)
            rel.pacientes_novos += 1
            rel.contatos_antigos += 1
        else:
            rel.pacientes_atualizados += 1
        u.whatsapp = u.whatsapp or info["telefone"]
        if not u.email:
            u.email = _email_livre(db, info["email"], u.id)
        db.flush()
    db.commit()
    return rel
