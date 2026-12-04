"""Configuración común de las pruebas (Hito 3: base de datos real).

Cada prueba recibe una base SQLite NUEVA en una carpeta temporal, creada con la
migración de Alembic (no con create_all). La sesión se inyecta reemplazando
get_db con app.dependency_overrides: ningún endpoint se modifica para probar.
"""
import os

os.environ.setdefault("BCRYPT_COSTO", "4")          # hash más rápido solo en pruebas
os.environ.setdefault("JWT_SECRET_KEY", "clave-solo-para-pruebas-no-usar-en-produccion")
os.environ["CORS_ORIGENES"] = "https://app.ejemplo.com"   # origen de la SPA en las pruebas

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from src.core import database, dependencies, security
from src.main import app
from src.models.entidades import Usuario

RAIZ = Path(__file__).resolve().parent.parent
ADMIN = {"usuario": "admin", "password": "admin-pruebas"}


def migrar(url: str, destino: str = "head") -> None:
    """Equivale a `alembic upgrade head` sobre la base indicada."""
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("script_location", str(RAIZ / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    cfg.attributes["configure_logger"] = False
    command.upgrade(cfg, destino)


class BaseDePrueba:
    """Base SQLite temporal. `reiniciar()` simula apagar y volver a encender el servidor."""

    def __init__(self, ruta: Path) -> None:
        self.url = f"sqlite:///{ruta.as_posix()}"
        self.motor = None
        self.fabrica = None
        self.conectar()

    def conectar(self) -> None:
        self.motor = database.crear_motor(self.url)
        self.fabrica = database.crear_fabrica(self.motor)

        def get_db_prueba():
            db = self.fabrica()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[dependencies.get_db] = get_db_prueba

    def reiniciar(self) -> TestClient:
        self.motor.dispose()          # se cierran TODAS las conexiones: nada queda en memoria
        self.conectar()               # motor y sesiones nuevos sobre el mismo archivo
        return TestClient(app)

    def sesion(self):
        return self.fabrica()

    def cerrar(self) -> None:
        self.motor.dispose()


@pytest.fixture
def bd(tmp_path):
    base = BaseDePrueba(tmp_path / "prueba.db")
    migrar(base.url)
    with base.sesion() as s:
        s.add(Usuario(usuario=ADMIN["usuario"], password_hash=security.hashear_password(ADMIN["password"]),
                      rol="admin"))
        s.commit()
    yield base
    app.dependency_overrides.clear()
    base.cerrar()


@pytest.fixture
def client(bd):
    return TestClient(app)


def token_de(client: TestClient, usuario: str, password: str = "secreta123", registrar: bool = True) -> dict:
    """Registra (opcional), inicia sesión y devuelve el encabezado Authorization."""
    if registrar:
        assert client.post("/api/registro", json={"usuario": usuario, "password": password}).status_code == 201
    respuesta = client.post("/api/token", json={"usuario": usuario, "password": password})
    assert respuesta.status_code == 200
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}
