"""
app/database.py
---------------
Capa de acceso a la base de datos (SQLite nativo, sin ORM).

Responsabilidades:
  1. Saber DÓNDE está el archivo .db y CÓMO abrir una conexión bien configurada.
  2. Crear las 4 tablas si no existen (init_db).
  3. Cargar datos de prueba solo si las tablas están vacías (seed).

El resto del sistema (models) pide conexiones con get_connection() y nunca
llama a sqlite3.connect() por su cuenta. Así la configuración está en un solo lugar.
"""

import sqlite3
from pathlib import Path

# La base queda en la raíz del proyecto (TPI/gimnasio.db).
# Path(__file__) = .../TPI/app/database.py -> .parent.parent = .../TPI
DB_PATH = Path(__file__).resolve().parent.parent / "gimnasio.db"


def get_connection() -> sqlite3.Connection:
    """Abre una conexión nueva a SQLite con la configuración obligatoria."""
    conn = sqlite3.connect(DB_PATH)

    # Permite acceder a las columnas por nombre: fila["nombre"] en vez de fila[1].
    conn.row_factory = sqlite3.Row

    # SQLite trae las claves foráneas DESACTIVADAS por defecto, y se activan
    # por conexión. Sin esto, podríamos inscribir a un socio_id que no existe.
    conn.execute("PRAGMA foreign_keys = ON;")

    return conn


# ---------------------------------------------------------------------------
# Esquema: 4 tablas
#   socios (Entidad A) ---< inscripciones (Cabecera) ---< detalle_inscripcion >--- clases (Entidad B)
# La relación N a M entre socios/inscripciones y clases se descompone en la tabla detalle.
# Los CHECK y UNIQUE hacen que la BASE también defienda la integridad,
# no solo el código Python (doble barrera).
# ---------------------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS socios (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    dni     TEXT    NOT NULL UNIQUE,              -- criterio unívoco (Pauta A)
    nombre  TEXT    NOT NULL,
    email   TEXT,
    estado  TEXT    NOT NULL DEFAULT 'activo'
            CHECK (estado IN ('activo', 'inactivo'))
);

CREATE TABLE IF NOT EXISTS clases (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre      TEXT    NOT NULL,
    instructor  TEXT    NOT NULL,
    dia         TEXT    NOT NULL
                CHECK (dia IN ('Lunes', 'Martes', 'Miércoles', 'Jueves',
                               'Viernes', 'Sábado', 'Domingo')),
    hora        TEXT    NOT NULL                     -- formato 'HH:MM' (ej: '19:00')
                CHECK (hora GLOB '[0-2][0-9]:[0-5][0-9]'),
    precio      REAL    NOT NULL CHECK (precio >= 0),
    cupo        INTEGER NOT NULL CHECK (cupo >= 0),  -- el "stock" del gimnasio
    -- No puede haber dos veces la misma clase el mismo día a la misma hora.
    UNIQUE (nombre, dia, hora)
);

CREATE TABLE IF NOT EXISTS inscripciones (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    socio_id  INTEGER NOT NULL,
    fecha     TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    total     REAL    NOT NULL DEFAULT 0 CHECK (total >= 0),
    estado    TEXT    NOT NULL DEFAULT 'confirmada'
              CHECK (estado IN ('confirmada', 'anulada')),
    FOREIGN KEY (socio_id) REFERENCES socios(id)
);

CREATE TABLE IF NOT EXISTS detalle_inscripcion (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    inscripcion_id   INTEGER NOT NULL,
    clase_id         INTEGER NOT NULL,
    cantidad         INTEGER NOT NULL CHECK (cantidad > 0),
    precio_unitario  REAL    NOT NULL CHECK (precio_unitario >= 0),
    -- Si se borra la cabecera, se borran sus renglones automáticamente.
    FOREIGN KEY (inscripcion_id) REFERENCES inscripciones(id) ON DELETE CASCADE,
    FOREIGN KEY (clase_id)       REFERENCES clases(id),
    -- Regla 4: la misma clase no puede repetirse en una inscripción.
    UNIQUE (inscripcion_id, clase_id)
);
"""

# Datos de prueba pensados para probar cada regla y la Pauta Desafío.
SOCIOS_SEED = [
    ("40123456", "Santiago Gómez", "santiago@mail.com", "activo"),
    ("38999888", "Melina Figueroa", "melina@mail.com", "activo"),
    ("35111222", "Carlos Rossi", "carlos@mail.com", "inactivo"),  # regla 1
]

# (nombre, instructor, dia, hora, precio, cupo)
CLASES_SEED = [
    ("Spinning", "Laura Benítez", "Lunes", "19:00", 3500.0, 20),
    ("Spinning", "Laura Benítez", "Jueves", "20:00", 3500.0, 2),     # regla 2 (cupo justo)
    ("Funcional", "Diego Acosta", "Martes", "18:00", 3000.0, 15),
    ("Yoga", "Sofía Ramírez", "Sábado", "10:00", 2800.0, 12),
    ("Crossfit", "Martín Duarte", "Miércoles", "19:00", 4000.0, 0),  # regla 2 (sin cupo)
]


def _seed(conn: sqlite3.Connection) -> None:
    """Inserta datos de prueba SOLO si la tabla correspondiente está vacía."""
    if conn.execute("SELECT COUNT(*) FROM socios").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO socios (dni, nombre, email, estado) VALUES (?, ?, ?, ?)",
            SOCIOS_SEED,
        )

    if conn.execute("SELECT COUNT(*) FROM clases").fetchone()[0] == 0:
        conn.executemany(
            """INSERT INTO clases (nombre, instructor, dia, hora, precio, cupo)
               VALUES (?, ?, ?, ?, ?, ?)""",
            CLASES_SEED,
        )


def _verificar_esquema(conn: sqlite3.Connection) -> None:
    """CREATE TABLE IF NOT EXISTS no modifica tablas que ya existen. Si la base
    se creó con una versión anterior (clases sin dia/hora), avisamos claro."""
    columnas = {fila["name"] for fila in conn.execute("PRAGMA table_info(inscripciones)")}
    if columnas and "estado" not in columnas:
        raise RuntimeError(
            f"La base {DB_PATH.name} tiene un esquema viejo (inscripciones sin estado). "
            "Borrá ese archivo y volvé a iniciar: se recrea solo con los datos de prueba."
        )


def init_db() -> None:
    """Crea las tablas (si no existen) y carga el seed. Se llama al iniciar el servidor."""
    conn = get_connection()
    try:
        _verificar_esquema(conn)
        conn.executescript(SCHEMA)
        _seed(conn)
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


# Permite probar este archivo solo: python -m app.database
if __name__ == "__main__":
    init_db()
    conn = get_connection()
    print("Base creada en:", DB_PATH)
    print("foreign_keys =", conn.execute("PRAGMA foreign_keys").fetchone()[0])
    for tabla in ("socios", "clases", "inscripciones", "detalle_inscripcion"):
        total = conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]
        print(f"  {tabla}: {total} filas")
    conn.close()
