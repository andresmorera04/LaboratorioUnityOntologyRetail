"""Escenario después: la definición única de cada indicador.

Las expresiones de este módulo son la fuente de verdad del código. Las metric views se generan a partir de ellas, de
modo que ventas netas significa lo mismo en ventas, en desempeño de tiendas y en el Genie Agent.
"""

import yaml
from pyspark.sql import SparkSession

from lab_retail.configuracion import ESQUEMAS, Laboratorio

# --- Reglas de negocio ----------------------------------------------------------------------------------------------

MOVIMIENTO_VALIDO = "source.cod_est = 'C' AND source.cod_mov IN ('V', 'D')"
CLIENTE_EXTERNO = "NOT COALESCE(dim_cliente.es_interno, FALSE)"
IMPORTE_NETO_USD = "ROUND((source.imp_total - source.imp_iva) / source.tasa_cambio, 4)"
SIGNO = "CASE WHEN source.cod_mov = 'D' THEN -1 ELSE 1 END"
ANIO_COMPARABLE = (
    "CASE WHEN dim_tienda.fecha_cierre IS NULL "
    "THEN YEAR(DATE_SUB(ADD_MONTHS(dim_tienda.fecha_apertura, 13), 1)) + 1 END"
)

USD = {"type": "currency", "currency_code": "USD", "decimal_places": {"type": "exact", "places": 2}}
PORCENTAJE = {"type": "percentage", "decimal_places": {"type": "exact", "places": 2}}
ENTERO = {"type": "number", "decimal_places": {"type": "exact", "places": 0}}
DECIMAL = {"type": "number", "decimal_places": {"type": "exact", "places": 2}}


def _campo(nombre: str, expr: str, titulo: str, comentario: str, sinonimos=()) -> dict:
    campo = {"name": nombre, "expr": expr, "display_name": titulo, "comment": comentario}
    return {**campo, "synonyms": list(sinonimos)} if sinonimos else campo


def _medida(nombre: str, expr: str, titulo: str, comentario: str, formato: dict, sinonimos: tuple) -> dict:
    return {**_campo(nombre, expr, titulo, comentario, sinonimos), "format": formato}


def _razon(numerador: str, denominador: str) -> str:
    # Sin la conversión, la división de DECIMAL recorta el resultado a seis decimales.
    return f"CAST(MEASURE({numerador}) AS DOUBLE) / NULLIF(MEASURE({denominador}), 0)"


def _campos_fecha(columna: str) -> list[dict]:
    return [
        _campo("fecha", columna, "Fecha", "Día del movimiento.", ("día",)),
        _campo("mes", f"TRUNC({columna}, 'MM')", "Mes", "Primer día del mes calendario.", ("mes calendario",)),
        _campo("anio", "calendario.anio", "Año", "Año calendario. Es el predeterminado para 'año'.", ("año",)),
        _campo("trimestre_calendario", "calendario.trimestre", "Trimestre calendario",
               "Trimestre de enero a marzo, etc. Usar solo si la pregunta dice 'calendario'."),
        _campo("anio_fiscal", "calendario.anio_fiscal", "Año fiscal",
               "Año fiscal retail 4-5-4, que inicia el domingo más cercano al 1 de febrero.", ("ejercicio",)),
        _campo("trimestre_fiscal", "calendario.trimestre_fiscal", "Trimestre fiscal",
               "Trimestre fiscal 4-5-4 (1 a 4). Es el predeterminado para 'trimestre', junto con anio_fiscal.",
               ("trimestre", "Q", "cuarto del año")),
        _campo("semana_fiscal", "calendario.semana_fiscal", "Semana fiscal", "Semana fiscal 4-5-4, de 1 a 53."),
    ]


CAMPOS_TIENDA = [
    _campo("pais", "dim_tienda.nombre_pais", "País", "País donde opera la tienda.", ("mercado",)),
    _campo("ciudad", "dim_tienda.ciudad", "Ciudad", "Ciudad de la tienda."),
    _campo("tienda", "dim_tienda.nombre_tienda", "Tienda", "Nombre de la tienda.",
           ("sucursal", "punto de venta", "local")),
    _campo("formato", "dim_tienda.formato", "Formato", "Hipermercado, Supermercado o Express."),
]
CAMPOS_PRODUCTO = [
    _campo("categoria", "dim_producto.categoria", "Categoría", "Categoría del producto.", ("departamento", "línea")),
    _campo("subcategoria", "dim_producto.subcategoria", "Subcategoría", "Subcategoría del producto."),
    _campo("marca", "dim_producto.marca", "Marca", "Marca del producto."),
]


def _join(nombre: str, tabla: str, condicion: str) -> dict:
    return {"name": nombre, "source": tabla, "on": condicion, "rely": {"at_most_one_match": True}}


def mv_ventas(lab: Laboratorio) -> dict:
    externo_venta = f"{CLIENTE_EXTERNO} AND source.cod_mov = 'V'"
    neto = f"{IMPORTE_NETO_USD} * {SIGNO}"
    return {
        "version": "1.1",
        "comment": (
            "Fuente oficial de ventas, margen, devoluciones y tickets. Los importes están en USD, sin impuesto y netos "
            "de devoluciones. Excluye tickets anulados o pendientes, traslados entre tiendas y cuentas internas."
        ),
        "source": lab.tabla("oro", "fct_ventas"),
        "filter": MOVIMIENTO_VALIDO,
        "joins": [
            _join("calendario", lab.tabla("oro", "dim_fecha"), "source.fecha = calendario.fecha"),
            _join("dim_tienda", lab.tabla("oro", "dim_tienda"), "source.id_tienda = dim_tienda.id_tienda"),
            _join("dim_producto", lab.tabla("oro", "dim_producto"), "source.id_producto = dim_producto.id_producto"),
            _join("dim_cliente", lab.tabla("oro", "dim_cliente"), "source.id_cliente = dim_cliente.id_cliente"),
            _join("dim_canal", lab.tabla("oro", "dim_canal"), "source.cod_canal = dim_canal.cod_canal"),
        ],
        "fields": [
            *_campos_fecha("source.fecha"),
            *CAMPOS_TIENDA,
            _campo("primer_anio_comparable", ANIO_COMPARABLE, "Primer año comparable",
                   "Primer año en que la tienda cuenta como comparable: abrió al menos 13 meses antes del 1 de enero "
                   "de ese año. Nulo si la tienda cerró. Para ventas comparables del año N, filtrar "
                   "primer_anio_comparable <= N en ambos años.", ("tienda comparable", "mismas tiendas")),
            *CAMPOS_PRODUCTO,
            _campo("es_marca_propia", "dim_producto.es_marca_propia", "Es marca propia",
                   "Verdadero si la marca pertenece al grupo.", ("marca blanca", "private label")),
            _campo("canal", "dim_canal.nombre_canal", "Canal",
                   "Tienda física, Sitio web, Aplicación móvil o Marketplace."),
            _campo("es_digital", "dim_canal.es_digital", "Es digital",
                   "Verdadero para sitio web, aplicación móvil y marketplace.", ("online", "ecommerce", "en línea")),
            _campo("tipo_cliente", "CASE dim_cliente.tipo_cliente WHEN 'F' THEN 'Físico' WHEN 'J' THEN 'Jurídico' "
                   "ELSE 'Anónimo' END", "Tipo de cliente", "Persona física, persona jurídica o venta anónima."),
            _campo("segmento", "dim_cliente.segmento", "Segmento", "Segmento comercial del cliente identificado."),
        ],
        "measures": [
            _medida("ventas_netas", f"SUM({neto}) FILTER (WHERE {CLIENTE_EXTERNO})", "Ventas netas",
                    "Definición oficial de 'ventas': importe sin impuesto en USD, menos devoluciones.", USD,
                    ("ventas", "ingresos", "facturación", "revenue", "venta neta")),
            _medida("ventas_antes_devoluciones", f"SUM({IMPORTE_NETO_USD}) FILTER (WHERE {externo_venta})",
                    "Ventas antes de devoluciones", "Ventas sin impuesto en USD, sin restar devoluciones.", USD,
                    ("ventas brutas",)),
            _medida("importe_devuelto",
                    f"SUM({IMPORTE_NETO_USD}) FILTER (WHERE {CLIENTE_EXTERNO} AND source.cod_mov = 'D')",
                    "Importe devuelto", "Devoluciones recibidas en el periodo, sin impuesto, en USD.", USD,
                    ("devoluciones", "reembolsos")),
            _medida("tasa_devolucion", _razon("importe_devuelto", "ventas_antes_devoluciones"), "Tasa de devolución",
                    "Importe devuelto entre ventas antes de devoluciones.", PORCENTAJE,
                    ("porcentaje de devoluciones", "return rate")),
            _medida("costo_ventas",
                    f"SUM(source.cant * source.costo_unit_usd * {SIGNO}) FILTER (WHERE {CLIENTE_EXTERNO})",
                    "Costo de ventas", "Costo en USD de las unidades vendidas, neto de devoluciones.", USD,
                    ("COGS", "costo de la mercancía vendida")),
            _medida("margen_bruto", "MEASURE(ventas_netas) - MEASURE(costo_ventas)", "Margen bruto",
                    "Ventas netas menos costo de ventas, en USD.", USD, ("utilidad bruta", "ganancia bruta")),
            _medida("margen_bruto_pct", _razon("margen_bruto", "ventas_netas"), "Margen bruto %",
                    "Margen bruto entre ventas netas.", PORCENTAJE, ("margen", "porcentaje de margen", "rentabilidad")),
            _medida("unidades_netas", f"SUM(source.cant * {SIGNO}) FILTER (WHERE {CLIENTE_EXTERNO})", "Unidades netas",
                    "Unidades vendidas menos unidades devueltas.", ENTERO, ("unidades vendidas", "volumen")),
            _medida("tickets", f"COUNT(DISTINCT source.id_ticket) FILTER (WHERE {externo_venta})", "Tickets",
                    "Número de compras confirmadas.", ENTERO, ("transacciones", "número de compras", "pedidos")),
            _medida("ticket_promedio", _razon("ventas_netas", "tickets"), "Ticket promedio",
                    "Ventas netas entre tickets, en USD.", USD, ("valor promedio de compra", "ATV", "AOV")),
            _medida("unidades_por_ticket", _razon("unidades_netas", "tickets"), "Unidades por ticket",
                    "Unidades netas entre tickets.", DECIMAL, ("UPT", "tamaño de la canasta")),
            _medida("clientes_con_compra", f"COUNT(DISTINCT source.id_cliente) FILTER (WHERE {externo_venta})",
                    "Clientes con compra", "Clientes identificados y externos con compra en el periodo filtrado. Para "
                    "clientes activos, filtrar los últimos 12 meses.", ENTERO, ("clientes activos", "compradores")),
            _medida("ventas_digitales", f"SUM({neto}) FILTER (WHERE {CLIENTE_EXTERNO} AND dim_canal.es_digital)",
                    "Ventas digitales", "Ventas netas de sitio web, aplicación móvil y marketplace.", USD,
                    ("ventas online", "ventas ecommerce")),
            _medida("participacion_digital", _razon("ventas_digitales", "ventas_netas"), "Participación digital",
                    "Ventas digitales entre ventas netas.", PORCENTAJE,
                    ("penetración digital", "porcentaje de ventas en línea")),
        ],
    }


def mv_inventario(lab: Laboratorio) -> dict:
    valor = "source.cant_exist * source.costo_unit_usd"
    cierre = "MONTH(DATE_ADD(source.fecha_corte, 7)) <> MONTH(source.fecha_corte)"
    return {
        "version": "1.1",
        "comment": (
            "Fuente oficial de existencias. La tabla guarda un corte cada sábado: los cortes no se suman entre sí. "
            "Para un periodo se usa el promedio de los cortes y, para el cierre de un mes, su último corte."
        ),
        "source": lab.tabla("oro", "fct_inventario_semanal"),
        "joins": [
            _join("calendario", lab.tabla("oro", "dim_fecha"), "source.fecha_corte = calendario.fecha"),
            _join("dim_tienda", lab.tabla("oro", "dim_tienda"), "source.id_tienda = dim_tienda.id_tienda"),
            _join("dim_producto", lab.tabla("oro", "dim_producto"), "source.id_producto = dim_producto.id_producto"),
        ],
        "fields": [
            *_campos_fecha("source.fecha_corte"),
            _campo("es_cierre_mes", cierre, "Es cierre de mes", "Verdadero en el último corte semanal de cada mes."),
            *CAMPOS_TIENDA,
            *CAMPOS_PRODUCTO,
        ],
        "measures": [
            _medida("inventario_promedio_usd", f"SUM({valor}) / NULLIF(COUNT(DISTINCT source.fecha_corte), 0)",
                    "Inventario promedio a costo", "Promedio de los cortes semanales, valorado a costo en USD.", USD,
                    ("inventario medio", "stock promedio")),
            _medida("inventario_cierre_usd", f"SUM({valor}) FILTER (WHERE {cierre})", "Inventario al cierre a costo",
                    "Valor del último corte del mes. Requiere filtrar o agrupar por un solo mes.", USD,
                    ("inventario", "valor del inventario", "inventario final")),
            _medida("unidades_cierre", f"SUM(source.cant_exist) FILTER (WHERE {cierre})", "Unidades al cierre",
                    "Unidades del último corte del mes. Requiere filtrar o agrupar por un solo mes.", ENTERO,
                    ("existencias", "stock", "unidades en inventario")),
            _medida("tasa_quiebre", "COUNT(*) FILTER (WHERE source.cant_exist = 0) / NULLIF(COUNT(*), 0)",
                    "Tasa de quiebre",
                    "Registros de producto y tienda sin existencia entre el total de registros.", PORCENTAJE,
                    ("quiebre de stock", "faltantes", "agotados", "stockout", "rotura de stock")),
            _medida("unidades_recibidas", "SUM(source.cant_recib)", "Unidades recibidas",
                    "Unidades que ingresaron a las tiendas.", ENTERO, ("recepciones", "entradas")),
            _medida("merma_usd", "SUM(source.cant_merma * source.costo_unit_usd)", "Merma a costo",
                    "Unidades perdidas por daño, robo o error, valoradas a costo.", USD, ("merma", "shrinkage")),
        ],
    }


def _fuente_desempeno(lab: Laboratorio) -> str:
    """Une los hechos de distinto grano en filas compatibles, para que cada razón use su propio denominador."""
    oro = lab.esquema("oro")
    neto = IMPORTE_NETO_USD.replace("source.", "v.")
    signo = SIGNO.replace("source.", "v.")
    valido = MOVIMIENTO_VALIDO.replace("source.", "v.")
    externo = CLIENTE_EXTERNO.replace("dim_cliente.", "c.")
    return f"""SELECT v.fecha, v.id_tienda, v.id_producto,
  {neto} * {signo} AS neto_usd,
  v.cant * v.costo_unit_usd * {signo} AS costo_usd,
  v.cant * {signo} AS unidades,
  v.cod_canal = 'TDA' AS es_fisico,
  CASE WHEN v.cod_mov = 'V' AND v.cod_canal = 'TDA' THEN v.id_ticket END AS ticket_fisico,
  CAST(NULL AS DATE) AS fecha_corte, CAST(NULL AS DECIMAL(38, 2)) AS existencia_usd,
  CAST(NULL AS BIGINT) AS recibidas, CAST(NULL AS DATE) AS dia_abierto,
  CAST(NULL AS BIGINT) AS visitantes, CAST(NULL AS BIGINT) AS superficie_m2,
  CAST(NULL AS DECIMAL(18, 2)) AS meta_usd
FROM {oro}.fct_ventas v LEFT JOIN {oro}.dim_cliente c ON v.id_cliente = c.id_cliente
WHERE {valido} AND {externo}
UNION ALL
SELECT fecha_corte, id_tienda, id_producto, NULL, NULL, NULL, NULL, NULL,
  fecha_corte, cant_exist * costo_unit_usd, cant_recib, NULL, NULL, NULL, NULL
FROM {oro}.fct_inventario_semanal
UNION ALL
SELECT f.fecha, f.id_tienda, NULL, NULL, NULL, NULL, NULL, NULL,
  NULL, NULL, NULL, f.fecha, f.visitantes, t.superficie_m2, NULL
FROM {oro}.fct_trafico_diario f JOIN {oro}.dim_tienda t ON f.id_tienda = t.id_tienda
UNION ALL
SELECT mes, id_tienda, NULL, NULL, NULL, NULL, NULL, NULL,
  NULL, NULL, NULL, NULL, NULL, NULL, meta_usd
FROM {oro}.fct_presupuesto_mensual"""


def mv_desempeno(lab: Laboratorio) -> dict:
    return {
        "version": "1.1",
        "comment": (
            "Fuente oficial de los indicadores que cruzan ventas con inventario, visitantes, superficie o presupuesto: "
            "rotación, GMROI, sell-through, conversión, ventas por metro cuadrado y cumplimiento. "
            "Categoría solo aplica a rotación, GMROI y sell-through."
        ),
        "source": _fuente_desempeno(lab),
        "joins": [
            _join("calendario", lab.tabla("oro", "dim_fecha"), "source.fecha = calendario.fecha"),
            _join("dim_tienda", lab.tabla("oro", "dim_tienda"), "source.id_tienda = dim_tienda.id_tienda"),
            _join("dim_producto", lab.tabla("oro", "dim_producto"), "source.id_producto = dim_producto.id_producto"),
        ],
        "fields": [*_campos_fecha("source.fecha"), *CAMPOS_TIENDA, CAMPOS_PRODUCTO[0]],
        "measures": [
            _medida("ventas_netas", "SUM(source.neto_usd)", "Ventas netas",
                    "Misma definición que en mv_ventas.", USD, ("ventas",)),
            _medida("costo_ventas", "SUM(source.costo_usd)", "Costo de ventas",
                    "Misma definición que en mv_ventas.", USD, ("COGS",)),
            _medida("inventario_promedio_usd",
                    "SUM(source.existencia_usd) / NULLIF(COUNT(DISTINCT source.fecha_corte), 0)",
                    "Inventario promedio a costo", "Misma definición que en mv_inventario.", USD,
                    ("inventario medio",)),
            _medida("rotacion_inventario", _razon("costo_ventas", "inventario_promedio_usd"), "Rotación de inventario",
                    "Costo de ventas entre inventario promedio a costo. No se anualiza.", DECIMAL,
                    ("rotación", "vueltas de inventario", "inventory turnover")),
            _medida("gmroi", "CAST(MEASURE(ventas_netas) - MEASURE(costo_ventas) AS DOUBLE) / "
                    "NULLIF(MEASURE(inventario_promedio_usd), 0)", "GMROI",
                    "Margen bruto entre inventario promedio a costo.", DECIMAL,
                    ("retorno del margen sobre inventario", "rentabilidad del inventario")),
            _medida("sell_through", "SUM(source.unidades) / NULLIF(SUM(source.recibidas), 0)", "Sell-through",
                    "Unidades netas vendidas entre unidades recibidas.", PORCENTAJE,
                    ("porcentaje de venta de lo recibido", "tasa de desplazamiento")),
            _medida("visitantes", "SUM(source.visitantes)", "Visitantes",
                    "Personas que entraron a tiendas físicas.", ENTERO, ("tráfico", "afluencia", "visitas")),
            _medida("tasa_conversion", "COUNT(DISTINCT source.ticket_fisico) / NULLIF(SUM(source.visitantes), 0)",
                    "Tasa de conversión", "Tickets de tienda física entre visitantes.", PORCENTAJE,
                    ("conversión", "porcentaje de visitantes que compran")),
            _medida("ventas_por_m2", "SUM(source.neto_usd) FILTER (WHERE source.es_fisico) / NULLIF("
                    "SUM(source.superficie_m2) / NULLIF(COUNT(DISTINCT source.dia_abierto), 0), 0)",
                    "Ventas por metro cuadrado",
                    "Ventas netas de tienda física entre la superficie abierta promedio, en USD.", USD,
                    ("productividad por superficie", "ventas por m2", "densidad de ventas")),
            _medida("presupuesto", "SUM(source.meta_usd)", "Presupuesto",
                    "Meta de ventas netas en USD. Se fija por mes: usar periodos de meses completos.", USD,
                    ("meta", "objetivo", "plan")),
            _medida("cumplimiento_presupuesto", _razon("ventas_netas", "presupuesto"), "Cumplimiento del presupuesto",
                    "Ventas netas entre presupuesto. Usar periodos de meses completos.", PORCENTAJE,
                    ("cumplimiento", "logro de la meta", "alcance del objetivo")),
        ],
    }


def metric_views(lab: Laboratorio) -> dict[str, dict]:
    return {
        "mv_ventas": mv_ventas(lab),
        "mv_inventario": mv_inventario(lab),
        "mv_desempeno_tienda": mv_desempeno(lab),
    }


class _SinReferencias(yaml.SafeDumper):
    """Escribe completo cada valor repetido. Databricks no admite las anclas de YAML."""

    def ignore_aliases(self, data):
        return True


def a_yaml(definicion: dict) -> str:
    return yaml.dump(definicion, Dumper=_SinReferencias, allow_unicode=True, sort_keys=False, width=10_000)


def sentencias_metric_views(lab: Laboratorio) -> list[str]:
    return [
        f"CREATE OR REPLACE VIEW {lab.tabla('semantica', nombre)} WITH METRICS LANGUAGE YAML AS $$\n"
        f"{a_yaml(definicion)}$$"
        for nombre, definicion in metric_views(lab).items()
    ]


# --- Funciones ------------------------------------------------------------------------------------------------------


COMENTARIO_COMPARABLES = (
    "Crecimiento oficial de ventas comparables (mismas tiendas) de un año frente al anterior. Solo cuenta tiendas "
    "abiertas al menos 13 meses antes del 1 de enero del año analizado y que no han cerrado."
)
COMENTARIO_ACTIVOS = (
    "Clientes activos oficiales: clientes externos identificados con al menos una compra confirmada en los 12 meses "
    "que terminan en la fecha de corte."
)


def sentencias_funciones(lab: Laboratorio) -> list[str]:
    ventas = lab.tabla("semantica", "mv_ventas")
    return [
        f"""CREATE OR REPLACE FUNCTION {lab.tabla('semantica', 'crecimiento_ventas_comparables')}(
  anio_analizado INT COMMENT 'Año calendario que se analiza, por ejemplo 2025')
RETURNS TABLE (anio INT, ventas_actuales DECIMAL(38, 4), ventas_anteriores DECIMAL(38, 4), crecimiento DOUBLE)
COMMENT '{COMENTARIO_COMPARABLES}'
RETURN
  SELECT crecimiento_ventas_comparables.anio_analizado, actual, anterior, CAST(actual AS DOUBLE) / anterior - 1
  FROM (
    SELECT MAX(CASE WHEN periodo = 'actual' THEN ventas END) AS actual,
           MAX(CASE WHEN periodo = 'anterior' THEN ventas END) AS anterior
    FROM (
      SELECT 'actual' AS periodo, MEASURE(ventas_netas) AS ventas FROM {ventas}
      WHERE anio = crecimiento_ventas_comparables.anio_analizado
        AND primer_anio_comparable <= crecimiento_ventas_comparables.anio_analizado
      UNION ALL
      SELECT 'anterior' AS periodo, MEASURE(ventas_netas) AS ventas FROM {ventas}
      WHERE anio = crecimiento_ventas_comparables.anio_analizado - 1
        AND primer_anio_comparable <= crecimiento_ventas_comparables.anio_analizado
    )
  )""",
        f"""CREATE OR REPLACE FUNCTION {lab.tabla('semantica', 'clientes_activos')}(
  fecha_corte DATE COMMENT 'Último día del periodo de 12 meses, por ejemplo 2026-11-30')
RETURNS TABLE (clientes_activos BIGINT)
COMMENT '{COMENTARIO_ACTIVOS}'
RETURN
  SELECT MEASURE(clientes_con_compra) FROM {ventas}
  WHERE fecha > ADD_MONTHS(clientes_activos.fecha_corte, -12) AND fecha <= clientes_activos.fecha_corte""",
    ]


# --- Documentación de oro -------------------------------------------------------------------------------------------

COMENTARIOS = {
    "fct_ventas": (
        "Líneas de venta, devolución y traslado. No sumar imp_total directamente: incluye impuesto, está en moneda "
        "local y las devoluciones llegan en positivo. Para indicadores usar semantica.mv_ventas.",
        {
            "id_linea": "Identificador único de la línea.",
            "id_ticket": "Ticket o pedido. Una devolución conserva el ticket original.",
            "fecha": "Día de la venta o de la recepción de la devolución.",
            "id_cliente": "Cliente identificado. Nulo en ventas anónimas.",
            "cod_canal": "TDA tienda física, WEB sitio web, APP aplicación móvil, MKT marketplace.",
            "cod_mov": "V venta, D devolución (importe en positivo, se resta), T traslado entre tiendas (no es venta).",
            "cod_est": "C confirmado, A anulado, P pendiente de pago. Solo C cuenta como venta.",
            "cant": "Unidades.",
            "prc_unit": "Precio unitario en moneda local, con impuesto.",
            "imp_bruto": "Importe antes de descuento en moneda local, con impuesto. No es la venta bruta contable.",
            "imp_dcto": "Descuento en moneda local, con impuesto.",
            "imp_total": "Importe cobrado en moneda local, con impuesto.",
            "imp_iva": "Impuesto incluido en imp_total, en moneda local.",
            "moneda": "Moneda local de la tienda. Los importes de monedas distintas no se suman.",
            "tasa_cambio": "Unidades de moneda local por un USD en la fecha de la venta original.",
            "costo_unit_usd": "Costo unitario en USD.",
            "mes": "Primer día del mes de la fecha. Columna de partición.",
        },
    ),
    "fct_inventario_semanal": (
        "Existencias por tienda y producto cada sábado. Los cortes no se suman entre fechas. "
        "Para indicadores usar semantica.mv_inventario.",
        {
            "fecha_corte": "Sábado del corte.",
            "cant_exist": "Unidades disponibles al momento del corte.",
            "cant_recib": "Unidades recibidas durante la semana.",
            "cant_merma": "Unidades perdidas durante la semana.",
            "costo_unit_usd": "Costo unitario en USD.",
        },
    ),
    "fct_trafico_diario": (
        "Visitantes diarios de cada tienda física según el contador de personas.",
        {"visitantes": "Personas que entraron a la tienda."},
    ),
    "fct_presupuesto_mensual": (
        "Meta mensual de ventas netas por tienda.", {"meta_usd": "Meta de ventas netas en USD, sin impuesto."},
    ),
    "dim_fecha": (
        "Calendario civil y calendario fiscal retail 4-5-4.",
        {
            "anio_fiscal": "Año fiscal 4-5-4. Inicia el domingo más cercano al 1 de febrero.",
            "trimestre_fiscal": "Trimestre fiscal. Es el significado predeterminado de 'trimestre'.",
            "trimestre": "Trimestre calendario. Usar solo si se pide 'calendario'.",
        },
    ),
    "dim_tienda": (
        "Tiendas con su país, formato, superficie y fechas de apertura y cierre.",
        {"fecha_cierre": "Nula si la tienda sigue abierta.", "superficie_m2": "Superficie en metros cuadrados."},
    ),
    "dim_producto": (
        "Productos con categoría, marca, costo y precio de lista.",
        {"es_marca_propia": "Verdadero si la marca pertenece al grupo."},
    ),
    "dim_cliente": (
        "Clientes físicos y jurídicos.",
        {
            "tipo_cliente": "F persona física, J persona jurídica.",
            "es_interno": "Cuenta interna del grupo. Sus compras no cuentan como ventas ni como clientes activos.",
        },
    ),
    "dim_canal": ("Canales de venta.", {"es_digital": "Verdadero para web, aplicación y marketplace."}),
    "dim_pais": ("Catálogo ISO 3166 de todos los países. La empresa opera solo en 12.", {}),
}
LLAVES_PRIMARIAS = {
    "dim_fecha": "fecha",
    "dim_tienda": "id_tienda",
    "dim_producto": "id_producto",
    "dim_cliente": "id_cliente",
    "dim_canal": "cod_canal",
    "dim_pais": "cod_pais",
}
LLAVES_FORANEAS = (
    ("fct_ventas", "fecha", "dim_fecha"),
    ("fct_ventas", "id_tienda", "dim_tienda"),
    ("fct_ventas", "id_producto", "dim_producto"),
    ("fct_ventas", "id_cliente", "dim_cliente"),
    ("fct_ventas", "cod_canal", "dim_canal"),
    ("fct_inventario_semanal", "id_tienda", "dim_tienda"),
    ("fct_inventario_semanal", "id_producto", "dim_producto"),
    ("fct_trafico_diario", "id_tienda", "dim_tienda"),
    ("fct_presupuesto_mensual", "id_tienda", "dim_tienda"),
    ("dim_tienda", "cod_pais", "dim_pais"),
)


def _texto(valor: str) -> str:
    return "'" + valor.replace("'", "\\'") + "'"


def sentencias_comentarios(lab: Laboratorio, quitar: bool = False) -> list[str]:
    sentencias = []
    for tabla, (comentario, columnas) in COMENTARIOS.items():
        nombre = lab.tabla("oro", tabla)
        sentencias.append(f"COMMENT ON TABLE {nombre} IS {'NULL' if quitar else _texto(comentario)}")
        for columna, detalle in columnas.items():
            texto = _texto("" if quitar else detalle)
            sentencias.append(f"ALTER TABLE {nombre} ALTER COLUMN {columna} COMMENT {texto}")
    return sentencias


def sentencias_llaves(lab: Laboratorio, quitar: bool = False) -> list[str]:
    """Llaves informativas: ayudan a Genie a elegir los cruces y no validan datos."""
    sentencias = [
        f"ALTER TABLE {lab.tabla('oro', tabla)} DROP CONSTRAINT IF EXISTS fk_{tabla}_{columna}"
        for tabla, columna, _ in LLAVES_FORANEAS
    ] + [
        f"ALTER TABLE {lab.tabla('oro', tabla)} DROP CONSTRAINT IF EXISTS pk_{tabla}" for tabla in LLAVES_PRIMARIAS
    ]
    if quitar:
        return sentencias
    for tabla, columna in LLAVES_PRIMARIAS.items():
        nombre = lab.tabla("oro", tabla)
        sentencias.append(f"ALTER TABLE {nombre} ALTER COLUMN {columna} SET NOT NULL")
        sentencias.append(f"ALTER TABLE {nombre} ADD CONSTRAINT pk_{tabla} PRIMARY KEY ({columna}) RELY")
    for tabla, columna, dimension in LLAVES_FORANEAS:
        sentencias.append(
            f"ALTER TABLE {lab.tabla('oro', tabla)} ADD CONSTRAINT fk_{tabla}_{columna} FOREIGN KEY ({columna}) "
            f"REFERENCES {lab.tabla('oro', dimension)}"
        )
    return sentencias


def crear(spark: SparkSession, lab: Laboratorio) -> None:
    """Crea el esquema oficial y documenta oro, sin tocar los datos."""
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {lab.esquema('semantica')} COMMENT '{ESQUEMAS['semantica']}'")
    for sentencia in (
        *sentencias_metric_views(lab),
        *sentencias_funciones(lab),
        *sentencias_comentarios(lab),
        *sentencias_llaves(lab),
    ):
        spark.sql(sentencia)
