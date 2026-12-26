"""Traduce una metric view 1.1 de Databricks al formato 0.1 que admite Spark de código abierto.

Conserva intactas las expresiones de campos y medidas, que es lo que se quiere probar. Los joins pasan a la consulta de
origen y cada tabla queda como una estructura con su alias, de modo que `tienda.formato` se resuelve igual.
"""

import re

from lab_retail.semantica import a_yaml


def expandir(medidas: list[dict]) -> dict[str, str]:
    """Sustituye cada MEASURE(x) por su expresión, porque Spark abierto no admite medidas compuestas."""
    expresiones: dict[str, str] = {}
    for medida in medidas:
        expresiones[medida["name"]] = re.sub(
            r"MEASURE\((\w+)\)", lambda m: f"({expresiones[m.group(1)]})", medida["expr"]
        )
    return expresiones


def crear(spark, nombre: str, definicion: dict) -> None:
    alias = ["source", *(j["name"] for j in definicion.get("joins", []))]
    origen = definicion["source"]
    origen = f"({origen})" if origen.lstrip().upper().startswith("SELECT") else origen
    consulta = f"SELECT {', '.join(f'struct({a}.*) AS {a}' for a in alias)} FROM {origen} source"
    for j in definicion.get("joins", []):
        consulta += f" LEFT JOIN {j['source']} {j['name']} ON {j['on']}"
    if definicion.get("filter"):
        consulta += f" WHERE {definicion['filter']}"
    local = {
        "version": "0.1",
        "source": consulta,
        "dimensions": [{"name": c["name"], "expr": c["expr"]} for c in definicion["fields"]],
        "measures": [{"name": n, "expr": e} for n, e in expandir(definicion["measures"]).items()],
    }
    spark.sql(f"CREATE OR REPLACE VIEW {nombre} WITH METRICS LANGUAGE YAML AS $$\n{a_yaml(local)}$$")
