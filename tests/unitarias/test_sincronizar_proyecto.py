import pytest
import sincronizar_proyecto as sp

OPCIONES = {"Todo": "a", "In Progress": "b", "Done": "c"}


@pytest.mark.parametrize(
    ("issue", "esperado"),
    [
        ({"state": "closed", "labels": [{"name": "estado:en-progreso"}]}, "terminado"),
        ({"state": "open", "labels": [{"name": "estado:en-progreso"}]}, "en-progreso"),
        ({"state": "open", "labels": [{"name": "feature"}]}, "pendiente"),
    ],
)
def test_estado_del_issue(issue, esperado):
    assert sp.estado_issue(issue) == esperado


def test_revision_usa_en_progreso_si_el_tablero_no_tiene_columna_de_revision():
    assert sp.opcion_para("en-revision", OPCIONES) == "b"


def test_revision_prefiere_su_propia_columna():
    assert sp.opcion_para("en-revision", {**OPCIONES, "In Review": "d"}) == "d"


def test_reconoce_columnas_en_espanol_sin_distinguir_mayusculas():
    assert sp.opcion_para("terminado", {"TERMINADO": "x"}) == "x"


def test_falla_con_mensaje_claro_si_no_hay_columna():
    with pytest.raises(ValueError, match="terminado"):
        sp.opcion_para("terminado", {"Otra": "x"})


def test_sin_token_no_hace_cambios(monkeypatch, capsys):
    monkeypatch.delenv("PROYECTO_TOKEN", raising=False)
    assert sp.principal() == 0
    assert "PROYECTO_TOKEN" in capsys.readouterr().out
