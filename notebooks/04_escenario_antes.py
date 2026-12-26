# Databricks notebook source
# MAGIC %md
# MAGIC # 04. Escenario antes
# MAGIC Crea las vistas de cada área y el tablero heredado. Al terminar, la persona de negocio puede hacer la primera
# MAGIC ronda de preguntas en Genie One con la guía `docs/guia_negocio.md`.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from databricks.sdk import WorkspaceClient
from lab_retail import entorno, heredado, tableros
from lab_retail.api import Api

lab = entorno.iniciar(dbutils)
dbutils.widgets.text("warehouse_id", "", "SQL warehouse (vacío: el primero)")
w = WorkspaceClient()
warehouse = entorno.elegir_warehouse(w, dbutils.widgets.get("warehouse_id"))

# COMMAND ----------

heredado.crear_vistas(spark, lab)
identificador = tableros.publicar(Api(w), tableros.NOMBRE_HEREDADO, tableros.heredado(lab), warehouse)
print(f"Tablero heredado: {w.config.host}/dashboardsv3/{identificador}/published")
