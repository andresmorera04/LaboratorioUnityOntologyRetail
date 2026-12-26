"""Genie Agent del escenario después.

Los ejemplos de SQL usan periodos distintos a los de la evaluación, para no darle al agente las respuestas. Las 16
preguntas exactas solo se cargan como benchmark, que mide la calidad y no orienta al agente.
"""

import hashlib
import json

from lab_retail.api import Api
from lab_retail.configuracion import Laboratorio
from lab_retail.preguntas import PREGUNTAS
from lab_retail.semantica import metric_views

RUTA = "/api/2.0/genie/spaces"
NOMBRE = "Agente Andina Retail"
DESCRIPCION = (
    "Responde preguntas de ventas, inventario, clientes y tiendas de Andina Retail con las definiciones oficiales. "
    "Importes en USD, sin impuesto y netos de devoluciones."
)
INSTRUCCIONES = [
    "Responde siempre en español.\n",
    "Usa las metric views y las funciones oficiales. No recalcules los indicadores desde otras tablas.\n",
    "'Trimestre' es trimestre fiscal 4-5-4: filtra anio_fiscal y trimestre_fiscal, salvo que se diga 'calendario'.\n",
    "'Año' y 'mes' son calendario: filtra anio o mes, salvo que se diga 'fiscal'.\n",
    "Indica en la respuesta el periodo usado y la definición del indicador.\n",
]
EJEMPLOS = (
    ("¿Cuánto vendimos en 2024 por canal?",
     "SELECT canal, MEASURE(ventas_netas) AS ventas_netas FROM {s}.mv_ventas WHERE anio = 2024 GROUP BY canal"),
    ("¿Cuáles fueron las ventas del tercer trimestre de 2024?",
     "SELECT MEASURE(ventas_netas) AS ventas_netas FROM {s}.mv_ventas "
     "WHERE anio_fiscal = 2024 AND trimestre_fiscal = 3"),
    ("¿Cuál era el valor del inventario al cierre de junio de 2025?",
     "SELECT MEASURE(inventario_cierre_usd) AS inventario_cierre_usd FROM {s}.mv_inventario "
     "WHERE mes = DATE'2025-06-01'"),
    ("¿Cuántos clientes activos había al 30 de junio de 2025?",
     "SELECT clientes_activos FROM {s}.clientes_activos(DATE'2025-06-30')"),
    ("¿Cuál fue la rotación por categoría en 2024?",
     "SELECT categoria, MEASURE(rotacion_inventario) AS rotacion FROM {s}.mv_desempeno_tienda "
     "WHERE anio = 2024 AND categoria IS NOT NULL GROUP BY categoria"),
)


def _id(grupo: str, orden: int, texto: str) -> str:
    """Identificador estable de 32 dígitos hexadecimales que conserva el orden dentro de su grupo."""
    return f"{orden:04x}" + hashlib.sha256(f"{grupo}:{texto}".encode()).hexdigest()[:28]


def _ordenar(elementos: list[dict]) -> list[dict]:
    return sorted(elementos, key=lambda e: e["id"])


def definicion(lab: Laboratorio) -> dict:
    s = lab.esquema("semantica")
    ventas = "mv_ventas"
    filtros = [
        ("Ventas digitales", f"{ventas}.es_digital = TRUE", ["online", "en línea", "ecommerce"]),
        ("Tiendas físicas", f"{ventas}.canal = 'Tienda física'", ["presencial", "en tienda"]),
        ("Marca propia", f"{ventas}.es_marca_propia = TRUE", ["marca blanca", "marca del grupo"]),
    ]
    funciones = [lab.tabla("semantica", f) for f in ("clientes_activos", "crecimiento_ventas_comparables")]
    return {
        "version": 2,
        "config": {
            "sample_questions": _ordenar(
                [{"id": _id("muestra", i, p.id), "question": [p.texto]} for i, p in enumerate(PREGUNTAS[:5])]
            )
        },
        "data_sources": {
            "metric_views": [{"identifier": lab.tabla("semantica", v)} for v in sorted(metric_views(lab))]
        },
        "instructions": {
            "text_instructions": [{"id": _id("texto", 0, "instrucciones"), "content": INSTRUCCIONES}],
            "example_question_sqls": _ordenar(
                [
                    {"id": _id("ejemplo", 100 + i, pregunta), "question": [pregunta], "sql": [sql.format(s=s)]}
                    for i, (pregunta, sql) in enumerate(EJEMPLOS)
                ]
            ),
            "sql_functions": sorted(
                [{"id": _id("funcion", 200 + i, f), "identifier": f} for i, f in enumerate(funciones)],
                key=lambda f: (f["id"], f["identifier"]),
            ),
            "sql_snippets": {
                "filters": _ordenar(
                    [
                        {"id": _id("filtro", 300 + i, nombre), "sql": [sql], "display_name": nombre, "synonyms": sin}
                        for i, (nombre, sql, sin) in enumerate(filtros)
                    ]
                )
            },
        },
        "benchmarks": {
            "questions": _ordenar(
                [
                    {
                        "id": _id("benchmark", 400 + i, p.id),
                        "question": [p.texto],
                        "answer": [{"format": "SQL", "content": [p.consulta(lab)]}],
                    }
                    for i, p in enumerate(PREGUNTAS)
                ]
            )
        },
    }


def buscar(api: Api) -> str | None:
    for espacio in api.listar(RUTA, "spaces", {"page_size": 100}):
        if espacio.get("title") == NOMBRE:
            return espacio["space_id"]
    return None


def publicar(api: Api, lab: Laboratorio, warehouse: str) -> str:
    """Crea o actualiza el agente y devuelve su identificador."""
    cuerpo = {
        "title": NOMBRE,
        "description": DESCRIPCION,
        "warehouse_id": warehouse,
        "serialized_space": json.dumps(definicion(lab), ensure_ascii=False),
    }
    identificador = buscar(api)
    if identificador:
        api.pedir("PATCH", f"{RUTA}/{identificador}", cuerpo)
        return identificador
    return api.pedir("POST", RUTA, {**cuerpo, "parent_path": api.carpeta_personal()})["space_id"]
