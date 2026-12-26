# Databricks notebook source
# MAGIC %md
# MAGIC # 01. Capa bronce
# MAGIC Genera los datos simulados. Los hechos se cargan por mes: si el cómputo se detiene por cuota, vuelva a ejecutar
# MAGIC este notebook y continuará donde quedó.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from lab_retail import bronce, entorno

lab = entorno.iniciar(dbutils)
dbutils.widgets.dropdown("parte", "todo", ["todo", "maestros", "ventas", "operacion"], "Parte a cargar")
parte = dbutils.widgets.get("parte")

# COMMAND ----------

if parte in ("todo", "maestros"):
    bronce.cargar_maestros(spark, lab)

# COMMAND ----------

if parte in ("todo", "ventas"):
    bronce.cargar_ventas(spark, lab)

# COMMAND ----------

if parte in ("todo", "operacion"):
    bronce.cargar_operacion(spark, lab)
