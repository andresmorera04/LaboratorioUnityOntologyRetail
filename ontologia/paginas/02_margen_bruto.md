---
titulo: Margen bruto
dominio: ventas
descripcion: Ventas netas menos costo de ventas, en USD o como porcentaje de las ventas netas.
sinonimos: [utilidad bruta, ganancia bruta, margen, rentabilidad]
activos: [mv_ventas]
---
## Definición

El **margen bruto** es la diferencia entre ventas netas y costo de ventas. El **margen bruto en porcentaje** divide esa diferencia entre las ventas netas.

## Reglas

- El costo de ventas usa el costo unitario en USD de cada línea y resta el costo de lo devuelto.
- Si se pide "margen" sin unidad, responder con el porcentaje e incluir el importe.

## Cómo consultarlo

Usar `margen_bruto` y `margen_bruto_pct` de `{catalogo}.semantica.mv_ventas`.

## Qué evitar

- Comparar importes en moneda local con costos en USD.
- Promediar los márgenes de cada tienda o categoría: el margen total se recalcula con los importes totales.
