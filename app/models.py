"""Tabelas do banco de dados.

Regras importantes já embutidas aqui:
- Cada paciente pertence a um(a) profissional responsável. Guilherme vê só os
  pacientes dele; Gisele vê só os dela.
- Prontuário clínico NÃO fica no site (decisão de 30/11/2026).
- O que o paciente escreve nos programas é privado; só aparece para o(a)
  profissional quando o paciente marca "compartilhar".
"""
from __future__ import annotations

from datetime import date, datetime, time, timezone

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def agora() -> datetime:
    return datetime.now(timezone.utc)


class Profissional(Base):
    __tablename__ = "profissionais"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    nome: Mapped[str] = mapped_column(String(120))
    nome_curto: Mapped[str] = mapped_column(String(60))
    titulo: Mapped[str] = mapped_column(String(160))
    registro: Mapped[str] = mapped_column(String(60), default="")  # ex.: CRP 04/40972
    whatsapp: Mapped[str] = mapped_column(String(20), default="")
    email: Mapped[str] = mapped_column(String(255), default="")
    publico: Mapped[str] = mapped_column(String(160), default="")  # "adultos e casais"
    cor: Mapped[str] = mapped_column(String(9), default="#0a3d4a")
    google_agenda_id: Mapped[str] = mapped_column(String(255), default="")
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)

    disponibilidades: Mapped[list["Disponibilidade"]] = relationship(
        back_populates="profissional", cascade="all, delete-orphan"
    )


class Disponibilidade(Base):
    """Janela semanal de atendimento. dia_semana: 0=segunda ... 6=domingo."""

    __tablename__ = "disponibilidades"

    id: Mapped[int] = mapped_column(primary_key=True)
    profissional_id: Mapped[int] = mapped_column(ForeignKey("profissionais.id"))
    dia_semana: Mapped[int] = mapped_column(Integer)
    inicio: Mapped[time] = mapped_column(Time)
    fim: Mapped[time] = mapped_column(Time)  # horário em que a última sessão precisa terminar

    profissional: Mapped[Profissional] = relationship(back_populates="disponibilidades")


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(160))
    email: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    senha_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    papel: Mapped[str] = mapped_column(String(20), default="paciente")  # paciente | admin
    # admin: qual profissional ele(a) é. paciente: quem é o(a) profissional responsável.
    profissional_id: Mapped[int | None] = mapped_column(ForeignKey("profissionais.id"), nullable=True)
    whatsapp: Mapped[str] = mapped_column(String(20), default="")
    cpf: Mapped[str] = mapped_column(String(14), default="")
    nascimento: Mapped[date | None] = mapped_column(Date, nullable=True)
    situacao: Mapped[str] = mapped_column(String(20), default="ativo")  # ativo | contato_antigo | inativo
    origem: Mapped[str] = mapped_column(String(20), default="cadastro")  # cadastro | theravus | doctoralia | admin
    origem_id: Mapped[str] = mapped_column(String(80), default="", index=True)
    aceitou_termos_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    aceita_novidades: Mapped[bool] = mapped_column(Boolean, default=False)
    como_conheceu: Mapped[str] = mapped_column(String(40), default="")
    aceita_whatsapp: Mapped[bool] = mapped_column(Boolean, default=True)
    convite_agenda: Mapped[bool] = mapped_column(Boolean, default=True)  # recebe convite do Google Agenda com o Meet
    avaliacao_pedida_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    avaliacao_emails: Mapped[int] = mapped_column(Integer, default=0)
    avaliacao_parar: Mapped[bool] = mapped_column(Boolean, default=False)
    observacao_admin: Mapped[str] = mapped_column(Text, default="")  # só administrativa, nunca clínica
    # Responsável financeiro (quando quem paga não é o próprio paciente, ex.: pai ou mãe). Usado na nota fiscal.
    resp_nome: Mapped[str] = mapped_column(String(160), default="")
    resp_parentesco: Mapped[str] = mapped_column(String(40), default="")
    resp_cpf: Mapped[str] = mapped_column(String(14), default="")
    resp_email: Mapped[str] = mapped_column(String(255), default="")
    resp_whatsapp: Mapped[str] = mapped_column(String(20), default="")
    # Cadastro feito pelo site que talvez seja a mesma pessoa de um registro importado (conferir no admin)
    possivel_duplicado_de: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Casal: cada pessoa tem a própria conta; as sessões ficam no nome de uma e valem para as duas.
    casal_com_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
    ultimo_acesso_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    profissional: Mapped[Profissional | None] = relationship()
    casal_com: Mapped["Usuario | None"] = relationship(remote_side="Usuario.id", foreign_keys=[casal_com_id])

    @property
    def eh_admin(self) -> bool:
        return self.papel == "admin"

    @property
    def primeiro_nome(self) -> str:
        return (self.nome or "").split(" ")[0]


class TokenAcesso(Base):
    """Links de uso único: recuperar senha, primeiro acesso e entrar por e-mail."""

    __tablename__ = "tokens_acesso"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    finalidade: Mapped[str] = mapped_column(String(20))  # senha | entrar
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    usado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class HorarioFixo(Base):
    """Horário fixo semanal ou quinzenal de um paciente."""

    __tablename__ = "horarios_fixos"

    id: Mapped[int] = mapped_column(primary_key=True)
    paciente_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    profissional_id: Mapped[int] = mapped_column(ForeignKey("profissionais.id"))
    dia_semana: Mapped[int] = mapped_column(Integer)
    hora: Mapped[time] = mapped_column(Time)
    frequencia_dias: Mapped[int] = mapped_column(Integer, default=7)  # 7 semanal, 14 quinzenal
    data_inicio: Mapped[date] = mapped_column(Date)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    paciente: Mapped[Usuario] = relationship()
    profissional: Mapped[Profissional] = relationship()


class Bloqueio(Base):
    """Dias ou horários sem atendimento de um/uma profissional.

    Sem `hora_inicio`: o dia inteiro (férias, feriados, folgas), de `inicio` a `fim`.
    Com `hora_inicio`/`hora_fim`: só esse trecho de horário, em cada dia de `inicio` a `fim`;
    com `semanal`, só no dia da semana de `inicio` (ex.: supervisão toda terça, 12h às 13h)."""

    __tablename__ = "bloqueios"

    id: Mapped[int] = mapped_column(primary_key=True)
    profissional_id: Mapped[int] = mapped_column(ForeignKey("profissionais.id"), index=True)
    inicio: Mapped[date] = mapped_column(Date)
    fim: Mapped[date] = mapped_column(Date)
    motivo: Mapped[str] = mapped_column(String(120), default="")
    hora_inicio: Mapped[time | None] = mapped_column(Time, nullable=True)
    hora_fim: Mapped[time | None] = mapped_column(Time, nullable=True)
    semanal: Mapped[bool] = mapped_column(Boolean, default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    @property
    def so_horario(self) -> bool:
        return self.hora_inicio is not None


class Sessao(Base):
    __tablename__ = "sessoes"
    __table_args__ = (UniqueConstraint("profissional_id", "inicio", "paciente_id", name="uq_sessao"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    paciente_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    profissional_id: Mapped[int] = mapped_column(ForeignKey("profissionais.id"), index=True)
    horario_fixo_id: Mapped[int | None] = mapped_column(ForeignKey("horarios_fixos.id"), nullable=True)
    inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    fim: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="agendada")  # agendada | realizada | falta | desmarcada
    link_meet: Mapped[str] = mapped_column(String(255), default="")
    lembrete_prof_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    google_evento_id: Mapped[str] = mapped_column(String(255), default="")
    google_cancelar: Mapped[str] = mapped_column(String(255), default="")  # evento antigo a apagar na agenda
    lembrete_24h_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lembrete_30min_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    origem: Mapped[str] = mapped_column(String(20), default="site")
    bloqueio_id: Mapped[int | None] = mapped_column(ForeignKey("bloqueios.id", ondelete="SET NULL"), nullable=True)
    # Remarcação: a data/hora original (o horário fixo não recria a sessão nesse dia) e o pedido à ponte do Google
    # para mudar o horário do mesmo evento (mesmo convite, mesmo link do Meet).
    remarcada_de: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    google_mover: Mapped[bool] = mapped_column(Boolean, default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    paciente: Mapped[Usuario] = relationship()
    profissional: Mapped[Profissional] = relationship()


class Pagamento(Base):
    """Controle financeiro simples. O site não cobra nada: só registra."""

    __tablename__ = "pagamentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    paciente_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    profissional_id: Mapped[int] = mapped_column(ForeignKey("profissionais.id"), index=True)
    data: Mapped[date] = mapped_column(Date)
    valor: Mapped[float] = mapped_column(Numeric(10, 2))
    forma: Mapped[str] = mapped_column(String(30), default="pix")
    referencia: Mapped[str] = mapped_column(String(160), default="")
    nota_fiscal_emitida: Mapped[bool] = mapped_column(Boolean, default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    paciente: Mapped[Usuario] = relationship()


class Newsletter(Base):
    __tablename__ = "newsletter"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True)
    nome: Mapped[str] = mapped_column(String(160), default="")
    origem: Mapped[str] = mapped_column(String(60), default="site")
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
    descadastrado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ---------------------------------------------------------------------------
# Programas (abas laterais)
# ---------------------------------------------------------------------------


class EntradaDiario(Base):
    """Diário MeEscuto."""

    __tablename__ = "diario"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    emocao: Mapped[str] = mapped_column(String(40), default="")
    intensidade: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Até 12/2026 a intensidade ia de 1 a 5 (escala 5); os registros novos vão de 0 a 10 (escala 10).
    escala: Mapped[int] = mapped_column(Integer, default=5)
    conteudo: Mapped[str] = mapped_column(Text)
    reflexao_ia: Mapped[str] = mapped_column(Text, default="")
    compartilhar: Mapped[bool] = mapped_column(Boolean, default=False)
    alerta_risco: Mapped[bool] = mapped_column(Boolean, default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora, index=True)


class CheckIn(Base):
    """Check-in rápido de emoções."""

    __tablename__ = "checkins"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    emocao: Mapped[str] = mapped_column(String(40))
    intensidade: Mapped[int] = mapped_column(Integer)
    energia: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sono: Mapped[int | None] = mapped_column(Integer, nullable=True)
    nota: Mapped[str] = mapped_column(String(280), default="")
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora, index=True)


class Habito(Base):
    __tablename__ = "habitos"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    nome: Mapped[str] = mapped_column(String(80))
    motivo: Mapped[str] = mapped_column(String(200), default="")
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    registros: Mapped[list["HabitoRegistro"]] = relationship(cascade="all, delete-orphan")


class HabitoRegistro(Base):
    __tablename__ = "habitos_registros"
    __table_args__ = (UniqueConstraint("habito_id", "dia", name="uq_habito_dia"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    habito_id: Mapped[int] = mapped_column(ForeignKey("habitos.id"), index=True)
    dia: Mapped[date] = mapped_column(Date)


class DesafioProgresso(Base):
    __tablename__ = "desafios_progresso"
    __table_args__ = (UniqueConstraint("usuario_id", "desafio", "dia", name="uq_desafio_dia"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    desafio: Mapped[str] = mapped_column(String(40))
    dia: Mapped[int] = mapped_column(Integer)
    anotacao: Mapped[str] = mapped_column(Text, default="")
    concluido_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


class RespostaPrograma(Base):
    """Respostas livres dos exercícios (habilidades, casais, orientação, mentoria)."""

    __tablename__ = "respostas_programas"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    programa: Mapped[str] = mapped_column(String(40), index=True)
    item: Mapped[str] = mapped_column(String(60))
    dados: Mapped[str] = mapped_column(Text)  # JSON
    compartilhar: Mapped[bool] = mapped_column(Boolean, default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora, index=True)


class Artigo(Base):
    """Biblioteca: textos publicados por Guilherme e Gisele."""

    __tablename__ = "artigos"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True)
    titulo: Mapped[str] = mapped_column(String(200))
    resumo: Mapped[str] = mapped_column(String(300), default="")
    corpo: Mapped[str] = mapped_column(Text)
    video_youtube: Mapped[str] = mapped_column(String(20), default="")  # código do vídeo (11 letras)
    arquivo: Mapped[str] = mapped_column(String(200), default="")  # e-book para baixar (/static/ebooks/...)
    capa: Mapped[str] = mapped_column(String(200), default="")  # imagem de capa (/static/img/...)
    tema: Mapped[str] = mapped_column(String(40), default="relacionamentos")
    autor_id: Mapped[int | None] = mapped_column(ForeignKey("profissionais.id"), nullable=True)
    publico: Mapped[bool] = mapped_column(Boolean, default=True)  # True: aberto a todos; False: só logados
    publicado: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)

    autor: Mapped[Profissional | None] = relationship()


class EmailFila(Base):
    """E-mails esperando a ponte do Google enviar (quando não há senha de e-mail no servidor)."""

    __tablename__ = "emails_fila"

    id: Mapped[int] = mapped_column(primary_key=True)
    para: Mapped[str] = mapped_column(String(255))
    assunto: Mapped[str] = mapped_column(String(200))
    texto: Mapped[str] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
    enviado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Visita(Base):
    """Contagem anônima de visitas e cliques, por dia (sem cookie, sem IP, sem identificar ninguém)."""

    __tablename__ = "visitas"
    __table_args__ = (UniqueConstraint("dia", "tipo", "caminho", "origem", "utm_source", "utm_medium", "utm_campaign",
                                       "evento", "dispositivo", name="uq_visita"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    dia: Mapped[date] = mapped_column(Date, index=True)
    tipo: Mapped[str] = mapped_column(String(10))  # visita | evento
    caminho: Mapped[str] = mapped_column(String(200), default="")
    origem: Mapped[str] = mapped_column(String(60), default="")
    utm_source: Mapped[str] = mapped_column(String(60), default="")
    utm_medium: Mapped[str] = mapped_column(String(60), default="")
    utm_campaign: Mapped[str] = mapped_column(String(80), default="")
    evento: Mapped[str] = mapped_column(String(40), default="")
    dispositivo: Mapped[str] = mapped_column(String(12), default="")
    contagem: Mapped[int] = mapped_column(Integer, default=0)


class Ajuste(Base):
    """Ajustes que Guilherme e Gisele preenchem pela administração (chaves e links)."""

    __tablename__ = "ajustes"

    chave: Mapped[str] = mapped_column(String(80), primary_key=True)
    valor: Mapped[str] = mapped_column(Text, default="")
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora, onupdate=agora)


class UsoIA(Base):
    """Quanto a devolutiva do diário gastou em cada mês (para respeitar o teto)."""

    __tablename__ = "uso_ia"

    mes: Mapped[str] = mapped_column(String(7), primary_key=True)  # 2026-12
    chamadas: Mapped[int] = mapped_column(Integer, default=0)
    tokens_entrada: Mapped[int] = mapped_column(Integer, default=0)
    tokens_saida: Mapped[int] = mapped_column(Integer, default=0)


class Rascunho(Base):
    """O que um visitante preencheu antes de criar a conta. Apagado ao ser guardado ou depois de 2 horas."""

    __tablename__ = "rascunhos"

    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    caminho: Mapped[str] = mapped_column(String(200))
    dados: Mapped[str] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


class RegistroAcesso(Base):
    """Quem viu ou mudou dados de pacientes (exigência de boa prática LGPD)."""

    __tablename__ = "registro_acessos"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    acao: Mapped[str] = mapped_column(String(60))
    alvo: Mapped[str] = mapped_column(String(120), default="")
    ip: Mapped[str] = mapped_column(String(64), default="")
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora, index=True)


class MensagemEnviada(Base):
    """Histórico de lembretes e mensagens automáticas (WhatsApp/e-mail)."""

    __tablename__ = "mensagens_enviadas"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    canal: Mapped[str] = mapped_column(String(20))
    tipo: Mapped[str] = mapped_column(String(40))
    destino: Mapped[str] = mapped_column(String(255))
    sucesso: Mapped[bool] = mapped_column(Boolean, default=False)
    detalhe: Mapped[str] = mapped_column(String(500), default="")
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
