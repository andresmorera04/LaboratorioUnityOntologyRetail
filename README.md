# Laboratorio Unity Ontology para retail

Demuestra, sobre los mismos datos, cómo cambian las respuestas de Genie One cuando un lakehouse pasa de tener definiciones ambiguas a tener contexto curado con Unity Ontology.

La empresa es ficticia: **Andina Retail Group**, una multinacional con tiendas físicas y canales digitales.

## Cómo funciona

| | Antes | Después |
|---|---|---|
| Datos | Tablas de oro | Las mismas tablas de oro, sin cambios |
| Definiciones | Vistas de cada área que se contradicen | Metric views y funciones oficiales |
| Contexto de negocio | Ninguno | Dominios, 18 pages y activos certificados |
| Consumo | Tablero heredado | Tablero oficial y Genie Agent |
| Preguntas | 16 prompts en Genie One | Los mismos 16 prompts |

Una persona hace las preguntas a mano y un notebook mide la exactitud y la consistencia. Las respuestas de Genie One no se simulan.

## Por dónde empezar

- **Va a preparar el laboratorio**: [guía técnica](docs/guia_tecnica.md).
- **Va a hacer las preguntas**: [guía de negocio](docs/guia_negocio.md), con los prompts exactos.
- **Quiere entender los indicadores**: [glosario de retail](docs/glosario_retail.md).
- **Quiere llevar la ontología a otra herramienta**: [ontologías portables](docs/OntologíasPortables.md), con la comparación de formatos, y [cómo exportarla](docs/guia_tecnica.md) en OWL 2.

## Volumen de datos

El perfil `completo` genera 35 meses de historia: 60 millones de líneas de venta, 41 millones de registros de inventario, 300.000 clientes físicos y jurídicos, y el catálogo de 249 países y territorios. Hay perfiles más pequeños para ensayar.

## Estructura

| Carpeta | Contenido |
|---|---|
| `notebooks/` | Un notebook por paso. `ejecutar_laboratorio` crea e inicia los jobs |
| `src/lab_retail/` | Lógica en Python y PySpark |
| `ontologia/` | Dominios y pages en texto, para que los revise cualquier persona |
| `docs/` | Guías y glosario |
| `tests/` | Pruebas unitarias, funcionales, integrales y de aceptación |
| `tests_databricks/` | Pruebas de la exportación que se ejecutan dentro de Databricks |
| `.kiro/` | Especificación del proyecto con cc-sdd |

## Compatibilidad

Está diseñado para Databricks Free Edition, Azure y AWS, solo con cómputo serverless. Las API de dominios y pages están en vista previa. Si su workspace no las permite, el laboratorio entrega el contenido y los pasos para crearlo desde la interfaz.

## Forma de trabajo

Git flow con pull requests hacia `develop`, desarrollo dirigido por especificaciones y pruebas antes que código. El avance se sigue en los [issues](https://github.com/andresmorera04/LaboratorioUnityOntologyRetail/issues) y en el [GitHub Project](https://github.com/users/andresmorera04/projects/6).
