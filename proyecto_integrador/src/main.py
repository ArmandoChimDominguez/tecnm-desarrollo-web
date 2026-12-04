"""Sistema de Reporte Ciudadano · punto de entrada.

Aquí solo se arma la aplicación: CORS, routers, manejadores de error y el admin inicial.
Capas:  routers (HTTP)  ->  services (reglas)  ->  repositories (SQLAlchemy)  ->  SQLite
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.core import config, database
from src.repositories.sql import RepositorioUsuarios
from src.routers import auth, paginas, reportes
from src.services.auth_service import AuthService
from src.services.errores import Conflicto, CredencialesInvalidas, ErrorDominio, NoEncontrado, SinPermiso

log = logging.getLogger("reporte_ciudadano")


# ==========================================
# ADMINISTRADOR INICIAL (solo si se configura en el entorno)
# ==========================================

def crear_admin_inicial() -> None:
    if not config.ADMIN_PASSWORD:
        return
    try:
        with database.SessionLocal() as db:
            AuthService(db, RepositorioUsuarios(db)).asegurar_admin(config.ADMIN_USUARIO, config.ADMIN_PASSWORD)
    except SQLAlchemyError:
        log.warning("No se pudo crear el admin inicial. ¿Ejecutaste 'alembic upgrade head'?")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    crear_admin_inicial()
    yield


app = FastAPI(
    title="Sistema de Reporte Ciudadano",
    version="0.3.0",
    description="API para organizar y dar seguimiento a reportes ciudadanos.",
    lifespan=lifespan,
)

# ==========================================
# CORS CON LISTA BLANCA (nunca "*")
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGENES,          # solo los orígenes de la SPA
    allow_credentials=False,                     # usamos Bearer, no cookies
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,
)


# ==========================================
# SOBRE DE ERROR UNIFORME
# ==========================================

CODIGOS = {
    401: "NO_AUTENTICADO",
    403: "SIN_PERMISO",
    404: "RECURSO_NO_ENCONTRADO",
    405: "METODO_NO_PERMITIDO",
    409: "CONFLICTO",
    500: "ERROR_INTERNO",
}


def sobre_error(estado: int, mensaje: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=estado,
        headers=headers,
        content={"error": {"codigo": CODIGOS.get(estado, "ERROR_HTTP"), "mensaje": mensaje}},
    )


@app.exception_handler(StarletteHTTPException)
async def manejar_error_http(request, exc):
    # Se conservan los encabezados ("Allow" en un 405, "WWW-Authenticate" en un 401)
    return sobre_error(exc.status_code, str(exc.detail), getattr(exc, "headers", None))


@app.exception_handler(RequestValidationError)
async def manejar_error_validacion(request, exc):
    return JSONResponse(
        status_code=422,
        content={"error": {"codigo": "DATOS_INVALIDOS",
                           "mensaje": "Los datos enviados no cumplen con las validaciones."}},
    )


@app.exception_handler(ErrorDominio)
async def manejar_error_dominio(request, exc: ErrorDominio):
    """Traduce los errores de los servicios (que no conocen HTTP) a códigos HTTP."""
    if isinstance(exc, CredencialesInvalidas):
        return sobre_error(401, exc.mensaje, {"WWW-Authenticate": "Bearer"})
    estado = {NoEncontrado: 404, SinPermiso: 403, Conflicto: 409}.get(type(exc), 400)
    return sobre_error(estado, exc.mensaje)


@app.exception_handler(Exception)
async def manejar_error_inesperado(request, exc: Exception):
    """Cualquier error no previsto: se registra en el servidor, pero al cliente
    nunca se le envían trazas, SQL ni detalles internos (OWASP)."""
    log.exception("Error no controlado en %s %s", request.method, request.url.path)
    return sobre_error(500, "Ocurrió un error interno. Intenta de nuevo más tarde.")


# ==========================================
# RUTAS
# ==========================================

app.include_router(auth.router)
app.include_router(reportes.router)
app.include_router(paginas.router)


@app.get("/health", tags=["sistema"])
def health():
    return {"status": "ok"}

