"""Ejecuta la exportación: lee, traduce, comprueba y, solo si no falta nada, guarda."""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from lab_retail.api import Api
from lab_retail.configuracion import Laboratorio
from lab_retail.exportacion import owl
from lab_retail.exportacion.lectura import Consulta, leer

VOLUMEN = "exportaciones"


@dataclass(frozen=True)
class Resultado:
    archivos: tuple[Path, ...]
    cantidades: dict[str, int]
    avisos: tuple[str, ...]


def ruta_volumen(lab: Laboratorio) -> str:
    return f"/Volumes/{lab.catalogo}/semantica/{VOLUMEN}"


def exportar(
    api: Api, consultar: Consulta, lab: Laboratorio, destino: str | Path,
    base: str = owl.BASE, ahora: datetime | None = None,
) -> Resultado:
    """Guarda la ontología en OWL 2 en una carpeta nueva de `destino`, con la fecha y hora UTC como nombre."""
    ahora = ahora or datetime.now(UTC)
    modelo = leer(api, consultar, lab)
    archivos = owl.generar(modelo, base)
    if faltas := owl.faltantes(modelo, archivos, base):
        raise RuntimeError("La exportación está incompleta y no se guardó ningún archivo:\n" + "\n".join(faltas))

    carpeta = Path(destino) / ahora.strftime("%Y%m%d_%H%M%S")
    carpeta.mkdir(parents=True)
    for nombre, contenido in archivos.items():
        (carpeta / nombre).write_text(contenido, encoding="utf-8")
    return Resultado(tuple(carpeta / n for n in archivos), modelo.cantidades(), modelo.avisos)
