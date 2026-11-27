"""
frontend/views/inscripcion_view.py
----------------------------------
Nueva inscripción: acá se implementa la PAUTA DESAFÍO (sin desplegables).

  ┌─────────────────────────────┬──────────────────────────────┐
  │ 1. Socio  (Requerimiento A) │ 3. Detalle                    │
  │    DNI + Buscar/Enter       │    renglones agregados        │
  │    -> socio "fijado" ✓      │    total                      │
  ├─────────────────────────────┤    [Quitar] [Vaciar]          │
  │ 2. Clase  (Requerimiento B) │    [Confirmar inscripción]    │
  │    texto parcial + Buscar   │                               │
  │    1 resultado -> directo   │                               │
  │    varios -> listado        │                               │
  │    ID, precio, cupo real    │                               │
  │    cantidad + Agregar       │                               │
  └─────────────────────────────┴──────────────────────────────┘

"El frontend previene, el backend garantiza": la vista limita la cantidad
y evita repetir clases, pero las reglas reales las valida el servidor
dentro de la transacción (y si falla, hace rollback).
"""

import tkinter as tk
from tkinter import messagebox, ttk

from frontend.components.cards import (Card, InfoCard, MensajeLabel, Tabla,
                                       describir_clase, formato_moneda)
from frontend.components.forms import BarraBusqueda
from frontend.config import COLORES, FUENTE, FUENTE_SUBTITULO, MAX_LUGARES_POR_CLASE
from frontend.services import clase_service, inscripcion_service, socio_service
from frontend.services.api_client import ApiError
from frontend.views.base_view import BaseView


class InscripcionView(BaseView):
    titulo = "Nueva inscripción"

    def construir(self) -> None:
        # --- Estado de la pantalla
        self.socio: dict | None = None      # socio fijado (Pauta A)
        self.clase: dict | None = None      # clase seleccionada (Pauta B)
        self.max_cantidad = 0               # tope del Spinbox para la clase actual
        self.carrito: list[dict] = []       # renglones del detalle (aún no guardados)

        self.contenido.columnconfigure(0, weight=1, uniform="columnas")
        self.contenido.columnconfigure(1, weight=1, uniform="columnas")
        self.contenido.rowconfigure(1, weight=1)

        self._construir_socio()
        self._construir_clase()
        self._construir_detalle()

    # ================================================================ 1. SOCIO
    def _construir_socio(self) -> None:
        card = Card(self.contenido, "1. Socio — búsqueda por DNI")
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 12), pady=(0, 10))

        self.busq_socio = BarraBusqueda(card.cuerpo, "DNI:", self._buscar_socio, ancho=16)
        self.busq_socio.pack(anchor="w")
        self.msg_socio = MensajeLabel(card.cuerpo, wraplength=340)
        self.msg_socio.pack(fill="x", pady=(8, 4))
        self.ficha_socio = InfoCard(card.cuerpo, "", [
            ("id", "ID"), ("estado", "Estado"), ("nombre", "Nombre"),
        ], columnas=2)
        self.ficha_socio.pack(fill="x")

    def _buscar_socio(self, dni: str) -> None:
        """Requerimiento A: búsqueda unívoca por DNI (GET /socios/search?dni=...)."""
        if not dni:
            self.msg_socio.aviso("Ingresá un DNI.")
            return
        try:
            socio = socio_service.buscar_por_dni(dni)
        except ApiError as error:          # ej: DNI con letras (400) o servidor apagado
            self._soltar_socio()
            self.msg_socio.error(error.mensaje)
            return

        if socio is None:                  # 404: advertir sin romper la app
            self._soltar_socio()
            self.msg_socio.error(f"No existe un socio con DNI {dni}.")
            return
        self._fijar_socio(socio)

    def _fijar_socio(self, socio: dict) -> None:
        """'Fija' el socio para esta inscripción y lo muestra con confirmación visual."""
        self.socio = socio
        activo = socio["estado"] == "activo"
        self.ficha_socio.mostrar(socio, colores={
            "estado": COLORES["ok"] if activo else COLORES["error"],
        })
        if activo:
            self.msg_socio.ok(f"Socio fijado: {socio['nombre']} (ID {socio['id']}).")
        else:
            # Se fija igual, pero avisamos: el backend rechazará la inscripción (regla 1).
            self.msg_socio.aviso(f"Socio fijado: {socio['nombre']}, pero está INACTIVO. "
                                 "El sistema no le permitirá inscribirse.")

    def _soltar_socio(self) -> None:
        self.socio = None
        self.ficha_socio.limpiar()

    # ================================================================ 2. CLASE
    def _construir_clase(self) -> None:
        card = Card(self.contenido, "2. Clase — búsqueda por nombre")
        card.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        cuerpo = card.cuerpo

        self.busq_clase = BarraBusqueda(cuerpo, "Clase:", self._buscar_clase, ancho=20)
        self.busq_clase.pack(anchor="w")
        self.msg_clase = MensajeLabel(cuerpo, wraplength=340)
        self.msg_clase.pack(fill="x", pady=(8, 4))

        # Listado de resultados: NO se empaqueta ahora. Solo aparece si hay varios.
        self.tabla_resultados = Tabla(cuerpo, [
            ("id", "ID", 30),
            ("nombre", "Clase", 80),
            ("dia", "Día", 75),
            ("hora", "Hora", 50),
            ("precio", "Precio", 75, formato_moneda),
            ("cupo", "Cupo", 40),
        ], alto=3)
        self.tabla_resultados.al_seleccionar(self._seleccionar_clase)

        self.ficha_clase = InfoCard(cuerpo, "", [
            ("nombre", "Clase"), ("dia", "Día"), ("hora", "Hora"),
            ("id", "ID"), ("precio_txt", "Precio"), ("cupo", "Cupo"),
        ], columnas=3)
        self.ficha_clase.pack(fill="x", pady=(4, 0))

        fila = tk.Frame(cuerpo, bg=cuerpo.cget("bg"))
        fila.pack(anchor="w", pady=(10, 0))
        tk.Label(fila, text="Cantidad:", bg=fila.cget("bg"), font=FUENTE).pack(side="left")
        self.spin_cantidad = ttk.Spinbox(fila, from_=1, to=MAX_LUGARES_POR_CLASE,
                                         width=5, font=FUENTE)
        self.spin_cantidad.pack(side="left", padx=8)
        self.btn_agregar = ttk.Button(fila, text="Agregar al detalle",
                                      style="Primario.TButton", command=self._agregar_item)
        self.btn_agregar.pack(side="left")
        self._habilitar_cantidad(False)  # bloqueado hasta elegir una clase

    def _mostrar_resultados(self, visible: bool) -> None:
        if visible:
            # before=: lo ubica arriba de la ficha, aunque se empaquete después
            self.tabla_resultados.pack(fill="x", pady=(4, 4), before=self.ficha_clase)
        else:
            self.tabla_resultados.pack_forget()
            self.tabla_resultados.limpiar()

    def _buscar_clase(self, texto: str) -> None:
        """Requerimiento B: búsqueda parcial (GET /clases/search?nombre=...)."""
        self._mostrar_resultados(False)
        self._deseleccionar_clase()
        if not texto:
            self.msg_clase.aviso("Escribí parte del nombre de la clase.")
            return
        try:
            clases = clase_service.buscar_por_nombre(texto)
        except ApiError as error:
            self.msg_clase.error(error.mensaje)
            return

        if not clases:
            self.msg_clase.aviso(f"No hay clases que contengan '{texto}'.")
        elif len(clases) == 1:
            self._seleccionar_clase(clases[0])       # 1 resultado: selección directa
        else:
            self.tabla_resultados.cargar(clases)     # varios: listado para elegir
            self._mostrar_resultados(True)
            self.msg_clase.info(f"{len(clases)} resultados. Elegí una clase de la lista.")

    def _seleccionar_clase(self, clase: dict) -> None:
        """Muestra ID, precio y cupo EN TIEMPO REAL y recién ahí habilita la cantidad."""
        try:
            # Volvemos a pedir la clase: el cupo pudo cambiar desde la búsqueda.
            clase = clase_service.obtener(clase["id"])
        except ApiError as error:
            self.msg_clase.error(error.mensaje)
            return

        self.clase = clase
        cupo = clase["cupo"]
        self.ficha_clase.mostrar(
            {**clase, "precio_txt": formato_moneda(clase["precio"])},
            colores={"cupo": COLORES["ok"] if cupo > 0 else COLORES["error"]},
        )

        if any(item["clase_id"] == clase["id"] for item in self.carrito):
            self.msg_clase.aviso("Esa clase ya está en el detalle (no se puede repetir).")
            self._habilitar_cantidad(False)
        elif cupo == 0:
            self.msg_clase.error(f"{describir_clase(clase)} no tiene cupo disponible.")
            self._habilitar_cantidad(False)
        else:
            self.max_cantidad = min(MAX_LUGARES_POR_CLASE, cupo)
            self.spin_cantidad.config(to=self.max_cantidad)
            self._habilitar_cantidad(True)
            self.msg_clase.ok(f"Clase seleccionada: {describir_clase(clase)}. "
                              f"Elegí la cantidad (máx. {self.max_cantidad}).")

    def _deseleccionar_clase(self) -> None:
        self.clase = None
        self.ficha_clase.limpiar()
        self._habilitar_cantidad(False)

    def _habilitar_cantidad(self, habilitar: bool) -> None:
        if habilitar:
            self.spin_cantidad.config(state="normal")
            self.spin_cantidad.set(1)
            self.btn_agregar.state(["!disabled"])
        else:
            self.spin_cantidad.set("")
            self.spin_cantidad.config(state="disabled")
            self.btn_agregar.state(["disabled"])

    def _agregar_item(self) -> None:
        if self.clase is None:
            return
        # El Spinbox permite escribir a mano: validamos lo que haya.
        try:
            cantidad = int(self.spin_cantidad.get())
        except ValueError:
            self.msg_clase.error("La cantidad debe ser un número entero.")
            return
        if not 1 <= cantidad <= self.max_cantidad:
            self.msg_clase.error(f"La cantidad debe estar entre 1 y {self.max_cantidad}.")
            return

        # Mismas claves que devuelve el backend en el detalle (DetalleOut)
        self.carrito.append({
            "clase_id": self.clase["id"],
            "clase_nombre": self.clase["nombre"],
            "clase_dia": self.clase["dia"],
            "clase_hora": self.clase["hora"],
            "descripcion": describir_clase(self.clase),
            "cantidad": cantidad,
            "precio_unitario": self.clase["precio"],
            "subtotal": cantidad * self.clase["precio"],
        })
        self._actualizar_detalle()
        self.msg_clase.ok(f"Agregado: {cantidad} x {describir_clase(self.clase)}.")

        # Dejamos todo listo para buscar la próxima clase
        self._deseleccionar_clase()
        self._mostrar_resultados(False)
        self.busq_clase.limpiar()
        self.busq_clase.enfocar()

    # ================================================================ 3. DETALLE
    def _construir_detalle(self) -> None:
        card = Card(self.contenido, "3. Detalle de la inscripción")
        card.grid(row=0, column=1, rowspan=2, sticky="nsew")
        cuerpo = card.cuerpo

        self.tabla_detalle = Tabla(cuerpo, [
            ("clase_nombre", "Clase", 90),
            ("clase_dia", "Día", 75),
            ("clase_hora", "Hora", 50),
            ("cantidad", "Cant.", 40),
            ("subtotal", "Subtotal", 85, formato_moneda),
        ], alto=8)
        self.tabla_detalle.pack(fill="both", expand=True)

        self.lbl_total = tk.Label(cuerpo, text="", bg=cuerpo.cget("bg"),
                                  fg=COLORES["texto"], font=FUENTE_SUBTITULO, anchor="e")
        self.lbl_total.pack(fill="x", pady=(8, 8))

        botones = tk.Frame(cuerpo, bg=cuerpo.cget("bg"))
        botones.pack(fill="x")
        ttk.Button(botones, text="Quitar seleccionada",
                   command=self._quitar_item).pack(side="left")
        ttk.Button(botones, text="Vaciar", command=self._vaciar).pack(side="left", padx=6)
        # Botón principal en su propia fila, a todo el ancho
        ttk.Button(cuerpo, text="Confirmar inscripción", style="Primario.TButton",
                   command=self._confirmar).pack(fill="x", pady=(8, 0), ipady=4)

        self.msg_detalle = MensajeLabel(cuerpo, wraplength=340)
        self.msg_detalle.pack(fill="x", pady=(10, 0))
        self._actualizar_detalle()

    def _actualizar_detalle(self) -> None:
        self.tabla_detalle.cargar(self.carrito)
        total = sum(item["subtotal"] for item in self.carrito)
        self.lbl_total.config(text=f"Total: {formato_moneda(total)}")

    def _quitar_item(self) -> None:
        item = self.tabla_detalle.seleccionado()
        if item is None:
            self.msg_detalle.aviso("Seleccioná un renglón del detalle para quitarlo.")
            return
        self.carrito = [i for i in self.carrito if i["clase_id"] != item["clase_id"]]
        self._actualizar_detalle()
        self.msg_detalle.info(f"Se quitó {item['descripcion']}.")

    def _vaciar(self) -> None:
        self.carrito = []
        self._actualizar_detalle()
        self.msg_detalle.limpiar()

    def _confirmar(self) -> None:
        if self.socio is None:
            self.msg_detalle.error("Primero buscá y fijá un socio por DNI.")
            return
        if not self.carrito:
            self.msg_detalle.error("Agregá al menos una clase al detalle.")
            return

        total = sum(item["subtotal"] for item in self.carrito)
        if not messagebox.askyesno(
            "Confirmar inscripción",
            f"¿Inscribir a {self.socio['nombre']} en {len(self.carrito)} clase(s) "
            f"por {formato_moneda(total)}?",
        ):
            return

        # Solo mandamos clase y cantidad: precios y total los calcula el backend.
        items = [{"clase_id": i["clase_id"], "cantidad": i["cantidad"]} for i in self.carrito]
        try:
            inscripcion = inscripcion_service.crear(self.socio["id"], items)
        except ApiError as error:
            # Ej: socio inactivo, o el cupo se agotó mientras armábamos el detalle.
            # El backend ya hizo rollback; conservamos el detalle para corregirlo.
            self.msg_detalle.error(f"No se pudo registrar: {error.mensaje}")
            return

        messagebox.showinfo(
            "Inscripción registrada",
            f"Inscripción N° {inscripcion['id']} registrada.\n"
            f"Socio: {inscripcion['socio_nombre']}\n"
            f"Total: {formato_moneda(inscripcion['total'])}",
        )
        self._reiniciar()
        self.msg_detalle.ok(f"Inscripción N° {inscripcion['id']} registrada correctamente.")

    def _reiniciar(self) -> None:
        """Deja la pantalla lista para una nueva inscripción."""
        self._soltar_socio()
        self.msg_socio.limpiar()
        self.busq_socio.limpiar()
        self._deseleccionar_clase()
        self._mostrar_resultados(False)
        self.msg_clase.limpiar()
        self.busq_clase.limpiar()
        self._vaciar()
        self.busq_socio.enfocar()

    # ================================================================ ciclo de vida
    def refresh(self) -> None:
        """Al volver a esta pantalla, actualizamos los datos que pudieron cambiar
        en otras solapas (estado del socio, cupo de la clase seleccionada)."""
        if self.socio is not None:
            self._buscar_socio(self.socio["dni"])
        if self.clase is not None:
            self._seleccionar_clase(self.clase)
        if self.socio is None:
            self.busq_socio.enfocar()
