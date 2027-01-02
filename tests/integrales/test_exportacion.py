"""La exportación con las columnas reales que crea el medallón."""

import re

import pytest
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


@pytest.fixture
def information_schema(spark, lab):
    """Crea en Spark las vistas de `information_schema` que lee la exportación, con las columnas de Unity Catalog."""
    publicada = Publicada(lab)
    primarias, foraneas = publicada._table_constraints(), publicada._referential_constraints()

    def llave(esquema, nombre, **resto):
        return {"constraint_catalog": lab.catalogo, "constraint_schema": esquema, "constraint_name": nombre, **resto}

    def restriccion(esquema, fila, tipo):
        return llave(esquema, fila["constraint_name"], table_catalog=lab.catalogo, table_schema=esquema,
                     table_name=fila["table_name"], constraint_type=tipo)

    def columna(esquema, fila):
        return llave(esquema, fila["constraint_name"], table_catalog=lab.catalogo, table_schema=esquema,
                     table_name=fila["table_name"], column_name=fila["column_name"], ordinal_position=1)

    # `plata` repite los nombres de las llaves de `oro`: las consultas no deben mezclarlas.
    esquemas = ("oro", "plata")
    filas = {
        "table_constraints": [restriccion(e, f, t) for e in esquemas
                              for t, llaves in (("PRIMARY KEY", primarias), ("FOREIGN KEY", foraneas)) for f in llaves],
        "key_column_usage": [columna(e, f) for e in esquemas for f in (*primarias, *foraneas)],
        "referential_constraints": [
            llave(e, f["constraint_name"], unique_constraint_catalog=lab.catalogo, unique_constraint_schema=e,
                  unique_constraint_name=f"pk_{f['destino']}") for e in esquemas for f in foraneas
        ],
        "columns": [{"table_schema": "oro", "ordinal_position": i, **f} for i, f in enumerate(publicada._columns())],
        "routines": [{"routine_schema": "semantica", "specific_name": f["routine_name"], **f}
                     for f in publicada._routines()],
        "parameters": [{"specific_schema": "semantica", "ordinal_position": 0, **f} for f in publicada._parameters()],
        **{n: getattr(publicada, f"_{n}")() for n in ("tables", "table_tags", "schema_tags")},
    }
    spark.sql("CREATE DATABASE information_schema")
    for nombre, contenido in filas.items():
        esquema = ", ".join(f"{c} {'INT' if c == 'ordinal_position' else 'STRING'}" for c in contenido[0])
        spark.createDataFrame(contenido, esquema).write.saveAsTable(f"information_schema.{nombre}")
    yield
    spark.sql("DROP DATABASE information_schema CASCADE")


def test_las_consultas_a_information_schema_son_validas_en_spark(spark, lab, information_schema):
    """Ejecuta el SQL real. Una columna ambigua tras un JOIN solo se descubre así."""
    publicada, ejecutadas = Publicada(lab), []

    def consultar(sentencia):
        if "information_schema" not in sentencia:
            return publicada.consultar(sentencia)
        ejecutadas.append(sentencia)
        return [f.asDict() for f in spark.sql(sentencia).collect()]

    assert lectura.leer(publicada.api, consultar, lab) == lectura.leer(publicada.api, publicada.consultar, lab)
    consultadas = {t for s in ejecutadas for t in re.findall(r"information_schema\.(\w+)", s)}
    assert {"table_constraints", "key_column_usage", "referential_constraints"} <= consultadas
