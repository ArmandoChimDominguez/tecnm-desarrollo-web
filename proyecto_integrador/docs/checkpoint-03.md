# Checkpoint del Proyecto Integrador

**Equipo:** Pedro Pablo Pool Ché (`XxZoroxX10`) y Armando Chim Dominguez (`BrokeniGS`)  
**Dominio:** Tablero → Tarea, adaptado a reportes ciudadanos  
**Checkpoint:** 03  
**Hito en curso:** 4 (ensayo y cierre)  
**Fecha:** 08/12/2026  
**Repositorio:** https://github.com/XxZoroxX10/tecnm-desarrollo-web/tree/main/proyecto_integrador

---

## 1. Hecho (con evidencia)

- [x] Hito 3 cerrado: SQLite + SQLAlchemy + Alembic, transacción con rollback, búsqueda parametrizada, CORS con lista blanca — evidencia: tag `v0.3-hito3`, 30/30 pruebas.
- [x] SPA en `frontend/` servida en `/`: login/registro, tableros con búsqueda, crear tablero, reportes del tablero seleccionado, crear reporte, eliminar con confirmación y mensajes para 401/403/422 — evidencia: `frontend/app.js`, prueba `test_spa_se_sirve_en_la_raiz`.
- [x] `/health` consulta la base (`SELECT 1`) y responde 503 si falla — evidencia: `test_health_consulta_la_base`.
- [x] Dockerfile (`python:3.12-slim`, usuario `appuser`, `HEALTHCHECK`) + `start.sh` (migra, siembra y arranca) + `.dockerignore` + `.env.example` con `ENTORNO` y `PORT`.
- [x] Flujo E2E de 7 pasos en `tests/test_e2e.py` y colección Newman en `e2e/coleccion_e2e.json`.

**Tag o commit actual:** `v0.3-hito3` + commits del Hito 4 en `main`  
**Pruebas en verde:** 34/34 (pytest) y 11/11 aserciones Newman contra el contenedor  
**OpenAPI:** `http://127.0.0.1:8000/docs` al levantar el proyecto

## 2. Siguiente

1. [x] Correr `pytest -q` completo (34) y la colección Newman contra el servidor.
2. [x] `docker build` y `docker run --env-file .env` en un Codespace limpio y recorrer la SPA dentro del contenedor.
3. [x] Ensayar la demo de 5 minutos con el guion del README (ambos integrantes hablan).
4. [x] Crear el tag `v1.0-final` sobre el commit de la demo.

**Fecha estimada de cierre:** sesión 40

## 3. Bloqueo

**Sin bloqueos por ahora.**

Riesgo de cierre: si Docker no está disponible en el equipo de la demo, se usa la opción local (`uvicorn`, mismo guion) y se graba un video de respaldo.

## 4. Demo de 3 minutos

1. Abrir `/health` (`{"status":"ok","db":"ok"}`) y la SPA en `/`.
2. Registrarse e iniciar sesión.
3. Crear el tablero "Colonia Centro".
4. Crear un reporte (bache) y ver cómo sube el contador del tablero.
5. Eliminar el reporte con confirmación: la lista se actualiza sin recargar.
6. En "Pruebas de seguridad (demo)": pedir tableros sin token (401) y abrir un tablero ajeno (403).

## 5. Evidencia de pruebas

Ensayo en un Codespace limpio (08/12/2026):

```text
$ pytest -q
..................................                                  [100%]
34 passed in 2.39s

$ docker run -d --name reporte -p 8000:8000 --env-file .env reporte-ciudadano
$ docker ps --format '{{.Status}}'      -> Up 8 seconds (healthy)
$ docker exec reporte whoami           -> appuser
$ curl -s localhost:8000/health        -> {"status":"ok","db":"ok","version":"1.0.0"}

$ npx newman run e2e/coleccion_e2e.json -e e2e/entorno_local.json
requests 11 · assertions 11 · failed 0

$ node prueba_spa.js   (Playwright contra la SPA dentro del contenedor)
OK inicio -> acceso:true app:false salir:false
OK registro + login -> demo_ui · user | aviso: Hola, demo_ui.
OK crear tablero -> Colonia Centro | tableros: 1
OK crear reporte -> reportes: 1 | contador: 1 rep.
CONFIRM: ¿Eliminar el reporte "Bache en avenida principal"? Esta acción no se puede deshacer.
OK eliminar -> reportes: 0 | contador: 0 rep. | url: http://localhost:8000/
OK 401 -> 401 No autenticado: la petición no llevó token. La API no sabe quién eres.
OK 403 -> 403 Sin permiso: la API sabe quién eres (token válido), pero el tablero 1 no es tuyo.
OK recargar -> app:true (token en sessionStorage)
OK salir -> acceso:true app:false
OK 422 -> No se pudo crear la cuenta: revisa los datos (422). • Usuario: ... • Contraseña: ...
```

El ensayo encontró un error: las vistas de acceso y aplicación se mostraban juntas porque `display: grid` anulaba el atributo `hidden`. Se corrigió con `[hidden] { display: none !important; }` y se volvió a probar.

## 6. Preguntas para el docente

- ¿La demo puede ser local con Docker o se requiere URL pública (Codespaces/Render)?
- ¿La colección Newman cuenta como evidencia E2E adicional o basta con `tests/test_e2e.py`?

## 7. Compromiso del equipo

- [x] Ambos revisaron este checkpoint.
- [x] El siguiente paso tiene responsable y fecha (sesión 40).
- [x] El repositorio está actualizado y el tag/commit es accesible.

**Firmas:** Pedro Pablo Pool Ché · Armando Chim Dominguez
