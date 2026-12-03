from decimal import Decimal as D

import numpy as np
import pandas as pd
import pytest

from nextempo import forecast as fc


@pytest.fixture(scope="module")
def datos():
    return fc.cargar()


@pytest.fixture(scope="module")
def modelos(datos):
    return fc.entrenar(datos, 2024)


def test_sin_fuga_de_informacion(datos):
    """Alterar el anio a predecir (produccion y clima) no cambia sus variables."""
    alterado = datos.copy()
    cols = ["arroz_miles_t", "indice", "precipitacion_mm", "temperatura_c"]
    alterado.loc[alterado.anio >= 2025, cols] = 999.0
    pd.testing.assert_frame_equal(fc.variables(datos, 2025), fc.variables(alterado, 2025))


def test_cuantiles_ordenados(datos, modelos):
    p = fc.predecir(modelos, fc.variables(datos, 2025))
    assert len(p) == 12
    assert ((p.p10 <= p.p50) & (p.p50 <= p.p90)).all()
    assert (p.p10 >= 0).all()


def test_shap_suma_la_prediccion(datos, modelos):
    X = fc.variables(datos, 2025)
    s = fc.aportes_shap(modelos, X)
    for q, m in modelos.items():
        suma = s[s.cuantil == q].groupby("periodo")["aporte"].sum().to_numpy()
        np.testing.assert_allclose(suma, m.predict(X), atol=1e-8)


def test_guardar_y_cargar(tmp_path, datos, modelos):
    fc.guardar(modelos, tmp_path, {})
    X = fc.variables(datos, 2025)
    pd.testing.assert_frame_equal(fc.predecir(modelos, X), fc.predecir(fc.cargar_modelos(tmp_path), X))


def test_ciclo_cliente_mezcla():
    ind = pd.DataFrame({"mes": [1, 2], "p10": [0.5, 1.0], "p50": [1.0, 2.0], "p90": [1.5, 3.0]})
    todo = fc.ciclo_cliente(1000, ind)
    assert todo.p50 == [D("1000.00"), D("2000.00")]
    plano = fc.ciclo_cliente(1000, ind, proporcion=0.5)
    assert plano.p50 == [D("1000.00"), D("1500.00")]
    propio = fc.ciclo_cliente(1000, ind, proporcion=0.0, estacionalidad_propia=[2.0] + [1.0] * 11)
    assert propio.p10 == propio.p50 == propio.p90
    assert propio.p50[0] == D("1846.15")  # 2 / (13/12) * 1000


def test_ciclo_cliente_valida_entradas():
    ind = pd.DataFrame({"mes": [1], "p10": [1.0], "p50": [1.0], "p90": [1.0]})
    with pytest.raises(ValueError):
        fc.ciclo_cliente(1000, ind, proporcion=1.5)
    with pytest.raises(ValueError):
        fc.ciclo_cliente(1000, ind, estacionalidad_propia=[1.0] * 3)


def test_bandas_historicas(datos):
    usual, ancha = fc.base_simple(datos, 2025), fc.base_simple(datos, 2025, "weibull")
    for b in (usual, ancha):
        assert ((b.p10 <= b.p50) & (b.p50 <= b.p90)).all()
    assert (ancha.p10 <= usual.p10 + 1e-12).all() and (ancha.p90 >= usual.p90 - 1e-12).all()
    previo = datos[(datos.anio < 2025) & (datos.mes == 6)]["indice"]
    assert usual.p90[5] == pytest.approx(previo.quantile(0.9))


def test_origen_movil_sin_futuro(datos):
    alterado = datos.copy()
    alterado.loc[alterado.anio > 2020, "indice"] = 999.0
    pd.testing.assert_frame_equal(fc.origen_movil(datos, [2018, 2020]),
                                  fc.origen_movil(alterado, [2018, 2020]))
    t = fc.origen_movil(datos, [2018])
    assert set(t.metodo) == {"indice_simple", "indice_simple_weibull"}
