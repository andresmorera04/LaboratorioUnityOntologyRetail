import pytest

from lab_retail import evaluacion as e
from lab_retail.preguntas import PREGUNTAS

ENCABEZADO = ";".join(e.COLUMNAS)
VERDAD = {p.id: {"total": 100.0} for p in PREGUNTAS} | {
    "P01": {"total": 1_568_706_309.98},
    "P02": {"total": 29.057},
    "P04": {"total": 0.864},
    "P06": {"México": 300.0, "Estados Unidos": 200.0},
}


def respuesta(pregunta, *valores, escenario="antes", canal="Genie One", ronda="1"):
    pares = tuple(v if isinstance(v, tuple) else ("", v) for v in valores)
    return e.Respuesta(escenario, canal, ronda, pregunta, pares)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("1.568.706.309,98 USD", 1_568_706_309.98),
        ("$1,568,706,309.98", 1_568_706_309.98),
        ("US$ 1,57 mil millones", 1.57e9),
        ("$1.57B", 1.57e9),
        ("Vendimos 1.569 millones de dólares", 1.569e9),
        ("262 515 clientes", 262_515),
        ("-3,5 %", -3.5),
        ("1 mil", 1000),
    ],
)
def test_lee_formatos_de_numero_habituales(texto, esperado):
    assert e.leer_numero(texto)[0].valor == pytest.approx(esperado)


@pytest.mark.parametrize("texto", ["No tengo datos suficientes", "", "N/D"])
def test_un_texto_sin_numero_no_tiene_lectura_y_no_es_correcto(texto):
    assert e.leer_numero(texto) == []
    assert not e.es_correcta(respuesta("P01", texto), VERDAD)


@pytest.mark.parametrize(
    ("pregunta", "texto", "correcta"),
    [
        ("P01", "1,57 mil millones", True),
        ("P01", "1.990.354.190", False),
        ("P01", "919.987.167.542", False),
        ("P02", "29,1 %", True),
        ("P02", "0,2906", True),
        ("P02", "0,29 %", False),
        ("P02", "29,34 %", True),  # 0,97 % de diferencia
        ("P02", "29,40 %", False),  # 1,18 % de diferencia
        ("P04", "0,9 %", True),
        ("P04", "5,65 %", False),
        ("P04", "1 %", False),
    ],
)
def test_exactitud_con_tolerancia_de_redondeo(pregunta, texto, correcta):
    assert e.es_correcta(respuesta(pregunta, texto), VERDAD) is correcta


def test_un_desglose_exige_todos_los_elementos():
    assert e.es_correcta(respuesta("P06", ("ESTADOS UNIDOS", "200"), ("Mexico", "300")), VERDAD)
    assert not e.es_correcta(respuesta("P06", ("México", "300")), VERDAD)
    assert not e.es_correcta(respuesta("P06", ("México", "300"), ("Chile", "200")), VERDAD)


def test_indicadores_por_escenario_y_canal():
    lista = [
        respuesta("P02", "35 %"), respuesta("P02", "29 %", ronda="2"), respuesta("P05", "80"),
        respuesta("P02", "29,06 %", escenario="despues"), respuesta("P02", "29,1 %", escenario="despues", ronda="2"),
        respuesta("P02", "29,06 %", escenario="despues", canal="Genie Agent"),
    ]
    resultado = {(i.escenario, i.canal): i for i in e.evaluar(lista, VERDAD)}
    antes = resultado["antes", "Genie One"]
    assert (antes.respuestas, antes.preguntas_repetidas, antes.consistencia) == (3, 1, 0)
    assert antes.exactitud == pytest.approx(1 / 3)
    despues = resultado["despues", e.TODOS_LOS_CANALES]
    assert (despues.exactitud, despues.consistencia) == (1, 1)
    assert resultado["despues", "Genie Agent"].consistencia is None


def test_la_consistencia_es_independiente_de_la_exactitud():
    lista = [respuesta("P05", "80"), respuesta("P05", "80,0", ronda="2")]
    (i,) = e.evaluar(lista, VERDAD)
    assert (i.exactitud, i.consistencia) == (0, 1)


def test_la_plantilla_vacia_no_cuenta_como_respuestas_y_cubre_todas_las_preguntas():
    texto = e.plantilla()
    assert e.leer_respuestas("\ufeff" + texto) == []
    assert all(f";{p.id};" in texto for p in PREGUNTAS)
    assert "antes;Genie Agent" not in texto


def test_lee_el_archivo_guardado_por_excel(tmp_path):
    archivo = tmp_path / "respuestas.csv"
    archivo.write_bytes(f"{ENCABEZADO}\nDespués;Genie One;1;p06;México;1,5\n".encode("cp1252"))
    (r,) = e.leer_archivo(archivo)
    assert (r.escenario, r.pregunta, r.valores) == ("despues", "P06", (("México", "1,5"),))


@pytest.mark.parametrize("contenido", ["a;b\n1;2\n", f"{ENCABEZADO}\nantes;x;1;P99;;3\n"])
def test_un_archivo_mal_formado_explica_el_problema(contenido):
    with pytest.raises(ValueError, match="columnas|Línea 2"):
        e.leer_respuestas(contenido)
