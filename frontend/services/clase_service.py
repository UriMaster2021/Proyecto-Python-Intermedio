"""
frontend/services/clase_service.py
----------------------------------
Consumo de los endpoints /clases.
"""

from frontend.services import api_client


def listar() -> list[dict]:
    return api_client.get("/clases")


def obtener(clase_id: int) -> dict:
    """Trae una clase actualizada. Lo usamos para mostrar el cupo EN TIEMPO REAL."""
    return api_client.get(f"/clases/{clase_id}")


def buscar_por_nombre(texto: str) -> list[dict]:
    """Pauta Desafío B: búsqueda parcial. Devuelve una lista (0, 1 o varios)."""
    return api_client.get("/clases/search", params={"nombre": texto})


def crear(datos: dict) -> dict:
    return api_client.post("/clases", datos)


def actualizar(clase_id: int, datos: dict) -> dict:
    return api_client.put(f"/clases/{clase_id}", datos)
