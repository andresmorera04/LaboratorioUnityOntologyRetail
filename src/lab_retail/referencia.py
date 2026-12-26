"""Verdad de referencia de las 16 preguntas, calculada con PySpark sobre oro.

No usa las metric views ni sus expresiones: repite las reglas de negocio por otro camino para poder contrastarlas.
Debe ejecutarse después de registrar las respuestas del escenario antes, porque Genie One aprende de las consultas.
"""

import math
from datetime import date

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from lab_retail.configuracion import FECHA_FIN, Laboratorio
from lab_retail.preguntas import PREGUNTAS

ANIO = 2025
TRIMESTRE_FISCAL_2 = (date(2025, 5, 4), date(2025, 8, 2))
ULTIMO_CORTE = date(2026, 11, 28)
CLAVE_UNICA = "total"


def _movimientos(spark: SparkSession, lab: Laboratorio) -> DataFrame:
    """Ventas y devoluciones válidas con importes en USD y signo."""
    internos = spark.table(lab.tabla("oro", "dim_cliente")).where("es_interno").select("id_cliente")
    signo = F.when(F.col("cod_mov") == "D", -1).otherwise(1)
    return (
        spark.table(lab.tabla("oro", "fct_ventas"))
        .where("cod_est = 'C' AND cod_mov <> 'T'")
        .join(F.broadcast(internos), "id_cliente", "left_anti")
        .withColumn("neto", F.round((F.col("imp_total") - F.col("imp_iva")) / F.col("tasa_cambio"), 4) * signo)
        .withColumn("costo", F.col("cant") * F.col("costo_unit_usd") * signo)
    )


def calcular(spark: SparkSession, lab: Laboratorio, anio: int = ANIO) -> dict[str, dict[str, float]]:
    """Valor correcto de cada pregunta. Las preguntas con desglose devuelven un valor por elemento."""

    def oro(tabla: str) -> DataFrame:
        return spark.table(lab.tabla("oro", tabla))

    def dividir(a, b) -> float:
        return float(a) / float(b) if b else float("nan")

    enero, enero_siguiente = date(anio, 1, 1), date(anio + 1, 1, 1)
    todos = _movimientos(spark, lab)
    del_anio = todos.where((F.col("fecha") >= enero) & (F.col("fecha") < enero_siguiente))
    es_venta = F.col("cod_mov") == "V"
    es_tienda = F.col("cod_canal") == "TDA"
    total = del_anio.agg(
        F.sum("neto").alias("neto"),
        F.sum("costo").alias("costo"),
        F.sum(F.when(es_venta, F.col("neto"))).alias("vendido"),
        F.sum(F.when(~es_venta, -F.col("neto"))).alias("devuelto"),
        F.countDistinct(F.when(es_venta, F.col("id_ticket"))).alias("tickets"),
        F.countDistinct(F.when(es_venta & es_tienda, F.col("id_ticket"))).alias("tickets_tienda"),
        F.sum(F.when(es_tienda, F.col("neto"))).alias("neto_tienda"),
        F.sum(F.when(~es_tienda, F.col("neto"))).alias("neto_digital"),
    ).first()

    trimestre = todos.where(F.col("fecha").between(*TRIMESTRE_FISCAL_2)).agg(F.sum("neto")).first()[0]

    limite = F.lit(date(anio - 2, 12, 1))  # trece meses antes del 1 de enero del año analizado
    comparables = oro("dim_tienda").where(F.col("fecha_cierre").isNull() & (F.col("fecha_apertura") <= limite))
    por_anio = {
        f[0]: f[1]
        for f in todos.join(F.broadcast(comparables.select("id_tienda")), "id_tienda", "left_semi")
        .groupBy(F.year("fecha")).agg(F.sum("neto")).collect()
    }

    paises = (
        del_anio.join(F.broadcast(oro("dim_tienda").select("id_tienda", "nombre_pais")), "id_tienda")
        .groupBy("nombre_pais").agg(F.sum("neto").alias("neto")).orderBy(F.desc("neto")).limit(5).collect()
    )

    desde_activos = date(FECHA_FIN.year - 1, FECHA_FIN.month, FECHA_FIN.day)
    activos = todos.where(es_venta & (F.col("fecha") > desde_activos)).agg(F.countDistinct("id_cliente")).first()[0]

    inventario = oro("fct_inventario_semanal").withColumn("valor", F.col("cant_exist") * F.col("costo_unit_usd"))
    al_cierre = inventario.where(F.col("fecha_corte") == ULTIMO_CORTE).agg(F.sum("valor")).first()[0]
    noviembre = inventario.where(F.trunc("fecha_corte", "month") == ULTIMO_CORTE.replace(day=1)).agg(
        F.avg((F.col("cant_exist") == 0).cast("double"))
    ).first()[0]
    inventario_anio = inventario.where(F.year("fecha_corte") == anio)
    cortes = inventario_anio.select("fecha_corte").distinct().count()
    productos = F.broadcast(oro("dim_producto").select("id_producto", "categoria"))
    promedio_categoria = {
        f[0]: f[1] / cortes
        for f in inventario_anio.join(productos, "id_producto").groupBy("categoria").agg(F.sum("valor")).collect()
    }
    margen_categoria = (
        del_anio.join(productos, "id_producto").groupBy("categoria")
        .agg((F.sum("neto") - F.sum("costo")).alias("margen")).collect()
    )

    trafico = oro("fct_trafico_diario").where(F.year("fecha") == anio)
    visitantes = trafico.agg(F.sum("visitantes")).first()[0]
    superficie = (
        trafico.join(oro("dim_tienda"), "id_tienda").groupBy("fecha").agg(F.sum("superficie_m2").alias("m2"))
        .agg(F.avg("m2")).first()[0]
    )
    meta = oro("fct_presupuesto_mensual").where(F.year("mes") == anio).agg(F.sum("meta_usd")).first()[0]

    unicos = {
        "P01": total.neto,
        "P02": dividir(total.neto - total.costo, total.neto) * 100,
        "P03": trimestre,
        "P04": (dividir(por_anio.get(anio), por_anio.get(anio - 1)) - 1) * 100 if por_anio.get(anio) else float("nan"),
        "P05": dividir(total.neto, total.tickets),
        "P07": dividir(total.devuelto, total.vendido) * 100,
        "P08": activos,
        "P09": al_cierre,
        "P10": dividir(total.costo, sum(promedio_categoria.values())),
        "P12": noviembre * 100 if noviembre is not None else float("nan"),
        "P13": dividir(total.tickets_tienda, visitantes) * 100,
        "P14": dividir(total.neto_tienda, superficie),
        "P15": dividir(total.neto, meta) * 100,
        "P16": dividir(total.neto_digital, total.neto) * 100,
    }
    verdad = {p: {CLAVE_UNICA: float(v) if v is not None else float("nan")} for p, v in unicos.items()}
    verdad["P06"] = {f["nombre_pais"]: float(f["neto"]) for f in paises}
    verdad["P11"] = {f["categoria"]: dividir(f["margen"], promedio_categoria[f["categoria"]]) for f in margen_categoria}
    return dict(sorted(verdad.items()))


def oficial(spark: SparkSession, lab: Laboratorio) -> dict[str, dict[str, float]]:
    """Valor de cada pregunta según la capa semántica, en las mismas unidades que `calcular`."""
    valores = {}
    for pregunta in PREGUNTAS:
        factor = 100 if pregunta.unidad == "%" else 1
        filas = spark.sql(pregunta.consulta(lab)).collect()
        if len(filas[0]) == 1:
            valores[pregunta.id] = {CLAVE_UNICA: float(filas[0][0]) * factor}
        else:
            valores[pregunta.id] = {fila[0]: float(fila[1]) * factor for fila in filas}
    return valores


def diferencias(una: dict, otra: dict, tolerancia: float = 1e-6) -> list[str]:
    """Preguntas en que dos cálculos no coinciden."""
    return [
        f"{p}: {una[p]} frente a {otra.get(p)}"
        for p in una
        if una[p].keys() != otra.get(p, {}).keys()
        or any(not math.isclose(v, otra[p][k], rel_tol=tolerancia) for k, v in una[p].items())
    ]
