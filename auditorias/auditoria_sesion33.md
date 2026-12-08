# Bitácora de Requerimientos y Auditoría IA — Sesión 33
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Servidores ASGI / WSGI en Producción (Uvicorn / Nginx)  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** ARMANDO CHIM DOMINGUEZ
**Matrícula:** 23531079  
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Configuración de ejecución con múltiples workers  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender la arquitectura de servidores en producción. Al principio pensaba que con `uvicorn --reload` era suficiente, pero aprendí que en producción no se usa `--reload` porque consume mucha memoria y reinicia el proceso en cada cambio. Tuve que aprender a configurar Gunicorn con la fórmula de workers (`2 * CPU + 1`) para aprovechar los núcleos del servidor, y a configurar Nginx como proxy inverso para manejar la red y la compresión gzip.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Proxy inverso Nginx canalizando tráfico hacia Uvicorn |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
"Actúa como experto en despliegue de APIs en producción. Necesito configurar Gunicorn con la fórmula `2 * CPU + 1` usando `UvicornWorker`. También necesito un `nginx.conf` que haga `proxy_pass` a `127.0.0.1:8000`, active `gzip` y limite el cuerpo a 10M. El script `start.sh` debe arrancar con `gunicorn` y no debe incluir `--reload`."
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
import os
from pathlib import Path

print("⏳ Generando archivos del Científico (Sesión 33)...")

# 1. Crear gunicorn_conf.py
gunicorn_content = """import multiprocessing

# Fórmula de workers recomendada para producción
workers = 2 * multiprocessing.cpu_count() + 1

# Usar UvicornWorker para soportar ASGI (FastAPI)
worker_class = "uvicorn.workers.UvicornWorker"

# Bind a todas las interfaces en el puerto 8000
bind = "0.0.0.0:8000"

# Timeout para evitar cuelgues
timeout = 120

# Nivel de log
loglevel = "info"
"""
Path("gunicorn_conf.py").write_text(gunicorn_content, encoding="utf-8")
print("✅ gunicorn_conf.py creado")

# 2. Crear nginx.conf
nginx_content = """events {
    worker_connections 1024;
}

http {
    # Ocultar versión de Nginx por seguridad
    server_tokens off;

    # Limitar el tamaño del cuerpo a 10MB
    client_max_body_size 10M;

    # Compresión gzip para optimizar ancho de banda
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml application/xml+rss text/javascript;
    gzip_min_length 1000;

    server {
        listen 80;
        server_name api.ejemplo.com;

        location / {
            # Redirigir al proxy de Gunicorn
            proxy_pass http://127.0.0.1:8000;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
    }
}
"""
Path("nginx.conf").write_text(nginx_content, encoding="utf-8")
print("✅ nginx.conf creado")

# 3. Crear start.sh (SIN --reload)
start_content = """#!/usr/bin/env bash
set -e

# Arrancar Gunicorn con la configuración de producción
exec gunicorn -c gunicorn_conf.py app:app
"""
Path("start.sh").write_text(start_content, encoding="utf-8")
print("✅ start.sh creado")

print("\n🎉 Todos los archivos del Científico han sido generados con éxito.")
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Pruebas de manejo de concurrencia y conexiones sostenidas

* ☑  Respuestas semánticas correctas (`200 OK`, `201 Created`, `400 Bad Request`, `422 Unprocessable`).
* ☑  No existen respuestas HTTP `500 Internal Server Error` no capturadas.
* ☑  Encabezados `Content-Type: application/json` correctamente configurados.

## Verificación de Despliegue en Producción
## Verificación de Despliegue en Producción

```text
✅ Gunicorn usa la fórmula de workers
✅ Nginx hace proxy y limita el cuerpo
✅ Arranque de producción sin reload
------------------------------------------------------------------------------
RESULTADO: 3/3 comprobaciones correctas. ¡Resultado logrado!
```

---

```python
from verificar import revisar_python, resumen

resultados = []

resultados.append(
    revisar_python(
        "import multiprocessing\nimport gunicorn_conf as g\nassert g.workers == 2 * multiprocessing.cpu_count() + 1, g.workers\nassert \"UvicornWorker\" in g.worker_class, g.worker_class\n",
        "La fórmula de workers es la esperada"
    )
)

resumen(resultados)
```

```text
✅ La fórmula de workers es la esperada
------------------------------------------------------------------------------
RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!
```


### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente el límite de tamaño del cuerpo (client_max_body_size) en Nginx. Sin este límite, un atacante podría enviar un archivo gigante y agotar la memoria del servidor (Denial of Service). También omitió la configuración de gzip, lo que hacía que las respuestas viajaran sin comprimir, desperdiciando ancho de banda. Además, el script start.sh contenía --reload, que está prohibido en producción.
>
> Agregué client_max_body_size 10M en la configuración de Nginx para limitar el tamaño de las peticiones. También activé gzip on y especifiqué los tipos MIME que deben comprimirse. En gunicorn_conf.py, me aseguré de usar UvicornWorker para que FastAPI funcione correctamente, y en start.sh eliminé cualquier referencia a --reload, asegurando un arranque de producción limpio.

---
**Firma digital:** [Usuario de GitHub]
