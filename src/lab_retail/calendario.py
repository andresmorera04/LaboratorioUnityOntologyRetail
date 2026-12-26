"""Calendario civil y calendario fiscal 4-5-4 de la National Retail Federation."""

from datetime import date, timedelta

NOMBRES_MES = (
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
)
NOMBRES_DIA = "lunes martes miércoles jueves viernes sábado domingo".split()


def inicio_anio_fiscal(anio: int) -> date:
    """Domingo más cercano al 1 de febrero, de modo que el año cierra el sábado más cercano al 31 de enero."""
    febrero = date(anio, 2, 1)
    dias_desde_domingo = (febrero.weekday() + 1) % 7
    ajuste = -dias_desde_domingo if dias_desde_domingo <= 3 else 7 - dias_desde_domingo
    return febrero + timedelta(days=ajuste)


def atributos_fecha(dia: date) -> dict:
    """Atributos civiles y fiscales de un día. La semana 53, si existe, pertenece al último periodo."""
    anio = dia.year if dia >= inicio_anio_fiscal(dia.year) else dia.year - 1
    semana = (dia - inicio_anio_fiscal(anio)).days // 7 + 1
    trimestre = min((semana - 1) // 13, 3) + 1
    semana_del_trimestre = semana - (trimestre - 1) * 13
    mes_del_trimestre = 1 if semana_del_trimestre <= 4 else 2 if semana_del_trimestre <= 9 else 3
    return {
        "fecha": dia,
        "anio": dia.year,
        "trimestre": (dia.month - 1) // 3 + 1,
        "mes_numero": dia.month,
        "nombre_mes": NOMBRES_MES[dia.month - 1],
        "nombre_dia": NOMBRES_DIA[dia.weekday()],
        "anio_fiscal": anio,
        "trimestre_fiscal": trimestre,
        "mes_fiscal": (trimestre - 1) * 3 + mes_del_trimestre,
        "semana_fiscal": semana,
    }


def rango(inicio: date, fin: date) -> list[date]:
    return [inicio + timedelta(days=n) for n in range((fin - inicio).days + 1)]
