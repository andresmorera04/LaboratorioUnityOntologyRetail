---
titulo: Quiebre de stock
dominio: inventario
descripcion: Proporción de productos del surtido sin existencia en tienda.
sinonimos: [faltantes, agotados, stockout, rotura de stock, tasa de quiebre]
activos: [mv_inventario]
---
## Definición

La **tasa de quiebre** divide los registros de tienda y producto con existencia cero entre todos los registros de los cortes del periodo.

## Reglas

- Cada combinación de tienda, producto y corte cuenta una vez.

## Cómo consultarlo

Usar `tasa_quiebre` de `{catalogo}.semantica.mv_inventario`.

## Qué evitar

- Contar productos distintos sin existencia en alguna tienda.
