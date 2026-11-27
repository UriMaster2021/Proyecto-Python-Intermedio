"""
frontend/components/cards.py
----------------------------
Componentes para MOSTRAR información:
  - Card:          recuadro blanco con título (contenedor genérico).
  - InfoCard:      Card que muestra pares "Etiqueta: valor" (ej: el socio fijado).
  - MensajeLabel:  texto de estado con color (✓ verde, ⚠ rojo/naranja).
  - Tabla:         listado con columnas (ttk.Treeview) y barra de scroll.
  - formato_moneda: helper para mostrar precios ($ 3.500,00).
  - describir_clase: helper para mostrar una clase con su horario.
"""

import tkinter as tk
from tkinter import ttk

from frontend.config import COLORES, FUENTE, FUENTE_NEGRITA, FUENTE_SUBTITULO


def formato_moneda(valor: float) -> str:
    """3500.0 -> '$ 3.500,00' (formato argentino)."""
    texto = f"{valor:,.2f}"                       # '3,500.00' (formato inglés)
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"$ {texto}"


def describir_clase(clase: dict) -> str:
    """{'nombre': 'Spinning', 'dia': 'Lunes', 'hora': '19:00'} -> 'Spinning (Lunes 19:00)'."""
    return f"{clase['nombre']} ({clase['dia']} {clase['hora']})"


class Card(tk.Frame):
    """Recuadro blanco con borde y título. Los hijos se agregan en `self.cuerpo`."""

    def __init__(self, parent, titulo: str = ""):
        # highlightcolor = color del borde cuando el Frame tiene el foco (si no, sale negro)
        super().__init__(parent, bg=COLORES["card_bg"], highlightthickness=1,
                         highlightbackground=COLORES["borde"], highlightcolor=COLORES["borde"])
        if titulo:
            tk.Label(self, text=titulo, bg=COLORES["card_bg"], fg=COLORES["texto"],
                     font=FUENTE_SUBTITULO, anchor="w").pack(fill="x", padx=16, pady=(12, 4))
        self.cuerpo = tk.Frame(self, bg=COLORES["card_bg"])
        self.cuerpo.pack(fill="both", expand=True, padx=16, pady=(4, 14))


class InfoCard(Card):
    """Muestra datos como 'Etiqueta: valor'. campos = [(clave, etiqueta), ...].
    `columnas` indica cuántos pares por fila (más columnas = ocupa menos alto)."""

    def __init__(self, parent, titulo: str, campos: list[tuple[str, str]],
                 columnas: int = 1):
        super().__init__(parent, titulo)
        self._valores: dict[str, tk.Label] = {}
        for indice, (clave, etiqueta) in enumerate(campos):
            # divmod reparte los campos en filas y columnas: 0,1,2 -> (0,0),(0,1),(1,0)...
            fila, col = divmod(indice, columnas)
            tk.Label(self.cuerpo, text=f"{etiqueta}:", bg=COLORES["card_bg"],
                     fg=COLORES["texto_suave"], font=FUENTE).grid(
                row=fila, column=col * 2, sticky="w", pady=2, padx=(0 if col == 0 else 18, 0))
            valor = tk.Label(self.cuerpo, text="—", bg=COLORES["card_bg"],
                             fg=COLORES["texto"], font=FUENTE_NEGRITA)
            valor.grid(row=fila, column=col * 2 + 1, sticky="w", padx=(6, 0), pady=2)
            self._valores[clave] = valor

    def mostrar(self, datos: dict, colores: dict | None = None) -> None:
        """Llena los valores. `colores` permite pintar alguno, ej: {"estado": "#15803d"}."""
        colores = colores or {}
        for clave, label in self._valores.items():
            label.config(text=str(datos.get(clave, "—")),
                         fg=colores.get(clave, COLORES["texto"]))

    def limpiar(self) -> None:
        for label in self._valores.values():
            label.config(text="—", fg=COLORES["texto"])


class MensajeLabel(tk.Label):
    """Texto de estado. Ej: msg.ok('Socio encontrado') -> '✓ Socio encontrado' en verde."""

    def __init__(self, parent, bg: str | None = None, wraplength: int = 600):
        super().__init__(parent, text="", font=FUENTE_NEGRITA, anchor="w",
                         justify="left", bg=bg or parent.cget("bg"), wraplength=wraplength)

    def ok(self, texto: str) -> None:
        self.config(text=f"✓ {texto}", fg=COLORES["ok"])

    def error(self, texto: str) -> None:
        self.config(text=f"⚠ {texto}", fg=COLORES["error"])

    def aviso(self, texto: str) -> None:
        self.config(text=f"⚠ {texto}", fg=COLORES["aviso"])

    def info(self, texto: str) -> None:
        self.config(text=texto, fg=COLORES["texto_suave"])

    def limpiar(self) -> None:
        self.config(text="")


class Tabla(tk.Frame):
    """Listado con columnas basado en ttk.Treeview.

    columnas = [(clave, titulo, ancho), ...] o (clave, titulo, ancho, formateador)
    donde formateador es una función opcional, ej: formato_moneda.
    """

    def __init__(self, parent, columnas: list[tuple], alto: int = 10):
        super().__init__(parent, bg=parent.cget("bg"))
        self._columnas = columnas
        self._filas: list[dict] = []  # guardamos los dicts originales para devolverlos al seleccionar

        claves = [col[0] for col in columnas]
        self.tree = ttk.Treeview(self, columns=claves, show="headings",
                                 height=alto, selectmode="browse")
        for col in columnas:
            clave, titulo, ancho = col[0], col[1], col[2]
            self.tree.heading(clave, text=titulo, anchor="w")
            self.tree.column(clave, width=ancho, anchor="w", stretch=True)

        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def cargar(self, filas: list[dict]) -> None:
        """Reemplaza todo el contenido de la tabla."""
        self.limpiar()
        self._filas = list(filas)
        for indice, fila in enumerate(self._filas):
            valores = []
            for col in self._columnas:
                valor = fila.get(col[0], "")
                if len(col) > 3 and valor != "":
                    valor = col[3](valor)  # aplicar formateador
                valores.append(valor)
            # iid = posición en self._filas, para recuperar el dict al seleccionar
            self.tree.insert("", "end", iid=str(indice), values=valores)

    def limpiar(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self._filas = []

    def seleccionado(self) -> dict | None:
        """Devuelve el dict de la fila seleccionada (o None)."""
        seleccion = self.tree.selection()
        return self._filas[int(seleccion[0])] if seleccion else None

    def al_seleccionar(self, funcion) -> None:
        """Ejecuta funcion(fila_dict) cuando el usuario elige una fila (clic o teclado)."""
        def manejador(_evento):
            fila = self.seleccionado()
            if fila is not None:
                funcion(fila)
        self.tree.bind("<<TreeviewSelect>>", manejador)
