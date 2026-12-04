# Bitácora de Requerimientos y Auditoría IA — Sesión 29
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Protección Anti-CSRF y Cookies HttpOnly / SameSite  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** Armando Chim Domingue
**Matrícula:** 23531079
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Manejador de tokens CSRF en formularios  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender el flujo del token CSRF. Al principio no sabía cómo asociar el token con la sesión del usuario. Tuve que crear dos diccionarios: uno para las sesiones (`sesiones_db`) y otro para los tokens CSRF (`csrf_tokens_db`), usando el `session_id` como clave. También fue un reto asegurarme de que el token se validara en el header `X-CSRF-Token` antes de permitir el logout.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Configuración de Cookies seguras Secure; HttpOnly; SameSite=Lax |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
"Actúa como experto en seguridad web y FastAPI. Necesito implementar protección Anti-CSRF. Crea un login que emita una cookie con HttpOnly y SameSite=Lax. Crea un endpoint `/api/csrf` que devuelva un token único. Protege `/api/logout` exigiendo el token en el header `X-CSRF-Token`; si falta o es incorrecto, devuelve 403. Usa `Depends` para validar la sesión y asegúrate de borrar la cookie al hacer logout."
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
# Código devuelto por el LLM (app_ia.py)
from fastapi import FastAPI, Request, Response, HTTPException, status, Depends
from pydantic import BaseModel
import uuid

app = FastAPI(title="API Científico - Sesión 29")

sesiones_db = {}
csrf_tokens_db = {}

class LoginRequest(BaseModel):
    usuario: str
    password: str

def get_current_session(request: Request):
    session_id = request.cookies.get("session_id")
    if not session_id or session_id not in sesiones_db:
        raise HTTPException(status_code=401, detail="No autorizado")
    return session_id

@app.post("/api/login")
def login(datos: LoginRequest, response: Response):
    if datos.usuario != "ana" or datos.password != "secreta":
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    
    session_id = str(uuid.uuid4())
    sesiones_db[session_id] = datos.usuario
    
    response.set_cookie(key="session_id", value=session_id, httponly=True, samesite="lax")
    return {"mensaje": "sesión iniciada"}

@app.get("/api/csrf")
def obtener_csrf(session_id: str = Depends(get_current_session)):
    csrf_token = str(uuid.uuid4())
    csrf_tokens_db[session_id] = csrf_token
    return {"csrf_token": csrf_token}

@app.post("/api/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, session_id: str = Depends(get_current_session)):
    token_recibido = request.headers.get("X-CSRF-Token")
    token_guardado = csrf_tokens_db.get(session_id)
    
    if not token_recibido or token_recibido != token_guardado:
        raise HTTPException(status_code=403, detail="CSRF token inválido o faltante")
        
    del sesiones_db[session_id]
    del csrf_tokens_db[session_id]
    response.delete_cookie("session_id")
    return
```
## 🖥️ Salida de la Verificación

```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 4 casos · app.py
==============================================================================

✅ 01. El login emite una cookie HttpOnly y SameSite
✅ 02. El logout sin token se rechaza
✅ 03. El token CSRF se obtiene
✅ 04. El logout con token funciona

------------------------------------------------------------------------------
RESULTADO: 4/4 casos correctos. ¡Resultado logrado!
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Pruebas de falsificación de peticiones entre sitios

* ☑ El login emite una cookie HttpOnly y SameSite → HTTP 200.
* ☑ El logout sin token se rechaza → HTTP 403.
* ☑ El token CSRF se obtiene → HTTP 200.
* ☑ El logout con token funciona → HTTP 204.
  
### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente la validación del token CSRF. Si el token no se enviaba o era incorrecto, el código permitía el logout, lo que anulaba la protección contra CSRF. Además, no se borraba la cookie al hacer logout.
>
> Agregué la validación explícita del token en el header X-CSRF-Token con una comparación contra el token guardado en el servidor. Si no coinciden, se lanza un HTTPException con código 403. También me aseguré de eliminar la sesión del servidor y borrar la cookie con response.delete_cookie("session_id").

## RESPONDE CON TUS PROPIAS PALABRAS

### ¿Qué resultado te costó más alcanzar y por qué?

El resultado que más me costó fue asegurar que el proceso de cierre de sesión rechazara correctamente las solicitudes que no incluían el token CSRF. En mi implementación inicial solo verificaba que existiera una sesión válida, por lo que cualquier petición podía intentar cerrar la sesión. Para corregirlo, agregué una validación que compara el token CSRF enviado por el cliente con el token asociado a la sesión almacenada en el servidor y devuelve un error cuando no coinciden.

### ¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?

Decidí utilizar una dependencia llamada `get_current_session` mediante `Depends` para centralizar la validación de la sesión activa y la obtención del identificador de sesión desde la cookie. Aunque el contrato no exigía esta estructura, me permitió reutilizar la misma lógica en distintos endpoints y mantener el código más organizado y fácil de mantener.

### ¿Qué error detectó la verificación que tú no habías previsto?

La verificación detectó que el endpoint de logout debía responder con **HTTP 204 No Content** sin incluir contenido en el cuerpo de la respuesta. Inicialmente devolvía una respuesta vacía que FastAPI convertía automáticamente en JSON. Lo corregí configurando explícitamente el código de estado **204** y asegurando que la función finalizara sin devolver datos adicionales, cumpliendo exactamente con el contrato establecido.

---

**Firma digital:** https://github.com/ArmandoChimDominguez
