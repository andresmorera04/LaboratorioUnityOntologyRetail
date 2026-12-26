---
titulo: Ventas comparables
dominio: ventas
descripcion: Crecimiento de ventas en las mismas tiendas, sin el efecto de aperturas y cierres.
sinonimos: [mismas tiendas, same store sales, comp sales, LFL]
activos: [mv_ventas, crecimiento_ventas_comparables]
---
## Definición

Las **ventas comparables** miden el crecimiento de un año frente al anterior usando las mismas tiendas en ambos años.

## Reglas

- Para analizar el año N, una tienda es comparable si abrió al menos 13 meses antes del 1 de enero del año N.
- Una tienda cerrada no es comparable en ningún año.
- El mismo grupo de tiendas se usa en el año N y en el año N-1.
- Las ventas digitales cuentan en la tienda que despacha el pedido.

## Cómo consultarlo

Usar la función `{catalogo}.semantica.crecimiento_ventas_comparables(N)`, que devuelve las ventas de ambos años y el crecimiento. Con `{catalogo}.semantica.mv_ventas` se obtiene lo mismo al filtrar `primer_anio_comparable <= N` en los dos años.

## Qué evitar

- Responder con el crecimiento total de ventas.
- Usar un grupo de tiendas distinto en cada año.
