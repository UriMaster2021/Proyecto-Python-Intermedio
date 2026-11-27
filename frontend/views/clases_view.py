"""
frontend/views/clases_view.py
-----------------------------
Pantalla de Clases: listado (izquierda) + formulario de alta/modificación (derecha).
Misma idea que SociosView, pero con conversión de tipos (precio y cupo son números).
"""

import tkinter as tk
from tkinter import ttk

from frontend.components.cards import (Card, MensajeLabel, Tabla, describir_clase,
                                       formato_moneda)
from frontend.components.forms import Formulario
from frontend.config import DIAS_SEMANA
from frontend.services import clase_service
from frontend.services.api_client import ApiError
from frontend.views.base_view import BaseView


class ClasesView(BaseView):
    titulo = "Clases"

    def construir(self) -> None:
        self.clase_seleccionada: dict | None = None

        self.contenido.columnconfigure(0, weight=3)
        self.contenido.columnconfigure(1, weight=2)
        self.contenido.rowconfigure(0, weight=1)

        # --- Listado
        card_lista = Card(self.contenido, "Listado")
        card_lista.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.tabla = Tabla(card_lista.cuerpo, [
            ("id", "ID", 35),
            ("nombre", "Clase", 100),
            ("instructor", "Instructor", 110),
            ("dia", "Día", 75),
            ("hora", "Hora", 50),
            ("precio", "Precio", 85, formato_moneda),
            ("cupo", "Cupo", 45),
        ], alto=16)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.al_seleccionar(self._cargar_en_formulario)

        # --- Formulario
        card_form = Card(self.contenido, "Alta / modificación")
        card_form.grid(row=0, column=1, sticky="new")
        self.form = Formulario(card_form.cuerpo, [
            {"clave": "nombre", "etiqueta": "Nombre"},
            {"clave": "instructor", "etiqueta": "Instructor"},
            # Lista fija y corta de valores: acá sí corresponde un desplegable.
            {"clave": "dia", "etiqueta": "Día", "opciones": DIAS_SEMANA},
            {"clave": "hora", "etiqueta": "Hora (HH:MM)"},
            {"clave": "precio", "etiqueta": "Precio"},
            {"clave": "cupo", "etiqueta": "Cupo"},
        ], ancho=24)
        self.form.pack(anchor="w")

        botones = tk.Frame(card_form.cuerpo, bg=card_form.cuerpo.cget("bg"))
        botones.pack(fill="x", pady=(12, 0))
        ttk.Button(botones, text="Crear nueva", style="Primario.TButton",
                   command=self._crear).pack(side="left")
        ttk.Button(botones, text="Guardar cambios",
                   command=self._guardar).pack(side="left", padx=6)
        ttk.Button(botones, text="Limpiar", command=self._limpiar).pack(side="left")

        self.msg = MensajeLabel(card_form.cuerpo, wraplength=320)
        self.msg.pack(fill="x", pady=(12, 0))

    # ------------------------------------------------------------ ciclo de vida
    def refresh(self) -> None:
        self.msg.limpiar()
        self._limpiar()
        self._cargar_lista()

    # ------------------------------------------------------------ acciones
    def _cargar_lista(self) -> None:
        try:
            self.tabla.cargar(clase_service.listar())
        except ApiError as error:
            self.tabla.limpiar()
            self.msg.error(error.mensaje)

    def _cargar_en_formulario(self, clase: dict) -> None:
        self.clase_seleccionada = clase
        self.form.set_datos(clase)
        self.msg.info(f"Editando clase ID {clase['id']}. Modificá y tocá 'Guardar cambios'.")

    def _datos_formulario(self) -> dict:
        """Convierte los textos del formulario a los tipos que espera la API.
        Lanza ValueError con un mensaje claro si algo no es un número."""
        datos = self.form.get_datos()
        # Comodidad: "19" -> "19:00" y "9:30" -> "09:30". Si igual queda mal
        # escrita (ej: "25:00"), la rechaza el backend con un 400.
        hora = datos["hora"]
        if hora and ":" not in hora:
            hora += ":00"
        datos["hora"] = hora.zfill(5)
        try:
            # Aceptamos coma decimal (3500,50) además de punto
            datos["precio"] = float(datos["precio"].replace(",", "."))
        except ValueError:
            raise ValueError("El precio debe ser un número (ej: 3500 o 3500,50).")
        try:
            datos["cupo"] = int(datos["cupo"])
        except ValueError:
            raise ValueError("El cupo debe ser un número entero (ej: 15).")
        return datos

    def _crear(self) -> None:
        try:
            clase = clase_service.crear(self._datos_formulario())
        except (ValueError, ApiError) as error:
            self.msg.error(str(error))
            return
        self._limpiar()
        self._cargar_lista()
        self.msg.ok(f"Clase creada: {describir_clase(clase)}, ID {clase['id']}.")

    def _guardar(self) -> None:
        if self.clase_seleccionada is None:
            self.msg.aviso("Primero seleccioná una clase del listado.")
            return
        try:
            clase = clase_service.actualizar(self.clase_seleccionada["id"],
                                             self._datos_formulario())
        except (ValueError, ApiError) as error:
            self.msg.error(str(error))
            return
        self._limpiar()
        self._cargar_lista()
        self.msg.ok(f"Clase actualizada: {describir_clase(clase)}, ID {clase['id']}.")

    def _limpiar(self) -> None:
        self.clase_seleccionada = None
        self.form.limpiar()
        self.tabla.tree.selection_remove(self.tabla.tree.selection())
