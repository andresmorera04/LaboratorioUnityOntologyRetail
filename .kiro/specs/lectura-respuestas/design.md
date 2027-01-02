# Diseño técnico

## Visión general

**Propósito**: leer la cifra correcta y separar a los usuarios, sin cambiar la forma de puntuar.

## Archivos

| Archivo | Cambio |
|---|---|
| `src/lab_retail/evaluacion.py` | `leer_numero` descarta los periodos y prefiere la unidad de la pregunta. `Respuesta` e `Indicador` llevan el usuario |
| `notebooks/09_evaluar.py` | Columna Usuario en el resumen y en el detalle |
| `docs/guia_negocio.md` | Cómo llenar `usuario` y cómo leer las filas del informe |

## Lectura de la cifra

1. Si la celda es solo un número, con o sin unidad, se lee tal cual.
2. Si no, se descartan los periodos: fechas, trimestres, años de cuatro cifras y duraciones en días, semanas, meses o años.
3. Un número de cuatro cifras no es un año si lleva moneda delante, o una unidad detrás y no va precedido de una preposición como "en" o "de".
4. De las cifras restantes se elige la primera que lleve la unidad de la pregunta. Si ninguna la lleva, la primera.

La elección no mira el valor de referencia. Si lo hiciera, el evaluador buscaría aciertos en lugar de medirlos.

## Usuario

- La columna se reconoce por su nombre: `usuario`, o un encabezado que empiece así, como el que ya se usó en las rondas anteriores.
- Forma parte de la clave que agrupa las filas de una respuesta.
- La fila de todos los usuarios se conserva. Con una ronda por usuario, es la única que mide la consistencia: indica si dos personas obtienen lo mismo.

## Estrategia de pruebas

| Criterio | Prueba |
|---|---|
| 1.1 a 1.4 | Unitarias, con las frases reales de la primera ronda |
| 2.1 a 2.4 | Unitarias, sobre la plantilla, la lectura y los indicadores |
| 2.2 | Aceptación: el notebook muestra el usuario |
| 3.1 | Aceptación: la guía lo pide, y el repositorio no contiene correos en los archivos de respuestas |
| 3.2 | Comprobación manual con los archivos privados de las rondas, que no se publican |

## Riesgo

Una frase con dos cifras de la misma unidad sigue siendo ambigua: se usa la primera. La guía mantiene la regla de escribir solo la cifra.
