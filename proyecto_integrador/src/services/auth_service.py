"""Reglas de registro e inicio de sesión."""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.core import config, security
from src.core.database import transaccion
from src.models.entidades import Usuario
from src.repositories.sql import RepositorioUsuarios
from src.services.errores import Conflicto, CredencialesInvalidas


class AuthService:
    def __init__(self, db: Session, usuarios: RepositorioUsuarios) -> None:
        self.db = db
        self.usuarios = usuarios

    def registrar(self, usuario: str, password: str) -> Usuario:
        if self.usuarios.por_nombre(usuario) is not None:
            raise Conflicto("El usuario ya existe.")
        try:
            with transaccion(self.db):
                # El rol NUNCA lo decide el cliente: todo registro nuevo es "user"
                return self.usuarios.agregar(usuario, security.hashear_password(password), rol="user")
        except IntegrityError:
            # Dos registros simultáneos con el mismo nombre: la restricción UNIQUE gana
            raise Conflicto("El usuario ya existe.")

    def iniciar_sesion(self, usuario: str, password: str) -> tuple[str, int]:
        encontrado = self.usuarios.por_nombre(usuario)
        hash_a_comparar = encontrado.password_hash if encontrado else security.HASH_SENUELO
        valido = security.verificar_password(password, hash_a_comparar)
        if encontrado is None or not valido:
            raise CredencialesInvalidas("Usuario o contraseña incorrectos.")
        return security.crear_token(encontrado.id, encontrado.rol), config.EXPIRA_MINUTOS * 60

    def asegurar_admin(self, usuario: str, password: str) -> Usuario:
        """Crea el administrador si no existe (lo usan el arranque y el seed)."""
        existente = self.usuarios.por_nombre(usuario)
        if existente is not None:
            return existente
        with transaccion(self.db):
            return self.usuarios.agregar(usuario, security.hashear_password(password), rol="admin")
