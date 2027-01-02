# Databricks notebook source
# MAGIC %md
# MAGIC # 09. Evaluar las respuestas de Genie One
# MAGIC 1. La primera ejecución crea `respuestas.csv` en el volumen del laboratorio. Descárguelo.
# MAGIC 2. Complete la columna `valor` con lo que mostró Genie One, tal como aparece. En P06 y P11 indique además el país o la
# MAGIC    categoría en `elemento`. Si no hubo una cifra, escriba lo que respondió. Deje vacío solo lo que no preguntó.
# MAGIC 3. Súbalo al mismo volumen con el mismo nombre y vuelva a ejecutar.

# COMMAND ----------

import json
import os
import sys

sys.path.append(os.path.abspath("../src"))

from lab_retail import entorno, evaluacion

lab = entorno.iniciar(dbutils)
ruta = f"{lab.ruta_archivos}/respuestas.csv"
if not os.path.exists(ruta):
    with open(ruta, "w", encoding="utf-8-sig") as archivo:
        archivo.write(evaluacion.plantilla())
    dbutils.notebook.exit(f"Se creó la plantilla en {ruta}. Complétela, súbala y vuelva a ejecutar.")

ruta_verdad = f"{lab.ruta_archivos}/verdad.json"
if not os.path.exists(ruta_verdad):
    raise RuntimeError("Falta la verdad de referencia. Ejecute antes el job del escenario después.")
with open(ruta_verdad, encoding="utf-8") as archivo:
    verdad = json.load(archivo)

respuestas = evaluacion.leer_archivo(ruta)
if not respuestas:
    dbutils.notebook.exit("El archivo todavía no tiene respuestas en la columna 'valor'.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Resultado
# MAGIC - **Exactitud**: respuestas correctas entre respuestas registradas.
# MAGIC - **Consistencia**: preguntas que dieron siempre el mismo valor, entre las que se hicieron más de una vez.
# MAGIC - **Usuario**: la fila `Todos` compara a todas las personas. Si preguntó más de una, cada una tiene además su fila.

# COMMAND ----------

NOMBRES = {"antes": "Antes", "despues": "Después"}
filas = [
    (
        NOMBRES[i.escenario], i.canal, i.usuario, i.respuestas, f"{i.exactitud:.0%}", i.preguntas_repetidas,
        "Sin repeticiones" if i.consistencia is None else f"{i.consistencia:.0%}",
    )
    for i in evaluacion.evaluar(respuestas, verdad)
]
columnas = (
    "`Escenario` string, `Canal` string, `Usuario` string, `Respuestas` int, `Exactitud` string, "
    "`Preguntas repetidas` int, `Consistencia` string"
)
display(spark.createDataFrame(filas, columnas))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Detalle por respuesta

# COMMAND ----------

display(spark.createDataFrame(evaluacion.detalle(respuestas, verdad)))
