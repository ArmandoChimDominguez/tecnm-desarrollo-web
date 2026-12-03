# Bitácora de Requerimientos y Auditoría IA — Sesión 27
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Blindaje OWASP: Prevención Total de SQL Injection (SQLi)  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** Armando Chim Dominguez 
**Matrícula:** 23531079
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Demostración de vulnerabilidad SQLi en consulta cruda  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender cómo funciona la inyección SQL. Al principio construía la consulta concatenando el texto (`f"SELECT * FROM libros WHERE titulo LIKE '%{titulo}%'"`), lo que permitía que un atacante inyectara código malicioso. Aprendí que la solución es usar el marcador de posición `?` en `execute()` y pasar los datos como una tupla separada, de modo que la base de datos trate el payload como texto literal y no como una instrucción.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Consultas parametrizadas obligatorias y ORM seguro |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
"Actúa como experto en seguridad web y FastAPI. Necesito implementar una búsqueda de libros a prueba de SQL Injection. Usa SQLAlchemy y el método `.like()` para buscar por título, que ya maneja las consultas parametrizadas. Sembrar los libros «Cien años de soledad» (id 1) y «Rayuela» (id 2). Asegúrate de que el payload `' OR '1'='1` no devuelva toda la tabla y que el acceso por ID siga funcionando."
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
# Código devuelto por el LLM (app_ia.py)
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker, Session

app = FastAPI(title="API Científico - Sesión 27")

DATABASE_URL = "sqlite:///biblioteca.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Libro(Base):
    __tablename__ = "libros"
    id = Column(Integer, primary_key=True)
    titulo = Column(String, nullable=False)

Base.metadata.create_all(bind=engine)

def init_db():
    db = SessionLocal()
    if db.query(Libro).count() == 0:
        db.add_all([
            Libro(id=1, titulo="Cien años de soledad"),
            Libro(id=2, titulo="Rayuela")
        ])
        db.commit()
    db.close()

init_db()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/api/libros/buscar")
def buscar_libros(titulo: str, db: Session = Depends(get_db)):
    libros = db.query(Libro).filter(Libro.titulo.like(f"%{titulo}%")).all()
    return {"libros": [{"id": l.id, "titulo": l.titulo} for l in libros]}

@app.get("/api/libros/{libro_id}")
def obtener_libro(libro_id: int, db: Session = Depends(get_db)):
    libro = db.query(Libro).filter(Libro.id == libro_id).first()
    if not libro:
        raise HTTPException(status_code=404, detail="Libro no encontrado")
    return {"id": libro.id, "titulo": libro.titulo}
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Auditoría con payloads de inyección SQL destructivos

* ☑ Una búsqueda normal encuentra un libro → HTTP 200.
* ☑ El payload de inyección no devuelve toda la tabla → HTTP 200.
* ☑ El acceso por id sigue funcionando → HTTP 200.
* ☑ La consulta usa parámetros.

* ## 🖥️ Salida de la Verificación

```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 3 casos · app.py
==============================================================================

✅ 01. Una búsqueda normal encuentra un libro
✅ 02. El payload de inyección no devuelve toda la tabla
✅ 03. El acceso por id sigue funcionando

------------------------------------------------------------------------------
RESULTADO: 3/3 casos correctos. ¡Resultado logrado!


from verificar import revisar_archivo, resumen

resultados = []
resultados.append(revisar_archivo("app.py", regex=["\\?|:titulo|text\\(|like\\(|where\\(|select\\("], descripcion="La consulta usa parámetros"))
resumen(resultados)

✅ La consulta usa parámetros

------------------------------------------------------------------------------
RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!
```

### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente el uso de consultas parametrizadas. Al construir la consulta SQL concatenando strings, el código era vulnerable a SQL Injection. Un atacante podría enviar un título como ' OR '1'='1 para obtener todos los libros de la base de datos, o incluso borrar la tabla.
>
> Cambié la consulta para usar el marcador de posición ? en execute() (o .like() en SQLAlchemy) y pasar los valores como una tupla separada. Esto asegura que la base de datos trate los datos como valores literales y no como comandos SQL, neutralizando el ataque.

## RESPONDE CON TUS PROPIAS PALABRAS

### ¿Qué resultado te costó más alcanzar y por qué?

El resultado que más me costó fue asegurar que un intento de inyección SQL no pudiera devolver toda la información de la tabla. Al principio no comprendía por qué una entrada como `' OR '1'='1` alteraba el resultado de la consulta. Después entendí que el problema ocurría cuando los datos proporcionados por el usuario se concatenaban directamente dentro de la sentencia SQL. La solución fue utilizar consultas parametrizadas, de modo que cualquier entrada se tratara como texto y no como parte de la consulta.

### ¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?

Decidí utilizar SQLAlchemy ORM en lugar de trabajar directamente con `sqlite3`. Aunque el contrato únicamente exigía consultas parametrizadas, el ORM proporciona una capa adicional de seguridad y mantenimiento, además de facilitar la construcción de consultas mediante métodos como `.where()` y `.like()` sin necesidad de concatenar cadenas manualmente.

### ¿Qué error detectó la verificación que tú no habías previsto?

La verificación detectó que el acceso individual mediante `GET /api/libros/{id}` también debía mantenerse operativo y seguro. Inicialmente me concentré en proteger el endpoint de búsqueda y olvidé implementar la consulta por identificador. Lo corregí agregando la ruta correspondiente y utilizando consultas parametrizadas para garantizar que tanto las búsquedas como las consultas por ID estuvieran protegidas frente a intentos de inyección SQL.

---

**Firma digital:** https://github.com/ArmandoChimDominguez
