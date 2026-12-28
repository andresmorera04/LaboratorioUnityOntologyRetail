# Databricks notebook source
# MAGIC %md
# MAGIC # 00. Preparar el laboratorio
# MAGIC Crea el catálogo, los esquemas y el volumen, y revisa si el workspace permite automatizar dominios y pages.
# MAGIC
# MAGIC | Parámetro | Uso |
# MAGIC |---|---|
# MAGIC | `catalogo` | Catálogo de Unity Catalog donde vive el laboratorio |
# MAGIC | `perfil` | `completo` (60 millones de líneas), `medio` (12 millones) o `demo` (1,2 millones) |

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from lab_retail import entorno

lab = entorno.iniciar(dbutils)
entorno.preparar(spark, lab)
entorno.exigir_sin_contexto(spark, lab)
print(f"Catálogo listo: {lab.catalogo}. Perfil: {lab.perfil}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Comprobación de acceso
# MAGIC Solo consulta. Si alguna API no responde, el escenario después entregará los pasos para hacerlo desde la interfaz.

# COMMAND ----------

from databricks.sdk import WorkspaceClient

w = WorkspaceClient()
print("SQL warehouse:", entorno.elegir_warehouse(w))
for nombre, ruta in {"Dominios": "/api/2.0/domains", "Pages": "/api/2.0/knowledge/pages"}.items():
    try:
        w.api_client.do("GET", ruta, query={"page_size": 1})
        print(f"{nombre}: la API está disponible")
    except Exception as error:
        print(f"{nombre}: la API no está disponible ({type(error).__name__}: {error})")
