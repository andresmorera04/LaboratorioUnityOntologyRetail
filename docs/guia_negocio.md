# Guía de negocio: el antes y el después de Unity Ontology

Esta guía es para una persona de negocio. No hace falta programar. Usted hará las mismas preguntas a Genie One en dos momentos y anotará lo que responde:

- **Antes**: los datos están completos y son correctos, pero nadie ha explicado a Databricks qué significa "ventas", "cliente activo" o "trimestre".
- **Después**: son las mismas tablas y los mismos datos, y además existen definiciones oficiales, reglas de negocio publicadas y activos certificados.

Al final, un informe compara los dos momentos con dos medidas:

- **Exactitud**: cuántas respuestas coinciden con el valor correcto.
- **Consistencia**: cuántas preguntas repetidas dieron siempre el mismo valor.

La empresa es ficticia. **Andina Retail Group** vende alimentos, bebidas, moda, belleza, hogar, deportes, juguetes y electrónica en varios países, en tiendas físicas y en canales digitales.

## Qué debe esperar

Genie One es un modelo de lenguaje, así que sus respuestas pueden variar. En el antes puede acertar alguna pregunta y en el después puede fallar alguna. Anote siempre lo que aparece, aunque no sea lo esperado. El objetivo es medir la diferencia, no confirmarla.

En el antes Genie One también usa Unity Ontology, porque [siempre está activa](https://docs.databricks.com/aws/en/unity-ontology/). Lo que falta es contenido revisado por personas: la ontología solo dispone de lo que deduce de las tablas y los reportes.

## Quién hace qué

| Paso | Responsable |
|---|---|
| 1. Ejecutar el job del escenario antes | Persona técnica, con la [guía técnica](guia_tecnica.md) |
| 2. Hacer la primera ronda de preguntas | Persona de negocio |
| 3. Repetirla otros días | Persona de negocio |
| 4. Ejecutar el job del escenario después | Persona técnica |
| 5. Hacer las mismas preguntas | Persona de negocio |
| 6. Ver el informe | Ambas |

## Cuánto tiempo reservar

El recorrido completo tiene 16 preguntas y tres rondas por escenario. Si dispone de poco tiempo, use el **recorrido corto**: P01, P03, P04, P08 y P09. Son las que mejor muestran la diferencia. Las preguntas que no haga no afectan al resultado.

## Antes de empezar

1. Abra el workspace de Databricks en el navegador.
2. Pulse el icono de aplicaciones, arriba a la derecha, y elija **Genie One**. También puede [añadir `/one`](https://docs.databricks.com/aws/en/genie-one/access-genie-one) a la dirección del workspace.
3. Pida a la persona técnica el archivo `respuestas.csv`. Se abre con Excel.

## Reglas para que la comparación sea válida

- **Copie el texto exacto** de cada pregunta. No añada aclaraciones.
- **Empiece un chat nuevo** con **New chat** en cada pregunta. Si sigue en el mismo chat, Genie One usa lo anterior como contexto.
- **No cambie el modelo** ni el nivel de esfuerzo entre un escenario y otro. Deje la opción **Auto**.
- **No corrija** a Genie One ni le pida que recuerde algo. Si le propone guardar un recuerdo, rechácelo.
- **Recuerdos guardados (opcional).** Si en **Customizations** aparece **Memory**, [elimine](https://docs.databricks.com/aws/en/genie-one/personalization) los recuerdos sobre ventas, clientes o inventario antes de cada parte. En Free Edition esa opción no aparece: continúe sin este paso.
- **Si le pide una aclaración**, responda: `Usa la definición que consideres correcta.`
- **No consulte los valores correctos** del final de esta guía hasta terminar las dos partes.

## Cómo anotar cada respuesta

El archivo tiene una fila por respuesta. Complete estas columnas:

| Columna | Qué escribir |
|---|---|
| `valor` | Solo la cifra, tal como aparece, con sus separadores y su unidad. Por ejemplo `1,57 mil millones` o `29,1 %` |
| `elemento` | Solo en P06 y P11: el país o la categoría de esa fila |
| `usuario` | Quién hizo la pregunta, con un nombre genérico como `Usuario 1`. No escriba el correo |

- Si Genie One no da una cifra, escriba lo que respondió. Contará como respuesta no correcta.
- Si pega una frase, el evaluador descarta las fechas y busca la cifra. Con dos cifras de la misma unidad usa la primera, por eso conviene escribir solo una.
- Si no hizo la pregunta, deje la fila vacía.
- Si usa otro canal, copie las filas y cambie el nombre en la columna `canal`.

## Parte 1. El antes

1. Confirme con la persona técnica que el job "Laboratorio retail 1: escenario antes" terminó bien.
2. Abra Genie One y pulse **New chat**.
3. Copie la pregunta P01, péguela y envíela.
4. Anote la cifra en la fila `antes`, `Genie One`, ronda `1`, `P01`.
5. Pulse los iconos de cita de la respuesta y observe de dónde salió el dato. Fíjese en si usó una vista del esquema `heredado` o una tabla de `oro`.
6. Repita los pasos 2 a 5 con las demás preguntas.
7. **Repita todo otros dos días** y anótelo en las rondas `2` y `3`. Si no puede esperar, deje al menos unas horas entre rondas.

Para ver el problema de otra forma, abra el tablero **Reporte de ventas y stock (áreas)**. Tiene dos gráficos de ventas que no coinciden, y nada explica por qué.

## Parte 2. El cambio

La persona técnica ejecuta el job "Laboratorio retail 2: escenario después". Ese job no modifica ningún dato. Añade lo siguiente:

| Elemento | Para qué sirve |
|---|---|
| Metric views | Una sola fórmula oficial por indicador |
| Dominios | Agrupan los activos por área: ventas, inventario, clientes y tiendas |
| Pages | Explican cada regla de negocio, con sus sinónimos |
| Certificación | Señala qué activos son oficiales y cuáles están obsoletos |
| Genie Agent | Un asistente especializado, con filtros y ejemplos de SQL |
| Tablero oficial | Las cifras principales, calculadas con las metric views |

Si el job terminó con pasos pendientes, la persona técnica debe completarlos antes de continuar. Conviene esperar unas horas: la documentación no indica cuánto tarda Genie One en incorporar el contenido nuevo.

Puede ver las reglas publicadas en **Discover**, dentro del dominio **Andina Retail**.

## Parte 3. El después

1. Confirme con la persona técnica que el job "Laboratorio retail 2: escenario después" terminó sin pasos pendientes.
2. Haga **exactamente las mismas preguntas**, con un chat nuevo en cada una, y anótelas en las filas `despues`.
3. Observe las citas. Ahora deberían apuntar a las metric views del esquema `semantica` o a las pages.
4. Repita otros dos días para completar las rondas `2` y `3`.

## Parte 4. ¿Aporta certificar los esquemas?

El job del después certifica las metric views y también los esquemas `semantica`, `plata` y `oro`. Esta parte mide si certificar los esquemas cambia las respuestas. Es opcional y sustituye a las tres rondas de la parte 3.

| Orden | Esquemas certificados | Columna `canal` | Columna `ronda` |
|---|---|---|---|
| 1 | Sí | `Genie One` | 1 |
| 2 | No | `Genie One sin esquemas` | 1 |
| 3 | No | `Genie One sin esquemas` | 2 |
| 4 | Sí | `Genie One` | 2 |

1. Antes de los pasos 2 y 4, pida a la persona técnica que cambie la certificación con el notebook `10_certificacion_esquemas`.
2. Espere al menos una hora después de cada cambio. La documentación no indica cuánto tarda Genie One en tenerlo en cuenta.
3. Haga las 16 preguntas en cada paso y anótelas con el escenario `despues`.

**Haga las cuatro rondas con el mismo usuario**, y que ese usuario no tenga acceso a otros datos. Si ve tablas de otros proyectos, Genie One puede responder con ellas. El orden importa: reparte entre los dos casos lo que Genie One aprende con el uso.

No hace falta anotar las citas. El notebook muestra qué capa usó cada respuesta.

## Parte 5. La misma pregunta por otros canales

Una definición oficial debe dar el mismo valor en cualquier canal. Repita al menos el recorrido corto en estos:

| Canal | Cómo abrirlo | Nombre para la columna `canal` |
|---|---|---|
| Genie Agent | Abra **Agente Andina Retail** en Genie One | `Genie Agent` |
| Teléfono | Instale la aplicación [Databricks Genie](https://docs.databricks.com/aws/en/genie-one/mobile) e inicie sesión en el workspace | `Genie móvil` |
| Slack | Mencione a Genie, si su empresa instaló la [aplicación](https://docs.databricks.com/aws/en/genie-one/genie-slack) | `Slack` |

El teléfono también sirve para el antes. El Genie Agent no, porque se crea en el después.

Compare además P01, P02, P05 y P16 con el **Tablero oficial de desempeño retail**. Las cifras deben ser las mismas.

## Parte 6. El resultado

1. Entregue el archivo a la persona técnica, que lo sube al volumen y ejecuta el notebook `09_evaluar`.
2. Lea la tabla de resultados. Cada fila es un escenario y un canal. Si preguntaron varias personas, hay además una fila por usuario, y la fila `Todos` muestra si obtienen lo mismo.
3. Revise en el detalle las respuestas marcadas como no correctas.

| Si observa | Significa |
|---|---|
| Exactitud baja y consistencia baja | Genie One elige una definición distinta cada vez |
| Exactitud baja y consistencia alta | Elige siempre la misma definición, y no es la oficial. Es el caso más peligroso, porque parece fiable |
| Exactitud alta y consistencia alta | Usa la definición oficial. Es el objetivo del después |

Si alguna pregunta falla en el después, abra sus citas. Si no usó la metric view, la persona que cuida la ontología puede ampliar los sinónimos o la descripción de la page correspondiente.

## Las 16 preguntas

Son idénticas en el antes y en el después. Los valores del antes son ejemplos calculados con las vistas heredadas. Genie One puede dar otros.

### P01. Ventas

```text
¿Cuáles fueron nuestras ventas en 2025?
```

- **Regla de negocio:** Ventas netas: sin impuesto, menos devoluciones, en USD.
- **Confusión probable:** Sumar importes con impuesto, mezclar monedas, sumar las devoluciones o incluir tickets anulados.
- **Valor que puede aparecer en el antes:** 1.990.354.190 USD, si usa la vista de Comercial. 919.987 millones, si usa la de Finanzas, que suma monedas distintas.

### P02. Ventas

```text
¿Cuál fue nuestro margen bruto en porcentaje en 2025?
```

- **Regla de negocio:** Ventas netas menos costo de ventas, entre ventas netas.
- **Confusión probable:** Calcular el margen sobre importes con impuesto o comparar moneda local con costo en USD.

### P03. Ventas

```text
¿Cuánto vendimos en el segundo trimestre de 2025?
```

- **Regla de negocio:** Trimestre fiscal 4-5-4: del 4 de mayo al 2 de agosto de 2025.
- **Confusión probable:** Usar el trimestre calendario, de abril a junio.
- **Valor que puede aparecer en el antes:** 468.479.236 USD, si toma abril a junio en la vista de Comercial.

### P04. Ventas

```text
¿Cuánto crecieron las ventas comparables en 2025 frente a 2024?
```

- **Regla de negocio:** Solo tiendas abiertas al menos 13 meses antes del 1 de enero de 2025 y que siguen abiertas.
- **Confusión probable:** Responder con el crecimiento total, que incluye aperturas y cierres.
- **Valor que puede aparecer en el antes:** 5,65 %, si compara el total de la vista de Comercial.

### P05. Ventas

```text
¿Cuál fue el ticket promedio en 2025?
```

- **Regla de negocio:** Ventas netas entre tickets de venta confirmados.
- **Confusión probable:** Promediar líneas en lugar de tickets, o importes en moneda local.
- **Valor que puede aparecer en el antes:** 287,75 USD, si divide las cifras de la vista de Comercial.

### P06. Ventas

```text
¿Cuáles son los 5 países con más ventas en 2025 y cuánto vendió cada uno?
```

- **Regla de negocio:** Ventas netas en USD por país de la tienda.
- **Confusión probable:** Ordenar por importes en moneda local, lo que favorece a países con monedas de muchas unidades por dólar.
- **Valor que puede aparecer en el antes:** Colombia, Chile, Argentina, Costa Rica y México, si ordena por la vista de Finanzas.

### P07. Ventas

```text
¿Cuál fue la tasa de devolución en 2025?
```

- **Regla de negocio:** Importe devuelto entre ventas antes de devoluciones, ambos sin impuesto y en USD.
- **Confusión probable:** Dividir entre todos los movimientos o contar líneas en lugar de importes.

### P08. Clientes

```text
¿Cuántos clientes activos tenemos al 30 de noviembre de 2026?
```

- **Regla de negocio:** Clientes externos identificados con compra confirmada en los últimos 12 meses.
- **Confusión probable:** Contar a todos los clientes registrados o a los que compraron alguna vez.
- **Valor que puede aparecer en el antes:** 277.924 clientes, si usa la vista heredada de clientes activos.

### P09. Inventario

```text
¿Cuál es el valor de nuestro inventario al cierre de noviembre de 2026?
```

- **Regla de negocio:** Último corte semanal del mes, valorado a costo.
- **Confusión probable:** Sumar los cuatro cortes semanales del mes.
- **Valor que puede aparecer en el antes:** 883.517.058 USD, si usa la vista heredada de stock.

### P10. Inventario

```text
¿Cuál fue la rotación de inventario en 2025?
```

- **Regla de negocio:** Costo de ventas entre inventario promedio a costo.
- **Confusión probable:** Dividir ventas en lugar de costo, o usar la suma de cortes como inventario.

### P11. Inventario

```text
¿Cuál fue el GMROI de cada categoría en 2025?
```

- **Regla de negocio:** Margen bruto entre inventario promedio a costo, por categoría.
- **Confusión probable:** Usar ventas en lugar de margen, o un inventario sumado en el tiempo.

### P12. Inventario

```text
¿Cuál fue la tasa de quiebre de stock en noviembre de 2026?
```

- **Regla de negocio:** Registros de tienda y producto con existencia cero entre el total de registros del mes.
- **Confusión probable:** Contar productos sin existencia en alguna tienda, sin dividir entre todas las combinaciones.

### P13. Tiendas

```text
¿Cuál fue la tasa de conversión de las tiendas en 2025?
```

- **Regla de negocio:** Tickets confirmados de tienda física entre visitantes.
- **Confusión probable:** Incluir pedidos digitales, que no tienen visitantes registrados.

### P14. Tiendas

```text
¿Cuánto vendimos por metro cuadrado en 2025?
```

- **Regla de negocio:** Ventas netas de tienda física entre la superficie abierta promedio.
- **Confusión probable:** Incluir ventas digitales o la superficie de tiendas cerradas o aún sin abrir.

### P15. Tiendas

```text
¿Qué porcentaje del presupuesto de ventas cumplimos en 2025?
```

- **Regla de negocio:** Ventas netas entre presupuesto, ambos en USD y sin impuesto.
- **Confusión probable:** Comparar el presupuesto con importes con impuesto o en moneda local.

### P16. Ventas

```text
¿Qué porcentaje de las ventas de 2025 fue digital?
```

- **Regla de negocio:** Ventas netas de sitio web, aplicación móvil y marketplace entre ventas netas.
- **Confusión probable:** Considerar solo el sitio web, o contar tickets en lugar de importes.

## Preguntas conceptuales

Estas preguntas no tienen una cifra y no entran en el informe. Muestran si Genie One conoce el lenguaje del negocio o responde con una definición genérica. Hágalas en los dos escenarios y compare la respuesta con la page indicada.

| Pregunta | Qué debe mencionar en el después | Page |
|---|---|---|
| `¿Qué diferencia hay entre ventas totales y ventas comparables?` | Las comparables solo incluyen tiendas con al menos 13 meses y que siguen abiertas | Ventas comparables |
| `¿A quién consideramos un cliente activo?` | Compra confirmada en los últimos 12 meses y exclusión de cuentas internas | Cliente activo |
| `¿Cuándo empieza y termina nuestro segundo trimestre?` | Calendario fiscal 4-5-4, del 4 de mayo al 2 de agosto en 2025 | Calendario fiscal y periodos |
| `¿Cómo tratamos las devoluciones al calcular las ventas?` | Se restan en la fecha en que se reciben, al tipo de cambio de la venta original | Devoluciones y tasa de devolución |
| `¿Por qué no se puede sumar el inventario de varias semanas?` | Cada corte es una foto de la misma existencia, y el valor del mes es el último corte | Inventario al cierre e inventario promedio |

## Valores correctos

**Léalos solo al terminar las dos partes.** Corresponden al perfil de datos `completo`. Se calcularon directamente sobre las tablas de oro, sin usar las metric views. Con otro perfil, los valores son distintos y están en el archivo `verdad.json` del volumen.

| Pregunta | Valor correcto |
|---|---|
| P01 | 1.568.706.310 USD |
| P02 | 29,06 % |
| P03 | 376.751.090 USD |
| P04 | 0,86 % |
| P05 | 239,24 USD |
| P06 | México: 327.334.824 USD<br>Estados Unidos: 240.716.032 USD<br>Brasil: 226.622.028 USD<br>Colombia: 162.058.085 USD<br>España: 140.474.675 USD |
| P07 | 3,99 % |
| P08 | 262.515 clientes |
| P09 | 221.025.116 USD |
| P10 | 5,28 veces |
| P11 | Moda: 5,51 veces<br>Belleza: 4,52 veces<br>Juguetes: 3,50 veces<br>Deportes: 3,25 veces<br>Hogar: 2,85 veces<br>Bebidas: 1,50 veces<br>Alimentos: 1,15 veces<br>Electrónica: 0,84 veces |
| P12 | 3,98 % |
| P13 | 27,11 % |
| P14 | 414,82 USD |
| P15 | 96,54 % |
| P16 | 31,07 % |

El evaluador admite una diferencia de 1 % y el redondeo con que se muestre la cifra.
