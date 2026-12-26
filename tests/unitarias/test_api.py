from types import SimpleNamespace

from lab_retail.api import Api


class ClienteSimulado:
    """Responde dos páginas y guarda las consultas recibidas."""

    def __init__(self):
        self.consultas = []

    def do(self, metodo, ruta, query=None, body=None, headers=None):
        self.consultas.append(dict(query or {}))
        if "page_token" in self.consultas[-1]:
            return {"jobs": [3]}
        return {"jobs": [1, 2], "next_page_token": "siguiente"}


def test_listar_recorre_todas_las_paginas_y_conserva_el_filtro():
    cliente = ClienteSimulado()
    api = Api(SimpleNamespace(api_client=cliente))
    assert list(api.listar("/ruta", "jobs", {"name": "x"})) == [1, 2, 3]
    assert cliente.consultas == [{"name": "x"}, {"name": "x", "page_token": "siguiente"}]
