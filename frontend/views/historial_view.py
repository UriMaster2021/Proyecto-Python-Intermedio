"""
frontend/views/historial_view.py
--------------------------------
Historial de inscripciones: arriba las cabeceras, abajo el detalle de la elegida.
Desde acá también se puede ANULAR una inscripción (el backend devuelve los cupos).
"""

import tkinter as tk
from tkinter import messagebox, ttk

from frontend.components.cards import Card, MensajeLabel, Tabla, formato_moneda
from frontend.services import inscripcion_service
from frontend.services.api_client import ApiError
from frontend.views.base_view import BaseView


class HistorialView(BaseView):
    titulo = "Historial de inscripciones"

    def construir(self) -> None:
        self.seleccionada: dict | None = None  # inscripción elegida en la tabla

        self.contenido.columnconfigure(0, weight=1)
        self.contenido.rowconfigure(0, weight=3)
        self.contenido.rowconfigure(1, weight=2)

        # --- Cabeceras
        card_lista = Card(self.contenido, "Inscripciones (clic para ver el detalle)")
        card_lista.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        self.msg = MensajeLabel(card_lista.cuerpo)
        self.msg.pack(fill="x", pady=(0, 6))
        self.tabla = Tabla(card_lista.cuerpo, [
            ("id", "N°", 50),
            ("fecha", "Fecha", 150),
            ("socio_dni", "DNI", 90),
            ("socio_nombre", "Socio", 200),
            ("total", "Total", 110, formato_moneda),
            ("estado", "Estado", 90),
        ], alto=8)
        self.tabla.pack(fill="both", expand=True)
        self.tabla.al_seleccionar(self._mostrar_detalle)

        # --- Detalle
        card_detalle = Card(self.contenido, "Detalle")
        card_detalle.grid(row=1, column=0, sticky="nsew")

        barra = tk.Frame(card_detalle.cuerpo, bg=card_detalle.cuerpo.cget("bg"))
        barra.pack(fill="x", pady=(0, 6))
        self.msg_detalle = MensajeLabel(barra)
        self.msg_detalle.pack(side="left", fill="x", expand=True)
        self.btn_anular = ttk.Button(barra, text="Anular inscripción", command=self._anular)
        self.btn_anular.pack(side="right")

        self.tabla_detalle = Tabla(card_detalle.cuerpo, [
            ("clase_nombre", "Clase", 170),
            ("clase_dia", "Día", 100),
            ("clase_hora", "Hora", 70),
            ("cantidad", "Cantidad", 80),
            ("precio_unitario", "Precio unitario", 120, formato_moneda),
            ("subtotal", "Subtotal", 120, formato_moneda),
        ], alto=4)
        self.tabla_detalle.pack(fill="both", expand=True)

    def refresh(self) -> None:
        """Recarga el historial (puede haber inscripciones nuevas) y limpia el detalle."""
        self._limpiar_detalle()
        try:
            inscripciones = inscripcion_service.listar()
        except ApiError as error:
            self.tabla.limpiar()
            self.msg.error(error.mensaje)
            return
        self.tabla.cargar(inscripciones)
        if inscripciones:
            self.msg.info(f"{len(inscripciones)} inscripción(es) registrada(s).")
        else:
            self.msg.aviso("Todavía no hay inscripciones.")

    def _limpiar_detalle(self) -> None:
        self.seleccionada = None
        self.tabla_detalle.limpiar()
        self.msg_detalle.info("Elegí una inscripción para ver sus clases.")
        self.btn_anular.state(["disabled"])

    def _mostrar_detalle(self, cabecera: dict) -> None:
        try:
            inscripcion = inscripcion_service.obtener(cabecera["id"])
        except ApiError as error:
            self.msg_detalle.error(error.mensaje)
            return
        self.seleccionada = inscripcion
        self.tabla_detalle.cargar(inscripcion["items"])
        self.msg_detalle.info(
            f"Inscripción N° {inscripcion['id']} — {inscripcion['socio_nombre']} — "
            f"Total {formato_moneda(inscripcion['total'])} — {inscripcion['estado'].upper()}"
        )
        # Solo se puede anular una inscripción que sigue confirmada
        if inscripcion["estado"] == "confirmada":
            self.btn_anular.state(["!disabled"])
        else:
            self.btn_anular.state(["disabled"])

    def _anular(self) -> None:
        if self.seleccionada is None:
            return
        numero = self.seleccionada["id"]
        if not messagebox.askyesno(
            "Anular inscripción",
            f"¿Anular la inscripción N° {numero} de {self.seleccionada['socio_nombre']}?\n"
            "Los lugares vuelven a quedar disponibles en cada clase.",
        ):
            return
        try:
            inscripcion_service.anular(numero)
        except ApiError as error:
            self.msg_detalle.error(f"No se pudo anular: {error.mensaje}")
            return
        self.refresh()
        self.msg.ok(f"Inscripción N° {numero} anulada. Se devolvieron los cupos.")