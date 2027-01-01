# Investigación

La comparación de formatos y sus fuentes están en [OntologíasPortables.md](../../../docs/OntologíasPortables.md). Aquí se registra lo comprobado en el workspace de Free Edition el 1 de enero de 2027.

## Comprobado en Free Edition

| Comprobación | Resultado | Consecuencia |
|---|---|---|
| Exportación propia de Databricks, con las rutas del prototipo abierto | `No API found` en `/api/2.0/knowledge/export` y `/api/2.1/unity-catalog/knowledge/export` | El laboratorio necesita su propia exportación |
| Instalar `rdflib` 7.6.0 desde PyPI en serverless | Funciona, con Python 3.11 | No hace falta subir la librería a un volumen |
| Listar pages | Devuelve solo nombre, dominio, título y estado | Se lee cada page por separado para obtener el cuerpo y los sinónimos |
| Listar los enlaces de una page con sus activos | `No API found`. La [API de Asset Link](https://docs.databricks.com/api/knowledge/v1/asset-link) solo lee un enlace si se conoce su identificador | La relación se obtiene del cuerpo de la page, que nombra el activo completo |
| `information_schema` de tablas, columnas, llaves y etiquetas | Responde | Origen de clases, propiedades y relaciones |
| `DESCRIBE TABLE EXTENDED ... AS JSON` en una metric view | `view_text` trae la definición YAML completa | Origen de indicadores y fórmulas |
| Etiquetas de funciones por API | Responde | `information_schema.routine_tags` no se puede consultar |
| `owner_ids` de una page | Identifica a una persona | No se exporta |

## Ejecución final en Free Edition

El notebook 11 se ejecutó desde la rama, con los parámetros del job, sobre la ontología publicada en `lab_andina_retail_group`. Terminó bien. No se creó el job en el workspace.

| Elemento | Resultado |
|---|---|
| Archivos | `.owl` (202 KB) y `.ttl` (93 KB) |
| Contenido en OWL 2 | 5 dominios, 18 pages, 10 relaciones, 31 indicadores, 47 dimensiones y 2 funciones, en 1689 tripletas |
| `.owl` frente a `.ttl` | Contienen el mismo grafo |
| Razonador OWL RL | Sin inconsistencias |
| Datos personales | No aparece ningún correo |

La primera ejecución descubrió dos errores que las pruebas locales no detectaban, ya corregidos:

- `constraint_schema` es ambiguo en Databricks tras un `JOIN ... USING`. Ahora se indica de qué tabla procede. Una prueba integral ejecuta ahora esas consultas en Spark y falla con el mismo error si se repite.
- Databricks trae una versión de `pyparsing` que no incluye `DelimitedList`, y SPARQL la necesita. El notebook fija la versión 3.3.2 y reinicia Python.

El importador del prototipo abierto de Unity Catalog se ejecutó a mano sobre el `.ttl`. Reconoció los 121 elementos que su formato admite: 18 pages, 13 clases, 80 propiedades y 10 relaciones. Omite indicadores, dimensiones, funciones y certificación, porque no forman parte de su vocabulario. No se comprobó contra un servidor. No está en la suite automática, porque es un prototipo sin paquete publicado.

## Pruebas dentro de Databricks

El notebook `12_probar_exportacion` se ejecutó en Free Edition desde la rama, en el commit `338bce0`, sobre la ontología publicada en `lab_andina_retail_group`.

| Nivel | Pruebas correctas |
|---|---|
| Unitarias | 31 |
| Funcionales | 3 |
| Aceptación | 16 |
| Ontología publicada | 10 |

- **Paso rojo**: las pruebas están en el commit `2acb441`, anterior al código que las cumple, `de48263`. En local fallaron porque el código no existía.
- **Detección del error**: con la consulta anterior, las 10 pruebas de la ontología publicada fallaron en Free Edition con `AMBIGUOUS_REFERENCE`.
- **Sin cambios en el catálogo**: después de las pruebas, los esquemas y el volumen `exportaciones` conservan lo que tenían.
- **No se ejecutaron en Databricks**: las demás pruebas del repositorio, que crean sus propias tablas con Spark y Delta locales. Tampoco se probó en Azure ni en AWS, ni se creó el job.

## Decisiones

- **Vocabulario `uc:` del prototipo abierto** para dominios, pages, tablas y columnas, y uno propio para lo que no cubre: indicadores, dimensiones, funciones y certificación.
- **Identificadores por nombre, no por UUID.** La misma ontología exportada desde Free Edition y Azure produce los mismos identificadores.
- **`rdflib` en lugar de escribir RDF a mano.** Se encarga del escape de textos y de las dos escrituras.
- **Las tablas de `plata` se citan, pero no son clases.** Repiten los conceptos de `oro`. Se conservan con su nombre, dominios y certificación.
- **Un modelo intermedio.** Separa la lectura del workspace de la escritura en OWL, y permitiría añadir otro formato.

## Alternativas descartadas

- **Leer `ontologia/` del repositorio**: no reflejaría los cambios hechos en Ontology Manager.
- **OKF como complemento**: se propuso, pero el responsable limitó este primer alcance a OWL 2.
