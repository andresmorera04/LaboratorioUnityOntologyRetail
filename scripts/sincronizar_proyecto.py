"""Refleja el estado de los issues del repositorio en un GitHub Project de usuario.

Es una reconciliación completa e idempotente: añade los issues que falten, corrige la columna Status y
asigna la iteración vigente a los que no tengan ninguna.
"""

import json
import os
import urllib.request
from datetime import date, timedelta

COLUMNAS = {
    "pendiente": ["Todo", "To do", "Backlog", "Pendiente", "Por hacer"],
    "en-progreso": ["In Progress", "En progreso", "En curso"],
    "en-revision": ["In Review", "Review", "En revisión", "In Progress", "En progreso", "En curso"],
    "terminado": ["Done", "Terminado", "Hecho", "Finalizado"],
}

CONSULTA_PROYECTO = """
query($dueno: String!, $numero: Int!) {
  user(login: $dueno) { projectV2(number: $numero) {
    id
    estado: field(name: "Status") { ... on ProjectV2SingleSelectField { id options { id name } } }
    iteracion: field(name: "Iteration") { ... on ProjectV2IterationField {
      id configuration { iterations { id title startDate duration } }
    } }
  } }
}"""

AGREGAR = """
mutation($proyecto: ID!, $contenido: ID!) {
  addProjectV2ItemById(input: {projectId: $proyecto, contentId: $contenido}) { item {
    id
    iteracion: fieldValueByName(name: "Iteration") { ... on ProjectV2ItemFieldIterationValue { iterationId } }
  } }
}"""

ACTUALIZAR = """
mutation($proyecto: ID!, $item: ID!, $campo: ID!, $valor: ProjectV2FieldValue!) {
  updateProjectV2ItemFieldValue(input: {
    projectId: $proyecto, itemId: $item, fieldId: $campo, value: $valor
  }) { projectV2Item { id } }
}"""


def estado_issue(issue: dict) -> str:
    """Un issue cerrado está terminado; si está abierto, manda su etiqueta estado:*."""
    if issue["state"] == "closed":
        return "terminado"
    for etiqueta in issue["labels"]:
        nombre = etiqueta["name"].removeprefix("estado:")
        if etiqueta["name"].startswith("estado:") and nombre in COLUMNAS:
            return nombre
    return "pendiente"


def opcion_para(estado: str, opciones: dict[str, str]) -> str:
    """Devuelve el identificador de la columna del tablero que corresponde al estado."""
    disponibles = {nombre.lower(): identificador for nombre, identificador in opciones.items()}
    for candidata in COLUMNAS[estado]:
        if candidata.lower() in disponibles:
            return disponibles[candidata.lower()]
    raise ValueError(f"El tablero no tiene una columna para el estado '{estado}'. Columnas: {sorted(opciones)}")


def iteracion_vigente(iteraciones: list[dict], dia: date) -> str | None:
    """Identificador de la iteración que incluye el día. None si no hay ninguna."""
    for iteracion in iteraciones:
        inicio = date.fromisoformat(iteracion["startDate"])
        if inicio <= dia < inicio + timedelta(days=iteracion["duration"]):
            return iteracion["id"]
    return None


def _pedir(url: str, token: str, cuerpo: dict | None = None):
    peticion = urllib.request.Request(
        url,
        data=json.dumps(cuerpo).encode() if cuerpo else None,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(peticion, timeout=30) as respuesta:
        return json.load(respuesta)


def _graphql(token: str, consulta: str, **variables) -> dict:
    respuesta = _pedir("https://api.github.com/graphql", token, {"query": consulta, "variables": variables})
    if respuesta.get("errors"):
        raise RuntimeError(f"Error de GraphQL: {respuesta['errors']}")
    return respuesta["data"]


def _issues(repositorio: str, token: str):
    pagina = 1
    while True:
        lote = _pedir(
            f"https://api.github.com/repos/{repositorio}/issues?state=all&per_page=100&page={pagina}", token
        )
        yield from (issue for issue in lote if "pull_request" not in issue)
        if len(lote) < 100:
            return
        pagina += 1


def principal() -> int:
    token = os.environ.get("PROYECTO_TOKEN")
    if not token:
        print("::notice::No existe el secreto PROYECTO_TOKEN: el tablero no se sincroniza.")
        return 0
    datos = _graphql(
        token, CONSULTA_PROYECTO, dueno=os.environ["PROYECTO_PROPIETARIO"], numero=int(os.environ["PROYECTO_NUMERO"])
    )
    proyecto = datos["user"]["projectV2"]
    opciones = {opcion["name"]: opcion["id"] for opcion in proyecto["estado"]["options"]}
    campo_iteracion = proyecto["iteracion"]
    vigente = campo_iteracion and iteracion_vigente(campo_iteracion["configuration"]["iterations"], date.today())
    if not vigente:
        print("::notice::El tablero no tiene una iteración vigente: solo se sincroniza el estado.")

    for issue in _issues(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]):
        estado = estado_issue(issue)
        agregado = _graphql(token, AGREGAR, proyecto=proyecto["id"], contenido=issue["node_id"])
        item = agregado["addProjectV2ItemById"]["item"]
        cambios = {proyecto["estado"]["id"]: {"singleSelectOptionId": opcion_para(estado, opciones)}}
        if vigente and not item["iteracion"]:
            cambios[campo_iteracion["id"]] = {"iterationId": vigente}
        for campo, valor in cambios.items():
            _graphql(token, ACTUALIZAR, proyecto=proyecto["id"], item=item["id"], campo=campo, valor=valor)
        print(f"Issue #{issue['number']}: {estado}")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
