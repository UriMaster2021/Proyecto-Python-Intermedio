"""
frontend/components/sidebar.py
------------------------------
Barra lateral FIJA con un botón por pantalla.

No sabe nada de las vistas: solo avisa "eligieron la opción X" llamando
a la función `on_select` que le pasa la MainWindow. Así el componente es
reutilizable y la decisión de qué mostrar queda en el orquestador.
"""

import tkinter as tk

from frontend.config import APP_TITULO, COLORES, FUENTE, FUENTE_NEGRITA, FUENTE_SUBTITULO

ANCHO = 210


class Sidebar(tk.Frame):
    def __init__(self, parent, opciones: list[tuple[str, str]], on_select, on_reconectar=None):
        """
        opciones:      [(clave, texto_del_boton), ...]
        on_select:     función que recibe la clave elegida.
        on_reconectar: función a llamar al hacer clic en el indicador de conexión.
        """
        super().__init__(parent, bg=COLORES["sidebar_bg"], width=ANCHO)
        # Sin esto, el Frame se achicaría al tamaño de sus hijos y perdería el ancho fijo.
        self.pack_propagate(False)

        self._activo = None
        self.botones: dict[str, tk.Button] = {}

        tk.Label(self, text=APP_TITULO, bg=COLORES["sidebar_bg"], fg="white",
                 font=FUENTE_SUBTITULO, pady=24).pack(fill="x")

        for clave, texto in opciones:
            boton = tk.Button(
                self, text=texto, anchor="w", padx=24, pady=10,
                font=FUENTE, relief="flat", bd=0, cursor="hand2",
                bg=COLORES["sidebar_bg"], fg=COLORES["sidebar_fg"],
                activebackground=COLORES["sidebar_hover"], activeforeground="white",
                # c=clave "congela" el valor en cada vuelta del for. Sin eso,
                # todos los botones usarían la última clave del bucle.
                command=lambda c=clave: on_select(c),
            )
            boton.pack(fill="x")
            # Efecto hover (pasar el mouse por encima)
            boton.bind("<Enter>", lambda e, c=clave: self._hover(c, True))
            boton.bind("<Leave>", lambda e, c=clave: self._hover(c, False))
            self.botones[clave] = boton

        # Indicador de conexión con la API, abajo de todo. Clic = volver a probar.
        self.lbl_conexion = tk.Label(self, text="", bg=COLORES["sidebar_bg"],
                                     font=FUENTE_NEGRITA, pady=16, cursor="hand2")
        self.lbl_conexion.pack(side="bottom", fill="x")
        if on_reconectar:
            self.lbl_conexion.bind("<Button-1>", lambda e: on_reconectar())

    def _color_base(self, clave: str) -> str:
        return COLORES["sidebar_activo"] if clave == self._activo else COLORES["sidebar_bg"]

    def _hover(self, clave: str, entrando: bool) -> None:
        if clave != self._activo:
            color = COLORES["sidebar_hover"] if entrando else COLORES["sidebar_bg"]
            self.botones[clave].config(bg=color)

    def marcar_activo(self, clave: str) -> None:
        """Resalta el botón de la pantalla visible."""
        self._activo = clave
        for c, boton in self.botones.items():
            boton.config(bg=self._color_base(c),
                         fg="white" if c == clave else COLORES["sidebar_fg"])

    def set_conexion(self, conectado: bool) -> None:
        if conectado:
            self.lbl_conexion.config(text="● API conectada", fg="#4ade80")
        else:
            self.lbl_conexion.config(text="● Sin conexión (clic para reintentar)",
                                     fg="#f87171", wraplength=ANCHO - 20)
