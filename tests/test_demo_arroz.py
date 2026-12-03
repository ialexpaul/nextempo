from decimal import Decimal as D

from nextempo import demo_arroz as d, finance as F, forecast as fc

MARZO = d.DESEMBOLSOS["marzo 2027 (llega a la cosecha)"]


def test_utilidad_y_choque():
    u = d.utilidad_neta([D(2000), D(2000)], d.CLIENTE)
    assert u == [D(100), D(100)]  # 2000 - 1300 - 4*150
    c = d.choque(u)
    assert c == [D(-300), D(400)] and sum(u) - sum(c) == d.SOBRECOSTO


def test_marzo_sigue_la_cosecha_y_la_cuota_fija_concilia():
    r = d.correr(MARZO, fc.cargar())
    assert [f.month for f in r["fechas"]] == [3, 4, 5, 6]
    assert r["ingresos"].p50[3] > r["ingresos"].p50[0]
    plan = r["planes"]["cuota fija"]
    assert F.verificar(r["prod"].monto, plan.cronograma) == []


def test_sin_pendientes_el_robusto_no_es_viable_con_utilidad_negativa():
    r = d.correr(MARZO, fc.cargar())
    assert r["escenarios"]["adverso (choque)"][0] < 0
    assert not r["planes"]["robusto"].viable


def test_monto_maximo_variable_supera_al_fijo():
    r = d.correr(MARZO, fc.cargar())
    assert d.monto_maximo(r, "determinista", MARZO) > d.monto_maximo(r, "cuota fija", MARZO) > 0
