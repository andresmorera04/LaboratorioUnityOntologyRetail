# Diseño técnico

## Visión general

**Propósito**: exportar desde Databricks la ontología publicada, en OWL 2.

**Enfoque**: un lector convierte lo publicado en un modelo en memoria. `owl.py` lo traduce. Un proceso común comprueba y guarda.

## Compromisos de límites

### Esta especificación posee
- El paquete `lab_retail.exportacion`, el notebook `11_exportar_ontologia`, el tercer job y el volumen `semantica.exportaciones`.

### Fuera de límites
- Publicar o corregir la ontología, que corresponde a `lab_retail.ontologia`.
- OKF y Apache Ossie, que el responsable dejó fuera de este primer alcance.

### Dependencias permitidas
- `lab_retail.api`, `lab_retail.configuracion` y las rutas de `lab_retail.ontologia`.
- `rdflib`, solo dentro de `owl.py` y del notebook.

### Condiciones de revalidación
- Un cambio en la API de Domains o de Pages.
- Una exportación propia de Databricks.
- Un cambio en el formato YAML de las metric views.

## Archivos

| Archivo | Responsabilidad |
|---|---|
| `src/lab_retail/exportacion/modelo.py` | Clases de datos de la ontología, sin dependencias |
| `src/lab_retail/exportacion/lectura.py` | Lee el workspace y construye el modelo |
| `src/lab_retail/exportacion/owl.py` | Modelo a OWL 2, comprobación y preguntas en SPARQL |
| `src/lab_retail/exportacion/proceso.py` | Lee, traduce, comprueba y guarda |
| `notebooks/11_exportar_ontologia.py` | Parámetros, ejecución y demostración |
| `src/lab_retail/orquestacion.py` | Tercer job |
| `notebooks/ejecutar_laboratorio.py` | Acción para iniciarlo |
| `src/lab_retail/restablecer.py` | Elimina el tercer job. El volumen se elimina con su esquema |
| `pyproject.toml` | `rdflib` y `pyparsing` para las pruebas |
| `tests_databricks/` | Pruebas contra la ontología publicada y `ejecucion.py`, que las corre junto a las demás |
| `notebooks/12_probar_exportacion.py` | Ejecuta las pruebas dentro de Databricks |
| `docs/guia_tecnica.md` | Uso, permisos y límites |

## Flujo

```mermaid
flowchart LR
  A[API de Domains y Pages] --> L[lectura]
  B[information_schema] --> L
  C[Definición de las metric views] --> L
  L --> M[modelo]
  M --> O[owl]
  O --> P[proceso: releer y comparar]
  P -- completo --> V[Volumen semantica.exportaciones]
  P -- falta algo --> X[Se detiene sin guardar]
```

## Correspondencia con OWL 2

| Elemento | OWL 2 | Propiedades |
|---|---|---|
| Dominio | `skos:ConceptScheme`, `uc:Domain` | `skos:prefLabel`, `dcterms:description`, `uc:subtitle`, `andina:subdominioDe` |
| Page | `skos:Concept`, `uc:Page` | `skos:prefLabel`, `skos:altLabel`, `skos:definition`, `skos:scopeNote`, `skos:inScheme`, `dcterms:relation`, `andina:seMideCon` |
| Activo con dominio | Individuo de `uc:Table` o `andina:Funcion` | `uc:fullName`, `skos:inScheme`, `andina:certificacion` |
| Tabla de `oro` | `owl:Class` | `rdfs:label`, `skos:definition`, `uc:mapsTo`, `owl:hasKey` |
| Columna de `oro` | `owl:DatatypeProperty` | `rdfs:domain`, `rdfs:range`, `uc:mapsTo`, `uc:mapsToColumn` |
| Llave foránea | `owl:ObjectProperty`, `owl:FunctionalProperty` | `rdfs:domain`, `rdfs:range`, `uc:mapsToColumn` |
| Indicador y dimensión | Individuo de `andina:Indicador` o `andina:Dimension` | `skos:prefLabel`, `skos:altLabel`, `skos:definition`, `andina:expresion`, `andina:definidoEn` |

- **Identificadores**: una base configurable más el nombre del objeto sin el catálogo.
- **Page y activo**: se relacionan si el cuerpo nombra el activo completo, `catálogo.esquema.nombre`. Se relaciona también con cada indicador de esa metric view que el cuerpo nombre.

## Errores

| Situación | Respuesta |
|---|---|
| No existe el dominio principal, o no tiene pages publicadas | Se detiene y pide ejecutar el escenario después |
| Page en borrador | Se omite y se avisa |
| Un archivo no contiene algo del modelo | Se detiene, lo nombra y no guarda nada |

## Estrategia de pruebas

| Criterio | Prueba |
|---|---|
| 1.1, 1.2, 1.5, 1.6 | Unitarias de lectura, con contenido distinto al del repositorio |
| 1.3, 1.4 | Unitarias de los casos de error |
| 2.1 a 2.7 | Unitarias del grafo. Integral con las columnas reales del medallón |
| 3.1, 3.2 | Unitarias: se quita un elemento y la comprobación lo nombra. Funcional: no se guarda nada |
| 3.3, 4.2, 4.3 | Funcionales: dos exportaciones en carpetas distintas |
| 3.4 | Aceptación: preguntas en SPARQL sobre el archivo guardado |
| 4.1, 4.4, 4.5, 4.6 | Aceptación: job, restablecimiento y guía |
| 5.1 a 5.4 | Aceptación del notebook 12. Las pruebas de `tests_databricks` corren solo en el workspace, así que la suite local no las recoge |
