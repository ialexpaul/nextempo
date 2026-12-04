"""Motor financiero exacto (Decimal). Responsable: Alex.

Reglas (FAQ del owner): base 360, TEA unica, orden de pago pendientes -> seguros ->
intereses -> capital, lo impago queda pendiente y NO se capitaliza ni genera interes.
"""
from __future__ import annotations
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP, getcontext
from functools import lru_cache
from typing import List, Sequence

from .contrato import FilaCronograma

getcontext().prec = 40
CENT = Decimal("0.01")
PRECISION = Decimal("1e-14")   # las biparticiones paran aqui: muy por debajo del centavo


def r2(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


@lru_cache(maxsize=4096)          # la potencia decimal es lenta y se repite miles de veces
def factor_periodo(tea: Decimal, dias: int) -> Decimal:
    """(1+TEA)^(dias/360) - 1"""
    return (Decimal(1) + tea) ** (Decimal(dias) / Decimal(360)) - Decimal(1)


def fechas_pago(desembolso: date, n: int, dias_periodo: int = 30) -> List[date]:
    return [desembolso + timedelta(days=dias_periodo * (k + 1)) for k in range(n)]


def cronograma(monto: Decimal, tea: Decimal, desembolso: date, fechas: Sequence[date],
               pagos: Sequence[Decimal], seguro_anual: Decimal = Decimal("0")) -> List[FilaCronograma]:
    saldo = Decimal(monto)
    pend_s = Decimal(0)
    pend_i = Decimal(0)
    previa = desembolso
    filas: List[FilaCronograma] = []
    for k, (f, x) in enumerate(zip(fechas, pagos), start=1):
        dias = (f - previa).days
        seg = r2(saldo * seguro_anual * Decimal(dias) / Decimal(360))
        itr = r2(saldo * factor_periodo(tea, dias))
        resto = Decimal(x)
        # 1) pendientes, 2) seguro, 3) interes, 4) capital
        deuda_s = pend_s + seg
        deuda_i = pend_i + itr
        pag_s = min(resto, deuda_s); resto -= pag_s
        pag_i = min(resto, deuda_i); resto -= pag_i
        cap = min(resto, saldo)
        pend_s = deuda_s - pag_s
        pend_i = deuda_i - pag_i
        saldo = saldo - cap
        filas.append(FilaCronograma(k, f, dias, Decimal(x), pag_s, pag_i, cap, pend_s, pend_i, saldo))
        previa = f
    return filas


def residual(filas: Sequence[FilaCronograma]) -> Decimal:
    u = filas[-1]
    return u.saldo + u.pend_seguro + u.pend_interes


def cuota_fija(monto: Decimal, tea: Decimal, desembolso: date, n: int,
               seguro_anual: Decimal = Decimal("0"), dias_periodo: int = 30) -> List[Decimal]:
    """Cuota constante (la ultima ajusta centavos para cerrar en cero)."""
    fechas = fechas_pago(desembolso, n, dias_periodo)
    lo, hi = Decimal(0), Decimal(monto) * 2
    while hi - lo > PRECISION:
        mid = (lo + hi) / 2
        fl = cronograma(monto, tea, desembolso, fechas, [mid] * n, seguro_anual)
        deuda = fl[-1].saldo + fl[-1].pend_seguro + fl[-1].pend_interes
        if deuda > 0:
            lo = mid
        else:
            hi = mid
    x = r2(hi)
    pagos = [x] * n
    fl = cronograma(monto, tea, desembolso, fechas, pagos, seguro_anual)
    # ajuste de la ultima cuota para cerrar exacto
    previo = fl[-2] if n > 1 else None
    saldo_prev = previo.saldo if previo else Decimal(monto)
    dias = fl[-1].dias
    seg = r2(saldo_prev * seguro_anual * Decimal(dias) / Decimal(360))
    itr = r2(saldo_prev * factor_periodo(tea, dias))
    pend_s = previo.pend_seguro if previo else Decimal(0)
    pend_i = previo.pend_interes if previo else Decimal(0)
    pagos[-1] = saldo_prev + seg + itr + pend_s + pend_i
    return pagos


def tcea(monto: Decimal, desembolso: date, fechas: Sequence[date], pagos: Sequence[Decimal]) -> Decimal:
    """TCEA por XIRR en base 360: suma pago/(1+r)^(dias/360) = monto."""
    def valor(r: Decimal) -> Decimal:
        return sum((Decimal(p) / (Decimal(1) + r) ** (Decimal((f - desembolso).days) / Decimal(360))
                    for f, p in zip(fechas, pagos)), Decimal(0))
    lo, hi = Decimal("0"), Decimal("20")
    while hi - lo > PRECISION:
        mid = (lo + hi) / 2
        if valor(mid) > monto:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def concentracion_max(filas: Sequence[FilaCronograma], monto: Decimal) -> Decimal:
    return max(f.capital for f in filas) / Decimal(monto)


def verificar(monto: Decimal, filas: Sequence[FilaCronograma]) -> List[str]:
    """Conciliacion independiente. Devuelve lista de problemas (vacia = OK)."""
    p: List[str] = []
    if residual(filas) != 0:
        p.append(f"No cierra en cero: residual {residual(filas)}")
    if sum(f.capital for f in filas) != Decimal(monto) - filas[-1].saldo:
        p.append("Capital pagado + saldo final no suma el monto")
    for f in filas:
        if f.pago != f.seguro + f.interes + f.capital:
            p.append(f"Cuota {f.n}: el pago no cuadra con seguro+interes+capital (hay exceso)")
        if f.capital > 0 and (f.pend_seguro > 0 or f.pend_interes > 0):
            p.append(f"Cuota {f.n}: se pago capital con pendientes (viola la prelacion)")
    return p
