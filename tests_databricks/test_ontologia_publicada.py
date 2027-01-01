"""Pruebas integrales con la ontología publicada. Solo se ejecutan dentro de Databricks, con el notebook 12."""

import re

import pytest
from rdflib import OWL, RDF, Graph
from rdflib.compare import isomorphic

from lab_retail import semantica
from lab_retail.exportacion import owl
from lab_retail.ontologia import RUTA_PAGES


def test_la_exportacion_solo_lee(publicada, archivos):
    assert set(publicada.metodos) == {"GET"}
    assert {s.split()[0] for s in publicada.sentencias} == {"SELECT", "DESCRIBE"}


def test_las_columnas_coinciden_con_las_tablas_reales(spark, publicada):
    clases = publicada.modelo.clases()
    assert {t.nombre.split(".")[-1] for t in clases} == set(semantica.COMENTARIOS)
    for tabla in clases:
        reales = {c.name: c.dataType.simpleString() for c in spark.table(tabla.nombre).schema.fields}
        assert {c.nombre: c.tipo for c in tabla.columnas} == reales, tabla.nombre


def test_las_llaves_coinciden_con_las_declaradas(publicada, lab):
    llaves = {t.nombre: t.llave for t in publicada.modelo.clases() if t.llave}
    assert llaves == {lab.tabla("oro", t): (c,) for t, c in semantica.LLAVES_PRIMARIAS.items()}
    relaciones = {(r.origen, r.columnas, r.destino) for r in publicada.modelo.relaciones}
    assert relaciones == {
        (lab.tabla("oro", t), (c,), lab.tabla("oro", d)) for t, c, d in semantica.LLAVES_FORANEAS
    }


def test_los_indicadores_coinciden_con_las_metric_views_reales(spark, publicada, lab):
    exportados = {}
    for m in (*publicada.modelo.indicadores, *publicada.modelo.dimensiones):
        exportados.setdefault(m.vista, set()).add(m.nombre)
    assert set(exportados) == {lab.tabla("semantica", v) for v in semantica.metric_views(lab)}
    for vista, nombres in exportados.items():
        assert nombres == set(spark.table(vista).columns), vista


def test_incluye_todas_las_pages_publicadas_de_sus_dominios(publicada):
    dominios = {d.id for d in publicada.modelo.dominios}
    titulos = sorted(
        p["display_name"] for d in dominios
        for p in publicada.api.listar(RUTA_PAGES, "pages", {"filter": f'domain = "{d}"', "page_size": 100})
        if p.get("state") == "PUBLISHED" and p.get("domain") == d
    )
    assert titulos and titulos == sorted(p.titulo for p in publicada.modelo.paginas)


def test_los_dos_archivos_conservan_toda_la_ontologia(publicada, archivos):
    por_nombre = {nombre: archivos["." + nombre.rsplit(".", 1)[1]] for nombre in owl.ESCRITURAS}
    assert owl.faltantes(publicada.modelo, por_nombre) == []
    turtle, xml = Graph().parse(data=archivos[".ttl"]), Graph().parse(data=archivos[".owl"], format="xml")
    assert isomorphic(turtle, xml)
    columnas = sum(len(t.columnas) for t in publicada.modelo.clases())
    assert len(set(turtle.subjects(RDF.type, OWL.DatatypeProperty))) == columnas


def test_los_archivos_no_identifican_personas(publicada, archivos):
    yo = publicada.api.pedir("GET", "/api/2.0/preview/scim/v2/Me")
    for texto in archivos.values():
        assert yo["userName"] not in texto and str(yo["id"]) not in texto
        assert not re.search(r"[\w.]+@[\w-]+\.\w+", texto)


@pytest.mark.parametrize("termino, concepto, vista", [
    ("ingresos", "Ventas netas", "mv_ventas"),
    ("vueltas de inventario", "Rotación de inventario", "mv_desempeno_tienda"),
    ("compradores", "Cliente activo", "mv_ventas"),
])
def test_el_archivo_responde_preguntas_de_negocio(archivos, termino, concepto, vista):
    respuesta = owl.preguntar(archivos[".ttl"], termino)
    assert {c["nombre"] for c in respuesta["concepto"]} == {concepto}
    assert any(i["activo"].endswith(vista) for i in respuesta["indicador"])
