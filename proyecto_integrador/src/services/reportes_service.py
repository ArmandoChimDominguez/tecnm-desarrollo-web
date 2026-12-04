"""Reglas de negocio de tableros (zonas) y tareas (reportes), incluida la propiedad.

Operación compuesta del Hito 3: crear (o eliminar) una tarea y actualizar el
contador `total_tareas` de su tablero. Ambas escrituras van en UNA transacción:
si la segunda falla, la primera se revierte (rollback).
"""
from sqlalchemy.orm import Session

from src.core.database import transaccion
from src.models.entidades import Tablero, Tarea, Usuario
from src.repositories.sql import RepositorioTableros, RepositorioTareas
from src.services.errores import NoEncontrado, SinPermiso


class ReportesService:
    def __init__(self, db: Session, tableros: RepositorioTableros, tareas: RepositorioTareas) -> None:
        self.db = db
        self.tableros = tableros
        self.tareas = tareas

    # ---- reglas de acceso ----
    @staticmethod
    def _puede_usar(usuario: Usuario, tablero: Tablero) -> bool:
        return usuario.rol == "admin" or tablero.usuario_id == usuario.id

    @staticmethod
    def _filtro_de(usuario: Usuario) -> int | None:
        # Un user ve solo lo suyo; un admin ve todo (None = sin filtro)
        return None if usuario.rol == "admin" else usuario.id

    def _tablero_permitido(self, tablero_id: int, usuario: Usuario) -> Tablero:
        tablero = self.tableros.por_id(tablero_id)
        if tablero is None:
            raise NoEncontrado("El tablero solicitado no existe.")
        if not self._puede_usar(usuario, tablero):
            raise SinPermiso("No tienes permiso sobre este tablero.")
        return tablero

    # ---- tableros ----
    def crear_tablero(self, nombre: str, descripcion: str | None, usuario: Usuario) -> Tablero:
        with transaccion(self.db):
            return self.tableros.agregar(nombre, descripcion, usuario.id)

    def listar_tableros(self, usuario: Usuario) -> list[Tablero]:
        return self.tableros.listar(self._filtro_de(usuario))

    def buscar_tableros(self, texto: str, usuario: Usuario) -> list[Tablero]:
        return self.tableros.buscar(texto, self._filtro_de(usuario))

    # ---- tareas ----
    def crear_tarea(self, tablero_id: int, datos: dict, usuario: Usuario) -> Tarea:
        self._tablero_permitido(tablero_id, usuario)
        with transaccion(self.db):                          # todo o nada
            tarea = self.tareas.agregar(tablero_id, **datos)     # 1) inserta la tarea
            self.tableros.ajustar_contador(tablero_id, +1)       # 2) actualiza el contador
        return tarea

    def listar_tareas(self, tablero_id: int, usuario: Usuario, estado: str | None = None) -> list[Tarea]:
        self._tablero_permitido(tablero_id, usuario)
        return self.tareas.listar_por_tablero(tablero_id, estado)

    def consultar_tarea(self, tarea_id: int, usuario: Usuario) -> Tarea:
        tarea = self.tareas.por_id(tarea_id)
        if tarea is None:
            raise NoEncontrado("La tarea solicitada no existe.")
        self._tablero_permitido(tarea.tablero_id, usuario)
        return tarea

    def eliminar_tarea(self, tarea_id: int, usuario: Usuario) -> None:
        tarea = self.consultar_tarea(tarea_id, usuario)   # 404 si no existe, 403 si no es dueño
        tablero_id = tarea.tablero_id
        with transaccion(self.db):
            self.tareas.eliminar(tarea.id)
            self.tableros.ajustar_contador(tablero_id, -1)
