#Argelis Ramirez 2025-1899
import customtkinter as ctk


class LoginFrame(ctk.CTkFrame):

    def __init__(self, parent, on_login):
        super().__init__(parent)

        self.on_login = on_login

        # Configuración de la pantalla
        self.configure(fg_color="#F2F4F7")

        # Título
        self.titulo = ctk.CTkLabel(
            self,
            text="INVENTARIO APP",
            font=("Arial", 28, "bold"),
            text_color="#1F2937"
        )
        self.titulo.pack(pady=(50, 10))

        # Subtítulo
        self.subtitulo = ctk.CTkLabel(
            self,
            text="Inicia sesión para continuar",
            font=("Arial", 14),
            text_color="#6B7280"
        )
        self.subtitulo.pack(pady=10)

        # Campo de usuario
        self.usuario = ctk.CTkEntry(
            self,
            placeholder_text="Nombre de usuario",
            width=300,
            height=40
        )
        self.usuario.pack(pady=15)

        # Campo de contraseña
        self.contrasena = ctk.CTkEntry(
            self,
            placeholder_text="Contraseña",
            show="*",
            width=300,
            height=40
        )
        self.contrasena.pack(pady=15)

        # Botón de iniciar sesión
        self.boton_login = ctk.CTkButton(
            self,
            text="Iniciar sesión",
            width=300,
            height=40,
            command=self.iniciar_sesion
        )
        self.boton_login.pack(pady=20)

        # Mensaje de respuesta
        self.mensaje = ctk.CTkLabel(
            self,
            text="",
            text_color="red"
        )
        self.mensaje.pack(pady=10)

    def iniciar_sesion(self):
        nombre = self.usuario.get().strip()
        contrasena = self.contrasena.get()

        if not nombre or not contrasena:
            self.mensaje.configure(
                text="Completa todos los campos."
            )
            return

        self.mensaje.configure(
            text="La conexión con la base de datos está pendiente."
        )

# Prueba visual del inicio de sesión
if __name__ == "__main__":

    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    ventana = ctk.CTk()
    ventana.title("Inventario App - Inicio de sesión")
    ventana.geometry("500x550")

    login = LoginFrame(ventana, lambda usuario: None)
    login.pack(expand=True, fill="both")

    ventana.mainloop()