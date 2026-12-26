---
titulo: Ventas netas
dominio: ventas
descripcion: Definición oficial de ventas. Importe sin impuesto en USD, menos devoluciones.
sinonimos: [ventas, ingresos, facturación, venta neta, revenue]
activos: [mv_ventas]
---
## Definición

Las **ventas netas** son el importe cobrado a clientes externos, sin impuesto, en USD, menos las devoluciones recibidas en el periodo. Cuando alguien dice "ventas" sin más detalle, se refiere a ventas netas.

## Reglas

- Solo cuentan movimientos con estado confirmado (`cod_est = 'C'`).
- Los traslados entre tiendas (`cod_mov = 'T'`) no son ventas.
- Las devoluciones (`cod_mov = 'D'`) llegan en positivo y se restan.
- Las compras de cuentas internas del grupo se excluyen.
- El importe se convierte a USD con el tipo de cambio del día de la venta original.

## Cómo consultarlo

Usar la medida `ventas_netas` de `{catalogo}.semantica.mv_ventas`. Por ejemplo: `SELECT MEASURE(ventas_netas) FROM {catalogo}.semantica.mv_ventas WHERE anio = 2024`.

## Qué evitar

- Sumar `imp_total` de `oro.fct_ventas`: incluye impuesto y mezcla monedas.
- Usar las vistas del esquema `heredado`, que están obsoletas.
