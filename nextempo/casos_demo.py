"""Casos de demostracion con una sola interfaz, para la pantalla y la presentacion. Responsable: Jheyson.

    from nextempo import casos_demo
    r = casos_demo.correr("CP-04")
    r["recomendacion"], r["tabla"], r["motivos"]["cuota fija"], r["palancas"]

TODOS LOS CLIENTES SON SINTETICOS. El ciclo sale de series publicas del sector (perfiles.py).
CP-03 (sierra, cuotas quincenales) no esta: no tenemos datos de ese sector.

Uso (desde la raiz):  python -m nextempo.casos_demo
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal as D
from typing import Dict, List

import numpy as np
import pandas as pd

from . import casos, demo_arroz as d, finance as F, forecast as fc, motivos, perfiles
from .contrato import Cliente
from .optimizer import Opciones, construir_plan, plan_fijo

# Parametro interno del equipo para clasificar un flujo como estable. No es una norma de la Caja.
UMBRAL_CV = 0.15
SALIDA = fc.RAIZ / "data" / "processed" / "casos_cifras.csv"


@dataclass(frozen=True)
class Caso:
    nombre: str
    perfil: str
    desembolso: date
    cuotas: int
    monto: D
    cliente: Cliente
    retraso: D = d.RETRASO
    sobrecosto: D = d.SOBRECOSTO
    factor: D = D("0.55")


def _cliente(rubro: str, zona: str, ventas: int, costos: int) -> Cliente:
    return Cliente(rubro=rubro, zona=zona, ventas_ref=D(ventas), costos_ref=D(costos),
                   carga_familiar=4, deudas_mensuales=D(0))


CASOS: Dict[str, Caso] = {
    "CP-01": Caso("Arrocero, Jequetepeque: S/ 3,000 en 4 cuotas, desembolso en marzo", "P1",
                  date(2027, 3, 1), 4, D(3000), d.CLIENTE),
    "CP-02": Caso("Farmacia en Trujillo: S/ 8,000 en 12 cuotas", "P5",
                  date(2027, 1, 1), 12, D(8000), _cliente("comercio", "urbano", 9000, 6000)),
    "CP-04": Caso("Taller de calzado, El Porvenir: S/ 3,000 en 4 cuotas", "P4",
                  date(2027, 3, 1), 4, D(3000), _cliente("comercio", "urbano", 6000, 3500)),
    "CP-05": Caso("Arrocero, desembolso en diciembre: solicitud que no cabe", "P1",
                  casos.DESEMBOLSO, 4, D(3000), d.CLIENTE),
}


# La pantalla pide calculos desde varios hilos: se arman de uno en uno, y asi un pedido corto
# se intercala con uno largo en vez de esperar a que termine.
_TURNO = threading.Lock()


def _armar(caso: Caso, desembolso: date, cuotas: int, monto: D) -> dict:
    with _TURNO:
        return _armar_sin_turno(caso, desembolso, cuotas, monto)


def _armar_sin_turno(caso: Caso, desembolso: date, cuotas: int, monto: D) -> dict:
    prod = replace(casos.agro()[0], monto=monto, plazo_dias=30 * cuotas, factor_asesor=caso.factor)
    fechas = F.fechas_pago(desembolso, cuotas, prod.dias_periodo)
    ingresos = perfiles.pronosticar(caso.perfil, caso.cliente.ventas_ref, fechas)
    base = d.utilidad_neta(ingresos.p50, caso.cliente)
    escenarios = {"base (P50)": base,
                  "adverso (choque)": d.choque(base, caso.retraso, caso.sobrecosto),
                  "estres (P10)": d.utilidad_neta(ingresos.p10, caso.cliente)}
    fb = [float(x) for x in base]
    fa = [float(x) for x in escenarios["adverso (choque)"]]
    planes = {"cuota fija": plan_fijo(prod, desembolso, cuotas),
              "determinista": construir_plan(prod, desembolso, cuotas, fb, op=Opciones("determinista")),
              "robusto": construir_plan(prod, desembolso, cuotas, fb, fa, Opciones("robusto"))}
    conciliacion = {k: F.verificar(prod.monto, v.cronograma) if v.viable else [] for k, v in planes.items()}
    return {"prod": prod, "fechas": fechas, "ingresos": ingresos, "escenarios": escenarios, "planes": planes,
            "conciliacion": conciliacion}


def variabilidad(ingresos_p50) -> float:
    v = np.array([float(x) for x in ingresos_p50])
    return float(v.std() / v.mean())


def _fija_cabe(r: dict) -> bool:
    return motivos.cuotas_sobre_tope(r["prod"], r["planes"]["cuota fija"], r["escenarios"]["base (P50)"]) == 0


def _sirve(r: dict, tipo: str) -> bool:
    """El plan existe, su cronograma concilia y, si es cuota fija, cabe en el tope del escenario base."""
    if not r["planes"][tipo].viable or r["conciliacion"][tipo]:
        return False
    return tipo != "cuota fija" or _fija_cabe(r)


def recomendar(r: dict, umbral_cv: float = UMBRAL_CV):
    """(codigo, texto). La decision final es del asesor y del Comite."""
    prod, planes = r["prod"], r["planes"]
    cv = variabilidad(r["ingresos"].p50)
    if cv <= umbral_cv and _sirve(r, "cuota fija"):
        return "fija", (f"Cuota fija: el flujo es estable (variabilidad {cv:.0%}, umbral interno {umbral_cv:.0%}) "
                        "y la cuota cabe en el tope. Un plan variable no hace falta.")
    if _sirve(r, "robusto"):
        return "robusto", "Plan variable robusto: cumple el tope en el escenario base y en el adverso."
    det = planes["determinista"]
    if _sirve(r, "determinista"):
        texto = "Plan variable solo para el escenario base: requiere revision, no esta disenado para el adverso."
        if det.concentracion_max > prod.conc_max:
            texto += (f" Concentra {float(det.concentracion_max):.0%} del capital en una cuota "
                      f"(maximo {float(prod.conc_max):.0%}): necesita excepcion.")
        return "determinista", texto
    if _sirve(r, "cuota fija"):
        return "fija", "Cuota fija: cabe en el tope en el escenario base y no se encontro un plan variable."
    return "no_viable", "No emitir cronograma: ninguna estructura probada cumple las reglas. Revisar las palancas."


def _mes_siguiente(f: date, k: int) -> date:
    if k == 0:
        return f
    m = f.month - 1 + k
    return date(f.year + m // 12, m % 12 + 1, 1)


def buscar_palancas(caso: Caso, meses: int = 6, maximo: int = 5) -> List[dict]:
    """Prueba otras fechas de desembolso (hasta `meses`) y 1 o 2 cuotas mas, con el mismo monto."""
    opciones, vistos = [], set()
    for k in range(meses + 1):
        for cuotas in (caso.cuotas, caso.cuotas + 1, caso.cuotas + 2):
            fecha = _mes_siguiente(caso.desembolso, k)
            r = _armar(caso, fecha, cuotas, caso.monto)
            for tipo in ("robusto", "determinista", "cuota fija"):
                if not _sirve(r, tipo):
                    continue
                plan = r["planes"][tipo]
                pagos = [float(x) for x in plan.pagos]
                while pagos and pagos[-1] == 0:
                    pagos.pop()
                if (tipo, fecha, tuple(pagos)) in vistos:
                    break  # mas plazo sin cambiar ningun pago no es otra opcion
                vistos.add((tipo, fecha, tuple(pagos)))
                avisos = []
                if fecha != caso.desembolso:
                    avisos.append("cambia la fecha de desembolso")
                if cuotas != caso.cuotas:
                    avisos.append("requiere confirmar el plazo")
                if tipo != "robusto":
                    avisos.append("no disenado para el adverso")
                if plan.concentracion_max > r["prod"].conc_max:
                    avisos.append("concentracion sobre el maximo")
                opciones.append({"plan": tipo, "desembolso": fecha, "cuotas": cuotas,
                                 "costo": float(sum(plan.pagos) - caso.monto),
                                 "pagos": [float(x) for x in plan.pagos], "avisos": avisos})
                break  # basta el mejor tipo de plan para esa combinacion
    orden = {"robusto": 0, "determinista": 1, "cuota fija": 2}
    opciones.sort(key=lambda o: (orden[o["plan"]], len(o["avisos"]),
                                 abs((o["desembolso"] - caso.desembolso).days), o["cuotas"], o["costo"]))
    return opciones[:maximo]


def montos_maximos(caso: Caso, paso: int = 50) -> Dict[str, int]:
    """Palanca de bajar el monto: mayor monto que sirve con la misma fecha y plazo (0 = ninguno).

    Busca por mitades, suponiendo que si un monto sirve tambien sirven los menores (salvo los muy
    pequenos). Asi son unas 10 pruebas por tipo de plan en vez de recorrer todos los montos.
    """
    montos = list(range(int(caso.monto), 0, -paso))          # de mayor a menor
    probados: Dict[int, dict] = {}

    def sirve(i: int, tipo: str) -> bool:
        if i not in probados:
            probados[i] = _armar(caso, caso.desembolso, caso.cuotas, D(montos[i]))
        return _sirve(probados[i], tipo)

    maximos = {}
    for tipo in ("robusto", "determinista", "cuota fija"):
        bajo, alto = 0, len(montos)                          # primer indice que sirve
        while bajo < alto:
            medio = (bajo + alto) // 2
            if sirve(medio, tipo):
                alto = medio
            else:
                bajo = medio + 1
        maximos[tipo] = montos[bajo] if bajo < len(montos) else 0
    return maximos


def correr(cid: str, monto=None, con_palancas: bool = True, cuotas: int = None,
           desembolso: date = None, factor=None) -> dict:
    """Corre un caso; monto, cuotas, desembolso y factor permiten probar cambios sobre la solicitud."""
    cambios = {"monto": None if monto is None else D(str(monto)), "cuotas": cuotas, "desembolso": desembolso,
               "factor": None if factor is None else D(str(factor))}
    caso = replace(CASOS[cid], **{k: v for k, v in cambios.items() if v is not None})
    r = _armar(caso, caso.desembolso, caso.cuotas, caso.monto)
    prod, esc = r["prod"], r["escenarios"]
    r["caso"] = caso
    r["variabilidad"] = variabilidad(r["ingresos"].p50)
    r["tabla"] = d.tabla_planes(r)
    r["recomendacion"] = recomendar(r)
    r["motivos"], r["caida_soportada"] = {}, {}
    for nombre, plan in r["planes"].items():
        disenado = {"base": esc["base (P50)"]}
        if nombre == "robusto":
            disenado["adverso"] = esc["adverso (choque)"]
        r["motivos"][nombre] = motivos.explicar_cuotas(prod, plan, disenado)
        r["caida_soportada"][nombre] = motivos.caida_soportada(prod, plan, r["ingresos"].p50, caso.cliente)
    necesita = r["recomendacion"][0] in ("no_viable", "determinista")
    r["palancas"] = buscar_palancas(caso) if con_palancas and necesita else []
    r["montos_maximos"] = montos_maximos(caso) if con_palancas and necesita else {}
    return r


def main() -> None:
    cifras = []
    for cid in CASOS:
        r = correr(cid)
        print(f"\n===== {cid}: {r['caso'].nombre} (cliente sintetico)")
        print("ventas P50", [float(x) for x in r["ingresos"].p50])
        print("utilidad base", [float(x) for x in r["escenarios"]["base (P50)"]])
        print(f"variabilidad de las ventas: {r['variabilidad']:.1%}")
        print(r["tabla"].to_string(index=False))
        print("RECOMENDACION:", r["recomendacion"][1])
        for nombre, plan in r["planes"].items():
            if not plan.viable:
                print(f"- {nombre}: NO VIABLE. {plan.diagnostico}")
                continue
            if r["conciliacion"][nombre]:
                print(f"- {nombre}: EL CRONOGRAMA NO CONCILIA (no usar): {r['conciliacion'][nombre]}")
            caida = r["caida_soportada"][nombre]
            print(f"- {nombre}: " + ("ya tiene deficit sin caida de ventas" if caida is None
                                     else f"aguanta una caida de ventas de hasta {caida:.1%} sin deficit"))
            print(r["motivos"][nombre][["n", "fecha", "tope", "cuota", "motivo"]].to_string(index=False))
        for o in r["palancas"]:
            print(f"  palanca: {o['plan']}, desembolso {o['desembolso']}, {o['cuotas']} cuotas, "
                  f"costo S/ {o['costo']:.2f}, pagos {o['pagos']} ({'; '.join(o['avisos']) or 'sin avisos'})")
        if r["montos_maximos"]:
            print("  monto maximo con la misma fecha y plazo:", r["montos_maximos"])
        t = r["tabla"].copy()
        t.insert(0, "caso", cid)
        t["caida_soportada"] = t["plan"].map(r["caida_soportada"])
        t["recomendado"] = t["plan"].map({"cuota fija": "fija", "determinista": "determinista",
                                          "robusto": "robusto"}) == r["recomendacion"][0]
        t["concilia"] = t["plan"].map({k: not v for k, v in r["conciliacion"].items()})
        cifras.append(t)
    pd.concat(cifras, ignore_index=True).to_csv(SALIDA, index=False)
    print("\ncifras guardadas en", SALIDA)


if __name__ == "__main__":
    main()
