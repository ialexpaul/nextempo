"""Graficos animados en SVG y HTML: las barras suben y las lineas se trazan al cargar."""
import html
from math import ceil, floor, log10

from estilo import FIJA, GRIS, TINTA, TOPE, VERDE

ESTILO = f"""<style>
.g {{font-family:'Inter','Geist','Urbanist',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif; background:#ffffff;
  border:1px solid #e4e6ea; border-radius:14px; padding:18px 20px;}}
.g .cabeza {{font-family:'Mona Sans','Geist','Inter',sans-serif; font-size:15px; font-weight:700; color:{TINTA};
  letter-spacing:-.01em; margin-bottom:10px;}}
.g svg {{width:100%; height:auto; display:block; overflow:visible;}}
.g text {{font-family:'Inter','Geist','Urbanist',-apple-system,sans-serif; font-size:12.5px; font-weight:600; fill:{GRIS};}}
.g .barra {{transform-box:fill-box; transform-origin:50% 100%; animation:subir .9s cubic-bezier(.2,.9,.25,1.15) backwards;}}
.g .traza {{stroke-dasharray:1 1; animation:trazar 1.4s ease .3s backwards;}}
.g .aparece {{animation:ver .7s ease .8s backwards;}}
.g .col .valor {{opacity:0; transition:opacity .15s;}}
.g .col:hover .valor {{opacity:1;}}
.g .col:hover .barra {{filter:brightness(1.06);}}
.g .col .fondo {{fill:transparent;}}
.g .col:hover .fondo {{fill:rgba(16,163,52,.07);}}
.g .valor text, .g text.fuerte {{fill:{TINTA}; font-weight:700;}}
.g .leyenda {{display:flex; flex-wrap:wrap; gap:16px; margin-top:10px; font-size:12.5px; font-weight:600; color:{TINTA};}}
.g .leyenda i {{display:inline-block; width:10px; height:10px; border-radius:3px; margin-right:6px; vertical-align:-1px;}}
.g .fila {{margin-top:10px;}}
.g .nombre {{font-size:13px; font-weight:600; color:{TINTA}; margin-bottom:5px;}}
.g .pista {{display:flex; align-items:center; gap:8px; margin-bottom:4px;}}
.g .riel {{flex:1; height:10px; border-radius:99px; background:#eceef2; overflow:hidden;}}
.g .lleno {{height:100%; border-radius:99px; transform-origin:left; animation:crecer 1.1s cubic-bezier(.2,.9,.25,1) backwards;}}
.g .monto {{width:80px; text-align:right; font-size:12.5px; font-weight:600; color:{TINTA}; font-variant-numeric:tabular-nums;}}
.g .anillo {{display:flex; align-items:center; gap:16px;}}
.g .anillo svg {{width:100px; flex:0 0 100px;}}
.g .arco {{animation:girar 1.3s cubic-bezier(.2,.9,.25,1) .2s backwards;}}
.g .explica {{font-size:13px; font-weight:500; color:{GRIS}; line-height:1.45;}}
@keyframes subir {{from {{transform:scaleY(0)}}}}
@keyframes crecer {{from {{transform:scaleX(0)}}}}
@keyframes trazar {{from {{stroke-dashoffset:1}}}}
@keyframes ver {{from {{opacity:0}}}}
@keyframes girar {{from {{stroke-dasharray:0 100}}}}
@media (prefers-reduced-motion:reduce) {{.g * {{animation:none !important}}}}
</style>"""

W, H, IZQ, ABAJO, ARRIBA = 760, 330, 64, 30, 30


def _escala(maximo: float):
    maximo = maximo or 1.0
    bruto = maximo / 4
    base = 10 ** floor(log10(bruto))
    paso = next(base * k for k in (1, 2, 2.5, 5, 10) if base * k >= bruto)
    n = ceil(maximo / paso - 1e-9)
    return paso * n, [paso * i for i in range(n + 1)]


def _ejes(maximo: float, moneda: bool, w: int = W):
    tope, marcas = _escala(maximo)

    def y(v):
        return round(H - ABAJO - (H - ABAJO - ARRIBA) * v / tope, 1)

    rejilla = "".join(f'<line x1="{IZQ}" x2="{w}" y1="{y(m)}" y2="{y(m)}" stroke="#eceef2"/>'
                      f'<text x="{IZQ - 10}" y="{y(m) + 4}" text-anchor="end">{f"S/ {m:,.0f}" if moneda else f"{m:g}"}</text>'
                      for m in marcas)
    return y, rejilla


def _leyenda(items) -> str:
    return ('<div class="leyenda">'
            + "".join(f'<span><i style="background:{c}"></i>{html.escape(n)}</span>' for n, c in items) + "</div>")


def _tarjeta(titulo: str, cuerpo: str) -> str:
    return f'{ESTILO}<div class="g"><div class="cabeza">{html.escape(titulo)}</div>{cuerpo}</div>'


def _fondo(i: int, ancho: float) -> str:
    return (f'<rect class="fondo" x="{IZQ + ancho * i + 1:.1f}" y="4" width="{ancho - 2:.1f}" '
            f'height="{H - ABAJO - 4}" rx="12"/>')


def cuotas(titulo: str, ejes, fija, plan, nombre_plan, topes, nombre_tope: str) -> str:
    """Barras de cuota (fija y plan) con la linea del tope."""
    y, rejilla = _ejes(max([*fija, *(plan or [0]), *topes]), True)
    ancho = (W - IZQ) / len(ejes)
    series = [(fija, FIJA)] + ([(plan, VERDE)] if plan else [])
    barra = min(34.0, ancho * 0.72 / len(series))
    columnas, puntos = "", []
    for i, etiqueta in enumerate(ejes):
        centro = IZQ + ancho * (i + 0.5)
        x = centro - (barra * len(series) + 4 * (len(series) - 1)) / 2
        rects = ""
        for j, (valores, color) in enumerate(series):
            alto = max(H - ABAJO - y(valores[i]), 0)
            rects += (f'<rect class="barra" style="animation-delay:{i * .07 + j * .05:.2f}s" x="{x + j * (barra + 4):.1f}" '
                      f'y="{y(valores[i])}" width="{barra:.1f}" height="{alto:.1f}" rx="{min(7, alto / 2):.1f}" fill="{color}"/>')
        valor = plan[i] if plan else fija[i]
        puntos.append((round(centro, 1), y(topes[i])))
        columnas += (f'<g class="col">{_fondo(i, ancho)}{rects}<g class="valor"><text x="{(IZQ + W) / 2}" y="16" '
                     f'text-anchor="middle">{html.escape(etiqueta)}: cuota S/ {valor:,.2f} · tope S/ {topes[i]:,.2f}</text></g>'
                     f'<text x="{centro:.1f}" y="{H - 8}" text-anchor="middle">'
                     # con muchas cuotas la fecha no cabe: queda el numero (la fecha sale al pasar el mouse)
                     f'{html.escape(etiqueta if len(ejes) <= 7 else "Cuota " + etiqueta.split(".")[0] if i == 0 else etiqueta.split(".")[0])}</text></g>')
    camino = "M" + " L".join(f"{a} {b}" for a, b in puntos)
    linea = (f'<path class="traza" pathLength="1" d="{camino}" fill="none" stroke="{TOPE}" stroke-width="3" '
             f'stroke-linecap="round" stroke-linejoin="round" pointer-events="none"/>'
             + "".join(f'<circle class="aparece" cx="{a}" cy="{b}" r="5.5" fill="#ffffff" stroke="{TOPE}" stroke-width="3" '
                       f'pointer-events="none"/>' for a, b in puntos))
    items = [("Cuota fija", FIJA)] + ([(nombre_plan, VERDE)] if plan else []) + [(nombre_tope, TOPE)]
    return _tarjeta(titulo, f'<svg viewBox="0 0 {W} {H}">{rejilla}{columnas}{linea}</svg>{_leyenda(items)}')


def deficit(titulo: str, escenarios, series) -> str:
    """Barras horizontales por escenario. series: [(nombre, color, valores)]."""
    maximo = max([v for _, _, vals in series for v in vals] + [1])
    filas = ""
    for i, escenario in enumerate(escenarios):
        pistas = "".join(
            f'<div class="pista" title="{html.escape(n)}: S/ {vals[i]:,.2f}"><div class="riel"><div class="lleno" '
            f'style="width:{100 * vals[i] / maximo:.1f}%;background:{c};animation-delay:{i * .12:.2f}s"></div></div>'
            f'<div class="monto">S/ {vals[i]:,.0f}</div></div>' for n, c, vals in series)
        filas += f'<div class="fila"><div class="nombre">{html.escape(escenario)}</div>{pistas}</div>'
    return _tarjeta(titulo, filas + _leyenda([(n, c) for n, c, _ in series]))


def anillo(titulo: str, dentro: int, total: int, texto: str) -> str:
    pct = 100 * dentro / total if total else 0
    color = VERDE if dentro == total else TOPE
    arco = (f'<circle class="arco" cx="21" cy="21" r="15.915" fill="none" stroke="{color}" stroke-width="5.5" '
            f'stroke-linecap="round" stroke-dasharray="{pct:.1f} {100 - pct:.1f}" transform="rotate(-90 21 21)"/>') if dentro else ""
    svg = ('<svg viewBox="0 0 42 42"><circle cx="21" cy="21" r="15.915" fill="none" stroke="#eceef2" stroke-width="5.5"/>'
           f'{arco}<text class="fuerte" x="21" y="24" text-anchor="middle" style="font-size:8.5px">{dentro}/{total}</text></svg>')
    return _tarjeta(titulo, f'<div class="anillo">{svg}<div class="explica">{html.escape(texto)}</div></div>')


def banda(titulo: str, ejes, p10, p50, p90, nombre: str, moneda: bool = True) -> str:
    """Linea esperada con su rango P10 a P90."""
    p10, p50, p90 = list(p10), list(p50), list(p90)
    w = 480                                      # lienzo angosto: en media columna el texto se lee mejor
    y, rejilla = _ejes(max(p90), moneda, w)
    ancho = (w - IZQ) / len(ejes)
    salto = 2 if len(ejes) > 8 else 1
    xs = [round(IZQ + ancho * (i + 0.5), 1) for i in range(len(ejes))]
    area = "M" + " L".join(f"{x} {y(v)}" for x, v in zip(xs, p90))
    area += " L" + " L".join(f"{x} {y(v)}" for x, v in zip(xs[::-1], p10[::-1])) + " Z"
    camino = "M" + " L".join(f"{x} {y(v)}" for x, v in zip(xs, p50))
    columnas = ""
    for i, (x, etiqueta) in enumerate(zip(xs, ejes)):
        t = [f"S/ {v:,.0f}" if moneda else f"{v:.2f}" for v in (p10[i], p50[i], p90[i])]
        columnas += (f'<g class="col">{_fondo(i, ancho)}<circle class="aparece" cx="{x}" cy="{y(p50[i])}" r="6" fill="{VERDE}" '
                     f'stroke="#ffffff" stroke-width="3"/><g class="valor"><text x="{(IZQ + w) / 2}" y="16" text-anchor="middle">'
                     f'{html.escape(etiqueta)}: {t[1]} (rango {t[0]} a {t[2]})</text></g>'
                     f'<text x="{x}" y="{H - 8}" text-anchor="middle">{html.escape(etiqueta) if i % salto == 0 else ""}</text></g>')
    cuerpo = (f'<svg viewBox="0 0 {w} {H}">{rejilla}<path class="aparece" d="{area}" fill="rgba(16,163,52,.13)"/>{columnas}'
              f'<path class="traza" pathLength="1" d="{camino}" fill="none" stroke="{VERDE}" stroke-width="3.5" '
              f'stroke-linejoin="round" pointer-events="none"/></svg>')
    return _tarjeta(titulo, cuerpo + _leyenda([(nombre, VERDE), ("Rango P10 a P90", "#cdeeca")]))
