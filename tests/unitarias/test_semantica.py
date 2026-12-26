import re

import pytest
import yaml

from lab_retail import semantica as s

FORMATOS = {"currency", "percentage", "number"}


@pytest.fixture(params=["mv_ventas", "mv_inventario", "mv_desempeno_tienda"])
def vista(request, lab):
    return s.metric_views(lab)[request.param]


def test_cada_medida_esta_documentada(vista):
    for medida in vista["measures"]:
        assert medida["display_name"] and medida["comment"] and medida["format"]["type"] in FORMATOS
        assert 1 <= len(medida["synonyms"]) <= 10


def test_nombres_unicos_y_sinonimos_sin_ambiguedad(vista):
    nombres = [c["name"] for c in vista["fields"] + vista["measures"]]
    assert len(nombres) == len(set(nombres))
    sinonimos = [x.lower() for c in vista["fields"] + vista["measures"] for x in c.get("synonyms", [])]
    assert len(sinonimos) == len(set(sinonimos))


def test_las_medidas_compuestas_usan_medidas_ya_definidas(vista):
    definidas = set()
    for medida in vista["measures"]:
        assert set(re.findall(r"MEASURE\((\w+)\)", medida["expr"])) <= definidas
        definidas.add(medida["name"])


def test_yaml_reversible(vista):
    assert yaml.safe_load(s.a_yaml(vista)) == vista
    assert "$$" not in s.a_yaml(vista)


def test_quitar_la_documentacion_no_agrega_llaves(lab):
    assert not [x for x in s.sentencias_llaves(lab, quitar=True) if "ADD CONSTRAINT" in x]
    assert all("IS NULL" in x or "COMMENT ''" in x for x in s.sentencias_comentarios(lab, quitar=True))


def test_la_documentacion_no_modifica_datos(lab):
    sentencias = s.sentencias_comentarios(lab) + s.sentencias_llaves(lab)
    assert all(re.match(r"COMMENT ON TABLE|ALTER TABLE", x) for x in sentencias)


def test_el_yaml_no_usa_referencias(lab):
    """Databricks rechaza las anclas (&id001) que PyYAML crea al repetir un formato."""
    for definicion in s.metric_views(lab).values():
        assert not re.search(r"[&*]id\d+", s.a_yaml(definicion))
