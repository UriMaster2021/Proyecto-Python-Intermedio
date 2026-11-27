"""
app/routes/socio_routes.py
--------------------------
Endpoints REST de Socios. Las rutas son "delgadas": reciben la petición,
llaman al controller y devuelven su resultado. No tienen lógica de negocio.

IMPORTANTE: /search se declara ANTES que /{socio_id}. FastAPI prueba las rutas
en orden; si /{socio_id} estuviera primero, tomaría "search" como un ID.
"""

from fastapi import APIRouter, Query

from app.controllers import socio_controller
from app.views.socio_schema import SocioCreate, SocioOut

# prefix: todas las rutas de este archivo empiezan con /socios
# tags: agrupa los endpoints en la documentación /docs
router = APIRouter(prefix="/socios", tags=["Socios"])


@router.get("", response_model=list[SocioOut])
def listar_socios():
    return socio_controller.listar_socios()


@router.get("/search", response_model=SocioOut)
def buscar_socio_por_dni(dni: str = Query(min_length=1, description="DNI exacto del socio")):
    """Pauta Desafío A: búsqueda unívoca por DNI. 200 si existe, 404 si no."""
    return socio_controller.buscar_por_dni(dni)


@router.get("/{socio_id}", response_model=SocioOut)
def obtener_socio(socio_id: int):
    return socio_controller.obtener_socio(socio_id)


@router.post("", response_model=SocioOut, status_code=201)
def crear_socio(datos: SocioCreate):
    return socio_controller.crear_socio(datos)


@router.put("/{socio_id}", response_model=SocioOut)
def actualizar_socio(socio_id: int, datos: SocioCreate):
    return socio_controller.actualizar_socio(socio_id, datos)
