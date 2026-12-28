# Databricks notebook source
# MAGIC %md
# MAGIC # 99. Restablecer el laboratorio
# MAGIC
# MAGIC | Alcance | Qué elimina |
# MAGIC |---|---|
# MAGIC | `solo el después` | Dominios, pages, Genie Agent, tablero oficial, capa semántica, comentarios y llaves de oro, y certificación de esquemas. Conserva los datos |
# MAGIC | `todo` | Lo anterior y, además, los datos, el tablero heredado, los jobs y el catálogo |
# MAGIC
# MAGIC Para continuar, escriba el nombre del catálogo en `confirmar`. **Esta acción no se puede deshacer.**
# MAGIC
# MAGIC Lo que Genie One aprendió de las consultas anteriores no se puede borrar desde aquí. Para repetir el escenario antes
# MAGIC sin esa influencia, use un workspace nuevo.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from databricks.sdk import WorkspaceClient
from lab_retail import entorno, restablecer
from lab_retail.api import Api

lab = entorno.iniciar(dbutils)
dbutils.widgets.dropdown("alcance", "solo el después", ["solo el después", "todo"], "Alcance")
dbutils.widgets.text("confirmar", "", "Escriba el nombre del catálogo")

# COMMAND ----------

if dbutils.widgets.get("confirmar").strip() != lab.catalogo:
    raise ValueError(f"No se eliminó nada. Escriba '{lab.catalogo}' en el parámetro 'confirmar' para continuar.")

retirar = restablecer.retirar_todo if dbutils.widgets.get("alcance") == "todo" else restablecer.retirar_despues
pendientes = retirar(spark, Api(WorkspaceClient()), lab)
print("Pasos que no se pudieron completar:" if pendientes else "Listo. No quedó nada pendiente.")
for paso in pendientes:
    print(f"- {paso}")
