"""Optimizador de planes de pago. Responsable: Alex.

Formulacion (lineal en el capital c_t y pendiente p_t de cada cuota, con n periodos):
  saldo_t = M - sum_{j<=t} c_j ;  interes+seguro_t = k * saldo_{t-1}
  x_t = c_t + k*saldo_{t-1} + p_{t-1} - p_t >= 0  (p_{-1} = 0, p_{n-1} = 0)
  Restricciones por escenario s (base / adverso):
    - tope Cuota/Utilidad:  x_t <= factor * max(u_{s,t}, 0)
    - liquidez/reserva:     sum_{tau<=t} x_tau <= max(sum_{tau<=t} u_{s,tau}, 0)
      (si el negocio acumula perdida, la cuota es cero: el plan no agrega salida de caja; se avisa en el plan)
  Duras: capital por cuota <= conc_max*M (y_t binaria: hay capital en la cuota), pieza minima de capital,
         prelacion (si y_t=1 entonces p_t=0: no se paga capital con pendientes),
         encarecimiento <= enc_max sobre el costo de la cuota fija, cero pendientes al vencimiento.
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
    nv = 3 * n  # [c_0..c_{n-1}, p_0..p_{n-1}, y_0..y_{n-1}]
    big_p = max(1.0, n * k * M * 1.1)
    # x_t = c_t - k*sum_{j<t} c_j + p_{t-1} - p_t + k*M
    Ax = np.zeros((n, nv))
    for t in range(n):
        Ax[t, t] = 1.0
        for j in range(t):
            Ax[t, j] = -k
        Ax[t, n + t] = -1.0
        if t > 0:
            Ax[t, n + t - 1] = 1.0
    bx = k * M
    filas, lb, ub = [], [], []
    for t in range(n):                                  # x_t >= 0
        filas.append(Ax[t]); lb.append(-bx); ub.append(np.inf)
    cum = np.cumsum(Ax, axis=0)
    for u in escenarios:
        for t in range(n):                              # tope por cuota
            filas.append(Ax[t]); lb.append(-np.inf); ub.append(max(ft * max(float(u[t]), 0.0) - 0.02, 0.0) - bx)
        for t in range(n):                              # liquidez acumulada
            tope_liq = max(float(np.sum(u[:t + 1])) - 0.02, 0.0)   # margen por redondeo a centavos
            filas.append(cum[t]); lb.append(-np.inf); ub.append(tope_liq - (t + 1) * bx)
    e = np.zeros(nv); e[:n] = 1.0
    filas.append(e); lb.append(M); ub.append(M)         # suma de capital = monto
    for t in range(n):
        r = np.zeros(nv); r[t] = 1.0; r[2 * n + t] = -conc * M
        filas.append(r); lb.append(-np.inf); ub.append(0.0)
        r = np.zeros(nv); r[t] = 1.0; r[2 * n + t] = -capmin * M
        filas.append(r); lb.append(0.0); ub.append(np.inf)
        r = np.zeros(nv); r[n + t] = 1.0; r[2 * n + t] = big_p
        filas.append(r); lb.append(-np.inf); ub.append(big_p)  # prelacion: si y_t=1 -> p_t=0
    costo = Ax.sum(axis=0)                              # sum_t x_t
    if np.isfinite(costo_max):
        filas.append(costo); lb.append(-np.inf); ub.append(M + costo_max - n * bx)
    c_obj = costo.copy()
    c_obj[n:2 * n] += 1e-6                              # desempate: evitar pendientes innecesarios
    ub_vars = np.r_[np.full(n, M), np.full(n - 1, big_p), 0.0, np.ones(n)]  # p_{n-1} = 0
    res = milp(c=c_obj, constraints=LinearConstraint(np.array(filas), lb, ub),
               integrality=np.r_[np.zeros(2 * n), np.ones(n)],
               bounds=Bounds(np.zeros(nv), ub_vars))
    if not res.success:
        return None
    return list(res.x[:n]), list(res.x[n:2 * n])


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
        ok &= (x <= ft * np.maximum(u, 0.0) + 1e-9).all(axis=1)
        ok &= (cx <= np.maximum(np.cumsum(u), 0.0) + 1e-9).all(axis=1)
    if not ok.any():
        return None
    costo = np.where(ok, x.sum(axis=1), np.inf)
    mejor = np.flatnonzero(costo <= costo.min() + 1e-9)
    # desempate: capital mas tardio (cimas), luego lexicografico
    elegido = mejor[np.lexsort(c[mejor].T[::-1])[-1]] if len(mejor) > 1 else mejor[0]
    return list(c[elegido]), [0.0] * n


# ---------------------------------------------------------------- API publica
def pagos_desde_capital(
    prod: Producto,
    desembolso: date,
    n: int,
    capital: Sequence[float],
    pendientes: Optional[Sequence[float]] = None,
) -> List[D]:
    """Convierte capital (y pendientes opcionales) por cuota a pagos exactos en centavos (Decimal) y cierra en cero."""
    # Se redondea el capital ACUMULADO: asi ninguna cuota sale negativa y los centavos no se van al final
    cap, exacto, previo = [], D(0), D(0)
    for i, x in enumerate(capital):
        exacto += D(str(float(x)))
        acumulado = prod.monto if i == len(capital) - 1 else min(max(F.r2(exacto), previo), prod.monto)
        if prod.monto - acumulado <= F.CENT:      # un centavo suelto se cancela en la misma cuota
            acumulado = prod.monto
        cap.append(acumulado - previo)
        previo = acumulado
    pend = [F.r2(D(str(round(x, 2)))) for x in pendientes] if pendientes is not None else [D(0)] * n
    pend[-1] = D(0)
    fechas = F.fechas_pago(desembolso, n, prod.dias_periodo)
    saldo, pend_prev, previa, pagos = D(prod.monto), D(0), desembolso, []
    for f, c, p in zip(fechas, cap, pend):
        dias = (f - previa).days
        seg = F.r2(saldo * prod.seguro_anual * D(dias) / D(360))
        itr = F.r2(saldo * F.factor_periodo(prod.tea, dias))
        deuda = pend_prev + seg + itr
        p_actual = D(0) if c > 0 else min(max(p, D(0)), deuda)
        pagos.append(c + deuda - p_actual)
        saldo -= c
        pend_prev = p_actual
        previa = f
    return pagos


def _restricciones_activas(
    prod: Producto,
    crono: Sequence[F.FilaCronograma],
    escenarios: Sequence[Sequence[float]],
    op: Opciones,
    conc: float,
    costo_max: float,
) -> List[str]:
    """Identifica que limite fija cada cuota y si el tope de encarecimiento esta activo."""
    M = float(prod.monto)
    ft = float(prod.factor_asesor)
    tol = 0.05
    activas: List[str] = []
    cum_x = 0.0
    for f in crono:
        t = f.n - 1
        x_t = float(f.pago)
        c_t = float(f.capital)
        p_t = float(f.pend_seguro + f.pend_interes)
        cum_x += x_t
        limites: List[str] = []
        if p_t > 0 or x_t == 0:
            limites.append("pago diferido (pendiente)")
        if any(ft * max(float(u[t]), 0.0) - x_t <= tol for u in escenarios):
            limites.append("tope Cuota/Utilidad")
        if any(max(float(sum(u[:t + 1])), 0.0) - cum_x <= tol for u in escenarios):
            limites.append("liquidez/reserva")
        if conc < 1.0 and c_t >= conc * M - tol:
            limites.append(f"concentracion maxima ({conc:.0%})")
        if c_t > 0 and abs(c_t - op.capital_min * M) <= tol:
            limites.append(f"capital minimo ({op.capital_min:.0%})")
        if not limites and f.n == len(crono):
            limites.append("cierre de saldo")
        if limites:
            activas.append(f"Cuota {f.n}: {', '.join(limites)}")
    for u in escenarios:
        acumulada = np.cumsum([float(v) for v in u])
        if acumulada.min() < -tol:
            t = int(acumulada.argmin())
            activas.append(f"Aviso: el negocio acumula perdida de S/ {-acumulada[t]:.2f} hasta la cuota {t + 1}; "
                           "el plan no cobra ahi, pero ese faltante debe cubrirse con la reserva u otra fuente")
            break
    if op.tipo == "determinista" and max(float(f.capital) for f in crono) > float(prod.conc_max) * M + tol:
        activas.append(f"Aviso: concentra mas del {float(prod.conc_max):.0%} del capital en una cuota "
                       "(requiere excepcion)")
    costo_plan = sum(float(f.pago) for f in crono) - M
    if np.isfinite(costo_max) and costo_plan >= costo_max - tol:
        activas.append(f"Plan: tope de encarecimiento ({op.enc_max:.0%})")
    return activas


def _diagnosticar_bloqueo(
    prod: Producto,
    desembolso: date,
    n: int,
    escenarios: Sequence[Sequence[float]],
    op: Opciones,
    conc: float,
    costo_fija: float,
    costo_max: float,
    metodo: str,
) -> str:
    """Identifica que restriccion(es) impiden encontrar un plan viable."""
    M, k, ft = float(prod.monto), _k(prod), float(prod.factor_asesor)
    bloqueos: List[str] = []
    for u in escenarios:
        cum_u = float(sum(u))
        if cum_u < M - 1e-6:
            bloqueos.append(f"liquidez/reserva (utilidad acumulada del plazo S/ {cum_u:.2f} < monto S/ {M:.2f})")
        cap_tope = sum(ft * max(float(ut), 0.0) for ut in u)
        if cap_tope < M - 1e-6:
            bloqueos.append(f"tope Cuota/Utilidad insuficiente (suma de topes S/ {cap_tope:.2f} < monto S/ {M:.2f})")
    if metodo == "milp" or HAY_SCIPY:
        res_sin_enc = _resolver_milp(M, k, n, escenarios, ft, conc, op.capital_min, np.inf)
        if res_sin_enc is not None:
            pagos_r = pagos_desde_capital(prod, desembolso, n, res_sin_enc[0], res_sin_enc[1])
            enc_req = (float(sum(pagos_r) - prod.monto) / costo_fija) - 1.0 if costo_fija > 0 else 0.0
            bloqueos.append(f"encarecimiento maximo ({op.enc_max:.0%}; requiere al menos {enc_req:.1%})")
        elif not bloqueos:
            if _resolver_milp(M, k, n, escenarios, ft, 1.0, op.capital_min, costo_max) is not None:
                bloqueos.append(f"concentracion maxima ({conc:.0%})")
            if _resolver_milp(M, k, n, escenarios, ft, conc, 0.0, costo_max) is not None:
                bloqueos.append(f"capital minimo por cuota ({op.capital_min:.0%})")
            if not bloqueos and _resolver_milp(M, k, n, escenarios, ft, 1.0, 0.0, np.inf) is not None:
                bloqueos.append("combinacion de encarecimiento, concentracion y capital minimo")
    if bloqueos:
        return "Bloqueado por: " + "; ".join(dict.fromkeys(bloqueos)) + "."
    return "Ninguna estructura cumple a la vez tope Cuota/Utilidad, reserva, concentracion y encarecimiento."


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
    costo_fija = _costo_fija(prod, desembolso, n)
    costo_max = costo_fija * (1 + op.enc_max)
    metodo = op.metodo
    if metodo == "auto":
        metodo = "milp" if HAY_SCIPY else "enum"
    args = (M, k, n, escenarios, ft, conc, op.capital_min, costo_max)
    sol = _resolver_milp(*args) if metodo == "milp" else _resolver_enum(*args, op.paso)
    if sol is None:
        diag = _diagnosticar_bloqueo(prod, desembolso, n, escenarios, op, conc, costo_fija, costo_max, metodo)
        return Plan(tipo=op.tipo, pagos=[], viable=False, diagnostico=diag)
    cap, pend = sol
    pagos = pagos_desde_capital(prod, desembolso, n, cap, pend)
    fechas = F.fechas_pago(desembolso, n, prod.dias_periodo)
    crono = F.cronograma(prod.monto, prod.tea, desembolso, fechas, pagos, prod.seguro_anual)
    problemas = F.verificar(prod.monto, crono) + [f"Cuota {f.n} negativa" for f in crono if f.pago < 0]
    if problemas:
        return Plan(tipo=op.tipo, pagos=[], viable=False,
                    diagnostico="El cronograma no concilia: " + "; ".join(problemas) + ".")
    activas = _restricciones_activas(prod, crono, escenarios, op, conc, costo_max)
    return Plan(tipo=op.tipo, pagos=pagos, cronograma=crono,
                tcea=F.tcea(prod.monto, desembolso, fechas, pagos),
                concentracion_max=F.concentracion_max(crono, prod.monto),
                restricciones_activas=activas, viable=True)


def plan_fijo(prod: Producto, desembolso: date, n: int) -> Plan:
    pagos = F.cuota_fija(prod.monto, prod.tea, desembolso, n, prod.seguro_anual, prod.dias_periodo)
    fechas = F.fechas_pago(desembolso, n, prod.dias_periodo)
    crono = F.cronograma(prod.monto, prod.tea, desembolso, fechas, pagos, prod.seguro_anual)
    return Plan(tipo="fija", pagos=pagos, cronograma=crono,
                tcea=F.tcea(prod.monto, desembolso, fechas, pagos),
                concentracion_max=F.concentracion_max(crono, prod.monto))
