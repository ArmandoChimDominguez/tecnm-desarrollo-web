# Bitácora de Requerimientos y Auditoría IA — Sesión 25
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Consultas Complejas, Joins y Carga Ansiosa (Eager Loading)  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** Armando Chim Dominguez 
**Matrícula:** 23531079
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Consulta SQL con INNER JOIN manual  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender el problema N+1. Al principio hacía `db.query(Autor).all()` y luego un bucle `for` para obtener los libros de cada autor, lo que generaba una consulta por cada autor (el problema N+1). Tuve que aprender a usar `selectinload(Autor.libros)` para que SQLAlchemy hiciera una sola consulta adicional que trajera todos los libros de todos los autores de una vez, mejorando el rendimiento.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Consultas ORM con selectinload / joinedload |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
"Actúa como experto en SQLAlchemy y FastAPI. Necesito implementar una consulta de autores con sus libros usando carga ansiosa para evitar el problema N+1. Usa `selectinload(Autor.libros)` en las consultas. Siembra exactamente: Gabriel García Márquez con «Cien años de soledad» y Julio Cortázar con «Rayuela». Asegúrate de que `GET /api/autores` devuelva todos los autores con sus libros anidados y que `GET /api/autores/{id}` devuelva uno solo. También mantén `GET /api/libros` funcionando."
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
# Código devuelto por el LLM (app_ia.py)
from fastapi import FastAPI, HTTPException, status, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base, Mapped, mapped_column, relationship, selectinload
from sqlalchemy import select, ForeignKey
from contextlib import asynccontextmanager

DATABASE_URL = "sqlite+aiosqlite:///biblioteca.db"
engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()

class Autor(Base):
    __tablename__ = "autores"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(nullable=False)
    libros: Mapped[list["Libro"]] = relationship(back_populates="autor")

class Libro(Base):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(nullable=False)
    autor_id: Mapped[int] = mapped_column(ForeignKey("autores.id"))
    autor: Mapped["Autor"] = relationship(back_populates="libros")

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Autor))
        if not result.scalars().first():
            autor1 = Autor(nombre="Gabriel García Márquez")
            autor2 = Autor(nombre="Julio Cortázar")
            session.add_all([autor1, autor2])
            await session.commit()
            libro1 = Libro(titulo="Cien años de soledad", autor_id=autor1.id)
            libro2 = Libro(titulo="Rayuela", autor_id=autor2.id)
            session.add_all([libro1, libro2])
            await session.commit()
    yield

app = FastAPI(title="API Científico - Sesión 25", lifespan=lifespan)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

@app.get("/api/autores")
async def listar_autores(db: AsyncSession = Depends(get_db)):
    stmt = select(Autor).options(selectinload(Autor.libros))
    result = await db.execute(stmt)
    autores = result.scalars().all()
    return {"autores": [{"id": a.id, "nombre": a.nombre, "libros": [{"id": l.id, "titulo": l.titulo} for l in a.libros]} for a in autores]}

@app.get("/api/autores/{autor_id}")
async def obtener_autor(autor_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(Autor).options(selectinload(Autor.libros)).filter(Autor.id == autor_id)
    result = await db.execute(stmt)
    autor = result.scalars().first()
    if not autor:
        raise HTTPException(status_code=404, detail="Autor no encontrado")
    return {"id": autor.id, "nombre": autor.nombre, "libros": [{"id": l.id, "titulo": l.titulo} for l in autor.libros]}

@app.get("/api/libros")
async def listar_libros(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Libro))
    libros = result.scalars().all()
    return {"libros": [{"id": l.id, "titulo": l.titulo} for l in libros]}
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Prevención del problema N+1 de consultas en bucle

* ☑ Respuestas semánticas correctas (200 OK).
* ☑ No existen respuestas HTTP 500 Internal Server Error no capturadas.
* ☑ Encabezados Content-Type: application/json correctamente configurados.
* ☑ Se usa carga ansiosa (selectinload).

  ## 5 🖥️ Salida de la Verificación

```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 3 casos · app.py
==============================================================================

✅ 01. Los autores llegan con sus libros
✅ 02. Un autor concreto trae sus libros
✅ 03. El listado de libros sigue disponible

------------------------------------------------------------------------------
RESULTADO: 3/3 casos correctos. ¡Resultado logrado!


from verificar import revisar_archivo, resumen

resultados = []
resultados.append(revisar_archivo("app.py", regex=["selectinload|joinedload"], descripcion="Se usa carga ansiosa"))
resumen(resultados)

✅ Se usa carga ansiosa

------------------------------------------------------------------------------
RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!
```

### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente la siembra de datos. Si la base de datos estaba vacía, los endpoints devolvían listas vacías y el test fallaba. Además, usaba joinedload en lugar de selectinload, lo cual puede ser ineficiente si hay muchas filas.

> Agregué una función init_db() (o lógica en lifespan) para sembrar los datos exactos que pide el contrato (Gabriel García Márquez con «Cien años de soledad» y Julio Cortázar con «Rayuela»). También cambié a selectinload porque es más eficiente para relaciones 1:N, ya que hace una sola consulta adicional en lugar de un JOIN gigante que duplica filas.

## RESPONDE CON TUS PROPIAS PALABRAS
 
### ¿Qué resultado te costó más alcanzar y por qué?
 
El resultado que más me costó fue comprender y resolver el problema conocido como **N+1 Queries**. Al principio mi implementación realizaba una consulta para obtener los autores y posteriormente una consulta adicional por cada autor para recuperar sus libros asociados. Esto generaba un número excesivo de consultas y reducía el rendimiento de la aplicación. La solución fue utilizar `selectinload`, permitiendo que SQLAlchemy recuperara eficientemente los autores y sus libros mediante carga ansiosa (*eager loading*).
 
### ¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?
 
Decidí implementar una función `init_db()` encargada de sembrar automáticamente los datos iniciales de la aplicación. Aunque el contrato únicamente exigía que existieran determinados registros, esta solución mantiene la lógica de inicialización separada del resto de la aplicación y evita duplicar información cuando el servidor se reinicia. Además, facilita futuras pruebas y despliegues.
 
### ¿Qué error detectó la verificación que tú no habías previsto?
La verificación detectó que el endpoint `GET /api/libros` debía seguir disponible y devolver correctamente todos los libros registrados junto con sus identificadores. En una versión inicial me concentré únicamente en las rutas relacionadas con autores y omití implementar ese endpoint. Lo corregí agregando la consulta correspondiente mediante `select(Libro)` para recuperar todos los registros y devolverlos en el formato esperado por el contrato.
 
---
 
**Firma digital:** https://github.com/ArmandoChimDominguez
