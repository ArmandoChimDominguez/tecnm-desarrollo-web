# Bitácora de Requerimientos y Auditoría IA — Sesión 20
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Hito 2: API con Inyección de Dependencias, Auth JWT y RBAC  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** [Armando Chim Dominguez]  
**Matrícula:** [23531079]  
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Integración de autenticación y autorización en API  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue coordinar el flujo completo: registro, hashing de contraseña, generación de JWT y validación de roles. Al principio quería guardar la contraseña en texto plano, pero el contrato lo prohíbe. Tuve que usar `passlib` para hashear la contraseña en el registro y luego verificar con `pwd_context.verify()` en el login. También fue un reto asegurarme de que el rol viajara dentro del JWT para que el endpoint protegido pudiera leerlo y decidir si daba acceso o no.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Contrato de seguridad y protección de rutas privadas |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
"Actúa como experto en seguridad web y FastAPI. Necesito implementar el pipeline de seguridad completo: registro de usuarios con contraseña hasheada (usando passlib), login que emita un JWT con el rol del usuario, perfil protegido con Bearer, y un panel de administrador que solo sea accesible para el rol 'admin'. Si el rol es 'user', debe devolver 403. Si no hay token, 401. Usa `Depends` para la validación de roles y un modelo de respuesta para evitar filtrar la contraseña."
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
# Código devuelto por el LLM
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, Field
from passlib.context import CryptContext
from jose import JWTError, jwt
import datetime

app = FastAPI(title="API Científico - Hito 2")

SECRET_KEY = "mi_clave_secreta"
ALGORITHM = "HS256"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class UserCreate(BaseModel):
    usuario: str = Field(..., min_length=3)
    password: str = Field(..., min_length=6)

class UserLogin(BaseModel):
    usuario: str
    password: str

class UserResponse(BaseModel):
    usuario: str

usuarios_db = {
    "admin": {"password": pwd_context.hash("admin123"), "rol": "admin"}
}

@app.post("/api/registro", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def registro(datos: UserCreate):
    if datos.usuario in usuarios_db:
        raise HTTPException(status_code=400, detail="El usuario ya existe")
    
    usuarios_db[datos.usuario] = {
        "password": pwd_context.hash(datos.password), 
        "rol": "user"
    }
    return {"usuario": datos.usuario}

@app.post("/api/token")
def login(datos: UserLogin):
    user_db = usuarios_db.get(datos.usuario)
    if not user_db or not pwd_context.verify(datos.password, user_db["password"]):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    
    expiracion = datetime.datetime.utcnow() + datetime.timedelta(minutes=30)
    token = jwt.encode({"sub": datos.usuario, "rol": user_db["rol"], "exp": expiracion}, SECRET_KEY, algorithm=ALGORITHM)
    return {"access_token": token, "token_type": "bearer"}

def verificar_admin(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("rol") != "admin":
            raise HTTPException(status_code=403, detail="Se requiere rol de administrador")
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Token inválido")

@app.get("/api/perfil")
def perfil(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {"usuario": payload.get("sub"), "rol": payload.get("rol")}
    except JWTError:
        raise HTTPException(status_code=401, detail="Token inválido")

@app.get("/api/admin/panel")
def panel_admin(payload: dict = Depends(verificar_admin)):
    return {"status": "success", "mensaje": "Bienvenido al panel admin"}
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Suite de pruebas con usuarios legítimos e intrusos

* ☑ Respuestas semánticas correctas (`200 OK`, `201 Created`, `400 Bad Request`, `422 Unprocessable`).
* ☑ No existen respuestas HTTP `500 Internal Server Error` no capturadas.
* ☑ Encabezados `Content-Type: application/json` correctamente configurados.

## 5 🖥️ Salida de la Verificación
 
```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 7 casos · app_ia.py
==============================================================================
 
✅ 01. Registro sin filtrar contraseñas
✅ 02. Login del usuario registrado
✅ 03. El usuario accede a su perfil
✅ 04. El usuario no entra al panel admin
✅ 05. El administrador obtiene su token
✅ 06. El administrador entra al panel
✅ 07. Sin token no hay acceso
 
------------------------------------------------------------------------------
RESULTADO: 7/7 casos correctos. ¡Resultado logrado!
```

### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente la restricción de que el registro no debía devolver la contraseña ni el hash. Al devolver el diccionario completo del usuario, el cliente podía ver el hash de la contraseña, lo que es una fuga de información crítica.
>
> Corrección aplicada: Agregué el modelo UserResponse con response_model en el endpoint de registro. Esto obliga a FastAPI a filtrar la respuesta y solo devolver el campo usuario, eliminando cualquier otro campo como password o hash. También aseguré que el rol del usuario normal no pudiera acceder al panel de admin usando la dependencia verificar_admin con el rol extraído del JWT.


## Responde con tus propias palabras

### ¿Qué resultado te costó más alcanzar y por qué?

El resultado que más me costó alcanzar fue lograr que todo el flujo de autenticación y autorización funcionara correctamente. Al principio, el endpoint de registro devolvía el hash de la contraseña, lo que representaba una fuga de información sensible y provocaba que la verificación fallara. Para solucionarlo, utilicé `response_model` para filtrar automáticamente los datos de salida. Además, la validación de roles requirió incluir el rol dentro del token JWT y asegurarme de que pudiera recuperarse correctamente en los endpoints protegidos para distinguir entre usuarios normales y administradores.

### ¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?

Decidí utilizar `response_model` en el endpoint de registro para controlar explícitamente qué datos pueden devolverse al cliente. Aunque el contrato únicamente exigía no exponer contraseñas, esta solución garantiza que solo se envíen los campos permitidos, incluso si en el futuro se añaden nuevos atributos al modelo interno. De esta manera, la protección de la información sensible queda definida de forma declarativa y mantenible.

### ¿Qué error detectó la verificación que tú no habías previsto?

La verificación detectó que el registro de un usuario debía responder con **HTTP 201 Created** sin incluir los campos `password` ni `hash` en la respuesta. En mi implementación inicial se devolvía el diccionario completo del usuario, incluyendo el hash de la contraseña. Corregí el problema utilizando `response_model=UserResponse`, lo que obliga a FastAPI a devolver únicamente el campo `usuario`. Además, reforcé la autorización mediante la dependencia `verificar_admin`, validando el rol almacenado en el JWT para impedir que usuarios normales accedieran a recursos exclusivos de administradores.

---

**Firma digital:** https://github.com/ArmandoChimDominguez
