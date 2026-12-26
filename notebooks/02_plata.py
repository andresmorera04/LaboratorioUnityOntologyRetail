# Databricks notebook source
# MAGIC %md
# MAGIC # 02. Capa plata
# MAGIC Une los canales de venta, elimina los reenvíos duplicados y normaliza códigos. Se puede reanudar.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from lab_retail import entorno, plata

lab = entorno.iniciar(dbutils)
plata.cargar(spark, lab)
