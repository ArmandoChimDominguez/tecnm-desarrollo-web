# Decisiones del proyecto

**Equipo:** Pedro Pablo Pool Ché y Armando Chim Dominguez  
**Dominio:** Tablero → Tarea, adaptado a reportes ciudadanos

> Una página por hito: el registro de las decisiones que explican **por qué** el proyecto es como es.

---

## Origen del proyecto

La interfaz (`templates/SITIO` y `templates/ADMIN`) y la primera versión de `src/main.py` provienen de un proyecto previo del equipo en otra materia. En este curso se adaptan al contrato del Proyecto Integrador. Para el Hito 4 la interfaz se reemplazará por una sola página en JavaScript vanilla.

---

## Hito 1 · Contrato y mock

**Fecha:** 18/11/2026  
**Tag:** `v0.1-hito1`

- **Qué construí:** API en memoria con tableros (zonas) y tareas (reportes), relación 1:N, DTOs de Pydantic, sobre de error uniforme y 8 pruebas con pytest.
- **Decisión de diseño:** los listados se envuelven en un objeto (`{"tableros": [...]}`) y `DELETE` responde 204 sin cuerpo, como pide el contrato. El manejador de errores conserva los encabezados para que el 405 lleve `Allow`.
- **Alternativa descartada:** devolver arreglos sueltos en la raíz; no permiten agregar paginación después sin romper a los clientes.
- **Trade-off aceptado:** el almacenamiento en memoria se pierde al reiniciar; se acepta hasta el Hito 3 (SQLite).
- **Uso de IA:** se usó un asistente de IA (Claude) para revisar el contrato contra la guía, proponer las correcciones y redactar las 8 pruebas; se ejecutaron en Google Colab con resultado 8/8 y el equipo las revisó.
- **Qué falta para el Hito 2:** separar en capas (`routers`, `services`, `repositories`, `schemas`, `core`), registro y login con JWT, roles `user`/`admin` y 10 pruebas.

---

## Hito 2 · Capas y seguridad

**Fecha:** 18/11/2026  
**Tag:** `v0.2-hito2`

### Cómo separé las capas

| Capa | Archivos | Responsabilidad |
| :--- | :--- | :--- |
| Routers | `src/routers/auth.py`, `reportes.py`, `paginas.py` | Reciben HTTP, validan con los DTOs y llaman al servicio. No saben cómo se guardan los datos. |
| Servicios | `src/services/auth_service.py`, `reportes_service.py` | Reglas de negocio: registro, login, quién puede ver o borrar qué. Lanzan errores del dominio (`NoEncontrado`, `SinPermiso`, `Conflicto`), no `HTTPException`. |
| Repositorios | `src/repositories/memoria.py` | Guardan y buscan entidades. No importan FastAPI. Devuelven copias para que nadie modifique los datos por fuera. |
| Esquemas | `src/schemas/` | DTOs de entrada (`extra="forbid"`) y de salida. `UsuarioPublico` no tiene campo de contraseña. |
| Core | `src/core/config.py`, `security.py`, `dependencies.py` | Configuración desde el entorno, bcrypt + JWT y las dependencias de FastAPI. |

`main.py` solo arma la aplicación y traduce los errores del dominio a 401/403/404/409 con el sobre de error del proyecto.

### Dónde vive la seguridad

- **Contraseñas:** `core/security.py` guarda solo el hash bcrypt (costo 12). El DTO rechaza contraseñas de más de 72 bytes, que es el límite de bcrypt.
- **Login:** si el usuario no existe se compara contra un hash señuelo, para que la respuesta tarde lo mismo y no revele qué usuarios existen.
- **Token:** JWT HS256 con `sub` (id del usuario), `rol`, `iat` y `exp`. Se decodifica con el algoritmo fijo y exigiendo `exp`, `sub` y `rol`; cualquier token alterado o vencido es 401, nunca 500.
- **Autenticación (401):** dependencia `usuario_actual` con `HTTPBearer(auto_error=False)`, para que la falta de token sea 401 y no 403. El rol se toma del repositorio, no solo del token, así que un cambio de rol se aplica de inmediato.
- **Autorización (403):** en `ReportesService`: un `user` solo usa sus tableros y las tareas de esos tableros; un `admin` puede todo. Además está disponible `requiere_rol(...)` para rutas exclusivas de un rol.
- **Registro:** el rol de un usuario nuevo siempre es `user`; no se puede pedir `admin`.
- **Admin inicial:** solo se crea si se define `ADMIN_PASSWORD` en el entorno; no hay contraseñas en el código.

### Qué dependencia inyecté y por qué

- `get_repo_usuarios`, `get_repo_tableros` y `get_repo_tareas` (con `lru_cache`, una instancia por proceso) → `get_auth_service` y `get_reportes_service` → los endpoints los reciben con `Depends`.
- **Por qué:** las pruebas (`tests/conftest.py`) reemplazan los repositorios con `app.dependency_overrides` y cada prueba arranca con datos limpios **sin tocar ningún endpoint**. En el Hito 3 el repositorio en memoria se cambió por uno con SQLAlchemy con los mismos métodos.

### Decisión, alternativa y trade-off

- **Decisión:** la regla de propiedad ("solo el dueño o un admin") vive en el servicio, no en el router, para que cualquier ruta nueva la respete.
- **Alternativa descartada:** poner el rol solo en el token y confiar en él. Era más simple, pero un usuario al que le quitan el rol seguiría con permisos hasta que su token expire.
- **Trade-off aceptado:** los usuarios siguen en memoria; al reiniciar hay que registrarse otra vez. Se resuelve en el Hito 3.
- **Cambio de contrato respecto al Hito 1:** todas las rutas `/api/tableros` y `/api/tareas` ahora exigen token, y el dueño de un tablero es el usuario autenticado (antes era `usuario_id = 1` fijo).

### Pruebas

18 en verde: las 8 del contrato del Hito 1 (ahora con token) y las 10 del Hito 2 en `tests/test_seguridad.py` (registro, duplicado 409, login correcto e incorrecto, perfil con token, sin token 401, token alterado 401, el dueño borra 204, otro usuario 403 y el admin lista todos). Se ejecutaron en Google Colab: `18 passed`.

### Uso de IA

Se usó un asistente de IA (Claude) para proponer la separación en capas, el manejo de errores del dominio y las pruebas, a partir de lo practicado en los laboratorios 15–20. El equipo revisó el código, y las pruebas se ejecutaron y pasaron antes de crear el tag.

### Qué falta para el Hito 3

Persistencia con SQLite + SQLAlchemy (repositorio con los mismos métodos), migraciones con Alembic y la revisión OWASP.

---

## Hito 3 · Persistencia y OWASP

**Fecha:** 02/12/2026  
**Tag:** `v0.3-hito3`

### Integración del repositorio

El proyecto vivía en `ArmandoChimDominguez/Proyecto-Integrador_ReporteCiudadano_DesarrolloWeb`. Se fusionó dentro de `proyecto_integrador/` de este repositorio con `git merge --allow-unrelated-histories`, así que los commits de los Hitos 1 y 2 (y sus autores) se conservan en el historial. En los conflictos se quedaron las versiones llenas del equipo (`README.md`, `decisiones.md`, `equipo.md`) y se mantuvieron las plantillas del curso (`GUIA.md`, `hito-N.md`, `rubrica.md`).

### Esquema elegido

```text
usuarios (id PK, usuario UNIQUE, password_hash, rol CHECK user|admin)
   1 ── N
tableros (id PK, nombre, descripcion, total_tareas CHECK >= 0, usuario_id FK -> usuarios.id)
   1 ── N
tareas   (id PK, tablero_id FK -> tableros.id, titulo, descripcion,
          categoria CHECK baches|alumbrado|basura, estado CHECK pendiente|en_progreso|resuelta, ubicacion)
```

- **SQLite** en desarrollo (`DATABASE_URL=sqlite:///./proyecto.db`); las llaves foráneas se activan con `PRAGMA foreign_keys=ON` en cada conexión.
- **Migración versionada** `migrations/versions/0001_esquema_inicial.py`: `alembic upgrade head` crea las tres tablas con sus índices y restricciones; `alembic downgrade base` las elimina en orden inverso (primero `tareas`), sin dejar tablas huérfanas. No se usa `create_all`.
- Las restricciones `CHECK` repiten en la base las reglas de los DTOs: si alguien escribe directo en la base, tampoco puede guardar una categoría o un estado inválidos.
- Los repositorios del Hito 2 se reemplazaron por `src/repositories/sql.py` **con los mismos métodos**; servicios y routers solo cambiaron para recibir la sesión. Se eliminó `memoria.py`.

### Operación transaccional y por qué

**Crear una tarea y actualizar el contador `total_tareas` de su tablero** (y al eliminar, restar 1). Se eligió porque es la operación compuesta natural del dominio: el tablero muestra cuántos reportes tiene la zona y ese número no puede quedar desfasado.

- `core/database.py` define `transaccion(db)`: `commit` si todo salió bien; `rollback` y se relanza el error si algo falló.
- Los repositorios **no hacen commit** (solo `flush` para obtener el id); el servicio decide dónde empieza y termina la transacción.
- El contador se actualiza con `UPDATE tableros SET total_tareas = total_tareas + 1`, que es atómico en la base (no se lee y se vuelve a escribir desde Python).
- **Prueba de rollback (`test_11`)**: se fuerza un error en el paso 2 (actualizar el contador); la API responde 500 sin trazas y en la base no queda la tarea del paso 1 ni el contador cambia.

### Cómo se protege la búsqueda

`GET /api/tableros/buscar?texto=...` busca en nombre y descripción:

- Se construye con expresiones de SQLAlchemy (`Tablero.nombre.ilike(patron, escape="\\")`). El texto del usuario viaja como **parámetro ligado** (`LIKE ?`), nunca concatenado en el SQL. Por eso `' OR '1'='1` se busca literalmente y devuelve `[]`.
- Además se **escapan los comodines** `%` y `_`: buscar `%` no devuelve toda la tabla.
- La búsqueda respeta la propiedad: un `user` solo busca en sus tableros; un `admin`, en todos.
- `texto` se valida (1 a 60 caracteres) → 422 si no cumple.

### Otras medidas OWASP

- **CORS con lista blanca** (`CORS_ORIGENES`, nunca `*`; si alguien pone `*` se ignora). Métodos y cabeceras limitados; `allow_credentials=False` porque usamos Bearer. Un origen ajeno recibe 400 en el preflight y nunca la cabecera `Access-Control-Allow-Origin` (`test_12`).
- **Errores sin trazas:** un manejador para cualquier excepción no prevista registra el detalle en el servidor y responde `{"error":{"codigo":"ERROR_INTERNO",...}}`.
- **Secretos:** `.env` y `*.db` están en `.gitignore`; `.env.example` documenta las variables. En la base solo se guarda el hash bcrypt.
- **Registro concurrente:** la restricción `UNIQUE` de `usuarios.usuario` es la última defensa; si se viola, se responde 409, no 500.

### Seed

`python -m src.seed` crea el administrador (con `ADMIN_PASSWORD` del entorno) y un tablero de ejemplo con 5 reportes ficticios, usando el mismo servicio de la API (así también se actualiza el contador). Es idempotente.

### Decisión, alternativa y trade-off

- **Decisión:** la sesión se abre por petición (`get_db`) y se comparte entre repositorios y servicios; la transacción la controla el servicio.
- **Alternativa descartada:** hacer `commit` dentro de cada método del repositorio. Era más simple, pero impedía agrupar "insertar tarea + actualizar contador" en una sola transacción.
- **Trade-off aceptado:** el contador `total_tareas` es un dato derivado (se podría calcular con `COUNT`). Se guardó para tener una operación compuesta real y demostrable; la transacción garantiza que no se desincronice.
- **Cambio de contrato:** `TableroResponse` ahora incluye `total_tareas`; se agregaron `GET /api/tableros/buscar` y el filtro opcional `?estado=` en la lista de tareas.

### Pruebas

`tests/conftest.py` crea para cada prueba una base SQLite temporal **con la migración de Alembic** y reemplaza `get_db` con `app.dependency_overrides`. Las 18 pruebas de los Hitos 1 y 2 se conservan y ahora corren contra la base. `tests/test_hito3.py` agrega las doce del hito:

| # | Caso | Resultado |
| :---: | :--- | :--- |
| 1 | Crear tablero | 201 y fila en la base |
| 2 | Listar tableros | 200 |
| 3 | Crear tarea bajo el tablero | 201 y contador en 1 |
| 4 | Tablero inexistente | 404 |
| 5 | Tarea inválida | 422 y nada guardado |
| 6 | Eliminar tarea | 204, fila borrada y contador en 0 |
| 7 | Consultar eliminada | 404 |
| 8 | Persistencia tras reinicio (motor nuevo sobre el mismo archivo) | 200 con el dato y el usuario |
| 9 | Búsqueda normal | 200 con resultados |
| 10 | `' OR '1'='1`, `%`, `_` y `DROP TABLE` | 200 con `[]` y tabla intacta |
| 11 | Rollback de tarea + contador | sin cambios parciales |
| 12 | CORS permitido y rechazado | cabecera solo en el origen válido |

Resultado esperado: `pytest -q` → **30 passed**.

### Uso de IA

Se usó un asistente de IA (Claude) para fusionar el repositorio conservando el historial, proponer el esquema, la migración, los repositorios con SQLAlchemy, la transacción y las doce pruebas, a partir de lo practicado en los laboratorios 21–30. El equipo revisó el código y ejecutó la suite antes de crear el tag.

### Qué falta para el Hito 4

SPA en `frontend/` (login, lista, formulario y eliminar) consumiendo la API, Dockerfile, demo reproducible y flujo E2E. Preparar el checkpoint de la sesión 35.

---

## Hito 4 · Producto y demo final

**Fecha:** 08/12/2026  
**Tag:** `v1.0-final`

### Qué se construyó

- **SPA** en `frontend/` (`index.html`, `styles.css`, `app.js`), servida por la misma API en `GET /` y `/static/*`. Una sola página con dos vistas (acceso y aplicación):
  - Login y registro (el registro inicia sesión automáticamente).
  - Lista de tableros (zonas) con búsqueda, formulario para crear un tablero.
  - Al seleccionar un tablero: sus reportes con filtro por estado, formulario para crear un reporte y botón **Eliminar** con `confirm()`.
  - Mensajes claros para 401 (vuelve al login), 403, 422 (dice qué campo corregir), 404 y 409.
  - Sección "Pruebas de seguridad (demo)" para provocar un 401 y un 403 en vivo.
- **Dockerfile** con `python:3.12-slim`, dependencias antes que el código, usuario `appuser` (uid 10001), `HEALTHCHECK` contra `/health` y `start.sh` que migra, siembra (si hay `ADMIN_PASSWORD`) y hace `exec uvicorn --host 0.0.0.0`.
- **Variables de entorno**: se agregaron `ENTORNO` y `PORT`; `SECRET_KEY` se acepta como alias de `JWT_SECRET_KEY`. En `ENTORNO=prod` la app no arranca sin una clave real.
- **`/health`** ahora hace `SELECT 1` y responde `{"status","db","version"}`; si la base no responde, 503.
- **422 con detalles**: `{"error":{"codigo":"DATOS_INVALIDOS","mensaje":...,"detalles":[{"campo","mensaje"}]}}`, sin repetir el valor enviado.
- **E2E**: `tests/test_e2e.py` recorre los 7 pasos del flujo mínimo contra la API con SQLite real, y `e2e/coleccion_e2e.json` hace lo mismo con Newman contra el servidor corriendo (local o Docker).

### Decisiones

- **Mismo origen para SPA y API.** La SPA se sirve desde FastAPI, así que no depende de CORS (que sigue con lista blanca para otros clientes) y el despliegue es un solo contenedor.
- **Token en `sessionStorage`**, no en `localStorage`: sobrevive a un recargo de la página pero se borra al cerrar la pestaña. El riesgo que queda es XSS (un script inyectado podría leerlo); por eso **todo** se pinta con `textContent`, nunca con `innerHTML` a partir de datos del usuario. La alternativa más fuerte (cookie `HttpOnly` + CSRF, sesión 29) se dejó fuera por alcance.
- **Estado + render** (sesión 35): las acciones cambian el estado y vuelven a pintar; nada se borra del DOM a mano. Eliminar un reporte actualiza la lista y el contador del tablero sin recargar.
- **Una sola función `pedir()`** (sesión 34): agrega el token, revisa `respuesta.ok` (fetch no falla con 4xx/5xx) y convierte el sobre de error en un `ErrorApi` con `status`, `codigo` y `detalles`.
- **La portada original** (`templates/SITIO/index.html`) se movió de `/` a `/sitio`; el resto de las vistas del proyecto previo siguen en sus rutas.

### Qué aprendí al integrar el frontend

Que el backend "correcto" no basta: la SPA obligó a mejorar el contrato. El 422 genérico del Hito 1 no le servía al usuario, así que se agregaron los `detalles` por campo. También quedó clara la diferencia entre 401 y 403 desde el lado del cliente: el 401 se resuelve volviendo a iniciar sesión; el 403 no, porque el usuario sí está identificado pero el recurso no es suyo.

### Qué problema de despliegue resolví

1. **El contenedor no podía crear la base.** `WORKDIR /app` lo crea root; con `USER appuser`, SQLite no podía escribir `proyecto.db` ni su diario. Se resolvió con `chown appuser:appuser /app /app/data`.
2. **`start.sh` y Windows.** Al clonar en Windows, Git puede convertir los saltos de línea a CRLF y Linux falla con `/usr/bin/env: 'sh\r'`. Se agregó `.gitattributes` con `*.sh text eol=lf`.
3. **Las dos vistas se veían juntas.** En el ensayo dentro del contenedor, el login y la aplicación aparecían a la vez: `display: grid` en `.app` anulaba el atributo `hidden`. Se agregó `[hidden] { display: none !important; }`. Lo detectó la prueba con Playwright, no pytest: las pruebas de la API no ven el CSS.
4. **La migración en el arranque.** El contenedor aplica `alembic upgrade head` antes de levantar uvicorn, así una base nueva (o un volumen vacío) siempre tiene el esquema.

### Qué haría con una semana más (sin implementarlo)

- Editar el estado de un reporte desde la SPA (`PATCH /api/tareas/{id}`) para seguir el flujo pendiente → en progreso → resuelta.
- Cookie `HttpOnly` + token CSRF en lugar de `sessionStorage`.
- PostgreSQL en Docker Compose y despliegue en Render con la URL pública.
- Convertir la prueba de la SPA con Playwright (usada en el ensayo) en parte de la suite y correrla en CI.

### Pruebas

`pytest -q` → **34 passed** (8 + 10 + 12 + 4). Las cuatro nuevas, en `tests/test_e2e.py`: el flujo E2E de 7 pasos, la SPA servida en `/`, `/health` con base de datos y el 422 con detalles.

### Uso de IA

Se usó un asistente de IA (Claude) para proponer la SPA, el Dockerfile, el `start.sh`, el flujo E2E y esta documentación, a partir de lo practicado en los laboratorios 31–40. El equipo revisó el código, ejecutó las pruebas y ensayó la demo antes de crear el tag.
