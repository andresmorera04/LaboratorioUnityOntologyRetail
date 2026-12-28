# Documento de requisitos

## Introducción

Las etiquetas de dominio y las certificaciones deben quedar puestas al ejecutar los jobs, en cualquier workspace y sin pasos manuales. El antes debe empezar sin ellas. Esta especificación amplía los requisitos 3.4, 5.3 y 9 de `laboratorio-unity-ontology`.

## Límites

- **Dentro del alcance**: certificación de esquemas en el job del después, comprobación de etiquetas y certificaciones, y control del estado inicial del antes.
- **Fuera del alcance**: qué subdominios lleva cada activo (`etiquetas-dominio`), y crear vistas materializadas, que el laboratorio no usa.
- **Expectativas sobre sistemas vecinos**: la medición con y sin esquemas certificados sigue disponible en `10_certificacion_esquemas`.

## Requisitos

### Requirement 1: Certificación automática
**Objetivo:** Como persona técnica, quiero que el job certifique los esquemas, para no hacerlo a mano.

#### Criterios de aceptación
1. When se ejecuta el escenario después, the laboratorio shall certificar los esquemas `semantica`, `plata` y `oro`.
2. The laboratorio shall dejar sin certificar el catálogo y los esquemas `bronce` y `heredado`.
3. When se repite el escenario después, the laboratorio shall conservar las certificaciones sin informar errores.
4. If no se puede certificar un esquema, then the laboratorio shall indicar el esquema y el motivo, y continuar con los demás pasos.

### Requirement 2: Comprobación del después
**Objetivo:** Como persona técnica, quiero saber si las etiquetas quedaron puestas, para no hacer una ronda de preguntas con un contexto incompleto.

#### Criterios de aceptación
1. When termina la publicación, the laboratorio shall leer del catálogo los dominios de cada activo y las certificaciones de los esquemas, metric views y funciones.
2. If falta una etiqueta o una certificación, then the laboratorio shall nombrar el activo y lo que le falta.

### Requirement 3: Antes sin contexto
**Objetivo:** Como evaluador, quiero que el antes empiece sin etiquetas, para que la comparación sea válida.

#### Criterios de aceptación
1. The escenario antes shall generar los activos sin etiquetas de dominio ni certificaciones.
2. If el catálogo conserva etiquetas, certificaciones o el esquema `semantica` de un después anterior, then the escenario antes shall detenerse antes de cargar datos e indicar cómo retirarlos.

### Requirement 4: Portabilidad
**Objetivo:** Como persona técnica, quiero el mismo resultado en Free Edition, Azure y AWS.

#### Criterios de aceptación
1. The laboratorio shall usar para las etiquetas la misma interfaz en todas las nubes, sin depender de la versión del SDK instalada.
2. The guía técnica shall indicar los permisos necesarios para etiquetar y certificar.
