"""La exportación completa, del workspace simulado a la carpeta de destino."""

from datetime import UTC, datetime, timedelta

import pytest
from ontologia_publicada import Publicada

from lab_retail.exportacion import owl, proceso

AHORA = datetime(2027, 1, 1, 12, tzinfo=UTC)


@pytest.fixture
def publicada(lab):
    return Publicada(lab)


def exportar(p, destino, ahora=AHORA):
    return proceso.exportar(p.api, p.consultar, p.lab, destino, ahora=ahora)


def test_guarda_solo_owl_e_informa_las_cantidades(publicada, tmp_path):
    r = exportar(publicada, tmp_path)
    assert {a.name for a in r.archivos} == {"ontologia_retail.owl", "ontologia_retail.ttl"}
    assert all(a.stat().st_size > 0 and a.parent == tmp_path / "20270101_120000" for a in r.archivos)
    assert r.cantidades["Pages"] == 18 and r.cantidades["Indicadores"] == 31


def test_repetir_conserva_la_exportacion_anterior(publicada, tmp_path):
    exportar(publicada, tmp_path)
    exportar(publicada, tmp_path, ahora=AHORA + timedelta(seconds=1))
    assert len(list(tmp_path.iterdir())) == 2


def test_si_falta_algo_no_guarda_ningun_archivo(publicada, tmp_path, monkeypatch):
    original = owl.generar
    monkeypatch.setattr(owl, "generar", lambda modelo, base: {
        n: t.replace("GMROI", "") for n, t in original(modelo, base).items()
    })
    with pytest.raises(RuntimeError, match="GMROI"):
        exportar(publicada, tmp_path)
    assert list(tmp_path.iterdir()) == []
