"""Controles de calidad de oro. Cada consulta cuenta registros que incumplen la regla."""

from pyspark.sql import SparkSession

from lab_retail.configuracion import Laboratorio

LLAVES = {
    "dim_fecha": "fecha",
    "dim_pais": "cod_pais",
    "dim_canal": "cod_canal",
    "dim_tienda": "id_tienda",
    "dim_producto": "id_producto",
    "dim_cliente": "id_cliente",
    "fct_ventas": "id_linea",
    "fct_inventario_semanal": "fecha_corte, id_tienda, id_producto",
    "fct_trafico_diario": "fecha, id_tienda",
    "fct_presupuesto_mensual": "mes, id_tienda",
}
REFERENCIAS = (
    ("fct_ventas", "fecha", "dim_fecha", "fecha"),
    ("fct_ventas", "id_tienda", "dim_tienda", "id_tienda"),
    ("fct_ventas", "id_producto", "dim_producto", "id_producto"),
    ("fct_ventas", "id_cliente", "dim_cliente", "id_cliente"),
    ("fct_ventas", "cod_canal", "dim_canal", "cod_canal"),
    ("fct_inventario_semanal", "id_tienda", "dim_tienda", "id_tienda"),
    ("fct_inventario_semanal", "id_producto", "dim_producto", "id_producto"),
    ("dim_tienda", "cod_pais", "dim_pais", "cod_pais"),
    ("dim_cliente", "cod_pais", "dim_pais", "cod_pais"),
)


class ErrorDeCalidad(RuntimeError):
    """Un control encontró registros que incumplen su regla."""


def controles(lab: Laboratorio) -> dict[str, str]:
    def oro(tabla: str) -> str:
        return lab.tabla("oro", tabla)

    consultas = {
        f"{tabla} no está vacía": f"SELECT IF(COUNT(*) = 0, 1, 0) FROM {oro(tabla)}" for tabla in LLAVES
    }
    for tabla, llave in LLAVES.items():
        consultas[f"{tabla} tiene llave única"] = (
            f"SELECT COUNT(*) FROM (SELECT 1 FROM {oro(tabla)} GROUP BY {llave} HAVING COUNT(*) > 1)"
        )
    for hecho, columna, dimension, llave in REFERENCIAS:
        consultas[f"{hecho}.{columna} existe en {dimension}"] = (
            f"SELECT COUNT(*) FROM {oro(hecho)} h LEFT ANTI JOIN {oro(dimension)} d ON h.{columna} = d.{llave} "
            f"WHERE h.{columna} IS NOT NULL"
        )
    consultas["fct_ventas tiene importes coherentes"] = (
        f"SELECT COUNT(*) FROM {oro('fct_ventas')} "
        "WHERE imp_total <> imp_bruto - imp_dcto OR imp_iva >= imp_total OR tasa_cambio <= 0 OR cant <= 0"
    )
    return consultas


def validar(spark: SparkSession, lab: Laboratorio, informar=print) -> None:
    """Ejecuta los controles y se detiene si alguno falla."""
    fallidos = []
    for nombre, consulta in controles(lab).items():
        incumplen = spark.sql(consulta).first()[0]
        informar(f"{'FALLA' if incumplen else 'CORRECTO'}: {nombre}")
        if incumplen:
            fallidos.append(f"{nombre} ({incumplen} registros)")
    if fallidos:
        raise ErrorDeCalidad("Controles con fallas: " + "; ".join(fallidos))
