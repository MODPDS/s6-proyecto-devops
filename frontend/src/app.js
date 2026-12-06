// La interfaz consulta rutas relativas (/health, /api/...). Nginx las reenvía
// al servicio "api" dentro de la red de Docker Compose.
const $ = (id) => document.getElementById(id);
let categoriaActiva = null;

async function cargarEstado() {
  const caja = $("estado");
  try {
    const r = await fetch("/health");
    const d = await r.json();
    caja.className = "estado " + (d.status === "ok" ? "ok" : "error");
    caja.textContent = d.status === "ok"
      ? `API operativa · v${d.version} · ${d.entorno}`
      : "API con problemas";
  } catch (e) {
    caja.className = "estado error";
    caja.textContent = "API no disponible";
  }
}

async function cargarCategorias() {
  const r = await fetch("/api/categorias");
  const lista = await r.json();
  const cont = $("categorias");
  cont.innerHTML = "";
  const todas = { categoria: null, documentos: lista.reduce((s, c) => s + c.documentos, 0) };
  [todas, ...lista].forEach((c) => {
    const b = document.createElement("button");
    b.className = "chip" + (c.categoria === categoriaActiva ? " activa" : "");
    b.textContent = `${c.categoria || "Todas"} (${c.documentos})`;
    b.onclick = () => { categoriaActiva = c.categoria; cargarCategorias(); cargarDocumentos(); };
    cont.appendChild(b);
  });
}

async function cargarDocumentos() {
  const url = categoriaActiva
    ? `/api/documentos?categoria=${encodeURIComponent(categoriaActiva)}`
    : "/api/documentos";
  const tabla = $("tabla");
  try {
    const r = await fetch(url);
    const d = await r.json();
    $("titulo-tabla").textContent = categoriaActiva ? `Categoría: ${categoriaActiva}` : "Todos los documentos";
    $("total").textContent = `${d.total} documento(s)`;
    tabla.innerHTML = d.documentos.map((doc) => `
      <tr>
        <td>${doc.codigo}</td><td>${doc.titulo}</td>
        <td><span class="etiqueta">${doc.categoria}</span></td>
        <td>${doc.version}</td><td>${doc.actualizado}</td>
        <td>${doc.responsable}</td><td>${doc.formato}</td>
      </tr>`).join("");
    $("origen").innerHTML = `Respuesta recibida desde el contenedor de la API: <code>${d.origen}</code> · ruta <code>${url}</code> · ${new Date().toLocaleTimeString("es-CL")}`;
  } catch (e) {
    tabla.innerHTML = `<tr><td colspan="7">No fue posible obtener el catálogo desde la API.</td></tr>`;
  }
}

cargarEstado();
cargarCategorias();
cargarDocumentos();
setInterval(cargarEstado, 15000);
