"""Por que cada cuota es alta, baja o cero, y cuanta caida de ventas aguanta un plan. Responsable: Jheyson.

El tope de cada cuota es factor x max(utilidad, 0): en un periodo con utilidad negativa el tope es 0.
No modifica el motor ni el optimizador: solo lee sus resultados.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence

import pandas as pd

from .contrato import Cliente, Plan, Producto
from .demo_arroz import utilidad_neta
from .scenarios import evaluar

TOL = 0.05  # soles


def tope(prod: Producto, utilidad) -> float:
    return float(prod.factor_asesor) * max(float(utilidad), 0.0)


def cuotas_sobre_tope(prod: Producto, plan: Plan, utilidad: Sequence) -> int:
    return sum(float(x) > tope(prod, u) + 1e-9 for x, u in zip(plan.pagos, utilidad))


def _reserva_pieza(prod: Producto, plan: Plan, i: int, capital_min: float = 0.05) -> bool:
    """La cuota siguiente lleva justo la pieza minima y juntas superarian la concentracion maxima."""
    if i + 1 >= len(plan.cronograma):
        return False
    M = float(prod.monto)
    actual, siguiente = float(plan.cronograma[i].capital), float(plan.cronograma[i + 1].capital)
    return abs(siguiente - capital_min * M) <= 1.0 and actual + siguiente > float(prod.conc_max) * M


def explicar_cuotas(prod: Producto, plan: Plan, escenarios: Dict[str, Sequence]) -> pd.DataFrame:
    """Una fila por cuota con su motivo.

    escenarios: utilidades por periodo con las que se diseno el plan; el primero es el base.
    En el plan robusto van base y adverso, y manda el tope mas exigente.
    """
    if not plan.viable:
        return pd.DataFrame(columns=["n", "fecha", "utilidad", "tope", "cuota", "nivel", "motivo"])
    nombres = list(escenarios)
    media = sum(float(x) for x in plan.pagos) / len(plan.pagos)
    filas, deuda_previa = [], float(prod.monto)
    for i, f in enumerate(plan.cronograma):
        topes = [tope(prod, escenarios[k][i]) for k in nombres]
        limite = min(topes)
        manda = nombres[topes.index(limite)]
        u = float(escenarios[nombres[0]][i])
        cuota, capital = float(f.pago), float(f.capital)
        pendiente = float(f.pend_seguro + f.pend_interes)
        nivel = "cero" if cuota == 0 else ("alta" if cuota >= media else "baja")
        if deuda_previa <= 0:
            motivo = "Sin cuota: la deuda ya quedo cancelada."
        elif cuota == 0:
            causa = (f"la utilidad del escenario {manda} es negativa" if limite <= 0
                     else "el capital se programa en otros periodos")
            motivo = f"Cuota cero porque {causa}."
            if pendiente > 0:
                motivo += f" Quedan S/ {pendiente:.2f} de seguro e interes pendientes, sin capitalizarse."
        elif plan.tipo == "fija":
            if cuota > limite + 1e-9:
                motivo = f"Cuota igual todos los periodos: supera el tope en S/ {cuota - limite:.2f}."
            else:
                motivo = f"Cuota igual todos los periodos: cabe en el tope (usa el {cuota / limite:.0%})."
        elif cuota > limite + 1e-9:
            motivo = f"Supera el tope en S/ {cuota - limite:.2f}."
        elif limite - cuota <= TOL:
            motivo = (f"Cuota {nivel}: paga el maximo permitido, {float(prod.factor_asesor):.0%} de la utilidad "
                      f"del escenario {manda}.")
        elif plan.tipo == "robusto" and capital >= float(prod.conc_max) * float(prod.monto) - TOL:
            motivo = f"Cuota {nivel}: limitada por el maximo de {float(prod.conc_max):.0%} del capital en una cuota."
        elif plan.tipo == "robusto" and _reserva_pieza(prod, plan, i):
            motivo = (f"Cuota {nivel}: deja la pieza minima de capital para la siguiente, porque pagar todo el saldo "
                      f"aqui superaria el {float(prod.conc_max):.0%} del capital en una cuota.")
        elif float(f.saldo) == 0:
            motivo = f"Cuota {nivel}: paga el saldo que quedaba y cancela la deuda."
        else:
            motivo = f"Cuota {nivel}: queda bajo el tope porque otra regla del plan fija el monto."
        filas.append({"n": f.n, "fecha": f.fecha.isoformat(), "utilidad": round(u, 2), "tope": round(limite, 2),
                      "cuota": cuota, "nivel": nivel, "motivo": motivo})
        deuda_previa = float(f.saldo) + pendiente
    return pd.DataFrame(filas)


def caida_soportada(prod: Producto, plan: Plan, ingresos: Sequence, cliente: Cliente) -> Optional[float]:
    """Mayor caida pareja de ventas (0 a 1) con la que el plan sigue sin deficit de caja.

    None si el plan no existe o ya tiene deficit sin ninguna caida.
    """
    if not plan.viable:
        return None

    def deficit(caida: float) -> float:
        ventas = [x * (1 - type(x)(str(round(caida, 6)))) for x in ingresos]
        return evaluar(prod, plan, [float(u) for u in utilidad_neta(ventas, cliente)])["deficit"]

    if deficit(0.0) > 0:
        return None
    bajo, alto = 0.0, 1.0
    for _ in range(30):
        medio = (bajo + alto) / 2
        bajo, alto = (medio, alto) if deficit(medio) <= 0 else (bajo, medio)
    return round(bajo, 4)
