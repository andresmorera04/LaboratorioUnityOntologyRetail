import json

import pytest
from api_simulada import ApiSimulada

from lab_retail import tableros as t


def componentes(definicion):
    return [c for p in definicion["pages"] for c in p["layout"]]


def comprobar(definicion):
    """Reglas del formato de tableros que, si se incumplen, dejan la página en blanco o el gráfico sin datos."""
    conjuntos = {c["name"] for c in definicion["datasets"]}
    ocupadas = set()
    nombres = [c["widget"]["name"] for c in componentes(definicion)]
    assert len(nombres) == len(set(nombres))
    for pagina in definicion["pages"]:
        assert (pagina["pageType"], pagina["layoutVersion"]) == ("PAGE_TYPE_CANVAS", "GRID_V1")
    for c in componentes(definicion):
        p = c["position"]
        assert p["x"] + p["width"] <= 12
        celdas = {(x, y) for x in range(p["x"], p["x"] + p["width"]) for y in range(p["y"], p["y"] + p["height"])}
        assert not celdas & ocupadas
        ocupadas |= celdas
        if "spec" not in c["widget"]:
            continue
        consulta = c["widget"]["queries"][0]["query"]
        assert consulta["datasetName"] in conjuntos
        campos = {f["name"] for f in consulta["fields"]}
        ejes = c["widget"]["spec"]["encodings"]
        usados = {e["fieldName"] for e in ejes.get("columns", [v for v in ejes.values() if isinstance(v, dict)])}
        assert usados == campos


@pytest.mark.parametrize("definir", [t.heredado, t.oficial])
def test_tableros_bien_formados(lab, definir):
    comprobar(definir(lab))


def test_el_tablero_oficial_solo_usa_la_capa_semantica(lab):
    consultas = "".join("".join(c["queryLines"]) for c in t.oficial(lab)["datasets"])
    assert ".oro." not in consultas and ".heredado." not in consultas


def test_publicar_dos_veces_actualiza_el_mismo_tablero(lab):
    api = ApiSimulada()
    primero = t.publicar(api, "Tablero", t.heredado(lab), "abc")
    assert t.publicar(api, "Tablero", t.heredado(lab), "abc") == primero
    assert api.cuantas("POST", "dashboards$") == 1
    assert api.cuantas("POST", "/published$") == 2


def test_la_definicion_se_envia_como_texto_json(lab):
    api = ApiSimulada()
    t.publicar(api, "Tablero", t.heredado(lab), "abc")
    cuerpo = next(c for m, r, c in api.llamadas if m == "POST" and r == t.RUTA)
    assert json.loads(cuerpo["serialized_dashboard"])["pages"]


@pytest.mark.parametrize("tipo", ["bar", "line"])
def test_grafico_usa_la_version_3(tipo):
    assert t.grafico(tipo, "n", "t", "d", ("a", "A", "categorical"), ("b", "B", "usd"), (0, 0, 6, 5))["widget"]["spec"][
        "version"] == 3
