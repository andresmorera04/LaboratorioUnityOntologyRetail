from datetime import date

import pytest
from pyspark.sql import functions as F

from lab_retail import generador as g
from lab_retail.configuracion import PERFILES

MES = date(2025, 11, 1)


@pytest.fixture(scope="module")
def lineas(spark, lab):
    return g.lineas_venta(spark, lab.perfil, MES, particiones=4).persist()


def huella(df):
    return df.select(F.sum(F.xxhash64(*sorted(df.columns)).cast("decimal(38,0)"))).first()[0]


def test_el_resultado_no_depende_del_particionado(spark, lab, lineas):
    assert huella(g.lineas_venta(spark, lab.perfil, MES, particiones=7)) == huella(lineas)


def test_cada_linea_es_unica_y_pertenece_al_mes(lineas):
    fila = lineas.agg(
        F.count("*").alias("n"), F.countDistinct("id_linea").alias("unicas"),
        F.min("fecha_hora").alias("desde"), F.max("fecha_hora").alias("hasta"),
    ).first()
    assert fila.n == fila.unicas > 500
    assert (fila.desde.month, fila.hasta.month) == (11, 11)


def test_los_importes_cuadran(lineas):
    malos = lineas.where(
        "importe_bruto <> cantidad * precio_unitario OR importe_total <> importe_bruto - importe_descuento "
        "OR importe_impuesto < 0 OR importe_total <= 0"
    )
    assert malos.count() == 0


def test_solo_venden_tiendas_abiertas(spark, lab, lineas):
    tiendas = g.tiendas(spark, lab.perfil)
    cerradas = lineas.join(tiendas, "id_tienda").where(
        "to_date(fecha_hora) < fecha_apertura OR to_date(fecha_hora) > fecha_cierre"
    )
    assert cerradas.count() == 0


def test_incluye_las_complejidades_del_retail(spark, lab):
    # Los traslados son cerca del 1 % de los tickets, así que se revisa un mes con más volumen que el del perfil prueba.
    lineas = g.lineas_venta(spark, PERFILES["demo"], MES, particiones=4)
    assert {f[0] for f in lineas.select("cod_mov").distinct().collect()} == {"V", "T"}
    assert {f[0] for f in lineas.select("cod_est").distinct().collect()} == {"C", "A", "P"}
    assert lineas.select("moneda").distinct().count() >= 6
    assert lineas.where("id_cliente is null").count() > 0


def test_el_punto_de_venta_reenvia_lineas(lineas):
    pos = g.ventas_pos(lineas)
    assert pos.count() > pos.select("id_linea").distinct().count()


def test_las_devoluciones_son_posteriores_a_la_venta(lineas):
    devueltas = g.devoluciones(lineas).join(
        lineas.select(F.col("id_linea").alias("id_linea_original"), "fecha_hora"), "id_linea_original"
    )
    vendidas = lineas.where("cod_est = 'C' AND cod_mov = 'V'").count()
    assert 0.02 < devueltas.count() / vendidas < 0.065  # la tasa simulada es de 4 %
    assert devueltas.where("fecha_devolucion <= to_date(fecha_hora)").count() == 0


def test_el_inventario_tiene_un_registro_por_corte_tienda_y_producto(spark, lab):
    inventario = g.inventario(spark, lab.perfil, MES, particiones=4)
    assert inventario.count() == inventario.select("fecha_corte", "id_tienda", "id_producto").distinct().count()
    assert {f[0].isoweekday() for f in inventario.select("fecha_corte").distinct().collect()} == {6}


def test_los_productos_vendidos_pertenecen_al_surtido(spark, lab, lineas):
    surtido = g.inventario(spark, lab.perfil, MES, particiones=4).select("id_tienda", "id_producto").distinct()
    abiertas = surtido.select("id_tienda").distinct()
    assert lineas.join(abiertas, "id_tienda").join(surtido, ["id_tienda", "id_producto"], "left_anti").count() == 0


def test_clientes_fisicos_juridicos_e_internos(spark, lab):
    clientes = g.clientes(spark, lab.perfil)
    tipos = {f["tipo_cliente"]: f["count"] for f in clientes.groupBy("tipo_cliente").count().collect()}
    assert set(tipos) == {"F", "J"} and tipos["F"] > tipos["J"] > 0
    assert clientes.where("es_interno").count() == g.clientes_internos(lab.perfil)


def test_trafico_y_presupuesto_tienen_valores_positivos(spark, lab):
    assert g.trafico(spark, lab.perfil, MES).where("visitantes <= 0").count() == 0
    assert g.presupuesto(spark, lab.perfil).where("meta_usd <= 0").count() == 0
