"""Conexión a la base de datos con SQLAlchemy 2.x.

- `crear_motor` arma el engine (y activa las llaves foráneas en SQLite).
- `SessionLocal` fabrica una sesión por petición (ver `dependencies.get_db`).
- `transaccion` agrupa varias escrituras: o se aplican todas (commit) o ninguna (rollback).
"""
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.core import config


class Base(DeclarativeBase):
    """Clase base de todos los modelos ORM."""


def crear_motor(url: str) -> Engine:
    es_sqlite = url.startswith("sqlite")
    motor = create_engine(
        url,
        # FastAPI atiende peticiones en varios hilos; SQLite lo permite con esta opción
        connect_args={"check_same_thread": False} if es_sqlite else {},
    )
    if es_sqlite:
        @event.listens_for(motor, "connect")
        def _activar_llaves_foraneas(conexion, _registro):
            # SQLite ignora las FOREIGN KEY si no se activan en cada conexión
            cursor = conexion.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return motor


def crear_fabrica(motor: Engine) -> sessionmaker[Session]:
    # expire_on_commit=False: los objetos siguen legibles después del commit
    # (FastAPI los serializa al final de la petición).
    return sessionmaker(bind=motor, autoflush=False, expire_on_commit=False)


engine = crear_motor(config.DATABASE_URL)
SessionLocal = crear_fabrica(engine)


@contextmanager
def transaccion(db: Session) -> Iterator[None]:
    """Todo o nada: si algo falla dentro del bloque se revierte lo que ya se escribió."""
    try:
        yield
        db.commit()
    except Exception:
        db.rollback()
        raise
