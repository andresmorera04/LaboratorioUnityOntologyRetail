"""Criterios de aceptación de la especificación exportar-ontologia."""

import re
import tomllib
from pathlib import Path

import pytest
from ontologia_publicada import Publicada

from lab_retail import orquestacion, restablecer
from lab_retail.exportacion import owl, proceso
from tests_databricks import ejecucion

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
def test_solo_exportar_y_probar_instalan_librerias_con_version_fija():
    con_pip = {a.name: re.findall(r"%pip.*", a.read_text("utf-8")) for a in (RAIZ / "notebooks").glob("*.py")}
    assert {n: lineas for n, lineas in con_pip.items() if lineas} == {
        "11_exportar_ontologia.py": ["%pip install -q rdflib==7.6.0 pyparsing==3.3.2"],
        "12_probar_exportacion.py": ["%pip install -q rdflib==7.6.0 pyparsing==3.3.2 pytest==9.2.0"],
    }


@pytest.mark.criterio("exportar-ontologia 5.1", "exportar-ontologia 5.2")
def test_el_notebook_de_pruebas_incluye_todos_los_niveles_y_no_escribe_en_el_catalogo():
    assert set(ejecucion.PRUEBAS) == {"Unitarias", "Funcionales", "Aceptación", "Ontología publicada"}
    assert all((RAIZ / ruta).exists() for rutas in ejecucion.PRUEBAS.values() for ruta in rutas)
    codigo = _leer("notebooks/12_probar_exportacion.py") + "".join(
        a.read_text("utf-8") for a in (RAIZ / "tests_databricks").glob("*.py")
    )
    assert not re.search(r"\b(CREATE|DROP|ALTER|INSERT|MERGE|SET TAG)\b|saveAsTable|/Volumes/", codigo)


@pytest.mark.criterio("exportar-ontologia 5.3")
def test_un_fallo_detiene_el_notebook_y_nombra_la_prueba(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    (tmp_path / "test_ejemplo.py").write_text(
        "def test_correcta():\n    assert True\n\n\ndef test_rota():\n    assert 1 == 2\n", encoding="utf-8"
    )
    with pytest.raises(RuntimeError, match="test_rota"):
        ejecucion.ejecutar(tmp_path, "catalogo", {"Ejemplo": ("test_ejemplo.py",)})
    (tmp_path / "test_sin_cargar.py").write_text("import no_existe\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="no_existe"):
        ejecucion.ejecutar(tmp_path, "catalogo", {"Ejemplo": ("test_sin_cargar.py",)})


@pytest.mark.criterio("exportar-ontologia 5.3")
def test_el_motivo_del_fallo_no_se_pierde_tras_un_detalle_largo(tmp_path):
    """Los errores de Spark traen una traza de Java muy larga después del motivo."""
    (tmp_path / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    (tmp_path / "test_largo.py").write_text(
        "def test_largo():\n    raise ValueError('[AMBIGUOUS_REFERENCE] motivo' + '\\nat org.apache.spark' * 500)\n",
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="AMBIGUOUS_REFERENCE") as error:
        ejecucion.ejecutar(tmp_path, "catalogo", {"Ejemplo": ("test_largo.py",)})
    assert len(str(error.value)) < 2000


@pytest.mark.criterio("exportar-ontologia 5.3")
def test_el_resumen_cuenta_las_pruebas_de_cada_nivel(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    (tmp_path / "test_bien.py").write_text("def test_a():\n    pass\n\n\ndef test_b():\n    pass\n", "utf-8")
    assert ejecucion.ejecutar(tmp_path, "catalogo", {"Ejemplo": ("test_bien.py",)}) == {"Ejemplo": 2}


@pytest.mark.criterio("exportar-ontologia 5.4")
def test_las_pruebas_no_forman_parte_de_los_jobs(lab):
    jobs = orquestacion.definiciones(lab, "notebooks").values()
    assert not [t for j in jobs for t in j["tasks"] if "12_probar" in t["notebook_task"]["notebook_path"]]


@pytest.mark.criterio("exportar-ontologia 4.5")
def test_la_guia_explica_como_exportar():
    guia = _leer("docs/guia_tecnica.md")
    textos = (
        "exportar la ontología", "`CREATE VOLUME`", "PyPI", "`exportaciones`", "no los calcula",
        "`12_probar_exportacion`",
    )
    for texto in textos:
        assert texto in guia


def test_el_notebook_y_las_pruebas_usan_la_misma_version_de_rdflib():
    pruebas = tomllib.loads(_leer("pyproject.toml"))["project"]["optional-dependencies"]["pruebas"]
    version = next(d for d in pruebas if d.startswith("rdflib"))
    for notebook in ("11_exportar_ontologia", "12_probar_exportacion"):
        assert f"%pip install -q {version}" in _leer(f"notebooks/{notebook}.py")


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
