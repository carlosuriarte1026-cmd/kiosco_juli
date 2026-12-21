import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "kiosco_juli.db"
JSON_BACKUP_PATH = BASE_DIR / "datos_nube.json"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS productos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    categoria TEXT DEFAULT 'Varios',
    costo REAL NOT NULL DEFAULT 0,
    precio_venta REAL NOT NULL DEFAULT 0,
    stock INTEGER NOT NULL DEFAULT 0,
    stock_minimo INTEGER NOT NULL DEFAULT 5
);
CREATE TABLE IF NOT EXISTS movimientos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    hora TEXT NOT NULL,
    tipo TEXT NOT NULL,
    concepto TEXT NOT NULL,
    producto_id INTEGER,
    cantidad INTEGER DEFAULT 1,
    costo_total REAL NOT NULL DEFAULT 0,
    monto REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS proveedores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    rubro TEXT DEFAULT 'General',
    telefono TEXT DEFAULT '',
    dia_visita TEXT DEFAULT '',
    notas TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS fiados (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    cliente TEXT NOT NULL,
    detalle TEXT NOT NULL,
    monto REAL NOT NULL,
    estado TEXT NOT NULL DEFAULT 'pendiente'
);
CREATE TABLE IF NOT EXISTS foda (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cuadrante TEXT NOT NULL,
    texto TEXT NOT NULL,
    fecha TEXT NOT NULL
);
"""

app = FastAPI(title="Sistema Kiosco Juli")
(BASE_DIR / "static").mkdir(exist_ok=True)
(BASE_DIR / "templates").mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()
    export_json_backup()

def export_json_backup():
    conn = get_conn()
    try:
        data = {
            "ultima_actualizacion": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "productos": [dict(r) for r in conn.execute("SELECT * FROM productos ORDER BY id DESC")],
            "movimientos": [dict(r) for r in conn.execute("SELECT * FROM movimientos ORDER BY id DESC")],
            "proveedores": [dict(r) for r in conn.execute("SELECT * FROM proveedores ORDER BY id DESC")],
            "fiados": [dict(r) for r in conn.execute("SELECT * FROM fiados ORDER BY id DESC")],
            "foda": [dict(r) for r in conn.execute("SELECT * FROM foda ORDER BY id DESC")],
        }
    finally:
        conn.close()
    JSON_BACKUP_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

class ProductoIn(BaseModel):
    nombre: str
    categoria: str = "Varios"
    costo: float
    precio_venta: float
    stock: int = 0
    stock_minimo: int = 5

class MovimientoIn(BaseModel):
    tipo: str
    concepto: str
    producto_id: Optional[int] = None
    cantidad: int = 1
    costo_total: float = 0
    monto: float = 0
    fecha: Optional[str] = None

class ProveedorIn(BaseModel):
    nombre: str
    rubro: str = "General"
    telefono: str = ""
    dia_visita: str = ""
    notas: str = ""

class FiadoIn(BaseModel):
    cliente: str
    detalle: str
    monto: float

class FodaIn(BaseModel):
    cuadrante: str
    texto: str

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def home():
    return FileResponse(BASE_DIR / "templates" / "index.html")

@app.get("/api/resumen")
def obtener_resumen(fecha: Optional[str] = None):
    if not fecha:
        fecha = datetime.now().strftime("%Y-%m-%d")
    conn = get_conn()
    try:
        rows = conn.execute("SELECT * FROM movimientos WHERE fecha = ?", (fecha,)).fetchall()
        ventas = sum(r["monto"] for r in rows if r["tipo"] == "venta")
        costo_ventas = sum(r["costo_total"] for r in rows if r["tipo"] == "venta")
        gastos = sum(r["monto"] for r in rows if r["tipo"] == "gasto")
        perdidas = sum(r["monto"] for r in rows if r["tipo"] == "perdida")
        fiado_pendiente = conn.execute("SELECT COALESCE(SUM(monto), 0) AS total FROM fiados WHERE estado = 'pendiente'").fetchone()["total"]
        stock_bajo = conn.execute("SELECT COUNT(*) AS cant FROM productos WHERE stock <= stock_minimo").fetchone()["cant"]
    finally:
        conn.close()
    ganancia_bruta = ventas - costo_ventas
    ganancia_neta = ganancia_bruta - gastos - perdidas
    return {"fecha": fecha, "ventas": round(ventas, 2), "costo_ventas": round(costo_ventas, 2), "gastos": round(gastos, 2), "perdidas": round(perdidas, 2), "ganancia_bruta": round(ganancia_bruta, 2), "ganancia_neta": round(ganancia_neta, 2), "fiado_pendiente": round(fiado_pendiente, 2), "stock_bajo": stock_bajo}

@app.get("/api/datos")
def obtener_todo():
    conn = get_conn()
    try:
        return {
            "productos": [dict(r) for r in conn.execute("SELECT * FROM productos ORDER BY id DESC")],
            "movimientos": [dict(r) for r in conn.execute("SELECT * FROM movimientos ORDER BY id DESC LIMIT 100")],
            "proveedores": [dict(r) for r in conn.execute("SELECT * FROM proveedores ORDER BY id DESC")],
            "fiados": [dict(r) for r in conn.execute("SELECT * FROM fiados ORDER BY id DESC")],
            "foda": [dict(r) for r in conn.execute("SELECT * FROM foda ORDER BY id DESC")],
        }
    finally:
        conn.close()

@app.post("/api/productos")
def crear_producto(p: ProductoIn):
    conn = get_conn()
    try:
        conn.execute("INSERT INTO productos (nombre, categoria, costo, precio_venta, stock, stock_minimo) VALUES (?, ?, ?, ?, ?, ?)", (p.nombre, p.categoria, p.costo, p.precio_venta, p.stock, p.stock_minimo))
        conn.commit()
    finally:
        conn.close()
    export_json_backup()
    return {"ok": True}

@app.delete("/api/productos/{pid}")
def borrar_producto(pid: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM productos WHERE id = ?", (pid,))
        conn.commit()
    finally:
        conn.close()
    export_json_backup()
    return {"ok": True}

@app.post("/api/movimientos")
def crear_movimiento(m: MovimientoIn):
    fecha = m.fecha or datetime.now().strftime("%Y-%m-%d")
    hora = datetime.now().strftime("%H:%M")
    costo_total, monto, concepto = m.costo_total, m.monto, m.concepto
    conn = get_conn()
    try:
        if m.producto_id:
            prod = conn.execute("SELECT * FROM productos WHERE id = ?", (m.producto_id,)).fetchone()
            if not prod:
                raise HTTPException(status_code=404, detail="Producto no encontrado")
            if not concepto.strip():
                concepto = prod["nombre"]
            if m.tipo == "venta":
                if monto <= 0: monto = prod["precio_venta"] * m.cantidad
                costo_total = prod["costo"] * m.cantidad
                conn.execute("UPDATE productos SET stock = ? WHERE id = ?", (max(0, prod["stock"] - m.cantidad), m.producto_id))
            elif m.tipo == "perdida":
                if monto <= 0: monto = prod["costo"] * m.cantidad
                costo_total = monto
                conn.execute("UPDATE productos SET stock = ? WHERE id = ?", (max(0, prod["stock"] - m.cantidad), m.producto_id))
        conn.execute("INSERT INTO movimientos (fecha, hora, tipo, concepto, producto_id, cantidad, costo_total, monto) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (fecha, hora, m.tipo, concepto, m.producto_id, m.cantidad, costo_total, monto))
        conn.commit()
    finally:
        conn.close()
    export_json_backup()
    return {"ok": True}

@app.delete("/api/movimientos/{mid}")
def borrar_movimiento(mid: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM movimientos WHERE id = ?", (mid,))
        conn.commit()
    finally:
        conn.close()
    export_json_backup()
    return {"ok": True}

@app.post("/api/proveedores")
def crear_proveedor(p: ProveedorIn):
    conn = get_conn()
    try:
        conn.execute("INSERT INTO proveedores (nombre, rubro, telefono, dia_visita, notas) VALUES (?, ?, ?, ?, ?)", (p.nombre, p.rubro, p.telefono, p.dia_visita, p.notas))
        conn.commit()
    finally:
        conn.close()
    export_json_backup()
    return {"ok": True}

@app.delete("/api/proveedores/{pid}")
def borrar_proveedor(pid: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM proveedores WHERE id = ?", (pid,))
        conn.commit()
    finally:
        conn.close()
    export_json_backup()
    return {"ok": True}

@app.post("/api/fiados")
def crear_fiado(f: FiadoIn):
    fecha = datetime.now().strftime("%Y-%m-%d")
    conn = get_conn()
    try:
        conn.execute("INSERT INTO fiados (fecha, cliente, detalle, monto, estado) VALUES (?, ?, ?, ?, 'pendiente')", (fecha, f.cliente, f.detalle, f.monto))
        conn.commit()
    finally:
        conn.close()
    export_json_backup()
    return {"ok": True}

@app.patch("/api/fiados/{fid}/saldar")
def saldar_fiado(fid: int):
    conn = get_conn()
    try:
        fiado = conn.execute("SELECT * FROM fiados WHERE id = ?", (fid,)).fetchone()
        if not fiado:
            raise HTTPException(status_code=404, detail="Fiado no encontrado")
        conn.execute("UPDATE fiados SET estado = 'pagado' WHERE id = ?", (fid,))
        conn.execute("INSERT INTO movimientos (fecha, hora, tipo, concepto, producto_id, cantidad, costo_total, monto) VALUES (?, ?, 'venta', ?, NULL, 1, 0, ?)", (datetime.now().strftime("%Y-%m-%d"), datetime.now().strftime("%H:%M"), f"Cobro fiado: {fiado['cliente']} ({fiado['detalle']})", fiado["monto"]))
        conn.commit()
    finally:
        conn.close()
    export_json_backup()
    return {"ok": True}

@app.delete("/api/fiados/{fid}")
def borrar_fiado(fid: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM fiados WHERE id = ?", (fid,))
        conn.commit()
    finally:
        conn.close()
    export_json_backup()
    return {"ok": True}

@app.post("/api/foda")
def crear_foda(item: FodaIn):
    conn = get_conn()
    try:
        conn.execute("INSERT INTO foda (cuadrante, texto, fecha) VALUES (?, ?, ?)", (item.cuadrante.upper(), item.texto, datetime.now().strftime("%Y-%m-%d")))
        conn.commit()
    finally:
        conn.close()
    export_json_backup()
    return {"ok": True}

@app.delete("/api/foda/{fid}")
def borrar_foda(fid: int):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM foda WHERE id = ?", (fid,))
        conn.commit()
    finally:
        conn.close()
    export_json_backup()
    return {"ok": True}

@app.get("/api/backup")
def descargar_backup():
    export_json_backup()
    return FileResponse(JSON_BACKUP_PATH, filename="kiosco_juli_backup.json", media_type="application/json")
