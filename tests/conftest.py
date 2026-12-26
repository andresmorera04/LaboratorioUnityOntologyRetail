"""Sesión de Spark con Delta compartida por las pruebas de cada proceso."""

from datetime import date

import pytest

from lab_retail.configuracion import Laboratorio


def pytest_collection_modifyitems(items):
    """Las pruebas que comparten el medallón van al mismo proceso, para construirlo una sola vez."""
    for item in items:
        if "medallon" in item.fixturenames:
            item.add_marker(pytest.mark.xdist_group("medallon"))


@pytest.fixture(scope="session")
def spark(tmp_path_factory):
    from delta import configure_spark_with_delta_pip
    from pyspark.sql import SparkSession

    raiz = tmp_path_factory.mktemp("spark")
    constructor = (
        SparkSession.builder.master("local[2]")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.warehouse.dir", str(raiz / "almacen"))
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.databricks.delta.snapshotPartitions", "2")
        .config("spark.sql.session.timeZone", "Etc/UTC")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.memory", "2g")
    )
    sesion = configure_spark_with_delta_pip(constructor).getOrCreate()
    sesion.sparkContext.setLogLevel("ERROR")
    yield sesion
    sesion.stop()


@pytest.fixture(scope="session")
def lab():
    return Laboratorio("spark_catalog", "prueba")


@pytest.fixture(scope="session")
def medallon(spark, lab):
    """Bronce, plata y oro de tres meses consecutivos. Devuelve los meses cargados."""
    from lab_retail import bronce, oro, plata

    periodo = [date(2025, 9, 1), date(2025, 10, 1), date(2025, 11, 1)]
    with pytest.MonkeyPatch.context() as parche:
        for modulo in (bronce, plata, oro):
            parche.setattr(modulo, "meses", lambda: periodo)
        for esquema in ("bronce", "plata", "oro"):
            spark.sql(f"CREATE DATABASE IF NOT EXISTS {esquema}")
        for parte in (bronce.cargar_maestros, bronce.cargar_ventas, bronce.cargar_operacion, plata.cargar, oro.cargar):
            parte(spark, lab)
    return periodo
