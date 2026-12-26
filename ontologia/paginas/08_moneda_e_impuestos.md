---
titulo: Moneda de reporte e impuestos
dominio: raiz
descripcion: Todos los indicadores se reportan en USD y sin impuesto.
sinonimos: [dólares, USD, tipo de cambio, IVA, impuesto]
activos: [mv_ventas]
---
## Definición

La **moneda de reporte** es el dólar estadounidense. Los importes se informan sin impuesto al consumo.

## Reglas

- Las tablas de oro guardan importes en 12 monedas locales, con impuesto incluido.
- `tasa_cambio` son unidades de moneda local por un USD, así que se divide entre ella.
- Se usa el tipo de cambio del día de la venta, también en las devoluciones.

## Cómo consultarlo

Las metric views ya entregan USD sin impuesto.

## Qué evitar

- Sumar importes de países distintos sin convertirlos.
