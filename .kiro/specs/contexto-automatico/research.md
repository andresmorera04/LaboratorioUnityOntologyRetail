# Investigación: certificar por código

Un activo está certificado cuando lleva la etiqueta gobernada `system.certification_status` con el valor `certified` ([documentación](https://docs.databricks.com/aws/en/data-governance/unity-catalog/certify-deprecate-data)).

Probado en Free Edition el 28 de diciembre de 2026 (UTC), en un catálogo temporal que ya se eliminó:

| Vía | Catálogo | Esquema | Tabla | Vista y vista materializada | Al repetir |
|---|---|---|---|---|---|
| API REST `entity-tag-assignments` | Funciona | Funciona | Funciona | Funciona | Devuelve `ALREADY_EXISTS`, que el código ya trata |
| SQL `SET TAG ON` | Funciona | Funciona | Funciona | No probado | No da error y reemplaza el valor |
| SDK `entity_tag_assignments` | No disponible | No disponible | No disponible | No disponible | La versión 0.40.0 del cómputo serverless no lo incluye |

La [documentación de `SET TAG`](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-set-tag) indica un error si la etiqueta ya existe. En la prueba no ocurrió.

## Decisiones

- **API REST.** Ya la usa el laboratorio, cubre también tableros y Genie Agents, y no depende de la versión del SDK.
- **Esquemas, no catálogo.** Certificar el catálogo es posible, pero señalaría como oficiales también `bronce`, con datos sin depurar, y `heredado`, que está obsoleto.
- **Tablas de `plata` y `oro` sin certificación propia.** La lleva su esquema. Las metric views y funciones la llevan también en el activo.

## Permisos

`ASSIGN` sobre `system.certification_status`. Además, ser propietario del objeto, o tener `APPLY TAG`, `USE CATALOG` y `USE SCHEMA`.

## Comprobación en Free Edition

Ejecutada solo en lectura sobre el catálogo del laboratorio, con los esquemas sin certificar en ese momento. La comprobación encontró los 26 activos con sus dominios y nombró los tres esquemas como lo único pendiente. El control del antes detectó los restos del después.

## Ejecución completa en un catálogo nuevo

Hecha el 29 de diciembre de 2026 en Free Edition, con el perfil `demo`, el código de `develop` y nombres temporales para no tocar el laboratorio en uso.

| Prueba | Resultado |
|---|---|
| Job del antes en un catálogo nuevo | Terminó bien en 21 minutos |
| Job del después | Terminó bien en 2 minutos: 5 dominios, 18 pages, 26 activos con dominio y ningún paso pendiente |
| Metric views frente a la referencia | Coinciden las 16 preguntas |
| Repetir el job del después | Sin errores y con el mismo resultado |
| Repetir el job del antes con el después activo | Se detuvo en `preparar` y nombró los restos |
| `99_restablecer` con alcance `todo` | Eliminó todo lo creado, sin pendientes |

Las etiquetas, tablas, funciones y jobs del laboratorio en uso eran idénticos antes y después de la prueba.

Dos despliegues en el mismo workspace comparten el nombre de los jobs, los tableros, el Genie Agent y los dominios. El segundo reemplazaría los objetos del primero, por lo que solo debe haber uno.

## Sin comprobar

Azure y AWS. La certificación es la misma etiqueta y la API es la misma, pero allí los permisos los concede un administrador.
