"""Datos compartidos por las pruebas que leen la ontología publicada en un workspace. No modifican nada."""

import os
from types import SimpleNamespace

import pytest

from lab_retail.api import Api
from lab_retail.configuracion import Laboratorio
from lab_retail.exportacion import lectura, proceso


@pytest.fixture(scope="session")
def lab():
    return Laboratorio(os.environ["LAB_CATALOGO"], "completo")


@pytest.fixture(scope="session")
def spark():
    from pyspark.sql import SparkSession

    return SparkSession.builder.getOrCreate()


@pytest.fixture(scope="session")
def publicada(spark, lab):
    """Modelo leído del workspace, con el registro de todo lo que se pidió para construirlo."""
    from databricks.sdk import WorkspaceClient

    api, metodos, sentencias = Api(WorkspaceClient()), [], []
    pedir = api.pedir

    def registrar(metodo, *args, **kwargs):
        metodos.append(metodo)
        return pedir(metodo, *args, **kwargs)

    def consultar(sentencia):
        sentencias.append(sentencia)
        return [f.asDict() for f in spark.sql(sentencia).collect()]

    api.pedir = registrar
    modelo = lectura.leer(api, consultar, lab)
    return SimpleNamespace(api=api, consultar=consultar, modelo=modelo, metodos=metodos, sentencias=sentencias)


@pytest.fixture(scope="session")
def archivos(publicada, lab, tmp_path_factory):
    """Exportación completa en una carpeta temporal, para no escribir en el catálogo."""
    resultado = proceso.exportar(publicada.api, publicada.consultar, lab, tmp_path_factory.mktemp("exportacion"))
    return {a.suffix: a.read_text(encoding="utf-8") for a in resultado.archivos}
