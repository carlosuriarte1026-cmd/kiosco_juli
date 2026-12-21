const STORAGE_KEY = "kiosco_juli_nube_v1";
const fmt = (n) => "$" + Number(n || 0).toLocaleString("es-AR", { maximumFractionDigits: 2 });

const fechaInput = document.getElementById("fechaFiltro");
fechaInput.value = new Date().toISOString().split("T")[0];

function cargarEstado() {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (raw) return JSON.parse(raw);
  return {
    kiosco: "Kiosco Juli",
    ultima_actualizacion: new Date().toISOString(),
    productos: [],
    movimientos: [],
    proveedores: [],
    fiados: [],
    foda: []
  };
}

let estado = cargarEstado();

function guardarEstado() {
  estado.ultima_actualizacion = new Date().toISOString();
  localStorage.setItem(STORAGE_KEY, JSON.stringify(estado));
  render();
}

document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab, .tab-panel").forEach((el) => el.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
  });
});

fechaInput.addEventListener("change", render);

const movProducto = document.getElementById("movProducto");
const movCantidad = document.getElementById("movCantidad");
const movTipo = document.getElementById("movTipo");

function autocompletar() {
  const prod = estado.productos.find((p) => p.id === Number(movProducto.value));
  if (!prod) return;
  const cant = Number(movCantidad.value || 1);
  document.getElementById("movConcepto").value = prod.nombre;
  document.getElementById("movCosto").value = (prod.costo * cant).toFixed(2);
  document.getElementById("movMonto").value =
    movTipo.value === "perdida" ? (prod.costo * cant).toFixed(2) : (prod.precio_venta * cant).toFixed(2);
}

movProducto.addEventListener("change", autocompletar);
movCantidad.addEventListener("input", autocompletar);
movTipo.addEventListener("change", autocompletar);

function render() {
  const fecha = fechaInput.value;
  const movsDia = estado.movimientos.filter((m) => m.fecha === fecha);

  const ventas = movsDia.filter((m) => m.tipo === "venta").reduce((a, b) => a + b.monto, 0);
  const costoVentas = movsDia.filter((m) => m.tipo === "venta").reduce((a, b) => a + b.costo_total, 0);
  const gastosPerdidas = movsDia.filter((m) => m.tipo !== "venta").reduce((a, b) => a + b.monto, 0);
  const neta = ventas - costoVentas - gastosPerdidas;
  const fiadoPendiente = estado.fiados.filter((f) => f.estado === "pendiente").reduce((a, b) => a + b.monto, 0);
  const stockBajo = estado.productos.filter((p) => p.stock <= p.stock_minimo).length;

  document.getElementById("kpiVentas").textContent = fmt(ventas);
  document.getElementById("kpiCostos").textContent = fmt(costoVentas);
  document.getElementById("kpiPerdidas").textContent = fmt(gastosPerdidas);
  document.getElementById("kpiNeta").textContent = fmt(neta);
  document.getElementById("kpiFiado").textContent = fmt(fiadoPendiente);
  document.getElementById("kpiStockBajo").textContent = `${stockBajo} prod.`;

  movProducto.innerHTML = `<option value="">-- Sin producto --</option>` +
    estado.productos.map((p) => `<option value="${p.id}">${p.nombre} (stock: ${p.stock})</option>`).join("");

  document.getElementById("tablaMovimientos").innerHTML = movsDia.map((m) => `
    <tr>
      <td>${m.hora}</td><td>${m.tipo}</td><td>${m.concepto}</td><td>${fmt(m.monto)}</td>
      <td><button class="btn-mini btn-del" onclick="borrar('movimientos', ${m.id})">✕</button></td>
    </tr>
  `).join("");

  document.getElementById("tablaProductos").innerHTML = estado.productos.map((p) => `
    <tr>
      <td>${p.nombre}</td><td>${fmt(p.costo)}</td><td>${fmt(p.precio_venta)}</td>
      <td class="${p.stock <= p.stock_minimo ? 'text-danger' : ''}">${p.stock}</td>
      <td><button class="btn-mini btn-del" onclick="borrar('productos', ${p.id})">✕</button></td>
    </tr>
  `).join("");

  document.getElementById("tablaFiados").innerHTML = estado.fiados.map((f) => `
    <tr>
      <td>${f.fecha}</td><td>${f.cliente}</td><td>${f.detalle}</td><td>${fmt(f.monto)}</td><td>${f.estado}</td>
      <td>
        ${f.estado === "pendiente" ? `<button class="btn-mini btn-ok" onclick="cobrarFiado(${f.id})">Cobrar</button>` : ""}
        <button class="btn-mini btn-del" onclick="borrar('fiados', ${f.id})">✕</button>
      </td>
    </tr>
  `).join("");

  document.getElementById("tablaProveedores").innerHTML = estado.proveedores.map((p) => `
    <tr>
      <td>${p.nombre}</td><td>${p.rubro}</td><td>${p.telefono}</td><td>${p.dia_visita}</td>
      <td><button class="btn-mini btn-del" onclick="borrar('proveedores', ${p.id})">✕</button></td>
    </tr>
  `).join("");

  ["F", "O", "D", "A"].forEach((c) => {
    document.getElementById("lista" + c).innerHTML = estado.foda
      .filter((x) => x.cuadrante === c)
      .map((x) => `<li><span>${x.texto}</span><button class="btn-mini btn-del" onclick="borrar('foda', ${x.id})">✕</button></li>`)
      .join("");
  });
}

window.borrar = (lista, id) => {
  estado[lista] = estado[lista].filter((x) => x.id !== id);
  guardarEstado();
};

window.cobrarFiado = (id) => {
  const f = estado.fiados.find((x) => x.id === id);
  if (!f) return;
  f.estado = "pagado";
  estado.movimientos.unshift({
    id: Date.now(),
    fecha: new Date().toISOString().split("T")[0],
    hora: new Date().toTimeString().slice(0, 5),
    tipo: "venta",
    concepto: `Cobro fiado: ${f.cliente}`,
    costo_total: 0,
    monto: f.monto
  });
  guardarEstado();
};

document.getElementById("formMovimiento").addEventListener("submit", (e) => {
  e.preventDefault();
  const tipo = movTipo.value;
  const cant = Number(movCantidad.value || 1);
  const costo = Number(document.getElementById("movCosto").value || 0);
  const monto = Number(document.getElementById("movMonto").value || 0);
  const prod = estado.productos.find((p) => p.id === Number(movProducto.value));
  if (prod && (tipo === "venta" || tipo === "perdida")) {
    prod.stock = Math.max(0, prod.stock - cant);
  }
  estado.movimientos.unshift({
    id: Date.now(),
    fecha: fechaInput.value,
    hora: new Date().toTimeString().slice(0, 5),
    tipo,
    concepto: document.getElementById("movConcepto").value,
    costo_total: tipo === "venta" ? costo : 0,
    monto
  });
  e.target.reset();
  movCantidad.value = 1;
  guardarEstado();
});

document.getElementById("formProducto").addEventListener("submit", (e) => {
  e.preventDefault();
  estado.productos.unshift({
    id: Date.now(),
    nombre: document.getElementById("prodNombre").value,
    categoria: document.getElementById("prodCat").value,
    costo: Number(document.getElementById("prodCosto").value),
    precio_venta: Number(document.getElementById("prodVenta").value),
    stock: Number(document.getElementById("prodStock").value || 0),
    stock_minimo: Number(document.getElementById("prodMin").value || 5)
  });
  e.target.reset();
  guardarEstado();
});

document.getElementById("formFiado").addEventListener("submit", (e) => {
  e.preventDefault();
  estado.fiados.unshift({
    id: Date.now(),
    fecha: new Date().toISOString().split("T")[0],
    cliente: document.getElementById("fiadoCliente").value,
    detalle: document.getElementById("fiadoDetalle").value,
    monto: Number(document.getElementById("fiadoMonto").value),
    estado: "pendiente"
  });
  e.target.reset();
  guardarEstado();
});

document.getElementById("formProveedor").addEventListener("submit", (e) => {
  e.preventDefault();
  estado.proveedores.unshift({
    id: Date.now(),
    nombre: document.getElementById("provNombre").value,
    rubro: document.getElementById("provRubro").value,
    telefono: document.getElementById("provTel").value,
    dia_visita: document.getElementById("provDia").value
  });
  e.target.reset();
  guardarEstado();
});

document.getElementById("formFoda").addEventListener("submit", (e) => {
  e.preventDefault();
  estado.foda.unshift({
    id: Date.now(),
    cuadrante: document.getElementById("fodaCuadrante").value,
    texto: document.getElementById("fodaTexto").value
  });
  e.target.reset();
  guardarEstado();
});

document.getElementById("btnExportar").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(estado, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "kiosco_juli_backup.json";
  a.click();
});

document.getElementById("inputImportar").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  estado = JSON.parse(await file.text());
  guardarEstado();
});

render();