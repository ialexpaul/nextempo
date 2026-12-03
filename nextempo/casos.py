"""Casos de demostracion (datos sinteticos). Responsable: Jheyson."""
from datetime import date
from decimal import Decimal as D
from .contrato import Producto

DESEMBOLSO = date(2026, 12, 15)
TEA_2PCT = D("1.02") ** 12 - 1    # = 26.8242 % = 2 % mensual exacto (base 360, periodos de 30 dias)


def agro(seguro_anual=D("0.0055")):
    prod = Producto(monto=D(3000), tea=TEA_2PCT, plazo_dias=120, seguro_anual=seguro_anual,
                    reserva=D(500), factor_tope=D("0.65"), factor_asesor=D("0.55"), conc_max=D("0.40"))
    return prod, 4
