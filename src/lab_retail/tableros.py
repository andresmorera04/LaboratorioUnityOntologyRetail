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
