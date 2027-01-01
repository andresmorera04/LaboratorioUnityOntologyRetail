# Plan de implementación

Corresponde al issue 36 y a la rama `feature/exportar-ontologia`.

- [ ] 1. Lectura de la ontología publicada
  - [ ] 1.1 Modelo común y dependencia de pruebas
    - El modelo describe todos los elementos del alcance sin depender de ningún formato
    - _Requirements: 1.2, 4.3_
  - [ ] 1.2 Lector del workspace
    - Un cambio hecho solo en el workspace aparece en el modelo, y ninguna llamada modifica nada
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 2.5, 2.6_
- [ ] 2. Exportación en OWL 2
  - [ ] 2.1 Traducción del modelo
    - Los archivos `.owl` y `.ttl` contienen el mismo grafo, con clases, propiedades, relaciones, glosario e indicadores
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7_
  - [ ] 2.2 Comprobación y preguntas
    - Al quitar un elemento del archivo, la comprobación lo nombra. Las preguntas se responden sin el modelo
    - _Requirements: 3.1, 3.2, 3.4_
- [ ] 3. Exportación en OKF (P)
  - El paquete cumple la conformidad de OKF 0.2 y no usa el módulo de OWL
  - _Requirements: 4.1, 4.3_
  - _Boundary: okf_
  - _Depends: 1.1_
- [ ] 4. Proceso común
  - Dos exportaciones quedan en carpetas distintas, y una incompleta no guarda archivos
  - _Requirements: 3.1, 3.2, 3.3, 4.2, 4.4, 5.2, 5.3_
- [ ] 5. Integración con el laboratorio
  - El notebook, el tercer job, el restablecimiento y la guía están disponibles
  - _Requirements: 5.1, 5.4, 5.5_
- [ ] 6. Ejecución en Free Edition
  - El job termina bien y el resultado está en `research.md`
  - _Requirements: 1.1, 3.1, 5.1, 5.2_
