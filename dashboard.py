"""Dashboard: pantalla con indicadores y gráficos del inventario y las ventas.

Solo lee datos de database.py; no cambia nada en la base de datos.
Los gráficos se dibujan con Canvas y se vuelven a dibujar al cambiar el tamaño
de la ventana, así nada se queda cortado ni flotando.
"""
import math
from datetime import date, datetime, timedelta

import customtkinter as ctk
import tkinter as tk

import database as db

# Colores (mismos del resto de la app)
FONDO = "#CFE3EC"
LATERAL = "#24566B"
PANEL = "#F4F9FC"
TEXTO = "#1F4254"
TEXTO_SUAVE = "#3D6173"
BORDE = "#A9CBD8"
VERDE = "#1B6149"
COLOR_OK = "#4FA58A"
COLOR_BAJO = "#E08A3C"
COLOR_AGOTADO = "#C8553D"

COLORES_ESTADO = {
    "En stock": ("#DFF1EA", "#1B6149"),
    "Stock bajo": ("#FDECD8", "#80440C"),
    "Agotado": ("#F9DCD3", "#8C2D15"),
}

MONEDA = "$"
DIAS_TENDENCIA = 14
MAX_TOP = 6
MAX_CATEGORIAS = 8
FUENTE_CHICA = ("Arial", 9)

# ---------------------------------------------------------------- datos


def dinero(valor):
    return f"{MONEDA}{valor:,.2f}"


def dinero_corto(valor):
    return f"{MONEDA}{valor:,.0f}"


def fecha_de(texto):
    # Las fechas vienen como "AAAA-MM-DD HH:MM:SS"
    try:
        return datetime.strptime(str(texto)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def calcular_estado(stock, minimo):
    if stock == 0:
        return "Agotado"
    if stock <= minimo:
        return "Stock bajo"
    return "En stock"


def cargar_datos():
    db.crear_tablas()
    productos = db.listar_productos()
    ventas = db.listar_ventas()
    movimientos = db.listar_movimientos()

    hoy = date.today()
    inicio = hoy - timedelta(days=DIAS_TENDENCIA - 1)

    # Ingresos de cada uno de los últimos 14 días (incluye los días sin ventas)
    ingresos_por_dia = {inicio + timedelta(days=i): 0.0 for i in range(DIAS_TENDENCIA)}
    ingresos = 0.0
    ingresos_hoy = 0.0
    ventas_hoy = 0
    for venta in ventas:
        ingresos += venta["total"]
        dia = fecha_de(venta["fecha"])
        if dia == hoy:
            ingresos_hoy += venta["total"]
            ventas_hoy += 1
        if dia in ingresos_por_dia:
            ingresos_por_dia[dia] += venta["total"]

    tendencia = [(dia.strftime("%d/%m"), total) for dia, total in sorted(ingresos_por_dia.items())]

    # Estado del inventario y valor por categoría
    conteo_estado = {"En stock": 0, "Stock bajo": 0, "Agotado": 0}
    valor_por_categoria = {}
    alertas = []
    valor_inventario = 0.0
    for p in productos:
        estado = calcular_estado(p["stock"], p["stock_minimo"])
        conteo_estado[estado] += 1
        valor = p["precio"] * p["stock"]
        valor_inventario += valor
        valor_por_categoria[p["categoria"]] = valor_por_categoria.get(p["categoria"], 0) + valor
        if estado != "En stock":
            alertas.append((p, estado))

    # Más vendidos: unidades de las salidas que nacieron de una venta
    unidades = {}
    for m in movimientos:
        if m["tipo"] == "salida" and str(m["nota"]).startswith("Venta #"):
            unidades[m["producto"]] = unidades.get(m["producto"], 0) + m["cantidad"]
    top = sorted(unidades.items(), key=lambda par: par[1], reverse=True)[:MAX_TOP]

    # Alertas: primero los agotados, luego los de menor stock
    alertas.sort(key=lambda par: (par[1] != "Agotado", par[0]["stock"]))

    categorias = sorted(valor_por_categoria.items(), key=lambda par: par[1], reverse=True)
    categorias = categorias[:MAX_CATEGORIAS]

    movimientos_hoy = sum(1 for m in movimientos if fecha_de(m["fecha"]) == hoy)

    return {
        "total_productos": len(productos),
        "valor_inventario": valor_inventario,
        "ingresos": ingresos,
        "ingresos_hoy": ingresos_hoy,
        "ventas_total": len(ventas),
        "ventas_hoy": ventas_hoy,
        "movimientos_hoy": movimientos_hoy,
        "bajo": conteo_estado["Stock bajo"],
        "agotado": conteo_estado["Agotado"],
        "tendencia": tendencia,
        "partes_estado": [
            ("En stock", conteo_estado["En stock"], COLOR_OK),
            ("Stock bajo", conteo_estado["Stock bajo"], COLOR_BAJO),
            ("Agotado", conteo_estado["Agotado"], COLOR_AGOTADO),
        ],
        "top": [(nombre, cantidad, LATERAL, f"{cantidad} u.") for nombre, cantidad in top],
        "categorias": [(cat, valor, LATERAL, dinero_corto(valor)) for cat, valor in categorias],
        "alertas": alertas,
    }


# ---------------------------------------------------------------- dibujo
def recortar(texto, largo):
    texto = str(texto)
    if len(texto) <= largo:
        return texto
    return texto[: max(1, largo - 1)] + "…"


def tamano(canvas):
    return canvas.winfo_width(), canvas.winfo_height()


def mensaje_vacio(canvas, texto):
    ancho, alto = tamano(canvas)
    canvas.create_text(ancho / 2, alto / 2, text=texto, fill=TEXTO_SUAVE, font=FUENTE_CHICA)


def dibujar_tendencia(canvas, datos):
    canvas.delete("all")
    ancho, alto = tamano(canvas)
    if ancho < 60 or alto < 60:
        return
    maximo = max((valor for _, valor in datos), default=0)
    if maximo == 0:
        mensaje_vacio(canvas, f"Sin ventas en los últimos {DIAS_TENDENCIA} días")
        return

    base = alto - 24
    tope = 22
    n = len(datos)
    espacio = (ancho - 16) / n
    grosor = max(6, min(34, espacio * 0.62))
    paso = max(1, math.ceil(n * 36 / (ancho - 16)))

    canvas.create_line(8, base, ancho - 8, base, fill=BORDE)
    for i, (etiqueta, valor) in enumerate(datos):
        cx = 8 + espacio * (i + 0.5)
        if valor > 0:
            altura = (base - tope - 6) * valor / maximo
            canvas.create_rectangle(cx - grosor / 2, base - altura, cx + grosor / 2, base,
                                    fill=LATERAL, outline="")
            if espacio >= 44:
                canvas.create_text(cx, base - altura - 8, text=dinero_corto(valor),
                        fill=TEXTO, font=FUENTE_CHICA)
        if i % paso == 0:
            canvas.create_text(cx, base + 12, text=etiqueta, fill=TEXTO_SUAVE, font=FUENTE_CHICA)


def dibujar_donut(canvas, partes, total):
    canvas.delete("all")
    ancho, alto = tamano(canvas)
    if ancho < 60 or alto < 60:
        return

    radio = max(24, min(ancho * 0.22, alto * 0.36, 105))
    grosor = radio * 0.34
    cx = max(radio + 12, ancho * 0.3)
    cy = alto / 2

    if total == 0:
        canvas.create_oval(cx - radio, cy - radio, cx + radio, cy + radio,
                outline=BORDE, width=grosor)
        canvas.create_text(cx, cy, text="Sin productos", fill=TEXTO_SUAVE, font=FUENTE_CHICA)
        return

    con_datos = [(nombre, cantidad, color) for nombre, cantidad, color in partes if cantidad > 0]
    if len(con_datos) == 1:
        canvas.create_oval(cx - radio, cy - radio, cx + radio, cy + radio,
                outline=con_datos[0][2], width=grosor)
    else:
        inicio = 90.0
        for _nombre, cantidad, color in con_datos:
            extension = -360.0 * cantidad / total
            canvas.create_arc(cx - radio, cy - radio, cx + radio, cy + radio,
                            start=inicio, extent=extension, style="arc",
                            outline=color, width=grosor)
            inicio += extension

    canvas.create_text(cx, cy - 6, text=str(total), fill=TEXTO, font=("Arial", 16, "bold"))
    canvas.create_text(cx, cy + 12, text="productos", fill=TEXTO_SUAVE, font=FUENTE_CHICA)

    x = cx + radio + 22
    if x > ancho - 80:
        return
    alto_fila = 46
    y = cy - (len(partes) * alto_fila) / 2 + alto_fila / 2
    for nombre, cantidad, color in partes:
        pct = cantidad * 100 / total
        canvas.create_rectangle(x, y - 7, x + 14, y + 7, fill=color, outline="")
        canvas.create_text(x + 22, y - 6, text=nombre, anchor="w", fill=TEXTO, font=("Arial", 10, "bold"))
        canvas.create_text(x + 22, y + 10, text=f"{cantidad} · {pct:.0f}%", anchor="w",
                        fill=TEXTO_SUAVE, font=FUENTE_CHICA)
        y += alto_fila


def dibujar_barras(canvas, datos, vacio):
    # datos: lista de (etiqueta, valor, color, texto_al_final)
    canvas.delete("all")
    ancho, alto = tamano(canvas)
    if ancho < 60 or alto < 60:
        return
    if not datos:
        mensaje_vacio(canvas, vacio)
        return

    mayor = max(valor for _, valor, _, _ in datos) or 1
    izq = min(max(90, ancho * 0.38), 160)
    der = 70
    alto_fila = min(40, (alto - 8) / len(datos))
    grosor = min(18, alto_fila * 0.55)
    ancho_max = max(10, ancho - izq - der)
    chars = max(6, int(izq / 6.5))

    for i, (etiqueta, valor, color, texto) in enumerate(datos):
        y = 4 + alto_fila * (i + 0.5)
        canvas.create_text(izq - 8, y, text=recortar(etiqueta, chars), anchor="e",
                    fill=TEXTO, font=FUENTE_CHICA)
        largo = ancho_max * valor / mayor
        canvas.create_rectangle(izq, y - grosor / 2, izq + max(largo, 2), y + grosor / 2,
                                fill=color, outline="")
        canvas.create_text(izq + largo + 6, y, text=texto, anchor="w", fill=TEXTO, font=FUENTE_CHICA)


# ---------------------------------------------------------------- ventana
def fuente(tamano_letra, negrita=False):
    if negrita:
        return ctk.CTkFont(size=tamano_letra, weight="bold")
    return ctk.CTkFont(size=tamano_letra)


class DashboardFrame(ctk.CTkFrame):
    def __init__(self, parent, usuario=None):
        super().__init__(parent, fg_color=FONDO, corner_radius=0)
        self.usuario = usuario
        self.datos = None

        self._construir()
        self.actualizar()

    # ------------------------------------------------------------ armado
    def _construir(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Encabezado
        encabezado = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=14)
        encabezado.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        textos = ctk.CTkFrame(encabezado, fg_color="transparent")
        textos.pack(side="left", padx=20, pady=14)
        ctk.CTkLabel(textos, text="Dashboard", font=fuente(22, True), text_color=TEXTO).pack(anchor="w")
        self.lbl_actualizado = ctk.CTkLabel(textos, text="", font=fuente(13), text_color=TEXTO_SUAVE)
        self.lbl_actualizado.pack(anchor="w")
        ctk.CTkButton(
            encabezado, text="Actualizar", command=self.actualizar, height=40, corner_radius=20,
            fg_color="white", hover_color=FONDO, text_color=TEXTO,
            border_width=1, border_color=BORDE,
        ).pack(side="right", padx=20)

        # Indicadores
        indicadores = ctk.CTkFrame(self, fg_color="transparent")
        indicadores.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        for i in range(4):
            indicadores.grid_columnconfigure(i, weight=1, uniform="indicador")
        self.kpi_ingresos, self.kpi_ingresos_sub = self._indicador(
            indicadores, 0, "Ingresos por ventas", "#1B6149")
        self.kpi_ventas, self.kpi_ventas_sub = self._indicador(
            indicadores, 1, "Ventas realizadas", LATERAL)
        self.kpi_valor, self.kpi_valor_sub = self._indicador(
            indicadores, 2, "Valor del inventario", TEXTO_SUAVE)
        self.kpi_atencion, self.kpi_atencion_sub = self._indicador(
            indicadores, 3, "Requieren atención", COLOR_AGOTADO)

        # Fila central: tendencia + estado del inventario
        zona = ctk.CTkFrame(self, fg_color="transparent")
        zona.grid(row=2, column=0, sticky="nsew")

        central = ctk.CTkFrame(zona, fg_color="transparent")
        central.place(relx=0, rely=0, relwidth=1, relheight=0.52)
        central.grid_columnconfigure(0, weight=3, uniform="central")
        central.grid_columnconfigure(1, weight=2, uniform="central")
        central.grid_rowconfigure(0, weight=1)

        panel_tendencia, self.cv_tendencia = self._panel_grafico(
            central, "Ingresos por día", f"Últimos {DIAS_TENDENCIA} días")
        panel_tendencia.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        panel_estado, self.cv_estado = self._panel_grafico(
            central, "Estado del inventario", "Cantidad de productos por estado")
        panel_estado.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        # Fila inferior: más vendidos, valor por categoría, alertas
        inferior = ctk.CTkFrame(zona, fg_color="transparent")
        inferior.place(relx=0, rely=0.54, relwidth=1, relheight=0.46)
        for i in range(3):
            inferior.grid_columnconfigure(i, weight=1, uniform="inferior")
        inferior.grid_rowconfigure(0, weight=1)

        panel_top, self.cv_top = self._panel_grafico(
            inferior, "Productos más vendidos", "Unidades vendidas")
        panel_top.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        panel_categoria, self.cv_categoria = self._panel_grafico(
            inferior, "Valor por categoría", "Dinero guardado en stock")
        panel_categoria.grid(row=0, column=1, sticky="nsew", padx=6)

        panel_alertas = ctk.CTkFrame(inferior, fg_color=PANEL, corner_radius=14)
        panel_alertas.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        panel_alertas.grid_columnconfigure(0, weight=1)
        panel_alertas.grid_rowconfigure(1, weight=1)
        cabecera = ctk.CTkFrame(panel_alertas, fg_color="transparent")
        cabecera.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 0))
        ctk.CTkLabel(cabecera, text="Alertas de reposición", font=fuente(15, True),
                    text_color=TEXTO, anchor="w").pack(anchor="w")
        self.lbl_alertas = ctk.CTkLabel(cabecera, text="", font=fuente(12),
                                        text_color=TEXTO_SUAVE, anchor="w")
        self.lbl_alertas.pack(anchor="w")
        self.lista_alertas = ctk.CTkScrollableFrame(panel_alertas, fg_color="transparent", height=10)
        self.lista_alertas.grid(row=1, column=0, sticky="nsew", padx=8, pady=(6, 10))

    def _indicador(self, parent, columna, titulo, color):
        tarjeta = ctk.CTkFrame(parent, fg_color=PANEL, border_width=1,
                            border_color=BORDE, corner_radius=14)
        tarjeta.grid(row=0, column=columna, sticky="nsew", padx=(0 if columna == 0 else 12, 0))
        ctk.CTkFrame(tarjeta, height=4, fg_color=color, corner_radius=2).pack(
            fill="x", padx=16, pady=(12, 0))
        ctk.CTkLabel(tarjeta, text=titulo, font=fuente(13), text_color=TEXTO_SUAVE,
                    anchor="w").pack(anchor="w", padx=16, pady=(8, 0))
        valor = ctk.CTkLabel(tarjeta, text="0", font=fuente(24, True), text_color=TEXTO, anchor="w")
        valor.pack(anchor="w", padx=16)
        subtitulo = ctk.CTkLabel(tarjeta, text="", font=fuente(12), text_color=TEXTO_SUAVE, anchor="w")
        subtitulo.pack(anchor="w", padx=16, pady=(0, 12))
        return valor, subtitulo

    def _panel_grafico(self, parent, titulo, subtitulo):
        panel = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=14)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)
        cabecera = ctk.CTkFrame(panel, fg_color="transparent")
        cabecera.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 0))
        ctk.CTkLabel(cabecera, text=titulo, font=fuente(15, True), text_color=TEXTO,
                    anchor="w").pack(anchor="w")
        ctk.CTkLabel(cabecera, text=subtitulo, font=fuente(12), text_color=TEXTO_SUAVE,
                    anchor="w").pack(anchor="w")
        canvas = tk.Canvas(panel, bg="white", highlightthickness=0, height=1)
        canvas.grid(row=1, column=0, sticky="nsew", padx=12, pady=(6, 12))
        canvas.bind("<Configure>", self.redibujar)
        return panel, canvas

    # ------------------------------------------------------------ datos
    def actualizar(self):
        self.datos = cargar_datos()
        d = self.datos

        self.kpi_ingresos.configure(text=dinero(d["ingresos"]))
        self.kpi_ingresos_sub.configure(text=f"Hoy: {dinero(d['ingresos_hoy'])}")
        self.kpi_ventas.configure(text=str(d["ventas_total"]))
        self.kpi_ventas_sub.configure(
            text=f"Hoy: {d['ventas_hoy']} venta(s) · {d['movimientos_hoy']} movimiento(s)")
        self.kpi_valor.configure(text=dinero(d["valor_inventario"]))
        self.kpi_valor_sub.configure(text=f"{d['total_productos']} productos registrados")
        self.kpi_atencion.configure(text=str(d["bajo"] + d["agotado"]))
        self.kpi_atencion_sub.configure(text=f"{d['agotado']} agotado(s) · {d['bajo']} con stock bajo")

        self.lbl_actualizado.configure(
            text="Actualizado a las " + datetime.now().strftime("%H:%M") + " · datos en vivo de la base de datos")
        self._llenar_alertas()
        self.redibujar()

    def _llenar_alertas(self):
        for widget in self.lista_alertas.winfo_children():
            widget.destroy()

        alertas = self.datos["alertas"]
        if not alertas:
            self.lbl_alertas.configure(text="Todo el inventario está sobre el mínimo")
            ctk.CTkLabel(self.lista_alertas, text="No hay productos que reponer.",
                        font=fuente(13), text_color=TEXTO_SUAVE).pack(pady=20)
            return

        self.lbl_alertas.configure(text=f"{len(alertas)} producto(s) necesitan reposición")
        for producto, estado in alertas:
            self._fila_alerta(producto, estado)

    def _fila_alerta(self, producto, estado):
        fila = ctk.CTkFrame(self.lista_alertas, fg_color="white", corner_radius=10)
        fila.pack(fill="x", pady=4, padx=4)
        fila.grid_columnconfigure(0, weight=1)

        textos = ctk.CTkFrame(fila, fg_color="transparent")
        textos.grid(row=0, column=0, sticky="ew", padx=12, pady=8)
        ctk.CTkLabel(textos, text=recortar(producto["nombre"], 28), font=fuente(13, True),
                    text_color=TEXTO, anchor="w").pack(anchor="w", fill="x")
        ctk.CTkLabel(
            textos,
            text=f"{producto['categoria']} · stock {producto['stock']} de mínimo {producto['stock_minimo']}",
            font=fuente(12), text_color=TEXTO_SUAVE, anchor="w",
        ).pack(anchor="w", fill="x")

        fondo, letra = COLORES_ESTADO[estado]
        ctk.CTkLabel(fila, text=estado, font=fuente(11, True), text_color=letra,
                    fg_color=fondo, corner_radius=10, height=24, width=90).grid(
            row=0, column=1, padx=10)

    # ------------------------------------------------------------ dibujo
    def redibujar(self, evento=None):
        if self.datos is None:
            return
        d = self.datos
        dibujar_tendencia(self.cv_tendencia, d["tendencia"])
        dibujar_donut(self.cv_estado, d["partes_estado"], d["total_productos"])
        dibujar_barras(self.cv_top, d["top"], "Todavía no hay ventas registradas")
        dibujar_barras(self.cv_categoria, d["categorias"], "No hay productos registrados")


# Prueba rápida de esta pantalla sola
if __name__ == "__main__":
    db.crear_tablas()
    ctk.set_appearance_mode("light")
    raiz = ctk.CTk()
    raiz.title("Dashboard - Inventario App")
    raiz.geometry("1200x800")
    raiz.configure(fg_color=FONDO)
    DashboardFrame(raiz, {"id": 0, "nombre": "Demo", "rol": "admin"}).pack(
        fill="both", expand=True, padx=20, pady=20
    )
    raiz.mainloop()
