import pytest
from api_simulada import ApiSimulada

from lab_retail import agente, ontologia, orquestacion, restablecer, tableros
from lab_retail.configuracion import ESQUEMAS
from lab_retail.entorno import COMENTARIO_CATALOGO


class Resultado(list):
    def collect(self):
        return self


class SparkSimulado:
    """Responde los comentarios de catálogo y esquemas, y registra las sentencias."""

    def __init__(self, comentarios, esquemas=("default", "information_schema")):
        self.comentarios, self.esquemas, self.sentencias = comentarios, esquemas, []

    def sql(self, sentencia):
        self.sentencias.append(sentencia)
        if sentencia.startswith("DESCRIBE"):
            nombre = sentencia.split()[-1]
            if nombre not in self.comentarios:
                raise RuntimeError("[SCHEMA_NOT_FOUND]")
            return Resultado([("Comment", self.comentarios[nombre])])
        if sentencia.startswith("SHOW SCHEMAS"):
            return Resultado([(e,) for e in self.esquemas])
        return Resultado()

    def eliminados(self):
        return [s for s in self.sentencias if s.startswith(("DROP SCHEMA", "DROP CATALOG"))]


@pytest.fixture
def api(lab):
    api = ApiSimulada()
    orquestacion.publicar(api, lab, "/notebooks")
    tableros.publicar(api, tableros.NOMBRE_HEREDADO, tableros.heredado(lab), "wh")
    tableros.publicar(api, tableros.NOMBRE_OFICIAL, tableros.oficial(lab), "wh")
    agente.publicar(api, lab, "wh")
    ontologia.publicar(api, lab, "metastore")
    return api


@pytest.fixture
def comentarios(lab):
    return {lab.catalogo: COMENTARIO_CATALOGO} | {lab.esquema(e): c for e, c in ESQUEMAS.items()}


def test_retirar_el_despues_conserva_datos_jobs_y_tablero_heredado(lab, api, comentarios):
    spark = SparkSimulado(comentarios)
    assert restablecer.retirar_despues(spark, api, lab) == []
    assert spark.eliminados() == [f"DROP SCHEMA {lab.esquema('semantica')} CASCADE"]
    assert tableros.buscar(api, tableros.NOMBRE_HEREDADO) and orquestacion.buscar(api, orquestacion.ANTES)
    assert not tableros.buscar(api, tableros.NOMBRE_OFICIAL) and not agente.buscar(api)
    assert not api.listar(ontologia.RUTA_DOMINIOS, "domains")
    for esquema in ontologia.ESQUEMAS_CERTIFICABLES:
        assert api.cuantas("DELETE", f"/schemas/{lab.esquema(esquema)}/tags/{ontologia.CERTIFICACION}$") == 1


def test_retirar_todo_elimina_esquemas_jobs_y_catalogo(lab, api, comentarios):
    spark = SparkSimulado(comentarios)
    assert restablecer.retirar_todo(spark, api, lab) == []
    assert len(spark.eliminados()) == len(ESQUEMAS) + 1
    assert not orquestacion.buscar(api, orquestacion.ANTES)


def test_no_elimina_un_esquema_ni_un_catalogo_ajenos(lab, api, comentarios):
    comentarios |= {lab.catalogo: "Catálogo corporativo", lab.esquema("oro"): "Oro de otra área"}
    spark = SparkSimulado(comentarios)
    pendientes = restablecer.retirar_todo(spark, api, lab)
    assert len(pendientes) == 1 and "se conserva" in pendientes[0]
    assert not [s for s in spark.eliminados() if "CATALOG" in s or lab.esquema("oro") in s]


def test_conserva_el_catalogo_si_tiene_otros_esquemas(lab, api, comentarios):
    spark = SparkSimulado(comentarios, ("default", "otro_proyecto"))
    assert "otro_proyecto" in restablecer.retirar_todo(spark, api, lab)[0]
    assert not [s for s in spark.eliminados() if "CATALOG" in s]


def test_las_tablas_no_conservan_etiquetas_de_dominio(lab, api, comentarios):
    assert restablecer.retirar_despues(SparkSimulado(comentarios), api, lab) == []
    assert api.cuantas("DELETE", r"dim_cliente/tags/Andina Retail") == 2


def test_un_esquema_que_no_existe_no_es_un_error(lab, api, comentarios):
    del comentarios[lab.esquema("semantica")]
    assert restablecer.retirar_despues(SparkSimulado(comentarios), api, lab) == []


def test_un_fallo_de_la_api_no_detiene_el_resto(lab, api, comentarios):
    api.fallas = {"DELETE .*lakeview": RuntimeError("sin permiso")}
    spark = SparkSimulado(comentarios)
    assert len(restablecer.retirar_despues(spark, api, lab)) == 1
    assert spark.eliminados()
