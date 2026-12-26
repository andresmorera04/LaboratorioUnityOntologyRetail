# Databricks notebook source
# MAGIC %md
# MAGIC # 06. Genie Agent y tablero oficial
# MAGIC Crea o actualiza el Genie Agent, con sus snippets de SQL y su benchmark, y publica el tablero sobre las metric views.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from databricks.sdk import WorkspaceClient
from lab_retail import agente, entorno, tableros
from lab_retail.api import Api

lab = entorno.iniciar(dbutils)
dbutils.widgets.text("warehouse_id", "", "SQL warehouse (vacío: el primero)")
w = WorkspaceClient()
api = Api(w)
warehouse = entorno.elegir_warehouse(w, dbutils.widgets.get("warehouse_id"))

# COMMAND ----------

id_agente = agente.publicar(api, lab, warehouse)
id_tablero = tableros.publicar(api, tableros.NOMBRE_OFICIAL, tableros.oficial(lab), warehouse)
print(f"Genie Agent: {w.config.host}/genie/rooms/{id_agente}")
print(f"Tablero oficial: {w.config.host}/dashboardsv3/{id_tablero}/published")
