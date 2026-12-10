"""Ventana principal de la app: login, menú lateral y navegación entre pantallas.

Autor: Marcos Díaz (integrador)

Contrato con los demás módulos (ver README):
    usuarios.LoginFrame(parent, on_login)   -> llama on_login(usuario) al entrar bien
    productos.ProductosFrame(parent, usuario)
    movimientos.MovimientosFrame(parent, usuario)
    ventas.VentasFrame(parent, usuario)            (# Agregado por marcos)
    reportes.ReportesFrame(parent, usuario)
    usuarios.UsuariosFrame(parent, usuario)        (solo admin; # Agregado por marcos)
    usuario = {"id": int, "nombre": str, "rol": "admin" | "empleado"}

Si un módulo todavía no existe, se muestra una pantalla de relleno para poder
probar la navegación sin esperar a los demás.
"""
import importlib

import customtkinter as ctk
import database


ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

# (clave, texto del botón, módulo, clase, solo_admin)
MODULOS = [
    ("productos", "Productos", "productos", "ProductosFrame", False),
    ("movimientos", "Movimientos", "movimientos", "MovimientosFrame", False),
    ("ventas", "Ventas", "ventas", "VentasFrame", False),  # Agregado por marcos
    ("reportes", "Reportes", "reportes", "ReportesFrame", True),
    ("usuarios", "Usuarios", "usuarios", "UsuariosFrame", True),  # Agregado por marcos
]

USUARIO_DEMO = {"id": 0, "nombre": "Demo", "rol": "admin"}


def cargar_clase(modulo, clase):
    """Devuelve la clase pedida, o None si el módulo/clase aún no existe."""
    try:
        return getattr(importlib.import_module(modulo), clase)
    except (ImportError, AttributeError):
        return None


class PantallaPendiente(ctk.CTkFrame):
    """Relleno para un módulo que todavía no está listo."""

    def __init__(self, parent, usuario, nombre):
        super().__init__(parent)
        ctk.CTkLabel(self, text=f"Módulo «{nombre}» aún no disponible",
                     font=ctk.CTkFont(size=18)).pack(expand=True)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Inventario App")
        self.geometry("1100x650")
        self.minsize(900, 550)

        self.usuario = None
        self.pantalla = None
        self.botones = {}

        database.crear_tablas()
        self.mostrar_login()

    # -- utilidades ---------------------------------------------------------
    def _limpiar(self):
        for w in self.winfo_children():
            w.destroy()
        self.pantalla = None
        self.botones = {}

    # -- login --------------------------------------------------------------
    def mostrar_login(self):
        self.usuario = None
        self._limpiar()

        LoginFrame = cargar_clase("usuarios", "LoginFrame")
        if LoginFrame is None:  # usuarios.py aún no existe: entra como demo
            self.iniciar_sesion(USUARIO_DEMO)
            return
        LoginFrame(self, self.iniciar_sesion).pack(fill="both", expand=True)

    def iniciar_sesion(self, usuario):
        self.usuario = usuario
        self._construir_interfaz()
        self.mostrar("productos")

    def cerrar_sesion(self):
        self.mostrar_login()

    # -- interfaz principal -------------------------------------------------
    def _construir_interfaz(self):
        self._limpiar()
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        menu = ctk.CTkFrame(self, width=200, corner_radius=0)
        menu.grid(row=0, column=0, sticky="nsw")
        menu.grid_propagate(False)
        menu.grid_rowconfigure(10, weight=1)

        ctk.CTkLabel(menu, text="Inventario", font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, padx=20, pady=(25, 20))

        fila = 1
        for clave, texto, _mod, _cls, solo_admin in MODULOS:
            if solo_admin and self.usuario["rol"] != "admin":
                continue
            boton = ctk.CTkButton(menu, text=texto, anchor="w",
                                  command=lambda c=clave: self.mostrar(c))
            boton.grid(row=fila, column=0, padx=15, pady=5, sticky="ew")
            self.botones[clave] = boton
            fila += 1

        ctk.CTkLabel(menu, text=f"{self.usuario['nombre']}\n({self.usuario['rol']})").grid(
            row=11, column=0, padx=15, pady=(10, 5))
        ctk.CTkButton(menu, text="Cerrar sesión", fg_color="#7f8c8d", hover_color="#626d6e",
                      command=self.cerrar_sesion).grid(row=12, column=0, padx=15, pady=(5, 20), sticky="ew")

        self.contenedor = ctk.CTkFrame(self, fg_color="transparent")
        self.contenedor.grid(row=0, column=1, sticky="nsew")
        self.contenedor.grid_columnconfigure(0, weight=1)
        self.contenedor.grid_rowconfigure(0, weight=1)

    def mostrar(self, clave):
        """Muestra una pantalla nueva (así siempre carga datos frescos)."""
        modulo = next(m for m in MODULOS if m[0] == clave)
        _clave, texto, nombre_modulo, nombre_clase, solo_admin = modulo
        if solo_admin and self.usuario["rol"] != "admin":
            return  # un empleado no puede entrar aquí

        if self.pantalla is not None:
            self.pantalla.destroy()
        Clase = cargar_clase(nombre_modulo, nombre_clase)
        if Clase is None:
            self.pantalla = PantallaPendiente(self.contenedor, self.usuario, texto)
        else:
            self.pantalla = Clase(self.contenedor, self.usuario)
        self.pantalla.grid(row=0, column=0, sticky="nsew")

        for k, b in self.botones.items():  # resalta el botón activo
            b.configure(fg_color=("#1f538d" if k == clave else "#3a7ebf"))


if __name__ == "__main__":
    App().mainloop()
