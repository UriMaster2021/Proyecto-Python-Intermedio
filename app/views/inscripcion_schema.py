"""
app/views/inscripcion_schema.py
-------------------------------
Schemas Pydantic de la operación transaccional (Cabecera + Detalle).

Ejemplo de lo que manda el frontend para inscribirse:
    {
        "socio_id": 1,
        "items": [
            {"clase_id": 4, "cantidad": 2},
            {"clase_id": 1, "cantidad": 1}
        ]
    }

Notar que el cliente NO manda precios ni total: los calcula el backend
con los datos de la base. Así nadie puede "inventarse" un precio.

Las reglas 3 (máx. 2 lugares por clase) y 4 (clase repetida) NO se validan
acá a propósito: si falla Pydantic, FastAPI responde 422, y la consigna pide
400 para reglas de negocio. Por eso van en el controller.
"""

from pydantic import BaseModel, Field


# ------------------------------------------------------------------ entrada

class DetalleItemIn(BaseModel):
    """Un renglón del carrito: qué clase y cuántos lugares."""

    clase_id: int = Field(gt=0)    # gt = greater than (>)
    cantidad: int = Field(gt=0)    # formato: al menos 1 (el máximo lo controla el controller)


class InscripcionCreate(BaseModel):
    """Cabecera + lista de renglones. Debe traer al menos una clase."""

    socio_id: int = Field(gt=0)
    items: list[DetalleItemIn] = Field(min_length=1)


# ------------------------------------------------------------------ salida

class DetalleOut(BaseModel):
    """Un renglón del detalle tal como quedó guardado."""

    id: int
    clase_id: int
    clase_nombre: str
    clase_dia: str
    clase_hora: str
    cantidad: int
    precio_unitario: float
    subtotal: float


class InscripcionOut(BaseModel):
    """Cabecera de una inscripción (para el historial)."""

    id: int
    fecha: str
    total: float
    estado: str
    socio_id: int
    socio_dni: str
    socio_nombre: str


class InscripcionDetalladaOut(InscripcionOut):
    """Cabecera + sus renglones (respuesta al crear o al consultar una inscripción)."""

    items: list[DetalleOut]
