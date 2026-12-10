"""Hito 4 · Flujo E2E completo contra la API real (SQLite temporal con la migración).

registro -> login -> crear principal -> crear hijo y listar -> eliminar -> 401 -> 403
Además: la SPA se sirve en "/", /health consulta la base y un 422 explica qué campo falló.
"""
from tests.conftest import token_de

TAREA = {
    "titulo": "Lámpara fundida en la esquina",
    "descripcion": "La lámpara no enciende desde hace una semana y la calle queda oscura.",
    "categoria": "alumbrado",
    "ubicacion": "Calle 22 entre 59 y 61",
}


def test_flujo_e2e_completo(client):
    # 1. Registro -> 201 y usuario creado (sin contraseña en la respuesta)
    registro = client.post("/api/registro", json={"usuario": "ana", "password": "secreta123"})
    assert registro.status_code == 201
    assert registro.json()["usuario"] == "ana" and "password" not in registro.json()

    # 2. Login -> 200 y token
    login = client.post("/api/token", json={"usuario": "ana", "password": "secreta123"})
    assert login.status_code == 200
    ana = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # 3. Crear principal (tablero) -> 201
    tablero = client.post("/api/tableros", json={"nombre": "Colonia Centro"}, headers=ana)
    assert tablero.status_code == 201
    tablero_id = tablero.json()["id"]

    # 4. Crear hijo (tarea) y listar -> 201 y 200 con el hijo
    tarea = client.post(f"/api/tableros/{tablero_id}/tareas", json=TAREA, headers=ana)
    assert tarea.status_code == 201
    tarea_id = tarea.json()["id"]
    lista = client.get(f"/api/tableros/{tablero_id}/tareas", headers=ana)
    assert lista.status_code == 200
    assert [t["id"] for t in lista.json()["tareas"]] == [tarea_id]

    # 5. Eliminar hijo -> 204 y la lista ya no lo tiene
    assert client.delete(f"/api/tareas/{tarea_id}", headers=ana).status_code == 204
    assert client.get(f"/api/tableros/{tablero_id}/tareas", headers=ana).json()["tareas"] == []

    # 6. Acceso sin token -> 401
    sin_token = client.get(f"/api/tableros/{tablero_id}/tareas")
    assert sin_token.status_code == 401
    assert sin_token.headers["www-authenticate"] == "Bearer"

    # 7. Acceso a recurso ajeno -> 403 (beto tiene token válido, pero el tablero es de ana)
    beto = token_de(client, "beto")
    ajeno = client.get(f"/api/tableros/{tablero_id}/tareas", headers=beto)
    assert ajeno.status_code == 403
    assert ajeno.json()["error"]["codigo"] == "SIN_PERMISO"


def test_spa_se_sirve_en_la_raiz(client):
    pagina = client.get("/")
    assert pagina.status_code == 200
    assert "text/html" in pagina.headers["content-type"]
    assert 'id="vista-app"' in pagina.text and "/static/app.js" in pagina.text

    script = client.get("/static/app.js")
    assert script.status_code == 200
    assert "fetch(" in script.text and "Authorization" in script.text
    assert "localStorage" not in script.text      # el token va en sessionStorage, no en localStorage


def test_health_consulta_la_base(client):
    respuesta = client.get("/health")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"status": "ok", "db": "ok", "version": "1.0.0"}


def test_422_explica_que_campo_fallo(client):
    ana = token_de(client, "ana")
    tablero_id = client.post("/api/tableros", json={"nombre": "Región 94"}, headers=ana).json()["id"]
    respuesta = client.post(f"/api/tableros/{tablero_id}/tareas",
                            json={**TAREA, "categoria": "drenaje"}, headers=ana)
    assert respuesta.status_code == 422
    error = respuesta.json()["error"]
    assert error["codigo"] == "DATOS_INVALIDOS"
    assert [d["campo"] for d in error["detalles"]] == ["categoria"]
    assert "drenaje" not in respuesta.text           # no se repite el valor enviado
