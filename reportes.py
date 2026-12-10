"""Ventana de reportes: dashboard, exportar a CSV/PDF, gráficos simples y filtros.

Autor: Wilcely Almonte
"""

import csv
import tkinter as tk
from datetime import datetime
import customtkinter as ctk
from tkinter import filedialog, messagebox

try:
    import database
except ImportError:
    database = None

try:
    from fpdf import FPDF
except ImportError:
    FPDF = None

# Colores 
FONDO = "#CFE3EC"
LATERAL = "#24566B"
PANEL = "#F4F9FC"
TEXTO = "#1F4254"
TEXTO_SUAVE = "#3D6173"
BORDE = "#A9CBD8"
COLOR_BAJO = "#E08A3C"
COLOR_AGOTADO = "#C8553D"


MONEDA = "$"

TODAS = "Todas las categorías"
TODOS_TIPOS = "Todos los tipos"
TODOS_USUARIOS = "Todos los usuarios"  # Agregado por marcos

REP_GENERAL = "Inventario general"
REP_REPONER = "Productos por reponer"
REP_MOVIMIENTOS = "Movimientos de stock"
REP_VENTAS = "Ventas realizadas"  # Agregado por marcos

DESCRIPCIONES = {
    REP_GENERAL: "Todos los productos con su categoría, precio, stock, estado y valor en inventario.",
    REP_REPONER: "Productos con stock igual o menor al mínimo y cuántas unidades faltan para llegar al mínimo.",
    REP_MOVIMIENTOS: "Historial de entradas y salidas de stock, del más reciente al más antiguo.",
    # Agregado por marcos
    REP_VENTAS: "Ventas registradas con su fecha, usuario, cantidad de artículos y total cobrado.",
}

# Cantidad máxima de barras en los gráficos.
MAX_BARRAS = 8
# Filas que se ven en pantalla 
MAX_FILAS_VISTA = 50


# ---------------------------------------------------------------- datos
def obtener_productos():
    if database is None:
        return []
    database.crear_tablas()
    return database.listar_productos()


def obtener_movimientos(tipo=None):
    if database is None:
        return []
    database.crear_tablas()
    return database.listar_movimientos(tipo=tipo)


# Agregado por marcos
def obtener_ventas():
    if database is None or not hasattr(database, "listar_ventas"):
        return []
    database.crear_tablas()
    return database.listar_ventas()


def calcular_estado(stock, minimo):
    if stock == 0:
        return "Agotado"
    if stock <= minimo:
        return "Stock bajo"
    return "En stock"


def color_estado(estado):
    if estado == "Agotado":
        return COLOR_AGOTADO
    if estado == "Stock bajo":
        return COLOR_BAJO
    return LATERAL


def preparar_datos_prueba():
    # Solo se usa al correr este archivo solo 
    # Dentro de la app no se llama, así que no mete datos falsos.
    if database is None:
        return
    database.crear_tablas()
    if not database.listar_productos() and hasattr(database, "cargar_datos_prueba"):
        database.cargar_datos_prueba()
    if not database.listar_movimientos():
        ejemplos = [
            ("entrada", 20, "Compra a suplidor"),
            ("salida", 5, "Venta del día"),
            ("salida", 3, "Venta del día"),
            ("entrada", 10, "Reposición"),
            ("salida", 2, "Venta del día"),
        ]
        for producto, (tipo, cantidad, nota) in zip(database.listar_productos(), ejemplos):
            database.registrar_movimiento(producto["id"], tipo, cantidad, 0, nota)


# ---------------------------------------------------------------- ayudas
def formatear(valor, tipo):
    if tipo == "m":
        return f"{MONEDA}{valor:,.2f}"
    return str(valor)


def texto_pdf(valor):
    # El PDF básico solo acepta ciertos caracteres
    return str(valor).encode("latin-1", "replace").decode("latin-1")


def ajustar_texto(pdf, valor, ancho):
    # Recorta el texto para que quepa dentro de la celda del PDF.
    texto = texto_pdf(valor)
    while texto and pdf.get_string_width(texto) > ancho - 2:
        texto = texto[:-1]
    return texto


def fuente(tamano, negrita=False):
    if negrita:
        return ctk.CTkFont(size=tamano, weight="bold")
    return ctk.CTkFont(size=tamano)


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
    return ctk.CTkOptionMenu(
        parent, values=valores, command=comando, width=ancho, height=38,
        corner_radius=12, fg_color="white", button_color=BORDE,
        button_hover_color=BORDE, text_color=TEXTO,
    )


def mostrar_error_archivo(error):
    # Mensaje claro en vez de que el programa se cierre.
    if isinstance(error, PermissionError):
        messagebox.showerror(
            "No se pudo guardar",
            "El archivo está abierto en otro programa (por ejemplo Excel) "
            "o no tienes permiso para guardar ahí.\n\n"
            "Ciérralo o elige otro nombre e inténtalo de nuevo.",
        )
    else:
        messagebox.showerror("No se pudo guardar", f"Ocurrió un error al guardar el archivo:\n{error}")


def dibujar_barras(canvas, titulo, datos, vacio, nota=None):
    # datos: lista de (etiqueta, valor, color, texto_sobre_la_barra)
    canvas.delete("all")
    ancho = canvas.winfo_width()
    alto = canvas.winfo_height()
    if ancho < 100:
        ancho = 400
    if alto < 100:
        alto = 240
    centro = ancho / 2

    canvas.create_text(centro, 16, text=titulo, fill=TEXTO, font=("Arial", 11, "bold"))

    if not datos:
        canvas.create_text(centro, alto / 2, text=vacio, fill=TEXTO_SUAVE, font=("Arial", 11))
        return

    base = alto - 38
    alto_max = base - 45
    mayor = max(d[1] for d in datos) or 1
    espacio = (ancho - 40) / len(datos)
    ancho_barra = max(10, min(60, espacio - 14))

    for i, (etiqueta, valor, color, texto) in enumerate(datos):
        x0 = 20 + i * espacio + (espacio - ancho_barra) / 2
        x1 = x0 + ancho_barra
        altura = valor / mayor * alto_max
        canvas.create_rectangle(x0, base - altura, x1, base, fill=color, outline="")
        canvas.create_text((x0 + x1) / 2, base - altura - 9, text=texto, fill=TEXTO, font=("Arial", 9))
        canvas.create_text((x0 + x1) / 2, base + 14, text=str(etiqueta)[:10], fill=TEXTO, font=("Arial", 9))

    if nota:
        canvas.create_text(centro, alto - 9, text=nota, fill=TEXTO_SUAVE, font=("Arial", 9))


# ---------------------------------------------------------------- pantalla
class ReportesFrame(ctk.CTkFrame):
    def __init__(self, parent, usuario):
        super().__init__(parent, fg_color=FONDO)
        self.usuario = usuario
        self.datos_stock = []
        self.datos_categoria = []
        self.titulo_stock = "Productos con menos stock"

        vista = ctk.CTkFrame(self, fg_color="transparent")
        vista.pack(fill="both", expand=True, padx=20, pady=20)

        # Encabezado
        encabezado = crear_panel(vista)
        encabezado.pack(fill="x", pady=(0, 16))
        textos = ctk.CTkFrame(encabezado, fg_color="transparent")
        textos.pack(side="left", padx=20, pady=14)
        ctk.CTkLabel(textos, text="Reportes", font=fuente(22, True), text_color=TEXTO).pack(anchor="w")
        ctk.CTkLabel(
            textos, text="Resumen del inventario y reportes de productos y movimientos de stock",
            font=fuente(13), text_color=TEXTO_SUAVE,
        ).pack(anchor="w")
        crear_boton_secundario(encabezado, "Actualizar", self.actualizar).pack(side="right", padx=20)

        # Pestañas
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
        self.construir_dashboard(self.pestanas.add("Dashboard"))
        self.construir_reportes(self.pestanas.add("Reportes"))

        # Se refresca solo cada vez que la pantalla se muestra.
        self.bind("<Map>", lambda evento: self.actualizar())
        self.actualizar()

    # ------------------------------------------------------------ dashboard
    def construir_dashboard(self, tab):
        tarjetas = ctk.CTkFrame(tab, fg_color="transparent")
        tarjetas.pack(fill="x", pady=(8, 12))
        for i in range(3):
            tarjetas.grid_columnconfigure(i, weight=1, uniform="tarjeta")

        self.lbl_total = self.crear_tarjeta(tarjetas, 0, 0, "Total de productos", "#DFF1EA")
        self.lbl_stock = self.crear_tarjeta(tarjetas, 0, 1, "En stock", "#DFF1EA")
        self.lbl_bajo = self.crear_tarjeta(tarjetas, 0, 2, "Stock bajo", "#FDECD8")
        self.lbl_agotado = self.crear_tarjeta(tarjetas, 1, 0, "Agotados", "#F9DCD3")
        self.lbl_valor = self.crear_tarjeta(tarjetas, 1, 1, "Valor del inventario", "#E3EEF3")
        self.lbl_movs = self.crear_tarjeta(tarjetas, 1, 2, "Movimientos registrados", "#E3EEF3")
        # Agregado por marcos: tres tarjetas de ventas
        self.lbl_ingresos = self.crear_tarjeta(tarjetas, 2, 0, "Ingresos por ventas", "#DFF1EA")
        self.lbl_ventas = self.crear_tarjeta(tarjetas, 2, 1, "Ventas realizadas", "#E3EEF3")
        self.lbl_ticket = self.crear_tarjeta(tarjetas, 2, 2, "Venta promedio", "#E3EEF3")

        graficos = ctk.CTkFrame(tab, fg_color="transparent")
        graficos.pack(fill="both", expand=True)
        graficos.grid_columnconfigure(0, weight=1, uniform="grafico")
        graficos.grid_columnconfigure(1, weight=1, uniform="grafico")
        graficos.grid_rowconfigure(0, weight=1)

        self.canvas_stock = tk.Canvas(
            graficos, height=170, bg="white", highlightthickness=1, highlightbackground=BORDE  # Modificado por marcos (antes height=240)
        )
        self.canvas_stock.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        self.canvas_categoria = tk.Canvas(
            graficos, height=170, bg="white", highlightthickness=1, highlightbackground=BORDE  # Modificado por marcos (antes height=240)
        )
        self.canvas_categoria.grid(row=0, column=1, sticky="nsew", padx=(7, 0))

        self.canvas_stock.bind("<Configure>", lambda evento: self.dibujar_graficos())
        self.canvas_categoria.bind("<Configure>", lambda evento: self.dibujar_graficos())

    def crear_tarjeta(self, parent, fila, columna, titulo, color_icono):
        tarjeta = ctk.CTkFrame(parent, fg_color=PANEL, border_width=1, border_color=BORDE, corner_radius=14)
        separacion = 0 if columna == 0 else 14
        espacio_abajo = 12 if fila < 2 else 0  # Modificado por marcos (antes: fila == 0, porque ahora hay 3 filas)
        tarjeta.grid(row=fila, column=columna, sticky="ew", padx=(separacion, 0), pady=(0, espacio_abajo))
        icono = ctk.CTkFrame(tarjeta, width=40, height=40, fg_color=color_icono, corner_radius=10)
        icono.grid(row=0, column=0, rowspan=2, padx=(16, 12), pady=12)
        numero = ctk.CTkLabel(tarjeta, text="0", font=fuente(22, True), text_color=TEXTO)
        numero.grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(tarjeta, text=titulo, font=fuente(13), text_color=TEXTO_SUAVE).grid(
            row=1, column=1, sticky="w", pady=(0, 8)
        )
        return numero

    def actualizar_dashboard(self):
        productos = obtener_productos()
        movimientos = obtener_movimientos()
        ventas = obtener_ventas()  # Agregado por marcos

        en_stock = 0
        bajo = 0
        agotado = 0
        valor = 0
        por_categoria = {}
        for p in productos:
            estado = calcular_estado(p["stock"], p["stock_minimo"])
            if estado == "En stock":
                en_stock += 1
            elif estado == "Stock bajo":
                bajo += 1
            else:
                agotado += 1
            valor_producto = p["precio"] * p["stock"]
            valor += valor_producto
            por_categoria[p["categoria"]] = por_categoria.get(p["categoria"], 0) + valor_producto

        self.lbl_total.configure(text=str(len(productos)))
        self.lbl_stock.configure(text=str(en_stock))
        self.lbl_bajo.configure(text=str(bajo))
        self.lbl_agotado.configure(text=str(agotado))
        self.lbl_valor.configure(text=f"{MONEDA}{valor:,.2f}")
        self.lbl_movs.configure(text=str(len(movimientos)))
        # Agregado por marcos: números de las tarjetas de ventas
        ingresos = sum(v["total"] for v in ventas)
        self.lbl_ingresos.configure(text=f"{MONEDA}{ingresos:,.2f}")
        self.lbl_ventas.configure(text=str(len(ventas)))
        promedio = ingresos / len(ventas) if ventas else 0
        self.lbl_ticket.configure(text=f"{MONEDA}{promedio:,.2f}")

        # Gráfico 1: productos con menos stock
        menores = sorted(productos, key=lambda p: p["stock"])[:MAX_BARRAS]
        self.datos_stock = [
            (p["nombre"], p["stock"], color_estado(calcular_estado(p["stock"], p["stock_minimo"])), str(p["stock"]))
            for p in menores
        ]
        if len(productos) > MAX_BARRAS:
            self.titulo_stock = f"Los {MAX_BARRAS} productos con menos stock (de {len(productos)})"
        else:
            self.titulo_stock = "Productos con menos stock"

        # Gráfico 2: valor del inventario por categoría
        categorias = sorted(por_categoria.items(), key=lambda par: par[1], reverse=True)[:MAX_BARRAS]
        self.datos_categoria = [(cat, val, LATERAL, f"{val:,.0f}") for cat, val in categorias]

        self.dibujar_graficos()

    def dibujar_graficos(self):
        dibujar_barras(
            self.canvas_stock, self.titulo_stock, self.datos_stock,
            "No hay productos registrados", "Naranja = stock bajo, rojo = agotado",
        )
        dibujar_barras(
            self.canvas_categoria, f"Valor del inventario por categoría ({MONEDA})",
            self.datos_categoria, "No hay productos registrados",
        )

    # ------------------------------------------------------------ reportes
    def construir_reportes(self, tab):
        barra = ctk.CTkFrame(tab, fg_color="transparent")
        barra.pack(fill="x", pady=(8, 4))

        self.menu_reporte = crear_menu(
            barra, [REP_GENERAL, REP_REPONER, REP_MOVIMIENTOS, REP_VENTAS], self.al_cambiar_reporte, 230  # Modificado por marcos (se agregó REP_VENTAS)
        )
        self.menu_reporte.pack(side="left")

        self.menu_filtro = crear_menu(barra, [TODAS], lambda valor: self.mostrar_reporte(), 210)
        self.menu_filtro.pack(side="left", padx=12)

        crear_boton_principal(barra, "Exportar a PDF", self.exportar_pdf).pack(side="right")
        crear_boton_secundario(barra, "Exportar a CSV", self.exportar_csv).pack(side="right", padx=8)

        self.lbl_descripcion = ctk.CTkLabel(
            tab, text="", font=fuente(13), text_color=TEXTO_SUAVE, anchor="w", justify="left"
        )
        self.lbl_descripcion.pack(fill="x", padx=4, pady=(4, 0))

        self.lbl_resumen = ctk.CTkLabel(tab, text="", font=fuente(14, True), text_color=TEXTO, anchor="w")
        self.lbl_resumen.pack(fill="x", padx=4, pady=(2, 6))

        self.tabla = ctk.CTkScrollableFrame(tab, fg_color="white", corner_radius=10)
        self.tabla.pack(fill="both", expand=True)

    def al_cambiar_reporte(self, valor):
        self.configurar_filtro()
        self.mostrar_reporte()

    def configurar_filtro(self):
        if self.menu_reporte.get() == REP_MOVIMIENTOS:
            valores = [TODOS_TIPOS, "entrada", "salida"]
        # Agregado por marcos: filtro del reporte de ventas
        elif self.menu_reporte.get() == REP_VENTAS:
            valores = [TODOS_USUARIOS] + sorted({v["usuario"] for v in obtener_ventas()})
        else:
            categorias = sorted({p["categoria"] for p in obtener_productos()})
            valores = [TODAS] + categorias
        actual = self.menu_filtro.get()
        self.menu_filtro.configure(values=valores)
        if actual not in valores:
            self.menu_filtro.set(valores[0])

    def construir_reporte(self):
        # Arma el reporte elegido. Lo usan la vista previa, el CSV y el PDF.
        nombre = self.menu_reporte.get()
        filtro = self.menu_filtro.get()

        if nombre == REP_MOVIMIENTOS:
            tipo = None if filtro == TODOS_TIPOS else filtro
            movimientos = obtener_movimientos(tipo)
            columnas = [
                ("Fecha", "t", 36), ("Producto", "t", 42), ("Tipo", "t", 20),
                ("Cantidad", "t", 22), ("Usuario", "t", 28), ("Nota", "t", 42),
            ]
            filas = [
                [m["fecha"], m["producto"], m["tipo"].capitalize(), m["cantidad"], m["usuario"], m["nota"]]
                for m in movimientos
            ]
            entradas = sum(1 for m in movimientos if m["tipo"] == "entrada")
            resumen = [
                f"Movimientos: {len(movimientos)}",
                f"Entradas: {entradas}",
                f"Salidas: {len(movimientos) - entradas}",
            ]
            titulo = "Reporte de movimientos de stock"
            archivo = "reporte_movimientos"
        # Agregado por marcos: reporte de ventas
        elif nombre == REP_VENTAS:
            ventas = obtener_ventas()
            if filtro != TODOS_USUARIOS:
                ventas = [v for v in ventas if v["usuario"] == filtro]
            columnas = [
                ("Venta", "t", 22), ("Fecha", "t", 45), ("Usuario", "t", 45),
                ("Artículos", "t", 30), ("Total", "m", 40),
            ]
            filas = [[v["id"], v["fecha"], v["usuario"], v["articulos"], v["total"]] for v in ventas]
            ingresos = sum(fila[4] for fila in filas)
            promedio = ingresos / len(filas) if filas else 0
            resumen = [
                f"Ventas: {len(filas)}",
                f"Ingresos: {MONEDA}{ingresos:,.2f}",
                f"Venta promedio: {MONEDA}{promedio:,.2f}",
            ]
            titulo = "Reporte de ventas"
            archivo = "reporte_ventas"
        else:
            productos = obtener_productos()
            if filtro != TODAS:
                productos = [p for p in productos if p["categoria"] == filtro]

            if nombre == REP_REPONER:
                productos = [p for p in productos if p["stock"] <= p["stock_minimo"]]
                columnas = [
                    ("Producto", "t", 70), ("Categoría", "t", 45), ("Stock", "t", 25),
                    ("Mínimo", "t", 25), ("Faltan", "t", 25),
                ]
                filas = [
                    [p["nombre"], p["categoria"], p["stock"], p["stock_minimo"],
                    max(0, p["stock_minimo"] - p["stock"])]
                    for p in productos
                ]
                resumen = [f"Productos por reponer: {len(filas)}"]
                titulo = "Reporte de productos por reponer"
                archivo = "reporte_por_reponer"
            else:
                columnas = [
                    ("Producto", "t", 45), ("Categoría", "t", 30), ("Precio", "m", 24),
                    ("Stock", "t", 16), ("Mínimo", "t", 18), ("Estado", "t", 24), ("Valor", "m", 33),
                ]
                filas = [
                    [p["nombre"], p["categoria"], p["precio"], p["stock"], p["stock_minimo"],
                     calcular_estado(p["stock"], p["stock_minimo"]), p["precio"] * p["stock"]]
                    for p in productos
                ]
                valor = sum(fila[6] for fila in filas)
                resumen = [f"Productos: {len(filas)}", f"Valor total: {MONEDA}{valor:,.2f}"]
                titulo = "Reporte de inventario general"
                archivo = "reporte_inventario"

        return {
            "nombre": nombre,
            "filtro": filtro,
            "titulo": titulo,
            "archivo": archivo,
            "descripcion": DESCRIPCIONES[nombre],
            "columnas": columnas,
            "filas": filas,
            "resumen": resumen,
        }

    def mostrar_reporte(self):
        reporte = self.construir_reporte()
        columnas = reporte["columnas"]
        filas = reporte["filas"]

        self.lbl_descripcion.configure(text=reporte["descripcion"])
        self.lbl_resumen.configure(text="   |   ".join(reporte["resumen"]))

        for widget in self.tabla.winfo_children():
            widget.destroy()
        for i in range(10):
            self.tabla.grid_columnconfigure(i, weight=0)

        for i, (nombre, tipo, ancho) in enumerate(columnas):
            ctk.CTkLabel(
                self.tabla, text=nombre, font=fuente(13, True), text_color=TEXTO_SUAVE, anchor="w"
            ).grid(row=0, column=i, sticky="ew", padx=10, pady=(4, 6))
            self.tabla.grid_columnconfigure(i, weight=1)

        if not filas:
            ctk.CTkLabel(
                self.tabla, text="No hay datos para este reporte y filtro",
                font=fuente(14), text_color=TEXTO_SUAVE,
            ).grid(row=1, column=0, columnspan=len(columnas), pady=30)
            return

        for numero, fila in enumerate(filas[:MAX_FILAS_VISTA], start=1):
            for i, valor in enumerate(fila):
                ctk.CTkLabel(
                    self.tabla, text=formatear(valor, columnas[i][1]),
                    font=fuente(13), text_color=TEXTO, anchor="w",
                ).grid(row=numero, column=i, sticky="ew", padx=10, pady=2)

        if len(filas) > MAX_FILAS_VISTA:
            ctk.CTkLabel(
                self.tabla,
                text=f"Mostrando {MAX_FILAS_VISTA} de {len(filas)}. El archivo exportado trae todos.",
                font=fuente(12), text_color=TEXTO_SUAVE,
            ).grid(row=MAX_FILAS_VISTA + 1, column=0, columnspan=len(columnas), pady=10)

    def actualizar(self):
        # Vuelve a leer la base de datos.
        self.configurar_filtro()
        self.actualizar_dashboard()
        self.mostrar_reporte()

    # ------------------------------------------------------------ exportar
    def exportar_csv(self):
        reporte = self.construir_reporte()
        if not reporte["filas"]:
            messagebox.showwarning("Sin datos", "No hay datos para exportar con este reporte y filtro.")
            return

        ruta = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Archivo CSV", "*.csv")],
            initialfile=f"{reporte['archivo']}.csv",
        )
        if not ruta:
            return

        columnas = reporte["columnas"]
        try:
            with open(ruta, "w", newline="", encoding="utf-8-sig") as archivo:
                escritor = csv.writer(archivo, delimiter=";")
                escritor.writerow([columna[0] for columna in columnas])
                for fila in reporte["filas"]:
                    escritor.writerow(
                        [round(valor, 2) if columnas[i][1] == "m" else valor for i, valor in enumerate(fila)]
                    )
        except OSError as error:
            mostrar_error_archivo(error)
            return

        messagebox.showinfo("Listo", "Reporte exportado correctamente.")

    def exportar_pdf(self):
        if FPDF is None:
            messagebox.showerror("Falta instalar", "Instala la librería con: pip install fpdf2")
            return

        reporte = self.construir_reporte()
        if not reporte["filas"]:
            messagebox.showwarning("Sin datos", "No hay datos para exportar con este reporte y filtro.")
            return

        ruta = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("Archivo PDF", "*.pdf")],
            initialfile=f"{reporte['archivo']}.pdf",
        )
        if not ruta:
            return

        columnas = reporte["columnas"]
        fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
        nombre_usuario = self.usuario.get("nombre", "")

        pdf = FPDF()
        pdf.add_page()

        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, texto_pdf(reporte["titulo"]), new_x="LMARGIN", new_y="NEXT", align="C")

        pdf.set_font("Helvetica", "I", 9)
        pdf.cell(
            0, 6, texto_pdf(f"Generado el {fecha} por {nombre_usuario}"),
            new_x="LMARGIN", new_y="NEXT", align="C",
        )
        pdf.ln(3)

        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 8, texto_pdf(f"Filtro: {reporte['filtro']}"), new_x="LMARGIN", new_y="NEXT")
        for linea in reporte["resumen"]:
            pdf.cell(0, 8, texto_pdf(linea), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

        def dibujar_encabezados():
            pdf.set_font("Helvetica", "B", 9)
            for nombre, tipo, ancho in columnas:
                pdf.cell(ancho, 8, texto_pdf(nombre), border=1, align="C")
            pdf.ln()
            pdf.set_font("Helvetica", "", 9)

        dibujar_encabezados()
        for fila in reporte["filas"]:
            if pdf.will_page_break(8):
                pdf.add_page()
                dibujar_encabezados()
            for i, valor in enumerate(fila):
                nombre, tipo, ancho = columnas[i]
                pdf.cell(ancho, 8, ajustar_texto(pdf, formatear(valor, tipo), ancho), border=1)
            pdf.ln()

        try:
            pdf.output(ruta)
        except OSError as error:
            mostrar_error_archivo(error)
            return

        messagebox.showinfo("Listo", "PDF exportado correctamente.")


if __name__ == "__main__":
    preparar_datos_prueba()
    ventana = ctk.CTk()
    ventana.title("Prueba de reportes")
    ventana.geometry("1100x720")
    ReportesFrame(ventana, {"id": 0, "nombre": "Demo", "rol": "admin"}).pack(fill="both", expand=True)
    ventana.mainloop()