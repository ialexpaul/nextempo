"""Contrato de datos compartido. No cambiar firmas sin avisar."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from datetime import date
from typing import List


@dataclass(frozen=True)
class Producto:
    monto: Decimal
    tea: Decimal                      # ej. Decimal("0.2682")
    plazo_dias: int                   # ej. 120
    seguro_anual: Decimal = Decimal("0")   # tasa anual simple base 360 sobre saldo
    reserva: Decimal = Decimal("0")
    factor_tope: Decimal = Decimal("0.65")   # tope normativo Cuota/Utilidad Neta
    factor_asesor: Decimal = Decimal("0.55")  # ajuste del asesor (<= factor_tope)
    conc_max: Decimal = Decimal("0.40")       # concentracion maxima de capital por cuota
    dias_periodo: int = 30


@dataclass(frozen=True)
class Cliente:
    rubro: str                 # 'agro' | 'comercio' | 'servicios'
    zona: str                  # 'costa' | 'urbano' | 'sierra'
    ventas_ref: Decimal
    costos_ref: Decimal
    carga_familiar: int = 0
    deudas_mensuales: Decimal = Decimal("0")


@dataclass(frozen=True)
class Pronostico:
    p10: List[Decimal]         # utilidad neta disponible por periodo (adverso)
    p50: List[Decimal]         # base
    p90: List[Decimal]


@dataclass(frozen=True)
class FilaCronograma:
    n: int
    fecha: date
    dias: int
    pago: Decimal
    seguro: Decimal
    interes: Decimal
    capital: Decimal
    pend_seguro: Decimal       # pendiente al cierre
    pend_interes: Decimal
    saldo: Decimal             # saldo de capital al cierre


@dataclass
class Plan:
    tipo: str                  # 'fija' | 'determinista' | 'robusto'
    pagos: List[Decimal]
    cronograma: List[FilaCronograma] = field(default_factory=list)
    tcea: Decimal = Decimal("0")
    concentracion_max: Decimal = Decimal("0")
    restricciones_activas: List[str] = field(default_factory=list)
    viable: bool = True
    diagnostico: str = ""
