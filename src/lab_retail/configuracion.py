"""Perfiles de volumen, periodo de historia y nombres de objetos del laboratorio."""

import re
from dataclasses import dataclass
from datetime import date

FECHA_INICIO = date(2024, 1, 1)
FECHA_FIN = date(2026, 11, 30)
ESQUEMAS = {
    "bronce": "Datos tal como llegan de los sistemas de origen",
    "plata": "Datos depurados y con tipos uniformes",
    "oro": "Modelo dimensional de retail",
    "heredado": "Reportes de áreas creados antes de tener definiciones oficiales",
    "semantica": "Metric views y funciones oficiales",
}
VOLUMEN = "archivos"


@dataclass(frozen=True)
class Perfil:
    """Tamaño de los datos. Cada ticket tiene tres líneas en promedio. `particiones` reparte el trabajo de cada mes."""

    nombre: str
    tickets: int
    tiendas: int
    surtido: int
    productos: int
    clientes: int
    particiones: int


PERFILES = {
    p.nombre: p
    for p in (
        Perfil("completo", 20_000_000, 1_200, 250, 20_000, 300_000, 16),
        Perfil("medio", 4_000_000, 400, 150, 10_000, 100_000, 8),
        Perfil("demo", 400_000, 100, 80, 2_000, 20_000, 4),
        Perfil("prueba", 12_000, 40, 10, 200, 1_000, 2),
    )
}


@dataclass(frozen=True)
class Laboratorio:
    """Punto único para resolver el perfil y los nombres completos de los objetos."""

    catalogo: str
    nombre_perfil: str = "completo"

    def __post_init__(self):
        if not re.fullmatch(r"\w+", self.catalogo):
            raise ValueError(f"El catálogo '{self.catalogo}' solo puede tener letras, números y guion bajo.")
        if self.nombre_perfil not in PERFILES:
            raise ValueError(f"El perfil '{self.nombre_perfil}' no existe. Opciones: {', '.join(PERFILES)}.")

    @property
    def perfil(self) -> Perfil:
        return PERFILES[self.nombre_perfil]

    def esquema(self, capa: str) -> str:
        return f"{self.catalogo}.{capa}"

    def tabla(self, capa: str, nombre: str) -> str:
        return f"{self.catalogo}.{capa}.{nombre}"

    @property
    def ruta_archivos(self) -> str:
        return f"/Volumes/{self.catalogo}/bronce/{VOLUMEN}"


def siguiente_mes(mes: date) -> date:
    return date(mes.year + mes.month // 12, mes.month % 12 + 1, 1)


def meses() -> list[date]:
    """Primer día de cada mes de la historia."""
    lista = [FECHA_INICIO.replace(day=1)]
    while siguiente_mes(lista[-1]) <= FECHA_FIN:
        lista.append(siguiente_mes(lista[-1]))
    return lista
