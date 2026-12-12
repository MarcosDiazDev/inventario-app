
# Proyecto final de Programación I - Inventario App
# Grupo 2 - Cristian Roa (módulo de base de datos)

# ============================================================
# MODIFICACIONES: ARGELIS RAMIREZ
# Se agregó el control de cambio obligatorio de contraseña
# y la función para actualizar contraseñas de usuarios.
# Estos cambios permiten implementar el restablecimiento
# de contraseñas temporales desde el panel de administrador.
# ============================================================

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


# Crear las tablas de la base de datos.
#Agregado por Argelis Ramirez: Indica si el empleado debe cambiar su contraseña al iniciar sesión.
def crear_tablas():
    with closing(conectar()) as conexion:
        with conexion:
            conexion.executescript('''
                CREATE TABLE IF NOT EXISTS productos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL CHECK(length(trim(nombre)) > 0),
                    categoria TEXT NOT NULL,
                    precio REAL NOT NULL CHECK(precio >= 0),
                    stock INTEGER NOT NULL CHECK(stock >= 0),
                    stock_minimo INTEGER NOT NULL CHECK(stock_minimo >= 0)
                );

                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL UNIQUE CHECK(length(trim(nombre)) > 0),
                    contrasena_hash TEXT NOT NULL CHECK(length(contrasena_hash) > 0),
                    rol TEXT NOT NULL CHECK(rol IN ('admin', 'empleado')),
                    debe_cambiar_contrasena INTEGER NOT NULL DEFAULT 0  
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

                -- Tablas agregadas para el módulo de ventas.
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

            # Revisar si la columna ya existe en la base de datos.
            columnas = [
                fila["name"]
                for fila in conexion.execute(
                    "PRAGMA table_info(usuarios)"
                ).fetchall()
            ]

            # Agregarla solamente si todavía no existe.
            #Agregado por Argelis Ramirez: Indica si el empleado debe cambiar su contraseña al iniciar sesión.
            if "debe_cambiar_contrasena" not in columnas:
                conexion.execute("""
                    ALTER TABLE usuarios
                    ADD COLUMN debe_cambiar_contrasena INTEGER NOT NULL DEFAULT 0
                """)

            poblar_datos_iniciales(conexion)


# Funciones para agregar, buscar, editar y eliminar productos.
def agregar_producto(nombre, categoria, precio, stock, stock_minimo):
    with closing(conectar()) as conexion:
        with conexion:
            cursor = conexion.execute('''
                INSERT INTO productos (nombre, categoria, precio, stock, stock_minimo)
                VALUES (?, ?, ?, ?, ?)
            ''', (nombre, categoria, precio, stock, stock_minimo))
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
            movimiento = conexion.execute(
                'SELECT id FROM movimientos WHERE producto_id = ? LIMIT 1', (id,)
            ).fetchone()
            if movimiento is not None:
                raise ValueError('No se puede eliminar un producto con movimientos registrados.')
            cursor = conexion.execute('DELETE FROM productos WHERE id = ?', (id,))
            return cursor.rowcount > 0


def obtener_producto(id):
    with closing(conectar()) as conexion:
        fila = conexion.execute(
            'SELECT * FROM productos WHERE id = ?', (id,)
        ).fetchone()
        return dict(fila) if fila is not None else None


def listar_productos(texto_busqueda=None):
    with closing(conectar()) as conexion:
        if texto_busqueda:
            texto = '%' + texto_busqueda.strip() + '%'
            filas = conexion.execute('''
                SELECT * FROM productos
                WHERE nombre LIKE ? OR categoria LIKE ?
                ORDER BY nombre, id
            ''', (texto, texto)).fetchall()
        else:
            filas = conexion.execute(
                'SELECT * FROM productos ORDER BY nombre, id'
            ).fetchall()
        return [dict(fila) for fila in filas]


def actualizar_stock(id, nuevo_stock):
    with closing(conectar()) as conexion:
        with conexion:
            cursor = conexion.execute(
                'UPDATE productos SET stock = ? WHERE id = ?',
                (nuevo_stock, id)
            )
            return cursor.rowcount > 0


# Funciones del módulo de movimientos.
def registrar_movimiento(producto_id, tipo, cantidad, usuario_id, nota):
    # En modo Demo, main.py usa el id 0 aunque no haya un usuario creado.
    if usuario_id == 0:
        usuario_id = None

    # El stock ya se actualiza antes de llamar esta función.
    with closing(conectar()) as conexion:
        with conexion:
            cursor = conexion.execute('''
                INSERT INTO movimientos (producto_id, tipo, cantidad, usuario_id, nota)
                VALUES (?, ?, ?, ?, ?)
            ''', (producto_id, tipo, cantidad, usuario_id, nota or ''))
            return cursor.lastrowid


def listar_movimientos(producto_id=None, tipo=None):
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

    consulta += ' ORDER BY m.fecha DESC, m.id DESC'

    with closing(conectar()) as conexion:
        filas = conexion.execute(consulta, parametros).fetchall()
        return [dict(fila) for fila in filas]


# Funciones del módulo de ventas.
def registrar_venta(usuario_id, items):
    # items es una lista de (producto_id, cantidad).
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
                    'UPDATE productos SET stock = stock - ? WHERE id = ?',
                    (cantidad, producto['id'])
                )

                # Cada venta también queda en el historial como una salida.
                conexion.execute('''
                    INSERT INTO movimientos (producto_id, tipo, cantidad, usuario_id, nota)
                    VALUES (?, 'salida', ?, ?, ?)
                ''', (producto['id'], cantidad, usuario_id, f'Venta #{venta_id}'))

            return venta_id


def listar_ventas(usuario_id=None):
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


# Funciones del módulo de usuarios.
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
        fila = conexion.execute(
            'SELECT * FROM usuarios WHERE nombre = ?', (nombre,)
        ).fetchone()

        return dict(fila) if fila is not None else None


def listar_usuarios():
    with closing(conectar()) as conexion:
        filas = conexion.execute(
            'SELECT id, nombre, rol FROM usuarios ORDER BY nombre'
        ).fetchall()

        return [dict(fila) for fila in filas]


# Actualizar la contraseña de un usuario.
def cambiar_contrasena(usuario_id, nueva_contrasena_hash, debe_cambiar_contrasena):
    with closing(conectar()) as conexion:
        with conexion:
            cursor = conexion.execute('''
                UPDATE usuarios
                SET contrasena_hash = ?, debe_cambiar_contrasena = ?
                WHERE id = ?
            ''', (
                nueva_contrasena_hash,
                debe_cambiar_contrasena,
                usuario_id
            ))

            return cursor.rowcount > 0


def poblar_datos_iniciales(conexion):
    """Rellena la base de datos con datos iniciales la primera vez que se abre."""
    total_productos = conexion.execute(
        "SELECT COUNT(*) FROM productos"
    ).fetchone()[0]
    if total_productos > 0:
        return

    productos_iniciales = [
        ("Laptop Pro 14\"", "Electrónica", 48500.0, 12, 4),
        ("Monitor LED 24\"", "Electrónica", 11200.0, 18, 5),
        ("Teclado Mecánico RGB", "Accesorios", 3450.0, 25, 6),
        ("Mouse Inalámbrico", "Accesorios", 1250.0, 40, 10),
        ("Audífonos Bluetooth", "Audio", 2800.0, 15, 5),
        ("Bocina Portátil", "Audio", 2150.0, 4, 6),
        ("Disco SSD 1 TB", "Almacenamiento", 4900.0, 22, 5),
        ("Memoria USB 64 GB", "Almacenamiento", 650.0, 55, 15),
        ("Disco Externo 2 TB", "Almacenamiento", 5600.0, 3, 5),
        ("Router Wi-Fi 6", "Redes", 4200.0, 14, 4),
        ("Switch Gigabit 8P", "Redes", 2950.0, 0, 3),
        ("Cable Ethernet Cat6 5m", "Redes", 380.0, 60, 15),
        ("Silla Ergonómica", "Oficina", 12800.0, 8, 3),
        ("Escritorio Ejecutivo", "Oficina", 18500.0, 2, 4),
        ("Lámpara LED Escritorio", "Oficina", 1450.0, 19, 5),
        ("Webcam Full HD", "Accesorios", 3100.0, 0, 4),
        ("Hub USB-C 7 en 1", "Accesorios", 2200.0, 16, 5),
        ("Impresora Multifunción", "Electrónica", 14900.0, 6, 3),
        ("Regleta Protectora 6T", "Oficina", 890.0, 32, 8),
        ("Micrófono Condensador", "Audio", 4100.0, 5, 5),
    ]

    ids_productos = []
    precios = {}
    for nombre, categoria, precio, stock, minimo in productos_iniciales:
        cur = conexion.execute(
            """
            INSERT INTO productos (nombre, categoria, precio, stock, stock_minimo)
            VALUES (?, ?, ?, ?, ?)
            """,
            (nombre, categoria, precio, stock, minimo),
        )
        pid = cur.lastrowid
        ids_productos.append(pid)
        precios[pid] = precio

    usuario_fila = conexion.execute(
        "SELECT id FROM usuarios ORDER BY id LIMIT 1"
    ).fetchone()
    usuario_id = usuario_fila["id"] if usuario_fila is not None else None

    # 20 movimientos iniciales de inventario (entradas y ajustes)
    movimientos_base = [
        (0, "entrada", 15, "-13 days", "Compra inicial a proveedor"),
        (1, "entrada", 20, "-12 days", "Reposición de almacén"),
        (2, "entrada", 30, "-11 days", "Compra a proveedor"),
        (3, "entrada", 45, "-10 days", "Compra a proveedor"),
        (4, "entrada", 18, "-9 days", "Reposición de almacén"),
        (5, "salida", 2, "-8 days", "Muestra en exhibición"),
        (6, "entrada", 25, "-7 days", "Compra a proveedor"),
        (7, "entrada", 60, "-6 days", "Compra al por mayor"),
        (8, "salida", 1, "-6 days", "Garantía reemplazo"),
        (9, "entrada", 16, "-5 days", "Reposición de almacén"),
        (10, "salida", 3, "-4 days", "Uso interno soporte"),
        (11, "entrada", 65, "-4 days", "Compra al por mayor"),
        (12, "entrada", 10, "-3 days", "Compra a proveedor"),
        (13, "salida", 1, "-3 days", "Mobiliario oficina"),
        (14, "entrada", 22, "-2 days", "Reposición de almacén"),
        (15, "salida", 2, "-2 days", "Uso interno"),
        (16, "entrada", 20, "-1 days", "Reposición de almacén"),
        (17, "entrada", 8, "-1 days", "Compra a proveedor"),
        (18, "entrada", 35, "0 days", "Reposición diaria"),
        (19, "entrada", 7, "0 days", "Compra a proveedor"),
    ]

    for idx, tipo, cantidad, offset_dia, nota in movimientos_base:
        conexion.execute(
            """
            INSERT INTO movimientos (producto_id, tipo, cantidad, fecha, usuario_id, nota)
            VALUES (?, ?, ?, datetime('now', 'localtime', ?), ?, ?)
            """,
            (ids_productos[idx], tipo, cantidad, offset_dia, usuario_id, nota),
        )

    # 20 ventas distribuidas en los últimos 14 días (con detalle y salida)
    ventas_base = [
        ("-13 days", [(3, 2), (7, 3)]),
        ("-12 days", [(2, 1), (11, 4)]),
        ("-11 days", [(1, 1)]),
        ("-10 days", [(4, 2), (14, 1)]),
        ("-9 days", [(0, 1)]),
        ("-8 days", [(6, 2), (16, 1)]),
        ("-7 days", [(3, 3), (18, 2)]),
        ("-7 days", [(9, 1)]),
        ("-6 days", [(2, 2), (4, 1)]),
        ("-5 days", [(12, 1)]),
        ("-5 days", [(7, 5), (11, 2)]),
        ("-4 days", [(1, 1), (3, 1)]),
        ("-3 days", [(6, 1), (19, 1)]),
        ("-3 days", [(17, 1)]),
        ("-2 days", [(0, 1), (2, 1)]),
        ("-2 days", [(14, 2), (18, 1)]),
        ("-1 days", [(4, 2), (16, 2)]),
        ("-1 days", [(9, 1), (7, 2)]),
        ("0 days", [(1, 1), (3, 2)]),
        ("0 days", [(2, 1), (6, 1)]),
    ]

    for offset_dia, items in ventas_base:
        total = sum(precios[ids_productos[idx]] * cant for idx, cant in items)
        cur_venta = conexion.execute(
            """
            INSERT INTO ventas (fecha, usuario_id, total)
            VALUES (datetime('now', 'localtime', ?), ?, ?)
            """,
            (offset_dia, usuario_id, total),
        )
        venta_id = cur_venta.lastrowid

        for idx, cant in items:
            pid = ids_productos[idx]
            conexion.execute(
                """
                INSERT INTO detalle_venta (venta_id, producto_id, cantidad, precio_unitario)
                VALUES (?, ?, ?, ?)
                """,
                (venta_id, pid, cant, precios[pid]),
            )
            conexion.execute(
                """
                INSERT INTO movimientos (producto_id, tipo, cantidad, fecha, usuario_id, nota)
                VALUES (?, 'salida', ?, datetime('now', 'localtime', ?), ?, ?)
                """,
                (pid, cant, offset_dia, usuario_id, f"Venta #{venta_id}"),
            )


# Datos de ejemplo para probar las pantallas.
def cargar_datos_prueba():
    crear_tablas()

    productos = [
        ('Arroz 1 lb', 'Alimentos', 35.0, 50, 10),
        ('Aceite 1 L', 'Alimentos', 180.0, 15, 5),
        ('Jabón', 'Limpieza', 45.0, 3, 5),
        ('Agua 500 ml', 'Bebidas', 20.0, 30, 10),
        ('Galletas', 'Alimentos', 25.0, 8, 10)
    ]

    with closing(conectar()) as conexion:
        with conexion:
            for producto in productos:
                existe = conexion.execute(
                    'SELECT id FROM productos WHERE nombre = ?',
                    (producto[0],)
                ).fetchone()

                if existe is None:
                    conexion.execute('''
                        INSERT INTO productos (nombre, categoria, precio, stock, stock_minimo)
                        VALUES (?, ?, ?, ?, ?)
                    ''', producto)


# Esto solo se ejecuta al abrir database.py directamente.
if __name__ == '__main__':
    import sys

    crear_tablas()

    if '--prueba' in sys.argv:
        cargar_datos_prueba()
        print('Datos de prueba guardados.')

    print('Base de datos lista.')
