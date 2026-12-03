# Contrato de datos NexTempo (no cambiar sin avisar)
Todo importe es `Decimal` (soles). Base 360 dias. Periodos de 30 dias desde el desembolso.

## Entrada (nextempo/contrato.py)
- Producto: monto, tea, plazo_dias, seguro_anual, reserva, factor_tope (0.65), factor_asesor (0.55), conc_max (0.40)
- Cliente: rubro, zona, ventas_ref, costos_ref, carga_familiar, deudas_mensuales

## Pronostico (forecast.py -> optimizer.py)
Pronostico: por cada periodo, utilidad neta disponible en p10, p50, p90 (listas de Decimal, misma longitud que cuotas).

## Plan (optimizer.py / finance.py -> app, scenarios)
Plan: tipo ('fija'|'determinista'|'robusto'), pagos (total por cuota), cronograma (finance.cronograma),
tcea, concentracion_max, restricciones_activas (lista de texto), viable (bool), diagnostico (texto).

## Reglas financieras (FAQ del owner)
- Orden de pago: pendientes -> seguros -> intereses -> capital.
- Lo impago queda pendiente en su propio concepto: NO se capitaliza ni genera interes sobre interes.
- Seguro: interes simple base 360 sobre saldo. TEA unica, tasa del periodo = (1+TEA)^(dias/360)-1.
- Plan definido antes del desembolso y fijo.
