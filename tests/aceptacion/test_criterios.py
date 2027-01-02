"""Pruebas de aceptación: comprueban los criterios de `requirements.md`, citados por número en cada prueba."""

import re
from datetime import datetime
from pathlib import Path

import pytest
from api_simulada import ApiSimulada, ErrorSimulado
from pyspark.sql import functions as F

from lab_retail import (
    agente,
    bronce,
    calidad,
    catalogos,
    certificacion,
    configuracion,
    evaluacion,
    heredado,
    ontologia,
    orquestacion,
    referencia,
    semantica,
    tableros,
)
from lab_retail import generador as g
from lab_retail.calendario import atributos_fecha
from lab_retail.preguntas import PREGUNTAS

RAIZ = Path(__file__).resolve().parents[2]
COMPLETO = configuracion.PERFILES["completo"]


def codigo_fuente():
    return {a: a.read_text(encoding="utf-8") for c in ("src", "notebooks") for a in (RAIZ / c).rglob("*.py")}


# --- 1. Datos simulados ---------------------------------------------------------------------------------------------


@pytest.mark.criterio("1.1")
def test_ventas_del_perfil_completo():
    lineas = 3 * sum(d.tickets for d in g.reparto_diario(COMPLETO))
    assert 50_000_000 <= lineas <= 70_000_000
    assert len(configuracion.meses()) == 35


@pytest.mark.criterio("1.2")
def test_inventario_del_perfil_completo(spark):
    """Un registro por corte, tienda abierta y producto del surtido."""
    sabados = [d.fecha for d in g.reparto_diario(COMPLETO) if d.fecha.weekday() == 5]
    tiendas = g.tiendas(spark, COMPLETO).select("fecha_apertura", "fecha_cierre").collect()
    abiertas = sum(t[0] <= s and (t[1] is None or t[1] >= s) for s in sabados for t in tiendas)
    assert 40_000_000 <= abiertas * COMPLETO.surtido <= 50_000_000


@pytest.mark.criterio("1.3")
def test_clientes_del_perfil_completo(spark):
    tipos = {f[0]: f[1] for f in g.clientes(spark, COMPLETO).groupBy("tipo_cliente").count().collect()}
    assert len(tipos) == 2 and sum(tipos.values()) == 300_000


@pytest.mark.criterio("1.4")
def test_catalogo_de_paises():
    assert len({p["cod_pais"] for p in catalogos.paises()}) == 249


@pytest.mark.criterio("1.5")
def test_generar_dos_veces_da_los_mismos_datos(spark, lab):
    mes = configuracion.meses()[20]
    una, otra = (g.lineas_venta(spark, lab.perfil, mes, p) for p in (1, 5))
    assert una.exceptAll(otra).isEmpty() and otra.exceptAll(una).isEmpty()


@pytest.mark.criterio("1.6")
def test_volver_a_cargar_no_duplica(spark, lab, medallon, monkeypatch):
    monkeypatch.setattr(bronce, "meses", lambda: medallon)
    tabla = lab.tabla("bronce", "ventas_pos")
    antes = spark.table(tabla).count()
    bronce.cargar_ventas(spark, lab)
    assert spark.table(tabla).count() == antes


# --- 2. Medallón ----------------------------------------------------------------------------------------------------


@pytest.mark.criterio("2.1", "2.2")
def test_bronce_conserva_los_reenvios_y_plata_los_elimina(spark, lab, medallon):
    pos = spark.table(lab.tabla("bronce", "ventas_pos"))
    assert pos.count() > pos.select("id_linea").distinct().count()
    plata = spark.table(lab.tabla("plata", "ventas"))
    assert plata.count() == plata.select("id_linea").distinct().count()


@pytest.mark.criterio("2.3")
def test_oro_tiene_integridad_referencial(spark, lab, medallon):
    calidad.validar(spark, lab, informar=lambda _: None)


@pytest.mark.criterio("2.4")
def test_el_calendario_incluye_periodos_fiscales(spark, lab, medallon):
    columnas = set(spark.table(lab.tabla("oro", "dim_fecha")).columns)
    assert {"anio_fiscal", "trimestre_fiscal", "semana_fiscal"} <= columnas
    assert atributos_fecha(referencia.TRIMESTRE_FISCAL_2[0])["trimestre_fiscal"] == 2


@pytest.mark.criterio("2.5")
def test_un_control_fallido_detiene_y_se_nombra(spark, lab, monkeypatch):
    monkeypatch.setattr(calidad, "controles", lambda _: {"control de ejemplo": "SELECT 3"})
    with pytest.raises(calidad.ErrorDeCalidad, match="control de ejemplo"):
        calidad.validar(spark, lab, informar=lambda _: None)


# --- 3. Escenario antes ---------------------------------------------------------------------------------------------


@pytest.mark.criterio("3.1", "4.4")
def test_ambos_escenarios_leen_las_mismas_tablas_y_no_las_modifican(lab):
    antes = " ".join(heredado.vistas(lab).values())
    despues = " ".join(semantica.sentencias_metric_views(lab))
    for tabla in ("fct_ventas", "fct_inventario_semanal"):
        assert lab.tabla("oro", tabla) in antes and lab.tabla("oro", tabla) in despues
    todas = [
        *semantica.sentencias_metric_views(lab), *semantica.sentencias_funciones(lab),
        *semantica.sentencias_comentarios(lab), *semantica.sentencias_llaves(lab),
    ]
    assert not [s for s in todas if re.match(r"\s*(INSERT|UPDATE|DELETE|MERGE|TRUNCATE|DROP TABLE)", s, re.I)]


@pytest.mark.criterio("3.2")
def test_las_vistas_heredadas_se_contradicen(spark, lab, medallon):
    vistas = heredado.vistas(lab)
    comercial, finanzas = (
        spark.sql(vistas[v]).agg(F.sum("ventas")).first()[0] for v in ("ventas_comercial", "ventas_finanzas")
    )
    assert abs(float(finanzas) / float(comercial) - 1) > 0.05


@pytest.mark.criterio("3.3")
def test_el_tablero_heredado_usa_esas_vistas(lab):
    consultas = "".join("".join(c["queryLines"]) for c in tableros.heredado(lab)["datasets"])
    assert lab.esquema("heredado") in consultas and lab.esquema("semantica") not in consultas


@pytest.mark.criterio("3.4")
def test_el_job_del_antes_no_crea_contexto_curado(lab):
    tareas = orquestacion.definiciones(lab, "")[orquestacion.ANTES]["tasks"]
    notebooks = [(RAIZ / f"notebooks{t['notebook_task']['notebook_path']}.py").read_text("utf-8") for t in tareas]
    assert not re.search(r"semantica\.crear|ontologia\.|agente\.|tableros\.oficial", "\n".join(notebooks))


# --- 4. Capa semántica ----------------------------------------------------------------------------------------------


@pytest.mark.criterio("4.1", "4.2")
def test_metric_views_documentadas(lab):
    vistas = semantica.metric_views(lab)
    assert set(vistas) == {"mv_ventas", "mv_inventario", "mv_desempeno_tienda"}
    for definicion in vistas.values():
        for medida in definicion["measures"]:
            assert all(medida.get(c) for c in ("display_name", "comment", "format", "synonyms")), medida["name"]


@pytest.mark.criterio("4.5")
def test_oro_queda_documentada(lab):
    assert any("COMMENT ON TABLE" in s for s in semantica.sentencias_comentarios(lab))
    assert any("PRIMARY KEY" in s for s in semantica.sentencias_llaves(lab))


# --- 5. Unity Ontology ----------------------------------------------------------------------------------------------


@pytest.fixture
def publicado(lab):
    api = ApiSimulada()
    return api, ontologia.publicar(api, lab, "metastore")


@pytest.mark.criterio("5.1", "5.2")
def test_dominios_y_pages_publicados(publicado):
    api, resultado = publicado
    assert resultado.pendientes == []
    dominios = [r for c, r in api.recursos.items() if "/domains/" in c]
    pages = [r for c, r in api.recursos.items() if "/pages/" in c and "display_name" in r]
    assert sum("parent_domain_id" in d for d in dominios) == len(dominios) - 1
    assert not any(d["draft"] for d in dominios)
    assert len(pages) == 18 and all(p["state"] == "PUBLISHED" and p["synonyms"] for p in pages)
    assert api.cuantas("POST", "asset-links") >= len(pages)


@pytest.mark.criterio("5.3")
def test_certificacion_y_obsolescencia(lab, publicado):
    api, resultado = publicado
    ontologia.certificar(api, lab, resultado, "tablero", "agente")
    marcas = {
        c.get("entity_name", c.get("entity_id")): c["tag_value"]
        for m, _, c in api.llamadas if m == "POST" and c and c.get("tag_key") == ontologia.CERTIFICACION
    }
    assert all(marcas[lab.tabla("semantica", v)] == "certified" for v in semantica.metric_views(lab))
    assert all(marcas[lab.tabla("heredado", v)] == "deprecated" for v in heredado.vistas(lab))
    assert marcas["tablero"] == marcas["agente"] == "certified"


@pytest.mark.criterio("5.4")
def test_el_agente_tiene_snippets_ejemplos_y_benchmark(lab):
    d = agente.definicion(lab)
    assert d["instructions"]["sql_snippets"]["filters"] and d["instructions"]["example_question_sqls"]
    assert len(d["benchmarks"]["questions"]) == len(PREGUNTAS)


@pytest.mark.criterio("5.5")
def test_el_tablero_oficial_usa_solo_metric_views(lab):
    for conjunto in tableros.oficial(lab)["datasets"]:
        assert ".semantica.mv_" in "".join(conjunto["queryLines"])


@pytest.mark.criterio("5.6")
def test_sin_api_se_entrega_el_contenido_y_los_pasos(lab):
    api = ApiSimulada({"/domains|/knowledge": ErrorSimulado("PERMISSION_DENIED")})
    assert ontologia.publicar(api, lab, "metastore").pendientes
    documento = ontologia.documento_para_importar(lab)
    assert all(p.titulo in documento for p in ontologia.leer_paginas(lab))
    assert "Import knowledge" in (RAIZ / "notebooks/07_ontologia.py").read_text("utf-8")


@pytest.mark.criterio("5.7")
def test_repetir_no_duplica(lab, publicado):
    api, _ = publicado
    dominios, pages = (api.cuantas("POST", p) for p in ("/domains$", "/pages$"))
    ontologia.publicar(api, lab, "metastore")
    assert (api.cuantas("POST", "/domains$"), api.cuantas("POST", "/pages$")) == (dominios, pages)
    for publicar in (
        lambda: agente.publicar(api, lab, "wh"),
        lambda: tableros.publicar(api, tableros.NOMBRE_OFICIAL, tableros.oficial(lab), "wh"),
    ):
        assert publicar() == publicar()


# --- 6. Orquestación ------------------------------------------------------------------------------------------------


@pytest.mark.criterio("6.1", "6.2")
def test_un_job_por_escenario_con_pocas_tareas_simultaneas(lab):
    jobs = orquestacion.definiciones(lab, "")
    assert set(jobs) == {orquestacion.ANTES, orquestacion.DESPUES, orquestacion.EXPORTAR}
    for job in jobs.values():
        por_dependencia = [str(t["depends_on"]) for t in job["tasks"]]
        assert max(por_dependencia.count(d) for d in por_dependencia) <= 5


@pytest.mark.criterio("6.3")
def test_se_puede_retirar_el_despues_o_todo():
    notebook = (RAIZ / "notebooks/99_restablecer.py").read_text("utf-8")
    assert "retirar_despues" in notebook and "retirar_todo" in notebook and "confirmar" in notebook


# --- 7. Evaluación --------------------------------------------------------------------------------------------------


@pytest.mark.criterio("7.1")
def test_la_referencia_no_depende_de_las_metric_views():
    codigo = (RAIZ / "src/lab_retail/referencia.py").read_text("utf-8")
    calculo = codigo[: codigo.index("def oficial(")]
    assert "MEASURE" not in calculo and '"semantica"' not in calculo


@pytest.mark.criterio("7.2")
def test_la_referencia_se_guarda_fuera_de_las_tablas():
    for notebook in ("08_validar_despues.py", "09_evaluar.py"):
        assert "saveAsTable" not in (RAIZ / "notebooks" / notebook).read_text("utf-8")
    assert "CREATE" not in (RAIZ / "src/lab_retail/referencia.py").read_text("utf-8")


@pytest.mark.criterio("7.3", "7.4")
def test_se_miden_exactitud_y_consistencia():
    verdad = {p.id: {"total": 100.0} for p in PREGUNTAS}
    filas = ["antes;Genie One;1;P05;;80", "antes;Genie One;2;P05;;No puedo responder",
             "despues;Genie One;1;P05;;100", "despues;Genie Agent;1;P05;;100"]
    respuestas = evaluacion.leer_respuestas("\n".join([";".join(evaluacion.COLUMNAS), *filas]))
    resultado = {(i.escenario, i.canal): (i.exactitud, i.consistencia) for i in evaluacion.evaluar(respuestas, verdad)}
    assert resultado["antes", "Genie One"] == (0, 0)
    assert resultado["despues", evaluacion.TODOS_LOS_CANALES] == (1, 1)


# --- 9. Portabilidad ------------------------------------------------------------------------------------------------


@pytest.mark.criterio("9.1")
def test_no_usa_funciones_que_serverless_no_admite():
    for archivo, texto in codigo_fuente().items():
        assert not re.search(r"\.cache\(\)|\.persist\(|sparkContext|\.rdd\b|new_cluster", texto), archivo


@pytest.mark.criterio("9.2")
def test_catalogo_perfil_y_warehouse_son_parametros(lab):
    for job in orquestacion.definiciones(lab, "").values():
        assert {p["name"] for p in job["parameters"]} == {"catalogo", "perfil", "warehouse_id"}


@pytest.mark.criterio("9.3")
def test_sin_descargas_ni_credenciales():
    # La exportación es opcional y posterior al laboratorio: solo su notebook y el de sus pruebas instalan librerías.
    instala = "%pip install -q rdflib==7.6.0 pyparsing==3.3.2"
    permitida = {"11_exportar_ontologia.py": f"{instala}\n", "12_probar_exportacion.py": f"{instala} pytest==9.2.0\n"}
    for archivo, texto in codigo_fuente().items():
        texto = texto.replace(permitida.get(archivo.name, "\0"), "", 1)
        assert not re.search(r"dapi[0-9a-f]{8}|requests\.|urllib|%pip|password\s*=", texto), archivo


# --- 10. Aporte de certificar los esquemas ----------------------------------------------------------------------------


@pytest.mark.criterio("10.1", "10.6")
def test_la_certificacion_de_esquemas_se_activa_y_se_quita_aparte(lab):
    api = ApiSimulada()
    ontologia.certificar(api, lab, ontologia.Resultado(), None, None)
    completos = {(r["entity_type"], r["entity_name"]) for r in api.recursos.values() if "entity_name" in r}
    ontologia.certificar_esquemas(api, lab, certificado=False)
    restantes = {(r["entity_type"], r["entity_name"]) for r in api.recursos.values() if "entity_name" in r}
    assert completos - restantes == {("schemas", lab.esquema(e)) for e in ontologia.ESQUEMAS_CERTIFICABLES}
    assert restantes
    notebook = (RAIZ / "notebooks/10_certificacion_esquemas.py").read_text("utf-8")
    assert "certificar_esquemas" in notebook and "certificar_esquemas" in (
        RAIZ / "src/lab_retail/restablecer.py"
    ).read_text("utf-8")


@pytest.mark.criterio("10.2")
def test_compara_el_despues_con_y_sin_esquemas_certificados():
    verdad = {p.id: {"total": 100.0} for p in PREGUNTAS}
    filas = [f"despues;{canal};1;{p.id};;{valor}" for p in PREGUNTAS
             for canal, valor in ((evaluacion.CANAL_PRINCIPAL, 100), (certificacion.CANAL_SIN_ESQUEMAS, 50))]
    respuestas = evaluacion.leer_respuestas("\n".join([";".join(evaluacion.COLUMNAS), *filas]))
    comparacion = certificacion.comparar(respuestas, verdad)
    assert len(comparacion) == 16 and "mejora" in certificacion.conclusion(comparacion)


@pytest.mark.criterio("10.3", "10.4", "10.5")
def test_muestra_las_capas_usadas_sin_exponer_correos(lab):
    inicio = datetime(2026, 12, 27)
    usos = certificacion.usos(
        [(inicio, "persona@empresa.com")], [(inicio, "persona@empresa.com", "SELECT 1 FROM otro.a.b")], None, [], lab
    )
    (fila,) = certificacion.resumir_usos(usos)
    assert fila["Solo datos ajenos"] == 1 and "@" not in str(fila)
    assert {"semantica", "plata", "oro", "heredado"} <= set(fila)
