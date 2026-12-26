---
titulo: Devoluciones y tasa de devolución
dominio: ventas
descripcion: Importe devuelto por clientes y su proporción sobre las ventas antes de devoluciones.
sinonimos: [tasa de devolución, reembolsos, porcentaje de devoluciones]
activos: [mv_ventas]
---
## Definición

La **tasa de devolución** es el importe devuelto entre las ventas antes de devoluciones del mismo periodo.

## Reglas

- Una devolución se registra en la fecha en que se recibe, hasta 30 días después de la venta.
- Conserva el importe y el tipo de cambio de la venta original.
- Se mide por importe, no por número de tickets.

## Cómo consultarlo

Usar `tasa_devolucion` e `importe_devuelto` de `{catalogo}.semantica.mv_ventas`.

## Qué evitar

- Dividir entre ventas netas, que ya tienen restadas las devoluciones.
