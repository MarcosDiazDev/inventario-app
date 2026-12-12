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

# Los reportes que usan el rango de fechas
REPORTES_CON_FECHAS = (REP_MOVIMIENTOS, REP_VENTAS)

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


def filtrar_por_fecha(registros, desde, hasta):
    # Dejo solo los registros que están dentro del rango de fechas
    resultado = []
    for r in registros:
        dia = str(r["fecha"])[:10]
        if desde and dia < desde.isoformat():
            continue
        if hasta and dia > hasta.isoformat():
            continue
        resultado.append(r)
    return resultado


def coincide_busqueda(texto, *campos):
    # Reviso si lo que escribieron aparece en alguno de los campos
    if not texto:
        return True
    return any(texto in str(campo).lower() for campo in campos)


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
def leer_fecha(texto):
    # Si el campo está vacío no hay límite, y si está mal escrito digo que no es válida
    texto = texto.strip()
    if not texto:
        return None, True
    try:
        return datetime.strptime(texto, "%d/%m/%Y").date(), True
    except ValueError:
        return None, False


def texto_periodo(desde, hasta):
    # Texto del período que sale en el resumen y en el PDF
    if desde and hasta:
        return f"{desde:%d/%m/%Y} al {hasta:%d/%m/%Y}"
    if desde:
        return f"desde {desde:%d/%m/%Y}"
    if hasta:
        return f"hasta {hasta:%d/%m/%Y}"
    return "todo el historial"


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


def crear_entrada(parent, ayuda, ancho, alto=40):
    # Caja de texto con el mismo estilo que el desplegable
    return ctk.CTkEntry(
        parent, placeholder_text=ayuda, width=ancho, height=alto, corner_radius=20,
        border_width=1, border_color=BORDE, fg_color="white", text_color=TEXTO,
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


# ---------------------------------------------------------------- pantalla
class ReportesFrame(ctk.CTkFrame):
    def __init__(self, parent, usuario):
        super().__init__(parent, fg_color=FONDO)
        self.usuario = usuario
        self.datos_stock = []
        self.datos_categoria = []
        self.titulo_stock = "Productos con menos stock"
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

        self.construir_reportes(vista)

        # Se refresca solo cada vez que la pantalla se muestra.
        self.bind("<Map>", lambda evento: self.actualizar())
        self.actualizar()

    def construir_reportes(self, tab):
        barra = ctk.CTkFrame(tab, fg_color="transparent")
        barra.pack(fill="x", pady=(8, 4))

        self.menu_reporte = crear_menu(
            barra, [REP_GENERAL, REP_REPONER, REP_MOVIMIENTOS, REP_VENTAS], self.al_cambiar_reporte, 230  # Modificado por marcos (se agregó REP_VENTAS)
        )
        self.menu_reporte.pack(side="left")

        self.menu_filtro = crear_menu(barra, [TODAS], lambda valor: self.mostrar_reporte(), 210)
        self.menu_filtro.pack(side="left", padx=12)

        # Buscador: filtra por producto, y en ventas por usuario o número
        self.entrada_buscar = crear_entrada(barra, "Buscar producto o usuario", 220)
        self.entrada_buscar.pack(side="left")
        self.entrada_buscar.bind("<KeyRelease>", self.al_buscar)

        crear_boton_principal(barra, "Exportar a PDF", self.exportar_pdf).pack(side="right")
        crear_boton_secundario(barra, "Exportar a CSV", self.exportar_csv).pack(side="right", padx=8)

        # Fila de fechas, solo aparece en los reportes que la usan
        self.fila_fechas = ctk.CTkFrame(tab, fg_color="transparent")
        ctk.CTkLabel(self.fila_fechas, text="Desde:", font=fuente(13), text_color=TEXTO).pack(
            side="left", padx=(4, 6)
        )
        self.entrada_desde = crear_entrada(self.fila_fechas, "dd/mm/aaaa", 120, 36)
        self.entrada_desde.pack(side="left")
        ctk.CTkLabel(self.fila_fechas, text="Hasta:", font=fuente(13), text_color=TEXTO).pack(
            side="left", padx=(14, 6)
        )
        self.entrada_hasta = crear_entrada(self.fila_fechas, "dd/mm/aaaa", 120, 36)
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

        self.lbl_descripcion = ctk.CTkLabel(
            tab, text="", font=fuente(13), text_color=TEXTO_SUAVE, anchor="w", justify="left"
        )
        self.lbl_descripcion.pack(fill="x", padx=4, pady=(4, 0))

        self.lbl_resumen = ctk.CTkLabel(tab, text="", font=fuente(14, True), text_color=TEXTO, anchor="w")
        self.lbl_resumen.pack(fill="x", padx=4, pady=(2, 0))

        # Mensaje en rojo para avisos, por ejemplo una fecha mal escrita
        self.lbl_aviso = ctk.CTkLabel(
            tab, text="", font=fuente(12), text_color="#8C2D15", anchor="w", height=16
        )
        self.lbl_aviso.pack(fill="x", padx=4, pady=(2, 6))

        self.tabla = ctk.CTkScrollableFrame(tab, fg_color="white", corner_radius=10)
        self.tabla.pack(fill="both", expand=True)

    def actualizar_controles(self):
        # Muestro la fila de fechas solo si el reporte la necesita
        if self.menu_reporte.get() in REPORTES_CON_FECHAS:
            self.fila_fechas.pack(fill="x", pady=(0, 4), before=self.lbl_descripcion)
        else:
            self.fila_fechas.pack_forget()
            self.lbl_aviso.configure(text="")

    def al_cambiar_reporte(self, valor):
        self.configurar_filtro()
        self.mostrar_reporte()

    def al_buscar(self, evento=None):
        # Espero un poquito después de la última letra para que no se ponga lento
        if self.pendiente is not None:
            self.after_cancel(self.pendiente)
        self.pendiente = self.after(300, self.mostrar_reporte)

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
        texto = self.entrada_buscar.get().strip().lower()

        # Los reportes con fechas leen el rango que escribieron
        desde = None
        hasta = None
        periodo = ""
        if nombre in REPORTES_CON_FECHAS:
            desde, hasta = self.obtener_rango()
            periodo = texto_periodo(desde, hasta)

        if nombre == REP_MOVIMIENTOS:
            tipo = None if filtro == TODOS_TIPOS else filtro
            movimientos = filtrar_por_fecha(obtener_movimientos(tipo), desde, hasta)
            movimientos = [m for m in movimientos if coincide_busqueda(texto, m["producto"], m["usuario"])]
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
        # Agregado por marcos: reporte de ventas
        elif nombre == REP_VENTAS:
            ventas = filtrar_por_fecha(obtener_ventas(), desde, hasta)
            if filtro != TODOS_USUARIOS:
                ventas = [v for v in ventas if v["usuario"] == filtro]
            ventas = [v for v in ventas if coincide_busqueda(texto, v["usuario"], v["id"], f"#{v['id']}")]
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
                f"Período: {periodo}",
            ]
            titulo = "Reporte de ventas"
            archivo = "reporte_ventas"
        else:
            productos = [
                p for p in obtener_productos()
                if (filtro == TODAS or p["categoria"] == filtro) and coincide_busqueda(texto, p["nombre"])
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
            "busqueda": texto,
            "titulo": titulo,
            "archivo": archivo,
            "descripcion": DESCRIPCIONES[nombre],
            "columnas": columnas,
            "filas": filas,
            "resumen": resumen,
        }

    def mostrar_reporte(self):
        self.pendiente = None
        self.actualizar_controles()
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
        self.mostrar_reporte()

    # ------------------------------------------------------------ exportar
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
        # Abro el archivo que acabo de guardar y aviso dónde quedó
        abrir_archivo(ruta)
        messagebox.showinfo("Listo", f"Reporte guardado en:\n{ruta}")

    def exportar_csv(self):
        reporte, ruta = self.preparar_exportacion(".csv", [("Archivo CSV", "*.csv")])
        if reporte is None:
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
        if reporte["busqueda"]:
            pdf.cell(0, 8, texto_pdf(f"Búsqueda: {reporte['busqueda']}"), new_x="LMARGIN", new_y="NEXT")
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

        self.terminar_exportacion(ruta)


if __name__ == "__main__":
    preparar_datos_prueba()
    ventana = ctk.CTk()
    ventana.title("Prueba de reportes")
    ventana.geometry("1100x720")
    ReportesFrame(ventana, {"id": 0, "nombre": "Demo", "rol": "admin"}).pack(fill="both", expand=True)
    ventana.mainloop()