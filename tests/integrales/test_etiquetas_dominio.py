"""Contrasta los dominios declarados con las tablas que el medallón crea de verdad."""

from lab_retail import ontologia, semantica


def test_todos_los_activos_tienen_dominio_principal_y_subdominio(spark, lab, medallon):
    existentes = {
        f"{esquema}.{t.name}" for esquema in ("plata", "oro") for t in spark.catalog.listTables(esquema)
    } | {f"semantica.{nombre}" for nombre in [*semantica.metric_views(lab), *ontologia.FUNCIONES]}
    principal, *subdominios = ontologia.leer_dominios()
    assert set(principal.activos) == existentes
    assert {a for d in subdominios for a in d.activos} == existentes
