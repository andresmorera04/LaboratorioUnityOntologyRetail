"""Carga de la capa bronce a partir del generador."""

from datetime import date

from pyspark.sql import DataFrame, SparkSession

from lab_retail import generador as g
from lab_retail.cargas import cargar_por_mes, guardar
from lab_retail.configuracion import Laboratorio, meses


def cargar_maestros(spark: SparkSession, lab: Laboratorio) -> None:
    perfil = lab.perfil
    tablas = {
        "paises": g.paises(spark),
        "canales": g.canales(spark),
        "tipos_cambio": g.tipos_cambio(spark),
        "tiendas": g.tiendas(spark, perfil),
        "productos": g.productos(spark, perfil),
        "clientes": g.clientes(spark, perfil),
        "presupuesto": g.presupuesto(spark, perfil),
    }
    for nombre, df in tablas.items():
        guardar(df, lab.tabla("bronce", nombre))


def cargar_ventas(spark: SparkSession, lab: Laboratorio) -> None:
    perfil = lab.perfil
    periodo = meses()
    cargar_por_mes(
        spark, lab, "bronce", "ventas_pos", lambda m: g.ventas_pos(g.lineas_venta(spark, perfil, m)), periodo
    )
    cargar_por_mes(
        spark, lab, "bronce", "ventas_digital", lambda m: g.ventas_digital(g.lineas_venta(spark, perfil, m)), periodo
    )
    cargar_por_mes(
        spark, lab, "bronce", "devoluciones", lambda m: g.devoluciones(_ventas_cargadas(spark, lab, m)), periodo
    )


def cargar_operacion(spark: SparkSession, lab: Laboratorio) -> None:
    perfil = lab.perfil
    cargar_por_mes(spark, lab, "bronce", "inventario", lambda m: g.inventario(spark, perfil, m), meses())
    cargar_por_mes(spark, lab, "bronce", "trafico", lambda m: g.trafico(spark, perfil, m), meses())


def _ventas_cargadas(spark: SparkSession, lab: Laboratorio, mes: date) -> DataFrame:
    """Líneas de ambos canales ya guardadas, sin los reenvíos del punto de venta."""
    filtro = f"mes = '{mes.isoformat()}'"
    fisicas = spark.table(lab.tabla("bronce", "ventas_pos")).where(f"{filtro} AND num_envio = 1")
    digitales = spark.table(lab.tabla("bronce", "ventas_digital")).where(filtro)
    return fisicas.select("id_linea", "fecha_hora", "cod_est", "cod_mov", "mes").unionByName(
        digitales.selectExpr(
            "linea_pedido AS id_linea", "creado_en AS fecha_hora", "estado AS cod_est", "'V' AS cod_mov", "mes"
        )
    )
