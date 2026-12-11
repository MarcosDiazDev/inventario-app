#Argelis Ramirez 2025-1899
import hashlib
# Agregado por marcos

from tkinter import ttk, messagebox
import secrets
import string

import customtkinter as ctk
import database

# Agregado por marcos
def hashear(contrasena):
    return hashlib.sha256(contrasena.encode()).hexdigest()


# Modificado por marcos: antes estaba definida dos veces; ahora hay una sola y crea admin y empleado
def crear_administrador_inicial():
    # Crea los usuarios de prueba la primera vez que se abre la app.
    database.crear_tablas()

    if database.obtener_usuario("admin") is None:
        database.crear_usuario("admin", hashear("Admin123"), "admin")

    if database.obtener_usuario("empleado") is None:
        database.crear_usuario("empleado", hashear("Empleado123"), "empleado")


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
        self.contrasena.pack(pady=(15, 0))

# Agregado por Argelis Ramirez
        self.boton_olvidar = ctk.CTkButton(
    self,
    text="¿Olvidaste tu contraseña?",
    command=self.olvidar_contrasena,
    fg_color="transparent",
    text_color="#24566B",
    hover_color="#E2E8F0",
    font=("Arial", 12, "underline"),
    height=20
)
        self.boton_olvidar.pack(pady=(0, 0))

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

        # Agregado por Argelis Ramirez:
# Informa al empleado cómo recuperar su contraseña.
    def olvidar_contrasena(self):
         messagebox.showinfo(
        "¿Olvidaste tu contraseña?",
        "Comunícate con el administrador de tu negocio "
        "para solicitar el restablecimiento de tu contraseña."
    )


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

        contrasena_hash = hashear(contrasena)

        if contrasena_hash != usuario["contrasena_hash"]:
            self.mensaje.configure(
                text="Usuario o contraseña incorrectos."
            )
            return

        # Agregado por Argelis Ramirez:
        # Se preparan los datos del usuario para enviarlos a main.py.
        datos_usuario = {
            "id": usuario["id"],
            "nombre": usuario["nombre"],
            "rol": usuario["rol"],
            "debe_cambiar_contrasena": usuario["debe_cambiar_contrasena"]
        }

        self.mensaje.configure(
            text="Inicio de sesión exitoso.",
            text_color="green"
        )

        self.on_login(datos_usuario)


# Agregado por marcos: todo lo que sigue es la pantalla de administración de usuarios
# ---------------------------------------------------------------------------
# Pantalla de administración de usuarios (solo admin)
# ---------------------------------------------------------------------------
FONDO = "#CFE3EC"
LATERAL = "#24566B"
PANEL = "#F4F9FC"
TEXTO = "#1F4254"
TEXTO_SUAVE = "#3D6173"
BORDE = "#A9CBD8"


# Agregado por marcos
class UsuariosFrame(ctk.CTkFrame):
    def __init__(self, parent, usuario):
        super().__init__(parent, fg_color=FONDO)
        self.usuario = usuario

        vista = ctk.CTkFrame(self, fg_color="transparent")
        vista.pack(fill="both", expand=True, padx=20, pady=20)

        encabezado = ctk.CTkFrame(vista, fg_color=PANEL, corner_radius=14)
        encabezado.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(
            encabezado, text="Usuarios", font=ctk.CTkFont(size=22, weight="bold"), text_color=TEXTO
        ).pack(anchor="w", padx=20, pady=(14, 0))
        ctk.CTkLabel(
            encabezado, text="Crea cuentas para los empleados y administradores del negocio",
            font=ctk.CTkFont(size=13), text_color=TEXTO_SUAVE,
        ).pack(anchor="w", padx=20, pady=(0, 14))

        cuerpo = ctk.CTkFrame(vista, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True)
        cuerpo.grid_columnconfigure(0, weight=1, uniform="col")
        cuerpo.grid_columnconfigure(1, weight=1, uniform="col")
        cuerpo.grid_rowconfigure(0, weight=1)

        # Formulario
        form = ctk.CTkFrame(cuerpo, fg_color=PANEL, corner_radius=14)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(
            form, text="Nuevo usuario", font=ctk.CTkFont(size=16, weight="bold"), text_color=TEXTO
        ).pack(anchor="w", padx=20, pady=(16, 8))

        self.entrada_nombre = self._campo(form, "Nombre de usuario", "Ej. maria")
        self.entrada_clave = self._campo(form, "Contraseña", "Mínimo 6 caracteres", oculto=True)
        self.entrada_confirmar = self._campo(form, "Confirmar contraseña", "Repite la contraseña", oculto=True)

        ctk.CTkLabel(
            form, text="Rol", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXTO_SUAVE
        ).pack(anchor="w", padx=20, pady=(8, 0))
        self.menu_rol = ctk.CTkOptionMenu(
            form, values=["empleado", "admin"], height=38, corner_radius=12,
            fg_color="white", button_color=BORDE, button_hover_color=BORDE, text_color=TEXTO,
        )
        self.menu_rol.pack(anchor="w", padx=20, pady=(4, 0))

        self.mensaje = ctk.CTkLabel(
            form, text="", font=ctk.CTkFont(size=13), wraplength=300, justify="left"
        )
        self.mensaje.pack(anchor="w", padx=20, pady=(10, 0))
        ctk.CTkButton(
            form, text="Crear usuario", command=self.crear, fg_color=LATERAL, hover_color="#1B4455",
            text_color="white", corner_radius=22, height=40,
        ).pack(anchor="w", padx=20, pady=(10, 20))

        # Lista
        lista = ctk.CTkFrame(cuerpo, fg_color=PANEL, corner_radius=14)
        lista.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        lista.grid_columnconfigure(0, weight=1)
        lista.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            lista, text="Usuarios registrados", font=ctk.CTkFont(size=16, weight="bold"), text_color=TEXTO
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(16, 8))
        self.tabla = ttk.Treeview(lista, columns=("id", "nombre", "rol"), show="headings", height=10)
        for clave, titulo, ancho in (("id", "ID", 50), ("nombre", "Usuario", 180), ("rol", "Rol", 100)):
            self.tabla.heading(clave, text=titulo)
            self.tabla.column(clave, width=ancho, anchor="w")
        scroll = ttk.Scrollbar(lista, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=scroll.set)
        self.tabla.grid(row=1, column=0, sticky="nsew", padx=(20, 0), pady=(0, 16))
        scroll.grid(row=1, column=1, sticky="ns", padx=(0, 20), pady=(0, 16))
        self.boton_restaurar = ctk.CTkButton(
            lista,
            text="Restablecer contraseña",
            command=self.restablecer_contrasena,
            fg_color=LATERAL,
            hover_color="#1B4455",
            text_color="white",
            corner_radius=22,
            height=40
        )
        self.boton_restaurar.grid(
            row=2, column=0, columnspan=2, padx=20, pady=(0, 16), sticky="ew"
        )

        self.cargar_lista()

    def _campo(self, parent, etiqueta, ayuda, oculto=False):
        ctk.CTkLabel(
            parent, text=etiqueta, font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXTO_SUAVE
        ).pack(anchor="w", padx=20, pady=(8, 0))
        entrada = ctk.CTkEntry(
            parent, placeholder_text=ayuda, height=38, corner_radius=12,
            border_color=BORDE, fg_color="white", text_color=TEXTO, show="*" if oculto else "",
        )
        entrada.pack(fill="x", padx=20, pady=(4, 0))
        return entrada

    def cargar_lista(self):
        self.tabla.delete(*self.tabla.get_children())
        for u in database.listar_usuarios():
            self.tabla.insert("", "end", values=(u["id"], u["nombre"], u["rol"]))

    def _mostrar(self, texto, error=True):
        self.mensaje.configure(text=texto, text_color="#8C2D15" if error else "#1B6149")

    def crear(self):
        if self.usuario.get("rol") != "admin":
            self._mostrar("Solo un administrador puede crear usuarios.")
            return

        nombre = self.entrada_nombre.get().strip()
        clave = self.entrada_clave.get()
        confirmar = self.entrada_confirmar.get()
        rol = self.menu_rol.get()

        if len(nombre) < 3:
            self._mostrar("El nombre debe tener al menos 3 caracteres.")
            return
        if " " in nombre:
            self._mostrar("El nombre de usuario no puede tener espacios.")
            return
        if len(clave) < 6:
            self._mostrar("La contraseña debe tener al menos 6 caracteres.")
            return
        if clave != confirmar:
            self._mostrar("Las contraseñas no coinciden.")
            return
        if nombre.lower() in {u["nombre"].lower() for u in database.listar_usuarios()}:
            self._mostrar("Ese usuario ya existe.")
            return

        try:
            database.crear_usuario(nombre, hashear(clave), rol)
        except Exception:
            self._mostrar("No se pudo crear el usuario. Intenta de nuevo.")
            return

        for entrada in (self.entrada_nombre, self.entrada_clave, self.entrada_confirmar):
            entrada.delete(0, "end")
        self._mostrar(f"Usuario «{nombre}» creado como {rol}.", error=False)
        self.cargar_lista()


    # Agregado por Argelis Ramirez:
    # Permite al administrador restablecer la contraseña de un empleado.
    def restablecer_contrasena(self):
        if self.usuario.get("rol") != "admin":
            self._mostrar("Solo un administrador puede realizar esta acción.")
            return

        seleccion = self.tabla.selection()

        if not seleccion:
            self._mostrar("Selecciona un empleado de la lista.")
            return

        datos = self.tabla.item(seleccion[0], "values")
        usuario_id = int(datos[0])
        nombre = datos[1]
        rol = datos[2]

        if rol != "empleado":
            self._mostrar("Solo puedes restablecer contraseñas de empleados.")
            return

        caracteres = string.ascii_letters + string.digits
        temporal = ''.join(
            secrets.choice(caracteres) for _ in range(10)
        )

        actualizado = database.cambiar_contrasena(
            usuario_id,
            hashear(temporal),
            1
        )

        if actualizado:
            messagebox.showinfo(
                "Contraseña restablecida",
                f"Usuario: {nombre}\n\n"
                f"Contraseña temporal: {temporal}\n\n"
                "Entrégale esta contraseña al empleado. "
                "Deberá cambiarla al iniciar sesión."
            )

            self._mostrar(
                "Contraseña restablecida correctamente.",
                error=False
            )
        else:
            self._mostrar("No se pudo restablecer la contraseña.")


class CambioContrasenaFrame(ctk.CTkFrame):

    def __init__(self, parent, usuario, on_login):
        super().__init__(parent, fg_color=FONDO)

        self.usuario = usuario
        self.on_login = on_login

        panel = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=14)
        panel.pack(expand=True, padx=30, pady=30)

        ctk.CTkLabel(
            panel,
            text="Cambiar contraseña",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=TEXTO
        ).pack(padx=30, pady=(25, 10))

        ctk.CTkLabel(
            panel,
            text="Debes crear una nueva contraseña para continuar.",
            text_color=TEXTO_SUAVE
        ).pack(padx=25, pady=10)

        self.clave = ctk.CTkEntry(
            panel,
            placeholder_text="Nueva contraseña",
            show="*",
            width=280
        )
        self.clave.pack(padx=25, pady=10)

        self.confirmar = ctk.CTkEntry(
            panel,
            placeholder_text="Confirmar contraseña",
            show="*",
            width=280
        )
        self.confirmar.pack(padx=25, pady=10)

        self.mensaje = ctk.CTkLabel(panel, text="")
        self.mensaje.pack(pady=10)

        ctk.CTkButton(
            panel,
            text="Guardar nueva contraseña",
            command=self.guardar,
            width=280,
            height=40
        ).pack(padx=25, pady=(5, 25))

    def guardar(self):
        nueva = self.clave.get()
        confirmar = self.confirmar.get()

        if len(nueva) < 6:
            self.mensaje.configure(
                text="La contraseña debe tener al menos 6 caracteres.",
                text_color="red"
            )
            return

        if nueva != confirmar:
            self.mensaje.configure(
                text="Las contraseñas no coinciden.",
                text_color="red"
            )
            return

        actualizado = database.cambiar_contrasena(
            self.usuario["id"],
            hashear(nueva),
            0
        )

        if actualizado:
            self.usuario["debe_cambiar_contrasena"] = 0

            messagebox.showinfo(
                "Contraseña actualizada",
                "Tu contraseña se cambió correctamente."
            )

            self.on_login(self.usuario)
        else:
            self.mensaje.configure(
                text="No se pudo actualizar la contraseña.",
                text_color="red"
            )

