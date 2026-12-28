# Diseño técnico

## Visión general

**Propósito**: construir en un workspace de Databricks dos fases sucesivas sobre las mismas tablas de oro y medir cómo cambian las respuestas de Genie One.

**Usuarios**: la persona técnica ejecuta dos jobs. La persona de negocio hace las mismas 16 preguntas después de cada uno.

### Objetivos
- Separar los datos, que no cambian, del contexto, que es lo único que cambia.
- Obtener cifras idénticas en cualquier nube gracias a datos deterministas.
- Medir exactitud y consistencia, sin simular respuestas de Genie One.

### No objetivos
- Comparar modelos de lenguaje o medir latencia.
- Optimizar costos de producción.

## Compromisos de límites

### Esta especificación posee
- El catálogo del laboratorio con sus esquemas `bronce`, `plata`, `oro`, `heredado` y `semantica`.
- El dominio `Retail`, sus subdominios y sus pages.
- El Genie Agent, los tableros y los dos jobs del laboratorio.

### Fuera de límites
- Snippets aprendidos por Unity Ontology.
- Dominios, etiquetas y activos que existían en la cuenta.

### Dependencias permitidas
- `lab_retail` solo depende de PySpark, PyYAML y `databricks-sdk`.
- Los notebooks dependen de `lab_retail`, nunca al revés.

### Condiciones de revalidación
- Un cambio en el generador obliga a recalcular los valores de referencia de la guía.
- Un cambio en una expresión de `semantica.py` obliga a revisar su page y su verdad de referencia.

## Arquitectura

```mermaid
flowchart LR
  G[Generador determinista] --> B[(bronce)]
  B --> P[(plata)]
  P --> O[(oro)]
  O --> H[heredado: vistas y tablero contradictorios]
  O --> M[semantica: metric views y funciones]
  M --> A[Genie Agent]
  M --> T[Tablero certificado]
  D[Dominios y pages] --> U{{Unity Ontology}}
  M --> U
  A --> U
  T --> U
  H -. antes .-> U
  U --> Q[Genie One]
  O --> V[Verdad de referencia en volumen]
  Q --> E[Evaluación]
  V --> E
```

### Tecnología

| Capa | Elección | Nota |
|---|---|---|
| Procesamiento | PySpark en serverless | Compatible con Spark Connect |
| Almacenamiento | Delta particionado por `mes` en los hechos | Permite `replaceWhere` y reanudar |
| Semántica | Metric views YAML 1.1 | Runtime 17.3 o superior |
| Gobierno | SDK y REST | Dominios y pages por REST |
| Pruebas | pytest, Spark 4.3 y Delta locales | Las metric views se traducen al formato 0.1 de Spark abierto |

## Estructura de archivos

```
src/lab_retail/
├── configuracion.py   # Perfiles, fechas, nombres de objetos
├── catalogos.py       # Países, monedas, categorías, canales
├── calendario.py      # Calendario civil y fiscal 4-5-4
├── generador.py       # DataFrames deterministas de bronce
├── cargas.py          # Escritura por mes, control y reanudación
├── medallon.py        # Transformaciones de plata y oro
├── calidad.py         # Controles que detienen la ejecución
├── heredado.py        # Vistas y tablero del antes
├── semantica.py       # Expresiones, metric views, funciones y comentarios
├── ontologia.py       # Dominios, pages, etiquetas y certificación
├── agente.py          # serialized_space del Genie Agent
├── tableros.py        # Definición de tableros
├── orquestacion.py    # Definición de jobs
└── evaluacion.py      # Preguntas, verdad de referencia y puntuación
notebooks/             # Un notebook delgado por paso
ontologia/paginas/     # Una page por archivo Markdown
```

## Modelo de datos

| Tabla de oro | Grano | Filas en `completo` |
|---|---|---|
| `dim_fecha` | día | 1.065 |
| `dim_pais` | país ISO | 249 |
| `dim_tienda` | tienda | 1.200 |
| `dim_producto` | producto | 20.000 |
| `dim_cliente` | cliente | 300.000 |
| `dim_canal` | canal | 4 |
| `fct_ventas` | línea de venta, devolución o traslado | unos 62 millones |
| `fct_inventario_semanal` | sábado, tienda y producto | unos 45 millones |
| `fct_trafico_diario` | día y tienda | unos 1,2 millones |
| `fct_presupuesto_mensual` | mes y tienda | unas 40.000 |

`fct_ventas` conserva las complejidades habituales del retail: importes con impuesto en moneda local, devoluciones con importe positivo, tickets anulados y pendientes, traslados entre tiendas y compras de cuentas internas. Estos son los puntos en que una pregunta ambigua se responde mal.

## Reglas de negocio oficiales

| Regla | Definición |
|---|---|
| Movimiento válido | Estado confirmado (`C`), sin traslados (`T`) y sin clientes internos |
| Ventas netas | Ventas válidas menos devoluciones, sin impuesto, en USD al tipo de cambio del día |
| Margen bruto | Ventas netas menos costo de ventas neto de devoluciones |
| Tasa de devolución | Importe devuelto entre ventas antes de devoluciones |
| Ticket promedio | Ventas netas entre tickets de venta válidos |
| Cliente activo | Cliente externo identificado con compra válida en los últimos 12 meses |
| Trimestre | Trimestre fiscal 4-5-4, salvo que se diga "calendario" |
| Año y mes | Civiles, salvo que se diga "fiscal" |
| Tienda comparable | Abierta al menos 13 meses antes del 1 de enero del año analizado y sin cierre |
| Inventario al cierre | Último corte semanal del periodo. Los cortes no se suman |
| Rotación | Costo de ventas entre inventario promedio a costo |
| GMROI | Margen bruto entre inventario promedio a costo |
| Quiebre de stock | Registros con existencia cero entre registros totales |
| Conversión | Tickets del canal tienda entre visitantes |
| Ventas por metro cuadrado | Ventas netas del canal tienda entre superficie abierta promedio |
| Cumplimiento | Ventas netas entre presupuesto |

## Flujos

1. **Fase antes**: preparar, bronce, plata, oro, calidad, heredado.
2. **Preguntas del antes** en Genie One y registro de respuestas.
3. **Fase después**: metric views, comentarios, dominios, pages, agente, tablero, certificación.
4. **Verdad de referencia**, calculada después de registrar el "antes" y guardada en un volumen, para no filtrar la respuesta correcta a la ontología.
5. **Mismas preguntas** en Genie One, y por otros canales, y registro.
6. **Comparación** de exactitud y consistencia.

### Aporte de certificar los esquemas

El job del después certifica los esquemas desde el issue 30 (`contexto-automatico`). El caso "sin esquemas" se obtiene quitando la certificación con `10_certificacion_esquemas`.

- **Orden de las rondas**: con, sin, sin, con. Así lo que Genie One aprende con el uso se reparte entre los dos casos.
- **Mismo usuario** en las cuatro rondas. En el antes, el administrador recibió respuestas basadas en tablas de otros laboratorios.
- **Aciertos**: el canal `Genie One sin esquemas` separa los dos casos en `respuestas.csv`. La diferencia se contrasta con una prueba de signos exacta por pregunta.
- **Capas usadas**: `system.query.history` tiene el SQL de Genie One, y `system.access.audit`, la hora de cada pregunta y de cada cambio de certificación. No hace falta anotar las citas ni cuándo se hizo el cambio.
- **Límite**: esos nombres de acción de la auditoría se observaron en Free Edition en diciembre de 2026. El notebook contrasta el estado deducido con las etiquetas actuales y avisa si no coinciden.

## Errores y riesgos

| Riesgo | Tratamiento |
|---|---|
| Cuota agotada en Free Edition | Reanudación por mes y perfiles `medio` y `demo` |
| API de dominios o pages no disponible | Se exporta el contenido y se muestran los pasos de la interfaz |
| Genie One acierta en el "antes" | Se registra tal cual. La consistencia entre repeticiones también cuenta |
| Genie One tarda en incorporar el contexto | La guía pide verificar las fuentes citadas antes de puntuar |
| Memoria de Genie One | La guía pide un chat nuevo por pregunta y rechazar los recuerdos. Borrarlos es opcional, porque **Memory** no aparece en Free Edition |

## Trazabilidad

| Requisito | Componentes |
|---|---|
| 1.1, 1.2, 1.3, 1.4, 1.5 | `configuracion`, `catalogos`, `generador` |
| 1.6 | `cargas` |
| 2.1, 2.2, 2.3, 2.4 | `medallon`, `calendario` |
| 2.5 | `calidad` |
| 3.1, 3.2, 3.3, 3.4 | `heredado`, `tableros` |
| 4.1, 4.2, 4.3, 4.4, 4.5 | `semantica` |
| 5.1, 5.2, 5.3, 5.6, 5.7 | `ontologia` |
| 5.4 | `agente` |
| 5.5 | `tableros` |
| 6.1, 6.2, 6.3 | `orquestacion` |
| 7.1, 7.2, 7.3, 7.4 | `evaluacion` |
| 8.1, 8.2, 8.3, 8.4 | `docs/guia_negocio.md` |
| 9.1, 9.2, 9.3 | `configuracion`, notebooks |
| 10.1 | `ontologia` |
| 10.2, 10.3, 10.4, 10.5 | `certificacion` |
| 10.6 | `restablecer` |
| 10.7 | `docs/guia_negocio.md` |

## Estrategia de pruebas

- **Unitarias**: calendario fiscal, catálogos, YAML, puntuación y definición de jobs.
- **Funcionales**: cada transformación con Spark local.
- **Integrales**: medallón completo con el perfil `prueba` y API de Databricks simulada.
- **Aceptación**: una prueba por criterio verificable en local. Las que dependen de un workspace se comprueban en `09_validar_despues` y en la guía.
