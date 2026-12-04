"""Ficha de contexto real de cada caso: lugar, datos externos, temporadas y que es dato o supuesto."""
from __future__ import annotations

import html
import pathlib
from functools import lru_cache

import pandas as pd

PROCESADOS = pathlib.Path(__file__).resolve().parents[2] / "data" / "processed"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
REAL, SUPUESTO, DESCARTADO = "Dato real", "Supuesto", "Probado y descartado"
CLASE = {REAL: "ok", SUPUESTO: "aviso", DESCARTADO: "neutro"}


def e(texto) -> str:
    return html.escape(str(texto))


@lru_cache(maxsize=None)
def _indice(columna: str):
    """Mes de mayor y menor valor de una serie (promedio de 2015-2025 sobre el promedio de su anio)."""
    s = pd.read_csv(PROCESADOS / "series_perfiles.csv")
    s = s[s.anio <= 2025]
    ix = (s[columna] / s.groupby("anio")[columna].transform("mean")).groupby(s.mes).mean()
    return MESES[int(ix.idxmax()) - 1], float(ix.max()), MESES[int(ix.idxmin()) - 1], float(ix.min())


@lru_cache(maxsize=None)
def _clima() -> tuple:
    """(correlacion maxima en valor absoluto, MAE solo indice, mejor MAE con temperatura)."""
    t = pd.read_csv(PROCESADOS / "prueba_clima.csv")
    corr = max(t.correlacion_temperatura.abs().max(), t.correlacion_lluvia.abs().max())
    return float(corr), float(t.mae_solo_indice.iloc[0]), float(t.mae_con_temperatura.min())


def _fichas() -> dict:
    cmax, mae0, mae1 = _clima()
    arroz = [
        ("Lugar", "Valle de Jequetepeque (Pacasmayo-Chepén), La Libertad. La Libertad produce cerca del 40 % del arroz "
                  "del país (INEI, mayo de 2024).", REAL),
        ("Ciclo de producción", "Serie BCRP PN01778AM (arroz cáscara), 2015-2025. La producción se concentra entre "
                                "abril y julio, con el máximo en junio; de agosto a noviembre es muy baja.", REAL),
        ("Clima del valle", f"Lluvia y temperatura mensual (Open-Meteo, 2015-2025). Se probó si mejoran el pronóstico: "
                            f"la correlación máxima fue {cmax:.2f} y el error casi no cambió ({mae0:.1f} con solo el ciclo, {mae1:.1f} "
                            f"con temperatura: sin mejora real). "
                            f"En la costa casi no llueve, así que el clima no se usa en el modelo.", DESCARTADO),
        ("Alcance", "La serie es nacional y mide producción, no los cobros del agricultor. Falta la serie de La Libertad.",
         SUPUESTO),
    ]
    pico, vp, valle, vv = _indice("produccion_calzado_nacional")
    cpico, cvp, cvalle, cvv = _indice("pbi_comercio_nacional")
    calzado = [
        ("Lugar", "El Porvenir, Trujillo: polo de fabricación de calzado de La Libertad.", REAL),
        ("Producción del sector", f"Serie BCRP PN02047AM (producción nacional de calzado), 2015-2025. Casi sin ciclo: "
                                  f"sube hasta {vp:.2f} veces su promedio en {pico} y baja a {vv:.2f} en {valle}. "
                                  f"El modelo elegido es prácticamente plano.", REAL),
        ("Temporadas de venta", "Campaña escolar (feb-mar), Día de la Madre (mayo), Fiestas Patrias (julio) y Navidad "
                                "(diciembre). No existe una serie pública de ventas de calzado que las mida.", SUPUESTO),
        ("Referencia de comercio", f"PBI comercial nacional (BCRP): máximo en {cpico} ({cvp:.2f}) y mínimo en {cvalle} "
                                   f"({cvv:.2f}). Solo de referencia, no entra al cálculo.", REAL),
    ]
    farmacia = [
        ("Lugar", "Trujillo, zona urbana de La Libertad.", REAL),
        ("Ciclo usado", "Exportaciones agropecuarias de La Libertad (BCRP RD38347BM, hasta 2022) con peso de solo 20 %: "
                        "aproximación débil; por eso el ciclo casi no cuenta.", SUPUESTO),
        ("Referencia de comercio", f"PBI comercial nacional (BCRP): máximo en {_indice('pbi_comercio_nacional')[0]} y "
                                   f"mínimo en {_indice('pbi_comercio_nacional')[2]}. Solo de referencia.", REAL),
        ("Temporadas de venta", "Farmacia es un negocio de demanda estable, sin serie pública de ventas.", SUPUESTO),
    ]
    return {"P1": arroz, "P4": calzado, "P5": farmacia}


def ficha(perfil: str) -> str:
    filas = _fichas().get(perfil)
    if not filas:
        return ""
    cuerpo = "".join(f'<tr><td><b>{e(t)}</b></td><td>{e(d)}</td><td><span class="etiqueta {CLASE[s]}">{e(s)}</span></td></tr>'
                     for t, d, s in filas)
    return ('<div class="tarjeta"><div class="nota"><b>Contexto real del caso</b>: qué viene de datos y qué es supuesto.</div>'
            '<table class="t"><thead><tr><th>Tema</th><th>Qué sabemos</th><th>Estado</th></tr></thead>'
            f"<tbody>{cuerpo}</tbody></table></div>")
