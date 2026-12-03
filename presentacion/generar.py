"""Genera las cuatro diapositivas del caso arroz (problema, solucion, resultados, limites).

Uso desde la raiz:  python -m presentacion.generar
Salida: presentacion/NexTempo_caso_arroz.pptx

Las cifras vienen del README y del caso arroz con factor 55 %, desembolso en marzo 2027.
"""
from __future__ import annotations

import pathlib

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

SALIDA = pathlib.Path(__file__).resolve().parent / "NexTempo_caso_arroz.pptx"
AZUL = RGBColor(0x1F, 0x61, 0x8D)
GRIS = RGBColor(0x40, 0x40, 0x40)

CIFRAS = {
    "cuota_fija": "S/ 788.75",
    "deficit_base": "S/ 412.51",
    "deficit_adverso": "S/ 812.51",
    "max_fija": "S/ 750",
    "max_variable": "S/ 2,500",
    "err_indice": "15.4 %",
    "err_lightgbm": "18.5 %",
}


def _titulo(prs: Presentation, titulo: str, subtitulo: str) -> None:
    diap = prs.slides.add_slide(prs.slide_layouts[0])
    diap.shapes.title.text = titulo
    diap.placeholders[1].text = subtitulo


def _contenido(prs: Presentation, titulo: str, vinetas: list[str]) -> None:
    diap = prs.slides.add_slide(prs.slide_layouts[1])
    diap.shapes.title.text = titulo
    cuerpo = diap.placeholders[1].text_frame
    cuerpo.clear()
    for i, texto in enumerate(vinetas):
        parrafo = cuerpo.paragraphs[0] if i == 0 else cuerpo.add_paragraph()
        parrafo.text = texto
        parrafo.font.size = Pt(20)
        parrafo.font.color.rgb = GRIS


def construir() -> pathlib.Path:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    _titulo(prs, "NexTempo: plan de pagos que sigue el ciclo del negocio",
            "Caso arroz, cliente sintetico · Cajathon 2026 · Equipo NEXTECH")
    _contenido(prs, "1. El problema", [
        "El agricultor paga la misma cuota todos los meses, aunque sus ingresos dependen de la cosecha.",
        f"Con cuota fija de {CIFRAS['cuota_fija']}, la cuota supera el tope en 2 de 4 cuotas.",
        f"Déficit: {CIFRAS['deficit_base']} en base y {CIFRAS['deficit_adverso']} en adverso.",
        "En los meses bajos la cuota consume la caja y aparece el atraso.",
    ])
    _contenido(prs, "2. La solución", [
        "Antes del desembolso, NexTempo estima el ciclo de ingresos (P10, P50, P90) con datos públicos.",
        "5 perfiles (zona + sector + actividad); comparamos índice estacional, LightGBM y Random Forest.",
        "Propone un plan de pagos que sigue ese ciclo y lo compara con la cuota fija.",
        "Cada plan se evalúa contra el escenario base y el adverso.",
        "La decisión la toman el asesor y el Comité; el modelo no decide.",
    ])
    _contenido(prs, "3. Resultados (factor 55 %, desembolso en marzo 2027)", [
        f"Monto máximo viable en base: {CIFRAS['max_fija']} con cuota fija y S/ 2,500 con plan variable determinista.",
        f"Error en arroz 2019-2025: índice estacional {CIFRAS['err_indice']}, LightGBM {CIFRAS['err_lightgbm']}.",
        "El plan variable en base no se verifica en el adverso: concentra más de 40 % en una cuota y puede costar hasta 15 % más que la cuota fija.",
        "Con S/ 3,000 no se encontró ningún plan variable viable, ni determinista ni robusto.",
    ])
    _contenido(prs, "4. Límites y siguientes pasos", [
        "Cliente sintético: no hay datos de clientes de Caja Trujillo ni conexión a sus sistemas.",
        "Las series son del sector (nacionales en arroz), no las ventas de cada negocio.",
        "El peso del sector en cada actividad es un supuesto del asesor; no se midió correlación.",
        "Siguientes pasos: optimizador que admita pendientes en el valle; validar el adverso; calibrar con cartera real en piloto.",
    ])
    prs.save(SALIDA)
    return SALIDA


if __name__ == "__main__":
    print(construir())
