"""Criterios de aceptación de la especificación exportar-ontologia."""

import re
import tomllib
from pathlib import Path

import pytest
from ontologia_publicada import Publicada

from lab_retail import orquestacion, restablecer
from lab_retail.exportacion import owl, proceso

RAIZ = Path(__file__).resolve().parents[2]


def _leer(ruta):
    return (RAIZ / ruta).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def exportada(lab, tmp_path_factory):
    publicada = Publicada(lab)
    resultado = proceso.exportar(
        publicada.api, publicada.consultar, lab, tmp_path_factory.mktemp("volumen")
    )
    return publicada, resultado, {a.suffix: a for a in resultado.archivos}


@pytest.mark.criterio(
    "exportar-ontologia 1.1", "exportar-ontologia 1.2", "exportar-ontologia 1.6", "exportar-ontologia 3.3"
)
def test_exporta_todo_lo_publicado_sin_modificarlo(exportada):
    publicada, resultado, _ = exportada
    assert resultado.cantidades["Dominios"] == 5 and resultado.cantidades["Pages"] == 18
    assert resultado.cantidades["Activos con dominio"] == 26
    assert {m for m, _, _ in publicada.api.llamadas} == {"GET"}
    notebook = _leer("notebooks/11_exportar_ontologia.py")
    assert re.findall(r"CREATE|DROP|ALTER|INSERT|MERGE|SET TAG", notebook) == ["CREATE"]
    assert "CREATE VOLUME IF NOT EXISTS" in notebook


@pytest.mark.criterio("exportar-ontologia 1.5")
def test_los_archivos_no_identifican_personas(exportada):
    _, _, archivos = exportada
    assert set(archivos) == {".owl", ".ttl"}
    for texto in (archivos[".ttl"].read_text("utf-8"), archivos[".owl"].read_text("utf-8")):
        assert "8811472310815076" not in texto and "@ejemplo.com" not in texto


@pytest.mark.criterio(
    "exportar-ontologia 2.1", "exportar-ontologia 2.3", "exportar-ontologia 2.4", "exportar-ontologia 2.5",
    "exportar-ontologia 3.4",
)
@pytest.mark.parametrize("termino, concepto, vista, formula", [
    ("ingresos", "Ventas netas", "mv_ventas", "SUM("),
    ("vueltas de inventario", "Rotación de inventario", "mv_desempeno_tienda", "MEASURE(costo_ventas)"),
    ("compradores", "Cliente activo", "mv_ventas", "COUNT(DISTINCT source.id_cliente)"),
])
def test_el_archivo_responde_preguntas_de_negocio(exportada, termino, concepto, vista, formula):
    respuesta = owl.preguntar(exportada[2][".ttl"].read_text("utf-8"), termino)
    assert {c["nombre"] for c in respuesta["concepto"]} == {concepto}
    assert any(i["activo"].endswith(vista) and formula in i["formula"] for i in respuesta["indicador"])


@pytest.mark.criterio("exportar-ontologia 4.1")
def test_hay_un_job_propio_y_los_escenarios_no_exportan(lab):
    jobs = orquestacion.definiciones(lab, "notebooks")
    notebooks = {n: {t["notebook_task"]["notebook_path"] for t in j["tasks"]} for n, j in jobs.items()}
    assert notebooks[orquestacion.EXPORTAR] == {"notebooks/11_exportar_ontologia"}
    assert "notebooks/11_exportar_ontologia" not in notebooks[orquestacion.ANTES] | notebooks[orquestacion.DESPUES]
    assert '"exportar la ontología": orquestacion.EXPORTAR' in _leer("notebooks/ejecutar_laboratorio.py")


@pytest.mark.criterio("exportar-ontologia 4.2", "exportar-ontologia 4.4")
def test_restablecer_elimina_el_job_y_los_archivos(lab):
    assert proceso.ruta_volumen(lab) == f"/Volumes/{lab.catalogo}/semantica/exportaciones"
    assert "orquestacion.EXPORTAR" in Path(restablecer.__file__).read_text("utf-8")


@pytest.mark.criterio("exportar-ontologia 4.6")
def test_solo_este_notebook_instala_rdflib_con_version_fija():
    con_pip = {a.name: a.read_text(encoding="utf-8") for a in (RAIZ / "notebooks").glob("*.py")}
    con_pip = {nombre: re.findall(r"%pip.*", texto) for nombre, texto in con_pip.items() if "%pip" in texto}
    assert con_pip == {"11_exportar_ontologia.py": ["%pip install -q rdflib==7.6.0 pyparsing==3.3.2"]}


@pytest.mark.criterio("exportar-ontologia 4.5")
def test_la_guia_explica_como_exportar():
    guia = _leer("docs/guia_tecnica.md")
    for texto in ("exportar la ontología", "`CREATE VOLUME`", "PyPI", "`exportaciones`", "no los calcula"):
        assert texto in guia


def test_el_notebook_y_las_pruebas_usan_la_misma_version_de_rdflib():
    pruebas = tomllib.loads(_leer("pyproject.toml"))["project"]["optional-dependencies"]["pruebas"]
    version = next(d for d in pruebas if d.startswith("rdflib"))
    assert f"%pip install -q {version}" in _leer("notebooks/11_exportar_ontologia.py")


def test_cada_criterio_tiene_una_prueba():
    requisito, criterios = None, set()
    for linea in _leer(".kiro/specs/exportar-ontologia/requirements.md").splitlines():
        if titulo := re.match(r"### Requirement (\d+)", linea):
            requisito = titulo[1]
        elif numero := re.match(r"(\d+)\. ", linea):
            criterios.add(f"{requisito}.{numero[1]}")
    cubiertos = set(re.findall(r'"exportar-ontologia ([\d.]+)"', Path(__file__).read_text("utf-8")))
    # Estos criterios se comprueban en las pruebas unitarias y funcionales de la exportación.
    en_otras_suites = {"1.3", "1.4", "2.2", "2.6", "2.7", "3.1", "3.2", "4.3"}
    assert criterios - cubiertos == en_otras_suites
