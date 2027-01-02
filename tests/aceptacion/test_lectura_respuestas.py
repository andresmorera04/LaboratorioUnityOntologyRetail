"""Criterios de la especificación lectura-respuestas. Cada prueba cita los suyos."""

import re
from pathlib import Path

RAIZ = Path(__file__).parents[2]


def test_el_informe_muestra_el_usuario():
    """2.2"""
    notebook = (RAIZ / "notebooks/09_evaluar.py").read_text(encoding="utf-8")
    assert "`Usuario` string" in notebook
    assert "i.usuario" in notebook


def test_la_guia_pide_un_nombre_generico_y_no_un_correo():
    """3.1"""
    guia = (RAIZ / "docs/guia_negocio.md").read_text(encoding="utf-8")
    fila = next(linea for linea in guia.splitlines() if linea.startswith("| `usuario` |"))
    assert "Usuario 1" in fila
    assert "correo" in fila


def test_el_repositorio_no_publica_archivos_de_respuestas_ni_correos_en_las_guias():
    """3.1"""
    assert not [p for p in RAIZ.rglob("respuestas*.csv") if ".git" not in p.parts]
    for guia in (RAIZ / "docs").glob("*.md"):
        assert not re.search(r"[\w.]+@[\w-]+\.\w+", guia.read_text(encoding="utf-8")), guia.name
