"""Configuración leída del entorno (o de un archivo .env). Ningún secreto se escribe en el código."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()   # lee .env si existe; las variables ya definidas en el entorno tienen prioridad

# Si no se define JWT_SECRET_KEY se genera una clave aleatoria al arrancar
# (útil en desarrollo; los tokens dejan de servir al reiniciar el servidor).
SECRET_KEY: str = os.environ.get("JWT_SECRET_KEY") or secrets.token_urlsafe(48)
ALGORITMO: str = "HS256"
EXPIRA_MINUTOS: int = int(os.environ.get("JWT_EXPIRA_MINUTOS", "30"))
COSTO_BCRYPT: int = int(os.environ.get("BCRYPT_COSTO", "12"))

# Administrador inicial: solo se crea si se define ADMIN_PASSWORD en el entorno.
ADMIN_USUARIO: str = os.environ.get("ADMIN_USUARIO", "admin")
ADMIN_PASSWORD: str | None = os.environ.get("ADMIN_PASSWORD")

# Hito 3: base de datos (SQLite en desarrollo).
DATABASE_URL: str = os.environ.get("DATABASE_URL", "sqlite:///./proyecto.db")

# Hito 3: lista blanca de CORS. Nunca "*".
CORS_ORIGENES: list[str] = [
    origen.strip()
    for origen in os.environ.get("CORS_ORIGENES", "http://127.0.0.1:8000,http://localhost:8000").split(",")
    if origen.strip() and origen.strip() != "*"
]
