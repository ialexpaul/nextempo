from decimal import Decimal as D

import pytest

from nextempo import casos_demo as cd, motivos
from nextempo.scenarios import evaluar
from nextempo.demo_arroz import utilidad_neta


@pytest.fixture(scope="module")
def resultados():
    return {cid: cd.correr(cid, con_palancas=False) for cid in cd.CASOS}


def test_cada_cuota_tiene_motivo(resultados):
    for r in resultados.values():
        for nombre, plan in r["planes"].items():
            t = r["motivos"][nombre]
            assert len(t) == (len(plan.pagos) if plan.viable else 0)
            assert all(t["motivo"].str.len() > 0)


def test_estable_recomienda_cuota_fija(resultados):
    r = resultados["CP-04"]
    assert r["variabilidad"] <= cd.UMBRAL_CV
    assert r["recomendacion"][0] == "fija"


def test_inviable_no_emite_plan_variable(resultados):
    r = resultados["CP-05"]
    assert r["recomendacion"][0] == "no_viable"
    assert not r["planes"]["determinista"].viable and not r["planes"]["robusto"].viable
    assert r["planes"]["robusto"].diagnostico


def test_motivo_del_tope(resultados):
    r = cd.correr("CP-01", monto=2500, con_palancas=False)
    primera = r["motivos"]["determinista"].iloc[0]
    assert "maximo permitido" in primera["motivo"]
    assert primera["cuota"] <= primera["tope"]


def test_utilidad_negativa_tiene_tope_cero(resultados):
    prod = resultados["CP-05"]["prod"]
    assert motivos.tope(prod, D("-100")) == 0


def test_caida_soportada_es_el_limite(resultados):
    r = resultados["CP-04"]
    plan, prod, caso = r["planes"]["cuota fija"], r["prod"], r["caso"]
    caida = r["caida_soportada"]["cuota fija"]
    assert caida is not None and 0 < caida < 1

    def deficit(c):
        ventas = [x * (1 - D(str(c))) for x in r["ingresos"].p50]
        return evaluar(prod, plan, [float(u) for u in utilidad_neta(ventas, caso.cliente)])["deficit"]

    assert deficit(caida) == 0
    assert deficit(round(caida + 0.01, 4)) > 0


def test_palancas_cumplen_su_propio_aviso():
    for o in cd.buscar_palancas(cd.CASOS["CP-05"]):
        assert abs(sum(o["pagos"]) - 3000 - o["costo"]) < 0.01
        if o["desembolso"] != cd.CASOS["CP-05"].desembolso:
            assert "cambia la fecha de desembolso" in o["avisos"]


def test_lo_recomendado_concilia(resultados):
    for r in resultados.values():
        codigo = r["recomendacion"][0]
        if codigo != "no_viable":
            assert r["conciliacion"]["cuota fija" if codigo == "fija" else codigo] == []


@pytest.mark.xfail(reason="optimizer.py: en 12 cuotas la ultima sale negativa; pendiente de Alex")
def test_doce_cuotas_concilia(resultados):
    r = resultados["CP-02"]
    assert r["conciliacion"]["determinista"] == [] and r["conciliacion"]["robusto"] == []


def test_sin_utilidad_ningun_monto_sirve():
    assert set(cd.montos_maximos(cd.CASOS["CP-05"], paso=500).values()) == {0}
