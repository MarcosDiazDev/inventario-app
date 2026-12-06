import flet as ft

#Colores
FONDO = "#CFE3EC"
LATERAL = "#24566B"
PANEL = "#F4F9FC"
TEXTO = "#1F4254"
TEXTO_SUAVE = "#3D6173"
BORDE = "#A9CBD8"

#Datos
categorias = ["Periféricos", "Cables", "Audio", "Pantallas", "Almacenamiento"]

productos = [
    {"nombre": "Teclado USB", "sku": "TEC-001", "categoria": "Periféricos", "stock": 42, "minimo": 10, "precio": 18.00, "costo": 11.00, "descripcion": ""},
    {"nombre": "Mouse inalámbrico", "sku": "MOU-014", "categoria": "Periféricos", "stock": 9, "minimo": 10, "precio": 12.50, "costo": 8.20, "descripcion": ""},
    {"nombre": "Cable HDMI 2 m", "sku": "CAB-102", "categoria": "Cables", "stock": 0, "minimo": 5, "precio": 6.75, "costo": 3.10, "descripcion": ""},
    {"nombre": "Audífonos con micrófono", "sku": "AUD-033", "categoria": "Audio", "stock": 27, "minimo": 10, "precio": 24.00, "costo": 15.00, "descripcion": ""},
    {"nombre": "Monitor 24 pulgadas", "sku": "MON-007", "categoria": "Pantallas", "stock": 5, "minimo": 8, "precio": 145.00, "costo": 110.00, "descripcion": ""},
    {"nombre": "Webcam HD", "sku": "WEB-021", "categoria": "Periféricos", "stock": 31, "minimo": 10, "precio": 29.90, "costo": 18.50, "descripcion": ""},
    {"nombre": "Disco SSD 500 GB", "sku": "DIS-050", "categoria": "Almacenamiento", "stock": 0, "minimo": 5, "precio": 52.00, "costo": 38.00, "descripcion": ""},
]

filtros = {"texto": "", "categoria": "Todas las categorías", "estado": "Todos los estados"}


#Funciones auxiliares
def calcular_estado(stock, minimo):
    if stock == 0:
        return "Agotado"
    if stock <= minimo:
        return "Stock bajo"
    return "En stock"


def colores_estado(estado):
    if estado == "En stock":
        return "#DFF1EA", "#1B6149"
    if estado == "Stock bajo":
        return "#FDECD8", "#80440C"
    if estado == "Agotado":
        return "#F9DCD3", "#8C2D15"
    return "#E3EEF3", "#1F4A5D"


def crear_insignia(estado):
    fondo, letra = colores_estado(estado)
    return ft.Container(
        content=ft.Text(estado, size=12, weight=ft.FontWeight.BOLD, color=letra),
        bgcolor=fondo,
        border_radius=12,
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
    )


def crear_panel(contenido):
    return ft.Container(
        content=contenido,
        bgcolor=PANEL,
        border_radius=14,
        padding=20,
    )


def estilo_boton_principal():
    return ft.ButtonStyle(
        bgcolor=LATERAL,
        color="white",
        shape=ft.RoundedRectangleBorder(radius=22),
        padding=ft.Padding.symmetric(horizontal=22, vertical=14),
    )


def estilo_boton_secundario():
    return ft.ButtonStyle(
        bgcolor="white",
        color=TEXTO,
        side=ft.BorderSide(1, BORDE),
        shape=ft.RoundedRectangleBorder(radius=22),
        padding=ft.Padding.symmetric(horizontal=20, vertical=14),
    )


def crear_campo(etiqueta, valor="", ayuda=""):
    return ft.TextField(
        label=etiqueta,
        value=valor,
        hint_text=ayuda,
        border_radius=12,
        border_color=BORDE,
        bgcolor="white",
        color=TEXTO,
        expand=True,
    )


def main(page):
    page.title = "Inventory Management"
    page.padding = 0
    page.bgcolor = FONDO
    page.window.width = 1280
    page.window.height = 780

    contenido = ft.Container(expand=True, padding=20)

    def aviso(mensaje):
        page.show_dialog(ft.SnackBar(content=ft.Text(mensaje)))

    def cerrar_dialogo(e):
        page.pop_dialog()

    #Menu lateral
    def crear_item_menu(texto, icono, activo):
        if activo:
            fondo = FONDO
            color = LATERAL
            peso = ft.FontWeight.BOLD
        else:
            fondo = None
            color = "white"
            peso = ft.FontWeight.NORMAL

        def al_hacer_clic(e):
            if texto == "Productos":
                mostrar_productos()
            else:
                aviso("La sección " + texto + " todavía no está hecha")

        return ft.Container(
            content=ft.Row(
                [ft.Icon(icono, color=color, size=18), ft.Text(texto, color=color, weight=peso)],
                spacing=10,
            ),
            bgcolor=fondo,
            border_radius=ft.BorderRadius.only(top_left=24, bottom_left=24),
            padding=ft.Padding.symmetric(horizontal=16, vertical=12),
            on_click=al_hacer_clic,
            ink=True,
        )

    menu_lateral = ft.Container(
        width=210,
        bgcolor=LATERAL,
        padding=ft.Padding(left=14, top=28, right=0, bottom=20),
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.CircleAvatar(
                                content=ft.Text("A", size=24, weight=ft.FontWeight.BOLD, color=LATERAL),
                                bgcolor=FONDO,
                                radius=32,
                            ),
                            ft.Text("Administrador", color="white", weight=ft.FontWeight.BOLD),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=8,
                    ),
                    alignment=ft.Alignment.CENTER,
                    padding=ft.Padding(left=0, top=0, right=14, bottom=24),
                ),
                crear_item_menu("Dashboard", ft.Icons.DASHBOARD_OUTLINED, False),
                crear_item_menu("Productos", ft.Icons.INVENTORY_2_OUTLINED, True),
                crear_item_menu("Orders", ft.Icons.SHOPPING_CART_OUTLINED, False),
                crear_item_menu("Purchase", ft.Icons.LOCAL_SHIPPING_OUTLINED, False),
                crear_item_menu("Reporting", ft.Icons.BAR_CHART, False),
                crear_item_menu("Support", ft.Icons.HEADSET_MIC_OUTLINED, False),
                crear_item_menu("Settings", ft.Icons.SETTINGS_OUTLINED, False),
            ],
            spacing=6,
        ),
    )

    #Pantalla de productos
    def mostrar_productos():
        etiqueta_total = ft.Text(size=22, weight=ft.FontWeight.BOLD, color=TEXTO)
        etiqueta_stock = ft.Text(size=22, weight=ft.FontWeight.BOLD, color=TEXTO)
        etiqueta_bajo = ft.Text(size=22, weight=ft.FontWeight.BOLD, color=TEXTO)
        etiqueta_agotado = ft.Text(size=22, weight=ft.FontWeight.BOLD, color=TEXTO)
        etiqueta_conteo = ft.Text(size=13, color=TEXTO_SUAVE)

        tabla = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("")),
                ft.DataColumn(ft.Text("Producto", weight=ft.FontWeight.BOLD, color=TEXTO_SUAVE)),
                ft.DataColumn(ft.Text("SKU", weight=ft.FontWeight.BOLD, color=TEXTO_SUAVE)),
                ft.DataColumn(ft.Text("Categoría", weight=ft.FontWeight.BOLD, color=TEXTO_SUAVE)),
                ft.DataColumn(ft.Text("Stock", weight=ft.FontWeight.BOLD, color=TEXTO_SUAVE), numeric=True),
                ft.DataColumn(ft.Text("Precio", weight=ft.FontWeight.BOLD, color=TEXTO_SUAVE), numeric=True),
                ft.DataColumn(ft.Text("Estado", weight=ft.FontWeight.BOLD, color=TEXTO_SUAVE)),
                ft.DataColumn(ft.Text("Acciones", weight=ft.FontWeight.BOLD, color=TEXTO_SUAVE)),
            ],
            rows=[],
            heading_row_color=PANEL,
            divider_thickness=1,
            data_row_min_height=56,
            column_spacing=28,
        )

        def pedir_borrar(producto):
            def confirmar(e):
                productos.remove(producto)
                page.pop_dialog()
                actualizar_tabla()
                aviso("Producto eliminado")

            page.show_dialog(
                ft.AlertDialog(
                    title=ft.Text("Eliminar producto"),
                    content=ft.Text("¿Seguro que quieres eliminar " + producto["nombre"] + "?"),
                    actions=[
                        ft.TextButton("Cancelar", on_click=cerrar_dialogo),
                        ft.TextButton("Eliminar", on_click=confirmar),
                    ],
                )
            )

        def crear_fila(producto):
            estado = calcular_estado(producto["stock"], producto["minimo"])

            def editar(e):
                mostrar_formulario(producto)

            def borrar(e):
                pedir_borrar(producto)

            miniatura = ft.Container(
                content=ft.Text(producto["nombre"][0], weight=ft.FontWeight.BOLD, color=LATERAL),
                width=36,
                height=36,
                bgcolor=FONDO,
                border_radius=10,
                alignment=ft.Alignment.CENTER,
            )

            return ft.DataRow(
                cells=[
                    ft.DataCell(miniatura),
                    ft.DataCell(ft.Text(producto["nombre"], weight=ft.FontWeight.BOLD, color=TEXTO)),
                    ft.DataCell(ft.Text(producto["sku"], color=TEXTO)),
                    ft.DataCell(ft.Text(producto["categoria"], color=TEXTO)),
                    ft.DataCell(ft.Text(str(producto["stock"]), color=TEXTO)),
                    ft.DataCell(ft.Text("$" + format(producto["precio"], ".2f"), color=TEXTO)),
                    ft.DataCell(crear_insignia(estado)),
                    ft.DataCell(
                        ft.Row(
                            [
                                ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Editar", icon_color=LATERAL, on_click=editar),
                                ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Eliminar", icon_color="#8C2D15", on_click=borrar),
                            ],
                            spacing=0,
                        )
                    ),
                ]
            )

        def actualizar_tabla():
            filas = []
            for producto in productos:
                estado = calcular_estado(producto["stock"], producto["minimo"])
                texto = filtros["texto"].lower()
                if texto != "" and texto not in producto["nombre"].lower() and texto not in producto["sku"].lower():
                    continue
                if filtros["categoria"] != "Todas las categorías" and producto["categoria"] != filtros["categoria"]:
                    continue
                if filtros["estado"] != "Todos los estados" and estado != filtros["estado"]:
                    continue
                filas.append(crear_fila(producto))
            tabla.rows = filas

            total = len(productos)
            en_stock = 0
            bajo = 0
            agotado = 0
            for producto in productos:
                estado = calcular_estado(producto["stock"], producto["minimo"])
                if estado == "En stock":
                    en_stock = en_stock + 1
                elif estado == "Stock bajo":
                    bajo = bajo + 1
                else:
                    agotado = agotado + 1
            etiqueta_total.value = str(total)
            etiqueta_stock.value = str(en_stock)
            etiqueta_bajo.value = str(bajo)
            etiqueta_agotado.value = str(agotado)
            etiqueta_conteo.value = "Mostrando " + str(len(filas)) + " de " + str(total)
            page.update()

        def al_buscar(e):
            filtros["texto"] = e.control.value
            actualizar_tabla()

        def al_cambiar_categoria(e):
            filtros["categoria"] = e.control.value
            actualizar_tabla()

        def al_cambiar_estado(e):
            filtros["estado"] = e.control.value
            actualizar_tabla()

        def nuevo(e):
            mostrar_formulario(None)

        def crear_tarjeta(etiqueta_numero, titulo, icono, color_fondo):
            return ft.Container(
                content=ft.Row(
                    [
                        ft.Container(
                            content=ft.Icon(icono, color=LATERAL, size=20),
                            width=40,
                            height=40,
                            bgcolor=color_fondo,
                            border_radius=10,
                            alignment=ft.Alignment.CENTER,
                        ),
                        ft.Column([etiqueta_numero, ft.Text(titulo, size=13, color=TEXTO_SUAVE)], spacing=0),
                    ],
                    spacing=12,
                ),
                bgcolor=PANEL,
                border=ft.Border.all(1, BORDE),
                border_radius=14,
                padding=ft.Padding.symmetric(horizontal=16, vertical=14),
                expand=True,
            )

        encabezado = crear_panel(
            ft.Row(
                [
                    ft.Text("Productos", size=22, weight=ft.FontWeight.BOLD, color=TEXTO, expand=True),
                    ft.TextField(
                        hint_text="Buscar producto",
                        prefix_icon=ft.Icons.SEARCH,
                        width=260,
                        height=44,
                        border_radius=22,
                        border_color=BORDE,
                        bgcolor="white",
                        color=TEXTO,
                        content_padding=ft.Padding.symmetric(horizontal=16, vertical=0),
                        on_change=al_buscar,
                    ),
                ]
            )
        )

        tarjetas = ft.Row(
            [
                crear_tarjeta(etiqueta_total, "Total productos", ft.Icons.INVENTORY_2_OUTLINED, "#DFF1EA"),
                crear_tarjeta(etiqueta_stock, "En stock", ft.Icons.CHECK_CIRCLE_OUTLINE, "#DFF1EA"),
                crear_tarjeta(etiqueta_bajo, "Stock bajo", ft.Icons.TRENDING_DOWN, "#FDECD8"),
                crear_tarjeta(etiqueta_agotado, "Agotados", ft.Icons.REMOVE_SHOPPING_CART_OUTLINED, "#F9DCD3"),
            ],
            spacing=14,
        )

        opciones_categoria = [ft.DropdownOption(key="Todas las categorías", text="Todas las categorías")]
        for categoria in categorias:
            opciones_categoria.append(ft.DropdownOption(key=categoria, text=categoria))

        opciones_estado = []
        for estado in ["Todos los estados", "En stock", "Stock bajo", "Agotado"]:
            opciones_estado.append(ft.DropdownOption(key=estado, text=estado))

        panel_tabla = crear_panel(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Dropdown(
                                options=opciones_categoria,
                                value=filtros["categoria"],
                                width=220,
                                border_radius=20,
                                border_color=BORDE,
                                bgcolor="white",
                                on_select=al_cambiar_categoria,
                            ),
                            ft.Dropdown(
                                options=opciones_estado,
                                value=filtros["estado"],
                                width=200,
                                border_radius=20,
                                border_color=BORDE,
                                bgcolor="white",
                                on_select=al_cambiar_estado,
                            ),
                            ft.Container(expand=True),
                            ft.FilledButton(content="+ Nuevo producto", style=estilo_boton_principal(), on_click=nuevo),
                        ]
                    ),
                    ft.Row([tabla], scroll=ft.ScrollMode.AUTO),
                    etiqueta_conteo,
                ],
                spacing=14,
            )
        )

        contenido.content = ft.Column([encabezado, tarjetas, panel_tabla], spacing=16, scroll=ft.ScrollMode.AUTO)
        actualizar_tabla()

    #Formulario de producto
    def mostrar_formulario(producto):
        editando = producto is not None

        if editando:
            titulo = "Editar producto"
            nombre = crear_campo("Nombre del producto", producto["nombre"])
            sku = crear_campo("SKU", producto["sku"])
            precio = crear_campo("Precio de venta", format(producto["precio"], ".2f"))
            costo = crear_campo("Costo", format(producto["costo"], ".2f"))
            stock = crear_campo("Stock actual", str(producto["stock"]))
            minimo = crear_campo("Stock mínimo", str(producto["minimo"]))
            descripcion = crear_campo("Descripción (opcional)", producto["descripcion"])
            valor_categoria = producto["categoria"]
            letra = producto["nombre"][0]
        else:
            titulo = "Nuevo producto"
            nombre = crear_campo("Nombre del producto", "", "Ej. Teclado USB")
            sku = crear_campo("SKU", "", "Ej. TEC-001")
            precio = crear_campo("Precio de venta", "", "0.00")
            costo = crear_campo("Costo", "", "0.00")
            stock = crear_campo("Stock actual", "", "0")
            minimo = crear_campo("Stock mínimo", "", "0")
            descripcion = crear_campo("Descripción (opcional)", "", "Detalles del producto")
            valor_categoria = None
            letra = "?"

        descripcion.multiline = True
        descripcion.min_lines = 3

        opciones = []
        for categoria in categorias:
            opciones.append(ft.DropdownOption(key=categoria, text=categoria))
        categoria_campo = ft.Dropdown(
            label="Categoría",
            options=opciones,
            value=valor_categoria,
            border_radius=12,
            border_color=BORDE,
            bgcolor="white",
            expand=True,
        )

        insignia = ft.Container()

        def actualizar_insignia(e=None):
            try:
                estado = calcular_estado(int(stock.value), int(minimo.value))
            except ValueError:
                estado = "Se calcula al guardar"
            fondo, letra_color = colores_estado(estado)
            insignia.content = ft.Text(estado, size=12, weight=ft.FontWeight.BOLD, color=letra_color)
            insignia.bgcolor = fondo
            insignia.border_radius = 12
            insignia.padding = ft.Padding.symmetric(horizontal=10, vertical=4)
            if e is not None:
                page.update()

        stock.on_change = actualizar_insignia
        minimo.on_change = actualizar_insignia
        actualizar_insignia()

        def volver(e):
            mostrar_productos()

        def validar():
            correcto = True
            for campo in [nombre, sku, precio, costo, stock, minimo]:
                campo.error_text = None

            if nombre.value.strip() == "":
                nombre.error_text = "Escribe el nombre"
                correcto = False

            if sku.value.strip() == "":
                sku.error_text = "Escribe el SKU"
                correcto = False
            else:
                for otro in productos:
                    if otro is not producto and otro["sku"].lower() == sku.value.strip().lower():
                        sku.error_text = "Ese SKU ya existe"
                        correcto = False

            if categoria_campo.value is None:
                categoria_campo.error_text = "Elige una categoría"
                correcto = False
            else:
                categoria_campo.error_text = None

            try:
                if float(precio.value.replace(",", ".")) < 0:
                    precio.error_text = "No puede ser negativo"
                    correcto = False
            except ValueError:
                precio.error_text = "Escribe un número"
                correcto = False

            try:
                if float(costo.value.replace(",", ".")) < 0:
                    costo.error_text = "No puede ser negativo"
                    correcto = False
            except ValueError:
                costo.error_text = "Escribe un número"
                correcto = False

            try:
                if int(stock.value) < 0:
                    stock.error_text = "No puede ser negativo"
                    correcto = False
            except ValueError:
                stock.error_text = "Escribe un número entero"
                correcto = False

            try:
                if int(minimo.value) < 0:
                    minimo.error_text = "No puede ser negativo"
                    correcto = False
            except ValueError:
                minimo.error_text = "Escribe un número entero"
                correcto = False

            return correcto

        def guardar(agregar_otro):
            if not validar():
                page.update()
                return

            datos = {
                "nombre": nombre.value.strip(),
                "sku": sku.value.strip(),
                "categoria": categoria_campo.value,
                "stock": int(stock.value),
                "minimo": int(minimo.value),
                "precio": float(precio.value.replace(",", ".")),
                "costo": float(costo.value.replace(",", ".")),
                "descripcion": descripcion.value,
            }

            if editando:
                producto.update(datos)
            else:
                productos.append(datos)

            if datos["costo"] > datos["precio"]:
                aviso("Producto guardado, pero el costo es mayor que el precio")
            else:
                aviso("Producto guardado")

            if agregar_otro:
                mostrar_formulario(None)
            else:
                mostrar_productos()

        def al_guardar(e):
            guardar(False)

        def al_guardar_y_agregar(e):
            guardar(True)

        def pedir_borrar(e):
            def confirmar(e):
                productos.remove(producto)
                page.pop_dialog()
                mostrar_productos()
                aviso("Producto eliminado")

            page.show_dialog(
                ft.AlertDialog(
                    title=ft.Text("Eliminar producto"),
                    content=ft.Text("¿Seguro que quieres eliminar " + producto["nombre"] + "?"),
                    actions=[
                        ft.TextButton("Cancelar", on_click=cerrar_dialogo),
                        ft.TextButton("Eliminar", on_click=confirmar),
                    ],
                )
            )

        def subir_imagen(e):
            aviso("Subir imagen todavía no está hecho")

        encabezado = crear_panel(
            ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text("Productos / " + titulo, size=13, color=TEXTO_SUAVE),
                            ft.Text(titulo, size=22, weight=ft.FontWeight.BOLD, color=TEXTO),
                        ],
                        spacing=0,
                        expand=True,
                    ),
                    ft.FilledButton(content="← Volver a productos", style=estilo_boton_secundario(), on_click=volver),
                ]
            )
        )

        panel_datos = crear_panel(
            ft.Column(
                [
                    ft.Text("Información general", size=16, weight=ft.FontWeight.BOLD, color=TEXTO),
                    ft.Row([nombre, sku], spacing=14),
                    ft.Row([categoria_campo, precio], spacing=14),
                    ft.Row([costo, stock], spacing=14),
                    ft.Row([minimo, ft.Container(expand=True)], spacing=14),
                    descripcion,
                ],
                spacing=14,
            )
        )

        panel_imagen = crear_panel(
            ft.Column(
                [
                    ft.Text("Imagen del producto", size=16, weight=ft.FontWeight.BOLD, color=TEXTO),
                    ft.Container(
                        content=ft.Column(
                            [
                                ft.Container(
                                    content=ft.Text(letra, size=40, weight=ft.FontWeight.BOLD, color=LATERAL),
                                    width=110,
                                    height=110,
                                    bgcolor=FONDO,
                                    border_radius=16,
                                    alignment=ft.Alignment.CENTER,
                                ),
                                ft.FilledButton(
                                    content="Cambiar imagen" if editando else "Subir imagen",
                                    style=estilo_boton_secundario(),
                                    on_click=subir_imagen,
                                ),
                            ],
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=12,
                        ),
                        bgcolor="white",
                        border=ft.Border.all(1, BORDE),
                        border_radius=12,
                        padding=20,
                        alignment=ft.Alignment.CENTER,
                    ),
                ],
                spacing=12,
            )
        )

        panel_estado = crear_panel(
            ft.Column(
                [
                    ft.Text("Estado", size=16, weight=ft.FontWeight.BOLD, color=TEXTO),
                    insignia,
                    ft.Text("Se calcula comparando el stock actual con el stock mínimo.", size=13, color=TEXTO_SUAVE),
                ],
                spacing=10,
            )
        )

        if editando:
            boton_izquierdo = ft.FilledButton(
                content="Eliminar producto",
                style=ft.ButtonStyle(
                    bgcolor="white",
                    color="#8C2D15",
                    side=ft.BorderSide(1, "#D9A595"),
                    shape=ft.RoundedRectangleBorder(radius=22),
                    padding=ft.Padding.symmetric(horizontal=20, vertical=14),
                ),
                on_click=pedir_borrar,
            )
            botones_derecha = [
                ft.FilledButton(content="Cancelar", style=estilo_boton_secundario(), on_click=volver),
                ft.FilledButton(content="Guardar cambios", style=estilo_boton_principal(), on_click=al_guardar),
            ]
        else:
            boton_izquierdo = ft.Container()
            botones_derecha = [
                ft.FilledButton(content="Cancelar", style=estilo_boton_secundario(), on_click=volver),
                ft.FilledButton(content="Guardar y agregar otro", style=estilo_boton_secundario(), on_click=al_guardar_y_agregar),
                ft.FilledButton(content="Guardar producto", style=estilo_boton_principal(), on_click=al_guardar),
            ]

        barra_botones = crear_panel(
            ft.Row(
                [boton_izquierdo, ft.Row(botones_derecha, spacing=10)],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            )
        )

        cuerpo = ft.Row(
            [
                ft.Container(content=panel_datos, expand=2),
                ft.Container(content=ft.Column([panel_imagen, panel_estado], spacing=16), expand=1),
            ],
            spacing=16,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )

        contenido.content = ft.Column([encabezado, cuerpo, barra_botones], spacing=16, scroll=ft.ScrollMode.AUTO)
        page.update()

    #Inicio
    page.add(ft.Row([menu_lateral, contenido], expand=True, spacing=0))
    mostrar_productos()


ft.run(main)