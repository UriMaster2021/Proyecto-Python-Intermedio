"""
app/controllers/clase_controller.py
-----------------------------------
Lógica de negocio de Clases.
"""

import sqlite3

from fastapi import HTTPException

from app.database import get_connection
from app.models import clase_model
from app.views.clase_schema import ClaseCreate


def describir(clase) -> str:
    """Texto legible de una clase para los mensajes: 'Spinning (Lunes 19:00)'.
    Acepta un dict (fila de la base) o un ClaseCreate (datos recibidos)."""
    datos = clase if isinstance(clase, dict) else clase.model_dump()
    return f"{datos['nombre']} ({datos['dia']} {datos['hora']})"


def listar_clases() -> list[dict]:
    conn = get_connection()
    try:
        return clase_model.listar(conn)
    finally:
        conn.close()


def obtener_clase(clase_id: int) -> dict:
    conn = get_connection()
    try:
        clase = clase_model.obtener_por_id(conn, clase_id)
    finally:
        conn.close()
    if clase is None:
        raise HTTPException(status_code=404, detail=f"No existe la clase con ID {clase_id}.")
    return clase


def buscar_por_nombre(texto: str) -> list[dict]:
    """Pauta Desafío B: búsqueda parcial.

    Devuelve una LISTA (puede tener 0, 1 o varios resultados) con 200.
    Una lista vacía no es un error: es "no hubo coincidencias", y el
    frontend decide qué mostrar en cada caso.
    """
    texto = texto.strip()
    if not texto:
        raise HTTPException(status_code=400, detail="Ingresá al menos un carácter para buscar.")

    conn = get_connection()
    try:
        return clase_model.buscar_por_nombre(conn, texto)
    finally:
        conn.close()


def crear_clase(datos: ClaseCreate) -> dict:
    conn = get_connection()
    try:
        nuevo_id = clase_model.crear(conn, datos.nombre, datos.instructor, datos.dia,
                                     datos.hora, datos.precio, datos.cupo)
        conn.commit()
        return clase_model.obtener_por_id(conn, nuevo_id)
    except sqlite3.IntegrityError:
        # La restricción UNIQUE(nombre, dia, hora) rechazó el INSERT.
        conn.rollback()
        raise HTTPException(status_code=400, detail=f"Ya existe la clase {describir(datos)}.")
    finally:
        conn.close()


def actualizar_clase(clase_id: int, datos: ClaseCreate) -> dict:
    conn = get_connection()
    try:
        existia = clase_model.actualizar(conn, clase_id, datos.nombre, datos.instructor,
                                         datos.dia, datos.hora, datos.precio, datos.cupo)
        if not existia:
            raise HTTPException(status_code=404, detail=f"No existe la clase con ID {clase_id}.")
        conn.commit()
        return clase_model.obtener_por_id(conn, clase_id)
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=400,
                            detail=f"Ya existe otra clase {describir(datos)}.")
    finally:
        conn.close()
