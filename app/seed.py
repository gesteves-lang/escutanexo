"""Dados iniciais: profissionais, contas de administração e primeiros textos."""
from __future__ import annotations

import logging
import os
import secrets
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.agenda import criar_disponibilidade_padrao
from app.models import Artigo, Profissional, TokenAcesso, Usuario
from app.security import expira_em, hash_senha, novo_token

log = logging.getLogger(__name__)

PROFISSIONAIS = [
    dict(slug="guilhermesteves", nome="Guilherme Esteves Sacramento", nome_curto="Guilherme",
         titulo="Psicólogo e psicanalista", registro="CRP 04/40972", whatsapp="5531998008712",
         email="gesteves@escutanexo.com", publico="Adultos e casais", cor="#0a3d4a"),
    dict(slug="giselesteves", nome="Gisele Miranda Esteves", nome_curto="Gisele",
         titulo="Psicanalista", registro="", whatsapp="5531971967177",
         email="giselesteves@escutanexo.com", publico="Mulheres", cor="#8a4f7d"),
]

ARTIGOS = [
    ("quando-a-briga-sempre-termina-do-mesmo-jeito", "Quando a briga sempre termina do mesmo jeito", "relacionamentos", "guilhermesteves",
     "Tem casal que briga por assuntos diferentes, mas a briga sempre termina igual.",
     "Tem casal que briga por assuntos diferentes, mas a briga sempre termina igual: um fala mais alto, o outro se cala, e ninguém se sente ouvido.\n\nMuitas vezes a discussão deixa de ser sobre o problema e passa a ser sobre algo que não aparece na hora, como o medo de não ser importante para o outro ou a sensação de estar sempre cedendo.\n\nNa terapia de casal, cada um pode contar a própria versão e escutar a do outro com mais calma. O objetivo é entender o que se repete, não encontrar um culpado."),
    ("como-funciona-a-terapia-online", "Como funciona a terapia online", "terapia", "guilhermesteves",
     "Por videochamada, no horário combinado, com o mesmo tempo e o mesmo cuidado.",
     "A terapia online acontece por videochamada, no horário combinado, com o mesmo tempo e o mesmo cuidado da sessão presencial.\n\nPara começar, você só precisa de um celular ou computador com internet e de um lugar reservado, onde possa falar à vontade.\n\nNa primeira sessão, você pode começar por onde der: uma lembrança, uma pergunta ou até a dificuldade de começar. Não é preciso chegar com tudo organizado."),
    ("o-que-o-ciume-tenta-dizer", "O que o ciúme tenta dizer?", "relacionamentos", "guilhermesteves",
     "Antes de eliminar o ciúme, vale perguntar o que ele está tentando dizer.",
     "O ciúme costuma ser tratado como algo a ser eliminado. Mas, antes disso, vale perguntar: o que ele está tentando dizer?\n\nPara uma pessoa, ciúme pode ser medo de perder. Para outra, pode ser a sensação de ficar de fora. A mesma palavra pode ter sentidos muito diferentes, e é por aí que a conversa começa a mudar.\n\nNa terapia, o ciúme vira assunto para ser escutado, sem julgamento.\n\nSe o ciúme vier acompanhado de ameaça, controle ou medo do parceiro, a prioridade é a sua segurança. Em situação de violência contra a mulher, ligue 180."),
    ("terapia-de-casal-para-quem-e", "Terapia de casal: para quem é?", "relacionamentos", "guilhermesteves",
     "Não é só para quem está pensando em se separar.",
     "Terapia de casal não é só para quem está pensando em se separar. Ela também serve para casais que sentem que as conversas viraram cobrança, que passam por uma mudança grande, como filhos, mudança de cidade ou de trabalho, ou que querem entender por que as mesmas discussões voltam.\n\nCada pessoa tem um tempo e uma forma de falar, e as duas versões são escutadas."),
    ("dizer-nao-tambem-e-cuidado", "Dizer não também é cuidado", "limites", "giselesteves",
     "O 'não' guardado costuma virar cansaço.",
     "Muitas mulheres aprendem cedo a dizer sim para tudo: para o trabalho, para a família, para quem pede ajuda. O \"não\" fica guardado, e junto com ele vai o cansaço.\n\nDizer não não é egoísmo. Às vezes é a única forma de ainda sobrar espaço para você.\n\nNa análise, dá para olhar com calma para o que torna esse \"não\" tão difícil, a partir da sua própria história."),
    ("autoestima-nao-e-se-achar-perfeita", "Autoestima não é se achar perfeita", "autoestima", "giselesteves",
     "É conseguir se tratar com respeito, inclusive nos dias difíceis.",
     "Autoestima não é gostar de tudo em si mesma. É conseguir se tratar com respeito, inclusive nos dias em que as coisas não saem como você queria.\n\nMuitas vezes, a voz que critica por dentro repete frases que vieram de outras pessoas. Escutar de onde vem essa voz já é um começo."),
    ("quando-voce-da-conta-de-tudo", "Quando você dá conta de tudo, menos de você", "limites", "giselesteves",
     "No fim do dia, sobra pouco tempo para perguntar como você está.",
     "Casa, trabalho, filhos, as pessoas que dependem de você. No fim do dia, sobra pouco tempo para perguntar como você está.\n\nA análise é um tempo só seu, para falar do que pesa, no seu ritmo e sem julgamento."),
]


def semear(db: Session) -> None:
    for dados in PROFISSIONAIS:
        prof = db.scalar(select(Profissional).where(Profissional.slug == dados["slug"]))
        if prof is None:
            prof = Profissional(**dados)
            criar_disponibilidade_padrao(prof)
            db.add(prof)
    db.flush()
    _criar_admins(db)
    if db.scalar(select(Artigo.id).limit(1)) is None:
        profs = {p.slug: p for p in db.scalars(select(Profissional))}
        for slug, titulo, tema, autor, resumo, corpo in ARTIGOS:
            db.add(Artigo(slug=slug, titulo=titulo, tema=tema, autor_id=profs[autor].id, resumo=resumo, corpo=corpo))
    db.commit()


def _criar_admins(db: Session) -> None:
    if db.scalar(select(Usuario).where(Usuario.papel == "admin").limit(1)):
        return
    profs = {p.slug: p for p in db.scalars(select(Profissional))}
    linhas = ["Contas de administração criadas na primeira inicialização do site.",
              "Abra o seu link abaixo e crie a sua senha. Depois, entre por escutanexo.com/entrar.", ""]
    for nome, email, slug in (
        ("Guilherme Esteves Sacramento", config.ADMIN_GUILHERME_EMAIL, "guilhermesteves"),
        ("Gisele Miranda Esteves", config.ADMIN_GISELE_EMAIL, "giselesteves"),
    ):
        senha_env = os.environ.get(f"SENHA_INICIAL_{slug.upper()}")
        u = Usuario(nome=nome, email=email.lower(), senha_hash=hash_senha(senha_env or secrets.token_urlsafe(24)),
                    papel="admin", profissional_id=profs[slug].id, situacao="ativo")
        db.add(u)
        db.flush()
        if senha_env:
            linhas.append(f"{nome} <{email}>  senha definida na configuração do servidor.")
            continue
        # Sem senha conhecida por ninguém: um link de uso único (72 horas) para criar a própria senha.
        token, h = novo_token()
        db.add(TokenAcesso(usuario_id=u.id, token_hash=h, finalidade="senha", expira_em=expira_em(72)))
        link = f"{config.SITE_URL}/acesso/{token}"
        linhas.append(f"{nome} <{email}>  crie sua senha (vale 72h, uso único): {link}")
        log.warning("PRIMEIRO ACESSO %s: %s", email, link)
    destino = Path(os.environ.get("PASTA_DADOS", "/data")) / "PRIMEIRO_ACESSO.txt"
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text("\n".join(linhas), encoding="utf-8")
        destino.chmod(0o600)
    except OSError:
        log.warning("Não consegui gravar %s", destino)
