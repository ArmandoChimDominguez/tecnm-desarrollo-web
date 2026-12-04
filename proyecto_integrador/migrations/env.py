"""Entorno de Alembic: toma la URL de DATABASE_URL y el esquema de los modelos ORM."""
import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine, pool

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.core import config as ajustes  # noqa: E402
from src.core.database import Base  # noqa: E402
import src.models  # noqa: E402,F401  (registra las tablas en Base.metadata)

config = context.config
if config.config_file_name and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name)

URL = config.get_main_option("sqlalchemy.url") or ajustes.DATABASE_URL
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=URL, target_metadata=target_metadata, literal_binds=True,
                      render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    motor = create_engine(URL, poolclass=pool.NullPool)
    with motor.connect() as conexion:
        # render_as_batch: SQLite no soporta todos los ALTER TABLE
        context.configure(connection=conexion, target_metadata=target_metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()
    motor.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
