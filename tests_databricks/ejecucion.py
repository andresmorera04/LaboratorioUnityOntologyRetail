"""Ejecuta las pruebas de la exportación en el proceso del notebook y resume el resultado por nivel."""

import os
import sys
from collections.abc import Mapping
from pathlib import Path

import pytest

PRUEBAS = {
    "Unitarias": ("tests/unitarias/test_exportacion_lectura.py", "tests/unitarias/test_exportacion_owl.py"),
    "Funcionales": ("tests/funcionales/test_exportacion.py",),
    "Aceptación": ("tests/aceptacion/test_exportar_ontologia.py",),
    "Ontología publicada": ("tests_databricks/test_ontologia_publicada.py",),
}


class _Resultados:
    """Complemento de pytest que anota las pruebas correctas y el motivo de cada fallo."""

    def __init__(self):
        self.correctas, self.fallos = 0, []

    def pytest_runtest_logreport(self, report):
        if report.failed:
            self._anotar_fallo(report)
        elif report.when == "call" and report.passed:
            self.correctas += 1

    def pytest_collectreport(self, report):
        if report.failed:
            self._anotar_fallo(report)

    def _anotar_fallo(self, report):
        # Spark añade al motivo una traza de Java muy larga: basta con el comienzo.
        detalle = getattr(report.longrepr, "reprcrash", None)
        motivo = detalle.message if detalle else report.longreprtext
        self.fallos.append(f"{report.nodeid}\n{motivo[:800]}")


def ejecutar(raiz: str | Path, catalogo: str, pruebas: Mapping[str, tuple[str, ...]] = PRUEBAS) -> dict[str, int]:
    """Devuelve cuántas pruebas pasaron en cada nivel. Si falla alguna, lanza un error que la nombra."""
    raiz = Path(raiz).resolve()
    cantidades, fallos = {}, []
    anterior, escribir = os.environ.get("LAB_CATALOGO"), sys.dont_write_bytecode
    # La carpeta del repositorio puede ser de solo lectura en el workspace.
    os.environ["LAB_CATALOGO"], sys.dont_write_bytecode = catalogo, True
    try:
        for nivel, rutas in pruebas.items():
            resultados = _Resultados()
            codigo = pytest.main(
                [*(str(raiz / r) for r in rutas), "-c", str(raiz / "pyproject.toml"), "-o", "addopts=", "-q",
                 "--import-mode=importlib", "--strict-markers", "-p", "no:cacheprovider"],
                plugins=[resultados],
            )
            cantidades[nivel] = resultados.correctas
            fallos += resultados.fallos
            if codigo != pytest.ExitCode.OK and not resultados.fallos:
                fallos.append(f"{nivel}: pytest terminó con el código {int(codigo)}")
    finally:
        sys.dont_write_bytecode = escribir
        if anterior is None:
            del os.environ["LAB_CATALOGO"]
        else:
            os.environ["LAB_CATALOGO"] = anterior
    if fallos:
        raise RuntimeError(f"Pruebas con fallos: {len(fallos)}. Correctas: {cantidades}.\n\n" + "\n\n".join(fallos))
    return cantidades
