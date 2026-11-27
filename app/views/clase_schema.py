"""
app/views/clase_schema.py
-------------------------
Schemas Pydantic de la entidad Clase.
Los límites (precio >= 0, cupo >= 0, día válido, hora HH:MM) coinciden con los
CHECK de la tabla: Pydantic frena el dato en la entrada y la base es la segunda barrera.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# 00:00 a 23:59
PATRON_HORA = r"^([01]\d|2[0-3]):[0-5]\d$"


class ClaseCreate(BaseModel):
    """Datos que manda el cliente para crear o modificar una clase."""

    model_config = ConfigDict(str_strip_whitespace=True)

    nombre: str = Field(min_length=2, max_length=100, examples=["Spinning"])
    instructor: str = Field(min_length=2, max_length=100, examples=["Laura Benítez"])
    dia: Literal["Lunes", "Martes", "Miércoles", "Jueves",
                 "Viernes", "Sábado", "Domingo"] = Field(examples=["Lunes"])
    hora: str = Field(pattern=PATRON_HORA, examples=["19:00"])
    precio: float = Field(ge=0, examples=[3500.0])   # ge = greater or equal (>=)
    cupo: int = Field(ge=0, examples=[20])


class ClaseOut(ClaseCreate):
    """Lo que devuelve la API: los mismos campos más el ID."""

    id: int
