# Databricks notebook source
# MAGIC %md
# MAGIC # 03. Capa oro y controles de calidad
# MAGIC Publica el modelo dimensional que usan los dos escenarios y detiene la ejecución si un control falla.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from lab_retail import calidad, entorno, oro

lab = entorno.iniciar(dbutils)
oro.cargar(spark, lab)
calidad.validar(spark, lab)
