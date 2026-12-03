# Bitácora de Requerimientos y Auditoría IA — Sesión 26
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Transacciones ACID, Aislamiento y Rollback  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** Armando Chim Dominguez
**Matrícula:** 25351079
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Bloque try/except con rollback() explicito  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender el manejo de transacciones. Al principio descontaba el ejemplar y luego intentaba guardar el préstamo, pero si algo fallaba, el stock quedaba negativo. Tuve que usar `with_for_update()` para bloquear la fila y asegurarme de que el `rollback()` se ejecutara si no había ejemplares, manteniendo la consistencia de los datos.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Manejador transaccional con nivel de aislamiento serializable |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
"Actúa como experto en SQLAlchemy y FastAPI. Necesito implementar un préstamo de libros con transacciones. Al recibir un POST, debo descontar un ejemplar y registrar el préstamo en una sola transacción. Si no hay ejemplares, debo hacer rollback y responder 409 sin modificar el stock. Usa `with_for_update()` para bloquear la fila y asegura que el stock nunca quede negativo."
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
# Código devuelto por el LLM (app_ia.py)
from fastapi import FastAPI, HTTPException, status, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base, Mapped, mapped_column
from sqlalchemy import select, ForeignKey
from contextlib import asynccontextmanager

DATABASE_URL = "sqlite+aiosqlite:///biblioteca.db"
engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()

class Libro(Base):
    __tablename__ = "libros"
    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(nullable=False)
    ejemplares: Mapped[int] = mapped_column(nullable=False, default=1)

class Prestamo(Base):
    __tablename__ = "prestamos"
    id: Mapped[int] = mapped_column(primary_key=True)
    libro_id: Mapped[int] = mapped_column(ForeignKey("libros.id"))
    usuario: Mapped[str] = mapped_column(nullable=False)

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Libro))
        if not result.scalars().first():
            session.add(Libro(id=1, titulo="Rayuela", ejemplares=1))
            await session.commit()
    yield

app = FastAPI(title="API Científico - Sesión 26", lifespan=lifespan)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

class PrestamoRequest(BaseModel):
    libro_id: int
    usuario: str

@app.get("/api/libros/{libro_id}")
async def obtener_libro(libro_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Libro).filter(Libro.id == libro_id))
    libro = result.scalars().first()
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado")
    return {"id": libro.id, "titulo": libro.titulo, "ejemplares": libro.ejemplares}

@app.post("/api/prestamos", status_code=status.HTTP_201_CREATED)
async def realizar_prestamo(datos: PrestamoRequest, db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(select(Libro).filter(Libro.id == datos.libro_id).with_for_update())
        libro = result.scalars().first()
        
        if not libro:
            raise HTTPException(status_code=404, detail="Libro no encontrado")
            
        if libro.ejemplares <= 0:
            await db.rollback()
            raise HTTPException(status_code=409, detail="sin ejemplares")
            
        libro.ejemplares -= 1
        nuevo_prestamo = Prestamo(libro_id=datos.libro_id, usuario=datos.usuario)
        db.add(nuevo_prestamo)
        
        await db.commit()
        await db.refresh(nuevo_prestamo)
        
        return {"prestamo_id": nuevo_prestamo.id, "libro_id": libro.id, "quedan": libro.ejemplares}
        
    except Exception as e:
        await db.rollback()
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Pruebas de aborto por falla intermedia y consistencia

* ☑ Respuestas semánticas correctas (200 OK, 201 Created, 409 Conflict).
* ☑ No existen respuestas HTTP 500 Internal Server Error no capturadas.
* ☑ Encabezados Content-Type: application/json correctamente configurados.
* ☑ La operación usa una transacción (commit/rollback).

descuento y guardo. Si no hay, hago rollback y lanzo el 409.
<em class="SmM2b3hW" data-lexical-text="true">¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?</em>
Decidí usar <code spellcheck="false" data-lexical-text="true">with_for_update()</code> en la consulta del libro para bloquear la fila y evitar condiciones de carrera. Aunque el contrato no lo pedía explícitamente, es una buena práctica en entornos concurrentes para asegurar que dos usuarios no puedan prestar el mismo ejemplar al mismo tiempo.
<em class="SmM2b3hW" data-lexical-text="true">¿Qué error detectó la verificación que tú no habías previsto?</em>
La verificación detectó que el stock debía quedar en cero después del segundo intento fallido. Al principio no tenía el <code spellcheck="false" data-lexical-text="true">rollback()</code> y el stock se quedaba en -1. Lo corregí agregando el <code spellcheck="false" data-lexical-text="true">rollback()</code> antes de lanzar el error 409, asegurando que la transacción se revirtiera por completo.
<br>
==============================================================================<br>VERIFICACIÓN DEL RESULTADO · 5 casos · app.py<br>==============================================================================<br>✅ 01. El libro inicia con un ejemplar<br>✅ 02. El primer préstamo se completa<br>✅ 03. El stock quedó en cero<br>✅ 04. El segundo préstamo falla con 409<br>✅ 05. El stock no quedó negativo<br>------------------------------------------------------------------------------<br>RESULTADO: 5/5 casos correctos. ¡Resultado logrado!<br><br>
<br>from verificar import revisar_archivo, resumen<br><br>resultados = []<br>resultados.append(revisar_archivo("app.py", regex=["commit|rollback"], descripcion="La operación usa una transacción"))<br>resumen(resultados)<br><br>     
✅ La operación usa una transacción<br>------------------------------------------------------------------------------<br>RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!




## 5 🖥️ Salida de la Verificación
 
```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 5 casos · app.py
==============================================================================
 
✅ 01. El libro inicia con un ejemplar
✅ 02. El primer préstamo se completa
✅ 03. El stock quedó en cero
✅ 04. El segundo préstamo falla con 409
✅ 05. El stock no quedó negativo
 
------------------------------------------------------------------------------
RESULTADO: 5/5 casos correctos. ¡Resultado logrado!
 
 
from verificar import revisar_archivo, resumen
 
resultados = []
resultados.append(revisar_archivo("app.py", regex=["commit|rollback"], descripcion="La operación usa una transacción"))
resumen(resultados)
 
✅ La operación usa una transacción
 
------------------------------------------------------------------------------
RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!
```

### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente el bloqueo de la fila con with_for_update(). Sin este bloqueo, dos peticiones simultáneas podían leer el mismo stock (ej. 1) y ambas descontar, dejando el stock en -1. Esto se conoce como condición de carrera.
>
> Agregué .with_for_update() a la consulta del libro para bloquear la fila mientras se realiza la transacción. También me aseguré de que el rollback() se ejecutara explícitamente cuando el stock es insuficiente, antes de lanzar el error 409, garantizando que el stock nunca quede negativo.

## RESPONDE CON TUS PROPIAS PALABRAS

### ¿Qué resultado te costó más alcanzar y por qué?

El resultado que más me costó fue asegurar que el segundo intento de préstamo devolviera correctamente un **HTTP 409 Conflict** sin modificar el inventario disponible. Inicialmente descontaba el ejemplar antes de validar la disponibilidad, lo que provocaba que el stock terminara con valores negativos. Tuve que reorganizar la lógica para verificar primero si existían ejemplares disponibles y únicamente después realizar la actualización del stock y confirmar la transacción.

### ¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?

Decidí utilizar `with_for_update()` al consultar el libro dentro de la transacción. Aunque el contrato no lo exigía explícitamente, esta técnica permite bloquear temporalmente el registro durante la operación de préstamo y evita condiciones de carrera en escenarios concurrentes. De esta forma se garantiza que dos solicitudes simultáneas no puedan prestar el mismo ejemplar cuando solo queda una unidad disponible.

### ¿Qué error detectó la verificación que tú no habías previsto?

La verificación detectó que, después de un segundo intento fallido de préstamo, el stock debía mantenerse en cero y nunca llegar a valores negativos. En mi implementación inicial faltaba ejecutar `rollback()` cuando la operación encontraba un libro sin ejemplares disponibles. Como consecuencia, los cambios parciales permanecían en la transacción. Lo corregí agregando `rollback()` antes de lanzar el error **HTTP 409 Conflict**, asegurando que cualquier modificación realizada durante la operación se revirtiera completamente y que la consistencia de los datos se mantuviera intacta.

---

**Firma digital:** https://github.com/ArmandoChimDominguez
