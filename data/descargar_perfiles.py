"""Descarga las series mensuales de BCRPData para los perfiles base y las guarda en
data/processed/perfiles/ (un CSV por serie).

Uso (desde la raiz del repo):  python data/descargar_perfiles.py

Los meses sin dato quedan con valor vacio y observado=0 (en pesca suelen ser meses de veda
o sin desembarque). No se rellenan con ceros: eso lo decide quien use la serie.
"""
import csv
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "data" / "processed" / "perfiles"
URL = "https://estadisticas.bcrp.gob.pe/estadisticas/series/api/{codigo}/json/{desde}/{hasta}"

SERIES = [
    {"archivo": "pesca_anchoveta_chimbote.csv", "codigo": "RD12926DM", "desde": "2003-1", "hasta": "2026-12",
     "unidad": "toneladas", "perfil": "Pesca, Chimbote (Ancash)",
     "nombre": "Desembarque de anchoveta para harina y aceite, Puerto de Chimbote"},
    {"archivo": "pesca_anchoveta_total.csv", "codigo": "RD12950DM", "desde": "2003-1", "hasta": "2026-12",
     "unidad": "toneladas", "perfil": "Pesca, referencia nacional",
     "nombre": "Desembarque de anchoveta para harina y aceite, total"},
    {"archivo": "agroindustria_lalibertad_exportaciones.csv", "codigo": "RD38347BM", "desde": "2005-1", "hasta": "2022-12",
     "unidad": "millones US$ FOB", "perfil": "Agroindustria, La Libertad (aproximacion para Viru y Chao)",
     "nombre": "Exportaciones de La Libertad, productos no tradicionales agropecuarios"},
    {"archivo": "lalibertad_exportaciones_total.csv", "codigo": "RD38357BM", "desde": "2005-1", "hasta": "2022-12",
     "unidad": "millones US$ FOB", "perfil": "La Libertad, referencia",
     "nombre": "Exportaciones de La Libertad, total"},
]

MESES = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
         "jul": 7, "ago": 8, "sep": 9, "set": 9, "oct": 10, "nov": 11, "dic": 12}


def parsear(texto):
    """Devuelve {(anio, mes): valor} a partir del JSON de la API de BCRPData."""
    datos = json.loads(texto)
    filas = {}
    for p in datos["periods"]:
        nombre, anio = p["name"].split(".")
        mes = MESES[nombre.strip().lower()[:3]]
        valor = p["values"][0]
        try:
            filas[(int(anio), mes)] = float(valor)
        except (TypeError, ValueError):
            continue  # "n.d." u otro texto: se trata como mes sin dato
    return filas


def completar(filas):
    """Lista de (anio, mes, valor o None) para todos los meses entre el primero y el ultimo."""
    if not filas:
        return []
    (a0, m0), (a1, m1) = min(filas), max(filas)
    salida = []
    a, m = a0, m0
    while (a, m) <= (a1, m1):
        salida.append((a, m, filas.get((a, m))))
        m += 1
        if m == 13:
            a, m = a + 1, 1
    return salida


def guardar(serie, filas_completas):
    SALIDA.mkdir(parents=True, exist_ok=True)
    destino = SALIDA / serie["archivo"]
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["fecha", "valor", "observado", "unidad", "codigo_bcrp"])
        for a, m, v in filas_completas:
            w.writerow([f"{a}-{m:02d}", "" if v is None else v, 0 if v is None else 1,
                        serie["unidad"], serie["codigo"]])
    return destino


def main():
    import requests  # ya esta en requirements.txt
    for s in SERIES:
        r = requests.get(URL.format(**s), timeout=120)
        r.raise_for_status()
        filas = completar(parsear(r.text))
        destino = guardar(s, filas)
        observados = sum(1 for _, _, v in filas if v is not None)
        print(f"{s['archivo']}: {len(filas)} meses, {observados} con dato -> {destino}")


if __name__ == "__main__":
    main()
