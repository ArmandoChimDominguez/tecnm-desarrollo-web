"""Configuración leída del entorno (o de un archivo .env). Ningún secreto se escribe en el código."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()   # lee .env si existe; las variables ya definidas en el entorno tienen prioridad

VERSION = "1.0.0"

# dev | test | prod. En prod la app no arranca sin una clave real (falla rápido, 12-factor).
ENTORNO: str = os.environ.get("ENTORNO", "dev").strip().lower()
if ENTORNO not in {"dev", "test", "prod"}:
    raise RuntimeError("ENTORNO debe ser dev, test o prod.")
PORT: int = int(os.environ.get("PORT", "8000"))

# Clave para firmar los JWT. Se acepta JWT_SECRET_KEY o SECRET_KEY.
# En dev, si no se define, se genera una aleatoria al arrancar (los tokens dejan de servir al reiniciar).
_CLAVE = os.environ.get("JWT_SECRET_KEY") or os.environ.get("SECRET_KEY")
if ENTORNO == "prod" and (not _CLAVE or _CLAVE.startswith("cambia")):
    raise RuntimeError("En producción define JWT_SECRET_KEY con una clave larga y aleatoria.")
SECRET_KEY: str = _CLAVE or secrets.token_urlsafe(48)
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
