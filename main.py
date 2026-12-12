
"""
Ventana principal de la app: login, menú lateral y navegación entre pantallas.

Autor: Marcos Díaz (integrador)

Contrato con los demás módulos (ver README):
    usuarios.LoginFrame(parent, on_login)   -> llama on_login(usuario) al entrar bien
    productos.ProductosFrame(parent, usuario)
    movimientos.MovimientosFrame(parent, usuario)
    ventas.VentasFrame(parent, usuario)            (# Agregado por Marcos)
    reportes.ReportesFrame(parent, usuario)
    usuarios.UsuariosFrame(parent, usuario)        (solo admin; # Agregado por Marcos)
    usuario = {
        "id": int,
        "nombre": str,
        "rol": "admin" | "empleado",
        "debe_cambiar_contrasena": int
    }

Si un módulo todavía no existe, se muestra una pantalla de relleno para poder
probar la navegación sin esperar a los demás.

Modificaciones adicionales:
    Argelis Ramirez 2025-1899:
    - Integración del cambio obligatorio de contraseña temporal.
    - Conexión con CambioContrasenaFrame.
    - Validación de acceso según el rol del usuario.
"""

import importlib

import customtkinter as ctk
from tkinter import messagebox

import database


ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


FONDO = "#CFE3EC"
LATERAL = "#24566B"
LATERAL_OSCURO = "#1F4A5D"
LATERAL_HOVER = "#1B4455"
BORDE = "#A9CBD8"
TEXTO = "#1F4254"
ANCHO_MENU = 210


# (clave, texto del botón, módulo, clase, solo_admin)
MODULOS = [
    ("dashboard", "Dashboard", "dashboard", "DashboardFrame", True),
    ("productos", "Productos", "productos", "ProductosFrame", False),
    ("movimientos", "Movimientos", "movimientos", "MovimientosFrame", False),
    ("ventas", "Ventas", "ventas", "VentasFrame", False),  # Agregado por Marcos
    ("reportes", "Reportes", "reportes", "ReportesFrame", True),
    ("usuarios", "Usuarios", "usuarios", "UsuariosFrame", True),  # Agregado por Marcos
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
        ctk.CTkLabel(
            self,
            text=f"Módulo «{nombre}» aún no disponible",
            font=ctk.CTkFont(size=18)
        ).pack(expand=True)


class App(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("Inventario App")
        self.geometry("1100x650")
        self.minsize(900, 550)
        self.after(100, self._maximizar)

        self.usuario = None
        self.pantalla = None
        self.botones = {}

        database.crear_tablas()
        self.mostrar_login()

    # -- ventana y menú -----------------------------------------------------

    def _maximizar(self):
        """Abre la app ocupando toda la pantalla."""
        try:
            self.state("zoomed")
        except Exception:
            self.attributes("-zoomed", True)

    def alternar_menu(self):
        """Muestra u oculta la barra lateral."""
        if self.menu_visible:
            self.panel_menu.grid_remove()
        else:
            self.panel_menu.grid()
        self.menu_visible = not self.menu_visible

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

        LoginFrame(self, self.iniciar_sesion).pack(
            fill="both",
            expand=True
        )

    # Modificado por Argelis Ramirez:
    # Si el empleado tiene una contraseña temporal,
    # debe cambiarla antes de acceder al inventario.
    def iniciar_sesion(self, usuario):

        self.usuario = usuario

        if usuario.get("debe_cambiar_contrasena", 0) == 1:
            self._limpiar()

            CambioContrasenaFrame = cargar_clase(
                "usuarios",
                "CambioContrasenaFrame"
            )

            if CambioContrasenaFrame is None:
                messagebox.showerror(
                    "Error",
                    "No se encontró la pantalla para cambiar la contraseña."
                )
                self.mostrar_login()
                return

            CambioContrasenaFrame(
                self,
                usuario,
                self.iniciar_sesion
            ).pack(fill="both", expand=True)

            return

        self._construir_interfaz()
        if self.usuario.get("rol") == "admin":
            self.mostrar("dashboard")
        else:
            self.mostrar("productos")

    def cerrar_sesion(self):
        self.mostrar_login()

    # -- interfaz principal -------------------------------------------------

    def _construir_interfaz(self):
        self._limpiar()

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.menu_visible = True

        self.panel_menu = ctk.CTkFrame(
            self,
            width=ANCHO_MENU,
            corner_radius=0,
            fg_color=LATERAL
        )
        self.panel_menu.grid(row=0, column=0, sticky="nsw")
        self.panel_menu.grid_propagate(False)
        self.panel_menu.grid_rowconfigure(20, weight=1)

        perfil = ctk.CTkFrame(self.panel_menu, fg_color="transparent")
        perfil.grid(row=0, column=0, padx=14, pady=(28, 24))

        ctk.CTkLabel(
            perfil,
            text=self.usuario["nombre"][:1].upper(),
            width=64,
            height=64,
            corner_radius=32,
            fg_color=FONDO,
            text_color=LATERAL_OSCURO,
            font=ctk.CTkFont(size=26, weight="bold")
        ).pack()

        ctk.CTkLabel(
            perfil,
            text=self.usuario["nombre"],
            text_color="white",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=(8, 0))

        ctk.CTkLabel(
            perfil,
            text=self.usuario["rol"].capitalize(),
            text_color=BORDE,
            font=ctk.CTkFont(size=12)
        ).pack()

        fila = 1

        for clave, texto, _mod, _cls, solo_admin in MODULOS:

            if solo_admin and self.usuario["rol"] != "admin":
                continue

            boton = ctk.CTkButton(
                self.panel_menu,
                text=texto,
                anchor="w",
                height=40,
                corner_radius=20,
                fg_color="transparent",
                hover_color=LATERAL_HOVER,
                text_color="white",
                font=ctk.CTkFont(size=14),
                command=lambda c=clave: self.mostrar(c)
            )

            boton.grid(
                row=fila,
                column=0,
                padx=14,
                pady=3,
                sticky="ew"
            )

            self.botones[clave] = boton
            fila += 1

        ctk.CTkButton(
            self.panel_menu,
            text="Cerrar sesión",
            anchor="w",
            height=40,
            corner_radius=20,
            fg_color="transparent",
            hover_color=LATERAL_HOVER,
            text_color="white",
            font=ctk.CTkFont(size=14),
            command=self.cerrar_sesion
        ).grid(
            row=21,
            column=0,
            padx=14,
            pady=(5, 20),
            sticky="sew"
        )

        zona = ctk.CTkFrame(self, fg_color=FONDO, corner_radius=0)
        zona.grid(row=0, column=1, sticky="nsew")
        zona.grid_columnconfigure(0, weight=1)
        zona.grid_rowconfigure(1, weight=1)

        barra = ctk.CTkFrame(zona, fg_color="transparent")
        barra.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 0))

        ctk.CTkButton(
            barra,
            text="≡",
            width=40,
            height=34,
            corner_radius=17,
            font=ctk.CTkFont(size=18, weight="bold"),
            fg_color="white",
            hover_color=FONDO,
            text_color=TEXTO,
            border_width=1,
            border_color=BORDE,
            command=self.alternar_menu
        ).pack(side="left")

        self.contenedor = ctk.CTkFrame(
            zona,
            fg_color="transparent"
        )

        self.contenedor.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=20,
            pady=(12, 20)
        )

        self.contenedor.grid_columnconfigure(0, weight=1)
        self.contenedor.grid_rowconfigure(0, weight=1)

    def mostrar(self, clave):
        """Muestra una pantalla nueva (así siempre carga datos frescos)."""

        modulo = next(
            (m for m in MODULOS if m[0] == clave),
            None
        )

        if modulo is None:
            return

        _clave, texto, nombre_modulo, nombre_clase, solo_admin = modulo

        # Validación de permisos por rol.
        if solo_admin and self.usuario["rol"] != "admin":
            messagebox.showwarning(
                "Acceso denegado",
                "No tienes permisos para entrar a este módulo."
            )
            return

        if self.pantalla is not None:
            self.pantalla.destroy()

        Clase = cargar_clase(nombre_modulo, nombre_clase)

        if Clase is None:
            self.pantalla = PantallaPendiente(
                self.contenedor,
                self.usuario,
                texto
            )
        else:
            try:
                self.pantalla = Clase(
                    self.contenedor,
                    self.usuario
                )
            except Exception as error:
                messagebox.showerror(
                    "Error al abrir módulo",
                    f"No se pudo abrir {texto}.\n\n{error}"
                )

                self.pantalla = PantallaPendiente(
                    self.contenedor,
                    self.usuario,
                    texto
                )

        self.pantalla.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        for k, b in self.botones.items():
            if k == clave:
                b.configure(fg_color=FONDO, text_color=LATERAL_OSCURO)
            else:
                b.configure(fg_color="transparent", text_color="white")


if __name__ == "__main__":
    App().mainloop()