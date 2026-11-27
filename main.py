"""
main.py
-------
Punto de entrada del BACKEND. Arma la aplicación FastAPI y levanta Uvicorn.

Uso (con el venv activado, parado en la carpeta TPI):
    python main.py
Documentación interactiva de la API:
    http://127.0.0.1:8000/docs
"""

from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.database import init_db
from app.routes import clase_routes, inscripcion_routes, socio_routes


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Se ejecuta una vez al arrancar el servidor: crea tablas y seed si hace falta."""
    init_db()
    yield  # acá el servidor queda atendiendo peticiones hasta que se apaga


app = FastAPI(
    title="TPI Tecno3F - Gimnasio",
    description="API REST para gestionar socios, clases e inscripciones.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def validacion_a_400(request: Request, exc: RequestValidationError):
    """Por defecto FastAPI responde 422 cuando Pydantic rechaza un dato.
    La consigna pide códigos 200/201/400/404, así que lo convertimos a 400
    con un mensaje legible, con el mismo formato {"detail": "..."} que usan
    los HTTPException de los controllers (así el frontend los trata igual)."""
    mensajes = []
    for error in exc.errors():
        # loc es algo como ("body", "dni") o ("query", "nombre"): nos quedamos con el campo
        campo = ".".join(str(parte) for parte in error["loc"][1:]) or "petición"
        mensajes.append(f"{campo}: {error['msg']}")
    return JSONResponse(status_code=400, content={"detail": " | ".join(mensajes)})


# Registramos las rutas de cada entidad
app.include_router(socio_routes.router)
app.include_router(clase_routes.router)
app.include_router(inscripcion_routes.router)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
