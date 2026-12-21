CREATE TABLE IF NOT EXISTS mercaderia (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    rubro TEXT DEFAULT 'Varios',
    costo_unitario REAL NOT NULL DEFAULT 0,
    precio_mostrador REAL NOT NULL DEFAULT 0,
    stock_actual INTEGER NOT NULL DEFAULT 0,
    stock_alerta INTEGER NOT NULL DEFAULT 5
);

CREATE TABLE IF NOT EXISTS caja_diaria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    hora TEXT NOT NULL,
    movimiento TEXT NOT NULL, -- venta | gasto | merma
    detalle TEXT NOT NULL,
    mercaderia_id INTEGER,
    unidades INTEGER NOT NULL DEFAULT 1,
    costo_mercaderia REAL NOT NULL DEFAULT 0,
    importe REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS cuaderno_fiados (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    vecino TEXT NOT NULL,
    llevo TEXT NOT NULL,
    importe REAL NOT NULL,
    estado TEXT NOT NULL DEFAULT 'pendiente' -- pendiente | cobrado
);

CREATE TABLE IF NOT EXISTS repartidores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    rubro TEXT DEFAULT 'General',
    whatsapp TEXT DEFAULT '',
    dia_pasa TEXT DEFAULT '',
    notas TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS foda_kiosco (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cuadrante TEXT NOT NULL, -- F | O | D | A
    nota TEXT NOT NULL,
    fecha TEXT NOT NULL
);