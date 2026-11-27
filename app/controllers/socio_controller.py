"""
app/controllers/socio_controller.py
-----------------------------------
Lógica de negocio de Socios.

El controller:
  - abre y cierra la conexión,
  - usa el model para acceder a los datos,
  - decide qué pasa si algo no existe o no corresponde, lanzando
    HTTPException con el código HTTP adecuado (404 = no existe, 400 = dato inválido).
"""

import sqlite3

from fastapi import HTTPException

from app.database import get_connection
from app.models import socio_model
from app.views.socio_schema import SocioCreate


def listar_socios() -> list[dict]:
    conn = get_connection()
    try:
        return socio_model.listar(conn)
    finally:
        conn.close()  # finally: se cierra SIEMPRE, haya error o no


def obtener_socio(socio_id: int) -> dict:
    conn = get_connection()
    try:
        socio = socio_model.obtener_por_id(conn, socio_id)
    finally:
        conn.close()
    if socio is None:
        raise HTTPException(status_code=404, detail=f"No existe el socio con ID {socio_id}.")
    return socio


def buscar_por_dni(dni: str) -> dict:
    """Pauta Desafío A: búsqueda unívoca. Si no existe -> 404 (el frontend muestra el aviso)."""
    dni = dni.strip()
    if not dni.isdigit():
        raise HTTPException(status_code=400, detail="El DNI debe contener solo números.")

    conn = get_connection()
    try:
        socio = socio_model.obtener_por_dni(conn, dni)
    finally:
        conn.close()
    if socio is None:
        raise HTTPException(status_code=404, detail=f"No existe un socio con DNI {dni}.")
    return socio


def crear_socio(datos: SocioCreate) -> dict:
    conn = get_connection()
    try:
        nuevo_id = socio_model.crear(conn, datos.dni, datos.nombre, datos.email, datos.estado)
        conn.commit()
        return socio_model.obtener_por_id(conn, nuevo_id)
    except sqlite3.IntegrityError:
        # La restricción UNIQUE(dni) de la tabla rechazó el INSERT.
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"Ya existe un socio con DNI {datos.dni}.")
    finally:
        conn.close()


def actualizar_socio(socio_id: int, datos: SocioCreate) -> dict:
    conn = get_connection()
    try:
        existia = socio_model.actualizar(conn, socio_id, datos.dni, datos.nombre,
                                         datos.email, datos.estado)
        if not existia:
            raise HTTPException(status_code=404, detail=f"No existe el socio con ID {socio_id}.")
        conn.commit()
        return socio_model.obtener_por_id(conn, socio_id)
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"Ya existe otro socio con DNI {datos.dni}.")
    finally:
        conn.close()
