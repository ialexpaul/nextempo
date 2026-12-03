"""Comparacion de modelos por perfil: indice simple, LightGBM y Random Forest cuantilico.

Protocolo (fijado antes de mirar resultados):
  - Particion cronologica 80 % entrenamiento / 20 % prueba, por anios completos.
  - El modelo y la profundidad se eligen SOLO con una validacion dentro del entrenamiento.
  - Indicador unico de eleccion: pinball medio de P10, P50 y P90 (admite meses en cero).
  - Cada anio se predice con valores observados de anios anteriores, sin usar el propio anio.
En pesca, un mes sin desembarque en BCRPData (veda) se toma como cero.

Uso (desde la raiz):  python -m nextempo.comparar
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from . import forecast as fc

PESCA = fc.RAIZ / "data" / "processed" / "perfiles" / "pesca_anchoveta_chimbote.csv"
PROFUNDIDADES: Sequence[Optional[int]] = (2, 3, 4, 6, None)
CLIMA = ["precip_1a", "temp_1a", "precip_hist", "temp_hist"]


def cargar_pesca(ruta: Path = PESCA) -> pd.DataFrame:
    d = pd.read_csv(ruta)
    d["anio"] = d["fecha"].str[:4].astype(int)
    d["mes"] = d["fecha"].str[5:7].astype(int)
    d["toneladas"] = d["valor"].where(d["observado"] == 1, 0.0)
    d = d[d.groupby("anio")["mes"].transform("count") == 12].copy()
    d["indice"] = d["toneladas"] / d.groupby("anio")["toneladas"].transform("mean")
    return d[["anio", "mes", "toneladas", "indice"]].sort_values(["anio", "mes"]).reset_index(drop=True)


def variables(datos: pd.DataFrame, anio: int) -> pd.DataFrame:
    """Mes e historia del indice; en arroz, ademas el clima. Solo anios anteriores."""
    if "precipitacion_mm" in datos:
        return fc.variables(datos, anio)
    previo = datos[datos.anio < anio]
    t = previo.pivot(index="anio", columns="mes", values="indice")
    return pd.DataFrame({"mes": range(1, 13),
                         "indice_1a": t.loc[anio - 1].to_numpy(),
                         "indice_2a": t.loc[anio - 2].to_numpy(),
                         "indice_3a": t.loc[anio - 3].to_numpy(),
                         "indice_hist": t.mean().to_numpy()})


def matriz(datos: pd.DataFrame, anios: Sequence[int]) -> Tuple[pd.DataFrame, np.ndarray]:
    X = pd.concat([variables(datos, a) for a in anios], ignore_index=True)
    y = np.concatenate([datos[datos.anio == a]["indice"].to_numpy() for a in anios])
    return X, y


def bosque_cuantil(rf: RandomForestRegressor, Xtr: pd.DataFrame, y: np.ndarray,
                   X: pd.DataFrame) -> pd.DataFrame:
    """Quantile Regression Forest (Meinshausen): pesos por coincidencia de hoja."""
    hojas_tr, hojas = rf.apply(Xtr), rf.apply(X)
    orden = np.argsort(y)
    filas = []
    for h in hojas:
        igual = hojas_tr == h
        w = (igual / igual.sum(axis=0).clip(min=1)).mean(axis=1)[orden]
        acum = np.cumsum(w) / w.sum()
        filas.append([y[orden][min(np.searchsorted(acum, a - 1e-12), len(y) - 1)]
                      for a in fc.CUANTILES.values()])
    r = pd.DataFrame(filas, columns=list(fc.CUANTILES))
    r.insert(0, "mes", X["mes"].to_numpy())
    return r


def candidatos(datos: pd.DataFrame, entrena: Sequence[int], prueba: Sequence[int]) -> Dict[str, list]:
    """Predicciones de cada candidato para los anios de prueba (ajuste unico con `entrena`)."""
    Xtr, ytr = matriz(datos, entrena)
    Xs = [variables(datos, a) for a in prueba]
    preds = {"indice_simple": [fc.base_simple(datos, a, "weibull") for a in prueba]}
    gbm = {q: lgb.train(dict(fc.PARAMS, alpha=al), lgb.Dataset(Xtr, label=ytr), fc.RONDAS)
           for q, al in fc.CUANTILES.items()}
    preds["lightgbm"] = [fc.predecir(gbm, X) for X in Xs]
    for prof in PROFUNDIDADES:
        rf = RandomForestRegressor(n_estimators=300, max_depth=prof, min_samples_leaf=3,
                                   random_state=7, n_jobs=1).fit(Xtr, ytr)
        preds[f"random_forest_{'libre' if prof is None else prof}"] = [
            bosque_cuantil(rf, Xtr, ytr, X) for X in Xs]
    return preds


def medir(real: np.ndarray, pred: pd.DataFrame) -> Dict[str, float]:
    p50 = pred.p50.to_numpy()
    hay = real > 0
    pb = [fc.pinball(real, pred[q].to_numpy(), a) for q, a in fc.CUANTILES.items()]
    return {"pinball": float(np.mean(pb)),
            "mae": float(np.mean(np.abs(real - p50))),
            "mape_sin_ceros": float(np.mean(np.abs(real[hay] - p50[hay]) / real[hay]) * 100),
            "cobertura": float(np.mean((real >= pred.p10.to_numpy() - 1e-12)
                                       & (real <= pred.p90.to_numpy() + 1e-12)) * 100)}


def evaluar_tramo(datos: pd.DataFrame, entrena: Sequence[int], prueba: Sequence[int]) -> pd.DataFrame:
    real = np.concatenate([datos[datos.anio == a]["indice"].to_numpy() for a in prueba])
    return pd.DataFrame({n: medir(real, pd.concat(p, ignore_index=True))
                         for n, p in candidatos(datos, entrena, prueba).items()}).T


def particion(datos: pd.DataFrame) -> Tuple[List[int], List[int], List[int], List[int]]:
    """(ajuste, validacion, entrenamiento, prueba)."""
    anios = list(range(int(datos.anio.min()) + 3, int(datos.anio.max()) + 1))
    n = max(1, round(0.2 * len(anios)))
    entrena, prueba = anios[:-n], anios[-n:]
    return entrena[:-n], entrena[-n:], entrena, prueba


def comparar(datos: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
    ajuste, validacion, entrena, prueba = particion(datos)
    v = evaluar_tramo(datos, ajuste, validacion)
    p = evaluar_tramo(datos, entrena, prueba)
    elegido = v["pinball"].idxmin()
    tabla = pd.concat([v["pinball"].rename("pinball_validacion"),
                       p.add_suffix("_prueba")], axis=1)
    return tabla, elegido


def main() -> None:
    todo = []
    for perfil, datos in (("arroz", fc.cargar()), ("pesca_chimbote", cargar_pesca())):
        ajuste, validacion, entrena, prueba = particion(datos)
        tabla, elegido = comparar(datos)
        print()
        print(f"===== {perfil} =====")
        print(f"entrena {entrena[0]}-{entrena[-1]} | validacion {validacion[0]}-{validacion[-1]} "
              f"| prueba {prueba[0]}-{prueba[-1]}")
        print(tabla.round(4).to_string())
        mejor = tabla["pinball_prueba"].idxmin()
        print(f"Elegido por validacion: {elegido}. Mejor en la prueba: {mejor}.")
        todo.append(tabla.assign(perfil=perfil, elegido=tabla.index == elegido))
    r = pd.concat(todo)
    r.index.name = "modelo"
    r.round(6).to_csv(fc.SALIDA / "comparacion_modelos.csv")


if __name__ == "__main__":
    main()
