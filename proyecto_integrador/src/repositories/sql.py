"""Repositorios con SQLAlchemy. Mismos métodos que los de memoria del Hito 2.

Reglas:
- No importan FastAPI.
- No hacen commit: los servicios deciden cuándo termina la transacción.
- Toda consulta usa expresiones de SQLAlchemy, que envían los valores como
  PARÁMETROS (?), nunca concatenados en el texto SQL.
"""
from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session

from src.models.entidades import Tablero, Tarea, Usuario


def escapar_like(texto: str) -> str:
    """Escapa los comodines de LIKE para que '%' y '_' se busquen como texto literal."""
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class RepositorioUsuarios:
    def __init__(self, db: Session) -> None:
        self.db = db

    def agregar(self, usuario: str, password_hash: str, rol: str = "user") -> Usuario:
        nuevo = Usuario(usuario=usuario, password_hash=password_hash, rol=rol)
        self.db.add(nuevo)
        self.db.flush()          # obtiene el id sin cerrar la transacción
        return nuevo

    def por_id(self, usuario_id: int) -> Usuario | None:
        return self.db.get(Usuario, usuario_id)

    def por_nombre(self, usuario: str) -> Usuario | None:
        return self.db.scalar(select(Usuario).where(Usuario.usuario == usuario))


class RepositorioTableros:
    def __init__(self, db: Session) -> None:
        self.db = db

    def agregar(self, nombre: str, descripcion: str | None, usuario_id: int) -> Tablero:
        nuevo = Tablero(nombre=nombre, descripcion=descripcion, usuario_id=usuario_id, total_tareas=0)
        self.db.add(nuevo)
        self.db.flush()
        return nuevo

    def por_id(self, tablero_id: int) -> Tablero | None:
        return self.db.get(Tablero, tablero_id)

    def listar(self, usuario_id: int | None = None) -> list[Tablero]:
        """Sin usuario_id devuelve todos (uso de administrador)."""
        consulta = select(Tablero).order_by(Tablero.id)
        if usuario_id is not None:
            consulta = consulta.where(Tablero.usuario_id == usuario_id)
        return list(self.db.scalars(consulta))

    def buscar(self, texto: str, usuario_id: int | None = None) -> list[Tablero]:
        """Búsqueda por nombre o descripción.

        El patrón '%texto%' es el VALOR de un parámetro ligado, no parte del SQL:
        SQLAlchemy genera `... LIKE ? ESCAPE '\\'` y envía el texto aparte.
        Por eso `' OR '1'='1` se busca literalmente y no altera la consulta.
        """
        patron = f"%{escapar_like(texto)}%"
        consulta = (
            select(Tablero)
            .where(or_(Tablero.nombre.ilike(patron, escape="\\"),
                       Tablero.descripcion.ilike(patron, escape="\\")))
            .order_by(Tablero.id)
        )
        if usuario_id is not None:
            consulta = consulta.where(Tablero.usuario_id == usuario_id)
        return list(self.db.scalars(consulta))

    def ajustar_contador(self, tablero_id: int, delta: int) -> None:
        """UPDATE tableros SET total_tareas = total_tareas + :delta (atómico en la base)."""
        self.db.execute(
            update(Tablero)
            .where(Tablero.id == tablero_id)
            .values(total_tareas=Tablero.total_tareas + delta)
        )


class RepositorioTareas:
    def __init__(self, db: Session) -> None:
        self.db = db

    def agregar(self, tablero_id: int, **campos) -> Tarea:
        nueva = Tarea(tablero_id=tablero_id, **campos)
        self.db.add(nueva)
        self.db.flush()
        return nueva

    def por_id(self, tarea_id: int) -> Tarea | None:
        return self.db.get(Tarea, tarea_id)

    def listar_por_tablero(self, tablero_id: int, estado: str | None = None) -> list[Tarea]:
        consulta = select(Tarea).where(Tarea.tablero_id == tablero_id).order_by(Tarea.id)
        if estado is not None:
            consulta = consulta.where(Tarea.estado == estado)
        return list(self.db.scalars(consulta))

    def eliminar(self, tarea_id: int) -> bool:
        resultado = self.db.execute(delete(Tarea).where(Tarea.id == tarea_id))
        return resultado.rowcount > 0
