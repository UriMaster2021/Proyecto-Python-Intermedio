"""
frontend/services/inscripcion_service.py
----------------------------------------
Consumo de los endpoints /inscripciones.
"""

from frontend.services import api_client


def listar() -> list[dict]:
    return api_client.get("/inscripciones")


def obtener(inscripcion_id: int) -> dict:
    """Cabecera + detalle de una inscripción."""
    return api_client.get(f"/inscripciones/{inscripcion_id}")


def crear(socio_id: int, items: list[dict]) -> dict:
    """items = [{"clase_id": 4, "cantidad": 2}, ...]. Precios y total los calcula el backend."""
    return api_client.post("/inscripciones", {"socio_id": socio_id, "items": items})

def anular(inscripcion_id: int) -> dict:
    """Anula la inscripción: el backend devuelve los cupos en una transacción."""
    return api_client.patch(f"/inscripciones/{inscripcion_id}/anular")