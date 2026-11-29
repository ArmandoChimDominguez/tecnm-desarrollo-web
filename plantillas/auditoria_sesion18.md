# Bitácora de Requerimientos y Auditoría IA — Sesión 18
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Rate Limiting, Throttling y Prevención de Abuso  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** Armando Chim Dominguez
**Matrícula:** 23531079
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Contador manual de peticiones por IP en memoria  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender cómo manejar las ventanas de tiempo. Al principio intenté usar un simple contador, pero me di cuenta de que debía limpiar los registros antiguos para que el contador se reiniciara después de 60 segundos. Tuve que usar un diccionario con listas de timestamps (`time.time()`) para guardar cada petición y luego filtrar las que ya habían expirado antes de decidir si bloqueaba al cliente con un 429.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Rate Limiter deslizante con encabezados Retry-After |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
"Actúa como experto en seguridad web y FastAPI. Necesito implementar un Rate Limiting básico. Crea un endpoint `/api/recurso` que permita solo 3 peticiones por minuto por dirección IP. Si el cliente excede el límite, devuelve un HTTP 429 Too Many Requests con el header `Retry-After: 60` y un JSON con `{"error": "límite de peticiones alcanzado"}`. Usa `collections.deque` para mantener un historial eficiente de las peticiones."
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
# Código devuelto por el LLM
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from collections import deque
import time

app = FastAPI(title="API Científico - Sesión 18")

historial = {}
LIMITE = 3
VENTANA = 60

@app.get("/api/recurso")
def obtener_recurso(request: Request):
    cliente = request.client.host if request.client else "desconocido"
    ahora = time.time()

    if cliente not in historial:
        historial[cliente] = deque()

    # Eliminamos las peticiones que ya expiraron
    while historial[cliente] and (ahora - historial[cliente][0] > VENTANA):
        historial[cliente].popleft()

    # Verificamos el límite
    if len(historial[cliente]) >= LIMITE:
        return JSONResponse(
            status_code=429,
            content={"error": "límite de peticiones alcanzado"},
            headers={"Retry-After": str(VENTANA)}
        )

    # Registramos la nueva petición
    historial[cliente].append(ahora)
    return {"status": "success", "mensaje": "Recurso obtenido"}
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Pruebas de ráfaga masiva y bloqueo temporal (HTTP 429)

* ☑ Respuestas semánticas correctas (`200 OK`, `201 Created`, `400 Bad Request`, `422 Unprocessable`).
* ☑ No existen respuestas HTTP `500 Internal Server Error` no capturadas.
* ☑ Encabezados `Content-Type: application/json` correctamente configurados.

## 5 🖥️ Salida de la Verificación

```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 4 casos · app.py
==============================================================================

✅ 01. Primera petición permitida
✅ 02. Segunda petición permitida
✅ 03. Tercera petición permitida
✅ 04. La cuarta petición se limita

------------------------------------------------------------------------------
RESULTADO: 4/4 casos correctos. ¡Resultado logrado!
```

### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente el header Retry-After en la respuesta 429. Sin este header, el cliente no sabe cuándo puede volver a intentar la petición, lo que puede hacer que un script malicioso siga intentando saturar el servidor sin respetar los tiempos. Además, usaba HTTPException que envuelve el error en un campo detail, pero el contrato exigía un campo error.
>
> Cambié el retorno de HTTPException a JSONResponse para tener control exacto del cuerpo de la respuesta, devolviendo {"error": "límite de peticiones alcanzado"}. También agregué el header Retry-After: 60 usando headers={"Retry-After": str(VENTANA)} y utilicé collections.deque para eliminar las peticiones antiguas de forma eficiente.

---

---
## Responde con tus propias palabras

### ¿Qué resultado te costó más alcanzar y por qué?

El resultado que más me costó fue hacer que el contador se reiniciara después de 60 segundos. Al principio utilizaba un contador simple que nunca volvía a cero, por lo que el cliente quedaba bloqueado permanentemente después de alcanzar el límite de peticiones. Para resolverlo, implementé una ventana deslizante utilizando `time.time()` y filtré las solicitudes cuya antigüedad superaba los 60 segundos, permitiendo que el usuario volviera a realizar peticiones una vez transcurrido el periodo establecido.

### ¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?

Decidí utilizar `collections.deque` en lugar de una lista tradicional para almacenar los tiempos de las solicitudes. Esta estructura de datos permite insertar y eliminar elementos de los extremos en tiempo constante **O(1)**, mejorando el rendimiento del sistema de *Rate Limiting*. Aunque el contrato no exigía una estructura específica, esta decisión facilita la escalabilidad y eficiencia de la solución.

### ¿Qué error detectó la verificación que tú no habías previsto?

La verificación detectó que la cuarta petición debía devolver exactamente el JSON `{"error": "límite de peticiones alcanzado"}`. Inicialmente utilicé el campo `detail` mediante una excepción HTTP estándar, lo que producía una estructura de respuesta diferente. Lo corregí utilizando `JSONResponse` para personalizar el cuerpo de la respuesta y asegurar que el campo enviado fuera `error`, cumpliendo exactamente con el contrato especificado.

---

**Firma digital:** https://github.com/ArmandoChimDominguez

--
