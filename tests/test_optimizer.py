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


def test_permite_pendientes_y_concilia():
    # En el periodo 1 la utilidad es 0: la cuota debe ser 0 y el seguro+interes queda pendiente sin capitalizarse
    u_valle = [0, 1500, 2000, 3000]
    p = O.construir_plan(PROD, casos.DESEMBOLSO, N, u_valle, op=O.Opciones(tipo="determinista", enc_max=0.35))
    assert p.viable
    assert F.verificar(PROD.monto, p.cronograma) == []
    assert p.cronograma[0].pago == D("0.00")
    assert p.cronograma[0].pend_seguro + p.cronograma[0].pend_interes > 0
    assert p.cronograma[-1].pend_seguro == D("0.00") and p.cronograma[-1].pend_interes == D("0.00")
    # El interes del periodo 2 (120.00 = 60.00 pendiente + 60.00 del periodo) no capitaliza el pendiente
    assert p.cronograma[1].interes == D("120.00")
    assert any("pago diferido" in r for r in p.restricciones_activas)


def test_pagos_desde_capital_con_pendientes():
    pagos = O.pagos_desde_capital(PROD, casos.DESEMBOLSO, N, [0, 800, 1100, 1100], [61.34, 0, 0, 0])
    fechas = F.fechas_pago(casos.DESEMBOLSO, N, PROD.dias_periodo)
    crono = F.cronograma(PROD.monto, PROD.tea, casos.DESEMBOLSO, fechas, pagos, PROD.seguro_anual)
    assert F.verificar(PROD.monto, crono) == []
    assert pagos[0] == D("0.00")


def test_diagnostico_identifica_bloqueo():
    p_enc = O.construir_plan(PROD, casos.DESEMBOLSO, N, [376.24, 1091.26, 2267.86, 3438.53],
                             op=O.Opciones(tipo="determinista", enc_max=0.15))
    assert not p_enc.viable and "encarecimiento maximo" in p_enc.diagnostico

    p_liq = O.construir_plan(PROD, casos.DESEMBOLSO, N, [-5000, 1000, 2000, 3000],
                             op=O.Opciones(tipo="determinista", enc_max=0.50))
    assert not p_liq.viable and "liquidez/reserva" in p_liq.diagnostico

    p_tope = O.construir_plan(PROD, casos.DESEMBOLSO, N, [100, 100, 100, 100],
                              op=O.Opciones(tipo="determinista"))
    assert not p_tope.viable and "tope Cuota/Utilidad" in p_tope.diagnostico

    p_conc = O.construir_plan(PROD, casos.DESEMBOLSO, N, [0, 0, 100, 6000],
                              op=O.Opciones(tipo="robusto", enc_max=1.0))
    assert not p_conc.viable and "concentracion maxima" in p_conc.diagnostico


def test_milp_coincide_con_oraculo_enum():
    p_enum = O.construir_plan(PROD, casos.DESEMBOLSO, N, U50, U10, O.Opciones(tipo="robusto", metodo="enum", paso=50))
    p_milp = O.construir_plan(PROD, casos.DESEMBOLSO, N, U50, U10, O.Opciones(tipo="robusto", metodo="milp"))
    assert p_enum.viable and p_milp.viable
    assert F.verificar(PROD.monto, p_milp.cronograma) == []
    assert sum(p_milp.pagos) <= sum(p_enum.pagos) + D("0.05")
    assert p_milp.restricciones_activas


def test_tope_por_cuota_no_excede_por_redondeo():
    from dataclasses import replace
    prod_2500 = replace(PROD, monto=D(2500))
    u_base = [376.24, 1091.26, 2267.86, 3438.53]
    p = O.construir_plan(prod_2500, casos.DESEMBOLSO, N, u_base, op=O.Opciones(tipo="determinista"))
    assert p.viable
    assert F.verificar(prod_2500.monto, p.cronograma) == []
    assert S.evaluar(prod_2500, p, u_base)["cuotas_sobre_tope"] == 0


def test_perdida_inicial_da_cuota_cero_y_avisa():
    u = [-50, 1500, 2000, 3000]
    p = O.construir_plan(PROD, casos.DESEMBOLSO, N, u, op=O.Opciones(tipo="determinista", enc_max=0.50))
    assert p.viable and p.pagos[0] == D("0.00")
    assert F.verificar(PROD.monto, p.cronograma) == []
    assert any("acumula perdida" in r for r in p.restricciones_activas)
    assert S.evaluar(PROD, p, u)["cuotas_sobre_tope"] == 0      # cuota cero con perdida no excede el tope
    assert S.evaluar(PROD, p, u)["deficit"] == 50               # la perdida del negocio sigue a la vista


def test_redondeo_nunca_deja_cuotas_negativas():
    capital = [1000.006] * 8 + [0.0] * 4                         # redondear una a una sumaria de mas
    capital[7] = 8000 - sum(capital[:7])
    from dataclasses import replace
    prod = replace(PROD, monto=D(8000))
    pagos = O.pagos_desde_capital(prod, casos.DESEMBOLSO, 12, capital)
    crono = F.cronograma(prod.monto, prod.tea, casos.DESEMBOLSO,
                         F.fechas_pago(casos.DESEMBOLSO, 12, prod.dias_periodo), pagos, prod.seguro_anual)
    assert all(x >= 0 for x in pagos) and F.verificar(prod.monto, crono) == []
    assert pagos[8:] == [D("0.00")] * 4
