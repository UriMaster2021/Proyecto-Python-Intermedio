"""
frontend/config.py
------------------
Configuración central del frontend: dirección de la API, apariencia y textos.
Si cambia el puerto del servidor o un color, se modifica SOLO acá.
"""

# ---------------------------------------------------------------- API
API_URL = "http://127.0.0.1:8000"

# (timeout de conexión, timeout de lectura) en segundos.
# El de conexión es corto a propósito: si el servidor está apagado, en Windows
# cada intento espera el timeout completo, y no queremos congelar la ventana.
TIMEOUT = (1, 5)

# ---------------------------------------------------------------- Reglas (espejo del backend)
# El frontend lo usa para PREVENIR errores (limitar la cantidad elegible).
# Quien GARANTIZA la regla 3 es el backend (inscripcion_controller).
MAX_LUGARES_POR_CLASE = 2

# Días válidos para una clase (mismos que acepta el backend)
DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

# ---------------------------------------------------------------- Ventana
APP_TITULO = "Gimnasio Tecno3F"
APP_TAMANIO = "1100x680"
APP_TAMANIO_MINIMO = (900, 600)

# ---------------------------------------------------------------- Colores
COLORES = {
    # barra lateral
    "sidebar_bg": "#1f2937",
    "sidebar_fg": "#e5e7eb",
    "sidebar_hover": "#374151",
    "sidebar_activo": "#2563eb",
    # contenido
    "fondo": "#f3f4f6",
    "card_bg": "#ffffff",
    "borde": "#d1d5db",
    "texto": "#111827",
    "texto_suave": "#6b7280",
    "primario": "#2563eb",
    # mensajes de estado
    "ok": "#15803d",      # verde (confirmación ✓)
    "error": "#b91c1c",   # rojo
    "aviso": "#b45309",   # naranja
}

# ---------------------------------------------------------------- Fuentes
FUENTE = ("Segoe UI", 10)
FUENTE_NEGRITA = ("Segoe UI", 10, "bold")
FUENTE_SUBTITULO = ("Segoe UI", 12, "bold")
FUENTE_TITULO = ("Segoe UI", 18, "bold")
