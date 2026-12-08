#Argelis Ramirez 2025-1899
import customtkinter as ctk
import database
import hashlib

def crear_administrador_inicial():
    database.crear_tablas()

    usuario = database.obtener_usuario("admin")

    if usuario is None:
        contrasena_hash = hashlib.sha256(
            "Admin123".encode()
        ).hexdigest()

        database.crear_usuario(
            "admin",
            contrasena_hash,
            "admin"
        )

class LoginFrame(ctk.CTkFrame):

    def __init__(self, parent, on_login):
        super().__init__(parent)

        crear_administrador_inicial()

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

        usuario = database.obtener_usuario(nombre)

        if usuario is None:
            self.mensaje.configure(
                text="Usuario o contraseña incorrectos."
            )
            return

        contrasena_hash = hashlib.sha256(
            contrasena.encode()
        ).hexdigest()

        if contrasena_hash != usuario["contrasena_hash"]:
            self.mensaje.configure(
                text="Usuario o contraseña incorrectos."
            )
            return

        datos_usuario = {
            "id": usuario["id"],
            "nombre": usuario["nombre"],
            "rol": usuario["rol"]
        }

        self.mensaje.configure(
            text="Inicio de sesión exitoso.",
            text_color="green"
        )

        self.on_login(datos_usuario)

# Prueba visual del inicio de sesión
def crear_administrador_inicial():
    database.crear_tablas()

    usuario = database.obtener_usuario("admin")

    if usuario is None:
        contrasena_hash = hashlib.sha256(
            "Admin123".encode()
        ).hexdigest()

        database.crear_usuario(
            "admin",
            contrasena_hash,
            "admin"
        )

    empleado = database.obtener_usuario("empleado")

    if empleado is None:
        contrasena_hash = hashlib.sha256(
            "Empleado123".encode()
        ).hexdigest()

        database.crear_usuario(
            "empleado",
            contrasena_hash,
            "empleado"
        )