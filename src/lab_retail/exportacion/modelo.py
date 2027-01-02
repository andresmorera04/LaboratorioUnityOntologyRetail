"""Contenido de la ontología publicada, sin depender de ningún formato de exportación.

Los activos se identifican por su nombre completo, `catálogo.esquema.nombre`.
"""

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Dominio:
    id: str
    nombre: str
    subtitulo: str
    descripcion: str
    padre: str | None = None


@dataclass(frozen=True)
class Pagina:
    titulo: str
    dominio: str
    descripcion: str
    cuerpo: str
    sinonimos: tuple[str, ...] = ()
    activos: tuple[str, ...] = ()
    indicadores: tuple[str, ...] = ()


@dataclass(frozen=True)
class Columna:
    nombre: str
    tipo: str
    descripcion: str


@dataclass(frozen=True)
class Tabla:
    """Tabla o metric view con dominio. Solo las de oro traen columnas."""

    nombre: str
    tipo: str
    descripcion: str
    dominios: tuple[str, ...]
    certificacion: str = ""
    columnas: tuple[Columna, ...] = ()
    llave: tuple[str, ...] = ()


@dataclass(frozen=True)
class Relacion:
    """Llave foránea: muchas filas de `origen` corresponden a una de `destino`."""

    origen: str
    columnas: tuple[str, ...]
    destino: str


@dataclass(frozen=True)
class Medida:
    """Indicador o dimensión de una metric view."""

    nombre: str
    vista: str
    titulo: str
    descripcion: str
    expresion: str
    sinonimos: tuple[str, ...] = ()

    @property
    def id(self) -> str:
        return f"{self.vista}.{self.nombre}"


@dataclass(frozen=True)
class Funcion:
    nombre: str
    descripcion: str
    parametros: tuple[Columna, ...]
    dominios: tuple[str, ...]
    certificacion: str = ""


@dataclass(frozen=True)
class Ontologia:
    catalogo: str
    dominios: tuple[Dominio, ...]
    paginas: tuple[Pagina, ...]
    tablas: tuple[Tabla, ...]
    relaciones: tuple[Relacion, ...]
    indicadores: tuple[Medida, ...]
    dimensiones: tuple[Medida, ...]
    funciones: tuple[Funcion, ...]
    avisos: tuple[str, ...] = ()

    def clases(self) -> tuple[Tabla, ...]:
        """Tablas del modelo dimensional, las únicas con columnas."""
        return tuple(t for t in self.tablas if t.columnas)

    def cantidades(self) -> dict[str, int]:
        return {
            "Dominios": len(self.dominios),
            "Pages": len(self.paginas),
            "Activos con dominio": len(self.tablas) + len(self.funciones),
            "Tablas de oro": len(self.clases()),
            "Columnas": sum(len(t.columnas) for t in self.tablas),
            "Relaciones": len(self.relaciones),
            "Indicadores": len(self.indicadores),
            "Dimensiones": len(self.dimensiones),
            "Funciones": len(self.funciones),
        }


def identificador(texto: str) -> str:
    """Nombre sin tildes, espacios ni signos. 'Andina Retail/Ventas' queda como 'andina_retail.ventas'."""
    plano = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^\w.]+", "_", plano.replace("/", ".")).strip("_")
