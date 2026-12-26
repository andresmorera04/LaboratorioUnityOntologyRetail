"""Sesión de Spark con Delta compartida por las pruebas de cada proceso."""

import pytest

from lab_retail.configuracion import Laboratorio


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
