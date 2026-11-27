"""
app/views/socio_schema.py
-------------------------
Schemas Pydantic de la entidad Socio.

En nuestro MVC, la "view" del backend define la FORMA de los datos que
entran (request) y salen (response) de la API. Pydantic valida el formato
automáticamente; las reglas de negocio quedan para el controller.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# Solo dígitos, entre 7 y 8 (DNI argentino). Se guarda como texto para no
# perder ceros a la izquierda y porque no se hacen cuentas con él.
PATRON_DNI = r"^\d{7,8}$"

# Validación simple de email (algo@algo.algo) sin agregar librerías extra.
PATRON_EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class SocioCreate(BaseModel):
    """Datos que manda el cliente para crear o modificar un socio."""

    # Quita espacios al principio y al final de todos los textos.
    model_config = ConfigDict(str_strip_whitespace=True)

    dni: str = Field(pattern=PATRON_DNI, examples=["40123456"])
    nombre: str = Field(min_length=2, max_length=100, examples=["Santiago Gómez"])
    email: str | None = Field(default=None, pattern=PATRON_EMAIL,
                              examples=["santiago@mail.com"])
    # Literal: solo acepta exactamente uno de estos dos valores.
    estado: Literal["activo", "inactivo"] = "activo"


class SocioOut(SocioCreate):
    """Lo que devuelve la API: los mismos campos más el ID generado por la base."""

    id: int
