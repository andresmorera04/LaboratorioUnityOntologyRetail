"""Aporte de certificar los esquemas: aciertos y capas usadas por Genie One con y sin esa certificación.

Los aciertos salen de `respuestas.csv`. Las capas salen del historial de consultas, y la auditoría dice a qué hora se
hizo cada pregunta y cada cambio de certificación.
"""

import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from math import comb

from lab_retail.configuracion import ESQUEMAS, Laboratorio
from lab_retail.evaluacion import CANAL_PRINCIPAL, Respuesta, es_correcta
from lab_retail.ontologia import CERTIFICACION, ESQUEMAS_CERTIFICABLES

CANAL_SIN_ESQUEMAS = "Genie One sin esquemas"
ANTES = "Antes"
CON_ESQUEMAS = "Después, con esquemas certificados"
SIN_ESQUEMAS = "Después, sin esquemas certificados"
PARCIAL = "Después, con parte de los esquemas certificados"
FASES = (ANTES, SIN_ESQUEMAS, CON_ESQUEMAS, PARCIAL)
AJENA = "ajena"
CAPAS = ("semantica", "oro", "plata", "bronce", "heredado")
MEJORA, EMPEORA, IGUAL = "Mejor con esquemas", "Peor con esquemas", "Igual"
SIGNIFICANCIA = 0.05


@dataclass(frozen=True)
class Cambio:
    """Un cambio en la certificación de un esquema, con su nombre completo."""

    momento: datetime
    esquema: str
    certificado: bool


@dataclass(frozen=True)
class Uso:
    """Capas que leyó Genie One para responder una pregunta."""

    momento: datetime
    usuario: str
    fase: str
    capas: frozenset[str]


# --- Consultas a las tablas de sistema ------------------------------------------------------------------------------


def consulta_preguntas(desde: str) -> str:
    return f"""SELECT event_time, user_identity.email FROM system.access.audit
WHERE event_date >= DATE'{desde}' AND service_name = 'genieChat' AND action_name = 'createGenieChatResponse'
ORDER BY event_time"""


def consulta_sentencias(desde: str) -> str:
    return f"""SELECT start_time, executed_by, statement_text FROM system.query.history
WHERE start_time >= DATE'{desde}' AND client_application = 'DatabricksGenie' AND execution_status = 'FINISHED'
ORDER BY start_time"""


def consulta_cambios(lab: Laboratorio, desde: str) -> str:
    esquemas = ", ".join(f"'{lab.esquema(e)}'" for e in ESQUEMAS_CERTIFICABLES)
    return f"""WITH eventos AS (
  SELECT event_time, action_name, to_json(request_params) AS parametros,
    coalesce(request_params['securable_full_name'], request_params['entity_name'],
      get_json_object(request_params['tag_assignment'], '$.entity_name')) AS esquema
  FROM system.access.audit
  WHERE event_date >= DATE'{desde}' AND service_name = 'unityCatalog' AND response.status_code = 200
    AND action_name IN ('UpdateTagSecurableAssignments', 'createEntityTagAssignment', 'updateEntityTagAssignment',
      'deleteEntityTagAssignment')
)
SELECT event_time, esquema, action_name, parametros FROM eventos
WHERE esquema IN ({esquemas}) AND parametros LIKE '%{CERTIFICACION}%' ORDER BY event_time"""


def consulta_estado(lab: Laboratorio) -> str:
    """Esquemas certificados en este momento."""
    return f"""SELECT schema_name FROM {lab.catalogo}.information_schema.schema_tags
WHERE tag_name = '{CERTIFICACION}' AND tag_value = 'certified'"""


def consulta_inicio_despues(lab: Laboratorio) -> str:
    return f"""SELECT created FROM {lab.catalogo}.information_schema.schemata WHERE schema_name = 'semantica'"""


# --- Capas usadas ---------------------------------------------------------------------------------------------------


def queda_certificado(accion: str, parametros: str) -> bool:
    """Interpreta un evento de auditoría, venga de la interfaz o de la API."""
    if accion == "deleteEntityTagAssignment":
        return False
    texto = parametros.replace("\\", "")
    if accion == "UpdateTagSecurableAssignments":
        altas = re.search(r'"add_tags":\[(.*?)\]', texto)
        texto = altas[1] if altas else ""
    return CERTIFICACION in texto and re.search(r'"(?:tag_)?value":"certified"', texto) is not None


def capas(sentencia: str, lab: Laboratorio) -> set[str]:
    """Capas del laboratorio que lee una consulta, más `ajena` si lee tablas de otros catálogos.

    Se ignoran las consultas de exploración, que no aportan datos a la respuesta.
    """
    texto = re.sub(r"/\*.*?\*/|--[^\n]*", " ", sentencia, flags=re.S)
    texto = re.sub(r"'[^']*'", "''", texto).replace("`", "").lower().strip()
    if not texto.startswith(("select", "with", "(")):
        return set()
    encontradas = set()
    for catalogo, esquema in re.findall(r"\b(?:from|join)\s+(\w+)\.(\w+)\.\w+", texto):
        if catalogo == lab.catalogo.lower() and esquema in ESQUEMAS:
            encontradas.add(esquema)
        elif catalogo != "system" and esquema != "information_schema":
            encontradas.add(AJENA)
    return encontradas


def fase(momento: datetime, inicio_despues: datetime | None, cambios: list[Cambio], lab: Laboratorio) -> str:
    """Caso al que pertenece una pregunta, según los esquemas certificados cuando se hizo."""
    if inicio_despues is None or momento < inicio_despues:
        return ANTES
    estado = {c.esquema: c.certificado for c in sorted(cambios, key=lambda c: c.momento) if c.momento <= momento}
    certificados = sum(estado.get(lab.esquema(e), False) for e in ESQUEMAS_CERTIFICABLES)
    return {0: SIN_ESQUEMAS, len(ESQUEMAS_CERTIFICABLES): CON_ESQUEMAS}.get(certificados, PARCIAL)


def usos(
    preguntas: list[tuple[datetime, str]],
    sentencias: list[tuple[datetime, str, str]],
    inicio_despues: datetime | None,
    cambios: list[Cambio],
    lab: Laboratorio,
) -> list[Uso]:
    """Atribuye cada consulta a la última pregunta que hizo ese usuario. Sustituye los correos por un número."""
    ordenadas = sorted(preguntas)
    numeros = {correo: f"Usuario {n}" for n, correo in enumerate(dict.fromkeys(c for _, c in ordenadas), start=1)}
    leidas = [set() for _ in ordenadas]
    for momento, correo, sentencia in sentencias:
        previas = [i for i, (hora, autor) in enumerate(ordenadas) if autor == correo and hora <= momento]
        if previas:
            leidas[previas[-1]] |= capas(sentencia, lab)
    return [
        Uso(hora, numeros[correo], fase(hora, inicio_despues, cambios, lab), frozenset(leidas[i]))
        for i, (hora, correo) in enumerate(ordenadas)
    ]


def resumir_usos(lista: list[Uso]) -> list[dict]:
    """Cuántas preguntas usaron cada capa, por caso y usuario. Una pregunta puede usar varias capas."""
    grupos = defaultdict(list)
    for uso in lista:
        grupos[uso.fase, uso.usuario].append(uso.capas)
    return [
        {
            "Caso": caso, "Usuario": usuario, "Preguntas": len(conjuntos),
            **{capa: sum(capa in c for c in conjuntos) for capa in CAPAS},
            "Solo datos ajenos": sum(c == {AJENA} for c in conjuntos),
            "Sin consultas": sum(not c for c in conjuntos),
        }
        for (caso, usuario), conjuntos in sorted(grupos.items(), key=lambda g: (FASES.index(g[0][0]), g[0][1]))
    ]


# --- Aciertos -------------------------------------------------------------------------------------------------------


def comparar(respuestas: list[Respuesta], verdad: dict[str, dict[str, float]]) -> list[dict]:
    """Aciertos por pregunta con y sin esquemas certificados. Omite las que no se hicieron en los dos casos."""
    aciertos = defaultdict(list)
    for r in respuestas:
        if r.escenario == "despues":
            aciertos[r.pregunta, r.canal].append(es_correcta(r, verdad))
    filas = []
    for pregunta in sorted({p for p, _ in aciertos}):
        con, sin = (aciertos.get((pregunta, canal)) for canal in (CANAL_PRINCIPAL, CANAL_SIN_ESQUEMAS))
        if not con or not sin:
            continue
        diferencia = sum(con) / len(con) - sum(sin) / len(sin)
        filas.append({
            "Pregunta": pregunta,
            "Con esquemas": f"{sum(con)} de {len(con)}",
            "Sin esquemas": f"{sum(sin)} de {len(sin)}",
            "Resultado": MEJORA if diferencia > 0 else EMPEORA if diferencia < 0 else IGUAL,
        })
    return filas


def conclusion(filas: list[dict]) -> str:
    """Prueba de signos exacta: qué tan probable es una diferencia así si certificar los esquemas no influyera."""
    if not filas:
        return "Faltan respuestas de alguno de los dos casos."
    mejoran = sum(f["Resultado"] == MEJORA for f in filas)
    empeoran = sum(f["Resultado"] == EMPEORA for f in filas)
    distintas = mejoran + empeoran
    if not distintas:
        return f"No hay ninguna diferencia de aciertos en las {len(filas)} preguntas comparadas."
    azar = min(1, 2 * sum(comb(distintas, k) for k in range(max(mejoran, empeoran), distintas + 1)) / 2**distintas)
    iguales = len(filas) - distintas
    conteo = f"{mejoran} preguntas mejoran, {empeoran} empeoran y {iguales} quedan igual (p = {azar:.2f})"
    if azar >= SIGNIFICANCIA:
        return f"{conteo}. La diferencia puede deberse a la variación normal de Genie One."
    return f"{conteo}. Certificar los esquemas {'mejora' if mejoran > empeoran else 'perjudica'} las respuestas."
