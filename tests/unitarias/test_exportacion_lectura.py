import pytest
from ontologia_publicada import Publicada

from lab_retail.exportacion import lectura


@pytest.fixture
def publicada(lab):
    return Publicada(lab)


def leer(p):
    return lectura.leer(p.api, p.consultar, p.lab)


def test_reune_todo_lo_publicado(publicada):
    o = leer(publicada)
    cantidades = {
        "dominios": 5, "paginas": 18, "tablas": 24, "relaciones": 10, "indicadores": 31, "funciones": 2,
    }
    assert {c: len(getattr(o, c)) for c in cantidades} == cantidades
    assert o.avisos == ()


def test_toma_el_contenido_del_workspace_y_no_del_repositorio(publicada):
    publicada.page("Ventas netas")["description"] = "Corregida en Ontology Manager"
    publicada.vistas["mv_ventas"] = publicada.vistas["mv_ventas"].replace("Número de compras confirmadas.", "Otra")
    o = leer(publicada)
    assert next(p for p in o.paginas if p.titulo == "Ventas netas").descripcion == "Corregida en Ontology Manager"
    assert next(i for i in o.indicadores if i.nombre == "tickets").descripcion == "Otra"


def test_solo_lee(publicada):
    leer(publicada)
    assert {m for m, _, _ in publicada.api.llamadas} == {"GET"}
    assert all(s.startswith(("SELECT", "DESCRIBE")) for s in publicada.sql)


def test_omite_los_borradores_y_los_nombra(publicada):
    publicada.page("GMROI")["state"] = "DRAFT"
    o = leer(publicada)
    assert "GMROI" not in {p.titulo for p in o.paginas}
    assert any("GMROI" in a for a in o.avisos)


def test_no_incluye_identificadores_ni_correos_de_personas(publicada):
    texto = repr(leer(publicada))
    assert "8811472310815076" not in texto and "@" not in texto


@pytest.mark.parametrize("resto", ["dominio", "pages"])
def test_se_detiene_si_falta_el_escenario_despues(publicada, resto):
    campo = "domain_id" if resto == "dominio" else "display_name"
    publicada.api.recursos = {
        r: v for r, v in publicada.api.recursos.items()
        if not (campo in v and ("display_name" in v) == (resto == "pages"))
    }
    with pytest.raises(RuntimeError, match="escenario después"):
        leer(publicada)


def test_relaciona_cada_page_con_lo_que_nombra(publicada, lab):
    paginas = {p.titulo: p for p in leer(publicada).paginas}
    assert set(paginas["Cliente activo"].activos) == {
        lab.tabla("semantica", "clientes_activos"), lab.tabla("semantica", "mv_ventas"),
    }
    assert paginas["Cliente activo"].indicadores == (lab.tabla("semantica", "mv_ventas") + ".clientes_con_compra",)
    assert paginas["Moneda de reporte e impuestos"].activos == ()


def test_un_nombre_mas_largo_no_cuenta_como_mencion(publicada, lab):
    page = publicada.page("Moneda de reporte e impuestos")
    page["body"] = f"Usar `{lab.tabla('semantica', 'mv_ventas')}_2025`."
    assert next(p for p in leer(publicada).paginas if p.titulo == page["display_name"]).activos == ()


def test_conserva_dominios_certificacion_y_llaves(publicada, lab):
    o = leer(publicada)
    tablas = {t.nombre: t for t in o.tablas}
    nombres = {d.id: d.nombre for d in o.dominios}
    ventas = tablas[lab.tabla("semantica", "mv_ventas")]
    assert {nombres[d] for d in ventas.dominios} == {
        "Andina Retail", "Andina Retail/Ventas", "Andina Retail/Clientes",
    }
    assert ventas.certificacion == "certified"
    assert tablas[lab.tabla("oro", "dim_tienda")].llave == ("id_tienda",)
    assert lab.tabla("bronce", "ventas_pos") not in tablas
    assert {f.nombre.split(".")[-1] for f in o.funciones} == {"clientes_activos", "crecimiento_ventas_comparables"}


def test_la_certificacion_de_las_tablas_de_oro_viene_de_su_esquema(publicada, lab):
    tabla = next(t for t in leer(publicada).tablas if t.nombre == lab.tabla("oro", "fct_ventas"))
    assert tabla.certificacion == "certified"
