# Ontologías portables: cómo sacar de Databricks la ontología de Retail

Investigación y propuesta. Consultada el 1 de enero de 2027. Issue [34](https://github.com/andresmorera04/LaboratorioUnityOntologyRetail/issues/34). El desarrollo está en el issue [36](https://github.com/andresmorera04/LaboratorioUnityOntologyRetail/issues/36).

## Resumen

1. **Databricks anuncia cuatro formatos, pero no encontramos una exportación utilizable en el servicio administrado.** Anunció RDF, OWL, OKF y Apache Ossie el 16 de diciembre de 2026. Ni la documentación ni la API de Pages describen cómo exportar, y el blog de Ontology Manager dice que todavía no está disponible.
2. **OWL es el formato más adecuado para la ontología de Retail.** Es un estándar del W3C, está hecho para ontologías y otras plataformas lo leen.
3. **OWL y RDF no compiten.** Una ontología OWL se guarda y se intercambia como RDF. Al exportar en OWL se obtiene también RDF.
4. **OWL no ejecuta indicadores.** Conserva la definición y la fórmula de "ventas netas" como texto, pero otra herramienta no puede calcularla a partir de OWL.
5. **Propuesta:** un notebook de Databricks que lea la ontología publicada y la exporte en OWL, con OKF como segundo formato elegible. Apache Ossie se deja para cuando publique una versión estable. El responsable eligió [solo OWL 2](#7-decisión).

## 1. Qué permite Databricks hoy

Las fuentes de Databricks no coinciden entre sí:

| Fuente | Fecha | Qué dice |
|---|---|---|
| [Presentación de Unity Ontology](https://www.databricks.com/blog/introducing-unity-ontology-open-governed-context-layer-enterprise-ai) | 16 dic 2026 | Importa y exporta en RDF, OWL y OKF. Ossie, próximamente |
| [Nota de prensa](https://www.databricks.com/company/newsroom/press-releases/databricks-introduces-unity-ontology-open-governed-context-every) | Dic 2026 | Admite RDF, OWL, OKF y Ossie, sin distinguir cuáles están disponibles |
| [Presentación de Ontology Manager](https://www.databricks.com/blog/introducing-ontology-manager-control-plane-your-enterprise-ontology) | Dic 2026 | "Not yet. Import and export in open standards like OWL are coming next" |
| [Documentación de Unity Ontology](https://docs.databricks.com/aws/en/unity-ontology/), también [en Azure](https://learn.microsoft.com/es-mx/azure/databricks/unity-ontology/) | 23 dic 2026 | No menciona exportar ni estos formatos |
| [Documentación de Ontology Manager](https://docs.databricks.com/aws/en/unity-ontology/ontology-manager) | 23 dic 2026 | Solo describe importar documentos para crear pages |
| [API de Pages](https://docs.databricks.com/api/knowledge/v1/page) y [API de Domains](https://docs.databricks.com/api/domains/v1/domain) | Consultadas en ene 2027 | Leer, listar, crear, modificar y eliminar. Ninguna operación de exportación |
| [Herramientas MCP](https://docs.databricks.com/aws/en/agents/mcp-tools/unity-ontology) | 23 dic 2026 | Buscar y leer. Ninguna herramienta de exportación |
| [Unity Catalog de código abierto, rama `ontology`](https://github.com/unitycatalog/unitycatalog/blob/ontology/docs/usage/ontology.md) | 16 dic 2026 | Importa y exporta RDF y OWL. Ossie y OKF, planificados |

Una [auditoría independiente](https://www.databasin.ai/news/databricks-unity-ontology-oss-audit/) del 16 de diciembre llega a la misma conclusión: OWL funciona en el prototipo abierto y todavía no en el servicio administrado.

### La exportación del código abierto

La rama `ontology` ofrece `GET /knowledge/export?format=TURTLE`. Revisamos [su contrato](https://github.com/unitycatalog/unitycatalog/blob/ontology/api/all.yaml) y su código:

- Turtle es el único formato de salida.
- Incluye dominios, pages y enlaces a tablas. No incluye snippets.
- Es un prototipo para un servidor propio de Unity Catalog. No exporta desde un workspace de Databricks.

Su valor para el laboratorio es el **vocabulario**: define cómo expresar un dominio, una page o una tabla de Unity Catalog en RDF. Si se reutiliza, los archivos del laboratorio se parecerán a los que produzca Databricks cuando active su exportación.

### Comprobación en el workspace

El mismo día se comprobó en el workspace de Free Edition, ejecutando notebooks, que las rutas de exportación del prototipo abierto no existen en el servicio (`No API found`). También se exportó la ontología publicada. El detalle está en la [investigación de la especificación](../.kiro/specs/exportar-ontologia/research.md).

## 2. Los formatos

OWL, RDF, OKF y Ossie resuelven problemas distintos:

| | RDF | OWL 2 | OKF | Apache Ossie |
|---|---|---|---|---|
| Qué es | Modelo de datos en tripletas: sujeto, predicado y objeto | Lenguaje de ontologías que se escribe sobre RDF | Carpeta de archivos Markdown con encabezado YAML | Modelo semántico en YAML: tablas, relaciones y métricas |
| Responsable | W3C | W3C | Google Cloud | Apache Software Foundation, en incubación |
| Madurez | RDF 1.1 es estándar. [RDF 1.2](https://www.w3.org/TR/rdf12-concepts/) seguía como candidato en noviembre de 2026 | [Estándar del W3C](https://www.w3.org/TR/owl2-overview/) | [Versión 0.2](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md), creado en junio de 2026 | [Borrador 0.3.0.dev0](https://github.com/apache/ossie/blob/main/core-spec/spec.md) |
| Clases y relaciones formales | Básicas, con RDFS | Sí, con cardinalidad y jerarquía | No, solo enlaces entre archivos | Sí, en una capa de ontología también en borrador |
| Deducir hechos nuevos | Limitado | Sí | No | No es su objetivo principal |
| Texto de las reglas | Sí | Sí, como anotación | Sí, es su punto fuerte | Parcial, como descripción |
| Calcular indicadores | No | No | No, solo documenta la fórmula | Sí |
| Licencia | Estándar abierto | Estándar abierto | Apache 2.0 | Apache 2.0 |

OWL 2 es de 2012, anterior al límite de cuatro años de las fuentes. Se cita porque sigue siendo la versión vigente del estándar.

### Cuál es el más abierto

**OWL y RDF.** Los mantiene un organismo de estandarización, no un fabricante, y su especificación es estable. Ossie también tiene un gobierno neutral, pero aún es un borrador. OKF tiene licencia abierta, pero Google no describe un órgano de gobierno independiente en [su anuncio](https://cloud.google.com/blog/products/data-analytics/how-the-open-knowledge-format-can-improve-data-sharing).

### Cuál es el más usado para ontologías

**OWL, escrito en RDF.** No encontramos una encuesta con cifras de adopción, así que esta conclusión se apoya en qué herramientas lo admiten:

- [Microsoft Fabric IQ](https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-import-export) importa `.ttl`, `.rdf` y `.owl`, y exporta Turtle y RDF/XML. Está en versión preliminar y no conserva todo OWL.
- El prototipo abierto de Unity Catalog ya lo importa y exporta, mientras que OKF y Ossie están planificados.
- [OntoBricks](https://github.com/databrickslabs/ontobricks), de Databricks Labs, usa OWL como base.
- El propio proyecto Ossie mantiene un [conversor con OWL](https://github.com/apache/ossie-converters/tree/main/owl) en ambos sentidos.

### Qué dicen los especialistas

- [Sanjeev Mohan, en Medium](https://sanjmo.medium.com/faq-on-metadata-semantics-taxonomy-ontology-knowledge-graphs-and-context-c4a53bfda395) (2026): las ontologías se escriben en lenguajes formales como RDFS y OWL, SKOS sirve para glosarios y Ossie, entonces llamado OSI, para definir una métrica una sola vez.
- [Akash Singh, en Databricks Community de Medium](https://medium.com/databrickscommunity/from-genie-ontology-to-unity-ontology-the-complete-databricks-practitioners-guide-48702cd5803e) (20 dic 2026): destaca la apertura de Unity Ontology, pero no explica cómo exportarla.
- [Alex Merced](https://datalakehousehub.com/blog/open-context-layers-data-agents-compared/) (21 dic 2026): RDF y OWL son maduros y fuertes para intercambiar conceptos, y Ossie lo es para métricas y cruces. Trabaja en Dremio, que compite con Databricks.

## 3. Qué tiene la ontología de Retail

| Contenido | Cantidad | Dónde vive | Equivalente en OWL |
|---|---|---|---|
| Dominio y subdominios | 5 | API de Domains | `skos:ConceptScheme` |
| Pages con definición, reglas y sinónimos | 18 | API de Pages | `skos:Concept` |
| Tablas del modelo dimensional | 10 | Unity Catalog, esquema `oro` | `owl:Class` |
| Relaciones entre tablas | 10 | Llaves foráneas de `oro` | `owl:ObjectProperty`, de muchos a uno |
| Columnas documentadas | 33 | Comentarios de `oro` | `owl:DatatypeProperty` |
| Indicadores oficiales | 31 | Tres metric views de `semantica` | Individuos de la clase `Indicador`, con su fórmula como texto |
| Funciones oficiales | 2 | `semantica` | Individuos, con su firma y descripción |
| Dominio de cada activo y certificación | 26 activos | Etiquetas de Unity Catalog | Anotaciones |

SKOS es el estándar del W3C para glosarios. Se combina con OWL en el mismo archivo y es lo que usa el prototipo abierto de Databricks para las pages.

**Quedan fuera los snippets.** Databricks los aprende por su cuenta y no encontramos una API documentada para listarlos todos.

## 4. Prueba con el contenido real

Antes de proponer, convertimos a cada formato el contenido que está en el repositorio. Fue una prueba local, no en Databricks, y su código no forma parte del laboratorio. No incluyó las dos funciones ni las etiquetas.

| Prueba | Resultado |
|---|---|
| Generar OWL en Turtle, RDF/XML y JSON-LD | 914 tripletas. Al releer cada archivo se obtiene el mismo contenido |
| Buscar "revenue" con SPARQL | Encuentra "Ventas netas" por su sinónimo |
| Aplicar un razonador OWL 2 RL | Termina sin errores y amplía el archivo a 1.777 tripletas |
| Leerlo con el importador abierto de Unity Catalog, sin servidor | Reconoce los 103 elementos como pages: 11 clases, 33 propiedades, 10 relaciones y 49 conceptos. Faltó comprobar el enlace de las columnas con sus tablas, que requiere un catálogo activo |
| Convertir el OWL a Ossie con el conversor de Apache | Conserva clases y relaciones. Pierde las 18 pages y los 31 indicadores |
| Convertir las metric views a Ossie con el conversor de Apache | Genera los 31 indicadores, pero marca todos como no portables: solo apuntan a la metric view en Databricks |

El último resultado pesa en la recomendación. La ventaja de Ossie es llevar métricas a otra plataforma, y hoy el conversor no lo logra con las metric views de este laboratorio. Habría que reescribir las fórmulas a mano. Además, el paquete `apache-ossie` no está publicado en PyPI.

OKF no se generó en la prueba. Las pages ya son Markdown con encabezado YAML, así que la conversión consiste en ajustar el encabezado y añadir los indicadores.

## 5. Recomendación

**OWL 2 como formato principal.** Coincide con la preferencia inicial del responsable, por estas razones:

1. Es el estándar estable hecho para ontologías, sin depender de un fabricante.
2. Conserva dominios, conceptos, sinónimos, clases, relaciones y la conexión con las tablas.
3. Permite seguir el vocabulario que Databricks publicó, y facilita pasar a su exportación cuando exista.

Se entrega en dos escrituras del mismo contenido:

- **RDF/XML (`.owl`)**: la única que toda herramienta OWL 2 [debe admitir](https://www.w3.org/TR/owl2-overview/).
- **Turtle (`.ttl`)**: más legible, fácil de comparar en Git y la que usa el prototipo de Databricks.

**OKF como segundo formato elegible.** Sirve para otro público: personas y agentes de IA que leen reglas en texto. Cuesta poco porque las pages ya están en Markdown.

**Apache Ossie, más adelante.** Conviene revisarlo cuando publique la versión 0.3.0 estable y Databricks active su exportación.

## 6. Propuesta de desarrollo

### Cómo funcionaría

Todo se ejecuta en Databricks, en cómputo serverless, desde un notebook nuevo: `notebooks/11_exportar_ontologia`.

```mermaid
flowchart LR
  A["API de Domains y Pages"] --> M["Modelo común en Python"]
  B["Unity Catalog: tablas, llaves y etiquetas"] --> M
  C["Metric views y funciones"] --> M
  M --> O["OWL: .owl y .ttl"]
  M --> K["OKF: carpeta Markdown"]
  O --> V["Validación"]
  K --> V
  V --> S["Volumen de Unity Catalog"]
```

1. **Leer lo publicado.** El origen es el workspace, no los archivos del repositorio. Así se exporta también lo que alguien haya corregido en Ontology Manager.
2. **Elegir formatos.** Un parámetro del notebook permite marcar `OWL`, `OKF` o ambos.
3. **Validar antes de entregar.** El notebook vuelve a leer cada archivo, compara cantidades con lo publicado y nombra lo que no se pudo exportar.
4. **Guardar en un volumen.** Cada exportación queda en `/Volumes/<catálogo>/semantica/exportaciones/`, con fecha, y se descarga desde Catalog Explorer.
5. **Demostrar la portabilidad.** Una sección consulta el archivo con SPARQL, sin usar Unity Ontology, y responde qué significa "ventas" y qué tabla la sustenta.

Se añade un tercer job, `Laboratorio retail 3: exportar ontología`, separado del antes y el después para no alterar la comparación. Solo lee la ontología y escribe archivos.

### Pruebas

| Nivel | Qué comprueba |
|---|---|
| Unitarias | Cada elemento de Retail se convierte en la clase, propiedad o concepto correcto |
| Funcionales | El notebook genera los formatos elegidos y avisa de lo que falta |
| Integrales | Las columnas y tipos de `oro` llegan completos al archivo. El importador abierto de Unity Catalog se probó a mano, porque es un prototipo sin paquete publicado |
| Aceptación | Los criterios de la especificación, con preguntas de negocio resueltas en SPARQL |

### Riesgos

| Riesgo | Respuesta |
|---|---|
| Free Edition [limita la salida a internet](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) y la exportación necesita la librería `rdflib`. Un usuario [indica que PyPI sí responde](https://community.databricks.com/t5/databricks-free-edition-help/whitelist-for-outbound-network-access/td-p/146591) | Comprobado: PyPI responde en Free Edition. Donde esté bloqueado, subir la librería a un volumen |
| Databricks activa su propia exportación | Comparar resultados y conservar la del laboratorio solo si aporta indicadores y tablas |
| La API de Domains está en versión preliminar pública | Mantener su lectura en un solo módulo |
| Alguien espera calcular indicadores desde OWL | Indicarlo en la guía y en el propio archivo |
| Ejecutarlo durante las rondas de preguntas podría influir en Genie One | Exportar después de terminar las rondas |

### Alternativas descartadas

- **Esperar a Databricks.** No hay fecha publicada.
- **OntoBricks.** Es una aplicación completa que diseña su propia ontología a partir de tablas. No exporta la que ya está en Unity Ontology.
- **Desplegar Unity Catalog de código abierto.** Exige un servidor fuera de Databricks y es un prototipo.

### Plan de trabajo, tras la autorización

1. Issue y especificación `exportar-ontologia` con cc-sdd.
2. Comprobar en el workspace el acceso a las API, a `rdflib` y a una posible exportación propia de Databricks.
3. Lectura de la ontología publicada y modelo común, con TDD.
4. Exportación en OWL y su validación.
5. Exportación en OKF, si se aprueba.
6. Notebook, job y guía técnica.
7. Ejecución en Free Edition. Después, en Azure.

## 7. Decisión

El 1 de enero de 2027, el responsable eligió **solo OWL 2** para el primer alcance. OKF y Apache Ossie quedan fuera. La propuesta de la sección anterior se conserva como se presentó, y lo construido está en la [especificación](../.kiro/specs/exportar-ontologia/requirements.md). Estas eran las opciones:

| Opción | Qué se entrega |
|---|---|
| OWL y OKF (recomendada en la propuesta) | Ontología formal para otras plataformas y reglas legibles para personas y agentes |
| **Solo OWL** (elegida) | Ontología formal en `.owl` y `.ttl` |
| OWL, OKF y Ossie | Lo anterior más un modelo de métricas experimental, que hoy solo funcionaría sobre Databricks |
