"""Modelos ORM (SQLAlchemy): lo que se guarda en la base, no lo que se muestra.

usuarios 1 ── N tableros 1 ── N tareas
Los nombres de restricciones coinciden con la migración 0001 de Alembic.
"""
from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base

CATEGORIAS = ("baches", "alumbrado", "basura")
ESTADOS = ("pendiente", "en_progreso", "resuelta")


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = (
        UniqueConstraint("usuario", name="uq_usuarios_usuario"),
        CheckConstraint("rol IN ('user', 'admin')", name="ck_usuarios_rol"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usuario: Mapped[str] = mapped_column(String(30))
    password_hash: Mapped[str] = mapped_column(String(100))   # solo el hash bcrypt
    rol: Mapped[str] = mapped_column(String(10), default="user", server_default="user")

    tableros: Mapped[list["Tablero"]] = relationship(back_populates="usuario", passive_deletes=True)


class Tablero(Base):
    __tablename__ = "tableros"
    __table_args__ = (CheckConstraint("total_tareas >= 0", name="ck_tableros_total_tareas"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60))
    descripcion: Mapped[str | None] = mapped_column(String(250))
    # Contador que se mantiene dentro de la misma transacción que crea o borra una tarea
    total_tareas: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), index=True)

    usuario: Mapped[Usuario] = relationship(back_populates="tableros")
    tareas: Mapped[list["Tarea"]] = relationship(back_populates="tablero", passive_deletes=True,
                                                 order_by="Tarea.id")


class Tarea(Base):
    __tablename__ = "tareas"
    __table_args__ = (
        CheckConstraint("categoria IN ('baches', 'alumbrado', 'basura')", name="ck_tareas_categoria"),
        CheckConstraint("estado IN ('pendiente', 'en_progreso', 'resuelta')", name="ck_tareas_estado"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tablero_id: Mapped[int] = mapped_column(ForeignKey("tableros.id", ondelete="CASCADE"), index=True)
    titulo: Mapped[str] = mapped_column(String(100))
    descripcion: Mapped[str] = mapped_column(String(500))
    categoria: Mapped[str] = mapped_column(String(20))
    ubicacion: Mapped[str] = mapped_column(String(150))
    estado: Mapped[str] = mapped_column(String(20), default="pendiente", server_default="pendiente")

    tablero: Mapped[Tablero] = relationship(back_populates="tareas")
