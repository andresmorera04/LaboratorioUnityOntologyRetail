# Diseño técnico

## Visión general

**Propósito**: que los jobs dejen el antes sin contexto y el después completo y comprobado.

**Enfoque**: ampliar las tareas existentes `preparar` y `ontologia`. No hay tareas nuevas en los jobs.

## Archivos

| Archivo | Cambio |
|---|---|
| `src/lab_retail/ontologia.py` | `certificar` incluye los esquemas. `comprobar` lee las etiquetas del catálogo y devuelve lo que falta |
| `src/lab_retail/entorno.py` | `exigir_sin_contexto` detiene el antes si quedan restos del después |
| `notebooks/00_preparar.py` | Llama al control antes de cargar datos |
| `notebooks/07_ontologia.py` | Muestra el resultado de la comprobación |
| `docs/guia_tecnica.md`, `docs/guia_negocio.md` | Certificación automática, permisos y repetición del antes |

## Flujos

```mermaid
flowchart LR
  P[preparar] --> R{¿Restos del después?}
  R -- Sí --> X[Se detiene y pide usar 99_restablecer]
  R -- No --> C[Carga de datos y vistas heredadas]
  C --> Q[Rondas del antes]
  Q --> O[ontologia: dominios, pages, etiquetas y certificación]
  O --> V[Lee el catálogo y nombra lo que falta]
```

- **Esquemas certificables**: `ESQUEMAS_CERTIFICABLES`, que ya usa la medición.
- **Comprobación**: compara el contenido de `dominios.yaml` con lo que devuelve la API para cada activo. No se basa en las respuestas de la publicación.
- **Restos**: se buscan en `information_schema`, solo por las etiquetas del laboratorio y la certificación. Otras etiquetas no detienen el job.

## Estrategia de pruebas

| Criterio | Prueba |
|---|---|
| 1.1, 1.2, 1.3 | Aceptación: certificaciones en la API simulada, también al repetir |
| 1.4, 2.1, 2.2 | Unitarias: fallo de un esquema y etiqueta que falta |
| 3.1 | Aceptación: los notebooks del antes no etiquetan ni certifican |
| 3.2 | Unitarias: catálogo con restos y sin ellos |
| 4.1, 4.2 | Aceptación: ningún uso del servicio tipado del SDK, y permisos en la guía |

## Riesgo

Cambiar de perfil con el después activo ya no es posible sin retirarlo antes. Es intencionado: el antes no sería válido.
