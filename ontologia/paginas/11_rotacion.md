---
titulo: Rotación de inventario
dominio: inventario
descripcion: Veces que se vendió y repuso el inventario promedio en el periodo.
sinonimos: [vueltas de inventario, inventory turnover, rotación]
activos: [mv_desempeno_tienda]
---
## Definición

La **rotación de inventario** divide el costo de ventas entre el inventario promedio a costo del mismo periodo.

## Reglas

- Se calcula a costo en ambos lados.
- No se anualiza: la rotación de un año usa los 12 meses.

## Cómo consultarlo

Usar `rotacion_inventario` de `{catalogo}.semantica.mv_desempeno_tienda`.

## Qué evitar

- Dividir ventas entre inventario.
