# Bitácora de Requerimientos y Auditoría IA — Sesión 19
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Sanitización de Entradas, Prevención de XSS e Inyecciones  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** Armando chim Dominfuez
**Matrícula:** [23531079]  
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Limpieza manual de HTML y caracteres especiales  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender que no basta con validar los datos de entrada. Si el usuario envía un `<script>`, el servidor debe transformarlo para que el navegador no lo ejecute, pero el texto siga siendo legible para el usuario. Al principio intenté eliminar las etiquetas manualmente con `.replace()`, pero me di cuenta de que era propenso a errores. Tuve que usar la librería `html` de Python para convertir los caracteres especiales (`<`, `>`, `&`) en entidades seguras antes de guardarlos en la base de datos.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Sanitizador de entradas y escapes de salida JSON/HTML |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
"Actúa como experto en seguridad web y FastAPI. Necesito un endpoint `/api/comentarios` que reciba un texto y lo sanitice para prevenir XSS. Usa la librería `html.escape` para convertir `<`, `>` y `&` en entidades seguras. Devuelve el texto escapado tanto en el POST (201) como en el GET (200). Asegúrate de que el cuerpo de la respuesta nunca contenga la cadena `<script>` sin escapar."
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
# Código devuelto por el LLM
from fastapi import FastAPI, status
from pydantic import BaseModel, Field
import html

app = FastAPI(title="API Científico - Sesión 19")

class ComentarioRequest(BaseModel):
    texto: str = Field(..., min_length=1)

db_comentarios = {}
contador_id = 1

@app.post("/api/comentarios", status_code=status.HTTP_201_CREATED)
def crear_comentario(datos: ComentarioRequest):
    global contador_id
    texto_limpio = html.escape(datos.texto)
    comentario = {"id": contador_id, "texto": texto_limpio}
    db_comentarios[contador_id] = comentario
    contador_id += 1
    return comentario

@app.get("/api/comentarios")
def listar_comentarios():
    lista_segura = []
    for c in db_comentarios.values():
        lista_segura.append({
            "id": c["id"],
            "texto": html.escape(c["texto"])
        })
    return {"comentarios": lista_segura}
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Pruebas de inyección de scripts en payloads

* ☑ Respuestas semánticas correctas (`200 OK`, `201 Created`, `400 Bad Request`, `422 Unprocessable`).
* ☑ No existen respuestas HTTP `500 Internal Server Error` no capturadas.
* ☑ Encabezados `Content-Type: application/json` correctamente configurados.

## 5 🖥️ Salida de la Verificación

```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 3 casos · app.py
==============================================================================

✅ 01. Un comentario normal se guarda
✅ 02. El script se neutraliza
✅ 03. El listado tampoco devuelve scripts

------------------------------------------------------------------------------
RESULTADO: 3/3 casos correctos. ¡Resultado logrado!
```
### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente la validación del texto en el listado. Aunque escapaba el texto al guardarlo, si la base de datos era manipulada directamente (por ejemplo, con una inyección SQL), el listado devolvía el texto sin escapar, permitiendo un ataque XSS. Además, no se validaba que el texto no estuviera vacío.
>
> Implementé html.escape() en ambos endpoints (POST y GET) para asegurar la doble protección. También agregué Field(..., min_length=1) en el modelo para evitar comentarios vacíos. Con esto, incluso si alguien lograra inyectar código directamente en la BD, el servidor lo neutralizaría antes de enviarlo al cliente.

---


## Responde con tus propias palabras

### ¿Qué resultado te costó más alcanzar y por qué?

El resultado que más me costó fue entender que escapar el texto no es lo mismo que eliminarlo. Al principio pensaba que debía borrar las etiquetas `<script>`, pero el contrato pedía conservar el texto que el usuario escribió sin permitir que el navegador lo ejecutara. Comprender cómo funciona `html.escape()` fue clave, ya que transforma los caracteres especiales en entidades seguras y evita la ejecución de código JavaScript malicioso, permitiendo que el contenido siga siendo visible para el usuario.

### ¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?

Decidí aplicar `html.escape()` tanto al momento de guardar los comentarios como al momento de devolverlos en las respuestas de la API. Aunque el contrato únicamente exigía sanitizar los datos durante el almacenamiento, esta medida agrega una capa adicional de protección. De esta forma, incluso si la fuente de datos fuera manipulada externamente, el servidor continuaría enviando contenido seguro al cliente. Esta estrategia sigue el principio de seguridad conocido como **defensa en profundidad**.

### ¿Qué error detectó la verificación que tú no habías previsto?

La verificación detectó que el texto escapado debía mostrarse exactamente como `&lt;script&gt;alert(1)&lt;/script&gt;` y no contener etiquetas HTML ejecutables. Mi implementación inicial utilizaba reemplazos manuales con `.replace()`, pero esta solución no contemplaba todos los caracteres especiales ni todos los escenarios de entrada. Lo corregí utilizando la función estándar `html.escape()`, que proporciona una sanitización más completa y segura para evitar vulnerabilidades de tipo **Cross-Site Scripting (XSS)**.

---

**Firma digital:** https://github.com/ArmandoChimDominguez
**Firma digital:** [Usuario de GitHub]
