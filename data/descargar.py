"""Descarga las series publicas a data/raw/ y calcula indices estacionales en data/processed/.

Uso (desde la raiz del repo):  python data/descargar.py
Indice estacional = valor del mes / promedio mensual de ese anio. Solo anios completos.
"""
import json
from pathlib import Path

import pandas as pd
import requests

RAIZ = Path(__file__).parent
RAW, PROC = RAIZ / "raw", RAIZ / "processed"
ANIOS = range(2015, 2026)  # anios completos usados en el indice

URL_ARROZ = ("https://estadisticas.bcrp.gob.pe/estadisticas/series/api/"
             "PN01778AM/json/2015-1/2026-11")
URL_CLIMA = ("https://archive-api.open-meteo.com/v1/archive?latitude=-7.25&longitude=-79.47"
             "&start_date=2015-01-01&end_date=2026-11-30"
             "&daily=precipitation_sum,temperature_2m_mean&timezone=America%2FLima")

MESES = {"Ene": 1, "Feb": 2, "Mar": 3, "Abr": 4, "May": 5, "Jun": 6,
         "Jul": 7, "Ago": 8, "Set": 9, "Sep": 9, "Oct": 10, "Nov": 11, "Dic": 12}


def descargar(url: str, destino: Path) -> dict:
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    datos = r.json()
    destino.write_bytes(r.content)
    return datos


def arroz(datos: dict) -> pd.DataFrame:
    filas = []
    for p in datos["periods"]:
        mes, anio = p["name"].split(".")
        filas.append((int(anio), MESES[mes], pd.to_numeric(p["values"][0], errors="coerce")))
    return pd.DataFrame(filas, columns=["anio", "mes", "arroz_miles_t"])


def clima(datos: dict) -> pd.DataFrame:
    d = pd.DataFrame(datos["daily"])
    d["time"] = pd.to_datetime(d["time"])
    g = d.groupby([d.time.dt.year.rename("anio"), d.time.dt.month.rename("mes")])
    return g.agg(precipitacion_mm=("precipitation_sum", "sum"),
                 temperatura_c=("temperature_2m_mean", "mean")).reset_index()


def indice(df: pd.DataFrame, col: str) -> pd.DataFrame:
    d = df[df.anio.isin(ANIOS)].dropna(subset=[col]).copy()
    completos = d.groupby("anio")[col].transform("count") == 12
    d = d[completos]
    d["indice"] = d[col] / d.groupby("anio")[col].transform("mean")
    r = d.groupby("mes")["indice"].agg(["mean", "median", "std", "count"]).reset_index()
    r.columns = ["mes", "indice_medio", "indice_mediana", "desviacion", "n_anios"]
    r.insert(0, "serie", col)
    return r


def main() -> None:
    RAW.mkdir(exist_ok=True)
    PROC.mkdir(exist_ok=True)
    a = arroz(descargar(URL_ARROZ, RAW / "bcrp_PN01778AM_arroz_nacional.json"))
    c = clima(descargar(URL_CLIMA, RAW / "openmeteo_jequetepeque_diario.json"))
    mensual = a.merge(c, on=["anio", "mes"], how="left")
    mensual.round(3).to_csv(PROC / "series_mensuales.csv", index=False)
    ind = pd.concat([indice(a, "arroz_miles_t"), indice(c, "temperatura_c"),
                     indice(c, "precipitacion_mm")])
    ind.round(4).to_csv(PROC / "indice_estacional.csv", index=False)
    print(f"Arroz: {len(a)} meses, vacios: {int(a.arroz_miles_t.isna().sum())}")
    print(f"Clima: {len(c)} meses")
    print(ind.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
