import pytest
from api_simulada import ApiSimulada, ErrorSimulado

from lab_retail import ontologia as o
from lab_retail import semantica as s


def test_contenido_de_dominios_y_pages(lab):
    dominios = o.leer_dominios()
    paginas = o.leer_paginas(lab)
    claves = {d.clave for d in dominios}
    activos = set(s.metric_views(lab)) | set(o.FUNCIONES)
    esquemas = {"plata", "oro", "semantica"}
    assert len(dominios) == 5 and len(paginas) == 18
    assert len({p.titulo for p in paginas}) == len(paginas)
    for d in dominios:
        assert len(d.subtitulo) <= 280 and len(d.descripcion) <= 4096
        assert {a.split(".")[0] for a in d.activos} <= esquemas and len(set(d.activos)) == len(d.activos)
    for p in paginas:
        assert p.dominio in claves and p.sinonimos and p.activos and set(p.activos) <= activos
        assert len(p.titulo) <= 200 and "{catalogo}" not in p.cuerpo and "## Definición" in p.cuerpo


def test_un_sinonimo_no_apunta_a_dos_pages(lab):
    sinonimos = [x.lower() for p in o.leer_paginas(lab) for x in {*p.sinonimos, p.titulo}]
    assert len(sinonimos) == len(set(sinonimos))


def test_las_pages_solo_citan_medidas_que_existen(lab):
    import re

    nombres = {c["name"] for v in s.metric_views(lab).values() for c in v["fields"] + v["measures"]}
    for p in o.leer_paginas(lab):
        for medida in re.findall(r"MEASURE\((\w+)\)", p.cuerpo):
            assert medida in nombres


def test_publica_y_no_duplica_al_repetir(lab):
    api = ApiSimulada()
    primero = o.publicar(api, lab, "metastore")
    segundo = o.publicar(api, lab, "metastore")
    assert not primero.pendientes and not segundo.pendientes
    assert len(primero.dominios) == 5 and len(primero.paginas) == 18
    assert segundo.paginas == primero.paginas
    assert api.cuantas("POST", "/domains$") == 5
    assert api.cuantas("POST", "/pages$") == 18


def test_usa_la_forma_plana_si_la_etiqueta_no_admite_barra(lab):
    api = ApiSimulada({r"tag-policies .*Retail/": ErrorSimulado("INVALID_PARAMETER_VALUE")})
    resultado = o.publicar(api, lab, "metastore")
    assert not resultado.pendientes
    assert resultado.dominios["ventas"]["tag_key"] == "Andina Retail Ventas"
    assert resultado.dominios["ventas"]["parent_domain_id"] == resultado.dominios["raiz"]["domain_id"]


def test_sin_api_de_dominios_entrega_los_pasos_pendientes(lab):
    api = ApiSimulada({"/api/2.0/domains": ErrorSimulado("PERMISSION_DENIED", "sin permiso")})
    resultado = o.publicar(api, lab, "metastore")
    assert not resultado.paginas
    texto = "\n".join(resultado.pendientes)
    assert "PERMISSION_DENIED" in texto and "Ventas netas" in texto
    documento = o.documento_para_importar(lab)
    assert all(p.titulo in documento for p in o.leer_paginas(lab))


def test_certifica_lo_oficial_y_marca_lo_heredado(lab):
    api = ApiSimulada()
    resultado = o.publicar(api, lab, "metastore")
    o.certificar(api, lab, resultado, "tablero", "agente")
    estados = {
        c.get("entity_name", c.get("entity_id")): c["tag_value"]
        for m, _, c in api.llamadas if m == "POST" and c.get("tag_key") == o.CERTIFICACION
    }
    assert estados[lab.tabla("semantica", "mv_ventas")] == "certified"
    assert estados[lab.tabla("heredado", "ventas_comercial")] == "deprecated"
    assert estados["tablero"] == estados["agente"] == "certified"


def test_retirar_solo_elimina_los_dominios_del_laboratorio(lab):
    api = ApiSimulada()
    ajeno = api.pedir("POST", o.RUTA_DOMINIOS, {"tag_key": "Finanzas"})
    o.publicar(api, lab, "metastore")
    assert o.retirar(api, lab) == []
    restantes = [d["tag_key"] for d in api.listar(o.RUTA_DOMINIOS, "domains")]
    assert restantes == [ajeno["tag_key"]]


def test_retirar_quita_las_etiquetas_antes_que_el_dominio(lab):
    api = ApiSimulada()
    o.publicar(api, lab, "metastore")
    assert o.retirar(api, lab) == []
    borrados = [r for m, r, _ in api.llamadas if m == "DELETE"]
    cliente = f"{o.RUTA_ASIGNACION_UC}/tables/{lab.tabla('oro', 'dim_cliente')}/tags/"
    subdominio = borrados.index(cliente + "Andina Retail%2FClientes")
    assert subdominio < borrados.index(f"{o.RUTA_ETIQUETAS}/Andina Retail%2FClientes")
    assert borrados.index(cliente + "Andina Retail") < borrados.index(f"{o.RUTA_ETIQUETAS}/Andina Retail")
    asignadas = {(c["entity_name"], c["tag_key"]) for m, r, c in api.llamadas
                 if m == "POST" and r == o.RUTA_ASIGNACION_UC}
    retiradas = [r for r in borrados if r.startswith(o.RUTA_ASIGNACION_UC)]
    assert len(retiradas) == len(asignadas)


def test_retirar_conserva_las_etiquetas_ajenas(lab):
    api = ApiSimulada()
    api.pedir("POST", o.RUTA_DOMINIOS, {"tag_key": "Finanzas"})
    o.publicar(api, lab, "metastore")
    o.retirar(api, lab)
    borrados = [r for m, r, _ in api.llamadas if m == "DELETE"]
    assert not [r for r in borrados if "Finanzas" in r or o.CERTIFICACION in r]


def test_repetir_con_etiquetas_ya_asignadas_no_deja_pendientes(lab):
    api = ApiSimulada({"entity-tag-assignments": ErrorSimulado("ALREADY_EXISTS")})
    resultado = o.publicar(api, lab, "metastore")
    assert not resultado.pendientes
    assert resultado.etiquetas["oro.dim_cliente"] == ["Andina Retail", "Andina Retail/Clientes"]


def test_un_activo_que_falla_no_detiene_los_demas(lab):
    api = ApiSimulada({"entity-tag-assignments .*dim_cliente": ErrorSimulado("PERMISSION_DENIED", "sin permiso")})
    resultado = o.publicar(api, lab, "metastore")
    assert len(resultado.pendientes) == 2
    assert all("oro.dim_cliente" in p and "PERMISSION_DENIED" in p for p in resultado.pendientes)
    assert "oro.dim_cliente" not in resultado.etiquetas and "oro.dim_tienda" in resultado.etiquetas


def test_un_error_inesperado_de_etiqueta_no_se_oculta():
    api = ApiSimulada({"tag-policies": ErrorSimulado("INTERNAL_ERROR")})
    with pytest.raises(ErrorSimulado):
        o.crear_etiqueta(api, "x", "y")


def test_certificar_esquemas_y_quitarla_no_toca_otros_activos(lab):
    api = ApiSimulada()
    o.certificar_esquemas(api, lab, True)
    altas = {(c["entity_type"], c["entity_name"], c["tag_value"]) for m, _, c in api.llamadas if m == "POST"}
    assert altas == {("schemas", lab.esquema(e), "certified") for e in ("semantica", "plata", "oro")}
    api.llamadas.clear()
    o.certificar_esquemas(api, lab, False)
    assert {(m, r) for m, r, _ in api.llamadas} == {
        ("DELETE", f"{o.RUTA_ASIGNACION_UC}/schemas/{lab.esquema(e)}/tags/{o.CERTIFICACION}")
        for e in ("semantica", "plata", "oro")
    }


def _publicar_y_certificar(api, lab):
    resultado = o.publicar(api, lab, "metastore")
    o.certificar(api, lab, resultado, "tablero", "agente")
    return resultado


def test_comprobar_no_encuentra_faltantes_si_todo_se_publico(lab):
    api = ApiSimulada()
    assert o.comprobar(api, lab, _publicar_y_certificar(api, lab)) == []


def test_comprobar_nombra_el_activo_y_lo_que_falta(lab):
    api = ApiSimulada()
    resultado = _publicar_y_certificar(api, lab)
    o.quitar_etiqueta(api, "tables", lab.tabla("oro", "dim_cliente"), "Andina Retail/Clientes")
    o.quitar_etiqueta(api, "schemas", lab.esquema("plata"), o.CERTIFICACION)
    o.etiquetar(api, "tables", lab.tabla("semantica", "mv_ventas"), o.CERTIFICACION, "deprecated")
    assert sorted(o.comprobar(api, lab, resultado)) == [
        "oro.dim_cliente: falta el dominio Andina Retail/Clientes",
        "plata: falta la certificación",
        "semantica.mv_ventas: falta la certificación",
    ]


def test_un_esquema_que_no_se_puede_certificar_queda_pendiente(lab):
    api = ApiSimulada({"entity-tag-assignments .*'schemas'.*plata": ErrorSimulado("PERMISSION_DENIED", "sin ASSIGN")})
    resultado = _publicar_y_certificar(api, lab)
    assert len(resultado.pendientes) == 1
    assert "esquema plata" in resultado.pendientes[0] and "PERMISSION_DENIED" in resultado.pendientes[0]
    assert o.comprobar(api, lab, resultado) == ["plata: falta la certificación"]
