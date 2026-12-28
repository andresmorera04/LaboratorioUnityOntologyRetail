# Diseño técnico

## Visión general

**Propósito**: asociar todos los activos de `plata`, `oro` y `semantica` a sus dominios mediante etiquetas gobernadas.

**Enfoque**: ampliar el contenido de `ontologia/dominios.yaml` y reutilizar la publicación existente. No hay notebooks ni tareas nuevas en los jobs.

## Compromisos de límites

### Esta especificación posee
- La lista de activos de cada dominio.
- La asignación y el retiro de las etiquetas de dominio.

### Fuera de límites
- La etiqueta `system.certification_status`.
- La creación de dominios y pages.

### Condiciones de revalidación
- Una tabla nueva en `plata` u `oro` obliga a asignarle dominios en el YAML.
- Un cambio en los nombres de los dominios obliga a revisar el retiro.

## Archivos

| Archivo | Cambio |
|---|---|
| `ontologia/dominios.yaml` | Cada activo se escribe como `esquema.nombre` y se añaden las tablas |
| `src/lab_retail/ontologia.py` | Lee el esquema de cada activo, registra lo etiquetado y retira las asignaciones |
| `src/lab_retail/restablecer.py` | Indica el laboratorio al retirar la ontología |
| `notebooks/07_ontologia.py` | Muestra los dominios de cada activo |
| `docs/guia_tecnica.md` | Explica cómo comprobar las etiquetas |

## Asignación

Todos los activos llevan `Andina Retail`. Cada uno va al subdominio del que trata, y lleva varios solo si sus datos sirven directamente a varias áreas. El responsable aprobó esta asignación el 27 de diciembre de 2026:

| Subdominio | `plata` | `oro` | `semantica` |
|---|---|---|---|
| Ventas | `ventas`, `devoluciones`, `canales`, `tipos_cambio`, `productos`, `paises`, `presupuesto` | `fct_ventas`, `dim_canal`, `dim_producto`, `dim_pais`, `dim_fecha`, `fct_presupuesto_mensual` | `mv_ventas`, `crecimiento_ventas_comparables` |
| Inventario | `inventario`, `productos` | `fct_inventario_semanal`, `dim_producto`, `dim_fecha` | `mv_inventario`, `mv_desempeno_tienda` |
| Clientes | `clientes`, `ventas`, `paises` | `dim_cliente`, `fct_ventas`, `dim_pais`, `dim_fecha` | `mv_ventas`, `clientes_activos` |
| Tiendas | `tiendas`, `paises`, `trafico`, `presupuesto` | `dim_tienda`, `dim_pais`, `fct_trafico_diario`, `fct_presupuesto_mensual`, `dim_fecha` | `mv_desempeno_tienda` |

### Decisiones del responsable

- `bronce` queda sin etiquetas, porque contiene datos sin depurar.
- `crecimiento_ventas_comparables` va solo en Ventas.
- `mv_desempeno_tienda` no va en Ventas, para que `mv_ventas` sea la única referencia de ventas.

## Flujos

- **Publicar**: por cada dominio creado, se asigna su etiqueta a cada activo. Si la asignación ya existe, se da por buena. Un fallo queda en la lista de pendientes.
- **Retirar**: por cada dominio encontrado, se quitan sus asignaciones, después se elimina el dominio y por último la etiqueta gobernada. La barra de `Andina Retail/Clientes` se codifica en la ruta.

## Estrategia de pruebas

| Criterio | Prueba |
|---|---|
| 1.1, 1.2, 1.3, 1.6, 1.7 | Aceptación: etiquetas asignadas en la API simulada |
| 1.4, 1.5 | Unitarias: repetición con asignaciones existentes, y fallo de un solo activo |
| 2.1 | Integral: el YAML coincide con las tablas que crean `plata` y `oro` |
| 2.2 | Aceptación: contenido de la guía técnica |
| 3.1, 3.2 | Unitarias: orden del retiro, codificación de la ruta y etiquetas ajenas |

## Riesgo

Aplicar las etiquetas mientras se mide la certificación de esquemas mezclaría dos cambios. El momento de ejecutarlas en el workspace lo decide el responsable.
