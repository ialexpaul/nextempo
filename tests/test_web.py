import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app" / "web"))

import servidor  # noqa: E402
import vista     # noqa: E402


def test_valida_lo_que_llega_del_navegador():
    bien = {"cid": ["CP-04"], "monto": ["3000"], "cuotas": ["4"], "fecha": ["2027-03-01"], "factor": ["0.55"]}
    assert servidor.leer(bien)[:3] == ("CP-04", 3000, 4)
    for campo, valor in [("cid", "CP-99"), ("monto", "999999"), ("cuotas", "100"), ("factor", "0.9"), ("fecha", "x")]:
        with pytest.raises(ValueError):
            servidor.leer({**bien, campo: [valor]})


def test_arma_la_pagina_y_el_panel():
    assert "<main></main>" in vista.pagina(servidor.casos_json())
    h = vista.panel(servidor.calcular(*servidor.clave_de("CP-04")))
    assert "Cuota fija" in h and "<svg" in h and 'id="v-alternativas"' in h


def test_primero_las_cifras_y_luego_las_alternativas():
    clave = ("CP-01", 3100, 4, servidor.date(2027, 3, 1), "0.55")
    rapido = vista.panel(servidor.calcular(*clave, rapido=True))
    assert "data-pendiente" in rapido
    completo = vista.panel(servidor.calcular(*clave))
    assert "data-pendiente" not in completo and "Probar la mejor alternativa" in completo
    assert "data-pendiente" not in vista.panel(servidor.calcular(*clave, rapido=True))


def test_las_tarjetas_dicen_de_que_plan_son_y_siguen_la_recomendacion():
    r = servidor.calcular(*servidor.clave_de("CP-02"))
    activo = 'class="boton activa" data-comparar="{}"'
    assert activo.format("cuota fija") in vista.panel(r) and "S/ 1,103.29" in vista.panel(r)
    assert activo.format("robusto") in vista.panel(r, "robusto")


@pytest.mark.parametrize("cid, texto", [("CP-01", "Valle de Jequetepeque"), ("CP-04", "El Porvenir"), ("CP-02", "Trujillo")])
def test_cada_caso_muestra_su_contexto_real(cid, texto):
    html = servidor.calcular(*servidor.clave_de(cid), rapido=True)
    pagina = vista.panel(html)
    assert "Contexto real del caso" in pagina and texto in pagina
    assert "Dato real" in pagina and "Supuesto" in pagina


def test_el_clima_del_arroz_se_muestra_como_descartado():
    pagina = vista.panel(servidor.calcular(*servidor.clave_de("CP-01"), rapido=True))
    assert "Probado y descartado" in pagina and "sin mejora real" in pagina


def test_diseno_minimalista_sin_sombras_ni_portada():
    html_pag = vista.pagina(servidor.casos_json())
    html_panel = vista.panel(servidor.calcular(*servidor.clave_de("CP-01"), rapido=True))
    assert "box-shadow" not in html_pag and "box-shadow" not in html_panel
    assert "Fredoka" not in html_pag
    for fuente in ("Geist", "Inter", "Mona Sans", "Urbanist"):
        assert fuente in html_pag
    assert "El pago sigue" not in html_panel
    assert 'class="escena"' not in html_panel and 'class="tarjeta portada"' not in html_panel
    assert "data:image/svg+xml" not in html_pag and "data:image/svg+xml" not in html_panel
    assert "Caja Trujillo" in html_pag and 'class="logo-caja"' in html_pag
    assert 'class="campo-prefijo"' in html_pag
