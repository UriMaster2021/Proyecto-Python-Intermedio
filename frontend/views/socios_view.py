"""
frontend/views/socios_view.py
-----------------------------
Pantalla de Socios: listado (izquierda) + formulario de alta/modificación (derecha).
Clic en una fila -> se cargan sus datos en el formulario para editarlo.
"""

import tkinter as tk
from tkinter import ttk

from frontend.components.cards import Card, MensajeLabel, Tabla
from frontend.components.forms import Formulario
from frontend.services import socio_service
from frontend.services.api_client import ApiError
from frontend.views.base_view import BaseView


class SociosView(BaseView):
    titulo = "Socios"

    def construir(self) -> None:
        self.socio_seleccionado: dict | None = None  # socio que se está editando

        # Dos columnas: listado (más ancho) y formulario
        self.contenido.columnconfigure(0, weight=3)
        self.contenido.columnconfigure(1, weight=2)
        self.contenido.rowconfigure(0, weight=1)

        # --- Listado
        card_lista = Card(self.contenido, "Listado")
        card_lista.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.tabla = Tabla(card_lista.cuerpo, [
            ("id", "ID", 40),
            ("dni", "DNI", 90),
            ("nombre", "Nombre", 160),
            ("email", "Email", 170),
            ("estado", "Estado", 70),
        ], alto=16)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.al_seleccionar(self._cargar_en_formulario)

        # --- Formulario
        card_form = Card(self.contenido, "Alta / modificación")
        card_form.grid(row=0, column=1, sticky="new")
        self.form = Formulario(card_form.cuerpo, [
            {"clave": "dni", "etiqueta": "DNI"},
            {"clave": "nombre", "etiqueta": "Nombre"},
            {"clave": "email", "etiqueta": "Email"},
            {"clave": "estado", "etiqueta": "Estado", "opciones": ["activo", "inactivo"]},
        ], ancho=24)
        self.form.pack(anchor="w")

        botones = tk.Frame(card_form.cuerpo, bg=card_form.cuerpo.cget("bg"))
        botones.pack(fill="x", pady=(12, 0))
        ttk.Button(botones, text="Crear nuevo", style="Primario.TButton",
                   command=self._crear).pack(side="left")
        ttk.Button(botones, text="Guardar cambios",
                   command=self._guardar).pack(side="left", padx=6)
        ttk.Button(botones, text="Limpiar", command=self._limpiar).pack(side="left")

        self.msg = MensajeLabel(card_form.cuerpo, wraplength=320)
        self.msg.pack(fill="x", pady=(12, 0))

    # ------------------------------------------------------------ ciclo de vida
    def refresh(self) -> None:
        """Se llama cada vez que se muestra la pantalla."""
        self.msg.limpiar()
        self._limpiar()
        self._cargar_lista()

    # ------------------------------------------------------------ acciones
    def _cargar_lista(self) -> None:
        try:
            self.tabla.cargar(socio_service.listar())
        except ApiError as error:
            self.tabla.limpiar()
            self.msg.error(error.mensaje)

    def _cargar_en_formulario(self, socio: dict) -> None:
        self.socio_seleccionado = socio
        self.form.set_datos(socio)
        self.msg.info(f"Editando socio ID {socio['id']}. Modificá y tocá 'Guardar cambios'.")

    def _datos_formulario(self) -> dict:
        datos = self.form.get_datos()
        datos["email"] = datos["email"] or None  # email vacío = sin email
        return datos

    def _crear(self) -> None:
        try:
            socio = socio_service.crear(self._datos_formulario())
        except ApiError as error:
            self.msg.error(error.mensaje)
            return
        self._limpiar()
        self._cargar_lista()
        self.msg.ok(f"Socio creado: {socio['nombre']} (ID {socio['id']}).")

    def _guardar(self) -> None:
        if self.socio_seleccionado is None:
            self.msg.aviso("Primero seleccioná un socio del listado.")
            return
        try:
            socio = socio_service.actualizar(self.socio_seleccionado["id"],
                                             self._datos_formulario())
        except ApiError as error:
            self.msg.error(error.mensaje)
            return
        self._limpiar()
        self._cargar_lista()
        self.msg.ok(f"Socio actualizado: {socio['nombre']} (ID {socio['id']}).")

    def _limpiar(self) -> None:
        self.socio_seleccionado = None
        self.form.limpiar()
        self.tabla.tree.selection_remove(self.tabla.tree.selection())
