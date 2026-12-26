# Databricks notebook source
# MAGIC %md
# MAGIC # 05. Capa semántica
# MAGIC Primer paso del escenario después. Crea las metric views y las funciones oficiales, y documenta las tablas de oro.
# MAGIC No modifica ningún dato.
# MAGIC
# MAGIC **Antes de ejecutar**, termine de registrar las respuestas del escenario antes en Genie One.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from lab_retail import entorno, semantica

lab = entorno.iniciar(dbutils)
semantica.crear(spark, lab)

# COMMAND ----------

for nombre, definicion in semantica.metric_views(lab).items():
    print(f"{lab.tabla('semantica', nombre)}: {len(definicion['measures'])} medidas")
