# Bitácora de Requerimientos y Auditoría IA — Sesión 32
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Despliegue en la Nube (Render / Codespaces) y Env Vars  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** ARMANDO CHIM DOMINGUEZ
**Matrícula:** 23531079 
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Lector manual de variables de entorno .env  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender el manejo de errores al arrancar la aplicación. Al principio usaba `os.getenv` directamente en `app.py`, pero si faltaba una variable crítica, la aplicación arrancaba igual y fallaba después en tiempo de ejecución. Tuve que centralizar la lectura en `config.py` y lanzar una excepción `RuntimeError` si faltaban las variables obligatorias, para que el servidor no arranque en un estado inválido.


---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Configuración de despliegue continuo (CD) desde GitHub |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

## 2.2 Prompt Estructurado

```text
Actúa como experto en seguridad y despliegue de APIs. Necesito una configuración centralizada con variables de entorno. Crea un `config.py` que lea `DATABASE_URL` y `SECRET_KEY` como obligatorias y lance un `RuntimeError` si faltan. Crea un `.env.example` documentando las variables y un `.gitignore` que excluya `.env`. En `app.py`, expón un endpoint `/api/config` que devuelva solo `entorno` y `debug`, sin secretos.
```

---

## 3. Código Devuelto por el Modelo

### `config.py`

```python
import os

def cargar_config():
    # Variables obligatorias
    database_url = os.getenv("DATABASE_URL")
    secret_key = os.getenv("SECRET_KEY")

    # Fallo rápido si faltan
    if not database_url:
        raise RuntimeError("Falta la variable DATABASE_URL")

    if not secret_key:
        raise RuntimeError("Falta la variable SECRET_KEY")

    # Variables con valor por defecto
    entorno = os.getenv("ENTORNO", "dev")
    debug = os.getenv("DEBUG", "false").lower() == "true"

    return {
        "DATABASE_URL": database_url,
        "SECRET_KEY": secret_key,
        "ENTORNO": entorno,
        "DEBUG": debug
    }
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Pruebas de disponibilidad pública de endpoint en la nube

* ☑ Respuestas semánticas correctas (`200 OK`, `201 Created`, `400 Bad Request`, `422 Unprocessable`).
* ☑ No existen respuestas HTTP `500 Internal Server Error` no capturadas.
* ☑ Encabezados `Content-Type: application/json` correctamente configurados.
# Verificación de la Configuración y Variables de Entorno

## Resultado de app.py

### ✅ Caso 01. La configuración no secreta se expone

**Resultado:** 1/1 casos correctos. ¡Resultado logrado!

```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 1 casos · app.py
==============================================================================

✅ 01. La configuración no secreta se expone
------------------------------------------------------------------------------
RESULTADO: 1/1 casos correctos. ¡Resultado logrado!
```

---

## Verificación: La configuración obligatoria falla rápido

### Resultado

```text
✅ La configuración obligatoria falla rápido
------------------------------------------------------------------------------
RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!
```

---

## Verificación de archivos de configuración

### Resultado

```text
✅ Variables documentadas
✅ .env fuera del repositorio
------------------------------------------------------------------------------
RESULTADO: 2/2 comprobaciones correctas. ¡Resultado logrado!
```


### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente la validación de las variables obligatorias. Si SECRET_KEY no estaba definida, el código usaba os.getenv("SECRET_KEY", "") y arrancaba con una clave vacía, lo que es un riesgo de seguridad grave (cualquiera podría falsificar tokens). Además, el endpoint /api/config devolvía todo el diccionario de configuración, incluyendo la SECRET_KEY.
>
>  Agregué la validación explícita en config.py para lanzar RuntimeError si faltan DATABASE_URL o SECRET_KEY. También modifiqué /api/config para devolver solo entorno y debug, asegurando que los secretos nunca se expongan en la respuesta. Finalmente, creé el .gitignore para excluir .env y evitar que se suban secretos al repositorio.

---
**Firma digital:** ArmandoChimDominguez
