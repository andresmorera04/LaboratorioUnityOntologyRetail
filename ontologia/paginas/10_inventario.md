---
titulo: Inventario al cierre e inventario promedio
dominio: inventario
descripcion: Cómo valorar existencias a partir de cortes semanales.
sinonimos: [existencias, stock, valor del inventario, inventario final]
activos: [mv_inventario]
---
## Definición

El inventario se fotografía cada sábado. El **inventario al cierre** es el último corte del mes. El **inventario promedio** es el promedio de los cortes del periodo. Ambos se valoran a costo en USD.

## Reglas

- Los cortes de fechas distintas no se suman: serían la misma mercancía contada varias veces.
- Sí se suman tiendas y productos dentro de un mismo corte.
- Si se pide el inventario a una fecha o al cierre de un mes, usar el inventario al cierre.

## Cómo consultarlo

Usar `inventario_cierre_usd` de `{catalogo}.semantica.mv_inventario` con un solo `mes`. Para un periodo, usar `inventario_promedio_usd`.

## Qué evitar

- Usar la vista `heredado.stock_mensual`, que suma los cortes.
