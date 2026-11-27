"""
frontend/services/socio_service.py
----------------------------------
Consumo de los endpoints /socios. Las vistas usan estas funciones y nunca
escriben URLs ni usan `requests` directamente.
"""

from frontend.services import api_client
from frontend.services.api_client import ApiError


def listar() -> list[dict]:
    return api_client.get("/socios")


def buscar_por_dni(dni: str) -> dict | None:
    """Pauta Desafío A. Devuelve el socio, o None si no existe (404).

    Convertimos el 404 en None porque "no existe" es un resultado esperado
    de una búsqueda, no una falla: la vista muestra un aviso y sigue.
    Otros errores (400, servidor apagado) sí se propagan como ApiError.
    """
    try:
        return api_client.get("/socios/search", params={"dni": dni})
    except ApiError as error:
        if error.status == 404:
            return None
        raise


def crear(datos: dict) -> dict:
    return api_client.post("/socios", datos)


def actualizar(socio_id: int, datos: dict) -> dict:
    return api_client.put(f"/socios/{socio_id}", datos)
