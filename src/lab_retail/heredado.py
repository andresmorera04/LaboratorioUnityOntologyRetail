"""Escenario antes: vistas que cada área creó por su cuenta, sobre las tablas de oro.

Son consultas válidas con criterios distintos. No llevan comentarios ni avisos: ese es justamente el problema que el
laboratorio quiere mostrar. La diferencia con las reglas oficiales se explica en la guía, no en Unity Catalog.
"""

from pyspark.sql import SparkSession

from lab_retail.configuracion import Laboratorio


def vistas(lab: Laboratorio) -> dict[str, str]:
    oro = lab.esquema("oro")
    return {
        # Incluye impuesto, tickets anulados y pendientes, y cuentas internas. No resta devoluciones.
        "ventas_comercial": f"""
            SELECT v.mes, t.nombre_pais AS pais, SUM(v.imp_total / v.tasa_cambio) AS ventas,
                   COUNT(DISTINCT v.id_ticket) AS tickets
            FROM {oro}.fct_ventas v JOIN {oro}.dim_tienda t ON v.id_tienda = t.id_tienda
            WHERE v.cod_mov = 'V'
            GROUP BY v.mes, t.nombre_pais""",
        # Excluye el impuesto, pero suma monedas distintas como si fueran la misma.
        "ventas_finanzas": f"""
            SELECT v.mes, t.nombre_pais AS pais, SUM(v.imp_total - v.imp_iva) AS ventas
            FROM {oro}.fct_ventas v JOIN {oro}.dim_tienda t ON v.id_tienda = t.id_tienda
            WHERE v.cod_mov = 'V' AND v.cod_est = 'C'
            GROUP BY v.mes, t.nombre_pais""",
        # Suma los cortes semanales de cada mes, así que cuenta varias veces la misma existencia.
        "stock_mensual": f"""
            SELECT i.mes, p.categoria, SUM(i.cant_exist) AS stock, SUM(i.cant_exist * i.costo_unit_usd) AS valor
            FROM {oro}.fct_inventario_semanal i JOIN {oro}.dim_producto p ON i.id_producto = p.id_producto
            GROUP BY i.mes, p.categoria""",
        # Cuenta a todo cliente con algún movimiento en la historia, incluidas las cuentas internas.
        "clientes_activos": f"""
            SELECT c.segmento, COUNT(DISTINCT v.id_cliente) AS clientes
            FROM {oro}.fct_ventas v JOIN {oro}.dim_cliente c ON v.id_cliente = c.id_cliente
            GROUP BY c.segmento""",
    }


def crear_vistas(spark: SparkSession, lab: Laboratorio) -> None:
    for nombre, consulta in vistas(lab).items():
        spark.sql(f"CREATE OR REPLACE VIEW {lab.tabla('heredado', nombre)} AS {consulta}")
