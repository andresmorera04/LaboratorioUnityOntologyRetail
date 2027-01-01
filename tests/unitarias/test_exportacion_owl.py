import pytest
from ontologia_publicada import Publicada
from rdflib import OWL, RDF, RDFS, XSD, Graph, Literal
from rdflib.compare import isomorphic
from rdflib.namespace import DCTERMS, SKOS

from lab_retail.exportacion import lectura, owl

BASE = "https://ejemplo.com/ontologia#"


@pytest.fixture(scope="module")
def modelo(lab):
    p = Publicada(lab)
    return lectura.leer(p.api, p.consultar, lab)


@pytest.fixture(scope="module")
def archivos(modelo):
    return owl.generar(modelo, BASE)


@pytest.fixture(scope="module")
def grafo(archivos):
    return Graph().parse(data=archivos["ontologia_retail.ttl"], format="turtle")


def nodo(nombre):
    return owl.URIRef(BASE + nombre)


def test_las_dos_escrituras_tienen_el_mismo_contenido(archivos, grafo):
    assert set(archivos) == {"ontologia_retail.owl", "ontologia_retail.ttl"}
    assert isomorphic(grafo, Graph().parse(data=archivos["ontologia_retail.owl"], format="xml"))


def test_las_tablas_de_oro_son_clases_con_propiedades_y_llave(grafo):
    ventas = nodo("oro.fct_ventas")
    assert (ventas, RDF.type, OWL.Class) in grafo
    importe = nodo("oro.fct_ventas.imp_total")
    assert (importe, RDF.type, OWL.DatatypeProperty) in grafo
    assert (importe, RDFS.domain, ventas) in grafo and (importe, RDFS.range, XSD.decimal) in grafo
    assert list(grafo.objects(nodo("oro.dim_tienda"), OWL.hasKey))
    assert (nodo("plata.ventas"), RDF.type, OWL.Class) not in grafo


def test_las_llaves_foraneas_son_relaciones_de_muchos_a_uno(grafo):
    relacion = nodo("oro.fct_ventas.id_tienda.dim_tienda")
    assert {OWL.ObjectProperty, OWL.FunctionalProperty} == set(grafo.objects(relacion, RDF.type))
    assert (relacion, RDFS.domain, nodo("oro.fct_ventas")) in grafo
    assert (relacion, RDFS.range, nodo("oro.dim_tienda")) in grafo


def test_cada_page_es_un_concepto_del_glosario(grafo):
    concepto = nodo("concepto.ventas_netas")
    assert (concepto, RDF.type, SKOS.Concept) in grafo
    assert (concepto, SKOS.altLabel, Literal("ingresos", lang="es")) in grafo
    assert (concepto, SKOS.inScheme, nodo("dominio.andina_retail.ventas")) in grafo
    assert "Las devoluciones" in str(grafo.value(concepto, SKOS.scopeNote))
    assert (concepto, nodo("seMideCon"), nodo("semantica.mv_ventas.ventas_netas")) in grafo


def test_los_indicadores_conservan_su_formula_y_su_origen(grafo):
    indicador = nodo("semantica.mv_ventas.margen_bruto")
    assert (indicador, RDF.type, nodo("Indicador")) in grafo
    assert str(grafo.value(indicador, nodo("expresion"))) == "MEASURE(ventas_netas) - MEASURE(costo_ventas)"
    assert (indicador, nodo("definidoEn"), nodo("activo.semantica.mv_ventas")) in grafo


def test_los_activos_conservan_dominios_y_certificacion(grafo):
    for activo, dominio in (("plata.ventas", "ventas"), ("semantica.clientes_activos", "clientes")):
        assert (nodo(f"activo.{activo}"), SKOS.inScheme, nodo(f"dominio.andina_retail.{dominio}")) in grafo
        assert str(grafo.value(nodo(f"activo.{activo}"), nodo("certificacion"))) == "certified"


def test_el_archivo_advierte_que_no_calcula(grafo):
    encabezado = grafo.value(predicate=RDF.type, object=OWL.Ontology)
    assert "no se calculan" in str(grafo.value(encabezado, DCTERMS.description))


def test_los_identificadores_no_dependen_del_catalogo(modelo, grafo):
    assert not [s for s in grafo.subjects() if "spark_catalog" in str(s)]


def test_la_comprobacion_acepta_lo_generado(modelo, archivos):
    assert owl.faltantes(modelo, archivos, BASE) == []


def _sin(archivos, *triple):
    """Copia de los archivos sin las tripletas indicadas. None equivale a cualquier valor."""
    copia = {}
    for nombre, formato in owl.ESCRITURAS.items():
        g = Graph().parse(data=archivos[nombre], format=formato)
        g.remove(triple)
        copia[nombre] = g.serialize(format=formato)
    return copia


@pytest.mark.parametrize("sujeto, nombre", [
    ("concepto.gmroi", "page GMROI"), ("semantica.mv_desempeno_tienda.gmroi", "mv_desempeno_tienda.gmroi"),
    ("oro.dim_pais", "oro.dim_pais"), ("oro.dim_pais.nombre_pais", "oro.dim_pais.nombre_pais"),
    ("oro.dim_tienda.cod_pais.dim_pais", "dim_tienda.cod_pais"), ("dominio.andina_retail.tiendas", "Tiendas"),
    ("activo.semantica.clientes_activos", "semantica.clientes_activos"),
])
def test_la_comprobacion_nombra_lo_que_falta(modelo, archivos, grafo, sujeto, nombre):
    assert (nodo(sujeto), None, None) in grafo
    faltas = owl.faltantes(modelo, _sin(archivos, nodo(sujeto), None, None), BASE)
    assert len(faltas) == 2 and all(nombre in f for f in faltas)


def test_la_comprobacion_detecta_un_enlace_perdido(modelo, archivos):
    faltas = owl.faltantes(modelo, _sin(archivos, nodo("oro.dim_tienda.cod_pais.dim_pais"), RDFS.range, None), BASE)
    assert len(faltas) == 2 and "dim_tienda.cod_pais" in faltas[0]


def test_la_comprobacion_detecta_un_texto_cambiado(modelo, archivos):
    alterados = {n: t.replace("Meta de ventas netas en USD", "Otra cosa") for n, t in archivos.items()}
    assert owl.faltantes(modelo, alterados, BASE)


def test_rechaza_una_base_que_no_es_un_identificador(modelo):
    with pytest.raises(ValueError, match="base"):
        owl.generar(modelo, "andina retail")


def test_las_preguntas_se_responden_solo_con_el_archivo(archivos):
    respuestas = owl.preguntar(archivos["ontologia_retail.ttl"], "ingresos", BASE)
    assert respuestas["concepto"][0]["nombre"] == "Ventas netas"
    assert any(i["nombre"] == "Ventas netas" and i["activo"].endswith("mv_ventas") for i in respuestas["indicador"])
    assert owl.preguntar(archivos["ontologia_retail.ttl"], "no existe", BASE) == {"concepto": [], "indicador": []}
