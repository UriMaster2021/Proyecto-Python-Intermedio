"""
app/models/inscripcion_model.py
-------------------------------
Acceso a datos de la parte transaccional:
  - `inscripciones`        (Cabecera: quién y cuándo, con el total)
  - `detalle_inscripcion`  (Detalle: qué clases, cuántos lugares y a qué precio)

Estas funciones son las "piezas" que el controller va a combinar dentro
de UNA transacción. Por eso es clave que ninguna haga commit.
"""

import sqlite3


# ---------------------------------------------------------------- escritura

def crear_cabecera(conn: sqlite3.Connection, socio_id: int) -> int:
    """Crea la cabecera con total 0 (se actualiza al final) y devuelve su ID.
    La fecha la pone SQLite con el DEFAULT de la tabla."""
    cursor = conn.execute(
        "INSERT INTO inscripciones (socio_id, total) VALUES (?, 0)",
        (socio_id,),
    )
    return cursor.lastrowid


def agregar_detalle(conn: sqlite3.Connection, inscripcion_id: int, clase_id: int,
                    cantidad: int, precio_unitario: float) -> int:
    """Agrega un renglón al detalle.

    Guardamos `precio_unitario` (copia del precio actual de la clase) para que,
    si mañana cambia el precio de la clase, el historial siga mostrando
    lo que realmente se cobró.
    """
    cursor = conn.execute(
        """INSERT INTO detalle_inscripcion
               (inscripcion_id, clase_id, cantidad, precio_unitario)
           VALUES (?, ?, ?, ?)""",
        (inscripcion_id, clase_id, cantidad, precio_unitario),
    )
    return cursor.lastrowid


def actualizar_total(conn: sqlite3.Connection, inscripcion_id: int, total: float) -> None:
    """Guarda el total calculado en la cabecera."""
    conn.execute(
        "UPDATE inscripciones SET total = ? WHERE id = ?",
        (total, inscripcion_id),
    )

def marcar_anulada(conn: sqlite3.Connection, inscripcion_id: int) -> bool:
    """Pasa la inscripción a 'anulada'. Devuelve False si ya estaba anulada.
    La condición `AND estado = 'confirmada'` evita anular dos veces la misma."""
    cursor = conn.execute(
        "UPDATE inscripciones SET estado = 'anulada' WHERE id = ? AND estado = 'confirmada'",
        (inscripcion_id,),
    )
    return cursor.rowcount == 1

# ---------------------------------------------------------------- lectura

def listar(conn: sqlite3.Connection) -> list[dict]:
    """Historial de inscripciones (más nuevas primero), con datos del socio (JOIN)."""
    filas = conn.execute(
        """SELECT i.id, i.fecha, i.total, i.estado,
                  s.id AS socio_id, s.dni AS socio_dni, s.nombre AS socio_nombre
           FROM inscripciones i
           JOIN socios s ON s.id = i.socio_id
           ORDER BY i.id DESC"""
    ).fetchall()
    return [dict(f) for f in filas]


def obtener_por_id(conn: sqlite3.Connection, inscripcion_id: int) -> dict | None:
    """Cabecera de una inscripción con datos del socio. None si no existe."""
    fila = conn.execute(
        """SELECT i.id, i.fecha, i.total, i.estado,
                  s.id AS socio_id, s.dni AS socio_dni, s.nombre AS socio_nombre
           FROM inscripciones i
           JOIN socios s ON s.id = i.socio_id
           WHERE i.id = ?""",
        (inscripcion_id,),
    ).fetchone()
    return dict(fila) if fila else None


def obtener_detalle(conn: sqlite3.Connection, inscripcion_id: int) -> list[dict]:
    """Renglones de una inscripción con el nombre de la clase y el subtotal."""
    filas = conn.execute(
        """SELECT d.id, d.clase_id, c.nombre AS clase_nombre,
                  c.dia AS clase_dia, c.hora AS clase_hora,
                  d.cantidad, d.precio_unitario,
                  d.cantidad * d.precio_unitario AS subtotal
           FROM detalle_inscripcion d
           JOIN clases c ON c.id = d.clase_id
           WHERE d.inscripcion_id = ?
           ORDER BY d.id""",
        (inscripcion_id,),
    ).fetchall()
    return [dict(f) for f in filas]
