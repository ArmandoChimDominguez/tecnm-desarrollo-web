// Reporte Ciudadano · SPA del Hito 4 (JavaScript vanilla, sin build tools).
//
// Ideas de las sesiones 34–36 aplicadas al proyecto:
//  - Una sola función pedir() con fetch: agrega el token, revisa respuesta.ok y traduce los errores.
//  - El estado es la fuente de verdad; render*() reconstruye el DOM a partir de él.
//  - Nada se pinta con innerHTML a partir de datos del usuario: siempre textContent (evita XSS).
//  - El token vive en sessionStorage: sobrevive a un recargo, pero se borra al cerrar la pestaña.

const API = "/api";
const CLAVE_TOKEN = "reporte_ciudadano_token";

const ETIQUETAS_ESTADO = { pendiente: "Pendiente", en_progreso: "En progreso", resuelta: "Resuelta" };
const ETIQUETAS_CATEGORIA = { baches: "Baches", alumbrado: "Alumbrado", basura: "Basura" };

// ---------------------------------------------------------------- Estado
const estado = {
  token: leerToken(),
  perfil: null,
  modo: "login",            // "login" | "registro"
  tableros: [],
  busqueda: "",
  seleccionado: null,       // tablero seleccionado (objeto)
  tareas: [],
  filtroEstado: "",
};

// ---------------------------------------------------------------- Utilidades
const $ = (selector) => document.querySelector(selector);

function leerToken() {
  try { return sessionStorage.getItem(CLAVE_TOKEN); } catch { return null; }
}

function guardarToken(token) {
  try {
    if (token) sessionStorage.setItem(CLAVE_TOKEN, token);
    else sessionStorage.removeItem(CLAVE_TOKEN);
  } catch { /* sin almacenamiento: el token queda solo en memoria */ }
}

function nodo(etiqueta, texto, clase) {
  const elemento = document.createElement(etiqueta);
  if (texto !== undefined && texto !== null) elemento.textContent = texto;
  if (clase) elemento.className = clase;
  return elemento;
}

let temporizadorAviso;
function avisar(texto, tipo = "error") {
  const aviso = $("#aviso");
  aviso.textContent = texto;
  aviso.className = tipo === "ok" ? "aviso ok" : "aviso";
  aviso.hidden = false;
  clearTimeout(temporizadorAviso);
  if (tipo === "ok") temporizadorAviso = setTimeout(() => { aviso.hidden = true; }, 3000);
}

function limpiarAviso() {
  $("#aviso").hidden = true;
}

// ---------------------------------------------------------------- Comunicación con la API
class ErrorApi extends Error {
  constructor(status, cuerpo) {
    super(cuerpo?.error?.mensaje || `Error HTTP ${status}`);
    this.status = status;
    this.codigo = cuerpo?.error?.codigo;
    this.detalles = cuerpo?.error?.detalles || [];
  }
}

async function pedir(ruta, { metodo = "GET", datos, conToken = true } = {}) {
  const headers = {};
  if (datos !== undefined) headers["Content-Type"] = "application/json";
  if (conToken && estado.token) headers.Authorization = `Bearer ${estado.token}`;

  const respuesta = await fetch(`${API}${ruta}`, {
    method: metodo,
    headers,
    body: datos !== undefined ? JSON.stringify(datos) : undefined,
  });

  // fetch NO falla con 4xx/5xx: hay que revisar respuesta.ok
  if (!respuesta.ok) {
    const cuerpo = await respuesta.json().catch(() => null);
    throw new ErrorApi(respuesta.status, cuerpo);
  }
  if (respuesta.status === 204) return null; // DELETE: sin cuerpo
  return await respuesta.json();
}

const NOMBRES_CAMPO = {
  usuario: "Usuario", password: "Contraseña", nombre: "Nombre", descripcion: "Descripción",
  titulo: "Título", categoria: "Categoría", ubicacion: "Ubicación", estado: "Estado", texto: "Búsqueda",
};

// Pydantic responde en inglés; se traducen los mensajes más comunes de validación
function traducir(mensaje) {
  const reglas = [
    [/String should have at least (\d+) characters?/, "debe tener al menos $1 caracteres"],
    [/String should have at most (\d+) characters?/, "debe tener como máximo $1 caracteres"],
    [/Field required/, "es obligatorio"],
    [/Input should be (.+)/, "debe ser una de las opciones válidas"],
    [/String should match pattern.*/, "tiene un formato no válido"],
  ];
  for (const [patron, texto] of reglas) {
    if (patron.test(mensaje)) return mensaje.replace(patron, texto);
  }
  return mensaje;
}

// Convierte cualquier error en un mensaje comprensible (401, 403, 422, 404, 409, red...)
function manejarError(error, contexto) {
  if (!(error instanceof ErrorApi)) {
    avisar(`${contexto}: no hay conexión con el servidor.`);
    return;
  }
  switch (error.status) {
    case 401:
      // Token ausente, vencido o alterado: se vuelve al login
      if (estado.token) {
        cerrarSesion();
        avisar("Tu sesión expiró o no es válida (401). Vuelve a iniciar sesión.");
      } else {
        avisar(`${contexto}: ${error.message} (401)`);
      }
      break;
    case 403:
      avisar(`${contexto}: no tienes permiso sobre este recurso (403). Solo su dueño o un administrador puede verlo.`);
      break;
    case 422: {
      const lineas = error.detalles.map((d) => {
        const campo = d.campo.split(".").pop();
        return `• ${NOMBRES_CAMPO[campo] || campo}: ${traducir(d.mensaje)}`;
      });
      avisar(`${contexto}: revisa los datos (422).\n${lineas.join("\n")}`);
      break;
    }
    default:
      avisar(`${contexto}: ${error.message} (${error.status})`);
  }
}

// ---------------------------------------------------------------- Render
function render() {
  const conSesion = Boolean(estado.token);
  $("#vista-acceso").hidden = conSesion;
  $("#vista-app").hidden = !conSesion;
  $("#sesion").hidden = !conSesion;
  if (conSesion) {
    $("#quien").textContent = estado.perfil ? `${estado.perfil.usuario} · ${estado.perfil.rol}` : "";
    renderTableros();
    renderDetalle();
  } else {
    renderAcceso();
  }
}

function renderAcceso() {
  const registro = estado.modo === "registro";
  $("#titulo-acceso").textContent = registro ? "Crear cuenta" : "Iniciar sesión";
  $("#boton-acceso").textContent = registro ? "Registrarme" : "Entrar";
  $("#texto-cambio").textContent = registro ? "¿Ya tienes cuenta?" : "¿No tienes cuenta?";
  $("#cambiar-modo").textContent = registro ? "Inicia sesión" : "Regístrate";
  $("#acceso-password").autocomplete = registro ? "new-password" : "current-password";
}

function renderTableros() {
  const lista = $("#lista-tableros");
  lista.replaceChildren();
  for (const tablero of estado.tableros) {
    const li = nodo("li");
    li.dataset.id = tablero.id;
    if (estado.seleccionado?.id === tablero.id) li.classList.add("activo");
    li.append(nodo("span", `${tablero.total_tareas} rep.`, "contador"), nodo("strong", tablero.nombre));
    if (tablero.descripcion) li.append(nodo("div", tablero.descripcion, "meta"));
    if (estado.perfil?.rol === "admin" && tablero.usuario_id !== estado.perfil.id) {
      li.append(nodo("div", `Dueño: usuario #${tablero.usuario_id}`, "meta"));
    }
    lista.appendChild(li);
  }
  $("#sin-tableros").hidden = estado.tableros.length > 0;
  $("#sin-tableros").textContent = estado.busqueda
    ? `Ningún tablero coincide con "${estado.busqueda}".`
    : "Todavía no hay tableros. Crea el primero.";
}

function renderDetalle() {
  const hay = Boolean(estado.seleccionado);
  $("#sin-seleccion").hidden = hay;
  $("#detalle-tablero").hidden = !hay;
  if (!hay) return;

  $("#nombre-tablero").textContent = estado.seleccionado.nombre;
  const lista = $("#lista-tareas");
  lista.replaceChildren();
  for (const tarea of estado.tareas) {
    const li = nodo("li");
    li.dataset.id = tarea.id;
    const eliminar = nodo("button", "Eliminar", "peligro");
    eliminar.type = "button";
    eliminar.dataset.accion = "eliminar";
    const meta = nodo("div", null, "meta");
    meta.append(
      nodo("span", ETIQUETAS_ESTADO[tarea.estado] || tarea.estado, `etiqueta ${tarea.estado}`),
      nodo("span", ETIQUETAS_CATEGORIA[tarea.categoria] || tarea.categoria, "etiqueta"),
      nodo("span", `📍 ${tarea.ubicacion}`),
    );
    li.append(nodo("div", tarea.titulo, "titulo"), eliminar, meta, nodo("div", tarea.descripcion, "descripcion"));
    lista.appendChild(li);
  }
  $("#sin-tareas").hidden = estado.tareas.length > 0;
}

// ---------------------------------------------------------------- Acciones
async function cargarPerfil() {
  estado.perfil = await pedir("/perfil");
}

async function cargarTableros() {
  const ruta = estado.busqueda
    ? `/tableros/buscar?texto=${encodeURIComponent(estado.busqueda)}`
    : "/tableros";
  const datos = await pedir(ruta);
  estado.tableros = datos.tableros;
  // Si el seleccionado ya no está en la lista, se actualiza su copia (contador) o se deselecciona
  if (estado.seleccionado) {
    estado.seleccionado = estado.tableros.find((t) => t.id === estado.seleccionado.id) || estado.seleccionado;
  }
}

async function cargarTareas() {
  if (!estado.seleccionado) return;
  const filtro = estado.filtroEstado ? `?estado=${estado.filtroEstado}` : "";
  const datos = await pedir(`/tableros/${estado.seleccionado.id}/tareas${filtro}`);
  estado.tareas = datos.tareas;
}

async function iniciarApp() {
  try {
    await cargarPerfil();
    await cargarTableros();
  } catch (error) {
    manejarError(error, "No se pudo cargar tu información");
  }
  render();
}

function cerrarSesion() {
  estado.token = null;
  estado.perfil = null;
  estado.tableros = [];
  estado.seleccionado = null;
  estado.tareas = [];
  estado.busqueda = "";
  guardarToken(null);
  render();
}

async function seleccionarTablero(id) {
  estado.seleccionado = estado.tableros.find((t) => t.id === id) || null;
  estado.filtroEstado = "";
  $("#filtro-estado").value = "";
  try {
    await cargarTareas();
  } catch (error) {
    estado.tareas = [];
    manejarError(error, "No se pudieron cargar los reportes");
  }
  render();
}

// Desactiva el botón de un formulario mientras espera la respuesta (evita dobles envíos)
async function conEspera(formulario, accion) {
  const boton = formulario.querySelector("button[type=submit]");
  boton.disabled = true;
  try { await accion(); } finally { boton.disabled = false; }
}

// ---------------------------------------------------------------- Eventos
$("#cambiar-modo").addEventListener("click", () => {
  estado.modo = estado.modo === "login" ? "registro" : "login";
  limpiarAviso();
  renderAcceso();
});

$("#form-acceso").addEventListener("submit", (evento) => {
  evento.preventDefault(); // la página nunca se recarga
  const formulario = evento.currentTarget;
  const credenciales = { usuario: $("#acceso-usuario").value.trim(), password: $("#acceso-password").value };
  conEspera(formulario, async () => {
    try {
      if (estado.modo === "registro") {
        await pedir("/registro", { metodo: "POST", datos: credenciales, conToken: false });
      }
      const token = await pedir("/token", { metodo: "POST", datos: credenciales, conToken: false });
      estado.token = token.access_token;
      guardarToken(estado.token);
      formulario.reset();
      estado.modo = "login";
      limpiarAviso();
      await iniciarApp();
      avisar(`Hola, ${estado.perfil?.usuario ?? credenciales.usuario}.`, "ok");
    } catch (error) {
      manejarError(error, estado.modo === "registro" ? "No se pudo crear la cuenta" : "No se pudo iniciar sesión");
    }
  });
});

$("#salir").addEventListener("click", () => {
  cerrarSesion();
  avisar("Sesión cerrada.", "ok");
});

$("#form-buscar").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  estado.busqueda = $("#buscar-texto").value.trim();
  try {
    await cargarTableros();
  } catch (error) {
    manejarError(error, "No se pudo buscar");
  }
  renderTableros();
});

$("#lista-tableros").addEventListener("click", (evento) => {
  const li = evento.target.closest("li");
  if (li) seleccionarTablero(Number(li.dataset.id));
});

$("#form-tablero").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const formulario = evento.currentTarget;
  const descripcion = $("#tablero-descripcion").value.trim();
  conEspera(formulario, async () => {
    try {
      const nuevo = await pedir("/tableros", {
        metodo: "POST",
        datos: { nombre: $("#tablero-nombre").value.trim(), descripcion: descripcion || null },
      });
      formulario.reset();
      estado.busqueda = "";
      $("#buscar-texto").value = "";
      await cargarTableros();
      await seleccionarTablero(nuevo.id);
      avisar(`Tablero "${nuevo.nombre}" creado.`, "ok");
    } catch (error) {
      manejarError(error, "No se pudo crear el tablero");
    }
  });
});

$("#filtro-estado").addEventListener("change", async (evento) => {
  estado.filtroEstado = evento.target.value;
  try {
    await cargarTareas();
  } catch (error) {
    manejarError(error, "No se pudo filtrar");
  }
  renderDetalle();
});

$("#form-tarea").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const formulario = evento.currentTarget;
  const datos = {
    titulo: $("#tarea-titulo").value.trim(),
    descripcion: $("#tarea-descripcion").value.trim(),
    categoria: $("#tarea-categoria").value,
    ubicacion: $("#tarea-ubicacion").value.trim(),
    estado: $("#tarea-estado").value,
  };
  conEspera(formulario, async () => {
    try {
      await pedir(`/tableros/${estado.seleccionado.id}/tareas`, { metodo: "POST", datos });
      formulario.reset();
      await cargarTareas();
      await cargarTableros(); // el contador total_tareas cambió en la misma transacción
      render();
      avisar("Reporte creado.", "ok");
    } catch (error) {
      manejarError(error, "No se pudo crear el reporte");
    }
  });
});

// Delegación: un solo listener para todos los botones "Eliminar"
$("#lista-tareas").addEventListener("click", async (evento) => {
  if (evento.target.dataset.accion !== "eliminar") return;
  const li = evento.target.closest("li");
  const tarea = estado.tareas.find((t) => t.id === Number(li.dataset.id));
  if (!tarea || !confirm(`¿Eliminar el reporte "${tarea.titulo}"? Esta acción no se puede deshacer.`)) return;
  try {
    await pedir(`/tareas/${tarea.id}`, { metodo: "DELETE" });
    // Se actualiza el estado y se vuelve a pintar: la página no se recarga
    estado.tareas = estado.tareas.filter((t) => t.id !== tarea.id);
    await cargarTableros();
    render();
    avisar("Reporte eliminado.", "ok");
  } catch (error) {
    manejarError(error, "No se pudo eliminar");
  }
});

// ---------- Pruebas de seguridad para la demo ----------
$("#probar-401").addEventListener("click", async () => {
  try {
    await pedir("/tableros", { conToken: false }); // a propósito, sin Authorization
    avisar("Inesperado: la API respondió sin token.");
  } catch (error) {
    if (error.status === 401) {
      avisar("401 No autenticado: la petición no llevó token. La API no sabe quién eres.");
    } else {
      manejarError(error, "Prueba 401");
    }
  }
});

$("#form-403").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const id = Number($("#id-ajeno").value);
  if (!id) return;
  try {
    await pedir(`/tableros/${id}/tareas`);
    avisar(`El tablero ${id} es tuyo (o eres admin): la API sí te dejó verlo.`, "ok");
  } catch (error) {
    if (error.status === 403) {
      avisar(`403 Sin permiso: la API sabe quién eres (token válido), pero el tablero ${id} no es tuyo.`);
    } else {
      manejarError(error, `Tablero ${id}`);
    }
  }
});

// ---------------------------------------------------------------- Arranque
if (estado.token) {
  iniciarApp();
} else {
  render();
}
