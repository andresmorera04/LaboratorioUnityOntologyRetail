---
titulo: Sell-through y merma
dominio: inventario
descripcion: Proporción vendida de lo recibido y pérdidas de inventario.
sinonimos: [tasa de desplazamiento, shrinkage, pérdidas]
activos: [mv_desempeno_tienda, mv_inventario]
---
## Definición

El **sell-through** divide las unidades netas vendidas entre las unidades recibidas. La **merma** es el costo de las unidades perdidas por daño, robo o error.

## Reglas

- Ambos indicadores usan el mismo periodo para numerador y denominador.

## Cómo consultarlo

Usar `sell_through` de `{catalogo}.semantica.mv_desempeno_tienda` y `merma_usd` de `{catalogo}.semantica.mv_inventario`.

## Qué evitar

- Confundir merma con devoluciones de clientes.
