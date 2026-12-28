"""Criterios de aceptación de la especificación contexto-automatico."""

import re
from pathlib import Path

import pytest
from api_simulada import ApiSimulada

from lab_retail import ontologia, orquestacion

RAIZ = Path(__file__).resolve().parents[2]


def _leer(ruta):
    return (RAIZ / ruta).read_text(encoding="utf-8")


def _notebooks(lab, job):
    tareas = orquestacion.definiciones(lab, "notebooks")[job]["tasks"]
    return [_leer(f"{ruta}.py") for ruta in dict.fromkeys(t["notebook_task"]["notebook_path"] for t in tareas)]


@pytest.mark.criterio("contexto-automatico 1.1", "contexto-automatico 1.2", "contexto-automatico 1.3")
def test_el_despues_certifica_los_esquemas_y_se_puede_repetir(lab):
    api = ApiSimulada()
    for _ in range(2):
        resultado = ontologia.publicar(api, lab, "metastore")
        ontologia.certificar(api, lab, resultado, "tablero", "agente")
        assert resultado.pendientes == [] and ontologia.comprobar(api, lab, resultado) == []
    certificados = {
        (r["entity_type"], r["entity_name"]) for r in api.recursos.values()
        if r.get("tag_value") == "certified" and r.get("entity_type") in ("catalogs", "schemas")
    }
    assert certificados == {("schemas", lab.esquema(e)) for e in ("semantica", "plata", "oro")}


@pytest.mark.criterio("contexto-automatico 2.1", "contexto-automatico 2.2")
def test_el_job_del_despues_comprueba_el_catalogo(lab):
    assert any("ontologia.comprobar(" in n for n in _notebooks(lab, orquestacion.DESPUES))


@pytest.mark.criterio("contexto-automatico 3.1", "contexto-automatico 3.2")
def test_el_antes_no_etiqueta_y_controla_su_estado_inicial(lab):
    notebooks = _notebooks(lab, orquestacion.ANTES)
    assert not re.search(r"etiquetar|certificar|SET TAG", "\n".join(notebooks))
    assert "entorno.exigir_sin_contexto(spark, lab)" in notebooks[0]


@pytest.mark.criterio("contexto-automatico 4.1")
def test_no_depende_del_servicio_de_etiquetas_del_sdk():
    codigo = "\n".join(a.read_text(encoding="utf-8") for d in ("src", "notebooks") for a in (RAIZ / d).rglob("*.py"))
    assert ".entity_tag_assignments" not in codigo


@pytest.mark.criterio("contexto-automatico 4.2")
def test_la_guia_indica_los_permisos():
    guia = _leer("docs/guia_tecnica.md")
    assert "`ASSIGN` sobre `system.certification_status`" in guia and "`APPLY TAG`" in guia
