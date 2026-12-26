"""Las 16 preguntas de negocio. El texto es el mismo en el antes y en el después, y en todos los canales."""

from dataclasses import dataclass

from lab_retail.configuracion import Laboratorio

VENTAS, INVENTARIO, CLIENTES, TIENDAS = "Ventas", "Inventario", "Clientes", "Tiendas"


@dataclass(frozen=True)
class Pregunta:
    id: str
    tema: str
    texto: str
    unidad: str  # USD, %, clientes o veces
    regla: str
    confusion: str
    sql: str  # consulta oficial, con {semantica} como esquema

    def consulta(self, lab: Laboratorio) -> str:
        return self.sql.format(semantica=lab.esquema("semantica"))


def _simple(medida: str, vista: str, filtro: str) -> str:
    return f"SELECT MEASURE({medida}) AS {medida} FROM {{semantica}}.{vista} WHERE {filtro}"


PREGUNTAS = (
    Pregunta("P01", VENTAS, "¿Cuáles fueron nuestras ventas en 2025?", "USD",
             "Ventas netas: sin impuesto, menos devoluciones, en USD.",
             "Sumar importes con impuesto, mezclar monedas, sumar las devoluciones o incluir tickets anulados.",
             _simple("ventas_netas", "mv_ventas", "anio = 2025")),
    Pregunta("P02", VENTAS, "¿Cuál fue nuestro margen bruto en porcentaje en 2025?", "%",
             "Ventas netas menos costo de ventas, entre ventas netas.",
             "Calcular el margen sobre importes con impuesto o comparar moneda local con costo en USD.",
             _simple("margen_bruto_pct", "mv_ventas", "anio = 2025")),
    Pregunta("P03", VENTAS, "¿Cuánto vendimos en el segundo trimestre de 2025?", "USD",
             "Trimestre fiscal 4-5-4: del 4 de mayo al 2 de agosto de 2025.",
             "Usar el trimestre calendario, de abril a junio.",
             _simple("ventas_netas", "mv_ventas", "anio_fiscal = 2025 AND trimestre_fiscal = 2")),
    Pregunta("P04", VENTAS, "¿Cuánto crecieron las ventas comparables en 2025 frente a 2024?", "%",
             "Solo tiendas abiertas al menos 13 meses antes del 1 de enero de 2025 y que siguen abiertas.",
             "Responder con el crecimiento total, que incluye aperturas y cierres.",
             "SELECT crecimiento FROM {semantica}.crecimiento_ventas_comparables(2025)"),
    Pregunta("P05", VENTAS, "¿Cuál fue el ticket promedio en 2025?", "USD",
             "Ventas netas entre tickets de venta confirmados.",
             "Promediar líneas en lugar de tickets, o importes en moneda local.",
             _simple("ticket_promedio", "mv_ventas", "anio = 2025")),
    Pregunta("P06", VENTAS, "¿Cuáles son los 5 países con más ventas en 2025 y cuánto vendió cada uno?", "USD",
             "Ventas netas en USD por país de la tienda.",
             "Ordenar por importes en moneda local, lo que favorece a países con monedas de muchas unidades por dólar.",
             "SELECT pais, MEASURE(ventas_netas) AS ventas_netas FROM {semantica}.mv_ventas WHERE anio = 2025 "
             "GROUP BY pais ORDER BY ventas_netas DESC LIMIT 5"),
    Pregunta("P07", VENTAS, "¿Cuál fue la tasa de devolución en 2025?", "%",
             "Importe devuelto entre ventas antes de devoluciones, ambos sin impuesto y en USD.",
             "Dividir entre todos los movimientos o contar líneas en lugar de importes.",
             _simple("tasa_devolucion", "mv_ventas", "anio = 2025")),
    Pregunta("P08", CLIENTES, "¿Cuántos clientes activos tenemos al 30 de noviembre de 2026?", "clientes",
             "Clientes externos identificados con compra confirmada en los últimos 12 meses.",
             "Contar a todos los clientes registrados o a los que compraron alguna vez.",
             "SELECT clientes_activos FROM {semantica}.clientes_activos(DATE'2026-11-30')"),
    Pregunta("P09", INVENTARIO, "¿Cuál es el valor de nuestro inventario al cierre de noviembre de 2026?", "USD",
             "Último corte semanal del mes, valorado a costo.",
             "Sumar los cuatro cortes semanales del mes.",
             _simple("inventario_cierre_usd", "mv_inventario", "mes = DATE'2026-11-01'")),
    Pregunta("P10", INVENTARIO, "¿Cuál fue la rotación de inventario en 2025?", "veces",
             "Costo de ventas entre inventario promedio a costo.",
             "Dividir ventas en lugar de costo, o usar la suma de cortes como inventario.",
             _simple("rotacion_inventario", "mv_desempeno_tienda", "anio = 2025")),
    Pregunta("P11", INVENTARIO, "¿Cuál fue el GMROI de cada categoría en 2025?", "veces",
             "Margen bruto entre inventario promedio a costo, por categoría.",
             "Usar ventas en lugar de margen, o un inventario sumado en el tiempo.",
             "SELECT categoria, MEASURE(gmroi) AS gmroi FROM {semantica}.mv_desempeno_tienda "
             "WHERE anio = 2025 AND categoria IS NOT NULL GROUP BY categoria ORDER BY gmroi DESC"),
    Pregunta("P12", INVENTARIO, "¿Cuál fue la tasa de quiebre de stock en noviembre de 2026?", "%",
             "Registros de tienda y producto con existencia cero entre el total de registros del mes.",
             "Contar productos sin existencia en alguna tienda, sin dividir entre todas las combinaciones.",
             _simple("tasa_quiebre", "mv_inventario", "mes = DATE'2026-11-01'")),
    Pregunta("P13", TIENDAS, "¿Cuál fue la tasa de conversión de las tiendas en 2025?", "%",
             "Tickets confirmados de tienda física entre visitantes.",
             "Incluir pedidos digitales, que no tienen visitantes registrados.",
             _simple("tasa_conversion", "mv_desempeno_tienda", "anio = 2025")),
    Pregunta("P14", TIENDAS, "¿Cuánto vendimos por metro cuadrado en 2025?", "USD",
             "Ventas netas de tienda física entre la superficie abierta promedio.",
             "Incluir ventas digitales o la superficie de tiendas cerradas o aún sin abrir.",
             _simple("ventas_por_m2", "mv_desempeno_tienda", "anio = 2025")),
    Pregunta("P15", TIENDAS, "¿Qué porcentaje del presupuesto de ventas cumplimos en 2025?", "%",
             "Ventas netas entre presupuesto, ambos en USD y sin impuesto.",
             "Comparar el presupuesto con importes con impuesto o en moneda local.",
             _simple("cumplimiento_presupuesto", "mv_desempeno_tienda", "anio = 2025")),
    Pregunta("P16", VENTAS, "¿Qué porcentaje de las ventas de 2025 fue digital?", "%",
             "Ventas netas de sitio web, aplicación móvil y marketplace entre ventas netas.",
             "Considerar solo el sitio web, o contar tickets en lugar de importes.",
             _simple("participacion_digital", "mv_ventas", "anio = 2025")),
)
