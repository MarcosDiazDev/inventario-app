"""Bloque 3: movimientos de stock (entradas, salidas, historial y alertas).

Autor: Marcos Díaz

Parte 1 (lógica): registrar_entrada, registrar_salida, historial,
productos_stock_bajo. No dibujan nada y se pueden probar sin ventana.
Parte 2 (pantalla): MovimientosFrame(parent, usuario).

Usa estas funciones de database.py (ver README):
    obtener_producto(id), listar_productos(), actualizar_stock(id, nuevo_stock),
    registrar_movimiento(producto_id, tipo, cantidad, usuario_id, nota),
    listar_movimientos(producto_id=None, tipo=None)
"""
import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

import database as db

TIPOS = ("entrada", "salida")

# Estilo de los desplegables (igual al ejemplo: cápsula blanca con borde celeste)
ESTILO_DESPLEGABLE = dict(
    height=40, corner_radius=20, border_width=1, border_color="#A9CBD8",
    fg_color="white", button_color="#A9CBD8", button_hover_color="#A9CBD8",
    text_color="#1F4254", font=("Arial", 13),
    dropdown_font=("Arial", 13), dropdown_fg_color="white",
    dropdown_hover_color="#CFE3EC", dropdown_text_color="#1F4254",
)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
class MovimientoError(Exception):
    """Error de validación con un mensaje listo para mostrar al usuario."""


def _campo(fila, clave, defecto=""):
    """Lee un campo de un dict o sqlite3.Row sin romperse si no existe."""
    try:
        valor = fila[clave]
    except (KeyError, IndexError):
        return defecto
    return defecto if valor is None else valor


def _validar_cantidad(texto):
    try:
        cantidad = int(str(texto).strip())
    except ValueError:
        raise MovimientoError("La cantidad debe ser un número entero.")
    if cantidad <= 0:
        raise MovimientoError("La cantidad debe ser mayor que 0.")
    return cantidad


# ---------------------------------------------------------------------------
# Parte 1: lógica
# ---------------------------------------------------------------------------
def _registrar(producto_id, tipo, cantidad, usuario, nota):
    if tipo not in TIPOS:
        raise MovimientoError("Tipo de movimiento inválido.")
    if producto_id is None:
        raise MovimientoError("Selecciona un producto.")
    cantidad = _validar_cantidad(cantidad)

    producto = db.obtener_producto(producto_id)
    if producto is None:
        raise MovimientoError("El producto no existe.")

    stock_actual = int(_campo(producto, "stock", 0))
    if tipo == "salida" and cantidad > stock_actual:
        raise MovimientoError(f"Stock insuficiente. Disponible: {stock_actual}.")

    nuevo_stock = stock_actual + cantidad if tipo == "entrada" else stock_actual - cantidad

    db.actualizar_stock(producto_id, nuevo_stock)
    try:
        db.registrar_movimiento(producto_id, tipo, cantidad, usuario["id"], (nota or "").strip())
    except Exception:
        db.actualizar_stock(producto_id, stock_actual)  # deshace el cambio de stock
        raise MovimientoError("No se pudo guardar el movimiento. El stock no cambió.")
    return nuevo_stock


def registrar_entrada(producto_id, cantidad, usuario, nota=""):
    """Suma stock y guarda el movimiento. Devuelve el nuevo stock."""
    return _registrar(producto_id, "entrada", cantidad, usuario, nota)


def registrar_salida(producto_id, cantidad, usuario, nota=""):
    """Resta stock (sin dejarlo negativo) y guarda el movimiento. Devuelve el nuevo stock."""
    return _registrar(producto_id, "salida", cantidad, usuario, nota)


def historial(producto_id=None, tipo=None):
    """Lista de movimientos, del más reciente al más antiguo, con filtros opcionales."""
    if tipo is not None and tipo not in TIPOS:
        tipo = None
    return db.listar_movimientos(producto_id=producto_id, tipo=tipo)


def productos_stock_bajo():
    """Productos con stock menor o igual a su stock mínimo."""
    bajos = []
    for p in db.listar_productos():
        minimo = _campo(p, "stock_minimo", 0)
        if int(_campo(p, "stock", 0)) <= int(minimo):
            bajos.append(p)
    return bajos


# ---------------------------------------------------------------------------
# Parte 2: pantalla
# ---------------------------------------------------------------------------
class MovimientosFrame(ctk.CTkFrame):
    COLUMNAS = (
        ("fecha", "Fecha", 150),
        ("producto", "Producto", 220),
        ("tipo", "Tipo", 80),
        ("cantidad", "Cantidad", 80),
        ("usuario", "Usuario", 120),
        ("nota", "Nota", 260),
    )

    def __init__(self, parent, usuario):
        super().__init__(parent)
        self.usuario = usuario
        self.productos = {}  # texto del combobox -> id del producto

        self.var_tipo = tk.StringVar(value="entrada")
        self.var_cantidad = tk.StringVar()
        self.var_nota = tk.StringVar()
        self.var_filtro_producto = tk.StringVar(value="Todos")
        self.var_filtro_tipo = tk.StringVar(value="Todos")

        self._construir()
        self.actualizar()

    # -- construcción de la interfaz ---------------------------------------
    def _construir(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(self, text="Movimientos de stock",
                     font=ctk.CTkFont(size=22, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=20, pady=(15, 5))

        self.lbl_alerta = ctk.CTkLabel(self, text="", text_color="#c0392b",
                                       justify="left", wraplength=800)
        self.lbl_alerta.grid(row=1, column=0, sticky="w", padx=20)

        # Formulario de registro
        form = ctk.CTkFrame(self)
        form.grid(row=2, column=0, sticky="ew", padx=20, pady=10)
        form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(form, text="Producto").grid(row=0, column=0, padx=10, pady=8, sticky="e")
        self.cmb_producto = ctk.CTkComboBox(form, values=[""], state="readonly", width=320, **ESTILO_DESPLEGABLE)
        self.cmb_producto.grid(row=0, column=1, padx=10, pady=8, sticky="w")

        ctk.CTkLabel(form, text="Tipo").grid(row=0, column=2, padx=10, pady=8, sticky="e")
        self.seg_tipo = ctk.CTkSegmentedButton(form, values=list(TIPOS), variable=self.var_tipo)
        self.seg_tipo.grid(row=0, column=3, padx=10, pady=8, sticky="w")

        ctk.CTkLabel(form, text="Cantidad").grid(row=1, column=0, padx=10, pady=8, sticky="e")
        ctk.CTkEntry(form, textvariable=self.var_cantidad, width=120).grid(
            row=1, column=1, padx=10, pady=8, sticky="w")

        ctk.CTkLabel(form, text="Nota").grid(row=1, column=2, padx=10, pady=8, sticky="e")
        ctk.CTkEntry(form, textvariable=self.var_nota, width=260).grid(
            row=1, column=3, padx=10, pady=8, sticky="w")

        ctk.CTkButton(form, text="Registrar", command=self._on_registrar).grid(
            row=2, column=3, padx=10, pady=(4, 10), sticky="e")
        self.lbl_mensaje = ctk.CTkLabel(form, text="")
        self.lbl_mensaje.grid(row=2, column=0, columnspan=3, padx=10, pady=(4, 10), sticky="w")

        # Historial con filtros
        hist = ctk.CTkFrame(self)
        hist.grid(row=3, column=0, sticky="nsew", padx=20, pady=(0, 15))
        hist.grid_columnconfigure(0, weight=1)
        hist.grid_rowconfigure(1, weight=1)

        filtros = ctk.CTkFrame(hist, fg_color="transparent")
        filtros.grid(row=0, column=0, columnspan=2, sticky="ew", padx=10, pady=8)
        ctk.CTkLabel(filtros, text="Historial   Producto:").pack(side="left", padx=(0, 5))
        self.cmb_filtro_producto = ctk.CTkComboBox(
            filtros, values=["Todos"], variable=self.var_filtro_producto,
            state="readonly", width=220, command=lambda _v: self._cargar_historial(), **ESTILO_DESPLEGABLE)
        self.cmb_filtro_producto.pack(side="left", padx=5)
        ctk.CTkLabel(filtros, text="Tipo:").pack(side="left", padx=(15, 5))
        ctk.CTkComboBox(
            filtros, values=["Todos", *TIPOS], variable=self.var_filtro_tipo,
            state="readonly", width=110, command=lambda _v: self._cargar_historial(), **ESTILO_DESPLEGABLE
        ).pack(side="left", padx=5)

        self.tabla = ttk.Treeview(hist, columns=[c[0] for c in self.COLUMNAS],
                                  show="headings", height=10)
        for clave, titulo, ancho in self.COLUMNAS:
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, anchor="w")
        self.tabla.tag_configure("salida", foreground="#c0392b")
        self.tabla.tag_configure("entrada", foreground="#1e8449")
        scroll = ttk.Scrollbar(hist, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.grid(row=1, column=0, sticky="nsew", padx=(10, 0), pady=(0, 10))
        scroll.grid(row=1, column=1, sticky="ns", padx=(0, 10), pady=(0, 10))

    # -- datos --------------------------------------------------------------
    def actualizar(self):
        """Recarga productos, alertas e historial."""
        self._cargar_productos()
        self._cargar_alerta()
        self._cargar_historial()

    def _cargar_productos(self):
        self.productos = {}
        for p in db.listar_productos():
            etiqueta = f"{_campo(p, 'nombre')} (stock: {_campo(p, 'stock', 0)})"
            self.productos[etiqueta] = _campo(p, "id", None)
        etiquetas = list(self.productos) or [""]
        actual = self.cmb_producto.get()
        self.cmb_producto.configure(values=etiquetas)
        # Si el producto elegido sigue existiendo (con otro stock), se vuelve a elegir
        nombre_actual = actual.split(" (stock:")[0]
        nueva = next((e for e in etiquetas if e.split(" (stock:")[0] == nombre_actual), etiquetas[0])
        self.cmb_producto.set(nueva)

        nombres = sorted({e.split(" (stock:")[0] for e in self.productos})
        self.cmb_filtro_producto.configure(values=["Todos", *nombres])

    def _cargar_alerta(self):
        bajos = productos_stock_bajo()
        if not bajos:
            self.lbl_alerta.configure(text="")
            return
        detalle = ", ".join(
            f"{_campo(p, 'nombre')} ({_campo(p, 'stock', 0)}/{_campo(p, 'stock_minimo', 0)})"
            for p in bajos)
        self.lbl_alerta.configure(text=f"⚠ Stock bajo: {detalle}")

    def _id_filtro_producto(self):
        nombre = self.var_filtro_producto.get()
        if nombre == "Todos":
            return None
        for etiqueta, pid in self.productos.items():
            if etiqueta.split(" (stock:")[0] == nombre:
                return pid
        return None

    def _cargar_historial(self):
        self.tabla.delete(*self.tabla.get_children())
        tipo = self.var_filtro_tipo.get()
        filas = historial(self._id_filtro_producto(), None if tipo == "Todos" else tipo)
        for m in filas:
            self.tabla.insert("", "end", tags=(_campo(m, "tipo"),), values=(
                _campo(m, "fecha"), _campo(m, "producto"), _campo(m, "tipo"),
                _campo(m, "cantidad"), _campo(m, "usuario"), _campo(m, "nota")))

    # -- acciones -----------------------------------------------------------
    def _mensaje(self, texto, error=False):
        self.lbl_mensaje.configure(text=texto, text_color="#c0392b" if error else "#1e8449")

    def _on_registrar(self):
        producto_id = self.productos.get(self.cmb_producto.get())
        registrar = registrar_entrada if self.var_tipo.get() == "entrada" else registrar_salida
        try:
            nuevo_stock = registrar(producto_id, self.var_cantidad.get(),
                                    self.usuario, self.var_nota.get())
        except MovimientoError as e:
            self._mensaje(str(e), error=True)
            return
        self._mensaje(f"Movimiento registrado. Nuevo stock: {nuevo_stock}.")
        self.var_cantidad.set("")
        self.var_nota.set("")
        self.actualizar()
