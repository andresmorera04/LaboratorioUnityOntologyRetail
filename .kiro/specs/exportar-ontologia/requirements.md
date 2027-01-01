# Documento de requisitos

## Introducción

El laboratorio publica en Unity Ontology la ontología de Retail. Esta especificación permite llevarla a otras herramientas en OWL 2, el único formato que aprobó el responsable para este primer alcance. La investigación está en [OntologíasPortables.md](../../../docs/OntologíasPortables.md).

## Límites

- **Dentro del alcance**: dominios, pages publicadas, activos con dominio, columnas y relaciones de `oro`, indicadores y dimensiones de las metric views, funciones oficiales y certificación.
- **Fuera del alcance**: OKF, Apache Ossie, importar ontologías, exportar datos de negocio y exportar los snippets que Databricks aprende por su cuenta.
- **Expectativas sobre sistemas vecinos**: el escenario después debe estar publicado. La exportación no lo crea ni lo corrige.

## Requisitos

### Requirement 1: Origen de la exportación
**Objetivo:** Como responsable, quiero exportar lo que está publicado, para que el archivo refleje también las correcciones hechas en el workspace.

#### Criterios de aceptación
1. When se ejecuta la exportación, the laboratorio shall tomar el contenido del workspace y no de los archivos del repositorio.
2. The laboratorio shall incluir el dominio principal, sus subdominios, sus pages publicadas y los activos con alguno de esos dominios.
3. If una page está en borrador, then the laboratorio shall omitirla e indicar su nombre.
4. If el escenario después no está publicado, then the laboratorio shall detenerse e indicar cómo publicarlo.
5. The laboratorio shall omitir los identificadores y correos de personas.
6. While se ejecuta la exportación, the laboratorio shall no modificar dominios, pages, etiquetas, tablas ni datos.

### Requirement 2: Contenido en OWL 2
**Objetivo:** Como persona que integra otra herramienta, quiero una ontología formal, para reutilizar los conceptos y sus relaciones.

#### Criterios de aceptación
1. The laboratorio shall entregar la ontología en RDF/XML (`.owl`) y en Turtle (`.ttl`), con el mismo contenido.
2. The laboratorio shall expresar las tablas de `oro` como clases, sus columnas como propiedades con tipo y sus llaves foráneas como relaciones de muchos a uno.
3. The laboratorio shall expresar dominios y pages como un glosario, con definición, reglas y sinónimos.
4. The laboratorio shall incluir cada indicador con su definición, su fórmula como texto y la metric view que lo calcula.
5. Where una page nombra un activo o un indicador oficial, the laboratorio shall relacionarla con él.
6. The laboratorio shall conservar los dominios y la certificación de cada activo.
7. The laboratorio shall advertir dentro del archivo que las fórmulas no se calculan en OWL.

### Requirement 3: Comprobación
**Objetivo:** Como responsable, quiero saber si el archivo está completo, para confiar en él fuera de Databricks.

#### Criterios de aceptación
1. When se genera un archivo, the laboratorio shall volver a leerlo y compararlo con lo publicado antes de entregarlo.
2. If falta un elemento, then the laboratorio shall detenerse, nombrarlo y no entregar ningún archivo.
3. When termina la exportación, the laboratorio shall mostrar la cantidad exportada de cada tipo de elemento.
4. The laboratorio shall responder preguntas de negocio consultando solo el archivo exportado.

### Requirement 4: Ejecución en Databricks
**Objetivo:** Como persona técnica, quiero ejecutar la exportación en cualquier workspace, para repetirla en Free Edition, Azure y AWS.

#### Criterios de aceptación
1. The laboratorio shall ofrecer la exportación como notebook y como job propio, separado de los escenarios antes y después.
2. When termina la exportación, the laboratorio shall guardar los archivos en el catálogo del laboratorio, en una carpeta con fecha y hora, e indicar su ruta.
3. When se repite la exportación, the laboratorio shall conservar las anteriores.
4. When se restablece el laboratorio completo, the laboratorio shall eliminar también el job y los archivos exportados.
5. The guía técnica shall explicar cómo exportar, los permisos necesarios y qué hacer sin salida a internet.
6. The laboratorio shall limitar la instalación de librerías a este notebook y al de sus pruebas, con versión fija. Es la única excepción al criterio 9.3 de `laboratorio-unity-ontology`, que sigue vigente para los escenarios antes y después.

### Requirement 5: Pruebas dentro de Databricks
**Objetivo:** Como responsable, quiero ejecutar las pruebas de la exportación en mi workspace, para detectar errores que no aparecen en un entorno local.

#### Criterios de aceptación
1. The laboratorio shall ofrecer un notebook que ejecute las pruebas unitarias, funcionales y de aceptación de la exportación, y las integrales contra la ontología publicada.
2. While se ejecutan las pruebas, the laboratorio shall no crear ni modificar objetos del catálogo ni de la ontología.
3. If una prueba falla, then el notebook shall terminar con error y nombrarla. When todas pasan, the notebook shall mostrar cuántas corresponden a cada nivel.
4. The laboratorio shall mantener estas pruebas fuera de los jobs.
