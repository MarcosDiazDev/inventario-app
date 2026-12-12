"""Ventana de reportes: dashboard, exportar a CSV/PDF, gráficos simples y filtros.

Autor: Wilcely Almonte
"""

import csv
import os
import subprocess
import sys
import tkinter as tk
from datetime import datetime, timedelta
import customtkinter as ctk
from tkinter import filedialog, messagebox

# Si no existe database.py la pantalla se muestra vacía
try:
    import database
except ImportError:
    database = None

# Para el PDF hay que instalar fpdf2
try:
    from fpdf import FPDF
except ImportError:
    FPDF = None

# Colores (los copié de productos.py para que se vea igual)
FONDO = "#CFE3EC"
LATERAL = "#24566B"
PANEL = "#F4F9FC"
TEXTO = "#1F4254"
TEXTO_SUAVE = "#3D6173"
BORDE = "#A9CBD8"
COLOR_BAJO = "#E08A3C"
COLOR_AGOTADO = "#C8553D"

# Colores de los iconos (fondo, línea)
ICONO_NORMAL = ("#E3EEF3", "#1F4A5D")
ICONO_OK = ("#DFF1EA", "#1B6149")
ICONO_BAJO = ("#FDECD8", "#80440C")
ICONO_AGOTADO = ("#F9DCD3", "#8C2D15")

# Si el grupo prefiere RD$, solo se cambia esta línea
MONEDA = "$"

TODAS = "Todas las categorías"
TODOS_TIPOS = "Todos los tipos"

# Nombres de los reportes
REP_GENERAL = "Inventario general"
REP_REPONER = "Productos por reponer"
REP_MOVIMIENTOS = "Movimientos de stock"
REP_TOP = "Productos más movidos"
REP_SIN_MOV = "Productos sin movimiento"

REPORTES = [REP_GENERAL, REP_REPONER, REP_MOVIMIENTOS, REP_TOP, REP_SIN_MOV]
# Los reportes que usan el rango de fechas
REPORTES_CON_FECHAS = (REP_MOVIMIENTOS, REP_TOP, REP_SIN_MOV)

# Lo que explica cada reporte debajo del menú
DESCRIPCIONES = {
    REP_GENERAL: "Todos los productos con su categoría, precio, stock, estado y valor en inventario.",
    REP_REPONER: "Productos con stock igual o menor al mínimo y cuántas unidades faltan para llegar al mínimo.",
    REP_MOVIMIENTOS: "Historial de entradas y salidas de stock, del más reciente al más antiguo.",
    REP_TOP: "Ranking de productos por unidades que salieron (ventas) en el período. Entradas y salidas en unidades.",
    REP_SIN_MOV: "Productos sin entradas ni salidas en el período: stock estancado y dinero detenido.",
}

# Máximo de barras en cada gráfico
MAX_BARRAS = 8
# Días que se muestran en el gráfico de entradas y salidas
DIAS_GRAFICO = 14
# Filas que se ven en la tabla (el archivo exportado trae todas)
MAX_FILAS_VISTA = 50


# Datos
def obtener_productos():
    # Traigo los productos de database.py
    if database is None:
        return []
    database.crear_tablas()
    return database.listar_productos()


def obtener_movimientos(tipo=None):
    # Traigo los movimientos, y si me pasan un tipo solo ese
    if database is None:
        return []
    database.crear_tablas()
    return database.listar_movimientos(tipo=tipo)


def calcular_estado(stock, minimo):
    # Uso el mismo criterio que productos.py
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


def filtrar_movimientos(movimientos, desde, hasta, texto=""):
    # Dejo solo los movimientos que están dentro del rango y que coinciden con la búsqueda
    resultado = []
    for m in movimientos:
        dia = m["fecha"][:10]
        if desde and dia < desde.isoformat():
            continue
        if hasta and dia > hasta.isoformat():
            continue
        if texto and texto not in m["producto"].lower():
            continue
        resultado.append(m)
    return resultado


def agrupar_por_dia(movimientos, max_dias):
    # Sumo las unidades de entradas y salidas de cada día para el gráfico
    por_dia = {}
    for m in movimientos:
        dia = m["fecha"][:10]
        entradas, salidas = por_dia.get(dia, (0, 0))
        if m["tipo"] == "entrada":
            entradas += m["cantidad"]
        else:
            salidas += m["cantidad"]
        por_dia[dia] = (entradas, salidas)

    grupos = []
    for dia in sorted(por_dia)[-max_dias:]:
        entradas, salidas = por_dia[dia]
        etiqueta = f"{dia[8:10]}/{dia[5:7]}"
        grupos.append((etiqueta, [(entradas, LATERAL, str(entradas)), (salidas, COLOR_BAJO, str(salidas))]))
    return grupos


def preparar_datos_prueba():
    # Esto solo se usa cuando corro este archivo solo, para tener datos de ejemplo
    # Dentro de la app no se llama
    if database is None:
        return
    database.crear_tablas()
    if not database.listar_productos() and hasattr(database, "cargar_datos_prueba"):
        database.cargar_datos_prueba()
    if not database.listar_movimientos():
        productos = database.listar_productos()
        ejemplos = [
            (0, "entrada", 20, "Compra a suplidor"),
            (0, "salida", 5, "Venta del día"),
            (1, "salida", 3, "Venta del día"),
            (2, "entrada", 10, "Reposición"),
            (1, "salida", 2, "Venta del día"),
        ]
        for indice, tipo, cantidad, nota in ejemplos:
            if indice < len(productos):
                database.registrar_movimiento(productos[indice]["id"], tipo, cantidad, 0, nota)


# Funciones auxiliares
def leer_fecha(texto):
    # Si el campo está vacío no hay límite, y si está mal escrito devuelvo que no es válida
    texto = texto.strip()
    if not texto:
        return None, True
    try:
        return datetime.strptime(texto, "%d/%m/%Y").date(), True
    except ValueError:
        return None, False


def texto_periodo(desde, hasta):
    # Texto que sale en el resumen según las fechas elegidas
    if desde and hasta:
        return f"{desde:%d/%m/%Y} al {hasta:%d/%m/%Y}"
    if desde:
        return f"desde {desde:%d/%m/%Y}"
    if hasta:
        return f"hasta {hasta:%d/%m/%Y}"
    return "todo el historial"


def formatear(valor, tipo):
    # "m" es dinero y "t" es texto o número normal
    if tipo == "m":
        return f"{MONEDA}{valor:,.2f}"
    return str(valor)


def clave_orden(valor):
    # Para ordenar el texto sin importar mayúsculas
    if isinstance(valor, str):
        return valor.lower()
    return valor


def texto_pdf(valor):
    # El PDF da error con algunos símbolos raros, así que los cambio
    return str(valor).encode("latin-1", "replace").decode("latin-1")


def ajustar_texto(pdf, valor, ancho):
    # Recorto el texto para que quepa en la celda del PDF
    texto = texto_pdf(valor)
    while texto and pdf.get_string_width(texto) > ancho - 2:
        texto = texto[:-1]
    return texto


def hex_a_rgb(color):
    # Paso el color de "#24566B" a números porque el PDF lo pide así
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def abrir_archivo(ruta):
    # Abro el archivo exportado con el programa que tenga la computadora
    try:
        if sys.platform.startswith("win"):
            os.startfile(ruta)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", ruta])
        else:
            subprocess.Popen(["xdg-open", ruta])
    except Exception:
        pass


def fuente(tamano, negrita=False):
    if negrita:
        return ctk.CTkFont(size=tamano, weight="bold")
    return ctk.CTkFont(size=tamano)


# Componentes con el mismo estilo de productos.py
def crear_panel(parent):
    return ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=14)


def crear_boton_principal(parent, texto, comando, ancho=140, alto=40):
    return ctk.CTkButton(
        parent, text=texto, command=comando, width=ancho, height=alto,
        fg_color=LATERAL, hover_color="#1B4455", text_color="white",
        corner_radius=22,
    )


def crear_boton_secundario(parent, texto, comando, ancho=140, alto=40):
    return ctk.CTkButton(
        parent, text=texto, command=comando, width=ancho, height=alto,
        fg_color="white", hover_color=FONDO, text_color=TEXTO,
        border_width=1, border_color=BORDE,
        corner_radius=22,
    )


def crear_menu(parent, valores, comando=None, ancho=200):
    return ctk.CTkOptionMenu(
        parent, values=valores, command=comando, width=ancho, height=38,
        corner_radius=12, fg_color="white", button_color=BORDE,
        button_hover_color=BORDE, text_color=TEXTO,
    )


def crear_entrada(parent, ayuda, ancho):
    return ctk.CTkEntry(
        parent, placeholder_text=ayuda, width=ancho, height=36, corner_radius=18,
        border_color=BORDE, fg_color="white", text_color=TEXTO,
    )


def crear_icono(parent, nombre, fondo, trazo):
    # Dibujo los iconos con líneas y círculos para no depender de imágenes
    marco = ctk.CTkFrame(parent, width=40, height=40, fg_color=fondo, corner_radius=10)
    lienzo = tk.Canvas(marco, width=28, height=28, bg=fondo, highlightthickness=0)
    lienzo.place(relx=0.5, rely=0.5, anchor="center")
    linea = {"fill": trazo, "width": 2, "capstyle": tk.ROUND, "joinstyle": tk.ROUND}

    if nombre == "caja":
        # Caja para el total de productos
        lienzo.create_rectangle(3, 5, 25, 11, outline=trazo, width=2)
        lienzo.create_rectangle(5, 11, 23, 24, outline=trazo, width=2)
        lienzo.create_line(11, 16, 17, 16, **linea)
    elif nombre == "check":
        # Check para los que están en stock
        lienzo.create_oval(3, 3, 25, 25, outline=trazo, width=2)
        lienzo.create_line(8, 14, 12, 18, 20, 10, **linea)
    elif nombre == "bajada":
        # Flecha hacia abajo para el stock bajo
        lienzo.create_line(4, 8, 11, 15, 15, 11, 24, 20, **linea)
        lienzo.create_line(24, 13, 24, 20, 17, 20, **linea)
    elif nombre == "x":
        # X para los agotados
        lienzo.create_oval(3, 3, 25, 25, outline=trazo, width=2)
        lienzo.create_line(10, 10, 18, 18, **linea)
        lienzo.create_line(18, 10, 10, 18, **linea)
    elif nombre == "dinero":
        # Signo de dinero para el valor del inventario
        lienzo.create_oval(3, 3, 25, 25, outline=trazo, width=2)
        lienzo.create_text(14, 14, text="$", fill=trazo, font=("Arial", 12, "bold"))
    elif nombre == "flechas":
        # Flechas arriba y abajo para los movimientos
        lienzo.create_line(9, 23, 9, 5, **linea)
        lienzo.create_line(4, 10, 9, 5, 14, 10, **linea)
        lienzo.create_line(19, 5, 19, 23, **linea)
        lienzo.create_line(14, 18, 19, 23, 24, 18, **linea)

    return marco


def hacer_clicable(widget, comando):
    # Para que la tarjeta responda al clic aunque hagan clic encima del icono o del texto
    widget.bind("<Button-1>", lambda evento: comando(), add="+")
    for hijo in widget.winfo_children():
        hacer_clicable(hijo, comando)


def mostrar_error_archivo(error):
    # Muestro un mensaje en vez de que el programa se cierre
    if isinstance(error, PermissionError):
        messagebox.showerror(
            "No se pudo guardar",
            "El archivo está abierto en otro programa (por ejemplo Excel) "
            "o no tienes permiso para guardar ahí.\n\n"
            "Ciérralo o elige otro nombre e inténtalo de nuevo.",
        )
    else:
        messagebox.showerror("No se pudo guardar", f"Ocurrió un error al guardar el archivo:\n{error}")


# Gráficos
def dibujar_grafico(canvas, titulo, grupos, vacio, leyenda=None, nota=None):
    # Cada grupo trae su etiqueta y una o más barras (valor, color, texto)
    canvas.delete("all")
    ancho = canvas.winfo_width()
    alto = canvas.winfo_height()
    if ancho < 100:
        ancho = 400
    if alto < 100:
        alto = 240
    centro = ancho / 2

    canvas.create_text(centro, 16, text=titulo, fill=TEXTO, font=("Arial", 11, "bold"))

    # Leyenda de colores (entradas y salidas)
    if leyenda:
        total = sum(30 + 7 * len(nombre) for nombre, color in leyenda)
        x = centro - total / 2
        for nombre, color in leyenda:
            canvas.create_rectangle(x, 28, x + 10, 38, fill=color, outline="")
            canvas.create_text(x + 14, 33, text=nombre, fill=TEXTO, font=("Arial", 9), anchor="w")
            x += 30 + 7 * len(nombre)

    if not grupos:
        canvas.create_text(centro, alto / 2, text=vacio, fill=TEXTO_SUAVE, font=("Arial", 11))
        return

    base = alto - 38
    tope = 46 if leyenda else 36
    alto_max = base - tope - 12
    mayor = max(valor for _, barras in grupos for valor, _, _ in barras) or 1
    espacio = (ancho - 40) / len(grupos)

    # Dibujo las barras de cada grupo con su número y su nombre
    for i, (etiqueta, barras) in enumerate(grupos):
        cantidad = len(barras)
        ancho_barra = max(6, min(50, (espacio - 12) / cantidad))
        ancho_grupo = ancho_barra * cantidad
        x_inicio = 20 + i * espacio + (espacio - ancho_grupo) / 2
        for j, (valor, color, texto) in enumerate(barras):
            x0 = x_inicio + j * ancho_barra
            x1 = x0 + ancho_barra - (1 if cantidad > 1 else 0)
            altura = valor / mayor * alto_max
            canvas.create_rectangle(x0, base - altura, x1, base, fill=color, outline="")
            canvas.create_text((x0 + x1) / 2, base - altura - 8, text=texto, fill=TEXTO, font=("Arial", 8))
        canvas.create_text(x_inicio + ancho_grupo / 2, base + 14, text=str(etiqueta)[:10], fill=TEXTO, font=("Arial", 9))

    if nota:
        canvas.create_text(centro, alto - 9, text=nota, fill=TEXTO_SUAVE, font=("Arial", 9))


def dibujar_grafico_pdf(pdf, grafico):
    # Hago el mismo gráfico dentro del PDF usando rectángulos
    grupos = grafico["grupos"]
    if not grupos:
        return
    if pdf.will_page_break(62):
        pdf.add_page()

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, texto_pdf(grafico["titulo"]), new_x="LMARGIN", new_y="NEXT")

    # Leyenda de colores
    pdf.set_font("Helvetica", "", 8)
    leyenda = grafico.get("leyenda")
    if leyenda:
        x = pdf.l_margin
        y = pdf.get_y()
        for nombre, color in leyenda:
            pdf.set_fill_color(*hex_a_rgb(color))
            pdf.rect(x, y + 1, 3, 3, style="F")
            ancho_nombre = pdf.get_string_width(texto_pdf(nombre)) + 4
            pdf.set_xy(x + 4, y)
            pdf.cell(ancho_nombre, 5, texto_pdf(nombre))
            x += 4 + ancho_nombre + 4
        pdf.set_xy(pdf.l_margin, y + 6)

    ancho_total = pdf.w - pdf.l_margin - pdf.r_margin
    y_base = pdf.get_y() + 38
    alto_max = 32
    mayor = max(valor for _, barras in grupos for valor, _, _ in barras) or 1
    ancho_grupo = ancho_total / len(grupos)

    # Barras con su número y su nombre
    for i, (etiqueta, barras) in enumerate(grupos):
        cantidad = len(barras)
        ancho_barra = min(14, (ancho_grupo - 4) / cantidad)
        x0 = pdf.l_margin + i * ancho_grupo + (ancho_grupo - ancho_barra * cantidad) / 2
        for j, (valor, color, texto) in enumerate(barras):
            altura = valor / mayor * alto_max
            x_barra = x0 + j * ancho_barra
            if altura > 0:
                pdf.set_fill_color(*hex_a_rgb(color))
                pdf.rect(x_barra, y_base - altura, ancho_barra - (0.5 if cantidad > 1 else 0), altura, style="F")
            pdf.set_xy(x_barra - 2, y_base - altura - 4)
            pdf.cell(ancho_barra + 4, 4, texto_pdf(texto), align="C")
        pdf.set_xy(pdf.l_margin + i * ancho_grupo, y_base + 1)
        pdf.cell(ancho_grupo, 4, ajustar_texto(pdf, etiqueta, ancho_grupo), align="C")

    pdf.set_xy(pdf.l_margin, y_base + 8)
    pdf.ln(2)


# Pantalla
class ReportesFrame(ctk.CTkFrame):
    def __init__(self, parent, usuario):
        super().__init__(parent, fg_color=FONDO)
        self.usuario = usuario
        self.datos_stock = []
        self.datos_categoria = []
        self.datos_dias = []
        self.titulo_stock = "Productos con menos stock"
        # Columna por la que se ordena la tabla y si va de mayor a menor
        self.orden_col = None
        self.orden_desc = False
        # Guarda la búsqueda en espera para no redibujar con cada letra
        self.pendiente = None

        vista = ctk.CTkFrame(self, fg_color="transparent")
        vista.pack(fill="both", expand=True, padx=20, pady=20)

        # Encabezado
        encabezado = crear_panel(vista)
        encabezado.pack(fill="x", pady=(0, 16))
        textos = ctk.CTkFrame(encabezado, fg_color="transparent")
        textos.pack(side="left", padx=20, pady=14)
        ctk.CTkLabel(textos, text="Reportes", font=fuente(22, True), text_color=TEXTO).pack(anchor="w")
        ctk.CTkLabel(
            textos, text="Resumen del inventario, reportes de productos y movimientos de stock",
            font=fuente(13), text_color=TEXTO_SUAVE,
        ).pack(anchor="w")
        crear_boton_secundario(encabezado, "Actualizar", self.actualizar).pack(side="right", padx=20)

        # Dos pestañas: Dashboard y Reportes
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

        # Se actualiza solo cada vez que entro a esta pantalla
        self.bind("<Map>", lambda evento: self.actualizar())
        self.actualizar()

    # Dashboard
    def construir_dashboard(self, tab):
        cuerpo = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True)

        # Las 6 tarjetas de arriba
        tarjetas = ctk.CTkFrame(cuerpo, fg_color="transparent")
        tarjetas.pack(fill="x", pady=(0, 12))
        for i in range(3):
            tarjetas.grid_columnconfigure(i, weight=1, uniform="tarjeta")

        self.lbl_total = self.crear_tarjeta(tarjetas, 0, 0, "Total de productos", "caja", ICONO_NORMAL)
        self.lbl_stock = self.crear_tarjeta(tarjetas, 0, 1, "En stock", "check", ICONO_OK)
        self.lbl_bajo = self.crear_tarjeta(
            tarjetas, 0, 2, "Stock bajo (clic para ver)", "bajada", ICONO_BAJO, self.ir_a_reponer
        )
        self.lbl_agotado = self.crear_tarjeta(
            tarjetas, 1, 0, "Agotados (clic para ver)", "x", ICONO_AGOTADO, self.ir_a_reponer
        )
        self.lbl_valor = self.crear_tarjeta(tarjetas, 1, 1, "Valor del inventario", "dinero", ICONO_NORMAL)
        self.lbl_movs = self.crear_tarjeta(tarjetas, 1, 2, "Movimientos registrados", "flechas", ICONO_NORMAL)

        # Los tres gráficos
        graficos = ctk.CTkFrame(cuerpo, fg_color="transparent")
        graficos.pack(fill="x")
        graficos.grid_columnconfigure(0, weight=1, uniform="grafico")
        graficos.grid_columnconfigure(1, weight=1, uniform="grafico")

        self.canvas_stock = tk.Canvas(
            graficos, height=240, bg="white", highlightthickness=1, highlightbackground=BORDE
        )
        self.canvas_stock.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        self.canvas_categoria = tk.Canvas(
            graficos, height=240, bg="white", highlightthickness=1, highlightbackground=BORDE
        )
        self.canvas_categoria.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        self.canvas_dias = tk.Canvas(
            graficos, height=240, bg="white", highlightthickness=1, highlightbackground=BORDE
        )
        self.canvas_dias.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(14, 0))

        # Los redibujo cuando cambia el tamaño de la ventana
        for canvas in (self.canvas_stock, self.canvas_categoria, self.canvas_dias):
            canvas.bind("<Configure>", lambda evento: self.dibujar_graficos())

    def crear_tarjeta(self, parent, fila, columna, titulo, icono, colores, comando=None):
        # Tarjeta con icono, número y título. Si trae comando se puede hacer clic
        tarjeta = ctk.CTkFrame(parent, fg_color=PANEL, border_width=1, border_color=BORDE, corner_radius=14)
        separacion = 0 if columna == 0 else 14
        espacio_abajo = 12 if fila == 0 else 0
        tarjeta.grid(row=fila, column=columna, sticky="ew", padx=(separacion, 0), pady=(0, espacio_abajo))
        crear_icono(tarjeta, icono, colores[0], colores[1]).grid(
            row=0, column=0, rowspan=2, padx=(16, 12), pady=12
        )
        numero = ctk.CTkLabel(tarjeta, text="0", font=fuente(22, True), text_color=TEXTO)
        numero.grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(tarjeta, text=titulo, font=fuente(13), text_color=TEXTO_SUAVE).grid(
            row=1, column=1, sticky="w", pady=(0, 8)
        )
        if comando is not None:
            hacer_clicable(tarjeta, comando)
        return numero

    def actualizar_dashboard(self):
        productos = obtener_productos()
        movimientos = obtener_movimientos()

        # Cuento los productos según su estado y calculo el valor del inventario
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

        # Gráfico 1: los productos con menos stock
        menores = sorted(productos, key=lambda p: p["stock"])[:MAX_BARRAS]
        self.datos_stock = [
            (p["nombre"], [(p["stock"], color_estado(calcular_estado(p["stock"], p["stock_minimo"])), str(p["stock"]))])
            for p in menores
        ]
        if len(productos) > MAX_BARRAS:
            self.titulo_stock = f"Los {MAX_BARRAS} productos con menos stock (de {len(productos)})"
        else:
            self.titulo_stock = "Productos con menos stock"

        # Gráfico 2: valor del inventario por categoría
        categorias = sorted(por_categoria.items(), key=lambda par: par[1], reverse=True)[:MAX_BARRAS]
        self.datos_categoria = [(cat, [(val, LATERAL, f"{val:,.0f}")]) for cat, val in categorias]

        # Gráfico 3: entradas y salidas por día
        self.datos_dias = agrupar_por_dia(movimientos, DIAS_GRAFICO)

        self.dibujar_graficos()

    def dibujar_graficos(self):
        dibujar_grafico(
            self.canvas_stock, self.titulo_stock, self.datos_stock,
            "No hay productos registrados", nota="Naranja = stock bajo, rojo = agotado",
        )
        dibujar_grafico(
            self.canvas_categoria, f"Valor del inventario por categoría ({MONEDA})",
            self.datos_categoria, "No hay productos registrados",
        )
        dibujar_grafico(
            self.canvas_dias, f"Entradas vs salidas por día (últimos {DIAS_GRAFICO} días con movimientos, en unidades)",
            self.datos_dias, "No hay movimientos registrados",
            leyenda=[("Entradas", LATERAL), ("Salidas", COLOR_BAJO)],
        )

    def ir_a_reponer(self):
        # Se llama cuando hacen clic en las tarjetas de stock bajo o agotados
        self.pestanas.set("Reportes")
        self.menu_reporte.set(REP_REPONER)
        self.entrada_buscar.delete(0, "end")
        self.orden_col = None
        self.orden_desc = False
        self.configurar_filtro()
        self.mostrar_reporte()

    # Reportes
    def construir_reportes(self, tab):
        # Barra de arriba: reporte, categoría o tipo, y buscador
        barra = ctk.CTkFrame(tab, fg_color="transparent")
        barra.pack(fill="x", pady=(8, 4))

        self.menu_reporte = crear_menu(barra, REPORTES, self.al_cambiar_reporte, 230)
        self.menu_reporte.pack(side="left")

        self.menu_filtro = crear_menu(barra, [TODAS], lambda valor: self.mostrar_reporte(), 210)
        self.menu_filtro.pack(side="left", padx=12)

        self.entrada_buscar = crear_entrada(barra, "Buscar producto", 220)
        self.entrada_buscar.pack(side="left")
        self.entrada_buscar.bind("<KeyRelease>", self.al_buscar)

        # Fila de fechas, solo aparece en los reportes que la usan
        self.fila_fechas = ctk.CTkFrame(tab, fg_color="transparent")
        ctk.CTkLabel(self.fila_fechas, text="Desde:", font=fuente(13), text_color=TEXTO).pack(
            side="left", padx=(4, 6)
        )
        self.entrada_desde = crear_entrada(self.fila_fechas, "dd/mm/aaaa", 120)
        self.entrada_desde.pack(side="left")
        ctk.CTkLabel(self.fila_fechas, text="Hasta:", font=fuente(13), text_color=TEXTO).pack(
            side="left", padx=(14, 6)
        )
        self.entrada_hasta = crear_entrada(self.fila_fechas, "dd/mm/aaaa", 120)
        self.entrada_hasta.pack(side="left")
        for entrada in (self.entrada_desde, self.entrada_hasta):
            entrada.bind("<Return>", lambda evento: self.mostrar_reporte())
        crear_boton_secundario(self.fila_fechas, "Aplicar", self.mostrar_reporte, 90, 34).pack(
            side="left", padx=(14, 4)
        )
        crear_boton_secundario(self.fila_fechas, "Últimos 7 días", lambda: self.poner_rango(7), 120, 34).pack(
            side="left", padx=4
        )
        crear_boton_secundario(self.fila_fechas, "Últimos 30 días", lambda: self.poner_rango(30), 130, 34).pack(
            side="left", padx=4
        )
        crear_boton_secundario(self.fila_fechas, "Limpiar", self.limpiar_fechas, 90, 34).pack(side="left", padx=4)

        # Descripción, resumen y botones de exportar
        self.fila_info = ctk.CTkFrame(tab, fg_color="transparent")
        self.fila_info.pack(fill="x", pady=(4, 0))

        textos = ctk.CTkFrame(self.fila_info, fg_color="transparent")
        textos.pack(side="left", fill="x", expand=True)
        self.lbl_descripcion = ctk.CTkLabel(
            textos, text="", font=fuente(13), text_color=TEXTO_SUAVE,
            anchor="w", justify="left", wraplength=560,
        )
        self.lbl_descripcion.pack(fill="x", padx=4)
        self.lbl_resumen = ctk.CTkLabel(
            textos, text="", font=fuente(14, True), text_color=TEXTO,
            anchor="w", justify="left", wraplength=560,
        )
        self.lbl_resumen.pack(fill="x", padx=4, pady=(2, 0))

        crear_boton_principal(self.fila_info, "Exportar PDF", self.exportar_pdf, 130, 36).pack(side="right")
        crear_boton_secundario(self.fila_info, "Exportar CSV", self.exportar_csv, 130, 36).pack(
            side="right", padx=8
        )

        # Mensaje en rojo para avisos, por ejemplo una fecha mal escrita
        self.lbl_aviso = ctk.CTkLabel(
            tab, text="", font=fuente(12), text_color="#8C2D15", anchor="w", height=16
        )
        self.lbl_aviso.pack(fill="x", padx=4, pady=(2, 2))

        # Tabla con la vista previa del reporte
        self.tabla = ctk.CTkScrollableFrame(tab, fg_color="white", corner_radius=10)
        self.tabla.pack(fill="both", expand=True)

    def actualizar_controles(self):
        # Muestro la fila de fechas solo si el reporte la necesita
        if self.menu_reporte.get() in REPORTES_CON_FECHAS:
            self.fila_fechas.pack(fill="x", pady=(0, 4), before=self.fila_info)
        else:
            self.fila_fechas.pack_forget()
            self.lbl_aviso.configure(text="")

    def al_cambiar_reporte(self, valor):
        self.orden_col = None
        self.orden_desc = False
        self.configurar_filtro()
        self.mostrar_reporte()

    def al_buscar(self, evento=None):
        # Espero un poquito después de la última letra para que no se ponga lento
        if self.pendiente is not None:
            self.after_cancel(self.pendiente)
        self.pendiente = self.after(300, self.mostrar_reporte)

    def ordenar_por(self, indice):
        # Primer clic ordena, el segundo clic invierte el orden
        if self.orden_col == indice:
            self.orden_desc = not self.orden_desc
        else:
            self.orden_col = indice
            self.orden_desc = False
        self.mostrar_reporte()

    def poner_rango(self, dias):
        # Pongo las fechas de los últimos días (contando hoy)
        hoy = datetime.now().date()
        desde = hoy - timedelta(days=dias - 1)
        self.entrada_desde.delete(0, "end")
        self.entrada_desde.insert(0, desde.strftime("%d/%m/%Y"))
        self.entrada_hasta.delete(0, "end")
        self.entrada_hasta.insert(0, hoy.strftime("%d/%m/%Y"))
        self.mostrar_reporte()

    def limpiar_fechas(self):
        self.entrada_desde.delete(0, "end")
        self.entrada_hasta.delete(0, "end")
        self.mostrar_reporte()

    def obtener_rango(self):
        # Leo las fechas escritas y si hay un error aviso y no filtro
        desde, desde_valida = leer_fecha(self.entrada_desde.get())
        hasta, hasta_valida = leer_fecha(self.entrada_hasta.get())
        if not desde_valida or not hasta_valida:
            self.lbl_aviso.configure(text="Fecha no válida. Usa el formato dd/mm/aaaa, por ejemplo 25/12/2026.")
            return None, None
        if desde and hasta and desde > hasta:
            self.lbl_aviso.configure(text="La fecha Desde no puede ser mayor que la fecha Hasta.")
            return None, None
        self.lbl_aviso.configure(text="")
        return desde, hasta

    def configurar_filtro(self):
        # El segundo menú cambia: tipo en movimientos y categoría en los demás
        if self.menu_reporte.get() == REP_MOVIMIENTOS:
            valores = [TODOS_TIPOS, "entrada", "salida"]
        else:
            categorias = sorted({p["categoria"] for p in obtener_productos()})
            valores = [TODAS] + categorias
        actual = self.menu_filtro.get()
        self.menu_filtro.configure(values=valores)
        if actual not in valores:
            self.menu_filtro.set(valores[0])

    def construir_reporte(self):
        # Aquí armo el reporte que eligió el usuario y lo usan la tabla, el CSV y el PDF
        # Cada columna es (nombre, tipo, ancho en el PDF)
        nombre = self.menu_reporte.get()
        filtro = self.menu_filtro.get()
        texto = self.entrada_buscar.get().strip().lower()

        desde = None
        hasta = None
        periodo = ""
        if nombre in REPORTES_CON_FECHAS:
            desde, hasta = self.obtener_rango()
            periodo = texto_periodo(desde, hasta)

        if nombre == REP_MOVIMIENTOS:
            # Historial de entradas y salidas
            tipo = None if filtro == TODOS_TIPOS else filtro
            movimientos = filtrar_movimientos(obtener_movimientos(tipo), desde, hasta, texto)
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
                f"Período: {periodo}",
            ]
            titulo = "Reporte de movimientos de stock"
            archivo = "reporte_movimientos"
            grafico = {
                "titulo": "Entradas y salidas por día (unidades)",
                "leyenda": [("Entradas", LATERAL), ("Salidas", COLOR_BAJO)],
                "grupos": agrupar_por_dia(movimientos, DIAS_GRAFICO),
            }

        elif nombre == REP_TOP:
            # Ranking de los productos que más salieron
            en_periodo = filtrar_movimientos(obtener_movimientos(), desde, hasta)
            totales = {}
            for m in en_periodo:
                # Guardo [unidades que salieron, unidades que entraron, cantidad de movimientos]
                total = totales.setdefault(m["producto_id"], [0, 0, 0])
                total[2] += 1
                if m["tipo"] == "salida":
                    total[0] += m["cantidad"]
                else:
                    total[1] += m["cantidad"]
            por_id = {p["id"]: p for p in obtener_productos()}
            filas = []
            for producto_id, (salidas, entradas, cantidad_movs) in totales.items():
                p = por_id.get(producto_id)
                if p is None:
                    continue
                if filtro != TODAS and p["categoria"] != filtro:
                    continue
                if texto not in p["nombre"].lower():
                    continue
                filas.append([p["nombre"], p["categoria"], salidas, entradas, cantidad_movs, p["stock"]])
            filas.sort(key=lambda fila: (fila[2], fila[4]), reverse=True)
            columnas = [
                ("Producto", "t", 50), ("Categoría", "t", 32), ("Salidas", "t", 25),
                ("Entradas", "t", 25), ("Movimientos", "t", 28), ("Stock actual", "t", 30),
            ]
            resumen = [
                f"Productos con movimiento: {len(filas)}",
                f"Unidades que salieron: {sum(fila[2] for fila in filas)}",
                f"Período: {periodo}",
            ]
            titulo = "Reporte de productos más movidos"
            archivo = "reporte_mas_movidos"
            grafico = {
                "titulo": "Unidades que más salieron",
                "leyenda": None,
                "grupos": [(fila[0], [(fila[2], LATERAL, str(fila[2]))]) for fila in filas[:MAX_BARRAS]],
            }

        elif nombre == REP_SIN_MOV:
            # Productos que no tuvieron movimientos en el período
            todos = obtener_movimientos()
            ultimo = {}
            for m in todos:
                # La lista viene del más nuevo al más viejo, así que el primero que veo es el último
                ultimo.setdefault(m["producto_id"], m["fecha"])
            con_movimiento = {m["producto_id"] for m in filtrar_movimientos(todos, desde, hasta)}
            productos = [
                p for p in obtener_productos()
                if (filtro == TODAS or p["categoria"] == filtro)
                and texto in p["nombre"].lower()
                and p["id"] not in con_movimiento
            ]
            productos.sort(key=lambda p: p["precio"] * p["stock"], reverse=True)
            columnas = [
                ("Producto", "t", 55), ("Categoría", "t", 35), ("Stock", "t", 20),
                ("Valor detenido", "m", 35), ("Último movimiento", "t", 45),
            ]
            filas = [
                [p["nombre"], p["categoria"], p["stock"], p["precio"] * p["stock"],
                ultimo[p["id"]][:16] if p["id"] in ultimo else "Nunca"]
                for p in productos
            ]
            valor = sum(fila[3] for fila in filas)
            resumen = [
                f"Productos sin movimiento: {len(filas)}",
                f"Valor detenido: {MONEDA}{valor:,.2f}",
                f"Período: {periodo}",
            ]
            titulo = "Reporte de productos sin movimiento"
            archivo = "reporte_sin_movimiento"
            grafico = {
                "titulo": f"Valor detenido por producto ({MONEDA})",
                "leyenda": None,
                "grupos": [(fila[0], [(fila[3], COLOR_BAJO, f"{fila[3]:,.0f}")]) for fila in filas[:MAX_BARRAS]],
            }

        else:
            # Reportes de productos: inventario general y por reponer
            productos = [
                p for p in obtener_productos()
                if (filtro == TODAS or p["categoria"] == filtro) and texto in p["nombre"].lower()
            ]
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
                mayores = sorted(filas, key=lambda fila: fila[4], reverse=True)[:MAX_BARRAS]
                grafico = {
                    "titulo": "Unidades que faltan para llegar al mínimo",
                    "leyenda": None,
                    "grupos": [(fila[0], [(fila[4], COLOR_BAJO, str(fila[4]))]) for fila in mayores],
                }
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
                menores = sorted(productos, key=lambda p: p["stock"])[:MAX_BARRAS]
                grafico = {
                    "titulo": "Productos con menos stock",
                    "leyenda": None,
                    "grupos": [
                        (p["nombre"], [(p["stock"], color_estado(calcular_estado(p["stock"], p["stock_minimo"])),
                                        str(p["stock"]))])
                        for p in menores
                    ],
                }

        # Si hicieron clic en un título de columna, ordeno por esa columna
        if self.orden_col is not None and self.orden_col < len(columnas):
            filas.sort(key=lambda fila: clave_orden(fila[self.orden_col]), reverse=self.orden_desc)

        return {
            "nombre": nombre,
            "filtro": filtro,
            "busqueda": texto,
            "titulo": titulo,
            "archivo": archivo,
            "descripcion": DESCRIPCIONES[nombre],
            "columnas": columnas,
            "filas": filas,
            "resumen": resumen,
            "grafico": grafico,
        }

    def mostrar_reporte(self):
        # Dibujo la tabla con el reporte elegido
        self.pendiente = None
        self.actualizar_controles()
        reporte = self.construir_reporte()
        columnas = reporte["columnas"]
        filas = reporte["filas"]

        self.lbl_descripcion.configure(
            text=reporte["descripcion"] + " Haz clic en el título de una columna para ordenar."
        )
        self.lbl_resumen.configure(text="   |   ".join(reporte["resumen"]))

        # Borro la tabla anterior
        for widget in self.tabla.winfo_children():
            widget.destroy()
        for i in range(10):
            self.tabla.grid_columnconfigure(i, weight=0)

        # Títulos de las columnas, con una flecha en la que está ordenada
        for i, (nombre, tipo, ancho) in enumerate(columnas):
            flecha = ""
            if self.orden_col == i:
                flecha = " ▼" if self.orden_desc else " ▲"
            etiqueta = ctk.CTkLabel(
                self.tabla, text=nombre + flecha, font=fuente(13, True),
                text_color=TEXTO_SUAVE, anchor="w",
            )
            etiqueta.grid(row=0, column=i, sticky="ew", padx=10, pady=(4, 6))
            etiqueta.bind("<Button-1>", lambda evento, indice=i: self.ordenar_por(indice))
            self.tabla.grid_columnconfigure(i, weight=1)

        if not filas:
            ctk.CTkLabel(
                self.tabla, text="No hay datos para este reporte y filtro",
                font=fuente(14), text_color=TEXTO_SUAVE,
            ).grid(row=1, column=0, columnspan=len(columnas), pady=30)
            return

        # Solo muestro las primeras filas para que no se ponga lento
        for numero, fila in enumerate(filas[:MAX_FILAS_VISTA], start=1):
            for i, valor in enumerate(fila):
                ctk.CTkLabel(
                    self.tabla, text=formatear(valor, columnas[i][1]),
                    font=fuente(13), text_color=TEXTO, anchor="w",
                ).grid(row=numero, column=i, sticky="ew", padx=10, pady=2)

        if len(filas) > MAX_FILAS_VISTA:
            ctk.CTkLabel(
                self.tabla,
                text=f"Mostrando {MAX_FILAS_VISTA} de {len(filas)}. Los archivos exportados traen todos.",
                font=fuente(12), text_color=TEXTO_SUAVE,
            ).grid(row=MAX_FILAS_VISTA + 1, column=0, columnspan=len(columnas), pady=10)

    def actualizar(self):
        # Vuelvo a leer la base de datos
        self.configurar_filtro()
        self.actualizar_dashboard()
        self.mostrar_reporte()

    # Exportar
    def preparar_exportacion(self, extension, tipos):
        # Armo el reporte y pregunto dónde guardarlo. Si no hay datos no exporto
        reporte = self.construir_reporte()
        if not reporte["filas"]:
            messagebox.showwarning("Sin datos", "No hay datos para exportar con este reporte y filtro.")
            return None, None
        ruta = filedialog.asksaveasfilename(
            defaultextension=extension,
            filetypes=tipos,
            initialfile=f"{reporte['archivo']}{extension}",
        )
        if not ruta:
            return None, None
        return reporte, ruta

    def terminar_exportacion(self, ruta):
        # Abro el archivo y aviso dónde se guardó
        abrir_archivo(ruta)
        messagebox.showinfo("Listo", f"Reporte guardado en:\n{ruta}")

    def exportar_csv(self):
        reporte, ruta = self.preparar_exportacion(".csv", [("Archivo CSV", "*.csv")])
        if reporte is None:
            return

        columnas = reporte["columnas"]
        try:
            # Uso punto y coma para que Excel en español separe bien las columnas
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

        self.terminar_exportacion(ruta)

    def exportar_pdf(self):
        if FPDF is None:
            messagebox.showerror("Falta instalar", "Instala la librería con: pip install fpdf2")
            return
        reporte, ruta = self.preparar_exportacion(".pdf", [("Archivo PDF", "*.pdf")])
        if reporte is None:
            return

        columnas = reporte["columnas"]
        fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
        nombre_usuario = self.usuario.get("nombre", "")

        pdf = FPDF()
        pdf.add_page()

        # Título y quién lo generó
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, texto_pdf(reporte["titulo"]), new_x="LMARGIN", new_y="NEXT", align="C")

        pdf.set_font("Helvetica", "I", 9)
        pdf.cell(
            0, 6, texto_pdf(f"Generado el {fecha} por {nombre_usuario}"),
            new_x="LMARGIN", new_y="NEXT", align="C",
        )
        pdf.ln(3)

        # Filtros que se usaron y resumen
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 8, texto_pdf(f"Filtro: {reporte['filtro']}"), new_x="LMARGIN", new_y="NEXT")
        if reporte["busqueda"]:
            pdf.cell(0, 8, texto_pdf(f"Búsqueda: {reporte['busqueda']}"), new_x="LMARGIN", new_y="NEXT")
        for linea in reporte["resumen"]:
            pdf.cell(0, 8, texto_pdf(linea), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

        # Gráfico del reporte
        if reporte["grafico"]:
            dibujar_grafico_pdf(pdf, reporte["grafico"])

        def dibujar_encabezados():
            pdf.set_font("Helvetica", "B", 9)
            for nombre, tipo, ancho in columnas:
                pdf.cell(ancho, 8, ajustar_texto(pdf, nombre, ancho), border=1, align="C")
            pdf.ln()
            pdf.set_font("Helvetica", "", 9)

        # Tabla y en cada página nueva repito los encabezados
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

        self.terminar_exportacion(ruta)



if __name__ == "__main__":
    preparar_datos_prueba()
    ventana = ctk.CTk()
    ventana.title("Prueba de reportes")
    ventana.geometry("1200x760")
    ReportesFrame(ventana, {"id": 0, "nombre": "Demo", "rol": "admin"}).pack(fill="both", expand=True)
    ventana.mainloop()