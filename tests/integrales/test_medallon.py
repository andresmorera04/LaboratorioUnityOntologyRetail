"""Recorre bronce, plata y oro con tres meses del perfil de prueba."""

import pytest
from pyspark.sql import functions as F

from lab_retail import calidad


def test_plata_elimina_los_reenvios(spark, lab, medallon):
    ventas = spark.table(lab.tabla("plata", "ventas"))
    bronce = spark.table(lab.tabla("bronce", "ventas_pos")).where("num_envio = 1").count()
    bronce += spark.table(lab.tabla("bronce", "ventas_digital")).count()
    assert ventas.count() == bronce == ventas.select("id_linea").distinct().count()


def test_plata_normaliza_el_pais_de_los_clientes(spark, lab, medallon):
    clientes = spark.table(lab.tabla("plata", "clientes"))
    assert clientes.where("NOT cod_pais RLIKE '^[A-Z]{2}$'").count() == 0


def test_oro_cumple_todos_los_controles(spark, lab, medallon):
    calidad.validar(spark, lab, informar=lambda _: None)


def test_oro_conserva_todas_las_lineas_y_devoluciones(spark, lab, medallon):
    conteos = {f["cod_mov"]: f["n"] for f in spark.table(lab.tabla("oro", "fct_ventas"))
               .groupBy("cod_mov").agg(F.count("*").alias("n")).collect()}
    limite = medallon[-1]
    devueltas = spark.table(lab.tabla("plata", "devoluciones")).where(
        F.trunc("fecha_devolucion", "month") <= F.lit(limite)
    ).count()
    assert conteos["D"] == devueltas > 0
    assert conteos["V"] + conteos.get("T", 0) == spark.table(lab.tabla("plata", "ventas")).count()


def test_una_devolucion_de_enero_puede_llegar_en_marzo(spark, lab, medallon):
    ventas = spark.table(lab.tabla("oro", "fct_ventas"))
    assert ventas.where("cod_mov = 'D' AND trunc(fecha, 'month') <> mes").count() == 0


def test_un_control_que_falla_detiene_la_ejecucion(spark, lab, monkeypatch):
    monkeypatch.setattr(calidad, "controles", lambda _: {"regla de ejemplo": "SELECT 7"})
    with pytest.raises(calidad.ErrorDeCalidad, match="regla de ejemplo \\(7 registros\\)"):
        calidad.validar(spark, lab, informar=lambda _: None)
