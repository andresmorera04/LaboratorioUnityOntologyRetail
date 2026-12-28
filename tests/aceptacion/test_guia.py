"""Aceptación de la guía de negocio y trazabilidad de los criterios."""

import re
from pathlib import Path

import pytest

from lab_retail import ontologia
from lab_retail.certificacion import CANAL_SIN_ESQUEMAS
from lab_retail.evaluacion import CANAL_PRINCIPAL
from lab_retail.preguntas import PREGUNTAS

RAIZ = Path(__file__).resolve().parents[2]
GUIA = (RAIZ / "docs/guia_negocio.md").read_text(encoding="utf-8")
# Criterio que solo se demuestra en integración, donde existen las metric views.
EN_OTRAS_SUITES = {"4.3": "tests/integrales/test_semantica.py"}


@pytest.mark.criterio("8.1", "8.2")
@pytest.mark.parametrize("pregunta", PREGUNTAS, ids=lambda p: p.id)
def test_cada_pregunta_tiene_prompt_unico_regla_y_confusion(pregunta):
    assert GUIA.count(f"```text\n{pregunta.texto}\n```") == 1
    assert pregunta.regla in GUIA and pregunta.confusion in GUIA


@pytest.mark.criterio("8.3")
def test_explica_como_repetir_en_varios_dias_y_canales():
    assert "otros dos días" in GUIA and "Genie Agent" in GUIA and "Genie móvil" in GUIA


@pytest.mark.criterio("8.4")
def test_incluye_el_valor_correcto_de_cada_pregunta():
    valores = GUIA[GUIA.index("## Valores correctos"):]
    assert all(re.search(rf"\| {p.id} \| .*\d.* \|", valores) for p in PREGUNTAS)


@pytest.mark.criterio("10.7")
def test_explica_las_rondas_con_y_sin_esquemas_certificados():
    apartado = GUIA[GUIA.index("## Parte 4. ¿Aporta certificar los esquemas?"):]
    filas = re.findall(r"^\| \d \| (Sí|No) \| `([^`]+)` \| (\d) \|$", apartado, re.M)
    con, sin = ("Sí", CANAL_PRINCIPAL), ("No", CANAL_SIN_ESQUEMAS)
    assert filas == [(*con, "1"), (*sin, "1"), (*sin, "2"), (*con, "2")]


def test_las_pages_citadas_existen(lab):
    tabla = GUIA[GUIA.index("## Preguntas conceptuales"): GUIA.index("## Valores correctos")]
    citadas = re.findall(r"^\| `.*\| ([^|]+) \|$", tabla, re.M)
    assert citadas and set(citadas) <= {p.titulo for p in ontologia.leer_paginas(lab)}


@pytest.mark.criterio("8.5")
def test_memory_es_opcional_y_ningun_paso_depende_de_ella():
    menciones = [linea for linea in GUIA.splitlines() if "Memory" in linea]
    assert len(menciones) == 1
    assert not re.match(r"\d+\. ", menciones[0])
    assert "Free Edition" in menciones[0] and "continúe" in menciones[0]


@pytest.mark.parametrize("documento", ["README.md", "docs/guia_negocio.md", "docs/guia_tecnica.md"])
def test_los_enlaces_internos_existen(documento):
    ruta = RAIZ / documento
    for enlace in re.findall(r"\]\((?!http|#)([^)]+)\)", ruta.read_text(encoding="utf-8")):
        assert (ruta.parent / enlace).exists(), enlace


def test_cada_criterio_de_la_especificacion_tiene_una_prueba():
    especificacion = (RAIZ / ".kiro/specs/laboratorio-unity-ontology/requirements.md").read_text(encoding="utf-8")
    criterios, requisito = set(), None
    for linea in especificacion.splitlines():
        if titulo := re.match(r"### Requirement (\d+)", linea):
            requisito = titulo[1]
        elif numero := re.match(r"(\d+)\. ", linea):
            criterios.add(f"{requisito}.{numero[1]}")
    codigo = "".join(a.read_text(encoding="utf-8") for a in Path(__file__).parent.glob("test_*.py"))
    marcas = " ".join(re.findall(r"mark\.criterio\(([^)]*)\)", codigo))
    cubiertos = set(re.findall(r'"([\d.]+)"', marcas))
    assert criterios - cubiertos == set(EN_OTRAS_SUITES)
