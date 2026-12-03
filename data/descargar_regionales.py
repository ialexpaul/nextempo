"""Series mensuales del BCRPData 2015-2026 por perfil, en una sola tabla.

Uso (desde la raiz):  python data/descargar_regionales.py
Salidas: data/raw/bcrp_<codigo>.json, data/processed/series_perfiles.csv y fuentes_perfiles.csv
Los meses que la API no entrega quedan vacios (no se rellenan con ceros).
"""
from pathlib import Path

import pandas as pd
import requests

from descargar import MESES

RAIZ = Path(__file__).parent
RAW, PROC = RAIZ / "raw", RAIZ / "processed"
BASE = "https://estadisticas.bcrp.gob.pe/estadisticas/series/api/{}/json/2015-1/2026-11"

SERIES = {  # codigo: (columna, perfil, cobertura, unidad segun catalogo BCRP)
    "RD12926DM": ("anchoveta_chimbote", "pesca", "puerto de Chimbote", "toneladas"),
    "RD12921DM": ("anchoveta_la_libertad", "pesca", "La Libertad", "toneladas"),
    "PN01848AM": ("anchoveta_nacional", "pesca", "nacional", "miles de toneladas"),
    "PN01792AM": ("esparrago_nacional", "agroindustria", "nacional", "miles de toneladas"),
    "PN38933BM": ("export_arandano_nacional", "agroindustria", "nacional", "millones US$ FOB"),
    "PN02047AM": ("produccion_calzado_nacional", "calzado", "nacional", "indice 2007=100"),
    "PN01767AM": ("pbi_comercio_nacional", "comercio", "nacional", "indice 2007=100"),
    "RD13054DM": ("electricidad_la_libertad", "actividad local", "La Libertad", "GWh"),
    "RD13044DM": ("electricidad_ancash", "actividad local", "Ancash", "GWh"),
    "RD13598DM": ("credito_la_libertad", "actividad local", "La Libertad", "total, ver catalogo"),
    "RD13565DM": ("credito_ancash", "actividad local", "Ancash", "total, ver catalogo"),
}


def serie(codigo: str, columna: str) -> pd.Series:
    r = requests.get(BASE.format(codigo), timeout=120)
    r.raise_for_status()
    datos = r.json()
    (RAW / f"bcrp_{codigo}.json").write_bytes(r.content)
    valores = {}
    for p in datos["periods"]:
        mes, anio = p["name"].split(".")
        valores[(int(anio), MESES[mes])] = pd.to_numeric(p["values"][0], errors="coerce")
    s = pd.Series(valores, name=columna)
    s.index.names = ["anio", "mes"]
    return s


def main() -> None:
    RAW.mkdir(exist_ok=True)
    PROC.mkdir(exist_ok=True)
    columnas, fichas = [], []
    for codigo, (col, perfil, zona, unidad) in SERIES.items():
        try:
            s = serie(codigo, col).dropna()
            if s.empty:
                raise ValueError("serie sin datos")
        except Exception as e:  # se informa; no se inventan datos
            print(f"NO DISPONIBLE {codigo} {col}: {e}")
            continue
        columnas.append(s)
        desde, hasta = min(s.index), max(s.index)
        fichas.append({"codigo": codigo, "columna": col, "perfil": perfil, "cobertura": zona,
                       "unidad": unidad, "desde": "{}-{:02d}".format(*desde),
                       "hasta": "{}-{:02d}".format(*hasta), "meses": len(s),
                       "url": BASE.format(codigo)})
    pd.concat(columnas, axis=1).sort_index().to_csv(PROC / "series_perfiles.csv")
    f = pd.DataFrame(fichas)
    f.to_csv(PROC / "fuentes_perfiles.csv", index=False)
    print(f.drop(columns="url").to_string(index=False))


if __name__ == "__main__":
    main()
