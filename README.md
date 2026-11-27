# Gimnasio Tecno3F — TPI

Sistema de gestión de inscripciones a clases de un gimnasio. Trabajo Práctico Integrador de Tecno3F.

**Autores:** Tomas Damian Uriel y Alejo Almiron Sabugo.

La consigna del trabajo está en [`trabajo final v2.pdf`](trabajo%20final%20v2.pdf).

- **Backend:** API REST con **FastAPI**, arquitectura **MVC** (routes / controllers / models / views) y **SQLite nativo** (`sqlite3`, sin ORM).
- **Frontend:** aplicación de escritorio en **Tkinter** con diseño modular (components / services / views). Consume la API con `requests`.

La operación transaccional es la **inscripción**: una cabecera (socio, fecha, total) con su detalle (clases, cantidad de lugares y precio). El **cupo** de cada clase funciona como el "stock" y se descuenta en la misma transacción.

---

## Requisitos

- **Python 3.10 o superior.** Tkinter viene incluido con el instalador oficial de Python para Windows.
- Git (para clonar el repositorio).

## Instalación y configuración del entorno

Los comandos son para **Windows / PowerShell**, ejecutados desde la carpeta del proyecto.

```powershell
# 1. Clonar el repositorio y entrar a la carpeta
git clone <URL-del-repositorio>
cd <carpeta-del-repositorio>

# 2. Crear el entorno virtual
python -m venv .venv

# 3. Activarlo
.venv\Scripts\Activate.ps1
```

> Si PowerShell bloquea la ejecución de scripts, ejecutar una sola vez:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y volver a activar.

```powershell
# 4. Instalar las dependencias (versiones fijas)
pip install -r requirements.txt
```

No hace falta configurar la base de datos: el archivo `gimnasio.db` **se crea solo** la primera vez que se levanta el servidor, con datos de prueba incluidos.

## Cómo ejecutar

Se necesitan **dos terminales**, ambas con el entorno virtual activado.

**Terminal 1 — Servidor (backend):**

```powershell
python main.py
```

La API queda disponible en `http://127.0.0.1:8000`. La documentación interactiva (Swagger) está en **http://127.0.0.1:8000/docs**.

**Terminal 2 — Aplicación de escritorio (frontend):**

```powershell
python run_gui.py
```

Abajo a la izquierda, la barra lateral indica **● API conectada** si el servidor está activo. Si no, muestra un aviso en rojo; al hacer clic en el aviso se reintenta la conexión.

> **Reiniciar los datos:** cerrar el servidor, borrar `gimnasio.db` y volver a ejecutar `python main.py`.

---

## Estructura del proyecto

```
TPI/
├── app/                        # Backend (MVC)
│   ├── controllers/            # Reglas de negocio y transacción (commit / rollback)
│   ├── models/                 # Acceso a datos: SQL con parámetros "?"
│   ├── routes/                 # Endpoints REST (APIRouter)
│   ├── views/                  # Schemas Pydantic (validación de entrada y salida)
│   └── database.py             # Conexión, creación de tablas y datos de prueba
├── frontend/                   # Frontend de escritorio (Tkinter)
│   ├── components/             # cards.py, forms.py, sidebar.py (componentes reutilizables)
│   ├── services/               # Consumo de la API con requests
│   ├── views/                  # Pantallas (incluida la Pauta Desafío)
│   ├── config.py               # URL de la API, colores, fuentes
│   └── app.py                  # MainWindow: orquestador y navegación
├── main.py                     # Levanta el servidor Uvicorn
├── run_gui.py                  # Lanza la aplicación de escritorio
└── requirements.txt            # Dependencias con versión fija
```

**Flujo de una petición:** vista Tkinter → service (`requests`) → route → controller → model → SQLite.

---

## Modelo de datos

| Tabla | Rol | Campos principales |
|---|---|---|
| `socios` | Entidad A | `id`, `dni` (UNIQUE), `nombre`, `email`, `estado` (`activo`/`inactivo`) |
| `clases` | Entidad B | `id`, `nombre`, `instructor`, `dia`, `hora`, `precio` (≥ 0), `cupo` (≥ 0); UNIQUE(`nombre`, `dia`, `hora`) |
| `inscripciones` | Cabecera | `id`, `socio_id` (FK), `fecha`, `total` | estado (confirmada/anulada)
| `detalle_inscripcion` | Detalle | `id`, `inscripcion_id` (FK, ON DELETE CASCADE), `clase_id` (FK), `cantidad` (> 0), `precio_unitario`; UNIQUE(`inscripcion_id`, `clase_id`) |

Integridad: `PRAGMA foreign_keys = ON` en cada conexión, restricciones `CHECK` y `UNIQUE` en la base, y validación previa con Pydantic.

## Reglas de negocio

1. Un socio **inactivo** no puede inscribirse → `400`.
2. No se pueden reservar más lugares que el **cupo disponible**. El cupo se valida y descuenta **dentro de la misma transacción** que crea la cabecera y el detalle → `400` y **rollback**.
3. Máximo **2 lugares por clase** en cada inscripción (socio + invitado) → `400`.
4. La misma clase **no puede repetirse** en una inscripción → `400`.
5. Una inscripción se puede **anular** una sola vez; al anularla se **devuelven los cupos** en la misma transacción → 400 si ya estaba anulada.

**Atomicidad:** la inscripción se procesa con una sola conexión, dentro de un `try...except`. Si cualquier paso falla, `conn.rollback()` deshace todo: no queda una cabecera sin detalle ni un cupo descontado a medias. Si todo sale bien, un único `commit` confirma todo junto.

## Endpoints

| Método | Ruta | Descripción | Códigos |
|---|---|---|---|
| GET | `/socios` | Listar socios | 200 |
| GET | `/socios/search?dni=` | **Búsqueda unívoca por DNI** (Pauta A) | 200 / 400 / 404 |
| GET | `/socios/{id}` | Obtener socio | 200 / 404 |
| POST | `/socios` | Crear socio | 201 / 400 |
| PUT | `/socios/{id}` | Modificar socio | 200 / 400 / 404 |
| GET | `/clases` | Listar clases | 200 |
| GET | `/clases/search?nombre=` | **Búsqueda parcial** con `LIKE %texto%` (Pauta B) | 200 / 400 |
| GET | `/clases/{id}` | Obtener clase (cupo actualizado) | 200 / 404 |
| POST | `/clases` | Crear clase | 201 / 400 |
| PUT | `/clases/{id}` | Modificar clase | 200 / 400 / 404 |
| GET | `/inscripciones` | Historial (cabeceras) | 200 |
| GET | `/inscripciones/{id}` | Inscripción con su detalle | 200 / 404 |
| POST | `/inscripciones` | **Crear inscripción** (transacción) | 201 / 400 / 404 |
| PATCH | /inscripciones/{id}/anular | Anular inscripción y devolver cupos (transacción) | 200 / 400 / 404 |

Los errores de validación de datos se devuelven como `400` (no `422`), con el formato `{"detail": "mensaje"}`.

Ejemplo de cuerpo para `POST /inscripciones` (el precio y el total los calcula el servidor):

```json
{ "socio_id": 1, "items": [ { "clase_id": 4, "cantidad": 2 }, { "clase_id": 1, "cantidad": 1 } ] }
```

## Pauta Desafío (pantalla "Nueva inscripción")

No se usan desplegables con listas completas de socios o clases.

- **Requerimiento A — búsqueda unívoca:** campo de **DNI** + botón **Buscar** (o tecla **Enter**) → `GET /socios/search`. Si el socio existe, queda **fijado** y se muestran su ID, nombre y estado con confirmación visual (**✓ en verde**). Si no existe, se muestra un aviso en pantalla y la aplicación sigue funcionando.
- **Requerimiento B — búsqueda parcial:** campo de texto en lugar de un selector de clases → `GET /clases/search`. Con **un resultado**, la clase se selecciona directamente; con **varios**, se muestra un listado para elegir. Antes de habilitar la cantidad y el botón **Agregar**, se muestran el **ID**, el **precio unitario** y el **cupo en tiempo real** (se vuelve a consultar la clase a la API).

## Datos de prueba

Se cargan automáticamente si las tablas están vacías.

| Socio | DNI | Estado |
|---|---|---|
| Santiago Gómez | 40123456 | activo |
| Melina Figueroa | 38999888 | activo |
| Carlos Rossi | 35111222 | **inactivo** (prueba la regla 1) |

| Clase | Día y hora | Precio | Cupo |
|---|---|---|---|
| Spinning | Lunes 19:00 | $ 3.500 | 20 |
| Spinning | Jueves 20:00 | $ 3.500 | 2 (prueba la regla 2) |
| Funcional | Martes 18:00 | $ 3.000 | 15 |
| Yoga | Sábado 10:00 | $ 2.800 | 12 |
| Crossfit | Miércoles 19:00 | $ 4.000 | **0** (prueba la regla 2) |

**Recorrido sugerido:**

1. Buscar el DNI `11111111`: aviso de socio inexistente.
2. Buscar el DNI `40123456`: Santiago queda fijado (✓ verde).
3. Buscar la clase `yoga`: un resultado, se selecciona directamente.
4. Buscar la clase `spin`: dos resultados, se elige uno del listado.
5. Buscar la clase `cross`: aviso de clase sin cupo.
6. Confirmar la inscripción y revisarla en **Historial**.
7. Fijar a Carlos (`35111222`) e intentar inscribirlo: el servidor lo rechaza (regla 1).
