"""Esquema inicial: usuarios, tableros y tareas

Revision ID: 0001
Revises:
Create Date: 2026-12-02
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario", sa.String(30), nullable=False),
        sa.Column("password_hash", sa.String(100), nullable=False),
        sa.Column("rol", sa.String(10), nullable=False, server_default="user"),
        sa.UniqueConstraint("usuario", name="uq_usuarios_usuario"),
        sa.CheckConstraint("rol IN ('user', 'admin')", name="ck_usuarios_rol"),
    )
    op.create_table(
        "tableros",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(60), nullable=False),
        sa.Column("descripcion", sa.String(250), nullable=True),
        sa.Column("total_tareas", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("usuario_id", sa.Integer(),
                  sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False),
        sa.CheckConstraint("total_tareas >= 0", name="ck_tableros_total_tareas"),
    )
    op.create_index("ix_tableros_usuario_id", "tableros", ["usuario_id"])
    op.create_table(
        "tareas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tablero_id", sa.Integer(),
                  sa.ForeignKey("tableros.id", ondelete="CASCADE"), nullable=False),
        sa.Column("titulo", sa.String(100), nullable=False),
        sa.Column("descripcion", sa.String(500), nullable=False),
        sa.Column("categoria", sa.String(20), nullable=False),
        sa.Column("ubicacion", sa.String(150), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="pendiente"),
        sa.CheckConstraint("categoria IN ('baches', 'alumbrado', 'basura')", name="ck_tareas_categoria"),
        sa.CheckConstraint("estado IN ('pendiente', 'en_progreso', 'resuelta')", name="ck_tareas_estado"),
    )
    op.create_index("ix_tareas_tablero_id", "tareas", ["tablero_id"])


def downgrade() -> None:
    # En orden inverso: primero los hijos, para no dejar llaves foráneas huérfanas
    op.drop_index("ix_tareas_tablero_id", table_name="tareas")
    op.drop_table("tareas")
    op.drop_index("ix_tableros_usuario_id", table_name="tableros")
    op.drop_table("tableros")
    op.drop_table("usuarios")
