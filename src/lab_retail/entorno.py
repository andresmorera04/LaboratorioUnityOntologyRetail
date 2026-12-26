"""Parámetros comunes de los notebooks y preparación del catálogo."""

from pyspark.sql import SparkSession

from lab_retail.cargas import crear_control
from lab_retail.configuracion import ESQUEMAS, PERFILES, VOLUMEN, Laboratorio

CATALOGO = "lab_unity_ontology_retail"
COMENTARIO_CATALOGO = "Laboratorio de Unity Ontology para retail"


def iniciar(dbutils) -> Laboratorio:
    """Crea los widgets comunes y devuelve la configuración elegida."""
    dbutils.widgets.text("catalogo", CATALOGO, "Catálogo")
    dbutils.widgets.dropdown("perfil", "completo", list(PERFILES), "Perfil de volumen")
    return Laboratorio(dbutils.widgets.get("catalogo").strip(), dbutils.widgets.get("perfil"))


def preparar(spark: SparkSession, lab: Laboratorio) -> None:
    """Crea catálogo, esquemas y volumen. El esquema 'semantica' se crea solo en el escenario después."""
    catalogos = {fila[0] for fila in spark.sql("SHOW CATALOGS").collect()}
    if lab.catalogo not in catalogos:
        try:
            spark.sql(f"CREATE CATALOG {lab.catalogo} COMMENT '{COMENTARIO_CATALOGO}'")
        except Exception as error:
            raise RuntimeError(
                f"No se pudo crear el catálogo '{lab.catalogo}'. Pida el permiso CREATE CATALOG o indique en el "
                f"parámetro 'catalogo' uno existente donde pueda crear esquemas. Detalle: {error}"
            ) from error
    for esquema, comentario in ESQUEMAS.items():
        if esquema != "semantica":
            spark.sql(f"CREATE SCHEMA IF NOT EXISTS {lab.esquema(esquema)} COMMENT '{comentario}'")
    spark.sql(f"CREATE VOLUME IF NOT EXISTS {lab.tabla('bronce', VOLUMEN)}")
    crear_control(spark, lab)


def elegir_warehouse(w, identificador: str = "") -> str:
    """Devuelve el warehouse indicado o, si no se indica, el primero disponible (en Free Edition solo hay uno)."""
    if identificador.strip():
        return identificador.strip()
    disponibles = sorted(w.warehouses.list(), key=lambda x: (str(x.state) != "State.RUNNING", x.name or ""))
    if not disponibles:
        raise RuntimeError("El workspace no tiene SQL warehouses. Cree uno en SQL Warehouses y vuelva a ejecutar.")
    return disponibles[0].id
