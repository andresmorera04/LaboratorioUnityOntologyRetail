"""Parámetros comunes de los notebooks y preparación del catálogo."""

from pyspark.sql import SparkSession

from lab_retail.cargas import crear_control
from lab_retail.configuracion import ESQUEMAS, PERFILES, VOLUMEN, Laboratorio
from lab_retail.ontologia import CERTIFICACION, leer_dominios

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


def exigir_sin_contexto(spark: SparkSession, lab: Laboratorio) -> None:
    """Detiene el escenario antes si el catálogo conserva dominios, certificaciones o la capa semántica del después.

    Solo mira los esquemas del laboratorio, porque el catálogo puede ser compartido.
    """
    informacion = f"{lab.catalogo}.information_schema"
    esquemas = ", ".join(f"'{e}'" for e in ESQUEMAS)
    del_laboratorio = (
        f"schema_name IN ({esquemas}) "
        f"AND (tag_name = '{CERTIFICACION}' OR tag_name LIKE '{leer_dominios()[0].nombre}%')"
    )
    restos = spark.sql(f"""
SELECT concat(schema_name, '.', table_name) AS activo, tag_name FROM {informacion}.table_tags WHERE {del_laboratorio}
UNION ALL SELECT schema_name, tag_name FROM {informacion}.schema_tags WHERE {del_laboratorio}
UNION ALL SELECT schema_name, 'esquema' FROM {informacion}.schemata
  WHERE schema_name = 'semantica' AND comment = '{ESQUEMAS['semantica']}'
ORDER BY 1, 2""").collect()
    if restos:
        ejemplos = ", ".join(f"{activo} ({etiqueta})" for activo, etiqueta in restos[:5])
        raise RuntimeError(
            f"El catálogo '{lab.catalogo}' conserva contexto de un escenario después: {ejemplos}. El antes no sería "
            "válido. Ejecute 99_restablecer con el alcance 'solo el después' y repita este job."
        )


def elegir_warehouse(w, identificador: str = "") -> str:
    """Devuelve el warehouse indicado o, si no se indica, el primero disponible (en Free Edition solo hay uno)."""
    if identificador.strip():
        return identificador.strip()
    disponibles = sorted(w.warehouses.list(), key=lambda x: (str(x.state) != "State.RUNNING", x.name or ""))
    if not disponibles:
        raise RuntimeError("El workspace no tiene SQL warehouses. Cree uno en SQL Warehouses y vuelva a ejecutar.")
    return disponibles[0].id
