# Proyecto final de Programación I - Inventario App
# Grupo 2 - Cristian Roa (módulo de base de datos)

import sqlite3
from pathlib import Path
from contextlib import closing

# Guardo la base de datos en la misma carpeta del programa.
RUTA_DB = Path(__file__).resolve().parent / 'inventario.db'


def conectar():
    conexion = sqlite3.connect(RUTA_DB)
    # Esto permite acceder a los datos por el nombre de cada columna.
    conexion.row_factory = sqlite3.Row
    conexion.execute('PRAGMA foreign_keys = ON')
    return conexion


def crear_tablas():
    with closing(conectar()) as conexion:
        with conexion:
            # Uso IF NOT EXISTS para no perder los datos al abrir la app otra vez.
            conexion.executescript('''
                CREATE TABLE IF NOT EXISTS productos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL CHECK(length(trim(nombre)) > 0),
                    categoria TEXT NOT NULL CHECK(length(trim(categoria)) > 0),
                    precio REAL NOT NULL CHECK(precio >= 0),
                    stock INTEGER NOT NULL CHECK(stock >= 0 AND typeof(stock) = 'integer'),
                    stock_minimo INTEGER NOT NULL CHECK(stock_minimo >= 0 AND typeof(stock_minimo) = 'integer')
                );

                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL UNIQUE CHECK(length(trim(nombre)) > 0),
                    contrasena_hash TEXT NOT NULL CHECK(length(contrasena_hash) > 0),
                    rol TEXT NOT NULL CHECK(rol IN ('admin', 'empleado'))
                );

                CREATE TABLE IF NOT EXISTS movimientos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    producto_id INTEGER NOT NULL,
                    tipo TEXT NOT NULL CHECK(tipo IN ('entrada', 'salida')),
                    cantidad INTEGER NOT NULL CHECK(cantidad > 0 AND typeof(cantidad) = 'integer'),
                    fecha TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                    usuario_id INTEGER,
                    nota TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY (producto_id) REFERENCES productos(id),
                    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
                );

                -- Agregado por marcos: tablas ventas y detalle_venta
                CREATE TABLE IF NOT EXISTS ventas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fecha TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                    usuario_id INTEGER,
                    total REAL NOT NULL CHECK(total >= 0),
                    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
                );

                CREATE TABLE IF NOT EXISTS detalle_venta (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    venta_id INTEGER NOT NULL,
                    producto_id INTEGER NOT NULL,
                    cantidad INTEGER NOT NULL CHECK(cantidad > 0 AND typeof(cantidad) = 'integer'),
                    precio_unitario REAL NOT NULL CHECK(precio_unitario >= 0),
                    FOREIGN KEY (venta_id) REFERENCES ventas(id),
                    FOREIGN KEY (producto_id) REFERENCES productos(id)
                );
            ''')


# Funciones para agregar, buscar, editar y eliminar productos.
def agregar_producto(nombre, categoria, precio, stock, stock_minimo):
    with closing(conectar()) as conexion:
        with conexion:
            cursor = conexion.execute('''
                INSERT INTO productos (nombre, categoria, precio, stock, stock_minimo)
                VALUES (?, ?, ?, ?, ?)
            ''', (nombre, categoria, precio, stock, stock_minimo))
            # Devuelvo el id del producto que se acaba de guardar.
            return cursor.lastrowid


def editar_producto(id, nombre, categoria, precio, stock, stock_minimo):
    with closing(conectar()) as conexion:
        with conexion:
            cursor = conexion.execute('''
                UPDATE productos
                SET nombre = ?, categoria = ?, precio = ?, stock = ?, stock_minimo = ?
                WHERE id = ?
            ''', (nombre, categoria, precio, stock, stock_minimo, id))
            return cursor.rowcount > 0


def eliminar_producto(id):
    with closing(conectar()) as conexion:
        with conexion:
            # Si el producto tiene movimientos no lo elimino para conservar el historial.
            movimiento = conexion.execute(
                'SELECT id FROM movimientos WHERE producto_id = ? LIMIT 1', (id,)
            ).fetchone()
            if movimiento is not None:
                raise ValueError('No se puede eliminar un producto con movimientos registrados.')
            cursor = conexion.execute('DELETE FROM productos WHERE id = ?', (id,))
            return cursor.rowcount > 0


def obtener_producto(id):
    with closing(conectar()) as conexion:
        fila = conexion.execute('SELECT * FROM productos WHERE id = ?', (id,)).fetchone()
        return dict(fila) if fila is not None else None


def listar_productos(texto_busqueda=None):
    with closing(conectar()) as conexion:
        # Si se escribe algo en el buscador, busco por nombre o categoría.
        if texto_busqueda:
            texto = '%' + texto_busqueda.strip() + '%'
            filas = conexion.execute('''
                SELECT * FROM productos
                WHERE nombre LIKE ? OR categoria LIKE ?
                ORDER BY nombre, id
            ''', (texto, texto)).fetchall()
        else:
            filas = conexion.execute('SELECT * FROM productos ORDER BY nombre, id').fetchall()
        return [dict(fila) for fila in filas]


def actualizar_stock(id, nuevo_stock):
    with closing(conectar()) as conexion:
        with conexion:
            cursor = conexion.execute(
                'UPDATE productos SET stock = ? WHERE id = ?', (nuevo_stock, id)
            )
            return cursor.rowcount > 0


# Funciones que se van a utilizar en el módulo de movimientos.
def registrar_movimiento(producto_id, tipo, cantidad, usuario_id, nota):
    # En modo Demo, main.py usa el id 0 aunque no haya un usuario creado.
    if usuario_id == 0:
        usuario_id = None
    # Marcos ya actualiza el stock antes de llamar esta función.
    # Aquí solo guardo el movimiento para no sumar o restar dos veces.
    with closing(conectar()) as conexion:
        with conexion:
            cursor = conexion.execute('''
                INSERT INTO movimientos (producto_id, tipo, cantidad, usuario_id, nota)
                VALUES (?, ?, ?, ?, ?)
            ''', (producto_id, tipo, cantidad, usuario_id, nota or ''))
            return cursor.lastrowid


def listar_movimientos(producto_id=None, tipo=None):
    # Con JOIN obtengo los nombres del producto y del usuario en lugar de solo sus ids.
    consulta = '''
        SELECT m.id, m.fecha, p.nombre AS producto, m.producto_id,
               m.tipo, m.cantidad, COALESCE(u.nombre, 'Demo') AS usuario, m.nota
        FROM movimientos m
        JOIN productos p ON m.producto_id = p.id
        LEFT JOIN usuarios u ON m.usuario_id = u.id
        WHERE 1 = 1
    '''
    parametros = []
    if producto_id is not None:
        consulta += ' AND m.producto_id = ?'
        parametros.append(producto_id)
    if tipo is not None:
        consulta += ' AND m.tipo = ?'
        parametros.append(tipo)
    # Ordeno desde el último movimiento registrado hasta el primero.
    consulta += ' ORDER BY m.fecha DESC, m.id DESC'
    with closing(conectar()) as conexion:
        filas = conexion.execute(consulta, parametros).fetchall()
        return [dict(fila) for fila in filas]


# Agregado por marcos: funciones del módulo de ventas
# Funciones que se van a utilizar en el módulo de ventas.
# Agregado por marcos
def registrar_venta(usuario_id, items):
    # items es una lista de (producto_id, cantidad).
    # Todo se guarda en una sola transacción: si algo falla (por ejemplo, no hay
    # stock suficiente) no se descuenta nada ni se guarda la venta a medias.
    if usuario_id == 0:
        usuario_id = None
    cantidades = {}
    for producto_id, cantidad in items:
        if not isinstance(cantidad, int) or cantidad <= 0:
            raise ValueError('La cantidad debe ser un número entero mayor que 0.')
        cantidades[producto_id] = cantidades.get(producto_id, 0) + cantidad
    if not cantidades:
        raise ValueError('El carrito está vacío.')

    with closing(conectar()) as conexion:
        with conexion:
            lineas = []
            total = 0.0
            for producto_id, cantidad in cantidades.items():
                producto = conexion.execute(
                    'SELECT * FROM productos WHERE id = ?', (producto_id,)
                ).fetchone()
                if producto is None:
                    raise ValueError('Uno de los productos ya no existe.')
                if cantidad > producto['stock']:
                    raise ValueError(
                        f"Stock insuficiente de {producto['nombre']}. Disponible: {producto['stock']}."
                    )
                lineas.append((producto, cantidad))
                total += producto['precio'] * cantidad

            cursor = conexion.execute(
                'INSERT INTO ventas (usuario_id, total) VALUES (?, ?)',
                (usuario_id, round(total, 2))
            )
            venta_id = cursor.lastrowid
            for producto, cantidad in lineas:
                conexion.execute('''
                    INSERT INTO detalle_venta (venta_id, producto_id, cantidad, precio_unitario)
                    VALUES (?, ?, ?, ?)
                ''', (venta_id, producto['id'], cantidad, producto['precio']))
                conexion.execute(
                    'UPDATE productos SET stock = stock - ? WHERE id = ?', (cantidad, producto['id'])
                )
                # Cada venta también queda en el historial de movimientos como una salida.
                conexion.execute('''
                    INSERT INTO movimientos (producto_id, tipo, cantidad, usuario_id, nota)
                    VALUES (?, 'salida', ?, ?, ?)
                ''', (producto['id'], cantidad, usuario_id, f'Venta #{venta_id}'))
            return venta_id


# Agregado por marcos
def listar_ventas(usuario_id=None):
    # Devuelve id, fecha, usuario, total y cantidad de artículos, de la más reciente a la más antigua.
    consulta = '''
        SELECT v.id, v.fecha, COALESCE(u.nombre, 'Demo') AS usuario, v.total,
               COALESCE(SUM(d.cantidad), 0) AS articulos
        FROM ventas v
        LEFT JOIN usuarios u ON v.usuario_id = u.id
        LEFT JOIN detalle_venta d ON d.venta_id = v.id
        WHERE 1 = 1
    '''
    parametros = []
    if usuario_id is not None:
        consulta += ' AND v.usuario_id = ?'
        parametros.append(usuario_id)
    consulta += ' GROUP BY v.id ORDER BY v.fecha DESC, v.id DESC'
    with closing(conectar()) as conexion:
        filas = conexion.execute(consulta, parametros).fetchall()
        return [dict(fila) for fila in filas]


# Agregado por marcos
def obtener_detalle_venta(venta_id):
    with closing(conectar()) as conexion:
        filas = conexion.execute('''
            SELECT p.nombre AS producto, d.cantidad, d.precio_unitario,
                   d.cantidad * d.precio_unitario AS subtotal
            FROM detalle_venta d
            JOIN productos p ON d.producto_id = p.id
            WHERE d.venta_id = ?
            ORDER BY d.id
        ''', (venta_id,)).fetchall()
        return [dict(fila) for fila in filas]


# El módulo de usuarios se encarga del hash, aquí solamente lo guardo.
def crear_usuario(nombre, contrasena_hash, rol):
    with closing(conectar()) as conexion:
        with conexion:
            cursor = conexion.execute('''
                INSERT INTO usuarios (nombre, contrasena_hash, rol)
                VALUES (?, ?, ?)
            ''', (nombre, contrasena_hash, rol))
            return cursor.lastrowid


def obtener_usuario(nombre):
    with closing(conectar()) as conexion:
        fila = conexion.execute('SELECT * FROM usuarios WHERE nombre = ?', (nombre,)).fetchone()
        return dict(fila) if fila is not None else None


# Agregado por marcos
def listar_usuarios():
    with closing(conectar()) as conexion:
        filas = conexion.execute('SELECT id, nombre, rol FROM usuarios ORDER BY nombre').fetchall()
        return [dict(fila) for fila in filas]


# Datos de ejemplo para que el grupo pueda probar las pantallas.
def cargar_datos_prueba():
    crear_tablas()
    productos = [
        ('Arroz 1 lb', 'Alimentos', 35.0, 50, 10),
        ('Aceite 1 L', 'Alimentos', 180.0, 15, 5),
        ('Jabón', 'Limpieza', 45.0, 3, 5),
        ('Agua 500 ml', 'Bebidas', 20.0, 30, 10),
        ('Galletas', 'Alimentos', 25.0, 8, 10)
    ]
    # No agrego los mismos productos cada vez que se ejecuta la prueba.
    with closing(conectar()) as conexion:
        with conexion:
            for producto in productos:
                existe = conexion.execute(
                    'SELECT id FROM productos WHERE nombre = ?', (producto[0],)
                ).fetchone()
                if existe is None:
                    conexion.execute('''
                        INSERT INTO productos (nombre, categoria, precio, stock, stock_minimo)
                        VALUES (?, ?, ?, ?, ?)
                    ''', producto)


# Esto solo se ejecuta al abrir database.py directamente, no desde main.py.
if __name__ == '__main__':
    import sys
    crear_tablas()
    if '--prueba' in sys.argv:
        cargar_datos_prueba()
        print('Datos de prueba guardados.')
    print('Base de datos lista.')
