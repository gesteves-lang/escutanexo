"""Nota e número de avaliações em plataformas externas (Doctoralia, Google), mostrados como selo com link.

Só números públicos e o link para a página da plataforma: nenhum texto de avaliação é copiado para o site
(a publicidade em psicologia não permite usar depoimentos de pacientes).
"""
from __future__ import annotations

from app import ajustes

PADRAO = {
    "guilhermesteves": {
        "doctoralia_url": "https://www.doctoralia.com.br/perfil/guilherme-esteves",
        "doctoralia_nota": "5,0",
        "doctoralia_qtd": "102",
        "doctoralia_selos": "Selo de qualidade Doctoralia 2023 e 2024",
        "google_url": "https://share.google/1O0Wy77Iq5nmuwFsS",
        "google_nota": "",
        "google_qtd": "",
    },
    "giselesteves": {
        "google_url": "https://share.google/CEvBG1jAG1pYrDkJ7",
        "google_nota": "5,0",
        "google_qtd": "43",
    },
}

# Trechos de avaliações públicas no Google. Só para quem não é regido pelo Conselho de Psicologia
# (a Gisele é psicanalista, sem conselho de classe). O Guilherme, psicólogo, não usa depoimentos.
TRECHOS = {
    "giselesteves": [
        "Além de ter um conhecimento técnico evidente, ela consegue equilibrar profissionalismo com acolhimento, "
        "fazendo as perguntas certas na hora certa.",
        "Profissional excelente, desde o início do acompanhamento, me senti acolhida e compreendida.",
    ],
}
CAMPOS = ("doctoralia_url", "doctoralia_nota", "doctoralia_qtd", "doctoralia_selos", "google_url", "google_nota", "google_qtd")


def de(slug: str) -> dict:
    base = PADRAO.get(slug, {})
    r = {c: ajustes.ler(f"rep_{c}_{slug}", base.get(c, "")) for c in CAMPOS}
    r["trechos"] = [] if slug == "guilhermesteves" else TRECHOS.get(slug, [])
    r["tem"] = bool((r["doctoralia_url"] and r["doctoralia_qtd"]) or r["google_url"])
    return r
