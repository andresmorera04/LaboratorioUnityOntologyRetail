from lab_retail import bronce


def test_bronce_es_reejecutable(spark, lab, medallon, monkeypatch):
    tablas = ("ventas_pos", "ventas_digital", "devoluciones", "inventario", "trafico")

    def conteos():
        return {t: spark.table(lab.tabla("bronce", t)).count() for t in tablas}

    antes = conteos()
    monkeypatch.setattr(bronce, "meses", lambda: medallon)
    bronce.cargar_ventas(spark, lab)
    bronce.cargar_operacion(spark, lab)
    assert conteos() == antes
    assert all(antes.values())


def test_maestros_de_bronce(spark, lab, medallon):
    conteos = {t: spark.table(lab.tabla("bronce", t)).count() for t in ("paises", "clientes", "tiendas", "canales")}
    assert conteos == {"paises": 249, "clientes": 1_000, "tiendas": 40, "canales": 4}
