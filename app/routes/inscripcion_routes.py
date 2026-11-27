"""
app/routes/inscripcion_routes.py
--------------------------------
Endpoints REST de Inscripciones (operación transaccional).
"""

from fastapi import APIRouter

from app.controllers import inscripcion_controller
from app.views.inscripcion_schema import (InscripcionCreate, InscripcionDetalladaOut,
                                          InscripcionOut)

router = APIRouter(prefix="/inscripciones", tags=["Inscripciones"])


@router.get("", response_model=list[InscripcionOut])
def listar_inscripciones():
    """Historial (solo cabeceras)."""
    return inscripcion_controller.listar_inscripciones()


@router.get("/{inscripcion_id}", response_model=InscripcionDetalladaOut)
def obtener_inscripcion(inscripcion_id: int):
    """Una inscripción con su detalle."""
    return inscripcion_controller.obtener_inscripcion(inscripcion_id)


@router.post("", response_model=InscripcionDetalladaOut, status_code=201)
def crear_inscripcion(datos: InscripcionCreate):
    """Crea cabecera + detalle y descuenta cupos en UNA transacción (rollback ante error)."""
    return inscripcion_controller.crear_inscripcion(datos)

@router.patch("/{inscripcion_id}/anular", response_model=InscripcionDetalladaOut)
def anular_inscripcion(inscripcion_id: int):
    """Anula la inscripción y devuelve los cupos en UNA transacción (rollback ante error)."""
    return inscripcion_controller.anular_inscripcion(inscripcion_id)