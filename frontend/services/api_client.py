"""
frontend/services/api_client.py
-------------------------------
Cliente HTTP genérico: el ÚNICO archivo del frontend que usa `requests` directamente.

Todas las respuestas de error (servidor apagado, timeout, 400, 404...) se
transforman en una sola excepción, ApiError, con un mensaje legible.
Así las vistas solo tienen que hacer:

    try:
        datos = algun_service.algo()
    except ApiError as e:
        mostrar_error(e.mensaje)

y la aplicación nunca se "rompe" por un problema de red.
"""

import requests

from frontend.config import API_URL, TIMEOUT


class ApiError(Exception):
    """Error al hablar con la API. `status` es el código HTTP (None si no hubo respuesta)."""

    def __init__(self, mensaje: str, status: int | None = None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.status = status


def _request(metodo: str, ruta: str, **kwargs):
    """Hace la petición y devuelve el JSON de la respuesta, o lanza ApiError."""
    url = f"{API_URL}{ruta}"
    try:
        respuesta = requests.request(metodo, url, timeout=TIMEOUT, **kwargs)
    except requests.ConnectionError:
        raise ApiError("No se pudo conectar con el servidor. ¿Está corriendo 'python main.py'?")
    except requests.Timeout:
        raise ApiError("El servidor tardó demasiado en responder.")

    if respuesta.status_code >= 400:
        # Nuestro backend siempre responde errores como {"detail": "mensaje"}
        try:
            detalle = respuesta.json().get("detail", respuesta.text)
        except ValueError:
            detalle = respuesta.text
        raise ApiError(str(detalle), respuesta.status_code)

    return respuesta.json()


# Atajos por método HTTP.
# `params` arma el query string (?dni=...) codificando bien los caracteres especiales.
def get(ruta: str, params: dict | None = None):
    return _request("GET", ruta, params=params)


def post(ruta: str, datos: dict):
    return _request("POST", ruta, json=datos)


def put(ruta: str, datos: dict):
    return _request("PUT", ruta, json=datos)

def patch(ruta: str, datos: dict | None = None):
    return _request("PATCH", ruta, json=datos)

def servidor_disponible() -> bool:
    """True si la API responde. Se usa para el indicador de conexión de la barra lateral."""
    try:
        requests.get(f"{API_URL}/openapi.json", timeout=TIMEOUT)
        return True
    except requests.RequestException:
        return False
