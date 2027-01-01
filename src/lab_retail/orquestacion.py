"""Jobs del laboratorio. Hay uno por escenario, porque entre ambos una persona debe registrar sus preguntas, y otro para
exportar la ontología, que no forma parte de la comparación.

Las tareas son notebooks sin clúster definido, así que se ejecutan en cómputo serverless.
"""

from lab_retail.api import Api
from lab_retail.configuracion import Laboratorio

RUTA = "/api/2.2/jobs"
ANTES = "Laboratorio retail 1: escenario antes"
DESPUES = "Laboratorio retail 2: escenario después"
EXPORTAR = "Laboratorio retail 3: exportar ontología"
# Una carga interrumpida continúa en el primer mes pendiente, por lo que reintentar es seguro.
REINTENTOS_DE_CARGA = 2


def _tarea(clave: str, notebook: str, depende: tuple[str, ...] = (), reintentos: int = 0, **parametros) -> dict:
    return {
        "task_key": clave,
        "depends_on": [{"task_key": d} for d in depende],
        "max_retries": reintentos,
        "notebook_task": {"notebook_path": notebook, "source": "WORKSPACE", "base_parameters": parametros},
    }


def definiciones(lab: Laboratorio, carpeta: str, warehouse: str = "") -> dict[str, dict]:
    """Configuración de los tres jobs. `carpeta` es la ruta de `notebooks/` en el workspace."""

    def tarea(clave, notebook, *args, **kwargs):
        return _tarea(clave, f"{carpeta}/{notebook}", *args, **kwargs)

    carga = {"reintentos": REINTENTOS_DE_CARGA}
    tareas = {
        ANTES: [
            tarea("preparar", "00_preparar"),
            tarea("bronce_maestros", "01_bronce", ("preparar",), **carga, parte="maestros"),
            tarea("bronce_ventas", "01_bronce", ("bronce_maestros",), **carga, parte="ventas"),
            tarea("bronce_operacion", "01_bronce", ("bronce_maestros",), **carga, parte="operacion"),
            tarea("plata", "02_plata", ("bronce_ventas", "bronce_operacion"), **carga),
            tarea("oro", "03_oro", ("plata",)),
            tarea("escenario_antes", "04_escenario_antes", ("oro",)),
        ],
        DESPUES: [
            tarea("capa_semantica", "05_capa_semantica"),
            tarea("agente_y_tablero", "06_agente_y_tablero", ("capa_semantica",)),
            tarea("ontologia", "07_ontologia", ("agente_y_tablero",)),
            tarea("validar", "08_validar_despues", ("capa_semantica",)),
        ],
        EXPORTAR: [tarea("exportar_ontologia", "11_exportar_ontologia")],
    }
    parametros = {"catalogo": lab.catalogo, "perfil": lab.nombre_perfil, "warehouse_id": warehouse}
    return {
        nombre: {
            "name": nombre,
            "max_concurrent_runs": 1,
            "parameters": [{"name": n, "default": v} for n, v in parametros.items()],
            "tasks": lista,
        }
        for nombre, lista in tareas.items()
    }


def buscar(api: Api, nombre: str) -> int | None:
    for job in api.listar(f"{RUTA}/list", "jobs", {"name": nombre}):
        if job["settings"]["name"] == nombre:
            return job["job_id"]
    return None


def publicar(api: Api, lab: Laboratorio, carpeta: str, warehouse: str = "") -> dict[str, int]:
    """Crea o actualiza los jobs y devuelve sus identificadores."""
    identificadores = {}
    for nombre, configuracion in definiciones(lab, carpeta, warehouse).items():
        existente = buscar(api, nombre)
        if existente:
            api.pedir("POST", f"{RUTA}/reset", {"job_id": existente, "new_settings": configuracion})
        else:
            existente = api.pedir("POST", f"{RUTA}/create", configuracion)["job_id"]
        identificadores[nombre] = existente
    return identificadores


def ejecutar(api: Api, identificador: int) -> int:
    return api.pedir("POST", f"{RUTA}/run-now", {"job_id": identificador})["run_id"]


def eliminar(api: Api, nombre: str) -> None:
    identificador = buscar(api, nombre)
    if identificador:
        api.pedir("POST", f"{RUTA}/delete", {"job_id": identificador})
