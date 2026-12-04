"""Estilo visual minimalista y plano sobre fondo gris, sin sombras ni ilustraciones."""

VERDE, FIJA, TOPE = "#10a334", "#cbd5e1", "#d97706"
TINTA, GRIS = "#111827", "#6b7280"

_ICONOS = {
    "marca": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M12 7v5l3 2"/>'
    ),
    "monedas": (
        '<circle cx="9.5" cy="10.5" r="5.5"/>'
        '<path d="M15.5 7.5a5.5 5.5 0 1 1-4 10"/>'
    ),
    "billetera": (
        '<path d="M19 7V5a2 2 0 0 0-2-2H5a2 2 0 0 0 0 4h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5"/>'
        '<circle cx="16.5" cy="13" r="1"/>'
    ),
    "alerta": (
        '<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
        '<path d="M12 9v4"/>'
        '<path d="M12 17h.01"/>'
    ),
    "escudo": (
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>'
        '<path d="m9 12 2 2 4-4"/>'
    ),
    "cruz": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="m15 9-6 6"/>'
        '<path d="m9 9 6 6"/>'
    ),
    "visto": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="m9 12 2 2 4-4"/>'
    ),
    "reiniciar": (
        '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>'
        '<path d="M3 3v5h5"/>'
    ),
    "maletin": (
        '<rect x="3" y="7" width="18" height="13" rx="2"/>'
        '<path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>'
    ),
    "calendario": (
        '<rect x="3" y="4" width="18" height="18" rx="2"/>'
        '<path d="M16 2v4M8 2v4M3 10h18"/>'
    ),
    "reloj": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M12 7v5l3 2"/>'
    ),
    "tope": (
        '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M2 14h4M10 8h4M18 16h4"/>'
    ),
}


def logo_caja() -> str:
    """Logo vectorial de Caja Trujillo (rojo #df2d33 y dorado #f5b41c)."""
    return (
        '<svg class="logo-caja" viewBox="0 0 215 64" width="176" height="52" '
        'role="img" aria-label="Caja Trujillo">'
        '<circle cx="31" cy="9" r="5.5" fill="#f5b41c"/>'
        '<path fill="#df2d33" fill-rule="evenodd" d="'
        'M15 18 H47 C52.5 18 56 21.5 56 27 V48 C56 50 54.5 51 52.5 51 '
        'H43 Q44.5 47 44.5 41.5 Q44.5 39 42 39 H22 Q19.5 39 19.5 41.5 Q19.5 47 21 51 H9.5 '
        'C7.5 51 6 50 6 48 V27 C6 21.5 9.5 18 15 18 Z '
        'M15.5 24.5 C14.4 24.5 13.5 25.4 13.5 26.5 V28.5 C13.5 29.6 14.4 30.5 15.5 30.5 '
        'H46.5 C47.6 30.5 48.5 29.6 48.5 28.5 V26.5 C48.5 25.4 47.6 24.5 46.5 24.5 Z"/>'
        '<path fill="#f5b41c" d="M3 58.5 C21 54.5 43 54.5 61 57 C43 57 22 57.5 3 60 Z"/>'
        '<text x="69" y="32" fill="#df2d33" font-family="\'Mona Sans\',\'Geist\',\'Inter\',sans-serif" '
        'font-size="21" font-weight="800" letter-spacing="0.03em">CAJA</text>'
        '<text x="69" y="53" fill="#df2d33" font-family="\'Mona Sans\',\'Geist\',\'Inter\',sans-serif" '
        'font-size="21" font-weight="800" letter-spacing="0.02em">TRUJILLO</text>'
        '</svg>'
    )


def icono(nombre: str, tam: int = 20) -> str:
    """Devuelve un icono SVG minimalista de trazo limpio."""
    return (
        f'<svg class="ico" width="{tam}" height="{tam}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{_ICONOS[nombre]}</svg>'
    )


CSS = """
*, *::before, *::after {box-sizing:border-box;}
html {background:#f2f3f5; color-scheme:light;}
body {margin:0; font-family:'Inter','Geist','Urbanist',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
  color:#111827; background:#f2f3f5; min-height:100vh; -webkit-font-smoothing:antialiased; -moz-osx-font-smoothing:grayscale;}
@keyframes entrar {from {opacity:0; transform:translateY(8px)} to {opacity:1; transform:none}}
.ico {display:inline-block; vertical-align:middle; flex-shrink:0;}
.marco {display:grid; grid-template-columns:276px minmax(0,1fr); min-height:100vh;}
aside {background:#ffffff; border-right:1px solid #e4e6ea; padding:22px 20px; position:sticky; top:0; height:100vh;
  overflow:auto; display:flex; flex-direction:column;}
main {padding:24px 28px 44px; max-width:1240px; width:100%; margin:0 auto; transition:opacity .15s;}
main.cargando {opacity:.45; pointer-events:none;}
.aviso-carga {position:fixed; top:14px; right:18px; background:#111827; color:#ffffff; border-radius:8px; padding:7px 14px;
  font-weight:600; font-size:12.5px; display:none; z-index:5;}
.aviso-carga.ver {display:block;}
.logo {display:flex; flex-direction:column; align-items:flex-start; gap:6px; margin-bottom:2px;}
.logo-caja {display:block; height:auto; max-width:100%;}
.marca-sub {display:flex; align-items:center; gap:7px; flex-wrap:wrap;}
.marca-sub b {font-family:'Mona Sans','Geist','Inter',sans-serif; font-size:12.5px; font-weight:700; color:#111827;
  background:#f3f4f6; border:1px solid #e5e7eb; border-radius:6px; padding:2px 8px; letter-spacing:-.01em;}
.marca-sub span {font-family:'Mona Sans','Geist','Inter',sans-serif; font-size:12.5px; font-weight:700;
  color:#4b5563; letter-spacing:-.01em;}
aside label {display:flex; align-items:center; gap:6px; font-size:12.5px; font-weight:600; color:#4b5563; margin:15px 0 6px;}
aside label .ico {color:#6b7280;}
aside label .badge-val {margin-left:auto; font-family:'Geist','Inter',sans-serif; font-size:12px; font-weight:700;
  color:#111827; background:#f3f4f6; border:1px solid #e5e7eb; border-radius:6px; padding:1px 7px; font-variant-numeric:tabular-nums;}
.campo-prefijo {position:relative; display:flex; align-items:center;}
.campo-prefijo .simbolo {position:absolute; left:11px; font-family:'Geist','Inter',sans-serif; font-size:13px;
  font-weight:700; color:#6b7280; pointer-events:none; user-select:none;}
.campo-prefijo input[type=number] {padding-left:32px;}
aside select, aside input[type=number] {width:100%; font:inherit; font-size:13.5px; font-weight:600; padding:9px 11px;
  border-radius:8px; border:1px solid #d1d5db; background:#f9fafb; color:#111827; transition:border-color .15s, background .15s;}
aside select:focus, aside input[type=number]:focus {outline:none; border-color:#111827; background:#ffffff;}
aside input[type=range] {width:100%; accent-color:#111827; cursor:pointer;}
aside hr {border:none; border-top:1px solid #e5e7eb; margin:18px 0 12px;}
.lado-acciones {margin-top:16px;}
.lado-pie {margin-top:auto; padding-top:14px;}
.boton {font:inherit; font-weight:600; font-size:13.5px; border-radius:8px; border:1px solid #d1d5db; background:#ffffff;
  color:#111827; padding:9px 14px; cursor:pointer; transition:background .15s, border-color .15s, color .15s;
  display:inline-flex; align-items:center; justify-content:center; gap:7px;}
.boton:hover {background:#f3f4f6; border-color:#9ca3af;}
.boton:disabled {opacity:.6; cursor:not-allowed;}
.boton.fuerte {background:#111827; border-color:#111827; color:#ffffff; width:100%;}
.boton.fuerte:hover {background:#1f2937; border-color:#1f2937;}
.boton.secundario {width:100%; background:#f9fafb; color:#374151;}
.boton.secundario:hover {background:#f3f4f6; color:#111827;}
.tarjeta {background:#ffffff; border:1px solid #e4e6ea; border-radius:14px; padding:18px 20px; animation:entrar .35s ease backwards;}
.veredicto {display:grid; grid-template-columns:minmax(0,1.55fr) minmax(280px,1fr); gap:20px; align-items:center;
  padding:20px 22px;}
.veredicto.bien {background:#f3fbf5; border-color:#bbf7d0; color:#052e16;}
.veredicto.medio {background:#fffbeb; border-color:#fde68a; color:#451a03;}
.veredicto.mal {background:#fef2f2; border-color:#fecaca; color:#450a0a;}
.veredicto-lado {display:flex; flex-direction:column; gap:10px;}
#accion:empty {display:none;}
.sello {display:inline-flex; align-items:center; width:fit-content; background:#15803d; color:#ffffff; border-radius:6px;
  padding:3px 9px; font-size:11px; font-weight:700; letter-spacing:.06em; text-transform:uppercase;}
.veredicto.medio .sello {background:#b45309;}
.veredicto.mal .sello {background:#b91c1c;}
.titular {display:flex; align-items:center; gap:9px; margin:8px 0 4px;}
.titular strong {font-family:'Mona Sans','Geist','Inter',sans-serif; font-size:clamp(21px,2vw,26px); font-weight:700;
  line-height:1.15; letter-spacing:-.02em;}
.detalle {font-size:14px; font-weight:500; line-height:1.45; opacity:.9;}
.cifras {display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px;}
.cifras div {background:#ffffff; border:1px solid rgba(17,24,39,.1); border-radius:10px; padding:10px 12px;
  font-size:11.5px; font-weight:600; color:#4b5563;}
.cifras b {display:block; margin-top:2px; font-family:'Mona Sans','Geist','Inter',sans-serif; font-size:18px;
  font-weight:700; color:#111827; font-variant-numeric:tabular-nums;}
.barra-plan {margin:16px 0 12px; display:flex; flex-wrap:wrap; gap:12px; align-items:center; justify-content:space-between;}
.barra-plan .etq {font-size:13px; font-weight:600; color:#4b5563;}
.comparar {display:flex; flex-wrap:wrap; gap:8px; align-items:center;}
.grupo-seg {display:inline-flex; flex-wrap:wrap; gap:4px; background:#e5e7eb; padding:4px; border-radius:10px;}
.grupo-seg .boton {border:none; background:transparent; color:#4b5563; padding:6px 13px; font-size:13px; border-radius:7px;}
.grupo-seg .boton:hover {color:#111827; background:rgba(255,255,255,.5);}
.grupo-seg .boton.activa {background:#ffffff; color:#111827; border:1px solid #d1d5db;}
.nota-ref {font-size:12.5px; font-weight:500; color:#6b7280;}
.indicadores {display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px;}
.kpi {transition:border-color .15s;}
.kpi:hover {border-color:#cbd5e1;}
.kpi .cab {display:flex; gap:10px; align-items:center;}
.kpi .ico-caja {width:34px; height:34px; border-radius:8px; background:#f3f4f6; color:#374151; border:1px solid #e5e7eb;
  display:inline-flex; align-items:center; justify-content:center; flex-shrink:0;}
.kpi .rotulo {color:#6b7280; font-size:12.5px; font-weight:600; line-height:1.28;}
.kpi .cifra {font-family:'Mona Sans','Geist','Inter',sans-serif; font-size:clamp(22px,2vw,28px); font-weight:700;
  letter-spacing:-.02em; white-space:nowrap; margin:10px 0 6px; font-variant-numeric:tabular-nums;}
.insignia {display:inline-block; border-radius:6px; padding:3px 8px; font-size:12px; font-weight:600; background:#f3f4f6; color:#4b5563;}
.insignia.bien {background:#ecfdf3; color:#15803d;}
.insignia.mal {background:#fef2f2; color:#b91c1c;}
.pestanas {display:flex; flex-wrap:wrap; gap:4px; border-bottom:1px solid #e4e6ea; margin:20px 0 16px; padding-bottom:0;}
.pestanas button {font:inherit; font-weight:600; font-size:13.5px; border:none; border-bottom:2px solid transparent;
  background:transparent; color:#6b7280; padding:10px 16px; cursor:pointer; margin-bottom:-1px;
  transition:color .15s, border-color .15s;}
.pestanas button:hover {color:#111827;}
.pestanas button.activa {color:#111827; border-bottom-color:#10a334;}
.vista {display:none;}
.vista.activa {display:block;}
.dos {display:grid; grid-template-columns:minmax(0,1.75fr) minmax(0,1fr); gap:14px; align-items:start;}
.mitades {display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px;}
.pila {display:flex; flex-direction:column; gap:14px;}
.nota {color:#6b7280; font-size:13px; font-weight:500; line-height:1.45;}
.alerta {background:#fffbeb; border:1px solid #fde68a; color:#78350f; border-radius:10px; padding:10px 14px;
  font-weight:600; font-size:13px; display:flex; align-items:center; gap:8px;}
.opcion {display:grid; grid-template-columns:minmax(0,1fr) 132px; gap:14px; align-items:center;}
.opcion .boton {width:100%;}
.tabla {overflow-x:auto;}
table.t {width:100%; border-collapse:collapse; font-size:13.5px; font-variant-numeric:tabular-nums;}
table.t th, table.t td {border-bottom:1px solid #eef0f3; padding:10px 8px; vertical-align:middle; text-align:left;}
table.t th {color:#6b7280; font-weight:600; font-size:12.5px;}
table.t td {font-weight:500; color:#1f2937;}
table.t .n {text-align:right; white-space:nowrap;}
table.t tr:last-child td {border-bottom:none;}
.etiqueta {display:inline-block; padding:3px 9px; border-radius:6px; font-size:12px; font-weight:600; white-space:nowrap;}
.etiqueta.ok {background:#ecfdf3; color:#15803d;}
.etiqueta.aviso {background:#fffbeb; color:#92400e;}
.etiqueta.neutro {background:#f3f4f6; color:#374151;}
table.t tr:hover td {background:#f9fafb;}
@media (max-width:980px) {
  .marco, .veredicto, .dos, .mitades {grid-template-columns:minmax(0,1fr);}
  aside {position:static; height:auto;}
  .indicadores {grid-template-columns:repeat(2,minmax(0,1fr));}
}
@media (prefers-reduced-motion:reduce) {.tarjeta {animation:none !important;}}
"""
