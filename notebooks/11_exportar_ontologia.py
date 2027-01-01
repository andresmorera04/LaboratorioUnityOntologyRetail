# Databricks notebook source
# MAGIC %md
# MAGIC # 11. Exportar la ontología
# MAGIC Lee de Unity Ontology la ontología publicada y la guarda en OWL 2, para usarla fuera de Databricks.
# MAGIC
# MAGIC | Archivo | Contenido |
# MAGIC |---|---|
# MAGIC | `ontologia_retail.owl` | OWL 2 en RDF/XML, la escritura que admiten todas las herramientas de OWL 2 |
# MAGIC | `ontologia_retail.ttl` | La misma ontología en Turtle, más fácil de leer |
# MAGIC
# MAGIC No modifica la ontología ni los datos. Ejecútelo después del escenario después y de las rondas de preguntas.
# MAGIC
# MAGIC **Límite de OWL 2:** conserva la fórmula de cada indicador como texto, pero no la calcula.

# COMMAND ----------

# MAGIC %pip install -q rdflib==7.6.0 pyparsing==3.3.2

# COMMAND ----------

# Databricks trae un pyparsing anterior, que no sirve para SPARQL. Se reinicia Python para usar el recién instalado.
dbutils.library.restartPython()

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

from databricks.sdk import WorkspaceClient
from lab_retail import entorno
from lab_retail.api import Api
from lab_retail.exportacion import owl, proceso

lab = entorno.iniciar(dbutils)
dbutils.widgets.text("base", owl.BASE, "Base de los identificadores")

# COMMAND ----------

spark.sql(f"CREATE VOLUME IF NOT EXISTS {lab.tabla('semantica', proceso.VOLUMEN)}")
resultado = proceso.exportar(
    Api(WorkspaceClient()),
    lambda sentencia: [fila.asDict() for fila in spark.sql(sentencia).collect()],
    lab,
    proceso.ruta_volumen(lab),
    dbutils.widgets.get("base").strip(),
)
print("Exportación comprobada: los archivos conservan todo lo publicado.\n")
for elemento, cantidad in resultado.cantidades.items():
    print(f"- {elemento}: {cantidad}")
for aviso in resultado.avisos:
    print(f"Aviso: {aviso}")
print("\nArchivos:")
for archivo in resultado.archivos:
    print(f"- {archivo} ({archivo.stat().st_size / 1024:.0f} KB)")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Consultar la ontología sin Databricks
# MAGIC Estas respuestas salen solo del archivo `.ttl`, con SPARQL, el lenguaje estándar para consultar RDF. Cualquier
# MAGIC herramienta que lea OWL 2 puede obtener lo mismo.

# COMMAND ----------

contenido = next(a for a in resultado.archivos if a.suffix == ".ttl").read_text(encoding="utf-8")
for termino in ("ingresos", "vueltas de inventario", "compradores"):
    respuesta = owl.preguntar(contenido, termino, dbutils.widgets.get("base").strip())
    print(f"¿Qué significa '{termino}'?")
    for concepto in {c["nombre"]: c for c in respuesta["concepto"]}.values():
        print(f"  Concepto: {concepto['nombre']}. {concepto['definicion']}")
    for indicador in respuesta["indicador"]:
        print(f"  Indicador: {indicador['nombre']}, en {indicador['activo']}")
        print(f"    Fórmula: {indicador['formula']}")
