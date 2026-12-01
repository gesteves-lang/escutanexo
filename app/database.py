"""Conexão com o banco de dados (PostgreSQL no servidor, SQLite nos testes)."""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import DATABASE_URL


def _criar_engine(url: str):
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(url, pool_pre_ping=True, pool_size=5, max_overflow=5)


engine = _criar_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _acrescentar_colunas_novas()


def _acrescentar_colunas_novas() -> None:
    """Migração simples: cria colunas novas em tabelas que já existem (nunca apaga nada)."""
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    with engine.begin() as con:
        for tabela in Base.metadata.sorted_tables:
            if not insp.has_table(tabela.name):
                continue
            existentes = {c["name"] for c in insp.get_columns(tabela.name)}
            for col in tabela.columns:
                if col.name in existentes:
                    continue
                tipo = col.type.compile(dialect=engine.dialect)
                padrao = ""
                if col.default is not None and getattr(col.default, "is_scalar", False):
                    v = col.default.arg
                    padrao = f" DEFAULT {'TRUE' if v is True else 'FALSE' if v is False else repr(v) if isinstance(v, str) else v}"
                con.execute(text(f'ALTER TABLE {tabela.name} ADD COLUMN {col.name} {tipo}{padrao}'))
