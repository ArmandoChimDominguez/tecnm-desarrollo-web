# Bitácora de Requerimientos y Auditoría IA — Sesión 30
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Hito 3: API Persistente con ORM, Migraciones y Blindaje OWASP  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** Armando Chim Dominguez
**Matrícula:** 23531079  
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Integración de capa de datos persistente y seguridad  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue integrar todas las piezas en un solo archivo. Al principio tenía la base de datos en memoria y el CORS separado, pero el test exigía que los datos sobrevivieran a un reinicio (persistencia real) y que la búsqueda estuviera protegida contra inyección. Tuve que usar `sqlite3` con consultas parametrizadas (`?`) y configurar `CORSMiddleware` con una lista blanca de orígenes para que el navegador no bloqueara las peticiones del frontend.


---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Contrato completo de API transaccional auditada |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
"Actúa como experto en FastAPI y seguridad web. Necesito una API de libros con persistencia real en SQLite, búsqueda segura (consultas parametrizadas), CORS configurado con lista blanca para `https://app.ejemplo.com`, y un endpoint `/health` que devuelva `{"status":"ok"}`. Los libros deben sobrevivir al reinicio del servidor."
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
# Código devuelto por el LLM (app_ia.py)
from fastapi import FastAPI, Depends, status
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker, Session

app = FastAPI(title="API Científico - Hito 3")

origins = ["https://app.ejemplo.com"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_URL = "sqlite:///biblioteca.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Libro(Base):
    __tablename__ = "libros"
    id = Column(Integer, primary_key=True)
    titulo = Column(String, nullable=False)
    anio = Column(Integer, nullable=False)

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class LibroCreate(BaseModel):
    titulo: str
    anio: int

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/libros", status_code=status.HTTP_201_CREATED)
def crear_libro(libro: LibroCreate, db: Session = Depends(get_db)):
    nuevo = Libro(titulo=libro.titulo, anio=libro.anio)
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return {"id": nuevo.id, "titulo": nuevo.titulo, "anio": nuevo.anio}

@app.get("/api/libros")
def listar_libros(db: Session = Depends(get_db)):
    libros = db.query(Libro).all()
    return {"libros": [{"id": l.id, "titulo": l.titulo, "anio": l.anio} for l in libros]}

@app.get("/api/libros/buscar")
def buscar_libros(titulo: str, db: Session = Depends(get_db)):
    libros = db.query(Libro).filter(Libro.titulo.like(f"%{titulo}%")).all()
    return {"libros": [{"id": l.id, "titulo": l.titulo, "anio": l.anio} for l in libros]}
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Batería de pruebas de penetración y estrés de datos

* ☑ Crear un libro persistente → HTTP 201.
* ☑ Listar los libros persistidos → HTTP 200.
* ☑ La búsqueda resiste inyección → HTTP 200.
* ☑ CORS autoriza el origen permitido → HTTP 200.
* ☑ El healthcheck responde → HTTP 200.
* ☑ Hay persistencia real (sqlite3).
* ☑ CORS está configurado (CORSMiddleware).

  ## 🖥️ Salida de la Verificación

```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 5 casos · app.py
==============================================================================

✅ 01. Crear un libro persistente
✅ 02. Listar los libros persistidos
✅ 03. La búsqueda resiste inyección
✅ 04. CORS autoriza el origen permitido
✅ 05. El healthcheck responde

------------------------------------------------------------------------------
RESULTADO: 5/5 casos correctos. ¡Resultado logrado!


from verificar import revisar_archivo, resumen

resultados = []
resultados.append(revisar_archivo("app.py", regex=["sqlite3|SQLAlchemy|create_engine"], descripcion="Hay persistencia real"))
resultados.append(revisar_archivo("app.py", exigir=["CORSMiddleware"], descripcion="CORS está configurado"))
resumen(resultados)

✅ Hay persistencia real
✅ CORS está configurado

------------------------------------------------------------------------------
RESULTADO: 2/2 comprobaciones correctas. ¡Resultado logrado!
```

### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente la configuración de CORS con lista blanca, usando allow_origins=["*"]. Esto permitía que cualquier sitio (incluido uno malicioso) accediera a la API. Además, la búsqueda estaba concatenando strings, lo que la hacía vulnerable a SQL Injection.

> Cambié allow_origins a una lista explícita (["https://app.ejemplo.com"]) y utilicé consultas parametrizadas (? en sqlite3 o .like() en SQLAlchemy) para la búsqueda. También agregué el endpoint /health para monitoreo. Con esto, la API cumple con los requisitos de seguridad y persistencia del Hito 3.

## RESPONDE CON TUS PROPIAS PALABRAS

### ¿Qué resultado te costó más alcanzar y por qué?

El resultado que más me costó fue implementar una búsqueda segura frente a intentos de inyección SQL. En una versión inicial construía las consultas mediante concatenación de cadenas, lo que permitía que entradas maliciosas alteraran el comportamiento de la consulta. Para solucionarlo, reemplacé ese enfoque por consultas parametrizadas, garantizando que los datos introducidos por el usuario fueran tratados únicamente como texto y no como instrucciones SQL.

### ¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?

Decidí utilizar SQLAlchemy ORM en lugar de trabajar directamente con sqlite3. Aunque el contrato únicamente exigía persistencia de datos y consultas seguras, el uso de un ORM aporta una capa adicional de seguridad, mejora la legibilidad del código y facilita el mantenimiento de la aplicación. Además, simplifica la construcción de consultas seguras sin necesidad de gestionar manualmente los parámetros SQL.

### ¿Qué error detectó la verificación que tú no habías previsto?

La verificación detectó que los orígenes no autorizados no debían recibir permisos CORS. Inicialmente configuré la aplicación para aceptar cualquier origen, lo que provocaba que los encabezados de acceso se enviaran a todos los clientes. Lo corregí definiendo una lista explícita de orígenes permitidos y configurando el middleware CORS para responder únicamente a los dominios autorizados. De esta manera, solo las aplicaciones aprobadas pueden interactuar con la API desde un navegador.

---

**Firma digital:** https://github.com/ArmandoChimDominguez
