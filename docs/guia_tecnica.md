# Guía técnica: desplegar y operar el laboratorio

Esta guía es para la persona que prepara el laboratorio. Las preguntas a Genie One están en la [guía de negocio](guia_negocio.md).

## Requisitos

| Requisito | Free Edition | Azure o AWS |
|---|---|---|
| Unity Catalog y cómputo serverless | Incluidos | Deben estar activos en el workspace |
| SQL warehouse | Uno de tamaño 2X-Small, ya creado | Cualquiera donde tenga `CAN USE` |
| Crear un catálogo | Permitido | Permiso `CREATE CATALOG`, o un catálogo existente donde pueda crear esquemas |
| Publicar dominios y pages | Comprobado por API en diciembre de 2026 | Permiso `MANAGE DISCOVER` |
| Genie One | Por confirmar en su cuenta | [Habilitado por el administrador](https://docs.databricks.com/aws/en/genie-one/enable-genie-one) |

No hay que instalar librerías ni descargar datos: el código genera todo dentro del workspace.

## 1. Traer el repositorio al workspace

1. En **Workspace**, abra su carpeta personal.
2. Elija **Create** y después **Git folder**.
3. Pegue `https://github.com/andresmorera04/LaboratorioUnityOntologyRetail` y elija la rama `develop`.

## 2. Elegir el volumen de datos

| Perfil | Líneas de venta | Inventario | Clientes | Uso recomendado |
|---|---|---|---|---|
| `completo` | 60 millones | 41 millones | 300.000 | Demostración final |
| `medio` | 12 millones | Proporcional | 100.000 | Ensayo |
| `demo` | 1,2 millones | Proporcional | 20.000 | Comprobar permisos en pocos minutos |

Todos los perfiles cubren 35 meses, de enero de 2024 a noviembre de 2026. **Empiece por `demo`** para comprobar los permisos. Al cambiar de perfil, las tablas se reemplazan por completo.

En Free Edition, el job del antes tardó 21 minutos con `demo` y 25 minutos con `completo`. La mayor parte del tiempo es la escritura de los 35 meses, no el volumen.

Free Edition tiene una [cuota diaria de cómputo](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations). Si se agota durante el perfil `completo`, vuelva a ejecutar el mismo job al día siguiente: la carga continúa en el primer mes pendiente.

## 3. Ejecutar el escenario antes

1. Abra `notebooks/ejecutar_laboratorio`.
2. Conecte el notebook a **Serverless** y ejecute la primera celda de código para ver los parámetros.
3. Elija el perfil y, en **Acción**, `ejecutar el escenario antes`.
4. Ejecute todo. El notebook crea los tres jobs, inicia el primero y muestra su enlace.

| Tarea | Qué hace |
|---|---|
| `preparar` | Crea catálogo, esquemas y volumen, se detiene si quedan etiquetas de un después anterior y comprueba si las API de dominios y pages responden |
| `bronce_maestros`, `bronce_ventas`, `bronce_operacion` | Generan los datos de origen |
| `plata` | Quita duplicados y normaliza |
| `oro` | Publica dimensiones y hechos, y ejecuta los controles de calidad |
| `escenario_antes` | Crea las vistas heredadas y su tablero |

Revise en la salida de `preparar` si las API están disponibles. Ejecute también `09_evaluar` una vez: crea `respuestas.csv` en el volumen `bronce.archivos`. Descárguelo y entréguelo a la persona de negocio.

**No ejecute todavía el segundo job.** Genie One aprende de lo que encuentra en el workspace, y crear las definiciones oficiales alteraría el antes.

## 4. Ejecutar el escenario después

Cuando la primera ronda esté anotada, repita el paso 3 con la acción `ejecutar el escenario después`.

| Tarea | Qué hace |
|---|---|
| `capa_semantica` | Crea tres metric views y dos funciones, y documenta oro |
| `agente_y_tablero` | Crea el Genie Agent y el tablero oficial |
| `ontologia` | Publica cinco dominios y 18 pages, asigna a cada activo la etiqueta de sus dominios, certifica los esquemas `semantica`, `plata` y `oro` y los activos oficiales, y comprueba el resultado |
| `validar` | Compara las metric views con un cálculo independiente |

Abra la salida de `ontologia`. Si la API rechazó algún paso, encontrará la lista de pendientes y un archivo para importar las pages desde la interfaz.

### Comprobar los dominios de cada tabla

Cada tabla de `plata` y `oro` y cada objeto de `semantica` lleva la etiqueta `Andina Retail` y la de al menos un subdominio. Por ejemplo, `dim_cliente` lleva `Andina Retail` y `Andina Retail/Clientes`. Son dos etiquetas porque la del subdominio [no añade la del dominio principal](https://docs.databricks.com/aws/en/uc-semantics/domains).

Esta consulta debe devolver 24 filas: 11 tablas de `plata`, 10 de `oro` y tres metric views.

```sql
SELECT schema_name, table_name, array_join(sort_array(collect_list(tag_name)), ', ') AS dominios
FROM <catálogo>.information_schema.table_tags
WHERE tag_name LIKE 'Andina Retail%' AND schema_name IN ('plata', 'oro', 'semantica')
GROUP BY ALL
ORDER BY ALL
```

- **Funciones**: no aparecen en esa consulta. Compruébelas en Catalog Explorer.
- **Permisos**: si no es propietario de las tablas, necesita [`APPLY TAG`](https://docs.databricks.com/aws/en/database-objects/tags) sobre ellas y `ASSIGN` sobre las etiquetas.
- **Laboratorio ya desplegado**: actualice la carpeta con **Pull** y ejecute solo `07_ontologia` con el mismo catálogo. No modifica los datos.
- **Tabla nueva**: añádala a `ontologia/dominios.yaml`. Las pruebas fallan si falta.

### Certificación automática

El job certifica los esquemas `semantica`, `plata` y `oro`, las metric views, las funciones, el Genie Agent y el tablero oficial. No hay que hacerlo a mano.

- **Permisos en Azure y AWS**: [`ASSIGN` sobre `system.certification_status`](https://docs.databricks.com/aws/en/data-governance/unity-catalog/certify-deprecate-data). Si no es propietario del catálogo, necesita también `APPLY TAG`, `USE CATALOG` y `USE SCHEMA`.
- **Comprobación**: al final de `ontologia`, el notebook lee el catálogo y nombra cada activo al que le falte un dominio o la certificación. Revíselo antes de empezar las preguntas.
- **Catálogo sin certificar**: es intencionado. Señalaría como oficiales también `bronce` y `heredado`.

## 5. Evaluar

1. Suba el archivo completado al volumen `bronce.archivos`, con el nombre `respuestas.csv`.
2. Ejecute `09_evaluar`.

## 6. Medir el aporte de certificar los esquemas

Siga el orden de rondas de la [guía de negocio](guia_negocio.md). El notebook `10_certificacion_esquemas` tiene tres acciones:

| Acción | Qué hace |
|---|---|
| `comparar` | Muestra las capas que usó Genie One y los aciertos en cada caso. No modifica nada |
| `certificar` | Certifica los esquemas `semantica`, `plata` y `oro` |
| `quitar` | Les quita la certificación. No toca las metric views ni los demás activos |

- **Certificación desde la interfaz**: también sirve, porque el notebook lee la hora de cada cambio en la auditoría.
- **Permisos para comparar**: `SELECT` sobre `system.access.audit` y `system.query.history`. En Azure y AWS los concede un [administrador](https://docs.databricks.com/aws/en/admin/system-tables/). Sin ellos, el notebook solo compara los aciertos.
- **Retraso**: las tablas de sistema no se actualizan al instante. Espere unos minutos tras la última pregunta.
- **Permisos de quien pregunta**: además de leer el catálogo, necesita `EXECUTE` para las dos funciones oficiales, que resuelven P04 y P08: ``GRANT EXECUTE ON CATALOG <catálogo> TO `<grupo>` ``.

## 7. Exportar la ontología

El notebook `11_exportar_ontologia` guarda en OWL 2 la ontología publicada, para usarla fuera de Databricks. La comparación de formatos está en [ontologías portables](OntologíasPortables.md).

1. Termine las rondas de preguntas. La exportación no cambia la ontología, pero crea archivos en el catálogo.
2. Abra `notebooks/ejecutar_laboratorio` y elija la acción `exportar la ontología`. Inicia el job `Laboratorio retail 3: exportar ontología`.
3. En **Catalog Explorer**, abra el volumen `exportaciones` del esquema `semantica`. Cada ejecución crea una carpeta con su fecha y hora UTC.

| Archivo | Contenido |
|---|---|
| `ontologia_retail.owl` | OWL 2 en RDF/XML. Lo leen herramientas de ontologías, como Protégé o Microsoft Fabric IQ |
| `ontologia_retail.ttl` | La misma ontología en Turtle, más fácil de leer |

- **Comprobación**: el notebook vuelve a leer cada archivo. Si falta algo, lo nombra, termina con error y no guarda nada.
- **Permisos en Azure y AWS**: `USE CATALOG`, `USE SCHEMA` y `SELECT` sobre el laboratorio, `CREATE VOLUME` en `semantica` y lectura del dominio `Andina Retail`.
- **Sin salida a internet**: el notebook instala `rdflib` desde PyPI. Si el workspace lo bloquea, suba los archivos `.whl` de `rdflib` y `pyparsing` a un volumen y cambie la línea `%pip` por esa ruta.
- **Indicadores**: OWL 2 conserva sus fórmulas como texto, pero no los calcula.
- **Relación entre pages y activos**: la API no permite listar los enlaces de una page. Se obtiene de los activos que nombra su texto.
- **Qué no se exporta**: borradores, datos de negocio, identificadores de personas y lo que Genie One aprende por su cuenta.

Para probar la exportación en el workspace, abra `12_probar_exportacion`, indique el catálogo y ejecute todo. Corre las pruebas de la exportación con `pytest` y compara el archivo con la ontología publicada. No modifica nada, y si algo falla termina con error y nombra la prueba. Necesita los mismos permisos de lectura que la exportación.

## 8. Restablecer

Use `99_restablecer`. Puede retirar solo el escenario después o todo el laboratorio. Pide escribir el nombre del catálogo para confirmar, y no se puede deshacer.

Lo que Genie One aprendió de consultas anteriores [no se edita directamente](https://docs.databricks.com/aws/en/unity-ontology/). Para un antes completamente limpio, use un workspace nuevo.

## Límites conocidos

- El repositorio contiene las reglas de negocio en `ontologia/` y en `docs/`. Si el workspace indexa archivos para Genie One, el antes podría verse influido. Compruébelo en las citas. En Azure o AWS, haga las preguntas con un usuario sin acceso a la carpeta del repositorio.
- Los jobs usan los notebooks de la carpeta del workspace. Tras actualizarla con **Pull**, no hace falta volver a crearlos. Si mueve la carpeta, ejecute otra vez `ejecutar_laboratorio`.
- La documentación nombra los subdominios como `Padre/Hijo`, pero la de etiquetas gobernadas indica que no se admite la barra. En Free Edition la barra funcionó. Si otro workspace la rechaza, el código usa un nombre sin barra.
- Use un solo laboratorio por workspace. Los jobs, los tableros, el Genie Agent y los dominios se buscan por su nombre, así que un segundo despliegue con otro catálogo reemplazaría los del primero.
- Los jobs guardan el perfil elegido al crearlos. Ejecutar de nuevo el job del antes con otro perfil reemplaza los datos. Si el escenario después sigue activo, el job se detiene: retírelo primero con `99_restablecer`.

## Desarrollo y pruebas

```bash
pip install -e ".[pruebas]"
ruff check .
pytest -n 4
```

Requiere Java 17 o 21. Las pruebas usan Spark y Delta en local.

| Carpeta | Qué comprueba |
|---|---|
| `tests/unitarias` | Reglas y definiciones, con una API simulada |
| `tests/funcionales` | Generación y carga de datos |
| `tests/integrales` | El medallón completo y las metric views frente a la referencia |
| `tests/aceptacion` | Los criterios de aceptación de la especificación, citados por número |
| `tests_databricks` | La exportación frente a la ontología publicada. Solo corre en Databricks, con el notebook `12_probar_exportacion` |

El tablero de GitHub se actualiza con `.github/workflows/sincronizar-proyecto.yml`, que necesita el secreto `PROYECTO_TOKEN`.
