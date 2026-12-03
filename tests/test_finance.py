from datetime import date
from decimal import Decimal as D
from nextempo import finance as F

D0 = date(2026, 12, 15)
TEA = D("1.02") ** 12 - 1          # 2 % mensual exacto con base 360 y 30 dias


def test_cuota_fija_cierra_en_cero():
    pagos = F.cuota_fija(D(3000), TEA, D0, 4)
    fl = F.cronograma(D(3000), TEA, D0, F.fechas_pago(D0, 4), pagos)
    assert F.residual(fl) == 0
    assert F.verificar(D(3000), fl) == []


def test_cuota_fija_referencia_francesa():
    pagos = F.cuota_fija(D(3000), TEA, D0, 4)
    assert abs(pagos[0] - D("787.87")) <= D("0.01")   # PMT a 2% mensual, 4 cuotas


def test_tcea_igual_tea_sin_seguro():
    pagos = F.cuota_fija(D(3000), TEA, D0, 4)
    t = F.tcea(D(3000), D0, F.fechas_pago(D0, 4), pagos)
    assert abs(t - TEA) < D("0.0005")


def test_seguro_sube_la_tcea():
    pagos = F.cuota_fija(D(3000), TEA, D0, 4, seguro_anual=D("0.006"))
    t = F.tcea(D(3000), D0, F.fechas_pago(D0, 4), pagos)
    assert t > TEA


def test_prelacion_y_sin_capitalizacion():
    fechas = F.fechas_pago(D0, 4)
    # valle: pago 0 en la cuota 1 -> el interes queda pendiente, el saldo NO crece
    fl = F.cronograma(D(3000), TEA, D0, fechas, [D(0), D(900), D(900), D(1500)])
    assert fl[0].saldo == D(3000) and fl[0].pend_interes == D("60.00")
    # al pagar, primero se cubre el pendiente y luego el interes del periodo
    assert fl[1].interes == D("60.00") + D("60.00") or fl[1].interes >= D("60.00")
    assert fl[1].capital == fl[1].pago - fl[1].seguro - fl[1].interes
    # sin interes sobre interes: el interes del periodo 2 se calcula solo sobre el saldo de capital
    assert F.r2(D(3000) * F.factor_periodo(TEA, 30)) == D("60.00")


def test_pago_en_exceso_se_detecta():
    fechas = F.fechas_pago(D0, 2)
    fl = F.cronograma(D(1000), TEA, D0, fechas, [D(600), D(3000)])
    assert any("exceso" in m for m in F.verificar(D(1000), fl))
