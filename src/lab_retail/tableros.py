"""Tableros de AI/BI: definición en JSON y publicación."""

import json

from lab_retail.api import Api
from lab_retail.configuracion import Laboratorio

RUTA = "/api/2.0/lakeview/dashboards"
NOMBRE_HEREDADO = "Reporte de ventas y stock (áreas)"
NOMBRE_OFICIAL = "Tablero oficial de desempeño retail"
FORMATOS = {
    "usd": {
        "type": "number-currency", "currencyCode": "USD", "abbreviation": "compact",
        "decimalPlaces": {"type": "max", "places": 2},
    },
    "porcentaje": {"type": "number-percent", "decimalPlaces": {"type": "max", "places": 1}},
    "numero": {"type": "number-plain", "abbreviation": "compact", "decimalPlaces": {"type": "max", "places": 2}},
}


def conjunto(nombre: str, titulo: str, sql: str) -> dict:
    return {"name": nombre, "displayName": titulo, "queryLines": [linea + "\n" for linea in sql.strip().splitlines()]}


def _componente(nombre: str, titulo: str, datos: str, campos: list[str], spec: dict, posicion: tuple) -> dict:
    x, y, ancho, alto = posicion
    consulta = {
        "datasetName": datos,
        "fields": [{"name": campo, "expression": f"`{campo}`"} for campo in campos],
        "disaggregated": True,
    }
    return {
        "widget": {
            "name": nombre,
            "queries": [{"name": "main_query", "query": consulta}],
            "spec": {**spec, "frame": {"showTitle": True, "title": titulo}},
        },
        "position": {"x": x, "y": y, "width": ancho, "height": alto},
    }


def texto(nombre: str, lineas: list[str], posicion: tuple) -> dict:
    x, y, ancho, alto = posicion
    return {
        "widget": {"name": nombre, "multilineTextboxSpec": {"lines": [linea + "\n" for linea in lineas]}},
        "position": {"x": x, "y": y, "width": ancho, "height": alto},
    }


def contador(nombre: str, titulo: str, datos: str, campo: str, formato: str, posicion: tuple) -> dict:
    valor = {"fieldName": campo, "displayName": titulo, "format": FORMATOS[formato]}
    spec = {"version": 2, "widgetType": "counter", "encodings": {"value": valor}}
    return _componente(nombre, titulo, datos, [campo], spec, posicion)


def grafico(tipo: str, nombre: str, titulo: str, datos: str, x: tuple, y: tuple, posicion: tuple) -> dict:
    """Gráfico de barras o líneas. `x` es (campo, etiqueta, escala); `y` es (campo, etiqueta, formato)."""
    ejes = {
        "x": {"fieldName": x[0], "displayName": x[1], "scale": {"type": x[2]}},
        "y": {
            "fieldName": y[0], "displayName": y[1], "scale": {"type": "quantitative"}, "format": FORMATOS[y[2]],
        },
    }
    return _componente(
        nombre, titulo, datos, [x[0], y[0]], {"version": 3, "widgetType": tipo, "encodings": ejes}, posicion
    )


def tabla(nombre: str, titulo: str, datos: str, columnas: dict[str, str], posicion: tuple) -> dict:
    lista = [{"fieldName": campo, "displayName": etiqueta} for campo, etiqueta in columnas.items()]
    spec = {"version": 2, "widgetType": "table", "encodings": {"columns": lista}}
    return _componente(nombre, titulo, datos, list(columnas), spec, posicion)


def tablero(titulo_pagina: str, conjuntos: list[dict], componentes: list[dict]) -> dict:
    pagina = {
        "name": "principal",
        "displayName": titulo_pagina,
        "pageType": "PAGE_TYPE_CANVAS",
        "layoutVersion": "GRID_V1",
        "layout": componentes,
    }
    return {"datasets": conjuntos, "pages": [pagina]}


def heredado(lab: Laboratorio) -> dict:
    """Tablero del escenario antes. Mezcla vistas con definiciones distintas y no las explica."""
    def por_mes(nombre: str, titulo: str, vista: str, campo: str) -> dict:
        origen = lab.tabla("heredado", vista)
        return conjunto(nombre, titulo, f"SELECT mes, SUM({campo}) AS {campo}\nFROM {origen}\nGROUP BY mes")

    return tablero(
        "Ventas y stock",
        [
            por_mes("comercial", "Comercial", "ventas_comercial", "ventas"),
            por_mes("finanzas", "Finanzas", "ventas_finanzas", "ventas"),
            por_mes("stock", "Stock", "stock_mensual", "stock"),
        ],
        [
            grafico("bar", "ventas-comercial", "Ventas", "comercial", ("mes", "Mes", "temporal"),
                    ("ventas", "Ventas", "numero"), (0, 0, 6, 6)),
            grafico("bar", "ventas-finanzas", "Ventas del área", "finanzas", ("mes", "Mes", "temporal"),
                    ("ventas", "Ventas", "numero"), (6, 0, 6, 6)),
            grafico("line", "stock", "Stock", "stock", ("mes", "Mes", "temporal"),
                    ("stock", "Stock", "numero"), (0, 6, 12, 6)),
        ],
    )


def oficial(lab: Laboratorio) -> dict:
    """Tablero certificado. Todas las cifras salen de las metric views."""
    ventas, inventario, desempeno = (
        lab.tabla("semantica", v) for v in ("mv_ventas", "mv_inventario", "mv_desempeno_tienda")
    )
    resumen = f"""SELECT MEASURE(ventas_netas) AS ventas_netas, MEASURE(margen_bruto_pct) AS margen_bruto_pct,
  MEASURE(ticket_promedio) AS ticket_promedio, MEASURE(participacion_digital) AS participacion_digital
FROM {ventas} WHERE anio = 2025"""
    mensual = f"SELECT mes, MEASURE(ventas_netas) AS ventas_netas\nFROM {ventas}\nGROUP BY mes ORDER BY mes"
    paises = f"""SELECT pais, MEASURE(ventas_netas) AS ventas_netas
FROM {ventas} WHERE anio = 2025 GROUP BY pais ORDER BY ventas_netas DESC"""
    cierre = f"SELECT mes, MEASURE(inventario_cierre_usd) AS inventario\nFROM {inventario}\nGROUP BY mes ORDER BY mes"
    categorias = f"""SELECT categoria, ROUND(MEASURE(rotacion_inventario), 2) AS rotacion,
  ROUND(MEASURE(gmroi), 2) AS gmroi
FROM {desempeno} WHERE anio = 2025 AND categoria IS NOT NULL
GROUP BY categoria ORDER BY gmroi DESC"""
    return tablero(
        "Desempeño retail",
        [
            conjunto("resumen", "Resumen de 2025", resumen),
            conjunto("mensual", "Ventas netas por mes", mensual),
            conjunto("paises", "Ventas netas por país", paises),
            conjunto("inventario", "Inventario al cierre", cierre),
            conjunto("categorias", "Productividad del inventario", categorias),
        ],
        [
            texto("titulo", ["# Desempeño retail", "Importes en USD, sin impuesto y netos de devoluciones."],
                  (0, 0, 12, 2)),
            contador("ventas-netas", "Ventas netas 2025", "resumen", "ventas_netas", "usd", (0, 2, 3, 3)),
            contador("margen", "Margen bruto 2025", "resumen", "margen_bruto_pct", "porcentaje", (3, 2, 3, 3)),
            contador("ticket", "Ticket promedio 2025", "resumen", "ticket_promedio", "usd", (6, 2, 3, 3)),
            contador("digital", "Participación digital 2025", "resumen", "participacion_digital", "porcentaje",
                     (9, 2, 3, 3)),
            grafico("line", "ventas-mes", "Ventas netas por mes", "mensual", ("mes", "Mes", "temporal"),
                    ("ventas_netas", "Ventas netas", "usd"), (0, 5, 6, 6)),
            grafico("bar", "ventas-pais", "Ventas netas por país en 2025", "paises", ("pais", "País", "categorical"),
                    ("ventas_netas", "Ventas netas", "usd"), (6, 5, 6, 6)),
            grafico("line", "inventario-mes", "Inventario al cierre de cada mes", "inventario",
                    ("mes", "Mes", "temporal"), ("inventario", "Inventario a costo", "usd"), (0, 11, 6, 6)),
            tabla("categorias", "Rotación y GMROI por categoría en 2025", "categorias",
                  {"categoria": "Categoría", "rotacion": "Rotación", "gmroi": "GMROI"}, (6, 11, 6, 6)),
        ],
    )


def buscar(api: Api, nombre: str) -> str | None:
    """Identificador del tablero activo con ese nombre."""
    for existente in api.listar(RUTA, "dashboards", {"page_size": 100}):
        if existente.get("display_name") == nombre and existente.get("lifecycle_state", "ACTIVE") == "ACTIVE":
            return existente["dashboard_id"]
    return None


def publicar(api: Api, nombre: str, definicion: dict, warehouse: str) -> str:
    """Crea o actualiza el tablero, lo publica y devuelve su identificador."""
    cuerpo = {
        "display_name": nombre,
        "warehouse_id": warehouse,
        "serialized_dashboard": json.dumps(definicion, ensure_ascii=False),
    }
    identificador = buscar(api, nombre)
    if identificador:
        api.pedir("PATCH", f"{RUTA}/{identificador}", cuerpo)
    else:
        respuesta = api.pedir("POST", RUTA, {**cuerpo, "parent_path": api.carpeta_personal()})
        identificador = respuesta["dashboard_id"]
    api.pedir("POST", f"{RUTA}/{identificador}/published", {"warehouse_id": warehouse, "embed_credentials": False})
    return identificador
