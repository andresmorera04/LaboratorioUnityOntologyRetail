"""Retiro del escenario después, o del laboratorio completo.

Solo elimina lo que creó el laboratorio. Los esquemas y el catálogo se reconocen por el comentario con que se crearon,
de modo que un esquema que ya existía con el mismo nombre se conserva.
"""

from pyspark.sql import SparkSession

from lab_retail import agente, heredado, ontologia, orquestacion, semantica, tableros
from lab_retail.api import Api
from lab_retail.configuracion import ESQUEMAS, Laboratorio
from lab_retail.entorno import COMENTARIO_CATALOGO
from lab_retail.ontologia import Resultado, intentar


def _comentario(spark: SparkSession, tipo: str, nombre: str) -> str | None:
    """Comentario de un catálogo o esquema. None si no existe."""
    try:
        filas = spark.sql(f"DESCRIBE {tipo} {nombre}").collect()
    except Exception as error:
        if "NOT_FOUND" in str(error):
            return None
        raise
    return next((f[1] for f in filas if f[0] == "Comment"), "")


def _eliminar_esquema(spark: SparkSession, lab: Laboratorio, esquema: str) -> None:
    nombre = lab.esquema(esquema)
    comentario = _comentario(spark, "SCHEMA", nombre)
    if comentario is None:
        return
    if comentario != ESQUEMAS[esquema]:
        raise RuntimeError(f"El esquema {nombre} no fue creado por el laboratorio y se conserva")
    spark.sql(f"DROP SCHEMA {nombre} CASCADE")


def _eliminar_catalogo(spark: SparkSession, lab: Laboratorio) -> None:
    if _comentario(spark, "CATALOG", lab.catalogo) != COMENTARIO_CATALOGO:
        return
    restantes = {f[0] for f in spark.sql(f"SHOW SCHEMAS IN {lab.catalogo}").collect()}
    ajenos = restantes - {"default", "information_schema"}
    if spark.sql(f"SHOW TABLES IN {lab.catalogo}.default").collect():
        ajenos.add("default")
    if ajenos:
        raise RuntimeError(f"El catálogo {lab.catalogo} conserva otros esquemas: {', '.join(sorted(ajenos))}")
    spark.sql(f"DROP CATALOG {lab.catalogo} CASCADE")


def _eliminar_tablero(api: Api, nombre: str) -> None:
    identificador = tableros.buscar(api, nombre)
    if identificador:
        api.pedir("DELETE", f"{tableros.RUTA}/{identificador}")


def _eliminar_agente(api: Api) -> None:
    identificador = agente.buscar(api)
    if identificador:
        api.pedir("DELETE", f"{agente.RUTA}/{identificador}")


def _quitar_obsoletos(api: Api, lab: Laboratorio, resultado: Resultado) -> None:
    for vista in heredado.vistas(lab):
        intentar(
            resultado, f"Quitar la marca de obsoleta a {vista}",
            lambda v=vista: ontologia.quitar_etiqueta(
                api, "tables", lab.tabla("heredado", v), ontologia.CERTIFICACION
            ),
        )
    tablero = intentar(resultado, "Buscar el tablero heredado", lambda: tableros.buscar(api, tableros.NOMBRE_HEREDADO))
    if tablero:
        intentar(
            resultado, "Quitar la marca de obsoleto al tablero heredado",
            lambda: ontologia.quitar_etiqueta(api, "dashboards", tablero, ontologia.CERTIFICACION),
        )


def retirar_despues(spark: SparkSession, api: Api, lab: Laboratorio) -> list[str]:
    """Vuelve al escenario antes. Conserva los datos, las vistas heredadas y los jobs. Devuelve lo pendiente."""
    resultado = Resultado(pendientes=ontologia.retirar(api, lab))
    intentar(resultado, "Eliminar el Genie Agent", lambda: _eliminar_agente(api))
    intentar(resultado, "Eliminar el tablero oficial", lambda: _eliminar_tablero(api, tableros.NOMBRE_OFICIAL))
    _quitar_obsoletos(api, lab, resultado)
    intentar(
        resultado, "Quitar la certificación de los esquemas",
        lambda: ontologia.certificar_esquemas(api, lab, certificado=False),
    )
    intentar(resultado, "Eliminar la capa semántica", lambda: _eliminar_esquema(spark, lab, "semantica"))
    for sentencia in semantica.sentencias_llaves(lab, quitar=True) + semantica.sentencias_comentarios(lab, quitar=True):
        intentar(resultado, f"Ejecutar {sentencia}", lambda s=sentencia: spark.sql(s))
    return resultado.pendientes


def retirar_todo(spark: SparkSession, api: Api, lab: Laboratorio) -> list[str]:
    """Elimina el laboratorio completo, incluidos los datos y los jobs. Devuelve lo pendiente."""
    resultado = Resultado(pendientes=ontologia.retirar(api, lab))
    intentar(resultado, "Eliminar el Genie Agent", lambda: _eliminar_agente(api))
    for nombre in (tableros.NOMBRE_OFICIAL, tableros.NOMBRE_HEREDADO):
        intentar(resultado, f"Eliminar el tablero {nombre}", lambda n=nombre: _eliminar_tablero(api, n))
    for nombre in (orquestacion.ANTES, orquestacion.DESPUES, orquestacion.EXPORTAR):
        intentar(resultado, f"Eliminar el job {nombre}", lambda n=nombre: orquestacion.eliminar(api, n))
    for esquema in reversed(ESQUEMAS):
        intentar(resultado, f"Eliminar el esquema {esquema}", lambda e=esquema: _eliminar_esquema(spark, lab, e))
    intentar(resultado, "Eliminar el catálogo", lambda: _eliminar_catalogo(spark, lab))
    return resultado.pendientes
