"""
app/models/clase_model.py
-------------------------
Acceso a datos de la tabla `clases` (Entidad Primaria B).
El `cupo` cumple el papel del "stock".

Mismas reglas que socio_model: solo SQL con `?`, recibe `conn`, no hace commit.
"""

import sqlite3

COLUMNAS = "id, nombre, instructor, dia, hora, precio, cupo"

# Orden: por nombre, después por día de la SEMANA (no alfabético: "Jueves"
# quedaría antes que "Lunes") y después por hora.
# Es texto fijo escrito por nosotros (no viene del usuario), por eso puede ir en el SQL.
ORDEN = """ORDER BY nombre,
           CASE dia WHEN 'Lunes' THEN 1 WHEN 'Martes' THEN 2 WHEN 'Miércoles' THEN 3
                    WHEN 'Jueves' THEN 4 WHEN 'Viernes' THEN 5 WHEN 'Sábado' THEN 6
                    ELSE 7 END,
           hora"""


def listar(conn: sqlite3.Connection) -> list[dict]:
    """Devuelve todas las clases ordenadas por nombre, día y hora."""
    filas = conn.execute(f"SELECT {COLUMNAS} FROM clases {ORDEN}").fetchall()
    return [dict(f) for f in filas]


def obtener_por_id(conn: sqlite3.Connection, clase_id: int) -> dict | None:
    """Busca una clase por ID. Devuelve None si no existe."""
    fila = conn.execute(
        f"SELECT {COLUMNAS} FROM clases WHERE id = ?", (clase_id,)
    ).fetchone()
    return dict(fila) if fila else None


def buscar_por_nombre(conn: sqlite3.Connection, texto: str) -> list[dict]:
    """Búsqueda PARCIAL (Pauta Desafío B): 'spin' encuentra las clases 'Spinning'.

    Los % se agregan en Python y se pasan como parámetro: el SQL sigue
    siendo preparado (`LIKE ?`). En SQLite, LIKE no distingue mayúsculas
    de minúsculas para letras ASCII.
    """
    filas = conn.execute(
        f"SELECT {COLUMNAS} FROM clases WHERE nombre LIKE ? {ORDEN}",
        (f"%{texto}%",),
    ).fetchall()
    return [dict(f) for f in filas]


def crear(conn: sqlite3.Connection, nombre: str, instructor: str, dia: str,
          hora: str, precio: float, cupo: int) -> int:
    """Inserta una clase y devuelve el ID generado.
    Si ya existe la misma clase ese día y hora, SQLite lanza IntegrityError (UNIQUE)."""
    cursor = conn.execute(
        """INSERT INTO clases (nombre, instructor, dia, hora, precio, cupo)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (nombre, instructor, dia, hora, precio, cupo),
    )
    return cursor.lastrowid


def actualizar(conn: sqlite3.Connection, clase_id: int, nombre: str, instructor: str,
               dia: str, hora: str, precio: float, cupo: int) -> bool:
    """Modifica una clase. Devuelve True si existía."""
    cursor = conn.execute(
        """UPDATE clases
           SET nombre = ?, instructor = ?, dia = ?, hora = ?, precio = ?, cupo = ?
           WHERE id = ?""",
        (nombre, instructor, dia, hora, precio, cupo, clase_id),
    )
    return cursor.rowcount > 0


def descontar_cupo(conn: sqlite3.Connection, clase_id: int, cantidad: int) -> bool:
    """Resta `cantidad` lugares al cupo de la clase.

    La condición `AND cupo >= ?` hace que el UPDATE solo se aplique si
    alcanza el cupo. Si no alcanza, no se modifica ninguna fila (rowcount = 0)
    y devolvemos False para que el controller haga rollback.
    Así nunca puede quedar un cupo negativo, ni siquiera si dos personas
    se inscriben al mismo tiempo.
    """
    cursor = conn.execute(
        "UPDATE clases SET cupo = cupo - ? WHERE id = ? AND cupo >= ?",
        (cantidad, clase_id, cantidad),
    )
    return cursor.rowcount == 1

def devolver_cupo(conn: sqlite3.Connection, clase_id: int, cantidad: int) -> None:
    """Suma `cantidad` lugares al cupo (se usa al anular una inscripción)."""
    conn.execute(
        "UPDATE clases SET cupo = cupo + ? WHERE id = ?",
        (cantidad, clase_id),
    )