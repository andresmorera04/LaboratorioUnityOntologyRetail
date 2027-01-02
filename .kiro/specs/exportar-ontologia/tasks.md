# Plan de implementación

Corresponde al issue 36 y a la rama `feature/exportar-ontologia`.

- [x] 1. Lectura de la ontología publicada
  - [x] 1.1 Modelo común y dependencia de pruebas
    - El modelo describe todos los elementos del alcance sin depender de OWL
    - _Requirements: 1.2_
  - [x] 1.2 Lector del workspace
    - Un cambio hecho solo en el workspace aparece en el modelo, y ninguna llamada modifica nada
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 2.5, 2.6_
- [x] 2. Exportación en OWL 2
  - [x] 2.1 Traducción del modelo
    - Los archivos `.owl` y `.ttl` contienen el mismo grafo, con clases, propiedades, relaciones, glosario e indicadores
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7_
  - [x] 2.2 Comprobación y preguntas
    - Al quitar un elemento del archivo, la comprobación lo nombra. Las preguntas se responden sin el modelo
    - _Requirements: 3.1, 3.2, 3.4_
- [x] 3. Proceso común
  - Dos exportaciones quedan en carpetas distintas, y una incompleta no guarda archivos
  - _Requirements: 3.1, 3.2, 3.3, 4.2, 4.3_
- [x] 4. Integración con el laboratorio
  - El notebook, el tercer job, el restablecimiento y la guía están disponibles
  - _Requirements: 4.1, 4.4, 4.5, 4.6_
- [x] 5. Ejecución en Free Edition
  - El notebook termina bien con los parámetros del job y el resultado está en `research.md`
  - _Requirements: 1.1, 3.1, 4.1, 4.2_
- [x] 6. Prueba de las consultas a `information_schema`
  - Ejecuta en Spark local el SQL real. Con la consulta anterior falla con `AMBIGUOUS_REFERENCE`, igual que en Databricks
  - Se añadió en el commit `227c74f`, a petición del responsable, y se registró aquí después
  - _Requirements: 1.1, 2.2_
- [x] 7. Pruebas dentro de Databricks
  - [x] 7.1 Pruebas integrales contra la ontología publicada
    - Comparan el archivo con las tablas, llaves, metric views y pages reales, sin modificar nada
    - _Requirements: 5.1, 5.2_
  - [x] 7.2 Notebook que ejecuta las pruebas
    - Un fallo detiene el notebook y nombra la prueba. El resultado en Free Edition está en `research.md`
    - _Requirements: 4.6, 5.1, 5.3, 5.4_
