import pytest
from pyspark.sql import functions as F

from lab_retail import heredado
from lab_retail.configuracion import ESQUEMAS


@pytest.fixture(scope="module")
def vistas(spark, lab, medallon):
    spark.sql("CREATE DATABASE IF NOT EXISTS heredado")
    heredado.crear_vistas(spark, lab)
    return {n: spark.table(lab.tabla("heredado", n)) for n in heredado.vistas(lab)}


def test_las_areas_reportan_ventas_distintas(vistas):
    comercial = vistas["ventas_comercial"].agg(F.sum("ventas")).first()[0]
    finanzas = vistas["ventas_finanzas"].agg(F.sum("ventas")).first()[0]
    assert finanzas > comercial * 10


def test_el_stock_heredado_cuenta_varias_veces_la_misma_existencia(spark, lab, vistas):
    ultimo = spark.sql(
        f"SELECT SUM(cant_exist) FROM {lab.tabla('oro', 'fct_inventario_semanal')} WHERE fecha_corte = '2025-11-29'"
    ).first()[0]
    noviembre = vistas["stock_mensual"].where("mes = '2025-11-01'").agg(F.sum("stock")).first()[0]
    assert noviembre > ultimo * 4


def test_el_antes_solo_lee_oro_y_no_describe_sus_objetos(lab):
    for consulta in heredado.vistas(lab).values():
        assert "semantica" not in consulta and "COMMENT" not in consulta.upper()
    assert "semantica" in ESQUEMAS
