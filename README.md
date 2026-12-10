# Inventario App – Grupo 2

App de escritorio para pequeños negocios: guarda su información, controla inventarios y movimientos de stock, registra ventas, administra usuarios y genera reportes (con ingresos). Proyecto final de Programación I (ITLA).

**Tecnologías:** Python 3, Tkinter / CustomTkinter, SQLite.

## Cómo correrlo

```bash
pip install -r requirements.txt
python main.py
```

## Equipo y reparto

| # | Integrante | Archivo | Qué hace |
|---|-----------|---------|----------|
| 1 | Cristian Roa | `database.py` | Crea las tablas y hace el CRUD con SQLite. Todos dependen de esta parte. |
| 2 | Abner | `productos.py` | Agregar, editar, eliminar y buscar productos, con categorías y validaciones (precio, stock, campos vacíos). |
| 3 | Marcos Díaz | `movimientos.py` + `ventas.py` + `main.py` | Entradas y salidas de stock, historial y alertas de stock bajo. Módulo de ventas (carrito, cobro que descuenta stock, historial). Además integra todo en `main.py` (ventana principal, menú y navegación). |
| 4 | Argelis | `usuarios.py` | Inicio de sesión, roles (admin/empleado) y contraseñas con hash. Incluye la pantalla `UsuariosFrame` para que el admin cree usuarios. |
| 5 | Wilcely | `reportes.py` | Dashboard (incluye ingresos por ventas), reporte de ventas, exportar a CSV/PDF, gráficos simples y filtros. |

## Reglas para que todo encaje

1. **Cada quien edita solo su archivo.** Solo Marcos toca `main.py`. Así casi no hay conflictos en Git.
2. **Cada pantalla es una clase** que recibe el contenedor y el usuario activo:

   ```python
   import customtkinter as ctk

   class ProductosFrame(ctk.CTkFrame):
       def __init__(self, parent, usuario):
           super().__init__(parent)
           self.usuario = usuario
   ```

   Nombres de las clases: `LoginFrame` y `UsuariosFrame` (usuarios.py), `ProductosFrame` (productos.py), `MovimientosFrame` (movimientos.py), `VentasFrame` (ventas.py), `ReportesFrame` (reportes.py). `UsuariosFrame` y `ReportesFrame` solo las ve el admin.
3. **Nadie usa SQL fuera de `database.py`.** Los demás llaman a sus funciones.
4. **`usuario`** es un diccionario con `id`, `nombre` y `rol` (`"admin"` o `"empleado"`).
   `LoginFrame` es la excepción: se crea como `LoginFrame(parent, on_login)` y, cuando el login es correcto, llama `on_login(usuario)`.
   Las funciones de `database.py` que devuelven filas pueden usar diccionarios o `sqlite3.Row` (`con.row_factory = sqlite3.Row`) para poder leer `fila["campo"]`.
   `listar_movimientos()` debe devolver, por cada fila, estos campos: `id`, `fecha`, `producto` (nombre, con JOIN), `producto_id`, `tipo`, `cantidad`, `usuario` (nombre, con JOIN) y `nota`, ordenados del más reciente al más antiguo.
5. Nombres de funciones y variables en español, minúsculas con guion bajo (`agregar_producto`).
6. La base de datos (`inventario.db`) **no se sube a GitHub**.

## Funciones que ofrece `database.py`

```
crear_tablas()
agregar_producto(nombre, categoria, precio, stock, stock_minimo)
editar_producto(id, nombre, categoria, precio, stock, stock_minimo)
eliminar_producto(id)
obtener_producto(id)
listar_productos(texto_busqueda=None)
actualizar_stock(id, nuevo_stock)
registrar_movimiento(producto_id, tipo, cantidad, usuario_id, nota)
listar_movimientos(producto_id=None, tipo=None)
registrar_venta(usuario_id, items)         # items = [(producto_id, cantidad), ...]; descuenta stock y registra las salidas
listar_ventas(usuario_id=None)
obtener_detalle_venta(venta_id)
crear_usuario(nombre, contrasena_hash, rol)
obtener_usuario(nombre)
listar_usuarios()
```

## Tablas

- `productos`: id, nombre, categoria, precio, stock, stock_minimo
- `movimientos`: id, producto_id, tipo (entrada/salida), cantidad, fecha, usuario_id, nota
- `usuarios`: id, nombre, contrasena_hash, rol
- `ventas`: id, fecha, usuario_id, total
- `detalle_venta`: id, venta_id, producto_id, cantidad, precio_unitario

Cada venta también crea una `salida` en `movimientos` con la nota "Venta #N". El stock de un producto existente solo cambia por movimientos o ventas (en Productos el campo de stock está bloqueado al editar).

## Usuarios de prueba

Se crean solos la primera vez que se abre la app: `admin / Admin123` y `empleado / Empleado123`. Desde el menú **Usuarios** (solo admin) se crean más.

## Fases

1. **Fase 0, repo y acuerdos:** Marcos crea el repo, sube los archivos base y este README.
2. **Fase 1, base de datos:** Cristian entrega `database.py` con tablas, CRUD y datos de prueba.
3. **Fase 2, módulos en paralelo:** cada quien trabaja su archivo en su propia rama.
4. **Fase 3, integración:** Marcos une todo en `main.py` y hace los merges.
5. **Fase 4, pulido:** pruebas con todo junto, corrección de errores y preparación de la presentación.

## Guía rápida de Git

Primera vez (cada integrante):

```bash
git clone <URL-del-repo>
cd inventario-app
git checkout -b nombre-de-tu-modulo     # ej: productos, usuarios, reportes
```

Cada vez que avances:

```bash
git add nombre_de_tu_archivo.py
git commit -m "Describe qué hiciste"
git push origin nombre-de-tu-modulo
```

Para traer lo último de los demás:

```bash
git checkout main
git pull origin main
git checkout nombre-de-tu-modulo
git merge main
```

Cuando termines tu parte, avisa a Marcos en el grupo para integrarla a `main`.

## Fecha de entrega y presentación

_Por completar por el grupo._
