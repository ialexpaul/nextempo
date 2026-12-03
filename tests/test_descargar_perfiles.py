import importlib.util
import json
from pathlib import Path

RUTA = Path(__file__).resolve().parent.parent / "data" / "descargar_perfiles.py"
spec = importlib.util.spec_from_file_location("descargar_perfiles", RUTA)
dp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dp)


def _json(pares):
    return json.dumps({"config": {"series": [{"name": "x"}]},
                       "periods": [{"name": n, "values": [v]} for n, v in pares]})


def test_parsear_y_meses_faltantes():
    # Febrero 2025 y Septiembre 2025 no vienen en la API (la serie los omite)
    texto = _json([("Ene.2025", "119110.271"), ("Mar.2025", "14.9"), ("Abr.2025", "95008.58")])
    filas = dp.completar(dp.parsear(texto))
    assert [(a, m) for a, m, _ in filas] == [(2025, 1), (2025, 2), (2025, 3), (2025, 4)]
    assert filas[1][2] is None and filas[0][2] == 119110.271


def test_valor_no_numerico_es_mes_sin_dato():
    texto = _json([("Dic.2024", "285020.74"), ("Ene.2025", "n.d."), ("Feb.2025", "10")])
    filas = dp.completar(dp.parsear(texto))
    assert filas[1] == (2025, 1, None)


def test_cambio_de_anio_y_set_como_septiembre():
    texto = _json([("Set.2024", "1"), ("Ene.2025", "2")])
    filas = dp.completar(dp.parsear(texto))
    assert (filas[0][0], filas[0][1]) == (2024, 9) and (filas[-1][0], filas[-1][1]) == (2025, 1)
    assert len(filas) == 5
