# Databricks notebook source
# MAGIC %md
# MAGIC # 08. Validar el escenario después
# MAGIC Calcula la verdad de referencia directamente sobre oro, sin usar las metric views, y comprueba que las consultas
# MAGIC oficiales den lo mismo. Guarda la referencia en un archivo del volumen, no en una tabla, para que Genie One no la
# MAGIC encuentre como dato.

# COMMAND ----------

import json
import os
import sys

sys.path.append(os.path.abspath("../src"))

from lab_retail import entorno, referencia

lab = entorno.iniciar(dbutils)
verdad = referencia.calcular(spark, lab)
with open(f"{lab.ruta_archivos}/verdad.json", "w", encoding="utf-8") as archivo:
    json.dump(verdad, archivo, ensure_ascii=False, indent=2)

# COMMAND ----------

distintas = referencia.diferencias(verdad, referencia.oficial(spark, lab))
if distintas:
    raise RuntimeError("La capa semántica no coincide con la referencia:\n" + "\n".join(distintas))
print(f"Las {len(verdad)} preguntas coinciden con la referencia.")
