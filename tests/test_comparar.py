import pandas as pd

from nextempo import comparar as c, forecast as fc


def test_pesca_anios_completos_y_vedas_en_cero():
    d = c.cargar_pesca()
    assert (d.groupby("anio").size() == 12).all()
    assert d.anio.min() == 2004 and d.anio.max() == 2025
    assert (d.toneladas == 0).any() and d.indice.notna().all()


def test_particion_cronologica():
    ajuste, validacion, entrena, prueba = c.particion(c.cargar_pesca())
    assert ajuste + validacion == entrena
    assert max(entrena) < min(prueba)


def test_variables_sin_futuro():
    d = c.cargar_pesca()
    alterado = d.copy()
    alterado.loc[alterado.anio >= 2022, "indice"] = 99.0
    pd.testing.assert_frame_equal(c.variables(d, 2022), c.variables(alterado, 2022))


def test_la_eleccion_no_mira_la_prueba():
    d = fc.cargar()
    _, _, _, prueba = c.particion(d)
    alterado = d.copy()
    alterado.loc[alterado.anio.isin(prueba), "indice"] = 5.0
    t1, e1 = c.comparar(d)
    t2, e2 = c.comparar(alterado)
    assert e1 == e2
    pd.testing.assert_series_equal(t1.pinball_validacion, t2.pinball_validacion)


def test_bosque_cuantil_ordenado():
    d = c.cargar_pesca()
    _, _, entrena, prueba = c.particion(d)
    for nombre, preds in c.candidatos(d, entrena, prueba[:1]).items():
        p = preds[0]
        assert ((p.p10 <= p.p50 + 1e-12) & (p.p50 <= p.p90 + 1e-12)).all(), nombre
