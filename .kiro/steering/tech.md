# Tecnología

- **Plataforma**: Databricks con Unity Catalog. Debe funcionar en Free Edition, Azure y AWS.
- **Cómputo**: solo serverless. No se usan RDD, `sparkContext`, `cache` ni vistas temporales globales.
- **Lenguaje**: Python 3.12 con PySpark. SQL solo donde el objeto lo exige (metric views, funciones, etiquetas).
- **API de Databricks**: `databricks-sdk` incluido en el entorno serverless. Los servicios que esa versión no trae (dominios, pages) se invocan por REST con `api_client.do`.
- **Pruebas**: pytest con Spark y Delta locales.

## Decisiones clave

- **Determinismo**: los datos se derivan de `xxhash64` sobre las llaves, nunca de `rand()`. Mismos datos en cualquier workspace y con cualquier particionado.
- **Importes en DECIMAL**: las sumas de punto flotante dependen del orden y romperían la promesa de "mismo resultado siempre".
- **Cargas reanudables**: los hechos se escriben por mes con `replaceWhere`, porque Free Edition puede cortar el cómputo por cuota.
- **Una sola definición por métrica**: las expresiones viven en `src/lab_retail/semantica.py` y de ahí se generan las metric views.

## Desarrollo

- TDD: primero la prueba que falla, después el código.
- Cuatro niveles: unitarias, funcionales, integrales y de aceptación.
- Comando: `pytest -n 4`.
