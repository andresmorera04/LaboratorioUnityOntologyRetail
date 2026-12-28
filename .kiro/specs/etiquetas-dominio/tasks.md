# Plan de implementación

Corresponde al issue 26 y a la rama `feature/etiquetas-dominio`.

- [x] 1. Asignación de dominios
  - [x] 1.1 Declarar los dominios de cada activo de `plata`, `oro` y `semantica`
    - La prueba integral confirma que no falta ni sobra ninguna tabla
    - _Requirements: 1.1, 1.2, 1.3, 1.6, 2.1_
  - [x] 1.2 Etiquetar los activos de cualquier esquema al publicar
    - Repetir la publicación no deja pasos pendientes, y un fallo no detiene los demás
    - _Requirements: 1.1, 1.2, 1.4, 1.5_
- [x] 2. Retiro de las asignaciones
  - Tras retirar el escenario después, ninguna tabla conserva etiquetas de dominio del laboratorio
  - _Requirements: 3.1, 3.2_
- [x] 3. Comprobación por una persona
  - El notebook muestra los dominios de cada activo y la guía técnica incluye la consulta
  - _Requirements: 2.2_
- [x] 4. Asignación aprobada por el responsable
  - La prueba de aceptación compara cada activo con la asignación aprobada
  - _Requirements: 1.7_
- [ ] 5. Aplicación en Free Edition
  - La consulta de la guía muestra las 24 tablas y metric views con sus dominios. Se ejecuta cuando el responsable lo indique
  - _Requirements: 1.1, 1.2, 1.3_
