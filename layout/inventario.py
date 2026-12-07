import customtkinter as ctk

from plantilla_productos import ProductosFrame
from plantilla_seccion import SeccionFrame

#Colores
FONDO = "#CFE3EC"
LATERAL = "#24566B"

#Datos
USUARIO_DEMO = {"id": 0, "nombre": "Administrador", "rol": "admin"}
SECCIONES = ["Productos", "Movimientos", "Reportes"]


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Inventory Management")
        self.geometry("1280x780")
        self.minsize(1000, 600)
        self.configure(fg_color=FONDO)

        self.usuario = USUARIO_DEMO
        self.pantalla = None
        self.botones = {}

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.crear_menu()

        self.contenedor = ctk.CTkFrame(self, fg_color="transparent")
        self.contenedor.grid(row=0, column=1, sticky="nsew")
        self.contenedor.grid_columnconfigure(0, weight=1)
        self.contenedor.grid_rowconfigure(0, weight=1)

        self.mostrar("Productos")

    #Menu lateral
    def crear_menu(self):
        menu = ctk.CTkFrame(self, width=210, fg_color=LATERAL, corner_radius=0)
        menu.grid(row=0, column=0, sticky="nsw")
        menu.grid_propagate(False)
        menu.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            menu, text=self.usuario["nombre"][:1].upper(), width=64, height=64,
            corner_radius=32, fg_color=FONDO, text_color=LATERAL,
            font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, pady=(28, 8))
        ctk.CTkLabel(
            menu, text=self.usuario["nombre"], text_color="white",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=1, column=0, pady=(0, 24))

        fila = 2
        for nombre in SECCIONES:
            boton = ctk.CTkButton(
                menu, text=nombre, anchor="w", height=40, corner_radius=22,
                fg_color="transparent", hover_color="#2F6A83", text_color="white",
                command=lambda nombre=nombre: self.mostrar(nombre),
            )
            boton.grid(row=fila, column=0, sticky="ew", padx=(14, 0), pady=3)
            self.botones[nombre] = boton
            fila = fila + 1

    #Secciones
    def mostrar(self, nombre):
        if self.pantalla is not None:
            self.pantalla.destroy()

        if nombre == "Productos":
            self.pantalla = ProductosFrame(self.contenedor, self.usuario)
        else:
            self.pantalla = SeccionFrame(self.contenedor, self.usuario, nombre)
        self.pantalla.grid(row=0, column=0, sticky="nsew")

        for clave in self.botones:
            if clave == nombre:
                self.botones[clave].configure(fg_color=FONDO, text_color=LATERAL, hover_color=FONDO)
            else:
                self.botones[clave].configure(fg_color="transparent", text_color="white", hover_color="#2F6A83")


#Inicio
if __name__ == "__main__":
    ctk.set_appearance_mode("light")
    App().mainloop()
