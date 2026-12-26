from datetime import date, timedelta

import pytest

from lab_retail.calendario import atributos_fecha, inicio_anio_fiscal


@pytest.mark.parametrize(
    ("anio", "inicio"),
    [(2023, date(2023, 1, 29)), (2024, date(2024, 2, 4)), (2025, date(2025, 2, 2)), (2026, date(2026, 2, 1))],
)
def test_inicio_del_anio_fiscal_nrf(anio, inicio):
    assert inicio_anio_fiscal(anio) == inicio


def test_2023_tiene_53_semanas_y_2024_tiene_52():
    assert (inicio_anio_fiscal(2024) - inicio_anio_fiscal(2023)).days == 53 * 7
    assert (inicio_anio_fiscal(2025) - inicio_anio_fiscal(2024)).days == 52 * 7


def test_segundo_trimestre_fiscal_de_2025():
    dias = [date(2025, 1, 1) + timedelta(d) for d in range(365)]
    atributos = {d: atributos_fecha(d) for d in dias}
    trimestre = [d for d, a in atributos.items() if (a["anio_fiscal"], a["trimestre_fiscal"]) == (2025, 2)]
    assert (trimestre[0], trimestre[-1]) == (date(2025, 5, 4), date(2025, 8, 2))


def test_enero_pertenece_al_anio_fiscal_anterior():
    atributos = atributos_fecha(date(2025, 1, 15))
    assert (atributos["anio_fiscal"], atributos["trimestre_fiscal"], atributos["mes_fiscal"]) == (2024, 4, 12)


def test_la_semana_53_queda_en_el_ultimo_periodo():
    atributos = atributos_fecha(date(2024, 2, 3))
    assert (atributos["semana_fiscal"], atributos["trimestre_fiscal"], atributos["mes_fiscal"]) == (53, 4, 12)


def test_los_meses_fiscales_siguen_el_patron_4_5_4():
    inicio = inicio_anio_fiscal(2025)
    meses = [atributos_fecha(inicio + timedelta(weeks=s))["mes_fiscal"] for s in range(13)]
    assert [meses.count(m) for m in (1, 2, 3)] == [4, 5, 4]
