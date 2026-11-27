"""
app/routes/clase_routes.py
--------------------------
Endpoints REST de Clases. Igual que en socios: /search va antes que /{clase_id}.
"""

from fastapi import APIRouter, Query

from app.controllers import clase_controller
from app.views.clase_schema import ClaseCreate, ClaseOut

router = APIRouter(prefix="/clases", tags=["Clases"])


@router.get("", response_model=list[ClaseOut])
def listar_clases():
    return clase_controller.listar_clases()


@router.get("/search", response_model=list[ClaseOut])
def buscar_clases_por_nombre(nombre: str = Query(min_length=1, description="Texto parcial del nombre")):
    """Pauta Desafío B: búsqueda parcial (LIKE %texto%). Devuelve una lista (puede estar vacía)."""
    return clase_controller.buscar_por_nombre(nombre)


@router.get("/{clase_id}", response_model=ClaseOut)
def obtener_clase(clase_id: int):
    return clase_controller.obtener_clase(clase_id)


@router.post("", response_model=ClaseOut, status_code=201)
def crear_clase(datos: ClaseCreate):
    return clase_controller.crear_clase(datos)


@router.put("/{clase_id}", response_model=ClaseOut)
def actualizar_clase(clase_id: int, datos: ClaseCreate):
    return clase_controller.actualizar_clase(clase_id, datos)
