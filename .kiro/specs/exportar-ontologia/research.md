# Investigación

La comparación de formatos y sus fuentes están en [OntologíasPortables.md](../../../docs/OntologíasPortables.md). Aquí se registra lo comprobado en el workspace de Free Edition el 1 de enero de 2027, solo con lecturas.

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

## Decisiones

- **Vocabulario `uc:` del prototipo abierto** para dominios, pages, tablas y columnas, y uno propio para lo que no cubre: indicadores, dimensiones, funciones y certificación.
- **Identificadores por nombre, no por UUID.** La misma ontología exportada desde Free Edition y Azure produce los mismos identificadores.
- **`rdflib` en lugar de escribir RDF a mano.** Se encarga del escape de textos y de las dos escrituras.
- **Las tablas de `plata` se citan, pero no son clases.** Repiten los conceptos de `oro`. Se conservan con su nombre, dominios y certificación.
- **Un solo modelo intermedio.** OWL y OKF lo leen sin conocerse entre sí.

## Alternativas descartadas

- **Leer `ontologia/` del repositorio**: no reflejaría los cambios hechos en Ontology Manager.
- **Convertir OWL a OKF**: acoplaría los formatos, y el responsable puede querer retirar OKF.
