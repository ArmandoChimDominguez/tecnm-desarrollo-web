"""Datos de ejemplo: crea el administrador y 5 reportes ciudadanos ficticios.

Uso (después de `alembic upgrade head`):

    ADMIN_PASSWORD="elige-una-contraseña" python -m src.seed

Es idempotente: si el tablero de ejemplo ya existe, no duplica nada.
Los reportes se crean con el servicio, así que también actualizan el contador.
"""
import sys

from src.core import config, database
from src.repositories.sql import RepositorioTableros, RepositorioTareas, RepositorioUsuarios
from src.services.auth_service import AuthService
from src.services.reportes_service import ReportesService

TABLERO = {"nombre": "Colonia Centro (ejemplo)", "descripcion": "Datos ficticios para la demo"}
REPORTES = [
    {"titulo": "Bache en avenida principal", "categoria": "baches",
     "descripcion": "Bache profundo frente al parque, riesgo para motociclistas.",
     "ubicacion": "Av. Tulum esq. calle Uxmal"},
    {"titulo": "Lámpara fundida en la esquina", "categoria": "alumbrado",
     "descripcion": "La lámpara no enciende desde hace una semana y la calle queda oscura.",
     "ubicacion": "Calle 22 entre 59 y 61", "estado": "en_progreso"},
    {"titulo": "Basura acumulada en el camellón", "categoria": "basura",
     "descripcion": "Bolsas de basura acumuladas desde el fin de semana, hay malos olores.",
     "ubicacion": "Camellón de Av. Cobá frente al mercado"},
    {"titulo": "Bache tras las lluvias", "categoria": "baches",
     "descripcion": "Se abrió un bache grande después de las lluvias del martes.",
     "ubicacion": "Calle Margaritas cerca de la escuela", "estado": "resuelta"},
    {"titulo": "Poste de luz parpadeando", "categoria": "alumbrado",
     "descripcion": "El poste se prende y se apaga toda la noche, molesta a los vecinos.",
     "ubicacion": "Parque de la Supermanzana 23"},
]


def main() -> int:
    if not config.ADMIN_PASSWORD:
        print("Define ADMIN_PASSWORD (en el entorno o en .env) antes de ejecutar el seed.")
        return 1

    with database.SessionLocal() as db:
        admin = AuthService(db, RepositorioUsuarios(db)).asegurar_admin(
            config.ADMIN_USUARIO, config.ADMIN_PASSWORD)
        tableros, tareas = RepositorioTableros(db), RepositorioTareas(db)
        servicio = ReportesService(db, tableros, tareas)

        if any(t.nombre == TABLERO["nombre"] for t in tableros.listar(admin.id)):
            print("Los datos de ejemplo ya existen; no se duplicaron.")
            return 0

        tablero = servicio.crear_tablero(TABLERO["nombre"], TABLERO["descripcion"], admin)
        for reporte in REPORTES:
            servicio.crear_tarea(tablero.id, {"estado": "pendiente", **reporte}, admin)
        print(f"Admin '{admin.usuario}' listo; tablero {tablero.id} con {len(REPORTES)} reportes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
