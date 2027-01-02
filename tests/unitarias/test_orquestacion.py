from pathlib import Path

import pytest
from api_simulada import ApiSimulada

from lab_retail import orquestacion as o

NOTEBOOKS = Path(__file__).resolve().parents[2] / "notebooks"


@pytest.fixture
def jobs(lab):
    return o.definiciones(lab, "/Workspace/lab/notebooks", "wh1")


def niveles(tareas):
    """Agrupa las tareas que pueden coincidir en el tiempo, según sus dependencias."""
    nivel = {}
    for t in tareas:  # las tareas están declaradas en orden de dependencia
        nivel[t["task_key"]] = 1 + max((nivel[d["task_key"]] for d in t["depends_on"]), default=0)
    return [list(nivel.values()).count(n) for n in set(nivel.values())]


def test_hay_un_job_por_escenario_y_otro_para_exportar_y_respetan_el_limite_de_tareas(jobs):
    assert set(jobs) == {o.ANTES, o.DESPUES, o.EXPORTAR}
    for job in jobs.values():
        assert max(niveles(job["tasks"])) <= 5
        assert job["max_concurrent_runs"] == 1


def test_las_tareas_usan_notebooks_que_existen_y_computo_serverless(jobs):
    for job in jobs.values():
        for t in job["tasks"]:
            assert (NOTEBOOKS / (t["notebook_task"]["notebook_path"].rsplit("/", 1)[1] + ".py")).exists()
            assert not {"new_cluster", "existing_cluster_id", "job_cluster_key"} & set(t)


def test_el_antes_no_crea_nada_del_despues(jobs):
    notebooks = [t["notebook_task"]["notebook_path"][-20:] for t in jobs[o.ANTES]["tasks"]]
    assert not [n for n in notebooks if "semantica" in n or "ontologia" in n or "agente" in n]


def test_los_jobs_reciben_catalogo_perfil_y_warehouse(jobs, lab):
    for job in jobs.values():
        assert {p["name"]: p["default"] for p in job["parameters"]} == {
            "catalogo": lab.catalogo, "perfil": lab.nombre_perfil, "warehouse_id": "wh1",
        }


def test_publicar_dos_veces_no_duplica_los_jobs(lab):
    api = ApiSimulada()
    primero = o.publicar(api, lab, "/notebooks")
    assert o.publicar(api, lab, "/otra") == primero
    assert api.cuantas("POST", "/jobs/create") == 3
    assert api.recursos[f"{o.RUTA}/list/{primero[o.ANTES]}"]["settings"]["tasks"][0]["notebook_task"][
        "notebook_path"
    ].startswith("/otra/")


def test_cada_capa_espera_a_todas_las_cargas_de_la_anterior(jobs):
    depende = {t["task_key"]: {d["task_key"] for d in t["depends_on"]} for j in jobs.values() for t in j["tasks"]}
    assert depende["plata"] == {"bronce_ventas", "bronce_operacion"}
    assert (depende["oro"], depende["escenario_antes"]) == ({"plata"}, {"oro"})
    assert depende["ontologia"] == {"agente_y_tablero"}
    assert depende["agente_y_tablero"] == depende["validar"] == {"capa_semantica"}
