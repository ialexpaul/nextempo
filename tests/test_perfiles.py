from datetime import date
from decimal import Decimal as D

import pytest

from nextempo import perfiles as p


@pytest.mark.parametrize("pid", list(p.PERFILES))
def test_cada_perfil_entrega_pronostico_ordenado(pid):
    fechas = [date(2027, m, 28) for m in (3, 4, 5, 6)]
    r = p.pronosticar(pid, 2000, fechas)
    assert len(r.p50) == 4
    assert all(D(0) <= a <= b <= c for a, b, c in zip(r.p10, r.p50, r.p90))
    assert "fase de" in p.explicar(pid, 6)


def test_menor_proporcion_aplana_el_ciclo():
    fechas = [date(2027, 6, 28), date(2027, 8, 28)]
    todo = p.pronosticar("P1", 1000, fechas, proporcion=1.0)
    poco = p.pronosticar("P1", 1000, fechas, proporcion=0.2)
    assert abs(poco.p50[0] - poco.p50[1]) < abs(todo.p50[0] - todo.p50[1])


def test_fases():
    ciclo = [1.0, 0.5, 0.9, 1.5, 1.1, 1.0, 1, 1, 1, 1, 1, 1]
    assert [p.fase(ciclo, m) for m in (2, 3, 4, 5)] == ["valle", "recuperacion", "cima", "descenso"]


def test_ciclo_plano_no_inventa_fases():
    assert p.fase([1.0, 1.01] * 6, 2) == "sin ciclo marcado"
