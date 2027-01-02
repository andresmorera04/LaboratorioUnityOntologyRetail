# Documento de requisitos

## Introducción

El evaluador debe leer la cifra de una respuesta aunque se pegue la frase completa, y distinguir a las personas que preguntan. Esta especificación corrige el issue 23 y amplía el requisito 10 de `laboratorio-unity-ontology`.

## Límites

- **Dentro del alcance**: lectura del número en la columna `valor`, columna opcional de usuario, informe de `09_evaluar` y guías.
- **Fuera del alcance**: las tolerancias, los valores de referencia y la medición de `10_certificacion_esquemas`.

## Requisitos

### Requirement 1: Lectura de la cifra
**Objetivo:** Como persona de negocio, quiero que se lea la cifra correcta de una frase, para que un descuido al copiar no falsee el resultado.

#### Criterios de aceptación
1. When la respuesta incluye un periodo (año, trimestre, fecha o número de meses) y una cifra, the evaluador shall usar la cifra, esté antes o después del periodo.
2. When la respuesta tiene varias cifras, the evaluador shall preferir la primera que lleve la unidad de la pregunta.
3. If la respuesta solo menciona periodos, then the evaluador shall tratarla como una respuesta sin cifra.
4. When la celda contiene solo un número, the evaluador shall leerlo siempre como cifra, aunque parezca un año.

### Requirement 2: Resultados por usuario
**Objetivo:** Como evaluador, quiero separar los resultados por usuario, para no atribuir al azar lo que se debe a permisos distintos.

#### Criterios de aceptación
1. The plantilla shall incluir la columna `usuario`.
2. When un canal tiene respuestas de varios usuarios, the informe shall mostrar una fila por usuario y otra con todos.
3. When dos usuarios anotan la misma ronda, the evaluador shall tratarlas como respuestas distintas.
4. Where el archivo no tiene columna de usuario, the evaluador shall funcionar como antes.

### Requirement 3: Privacidad y compatibilidad
**Objetivo:** Como responsable del laboratorio, quiero conservar los resultados anteriores sin publicar datos personales.

#### Criterios de aceptación
1. The guía shall pedir un nombre genérico en `usuario`, y no un correo.
2. The evaluador shall mantener los aciertos y la consistencia ya medidos en las rondas de Free Edition.
