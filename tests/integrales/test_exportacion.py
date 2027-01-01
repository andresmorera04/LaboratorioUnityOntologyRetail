"""La exportación con las columnas reales que crea el medallón."""

from ontologia_publicada import Publicada
from rdflib import OWL, RDF, RDFS, Graph

from lab_retail import semantica
from lab_retail.exportacion import lectura, owl


def test_exporta_todas_las_columnas_de_oro_con_su_tipo(spark, lab, medallon):
    columnas = {
        t: {c.name: c.dataType.simpleString() for c in spark.table(lab.tabla("oro", t)).schema.fields}
        for t in semantica.COMENTARIOS
    }
    publicada = Publicada(lab, columnas)
    modelo = lectura.leer(publicada.api, publicada.consultar, lab)
    archivos = owl.generar(modelo, owl.BASE)
    assert owl.faltantes(modelo, archivos, owl.BASE) == []
    grafo = Graph().parse(data=archivos["ontologia_retail.owl"], format="xml")
    propiedades = set(grafo.subjects(RDF.type, OWL.DatatypeProperty))
    assert len(propiedades) == sum(len(c) for c in columnas.values())
    assert all(grafo.value(p, RDFS.range) for p in propiedades)
