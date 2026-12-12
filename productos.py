import math
import customtkinter as ctk
from tkinter import messagebox
import database as db

try:
    from PIL import Image, ImageDraw
    HAY_PILLOW = True
except ImportError:
    HAY_PILLOW = False

#Colores
FONDO = "#CFE3EC"
LATERAL = "#24566B"
PANEL = "#F4F9FC"
TEXTO = "#1F4254"
TEXTO_SUAVE = "#3D6173"
BORDE = "#A9CBD8"

#Datos
TODAS = "Todas las categorías"
TODOS = "Todos los estados"

#Funciones de datos
def listar_productos():
    return db.listar_productos()


def listar_categorias():
    categorias = set()
    for producto in listar_productos():
        categorias.add(producto["categoria"])
    return sorted(categorias)


def agregar_producto(nombre, categoria, precio, stock, stock_minimo):
    db.agregar_producto(nombre, categoria, precio, stock, stock_minimo)


def editar_producto(id, nombre, categoria, precio, stock, stock_minimo):
    db.editar_producto(id, nombre, categoria, precio, stock, stock_minimo)


def eliminar_producto(id):
    try:
        db.eliminar_producto(id)
    except ValueError as error:
        messagebox.showwarning("Error de ejecucion", str(error))


#Funciones auxiliares
def fuente(tamano, negrita=False):
    if negrita:
        return ctk.CTkFont(size=tamano, weight="bold")
    return ctk.CTkFont(size=tamano)


def linea_redonda(dibujo, puntos, color, grosor):
    dibujo.line(puntos, fill=color, width=grosor, joint="curve")
    radio = grosor / 2
    for x, y in puntos:
        dibujo.ellipse((x - radio, y - radio, x + radio, y + radio), fill=color)


def crear_icono(nombre, color, tamano):
    if not HAY_PILLOW:
        return None

    lado = 176
    grosor = 14
    imagen = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    dibujo = ImageDraw.Draw(imagen)

    if nombre == "caja":
        dibujo.rounded_rectangle((18, 30, 158, 68), radius=10, outline=color, width=grosor)
        dibujo.rounded_rectangle((30, 68, 146, 150), radius=10, outline=color, width=grosor)
        linea_redonda(dibujo, [(72, 100), (104, 100)], color, grosor)
    elif nombre == "check":
        dibujo.ellipse((16, 16, 160, 160), outline=color, width=grosor)
        linea_redonda(dibujo, [(54, 90), (78, 114), (124, 64)], color, grosor)
    elif nombre == "bajada":
        linea_redonda(dibujo, [(22, 50), (70, 98), (98, 70), (150, 122)], color, grosor)
        linea_redonda(dibujo, [(150, 82), (150, 122), (110, 122)], color, grosor)
    elif nombre == "cerrar":
        dibujo.ellipse((16, 16, 160, 160), outline=color, width=grosor)
        linea_redonda(dibujo, [(62, 62), (114, 114)], color, grosor)
        linea_redonda(dibujo, [(114, 62), (62, 114)], color, grosor)

    return ctk.CTkImage(light_image=imagen, dark_image=imagen, size=(tamano, tamano))


def calcular_estado(stock, minimo):
    if stock == 0:
        return "Agotado"
    if stock <= minimo:
        return "Stock bajo"
    return "En stock"


def colores_estado(estado):
    if estado == "En stock":
        return "#DFF1EA", "#1B6149"
    if estado == "Stock bajo":
        return "#FDECD8", "#80440C"
    if estado == "Agotado":
        return "#F9DCD3", "#8C2D15"
    return "#E3EEF3", "#1F4A5D"


def crear_panel(parent):
    return ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=14)


def crear_boton_principal(parent, texto, comando):
    return ctk.CTkButton(
        parent, text=texto, command=comando,
        fg_color=LATERAL, hover_color="#1B4455", text_color="white",
        corner_radius=22, height=40,
    )


def crear_boton_secundario(parent, texto, comando):
    return ctk.CTkButton(
        parent, text=texto, command=comando,
        fg_color="white", hover_color=FONDO, text_color=TEXTO,
        border_width=1, border_color=BORDE,
        corner_radius=22, height=40,
    )


def crear_menu(parent, valores, comando=None, ancho=200):
    # Mismo desplegable del ejemplo: cápsula blanca, borde celeste y lista blanca.
    menu = ctk.CTkComboBox(
        parent, values=valores, command=comando, width=ancho, height=40,
        corner_radius=20, border_width=1, border_color=BORDE, fg_color="white",
        button_color=BORDE, button_hover_color=BORDE, text_color=TEXTO,
        font=fuente(13), dropdown_font=fuente(13), dropdown_fg_color="white",
        dropdown_hover_color=FONDO, dropdown_text_color=TEXTO, state="readonly",
    )
    # El ComboBox empieza vacío, así que se deja elegida la primera opción.
    if valores:
        menu.set(valores[0])
    return menu


class ProductosFrame(ctk.CTkFrame):
    def __init__(self, parent, usuario):
        super().__init__(parent, fg_color=FONDO)
        self.usuario = usuario
        self.texto_busqueda = ""
        self.filtro_categoria = TODAS
        self.filtro_estado = TODOS
        self.vista = None
        self.mostrar_lista()

    #Vista
    def limpiar_vista(self):
        if self.vista is not None:
            self.vista.destroy()
        self.vista = ctk.CTkFrame(self, fg_color="transparent")
        self.vista.pack(fill="both", expand=True, padx=20, pady=20)

    #Pantalla de lista
    def mostrar_lista(self):
        self.limpiar_vista()

        encabezado = crear_panel(self.vista)
        encabezado.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(encabezado, text="Productos", font=fuente(22, True), text_color=TEXTO).pack(side="left", padx=20, pady=16)
        self.entrada_busqueda = ctk.CTkEntry(
            encabezado, placeholder_text="Buscar producto", width=260, height=36,
            corner_radius=18, border_color=BORDE, fg_color="white", text_color=TEXTO,
        )
        self.entrada_busqueda.pack(side="right", padx=20)
        if self.texto_busqueda != "":
            self.entrada_busqueda.insert(0, self.texto_busqueda)
        self.entrada_busqueda.bind("<KeyRelease>", self.al_buscar)

        fila_tarjetas = ctk.CTkFrame(self.vista, fg_color="transparent")
        fila_tarjetas.pack(fill="x", pady=(0, 16))
        for i in range(4):
            fila_tarjetas.grid_columnconfigure(i * 2, weight=1, uniform="tarjeta")
        for i in range(3):
            fila_tarjetas.grid_columnconfigure(i * 2 + 1, minsize=14)
        self.etiqueta_total = self.crear_tarjeta(fila_tarjetas, 0, "Total productos", "#DCEBF2", "caja", LATERAL)
        self.etiqueta_stock = self.crear_tarjeta(fila_tarjetas, 1, "En stock", "#DFF1EA", "check", "#1B6149")
        self.etiqueta_bajo = self.crear_tarjeta(fila_tarjetas, 2, "Stock bajo", "#FDECD8", "bajada", "#80440C")
        self.etiqueta_agotado = self.crear_tarjeta(fila_tarjetas, 3, "Agotados", "#F9DCD3", "cerrar", "#8C2D15")

        panel_tabla = crear_panel(self.vista)
        panel_tabla.pack(fill="both", expand=True)

        barra = ctk.CTkFrame(panel_tabla, fg_color="transparent")
        barra.pack(fill="x", padx=20, pady=(16, 8))

        categorias = listar_categorias()
        if self.filtro_categoria != TODAS and self.filtro_categoria not in categorias:
            self.filtro_categoria = TODAS

        menu_categoria = crear_menu(barra, [TODAS] + categorias, self.al_cambiar_categoria, 220)
        menu_categoria.set(self.filtro_categoria)
        menu_categoria.pack(side="left")

        menu_estado = crear_menu(barra, [TODOS, "En stock", "Stock bajo", "Agotado"], self.al_cambiar_estado, 200)
        menu_estado.set(self.filtro_estado)
        menu_estado.pack(side="left", padx=12)

        crear_boton_principal(barra, "+ Nuevo producto", self.nuevo).pack(side="right")

        self.tabla = ctk.CTkScrollableFrame(panel_tabla, fg_color="transparent")
        self.tabla.pack(fill="both", expand=True, padx=12, pady=(0, 4))

        self.etiqueta_conteo = ctk.CTkLabel(panel_tabla, text="", font=fuente(13), text_color=TEXTO_SUAVE)
        self.etiqueta_conteo.pack(anchor="w", padx=20, pady=(0, 14))

        self.actualizar_tabla()

    def crear_tarjeta(self, parent, columna, titulo, color_fondo, nombre_icono, color_icono):
        tarjeta = ctk.CTkFrame(parent, fg_color=PANEL, border_width=1, border_color=BORDE, corner_radius=14, height=88)
        tarjeta.grid(row=0, column=columna * 2, sticky="ew")

        contenido = ctk.CTkFrame(tarjeta, fg_color="transparent")
        contenido.place(relx=0.5, rely=0.5, anchor="center")

        caja = ctk.CTkFrame(contenido, width=48, height=48, fg_color=color_fondo, corner_radius=12)
        caja.pack(side="left", padx=(0, 14))
        caja.pack_propagate(False)
        icono = crear_icono(nombre_icono, color_icono, 24)
        ctk.CTkLabel(caja, text="", image=icono).place(relx=0.5, rely=0.5, anchor="center")

        textos = ctk.CTkFrame(contenido, fg_color="transparent")
        textos.pack(side="left")
        numero = ctk.CTkLabel(textos, text="0", font=fuente(24, True), text_color=TEXTO, anchor="w")
        numero.pack(anchor="w")
        ctk.CTkLabel(textos, text=titulo, font=fuente(13), text_color=TEXTO_SUAVE, anchor="w").pack(anchor="w")
        return numero

    def actualizar_tabla(self):
        for widget in self.tabla.winfo_children():
            widget.destroy()

        columnas = ["", "Producto", "Categoría", "Stock", "Precio", "Estado", "Acciones"]
        for i in range(len(columnas)):
            ctk.CTkLabel(
                self.tabla, text=columnas[i], font=fuente(13, True),
                text_color=TEXTO_SUAVE, anchor="w",
            ).grid(row=0, column=i, sticky="ew", padx=10, pady=(0, 8))
        self.tabla.grid_columnconfigure(1, weight=1)

        productos = listar_productos()

        en_stock = 0
        bajo = 0
        agotado = 0
        for producto in productos:
            estado = calcular_estado(producto["stock"], producto["stock_minimo"])
            if estado == "En stock":
                en_stock = en_stock + 1
            elif estado == "Stock bajo":
                bajo = bajo + 1
            else:
                agotado = agotado + 1

        fila = 1
        mostrados = 0
        for producto in productos:
            estado = calcular_estado(producto["stock"], producto["stock_minimo"])
            texto = self.texto_busqueda.lower()
            if texto != "" and texto not in producto["nombre"].lower():
                continue
            if self.filtro_categoria != TODAS and producto["categoria"] != self.filtro_categoria:
                continue
            if self.filtro_estado != TODOS and estado != self.filtro_estado:
                continue
            self.dibujar_fila(producto, estado, fila)
            fila = fila + 2
            mostrados = mostrados + 1

        if mostrados == 0:
            ctk.CTkLabel(
                self.tabla, text="No hay productos que mostrar", font=fuente(14),
                text_color=TEXTO_SUAVE,
            ).grid(row=1, column=0, columnspan=7, pady=30)

        self.etiqueta_total.configure(text=str(len(productos)))
        self.etiqueta_stock.configure(text=str(en_stock))
        self.etiqueta_bajo.configure(text=str(bajo))
        self.etiqueta_agotado.configure(text=str(agotado))
        self.etiqueta_conteo.configure(text="Mostrando " + str(mostrados) + " de " + str(len(productos)))

    def dibujar_fila(self, producto, estado, fila):
        miniatura = ctk.CTkLabel(
            self.tabla, text=producto["nombre"][:1].upper(), font=fuente(14, True),
            text_color=LATERAL, fg_color=FONDO, corner_radius=10, width=36, height=36,
        )
        miniatura.grid(row=fila, column=0, padx=10, pady=6)

        ctk.CTkLabel(self.tabla, text=producto["nombre"], font=fuente(14, True), text_color=TEXTO, anchor="w").grid(row=fila, column=1, sticky="ew", padx=10)
        ctk.CTkLabel(self.tabla, text=producto["categoria"], font=fuente(14), text_color=TEXTO, anchor="w").grid(row=fila, column=2, sticky="ew", padx=10)
        ctk.CTkLabel(self.tabla, text=str(producto["stock"]), font=fuente(14), text_color=TEXTO, anchor="w").grid(row=fila, column=3, sticky="ew", padx=10)
        ctk.CTkLabel(self.tabla, text="$" + format(producto["precio"], ".2f"), font=fuente(14), text_color=TEXTO, anchor="w").grid(row=fila, column=4, sticky="ew", padx=10)

        fondo, letra = colores_estado(estado)
        ctk.CTkLabel(
            self.tabla, text=estado, font=fuente(12, True), text_color=letra,
            fg_color=fondo, corner_radius=12, width=90, height=26,
        ).grid(row=fila, column=5, padx=10)

        acciones = ctk.CTkFrame(self.tabla, fg_color="transparent")
        acciones.grid(row=fila, column=6, padx=10)
        ctk.CTkButton(
            acciones, text="Editar", width=70, height=28, corner_radius=14,
            fg_color=LATERAL, hover_color="#1B4455",
            command=lambda: self.editar(producto),
        ).pack(side="left", padx=3)
        ctk.CTkButton(
            acciones, text="Eliminar", width=70, height=28, corner_radius=14,
            fg_color="white", hover_color="#F9DCD3", text_color="#8C2D15",
            border_width=1, border_color="#D9A595",
            command=lambda: self.pedir_borrar(producto, False),
        ).pack(side="left", padx=3)

        ctk.CTkFrame(self.tabla, height=1, fg_color=BORDE).grid(row=fila + 1, column=0, columnspan=7, sticky="ew")

    #Acciones de la lista
    def al_buscar(self, evento):
        self.texto_busqueda = self.entrada_busqueda.get()
        self.actualizar_tabla()

    def al_cambiar_categoria(self, valor):
        self.filtro_categoria = valor
        self.actualizar_tabla()

    def al_cambiar_estado(self, valor):
        self.filtro_estado = valor
        self.actualizar_tabla()

    def nuevo(self):
        self.mostrar_formulario(None)

    def editar(self, producto):
        self.mostrar_formulario(producto)

    def pedir_borrar(self, producto, desde_formulario):
        if messagebox.askyesno("Eliminar producto", "¿Seguro que quieres eliminar " + producto["nombre"] + "?"):
            eliminar_producto(producto["id"])
            if desde_formulario:
                self.mostrar_lista()
            else:
                self.actualizar_tabla()

    #Pantalla de formulario
    def mostrar_formulario(self, producto):
        self.limpiar_vista()
        editando = producto is not None

        if editando:
            titulo = "Editar producto"
        else:
            titulo = "Nuevo producto"

        encabezado = crear_panel(self.vista)
        encabezado.pack(fill="x", pady=(0, 16))
        textos = ctk.CTkFrame(encabezado, fg_color="transparent")
        textos.pack(side="left", padx=20, pady=14)
        ctk.CTkLabel(textos, text="Productos / " + titulo, font=fuente(13), text_color=TEXTO_SUAVE).pack(anchor="w")
        ctk.CTkLabel(textos, text=titulo, font=fuente(22, True), text_color=TEXTO).pack(anchor="w")
        crear_boton_secundario(encabezado, "← Volver a productos", self.mostrar_lista).pack(side="right", padx=20)

        cuerpo = ctk.CTkFrame(self.vista, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True, pady=(0, 16))
        cuerpo.grid_columnconfigure(0, weight=2, uniform="columna")
        cuerpo.grid_columnconfigure(1, weight=1, uniform="columna")

        panel_datos = crear_panel(cuerpo)
        panel_datos.grid(row=0, column=0, sticky="new", padx=(0, 16))
        panel_datos.grid_columnconfigure(0, weight=1, uniform="campo")
        panel_datos.grid_columnconfigure(1, weight=1, uniform="campo")
        ctk.CTkLabel(panel_datos, text="Información general", font=fuente(16, True), text_color=TEXTO).grid(row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(16, 4))

        if editando:
            valor_nombre = producto["nombre"]
            valor_precio = format(producto["precio"], ".2f")
            valor_stock = str(producto["stock"])
            valor_minimo = str(producto["stock_minimo"])
        else:
            valor_nombre = ""
            valor_precio = ""
            valor_stock = ""
            valor_minimo = ""

        self.campo_nombre, self.error_nombre = self.crear_campo(panel_datos, 1, 0, "Nombre del producto", "Ej. Teclado USB", valor_nombre)

        caja_categoria = ctk.CTkFrame(panel_datos, fg_color="transparent")
        caja_categoria.grid(row=1, column=1, sticky="ew", padx=20, pady=(8, 0))
        ctk.CTkLabel(caja_categoria, text="Categoría", font=fuente(13, True), text_color=TEXTO_SUAVE).pack(anchor="w")
        self.menu_categoria = ctk.CTkComboBox(
            caja_categoria, values=listar_categorias(), height=40, corner_radius=20,
            border_width=1, border_color=BORDE, fg_color="white", button_color=BORDE,
            button_hover_color=BORDE, text_color=TEXTO, font=fuente(13),
            dropdown_font=fuente(13), dropdown_fg_color="white",
            dropdown_hover_color=FONDO, dropdown_text_color=TEXTO,
        )
        self.menu_categoria.pack(fill="x", pady=(4, 0))
        if editando:
            self.menu_categoria.set(producto["categoria"])
        else:
            self.menu_categoria.set("")
        self.error_categoria = ctk.CTkLabel(caja_categoria, text="", font=fuente(12), text_color="#8C2D15", height=16)
        self.error_categoria.pack(anchor="w")

        self.campo_precio, self.error_precio = self.crear_campo(panel_datos, 2, 0, "Precio de venta", "0.00", valor_precio)
        # Agregado por marcos: etiqueta distinta al editar o crear
        if editando:
            etiqueta_stock = "Stock actual (se cambia en Movimientos)"
        else:
            etiqueta_stock = "Stock inicial"
        # Modificado por marcos (antes la etiqueta era fija: "Stock actual")
        self.campo_stock, self.error_stock = self.crear_campo(panel_datos, 2, 1, etiqueta_stock, "0", valor_stock)
        # Agregado por marcos: bloquea el stock al editar
        if editando:
            # El stock de un producto existente solo cambia con entradas, salidas o ventas,
            # así todo queda registrado en el historial de movimientos.
            self.campo_stock.configure(state="disabled")
        self.campo_minimo, self.error_minimo = self.crear_campo(panel_datos, 3, 0, "Stock mínimo", "0", valor_minimo)
        panel_datos.grid_rowconfigure(3, minsize=90)

        panel_estado = crear_panel(cuerpo)
        panel_estado.grid(row=0, column=1, sticky="new")
        ctk.CTkLabel(panel_estado, text="Estado", font=fuente(16, True), text_color=TEXTO).pack(anchor="w", padx=20, pady=(16, 8))
        self.insignia = ctk.CTkLabel(
            panel_estado, text="", font=fuente(12, True),
            corner_radius=12, width=150, height=26,
        )
        self.insignia.pack(anchor="w", padx=20)
        ctk.CTkLabel(
            panel_estado, text="Se calcula comparando el stock actual con el stock mínimo.",
            font=fuente(13), text_color=TEXTO_SUAVE, wraplength=240, justify="left",
        ).pack(anchor="w", padx=20, pady=(10, 16))

        self.campo_stock.bind("<KeyRelease>", self.actualizar_insignia)
        self.campo_minimo.bind("<KeyRelease>", self.actualizar_insignia)
        self.actualizar_insignia()

        barra = crear_panel(self.vista)
        barra.pack(fill="x")
        if editando:
            ctk.CTkButton(
                barra, text="Eliminar producto", corner_radius=22, height=40,
                fg_color="white", hover_color="#F9DCD3", text_color="#8C2D15",
                border_width=1, border_color="#D9A595",
                command=lambda: self.pedir_borrar(producto, True),
            ).pack(side="left", padx=20, pady=16)

        derecha = ctk.CTkFrame(barra, fg_color="transparent")
        derecha.pack(side="right", padx=20, pady=16)
        crear_boton_secundario(derecha, "Cancelar", self.mostrar_lista).pack(side="left", padx=5)
        if editando:
            crear_boton_principal(derecha, "Guardar cambios", lambda: self.guardar(producto, False)).pack(side="left", padx=5)
        else:
            crear_boton_secundario(derecha, "Guardar y agregar otro", lambda: self.guardar(producto, True)).pack(side="left", padx=5)
            crear_boton_principal(derecha, "Guardar producto", lambda: self.guardar(producto, False)).pack(side="left", padx=5)

    def crear_campo(self, parent, fila, columna, etiqueta, ayuda, valor=""):
        caja = ctk.CTkFrame(parent, fg_color="transparent")
        caja.grid(row=fila, column=columna, sticky="ew", padx=20, pady=(8, 0))
        ctk.CTkLabel(caja, text=etiqueta, font=fuente(13, True), text_color=TEXTO_SUAVE).pack(anchor="w")
        entrada = ctk.CTkEntry(
            caja, placeholder_text=ayuda, height=38, corner_radius=12,
            border_color=BORDE, fg_color="white", text_color=TEXTO,
        )
        entrada.pack(fill="x", pady=(4, 0))
        if valor != "":
            entrada.insert(0, valor)
        error = ctk.CTkLabel(caja, text="", font=fuente(12), text_color="#8C2D15", height=16)
        error.pack(anchor="w")
        return entrada, error

    def actualizar_insignia(self, evento=None):
        try:
            estado = calcular_estado(int(self.campo_stock.get()), int(self.campo_minimo.get()))
        except ValueError:
            estado = "Se calcula al guardar"
        fondo, letra = colores_estado(estado)
        self.insignia.configure(text=estado, fg_color=fondo, text_color=letra)

    #Acciones del formulario
    def validar(self):
        correcto = True
        for error in [self.error_nombre, self.error_categoria, self.error_precio, self.error_stock, self.error_minimo]:
            error.configure(text="")

        if self.campo_nombre.get().strip() == "":
            self.error_nombre.configure(text="Escribe el nombre")
            correcto = False

        if self.menu_categoria.get().strip() == "":
            self.error_categoria.configure(text="Escribe o elige una categoría")
            correcto = False

        try:
            precio = float(self.campo_precio.get().replace(",", "."))
            if not math.isfinite(precio):
                self.error_precio.configure(text="Escribe un número")
                correcto = False
            elif precio < 0:
                self.error_precio.configure(text="No puede ser negativo")
                correcto = False
        except ValueError:
            self.error_precio.configure(text="Escribe un número")
            correcto = False

        try:
            if int(self.campo_stock.get()) < 0:
                self.error_stock.configure(text="No puede ser negativo")
                correcto = False
        except ValueError:
            self.error_stock.configure(text="Escribe un número entero")
            correcto = False

        try:
            if int(self.campo_minimo.get()) < 0:
                self.error_minimo.configure(text="No puede ser negativo")
                correcto = False
        except ValueError:
            self.error_minimo.configure(text="Escribe un número entero")
            correcto = False

        return correcto

    def guardar(self, producto, agregar_otro):
        if not self.validar():
            return

        nombre = self.campo_nombre.get().strip()
        categoria = self.menu_categoria.get().strip()
        precio = float(self.campo_precio.get().replace(",", "."))
        stock = int(self.campo_stock.get())
        minimo = int(self.campo_minimo.get())

        if producto is None:
            agregar_producto(nombre, categoria, precio, stock, minimo)
        else:
            editar_producto(producto["id"], nombre, categoria, precio, stock, minimo)

        if agregar_otro:
            self.mostrar_formulario(None)
        else:
            self.mostrar_lista()


#Prueba
if __name__ == "__main__":
    db.crear_tablas()
    ctk.set_appearance_mode("dark")
    ventana = ctk.CTk()
    ventana.title("Prueba de productos")
    ventana.geometry("1100x650")
    pantalla = ProductosFrame(ventana, {"id": 0, "nombre": "Demo", "rol": "admin"})
    pantalla.pack(fill="both", expand=True)
    ventana.mainloop()
