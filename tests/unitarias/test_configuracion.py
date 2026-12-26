from datetime import date

import pytest

from lab_retail import catalogos, generador
from lab_retail.configuracion import PERFILES, Laboratorio, meses


def test_el_perfil_completo_cumple_los_volumenes_pedidos():
    perfil = PERFILES["completo"]
    assert 50_000_000 <= perfil.tickets * 3 <= 70_000_000
    assert perfil.clientes == 300_000
    assert perfil.tiendas * perfil.surtido * 152 >= 40_000_000


def test_la_historia_cubre_35_meses():
    lista = meses()
    assert (len(lista), lista[0], lista[-1]) == (35, date(2024, 1, 1), date(2026, 11, 1))


def test_nombres_de_tabla_con_tres_niveles():
    assert Laboratorio("cat", "demo").tabla("oro", "dim_pais") == "cat.oro.dim_pais"


@pytest.mark.parametrize("catalogo", ["", "a b", "x`; DROP", "a.b"])
def test_rechaza_catalogos_no_validos(catalogo):
    with pytest.raises(ValueError):
        Laboratorio(catalogo, "demo")


def test_rechaza_un_perfil_desconocido():
    with pytest.raises(ValueError, match="completo"):
        Laboratorio("cat", "enorme")


def test_catalogo_de_todos_los_paises():
    paises = catalogos.paises()
    assert len(paises) == 249
    assert len({p["cod_pais"] for p in paises}) == 249
    assert set(catalogos.OPERACION) <= {p["cod_pais"] for p in paises}


def test_cada_pais_de_operacion_tiene_moneda_con_tasa():
    monedas = {p["cod_pais"]: p["moneda"] for p in catalogos.paises()}
    assert {monedas[c] for c in catalogos.OPERACION} <= set(catalogos.TASAS_BASE)


@pytest.mark.parametrize("perfil", PERFILES.values(), ids=lambda p: p.nombre)
def test_el_reparto_diario_suma_los_tickets_del_perfil(perfil):
    reparto = generador.reparto_diario(perfil)
    assert sum(r.tickets for r in reparto) == perfil.tickets
    assert all(r.tickets > 0 for r in reparto)
    assert [r.primero for r in reparto[1:]] == [r.primero + r.tickets for r in reparto[:-1]]


@pytest.mark.parametrize("perfil", PERFILES.values(), ids=lambda p: p.nombre)
def test_el_surtido_de_una_tienda_no_repite_productos(perfil):
    productos = {generador.producto_de_surtido(7, r, perfil.productos) for r in range(perfil.surtido)}
    assert len(productos) == perfil.surtido
