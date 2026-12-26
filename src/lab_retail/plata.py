"""Capa plata: une los canales de venta, elimina reenvíos y normaliza códigos."""

from datetime import date

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from lab_retail.cargas import cargar_por_mes, guardar
from lab_retail.configuracion import Laboratorio, meses

MAESTROS = ("paises", "canales", "tipos_cambio", "tiendas", "productos", "presupuesto")
COLUMNAS_DIGITAL = {
    "linea_pedido": "id_linea",
    "pedido": "id_ticket",
    "posicion": "num_linea",
    "creado_en": "fecha_hora",
    "tienda_despacho": "id_tienda",
    "cliente": "id_cliente",
    "articulo": "id_producto",
    "canal": "cod_canal",
    "estado": "cod_est",
    "unidades": "cantidad",
    "precio": "precio_unitario",
    "subtotal": "importe_bruto",
    "descuento": "importe_descuento",
    "total": "importe_total",
    "impuesto": "importe_impuesto",
}


def ventas(pos: DataFrame, digital: DataFrame) -> DataFrame:
    """Unifica ambos orígenes en un registro por línea."""
    fisicas = pos.drop("num_envio").dropDuplicates(["id_linea"]).withColumn("cod_canal", F.lit("TDA"))
    digitales = (
        digital.withColumnsRenamed(COLUMNAS_DIGITAL)
        .withColumn("cod_canal", F.upper("cod_canal"))
        .withColumn("cod_mov", F.lit("V"))
    )
    return fisicas.unionByName(digitales).withColumn("fecha", F.to_date("fecha_hora"))


def clientes(df: DataFrame) -> DataFrame:
    return df.withColumn("cod_pais", F.upper(F.trim("cod_pais"))).dropDuplicates(["id_cliente"])


def cargar(spark: SparkSession, lab: Laboratorio) -> None:
    def origen(tabla: str, mes: date) -> DataFrame:
        return spark.table(lab.tabla("bronce", tabla)).where(f"mes = '{mes.isoformat()}'")

    for tabla in MAESTROS:
        guardar(spark.table(lab.tabla("bronce", tabla)), lab.tabla("plata", tabla))
    guardar(clientes(spark.table(lab.tabla("bronce", "clientes"))), lab.tabla("plata", "clientes"))

    periodo = meses()
    cargar_por_mes(
        spark, lab, "plata", "ventas", lambda m: ventas(origen("ventas_pos", m), origen("ventas_digital", m)), periodo
    )
    cargar_por_mes(
        spark, lab, "plata", "devoluciones",
        lambda m: origen("devoluciones", m).dropDuplicates(["id_devolucion"]), periodo,
    )
    cargar_por_mes(
        spark, lab, "plata", "inventario",
        lambda m: origen("inventario", m).where("existencia >= 0 AND recibidas >= 0 AND merma >= 0"), periodo,
    )
    cargar_por_mes(spark, lab, "plata", "trafico", lambda m: origen("trafico", m).where("visitantes > 0"), periodo)
