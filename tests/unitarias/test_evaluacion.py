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


@pytest.mark.parametrize(
    ("texto", "unidad", "esperado"),
    [
        ("La rotación de inventario en 2025 fue de 5.86 veces", "veces", 5.86),
        ("La tasa de quiebre de stock en noviembre de 2026 fue de 39.19%.", "%", 39.19),
        ("La tasa de conversión de las tiendas en 2025 fue de 42.2%", "%", 42.2),
        ("6.95% en 2025 frente a 2024.", "%", 6.95),
        ("Las ventas comparables crecieron 9.45% en 2025 frente a 2024.", "%", 9.45),
        ("En 2025 USD 1.568.706.310", "USD", 1_568_706_310),
        ("2025: $1,568,706,310", "USD", 1_568_706_310),
        ("Al 30 de noviembre de 2026 hay 262.515 clientes activos", "clientes", 262_515),
        ("Del 2025-05-04 al 2025-08-02 vendimos $376.75 millones", "USD", 376.75e6),
        ("El 30/11/2026 el valor era 221.025.116 USD", "USD", 221_025_116),
        ("En el Q2 2025 vendimos 376,8 millones", "USD", 376.8e6),
        ("En los últimos 12 meses compraron 262515 clientes", "clientes", 262_515),
        ("De 1.480 millones a 1.568 millones, un 0,86 % más", "%", 0.86),
        ("El 31,07 % de las ventas, 487 millones USD", "USD", 487e6),
    ],
)
def test_lee_la_cifra_y_no_el_periodo_de_una_frase(texto, unidad, esperado):
    assert e.leer_numero(texto, unidad)[0].valor == pytest.approx(esperado)


@pytest.mark.parametrize("texto", ["No hay datos de 2025", "Faltan datos del segundo trimestre de 2025 y del Q3 2025"])
def test_una_frase_que_solo_menciona_periodos_no_tiene_cifra(texto):
    assert e.leer_numero(texto, "USD") == []


@pytest.mark.parametrize(
    "texto", ["2025", "$2025", "2025 clientes", "USD 2025", "Hay 2025 clientes", "Son 2.025 clientes"]
)
def test_una_cifra_que_parece_un_anio_se_lee_como_cifra(texto):
    assert e.leer_numero(texto, "clientes")[0].valor == 2025


def test_dos_frases_con_el_mismo_anio_y_distinta_cifra_no_son_consistentes():
    lista = [
        respuesta("P10", "La rotación en 2025 fue de 5,86 veces"),
        respuesta("P10", "La rotación en 2025 fue de 3,10 veces", ronda="2"),
    ]
    assert e.evaluar(lista, VERDAD)[0].consistencia == 0


def test_la_plantilla_incluye_el_usuario():
    assert e.plantilla().splitlines()[0].split(";") == [*e.COLUMNAS, "usuario"]


@pytest.mark.parametrize("columna", ["usuario", "Usuario (email)"])
def test_el_informe_separa_los_usuarios_y_conserva_el_total(columna):
    filas = [
        "despues;Genie One;1;P02;;29,06 %;Usuario 1",
        "despues;Genie One;2;P02;;29,06 %;Usuario 1",
        "despues;Genie One;1;P02;;35 %;Usuario 2",
    ]
    respuestas = e.leer_respuestas("\n".join([f"{ENCABEZADO};{columna}", *filas]))
    assert [r.usuario for r in respuestas] == ["Usuario 1", "Usuario 1", "Usuario 2"]
    resultado = {i.usuario: i for i in e.evaluar(respuestas, VERDAD)}
    assert (resultado["Usuario 1"].exactitud, resultado["Usuario 1"].consistencia) == (1, 1)
    assert (resultado["Usuario 2"].exactitud, resultado["Usuario 2"].consistencia) == (0, None)
    total = resultado[e.TODOS_LOS_USUARIOS]
    assert (total.respuestas, total.exactitud, total.consistencia) == (3, pytest.approx(2 / 3), 0)
    assert [d["usuario"] for d in e.detalle(respuestas, VERDAD)] == ["Usuario 1", "Usuario 1", "Usuario 2"]


def test_con_un_solo_usuario_no_se_repiten_las_filas():
    filas = [f"antes;Genie One;{n};P02;;30 %;Usuario 1" for n in (1, 2)]
    respuestas = e.leer_respuestas("\n".join([f"{ENCABEZADO};usuario", *filas]))
    assert len(e.evaluar(respuestas, VERDAD)) == 1
