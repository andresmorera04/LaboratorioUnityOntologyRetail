---
titulo: Cliente activo
dominio: clientes
descripcion: Cliente externo identificado con compra confirmada en los últimos 12 meses.
sinonimos: [clientes activos, base activa, compradores]
activos: [mv_ventas, clientes_activos]
---
## Definición

Un **cliente activo** es un cliente identificado, físico o jurídico, con al menos una compra confirmada en los 12 meses que terminan en la fecha de análisis.

## Reglas

- Las ventas anónimas no tienen cliente y no cuentan.
- Las cuentas internas del grupo no son clientes.
- Un ticket anulado, pendiente o de traslado no activa a un cliente.

## Cómo consultarlo

Usar la función `{catalogo}.semantica.clientes_activos(fecha)`. Para desgloses, usar `clientes_con_compra` de `{catalogo}.semantica.mv_ventas` con el filtro de 12 meses.

## Qué evitar

- Contar los registros de `oro.dim_cliente`: incluye clientes sin compras recientes.
