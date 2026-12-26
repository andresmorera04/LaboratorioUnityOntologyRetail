---
titulo: Códigos de movimiento, estado y canal
dominio: raiz
descripcion: Significado de los códigos de la tabla de ventas.
sinonimos: [cod_mov, cod_est, cod_canal, estado del ticket]
activos: [mv_ventas]
---
## Definición

Los códigos de `oro.fct_ventas` vienen del sistema de origen.

| Columna | Código | Significado | Cuenta como venta |
|---|---|---|---|
| `cod_mov` | `V` | Venta | Sí |
| `cod_mov` | `D` | Devolución, con importe positivo | Se resta |
| `cod_mov` | `T` | Traslado entre tiendas | No |
| `cod_est` | `C` | Confirmado | Sí |
| `cod_est` | `A` | Anulado | No |
| `cod_est` | `P` | Pendiente de pago | No |
| `cod_canal` | `TDA` | Tienda física | Sí |
| `cod_canal` | `WEB`, `APP`, `MKT` | Canales digitales | Sí |

## Cómo consultarlo

Las metric views ya aplican estos filtros. No hay que repetirlos.
