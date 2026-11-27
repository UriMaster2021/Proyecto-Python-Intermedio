"""
frontend/views/base_view.py
---------------------------
Clase base de todas las pantallas. Define el "contrato" que la MainWindow
espera de cada vista:
  - es un Frame que se puede montar/desmontar (pack / pack_forget),
  - construye sus widgets en `construir()`,
  - recarga sus datos en `refresh()` cada vez que se muestra.
"""

import tkinter as tk

from frontend.config import COLORES, FUENTE_TITULO


class BaseView(tk.Frame):
    titulo = "Vista"  # cada subclase lo redefine

    def __init__(self, parent):
        super().__init__(parent, bg=COLORES["fondo"])
        tk.Label(self, text=self.titulo, bg=COLORES["fondo"], fg=COLORES["texto"],
                 font=FUENTE_TITULO, anchor="w").pack(fill="x", padx=28, pady=(14, 8))

        # Las subclases agregan sus widgets dentro de self.contenido
        self.contenido = tk.Frame(self, bg=COLORES["fondo"])
        self.contenido.pack(fill="both", expand=True, padx=28, pady=(0, 16))
        self.construir()

    def construir(self) -> None:
        """Crea los widgets de la pantalla (una sola vez)."""

    def refresh(self) -> None:
        """Recarga los datos desde la API. La MainWindow lo llama al mostrar la vista."""
