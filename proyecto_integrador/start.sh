#!/usr/bin/env sh
# Arranque del contenedor: migración -> datos de ejemplo (opcional) -> servidor.
set -eu

echo "Aplicando migraciones..."
alembic upgrade head

if [ -n "${ADMIN_PASSWORD:-}" ]; then
  echo "Creando admin y datos de ejemplo..."
  python -m src.seed
fi

# exec: uvicorn reemplaza al script y recibe directamente las señales (docker stop -> SIGTERM)
# 0.0.0.0: escucha en todas las interfaces del contenedor (127.0.0.1 no sería accesible desde fuera)
exec uvicorn src.main:app --host 0.0.0.0 --port "${PORT:-8000}"
