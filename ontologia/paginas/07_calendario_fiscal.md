---
titulo: Calendario fiscal y periodos
dominio: raiz
descripcion: Cómo interpretar año, trimestre, mes y semana en cualquier pregunta.
sinonimos: [trimestre, trimestre fiscal, año fiscal, 4-5-4, Q1, Q2, Q3, Q4]
activos: [mv_ventas, mv_inventario, mv_desempeno_tienda]
---
## Definición

Andina Retail usa el calendario **4-5-4** de la industria retail: cada trimestre fiscal tiene 13 semanas, repartidas en periodos de 4, 5 y 4 semanas.

## Reglas

- **Trimestre** significa siempre trimestre fiscal, salvo que se diga "trimestre calendario".
- **Año** y **mes** son calendario, salvo que se diga "fiscal".
- El año fiscal inicia el domingo más cercano al 1 de febrero. El de 2025 va del 2 de febrero de 2025 al 31 de enero de 2026.
- Los trimestres fiscales de 2025 inician el 2 de febrero, el 4 de mayo, el 3 de agosto y el 2 de noviembre.

## Cómo consultarlo

Para un trimestre, filtrar `anio_fiscal` y `trimestre_fiscal`. Para un año, filtrar `anio`. Todas las metric views tienen estos campos.

## Qué evitar

- Usar `trimestre_calendario` si la pregunta no dice "calendario".
