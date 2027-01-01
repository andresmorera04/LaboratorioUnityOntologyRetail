"""Traduce la ontología a OWL 2, con SKOS para el glosario.

Usa el vocabulario `uc:` que publicó Unity Catalog de código abierto y añade términos propios para lo que no cubre:
indicadores, dimensiones, funciones y certificación.
"""

import re

from rdflib import OWL, RDF, RDFS, XSD, BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.compare import isomorphic
from rdflib.namespace import DCTERMS, SKOS

from lab_retail.exportacion.modelo import Medida, Ontologia, identificador

BASE = "https://github.com/andresmorera04/LaboratorioUnityOntologyRetail/ontologia#"
UC = Namespace("https://unitycatalog.io/ns/knowledge#")
ESCRITURAS = {"ontologia_retail.owl": "xml", "ontologia_retail.ttl": "turtle"}
ADVERTENCIA = (
    "Ontología de Andina Retail exportada de Unity Ontology. Las fórmulas de los indicadores son texto informativo: "
    "no se calculan en OWL. Para obtener valores, consulte la metric view indicada en cada indicador."
)
TIPOS = {
    "string": XSD.string, "int": XSD.int, "bigint": XSD.long, "smallint": XSD.short, "tinyint": XSD.byte,
    "boolean": XSD.boolean, "date": XSD.date, "timestamp": XSD.dateTime, "timestamp_ntz": XSD.dateTime,
    "double": XSD.double, "float": XSD.float, "decimal": XSD.decimal, "binary": XSD.base64Binary,
}


class _Nombres:
    """Identificadores de cada elemento. No incluyen el catálogo, para que coincidan entre workspaces."""

    def __init__(self, modelo: Ontologia, base: str):
        if not re.fullmatch(r"(https?://|urn:)[^\s<>\"{}|\\^`]+[#/:]", base):
            raise ValueError(f"La base '{base}' debe ser un identificador que termine en #, / o dos puntos.")
        self.ns = Namespace(base)
        self._prefijo = f"{modelo.catalogo}."
        self._dominios = {d.id: self.ns[f"dominio.{identificador(d.nombre)}"] for d in modelo.dominios}

    def clase(self, nombre: str) -> URIRef:
        return self.ns[nombre.removeprefix(self._prefijo)]

    def activo(self, nombre: str) -> URIRef:
        return self.ns[f"activo.{nombre.removeprefix(self._prefijo)}"]

    def dominio(self, clave: str) -> URIRef:
        return self._dominios[clave]

    def concepto(self, titulo: str) -> URIRef:
        return self.ns[f"concepto.{identificador(titulo)}"]

    def relacion(self, r) -> URIRef:
        return self.ns[f"{self.clase(r.origen)[len(self.ns):]}.{'.'.join(r.columnas)}.{r.destino.split('.')[-1]}"]


def _texto(valor: str) -> Literal:
    return Literal(valor, lang="es")


def _agregar(grafo: Graph, sujeto: URIRef, *pares) -> None:
    """Añade cada par (propiedad, valor), salvo los textos vacíos."""
    for propiedad, valor in pares:
        if not isinstance(valor, Literal) or str(valor):
            grafo.add((sujeto, propiedad, valor))


def _vocabulario(grafo: Graph, ns: Namespace) -> None:
    """Declara los términos propios y el uso de los externos, como exige OWL 2 DL."""
    clases = {
        ns.Indicador: "Indicador oficial calculado por una metric view",
        ns.Dimension: "Campo de una metric view por el que se agrupa o filtra",
        ns.Funcion: "Función oficial de Unity Catalog",
    }
    relaciones = {
        ns.seMideCon: "Indicador oficial que mide un concepto",
        ns.definidoEn: "Metric view que define un indicador o una dimensión",
        ns.subdominioDe: "Dominio que contiene a otro",
    }
    anotaciones = {
        ns.expresion: "Fórmula en SQL de Databricks, solo informativa",
        ns.certificacion: "Estado de certificación en Unity Catalog",
        ns.parametros: "Parámetros de una función",
        ns.tipoDeActivo: "Tipo de objeto en Unity Catalog",
    }
    for tipo, terminos in (
        (OWL.Class, clases), (OWL.ObjectProperty, relaciones), (OWL.AnnotationProperty, anotaciones),
    ):
        for termino, descripcion in terminos.items():
            _agregar(
                grafo, termino, (RDF.type, tipo), (RDFS.label, _texto(termino[len(ns):])),
                (SKOS.definition, _texto(descripcion)),
            )
    externos = {
        OWL.Class: (SKOS.Concept, SKOS.ConceptScheme, UC.Domain, UC.Page, UC.Table),
        OWL.ObjectProperty: (SKOS.inScheme,),
        OWL.AnnotationProperty: (
            SKOS.prefLabel, SKOS.altLabel, SKOS.definition, SKOS.scopeNote, DCTERMS.title, DCTERMS.description,
            DCTERMS.relation, UC.subtitle, UC.fullName, UC.mapsTo, UC.mapsToColumn,
        ),
    }
    for tipo, terminos in externos.items():
        for termino in terminos:
            grafo.add((termino, RDF.type, tipo))


def _glosario(grafo: Graph, modelo: Ontologia, n: _Nombres) -> None:
    for d in modelo.dominios:
        sujeto = n.dominio(d.id)
        _agregar(
            grafo, sujeto, (RDF.type, SKOS.ConceptScheme), (RDF.type, UC.Domain), (SKOS.prefLabel, _texto(d.nombre)),
            (UC.subtitle, _texto(d.subtitulo)), (DCTERMS.description, _texto(d.descripcion)),
        )
        if d.padre:
            grafo.add((sujeto, n.ns.subdominioDe, n.dominio(d.padre)))
    for p in modelo.paginas:
        _agregar(
            grafo, n.concepto(p.titulo), (RDF.type, SKOS.Concept), (RDF.type, UC.Page),
            (SKOS.prefLabel, _texto(p.titulo)), (SKOS.definition, _texto(p.descripcion)),
            (SKOS.scopeNote, _texto(p.cuerpo)), (SKOS.inScheme, n.dominio(p.dominio)),
            *((SKOS.altLabel, _texto(s)) for s in p.sinonimos),
            *((DCTERMS.relation, n.activo(a)) for a in p.activos),
            *((n.ns.seMideCon, n.clase(i)) for i in p.indicadores),
        )


def _activos(grafo: Graph, modelo: Ontologia, n: _Nombres) -> None:
    for a in (*modelo.tablas, *modelo.funciones):
        es_tabla = a in modelo.tablas
        _agregar(
            grafo, n.activo(a.nombre), (RDF.type, UC.Table if es_tabla else n.ns.Funcion),
            (RDFS.label, Literal(a.nombre)), (UC.fullName, Literal(a.nombre)),
            (SKOS.definition, _texto(a.descripcion)), (n.ns.certificacion, Literal(a.certificacion)),
            *((SKOS.inScheme, n.dominio(d)) for d in a.dominios),
        )
        if es_tabla:
            grafo.add((n.activo(a.nombre), n.ns.tipoDeActivo, Literal(a.tipo)))
        else:
            firma = ", ".join(f"{p.nombre} {p.tipo}" for p in a.parametros)
            _agregar(grafo, n.activo(a.nombre), (n.ns.parametros, Literal(firma)))


def _modelo_dimensional(grafo: Graph, modelo: Ontologia, n: _Nombres) -> None:
    for t in modelo.clases():
        clase, nombre = n.clase(t.nombre), t.nombre.split(".")[-1]
        _agregar(
            grafo, clase, (RDF.type, OWL.Class), (RDFS.label, _texto(nombre)), (SKOS.definition, _texto(t.descripcion)),
            (UC.mapsTo, n.activo(t.nombre)), *((SKOS.inScheme, n.dominio(d)) for d in t.dominios),
        )
        for c in t.columnas:
            tipo = TIPOS.get(re.split(r"[(<]", c.tipo.lower())[0], XSD.string)
            _agregar(
                grafo, n.clase(f"{t.nombre}.{c.nombre}"), (RDF.type, OWL.DatatypeProperty),
                (RDFS.label, _texto(c.nombre)), (SKOS.definition, _texto(c.descripcion)), (RDFS.domain, clase),
                (RDFS.range, tipo), (UC.mapsTo, n.activo(t.nombre)), (UC.mapsToColumn, Literal(c.nombre)),
            )
        if t.llave:
            lista = BNode()
            Collection(grafo, lista, [n.clase(f"{t.nombre}.{c}") for c in t.llave])
            grafo.add((clase, OWL.hasKey, lista))
    for r in modelo.relaciones:
        origen, destino = r.origen.split(".")[-1], r.destino.split(".")[-1]
        _agregar(
            grafo, n.relacion(r), (RDF.type, OWL.ObjectProperty), (RDF.type, OWL.FunctionalProperty),
            (RDFS.label, _texto(f"{origen} se relaciona con {destino}")), (RDFS.domain, n.clase(r.origen)),
            (RDFS.range, n.clase(r.destino)), (UC.mapsTo, n.activo(r.origen)),
            *((UC.mapsToColumn, Literal(c)) for c in r.columnas),
        )


def _medidas(grafo: Graph, medidas: tuple[Medida, ...], tipo: URIRef, n: _Nombres) -> None:
    for m in medidas:
        _agregar(
            grafo, n.clase(m.id), (RDF.type, tipo), (SKOS.prefLabel, _texto(m.titulo)),
            (SKOS.definition, _texto(m.descripcion)), (n.ns.expresion, Literal(m.expresion)),
            (n.ns.definidoEn, n.activo(m.vista)), *((SKOS.altLabel, _texto(s)) for s in m.sinonimos),
        )


def construir(modelo: Ontologia, base: str = BASE) -> Graph:
    n = _Nombres(modelo, base)
    grafo = Graph()
    for prefijo, espacio in {"andina": n.ns, "uc": UC, "skos": SKOS, "owl": OWL, "dcterms": DCTERMS}.items():
        grafo.bind(prefijo, espacio)
    _agregar(
        grafo, URIRef(base.rstrip("#/:")), (RDF.type, OWL.Ontology),
        (DCTERMS.title, _texto("Ontología de Andina Retail")), (DCTERMS.description, _texto(ADVERTENCIA)),
    )
    _vocabulario(grafo, n.ns)
    _glosario(grafo, modelo, n)
    _activos(grafo, modelo, n)
    _modelo_dimensional(grafo, modelo, n)
    _medidas(grafo, modelo.indicadores, n.ns.Indicador, n)
    _medidas(grafo, modelo.dimensiones, n.ns.Dimension, n)
    return grafo


def generar(modelo: Ontologia, base: str = BASE) -> dict[str, str]:
    """Contenido de cada archivo, por nombre."""
    grafo = construir(modelo, base)
    return {nombre: grafo.serialize(format=formato) for nombre, formato in ESCRITURAS.items()}


def _esperados(modelo: Ontologia, n: _Nombres):
    """Descripción de cada elemento, su identificador y los textos y enlaces que no pueden faltar."""
    for d in modelo.dominios:
        yield f"dominio {d.nombre}", n.dominio(d.id), (d.nombre, d.descripcion)
    for p in modelo.paginas:
        yield f"page {p.titulo}", n.concepto(p.titulo), (
            p.titulo, p.descripcion, p.cuerpo, *p.sinonimos, n.dominio(p.dominio),
            *map(n.activo, p.activos), *map(n.clase, p.indicadores),
        )
    for a in (*modelo.tablas, *modelo.funciones):
        yield f"activo {a.nombre}", n.activo(a.nombre), (
            a.nombre, a.descripcion, a.certificacion, *map(n.dominio, a.dominios),
        )
    for t in modelo.clases():
        yield f"clase {t.nombre}", n.clase(t.nombre), (t.descripcion,)
        for c in t.columnas:
            yield f"columna {t.nombre}.{c.nombre}", n.clase(f"{t.nombre}.{c.nombre}"), (
                c.nombre, c.descripcion, n.clase(t.nombre),
            )
    for r in modelo.relaciones:
        yield f"relación {r.origen}.{', '.join(r.columnas)}", n.relacion(r), (
            *r.columnas, n.clase(r.origen), n.clase(r.destino),
        )
    for m in (*modelo.indicadores, *modelo.dimensiones):
        yield f"indicador o dimensión {m.id}", n.clase(m.id), (
            m.titulo, m.descripcion, m.expresion, *m.sinonimos, n.activo(m.vista),
        )


def faltantes(modelo: Ontologia, archivos: dict[str, str], base: str = BASE) -> list[str]:
    """Vuelve a leer cada archivo y devuelve lo que no conserva de la ontología publicada."""
    n = _Nombres(modelo, base)
    faltas, leidos = [], []
    for nombre, formato in ESCRITURAS.items():
        grafo = Graph().parse(data=archivos[nombre], format=formato)
        leidos.append(grafo)
        for elemento, sujeto, valores in _esperados(modelo, n):
            presentes = {str(o) for o in grafo.objects(sujeto)}
            if (sujeto, RDF.type, None) not in grafo:
                faltas.append(f"{nombre}: falta {elemento}")
            elif perdidos := [v for v in valores if v and str(v) not in presentes]:
                faltas.append(f"{nombre}: {elemento} no conserva '{perdidos[0][:80]}'")
    if not faltas and not isomorphic(*leidos):
        faltas.append("Los archivos .owl y .ttl no tienen el mismo contenido")
    return faltas


_PREGUNTA = """
SELECT DISTINCT ?nombre ?definicion ?activo ?formula WHERE {
  ?elemento a ?tipo ; skos:prefLabel ?nombre .
  OPTIONAL { ?elemento skos:definition ?definicion }
  OPTIONAL { ?elemento ?origen ?objeto . ?objeto uc:fullName ?activo }
  OPTIONAL { ?elemento andina:expresion ?formula }
  { ?elemento skos:prefLabel ?termino } UNION { ?elemento skos:altLabel ?termino }
  FILTER(LCASE(STR(?termino)) = LCASE(?buscado))
} ORDER BY ?nombre ?activo"""


def preguntar(turtle: str, termino: str, base: str = BASE) -> dict[str, list[dict]]:
    """Qué significa un término y con qué se mide, consultando solo el archivo exportado."""
    ns = Namespace(base)
    grafo = Graph().parse(data=turtle, format="turtle")
    espacios = {"andina": ns, "uc": UC, "skos": SKOS}
    return {
        nombre: [
            {str(k): str(v) for k, v in fila.asdict().items()}
            for fila in grafo.query(
                _PREGUNTA, initNs=espacios,
                initBindings={"tipo": tipo, "origen": origen, "buscado": Literal(termino)},
            )
        ]
        for nombre, tipo, origen in (
            ("concepto", SKOS.Concept, DCTERMS.relation), ("indicador", ns.Indicador, ns.definidoEn),
        )
    }
