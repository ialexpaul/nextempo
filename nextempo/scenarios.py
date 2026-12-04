"""Comparador de resiliencia. Responsable: Jheyson (base escrita por Claude)."""
from __future__ import annotations
from datetime import date
from decimal import Decimal as D
from typing import Dict, Sequence

from .contrato import Producto, Plan


def evaluar(prod: Producto, plan: Plan, u: Sequence[float]) -> Dict[str, float]:
    """Metricas de un plan frente a una trayectoria de utilidad neta u (por periodo)."""
    ft = float(prod.factor_asesor)
    x = [float(p) for p in plan.pagos]
    cum, deficit = 0.0, 0.0
    sobre, exceso = 0, 0.0
    for xt, ut in zip(x, u):
        cum += xt - ut
        deficit = max(deficit, cum)               # cuanto cae por debajo de la reserva
        tope = ft * max(ut, 0.0)                  # con perdida el tope es cero, no negativo
        if xt > tope + 1e-9:
            sobre += 1
            exceso += xt - tope
    return {
        "deficit": round(deficit, 2),
        "cuotas_sobre_tope": sobre,
        "exceso_tope": round(exceso, 2),
        "concentracion": round(float(plan.concentracion_max) * 100, 1),
        "costo_nominal": round(sum(x) - float(prod.monto), 2),
        "principal_recuperado": 100.0,
    }
