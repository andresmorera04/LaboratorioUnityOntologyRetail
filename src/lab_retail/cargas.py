"""Escritura de tablas Delta. Los hechos se cargan por mes para poder reanudar si se agota la cuota de cómputo."""

from collections.abc import Callable
from datetime import date

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from lab_retail.configuracion import Laboratorio

TABLA_CONTROL = "control_cargas"
VERSION_DATOS = 1


def huella(lab: Laboratorio) -> str:
    """Identifica el perfil y la versión del generador con que se cargó un mes."""
    return f"{lab.nombre_perfil}-v{VERSION_DATOS}"


def guardar(df: DataFrame, nombre: str) -> None:
    """Reemplaza una tabla completa."""
    df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(nombre)


def crear_control(spark: SparkSession, lab: Laboratorio) -> str:
    """Crea la tabla de control. Se llama al preparar, para que dos cargas simultáneas no intenten crearla a la vez."""
    control = lab.tabla("bronce", TABLA_CONTROL)
    spark.sql(f"CREATE TABLE IF NOT EXISTS {control} (tabla STRING, mes DATE, huella STRING) USING DELTA")
    return control


def cargar_por_mes(
    spark: SparkSession,
    lab: Laboratorio,
    capa: str,
    tabla: str,
    constructor: Callable[[date], DataFrame],
    lista_meses: list[date],
    informar: Callable[[str], None] = print,
) -> None:
    """Carga los meses que falten. Repetir la llamada no duplica datos ni rehace lo terminado."""
    control = crear_control(spark, lab)
    destino = lab.tabla(capa, tabla)
    clave = f"{capa}.{tabla}"
    registros = spark.table(control).where(F.col("tabla") == clave).collect()
    if not spark.catalog.tableExists(destino) or any(r.huella != huella(lab) for r in registros):
        spark.sql(f"DROP TABLE IF EXISTS {destino}")
        spark.sql(f"DELETE FROM {control} WHERE tabla = '{clave}'")
        registros = []
    cargados = {r.mes for r in registros}
    for mes in lista_meses:
        if mes in cargados:
            continue
        df = constructor(mes)
        (
            df.select(*[c for c in df.columns if c != "mes"], "mes")
            .write.format("delta")
            .mode("overwrite")
            .option("replaceWhere", f"mes = '{mes.isoformat()}'")
            .partitionBy("mes")
            .saveAsTable(destino)
        )
        spark.sql(f"INSERT INTO {control} VALUES ('{clave}', DATE'{mes.isoformat()}', '{huella(lab)}')")
        informar(f"{clave}: {mes:%Y-%m} cargado")
