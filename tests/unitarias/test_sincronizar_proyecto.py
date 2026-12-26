from datetime import date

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


ITERACIONES = [
    {"id": "i1", "title": "Iteration 1", "startDate": "2026-12-12", "duration": 14},
    {"id": "i2", "title": "Iteration 2", "startDate": "2026-12-26", "duration": 14},
]


@pytest.mark.parametrize(
    ("dia", "esperada"), [("2026-12-25", "i1"), ("2026-12-26", "i2"), ("2027-01-08", "i2"), ("2027-01-09", None)]
)
def test_iteracion_vigente(dia, esperada):
    assert sp.iteracion_vigente(ITERACIONES, date.fromisoformat(dia)) == esperada


@pytest.fixture
def tablero(monkeypatch):
    """Tablero con dos issues: el 1 no tiene iteración y el 2 ya está en otra."""
    cambios = []
    campos = {
        "id": "p",
        "estado": {"id": "campo-estado", "options": [{"id": "c", "name": "Done"}]},
        "iteracion": {
            "id": "campo-iteracion",
            "configuration": {"iterations": [{**ITERACIONES[0], "startDate": "2000-01-01", "duration": 99999}]},
        },
    }

    def graphql(token, consulta, **variables):
        if consulta == sp.CONSULTA_PROYECTO:
            return {"user": {"projectV2": campos}}
        if consulta == sp.AGREGAR:
            actual = {"iterationId": "otra"} if variables["contenido"] == "nodo2" else None
            return {"addProjectV2ItemById": {"item": {"id": "item-" + variables["contenido"], "iteracion": actual}}}
        cambios.append((variables["item"], variables["campo"], variables["valor"]))

    issues = [{"number": n, "node_id": f"nodo{n}", "state": "closed", "labels": []} for n in (1, 2)]
    monkeypatch.setattr(sp, "_graphql", graphql)
    monkeypatch.setattr(sp, "_issues", lambda *_: issues)
    for nombre, valor in {"PROYECTO_TOKEN": "x", "GITHUB_TOKEN": "x", "PROYECTO_PROPIETARIO": "d",
                          "PROYECTO_NUMERO": "6", "GITHUB_REPOSITORY": "d/r"}.items():
        monkeypatch.setenv(nombre, valor)
    return campos, cambios


def test_asigna_la_iteracion_vigente_solo_a_quien_no_tiene(tablero):
    _, cambios = tablero
    assert sp.principal() == 0
    assert [c for c in cambios if c[1] == "campo-iteracion"] == [
        ("item-nodo1", "campo-iteracion", {"iterationId": "i1"})
    ]
    assert len([c for c in cambios if c[1] == "campo-estado"]) == 2


def test_un_tablero_sin_iteraciones_solo_recibe_el_estado(tablero, capsys):
    campos, cambios = tablero
    campos["iteracion"] = None
    assert sp.principal() == 0
    assert {c[1] for c in cambios} == {"campo-estado"}
    assert "iteración" in capsys.readouterr().out
