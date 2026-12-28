# Documento de requisitos

## Introducción

El laboratorio demuestra a personas de negocio de una empresa de retail multinacional cómo cambian las respuestas de Genie One cuando las mismas tablas pasan de tener definiciones ambiguas a tener contexto curado con Unity Ontology.

## Límites

- **Dentro del alcance**: datos simulados, medallón, escenario antes, escenario después, jobs, evaluación y guía de negocio.
- **Fuera del alcance**: datos reales, conectores externos (Power BI, Google Drive), Unity Search y directorios de personas.
- **Expectativas sobre sistemas vecinos**: Genie One usa Unity Ontology de forma automática. El laboratorio no controla qué aprende ni cuándo.

## Requisitos

### Requirement 1: Datos simulados
**Objetivo:** Como persona técnica, quiero datos de retail reproducibles y de gran volumen, para que el laboratorio sea creíble y dé lo mismo en cualquier workspace.

#### Criterios de aceptación
1. When se ejecuta el perfil `completo`, the generador shall producir entre 50 y 70 millones de líneas de venta con 35 meses de historia.
2. When se ejecuta el perfil `completo`, the generador shall producir entre 40 y 50 millones de registros de inventario histórico.
3. When se ejecuta el perfil `completo`, the generador shall producir 300.000 clientes, físicos y jurídicos.
4. The generador shall incluir el catálogo ISO 3166 de todos los países.
5. When se ejecuta dos veces con el mismo perfil, the generador shall producir exactamente los mismos datos.
6. If una carga se interrumpe, then the generador shall continuar desde el primer mes pendiente sin duplicar datos.

### Requirement 2: Medallón
**Objetivo:** Como analista, quiero capas bronce, plata y oro en Delta, para partir de una base técnica correcta.

#### Criterios de aceptación
1. The laboratorio shall conservar en bronce los registros tal como llegan, incluidos los reenvíos duplicados.
2. When se procesa plata, the laboratorio shall eliminar duplicados y normalizar tipos y códigos.
3. When se procesa oro, the laboratorio shall publicar dimensiones y hechos con integridad referencial.
4. The laboratorio shall incluir un calendario con año, trimestre y semana fiscal 4-5-4.
5. If un control de calidad falla, then the laboratorio shall detener la ejecución con un mensaje que nombre el control.

### Requirement 3: Escenario antes
**Objetivo:** Como persona de negocio, quiero preguntar sobre un lakehouse sin contexto curado, para observar sus riesgos.

#### Criterios de aceptación
1. The escenario antes shall usar las mismas tablas de oro que el escenario después.
2. The escenario antes shall incluir vistas heredadas cuyas definiciones de ventas se contradigan entre sí.
3. The escenario antes shall incluir un tablero heredado basado en esas vistas.
4. While el escenario antes está activo, the laboratorio shall carecer de metric views, pages, dominios y activos certificados propios.

### Requirement 4: Capa semántica
**Objetivo:** Como responsable de métricas, quiero una sola definición gobernada por indicador, para que toda consulta dé el mismo resultado.

#### Criterios de aceptación
1. The capa semántica shall exponer metric views de ventas, inventario y desempeño de tiendas.
2. The capa semántica shall declarar nombre visible, comentario, formato y sinónimos en cada medida.
3. When se consulta una medida, the capa semántica shall devolver el mismo valor que un cálculo independiente sobre oro.
4. When se crea la capa semántica, the laboratorio shall conservar sin cambios los datos de oro.
5. The capa semántica shall documentar tablas y columnas de oro con comentarios y llaves informativas.

### Requirement 5: Unity Ontology
**Objetivo:** Como curador, quiero dominios, pages y activos certificados, para que el conocimiento modelado tenga prioridad sobre el aprendido.

#### Criterios de aceptación
1. When se ejecuta el escenario después, the laboratorio shall crear y publicar un dominio de retail con subdominios.
2. When se ejecuta el escenario después, the laboratorio shall publicar una page por cada regla de negocio, con sinónimos y activos relacionados.
3. When se ejecuta el escenario después, the laboratorio shall certificar los activos oficiales y marcar como obsoletas las vistas heredadas.
4. When se ejecuta el escenario después, the laboratorio shall crear un Genie Agent con snippets SQL, consultas de ejemplo y benchmark.
5. When se ejecuta el escenario después, the laboratorio shall publicar un tablero sobre las metric views.
6. If la API de dominios o de pages no está disponible, then the laboratorio shall entregar el contenido y los pasos para crearlos desde la interfaz.
7. When se repite la ejecución, the laboratorio shall actualizar los objetos existentes sin duplicarlos.

### Requirement 6: Orquestación
**Objetivo:** Como operador, quiero ejecutar cada fase con un job, para reducir los pasos manuales.

#### Criterios de aceptación
1. The laboratorio shall crear un job para el escenario antes y otro para el escenario después.
2. The jobs shall ejecutar como máximo cinco tareas simultáneas.
3. When una persona lo solicita, the laboratorio shall retirar solo el escenario después o el laboratorio completo.

### Requirement 7: Evaluación
**Objetivo:** Como evaluador, quiero medir las respuestas de Genie One, para demostrar la mejora con datos.

#### Criterios de aceptación
1. The laboratorio shall calcular la verdad de referencia sin usar las metric views.
2. The laboratorio shall mantener la verdad de referencia fuera del alcance de Genie One.
3. When se cargan las respuestas registradas, the laboratorio shall calcular exactitud y consistencia por escenario y canal.
4. If una respuesta no es numérica, then the evaluación shall contarla como no correcta.

### Requirement 8: Guía de negocio
**Objetivo:** Como persona de negocio, quiero una guía paso a paso, para ejecutar el laboratorio sin programar.

#### Criterios de aceptación
1. The guía shall incluir el prompt exacto de cada pregunta, idéntico en ambos escenarios.
2. The guía shall explicar para cada pregunta la regla de negocio y la confusión probable.
3. The guía shall indicar cómo repetir la pregunta en varios días y canales.
4. The guía shall incluir los valores de referencia del perfil `completo`.
5. If una opción de Genie One no está disponible en todas las ediciones, then the guía shall presentarla como opcional e indicar que se puede continuar sin ella.

### Requirement 9: Portabilidad
**Objetivo:** Como persona técnica, quiero ejecutar el laboratorio en Free Edition, Azure o AWS, para no depender de una edición.

#### Criterios de aceptación
1. The laboratorio shall funcionar solo con cómputo serverless y un SQL warehouse 2X-Small.
2. The laboratorio shall recibir catálogo, perfil y warehouse como parámetros.
3. The laboratorio shall funcionar sin descargas externas ni credenciales en el código.

### Requirement 10: Aporte de certificar los esquemas
**Objetivo:** Como responsable del laboratorio, quiero comparar el escenario después con y sin los esquemas `semantica`, `plata` y `oro` certificados, para saber si esa certificación mejora las respuestas.

#### Criterios de aceptación
1. When una persona lo solicita, the laboratorio shall certificar los tres esquemas o quitarles la certificación, sin modificar la de otros activos.
2. When existen respuestas de ambos casos, the evaluación shall comparar los aciertos por pregunta e indicar si la diferencia supera la variación normal.
3. When se consulta el historial, the laboratorio shall mostrar qué capas usó Genie One en el antes, en el después con esquemas certificados y en el después sin ellos.
4. If una respuesta solo usó tablas ajenas al laboratorio, then the informe shall contarla aparte.
5. The informe shall identificar a los usuarios con un número, sin mostrar su correo.
6. When se retira el escenario después, the laboratorio shall quitar la certificación de los esquemas.
7. The guía shall indicar el orden de las rondas y el nombre de canal de cada caso.
