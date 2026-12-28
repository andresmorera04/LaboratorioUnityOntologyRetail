# Investigación

Consultada el 27 de diciembre de 2026 en la documentación oficial de Databricks.

| Hallazgo | Fuente | Consecuencia |
|---|---|---|
| Un activo entra en un dominio al recibir la etiqueta gobernada de ese dominio | [Domains](https://docs.databricks.com/aws/en/uc-semantics/domains) | Basta con asignar etiquetas, sin API adicional |
| Un activo puede tener varios dominios. Cada nivel lleva su etiqueta: la de un subdominio no añade la del dominio principal | [Domains](https://docs.databricks.com/aws/en/uc-semantics/domains) | Cada activo lleva las dos |
| Una etiqueta en el esquema se hereda y no se puede quitar de un activo concreto | [Domains](https://docs.databricks.com/aws/en/uc-semantics/domains) | Se etiqueta cada activo, no el esquema |
| Al eliminar una etiqueta gobernada, sus asignaciones permanecen en los objetos | [Tags](https://docs.databricks.com/aws/en/database-objects/tags) | El retiro debe quitar primero las asignaciones |
| El límite es de 50 etiquetas por objeto | [Tags](https://docs.databricks.com/aws/en/database-objects/tags) | El máximo del laboratorio es de cinco etiquetas de dominio por activo |
| `information_schema.table_tags` lista las etiquetas de tablas y metric views | Consulta en Free Edition | Se usa en la guía para comprobarlas |
| `information_schema.routine_tags` no se puede consultar | Consulta en Free Edition | Las funciones se comprueban en Catalog Explorer |

## Alternativa descartada

**Etiquetar los esquemas.** Requiere solo tres asignaciones, pero un esquema mezcla áreas y todas sus tablas heredarían los mismos subdominios.
