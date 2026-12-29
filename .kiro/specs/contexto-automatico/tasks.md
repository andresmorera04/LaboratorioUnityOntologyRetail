# Plan de implementación

Corresponde al issue 30 y a la rama `feature/contexto-automatico`.

- [x] 1. Certificación de esquemas en el escenario después
  - Repetir el job no informa errores, y un fallo no detiene los demás pasos
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 4.1_
- [x] 2. Comprobación de dominios y certificaciones
  - La salida nombra cada activo incompleto, o confirma que no falta nada
  - _Requirements: 2.1, 2.2_
- [x] 3. Control del estado inicial del antes
  - El job se detiene en su primera tarea si quedan restos
  - _Requirements: 3.1, 3.2_
- [x] 4. Guías
  - Los permisos y la certificación automática están descritos
  - _Requirements: 4.2_
- [x] 5. Ejecución completa en un catálogo nuevo
  - Los dos jobs terminan y la comprobación no encuentra faltantes. Hecha el 29 de diciembre de 2026 en Free Edition. El resultado está en `research.md` y en el issue 21
  - _Requirements: 1.1, 2.1, 3.1_
