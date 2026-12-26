"""Contrasta las metric views con un cálculo independiente sobre las mismas tablas."""

import math
from datetime import date

import metric_view_local
import pytest

from lab_retail import agente, referencia, tableros
from lab_retail import semantica as s
from lab_retail.preguntas import PREGUNTAS

SEPTIEMBRE_A_NOVIEMBRE = "fecha BETWEEN '2025-09-01' AND '2025-11-30'"


@pytest.fixture(scope="module")
def vistas(spark, lab, medallon):
    spark.sql("CREATE DATABASE IF NOT EXISTS semantica")
    for nombre, definicion in s.metric_views(lab).items():
        metric_view_local.crear(spark, lab.tabla("semantica", nombre), definicion)
    return {n: lab.tabla("semantica", n) for n in s.metric_views(lab)}


@pytest.fixture(scope="module")
def verdad(spark, lab, medallon):
    with pytest.MonkeyPatch.context() as parche:
        parche.setattr(referencia, "TRIMESTRE_FISCAL_2", (date(2025, 9, 7), date(2025, 10, 4)))
        parche.setattr(referencia, "ULTIMO_CORTE", date(2025, 11, 29))
        parche.setattr(referencia, "FECHA_FIN", date(2025, 11, 30))
        return referencia.calcular(spark, lab)


def medida(spark, vista, nombre, filtro="TRUE"):
    return float(spark.sql(f"SELECT MEASURE({nombre}) FROM {vista} WHERE {filtro}").first()[0])


@pytest.mark.parametrize(
    ("pregunta", "vista", "nombre", "filtro", "factor"),
    [
        ("P01", "mv_ventas", "ventas_netas", "anio = 2025", 1),
        ("P02", "mv_ventas", "margen_bruto_pct", "anio = 2025", 100),
        ("P03", "mv_ventas", "ventas_netas", "fecha BETWEEN '2025-09-07' AND '2025-10-04'", 1),
        ("P05", "mv_ventas", "ticket_promedio", "anio = 2025", 1),
        ("P07", "mv_ventas", "tasa_devolucion", "anio = 2025", 100),
        ("P08", "mv_ventas", "clientes_con_compra", "fecha > '2024-11-30' AND fecha <= '2025-11-30'", 1),
        ("P09", "mv_inventario", "inventario_cierre_usd", "mes = '2025-11-01'", 1),
        ("P10", "mv_desempeno_tienda", "rotacion_inventario", "anio = 2025", 1),
        ("P12", "mv_inventario", "tasa_quiebre", "mes = '2025-11-01'", 100),
        ("P13", "mv_desempeno_tienda", "tasa_conversion", "anio = 2025", 100),
        ("P14", "mv_desempeno_tienda", "ventas_por_m2", "anio = 2025", 1),
        ("P15", "mv_desempeno_tienda", "cumplimiento_presupuesto", "anio = 2025", 100),
        ("P16", "mv_ventas", "participacion_digital", "anio = 2025", 100),
    ],
)
def test_la_medida_coincide_con_la_referencia(spark, vistas, verdad, pregunta, vista, nombre, filtro, factor):
    esperado = verdad[pregunta]["total"]
    assert not math.isnan(esperado)
    assert medida(spark, vistas[vista], nombre, filtro) * factor == pytest.approx(esperado, rel=1e-6)


def test_ventas_por_pais(spark, vistas, verdad):
    filas = spark.sql(
        f"SELECT pais, MEASURE(ventas_netas) v FROM {vistas['mv_ventas']} WHERE anio = 2025 "
        "GROUP BY pais ORDER BY v DESC LIMIT 5"
    ).collect()
    assert [f.pais for f in filas] == list(verdad["P06"])
    assert [float(f.v) for f in filas] == pytest.approx(list(verdad["P06"].values()))


def test_gmroi_por_categoria(spark, vistas, verdad):
    filas = spark.sql(
        f"SELECT categoria, MEASURE(gmroi) v FROM {vistas['mv_desempeno_tienda']} WHERE anio = 2025 "
        "AND categoria IS NOT NULL GROUP BY categoria"
    ).collect()
    assert {f.categoria: pytest.approx(float(f.v), rel=1e-6) for f in filas} == verdad["P11"]


def test_ventas_netas_es_igual_en_dos_metric_views(spark, vistas):
    una, otra = (medida(spark, vistas[v], "ventas_netas") for v in ("mv_ventas", "mv_desempeno_tienda"))
    assert una == pytest.approx(otra, rel=1e-9)


def test_todos_los_campos_se_pueden_consultar(spark, lab, vistas):
    for nombre, definicion in s.metric_views(lab).items():
        campos = ", ".join(c["name"] for c in definicion["fields"])
        medidas = ", ".join(f"MEASURE({m['name']})" for m in definicion["measures"])
        assert spark.sql(f"SELECT {campos} FROM {vistas[nombre]} GROUP BY ALL LIMIT 1").count() == 1
        assert len(spark.sql(f"SELECT {medidas} FROM {vistas[nombre]}").first()) == len(definicion["measures"])


def test_funcion_de_clientes_activos(spark, lab, vistas, verdad):
    spark.sql(s.sentencias_funciones(lab)[1])
    valor = spark.sql(f"SELECT * FROM {lab.tabla('semantica', 'clientes_activos')}(DATE'2025-11-30')").first()[0]
    assert valor == verdad["P08"]["total"]


def test_la_funcion_de_comparables_se_crea_y_devuelve_una_fila(spark, lab, vistas):
    spark.sql(s.sentencias_funciones(lab)[0])
    funcion = lab.tabla("semantica", "crecimiento_ventas_comparables")
    fila = spark.sql(f"SELECT * FROM {funcion}(2025)").first()
    assert fila.anio == 2025 and fila.ventas_actuales > 0


def test_los_comentarios_se_aplican_y_se_retiran(spark, lab, vistas):
    for sentencia in s.sentencias_comentarios(lab):
        spark.sql(sentencia)
    ventas = lab.tabla("oro", "fct_ventas")

    def comentario():
        return {c.name: c.metadata.get("comment") for c in spark.table(ventas).schema.fields}["cod_mov"]

    assert "devolución" in comentario()
    for sentencia in s.sentencias_comentarios(lab, quitar=True):
        spark.sql(sentencia)
    assert not comentario()


def test_las_consultas_oficiales_son_validas(spark, lab, vistas):
    """Preguntas de la evaluación, ejemplos del agente y tablero oficial: todas deben resolverse."""
    for sentencia in s.sentencias_funciones(lab):
        spark.sql(sentencia)
    esquema = lab.esquema("semantica")
    consultas = [p.consulta(lab) for p in PREGUNTAS]
    consultas += [sql.format(s=esquema) for _, sql in agente.EJEMPLOS]
    consultas += ["".join(c["queryLines"]) for c in tableros.oficial(lab)["datasets"]]
    for consulta in consultas:
        assert spark.sql(consulta).columns


def test_las_consultas_oficiales_coinciden_con_la_referencia(spark, lab, vistas, verdad):
    """Las preguntas cuyo periodo cubren los datos de prueba dan el mismo valor por los dos caminos."""
    for sentencia in s.sentencias_funciones(lab):
        spark.sql(sentencia)
    comparables = ["P01", "P02", "P05", "P06", "P07", "P10", "P11", "P13", "P14", "P15", "P16"]
    with pytest.MonkeyPatch.context() as parche:
        parche.setattr(referencia, "PREGUNTAS", [p for p in PREGUNTAS if p.id in comparables])
        oficial = referencia.oficial(spark, lab)
    assert referencia.diferencias({p: verdad[p] for p in comparables}, oficial) == []


@pytest.mark.parametrize(
    ("apertura", "cierre", "esperado"),
    [
        ("2020-05-10", None, 2022),
        ("2023-12-01", None, 2025),  # cumple justo 13 meses el 1 de enero de 2025
        ("2023-12-02", None, 2026),  # le falta un día
        ("2020-05-10", "2025-06-30", None),  # una tienda cerrada nunca es comparable
    ],
)
def test_primer_anio_en_que_una_tienda_es_comparable(spark, apertura, cierre, esperado):
    fin = f"DATE'{cierre}'" if cierre else "CAST(NULL AS DATE)"
    tienda = f"SELECT DATE'{apertura}' AS fecha_apertura, {fin} AS fecha_cierre"
    assert spark.sql(f"SELECT {s.ANIO_COMPARABLE} FROM ({tienda}) dim_tienda").first()[0] == esperado


def test_un_periodo_sin_datos_no_provoca_un_error(spark, lab, vistas):
    for nombre, definicion in s.metric_views(lab).items():
        medidas = ", ".join(f"MEASURE({m['name']})" for m in definicion["measures"])
        assert spark.sql(f"SELECT {medidas} FROM {vistas[nombre]} WHERE fecha = '1999-01-01'").first()
