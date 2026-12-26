---
titulo: Cumplimiento del presupuesto
dominio: tiendas
descripcion: Ventas netas logradas frente a la meta del periodo.
sinonimos: [logro de la meta, presupuesto de ventas, alcance del objetivo]
activos: [mv_desempeno_tienda]
---
## Definición

El **cumplimiento del presupuesto** divide las ventas netas entre la meta de ventas netas. Un 100 % significa que se logró la meta.

## Reglas

- La meta se fija por tienda y mes calendario, en USD y sin impuesto.
- Solo es válido para periodos de meses completos.

## Cómo consultarlo

Usar `cumplimiento_presupuesto` de `{catalogo}.semantica.mv_desempeno_tienda`.

## Qué evitar

- Calcularlo por trimestre fiscal o semana: la meta es mensual.
