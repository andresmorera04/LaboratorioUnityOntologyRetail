from datetime import date

import pytest
from pyspark.sql import functions as F

from lab_retail import cargas

ENERO, FEBRERO = date(2024, 1, 1), date(2024, 2, 1)


@pytest.fixture
def esquema(spark, lab):
    spark.sql("CREATE DATABASE IF NOT EXISTS bronce")
    yield
    for tabla in ("hechos", cargas.TABLA_CONTROL):
        spark.sql(f"DROP TABLE IF EXISTS {lab.tabla('bronce', tabla)}")


def constructor(spark, llamadas, filas=3):
    def construir(mes):
        llamadas.append(mes)
        return spark.range(filas).withColumn("mes", F.lit(mes))

    return construir


def test_reanuda_desde_el_primer_mes_pendiente(spark, lab, esquema):
    llamadas = []
    cargas.cargar_por_mes(spark, lab, "bronce", "hechos", constructor(spark, llamadas), [ENERO])
    cargas.cargar_por_mes(spark, lab, "bronce", "hechos", constructor(spark, llamadas), [ENERO, FEBRERO])
    assert llamadas == [ENERO, FEBRERO]
    assert spark.table(lab.tabla("bronce", "hechos")).count() == 6


def test_una_carga_interrumpida_no_duplica(spark, lab, esquema):
    llamadas = []
    cargas.cargar_por_mes(spark, lab, "bronce", "hechos", constructor(spark, llamadas), [ENERO, FEBRERO])
    spark.sql(f"DELETE FROM {lab.tabla('bronce', cargas.TABLA_CONTROL)} WHERE mes = '2024-02-01'")
    cargas.cargar_por_mes(spark, lab, "bronce", "hechos", constructor(spark, llamadas), [ENERO, FEBRERO])
    assert llamadas == [ENERO, FEBRERO, FEBRERO]
    assert spark.table(lab.tabla("bronce", "hechos")).count() == 6


def test_un_perfil_distinto_reemplaza_la_tabla(spark, lab, esquema):
    from lab_retail.configuracion import Laboratorio

    cargas.cargar_por_mes(spark, lab, "bronce", "hechos", constructor(spark, [], 3), [ENERO, FEBRERO])
    otro = Laboratorio(lab.catalogo, "demo")
    cargas.cargar_por_mes(spark, otro, "bronce", "hechos", constructor(spark, [], 5), [ENERO])
    assert spark.table(lab.tabla("bronce", "hechos")).count() == 5
