# Proyecto Integrador · Sistema de Reporte Ciudadano

**Curso:** Desarrollo de Aplicaciones Web (DAB-2201) · TecNM Cancún  
**Equipo:** Pedro Pablo Pool Ché (`XxZoroxX10`) y Armando Chim Dominguez (`BrokeniGS`)  
**Dominio:** Tablero → Tarea, adaptado a reportes ciudadanos (pendiente de confirmar con el docente)  
**Repositorio:** https://github.com/XxZoroxX10/tecnm-desarrollo-web/tree/main/proyecto_integrador (historial importado de [ArmandoChimDominguez/Proyecto-Integrador_ReporteCiudadano_DesarrolloWeb](https://github.com/ArmandoChimDominguez/Proyecto-Integrador_ReporteCiudadano_DesarrolloWeb))  
**Docente:** MCC. Iván Márquez Larios (`ijmarquezl`)

---

## 1. ¿Qué resuelve?

Los vecinos reportan problemas de su colonia (baches, alumbrado, basura) y les dan seguimiento hasta que se resuelven. Cada **tablero** agrupa los reportes de una zona y cada **tarea** es un reporte con categoría, ubicación y estado.

## 2. Alcance

- Entidad principal: `Tablero` (zona o colonia).
- Entidad secundaria: `Tarea` (reporte ciudadano), relación 1:N.
- Usuario: registro, login y rol `user`/`admin` (Hito 2).
- Interfaz: una SPA en `frontend/` servida en `/`, con login, lista, formularios y eliminar (Hito 4).
- Fuera de alcance: subir fotos, mapas, notificaciones y APIs externas.

## 3. Stack

- Backend: FastAPI + Pydantic v2
- Seguridad: bcrypt (hash de contraseñas) + PyJWT (HS256)
- Base de datos: SQLite (`proyecto.db`) desde el Hito 3; en memoria en los Hitos 1 y 2
- ORM / migraciones: SQLAlchemy 2.x + Alembic
- Frontend: HTML, CSS y JavaScript vanilla con `fetch` (sin frameworks ni build tools)
- Contenedor: Docker (`python:3.12-slim`, usuario sin privilegios)
- Pruebas: pytest + TestClient (httpx) y colección Postman/Newman para el E2E contra el servidor

## 4. Cómo ejecutarlo

### Opción A · Docker (recomendada para la demo)

```bash
cp .env.example .env            # edita JWT_SECRET_KEY y, si quieres datos de ejemplo, ADMIN_PASSWORD
docker build -t reporte-ciudadano .
docker run --rm -p 8000:8000 --env-file .env reporte-ciudadano
```

El contenedor aplica la migración (`alembic upgrade head`), crea el admin y 5 reportes de ejemplo si `ADMIN_PASSWORD` tiene valor, y arranca uvicorn en `0.0.0.0:8000` como el usuario `appuser` (no root). El `.env` nunca entra a la imagen (`.dockerignore`).

Con `--rm` la base se pierde al detener el contenedor. Para conservarla, usa un volumen:

```bash
docker run --rm -p 8000:8000 --env-file .env \
  -e DATABASE_URL=sqlite:////app/data/proyecto.db -v reporte-datos:/app/data reporte-ciudadano
```

### Opción B · Local con Python

```bash
python -m venv .venv
source .venv/bin/activate       # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # edita JWT_SECRET_KEY y ADMIN_PASSWORD (el .env no se sube)
alembic upgrade head            # crea las tablas en proyecto.db
python -m src.seed              # admin + tablero con 5 reportes de ejemplo
uvicorn src.main:app --reload --port 8000
```

Para revertir el esquema: `alembic downgrade base`.

Abre **http://127.0.0.1:8000/** (la SPA) o **http://127.0.0.1:8000/docs** (OpenAPI).

| Variable | Para qué | Si no se define |
| :--- | :--- | :--- |
| `ENTORNO` | `dev`, `test` o `prod` | `dev` (en `prod` la app no arranca sin una clave real) |
| `PORT` | Puerto de uvicorn (también en Docker) | 8000 |
| `JWT_SECRET_KEY` (o `SECRET_KEY`) | Firma de los tokens | En `dev` se genera una aleatoria al arrancar (los tokens dejan de servir al reiniciar) |
| `JWT_EXPIRA_MINUTOS` | Vigencia del token | 30 |
| `ADMIN_USUARIO` / `ADMIN_PASSWORD` | Administrador inicial (y datos de ejemplo en Docker) | No se crea ningún admin |
| `BCRYPT_COSTO` | Costo de bcrypt | 12 |
| `DATABASE_URL` | Conexión a la base | `sqlite:///./proyecto.db` |
| `CORS_ORIGENES` | Lista blanca de orígenes (separados por coma) | `http://127.0.0.1:8000,http://localhost:8000` |

### Estructura

```text
src/
├── main.py          # arma la app: CORS, routers, errores, /health, SPA y admin inicial
├── seed.py          # datos de ejemplo (python -m src.seed)
├── core/            # config, base de datos, seguridad (bcrypt + JWT) y dependencias
├── models/          # modelos ORM: Usuario, Tablero, Tarea
├── schemas/         # DTOs de entrada y salida (Pydantic)
├── repositories/    # acceso a datos con SQLAlchemy (no importa FastAPI)
├── services/        # reglas de negocio, propiedad y transacciones
└── routers/         # rutas HTTP: auth, reportes y páginas HTML
migrations/          # Alembic: versions/0001_esquema_inicial.py
frontend/            # SPA: index.html, styles.css y app.js (servida en / y /static)
e2e/                 # colección Postman/Newman del flujo E2E
Dockerfile, start.sh # imagen y arranque del contenedor
```

### Pruebas

```bash
pytest -q
```

Resultado esperado: **34 passed** (8 del Hito 1 + 10 del Hito 2 + 12 del Hito 3 + 4 del Hito 4, incluido el flujo E2E de `tests/test_e2e.py`). Las pruebas usan una base SQLite temporal creada con la migración de Alembic.

### Flujo E2E contra el servidor (Newman, opcional)

Con el servidor corriendo (local o Docker) y Node.js instalado:

```bash
npx newman run e2e/coleccion_e2e.json -e e2e/entorno_local.json
```

Recorre registro → login → crear tablero → crear tarea y listar → eliminar → 401 → 403 (11 peticiones, cada una con aserciones sobre el código y el JSON).

## 4.1 Demo (5 minutos)

| Tiempo | Qué se muestra | Dónde |
| :--- | :--- | :--- |
| 0:00–0:30 | El problema: vecinos que reportan baches, alumbrado y basura | — |
| 0:30–1:00 | `/health` (consulta la base) y `/docs` | Navegador |
| 1:00–2:00 | Registro e inicio de sesión | SPA |
| 2:00–3:00 | Crear un tablero (zona) y verlo en la lista | SPA |
| 3:00–3:40 | Crear un reporte y eliminarlo (con confirmación, sin recargar) | SPA |
| 3:40–4:20 | Provocar 401 y 403 desde "Pruebas de seguridad (demo)" y explicar la diferencia | SPA |
| 4:20–5:00 | `pytest -q` (34 passed), tag `v1.0-final` y cierre | Terminal / GitHub |

Ambos integrantes hablan al menos una vez.

## 5. Endpoints

| Método | Ruta | Acceso | Respuesta |
| :--- | :--- | :--- | :--- |
| GET | `/` | Público | SPA (HTML) |
| GET | `/health` | Público | 200 `{"status":"ok","db":"ok","version":"1.0.0"}` / 503 si la base no responde |
| POST | `/api/registro` | Público | 201 `{"id","usuario","rol":"user"}` / 409 / 422 |
| POST | `/api/token` | Público | 200 `{"access_token","token_type","expires_in"}` / 401 |
| GET | `/api/perfil` | Con token | 200 / 401 |
| GET | `/api/tableros` | Con token | 200 `{"tableros":[...]}`: un `user` ve los suyos; un `admin`, todos |
| POST | `/api/tableros` | Con token | 201 (el dueño es quien lo crea) / 422 |
| GET | `/api/tableros/buscar?texto=...` | Con token | 200 `{"tableros":[...]}` (consulta parametrizada) / 422 |
| GET | `/api/tableros/{id}/tareas?estado=pendiente` | Dueño o admin | 200 `{"tareas":[...]}` / 403 / 404 (`estado` opcional) |
| POST | `/api/tableros/{id}/tareas` | Dueño o admin | 201 (suma 1 a `total_tareas` en la misma transacción) / 403 / 404 / 422 |
| GET | `/api/tareas/{id}` | Dueño o admin | 200 / 403 / 404 |
| DELETE | `/api/tareas/{id}` | Dueño o admin | 204 (resta 1 a `total_tareas` en la misma transacción) / 403 / 404 |

Sin token o con token inválido → **401** con `WWW-Authenticate: Bearer`; con token pero sin permiso → **403**.  
Errores con sobre uniforme: `{"error": {"codigo": "...", "mensaje": "..."}}` (`NO_AUTENTICADO`, `SIN_PERMISO`, `RECURSO_NO_ENCONTRADO`, `METODO_NO_PERMITIDO`, `CONFLICTO`, `DATOS_INVALIDOS`, `ERROR_INTERNO` sin trazas). El 422 incluye `detalles: [{"campo","mensaje"}]` para que la SPA diga qué corregir.  
CORS: solo los orígenes de `CORS_ORIGENES` reciben `Access-Control-Allow-Origin`.

Ejemplo:

```bash
curl -X POST http://127.0.0.1:8000/api/registro -H "Content-Type: application/json" \
  -d '{"usuario":"ana","password":"secreta123"}'
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/token -H "Content-Type: application/json" \
  -d '{"usuario":"ana","password":"secreta123"}' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
curl -X POST http://127.0.0.1:8000/api/tableros -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"nombre":"Colonia Centro"}'
# 201 {"id":1,"nombre":"Colonia Centro","descripcion":null,"total_tareas":0,"usuario_id":1}
curl -G http://127.0.0.1:8000/api/tableros/buscar -H "Authorization: Bearer $TOKEN" \
  --data-urlencode "texto=' OR '1'='1"
# 200 {"tableros":[]}
```

## 6. Hitos y etiquetas

| Hito | Sesión | Tag | Estado |
| :--- | :---: | :--- | :--- |
| 1. Contrato y mock | 10 | `v0.1-hito1` | [x] Código y 8 pruebas |
| 2. Capas y seguridad | 20 | `v0.2-hito2` | [x] Capas, JWT, roles y 10 pruebas |
| 3. Persistencia y OWASP | 30 | `v0.3-hito3` | [x] SQLite, Alembic, transacción, SQLi/CORS y 12 pruebas |
| 4. Producto | 40 | `v1.0-final` | [x] SPA, Dockerfile, variables de entorno, E2E y demo |

## 7. Documentos

- [Propuesta](docs/propuesta.md)
- [Acuerdo de equipo](docs/equipo.md)
- [Decisiones por hito](docs/decisiones.md)
- [Checkpoint 1](docs/checkpoint-01.md)
- [Checkpoint 3](docs/checkpoint-03.md)

## 8. IA y autoría

- [x] Las consultas a IA están documentadas en `docs/decisiones.md`.
- [x] La interfaz (`templates/`) proviene de un proyecto previo del equipo y está declarada en `docs/decisiones.md`.
- [x] No hay secretos ni datos personales en el repositorio (`.env` y `*.db` están en `.gitignore`).
