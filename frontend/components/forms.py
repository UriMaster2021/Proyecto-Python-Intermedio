"""
frontend/components/forms.py
----------------------------
Componentes para INGRESAR datos:
  - BarraBusqueda: Entry + botón "Buscar" que también responde a la tecla Enter.
                   Es la base de la Pauta Desafío (A y B): reemplaza a los desplegables.
  - Formulario:    campos etiquetados generados a partir de una lista (alta/edición).
"""

import tkinter as tk
from tkinter import ttk

from frontend.config import COLORES, FUENTE


class BarraBusqueda(tk.Frame):
    """Entry + botón Buscar. Llama a on_buscar(texto) con el texto ya sin espacios."""

    def __init__(self, parent, etiqueta: str, on_buscar, ancho: int = 30,
                 texto_boton: str = "Buscar"):
        super().__init__(parent, bg=parent.cget("bg"))
        self._on_buscar = on_buscar

        tk.Label(self, text=etiqueta, bg=self.cget("bg"), fg=COLORES["texto"],
                 font=FUENTE).pack(side="left", padx=(0, 8))

        self.entry = ttk.Entry(self, width=ancho, font=FUENTE)
        self.entry.pack(side="left", ipady=3)
        # Tecla Enter = mismo efecto que el botón (lo pide la Pauta Desafío)
        self.entry.bind("<Return>", lambda evento: self._buscar())

        ttk.Button(self, text=texto_boton, style="Primario.TButton",
                   command=self._buscar).pack(side="left", padx=(8, 0))

    def _buscar(self) -> None:
        self._on_buscar(self.texto)

    @property
    def texto(self) -> str:
        return self.entry.get().strip()

    def limpiar(self) -> None:
        self.entry.delete(0, "end")

    def enfocar(self) -> None:
        self.entry.focus_set()


class Formulario(tk.Frame):
    """Formulario generado desde una lista de campos.

    campos = [
        {"clave": "dni", "etiqueta": "DNI"},
        {"clave": "estado", "etiqueta": "Estado", "opciones": ["activo", "inactivo"]},
    ]
    Si un campo tiene "opciones" se usa un Combobox de solo lectura (para valores
    fijos y cortos como el estado; NO para elegir socios o clases).
    """

    def __init__(self, parent, campos: list[dict], ancho: int = 30):
        super().__init__(parent, bg=parent.cget("bg"))
        self._widgets: dict[str, ttk.Entry | ttk.Combobox] = {}

        for fila, campo in enumerate(campos):
            tk.Label(self, text=campo["etiqueta"], bg=self.cget("bg"), fg=COLORES["texto"],
                     font=FUENTE).grid(row=fila, column=0, sticky="w", pady=4, padx=(0, 10))
            if "opciones" in campo:
                widget = ttk.Combobox(self, values=campo["opciones"], state="readonly",
                                      width=ancho - 2, font=FUENTE)
                widget.current(0)
            else:
                widget = ttk.Entry(self, width=ancho, font=FUENTE)
            widget.grid(row=fila, column=1, sticky="we", pady=4)
            self._widgets[campo["clave"]] = widget

    def get_datos(self) -> dict:
        """Devuelve {clave: texto} con espacios recortados. La conversión de tipos
        (ej: precio a float) la hace la vista, que sabe qué significa cada campo."""
        return {clave: w.get().strip() for clave, w in self._widgets.items()}

    def set_datos(self, datos: dict) -> None:
        """Carga valores en los campos (para editar un registro existente)."""
        for clave, widget in self._widgets.items():
            valor = "" if datos.get(clave) is None else str(datos[clave])
            if isinstance(widget, ttk.Combobox):
                widget.set(valor)
            else:
                widget.delete(0, "end")
                widget.insert(0, valor)

    def limpiar(self) -> None:
        for widget in self._widgets.values():
            if isinstance(widget, ttk.Combobox):
                widget.current(0)
            else:
                widget.delete(0, "end")
