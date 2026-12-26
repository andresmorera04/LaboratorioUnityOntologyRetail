---
titulo: GMROI
dominio: inventario
descripcion: Margen bruto ganado por cada dólar invertido en inventario promedio.
sinonimos: [retorno del margen sobre inventario, rentabilidad del inventario]
activos: [mv_desempeno_tienda]
---
## Definición

El **GMROI** divide el margen bruto entre el inventario promedio a costo. Un valor de 2 significa que cada dólar en inventario generó dos dólares de margen.

## Reglas

- Se expresa en veces, no en porcentaje.
- Es comparable entre categorías con márgenes y rotaciones distintas.

## Cómo consultarlo

Usar `gmroi` de `{catalogo}.semantica.mv_desempeno_tienda`. Para desglosarlo, agrupar por `categoria`.

## Qué evitar

- Usar ventas en lugar de margen.
