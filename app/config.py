"""Configurações lidas das variáveis de ambiente (arquivo .env no servidor).

Nada de senha ou chave fica no código: tudo vem do ambiente.
"""
import os
from zoneinfo import ZoneInfo


def _env(nome: str, padrao: str = "") -> str:
    return os.environ.get(nome, padrao).strip()


SITE_URL = _env("SITE_URL", "https://escutanexo.com").rstrip("/")
SECRET_KEY = _env("SECRET_KEY", "dev-apenas-local-troque-em-producao")
DATABASE_URL = _env("DATABASE_URL", "sqlite:///./escutanexo-dev.db")
AMBIENTE = _env("AMBIENTE", "desenvolvimento")  # "producao" no servidor
PRODUCAO = AMBIENTE == "producao"

FUSO = ZoneInfo("America/Sao_Paulo")

# Contas iniciais de administração (criadas na primeira vez que o site sobe)
ADMIN_GUILHERME_EMAIL = _env("ADMIN_GUILHERME_EMAIL", "gesteves@escutanexo.com")
ADMIN_GISELE_EMAIL = _env("ADMIN_GISELE_EMAIL", "contatogiselemiranda@gmail.com")  # login da Gisele (desde 29/12/2026)

# Inteligência artificial (reflexões do diário). Sem chave, o botão some.
ANTHROPIC_API_KEY = _env("ANTHROPIC_API_KEY")
ANTHROPIC_MODELO = _env("ANTHROPIC_MODELO", "claude-haiku-4-5")
# Teto de gasto da devolutiva do diário, por mês. Ao chegar perto, a devolutiva pausa até o mês seguinte.
TETO_IA_REAIS_MES = float(_env("TETO_IA_REAIS_MES", "2.00"))
DOLAR_REAIS = float(_env("DOLAR_REAIS", "6.50"))  # cotação conservadora, para não estourar o teto
PRECO_USD_MTOK_ENTRADA = float(_env("PRECO_USD_MTOK_ENTRADA", "1.00"))
PRECO_USD_MTOK_SAIDA = float(_env("PRECO_USD_MTOK_SAIDA", "5.00"))

# WhatsApp (lembretes) via WAHA, rodando no mesmo servidor
WHATSAPP_API_URL = _env("WHATSAPP_API_URL")  # ex.: http://waha:3000
WHATSAPP_API_KEY = _env("WHATSAPP_API_KEY")
WHATSAPP_SESSAO = _env("WHATSAPP_SESSAO", "default")
# Cada profissional pode ter o próprio WhatsApp para falar com os seus pacientes.
# "guilhermesteves" usa o principal; a Gisele tem um segundo serviço (waha-gisele) no mesmo servidor.
WHATSAPP_LINHAS = {
    "guilhermesteves": WHATSAPP_API_URL,
    "giselesteves": _env("WHATSAPP_API_URL_GISELE", "http://waha-gisele:3000" if WHATSAPP_API_URL else ""),
}

# E-mail (recuperar senha, entrar por link) via Google Workspace
SMTP_HOST = _env("SMTP_HOST", "smtp.gmail.com")
SMTP_PORTA = int(_env("SMTP_PORTA", "587") or 587)
SMTP_USUARIO = _env("SMTP_USUARIO")
SMTP_SENHA = _env("SMTP_SENHA")
EMAIL_REMETENTE = _env("EMAIL_REMETENTE", "Grupo Nexo <gesteves@escutanexo.com>")

# Google Agenda + Meet (conta de serviço com delegação no Workspace)
GOOGLE_SERVICE_ACCOUNT_JSON = _env("GOOGLE_SERVICE_ACCOUNT_JSON")
GOOGLE_AGENDA_DONO = _env("GOOGLE_AGENDA_DONO", "gesteves@escutanexo.com")

# Link para pedir avaliação no Google (enviado uma única vez)
LINK_AVALIACAO_GOOGLE = _env("LINK_AVALIACAO_GOOGLE")

# Marcadores de divulgação (só carregam depois que a pessoa aceita os cookies)
GTM_ID = _env("GTM_ID")
GA4_ID = _env("GA4_ID")
META_PIXEL_ID = _env("META_PIXEL_ID")
GOOGLE_SITE_VERIFICATION = _env("GOOGLE_SITE_VERIFICATION")

# Regras da agenda
DURACAO_SESSAO_MIN = 50
INTERVALO_MIN = 10
SEMANAS_GERADAS = 16  # horários fixos: quantas semanas à frente ficam marcadas
ANTECEDENCIA_MINIMA_HORAS = 2
SESSOES_ANTES_DE_PEDIR_AVALIACAO = 1  # WhatsApp depois da primeira sessão
# Depois do WhatsApp, até 4 e-mails, com estes intervalos (dias desde o pedido no WhatsApp).
DIAS_EMAILS_AVALIACAO = (7, 30, 60, 90)


LINKS_AVALIACAO_PADRAO = {
    "guilhermesteves": "https://g.page/r/CXESb4_c-7BCEBM/review",
    "giselesteves": "https://g.page/r/CTpwWw1FoHQ4EBM/review",
}


SALAS_MEET_PADRAO = {
    "guilhermesteves": "https://meet.google.com/big-pyrj-zwz",
    "giselesteves": "https://meet.google.com/wcb-taha-ujw",
}


def sala_meet(slug: str | None) -> str:
    """Sala fixa do Google Meet de cada profissional (reserva, quando a sessão ainda não tem convite próprio)."""
    from app import ajustes

    return ajustes.ler(f"sala_meet_{slug}") or SALAS_MEET_PADRAO.get(slug or "", "") or "https://meet.google.com"


def destino_avaliacao(slug: str | None) -> tuple[str, str]:
    """(link, 'google'|'doctoralia'): onde o paciente é convidado a avaliar."""
    from app import ajustes

    doctoralia = ajustes.ler(f"link_avaliacao_doctoralia_{slug}")
    if doctoralia and ajustes.ler(f"avaliacao_destino_{slug}", "google") == "doctoralia":
        return doctoralia, "doctoralia"
    return link_avaliacao(slug), "google"


def link_avaliacao(slug: str | None) -> str:
    """Cada profissional tem o próprio Perfil no Google."""
    from app import ajustes

    return (ajustes.ler(f"link_avaliacao_{slug}") or _env(f"LINK_AVALIACAO_{(slug or '').upper()}")
            or LINKS_AVALIACAO_PADRAO.get(slug or "", "") or LINK_AVALIACAO_GOOGLE)

# Enquanto a agenda do Theravus não for importada, o agendamento pelo site fica fechado
# (evita alguém marcar num horário que já é de outro paciente). Ligar com AGENDA_ABERTA=1.
AGENDA_ABERTA = _env("AGENDA_ABERTA", "1") == "1"

if PRODUCAO and (SECRET_KEY.startswith("dev-") or len(SECRET_KEY) < 32):
    raise RuntimeError("Defina SECRET_KEY (32+ caracteres aleatórios) antes de rodar em produção.")
DIAS_PARA_ESCOLHER = 14  # quanto à frente a pessoa vê horários para marcar


# Pergunta opcional no cadastro, para saber quais canais trazem pacientes
COMO_CONHECEU = ["Google", "Instagram", "Indicação de alguém", "Doctoralia", "ChatGPT ou outra IA", "YouTube",
                 "Já fui paciente", "Outro"]
