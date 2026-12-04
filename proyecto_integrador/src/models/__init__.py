"""Modelos ORM. Importarlos registra las tablas en Base.metadata (lo usa Alembic)."""
from src.models.entidades import Tablero, Tarea, Usuario

__all__ = ["Usuario", "Tablero", "Tarea"]
