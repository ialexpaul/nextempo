"""Estilo, iconos de dinero e ilustracion de la pantalla: blanco y verde vivo. Sin emojis."""
import base64

VERDE, FIJA, TOPE = "#0aae2c", "#cfd8cd", "#f08c1a"
TINTA, GRIS = "#16251a", "#6a7a6e"


def _uri(svg: str) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def _svg(cuerpo: str, caja: str = "0 0 64 64") -> str:
    defs = ('<defs><linearGradient id="oro" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffe27a"/>'
            '<stop offset="1" stop-color="#eba50f"/></linearGradient>'
            '<linearGradient id="verde" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5fe07a"/>'
            '<stop offset="1" stop-color="#079a26"/></linearGradient>'
            '<linearGradient id="bosque" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3f6b4e"/>'
            '<stop offset="1" stop-color="#0f3d24"/></linearGradient></defs>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{caja}">{defs}{cuerpo}</svg>'


def _moneda(x, y, r) -> str:
    return (f'<circle cx="{x}" cy="{y + r * .14}" r="{r}" fill="#c98a06"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#oro)"/>'
            f'<circle cx="{x}" cy="{y}" r="{r * .72}" fill="none" stroke="#fff1b8" stroke-width="{r * .1}"/>'
            f'<text x="{x}" y="{y + r * .27}" font-family="Arial" font-weight="900" font-size="{r * .76}" '
            f'text-anchor="middle" fill="#9a6500">S/</text>')


def _billete(x, y, w, giro) -> str:
    h = w * .56
    return (f'<g transform="rotate({giro} {x + w / 2} {y + h / 2})">'
            f'<rect x="{x}" y="{y + 3}" width="{w}" height="{h}" rx="6" fill="#067a1e"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="url(#verde)"/>'
            f'<rect x="{x + 5}" y="{y + 5}" width="{w - 10}" height="{h - 10}" rx="4" fill="none" stroke="#d9ffe0" stroke-width="1.6"/>'
            f'<circle cx="{x + w / 2}" cy="{y + h / 2}" r="{h * .24}" fill="#eaffee"/>'
            f'<text x="{x + w / 2}" y="{y + h / 2 + h * .1}" font-family="Arial" font-weight="900" font-size="{h * .28}" '
            f'text-anchor="middle" fill="#067a1e">S/</text></g>')


_ICONOS = {
    "monedas": _moneda(24, 38, 20) + _moneda(42, 23, 18),
    "billetera": ('<rect x="14" y="8" width="34" height="22" rx="4" fill="url(#verde)" transform="rotate(-10 31 19)"/>'
                  '<rect x="6" y="19" width="52" height="38" rx="10" fill="url(#bosque)"/>'
                  '<rect x="36" y="30" width="24" height="16" rx="6" fill="#ffffff"/>' + _moneda(44, 38, 5)),
    "alerta": ('<path d="M32 9 58 54H6Z" fill="url(#oro)" stroke="#eda814" stroke-width="7" stroke-linejoin="round"/>'
               '<rect x="28.5" y="23" width="7" height="18" rx="3.5" fill="#5c3b00"/><circle cx="32" cy="49" r="4" fill="#5c3b00"/>'),
    "escudo": ('<path d="M32 4 56 13v17c0 15-10 25-24 30C18 55 8 45 8 30V13Z" fill="url(#verde)"/>'
               '<path d="m20 31 9 9 16-18" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'),
    "cruz": ('<circle cx="32" cy="32" r="28" fill="#ffffff"/><path d="m22 22 20 20M42 22 22 42" stroke="#e5533d" '
             'stroke-width="7" stroke-linecap="round"/>'),
    "visto": ('<circle cx="32" cy="32" r="28" fill="#ffffff"/><path d="m19 33 9 9 18-19" fill="none" stroke="#0aae2c" '
              'stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'),
}


def icono(nombre: str, tam: int = 44) -> str:
    return f'<img src="{_uri(_svg(_ICONOS[nombre]))}" width="{tam}" height="{tam}" alt="" style="vertical-align:middle">'


def _flota(cuerpo: str, caja: str, posicion: str, retraso: float) -> str:
    return (f'<img class="flota" style="{posicion};animation-delay:-{retraso}s" '
            f'src="{_uri(_svg(cuerpo, caja))}" alt="">')


def ilustracion() -> str:
    """Monedas, billetes, tarjeta, billetera y calculadora flotando."""
    tarjeta = ('<g transform="rotate(-13 50 38)"><rect x="6" y="16" width="88" height="54" rx="9" fill="#067a1e"/>'
               '<rect x="6" y="12" width="88" height="54" rx="9" fill="url(#verde)"/>'
               '<rect x="16" y="24" width="16" height="12" rx="3" fill="url(#oro)"/>'
               '<path d="M16 48h42M16 55h26" stroke="#eaffee" stroke-width="3" stroke-linecap="round"/></g>')
    teclas = "".join(f'<rect x="{15 + 14 * c}" y="{35 + 12 * f}" width="10" height="8" rx="2.5" '
                     f'fill="{"#ff7b6b" if (c, f) == (2, 2) else "#ffffff"}"/>' for c in range(3) for f in range(3))
    calc = ('<g transform="rotate(11 37 44)"><rect x="9" y="9" width="52" height="72" rx="10" fill="#6fc3da"/>'
            '<rect x="9" y="5" width="52" height="72" rx="10" fill="#a9e3f0"/>'
            f'<rect x="16" y="13" width="38" height="16" rx="4" fill="#fff6a8"/>{teclas}</g>')
    barras = ('<rect x="6" y="56" width="16" height="28" rx="5" fill="#9af0ab"/>'
              '<rect x="30" y="42" width="16" height="42" rx="5" fill="#4fd96a"/>'
              '<rect x="54" y="26" width="16" height="58" rx="5" fill="url(#verde)"/>'
              '<path d="M6 42 30 25l14 7L74 9M60 8h15v15" fill="none" stroke="#f2a516" stroke-width="6" '
              'stroke-linecap="round" stroke-linejoin="round"/>')
    billetera = (_billete(24, 8, 62, -16) + _billete(36, 14, 62, -2) +
                 '<rect x="10" y="40" width="100" height="66" rx="15" fill="url(#bosque)"/>'
                 '<rect x="17" y="47" width="86" height="52" rx="10" fill="none" stroke="#7fa88c" stroke-width="1.5" '
                 'stroke-dasharray="5 4"/><rect x="74" y="61" width="44" height="26" rx="11" fill="#1f5236"/>' + _moneda(89, 74, 8))
    piezas = [
        _flota(_moneda(40, 64, 26) + _moneda(46, 46, 26) + _moneda(38, 29, 25), "0 0 84 96", "left:0;top:6%;width:22%", 0.4),
        _flota(tarjeta, "0 0 100 80", "left:21%;top:0;width:28%", 1.9),
        _flota(barras, "0 0 84 88", "left:52%;top:0;width:22%", 3.1),
        _flota(calc, "0 0 74 90", "right:0;top:10%;width:20%", 1.1),
        _flota(billetera, "0 0 122 112", "left:30%;top:38%;width:43%", 2.4),
        _flota(_moneda(32, 30, 25), "0 0 64 64", "left:11%;bottom:3%;width:14%", 3.7),
        _flota(_billete(8, 10, 64, 15), "0 0 80 58", "right:1%;bottom:4%;width:22%", 0.9),
    ]
    return f'<div class="escena">{"".join(piezas)}</div>'


CSS = """
*, *::before, *::after {box-sizing:border-box;}
html {background:#f3f6f1; color-scheme:light;}
body {margin:0; font-family:'Urbanist','Segoe UI',sans-serif; color:#16251a; min-height:100vh;}
body::before {content:""; position:fixed; inset:0; z-index:-1; pointer-events:none;
  background:
    radial-gradient(ellipse 28% 30% at 32% 14%, rgba(150,235,120,.55), transparent 70%),
    radial-gradient(ellipse 24% 30% at 86% 26%, rgba(255,222,110,.42), transparent 70%),
    radial-gradient(ellipse 28% 30% at 64% 80%, rgba(110,226,160,.40), transparent 70%),
    radial-gradient(ellipse 26% 24% at 18% 82%, rgba(190,244,140,.45), transparent 70%);}
@keyframes flotar {0%,100% {transform:translateY(0) rotate(0deg)} 50% {transform:translateY(-12px) rotate(3deg)}}
@keyframes entrar {from {opacity:0; transform:translateY(16px)} to {opacity:1; transform:none}}
.marco {display:grid; grid-template-columns:268px minmax(0,1fr); min-height:100vh;}
aside {background:rgba(255,255,255,.93); border-right:1px solid #e3ebe1; padding:22px 20px; position:sticky; top:0; height:100vh; overflow:auto;}
main {padding:22px 26px 40px; max-width:1240px; width:100%; margin:0 auto; transition:opacity .15s;}
main.cargando {opacity:.45; pointer-events:none;}
.aviso-carga {position:fixed; top:14px; right:18px; background:#0f3d24; color:#fff; border-radius:99px; padding:8px 18px;
  font-weight:800; font-size:13px; display:none; z-index:5;}
.aviso-carga.ver {display:block;}
.logo {display:flex; align-items:center; gap:8px;}
.logo b {font-family:'Fredoka','Segoe UI',sans-serif; font-size:27px; font-weight:700;}
.logo b i, .titulo i {font-style:normal; color:#0aae2c;}
aside label {display:block; font-size:13px; font-weight:800; color:#4f6155; margin:16px 0 6px;}
aside select, aside input[type=number] {width:100%; font:inherit; font-weight:700; padding:10px 12px; border-radius:12px;
  border:1px solid #d9e3d6; background:#f6f9f4; color:#16251a;}
aside input[type=range] {width:100%; accent-color:#0aae2c;}
aside hr {border:none; border-top:1px solid #e3ebe1; margin:18px 0 4px;}
.boton {font:inherit; font-weight:800; font-size:14px; border-radius:99px; border:1px solid #d9e3d6; background:#fff; color:#16251a;
  padding:11px 18px; cursor:pointer; transition:transform .15s, box-shadow .15s; width:100%;}
.boton:hover {transform:translateY(-2px); box-shadow:0 10px 20px rgba(20,70,35,.14);}
.boton.fuerte {background:#0f3d24; border-color:#0f3d24; color:#fff;}
.tarjeta {background:rgba(255,255,255,.93); border-radius:24px; padding:18px 20px; box-shadow:0 12px 32px rgba(20,70,35,.08);
  animation:entrar .5s ease backwards;}
.fila-portada {display:grid; grid-template-columns:minmax(0,1.75fr) minmax(0,1fr); gap:16px; align-items:stretch;}
.columna {display:flex; flex-direction:column; gap:10px;}
.portada {display:flex; align-items:center; gap:10px; min-height:278px; overflow:hidden;
  background-image:linear-gradient(#edf3ea 1px, transparent 1px), linear-gradient(90deg,#edf3ea 1px, transparent 1px);
  background-size:30px 30px;}
.portada .texto {flex:1.15;}
.titulo {font-family:'Fredoka','Segoe UI',sans-serif; font-size:clamp(27px,2.7vw,38px); font-weight:700; line-height:1.08; color:#33413a;}
.sub {color:#4f6155; font-size:15.5px; font-weight:800; margin:10px 0 4px;}
.chip {display:inline-block; background:#eaf8e4; color:#14532d; border-radius:99px; padding:4px 12px; font-size:12.5px; font-weight:800; margin:5px 5px 0 0;}
.chip.aviso {background:#fff1d1; color:#7a4d00;}
.escena {position:relative; flex:1; height:240px; min-width:200px;}
.escena img.flota {position:absolute; animation:flotar 5s ease-in-out infinite; will-change:transform;}
.veredicto {flex:1; display:flex; flex-direction:column; justify-content:space-between; position:relative; overflow:hidden;}
.veredicto::after {content:""; position:absolute; width:230px; height:230px; right:-70px; top:-90px; border-radius:50%; background:rgba(255,255,255,.18);}
.veredicto.bien {background:linear-gradient(135deg,#b8f27c 0%,#4fd96a 55%,#12b535 100%); color:#06290f;}
.veredicto.medio {background:linear-gradient(135deg,#ffe58a,#f2a516); color:#3d2800;}
.veredicto.mal {background:linear-gradient(135deg,#ff8f6e,#d63f2c); color:#fff;}
.sello {display:inline-block; background:#0f3d24; color:#fff; border-radius:99px; padding:5px 14px; font-size:12px; font-weight:800; letter-spacing:.05em;}
.titular {display:flex; align-items:center; gap:10px; margin:14px 0 8px;}
.titular strong {font-family:'Fredoka','Segoe UI',sans-serif; font-size:clamp(22px,2.1vw,29px); font-weight:700; line-height:1.1;}
.detalle {font-size:14.5px; font-weight:700; line-height:1.4;}
.cifras {display:flex; gap:8px; margin-top:12px;}
.cifras div {flex:1; background:rgba(255,255,255,.28); border-radius:14px; padding:8px 11px; font-size:11.5px; font-weight:800;}
.cifras b {display:block; font-size:19px;}
.indicadores {display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:16px; margin-top:16px;}
.kpi {transition:transform .2s, box-shadow .2s;}
.kpi:hover {transform:translateY(-4px); box-shadow:0 18px 36px rgba(20,110,50,.18);}
.kpi .cab {display:flex; gap:10px; align-items:center;}
.kpi .rotulo {color:#6a7a6e; font-size:13px; font-weight:800; line-height:1.25;}
.kpi .cifra {font-size:clamp(23px,2.2vw,31px); font-weight:800; white-space:nowrap; margin:6px 0 4px;}
.insignia {display:inline-block; border-radius:99px; padding:3px 10px; font-size:12px; font-weight:800; background:#eef1ed; color:#55645a;}
.insignia.bien {background:#e2f9d6; color:#0b6b22;}
.insignia.mal {background:#ffe6e0; color:#a52d1b;}
.pestanas {display:flex; flex-wrap:wrap; gap:6px; background:rgba(255,255,255,.9); border-radius:99px; padding:6px; width:fit-content; margin:18px 0 14px;}
.pestanas button {font:inherit; font-weight:800; font-size:14px; border:none; background:transparent; color:#16251a; border-radius:99px; padding:8px 18px; cursor:pointer;}
.pestanas button.activa {background:#b8f27c;}
.vista {display:none;}
.vista.activa {display:block;}
.dos {display:grid; grid-template-columns:minmax(0,1.75fr) minmax(0,1fr); gap:16px; align-items:start;}
.mitades {display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:16px;}
.pila {display:flex; flex-direction:column; gap:16px;}
.comparar {margin-top:14px; display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:12px; font-size:13.5px; font-weight:800;}
.comparar .boton {width:auto; padding:7px 14px; font-size:13px;}
.comparar .boton.activa {background:#b8f27c; border-color:#b8f27c;}
.nota {color:#5e6f63; font-size:13px; font-weight:600; line-height:1.45;}
.alerta {background:#fff1d1; color:#6b4300; border-radius:16px; padding:12px 16px; font-weight:700; font-size:13.5px;}
.opcion {display:grid; grid-template-columns:minmax(0,1fr) 140px; gap:14px; align-items:center;}
.tabla {overflow-x:auto;}
table.t {width:100%; border-collapse:collapse; font-size:14px; font-variant-numeric:tabular-nums;}
table.t th, table.t td {border-bottom:1px solid #edf1eb; padding:10px 8px; vertical-align:middle; text-align:left;}
table.t th {color:#6a7a6e; font-weight:800;}
table.t td {font-weight:600;}
table.t .n {text-align:right; white-space:nowrap;}
table.t tr:last-child td {border-bottom:none;}
.etiqueta {display:inline-block; padding:3px 10px; border-radius:99px; font-size:12px; font-weight:800; white-space:nowrap;}
.etiqueta.ok {background:#dff5da; color:#1b5e20;}
.etiqueta.aviso {background:#fff1d1; color:#6b4300;}
.etiqueta.neutro {background:#e8edf0; color:#37474f;}
table.t tr:hover td {background:#f4fbf0;}
@media (max-width:980px) {.marco, .fila-portada, .dos, .mitades {grid-template-columns:minmax(0,1fr);} aside {position:static; height:auto;}
  .indicadores {grid-template-columns:repeat(2,minmax(0,1fr));}}
@media (prefers-reduced-motion:reduce) {.tarjeta, .escena img.flota {animation:none !important;}}
"""
