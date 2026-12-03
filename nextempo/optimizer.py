"""Optimizador de planes de pago. Responsable: Alex.

Formulacion (lineal en el capital c_t de cada cuota, con n periodos):
  saldo_t = M - sum_{j<=t} c_j ;  interes+seguro_t = k * saldo_{t-1} ;  x_t = c_t + k*saldo_{t-1}
  Restricciones por escenario s (base / adverso):
    - tope Cuota/Utilidad:  x_t <= factor * u_{s,t}
    - liquidez/reserva:     sum_{tau<=t} x_tau <= sum_{tau<=t} u_{s,tau}
  Duras: capital por cuota <= conc_max*M (y_t binaria: hay capital en la cuota), pieza minima de capital,
         encarecimiento <= enc_max sobre el costo de la cuota fija, cero pendientes (x_t cubre seguro+interes).
  Objetivo: minimizar el costo total (equivale a amortizar lo antes posible dentro de lo que cada cima permite).
Metodos: 'milp' (SciPy/HiGHS) o 'enum' (enumeracion exacta con NumPy, solo n<=4: oraculo de pruebas).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal as D
from typing import List, Optional, Sequence

import numpy as np

from . import finance as F
from .contrato import Producto, Plan

try:  # SciPy es opcional para poder probar sin instalarlo
    from scipy.optimize import milp, LinearConstraint, Bounds
    HAY_SCIPY = True
except Exception:  # pragma: no cover
    HAY_SCIPY = False


@dataclass
class Opciones:
    tipo: str = "robusto"          # 'determinista' | 'robusto'
    capital_min: float = 0.05      # pieza minima de capital (fraccion del monto)
    enc_max: float = 0.15          # encarecimiento maximo vs costo de la cuota fija
    metodo: str = "auto"           # 'auto' | 'milp' | 'enum'
    paso: float = 10.0             # paso (S/) de la enumeracion


def _k(prod: Producto) -> float:
    f = float(F.factor_periodo(prod.tea, prod.dias_periodo))
    return f + float(prod.seguro_anual) * prod.dias_periodo / 360.0


def _costo_fija(prod: Producto, desembolso: date, n: int) -> float:
    p = F.cuota_fija(prod.monto, prod.tea, desembolso, n, prod.seguro_anual, prod.dias_periodo)
    return float(sum(p) - prod.monto)


# ---------------------------------------------------------------- MILP (SciPy / HiGHS)
def _resolver_milp(M, k, n, escenarios, ft, conc, capmin, costo_max):
    nv = 2 * n
    # x_t = c_t - k*sum_{j<t} c_j + k*M
    Ax = np.zeros((n, nv))
    for t in range(n):
        Ax[t, t] = 1.0
        for j in range(t):
            Ax[t, j] = -k
    bx = k * M
    filas, lb, ub = [], [], []
    for u in escenarios:
        for t in range(n):                          # tope por cuota
            filas.append(Ax[t]); lb.append(-np.inf); ub.append(ft * u[t] - bx)
        cum = np.cumsum(Ax, axis=0)
        for t in range(n):                          # liquidez acumulada
            filas.append(cum[t]); lb.append(-np.inf); ub.append(float(np.sum(u[:t + 1])) - (t + 1) * bx)
    e = np.zeros(nv); e[:n] = 1.0
    filas.append(e); lb.append(M); ub.append(M)     # suma de capital = monto
    for t in range(n):
        r = np.zeros(nv); r[t] = 1.0; r[n + t] = -conc * M
        filas.append(r); lb.append(-np.inf); ub.append(0.0)
        r = np.zeros(nv); r[t] = 1.0; r[n + t] = -capmin * M
        filas.append(r); lb.append(0.0); ub.append(np.inf)
    costo = Ax.sum(axis=0)                           # sum_t x_t
    filas.append(costo); lb.append(-np.inf); ub.append(M + costo_max - n * bx)
    A = np.array(filas)
    res = milp(c=costo, constraints=LinearConstraint(A, lb, ub),
               integrality=np.r_[np.zeros(n), np.ones(n)],
               bounds=Bounds(np.zeros(nv), np.r_[np.full(n, M), np.ones(n)]))
    if not res.success:
        return None
    return list(res.x[:n])


# ---------------------------------------------------------------- Enumeracion exacta (oraculo)
def _composiciones(U: int, n: int) -> np.ndarray:
    filas = np.arange(U + 1, dtype=np.int32).reshape(-1, 1)
    for _ in range(1, n - 1):
        suma = filas.sum(axis=1)
        cuenta = U - suma + 1
        idx = np.repeat(np.arange(len(filas)), cuenta)
        inicio = np.cumsum(cuenta) - cuenta
        nuevo = np.arange(cuenta.sum()) - np.repeat(inicio, cuenta)
        filas = np.hstack([filas[idx], nuevo.reshape(-1, 1).astype(np.int32)])
    ultimo = U - filas.sum(axis=1)
    return np.hstack([filas, ultimo.reshape(-1, 1)])


def _resolver_enum(M, k, n, escenarios, ft, conc, capmin, costo_max, paso):
    if n > 4:
        raise ValueError("La enumeracion solo sirve para n<=4; use metodo='milp'")
    U = int(round(M / paso))
    c = _composiciones(U, n).astype(np.float64) * paso            # (N, n)
    ok = np.ones(len(c), dtype=bool)
    ok &= (c <= conc * M + 1e-9).all(axis=1)
    ok &= ((c == 0) | (c >= capmin * M - 1e-9)).all(axis=1)
    saldo_prev = M - np.cumsum(c, axis=1) + c                     # saldo al inicio de cada periodo
    x = c + k * saldo_prev
    cx = np.cumsum(x, axis=1)
    ok &= (x.sum(axis=1) - M <= costo_max + 1e-9)
    for u in escenarios:
        u = np.asarray(u, dtype=float)
        ok &= (x <= ft * u + 1e-9).all(axis=1)
        ok &= (cx <= np.cumsum(u) + 1e-9).all(axis=1)
    if not ok.any():
        return None
    costo = np.where(ok, x.sum(axis=1), np.inf)
    mejor = np.flatnonzero(costo <= costo.min() + 1e-9)
    # desempate: capital mas tardio (cimas), luego lexicografico
    elegido = mejor[np.lexsort(c[mejor].T[::-1])[-1]] if len(mejor) > 1 else mejor[0]
    return list(c[elegido])


# ---------------------------------------------------------------- API publica
def pagos_desde_capital(prod: Producto, desembolso: date, n: int, capital: Sequence[float]) -> List[D]:
    """Convierte capital por cuota a pagos exactos en centavos (Decimal) y cierra en cero."""
    cap = [F.r2(D(str(round(x, 2)))) for x in capital]
    cap[-1] = prod.monto - sum(cap[:-1])
    fechas = F.fechas_pago(desembolso, n, prod.dias_periodo)
    saldo, previa, pagos = D(prod.monto), desembolso, []
    for f, c in zip(fechas, cap):
        dias = (f - previa).days
        seg = F.r2(saldo * prod.seguro_anual * D(dias) / D(360))
        itr = F.r2(saldo * F.factor_periodo(prod.tea, dias))
        pagos.append(c + seg + itr)
        saldo -= c
        previa = f
    return pagos


def construir_plan(prod: Producto, desembolso: date, n: int,
                   u_base: Sequence[float], u_adverso: Optional[Sequence[float]] = None,
                   op: Optional[Opciones] = None) -> Plan:
    op = op or Opciones()
    M, k, ft = float(prod.monto), _k(prod), float(prod.factor_asesor)
    if op.tipo == "determinista":
        escenarios, conc = [list(u_base)], 1.0
    elif op.tipo == "robusto":
        escenarios = [list(u_base)] + ([list(u_adverso)] if u_adverso is not None else [])
        conc = float(prod.conc_max)
    else:
        raise ValueError("tipo debe ser 'determinista' o 'robusto'")
    costo_max = _costo_fija(prod, desembolso, n) * (1 + op.enc_max)
    metodo = op.metodo
    if metodo == "auto":
        metodo = "milp" if HAY_SCIPY else "enum"
    args = (M, k, n, escenarios, ft, conc, op.capital_min, costo_max)
    cap = _resolver_milp(*args) if metodo == "milp" else _resolver_enum(*args, op.paso)
    if cap is None:
        return Plan(tipo=op.tipo, pagos=[], viable=False,
                    diagnostico="Ninguna estructura cumple a la vez tope Cuota/Utilidad, reserva y concentracion.")
    pagos = pagos_desde_capital(prod, desembolso, n, cap)
    fechas = F.fechas_pago(desembolso, n, prod.dias_periodo)
    crono = F.cronograma(prod.monto, prod.tea, desembolso, fechas, pagos, prod.seguro_anual)
    return Plan(tipo=op.tipo, pagos=pagos, cronograma=crono,
                tcea=F.tcea(prod.monto, desembolso, fechas, pagos),
                concentracion_max=F.concentracion_max(crono, prod.monto), viable=True)


def plan_fijo(prod: Producto, desembolso: date, n: int) -> Plan:
    pagos = F.cuota_fija(prod.monto, prod.tea, desembolso, n, prod.seguro_anual, prod.dias_periodo)
    fechas = F.fechas_pago(desembolso, n, prod.dias_periodo)
    crono = F.cronograma(prod.monto, prod.tea, desembolso, fechas, pagos, prod.seguro_anual)
    return Plan(tipo="fija", pagos=pagos, cronograma=crono,
                tcea=F.tcea(prod.monto, desembolso, fechas, pagos),
                concentracion_max=F.concentracion_max(crono, prod.monto))
