"""Los 5 perfiles base (zona + sector + actividad) con una sola interfaz. Responsable: Jheyson.

    from nextempo import perfiles
    pron = perfiles.pronosticar("P1", nivel_base=2375, fechas=[...])   # INGRESOS en soles
    perfiles.explicar("P1", 6)                                         # texto para el comite

Cada perfil usa su modelo (ver data/MODELO.md): el indice estacional simple, salvo calzado,
donde un Random Forest gano en validacion y en prueba.
La `proporcion` (peso del sector en el negocio) es un SUPUESTO inicial que ajusta el asesor:
no hay datos de ventas de los negocios, asi que no se midio.

Uso (desde la raiz):  python -m nextempo.perfiles
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Callable, Dict, Optional, Sequence

import pandas as pd

from . import comparar as c, forecast as fc
from .contrato import Pronostico

PROCESADOS = fc.RAIZ / "data" / "processed"
AGRO = PROCESADOS / "perfiles" / "agroindustria_lalibertad_exportaciones.csv"
REGIONALES = PROCESADOS / "series_perfiles.csv"
CIMA, VALLE = 1.2, 0.8  # umbrales del indice para nombrar la fase
PLANO = 0.1  # si el ciclo varia menos que esto en el anio, no se nombran fases
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def _indexar(d: pd.DataFrame, columna: str) -> pd.DataFrame:
    d = d.dropna(subset=[columna])
    d = d[d.groupby("anio")["mes"].transform("count") == 12].copy()
    d["indice"] = d[columna] / d.groupby("anio")[columna].transform("mean")
    return d[["anio", "mes", columna, "indice"]].sort_values(["anio", "mes"]).reset_index(drop=True)


def cargar_agroindustria(ruta: Path = AGRO) -> pd.DataFrame:
    d = pd.read_csv(ruta)
    d["anio"] = d["fecha"].str[:4].astype(int)
    d["mes"] = d["fecha"].str[5:7].astype(int)
    d["exportaciones"] = d["valor"].where(d["observado"] == 1)
    return _indexar(d, "exportaciones")


def cargar_calzado(ruta: Path = REGIONALES) -> pd.DataFrame:
    return _indexar(pd.read_csv(ruta), "produccion_calzado_nacional")


@dataclass(frozen=True)
class Perfil:
    zona: str
    sector: str
    actividad: str
    serie: str
    cobertura: str
    proporcion: float  # supuesto inicial
    cargar: Callable[[], pd.DataFrame]
    modelo: str = "indice_simple"


PERFILES: Dict[str, Perfil] = {
    "P1": Perfil("Jequetepeque, La Libertad", "arroz", "agricultor de arroz",
                 "BCRP PN01778AM", "nacional", 1.0, fc.cargar),
    "P2": Perfil("Chimbote, Ancash", "pesca de anchoveta", "restaurante o cevicheria",
                 "BCRP RD12926DM", "puerto de Chimbote", 0.4, c.cargar_pesca),
    "P3": Perfil("Viru y Chao, La Libertad", "agroindustria", "comercio local",
                 "BCRP RD38347BM", "La Libertad, termina en 2022", 0.5, cargar_agroindustria),
    "P4": Perfil("El Porvenir, Trujillo", "calzado", "taller de calzado",
                 "BCRP PN02047AM", "nacional", 1.0, cargar_calzado, "random_forest_2"),
    "P5": Perfil("Trujillo distrito", "agroindustria", "farmacia",
                 "BCRP RD38347BM", "La Libertad, termina en 2022", 0.2, cargar_agroindustria),
}


@lru_cache(maxsize=None)
def _ciclo(pid: str) -> pd.DataFrame:
    p = PERFILES[pid]
    datos = p.cargar()
    siguiente = int(datos.anio.max()) + 1
    if p.modelo == "indice_simple":
        r = fc.base_simple(datos, siguiente, "weibull")
    else:  # se reentrena con todos los anios disponibles
        anios = list(range(int(datos.anio.min()) + 3, siguiente))
        r = c.candidatos(datos, anios, [siguiente])[p.modelo][0]
    return r[["mes", "p10", "p50", "p90"]]


def perfil_mensual(pid: str) -> pd.DataFrame:
    """Ciclo del sector por mes del anio: mes, p10, p50, p90 (se repite cada anio)."""
    return _ciclo(pid).copy()


def pronosticar(pid: str, nivel_base, fechas: Sequence[date], proporcion: Optional[float] = None,
                estacionalidad_propia: Optional[Sequence[float]] = None) -> Pronostico:
    """INGRESOS por periodo; cada periodo toma el mes de su fecha de pago."""
    filas = perfil_mensual(pid).set_index("mes").loc[[f.month for f in fechas]].reset_index()
    peso = PERFILES[pid].proporcion if proporcion is None else proporcion
    return fc.ciclo_cliente(nivel_base, filas, peso, estacionalidad_propia)


def fase(p50: Sequence[float], mes: int) -> str:
    if max(p50) - min(p50) < PLANO:
        return "sin ciclo marcado"
    v, antes = p50[mes - 1], p50[mes - 2]  # enero se compara con diciembre
    if v >= CIMA:
        return "cima"
    if v <= VALLE:
        return "valle"
    return "recuperacion" if v > antes else "descenso"


def explicar(pid: str, mes: int) -> str:
    p, t = PERFILES[pid], perfil_mensual(pid)
    f = t.iloc[mes - 1]
    anios = p.cargar().anio
    return (f"{MESES[mes - 1].capitalize()}: fase de {fase(list(t.p50), mes)}. El sector {p.sector} "
            f"suele estar en {f.p50:.2f} veces su promedio mensual (banda {f.p10:.2f} a {f.p90:.2f}), "
            f"modelo {p.modelo}, datos {anios.min()}-{anios.max()} ({p.serie}, {p.cobertura}). "
            f"Peso del sector en este negocio: {p.proporcion:.0%} (supuesto ajustable).")


def tabla_ciclos() -> pd.DataFrame:
    partes = []
    for pid, p in PERFILES.items():
        t = perfil_mensual(pid)
        t["fase"] = [fase(list(t.p50), m) for m in range(1, 13)]
        t.insert(0, "perfil", pid)
        partes.append(t.assign(sector=p.sector, modelo=p.modelo, proporcion_supuesta=p.proporcion))
    return pd.concat(partes, ignore_index=True)


def comparar_todos() -> pd.DataFrame:
    """Los mismos candidatos y la misma particion 80/20 para cada serie (P5 reutiliza P3)."""
    partes = []
    for pid in ("P1", "P2", "P3", "P4"):
        datos = PERFILES[pid].cargar()
        _, _, entrena, prueba = c.particion(datos)
        tabla, elegido = c.comparar(datos)
        partes.append(tabla.assign(perfil=pid, sector=PERFILES[pid].sector,
                                   elegido=tabla.index == elegido,
                                   prueba=f"{prueba[0]}-{prueba[-1]}"))
    r = pd.concat(partes)
    r.index.name = "modelo"
    return r.reset_index()


def main() -> None:
    ciclos = tabla_ciclos()
    ciclos.round(4).to_csv(PROCESADOS / "perfil_mensual.csv", index=False)
    r = comparar_todos()
    r.round(6).to_csv(PROCESADOS / "comparacion_perfiles.csv", index=False)
    for pid, g in r.groupby("perfil"):
        base = g[g.modelo == "indice_simple"].iloc[0]
        elegido = g[g.elegido].iloc[0]
        mejor = g.loc[g.pinball_prueba.idxmin()]
        print(f"{pid} {base.sector}, prueba {base.prueba}")
        print(f"   indice simple      pinball {base.pinball_prueba:.4f}  cobertura {base.cobertura_prueba:.0f} %"
              f"  MAE {base.mae_prueba:.3f}")
        print(f"   elegido (validac.) {elegido.modelo}: {elegido.pinball_prueba:.4f}  "
              f"cobertura {elegido.cobertura_prueba:.0f} %")
        print(f"   mejor en la prueba {mejor.modelo}: {mejor.pinball_prueba:.4f}")
    print()
    print(ciclos.pivot(index="mes", columns="perfil", values="p50").round(2).to_string())
    print()
    print(explicar("P1", 6))


if __name__ == "__main__":
    main()
