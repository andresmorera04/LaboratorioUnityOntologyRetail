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


# Asignación que aprobó el responsable el 27 de diciembre de 2026.
APROBADA = {
    "semantica": {
        "mv_ventas": "Ventas Clientes",
        "mv_inventario": "Inventario",
        "mv_desempeno_tienda": "Tiendas Inventario",
        "crecimiento_ventas_comparables": "Ventas",
        "clientes_activos": "Clientes",
    },
    "oro": {
        "fct_ventas": "Ventas Clientes",
        "fct_inventario_semanal": "Inventario",
        "fct_trafico_diario": "Tiendas",
        "fct_presupuesto_mensual": "Tiendas Ventas",
        "dim_cliente": "Clientes",
        "dim_tienda": "Tiendas",
        "dim_producto": "Ventas Inventario",
        "dim_canal": "Ventas",
        "dim_pais": "Ventas Tiendas Clientes",
        "dim_fecha": "Ventas Inventario Tiendas Clientes",
    },
    "plata": {
        "ventas": "Ventas Clientes",
        "devoluciones": "Ventas",
        "canales": "Ventas",
        "tipos_cambio": "Ventas",
        "productos": "Ventas Inventario",
        "inventario": "Inventario",
        "clientes": "Clientes",
        "tiendas": "Tiendas",
        "trafico": "Tiendas",
        "presupuesto": "Tiendas Ventas",
        "paises": "Ventas Tiendas Clientes",
    },
}


@pytest.mark.criterio("etiquetas-dominio 1.7")
def test_los_subdominios_son_los_aprobados(lab, etiquetas):
    esperadas = {
        lab.tabla(esquema, activo): {"Andina Retail", *(f"Andina Retail/{s}" for s in subdominios.split())}
        for esquema, activos in APROBADA.items()
        for activo, subdominios in activos.items()
    }
    assert {nombre: claves for (_, nombre), claves in etiquetas.items()} == esperadas
