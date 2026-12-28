# Investigación

Consulta realizada el 26 de diciembre de 2026 sobre fuentes oficiales o de la industria.

## Unity Ontology

| Hallazgo | Consecuencia en el diseño | Fuente |
|---|---|---|
| Combina conocimiento modelado (metric views, dominios, pages, certificación, Genie Agents) y conocimiento aprendido (snippets). El modelado tiene prioridad. | El "después" se construye con conocimiento modelado. | [Unity Ontology](https://docs.databricks.com/aws/en/unity-ontology/) |
| Genie One y Genie Code la usan siempre. | El "antes" es "sin contexto curado". | [Unity Ontology](https://docs.databricks.com/aws/en/unity-ontology/) |
| Los snippets aprendidos no se editan. Se corrigen cambiando el activo de origen o modelando el concepto. | Los snippets que el laboratorio crea son los del Genie Agent. Para repetir el "antes" en limpio conviene un workspace nuevo. | [Unity Ontology](https://docs.databricks.com/aws/en/unity-ontology/) |
| Cada page pertenece a un dominio. | Los dominios se crean primero. | [Pages](https://docs.databricks.com/aws/en/uc-semantics/pages) |
| Pages tiene API REST en `/api/2.0/knowledge/pages`. | Publicación por código. | [Pages API](https://docs.databricks.com/api/knowledge/v1/page) |
| Dominios tiene API REST en Public Preview y se vincula a un governed tag existente. Exige `MANAGE DISCOVER`. | Primero la política de etiqueta y después el dominio. | [Domains API](https://docs.databricks.com/api/domains/v1/domain) |
| La documentación usa etiquetas `Padre/Hijo` para subdominios, pero las etiquetas no admiten `/`. | Contradicción por comprobar en el workspace. El código prueba la forma jerárquica y, si se rechaza, la plana. | [Dominios](https://docs.databricks.com/aws/en/uc-semantics/domains), [Governed tags](https://docs.databricks.com/aws/en/admin/governed-tags/) |
| La certificación usa la etiqueta `system.certification_status`. | Se aplica por SQL y por API. | [Certificación](https://docs.databricks.com/aws/en/data-governance/unity-catalog/certify-deprecate-data) |
| La especificación 1.1 de metric views exige runtime 17.3. | Se evitan funciones de versiones posteriores (`window`, `one_to_many`). | [Metric views](https://docs.databricks.com/aws/en/uc-semantics/metric-views/create) |

## Free Edition

| Hallazgo | Consecuencia | Fuente |
|---|---|---|
| Solo serverless, un warehouse 2X-Small, cinco tareas simultáneas y cuota diaria. | Cargas por mes y reanudables. | [Límites](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) |
| No hay API de nivel de cuenta. Dominios y pages son objetos de cuenta. | Riesgo abierto: se añade una alternativa semiautomática. | [Límites](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) |
| Personal de Databricks indica en la comunidad que Genie Ontology está disponible. No hay confirmación en la documentación. | El notebook de preparación comprueba el acceso. | [Comunidad](https://community.databricks.com/t5/data-engineering/is-genie-ontology-available-in-databricks-free-edition/td-p/174306) |

## Retail

| Concepto | Definición de referencia | Fuente |
|---|---|---|
| Ventas comparables | Excluyen tiendas con menos de 13 meses abiertas y tiendas cerradas. | [Target, informe anual 2025](https://corporate.target.com/investors/annual/2025-annual-report/10-k-report/10-k-part-ii/item-7-management-s-discussion-and-analysis-of-financial-condition-and-results-of-operations) |
| Calendario 4-5-4 | Trimestres de 4, 5 y 4 semanas para comparar periodos equivalentes. | [NRF](https://nrf.com/resources/4-5-4-calendar) |
| Rotación, GMROI, conversión, ticket promedio, venta por superficie | Costo de ventas entre inventario promedio, margen bruto entre inventario promedio, ventas entre visitantes, ingresos entre transacciones, ventas netas entre superficie. | [NetSuite](https://www.netsuite.com/portal/resource/articles/financial-management/retail-kpis.shtml) |

## Aporte de certificar los esquemas

Medido en Free Edition el 27 de diciembre de 2026 con el requisito 10. Las tres rondas las hizo el mismo usuario, y las metric views estuvieron certificadas en todas.

| Caso | Rondas | Aciertos | Respuestas basadas en `semantica` |
|---|---|---|---|
| Con `semantica`, `plata` y `oro` certificados | 2 | 32 de 32 | 32 de 32 |
| Sin esos esquemas certificados | 1 | 16 de 16 | 16 de 16 |

**Conclusión**: con las metric views certificadas y las pages publicadas, certificar además los esquemas no cambió los aciertos ni las capas usadas. Desde el issue 30, el job los certifica de forma automática porque así lo pidió el responsable, no porque mejore los aciertos.

**Límites**
- Los aciertos ya estaban en el máximo, así que una mejora no se podía observar. Solo se habría visto un empeoramiento al quitar la certificación.
- La primera pregunta sin certificación se hizo 42 segundos después de quitarla. La documentación no indica cuánto tarda Genie One en reflejarlo. La última se hizo unos 44 minutos después.
- Hubo una sola ronda sin certificación, con 16 preguntas y un solo usuario.
- No se midió el efecto de certificar esquemas sin metric views certificadas.
