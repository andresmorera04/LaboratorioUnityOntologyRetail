# Databricks notebook source
# MAGIC %md
# MAGIC # 10. Aporte de certificar los esquemas
# MAGIC
# MAGIC | Acción | Qué hace |
# MAGIC |---|---|
# MAGIC | `comparar` | Muestra las capas que usó Genie One y los aciertos, con y sin esquemas certificados. No modifica nada |
# MAGIC | `certificar` | Certifica los esquemas `semantica`, `plata` y `oro` |
# MAGIC | `quitar` | Les quita la certificación. No toca las metric views ni los demás activos |
# MAGIC
# MAGIC El orden de las rondas está en la parte 4 de `docs/guia_negocio.md`.

# COMMAND ----------

import json
import os
import sys

sys.path.append(os.path.abspath("../src"))

from databricks.sdk import WorkspaceClient
from lab_retail import certificacion, entorno, evaluacion, ontologia
from lab_retail.api import Api

lab = entorno.iniciar(dbutils)
dbutils.widgets.dropdown("accion", "comparar", ["comparar", "certificar", "quitar"], "Acción")
accion = dbutils.widgets.get("accion")
if accion != "comparar":
    ontologia.certificar_esquemas(Api(WorkspaceClient()), lab, certificado=accion == "certificar")
    dbutils.notebook.exit(
        f"Listo: esquemas {'certificados' if accion == 'certificar' else 'sin certificar'}. "
        "Espere al menos una hora antes de la siguiente ronda."
    )

# COMMAND ----------

# MAGIC %md
# MAGIC ## Capas que usó Genie One
# MAGIC Cada fila cuenta preguntas. Una pregunta puede usar varias capas. **Solo datos ajenos** son respuestas que no leyeron
# MAGIC ninguna tabla del laboratorio. Incluye todo lo que se preguntó a Genie One en el workspace desde que empezó el laboratorio.

# COMMAND ----------

try:
    desde = spark.sql(
        f"SELECT CAST(MIN(created) AS DATE) FROM {lab.catalogo}.information_schema.schemata WHERE schema_name = 'oro'"
    ).first()[0]
    inicio = spark.sql(certificacion.consulta_inicio_despues(lab)).first()
    cambios = [
        certificacion.Cambio(f[0], f[1], certificacion.queda_certificado(f[2], f[3]))
        for f in spark.sql(certificacion.consulta_cambios(lab, desde)).collect()
    ]
    usos = certificacion.usos(
        [tuple(f) for f in spark.sql(certificacion.consulta_preguntas(desde)).collect()],
        [tuple(f) for f in spark.sql(certificacion.consulta_sentencias(desde)).collect()],
        inicio[0] if inicio else None, cambios, lab,
    )
except Exception as error:
    usos = []
    print(f"No se pudieron leer las tablas de sistema. Pida SELECT sobre system.access y system.query. Detalle: {error}")

if usos:
    segun_auditoria = set()
    for c in cambios:
        (segun_auditoria.add if c.certificado else segun_auditoria.discard)(c.esquema)
    actuales = {lab.esquema(f[0]) for f in spark.sql(certificacion.consulta_estado(lab)).collect()}
    actuales &= {lab.esquema(e) for e in ontologia.ESQUEMAS_CERTIFICABLES}
    if segun_auditoria != actuales:
        print("Aviso: la auditoría todavía no refleja el último cambio de certificación. Repita en unos minutos.")
    display(spark.createDataFrame(certificacion.resumir_usos(usos)))

# COMMAND ----------

if usos:
    display(spark.createDataFrame(
        [(u.momento, u.usuario, u.fase, ", ".join(sorted(u.capas))) for u in usos],
        "`Hora` timestamp, `Usuario` string, `Caso` string, `Capas` string",
    ))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Aciertos por pregunta

# COMMAND ----------

archivos = [f"{lab.ruta_archivos}/{nombre}" for nombre in ("respuestas.csv", "verdad.json")]
if not all(os.path.exists(a) for a in archivos):
    dbutils.notebook.exit("Faltan respuestas.csv o verdad.json en el volumen. Consulte 09_evaluar.")
with open(archivos[1], encoding="utf-8") as archivo:
    verdad = json.load(archivo)
comparacion = certificacion.comparar(evaluacion.leer_archivo(archivos[0]), verdad)
print(certificacion.conclusion(comparacion))
if comparacion:
    display(spark.createDataFrame(comparacion))
