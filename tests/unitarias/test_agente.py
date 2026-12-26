"""Reglas de validación del formato serialized_space que publica la documentación de Databricks."""

import json
import re

from api_simulada import ApiSimulada

from lab_retail import agente
from lab_retail.preguntas import PREGUNTAS
from lab_retail.semantica import metric_views


def con_id(nodo):
    if isinstance(nodo, list) and nodo and isinstance(nodo[0], dict) and "id" in nodo[0]:
        yield nodo
    for hijo in nodo.values() if isinstance(nodo, dict) else nodo if isinstance(nodo, list) else []:
        yield from con_id(hijo)


def test_identificadores_validos_unicos_y_ordenados(lab):
    listas = list(con_id(agente.definicion(lab)))
    ids = [e["id"] for lista in listas for e in lista]
    assert len(ids) == len(set(ids)) > 25
    assert all(re.fullmatch(r"[0-9a-f]{32}", i) for i in ids)
    assert all([e["id"] for e in lista] == sorted(e["id"] for e in lista) for lista in listas)


def test_los_ejemplos_no_revelan_las_preguntas_de_la_evaluacion(lab):
    evaluacion = {p.texto for p in PREGUNTAS}
    ejemplos = {e["question"][0] for e in agente.definicion(lab)["instructions"]["example_question_sqls"]}
    assert not evaluacion & ejemplos


def test_el_benchmark_incluye_todas_las_preguntas(lab):
    preguntas = agente.definicion(lab)["benchmarks"]["questions"]
    assert {p["question"][0] for p in preguntas} == {p.texto for p in PREGUNTAS}


def test_publicar_dos_veces_actualiza_el_mismo_agente(lab):
    api = ApiSimulada()
    assert agente.publicar(api, lab, "abc") == agente.publicar(api, lab, "abc")
    cuerpo = next(c for m, r, c in api.llamadas if m == "POST" and r == agente.RUTA)
    assert json.loads(cuerpo["serialized_space"])["version"] == 2


def test_los_snippets_cubren_los_filtros_del_negocio(lab):
    filtros = agente.definicion(lab)["instructions"]["sql_snippets"]["filters"]
    assert {f["display_name"] for f in filtros} == {"Ventas digitales", "Tiendas físicas", "Marca propia"}
    campos = {c["name"] for c in metric_views(lab)["mv_ventas"]["fields"]}
    for filtro in filtros:
        assert filtro["sql"][0].split()[0].removeprefix("mv_ventas.") in campos
