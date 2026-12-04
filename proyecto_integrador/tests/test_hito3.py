"""Las doce pruebas del Hito 3: persistencia, transacción, SQL Injection y CORS."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from src.main import app
from src.models.entidades import Tablero, Tarea
from src.repositories.sql import RepositorioTableros
from tests.conftest import token_de

TABLERO = {"nombre": "Colonia Centro", "descripcion": "Reportes de la zona centro"}
TAREA = {
    "titulo": "Bache en avenida principal",
    "descripcion": "Bache profundo frente al parque, riesgo para motociclistas.",
    "categoria": "baches",
    "ubicacion": "Av. Javier Rojo Gómez esq. calle 5",
}
SPA = "https://app.ejemplo.com"


@pytest.fixture
def ana(client):
    return token_de(client, "ana")


def crear_tablero(client, headers, datos=TABLERO) -> dict:
    respuesta = client.post("/api/tableros", json=datos, headers=headers)
    assert respuesta.status_code == 201
    return respuesta.json()


# 1. Crear principal -> 201 y la fila existe en la base
def test_01_crear_tablero_guarda_en_la_base(client, ana, bd):
    respuesta = client.post("/api/tableros", json=TABLERO, headers=ana)
    assert respuesta.status_code == 201
    creado = respuesta.json()
    assert creado["total_tareas"] == 0
    with bd.sesion() as s:   # se lee directo de SQLite, no de la API
        fila = s.get(Tablero, creado["id"])
        assert fila is not None and fila.nombre == "Colonia Centro"


# 2. Listar principales -> 200
def test_02_listar_tableros(client, ana):
    crear_tablero(client, ana)
    crear_tablero(client, ana, {"nombre": "Región 94"})
    respuesta = client.get("/api/tableros", headers=ana)
    assert respuesta.status_code == 200
    assert [t["nombre"] for t in respuesta.json()["tableros"]] == ["Colonia Centro", "Región 94"]


# 3. Crear hijo bajo el padre -> 201 y el contador del tablero sube en la misma transacción
def test_03_crear_tarea(client, ana, bd):
    tablero = crear_tablero(client, ana)
    respuesta = client.post(f"/api/tableros/{tablero['id']}/tareas", json=TAREA, headers=ana)
    assert respuesta.status_code == 201
    assert respuesta.json()["tablero_id"] == tablero["id"]
    with bd.sesion() as s:
        assert s.get(Tablero, tablero["id"]).total_tareas == 1
        # la relación 1:N se lee desde la base
        assert [t.titulo for t in s.get(Tablero, tablero["id"]).tareas] == [TAREA["titulo"]]


# 4. Padre inexistente -> 404
def test_04_tablero_inexistente(client, ana):
    respuesta = client.post("/api/tableros/999/tareas", json=TAREA, headers=ana)
    assert respuesta.status_code == 404
    assert respuesta.json()["error"]["codigo"] == "RECURSO_NO_ENCONTRADO"


# 5. Hijo inválido -> 422 y no se guarda nada
def test_05_tarea_invalida(client, ana, bd):
    tablero = crear_tablero(client, ana)
    invalida = {**TAREA, "categoria": "drenaje", "titulo": "abc"}
    respuesta = client.post(f"/api/tableros/{tablero['id']}/tareas", json=invalida, headers=ana)
    assert respuesta.status_code == 422
    assert respuesta.json()["error"]["codigo"] == "DATOS_INVALIDOS"
    with bd.sesion() as s:
        assert s.scalar(select(func.count()).select_from(Tarea)) == 0


# 6. Eliminar hijo -> 204 (borra la fila y baja el contador)
def test_06_eliminar_tarea(client, ana, bd):
    tablero = crear_tablero(client, ana)
    tarea = client.post(f"/api/tableros/{tablero['id']}/tareas", json=TAREA, headers=ana).json()
    respuesta = client.delete(f"/api/tareas/{tarea['id']}", headers=ana)
    assert respuesta.status_code == 204
    with bd.sesion() as s:
        assert s.get(Tarea, tarea["id"]) is None
        assert s.get(Tablero, tablero["id"]).total_tareas == 0


# 7. Consultar eliminado -> 404
def test_07_consultar_eliminada(client, ana):
    tablero = crear_tablero(client, ana)
    tarea = client.post(f"/api/tableros/{tablero['id']}/tareas", json=TAREA, headers=ana).json()
    client.delete(f"/api/tareas/{tarea['id']}", headers=ana)
    respuesta = client.get(f"/api/tareas/{tarea['id']}", headers=ana)
    assert respuesta.status_code == 404


# 8. Persistencia tras reinicio -> 200 con el dato
def test_08_persistencia_tras_reinicio(client, ana, bd):
    tablero = crear_tablero(client, ana)
    client.post(f"/api/tableros/{tablero['id']}/tareas", json=TAREA, headers=ana)

    nuevo_cliente = bd.reiniciar()     # nuevo motor y nuevas conexiones sobre el mismo archivo
    # El usuario también sobrevivió: se vuelve a iniciar sesión SIN registrarse otra vez
    headers = token_de(nuevo_cliente, "ana", registrar=False)
    respuesta = nuevo_cliente.get("/api/tableros", headers=headers)
    assert respuesta.status_code == 200
    tableros = respuesta.json()["tableros"]
    assert [t["nombre"] for t in tableros] == ["Colonia Centro"]
    assert tableros[0]["total_tareas"] == 1
    tareas = nuevo_cliente.get(f"/api/tableros/{tablero['id']}/tareas", headers=headers).json()["tareas"]
    assert [t["titulo"] for t in tareas] == [TAREA["titulo"]]


# 9. Búsqueda normal -> 200 con resultados
def test_09_busqueda_normal(client, ana):
    crear_tablero(client, ana)
    crear_tablero(client, ana, {"nombre": "Región 94"})
    respuesta = client.get("/api/tableros/buscar", params={"texto": "centro"}, headers=ana)
    assert respuesta.status_code == 200
    assert [t["nombre"] for t in respuesta.json()["tableros"]] == ["Colonia Centro"]


# 10. Payload de SQL Injection -> 200 sin toda la tabla
def test_10_busqueda_sql_injection(client, ana):
    crear_tablero(client, ana)
    crear_tablero(client, ana, {"nombre": "Región 94"})
    for payload in ["' OR '1'='1", "%", "_", "x'; DROP TABLE tableros; --"]:
        respuesta = client.get("/api/tableros/buscar", params={"texto": payload}, headers=ana)
        assert respuesta.status_code == 200, payload
        assert respuesta.json() == {"tableros": []}, payload
    # La tabla sigue intacta después de los intentos
    assert len(client.get("/api/tableros", headers=ana).json()["tableros"]) == 2


# 11. Rollback de la operación compuesta -> sin cambios parciales
def test_11_rollback_operacion_compuesta(client, ana, bd, monkeypatch):
    tablero = crear_tablero(client, ana)

    def falla_simulada(self, tablero_id, delta):
        raise RuntimeError("falla simulada al actualizar el contador")

    # La tarea se inserta (paso 1) y el contador falla (paso 2)
    monkeypatch.setattr(RepositorioTableros, "ajustar_contador", falla_simulada)
    cliente_500 = TestClient(app, raise_server_exceptions=False)
    respuesta = cliente_500.post(f"/api/tableros/{tablero['id']}/tareas", json=TAREA, headers=ana)
    assert respuesta.status_code == 500
    assert respuesta.json()["error"]["codigo"] == "ERROR_INTERNO"
    assert "falla simulada" not in respuesta.text and "Traceback" not in respuesta.text

    with bd.sesion() as s:   # todo o nada: la tarea del paso 1 se revirtió
        assert s.scalar(select(func.count()).select_from(Tarea)) == 0
        assert s.get(Tablero, tablero["id"]).total_tareas == 0


# 12. CORS: el origen de la SPA se permite; otro origen se rechaza
def test_12_cors_lista_blanca(client):
    preflight = {"Access-Control-Request-Method": "POST",
                 "Access-Control-Request-Headers": "authorization,content-type"}

    permitido = client.options("/api/tableros", headers={"Origin": SPA, **preflight})
    assert permitido.status_code == 200
    assert permitido.headers["access-control-allow-origin"] == SPA

    rechazado = client.options("/api/tableros", headers={"Origin": "https://malicioso.com", **preflight})
    assert rechazado.status_code == 400
    assert "access-control-allow-origin" not in rechazado.headers

    # En una petición normal tampoco se devuelve la cabecera a un origen ajeno
    normal = client.get("/health", headers={"Origin": "https://malicioso.com"})
    assert "access-control-allow-origin" not in normal.headers
