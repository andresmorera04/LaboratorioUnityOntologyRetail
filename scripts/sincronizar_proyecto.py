"""Refleja el estado de los issues del repositorio en un GitHub Project de usuario.

Es una reconciliación completa e idempotente: añade los issues que falten y corrige la columna Status.
"""

import json
import os
import urllib.request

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
    field(name: "Status") { ... on ProjectV2SingleSelectField { id options { id name } } }
  } }
}"""

AGREGAR = """
mutation($proyecto: ID!, $contenido: ID!) {
  addProjectV2ItemById(input: {projectId: $proyecto, contentId: $contenido}) { item { id } }
}"""

ACTUALIZAR = """
mutation($proyecto: ID!, $item: ID!, $campo: ID!, $opcion: String!) {
  updateProjectV2ItemFieldValue(input: {
    projectId: $proyecto, itemId: $item, fieldId: $campo, value: {singleSelectOptionId: $opcion}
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
    opciones = {opcion["name"]: opcion["id"] for opcion in proyecto["field"]["options"]}
    for issue in _issues(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]):
        estado = estado_issue(issue)
        item = _graphql(token, AGREGAR, proyecto=proyecto["id"], contenido=issue["node_id"])
        _graphql(
            token,
            ACTUALIZAR,
            proyecto=proyecto["id"],
            item=item["addProjectV2ItemById"]["item"]["id"],
            campo=proyecto["field"]["id"],
            opcion=opcion_para(estado, opciones),
        )
        print(f"Issue #{issue['number']}: {estado}")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
