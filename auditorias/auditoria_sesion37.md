# Bitácora de Requerimientos y Auditoría IA — Sesión 37
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Pruebas Automatizadas E2E con Postman / Newman CLI  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** ARMANDO CHIM DOMINGUEZ 
**Matrícula:** 23531079 
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Colección de pruebas Postman con aserciones JS  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender la estructura JSON de Postman. Al principio intentaba escribir el archivo a mano, pero era muy fácil cometer errores de sintaxis (comas, llaves, corchetes). Tuve que usar un script auxiliar para generar el JSON de forma válida. Además, tuve que entender cómo encadenar las peticiones: el login debía guardar el token con `pm.environment.set('token', ...)` y las siguientes peticiones debían usar `Bearer {{token}}` en los headers.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Ejecución automatizada de suite E2E en CLI con Newman |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
Actúa como experto en Postman y pruebas E2E. Necesito una colección JSON (v2.1) con 5 peticiones encadenadas: Registro, Login, Crear Libro, Listar Libros y Perfil. El login debe guardar el token usando `pm.environment.set` y las peticiones protegidas deben usar `{{token}}`. Cada petición debe tener un test de status. También necesito un entorno con la variable `base_url`.
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
import json

# Crear entorno.json
entorno = {
    "id": "local-entorno",
    "name": "local",
    "values": [
        {"key": "base_url", "value": "http://127.0.0.1:8000", "type": "default", "enabled": True}
    ],
    "_postman_variable_scope": "environment"
}
with open("entorno.json", "w") as f:
    json.dump(entorno, f, indent=2)

# Crear coleccion.json
coleccion = {
    "info": {
        "name": "Biblioteca E2E",
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
    },
    "item": [
        {
            "name": "1. Registro",
            "request": {
                "method": "POST",
                "header": [],
                "url": {"raw": "{{base_url}}/api/registro", "host": ["{{base_url}}"], "path": ["api", "registro"]},
                "body": {"mode": "raw", "raw": json.dumps({"usuario": "ana", "password": "secreta"}), "options": {"raw": {"language": "json"}}}
            },
            "event": [{"listen": "test", "script": {"exec": ["pm.test('Status 201', function () { pm.response.to.have.status(201); });"], "type": "text/javascript"}}]
        },
        {
            "name": "2. Login",
            "request": {
                "method": "POST",
                "header": [],
                "url": {"raw": "{{base_url}}/api/token", "host": ["{{base_url}}"], "path": ["api", "token"]},
                "body": {"mode": "raw", "raw": json.dumps({"usuario": "ana", "password": "secreta"}), "options": {"raw": {"language": "json"}}}
            },
            "event": [{"listen": "test", "script": {"exec": [
                "pm.test('Status 200', function () { pm.response.to.have.status(200); });",
                "pm.environment.set('token', pm.response.json().access_token);"
            ], "type": "text/javascript"}}]
        },
        {
            "name": "3. Crear Libro",
            "request": {
                "method": "POST",
                "header": [{"key": "Authorization", "value": "Bearer {{token}}"}],
                "url": {"raw": "{{base_url}}/api/libros", "host": ["{{base_url}}"], "path": ["api", "libros"]},
                "body": {"mode": "raw", "raw": json.dumps({"titulo": "Rayuela", "anio": 1963}), "options": {"raw": {"language": "json"}}}
            },
            "event": [{"listen": "test", "script": {"exec": ["pm.test('Status 201', function () { pm.response.to.have.status(201); });"], "type": "text/javascript"}}]
        },
        {
            "name": "4. Listar Libros",
            "request": {
                "method": "GET",
                "header": [{"key": "Authorization", "value": "Bearer {{token}}"}],
                "url": {"raw": "{{base_url}}/api/libros", "host": ["{{base_url}}"], "path": ["api", "libros"]}
            },
            "event": [{"listen": "test", "script": {"exec": ["pm.test('Status 200', function () { pm.response.to.have.status(200); });"], "type": "text/javascript"}}]
        },
        {
            "name": "5. Perfil",
            "request": {
                "method": "GET",
                "header": [{"key": "Authorization", "value": "Bearer {{token}}"}],
                "url": {"raw": "{{base_url}}/api/perfil", "host": ["{{base_url}}"], "path": ["api", "perfil"]}
            },
            "event": [{"listen": "test", "script": {"exec": ["pm.test('Status 200', function () { pm.response.to.have.status(200); });"], "type": "text/javascript"}}]
        }
    ]
}
with open("coleccion.json", "w") as f:
    json.dump(coleccion, f, indent=2)

print("✅ Archivos coleccion.json y entorno.json creados con éxito.")
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Pruebas integrales de flujo completo de usuario

* ☑ Respuestas semánticas correctas (`200 OK`, `201 Created`, `400 Bad Request`, `422 Unprocessable`).
* ☑  No existen respuestas HTTP `500 Internal Server Error` no capturadas.
* ☑  Encabezados `Content-Type: application/json` correctamente configurados.

```text
✅ La colección tiene aserciones y variables
✅ El entorno define la URL base
------------------------------------------------------------------------------
RESULTADO: 2/2 comprobaciones correctas. ¡Resultado logrado!
```


```text
✅ La colección tiene al menos cinco peticiones
------------------------------------------------------------------------------
RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!
```

### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente el guardado del token en el login. Sin esa línea de código (pm.environment.set('token', ...)), las peticiones posteriores fallaban con 401 porque no tenían cómo autenticarse. Además, el entorno no tenía la variable base_url definida, por lo que las URLs no se resolvían.
>
> Agregué el script de test en el login para extraer el access_token de la respuesta y guardarlo en pm.environment.set. También creé el archivo entorno.json con la variable base_url apuntando a http://127.0.0.1:8000. Con esto, el flujo completo de E2E funciona de principio a fin.

---
**Firma digital:** [Usuario de GitHub]
