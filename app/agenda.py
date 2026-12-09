"""Regras da agenda.

- Sessão de 50 minutos + 10 de intervalo: os horários andam de hora em hora.
- O paciente escolhe um horário livre e ele vira FIXO (semanal ou quinzenal).
- Não existe desmarcar pelo site; só Guilherme e Gisele mudam a agenda.
- Horários fixos geram as sessões das próximas semanas automaticamente.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import (
    ANTECEDENCIA_MINIMA_HORAS,
    DURACAO_SESSAO_MIN,
    FUSO,
    INTERVALO_MIN,
    SEMANAS_GERADAS,
)
from app.models import Bloqueio, Disponibilidade, HorarioFixo, Profissional, Sessao, Usuario

PASSO = timedelta(minutes=DURACAO_SESSAO_MIN + INTERVALO_MIN)
DURACAO = timedelta(minutes=DURACAO_SESSAO_MIN)
STATUS_OCUPA = ("agendada", "realizada", "falta")
DIAS_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


class AgendaErro(Exception):
    pass


def utc(dt: datetime) -> datetime:
    """Garante data e hora com fuso UTC (o SQLite devolve sem fuso)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def local(dt: datetime) -> datetime:
    return utc(dt).astimezone(FUSO)


def agora_utc() -> datetime:
    return datetime.now(timezone.utc)


def combinar_local(dia: date, hora: time) -> datetime:
    return datetime.combine(dia, hora, tzinfo=FUSO)


def ocorre_em(hf: HorarioFixo, dia: date) -> bool:
    if not hf.ativo or dia < hf.data_inicio or dia.weekday() != hf.dia_semana:
        return False
    return (dia - hf.data_inicio).days % hf.frequencia_dias == 0


def _ocupados(db: Session, profissional_id: int, de: datetime, ate: datetime) -> set[datetime]:
    ocupados: set[datetime] = set()
    sessoes = db.scalars(
        select(Sessao).where(
            Sessao.profissional_id == profissional_id,
            Sessao.inicio >= de - PASSO,
            Sessao.inicio < ate + PASSO,
            Sessao.status.in_(STATUS_OCUPA),
        )
    )
    for s in sessoes:
        ocupados.add(utc(s.inicio))
    # Horário fixo que foi remarcado naquele dia deixa o horário antigo livre.
    movidos = {utc(m) for m in db.scalars(select(Sessao.remarcada_de).where(
        Sessao.profissional_id == profissional_id, Sessao.remarcada_de.is_not(None),
        Sessao.remarcada_de >= de - PASSO, Sessao.remarcada_de < ate + PASSO))}
    fixos = db.scalars(
        select(HorarioFixo).where(HorarioFixo.profissional_id == profissional_id, HorarioFixo.ativo.is_(True))
    ).all()
    dia = local(de).date()
    while dia <= local(ate).date():
        for hf in fixos:
            if ocorre_em(hf, dia):
                h = utc(combinar_local(dia, hf.hora))
                if h not in movidos:
                    ocupados.add(h)
        dia += timedelta(days=1)
    return ocupados


def _conflita(inicio: datetime, ocupados: set[datetime], trechos: list[tuple[datetime, datetime]] | None = None) -> bool:
    for o in ocupados:
        if abs((inicio - o).total_seconds()) < PASSO.total_seconds():
            return True
    fim = inicio + DURACAO
    return any(inicio < t_fim and fim > t_ini for t_ini, t_fim in (trechos or []))


def trechos_bloqueados(db: Session, profissional_id: int, de: date, ate: date) -> list[tuple[datetime, datetime]]:
    """Horários bloqueados (não o dia todo) entre duas datas, como intervalos em UTC."""
    trechos: list[tuple[datetime, datetime]] = []
    for b in db.scalars(select(Bloqueio).where(Bloqueio.profissional_id == profissional_id,
                                               Bloqueio.hora_inicio.is_not(None),
                                               Bloqueio.fim >= de, Bloqueio.inicio <= ate)):
        d = max(b.inicio, de)
        while d <= min(b.fim, ate):
            if not b.semanal or d.weekday() == b.inicio.weekday():
                trechos.append((utc(combinar_local(d, b.hora_inicio)), utc(combinar_local(d, b.hora_fim))))
            d += timedelta(days=1)
    return trechos


def horarios_do_dia(prof: Profissional, dia: date) -> list[datetime]:
    """Todos os inícios possíveis no dia, pela disponibilidade semanal."""
    inicios: list[datetime] = []
    for disp in prof.disponibilidades:
        if disp.dia_semana != dia.weekday():
            continue
        cursor = combinar_local(dia, disp.inicio)
        limite = combinar_local(dia, disp.fim)
        while cursor + DURACAO <= limite:
            inicios.append(cursor)
            cursor += PASSO
    return sorted(inicios)


def horario_ocupado(db: Session, profissional_id: int, inicio_utc: datetime) -> bool:
    dia = local(inicio_utc).date()
    return _conflita(inicio_utc, _ocupados(db, profissional_id, inicio_utc, inicio_utc),
                     trechos_bloqueados(db, profissional_id, dia, dia))


def dias_bloqueados(db: Session, profissional_id: int, de: date, ate: date) -> set[date]:
    dias: set[date] = set()
    for b in db.scalars(select(Bloqueio).where(Bloqueio.profissional_id == profissional_id,
                                               Bloqueio.hora_inicio.is_(None),
                                               Bloqueio.fim >= de, Bloqueio.inicio <= ate)):
        d = max(b.inicio, de)
        while d <= min(b.fim, ate):
            dias.add(d)
            d += timedelta(days=1)
    return dias


@dataclass
class DiaLivre:
    dia: date
    horarios: list[datetime]


def horarios_livres(db: Session, prof: Profissional, dias: int = 21, a_partir: date | None = None) -> list[DiaLivre]:
    hoje = local(agora_utc()).date()
    inicio_dia = a_partir or hoje
    limite_antecedencia = agora_utc() + timedelta(hours=ANTECEDENCIA_MINIMA_HORAS)
    de = utc(combinar_local(inicio_dia, time(0, 0)))
    ate = utc(combinar_local(inicio_dia + timedelta(days=dias), time(23, 59)))
    ocupados = _ocupados(db, prof.id, de, ate)
    folgas = dias_bloqueados(db, prof.id, inicio_dia, inicio_dia + timedelta(days=dias))
    trechos = trechos_bloqueados(db, prof.id, inicio_dia, inicio_dia + timedelta(days=dias))
    resultado: list[DiaLivre] = []
    for n in range(dias):
        dia = inicio_dia + timedelta(days=n)
        if dia in folgas:
            continue
        livres = [
            h for h in horarios_do_dia(prof, dia)
            if utc(h) >= limite_antecedencia and not _conflita(utc(h), ocupados, trechos)
        ]
        if livres:
            resultado.append(DiaLivre(dia, livres))
    return resultado


def horario_esta_livre_para_fixo(db: Session, prof: Profissional, inicio_local: datetime, frequencia_dias: int,
                                  so_no_expediente: bool = True) -> bool:
    """Confere se o horário está livre em todas as próximas ocorrências.

    Pacientes só escolhem dentro do horário de trabalho; o/a profissional pode marcar fora dele.
    """
    if so_no_expediente and inicio_local.astimezone(FUSO) not in horarios_do_dia(prof, inicio_local.astimezone(FUSO).date()):
        return False
    de = utc(inicio_local)
    ate = de + timedelta(weeks=SEMANAS_GERADAS)
    ocupados = _ocupados(db, prof.id, de, ate)
    trechos = trechos_bloqueados(db, prof.id, local(de).date(), local(ate).date())
    cursor = de
    while cursor <= ate:
        if _conflita(cursor, ocupados, trechos):
            return False
        cursor = utc(combinar_local(local(cursor).date() + timedelta(days=frequencia_dias), local(de).time()))
    return True


def gerar_sessoes(db: Session, hf: HorarioFixo, semanas: int = SEMANAS_GERADAS, origem: str = "site") -> list[Sessao]:
    """Cria as sessões futuras de um horário fixo (sem duplicar)."""
    criadas: list[Sessao] = []
    if not hf.ativo:
        return criadas
    hoje = local(agora_utc()).date()
    dia = max(hf.data_inicio, hoje)
    fim = hoje + timedelta(weeks=semanas)
    existentes: set[datetime] = set()
    for s in db.scalars(select(Sessao).where(Sessao.horario_fixo_id == hf.id)):
        existentes.add(utc(s.inicio))
        if s.remarcada_de:  # remarcada: o dia original já foi tratado, não cria de novo
            existentes.add(utc(s.remarcada_de))
    folgas = dias_bloqueados(db, hf.profissional_id, dia, fim)
    while dia <= fim:
        if ocorre_em(hf, dia) and dia not in folgas:
            inicio = utc(combinar_local(dia, hf.hora))
            if inicio > agora_utc() and inicio not in existentes:
                s = Sessao(
                    paciente_id=hf.paciente_id,
                    profissional_id=hf.profissional_id,
                    horario_fixo_id=hf.id,
                    inicio=inicio,
                    fim=inicio + DURACAO,
                    origem=origem,
                )
                db.add(s)
                criadas.append(s)
        dia += timedelta(days=1)
    return criadas


def reservar_horario_fixo(
    db: Session, paciente: Usuario, prof: Profissional, inicio_local: datetime, frequencia_dias: int
) -> HorarioFixo:
    if frequencia_dias not in (7, 14):
        raise AgendaErro("Escolha semanal ou quinzenal.")
    if utc(inicio_local) < agora_utc() + timedelta(hours=ANTECEDENCIA_MINIMA_HORAS):
        raise AgendaErro(f"Escolha um horário com pelo menos {ANTECEDENCIA_MINIMA_HORAS} horas de antecedência.")
    ja_tem = db.scalar(
        select(HorarioFixo).where(
            HorarioFixo.paciente_id == paciente.id,
            HorarioFixo.profissional_id == prof.id,
            HorarioFixo.ativo.is_(True),
        )
    )
    if ja_tem:
        raise AgendaErro("Você já tem um horário fixo. Para mudar, fale com seu/sua profissional pelo WhatsApp.")
    if not horario_esta_livre_para_fixo(db, prof, inicio_local, frequencia_dias):
        raise AgendaErro("Esse horário acabou de ser ocupado. Escolha outro, por favor.")
    inicio_local = inicio_local.astimezone(FUSO)
    hf = HorarioFixo(
        paciente_id=paciente.id,
        profissional_id=prof.id,
        dia_semana=inicio_local.weekday(),
        hora=inicio_local.time().replace(tzinfo=None),
        frequencia_dias=frequencia_dias,
        data_inicio=inicio_local.date(),
    )
    db.add(hf)
    db.flush()
    if paciente.profissional_id is None:
        paciente.profissional_id = prof.id
    gerar_sessoes(db, hf)
    return hf


def eh_pessoa_nova(db: Session, paciente: Usuario, prof: Profissional) -> bool:
    """Quem nunca teve sessão nem horário fixo com esse profissional começa por uma primeira sessão avulsa."""
    teve_sessao = db.scalar(select(Sessao.id).where(Sessao.paciente_id == paciente.id,
                                                     Sessao.profissional_id == prof.id).limit(1))
    teve_fixo = db.scalar(select(HorarioFixo.id).where(HorarioFixo.paciente_id == paciente.id,
                                                        HorarioFixo.profissional_id == prof.id).limit(1))
    return not teve_sessao and not teve_fixo


def primeira_sessao_pendente(db: Session, paciente: Usuario, prof: Profissional) -> Sessao | None:
    return db.scalar(select(Sessao).where(
        Sessao.paciente_id == paciente.id, Sessao.profissional_id == prof.id, Sessao.origem == "primeira",
        Sessao.status == "agendada", Sessao.inicio > agora_utc() - timedelta(hours=1)).order_by(Sessao.inicio))


def reservar_primeira_sessao(db: Session, paciente: Usuario, prof: Profissional, inicio_local: datetime) -> Sessao:
    """Primeira sessão de uma pessoa nova: avulsa. O horário fixo é combinado depois dela."""
    if utc(inicio_local) < agora_utc() + timedelta(hours=ANTECEDENCIA_MINIMA_HORAS):
        raise AgendaErro(f"Escolha um horário com pelo menos {ANTECEDENCIA_MINIMA_HORAS} horas de antecedência.")
    if not eh_pessoa_nova(db, paciente, prof):
        raise AgendaErro("Você já tem uma sessão marcada. Para mudar, fale pelo WhatsApp.")
    inicio_local = inicio_local.astimezone(FUSO)
    if inicio_local not in horarios_do_dia(prof, inicio_local.date()) or dias_bloqueados(
            db, prof.id, inicio_local.date(), inicio_local.date()):
        raise AgendaErro("Escolha um horário da lista.")
    de = utc(inicio_local)
    if _conflita(de, _ocupados(db, prof.id, de, de)):
        raise AgendaErro("Esse horário acabou de ser ocupado. Escolha outro, por favor.")
    s = Sessao(paciente_id=paciente.id, profissional_id=prof.id, inicio=de,
               fim=de + timedelta(minutes=DURACAO_SESSAO_MIN), origem="primeira")
    db.add(s)
    if paciente.profissional_id is None:
        paciente.profissional_id = prof.id
    db.flush()
    return s


def encerrar_horario_fixo(db: Session, hf: HorarioFixo) -> int:
    """Admin encerra um horário fixo: desmarca as sessões futuras dele."""
    hf.ativo = False
    n = 0
    for s in db.scalars(
        select(Sessao).where(
            Sessao.horario_fixo_id == hf.id, Sessao.inicio > agora_utc(), Sessao.status == "agendada"
        )
    ):
        s.status = "desmarcada"
        n += 1
    return n


def estender_todos_os_fixos(db: Session) -> int:
    """Rodado todo dia: mantém sempre ~16 semanas de sessões à frente."""
    total = 0
    for hf in db.scalars(select(HorarioFixo).where(HorarioFixo.ativo.is_(True))):
        total += len(gerar_sessoes(db, hf))
    db.commit()
    return total


def descrever_fixo(hf: HorarioFixo) -> str:
    freq = "toda semana" if hf.frequencia_dias == 7 else "a cada 15 dias"
    return f"{DIAS_SEMANA[hf.dia_semana].capitalize()}, {hf.hora.strftime('%H:%M')}, {freq}"


def criar_disponibilidade_padrao(prof: Profissional) -> None:
    """Segunda a sexta 9h–19h; sábado 9h–17h (informado por Guilherme em 30/11/2026)."""
    prof.disponibilidades.clear()
    for d in range(5):
        prof.disponibilidades.append(Disponibilidade(dia_semana=d, inicio=time(9, 0), fim=time(19, 0)))
    prof.disponibilidades.append(Disponibilidade(dia_semana=5, inicio=time(9, 0), fim=time(17, 0)))


def criar_bloqueio(db: Session, prof: Profissional, inicio: date, fim: date, motivo: str = "") -> tuple[Bloqueio, list[Sessao]]:
    """Marca dias sem atendimento e desmarca as sessões que cairiam neles."""
    if fim < inicio:
        raise AgendaErro("A data final vem antes da inicial.")
    if (fim - inicio).days > 120:
        raise AgendaErro("Escolha um período de até 4 meses.")
    b = Bloqueio(profissional_id=prof.id, inicio=inicio, fim=fim, motivo=motivo[:120])
    db.add(b)
    db.flush()
    de = utc(combinar_local(inicio, time(0, 0)))
    ate = utc(combinar_local(fim + timedelta(days=1), time(0, 0)))
    afetadas = list(db.scalars(select(Sessao).where(
        Sessao.profissional_id == prof.id, Sessao.status == "agendada", Sessao.inicio >= max(de, agora_utc()),
        Sessao.inicio < ate).order_by(Sessao.inicio)))
    for s in afetadas:
        s.status = "desmarcada"
        s.bloqueio_id = b.id
    return b, afetadas


def criar_bloqueio_horario(db: Session, prof: Profissional, inicio: date, fim: date, hora_inicio: time, hora_fim: time,
                           semanal: bool = False, motivo: str = "") -> tuple[Bloqueio, list[Sessao]]:
    """Bloqueia só um trecho de horário. Não desmarca nada: devolve as sessões que já estão nesse trecho,
    para o/a profissional decidir o que fazer com elas."""
    if fim < inicio:
        raise AgendaErro("A data final vem antes da inicial.")
    if hora_fim <= hora_inicio:
        raise AgendaErro("O horário final precisa ser depois do inicial.")
    if (fim - inicio).days > (366 if semanal else 120):
        raise AgendaErro("Escolha um período de até 1 ano (toda semana) ou 4 meses (todos os dias).")
    b = Bloqueio(profissional_id=prof.id, inicio=inicio, fim=fim, motivo=motivo[:120],
                 hora_inicio=hora_inicio, hora_fim=hora_fim, semanal=semanal)
    db.add(b)
    db.flush()
    trechos = trechos_bloqueados(db, prof.id, inicio, fim)
    trechos = [t for t in trechos if local(t[0]).time() == hora_inicio]
    no_trecho = [s for s in db.scalars(select(Sessao).where(
        Sessao.profissional_id == prof.id, Sessao.status == "agendada", Sessao.inicio >= agora_utc(),
        Sessao.inicio < utc(combinar_local(fim + timedelta(days=1), time(0, 0)))).order_by(Sessao.inicio))
        if _conflita(utc(s.inicio), set(), trechos)]
    return b, no_trecho


def remover_bloqueio(db: Session, b: Bloqueio) -> list[Sessao]:
    """Tira a folga: as sessões que ela tinha desmarcado (e ainda não passaram) voltam a valer."""
    voltam = list(db.scalars(select(Sessao).where(Sessao.bloqueio_id == b.id, Sessao.inicio > agora_utc())))
    for s in voltam:
        s.status = "agendada"
        s.bloqueio_id = None
        s.lembrete_24h_em = s.lembrete_30min_em = None
    db.delete(b)
    db.flush()
    for hf in db.scalars(select(HorarioFixo).where(HorarioFixo.profissional_id == b.profissional_id,
                                                   HorarioFixo.ativo.is_(True))):
        gerar_sessoes(db, hf)
    return voltam


def remarcar_sessao(db: Session, s: Sessao, novo: datetime, forcar: bool = False) -> datetime:
    """Muda a data/hora de uma sessão sem criar outra.

    - A sessão continua ligada ao horário fixo e guarda a data original (o horário fixo não recria a sessão
      no dia antigo, e o horário antigo fica livre).
    - O evento do Google é o mesmo: só muda de horário (mesmo convite, mesmo link do Meet).
    Devolve o início antigo (para o aviso ao paciente)."""
    from app import ajustes, google_agenda

    novo = utc(novo)
    antes = utc(s.inicio)
    if novo == antes and s.status == "agendada":
        return antes
    if novo < agora_utc() - timedelta(hours=1):
        raise AgendaErro("Escolha uma data e hora que ainda não passaram.")
    mesma = db.scalar(select(Sessao).where(Sessao.paciente_id == s.paciente_id, Sessao.profissional_id == s.profissional_id,
                                           Sessao.inicio == novo, Sessao.id != s.id))
    if mesma:
        raise AgendaErro("Este paciente já tem uma sessão nesse horário" +
                         (" (cancelada). Escolha outro horário." if mesma.status == "desmarcada" else "."))
    if not forcar:
        dia = local(novo).date()
        outras = {o for o in _ocupados(db, s.profissional_id, novo, novo) if o != antes}
        if dia in dias_bloqueados(db, s.profissional_id, dia, dia) or _conflita(
                novo, outras, trechos_bloqueados(db, s.profissional_id, dia, dia)):
            raise AgendaErro("Esse horário está ocupado ou bloqueado.")
    original = utc(s.remarcada_de) if s.remarcada_de else antes
    s.remarcada_de = None if novo == original else original
    s.inicio, s.fim = novo, novo + DURACAO
    s.status = "agendada"
    s.bloqueio_id = None
    s.lembrete_24h_em = s.lembrete_30min_em = s.lembrete_prof_em = None
    if s.google_evento_id:
        if google_agenda.configurado():
            google_agenda.mover_evento(s)
        elif int(ajustes.ler("ponte_versao") or 0) >= 2:
            s.google_mover = True  # a ponte muda o horário do mesmo evento
        else:
            # ponte antiga: apaga o evento e cria outro, com o mesmo link que o paciente já recebeu
            google_agenda.cancelar_evento(s)
            s.google_evento_id = ""
    return antes


def possiveis_duplicadas(db: Session, profissional_id: int) -> list[tuple[Sessao, Sessao]]:
    """Sessões que ficaram em dobro por causa de remarcações feitas antes da correção de 09/12/2026.

    Antes, a sessão remarcada perdia o vínculo com o horário fixo, e a rotina do fixo criava outra no dia antigo.
    Essa sessão recriada se reconhece assim: é do horário fixo, foi criada depois da remarcação e cai numa data
    próxima (a rotina normal só acrescenta sessões lá no fim das 16 semanas)."""
    from app.models import RegistroAcesso

    remarcadas: dict[int, datetime] = {}  # sessão -> quando foi remarcada (a primeira vez)
    for alvo, quando in db.execute(select(RegistroAcesso.alvo, RegistroAcesso.criado_em).where(
            RegistroAcesso.acao == "sessao_remarcar").order_by(RegistroAcesso.criado_em)):
        if alvo.startswith("sessao:") and alvo[7:].isdigit():
            remarcadas.setdefault(int(alvo[7:]), utc(quando))
    if not remarcadas:
        return []
    futuras = list(db.scalars(select(Sessao).where(
        Sessao.profissional_id == profissional_id, Sessao.status == "agendada",
        Sessao.inicio > agora_utc()).order_by(Sessao.inicio)))
    fixos = {h.id: h for h in db.scalars(select(HorarioFixo).where(HorarioFixo.profissional_id == profissional_id))}
    # a remarcada pode já ter acontecido (ex.: foi adiantada) e a recriada ainda estar por vir
    candidatas = db.scalars(select(Sessao).where(
        Sessao.id.in_(list(remarcadas)), Sessao.profissional_id == profissional_id, Sessao.status != "desmarcada",
        Sessao.inicio > agora_utc() - timedelta(days=35)).order_by(Sessao.inicio))
    pares, usadas = [], set()
    for r in candidatas:
        if r.horario_fixo_id or r.remarcada_de:
            continue
        quando = remarcadas[r.id]
        for f in futuras:
            hf = fixos.get(f.horario_fixo_id)
            if (not hf or f.id in usadas or f.paciente_id != r.paciente_id or not f.criado_em
                    or utc(f.criado_em) <= quando or (hf.criado_em and utc(hf.criado_em) > quando)):
                continue
            perto_do_fim = utc(f.inicio) > utc(f.criado_em) + timedelta(weeks=SEMANAS_GERADAS - 1)
            if not perto_do_fim and abs((utc(f.inicio) - utc(r.inicio)).days) <= 35:
                pares.append((r, f))
                usadas.add(f.id)
                break
    return pares
