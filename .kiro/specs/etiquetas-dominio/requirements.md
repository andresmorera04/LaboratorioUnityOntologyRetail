# Documento de requisitos

## Introducción

Los dominios del laboratorio solo contienen las metric views y las funciones de `semantica`. Las tablas de `plata` y `oro` no llevan ninguna etiqueta de dominio, de modo que no aparecen en el área a la que pertenecen. Esta especificación amplía los requisitos 5.1 y 6.3 de `laboratorio-unity-ontology`.

## Límites

- **Dentro del alcance**: etiquetas de dominio en tablas, metric views y funciones de `plata`, `oro` y `semantica`, y su retiro.
- **Fuera del alcance**: etiquetas de columna, y etiquetas en `bronce` y `heredado`.
- **Expectativas sobre sistemas vecinos**: la certificación de activos y esquemas usa otra etiqueta y no cambia.

## Requisitos

### Requirement 1: Asignación de dominios
**Objetivo:** Como curador, quiero que cada activo lleve la etiqueta de su dominio, para encontrarlo en el área a la que pertenece.

#### Criterios de aceptación
1. When se publica la ontología, the laboratorio shall asignar a cada tabla de `plata` y `oro` la etiqueta del dominio `Andina Retail` y la de al menos un subdominio.
2. When se publica la ontología, the laboratorio shall asignar a cada metric view y función de `semantica` la etiqueta del dominio `Andina Retail` y la de al menos un subdominio.
3. When se publica la ontología, the laboratorio shall asignar a `dim_cliente` el dominio `Andina Retail` y el subdominio `Clientes`.
4. When se repite la publicación, the laboratorio shall conservar las etiquetas sin duplicarlas ni informar errores.
5. If no se puede asignar una etiqueta, then the laboratorio shall indicar el activo, el dominio y el motivo, y continuar con los demás.
6. The laboratorio shall mantener las etiquetas de dominio fuera de `bronce`, de `heredado` y de las columnas.
7. The laboratorio shall usar los subdominios que aprobó el responsable, recogidos en el diseño.

### Requirement 2: Cobertura
**Objetivo:** Como persona técnica, quiero detectar los activos sin dominio, para que una tabla nueva no quede olvidada.

#### Criterios de aceptación
1. If existe una tabla de `plata` u `oro`, o un objeto de `semantica`, sin dominio asignado, then the suite de pruebas shall fallar y nombrar el activo.
2. The guía técnica shall explicar cómo comprobar en el workspace qué dominios tiene cada tabla.

### Requirement 3: Retiro
**Objetivo:** Como operador, quiero volver al escenario antes sin restos del después, para que la comparación sea válida.

#### Criterios de aceptación
1. When se retira el escenario después, the laboratorio shall quitar de las tablas las etiquetas de los dominios del laboratorio antes de eliminar esos dominios.
2. When se retira el escenario después, the laboratorio shall conservar las etiquetas que no pertenecen a sus dominios.
