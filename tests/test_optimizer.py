from decimal import Decimal as D
from nextempo import casos, finance as F, optimizer as O, scenarios as S

PROD, N = casos.agro(D("0.00535"))
U50 = [1290, 1420, 1490, 2280]                      # calendario sintetico provisional (a calibrar)
U10 = [1290, 1420, 1490 - 300 - 100, 2280 + 300]    # retraso de cobro 300 y sobrecosto 100 (mes 3)
FIJA = O.plan_fijo(PROD, casos.DESEMBOLSO, N)


def _robusto():
    return O.construir_plan(PROD, casos.DESEMBOLSO, N, U50, U10, O.Opciones(tipo="robusto", metodo="enum", paso=50))


def test_costo_cuota_fija_cercano_al_concepto():
    assert abs(sum(FIJA.pagos) - PROD.monto - D("154.90")) < D("0.10")


def test_cuota_fija_incumple_tope():
    assert S.evaluar(PROD, FIJA, U50)["cuotas_sobre_tope"] == 2
    assert S.evaluar(PROD, FIJA, U10)["cuotas_sobre_tope"] == 3


def test_robusto_cumple_en_base_y_adverso_y_concilia():
    p = _robusto()
    assert p.viable
    assert F.verificar(PROD.monto, p.cronograma) == []
    for u in (U50, U10):
        m = S.evaluar(PROD, p, u)
        assert m["deficit"] == 0 and m["cuotas_sobre_tope"] == 0
    assert p.concentracion_max <= PROD.conc_max + D("0.001")
    assert sum(p.pagos) - PROD.monto >= sum(FIJA.pagos) - PROD.monto   # cuesta algo mas que la fija


def test_inviable_se_bloquea():
    u_malo = [100, 100, 100, 100]
    p = O.construir_plan(PROD, casos.DESEMBOLSO, N, u_malo, u_malo, O.Opciones(metodo="enum", paso=50))
    assert not p.viable and p.diagnostico
