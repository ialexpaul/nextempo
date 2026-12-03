"""Caso arroz de punta a punta: ciclo -> utilidad neta -> planes -> comparacion.

Uso (desde la raiz):  python -m nextempo.demo_arroz

SUPUESTOS PROVISIONALES (cliente sintetico; reemplazar cuando haya respuesta del owner):
  - Ventas S/ 9,500 y costos S/ 5,200 por campania de 4 meses -> 2,375 y 1,300 por mes.
  - Las ventas siguen el indice del arroz (nacional); los costos son parejos.
  - Gasto familiar: S/ 150 por persona al mes (4 personas). Sin otras deudas.
  - Adverso: cobro de S/ 300 que se atrasa del periodo 1 al 2, mas sobrecosto de S/ 100 en el 1.
  - La caja inicial es igual a la reserva operativa (el deficit se mide contra ella).
  - Cada periodo de 30 dias toma el indice del mes en que cae su fecha de pago.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal as D
from typing import List, Sequence

import pandas as pd

from . import casos, finance as F, forecast as fc
from .contrato import Cliente, Plan, Pronostico
from .optimizer import Opciones, construir_plan, plan_fijo
from .scenarios import evaluar

CLIENTE = Cliente(rubro="agro", zona="costa", ventas_ref=D("2375"), costos_ref=D("1300"),
                  carga_familiar=4, deudas_mensuales=D("0"))
GASTO_POR_PERSONA = D("150")
RETRASO, SOBRECOSTO = D("300"), D("100")
DESEMBOLSOS = {"marzo 2027 (llega a la cosecha)": date(2027, 3, 1),
               "diciembre 2026 (caso original)": casos.DESEMBOLSO}


def utilidad_neta(ingresos: Sequence[D], cliente: Cliente,
                  gasto_por_persona: D = GASTO_POR_PERSONA) -> List[D]:
    """Utilidad disponible por periodo. Puede ser negativa: no se recorta."""
    fijo = cliente.costos_ref + cliente.carga_familiar * gasto_por_persona + cliente.deudas_mensuales
    return [x - fijo for x in ingresos]


def choque(u: Sequence[D], retraso: D = RETRASO, sobrecosto: D = SOBRECOSTO) -> List[D]:
    r = list(u)
    r[0] -= retraso + sobrecosto
    r[1] += retraso
    return r


def ciclo(datos: pd.DataFrame, fechas: Sequence[date], cliente: Cliente = CLIENTE) -> Pronostico:
    """Ingresos por periodo con el indice estacional simple (bandas Weibull)."""
    perfil = fc.base_simple(datos, int(datos.anio.max()) + 1, "weibull").set_index("mes")
    filas = perfil.loc[[f.month for f in fechas]].reset_index()
    return fc.ciclo_cliente(cliente.ventas_ref, filas)


def correr(desembolso: date, datos: pd.DataFrame) -> dict:
    prod, n = casos.agro()
    fechas = F.fechas_pago(desembolso, n, prod.dias_periodo)
    ingresos = ciclo(datos, fechas)
    base = utilidad_neta(ingresos.p50, CLIENTE)
    escenarios = {"base (P50)": base, "adverso (choque)": choque(base),
                  "estres (P10)": utilidad_neta(ingresos.p10, CLIENTE)}
    fb = [float(x) for x in base]
    fa = [float(x) for x in escenarios["adverso (choque)"]]
    planes = {"cuota fija": plan_fijo(prod, desembolso, n),
              "determinista": construir_plan(prod, desembolso, n, fb, op=Opciones("determinista")),
              "robusto": construir_plan(prod, desembolso, n, fb, fa, Opciones("robusto"))}
    return {"prod": prod, "fechas": fechas, "ingresos": ingresos,
            "escenarios": escenarios, "planes": planes}


def monto_maximo(r: dict, tipo: str, desembolso: date, paso: int = 50, techo: int = 6000) -> int:
    """Mayor monto (multiplo de `paso`) con plan viable sobre el escenario base.

    'cuota fija' viable = ninguna cuota supera el tope en base. Devuelve 0 si ninguno lo es.
    """
    base = [float(x) for x in r["escenarios"]["base (P50)"]]
    n = len(base)
    for monto in range(techo, 0, -paso):
        prod = replace(r["prod"], monto=D(monto))
        if tipo == "cuota fija":
            ok = evaluar(prod, plan_fijo(prod, desembolso, n), base)["cuotas_sobre_tope"] == 0
        else:
            ok = construir_plan(prod, desembolso, n, base, op=Opciones(tipo)).viable
        if ok:
            return monto
    return 0


def tabla_planes(r: dict) -> pd.DataFrame:
    filas = []
    for nombre, plan in r["planes"].items():
        if not plan.viable:
            filas.append({"plan": nombre, "escenario": "-", "viable": False})
            continue
        for esc, u in r["escenarios"].items():
            m = evaluar(r["prod"], plan, [float(x) for x in u])
            filas.append({"plan": nombre, "escenario": esc, "viable": True,
                          "deficit": m["deficit"], "cuotas_sobre_tope": m["cuotas_sobre_tope"],
                          "concentracion_%": m["concentracion"], "costo": m["costo_nominal"],
                          "tcea_%": round(float(plan.tcea) * 100, 2)})
    return pd.DataFrame(filas)


def detalle(r: dict, plan: Plan) -> pd.DataFrame:
    prod = r["prod"]
    base = r["escenarios"]["base (P50)"]
    return pd.DataFrame([{
        "n": f.n, "fecha": f.fecha.isoformat(), "utilidad_P50": float(u),
        "tope": round(float(prod.factor_asesor * max(u, D(0))), 2), "cuota": float(f.pago),
        "seguro": float(f.seguro), "interes": float(f.interes), "capital": float(f.capital),
        "saldo": float(f.saldo)} for f, u in zip(plan.cronograma, base)])


def main() -> None:
    datos = fc.cargar()
    prod, n = casos.agro()
    print(f"Credito S/ {prod.monto} · {n} cuotas de {prod.dias_periodo} dias · "
          f"TEA {float(prod.tea) * 100:.2f} % · factor del asesor {float(prod.factor_asesor):.0%}")
    for nombre, desembolso in DESEMBOLSOS.items():
        r = correr(desembolso, datos)
        print()
        print(f"===== Desembolso {nombre} =====")
        for esc, u in r["escenarios"].items():
            print(f"utilidad {esc:18s}", [float(x) for x in u])
        print(tabla_planes(r).to_string(index=False))
        for nombre_plan, plan in r["planes"].items():
            if not plan.viable:
                print(f"{nombre_plan}: NO VIABLE. {plan.diagnostico}")
                continue
            problemas = F.verificar(prod.monto, plan.cronograma)
            print()
            print(f"{nombre_plan} (conciliacion: {'OK' if not problemas else problemas})")
            print(detalle(r, plan).to_string(index=False))
        print()
        for tipo in ("cuota fija", "determinista"):
            print(f"Monto maximo viable en base, {tipo}: S/ {monto_maximo(r, tipo, desembolso)}")


if __name__ == "__main__":
    main()
