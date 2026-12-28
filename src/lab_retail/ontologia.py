"""Dominios, pages, etiquetas y certificación en Unity Ontology.

El contenido vive en `ontologia/` y lo puede revisar cualquier persona. Si el workspace no permite crear estos objetos
por API, `publicar` no se detiene: devuelve los pasos pendientes para completarlos desde Ontology Manager.
"""

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from lab_retail.api import Api, codigo_error
from lab_retail.configuracion import Laboratorio

RAIZ = Path(__file__).resolve().parents[2] / "ontologia"
RUTA_DOMINIOS = "/api/2.0/domains"
RUTA_PAGES = "/api/2.0/knowledge/pages"
RUTA_ETIQUETAS = "/api/2.1/tag-policies"
RUTA_ASIGNACION_UC = "/api/2.1/unity-catalog/entity-tag-assignments"
RUTA_ASIGNACION_WS = "/api/2.0/entity-tag-assignments"
CERTIFICACION = "system.certification_status"
ESQUEMAS_CERTIFICABLES = ("semantica", "plata", "oro")
FUNCIONES = ("crecimiento_ventas_comparables", "clientes_activos")


@dataclass(frozen=True)
class Dominio:
    clave: str
    nombre: str
    subtitulo: str
    descripcion: str
    icono: str
    activos: tuple[str, ...]


@dataclass(frozen=True)
class Pagina:
    titulo: str
    dominio: str
    descripcion: str
    sinonimos: tuple[str, ...]
    activos: tuple[str, ...]
    cuerpo: str


@dataclass
class Resultado:
    """Resumen de una publicación.

    `etiquetas` guarda los dominios asignados a cada activo y `pendientes`, lo que una persona debe completar en la
    interfaz.
    """

    dominios: dict[str, dict] = field(default_factory=dict)
    paginas: dict[str, str] = field(default_factory=dict)
    etiquetas: dict[str, list[str]] = field(default_factory=dict)
    pendientes: list[str] = field(default_factory=list)


def leer_dominios(raiz: Path = RAIZ) -> list[Dominio]:
    datos = yaml.safe_load((raiz / "dominios.yaml").read_text(encoding="utf-8"))
    return [Dominio(**{**d, "activos": tuple(d["activos"])}) for d in datos]


def leer_paginas(lab: Laboratorio, raiz: Path = RAIZ) -> list[Pagina]:
    """Lee cada archivo Markdown: encabezado YAML entre `---` y cuerpo. Sustituye {catalogo} por el catálogo real."""
    paginas = []
    for archivo in sorted((raiz / "paginas").glob("*.md")):
        _, encabezado, cuerpo = archivo.read_text(encoding="utf-8").split("---\n", 2)
        datos = yaml.safe_load(encabezado)
        paginas.append(
            Pagina(
                datos["titulo"], datos["dominio"], datos["descripcion"],
                tuple(str(s) for s in datos["sinonimos"]), tuple(datos["activos"]),
                cuerpo.strip().replace("{catalogo}", lab.catalogo),
            )
        )
    return paginas


# --- Etiquetas y certificación --------------------------------------------------------------------------------------


def crear_etiqueta(api: Api, clave: str, descripcion: str) -> None:
    try:
        api.pedir("POST", RUTA_ETIQUETAS, {"tag_key": clave, "description": descripcion})
    except Exception as error:
        if codigo_error(error) not in ("ALREADY_EXISTS", "RESOURCE_ALREADY_EXISTS"):
            raise


def _ruta_etiqueta(ruta: str, tipo: str, objeto: str, clave: str) -> str:
    """Ruta de una asignación. La clave se codifica porque los subdominios contienen una barra."""
    return f"{ruta}/{tipo}/{objeto}/tags/{clave.replace('/', '%2F')}"


def etiquetar(api: Api, tipo: str, objeto: str, clave: str, valor: str | None = None) -> None:
    """Etiqueta un objeto de Unity Catalog (schemas, tables, functions) o del workspace (dashboards, geniespaces)."""
    es_workspace = tipo in ("dashboards", "geniespaces")
    ruta = RUTA_ASIGNACION_WS if es_workspace else RUTA_ASIGNACION_UC
    cuerpo = {"entity_type": tipo, "entity_id" if es_workspace else "entity_name": objeto, "tag_key": clave}
    if valor is not None:
        cuerpo["tag_value"] = valor
    try:
        api.pedir("POST", ruta, cuerpo)
    except Exception as error:
        if codigo_error(error) not in ("ALREADY_EXISTS", "RESOURCE_ALREADY_EXISTS"):
            raise
        if valor is not None:
            api.pedir("PATCH", _ruta_etiqueta(ruta, tipo, objeto, clave), cuerpo, {"update_mask": "tag_value"})


def quitar_etiqueta(api: Api, tipo: str, objeto: str, clave: str) -> None:
    """Quita una etiqueta. No hace nada si el objeto no la tiene."""
    ruta = RUTA_ASIGNACION_WS if tipo in ("dashboards", "geniespaces") else RUTA_ASIGNACION_UC
    try:
        api.pedir("DELETE", _ruta_etiqueta(ruta, tipo, objeto, clave))
    except Exception as error:
        if "NOT_FOUND" not in codigo_error(error) and "DOES_NOT_EXIST" not in codigo_error(error):
            raise


def _tipo_activo(activo: str) -> str:
    return "functions" if activo in FUNCIONES else "tables"


def _objeto(lab: Laboratorio, activo: str) -> tuple[str, str]:
    """Tipo y nombre completo de un activo escrito como `esquema.nombre`."""
    esquema, nombre = activo.split(".")
    return _tipo_activo(nombre), lab.tabla(esquema, nombre)


def _asignar_dominio(api: Api, lab: Laboratorio, resultado: Resultado, activo: str, etiqueta: str) -> None:
    etiquetar(api, *_objeto(lab, activo), etiqueta)
    resultado.etiquetas.setdefault(activo, []).append(etiqueta)


# --- Dominios -------------------------------------------------------------------------------------------------------


def _crear_dominio(api: Api, dominio: Dominio, etiqueta: str, padre: str | None) -> dict:
    crear_etiqueta(api, etiqueta, f"Dominio {dominio.nombre} del laboratorio de Unity Ontology para retail")
    cuerpo = {
        "tag_key": etiqueta,
        "subtitle": dominio.subtitulo,
        "description": dominio.descripcion,
        "icon": {"name": dominio.icono, "color": "#1B5E8C"},
        "draft": False,
    }
    if padre:
        cuerpo["parent_domain_id"] = padre
    return api.pedir("POST", RUTA_DOMINIOS, cuerpo)


def _asegurar_dominio(api: Api, dominio: Dominio, existentes: dict[str, dict], raiz: Dominio, padre: dict | None):
    """Devuelve el dominio, creado o actualizado.

    La documentación nombra los subdominios como `Padre/Hijo`, pero las etiquetas gobernadas no admiten la barra. Se
    prueba primero la forma jerárquica y, si el servicio la rechaza, se crea un dominio de primer nivel.
    """
    if padre is None:
        candidatas = [(dominio.nombre, None)]
    else:
        candidatas = [
            (f"{raiz.nombre}/{dominio.nombre}", padre["domain_id"]),
            (f"{raiz.nombre} {dominio.nombre}", padre["domain_id"]),
            (f"{raiz.nombre} {dominio.nombre}", None),
        ]
    for etiqueta, _ in candidatas:
        if etiqueta in existentes:
            actual = existentes[etiqueta]
            cambios = {"subtitle": dominio.subtitulo, "description": dominio.descripcion, "draft": False}
            api.pedir("PATCH", f"/api/2.0/{actual['name']}", cambios, {"update_mask": ",".join(cambios)})
            return actual
    ultimo_error = None
    for etiqueta, id_padre in candidatas:
        try:
            return _crear_dominio(api, dominio, etiqueta, id_padre)
        except Exception as error:
            if codigo_error(error) == "PERMISSION_DENIED":
                raise
            ultimo_error = error
    raise ultimo_error


# --- Pages ----------------------------------------------------------------------------------------------------------


def _publicar_pagina(api: Api, pagina: Pagina, dominio: dict, existentes: dict[str, str]) -> str:
    cuerpo = {
        "domain": dominio["name"],
        "display_name": pagina.titulo,
        "description": pagina.descripcion,
        "synonyms": list(pagina.sinonimos),
        "body": pagina.cuerpo,
        "state": "PUBLISHED",
    }
    if pagina.titulo in existentes:
        nombre = existentes[pagina.titulo]
        api.pedir("PATCH", f"/api/2.0/knowledge/{nombre}", {**cuerpo, "name": nombre},
                  {"update_mask": ",".join(cuerpo)})
        return nombre
    return api.pedir("POST", RUTA_PAGES, cuerpo)["name"]


def _enlazar(api: Api, lab: Laboratorio, pagina: str, activo: str, metastore: str) -> None:
    api.pedir(
        "POST",
        f"/api/2.0/knowledge/{pagina}/asset-link-categories/RELATED_ASSETS/asset-links",
        {
            "asset_type": "ASSET_TYPE_UC_TABLE",
            "asset_scope_id": metastore,
            "asset_id": lab.tabla("semantica", activo),
        },
    )


# --- Publicación ----------------------------------------------------------------------------------------------------


def intentar(resultado: Resultado, descripcion: str, accion):
    """Ejecuta un paso. Si falla, lo anota como pendiente con el motivo y sigue con los demás."""
    try:
        return accion()
    except Exception as error:
        detalle = str(error).splitlines()[0][:200]
        resultado.pendientes.append(f"{descripcion}. Motivo: {codigo_error(error) or type(error).__name__}: {detalle}")
        return None


def publicar(api: Api, lab: Laboratorio, metastore: str, raiz: Path = RAIZ) -> Resultado:
    """Crea o actualiza dominios y pages, y relaciona los activos oficiales."""
    resultado = Resultado()
    dominios = leer_dominios(raiz)
    principal = dominios[0]
    existentes = intentar(
        resultado, "Consultar los dominios existentes",
        lambda: {d["tag_key"]: d for d in api.listar(RUTA_DOMINIOS, "domains")},
    ) or {}
    for dominio in dominios:
        padre = resultado.dominios.get(principal.clave) if dominio is not principal else None
        if dominio is not principal and padre is None:
            resultado.pendientes.append(f"Crear el subdominio {dominio.nombre}. Motivo: falta {principal.nombre}")
            continue
        creado = intentar(
            resultado, f"Crear y publicar el dominio {dominio.nombre}",
            lambda d=dominio, p=padre: _asegurar_dominio(api, d, existentes, principal, p),
        )
        if not creado:
            continue
        resultado.dominios[dominio.clave] = creado
        for activo in dominio.activos:
            intentar(
                resultado, f"Añadir {activo} al dominio {dominio.nombre}",
                lambda a=activo, c=creado: _asignar_dominio(api, lab, resultado, a, c["tag_key"]),
            )

    paginas_por_dominio: dict[str, dict[str, str]] = {}
    for pagina in leer_paginas(lab, raiz):
        dominio = resultado.dominios.get(pagina.dominio)
        if dominio is None:
            resultado.pendientes.append(f"Publicar la page {pagina.titulo}. Motivo: falta su dominio")
            continue
        if pagina.dominio not in paginas_por_dominio:
            paginas_por_dominio[pagina.dominio] = intentar(
                resultado, f"Consultar las pages de {pagina.dominio}",
                lambda d=dominio: {
                    p["display_name"]: p["name"]
                    for p in api.listar(RUTA_PAGES, "pages", {"filter": f'domain = "{d["name"]}"', "page_size": 100})
                    if p.get("domain") == d["name"]
                },
            ) or {}
        nombre = intentar(
            resultado, f"Publicar la page {pagina.titulo}",
            lambda p=pagina, d=dominio: _publicar_pagina(api, p, d, paginas_por_dominio[p.dominio]),
        )
        if not nombre:
            continue
        resultado.paginas[pagina.titulo] = nombre
        for activo in pagina.activos:
            if activo not in FUNCIONES:
                intentar(
                    resultado, f"Relacionar {activo} con la page {pagina.titulo}",
                    lambda n=nombre, a=activo: _enlazar(api, lab, n, a, metastore),
                )
    return resultado


def certificar(api: Api, lab: Laboratorio, resultado: Resultado, tablero: str | None, agente: str | None) -> None:
    """Certifica los esquemas y activos oficiales, y marca como obsoletas las vistas y el tablero heredados."""
    from lab_retail import heredado, semantica, tableros

    for esquema in ESQUEMAS_CERTIFICABLES:
        intentar(
            resultado, f"Certificar el esquema {esquema}",
            lambda e=esquema: etiquetar(api, "schemas", lab.esquema(e), CERTIFICACION, "certified"),
        )
    oficiales = [*semantica.metric_views(lab), *FUNCIONES]
    for activo in oficiales:
        intentar(
            resultado, f"Certificar {activo}",
            lambda a=activo: etiquetar(api, _tipo_activo(a), lab.tabla("semantica", a), CERTIFICACION, "certified"),
        )
    for vista in heredado.vistas(lab):
        intentar(
            resultado, f"Marcar como obsoleta la vista {vista}",
            lambda v=vista: etiquetar(api, "tables", lab.tabla("heredado", v), CERTIFICACION, "deprecated"),
        )
    tablero_heredado = intentar(
        resultado, "Buscar el tablero heredado", lambda: tableros.buscar(api, tableros.NOMBRE_HEREDADO)
    )
    principal = resultado.dominios.get("raiz")
    for tipo, objeto, estado in (
        ("dashboards", tablero, "certified"),
        ("geniespaces", agente, "certified"),
        ("dashboards", tablero_heredado, "deprecated"),
    ):
        if not objeto:
            continue
        intentar(
            resultado, f"Marcar {tipo}/{objeto} como {estado}",
            lambda t=tipo, o=objeto, e=estado: etiquetar(api, t, o, CERTIFICACION, e),
        )
        if estado == "certified" and principal:
            intentar(
                resultado, f"Añadir {tipo}/{objeto} al dominio principal",
                lambda t=tipo, o=objeto: etiquetar(api, t, o, principal["tag_key"]),
            )


def certificar_esquemas(api: Api, lab: Laboratorio, certificado: bool) -> None:
    """Certifica los esquemas semantica, plata y oro, o les quita la certificación. No toca los demás activos."""
    for esquema in ESQUEMAS_CERTIFICABLES:
        if certificado:
            etiquetar(api, "schemas", lab.esquema(esquema), CERTIFICACION, "certified")
        else:
            quitar_etiqueta(api, "schemas", lab.esquema(esquema), CERTIFICACION)


def _etiquetas_actuales(api: Api, tipo: str, objeto: str) -> dict[str, str | None]:
    asignaciones = api.listar(f"{RUTA_ASIGNACION_UC}/{tipo}/{objeto}/tags", "tag_assignments")
    return {a["tag_key"]: a.get("tag_value") for a in asignaciones}


def comprobar(api: Api, lab: Laboratorio, resultado: Resultado, raiz: Path = RAIZ) -> list[str]:
    """Lee las etiquetas del catálogo y devuelve lo que falta en los esquemas y activos oficiales."""
    esperados: dict[str, list[str]] = {}
    for dominio in leer_dominios(raiz):
        publicado = resultado.dominios.get(dominio.clave)
        for activo in dominio.activos:
            esperados.setdefault(activo, []).append(publicado["tag_key"] if publicado else dominio.nombre)
    objetos = {e: ("schemas", lab.esquema(e)) for e in ESQUEMAS_CERTIFICABLES}
    objetos |= {activo: _objeto(lab, activo) for activo in esperados}
    faltantes = []
    for nombre, (tipo, objeto) in objetos.items():
        try:
            actuales = _etiquetas_actuales(api, tipo, objeto)
        except Exception as error:
            faltantes.append(f"{nombre}: no se pudieron leer sus etiquetas ({codigo_error(error) or error})")
            continue
        faltantes += [f"{nombre}: falta el dominio {e}" for e in esperados.get(nombre, []) if e not in actuales]
        certificable = tipo == "schemas" or nombre.startswith("semantica.")
        if certificable and actuales.get(CERTIFICACION) != "certified":
            faltantes.append(f"{nombre}: falta la certificación")
    return faltantes


def documento_para_importar(lab: Laboratorio, raiz: Path = RAIZ) -> str:
    """Todas las pages en un solo Markdown, listo para la opción de importar conocimiento de Ontology Manager."""
    nombres = {d.clave: d.nombre for d in leer_dominios(raiz)}
    partes = ["# Reglas de negocio de Andina Retail"]
    for p in leer_paginas(lab, raiz):
        partes.append(
            f"# {p.titulo}\n\nDominio: {nombres[p.dominio]}\n\nDescripción: {p.descripcion}\n\n"
            f"Sinónimos: {', '.join(p.sinonimos)}\n\n{p.cuerpo}"
        )
    return "\n\n".join(partes) + "\n"


# --- Retiro ---------------------------------------------------------------------------------------------------------


def retirar(api: Api, lab: Laboratorio, raiz: Path = RAIZ) -> list[str]:
    """Elimina solo los dominios del laboratorio, con sus pages, y sus etiquetas. Devuelve lo que no pudo eliminar.

    Las etiquetas se quitan primero de cada activo: al eliminar una etiqueta gobernada, sus asignaciones permanecen.
    """
    resultado = Resultado()
    dominios = leer_dominios(raiz)
    principal = dominios[0].nombre
    propias = {principal: dominios[0]}
    for dominio in dominios[1:]:
        propias |= dict.fromkeys((f"{principal}/{dominio.nombre}", f"{principal} {dominio.nombre}"), dominio)
    encontrados = intentar(
        resultado, "Consultar los dominios",
        lambda: [d for d in api.listar(RUTA_DOMINIOS, "domains") if d["tag_key"] in propias],
    ) or []
    # Los subdominios se eliminan antes que el dominio principal.
    for dominio in sorted(encontrados, key=lambda d: d["tag_key"] == principal):
        etiqueta = dominio["tag_key"]
        for activo in propias[etiqueta].activos:
            intentar(
                resultado, f"Quitar la etiqueta {etiqueta} de {activo}",
                lambda a=activo, e=etiqueta: quitar_etiqueta(api, *_objeto(lab, a), e),
            )
        intentar(
            resultado, f"Eliminar el dominio {etiqueta}",
            lambda d=dominio: api.pedir("DELETE", f"/api/2.0/{d['name']}", consulta={"force": "true"}),
        )
        intentar(
            resultado, f"Eliminar la etiqueta {etiqueta}",
            lambda e=etiqueta: api.pedir("DELETE", f"{RUTA_ETIQUETAS}/{e.replace('/', '%2F')}"),
        )
    return resultado.pendientes
