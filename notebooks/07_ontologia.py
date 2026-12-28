# Databricks notebook source
# MAGIC %md
# MAGIC # 07. Dominios, pages y certificación
# MAGIC Publica en Unity Ontology el contenido de la carpeta `ontologia/`, asigna a cada activo de `plata`, `oro` y `semantica`
# MAGIC la etiqueta de sus dominios y certifica esos tres esquemas y los activos oficiales. Al final lee el catálogo y nombra lo
# MAGIC que falte.
# MAGIC
# MAGIC Si el workspace no permite algún paso por API, el notebook lo lista al final con las instrucciones para completarlo
# MAGIC desde la interfaz.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from databricks.sdk import WorkspaceClient
from lab_retail import agente, entorno, ontologia, tableros
from lab_retail.api import Api

lab = entorno.iniciar(dbutils)
w = WorkspaceClient()
api = Api(w)
metastore = spark.sql("SELECT current_metastore()").first()[0].split(":")[-1]

# COMMAND ----------

resultado = ontologia.publicar(api, lab, metastore)
ontologia.certificar(
    api, lab, resultado, tableros.buscar(api, tableros.NOMBRE_OFICIAL), agente.buscar(api)
)
print(f"Dominios publicados: {len(resultado.dominios)}. Pages publicadas: {len(resultado.paginas)}.")
print(f"Activos con etiqueta de dominio: {len(resultado.etiquetas)}.")
for activo, etiquetas in sorted(resultado.etiquetas.items()):
    print(f"- {activo}: {', '.join(etiquetas)}")

# COMMAND ----------

faltantes = ontologia.comprobar(api, lab, resultado)
if faltantes:
    print("El catálogo no muestra todavía:")
    for falta in faltantes:
        print(f"- {falta}")
else:
    print("Comprobado en el catálogo: no falta ningún dominio ni certificación.")

# COMMAND ----------

if resultado.pendientes:
    ruta = f"{lab.ruta_archivos}/pages_para_importar.md"
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(ontologia.documento_para_importar(lab))
    print("Pasos que debe completar una persona:")
    for paso in resultado.pendientes:
        print(f"- {paso}")
    print(
        "\nCómo completarlos en Discover, pestaña Ontology:\n"
        "1. Pulse Create para crear y publicar el dominio Andina Retail y sus subdominios.\n"
        f"2. Descargue {ruta} y cárguelo con Import knowledge.\n"
        "3. Revise los borradores de pages y publíquelos.\n"
        "4. En cada activo oficial y en los esquemas semantica, plata y oro, use Assign certification.\n"
        "5. En cada dominio, use Add to Domain para añadir los activos de la lista que falten."
    )
else:
    print("No quedó ningún paso pendiente.")
