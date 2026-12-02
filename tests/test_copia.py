import gzip

from cryptography.fernet import Fernet

from app import copia_seguranca


def test_copia_trancada_e_destrancada(tmp_path, monkeypatch):
    k = Fernet.generate_key().decode()
    monkeypatch.setattr(copia_seguranca, "PASTA", tmp_path)
    monkeypatch.setenv("BACKUP_CHAVE", k)
    (tmp_path / "nexo-2026-12-01.sql.gz").write_bytes(gzip.compress(b"velha"))
    (tmp_path / "nexo-2026-12-02.sql.gz").write_bytes(gzip.compress(b"nova"))
    nome, dados = copia_seguranca.trancada()
    assert nome == "nexo-2026-12-02.sql.gz.trancado"
    assert b"nova" not in dados
    assert gzip.decompress(copia_seguranca.destrancar(dados, k)) == b"nova"


def test_sem_chave_nao_entrega(tmp_path, monkeypatch):
    monkeypatch.setattr(copia_seguranca, "PASTA", tmp_path)
    monkeypatch.delenv("BACKUP_CHAVE", raising=False)
    (tmp_path / "nexo-2026-12-02.sql.gz").write_bytes(b"x")
    assert copia_seguranca.trancada() is None
