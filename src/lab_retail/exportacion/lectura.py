"""Lee del workspace la ontología publicada. Solo hace consultas: no modifica nada.

`consultar` recibe una sentencia SQL y devuelve sus filas como diccionarios.
"""

import json
import re
from collections.abc import Callable, Iterable

import yaml

from lab_retail.api import Api
from lab_retail.configuracion import Laboratorio
from lab_retail.exportacion.modelo import Columna, Dominio, Funcion, Medida, Ontologia, Pagina, Relacion, Tabla
from lab_retail.ontologia import CERTIFICACION, RUTA_ASIGNACION_UC, RUTA_DOMINIOS, RUTA_PAGES, leer_dominios

Consulta = Callable[[str], list[dict]]
SIN_DESPUES = "No hay {}. Ejecute primero el job del escenario después y repita la exportación."


def _dominios(api: Api) -> list[Dominio]:
    """Dominio principal y sus subdominios, incluidos los que se hayan creado desde la interfaz."""
    publicados = list(api.listar(RUTA_DOMINIOS, "domains"))
    nombre = leer_dominios()[0].nombre
    principal = next((d for d in publicados if d["tag_key"] == nombre), None)
    if principal is None:
        raise RuntimeError(SIN_DESPUES.format(f"un dominio llamado {nombre}"))
    propios = [principal] + [
        d for d in publicados
        if d is not principal
        # Sin jerarquía, el laboratorio publica los subdominios con el nombre del principal delante.
        and (d.get("parent_domain_id") == principal["domain_id"] or d["tag_key"].startswith(f"{nombre} "))
    ]
    return [
        Dominio(d["name"], d["tag_key"], d.get("subtitle") or "", d.get("description") or "",
                None if d is principal else principal["name"])
        for d in propios
    ]


def _menciona(texto: str, nombre: str) -> bool:
    return re.search(rf"(?<![\w.]){re.escape(nombre)}(?!\w)", texto) is not None


def _paginas(
    api: Api, dominios: list[Dominio], activos: list[str], indicadores: Iterable[Medida]
) -> tuple[list[Pagina], list[str]]:
    """Pages publicadas y avisos sobre las omitidas.

    La API no permite listar los enlaces de una page, así que la relación se obtiene de los nombres que cita su cuerpo.
    """
    paginas, avisos = [], []
    for dominio in dominios:
        filtro = {"filter": f'domain = "{dominio.id}"', "page_size": 100}
        for resumen in api.listar(RUTA_PAGES, "pages", filtro):
            if resumen.get("domain") != dominio.id:
                continue
            if resumen.get("state") != "PUBLISHED":
                avisos.append(f"Se omitió la page {resumen['display_name']}, que está en borrador.")
                continue
            page = api.pedir("GET", f"/api/2.0/knowledge/{resumen['name']}")
            cuerpo = page.get("body") or ""
            citados = tuple(a for a in activos if _menciona(cuerpo, a))
            paginas.append(
                Pagina(
                    page["display_name"], dominio.id, page.get("description") or "", cuerpo,
                    tuple(page.get("synonyms") or ()), citados,
                    tuple(i.id for i in indicadores if i.vista in citados and _menciona(cuerpo, i.nombre)),
                )
            )
    return sorted(paginas, key=lambda p: p.titulo), avisos


def _etiquetas(filas: Iterable[tuple[str, str]], por_nombre: dict[str, str]) -> tuple[tuple[str, ...], str]:
    """Separa las etiquetas de un objeto en dominios propios y certificación."""
    etiquetas = dict(filas)
    return tuple(sorted(por_nombre[e] for e in etiquetas if e in por_nombre)), etiquetas.get(CERTIFICACION) or ""


def _tablas(consultar: Consulta, lab: Laboratorio, por_nombre: dict[str, str]) -> list[Tabla]:
    informacion = f"{lab.catalogo}.information_schema"
    asignadas: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for f in consultar(f"SELECT schema_name, table_name, tag_name, tag_value FROM {informacion}.table_tags"):
        asignadas.setdefault((f["schema_name"], f["table_name"]), []).append((f["tag_name"], f["tag_value"]))
    esquemas = {
        f["schema_name"]: f["tag_value"]
        for f in consultar(f"SELECT schema_name, tag_name, tag_value FROM {informacion}.schema_tags")
        if f["tag_name"] == CERTIFICACION
    }
    columnas: dict[str, list[Columna]] = {}
    for f in consultar(
        f"SELECT table_name, column_name, full_data_type, comment FROM {informacion}.columns "
        "WHERE table_schema = 'oro' ORDER BY table_name, ordinal_position"
    ):
        columnas.setdefault(f["table_name"], []).append(
            Columna(f["column_name"], f["full_data_type"], f["comment"] or "")
        )
    llaves: dict[str, list[str]] = {}
    for f in consultar(
        f"SELECT k.constraint_name, k.table_name, k.column_name FROM {informacion}.table_constraints t "
        f"JOIN {informacion}.key_column_usage k USING (constraint_schema, constraint_name) "
        "WHERE t.constraint_type = 'PRIMARY KEY' AND t.constraint_schema = 'oro' ORDER BY k.ordinal_position"
    ):
        llaves.setdefault(f["table_name"], []).append(f["column_name"])

    tablas = []
    for f in consultar(f"SELECT table_schema, table_name, table_type, comment FROM {informacion}.tables"):
        esquema, nombre = f["table_schema"], f["table_name"]
        dominios, certificacion = _etiquetas(asignadas.get((esquema, nombre), ()), por_nombre)
        if not dominios:
            continue
        de_oro = esquema == "oro"
        tablas.append(
            Tabla(
                lab.tabla(esquema, nombre), f["table_type"], f["comment"] or "", dominios,
                certificacion or esquemas.get(esquema) or "",
                tuple(columnas.get(nombre, ())) if de_oro else (), tuple(llaves.get(nombre, ())) if de_oro else (),
            )
        )
    return sorted(tablas, key=lambda t: t.nombre)


def _relaciones(consultar: Consulta, lab: Laboratorio, tablas: list[Tabla]) -> list[Relacion]:
    informacion = f"{lab.catalogo}.information_schema"
    filas = consultar(
        "SELECT k.constraint_name, k.table_name, k.column_name, p.table_name AS destino "
        f"FROM {informacion}.referential_constraints r "
        f"JOIN {informacion}.key_column_usage k USING (constraint_schema, constraint_name) "
        f"JOIN {informacion}.table_constraints p "
        "ON p.constraint_schema = r.unique_constraint_schema AND p.constraint_name = r.unique_constraint_name "
        "WHERE r.constraint_schema = 'oro' ORDER BY k.constraint_name, k.ordinal_position"
    )
    exportadas = {t.nombre for t in tablas}
    agrupadas: dict[str, tuple[str, str, list[str]]] = {}
    for f in filas:
        origen, destino = lab.tabla("oro", f["table_name"]), lab.tabla("oro", f["destino"])
        if {origen, destino} <= exportadas:
            agrupadas.setdefault(f["constraint_name"], (origen, destino, []))[2].append(f["column_name"])
    return [Relacion(o, tuple(c), d) for _, (o, d, c) in sorted(agrupadas.items())]


def _medidas(consultar: Consulta, tablas: list[Tabla]) -> tuple[list[Medida], list[Medida]]:
    """Indicadores y dimensiones, según la definición YAML vigente de cada metric view."""
    indicadores, dimensiones = [], []
    for vista in (t.nombre for t in tablas if t.tipo == "METRIC_VIEW"):
        fila = consultar(f"DESCRIBE TABLE EXTENDED {vista} AS JSON")[0]
        definicion = yaml.safe_load(json.loads(fila["json_metadata"])["view_text"])
        campos = definicion.get("fields") or definicion.get("dimensions") or ()
        for destino, elementos in ((indicadores, definicion.get("measures") or ()), (dimensiones, campos)):
            destino.extend(
                Medida(
                    e["name"], vista, e.get("display_name") or e["name"], e.get("comment") or "", str(e["expr"]),
                    tuple(str(s) for s in e.get("synonyms") or ()),
                )
                for e in elementos
            )
    return indicadores, dimensiones


def _funciones(api: Api, consultar: Consulta, lab: Laboratorio, por_nombre: dict[str, str]) -> list[Funcion]:
    informacion = f"{lab.catalogo}.information_schema"
    parametros: dict[str, list[Columna]] = {}
    for f in consultar(
        f"SELECT specific_name, parameter_name, full_data_type FROM {informacion}.parameters "
        "WHERE specific_schema = 'semantica' ORDER BY specific_name, ordinal_position"
    ):
        parametros.setdefault(f["specific_name"], []).append(Columna(f["parameter_name"], f["full_data_type"], ""))
    funciones = []
    for f in consultar(
        f"SELECT routine_name, comment FROM {informacion}.routines WHERE routine_schema = 'semantica'"
    ):
        nombre = lab.tabla("semantica", f["routine_name"])
        # information_schema.routine_tags no se puede consultar, por lo que se usa la API.
        asignaciones = api.listar(f"{RUTA_ASIGNACION_UC}/functions/{nombre}/tags", "tag_assignments")
        dominios, certificacion = _etiquetas(
            ((a["tag_key"], a.get("tag_value") or "") for a in asignaciones), por_nombre
        )
        if dominios:
            funciones.append(
                Funcion(nombre, f["comment"] or "", tuple(parametros.get(f["routine_name"], ())), dominios,
                        certificacion)
            )
    return sorted(funciones, key=lambda f: f.nombre)


def leer(api: Api, consultar: Consulta, lab: Laboratorio) -> Ontologia:
    dominios = _dominios(api)
    por_nombre = {d.nombre: d.id for d in dominios}
    tablas = _tablas(consultar, lab, por_nombre)
    funciones = _funciones(api, consultar, lab, por_nombre)
    indicadores, dimensiones = _medidas(consultar, tablas)
    paginas, avisos = _paginas(api, dominios, [o.nombre for o in (*tablas, *funciones)], indicadores)
    if not paginas:
        raise RuntimeError(SIN_DESPUES.format("pages publicadas"))
    return Ontologia(
        lab.catalogo, tuple(dominios), tuple(paginas), tuple(tablas), tuple(_relaciones(consultar, lab, tablas)),
        tuple(indicadores), tuple(dimensiones), tuple(funciones), tuple(avisos),
    )
