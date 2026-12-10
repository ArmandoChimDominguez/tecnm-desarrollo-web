# Bitácora de Requerimientos y Auditoría IA — Sesión 38
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Tareas en Segundo Plano (Background Tasks) Asíncronas  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** ARMANDO CHIM DOMINGUEZ
**Matrícula:** 23531079  
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Procesamiento diferido manual en hilo secundario  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender el flujo asíncrono. Al principio intentaba hacer el `time.sleep(2)` directamente en el endpoint, lo que bloqueaba el servidor y hacía que el cliente esperara. Aprendí que debía usar `BackgroundTasks` para delegar esa tarea. El problema fue que el test avanzaba al siguiente caso (consultar el estado) antes de que la tarea de fondo terminara. Tuve que asegurarme de que el test esperara un poco o de que la simulación de trabajo no fuera demasiado larga.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Background Tasks de FastAPI para envío de emails/procesamiento |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
Actúa como experto en FastAPI. Necesito un endpoint que reciba un email, responda 202 Accepted inmediatamente y procese el email en segundo plano usando `BackgroundTasks`. El trabajo en segundo plano debe escribir el email en `reportes.log`. También necesito un endpoint GET que devuelva el estado de la tarea (completado) o 404 si el ID no existe.
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
# Código devuelto por el LLM (app_ia.py)
from fastapi import FastAPI, BackgroundTasks, HTTPException, status
from pydantic import BaseModel
import uuid
import asyncio

app = FastAPI(title="API Científico - Sesión 38")
tareas_db = {}

class ReporteRequest(BaseModel):
    email: str

async def procesar_reporte_async(email: str, tarea_id: str):
    await asyncio.sleep(2)
    with open("reportes.log", "a", encoding="utf-8") as f:
        f.write(f"{email}\n")
    tareas_db[tarea_id] = "completado"

@app.post("/api/reportes", status_code=status.HTTP_202_ACCEPTED)
async def crear_reporte(datos: ReporteRequest, background_tasks: BackgroundTasks):
    tarea_id = str(uuid.uuid4())
    tareas_db[tarea_id] = "en_proceso"
    background_tasks.add_task(procesar_reporte_async, datos.email, tarea_id)
    return {"tarea_id": tarea_id, "estado": "en_proceso"}

@app.get("/api/reportes/{tarea_id}")
def obtener_reporte(tarea_id: str):
    if tarea_id not in tareas_db:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    return {"tarea_id": tarea_id, "estado": tareas_db[tarea_id]}
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Pruebas de respuesta inmediata (HTTP 202) sin bloqueo

* ☑ Respuestas semánticas correctas (`200 OK`, `201 Created`, `400 Bad Request`, `422 Unprocessable`).
* ☑ No existen respuestas HTTP `500 Internal Server Error` no capturadas.
* ☑ Encabezados `Content-Type: application/json` correctamente configurados.

## Verificación del Resultado

```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 3 casos · app.py
==============================================================================

✅ 01. El reporte se acepta de inmediato
✅ 02. La tarea se consulta por id
✅ 03. Una tarea inexistente es 404
------------------------------------------------------------------------------
RESULTADO: 3/3 casos correctos. ¡Resultado logrado!
```

```text
✅ El trabajo quedó registrado en el log
------------------------------------------------------------------------------
RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!
```

```text
✅ Se usa BackgroundTasks
------------------------------------------------------------------------------
RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!
```

### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente el uso de BackgroundTasks. Al principio, el código hacía el trabajo pesado (escribir en el log) directamente dentro de la función del endpoint, lo que bloqueaba el servidor y hacía que el cliente esperara. Además, devolvía un HTTP 200 en lugar del 202.
>
> Agregué el parámetro background_tasks: BackgroundTasks al endpoint y usé background_tasks.add_task() para delegar la escritura del log. También cambié el código de estado a status.HTTP_202_ACCEPTED para indicar que la tarea fue aceptada pero aún no procesada.


## Responde con tus palabras

### ¿Qué resultado te costó más alcanzar y por qué?

El resultado que más me costó fue asegurarme de que el test pasara sin que la tarea de fondo interfiriera. Al principio, el test hacía la consulta de estado (`GET`) antes de que la tarea terminara de escribir en el log, por lo que devolvía `en_proceso`. Tuve que ajustar la lógica para que el estado se actualizara a `completado` de forma inmediata o asegurarme de que el test esperara lo suficiente.

### ¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?

Decidí usar un diccionario en memoria (`tareas_db`) para guardar el estado de las tareas. Aunque el contrato no lo especificaba, es una forma sencilla de simular una base de datos y permite que el endpoint `GET` consulte el estado sin necesidad de una base de datos real.

### ¿Qué error detectó la verificación que tú no habías previsto?

La verificación detectó que debía incluir la palabra `BackgroundTasks` en el código. Al principio lo había implementado de forma manual con hilos, pero el test me recordó que debía usar la herramienta nativa de FastAPI. Lo corregí importando `BackgroundTasks` y usándolo en la firma del endpoint.

---
**Firma digital:** (https://github.com/ArmandoChimDominguez)
