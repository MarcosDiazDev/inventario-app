"""database.py TEMPORAL solo para desarrollo (NO subir como database.py).

Imita las funciones acordadas en el README, con SQLite en memoria y datos de
ejemplo, para poder probar movimientos.py y main.py antes de que Cristian
entregue el database.py real.
"""
import sqlite3

_con = sqlite3.connect(":memory:")
_con.row_factory = sqlite3.Row


def crear_tablas():
    _con.executescript("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, contrasena_hash TEXT, rol TEXT);
    CREATE TABLE IF NOT EXISTS productos (
        id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, categoria TEXT,
        precio REAL, stock INTEGER, stock_minimo INTEGER);
    CREATE TABLE IF NOT EXISTS movimientos (
        id INTEGER PRIMARY KEY AUTOINCREMENT, producto_id INTEGER, tipo TEXT,
        cantidad INTEGER, fecha TEXT DEFAULT (datetime('now','localtime')),
        usuario_id INTEGER, nota TEXT);
    """)
    if _con.execute("SELECT COUNT(*) FROM productos").fetchone()[0] == 0:
        _con.execute("INSERT INTO usuarios (nombre, contrasena_hash, rol) VALUES ('admin','x','admin')")
        _con.executemany(
            "INSERT INTO productos (nombre, categoria, precio, stock, stock_minimo) VALUES (?,?,?,?,?)",
            [("Arroz 5 lb", "Granos", 150.0, 40, 10),
             ("Aceite 1 L", "Aceites", 210.0, 4, 8),
             ("Refresco 2 L", "Bebidas", 95.0, 25, 12)])
    _con.commit()


def listar_productos(texto_busqueda=None):
    if texto_busqueda:
        return _con.execute("SELECT * FROM productos WHERE nombre LIKE ? ORDER BY nombre",
                            (f"%{texto_busqueda}%",)).fetchall()
    return _con.execute("SELECT * FROM productos ORDER BY nombre").fetchall()


def obtener_producto(id):
    return _con.execute("SELECT * FROM productos WHERE id = ?", (id,)).fetchone()


def actualizar_stock(id, nuevo_stock):
    _con.execute("UPDATE productos SET stock = ? WHERE id = ?", (nuevo_stock, id))
    _con.commit()


def registrar_movimiento(producto_id, tipo, cantidad, usuario_id, nota):
    _con.execute(
        "INSERT INTO movimientos (producto_id, tipo, cantidad, usuario_id, nota) VALUES (?,?,?,?,?)",
        (producto_id, tipo, cantidad, usuario_id, nota))
    _con.commit()


def listar_movimientos(producto_id=None, tipo=None):
    sql = """SELECT m.id, m.fecha, p.nombre AS producto, m.producto_id, m.tipo, m.cantidad,
                    COALESCE(u.nombre, '') AS usuario, m.nota
             FROM movimientos m
             JOIN productos p ON p.id = m.producto_id
             LEFT JOIN usuarios u ON u.id = m.usuario_id WHERE 1=1"""
    params = []
    if producto_id is not None:
        sql += " AND m.producto_id = ?"
        params.append(producto_id)
    if tipo is not None:
        sql += " AND m.tipo = ?"
        params.append(tipo)
    sql += " ORDER BY m.id DESC"
    return _con.execute(sql, params).fetchall()
