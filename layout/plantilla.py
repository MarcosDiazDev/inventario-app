import customtkinter as ctk
from tkinter import messagebox

#Colores
FONDO = "#CFE3EC"
LATERAL = "#24566B"
PANEL = "#F4F9FC"
TEXTO = "#1F4254"
TEXTO_SUAVE = "#3D6173"
BORDE = "#A9CBD8"

#Datos
TITULO = "Sección"
COLUMNAS = ["Nombre", "Detalle", "Cantidad", "Estado"]
COLUMNA_ESTADO = 3
FORM_CAMPOS = ["Nombre", "Detalle", "Cantidad", "Estado"]
TARJETAS = [
    ("Total", "#DFF1EA"),
    ("Dato 2", "#DFF1EA"),
    ("Dato 3", "#FDECD8"),
    ("Dato 4", "#F9DCD3"),
]

filas_prueba = [
    ["Elemento 1", "Detalle 1", "10", "En stock"],
    ["Elemento 2", "Detalle 2", "4", "Stock bajo"],
    ["Elemento 3", "Detalle 3", "0", "Agotado"],
]


#Funciones auxiliares
def fuente(tamano, negrita=False):
    if negrita:
        return ctk.CTkFont(size=tamano, weight="bold")
    return ctk.CTkFont(size=tamano)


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


class SeccionFrame(ctk.CTkFrame):
    def __init__(self, parent, usuario, titulo=TITULO):
        super().__init__(parent, fg_color=FONDO)
        self.usuario = usuario
        self.titulo = titulo
        self.texto_busqueda = ""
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
        ctk.CTkLabel(encabezado, text=self.titulo, font=fuente(22, True), text_color=TEXTO).pack(side="left", padx=20, pady=16)
        self.entrada_busqueda = ctk.CTkEntry(
            encabezado, placeholder_text="Buscar", width=260, height=36,
            corner_radius=18, border_color=BORDE, fg_color="white", text_color=TEXTO,
        )
        self.entrada_busqueda.pack(side="right", padx=20)
        if self.texto_busqueda != "":
            self.entrada_busqueda.insert(0, self.texto_busqueda)
        self.entrada_busqueda.bind("<KeyRelease>", self.al_buscar)

        fila_tarjetas = ctk.CTkFrame(self.vista, fg_color="transparent")
        fila_tarjetas.pack(fill="x", pady=(0, 16))
        for i in range(len(TARJETAS)):
            fila_tarjetas.grid_columnconfigure(i, weight=1, uniform="tarjeta")
        self.etiquetas_tarjetas = []
        for i in range(len(TARJETAS)):
            numero = self.crear_tarjeta(fila_tarjetas, i, TARJETAS[i][0], TARJETAS[i][1])
            self.etiquetas_tarjetas.append(numero)

        panel_tabla = crear_panel(self.vista)
        panel_tabla.pack(fill="both", expand=True)

        barra = ctk.CTkFrame(panel_tabla, fg_color="transparent")
        barra.pack(fill="x", padx=20, pady=(16, 8))
        ctk.CTkLabel(barra, text="Listado", font=fuente(16, True), text_color=TEXTO).pack(side="left")
        crear_boton_principal(barra, "+ Nuevo", self.nuevo).pack(side="right")

        self.tabla = ctk.CTkScrollableFrame(panel_tabla, fg_color="transparent")
        self.tabla.pack(fill="both", expand=True, padx=12, pady=(0, 4))

        self.etiqueta_conteo = ctk.CTkLabel(panel_tabla, text="", font=fuente(13), text_color=TEXTO_SUAVE)
        self.etiqueta_conteo.pack(anchor="w", padx=20, pady=(0, 14))

        self.dibujar_tabla()

    def crear_tarjeta(self, parent, columna, titulo, color_icono):
        tarjeta = ctk.CTkFrame(parent, fg_color=PANEL, border_width=1, border_color=BORDE, corner_radius=14)
        if columna == 0:
            separacion = 0
        else:
            separacion = 14
        tarjeta.grid(row=0, column=columna, sticky="ew", padx=(separacion, 0))
        icono = ctk.CTkFrame(tarjeta, width=40, height=40, fg_color=color_icono, corner_radius=10)
        icono.grid(row=0, column=0, rowspan=2, padx=(16, 12), pady=14)
        numero = ctk.CTkLabel(tarjeta, text="0", font=fuente(22, True), text_color=TEXTO)
        numero.grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(tarjeta, text=titulo, font=fuente(13), text_color=TEXTO_SUAVE).grid(row=1, column=1, sticky="w", pady=(0, 8))
        return numero

    def dibujar_tabla(self):
        for widget in self.tabla.winfo_children():
            widget.destroy()

        for i in range(len(COLUMNAS)):
            ctk.CTkLabel(
                self.tabla, text=COLUMNAS[i], font=fuente(13, True),
                text_color=TEXTO_SUAVE, anchor="w",
            ).grid(row=0, column=i, sticky="ew", padx=10, pady=(0, 8))
            self.tabla.grid_columnconfigure(i, weight=1)

        texto = self.texto_busqueda.lower()
        fila = 1
        mostrados = 0
        for datos in filas_prueba:
            todo = ""
            for valor in datos:
                todo = todo + str(valor) + " "
            if texto != "" and texto not in todo.lower():
                continue
            for i in range(len(datos)):
                if i == COLUMNA_ESTADO:
                    fondo, letra = colores_estado(str(datos[i]))
                    ctk.CTkLabel(
                        self.tabla, text=str(datos[i]), font=fuente(12, True), text_color=letra,
                        fg_color=fondo, corner_radius=12, width=90, height=26,
                    ).grid(row=fila, column=i, padx=10, pady=8, sticky="w")
                else:
                    ctk.CTkLabel(
                        self.tabla, text=str(datos[i]), font=fuente(14),
                        text_color=TEXTO, anchor="w",
                    ).grid(row=fila, column=i, sticky="ew", padx=10, pady=8)
            ctk.CTkFrame(self.tabla, height=1, fg_color=BORDE).grid(row=fila + 1, column=0, columnspan=len(COLUMNAS), sticky="ew")
            fila = fila + 2
            mostrados = mostrados + 1

        if mostrados == 0:
            ctk.CTkLabel(
                self.tabla, text="No hay datos que mostrar", font=fuente(14),
                text_color=TEXTO_SUAVE,
            ).grid(row=1, column=0, columnspan=len(COLUMNAS), pady=30)

        self.etiquetas_tarjetas[0].configure(text=str(len(filas_prueba)))
        self.etiqueta_conteo.configure(text="Mostrando " + str(mostrados) + " de " + str(len(filas_prueba)))

    #Acciones de la lista
    def al_buscar(self, evento):
        self.texto_busqueda = self.entrada_busqueda.get()
        self.dibujar_tabla()

    def nuevo(self):
        self.mostrar_formulario()

    #Pantalla de formulario
    def mostrar_formulario(self):
        self.limpiar_vista()

        encabezado = crear_panel(self.vista)
        encabezado.pack(fill="x", pady=(0, 16))
        textos = ctk.CTkFrame(encabezado, fg_color="transparent")
        textos.pack(side="left", padx=20, pady=14)
        ctk.CTkLabel(textos, text=self.titulo + " / Nuevo", font=fuente(13), text_color=TEXTO_SUAVE).pack(anchor="w")
        ctk.CTkLabel(textos, text="Nuevo registro", font=fuente(22, True), text_color=TEXTO).pack(anchor="w")
        crear_boton_secundario(encabezado, "← Volver", self.mostrar_lista).pack(side="right", padx=20)

        panel_datos = crear_panel(self.vista)
        panel_datos.pack(fill="x", pady=(0, 16))
        panel_datos.grid_columnconfigure(0, weight=1, uniform="campo")
        panel_datos.grid_columnconfigure(1, weight=1, uniform="campo")
        ctk.CTkLabel(panel_datos, text="Información general", font=fuente(16, True), text_color=TEXTO).grid(row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(16, 4))

        self.campos = []
        self.errores = []
        for i in range(len(FORM_CAMPOS)):
            entrada, error = self.crear_campo(panel_datos, 1 + i // 2, i % 2, FORM_CAMPOS[i])
            self.campos.append(entrada)
            self.errores.append(error)
        panel_datos.grid_rowconfigure(1 + (len(FORM_CAMPOS) - 1) // 2, minsize=90)

        barra = crear_panel(self.vista)
        barra.pack(fill="x")
        derecha = ctk.CTkFrame(barra, fg_color="transparent")
        derecha.pack(side="right", padx=20, pady=16)
        crear_boton_secundario(derecha, "Cancelar", self.mostrar_lista).pack(side="left", padx=5)
        crear_boton_principal(derecha, "Guardar", self.guardar).pack(side="left", padx=5)

    def crear_campo(self, parent, fila, columna, etiqueta):
        caja = ctk.CTkFrame(parent, fg_color="transparent")
        caja.grid(row=fila, column=columna, sticky="ew", padx=20, pady=(8, 0))
        ctk.CTkLabel(caja, text=etiqueta, font=fuente(13, True), text_color=TEXTO_SUAVE).pack(anchor="w")
        entrada = ctk.CTkEntry(
            caja, height=38, corner_radius=12,
            border_color=BORDE, fg_color="white", text_color=TEXTO,
        )
        entrada.pack(fill="x", pady=(4, 0))
        error = ctk.CTkLabel(caja, text="", font=fuente(12), text_color="#8C2D15", height=16)
        error.pack(anchor="w")
        return entrada, error

    #Acciones del formulario
    def guardar(self):
        for error in self.errores:
            error.configure(text="")

        valores = []
        for entrada in self.campos:
            valores.append(entrada.get().strip())

        if valores[0] == "":
            self.errores[0].configure(text="Este campo es obligatorio")
            return

        filas_prueba.append(valores)
        messagebox.showinfo("Guardado", "Registro guardado")
        self.mostrar_lista()


#Prueba
if __name__ == "__main__":
    ctk.set_appearance_mode("light")
    ventana = ctk.CTk()
    ventana.title("Prueba de sección")
    ventana.geometry("1100x650")
    pantalla = SeccionFrame(ventana, {"id": 0, "nombre": "Demo", "rol": "admin"})
    pantalla.pack(fill="both", expand=True)
    ventana.mainloop()
