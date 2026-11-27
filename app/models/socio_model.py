"""
app/models/socio_model.py
-------------------------
Acceso a datos de la tabla `socios` (Entidad Primaria A).

Reglas de esta capa:
  - Solo SQL. Nada de reglas de negocio (eso va en los controllers).
  - SIEMPRE sentencias preparadas con `?` (nunca f-strings con datos del usuario),
    así se evita la inyección SQL.
  - Cada función recibe la conexión `conn` y NO hace commit: quien llama
    (el controller) decide cuándo confirmar o deshacer la transacción.
  - Devolvemos dict (o None) para que las capas de arriba no dependan de sqlite3.
"""

import sqlite3


def _a_dict(fila: sqlite3.Row | None) -> dict | None:
    """Convierte una fila sqlite3.Row en dict (o devuelve None si no hay fila)."""
    return dict(fila) if fila is not None else None


def listar(conn: sqlite3.Connection) -> list[dict]:
    """Devuelve todos los socios ordenados por nombre."""
    filas = conn.execute(
        "SELECT id, dni, nombre, email, estado FROM socios ORDER BY nombre"
    ).fetchall()
    return [dict(f) for f in filas]


def obtener_por_id(conn: sqlite3.Connection, socio_id: int) -> dict | None:
    """Busca un socio por su ID. Devuelve None si no existe."""
    fila = conn.execute(
        "SELECT id, dni, nombre, email, estado FROM socios WHERE id = ?",
        (socio_id,),  # ojo: la coma hace que sea una tupla de 1 elemento
    ).fetchone()
    return _a_dict(fila)


def obtener_por_dni(conn: sqlite3.Connection, dni: str) -> dict | None:
    """Búsqueda UNÍVOCA por DNI (Pauta Desafío A). Como dni es UNIQUE, hay 0 o 1 resultado."""
    fila = conn.execute(
        "SELECT id, dni, nombre, email, estado FROM socios WHERE dni = ?",
        (dni,),
    ).fetchone()
    return _a_dict(fila)


def crear(conn: sqlite3.Connection, dni: str, nombre: str,
          email: str | None, estado: str = "activo") -> int:
    """Inserta un socio y devuelve el ID generado.
    Si el DNI ya existe, SQLite lanza sqlite3.IntegrityError (lo maneja el controller)."""
    cursor = conn.execute(
        "INSERT INTO socios (dni, nombre, email, estado) VALUES (?, ?, ?, ?)",
        (dni, nombre, email, estado),
    )
    return cursor.lastrowid


def actualizar(conn: sqlite3.Connection, socio_id: int, dni: str, nombre: str,
               email: str | None, estado: str) -> bool:
    """Modifica un socio. Devuelve True si existía (se actualizó alguna fila)."""
    cursor = conn.execute(
        "UPDATE socios SET dni = ?, nombre = ?, email = ?, estado = ? WHERE id = ?",
        (dni, nombre, email, estado, socio_id),
    )
    return cursor.rowcount > 0
