"""
frontend/app.py
---------------
MainWindow: ventana principal y ORQUESTADOR del frontend.

  ┌──────────┬──────────────────────────────┐
  │ Sidebar  │  contenedor                   │
  │ (fija)   │  (se monta UNA vista a la vez)│
  └──────────┴──────────────────────────────┘

Al elegir una opción de la barra lateral:
  1. pack_forget() de la vista actual (se oculta, pero NO se destruye),
  2. pack() de la vista nueva,
  3. vista.refresh() para que recargue sus datos desde la API (montaje reactivo).
"""

import tkinter as tk
from tkinter import ttk

from frontend.components.sidebar import Sidebar
from frontend.config import (APP_TAMANIO, APP_TAMANIO_MINIMO, APP_TITULO, COLORES,
                             FUENTE, FUENTE_NEGRITA)
from frontend.services import api_client
from frontend.views.base_view import BaseView
from frontend.views.clases_view import ClasesView
from frontend.views.historial_view import HistorialView
from frontend.views.inscripcion_view import InscripcionView
from frontend.views.socios_view import SociosView

# (clave, texto del botón, clase de la vista) en el orden de la barra lateral
PANTALLAS = [
    ("inscripcion", "Nueva inscripción", InscripcionView),
    ("socios", "Socios", SociosView),
    ("clases", "Clases", ClasesView),
    ("historial", "Historial", HistorialView),
]


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITULO)
        self.geometry(APP_TAMANIO)
        self.minsize(*APP_TAMANIO_MINIMO)
        self.configure(bg=COLORES["fondo"])
        self._configurar_estilos()

        # --- Barra lateral fija (izquierda)
        self.sidebar = Sidebar(self, [(clave, texto) for clave, texto, _ in PANTALLAS],
                               on_select=self.mostrar_vista,
                               on_reconectar=self.verificar_conexion)
        self.sidebar.pack(side="left", fill="y")

        # --- Contenedor donde se monta la vista activa (derecha)
        self.contenedor = tk.Frame(self, bg=COLORES["fondo"])
        self.contenedor.pack(side="right", fill="both", expand=True)

        # Se crean todas las vistas una vez; después solo se muestran/ocultan.
        self.vistas: dict[str, BaseView] = {
            clave: ClaseVista(self.contenedor) for clave, _, ClaseVista in PANTALLAS
        }
        self.vista_actual: BaseView | None = None

        self.verificar_conexion()
        self.mostrar_vista(PANTALLAS[0][0])

    def _configurar_estilos(self) -> None:
        """Estilos de los widgets ttk (botones, tablas, entradas)."""
        estilo = ttk.Style(self)
        estilo.theme_use("clam")  # tema que respeta los colores personalizados
        estilo.configure("TButton", font=FUENTE, padding=(10, 4))
        estilo.configure("Primario.TButton", font=FUENTE_NEGRITA, padding=(12, 4),
                         background=COLORES["primario"], foreground="white")
        estilo.map("Primario.TButton", background=[("active", "#1d4ed8"),
                                                   ("disabled", COLORES["borde"])])
        estilo.configure("Treeview", font=FUENTE, rowheight=26)
        estilo.configure("Treeview.Heading", font=FUENTE_NEGRITA)

    def mostrar_vista(self, clave: str) -> None:
        """Montaje reactivo: desmonta la vista actual, monta la nueva y la refresca."""
        if self.vista_actual is not None:
            self.vista_actual.pack_forget()

        vista = self.vistas[clave]
        vista.pack(fill="both", expand=True)
        vista.refresh()

        self.vista_actual = vista
        self.sidebar.marcar_activo(clave)

    def verificar_conexion(self) -> None:
        self.sidebar.set_conexion(api_client.servidor_disponible())
