"""Criterios de aceptación de la especificación etiquetas-dominio."""

from pathlib import Path

import pytest
from api_simulada import ApiSimulada

from lab_retail import ontologia, semantica

RAIZ = Path(__file__).resolve().parents[2]


@pytest.fixture
def etiquetas(lab):
    """Dominios asignados a cada objeto de Unity Catalog, leídos de las llamadas a la API."""
    api = ApiSimulada()
    ontologia.publicar(api, lab, "metastore")
    asignadas = {}
    for metodo, ruta, cuerpo in api.llamadas:
        if metodo == "POST" and ruta == ontologia.RUTA_ASIGNACION_UC:
            asignadas.setdefault((cuerpo["entity_type"], cuerpo["entity_name"]), set()).add(cuerpo["tag_key"])
    return asignadas


@pytest.mark.criterio("etiquetas-dominio 1.1", "etiquetas-dominio 1.2")
def test_cada_activo_lleva_el_dominio_principal_y_un_subdominio(lab, etiquetas):
    por_esquema = {e: [k for k in etiquetas if k[1].startswith(f"{lab.esquema(e)}.")] for e in ("plata", "oro")}
    assert len(por_esquema["plata"]) == 11 and len(por_esquema["oro"]) == 10
    for vista in semantica.metric_views(lab):
        assert ("tables", lab.tabla("semantica", vista)) in etiquetas
    for funcion in ontologia.FUNCIONES:
        assert ("functions", lab.tabla("semantica", funcion)) in etiquetas
    for activo, claves in etiquetas.items():
        assert "Andina Retail" in claves, activo
        assert any(c.startswith("Andina Retail/") for c in claves), activo


@pytest.mark.criterio("etiquetas-dominio 1.3")
def test_dim_cliente_pertenece_a_clientes(lab, etiquetas):
    assert etiquetas["tables", lab.tabla("oro", "dim_cliente")] == {"Andina Retail", "Andina Retail/Clientes"}


@pytest.mark.criterio("etiquetas-dominio 1.6")
def test_no_etiqueta_bronce_heredado_ni_columnas(lab, etiquetas):
    assert {tipo for tipo, _ in etiquetas} == {"tables", "functions"}
    assert {nombre.split(".")[1] for _, nombre in etiquetas} == {"plata", "oro", "semantica"}


@pytest.mark.criterio("etiquetas-dominio 2.2")
def test_la_guia_explica_como_comprobar_las_etiquetas():
    assert "information_schema.table_tags" in (RAIZ / "docs/guia_tecnica.md").read_text(encoding="utf-8")
