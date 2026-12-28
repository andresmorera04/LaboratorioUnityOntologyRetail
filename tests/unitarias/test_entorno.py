import pytest

from lab_retail import entorno
from lab_retail.configuracion import ESQUEMAS


class SparkSimulado:
    def __init__(self, filas):
        self.filas, self.consulta = filas, ""

    def sql(self, consulta):
        self.consulta = consulta
        return self

    def collect(self):
        return self.filas


def test_un_catalogo_sin_restos_permite_el_antes(lab):
    spark = SparkSimulado([])
    entorno.exigir_sin_contexto(spark, lab)
    assert f"{lab.catalogo}.information_schema.table_tags" in spark.consulta
    assert "schema_name IN ('bronce', 'plata', 'oro', 'heredado', 'semantica')" in spark.consulta
    assert f"comment = '{ESQUEMAS['semantica']}'" in spark.consulta
    assert "Andina Retail%" in spark.consulta and "system.certification_status" in spark.consulta


def test_los_restos_del_despues_detienen_el_antes(lab):
    spark = SparkSimulado([("oro.dim_cliente", "Andina Retail"), ("semantica", "esquema")])
    with pytest.raises(RuntimeError, match="99_restablecer") as error:
        entorno.exigir_sin_contexto(spark, lab)
    assert "oro.dim_cliente (Andina Retail)" in str(error.value)
