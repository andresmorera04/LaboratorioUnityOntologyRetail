"""Acceso a la API REST de Databricks.

Se usa REST en lugar de los servicios tipados del SDK porque la versión incluida en el cómputo serverless no trae
todavía dominios ni pages, y así todos los objetos se crean del mismo modo en Free Edition, Azure y AWS.
"""

from collections.abc import Iterator

ENCABEZADOS = {"Accept": "application/json", "Content-Type": "application/json"}


class Api:
    """Envoltura mínima de `WorkspaceClient.api_client`, fácil de sustituir en las pruebas."""

    def __init__(self, cliente):
        self._cliente = cliente

    def pedir(self, metodo: str, ruta: str, cuerpo: dict | None = None, consulta: dict | None = None) -> dict:
        return self._cliente.api_client.do(metodo, ruta, query=consulta, body=cuerpo, headers=ENCABEZADOS) or {}

    def listar(self, ruta: str, campo: str, consulta: dict | None = None) -> Iterator[dict]:
        """Recorre todas las páginas de una lista."""
        parametros = dict(consulta or {})
        while True:
            respuesta = self.pedir("GET", ruta, consulta=parametros)
            yield from respuesta.get(campo, [])
            if not respuesta.get("next_page_token"):
                return
            parametros["page_token"] = respuesta["next_page_token"]

    def carpeta_personal(self) -> str:
        return f"/Workspace/Users/{self.pedir('GET', '/api/2.0/preview/scim/v2/Me')['userName']}"


def codigo_error(error: Exception) -> str:
    """Código de error de Databricks, por ejemplo ALREADY_EXISTS. Vacío si la excepción no lo trae."""
    return str(getattr(error, "error_code", "") or "")
