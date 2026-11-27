"""
app/controllers/inscripcion_controller.py
-----------------------------------------
Lógica de negocio de Inscripciones: la OPERACIÓN TRANSACCIONAL del sistema.

Reglas de negocio propias:
  1. Un socio inactivo no puede inscribirse.                      -> 400
  2. No se puede reservar más que el cupo disponible; el cupo     -> 400 + rollback
     se descuenta dentro de la MISMA transacción.
  3. Máximo 2 lugares por clase por inscripción (socio + invitado). -> 400
  4. La misma clase no puede repetirse en una inscripción.         -> 400

Atomicidad (la "A" de ACID): o se graba TODO (cabecera + detalle + descuento
de cupos + total) o NO se graba NADA. Lo garantizamos usando una sola
conexión, un único commit al final y rollback ante cualquier error.
"""

import sqlite3

from fastapi import HTTPException

from app.controllers.clase_controller import describir
from app.database import get_connection
from app.models import clase_model, inscripcion_model, socio_model
from app.views.inscripcion_schema import InscripcionCreate

MAX_LUGARES_POR_CLASE = 2  # regla 3: socio + 1 invitado


def _validar_items(datos: InscripcionCreate) -> None:
    """Reglas 3 y 4. Se chequean ANTES de abrir la transacción porque
    solo dependen de lo que mandó el cliente (no hace falta la base)."""
    vistos = set()
    for item in datos.items:
        # Regla 4: clase repetida
        if item.clase_id in vistos:
            raise HTTPException(
                status_code=400,
                detail=f"La clase con ID {item.clase_id} está repetida en la inscripción.",
            )
        vistos.add(item.clase_id)

        # Regla 3: máximo de lugares por clase
        if item.cantidad > MAX_LUGARES_POR_CLASE:
            raise HTTPException(
                status_code=400,
                detail=(f"Máximo {MAX_LUGARES_POR_CLASE} lugares por clase "
                        f"(socio + invitado). Pediste {item.cantidad} para la clase "
                        f"con ID {item.clase_id}."),
            )


def crear_inscripcion(datos: InscripcionCreate) -> dict:
    """Crea cabecera + detalle y descuenta cupos, todo en UNA transacción."""
    _validar_items(datos)

    conn = get_connection()
    try:
        # --- Regla 1: el socio debe existir y estar activo
        socio = socio_model.obtener_por_id(conn, datos.socio_id)
        if socio is None:
            raise HTTPException(status_code=404,
                                detail=f"No existe el socio con ID {datos.socio_id}.")
        if socio["estado"] != "activo":
            raise HTTPException(status_code=400,
                                detail=f"El socio {socio['nombre']} está inactivo y no puede inscribirse.")

        # --- Cabecera (desde acá empieza a haber cambios pendientes en la transacción)
        inscripcion_id = inscripcion_model.crear_cabecera(conn, datos.socio_id)

        total = 0.0
        for item in datos.items:
            clase = clase_model.obtener_por_id(conn, item.clase_id)
            if clase is None:
                raise HTTPException(status_code=404,
                                    detail=f"No existe la clase con ID {item.clase_id}.")

            # --- Regla 2: validar y descontar cupo en la MISMA transacción.
            # descontar_cupo usa "WHERE cupo >= ?", así que aunque otro usuario
            # haya tomado lugares recién, nunca queda un cupo negativo.
            if not clase_model.descontar_cupo(conn, item.clase_id, item.cantidad):
                raise HTTPException(
                    status_code=400,
                    detail=(f"Cupo insuficiente en {describir(clase)}: "
                            f"quedan {clase['cupo']} lugares y pediste {item.cantidad}."),
                )

            # --- Detalle: guardamos el precio de la base, no uno que mande el cliente
            inscripcion_model.agregar_detalle(conn, inscripcion_id, item.clase_id,
                                              item.cantidad, clase["precio"])
            total += item.cantidad * clase["precio"]

        inscripcion_model.actualizar_total(conn, inscripcion_id, total)

        # --- Todo salió bien: se confirma TODO junto
        conn.commit()

        cabecera = inscripcion_model.obtener_por_id(conn, inscripcion_id)
        cabecera["items"] = inscripcion_model.obtener_detalle(conn, inscripcion_id)
        return cabecera

    except HTTPException:
        # Falló una regla de negocio: deshacemos todo lo hecho hasta acá
        # (cabecera, renglones y cupos ya descontados) y avisamos al cliente.
        conn.rollback()
        raise
    except sqlite3.IntegrityError as error:
        # Segunda barrera: algún CHECK, UNIQUE o FOREIGN KEY de la base saltó.
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"Datos inválidos: {error}")
    except Exception:
        # Cualquier otro error inesperado: también rollback, y que se vea el error (500).
        conn.rollback()
        raise
    finally:
        conn.close()


def listar_inscripciones() -> list[dict]:
    """Historial: solo cabeceras (con datos del socio)."""
    conn = get_connection()
    try:
        return inscripcion_model.listar(conn)
    finally:
        conn.close()


def obtener_inscripcion(inscripcion_id: int) -> dict:
    """Una inscripción con su detalle."""
    conn = get_connection()
    try:
        cabecera = inscripcion_model.obtener_por_id(conn, inscripcion_id)
        if cabecera is None:
            raise HTTPException(status_code=404,
                                detail=f"No existe la inscripción con ID {inscripcion_id}.")
        cabecera["items"] = inscripcion_model.obtener_detalle(conn, inscripcion_id)
        return cabecera
    finally:
        conn.close()

def anular_inscripcion(inscripcion_id: int) -> dict:
    """Regla 5: anula una inscripción y DEVUELVE los cupos, todo en UNA transacción.

    Es la operación inversa a crear_inscripcion: o se devuelven todos los
    cupos Y se marca la cabecera como anulada, o no cambia nada (rollback).
    No se borra nada: la inscripción queda en el historial como 'anulada'.
    """
    conn = get_connection()
    try:
        cabecera = inscripcion_model.obtener_por_id(conn, inscripcion_id)
        if cabecera is None:
            raise HTTPException(status_code=404,
                                detail=f"No existe la inscripción con ID {inscripcion_id}.")

        # marcar_anulada solo actualiza si estaba 'confirmada' (evita anular dos veces)
        if not inscripcion_model.marcar_anulada(conn, inscripcion_id):
            raise HTTPException(status_code=400,
                                detail=f"La inscripción N° {inscripcion_id} ya está anulada.")

        # Devolvemos a cada clase los lugares que había tomado esta inscripción
        for item in inscripcion_model.obtener_detalle(conn, inscripcion_id):
            clase_model.devolver_cupo(conn, item["clase_id"], item["cantidad"])

        conn.commit()

        cabecera = inscripcion_model.obtener_por_id(conn, inscripcion_id)
        cabecera["items"] = inscripcion_model.obtener_detalle(conn, inscripcion_id)
        return cabecera

    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.Error as error:
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"No se pudo anular: {error}")
    finally:
        conn.close()