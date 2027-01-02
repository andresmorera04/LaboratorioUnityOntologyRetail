# Databricks notebook source
# MAGIC %md
# MAGIC # Ejecutar el laboratorio
# MAGIC Punto de entrada para la persona que opera el laboratorio. Crea o actualiza los tres jobs y, si se le pide, inicia uno.
# MAGIC
# MAGIC | Acción | Cuándo usarla |
# MAGIC |---|---|
# MAGIC | `solo crear los jobs` | Para revisarlos antes de ejecutarlos |
# MAGIC | `ejecutar el escenario antes` | Primero. Carga los datos y crea las vistas heredadas |
# MAGIC | `ejecutar el escenario después` | Solo cuando la primera ronda de preguntas ya esté registrada |
# MAGIC | `exportar la ontología` | Después del escenario después y de las rondas de preguntas. Solo lee la ontología y guarda archivos |

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from databricks.sdk import WorkspaceClient
from lab_retail import entorno, orquestacion
from lab_retail.api import Api

ACCIONES = {
    "solo crear los jobs": None,
    "ejecutar el escenario antes": orquestacion.ANTES,
    "ejecutar el escenario después": orquestacion.DESPUES,
    "exportar la ontología": orquestacion.EXPORTAR,
}
lab = entorno.iniciar(dbutils)
dbutils.widgets.text("warehouse_id", "", "SQL warehouse (vacío: el primero)")
dbutils.widgets.dropdown("accion", "solo crear los jobs", list(ACCIONES), "Acción")

# COMMAND ----------

w = WorkspaceClient()
api = Api(w)
jobs = orquestacion.publicar(api, lab, os.path.abspath("."), dbutils.widgets.get("warehouse_id").strip())
for nombre, identificador in jobs.items():
    print(f"{nombre}: {w.config.host}/jobs/{identificador}")

elegido = ACCIONES[dbutils.widgets.get("accion")]
if elegido:
    ejecucion = orquestacion.ejecutar(api, jobs[elegido])
    print(f"\nEjecución iniciada: {w.config.host}/jobs/{jobs[elegido]}/runs/{ejecucion}")
