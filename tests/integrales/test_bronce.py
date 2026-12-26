from lab_retail import bronce


def test_bronce_completo_y_reejecutable(spark, lab, monkeypatch):
    from datetime import date

    monkeypatch.setattr(bronce, "meses", lambda: [date(2025, 1, 1), date(2025, 2, 1)])
    spark.sql("CREATE DATABASE IF NOT EXISTS bronce")
    for _ in range(2):
        bronce.cargar_maestros(spark, lab)
        bronce.cargar_ventas(spark, lab)
        bronce.cargar_operacion(spark, lab)

    conteos = {
        t: spark.table(lab.tabla("bronce", t)).count()
        for t in ("paises", "clientes", "tiendas", "ventas_pos", "ventas_digital", "devoluciones", "inventario")
    }
    assert (conteos["paises"], conteos["clientes"], conteos["tiendas"]) == (249, 1_000, 40)
    assert all(conteos.values())
    pos = spark.table(lab.tabla("bronce", "ventas_pos"))
    assert pos.where("num_envio = 1").count() == pos.select("id_linea").distinct().count()
    spark.sql("DROP DATABASE bronce CASCADE")
