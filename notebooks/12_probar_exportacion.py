# Databricks notebook source
# MAGIC %md
# MAGIC # 12. Probar la exportación
# MAGIC Ejecuta con `pytest`, dentro de Databricks, las pruebas de la exportación. Requiere el escenario después publicado.
# MAGIC
# MAGIC | Nivel | Qué comprueba |
# MAGIC |---|---|
# MAGIC | Unitarias, funcionales y de aceptación | Las mismas pruebas que en local, con un workspace simulado |
# MAGIC | Ontología publicada | El archivo OWL 2 frente a las tablas, llaves, metric views y pages reales de este workspace |
# MAGIC
# MAGIC No crea ni modifica nada en el catálogo ni en la ontología: los archivos de prueba son temporales. Si algo falla, el
# MAGIC notebook termina con error y nombra la prueba.

# COMMAND ----------

# MAGIC %pip install -q rdflib==7.6.0 pyparsing==3.3.2 pytest==9.2.0

# COMMAND ----------

# Se reinicia Python para usar las versiones recién instaladas.
dbutils.library.restartPython()

# COMMAND ----------

import os
import sys

raiz = os.path.abspath("..")
sys.path[:0] = [raiz, os.path.join(raiz, "src")]

from lab_retail import entorno
from tests_databricks import ejecucion

lab = entorno.iniciar(dbutils)

# COMMAND ----------

cantidades = ejecucion.ejecutar(raiz, lab.catalogo)
resumen = ", ".join(f"{nivel}: {cantidad}" for nivel, cantidad in cantidades.items())
dbutils.notebook.exit(f"{sum(cantidades.values())} pruebas correctas. {resumen}.")
