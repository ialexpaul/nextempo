"""Prueba: el clima del valle Jequetepeque ayuda a pronosticar el arroz? Responsable: Jheyson.

Compara, dejando un anio fuera cada vez, el indice estacional solo contra el indice mas la temperatura
(rezagos de 2, 3 y 4 meses). Tambien mide la correlacion de las desviaciones con temperatura y lluvia.
Salida: data/processed/prueba_clima.csv. Uso (desde la raiz):  python data/prueba_clima.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "data" / "processed" / "prueba_clima.csv"


def correr() -> pd.DataFrame:
    m = pd.read_csv(RAIZ / "data" / "processed" / "series_mensuales.csv")
    m = m[m.anio <= 2025].reset_index(drop=True)
    por_mes = m.groupby("mes")
    m["temp_an"] = m.temperatura_c - por_mes.temperatura_c.transform("mean")
    m["lluvia_an"] = m.precipitacion_mm / por_mes.precipitacion_mm.transform("mean") - 1
    m["arroz_an"] = m.arroz_miles_t / por_mes.arroz_miles_t.transform("mean") - 1

    filas = []
    for rezago in (0, 2, 3, 4):
        sin, con = [], []
        x = m.temp_an.shift(rezago)
        for anio in sorted(m.anio.unique()):
            ent, prueba = m[m.anio != anio], m[m.anio == anio]
            base = ent.groupby("mes").arroz_miles_t.mean()
            sin.append((prueba.arroz_miles_t - prueba.mes.map(base)).abs().mean())
            a, b = ent.assign(x=x[ent.index]).dropna(subset=["x"]), prueba.assign(x=x[prueba.index]).dropna(subset=["x"])
            if b.empty:
                continue
            k = np.polyfit(a.x, a.arroz_miles_t - a.mes.map(base), 1)
            con.append((b.arroz_miles_t - (b.mes.map(base) + np.polyval(k, b.x))).abs().mean())
        filas.append({"rezago_meses": rezago,
                      "correlacion_temperatura": round(m.arroz_an.corr(x), 3),
                      "correlacion_lluvia": round(m.arroz_an.corr(m.lluvia_an.shift(rezago)), 3),
                      "mae_solo_indice": round(float(np.mean(sin)), 1),
                      "mae_con_temperatura": round(float(np.mean(con)), 1)})
    return pd.DataFrame(filas)


if __name__ == "__main__":
    r = correr()
    r.to_csv(SALIDA, index=False)
    print(r.to_string(index=False))
