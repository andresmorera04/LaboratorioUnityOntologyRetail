"""Datos simulados de bronce.

Todo valor sale de una función hash sobre las llaves del registro. No hay números aleatorios, así que el resultado
no depende del particionado, del cómputo ni de la nube.
"""

from datetime import date, timedelta
from typing import NamedTuple

from pyspark.sql import Column, DataFrame, SparkSession
from pyspark.sql import functions as F

from lab_retail import catalogos as c
from lab_retail.calendario import rango
from lab_retail.configuracion import FECHA_FIN, FECHA_INICIO, Perfil, meses, siguiente_mes

TICKETS_POR_BLOQUE = 1_000
ESTACIONALIDAD = (85, 85, 95, 95, 102, 96, 100, 95, 94, 100, 130, 160)
PESO_DIA = (85, 85, 90, 95, 120, 140, 115)
CRECIMIENTO_ANUAL = 0.06
TICKET_PLANEADO_USD = 250  # cercano al ticket promedio real, para un cumplimiento verosímil


class RepartoDia(NamedTuple):
    fecha: date
    primero: int
    tickets: int


def azar(n: int, sal: str, *columnas) -> Column:
    """Entero entre 0 y n-1, determinado por la sal y las llaves."""
    return F.pmod(F.xxhash64(F.lit(sal), *columnas), F.lit(n)).cast("int")


def elegir(opciones, indice: Column) -> Column:
    return F.element_at(F.array(*[F.lit(o) for o in opciones]), indice + 1)


def producto_de_surtido(id_tienda, renglon, productos: int):
    """Producto de un renglón del surtido. El paso 37 es coprimo con el catálogo y evita repeticiones."""
    return (id_tienda * 7919 + renglon * 37) % productos + 1


def reparto_diario(perfil: Perfil) -> list[RepartoDia]:
    """Reparte los tickets por día según estacionalidad, día de la semana y crecimiento anual."""
    dias = rango(FECHA_INICIO, FECHA_FIN)
    pesos = [
        ESTACIONALIDAD[d.month - 1] * PESO_DIA[d.weekday()] * (1 + CRECIMIENTO_ANUAL * (d - FECHA_INICIO).days / 365)
        for d in dias
    ]
    total, acumulado, asignados, reparto = sum(pesos), 0.0, 0, []
    for dia, peso in zip(dias, pesos, strict=True):
        acumulado += peso
        hasta = perfil.tickets if dia == dias[-1] else round(perfil.tickets * acumulado / total)
        reparto.append(RepartoDia(dia, asignados + 1, hasta - asignados))
        asignados = hasta
    return reparto


# --- Maestros -------------------------------------------------------------------------------------------------------


def paises(spark: SparkSession) -> DataFrame:
    return spark.createDataFrame(
        c.paises(),
        "cod_pais string, cod_pais_iso3 string, cod_numerico int, nombre_pais string, region string, moneda string",
    )


def canales(spark: SparkSession) -> DataFrame:
    filas = [(codigo, nombre, digital) for codigo, (nombre, digital) in c.CANALES.items()]
    return spark.createDataFrame(filas, "cod_canal string, nombre_canal string, es_digital boolean")


def tipos_cambio(spark: SparkSession) -> DataFrame:
    filas = [
        (dia, moneda, c.tasa_cambio(moneda, dia, FECHA_INICIO))
        for dia in rango(FECHA_INICIO, FECHA_FIN)
        for moneda in c.TASAS_BASE
    ]
    return spark.createDataFrame(filas, "fecha date, moneda string, tasa_cambio decimal(18,6)")


def tiendas(spark: SparkSession, perfil: Perfil) -> DataFrame:
    """El 80 % opera durante toda la historia, el 5 % cierra y el 15 % abre en algún momento."""
    monedas = {p["cod_pais"]: p["moneda"] for p in c.paises()}
    paises_por_peso = [cod for cod, (peso, _, _) in c.OPERACION.items() for _ in range(peso)]
    detalle = spark.createDataFrame(
        [(cod, monedas[cod], tasa, list(ciudades)) for cod, (_, tasa, ciudades) in c.OPERACION.items()],
        "cod_pais string, moneda string, tasa_impuesto int, ciudades array<string>",
    )
    estables, con_cierre = int(perfil.tiendas * 0.80), int(perfil.tiendas * 0.85)
    dias = (FECHA_FIN - FECHA_INICIO).days
    tienda = F.col("id_tienda")
    formato = azar(10, "formato", tienda)
    return (
        spark.range(1, perfil.tiendas + 1)
        .select(F.col("id").cast("int").alias("id_tienda"))
        .withColumn("cod_pais", elegir(paises_por_peso, azar(len(paises_por_peso), "pais", tienda)))
        .join(F.broadcast(detalle), "cod_pais")
        .withColumn("ciudad", F.element_at("ciudades", azar(3, "ciudad", tienda) + 1))
        .select(
            "id_tienda",
            F.concat_ws(" ", F.lit("Andina"), "ciudad", F.lpad(tienda.cast("string"), 4, "0")).alias("nombre_tienda"),
            "cod_pais",
            "ciudad",
            "moneda",
            "tasa_impuesto",
            F.when(formato < 2, "Hipermercado").when(formato < 6, "Supermercado").otherwise("Express").alias("formato"),
            (
                F.when(formato < 2, 5_000 + azar(4_000, "metros", tienda))
                .when(formato < 6, 1_200 + azar(1_800, "metros", tienda))
                .otherwise(150 + azar(250, "metros", tienda))
            ).alias("superficie_m2"),
            F.when(
                tienda <= con_cierre, F.date_sub(F.lit(date(2022, 6, 1)), azar(4_000, "apertura", tienda))
            )
            .otherwise(F.date_add(F.lit(FECHA_INICIO), azar(dias - 60, "apertura", tienda) + 30))
            .alias("fecha_apertura"),
            F.when(
                (tienda > estables) & (tienda <= con_cierre),
                F.date_add(F.lit(FECHA_INICIO), azar(dias - 120, "cierre", tienda) + 60),
            ).alias("fecha_cierre"),
        )
    )


def productos(spark: SparkSession, perfil: Perfil) -> DataFrame:
    categorias = spark.createDataFrame(
        [
            (i, nombre, margen, minimo, maximo, list(subcategorias))
            for i, (nombre, (margen, minimo, maximo, subcategorias)) in enumerate(c.CATEGORIAS.items())
        ],
        "n int, categoria string, margen int, minimo int, maximo int, subcategorias array<string>",
    )
    producto = F.col("id_producto")
    centavos = F.col("minimo") + F.pmod(F.xxhash64(F.lit("costo"), producto), F.col("maximo") - F.col("minimo"))
    return (
        spark.range(1, perfil.productos + 1)
        .select(F.col("id").cast("int").alias("id_producto"))
        .withColumn("n", azar(len(c.CATEGORIAS), "categoria", producto))
        .join(F.broadcast(categorias), "n")
        .withColumn("subcategoria", F.element_at("subcategorias", azar(3, "subcategoria", producto) + 1))
        .withColumn("costo_usd", (centavos.cast("decimal(12,0)") / 100).cast("decimal(12,2)"))
        .select(
            "id_producto",
            F.concat(F.lit("SKU-"), F.lpad(producto.cast("string"), 6, "0")).alias("sku"),
            F.concat_ws(" ", "subcategoria", F.lpad(producto.cast("string"), 6, "0")).alias("nombre_producto"),
            "categoria",
            "subcategoria",
            F.concat(F.lit("Marca "), F.lpad((azar(150, "marca", producto) + 1).cast("string"), 3, "0")).alias("marca"),
            (azar(100, "propia", producto) < 22).alias("es_marca_propia"),
            (azar(400, "proveedor", producto) + 1).alias("id_proveedor"),
            "costo_usd",
            F.round(F.col("costo_usd") * (100 + F.col("margen")) / 100, 2).cast("decimal(12,2)").alias("precio_usd"),
        )
    )


def clientes_internos(perfil: Perfil) -> int:
    """Primeros identificadores reservados para cuentas internas del grupo."""
    return max(5, perfil.clientes // 2_000)


def clientes(spark: SparkSession, perfil: Perfil) -> DataFrame:
    """Personas físicas (85 %) y jurídicas (15 %). El 1 % de los registros llega con el país mal escrito."""
    paises_por_peso = [cod for cod, (peso, _, _) in c.OPERACION.items() for _ in range(peso)]
    cliente = F.col("id_cliente")
    juridico = F.col("tipo_cliente") == "J"
    pais = elegir(paises_por_peso, azar(len(paises_por_peso), "pais_cliente", cliente))
    persona = F.concat_ws(
        " ",
        elegir(c.NOMBRES, azar(12, "nombre", cliente)),
        elegir(c.APELLIDOS, azar(12, "apellido1", cliente)),
        elegir(c.APELLIDOS, azar(12, "apellido2", cliente)),
    )
    empresa = F.concat_ws(
        " ", elegir(c.RUBROS, azar(6, "rubro", cliente)), elegir(c.APELLIDOS, azar(12, "apellido1", cliente)), cliente
    )
    return (
        spark.range(1, perfil.clientes + 1)
        .select(F.col("id").cast("int").alias("id_cliente"))
        .withColumn("tipo_cliente", F.when(azar(100, "tipo", cliente) < 15, "J").otherwise("F"))
        .select(
            "id_cliente",
            "tipo_cliente",
            F.when(juridico, empresa).otherwise(persona).alias("nombre_cliente"),
            F.when(juridico, elegir(c.SEGMENTOS["J"], azar(3, "segmento", cliente)))
            .otherwise(elegir(c.SEGMENTOS["F"], azar(3, "segmento", cliente)))
            .alias("segmento"),
            F.when(azar(100, "sucio", cliente) == 0, F.concat(F.lit(" "), F.lower(pais))).otherwise(pais).alias(
                "cod_pais"
            ),
            F.date_sub(F.lit(FECHA_INICIO), azar(3_000, "alta", cliente) + 1).alias("fecha_alta"),
            (cliente <= clientes_internos(perfil)).alias("es_interno"),
        )
    )


# --- Hechos ---------------------------------------------------------------------------------------------------------


def _abierta(fecha: Column) -> Column:
    return (fecha >= F.col("fecha_apertura")) & (F.col("fecha_cierre").isNull() | (fecha <= F.col("fecha_cierre")))


def lineas_venta(spark: SparkSession, perfil: Perfil, mes: date, particiones: int | None = None) -> DataFrame:
    """Líneas de venta de un mes, con importes en moneda local e impuesto incluido."""
    bloques = [
        (r.fecha, r.primero + salto, min(TICKETS_POR_BLOQUE, r.tickets - salto))
        for r in reparto_diario(perfil)
        if r.fecha.replace(day=1) == mes
        for salto in range(0, r.tickets, TICKETS_POR_BLOQUE)
    ]
    ticket = F.col("id_ticket")
    linea = F.col("id_linea")
    umbral_digital = 260 + 3 * meses().index(mes)
    dim_tienda = tiendas(spark, perfil)
    apertura = dim_tienda.select(F.col("id_tienda").alias("id_candidata"), "fecha_apertura", "fecha_cierre")
    canal = azar(1_000, "canal", ticket)
    estado = azar(1_000, "estado", ticket)
    es_fisico = F.col("cod_canal") == "TDA"
    cliente_frecuente = F.least(*[azar(perfil.clientes, f"cliente{i}", ticket) for i in range(3)]) + 1
    encabezado = (
        spark.createDataFrame(bloques, "fecha date, primero long, cantidad_tickets int")
        .repartition(particiones or perfil.particiones)
        .select("fecha", F.explode(F.expr("sequence(primero, primero + cantidad_tickets - 1)")).alias("id_ticket"))
        .withColumn("id_candidata", azar(perfil.tiendas, "tienda", ticket) + 1)
        .join(F.broadcast(apertura), "id_candidata")
        .withColumn(
            "id_tienda",
            F.when(_abierta(F.col("fecha")), F.col("id_candidata")).otherwise(
                azar(int(perfil.tiendas * 0.80), "tienda_alterna", ticket) + 1
            ),
        )
        .withColumn(
            "cod_canal",
            F.when(canal >= umbral_digital, "TDA")
            .when(canal % 10 < 5, "WEB")
            .when(canal % 10 < 8, "APP")
            .otherwise("MKT"),
        )
        .withColumn(
            "id_cliente",
            F.when(azar(1_000, "interno", ticket) < 12, azar(clientes_internos(perfil), "cuenta", ticket) + 1)
            .when(es_fisico & (azar(100, "anonimo", ticket) < 40), F.lit(None))
            .otherwise(cliente_frecuente),
        )
        .withColumn(
            "cod_est",
            F.when(estado < 30, "A").when(~es_fisico & (estado < 60), "P").otherwise("C"),
        )
        .withColumn("cod_mov", F.when(es_fisico & (azar(1_000, "traslado", ticket) < 15), "T").otherwise("V"))
        .withColumn(
            "fecha_hora",
            F.timestamp_seconds(F.unix_date("fecha") * 86_400 + 8 * 3_600 + azar(50_400, "hora", ticket)),
        )
        .select(
            "id_ticket", "fecha", "fecha_hora", "id_tienda", "id_cliente", "cod_canal", "cod_est", "cod_mov",
            F.explode(F.sequence(F.lit(1), azar(5, "lineas", ticket) + 1)).alias("num_linea"),
        )
        .withColumn("id_linea", ticket * 10 + F.col("num_linea"))
    )
    renglon = F.least(azar(perfil.surtido, "renglon1", linea), azar(perfil.surtido, "renglon2", linea))
    unidades = azar(10, "cantidad", linea)
    con_descuento = azar(100, "con_descuento", linea) < (55 if mes.month == 11 else 25)
    bruto = F.col("precio_unitario") * F.col("cantidad")
    return (
        encabezado.withColumn("id_producto", producto_de_surtido(F.col("id_tienda"), renglon, perfil.productos))
        .join(F.broadcast(dim_tienda.select("id_tienda", "moneda", "tasa_impuesto")), "id_tienda")
        .join(F.broadcast(tipos_cambio(spark).where(F.trunc("fecha", "month") == F.lit(mes))), ["fecha", "moneda"])
        .join(F.broadcast(productos(spark, perfil).select("id_producto", "costo_usd", "precio_usd")), "id_producto")
        .withColumn("cantidad", F.when(unidades < 6, 1).when(unidades < 9, 2).otherwise(3))
        .withColumn(
            "precio_unitario",
            F.round(
                (F.col("precio_usd") * F.col("tasa_cambio")).cast("decimal(24,6)")
                * (100 + F.col("tasa_impuesto")) * (95 + azar(11, "precio", linea)) / 10_000,
                2,
            ).cast("decimal(18,2)"),
        )
        .withColumn("importe_bruto", bruto.cast("decimal(18,2)"))
        .withColumn(
            "importe_descuento",
            F.when(
                con_descuento, F.round(F.col("importe_bruto") * (5 + azar(26, "descuento", linea)) / 100, 2)
            ).otherwise(0).cast("decimal(18,2)"),
        )
        .withColumn("importe_total", (F.col("importe_bruto") - F.col("importe_descuento")).cast("decimal(18,2)"))
        .withColumn(
            "importe_impuesto",
            (
                F.col("importe_total") - F.round(F.col("importe_total") * 100 / (100 + F.col("tasa_impuesto")), 2)
            ).cast("decimal(18,2)"),
        )
        .select(
            "id_linea", "id_ticket", "num_linea", "fecha_hora", "id_tienda", "id_cliente", "id_producto", "cod_canal",
            "cod_mov", "cod_est", "cantidad", "precio_unitario", "importe_bruto", "importe_descuento", "importe_total",
            "importe_impuesto", "moneda", "costo_usd", F.lit(mes).alias("mes"),
        )
    )


def ventas_pos(lineas: DataFrame) -> DataFrame:
    """Archivo del punto de venta. Una de cada 500 líneas se recibe dos veces."""
    fisicas = lineas.where("cod_canal = 'TDA'").drop("cod_canal")
    reenvios = fisicas.where(azar(500, "reenvio", F.col("id_linea")) == 0)
    return fisicas.withColumn("num_envio", F.lit(1)).unionByName(reenvios.withColumn("num_envio", F.lit(2)))


def ventas_digital(lineas: DataFrame) -> DataFrame:
    """Pedidos digitales. La plataforma escribe el canal en minúsculas y usa nombres propios."""
    return lineas.where("cod_canal <> 'TDA'").select(
        F.col("id_linea").alias("linea_pedido"),
        F.col("id_ticket").alias("pedido"),
        F.col("num_linea").alias("posicion"),
        F.col("fecha_hora").alias("creado_en"),
        F.col("id_tienda").alias("tienda_despacho"),
        F.col("id_cliente").alias("cliente"),
        F.col("id_producto").alias("articulo"),
        F.lower("cod_canal").alias("canal"),
        F.col("cod_est").alias("estado"),
        F.col("cantidad").alias("unidades"),
        F.col("precio_unitario").alias("precio"),
        F.col("importe_bruto").alias("subtotal"),
        F.col("importe_descuento").alias("descuento"),
        F.col("importe_total").alias("total"),
        F.col("importe_impuesto").alias("impuesto"),
        "moneda",
        "costo_usd",
        "mes",
    )


def devoluciones(ventas: DataFrame) -> DataFrame:
    """Devuelve el 4 % de las líneas confirmadas entre 1 y 30 días después. El importe llega en positivo."""
    linea = F.col("id_linea")
    return (
        ventas.where("cod_est = 'C' AND cod_mov = 'V'")
        .where(azar(100, "devolucion", linea) < 4)
        .withColumn("fecha_devolucion", F.date_add(F.to_date("fecha_hora"), azar(30, "dias_devolucion", linea) + 1))
        .where(F.col("fecha_devolucion") <= F.lit(FECHA_FIN))
        .select(
            (linea + 5).alias("id_devolucion"),
            linea.alias("id_linea_original"),
            "fecha_devolucion",
            elegir(("Talla", "Defecto", "Arrepentimiento", "Entrega tardía"), azar(4, "motivo", linea)).alias("motivo"),
            "mes",
        )
    )


def inventario(spark: SparkSession, perfil: Perfil, mes: date, particiones: int | None = None) -> DataFrame:
    """Corte de existencias de cada sábado, por tienda y producto del surtido."""
    fin = siguiente_mes(mes) - timedelta(days=1)
    sabados = [(dia,) for dia in rango(mes, fin) if dia.weekday() == 5]
    llaves = (F.col("fecha_corte"), F.col("id_tienda"), F.col("id_producto"))
    dim_tienda = tiendas(spark, perfil).select("id_tienda", "fecha_apertura", "fecha_cierre")
    return (
        spark.range(0, perfil.tiendas * perfil.surtido, 1, particiones or perfil.particiones)
        .select(
            (F.floor(F.col("id") / perfil.surtido) + 1).cast("int").alias("id_tienda"),
            (F.col("id") % perfil.surtido).cast("int").alias("renglon"),
        )
        .join(F.broadcast(dim_tienda), "id_tienda")
        .join(F.broadcast(spark.createDataFrame(sabados, "fecha_corte date")), how="cross")
        .where(_abierta(F.col("fecha_corte")))
        .withColumn("id_producto", producto_de_surtido(F.col("id_tienda"), F.col("renglon"), perfil.productos))
        .join(F.broadcast(productos(spark, perfil).select("id_producto", "costo_usd")), "id_producto")
        .select(
            "fecha_corte", "id_tienda", "id_producto",
            F.when(azar(100, "quiebre", *llaves) < 4, 0)
            .otherwise(1 + azar(40, "existencia", *llaves)).alias("existencia"),
            azar(6, "recibidas", *llaves).alias("recibidas"),
            F.when(azar(100, "merma", *llaves) < 3, 1).otherwise(0).alias("merma"),
            "costo_usd",
            F.lit(mes).alias("mes"),
        )
    )


def trafico(spark: SparkSession, perfil: Perfil, mes: date) -> DataFrame:
    """Visitantes por día según el contador de personas de cada tienda."""
    dias = [(r.fecha, r.tickets) for r in reparto_diario(perfil) if r.fecha.replace(day=1) == mes]
    dim_tienda = tiendas(spark, perfil).select("id_tienda", "fecha_apertura", "fecha_cierre")
    esperados = F.col("tickets") * F.lit(0.70) / F.lit(perfil.tiendas) / F.lit(0.27)
    return (
        dim_tienda.join(F.broadcast(spark.createDataFrame(dias, "fecha date, tickets int")), how="cross")
        .where(_abierta(F.col("fecha")))
        .select(
            "fecha",
            "id_tienda",
            (1 + F.floor(esperados * (80 + azar(41, "visitas", F.col("fecha"), F.col("id_tienda"))) / 100))
            .cast("int").alias("visitantes"),
            F.lit(mes).alias("mes"),
        )
    )


def presupuesto(spark: SparkSession, perfil: Perfil) -> DataFrame:
    """Meta mensual de ventas netas en USD de cada tienda, fijada antes de iniciar el año."""
    por_mes: dict[date, int] = {}
    for r in reparto_diario(perfil):
        por_mes[r.fecha.replace(day=1)] = por_mes.get(r.fecha.replace(day=1), 0) + r.tickets
    metas = spark.createDataFrame(
        [(mes, tickets, siguiente_mes(mes) - timedelta(days=1)) for mes, tickets in por_mes.items()],
        "mes date, tickets int, fin_mes date",
    )
    dim_tienda = tiendas(spark, perfil).select("id_tienda", "fecha_apertura", "fecha_cierre")
    return (
        dim_tienda.join(F.broadcast(metas), how="cross")
        .where(
            (F.col("fecha_apertura") <= F.col("mes"))
            & (F.col("fecha_cierre").isNull() | (F.col("fecha_cierre") >= F.col("fin_mes")))
        )
        .select(
            "mes",
            "id_tienda",
            F.round(
                (F.col("tickets") * TICKET_PLANEADO_USD).cast("decimal(18,2)")
                * (90 + azar(26, "meta", F.col("mes"), F.col("id_tienda"))) / (100 * perfil.tiendas),
                2,
            ).cast("decimal(18,2)").alias("meta_usd"),
        )
    )
