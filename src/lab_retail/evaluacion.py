"""Puntuación de las respuestas de Genie One que una persona registró en un CSV.

Mide dos cosas: exactitud, frente a la verdad de referencia, y consistencia, entre repeticiones de la misma pregunta.
"""

import csv
import io
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from lab_retail.preguntas import PREGUNTAS
from lab_retail.referencia import CLAVE_UNICA

ESCENARIOS = ("antes", "despues")
CANAL_PRINCIPAL = "Genie One"
CANALES = (CANAL_PRINCIPAL, "Genie Agent")
TODOS_LOS_CANALES = "Todos los canales"
TODOS_LOS_USUARIOS = "Todos"
COLUMNAS = ("escenario", "canal", "ronda", "pregunta", "elemento", "valor")
COLUMNA_USUARIO = "usuario"  # opcional al leer: los archivos anteriores pueden no tenerla
TOLERANCIA = 0.01
TOLERANCIA_REDONDEO = 0.05
ESCALAS = {
    "mil millones": 1e9, "miles de millones": 1e9, "billion": 1e9, "bn": 1e9, "b": 1e9, "billones": 1e12,
    "millones": 1e6, "millon": 1e6, "million": 1e6, "mm": 1e6, "m": 1e6, "mil": 1e3, "k": 1e3,
}
_NUMERO = re.compile(
    r"(?P<signo>[-−]?)\s*(?:us\$|usd|\$)?\s*(?P<numero>\d[\d.,]*(?:\s\d{3}\b[\d.,]*)*)\s*"
    rf"(?P<escala>(?:{'|'.join(sorted(ESCALAS, key=len, reverse=True))})\b)?"
)


# Periodos: números que indican cuándo, y no cuánto. Se aplican al texto sin tildes y en minúsculas.
_MES = "(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre)"
_ANIO = r"(?<![\d.,$])(?:19|20)\d{2}(?!\d|[.,]\d)"
_UNIDAD = r"(?:%|por ciento|usd|us\$|\$|dolares|veces|clientes)"
_PERIODO = re.compile(
    "|".join((
        r"(?<!\d)\d{4}-\d{1,2}-\d{1,2}(?!\d)",
        r"(?<!\d)\d{1,2}[/-]\d{1,2}[/-]\d{4}(?!\d)",
        rf"(?<![\d.,])\d{{1,2}}\s+(?:de\s+)?{_MES}\b",
        rf"\b{_MES}\s+\d{{1,2}},?\s+\d{{4}}\b",
        r"\b(?:[qt][1-4]|fy\d{2,4})\b",
        r"\btrimestre\s+[1-4]\b",
        r"\b4-5-4\b",
        r"(?<![\d.,])\d{1,3}\s+(?:dias|semanas|meses|trimestres|anos)\b",
        rf"\b(?:en|de|del|a|al|desde|hasta|ano|vs\.?|contra|entre|y)\s+{_ANIO}",
        # Sin preposición, un año seguido de una unidad es una cifra: "2025 clientes".
        rf"(?<!usd )(?<!\$ ){_ANIO}(?!\s*(?:{'|'.join(ESCALAS)}|{_UNIDAD})(?![a-z])(?!\s*\d))",
    ))
)
_SOLO_NUMERO = re.compile(rf"{_UNIDAD}?\s*[-−]?\s*{_UNIDAD}?\s*\d[\d.,\s]*{_UNIDAD}?\.?")
# Cómo se reconoce la unidad de la pregunta, antes o después del número.
_MARCAS = {
    "%": ("", r"\s*(?:%|por ciento)"),
    "USD": (r"(?:usd|\$)\s*$", r"\s*(?:de\s+)?(?:usd|us\$|\$|dolares)"),
    "clientes": ("", r"\s*(?:de\s+)?clientes"),
    "veces": ("", r"\s*veces"),
}


@dataclass(frozen=True)
class Numero:
    """Un número leído de un texto. `redondeo` es media unidad de su última cifra visible."""

    valor: float
    redondeo: float


@dataclass(frozen=True)
class Respuesta:
    escenario: str
    canal: str
    ronda: str
    pregunta: str
    valores: tuple[tuple[str, str], ...]  # (elemento, texto registrado)
    usuario: str = ""


@dataclass(frozen=True)
class Indicador:
    escenario: str
    canal: str
    respuestas: int
    exactitud: float
    preguntas_repetidas: int
    consistencia: float | None  # None si ninguna pregunta se repitió
    usuario: str = TODOS_LOS_USUARIOS


def _normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto.casefold().replace("\u00a0", " "))
    return "".join(c for c in sin_tildes if not unicodedata.combining(c)).strip()


# --- Lectura de números ---------------------------------------------------------------------------------------------


def _decimales_posibles(numero: str) -> list[tuple[str, int]]:
    """Cifras y cantidad de decimales según cada forma válida de leer los separadores."""
    numero = re.sub(r"\s", "", numero).strip(".,")
    separadores = [c for c in numero if c in ".,"]
    cifras = re.sub(r"[.,]", "", numero)
    if not separadores:
        return [(cifras, 0)]
    finales = len(numero) - max(numero.rfind("."), numero.rfind(",")) - 1
    if len(set(separadores)) == 2:
        return [(cifras, finales)]
    if len(separadores) > 1:
        return [(cifras, 0)]
    # Un solo separador con tres cifras detrás es ambiguo: 1.568 puede ser mil quinientos o uno y medio.
    return [(cifras, 0), (cifras, finales)] if finales == 3 else [(cifras, finales)]


def _buscar_cifra(limpio: str, unidad: str) -> re.Match | None:
    """Cifra de la respuesta: sin contar periodos, la primera con la unidad de la pregunta o, si no hay, la primera.

    No recibe el valor de referencia, para no elegir la cifra que convenga.
    """
    if not _SOLO_NUMERO.fullmatch(limpio):
        limpio = _PERIODO.sub(" | ", limpio)
    cifras = list(_NUMERO.finditer(limpio))
    delante, detras = _MARCAS.get(unidad, ("", ""))
    for cifra in cifras if unidad in _MARCAS else ():
        if delante and re.search(delante, limpio[:cifra.start("numero")]) or re.match(detras, limpio[cifra.end():]):
            return cifra
    return cifras[0] if cifras else None


def leer_numero(texto: str, unidad: str = "") -> list[Numero]:
    """Interpretaciones posibles de la cifra de una respuesta. Lista vacía si no hay ninguna."""
    limpio = _normalizar(texto)
    encontrado = _buscar_cifra(limpio, unidad)
    if not encontrado:
        return []
    escala = ESCALAS.get(encontrado["escala"] or "", 1)
    signo = -1 if encontrado["signo"] else 1
    lecturas = [
        Numero(signo * int(cifras) * escala / 10**decimales, 0.5 * escala / 10**decimales)
        for cifras, decimales in _decimales_posibles(encontrado["numero"])
    ]
    if unidad == "%" and "%" not in limpio:  # Genie One puede mostrar 0,29 en lugar de 29 %
        lecturas += [Numero(n.valor * 100, n.redondeo * 100) for n in lecturas]
    return lecturas


def _margen(numero: Numero, referencia: float) -> float:
    """Diferencia admitida: 1 %, o el redondeo con que se mostró la cifra, hasta un máximo de 5 %."""
    referencia = abs(referencia)
    return max(TOLERANCIA * referencia, min(numero.redondeo, TOLERANCIA_REDONDEO * referencia))


def _coincide(numero: Numero, referencia: float) -> bool:
    return abs(numero.valor - referencia) <= _margen(numero, referencia)


# --- Puntuación -----------------------------------------------------------------------------------------------------

UNIDADES = {p.id: p.unidad for p in PREGUNTAS}


def es_correcta(respuesta: Respuesta, verdad: dict[str, dict[str, float]]) -> bool:
    """Todos los elementos deben estar y coincidir. Una respuesta sin número no es correcta."""
    esperado = {_normalizar(k): v for k, v in verdad[respuesta.pregunta].items()}
    if set(esperado) == {CLAVE_UNICA}:
        recibido = {CLAVE_UNICA: respuesta.valores[0][1]}
    else:
        recibido = {_normalizar(elemento): texto for elemento, texto in respuesta.valores}
    if len(respuesta.valores) != len(esperado) or set(recibido) != set(esperado):
        return False
    return all(
        any(_coincide(n, esperado[clave]) for n in leer_numero(texto, UNIDADES[respuesta.pregunta]))
        for clave, texto in recibido.items()
    )


def _equivalentes(una: Respuesta, otra: Respuesta) -> bool:
    """Dos respuestas son iguales si dan los mismos elementos con el mismo valor, salvo redondeo."""
    a = {_normalizar(e): t for e, t in una.valores}
    b = {_normalizar(e): t for e, t in otra.valores}
    if set(a) != set(b):
        return False
    for clave, texto in a.items():
        lecturas_a, lecturas_b = (leer_numero(t, UNIDADES[una.pregunta]) for t in (texto, b[clave]))
        if not lecturas_a and not lecturas_b:
            continue
        if not any(_coincide(x, y.valor) or _coincide(y, x.valor) for x in lecturas_a for y in lecturas_b):
            return False
    return True


def _indicador(
    escenario: str, canal: str, respuestas: list[Respuesta], verdad: dict, usuario: str = TODOS_LOS_USUARIOS
) -> Indicador:
    por_pregunta = defaultdict(list)
    for r in respuestas:
        por_pregunta[r.pregunta].append(r)
    repetidas = [lista for lista in por_pregunta.values() if len(lista) > 1]
    estables = sum(all(_equivalentes(a, b) for i, a in enumerate(lista) for b in lista[i + 1:]) for lista in repetidas)
    return Indicador(
        escenario,
        canal,
        len(respuestas),
        sum(es_correcta(r, verdad) for r in respuestas) / len(respuestas),
        len(repetidas),
        estables / len(repetidas) if repetidas else None,
        usuario,
    )


def evaluar(respuestas: list[Respuesta], verdad: dict[str, dict[str, float]]) -> list[Indicador]:
    """Exactitud y consistencia por escenario y canal, más una línea con todos los canales de cada escenario.

    Si en un canal preguntaron varios usuarios, añade una línea por cada uno.
    """
    indicadores = []
    for escenario in ESCENARIOS:
        propias = [r for r in respuestas if r.escenario == escenario]
        for canal in sorted({r.canal for r in propias}):
            del_canal = [r for r in propias if r.canal == canal]
            indicadores.append(_indicador(escenario, canal, del_canal, verdad))
            usuarios = sorted({r.usuario for r in del_canal})
            for usuario in usuarios if len(usuarios) > 1 else ():
                suyas = [r for r in del_canal if r.usuario == usuario]
                indicadores.append(_indicador(escenario, canal, suyas, verdad, usuario or "Sin indicar"))
        if len({r.canal for r in propias}) > 1:
            indicadores.append(_indicador(escenario, TODOS_LOS_CANALES, propias, verdad))
    return indicadores


def detalle(respuestas: list[Respuesta], verdad: dict[str, dict[str, float]]) -> list[dict]:
    """Una fila por respuesta, para revisar cuáles fallaron."""
    return [
        {
            "escenario": r.escenario, "canal": r.canal, "usuario": r.usuario, "ronda": r.ronda,
            "pregunta": r.pregunta,
            "respuesta": "; ".join(f"{e}: {t}" if e else t for e, t in r.valores),
            "referencia": "; ".join(
                f"{v:,.2f}" if e == CLAVE_UNICA else f"{e}: {v:,.2f}" for e, v in verdad[r.pregunta].items()
            ),
            "correcta": es_correcta(r, verdad),
        }
        for r in respuestas
    ]


# --- Registro de respuestas -----------------------------------------------------------------------------------------


def plantilla(verdad_elementos: dict[str, list[str]] | None = None, rondas: int = 3) -> str:
    """CSV con una fila por respuesta. La columna `valor` queda vacía para copiar lo que mostró Genie One.

    Repite todas las rondas en Genie One y añade una por cada canal adicional.
    """
    elementos = {"P06": [""] * 5, "P11": [""] * 8} | (verdad_elementos or {})
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\n")
    escritor.writerow((*COLUMNAS, COLUMNA_USUARIO))
    for escenario in ESCENARIOS:
        for canal in CANALES:
            if escenario == "antes" and canal != CANAL_PRINCIPAL:
                continue  # el Genie Agent se crea en el escenario después
            for ronda in range(1, rondas + 1 if canal == CANAL_PRINCIPAL else 2):
                for p in PREGUNTAS:
                    for elemento in elementos.get(p.id, [""]):
                        escritor.writerow((escenario, canal, ronda, p.id, elemento, "", ""))
    return salida.getvalue()


def leer_respuestas(contenido: str) -> list[Respuesta]:
    """Agrupa las filas del CSV por respuesta. Las filas sin valor se omiten: son preguntas que no se hicieron."""
    contenido = contenido.removeprefix("\ufeff")
    separador = ";" if ";" in contenido.splitlines()[0] else ","
    lector = csv.DictReader(io.StringIO(contenido), delimiter=separador)
    faltan = set(COLUMNAS) - set(lector.fieldnames or [])
    if faltan:
        raise ValueError(f"Al archivo de respuestas le faltan las columnas: {', '.join(sorted(faltan))}")
    columna_usuario = next((c for c in lector.fieldnames if _normalizar(c or "").startswith(COLUMNA_USUARIO)), None)
    grupos = defaultdict(list)
    for linea, fila in enumerate(lector, start=2):
        valor = (fila["valor"] or "").strip()
        if not valor:
            continue
        escenario, pregunta = _normalizar(fila["escenario"]), fila["pregunta"].strip().upper()
        if escenario not in ESCENARIOS or pregunta not in UNIDADES:
            raise ValueError(f"Línea {linea}: el escenario '{escenario}' o la pregunta '{pregunta}' no existen")
        usuario = (fila[columna_usuario] or "").strip() if columna_usuario else ""
        clave = (escenario, fila["canal"].strip(), fila["ronda"].strip(), pregunta, usuario)
        grupos[clave].append(((fila["elemento"] or "").strip(), valor))
    return [
        Respuesta(escenario, canal, ronda, pregunta, tuple(valores), usuario)
        for (escenario, canal, ronda, pregunta, usuario), valores in grupos.items()
    ]


def leer_archivo(ruta: str | Path) -> list[Respuesta]:
    """Lee el CSV en UTF-8 o, si lo guardó Excel en español, en Windows-1252."""
    datos = Path(ruta).read_bytes()
    try:
        return leer_respuestas(datos.decode("utf-8"))
    except UnicodeDecodeError:
        return leer_respuestas(datos.decode("cp1252"))
