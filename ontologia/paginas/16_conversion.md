---
titulo: Tasa de conversión
dominio: tiendas
descripcion: Proporción de visitantes de tienda física que termina comprando.
sinonimos: [conversión, visitantes que compran]
activos: [mv_desempeno_tienda]
---
## Definición

La **tasa de conversión** divide los tickets confirmados de tienda física entre los visitantes registrados por los contadores de personas.

## Reglas

- Solo incluye el canal tienda física, porque los canales digitales no tienen visitantes registrados.

## Cómo consultarlo

Usar `tasa_conversion` de `{catalogo}.semantica.mv_desempeno_tienda`.

## Qué evitar

- Incluir pedidos digitales en el numerador.
