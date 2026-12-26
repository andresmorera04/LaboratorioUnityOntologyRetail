---
titulo: Ventas por metro cuadrado
dominio: tiendas
descripcion: Ventas netas de tienda física por metro cuadrado abierto.
sinonimos: [productividad por superficie, ventas por m2, densidad de ventas]
activos: [mv_desempeno_tienda]
---
## Definición

Las **ventas por metro cuadrado** dividen las ventas netas del canal tienda física entre la superficie abierta promedio del periodo.

## Reglas

- La superficie de una tienda cuenta solo los días en que estuvo abierta.
- Se reporta en USD por metro cuadrado.

## Cómo consultarlo

Usar `ventas_por_m2` de `{catalogo}.semantica.mv_desempeno_tienda`.

## Qué evitar

- Sumar la superficie de todas las tiendas, incluidas las cerradas.
