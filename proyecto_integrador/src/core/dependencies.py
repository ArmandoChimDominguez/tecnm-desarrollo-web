"""Inyección de dependencias: sesión de base de datos, repositorios, servicios y usuario autenticado.

Cada petición recibe UNA sesión (get_db) que comparten sus repositorios y servicios;
se cierra al terminar. En las pruebas se reemplaza get_db con
app.dependency_overrides para usar una base temporal, sin tocar ningún endpoint.
"""
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sqlalchemy.orm import Session

from src.core import database, security
from src.models.entidades import Usuario
from src.repositories.sql import RepositorioTableros, RepositorioTareas, RepositorioUsuarios
from src.services.auth_service import AuthService
from src.services.reportes_service import ReportesService


# ---------- Sesión de base de datos (una por petición) ----------
def get_db() -> Iterator[Session]:
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


Db = Annotated[Session, Depends(get_db)]


# ---------- Repositorios ----------
def get_repo_usuarios(db: Db) -> RepositorioUsuarios:
    return RepositorioUsuarios(db)


def get_repo_tableros(db: Db) -> RepositorioTableros:
    return RepositorioTableros(db)


def get_repo_tareas(db: Db) -> RepositorioTareas:
    return RepositorioTareas(db)


# ---------- Servicios ----------
def get_auth_service(
    db: Db,
    usuarios: Annotated[RepositorioUsuarios, Depends(get_repo_usuarios)],
) -> AuthService:
    return AuthService(db, usuarios)


def get_reportes_service(
    db: Db,
    tableros: Annotated[RepositorioTableros, Depends(get_repo_tableros)],
    tareas: Annotated[RepositorioTareas, Depends(get_repo_tareas)],
) -> ReportesService:
    return ReportesService(db, tableros, tareas)


# ---------- Seguridad: autenticación (401) y autorización (403) ----------
bearer = HTTPBearer(auto_error=False)   # sin token -> respondemos 401 nosotros, no 403


def _no_autenticado() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o ausente.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def usuario_actual(
    credenciales: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    usuarios: Annotated[RepositorioUsuarios, Depends(get_repo_usuarios)],
) -> Usuario:
    if credenciales is None:
        raise _no_autenticado()
    try:
        payload = security.decodificar_token(credenciales.credentials)
        usuario = usuarios.por_id(int(payload["sub"]))
    except (security.TokenInvalido, ValueError):
        raise _no_autenticado()
    if usuario is None:                 # el usuario ya no existe
        raise _no_autenticado()
    return usuario                      # el rol se toma del repositorio, no solo del token


def requiere_rol(*roles: str):
    def verificar(usuario: Annotated[Usuario, Depends(usuario_actual)]) -> Usuario:
        if usuario.rol not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "No tienes permiso para este recurso.")
        return usuario
    return verificar


UsuarioActual = Annotated[Usuario, Depends(usuario_actual)]
