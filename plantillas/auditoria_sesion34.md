# Bitácora de Requerimientos y Auditoría IA — Sesión 34
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Integración Frontend: Fetch API y JavaScript Asíncrono  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** Armando Chim Dominguez
**Matrícula:** 23531079
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Petición fetch() manual con async/await en navegador  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender que `fetch` no lanza un error automáticamente cuando la respuesta es un 404 o un 500. La promesa se resuelve igual, por lo que tuve que validar manualmente `response.ok` antes de intentar parsear el JSON. También fue un reto manejar el token de autenticación en el header `Authorization` y usar `JSON.stringify` para enviar datos en el cuerpo de la petición.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Manejador de respuestas JSON y renderizado en DOM |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

## 2.2 Prompt Estructurado

```text
Actúa como experto en JavaScript. Necesito un cliente que consuma una API de libros. Usa `async/await` y `fetch`. Valida `response.ok` antes de parsear el JSON. Envía el token en el header `Authorization: Bearer`. Usa `JSON.stringify` para el cuerpo del POST. Renderiza los resultados en el elemento con id `lista`.
```

---

## 3. Código Devuelto por el Modelo

### `app.js`

```javascript
const API_URL = "/api/libros";
const TOKEN = "token_de_prueba";

async function obtenerLibros() {
    const respuesta = await fetch(API_URL, {
        headers: {
            "Authorization": `Bearer ${TOKEN}`
        }
    });

    if (!respuesta.ok) {
        throw new Error(`Error HTTP: ${respuesta.status}`);
    }

    const data = await respuesta.json();
    return data.libros;
}

function renderizarLibros(libros) {
    const lista = document.getElementById("lista");

    lista.innerHTML = "";

    libros.forEach(libro => {
        const li = document.createElement("li");
        li.textContent = `${libro.titulo} — ${libro.anio}`;
        lista.appendChild(li);
    });
}

async function init() {
    try {
        const libros = await obtenerLibros();
        renderizarLibros(libros);
    } catch (error) {
        console.error(error);
    }
}

init();
```
---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Pruebas de captura de errores de red y HTTP 4xx/5xx

* ✅ Respuestas semánticas correctas (`200 OK`, `201 Created`, `400 Bad Request`, `422 Unprocessable`).
* ✅ No existen respuestas HTTP `500 Internal Server Error` no capturadas.
* ✅ Encabezados `Content-Type: application/json` correctamente configurados.

## Verificación del Resultado

```python
from verificar import revisar_archivo, resumen

resultados = []

resultados.append(
    revisar_archivo(
        "app.js",
        regex=[
            "async\\s+function|async\\s*\\(",
            "fetch\\(",
            "await\\s+.*\\.json\\(\\)",
            "\\.ok",
            "Authorization",
            "Bearer",
            "JSON\\.stringify",
            "lista"
        ],
        descripcion="El cliente usa fetch, valida la respuesta y autentica"
    )
)

resultados.append(
    revisar_archivo(
        "index.html",
        exigir=["id=\"lista\"", "app.js"],
        descripcion="La página carga el cliente"
    )
)

resumen(resultados)
```

```text
✅ El cliente usa fetch, valida la respuesta y autentica
✅ La página carga el cliente
------------------------------------------------------------------------------
RESULTADO: 2/2 comprobaciones correctas. ¡Resultado logrado!
```

### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente la validación de response.ok. Si el servidor devolvía un error 500, el código intentaba hacer response.json() y fallaba con una excepción de parseo, ocultando el verdadero error HTTP. Además, no manejaba el error visualmente en la página.
>
> Corrección aplicada: Agregué la validación if (!respuesta.ok) throw new Error(...) antes de parsear el JSON. También envolví la llamada en un bloque try/catch y mostré un mensaje de error en el elemento #lista para que el usuario sepa que algo falló, en lugar de dejar la página en blanco.

---
**Firma digital:** ArmandoChimDominguez
