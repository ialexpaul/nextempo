"""Pronostico del indice estacional del arroz con LightGBM por cuantiles. Responsable: Jheyson.

Indice = produccion del mes / promedio mensual de ese anio.
Sin fuga de informacion: para predecir el anio Y solo se usan datos de anios < Y
(el clima del mes a predecir nunca entra como variable).

Uso (desde la raiz):  python -m nextempo.forecast
"""
from __future__ import annotations

import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Dict, Optional, Sequence

import lightgbm as lgb
import numpy as np
import pandas as pd

from .contrato import Pronostico

RAIZ = Path(__file__).resolve().parents[1]
SERIES = RAIZ / "data" / "processed" / "series_mensuales.csv"
SALIDA = RAIZ / "data" / "processed"
MODELOS = RAIZ / "data" / "modelos"

CUANTILES = {"p10": 0.1, "p50": 0.5, "p90": 0.9}
VARIABLES = ["mes", "indice_1a", "indice_2a", "indice_3a", "indice_hist",
             "precip_1a", "temp_1a", "precip_hist", "temp_hist"]
# Fijados de antemano (muestra pequena); no se ajustaron mirando el anio de prueba.
PARAMS = dict(objective="quantile", learning_rate=0.03, num_leaves=7, min_data_in_leaf=5,
              seed=7, deterministic=True, force_row_wise=True, num_threads=1, verbosity=-1)
RONDAS = 200


def cargar(ruta: Path = SERIES) -> pd.DataFrame:
    """Series mensuales con el indice, solo para anios con 12 meses de produccion."""
    d = pd.read_csv(ruta).dropna(subset=["arroz_miles_t"])
    d = d[d.groupby("anio")["mes"].transform("count") == 12].copy()
    d["indice"] = d["arroz_miles_t"] / d.groupby("anio")["arroz_miles_t"].transform("mean")
    return d.sort_values(["anio", "mes"]).reset_index(drop=True)


def variables(datos: pd.DataFrame, anio: int) -> pd.DataFrame:
    """Variables de los 12 meses de `anio`, calculadas solo con anios anteriores."""
    previo = datos[datos.anio < anio]
    filas = []
    for mes in range(1, 13):
        h = previo[previo.mes == mes].set_index("anio")
        if not {anio - 1, anio - 2, anio - 3} <= set(h.index):
            raise ValueError(f"Faltan los tres anios anteriores a {anio}")
        filas.append({
            "mes": mes,
            "indice_1a": h.loc[anio - 1, "indice"],
            "indice_2a": h.loc[anio - 2, "indice"],
            "indice_3a": h.loc[anio - 3, "indice"],
            "indice_hist": h["indice"].mean(),
            "precip_1a": h.loc[anio - 1, "precipitacion_mm"],
            "temp_1a": h.loc[anio - 1, "temperatura_c"],
            "precip_hist": h["precipitacion_mm"].mean(),
            "temp_hist": h["temperatura_c"].mean(),
        })
    return pd.DataFrame(filas)[VARIABLES]


def entrenar(datos: pd.DataFrame, hasta: int) -> Dict[str, lgb.Booster]:
    """Entrena un modelo por cuantil con los anios <= `hasta`."""
    primero = int(datos.anio.min()) + 3
    X = pd.concat([variables(datos, a) for a in range(primero, hasta + 1)], ignore_index=True)
    y = datos[datos.anio.between(primero, hasta)]["indice"].to_numpy()
    return {q: lgb.train(dict(PARAMS, alpha=alfa), lgb.Dataset(X, label=y), RONDAS)
            for q, alfa in CUANTILES.items()}


def predecir(modelos: Dict[str, lgb.Booster], X: pd.DataFrame) -> pd.DataFrame:
    """Indice por mes, con los cuantiles ordenados (P10 <= P50 <= P90) y no negativos."""
    crudo = np.column_stack([modelos[q].predict(X) for q in CUANTILES])
    orden = np.sort(np.clip(crudo, 0, None), axis=1)
    r = pd.DataFrame(orden, columns=list(CUANTILES))
    r.insert(0, "mes", X["mes"].to_numpy())
    return r


def base_simple(datos: pd.DataFrame, anio: int, metodo: str = "linear") -> pd.DataFrame:
    """Indice simple: media del mismo mes en anios previos y sus cuantiles historicos.

    metodo: 'linear' (cuantil usual) o 'weibull' (posicion p*(n+1)), que corrige la
    estrechez de las bandas con pocas observaciones. Con n < 9 se queda en min y max.
    """
    g = datos[datos.anio < anio].groupby("mes")["indice"]
    q = {k: [float(np.quantile(s.to_numpy(), a, method=metodo)) for _, s in g]
         for k, a in CUANTILES.items()}
    return pd.DataFrame({"mes": range(1, 13), "media": g.mean().to_numpy(), **q})


def promediar(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    """Promedio simple (50/50) de dos pronosticos, cuantil por cuantil."""
    return pd.DataFrame({"mes": a["mes"].to_numpy(),
                         **{q: (a[q].to_numpy() + b[q].to_numpy()) / 2 for q in CUANTILES}})


def pinball(real: np.ndarray, pred: np.ndarray, alfa: float) -> float:
    e = real - pred
    return float(np.mean(np.maximum(alfa * e, (alfa - 1) * e)))


def metricas(real: np.ndarray, pred: pd.DataFrame, punto: str) -> Dict[str, float]:
    p = pred[punto].to_numpy()
    m = {"mape": float(np.mean(np.abs(real - p) / real) * 100),
         "mae": float(np.mean(np.abs(real - p))),
         "cobertura_p10_p90": float(np.mean((real >= pred.p10) & (real <= pred.p90)) * 100)}
    for q, a in CUANTILES.items():
        m[f"pinball_{q}"] = pinball(real, pred[q].to_numpy(), a)
    m["pinball_medio"] = float(np.mean([m[f"pinball_{q}"] for q in CUANTILES]))
    return m


def origen_movil(datos: pd.DataFrame, anios: Sequence[int] = range(2018, 2026)) -> pd.DataFrame:
    """Predice cada anio solo con los anteriores. Una fila por (anio, metodo).

    LightGBM necesita 3 anios de rezagos mas 1 de entrenamiento: no existe para el primer
    anio posible (2018 con datos desde 2015).
    """
    primero_lgb = int(datos.anio.min()) + 4
    filas = []
    for anio in anios:
        real = datos[datos.anio == anio]["indice"].to_numpy()
        bases = {"indice_simple": base_simple(datos, anio),
                 "indice_simple_weibull": base_simple(datos, anio, "weibull")}
        preds = dict(bases)
        if anio >= primero_lgb:
            g = predecir(entrenar(datos, anio - 1), variables(datos, anio))
            preds["lightgbm"] = g
            preds["promedio"] = promediar(g, bases["indice_simple"])
            preds["promedio_weibull"] = promediar(g, bases["indice_simple_weibull"])
        for nombre, pred in preds.items():
            m = metricas(real, pred, "p50")
            if "media" in pred:
                m["mape_media"] = metricas(real, pred, "media")["mape"]
            filas.append({"anio": anio, "metodo": nombre, **m})
    return pd.DataFrame(filas)


def resumen(tabla: pd.DataFrame, desde: int) -> pd.DataFrame:
    """Promedio de las metricas por metodo en los anios >= desde."""
    t = tabla[tabla.anio >= desde]
    r = t.drop(columns="anio").groupby("metodo", sort=False).mean()
    r["n_anios"] = t.groupby("metodo", sort=False)["anio"].count()
    return r


def aportes_shap(modelos: Dict[str, lgb.Booster], X: pd.DataFrame) -> pd.DataFrame:
    """SHAP de LightGBM (pred_contrib). Explica la salida de cada modelo antes de ordenar."""
    partes = []
    for q, m in modelos.items():
        c = m.predict(X, pred_contrib=True)
        t = pd.DataFrame(c, columns=VARIABLES + ["valor_base"])
        t.insert(0, "periodo", X["mes"].to_numpy())  # mes pronosticado
        t = t.melt(id_vars="periodo", var_name="variable", value_name="aporte")
        t.insert(1, "cuantil", q)
        partes.append(t)
    return pd.concat(partes, ignore_index=True)


def guardar(modelos: Dict[str, lgb.Booster], carpeta: Path, meta: dict) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    for q, m in modelos.items():
        (carpeta / f"arroz_{q}.txt").write_text(m.model_to_string(), encoding="utf-8")
    (carpeta / "arroz_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def cargar_modelos(carpeta: Path = MODELOS) -> Dict[str, lgb.Booster]:
    return {q: lgb.Booster(model_str=(carpeta / f"arroz_{q}.txt").read_text(encoding="utf-8"))
            for q in CUANTILES}


def ciclo_cliente(nivel_base, indice: pd.DataFrame, proporcion: float = 1.0,
                  estacionalidad_propia: Optional[Sequence[float]] = None) -> Pronostico:
    """INGRESOS en soles por periodo (no utilidad neta: faltan costos, familia y deudas).

    nivel_base: ingreso mensual promedio del cliente.
    indice: filas en el orden de los periodos, columnas mes, p10, p50, p90.
    proporcion: peso del ciclo macro (0 a 1); el resto sigue el ciclo propio del cliente.
    estacionalidad_propia: 12 valores (ene..dic), se normalizan a promedio 1. Sin ella, plano.
    """
    if not 0 <= proporcion <= 1:
        raise ValueError("proporcion debe estar entre 0 y 1")
    if float(nivel_base) < 0:
        raise ValueError("nivel_base no puede ser negativo")
    propia = np.ones(12)
    if estacionalidad_propia is not None:
        propia = np.asarray(estacionalidad_propia, dtype=float)
        if propia.shape != (12,) or (propia < 0).any() or propia.sum() == 0:
            raise ValueError("estacionalidad_propia debe tener 12 valores no negativos")
        propia = propia / propia.mean()
    cliente = propia[indice["mes"].to_numpy(dtype=int) - 1]

    def soles(q: str):
        v = float(nivel_base) * (proporcion * indice[q].to_numpy() + (1 - proporcion) * cliente)
        return [Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) for x in v]

    return Pronostico(p10=soles("p10"), p50=soles("p50"), p90=soles("p90"))


def main() -> None:
    datos = cargar()
    ultimo = int(datos.anio.max())
    tabla = origen_movil(datos, range(2018, ultimo + 1))
    cols = ["mape", "mape_media", "pinball_p10", "pinball_p50", "pinball_p90",
            "pinball_medio", "cobertura_p10_p90", "n_anios"]
    comun, largo = resumen(tabla, 2019), resumen(tabla, 2018)
    largo = largo[largo.index.str.startswith("indice_simple")]
    print("Origen movil 2019-2025 (mismos anios para todos)")
    print(comun[cols].round(4).to_string())
    print()
    print("Indice simple, 2018-2025")
    print(largo[cols].round(4).to_string())
    for c in ("mape", "pinball_medio", "cobertura_p10_p90"):
        print()
        print(f"{c} por anio")
        print(tabla.pivot(index="anio", columns="metodo", values=c).round(3).to_string())

    modelos = entrenar(datos, ultimo)
    X = variables(datos, ultimo + 1)
    SALIDA.mkdir(parents=True, exist_ok=True)
    tabla.round(6).to_csv(SALIDA / "validacion_arroz.csv", index=False)
    comun.round(6).to_csv(SALIDA / "validacion_arroz_resumen.csv")
    predecir(modelos, X).round(6).to_csv(SALIDA / "pronostico_arroz.csv", index=False)
    base_simple(datos, ultimo + 1, "weibull").round(6).to_csv(
        SALIDA / "pronostico_arroz_indice_simple.csv", index=False)
    aportes_shap(modelos, X).round(6).to_csv(SALIDA / "shap_arroz.csv", index=False)
    guardar(modelos, MODELOS, {"serie": "PN01778AM arroz nacional", "entrenado_hasta": ultimo,
                               "pronostica": ultimo + 1, "variables": VARIABLES})


if __name__ == "__main__":
    main()
