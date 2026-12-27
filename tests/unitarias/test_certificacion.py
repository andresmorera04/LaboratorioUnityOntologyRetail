from datetime import datetime, timedelta

import pytest

from lab_retail import certificacion as c
from lab_retail import evaluacion as e
from lab_retail.preguntas import PREGUNTAS

INICIO = datetime(2026, 12, 27, 4, 0)
VERDAD = {p.id: {"total": 100.0} for p in PREGUNTAS}


def minuto(n):
    return INICIO + timedelta(minutes=n)


def respuesta(pregunta, valor, canal, ronda="1", escenario="despues"):
    return e.Respuesta(escenario, canal, ronda, pregunta, (("", valor),))


@pytest.mark.parametrize(
    ("sentencia", "esperado"),
    [
        ("SELECT MEASURE(v) FROM `spark_catalog`.`semantica`.`mv_ventas`", {"semantica"}),
        ("SELECT * FROM spark_catalog.oro.a x JOIN spark_catalog.plata.b y ON x.id = y.id", {"oro", "plata"}),
        ("SELECT * FROM spark_catalog.semantica.clientes_activos(DATE'2026-11-30')", {"semantica"}),
        ("SELECT * FROM `workspace`.`otro`.`t_mdc`", {c.AJENA}),
        ("SELECT table_name FROM system.information_schema.tables", set()),
        ("SHOW TABLES IN spark_catalog.oro", set()),
        ("/* onechat_get_asset_info_table_detail */ DESCRIBE DETAIL `spark_catalog`.`oro`.`fct_ventas`", set()),
        ("SELECT 'spark_catalog.oro.fct_ventas' AS texto", set()),
    ],
)
def test_reconoce_las_capas_que_lee_una_consulta(lab, sentencia, esperado):
    assert c.capas(sentencia, lab) == esperado


@pytest.mark.parametrize(
    ("accion", "parametros", "esperado"),
    [
        ("UpdateTagSecurableAssignments",
         r'{"changes":"{\"add_tags\":[{\"key\":\"system.certification_status\",\"value\":\"certified\"}]}"}', True),
        ("UpdateTagSecurableAssignments",
         r'{"changes":"{\"remove_tags\":[{\"key\":\"system.certification_status\",\"value\":\"certified\"}]}"}', False),
        ("UpdateTagSecurableAssignments",
         r'{"changes":"{\"add_tags\":[{\"key\":\"system.certification_status\",\"value\":\"deprecated\"}]}"}', False),
        ("createEntityTagAssignment",
         r'{"tag_assignment":"{\"tag_key\":\"system.certification_status\",\"tag_value\":\"certified\"}"}', True),
        ("deleteEntityTagAssignment", '{"tag_key":"system.certification_status"}', False),
    ],
)
def test_interpreta_cada_cambio_de_certificacion(accion, parametros, esperado):
    assert c.queda_certificado(accion, parametros) is esperado


def cambios(lab, n, estado):
    return [c.Cambio(minuto(n), lab.esquema(esquema), estado) for esquema in ("semantica", "plata", "oro")]


def test_clasifica_cada_pregunta_segun_el_estado_en_ese_momento(lab):
    historial = cambios(lab, 20, True) + cambios(lab, 40, False)
    casos = {5: c.ANTES, 15: c.SIN_ESQUEMAS, 30: c.CON_ESQUEMAS, 50: c.SIN_ESQUEMAS}
    for momento, esperado in casos.items():
        assert c.fase(minuto(momento), minuto(10), historial, lab) == esperado
    assert c.fase(minuto(30), minuto(10), historial[:2], lab) == c.PARCIAL
    assert c.fase(minuto(30), None, historial, lab) == c.ANTES


def test_atribuye_las_consultas_a_la_pregunta_de_su_usuario(lab):
    preguntas = [(minuto(1), "ana@x.com"), (minuto(2), "luis@x.com"), (minuto(5), "ana@x.com")]
    consultas = [
        (minuto(3), "ana@x.com", "SELECT 1 FROM spark_catalog.oro.fct_ventas"),
        (minuto(3), "luis@x.com", "SELECT 1 FROM otro.a.b"),
        (minuto(6), "ana@x.com", "SELECT 1 FROM spark_catalog.semantica.mv_ventas"),
        (minuto(7), "ana@x.com", "SELECT 1 FROM otro.a.b"),
        (minuto(0), "ana@x.com", "SELECT 1 FROM spark_catalog.plata.ventas"),
    ]
    usos = c.usos(preguntas, consultas, None, [], lab)
    assert [u.capas for u in usos] == [{"oro"}, {c.AJENA}, {"semantica", c.AJENA}]
    assert [u.usuario for u in usos] == ["Usuario 1", "Usuario 2", "Usuario 1"]
    assert "@" not in str(usos)


def test_resume_las_capas_y_cuenta_aparte_lo_ajeno():
    usos = [
        c.Uso(INICIO, "Usuario 1", c.ANTES, frozenset({"oro", c.AJENA})),
        c.Uso(INICIO, "Usuario 1", c.ANTES, frozenset({c.AJENA})),
        c.Uso(INICIO, "Usuario 2", c.CON_ESQUEMAS, frozenset({"semantica"})),
        c.Uso(INICIO, "Usuario 2", c.CON_ESQUEMAS, frozenset()),
    ]
    antes, despues = c.resumir_usos(usos)
    assert (antes["Caso"], antes["Usuario"], antes["Preguntas"]) == (c.ANTES, "Usuario 1", 2)
    assert (antes["oro"], antes["semantica"], antes["Solo datos ajenos"], antes["Sin consultas"]) == (1, 0, 1, 0)
    assert (despues["Caso"], despues["semantica"], despues["Sin consultas"]) == (c.CON_ESQUEMAS, 1, 1)


def test_compara_los_aciertos_por_pregunta():
    con, sin = e.CANAL_PRINCIPAL, c.CANAL_SIN_ESQUEMAS
    lista = [
        respuesta("P01", "100", con), respuesta("P01", "100", con, "2"), respuesta("P01", "50", sin),
        respuesta("P02", "50", con), respuesta("P02", "100", sin),
        respuesta("P03", "100", con), respuesta("P03", "100", sin),
        respuesta("P05", "100", con),  # sin pareja
        respuesta("P01", "50", con, escenario="antes"),
    ]
    filas = {f["Pregunta"]: f for f in c.comparar(lista, VERDAD)}
    assert set(filas) == {"P01", "P02", "P03"}
    assert (filas["P01"]["Con esquemas"], filas["P01"]["Sin esquemas"]) == ("2 de 2", "0 de 1")
    assert [filas[p]["Resultado"] for p in ("P01", "P02", "P03")] == [c.MEJORA, c.EMPEORA, c.IGUAL]


@pytest.mark.parametrize(
    ("mejoran", "empeoran", "esperado"),
    [(0, 0, "ninguna diferencia"), (5, 0, "variación normal"), (6, 0, "mejora"), (0, 6, "perjudica"),
     (7, 1, "variación normal")],
)
def test_la_conclusion_exige_una_diferencia_clara(mejoran, empeoran, esperado):
    filas = [{"Resultado": c.MEJORA}] * mejoran + [{"Resultado": c.EMPEORA}] * empeoran + [{"Resultado": c.IGUAL}]
    assert esperado in c.conclusion(filas)


def test_sin_respuestas_de_los_dos_casos_no_concluye():
    assert "Faltan" in c.conclusion(c.comparar([respuesta("P01", "100", e.CANAL_PRINCIPAL)], VERDAD))
