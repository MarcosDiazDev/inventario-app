"""Abre solo la pantalla de Movimientos con la base de datos temporal.

Uso (desde la carpeta del proyecto):
    python dev/probar_movimientos.py
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "dev"))

import database_stub  # noqa: E402

sys.modules["database"] = database_stub  # movimientos.py usará la base temporal

import customtkinter as ctk  # noqa: E402

from movimientos import MovimientosFrame  # noqa: E402

database_stub.crear_tablas()
ctk.set_appearance_mode("light")

ventana = ctk.CTk()
ventana.title("Prueba: Movimientos")
ventana.geometry("1000x620")
ventana.grid_columnconfigure(0, weight=1)
ventana.grid_rowconfigure(0, weight=1)

usuario = {"id": 1, "nombre": "admin", "rol": "admin"}
MovimientosFrame(ventana, usuario).grid(row=0, column=0, sticky="nsew")
ventana.mainloop()
