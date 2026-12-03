# Bitácora de Requerimientos y Auditoría IA — Sesión 28
**Materia:** Desarrollo de Aplicaciones Web (DAB-2201)  
**Tema:** Blindaje Web: Cross-Origin Resource Sharing (CORS)  
**Docente Titular:** MCC. Iván Márquez Larios (`ijmarquezl`)  
**Estudiante:** Armando Chim Dominguez
**Matrícula:** 23531079
**Track:** [ Python/FastAPI | PHP 8+ ]  

---

## 1. Fase 1: El Artesano (Dificultad Manual)
*Reto:* Encabezados manuales Access-Control-Allow-Origin  
*Describe qué dificultad encontraste al procesar la petición HTTP o validar campos a mano:*
> La principal dificultad fue entender cómo funciona la lista blanca de CORS. Al principio usaba `allow_origins=["*"]`, lo que permitía cualquier origen, pero el test fallaba porque el contrato exigía que un origen desconocido no recibiera el header `access-control-allow-origin`. Tuve que definir explícitamente `origins = ["https://app.ejemplo.com"]` y usar `allow_origins=origins`. También fue un reto asegurarme de que el preflight OPTIONS respondiera con los métodos correctos.

---

## 2. Fase 2: El Científico (Ingeniería de Requerimientos C-R-E-O)

### 2.1 Matriz de Especificación Formal (Contrato OpenAPI / DTO)
| Elemento C-R-E-O | Definición Técnica |
| :--- | :--- |
| **Contexto (C)** | FastAPI 0.110+ (Python 3.10+) o PHP 8.2 con servidor embebido |
| **Rol (R)** | Arquitecto de software senior especialista en APIs RESTful y Seguridad Web |
| **Especificación (E)** | Middleware CORSMiddleware configurado con orígenes válidos |
| **Output (O)** | Solo código modular, esquemas Pydantic/DTO y códigos HTTP semánticos |

### 2.2 Prompt Estructurado
```text
"Actúa como experto en seguridad web y FastAPI. Necesito configurar CORS con una lista blanca. El origen `https://app.ejemplo.com` está autorizado. Se permiten los métodos GET, POST y OPTIONS. Se permiten los encabezados Content-Type y Authorization. Un origen no autorizado (como `https://sitio-malicioso.com`) no debe recibir el header `access-control-allow-origin`. Usa `CORSMiddleware`."
```

---

## 3. Código Devuelto por el Modelo
```python
# Código devuelto por el LLM
# Código devuelto por el LLM (app_ia.py)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="API Científico - Sesión 28")

origins = ["https://app.ejemplo.com"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

@app.get("/api/libros")
def listar_libros():
    return {"libros": []}
```

---

## 4. Fase 3: El Auditor (Resultados del Test Harness HTTP)
*Pruebas ejecutadas:* Pruebas de peticiones pre-flight OPTIONS entre dominios

* ☑ El origen autorizado recibe permiso → HTTP 200.
* ☑ El preflight autoriza el método → HTTP 200.
* ☑ Un origen desconocido no recibe permiso → HTTP 200.
* ☑ Se usa el middleware CORS (CORSMiddleware).
origen autorizado recibe permiso<br>✅ 02. El preflight autoriza el método<br>✅ 03. Un origen desconocido no recibe permiso<br>------------------------------------------------------------------------------<br>RESULTADO: 3/3 casos correctos. ¡Resultado logrado!<br><br>
<br>from verificar import revisar_archivo, resumen<br><br>resultados = []<br>resultados.append(revisar_archivo("app.py", exigir=["CORSMiddleware"], descripcion="Se usa el middleware CORS"))<br>resumen(resultados)<br><br>     
✅ Se usa el middleware CORS<br>------------------------------------------------------------------------------<br>RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!
<br>
Responde con tus palabras
<em class="SmM2b3hW" data-lexical-text="true">¿Qué resultado te costó más alcanzar y por qué?</em>
El resultado que más me costó fue asegurarme de que el origen desconocido no recibiera permiso. Al principio usaba <code spellcheck="false" data-lexical-text="true">allow_origins=["*"]</code>, lo que permitía cualquier origen y el test fallaba. Tuve que entender que la lista blanca debe ser explícita y que <code spellcheck="false" data-lexical-text="true">CORSMiddleware</code> solo agrega el header <code spellcheck="false" data-lexical-text="true">access-control-allow-origin</code> si el origen está en la lista.
<em class="SmM2b3hW" data-lexical-text="true">¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?</em>
Decidí usar <code spellcheck="false" data-lexical-text="true">allow_credentials=True</code> en la configuración de CORS. Aunque el contrato no lo pedía explícitamente, es importante si en el futuro se usan cookies o tokens de autenticación, ya que el navegador necesita saber que puede enviar credenciales. Es una buena práctica de seguridad.
<em class="SmM2b3hW" data-lexical-text="true">¿Qué error detectó la verificación que tú no habías previsto?</em>
La verificación detectó que el preflight OPTIONS debía responder con el header <code spellcheck="false" data-lexical-text="true">access-control-allow-methods</code> que incluyera <code spellcheck="false" data-lexical-text="true">POST</code>. Al principio no había configurado los métodos correctamente, por lo que el navegador no permitía la petición POST. Lo corregí agregando <code spellcheck="false" data-lexical-text="true">allow_methods=["GET", "POST", "OPTIONS"]</code> en el middleware.




## 🖥️ Salida de la Verificación
 
```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 3 casos · app.py
==============================================================================
 
✅ 01. El origen autorizado recibe permiso
✅ 02. El preflight autoriza el método
✅ 03. Un origen desconocido no recibe permiso
 
------------------------------------------------------------------------------
RESULTADO: 3/3 casos correctos. ¡Resultado logrado!
 
 
from verificar import revisar_archivo, resumen
 
resultados = []
resultados.append(revisar_archivo("app.py", exigir=["CORSMiddleware"], descripcion="Se usa el middleware CORS"))
resumen(resultados)
 
✅ Se usa el middleware CORS
 
------------------------------------------------------------------------------
RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!
```

Responde con tus palabras
<em class="SmM2b3hW" data-lexical-text="true">¿Qué resultado te costó más alcanzar y por qué?</em>
El resultado que más me costó fue asegurarme de que el origen desconocido no recibiera permiso. Al principio usaba <code spellcheck="false" data-lexical-text="true">allow_origins=["*"]</code>, lo que permitía cualquier origen y el test fallaba. Tuve que entender que la lista blanca debe ser explícita y que <code spellcheck="false" data-lexical-text="true">CORSMiddleware</code> solo agrega el header <code spellcheck="false" data-lexical-text="true">access-control-allow-origin</code> si el origen está en la lista.
<em class="SmM2b3hW" data-lexical-text="true">¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?</em>
Decidí usar <code spellcheck="false" data-lexical-text="true">allow_credentials=True</code> en la configuración de CORS. Aunque el contrato no lo pedía explícitamente, es importante si en el futuro se usan cookies o tokens de autenticación, ya que el navegador necesita saber que puede enviar credenciales. Es una buena práctica de seguridad.
<em class="SmM2b3hW" data-lexical-text="true">¿Qué error detectó la verificación que tú no habías previsto?</em>
La verificación detectó que el preflight OPTIONS debía responder con el header <code spellcheck="false" data-lexical-text="true">access-control-allow-methods</code> que incluyera <code spellcheck="false" data-lexical-text="true">POST</code>. Al principio no había configurado los métodos correctamente, por lo que el navegador no permitía la petición POST. Lo corregí agregando <code spellcheck="false" data-lexical-text="true">allow_methods=["GET", "POST", "OPTIONS"]</code> en el middleware.




## 🖥️ Salida de la Verificación
 
```text
==============================================================================
VERIFICACIÓN DEL RESULTADO · 3 casos · app.py
==============================================================================
 
✅ 01. El origen autorizado recibe permiso
✅ 02. El preflight autoriza el método
✅ 03. Un origen desconocido no recibe permiso
 
------------------------------------------------------------------------------
RESULTADO: 3/3 casos correctos. ¡Resultado logrado!
 
 
from verificar import revisar_archivo, resumen
 
resultados = []
resultados.append(revisar_archivo("app.py", exigir=["CORSMiddleware"], descripcion="Se usa el middleware CORS"))
resumen(resultados)
 
✅ Se usa el middleware CORS
 
------------------------------------------------------------------------------
RESULTADO: 1/1 comprobaciones correctas. ¡Resultado logrado!
```

### Reporte Crítico
*¿Qué código de estado HTTP o falla de seguridad omitió la IA y cómo lo corregiste?*
> La IA omitió inicialmente la restricción de orígenes, usando allow_origins=["*"]. Esto permitía que cualquier sitio web (incluido uno malicioso) pudiera hacer peticiones a la API, lo cual es una falla de seguridad grave. Además, no se configuraban correctamente los métodos y encabezados permitidos.

> Corrección aplicada: Cambié allow_origins=["*"] por una lista blanca explícita: origins = ["https://app.ejemplo.com"]. También especifiqué los métodos (GET, POST, OPTIONS) y los encabezados (Content-Type, Authorization) permitidos. Con esto, el origen malicioso ya no recibe el header access-control-allow-origin, y el navegador bloquea la respuesta.



## RESPONDE CON TUS PROPIAS PALABRAS
 
### ¿Qué resultado te costó más alcanzar y por qué?
 
El resultado que más me costó fue asegurar que los orígenes no autorizados no recibieran permisos CORS. Al principio configuré `allow_origins=["*"]`, lo que permitía cualquier origen y hacía que la verificación fallara. Tuve que comprender cómo funciona la lista blanca de CORS y configurar explícitamente los dominios permitidos para que el middleware solo agregara los encabezados de autorización a los orígenes autorizados.
 
### ¿Qué decisión de diseño tomaste que no estaba escrita en el contrato?
 
Decidí habilitar `allow_credentials=True` en la configuración de `CORSMiddleware`. Aunque el contrato no lo requería explícitamente, consideré que era una buena práctica para futuras ampliaciones de la aplicación que pudieran utilizar cookies de sesión o mecanismos de autenticación. De esta forma, la API queda preparada para trabajar con credenciales de manera segura desde los orígenes autorizados.
 
### ¿Qué error detectó la verificación que tú no habías previsto?
 
La verificación detectó que las solicitudes de tipo **preflight (OPTIONS)** debían incluir correctamente el encabezado `access-control-allow-methods` permitiendo el método `POST`. Inicialmente no había configurado adecuadamente los métodos autorizados, por lo que el navegador bloqueaba las peticiones antes de que llegaran al servidor. Lo corregí agregando `allow_methods=["GET", "POST", "OPTIONS"]` en la configuración del middleware, asegurando que las solicitudes preflight se resolvieran correctamente y que los clientes pudieran realizar peticiones válidas desde los orígenes autorizados.
 
---
 
**Firma digital:** https://github.com/ArmandoChimDominguez
