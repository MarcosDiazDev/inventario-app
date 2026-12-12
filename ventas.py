"""Pantalla de ventas: carrito, cobro con descuento automático de stock e historial.

Módulo de ventas del Grupo 2 (integrado por Marcos Díaz).

Usa estas funciones de database.py (ver README):
    listar_productos(), registrar_venta(usuario_id, items),
    listar_ventas(usuario_id=None), obtener_detalle_venta(venta_id)

Cada venta descuenta el stock y queda registrada como "salida" en Movimientos.
Un empleado solo ve sus propias ventas; el admin ve todas.
"""
# Agregado por marcos: este archivo completo (módulo de ventas)
from tkinter import messagebox, ttk

import customtkinter as ctk

import database as db
from productos import (
    FONDO, PANEL, TEXTO, TEXTO_SUAVE, BORDE,
    fuente, crear_panel, crear_boton_principal, crear_boton_secundario,
)

MONEDA = "$"


def dinero(valor):
    return f"{MONEDA}{valor:,.2f}"


def crear_tabla(parent, columnas, altura):
    """Crea una tabla con barra de desplazamiento. columnas: (clave, título, ancho, alineación)."""
    caja = ctk.CTkFrame(parent, fg_color="transparent")
    caja.grid_columnconfigure(0, weight=1)
    caja.grid_rowconfigure(0, weight=1)
    tabla = ttk.Treeview(caja, columns=[c[0] for c in columnas], show="headings", height=altura)
    for clave, titulo, ancho, ancla in columnas:
        tabla.heading(clave, text=titulo)
        tabla.column(clave, width=ancho, anchor=ancla)
    scroll = ttk.Scrollbar(caja, orient="vertical", command=tabla.yview)
    tabla.configure(yscrollcommand=scroll.set)
    tabla.grid(row=0, column=0, sticky="nsew")
    scroll.grid(row=0, column=1, sticky="ns")
    return caja, tabla


class VentasFrame(ctk.CTkFrame):
    def __init__(self, parent, usuario):
        super().__init__(parent, fg_color=FONDO)
        self.usuario = usuario
        self.productos = {}   # id -> producto (dict)
        self.opciones = {}    # texto del combobox -> id del producto
        self.carrito = {}     # id del producto -> cantidad

        vista = ctk.CTkFrame(self, fg_color="transparent")
        vista.pack(fill="both", expand=True, padx=20, pady=20)

        encabezado = crear_panel(vista)
        encabezado.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(encabezado, text="Ventas", font=fuente(22, True), text_color=TEXTO).pack(
            anchor="w", padx=20, pady=(14, 0))
        ctk.CTkLabel(
            encabezado, text="Registra ventas (el stock se descuenta solo) y consulta el historial",
            font=fuente(13), text_color=TEXTO_SUAVE,
        ).pack(anchor="w", padx=20, pady=(0, 14))

        self.pestanas = ctk.CTkTabview(
            vista, fg_color=PANEL, corner_radius=14,
            segmented_button_fg_color=BORDE,
            segmented_button_selected_color="white",
            segmented_button_selected_hover_color="white",
            segmented_button_unselected_color=BORDE,
            segmented_button_unselected_hover_color=FONDO,
            text_color=TEXTO,
        )
        self.pestanas.pack(fill="both", expand=True)
        self.construir_nueva_venta(self.pestanas.add("Nueva venta"))
        self.construir_historial(self.pestanas.add("Historial"))

        self.cargar_productos()
        self.refrescar_carrito()
        self.cargar_historial()

    # ------------------------------------------------------------ nueva venta
    def construir_nueva_venta(self, tab):
        tab.grid_columnconfigure(0, weight=1, uniform="col")
        tab.grid_columnconfigure(1, weight=2, uniform="col")
        tab.grid_rowconfigure(0, weight=1)

        izq = ctk.CTkFrame(tab, fg_color="transparent")
        izq.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ctk.CTkLabel(izq, text="Agregar producto", font=fuente(16, True), text_color=TEXTO).pack(
            anchor="w", pady=(4, 8))

        self.entrada_busqueda = ctk.CTkEntry(
            izq, placeholder_text="Buscar por nombre o categoría", height=38, corner_radius=12,
            border_color=BORDE, fg_color="white", text_color=TEXTO,
        )
        self.entrada_busqueda.pack(fill="x")
        self.entrada_busqueda.bind("<KeyRelease>", self.filtrar)

        ctk.CTkLabel(izq, text="Producto", font=fuente(13, True), text_color=TEXTO_SUAVE).pack(
            anchor="w", pady=(10, 0))
        self.combo = ctk.CTkComboBox(
            izq, values=[""], state="readonly", height=40, corner_radius=20,
            border_width=1, border_color=BORDE, fg_color="white", button_color=BORDE,
            button_hover_color=BORDE, text_color=TEXTO, font=fuente(13),
            dropdown_font=fuente(13), dropdown_fg_color="white",
            dropdown_hover_color=FONDO, dropdown_text_color=TEXTO, command=self.al_elegir,
        )
        self.combo.pack(fill="x", pady=(4, 0))
        self.lbl_info = ctk.CTkLabel(izq, text="", font=fuente(13), text_color=TEXTO_SUAVE)
        self.lbl_info.pack(anchor="w", pady=(4, 0))

        ctk.CTkLabel(izq, text="Cantidad", font=fuente(13, True), text_color=TEXTO_SUAVE).pack(
            anchor="w", pady=(10, 0))
        self.entrada_cantidad = ctk.CTkEntry(
            izq, height=38, corner_radius=12, border_color=BORDE, fg_color="white", text_color=TEXTO,
        )
        self.entrada_cantidad.insert(0, "1")
        self.entrada_cantidad.pack(fill="x", pady=(4, 0))
        self.entrada_cantidad.bind("<Return>", lambda evento: self.agregar())

        self.lbl_error = ctk.CTkLabel(
            izq, text="", font=fuente(12), text_color="#8C2D15", wraplength=260, justify="left")
        self.lbl_error.pack(anchor="w", pady=(6, 0))
        crear_boton_principal(izq, "Agregar al carrito", self.agregar).pack(anchor="w", pady=(8, 0))

        der = ctk.CTkFrame(tab, fg_color="transparent")
        der.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        der.grid_columnconfigure(0, weight=1)
        der.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(der, text="Carrito", font=fuente(16, True), text_color=TEXTO).grid(
            row=0, column=0, sticky="w", pady=(4, 8))

        caja, self.tabla_carrito = crear_tabla(der, [
            ("producto", "Producto", 220, "w"), ("cantidad", "Cant.", 60, "e"),
            ("precio", "Precio", 90, "e"), ("subtotal", "Subtotal", 100, "e"),
        ], 8)
        caja.grid(row=1, column=0, sticky="nsew")

        self.lbl_total = ctk.CTkLabel(
            der, text="Total: " + dinero(0), font=fuente(22, True), text_color=TEXTO, anchor="e")
        self.lbl_total.grid(row=2, column=0, sticky="e", pady=(10, 0))

        pie = ctk.CTkFrame(der, fg_color="transparent")
        pie.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        crear_boton_secundario(pie, "Quitar seleccionado", self.quitar).pack(side="left")
        crear_boton_secundario(pie, "Vaciar carrito", self.vaciar).pack(side="left", padx=8)
        crear_boton_principal(pie, "Cobrar venta", self.cobrar).pack(side="right")

    def cargar_productos(self):
        self.productos = {p["id"]: p for p in db.listar_productos()}
        self.filtrar()

    def filtrar(self, evento=None):
        """Llena el combobox con los productos que tienen stock y coinciden con la búsqueda."""
        texto = self.entrada_busqueda.get().strip().lower()
        self.opciones = {}
        for p in self.productos.values():
            if p["stock"] <= 0:
                continue
            if texto and texto not in p["nombre"].lower() and texto not in p["categoria"].lower():
                continue
            etiqueta = f"{p['nombre']} - {dinero(p['precio'])}"
            if etiqueta in self.opciones:
                etiqueta += f" #{p['id']}"
            self.opciones[etiqueta] = p["id"]
        valores = list(self.opciones) or ["Sin productos disponibles"]
        self.combo.configure(values=valores)
        self.combo.set(valores[0])
        self.al_elegir()

    def al_elegir(self, valor=None):
        producto_id = self.opciones.get(self.combo.get())
        if producto_id is None:
            self.lbl_info.configure(text="")
            return
        p = self.productos[producto_id]
        libres = p["stock"] - self.carrito.get(producto_id, 0)
        self.lbl_info.configure(text=f"Precio: {dinero(p['precio'])}   |   Disponible: {libres}")

    def error(self, texto):
        self.lbl_error.configure(text=texto)

    def agregar(self):
        self.error("")
        producto_id = self.opciones.get(self.combo.get())
        if producto_id is None:
            self.error("Elige un producto.")
            return
        try:
            cantidad = int(self.entrada_cantidad.get().strip())
        except ValueError:
            self.error("La cantidad debe ser un número entero.")
            return
        if cantidad <= 0:
            self.error("La cantidad debe ser mayor que 0.")
            return

        p = self.productos[producto_id]
        en_carrito = self.carrito.get(producto_id, 0)
        if en_carrito + cantidad > p["stock"]:
            self.error(f"Stock insuficiente. Disponible: {p['stock'] - en_carrito}.")
            return

        self.carrito[producto_id] = en_carrito + cantidad
        self.entrada_cantidad.delete(0, "end")
        self.entrada_cantidad.insert(0, "1")
        self.refrescar_carrito()
        self.al_elegir()

    def refrescar_carrito(self):
        self.tabla_carrito.delete(*self.tabla_carrito.get_children())
        total = 0.0
        for producto_id, cantidad in list(self.carrito.items()):
            p = self.productos.get(producto_id)
            if p is None:  # el producto ya no existe
                del self.carrito[producto_id]
                continue
            subtotal = p["precio"] * cantidad
            total += subtotal
            self.tabla_carrito.insert("", "end", iid=str(producto_id), values=(
                p["nombre"], cantidad, dinero(p["precio"]), dinero(subtotal)))
        self.lbl_total.configure(text="Total: " + dinero(total))
        return total

    def quitar(self):
        seleccion = self.tabla_carrito.selection()
        if not seleccion:
            self.error("Selecciona un producto del carrito para quitarlo.")
            return
        for iid in seleccion:
            self.carrito.pop(int(iid), None)
        self.error("")
        self.refrescar_carrito()
        self.al_elegir()

    def vaciar(self):
        self.carrito.clear()
        self.error("")
        self.refrescar_carrito()
        self.al_elegir()

    def cobrar(self):
        self.error("")
        if not self.carrito:
            self.error("El carrito está vacío.")
            return
        total = self.refrescar_carrito()
        if not messagebox.askyesno("Confirmar venta", f"Total a cobrar: {dinero(total)}\n¿Registrar la venta?"):
            return
        try:
            venta_id = db.registrar_venta(self.usuario["id"], list(self.carrito.items()))
        except ValueError as e:
            # Por ejemplo, otra persona vendió ese producto mientras tanto.
            messagebox.showwarning("No se pudo registrar la venta", str(e))
            self.cargar_productos()
            return
        except Exception:
            messagebox.showerror("Error", "Ocurrió un error al guardar la venta. No se descontó stock.")
            return

        messagebox.showinfo("Venta registrada", f"Venta #{venta_id} registrada.\nTotal: {dinero(total)}")
        self.carrito.clear()
        self.cargar_productos()
        self.refrescar_carrito()
        self.cargar_historial()

    # --------------------------------------------------------------- historial
    def construir_historial(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=3)
        tab.grid_rowconfigure(3, weight=2)

        self.lbl_resumen = ctk.CTkLabel(tab, text="", font=fuente(14, True), text_color=TEXTO, anchor="w")
        self.lbl_resumen.grid(row=0, column=0, sticky="ew", pady=(4, 6))

        caja, self.tabla_ventas = crear_tabla(tab, [
            ("id", "Venta", 70, "w"), ("fecha", "Fecha", 160, "w"), ("usuario", "Usuario", 130, "w"),
            ("articulos", "Artículos", 80, "e"), ("total", "Total", 110, "e"),
        ], 7)
        caja.grid(row=1, column=0, sticky="nsew")
        self.tabla_ventas.bind("<<TreeviewSelect>>", self.mostrar_detalle)

        self.lbl_detalle = ctk.CTkLabel(tab, text="", font=fuente(13, True), text_color=TEXTO_SUAVE, anchor="w")
        self.lbl_detalle.grid(row=2, column=0, sticky="ew", pady=(10, 4))

        caja, self.tabla_detalle = crear_tabla(tab, [
            ("producto", "Producto", 240, "w"), ("cantidad", "Cantidad", 80, "e"),
            ("precio", "Precio", 100, "e"), ("subtotal", "Subtotal", 110, "e"),
        ], 4)
        caja.grid(row=3, column=0, sticky="nsew")

    def cargar_historial(self):
        es_admin = self.usuario.get("rol") == "admin"
        ventas = db.listar_ventas() if es_admin else db.listar_ventas(self.usuario["id"])

        self.tabla_ventas.delete(*self.tabla_ventas.get_children())
        for v in ventas:
            self.tabla_ventas.insert("", "end", iid=str(v["id"]), values=(
                f"#{v['id']}", v["fecha"], v["usuario"], v["articulos"], dinero(v["total"])))

        ingresos = sum(v["total"] for v in ventas)
        texto = f"Ventas: {len(ventas)}   |   Ingresos: {dinero(ingresos)}"
        if not es_admin:
            texto += "   (solo tus ventas)"
        self.lbl_resumen.configure(text=texto)
        self.mostrar_detalle()

    def mostrar_detalle(self, evento=None):
        self.tabla_detalle.delete(*self.tabla_detalle.get_children())
        seleccion = self.tabla_ventas.selection()
        if not seleccion:
            self.lbl_detalle.configure(text="Selecciona una venta para ver su detalle")
            return
        venta_id = int(seleccion[0])
        self.lbl_detalle.configure(text=f"Detalle de la venta #{venta_id}")
        for d in db.obtener_detalle_venta(venta_id):
            self.tabla_detalle.insert("", "end", values=(
                d["producto"], d["cantidad"], dinero(d["precio_unitario"]), dinero(d["subtotal"])))


# Prueba rápida de esta pantalla sola
if __name__ == "__main__":
    db.crear_tablas()
    ctk.set_appearance_mode("light")
    ventana = ctk.CTk()
    ventana.title("Prueba de ventas")
    ventana.geometry("1100x650")
    VentasFrame(ventana, {"id": 0, "nombre": "Demo", "rol": "admin"}).pack(fill="both", expand=True)
    ventana.mainloop()
