# Estructura

| Ruta | Responsabilidad |
|---|---|
| `src/lab_retail/` | Lógica reutilizable y probada. No contiene widgets ni `dbutils`. |
| `notebooks/` | Notebooks delgados en orden numérico. Leen parámetros y llaman a `src`. |
| `ontologia/` | Contenido curado: dominios y pages en Markdown. |
| `tests/` | `unitarias`, `funcionales`, `integrales` y `aceptacion`. |
| `docs/` | Guía de negocio, despliegue y glosario. |
| `.kiro/` | Steering y especificaciones de cc-sdd. |

## Convenciones

- Todo en español: nombres de objetos, código, comentarios y mensajes de commit.
- Los nombres de tablas y columnas no llevan tildes ni eñes.
- Esquemas: `bronce`, `plata`, `oro`, `heredado` (antes) y `semantica` (después).

## Flujo de trabajo

- Git flow: `feature/*` desde `develop`, con pull request hacia `develop`. La rama `main` la gestiona una persona.
- Cada feature tiene un issue de tipo Feature. Su etiqueta `estado:*` se refleja en el GitHub Project 6.
