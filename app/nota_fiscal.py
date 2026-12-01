"""Dados para a nota fiscal de cada pagamento (tomador e descrição).

Quando o paciente tem responsável financeiro, a nota sai no nome e CPF de quem paga, e a descrição
avisa que o atendimento foi de outra pessoa e pago por esse responsável.
"""
from __future__ import annotations


def _cpf(c: str) -> str:
    c = "".join(ch for ch in (c or "") if ch.isdigit())
    return f"{c[:3]}.{c[3:6]}.{c[6:9]}-{c[9:]}" if len(c) == 11 else c


def servico_de(prof) -> str:
    slug = getattr(prof, "slug", "")
    return "Atendimento psicológico (psicoterapia online)" if slug == "guilhermesteves" else "Atendimento em psicanálise (online)"


def dados_nota(pg) -> dict:
    p = pg.paciente
    prof = getattr(p, "profissional", None)
    servico = servico_de(prof)
    periodo = (pg.referencia or "").strip() or f"referente a {pg.data.strftime('%m/%Y')}"
    if p.resp_nome:
        relacao = f" ({p.resp_parentesco})" if p.resp_parentesco else ""
        descricao = (f"{servico} prestado a {p.nome}, {periodo}. Serviço pago por {p.resp_nome}{relacao}, "
                     f"responsável financeiro{', CPF ' + _cpf(p.resp_cpf) if p.resp_cpf else ''}.")
        return {"tomador": p.resp_nome, "cpf": _cpf(p.resp_cpf), "email": p.resp_email or p.email or "",
                "descricao": descricao, "terceiro": True}
    return {"tomador": p.nome, "cpf": _cpf(p.cpf), "email": p.email or "",
            "descricao": f"{servico}, {periodo}.", "terceiro": False}
