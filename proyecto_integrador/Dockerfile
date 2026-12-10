# Reporte Ciudadano · imagen reproducible y sin privilegios (Hito 4)
#
#   docker build -t reporte-ciudadano .
#   docker run --rm -p 8000:8000 --env-file .env reporte-ciudadano

# 1) Versión fija de Python slim
FROM python:3.12-slim

# 2) Sin .pyc y con logs sin búfer (se ven al momento en `docker logs`)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# 3) Usuario sin privilegios: si alguien compromete la app, no es root
RUN useradd --create-home --uid 10001 appuser

# 4) Primero SOLO las dependencias: esta capa se cachea mientras requirements.txt no cambie
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5) Después el código. .dockerignore excluye .env, *.db, .venv, .git y cachés
COPY --chown=appuser:appuser . .
# appuser debe poder escribir en /app (SQLite crea ahí el archivo y su diario)
RUN chmod +x start.sh && mkdir -p /app/data && chown appuser:appuser /app /app/data

# 6) Desde aquí todo corre como appuser
USER appuser

EXPOSE 8000

# 7) Docker sabe si la app está sana (usa el /health que consulta la base)
HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/health', timeout=2)" || exit 1

# 8) Migra la base, crea el admin/datos de ejemplo si se configuró y arranca uvicorn en 0.0.0.0
CMD ["./start.sh"]
