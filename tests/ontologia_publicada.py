"""Workspace simulado con la ontología de Retail ya publicada, para probar la exportación."""

import json
import re

from api_simulada import ApiSimulada

from lab_retail import ontologia, semantica

TIPOS = {"fecha": "date", "es_digital": "boolean", "superficie_m2": "int", "imp_total": "decimal(18,2)"}


def _columnas_de_oro():
    """Columnas documentadas y llaves de cada tabla. Las pruebas integrales usan las del medallón real."""
    nombres = {t: list(columnas) for t, (_, columnas) in semantica.COMENTARIOS.items()}
    llaves = [*semantica.LLAVES_PRIMARIAS.items(), *((t, c) for t, c, _ in semantica.LLAVES_FORANEAS)]
    for tabla, columna in llaves:
        if columna not in nombres[tabla]:
            nombres[tabla].append(columna)
    nombres["dim_pais"].append("nombre_pais")
    return {t: {c: TIPOS.get(c, "string") for c in columnas} for t, columnas in nombres.items()}


class Publicada:
    """Reúne la API simulada y las respuestas de Unity Catalog. Registra cada consulta en `sql`."""

    def __init__(self, lab, columnas=None):
        self.lab, self.sql = lab, []
        self.api = ApiSimulada()
        resultado = ontologia.publicar(self.api, lab, "metastore")
        ontologia.certificar(self.api, lab, resultado, None, None)
        for recurso in self.api.recursos.values():
            if "display_name" in recurso:
                recurso["owner_ids"] = ["8811472310815076"]
        self.api.llamadas.clear()
        self.columnas = columnas or _columnas_de_oro()
        self.vistas = {n: semantica.a_yaml(d) for n, d in semantica.metric_views(lab).items()}

    def page(self, titulo):
        return next(r for r in self.api.recursos.values() if r.get("display_name") == titulo)

    def consultar(self, sentencia):
        self.sql.append(sentencia)
        if vista := re.match(r"DESCRIBE TABLE EXTENDED \S+\.(\w+) AS JSON", sentencia):
            return [{"json_metadata": json.dumps({"view_text": self.vistas[vista[1]], "owner": "a@ejemplo.com"})}]
        return getattr(self, "_" + re.search(r"information_schema\.(\w+)", sentencia)[1])()

    def _table_tags(self):
        return [
            {"schema_name": r["entity_name"].split(".")[1], "table_name": r["entity_name"].split(".")[2],
             "tag_name": r["tag_key"], "tag_value": r.get("tag_value", "")}
            for r in self.api.recursos.values() if r.get("entity_type") == "tables"
        ]

    def _schema_tags(self):
        return [
            {"schema_name": r["entity_name"].split(".")[1], "tag_name": r["tag_key"], "tag_value": r["tag_value"]}
            for r in self.api.recursos.values() if r.get("entity_type") == "schemas"
        ]

    def _tables(self):
        tablas = [
            {"table_schema": "oro", "table_name": t, "table_type": "MANAGED", "comment": semantica.COMENTARIOS[t][0]}
            for t in self.columnas
        ]
        tablas += [{"table_schema": "semantica", "table_name": v, "table_type": "METRIC_VIEW", "comment": f"Vista {v}"}
                   for v in self.vistas]
        etiquetadas = {t["table_name"] for t in self._table_tags() if t["schema_name"] == "plata"}
        tablas += [{"table_schema": "plata", "table_name": t, "table_type": "MANAGED", "comment": None}
                   for t in etiquetadas]
        return [*tablas, {"table_schema": "bronce", "table_name": "ventas_pos", "table_type": "MANAGED", "comment": ""}]

    def _columns(self):
        return [
            {"table_name": t, "column_name": c, "full_data_type": tipo,
             "comment": semantica.COMENTARIOS[t][1].get(c)}
            for t, columnas in self.columnas.items() for c, tipo in columnas.items()
        ]

    def _table_constraints(self):
        return [{"constraint_name": f"pk_{t}", "table_name": t, "column_name": c}
                for t, c in semantica.LLAVES_PRIMARIAS.items()]

    def _referential_constraints(self):
        return [{"constraint_name": f"fk_{t}_{c}", "table_name": t, "column_name": c, "destino": d}
                for t, c, d in semantica.LLAVES_FORANEAS]

    def _routines(self):
        return [
            {"routine_name": "clientes_activos", "comment": semantica.COMENTARIO_ACTIVOS},
            {"routine_name": "crecimiento_ventas_comparables", "comment": semantica.COMENTARIO_COMPARABLES},
            {"routine_name": "sin_dominio", "comment": "No pertenece a la ontología"},
        ]

    def _parameters(self):
        return [{"specific_name": "clientes_activos", "parameter_name": "fecha_corte", "full_data_type": "date"}]
