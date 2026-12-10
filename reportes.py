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

# Colores (los mismos de productos.py)
FONDO = "#CFE3EC"
LATERAL = "#24566B"
PANEL = "#F4F9FC"
TEXTO = "#1F4254"
TEXTO_SUAVE = "#3D6173"
BORDE = "#A9CBD8"
COLOR_BAJO = "#E08A3C"

# Si el grupo prefiere RD$, solo cambia esta línea.
MONEDA = "$"
TODAS = "Todas las categorías"

# Cantidad máxima de barras en el gráfico (se muestran las de menor stock).
MAX_BARRAS = 8


def obtener_productos():
    if database is not None:
        database.crear_tablas()
        return database.listar_productos()
    return [
        {"nombre": "Arroz", "categoria": "Comida", "precio": 50, "stock": 20, "stock_minimo": 5},
        {"nombre": "Aceite", "categoria": "Comida", "precio": 120, "stock": 3, "stock_minimo": 5},
    ]


def texto_pdf(valor):
    # El PDF básico solo acepta ciertos caracteres; esto evita errores con símbolos raros.
    return str(valor).encode("latin-1", "replace").decode("latin-1")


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


class ReportesFrame(ctk.CTkFrame):
    def __init__(self, parent, usuario):
        super().__init__(parent, fg_color=FONDO)
        self.usuario = usuario
        self.productos_grafico = []

        vista = ctk.CTkFrame(self, fg_color="transparent")
        vista.pack(fill="both", expand=True, padx=20, pady=20)

        # Encabezado
        encabezado = crear_panel(vista)
        encabezado.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(encabezado, text="Reportes", font=fuente(22, True), text_color=TEXTO).pack(
            side="left", padx=20, pady=16
        )

        # Tarjetas de resumen
        fila_tarjetas = ctk.CTkFrame(vista, fg_color="transparent")
        fila_tarjetas.pack(fill="x", pady=(0, 16))
        for i in range(3):
            fila_tarjetas.grid_columnconfigure(i, weight=1, uniform="tarjeta")
        self.lbl_total = self.crear_tarjeta(fila_tarjetas, 0, "Total de productos", "#DFF1EA")
        self.lbl_bajo = self.crear_tarjeta(fila_tarjetas, 1, "Stock bajo", "#FDECD8")
        self.lbl_valor = self.crear_tarjeta(fila_tarjetas, 2, "Valor del inventario", "#E3EEF3")

        # Panel con filtros, botones y gráfico
        panel = crear_panel(vista)
        panel.pack(fill="both", expand=True)

        barra = ctk.CTkFrame(panel, fg_color="transparent")
        barra.pack(fill="x", padx=20, pady=(16, 8))

        categorias = [TODAS] + self.listar_categorias()
        self.filtro_categoria = crear_menu(barra, categorias, lambda valor: self.actualizar_dashboard(), 220)
        self.filtro_categoria.pack(side="left")

        self.filtro_bajo = ctk.CTkSwitch(
            barra, text="Solo stock bajo", command=self.actualizar_dashboard,
            text_color=TEXTO, progress_color=LATERAL,
        )
        self.filtro_bajo.pack(side="left", padx=16)

        crear_boton_principal(barra, "Exportar a PDF", self.exportar_pdf).pack(side="right")
        crear_boton_secundario(barra, "Exportar a CSV", self.exportar_csv).pack(side="right", padx=8)
        crear_boton_secundario(barra, "Actualizar", self.actualizar).pack(side="right")

        self.canvas = tk.Canvas(panel, height=260, bg=PANEL, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=20, pady=(8, 16))
        self.canvas.bind("<Configure>", lambda evento: self.dibujar_grafico())

        self.actualizar_dashboard()

    def crear_tarjeta(self, parent, columna, titulo, color_icono):
        tarjeta = ctk.CTkFrame(parent, fg_color=PANEL, border_width=1, border_color=BORDE, corner_radius=14)
        separacion = 0 if columna == 0 else 14
        tarjeta.grid(row=0, column=columna, sticky="ew", padx=(separacion, 0))
        icono = ctk.CTkFrame(tarjeta, width=40, height=40, fg_color=color_icono, corner_radius=10)
        icono.grid(row=0, column=0, rowspan=2, padx=(16, 12), pady=14)
        numero = ctk.CTkLabel(tarjeta, text="0", font=fuente(22, True), text_color=TEXTO)
        numero.grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(tarjeta, text=titulo, font=fuente(13), text_color=TEXTO_SUAVE).grid(
            row=1, column=1, sticky="w", pady=(0, 8)
        )
        return numero

    def listar_categorias(self):
        return sorted({p["categoria"] for p in obtener_productos()})

    def actualizar(self):
        # Vuelve a leer la base de datos (por si cambiaron productos en otra pantalla).
        categorias = [TODAS] + self.listar_categorias()
        actual = self.filtro_categoria.get()
        self.filtro_categoria.configure(values=categorias)
        if actual not in categorias:
            self.filtro_categoria.set(TODAS)
        self.actualizar_dashboard()

    def obtener_filtrados(self):
        productos = obtener_productos()

        categoria = self.filtro_categoria.get()
        if categoria != TODAS:
            productos = [p for p in productos if p["categoria"] == categoria]

        if self.filtro_bajo.get() == 1:
            productos = [p for p in productos if p["stock"] <= p["stock_minimo"]]

        return productos

    def calcular_resumen(self, productos):
        total = len(productos)
        stock_bajo = 0
        valor = 0
        for p in productos:
            if p["stock"] <= p["stock_minimo"]:
                stock_bajo += 1
            valor += p["precio"] * p["stock"]
        return total, stock_bajo, valor

    def actualizar_dashboard(self):
        productos = self.obtener_filtrados()
        total, stock_bajo, valor = self.calcular_resumen(productos)

        self.lbl_total.configure(text=str(total))
        self.lbl_bajo.configure(text=str(stock_bajo))
        self.lbl_valor.configure(text=f"{MONEDA}{valor:,.2f}")

        self.productos_grafico = productos
        self.dibujar_grafico()

    def dibujar_grafico(self):
        c = self.canvas
        c.delete("all")
        ancho = c.winfo_width()
        if ancho < 100:
            ancho = 600
        centro = ancho / 2

        # Solo se dibujan los productos con menos stock.
        todos = self.productos_grafico
        productos = sorted(todos, key=lambda p: p["stock"])[:MAX_BARRAS]

        if len(todos) > MAX_BARRAS:
            titulo = f"Los {MAX_BARRAS} productos con menos stock (de {len(todos)})"
        else:
            titulo = "Stock por producto"
        c.create_text(centro, 14, text=titulo, fill=TEXTO, font=("Arial", 12, "bold"))

        if not productos:
            c.create_text(centro, 120, text="Sin datos para mostrar", fill=TEXTO_SUAVE, font=("Arial", 11))
            return

        base = 205
        alto_max = 150
        mayor = max(p["stock"] for p in productos) or 1
        espacio = (ancho - 60) / len(productos)
        ancho_barra = max(10, min(70, espacio - 20))

        for i, p in enumerate(productos):
            x0 = 30 + i * espacio + (espacio - ancho_barra) / 2
            x1 = x0 + ancho_barra
            altura = p["stock"] / mayor * alto_max
            color = COLOR_BAJO if p["stock"] <= p["stock_minimo"] else LATERAL

            c.create_rectangle(x0, base - altura, x1, base, fill=color, outline="")
            c.create_text((x0 + x1) / 2, base - altura - 10, text=str(p["stock"]), fill=TEXTO, font=("Arial", 9))
            c.create_text((x0 + x1) / 2, base + 16, text=p["nombre"][:12], fill=TEXTO, font=("Arial", 9))

        c.create_text(centro, 245, text="Naranja = stock bajo", fill=COLOR_BAJO, font=("Arial", 9))

    def exportar_csv(self):
        productos = self.obtener_filtrados()
        ruta = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Archivo CSV", "*.csv")],
            initialfile="reporte_inventario.csv",
        )
        if not ruta:
            return

        try:
            with open(ruta, "w", newline="", encoding="utf-8-sig") as archivo:
                escritor = csv.writer(archivo, delimiter=";")
                escritor.writerow(["Nombre", "Categoría", "Precio", "Stock", "Stock mínimo"])
                for p in productos:
                    escritor.writerow([p["nombre"], p["categoria"], p["precio"], p["stock"], p["stock_minimo"]])
        except OSError as error:
            mostrar_error_archivo(error)
            return

        messagebox.showinfo("Listo", "Reporte exportado correctamente.")

    def exportar_pdf(self):
        if FPDF is None:
            messagebox.showerror("Falta instalar", "Instala la librería con: pip install fpdf2")
            return

        productos = self.obtener_filtrados()
        total, stock_bajo, valor = self.calcular_resumen(productos)

        ruta = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("Archivo PDF", "*.pdf")],
            initialfile="reporte_inventario.pdf",
        )
        if not ruta:
            return

        fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
        nombre_usuario = self.usuario.get("nombre", "")

        pdf = FPDF()
        pdf.add_page()

        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, "Reporte de inventario", new_x="LMARGIN", new_y="NEXT", align="C")

        pdf.set_font("Helvetica", "I", 9)
        pdf.cell(
            0, 6, texto_pdf(f"Generado el {fecha} por {nombre_usuario}"),
            new_x="LMARGIN", new_y="NEXT", align="C",
        )
        pdf.ln(3)

        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 8, texto_pdf(f"Categoria: {self.filtro_categoria.get()}"), new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 8, f"Total de productos: {total}", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 8, f"Productos con stock bajo: {stock_bajo}", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 8, f"Valor del inventario: {MONEDA}{valor:,.2f}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)

        # Encabezados de la tabla
        anchos = [60, 35, 30, 25, 35]
        encabezados = ["Nombre", "Categoria", "Precio", "Stock", "Stock minimo"]
        pdf.set_font("Helvetica", "B", 10)
        for ancho, texto in zip(anchos, encabezados):
            pdf.cell(ancho, 8, texto, border=1, align="C")
        pdf.ln()

        # Filas
        pdf.set_font("Helvetica", "", 10)
        for p in productos:
            fila = [p["nombre"], p["categoria"], f"{p['precio']:,.2f}", p["stock"], p["stock_minimo"]]
            for ancho, valor_celda in zip(anchos, fila):
                pdf.cell(ancho, 8, texto_pdf(valor_celda), border=1)
            pdf.ln()

        try:
            pdf.output(ruta)
        except OSError as error:
            mostrar_error_archivo(error)
            return

        messagebox.showinfo("Listo", "PDF exportado correctamente.")


if __name__ == "__main__":
    ventana = ctk.CTk()
    ventana.geometry("1100x650")
    ReportesFrame(ventana, {"id": 1, "nombre": "Prueba", "rol": "admin"}).pack(fill="both", expand=True)
    ventana.mainloop()