"""Catálogos de referencia. Las tasas de cambio y de impuesto son simuladas, con órdenes de magnitud realistas."""

import csv
import math
from datetime import date
from decimal import Decimal
from pathlib import Path

# País: (peso en número de tiendas, tasa de impuesto en porcentaje, ciudades)
OPERACION = {
    "MX": (20, 16, ("Ciudad de México", "Guadalajara", "Monterrey")),
    "US": (16, 7, ("Miami", "Houston", "Los Ángeles")),
    "BR": (14, 17, ("São Paulo", "Río de Janeiro", "Curitiba")),
    "CO": (11, 19, ("Bogotá", "Medellín", "Cali")),
    "ES": (9, 21, ("Madrid", "Barcelona", "Valencia")),
    "CL": (7, 19, ("Santiago", "Valparaíso", "Concepción")),
    "PE": (6, 18, ("Lima", "Arequipa", "Trujillo")),
    "AR": (5, 21, ("Buenos Aires", "Córdoba", "Rosario")),
    "CA": (4, 13, ("Toronto", "Montreal", "Vancouver")),
    "CR": (3, 13, ("San José", "Alajuela", "Heredia")),
    "GT": (3, 12, ("Ciudad de Guatemala", "Quetzaltenango", "Antigua Guatemala")),
    "PA": (2, 7, ("Ciudad de Panamá", "David", "Colón")),
}

# Moneda: (unidades por USD al inicio, variación anual, amplitud de la oscilación)
TASAS_BASE = {
    "USD": (1.0, 0.0, 0.0),
    "PAB": (1.0, 0.0, 0.0),
    "MXN": (17.2, 0.05, 0.03),
    "BRL": (5.0, 0.06, 0.04),
    "COP": (3950.0, 0.03, 0.04),
    "EUR": (0.92, -0.02, 0.02),
    "CLP": (890.0, 0.03, 0.03),
    "PEN": (3.72, 0.0, 0.02),
    "ARS": (820.0, 0.28, 0.02),
    "CAD": (1.34, 0.01, 0.02),
    "CRC": (520.0, -0.01, 0.02),
    "GTQ": (7.8, 0.0, 0.01),
}

# Categoría: (margen sobre el costo en porcentaje, costo mínimo y máximo en centavos de USD, subcategorías)
CATEGORIAS = {
    "Alimentos": (28, 60, 900, ("Despensa", "Refrigerados", "Panadería")),
    "Bebidas": (35, 50, 1_200, ("Refrescos", "Jugos", "Café y té")),
    "Hogar": (62, 300, 6_000, ("Cocina", "Textil", "Limpieza")),
    "Electrónica": (22, 2_000, 30_000, ("Audio", "Telefonía", "Accesorios")),
    "Moda": (115, 500, 5_000, ("Mujer", "Hombre", "Infantil")),
    "Belleza": (95, 200, 3_000, ("Cuidado facial", "Cabello", "Fragancias")),
    "Deportes": (70, 500, 8_000, ("Fitness", "Ciclismo", "Fútbol")),
    "Juguetes": (75, 300, 4_000, ("Preescolar", "Juegos de mesa", "Construcción")),
}

CANALES = {
    "TDA": ("Tienda física", False),
    "WEB": ("Sitio web", True),
    "APP": ("Aplicación móvil", True),
    "MKT": ("Marketplace", True),
}

SEGMENTOS = {"F": ("Ocasional", "Frecuente", "Leal"), "J": ("Pyme", "Corporativo", "Gobierno")}
NOMBRES = "Ana Luis Carla Diego Elena Jorge Lucía Mateo Paula Sergio Valeria Tomás".split()
APELLIDOS = "Rojas Vargas Mora Castillo Fuentes Navarro Salazar Quesada Rivera Mendoza Campos Ortega".split()
RUBROS = "Comercial Distribuidora Servicios Inversiones Suministros Grupo".split()


def paises() -> list[dict]:
    """Catálogo ISO 3166 con nombre en español, región y moneda (fuente: Unicode CLDR)."""
    with open(Path(__file__).parent / "datos" / "paises.csv", encoding="utf-8", newline="") as archivo:
        return [{**fila, "cod_numerico": int(fila["cod_numerico"])} for fila in csv.DictReader(archivo)]


def tasa_cambio(moneda: str, dia: date, inicio: date) -> Decimal:
    """Unidades de moneda local por un dólar."""
    base, variacion, amplitud = TASAS_BASE[moneda]
    anios = (dia - inicio).days / 365.25
    tasa = base * (1 + variacion * anios + amplitud * math.sin(2 * math.pi * anios))
    return Decimal(str(round(tasa, 6))).quantize(Decimal("0.000001"))
