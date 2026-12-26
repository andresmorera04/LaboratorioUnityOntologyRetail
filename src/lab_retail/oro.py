"""Capa oro: modelo dimensional. Es idéntica en el escenario antes y en el escenario después.

Los nombres abreviados de los hechos (imp_total, cod_mov, cod_est) reproducen los de un sistema heredado. Son correctos,
pero no explican por sí solos que el importe incluye impuesto o que las devoluciones llegan en positivo.
"""

from datetime import date

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from lab_retail.calendario import atributos_fecha, rango
from lab_retail.cargas import cargar_por_mes, guardar
from lab_retail.configuracion import FECHA_FIN, FECHA_INICIO, Laboratorio, meses

ESQUEMA_FECHA = (
    "fecha date, anio int, trimestre int, mes_numero int, nombre_mes string, nombre_dia string, "
    "anio_fiscal int, trimestre_fiscal int, mes_fiscal int, semana_fiscal int"
)


def dim_fecha(spark: SparkSession) -> DataFrame:
    return spark.createDataFrame([atributos_fecha(d) for d in rango(FECHA_INICIO, FECHA_FIN)], ESQUEMA_FECHA)


def dim_tienda(tiendas: DataFrame, paises: DataFrame) -> DataFrame:
    return tiendas.join(F.broadcast(paises), "cod_pais").select(
        "id_tienda", "nombre_tienda", "cod_pais", "nombre_pais", "region", "ciudad", "formato", "superficie_m2",
        "fecha_apertura", "fecha_cierre",
    )


def fct_ventas(ventas: DataFrame, devoluciones: DataFrame, tipos_cambio: DataFrame, mes: date) -> DataFrame:
    """Ventas y traslados del mes, más las devoluciones recibidas en el mes.

    Una devolución conserva los importes y el tipo de cambio de la venta original. Como llega hasta 30 días después,
    basta con buscar la venta en los dos meses anteriores.
    """
    comunes = [
        "id_ticket", "id_tienda", "id_cliente", "id_producto", "cod_canal", "cod_est", "moneda",
        F.col("cantidad").alias("cant"),
        F.col("precio_unitario").alias("prc_unit"),
        F.col("importe_bruto").alias("imp_bruto"),
        F.col("importe_descuento").alias("imp_dcto"),
        F.col("importe_total").alias("imp_total"),
        F.col("importe_impuesto").alias("imp_iva"),
        "tasa_cambio",
        F.col("costo_usd").alias("costo_unit_usd"),
    ]
    inicio = F.lit(mes)
    con_tasa = ventas.where(
        (F.col("mes") >= F.add_months(inicio, -2)) & (F.col("mes") <= inicio)
    ).join(F.broadcast(tipos_cambio), ["fecha", "moneda"])
    movimientos = con_tasa.where(F.col("mes") == inicio).select("id_linea", "fecha", "cod_mov", *comunes)
    devueltas = (
        devoluciones.where(F.trunc("fecha_devolucion", "month") == inicio)
        .select("id_devolucion", "id_linea_original", "fecha_devolucion")
        .join(con_tasa, F.col("id_linea_original") == F.col("id_linea"))
        .select(
            F.col("id_devolucion").alias("id_linea"),
            F.col("fecha_devolucion").alias("fecha"),
            F.lit("D").alias("cod_mov"),
            *comunes,
        )
    )
    return movimientos.unionByName(devueltas).withColumn("mes", inicio)


def fct_inventario_semanal(inventario: DataFrame) -> DataFrame:
    return inventario.select(
        "fecha_corte", "id_tienda", "id_producto",
        F.col("existencia").alias("cant_exist"),
        F.col("recibidas").alias("cant_recib"),
        F.col("merma").alias("cant_merma"),
        F.col("costo_usd").alias("costo_unit_usd"),
        "mes",
    )


def cargar(spark: SparkSession, lab: Laboratorio) -> None:
    def plata(tabla: str) -> DataFrame:
        return spark.table(lab.tabla("plata", tabla))

    dimensiones = {
        "dim_fecha": dim_fecha(spark),
        "dim_pais": plata("paises"),
        "dim_canal": plata("canales"),
        "dim_tienda": dim_tienda(plata("tiendas"), plata("paises")),
        "dim_producto": plata("productos"),
        "dim_cliente": plata("clientes"),
        "fct_presupuesto_mensual": plata("presupuesto"),
    }
    for nombre, df in dimensiones.items():
        guardar(df, lab.tabla("oro", nombre))

    periodo = meses()
    cargar_por_mes(
        spark, lab, "oro", "fct_ventas",
        lambda m: fct_ventas(plata("ventas"), plata("devoluciones"), plata("tipos_cambio"), m), periodo,
    )
    cargar_por_mes(
        spark, lab, "oro", "fct_inventario_semanal",
        lambda m: fct_inventario_semanal(plata("inventario").where(F.col("mes") == F.lit(m))), periodo,
    )
    cargar_por_mes(
        spark, lab, "oro", "fct_trafico_diario", lambda m: plata("trafico").where(F.col("mes") == F.lit(m)), periodo
    )
