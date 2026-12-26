---
titulo: Ticket promedio
dominio: ventas
descripcion: Importe promedio de cada compra confirmada, en USD.
sinonimos: [valor promedio de compra, ATV, AOV, compra promedio]
activos: [mv_ventas]
---
## Definición

El **ticket promedio** divide las ventas netas entre el número de tickets de venta confirmados.

## Reglas

- Un ticket puede tener varias líneas y cuenta una sola vez.
- Incluye todos los canales, salvo que se pida uno.

## Cómo consultarlo

Usar `ticket_promedio` de `{catalogo}.semantica.mv_ventas`. El número de compras está en `tickets`.

## Qué evitar

- Promediar el importe de las líneas.
