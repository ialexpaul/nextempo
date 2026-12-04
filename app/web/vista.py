"""Arma el HTML de la pantalla a partir de los resultados de un caso."""
from __future__ import annotations

import html
import re
from datetime import date

import contexto
import graficos
from estilo import CSS, FIJA, VERDE, icono, logo_caja
from nextempo import casos_demo as cd, demo_arroz as d, perfiles

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
FIJO, BASE, ADVERSO, ESTRES = "cuota fija", "base (P50)", "adverso (choque)", "estres (P10)"
NOMBRES = {FIJO: "Cuota fija", "determinista": "Variable (solo base)", "robusto": "Variable robusto"}
CORTOS = {"CP-01": "CP-01 · Arrocero", "CP-02": "CP-02 · Farmacia",
          "CP-04": "CP-04 · Calzado", "CP-05": "CP-05 · Diciembre"}
TILDES = {"indice_simple": "índice estacional", "recuperacion": "recuperación", "maximo": "máximo",
          "maxima": "máxima", "minimo": "mínimo", "minima": "mínima", "combinacion": "combinación",
          "concentracion": "concentración", "disenado": "diseñado", "quedo": "quedó", "interes": "interés",
          "estres": "estrés", "periodos": "períodos", "periodo": "período", "excepcion": "excepción",
          "revision": "revisión", "perdida": "pérdida", "ahi": "ahí", "aqui": "aquí", "superaria": "superaría",
          "anio": "año", "campania": "campaña", "Viru": "Virú", "cevicheria": "cevichería", "mas ": "más ",
          "dias": "días", "segun": "según", "tambien": "también", "No esta ": "No está ", "no esta ": "no está "}


def pulir(texto: str) -> str:
    """Pone tildes a los textos que generan los modulos (escritos sin tildes)."""
    for a, b in TILDES.items():
        texto = re.sub(rf"(?<![\w]){re.escape(a)}(?![a-z])", b, texto)
    return texto[:1].upper() + texto[1:]


def e(texto) -> str:
    return html.escape(str(texto))


def soles(x) -> str:
    return f"S/ {float(x):,.2f}"


def corta(f: date) -> str:
    return f"{f.day} {MESES[f.month - 1]} {str(f.year)[2:]}"


def tabla(cabeceras, filas, numericas=()) -> str:
    def celda(tag, i, v):
        clase = ' class="n"' if i in numericas else ""
        return f"<{tag}{clase}>{e(v)}</{tag}>"

    th = "".join(celda("th", i, c) for i, c in enumerate(cabeceras))
    tr = "".join("<tr>" + "".join(celda("td", i, v) for i, v in enumerate(f)) + "</tr>" for f in filas)
    return f'<div class="tarjeta tabla"><table class="t"><tr>{th}</tr>{tr}</table></div>'


def _comparado(valor: float, referencia: float):
    dif = valor - referencia
    if abs(dif) < 0.005:
        return "Igual que la cuota fija", ""
    return f"S/ {abs(dif):,.2f} {'menos' if dif < 0 else 'más'} que la fija", "bien" if dif < 0 else "mal"


def _kpi(ico, rotulo, cifra, insignia, tono, i) -> str:
    return (f'<div class="tarjeta kpi" style="animation-delay:{i * .05:.2f}s"><div class="cab">'
            f'<span class="ico-caja">{icono(ico, 18)}</span>'
            f'<span class="rotulo">{rotulo}</span></div><div class="cifra">{cifra}</div>'
            f'<span class="insignia {tono}">{insignia}</span></div>')


def _boton_cambio(texto: str, opcion: dict, clase: str = "boton") -> str:
    return (f'<button class="{clase}" data-cuotas="{opcion["cuotas"]}" '
            f'data-fecha="{opcion["desembolso"].isoformat()}">{texto}</button>')


def panel(r: dict, comparar: str = "") -> str:
    """El contenido principal (todo menos el menu lateral)."""
    caso, prod, planes = r["caso"], r["prod"], r["planes"]
    codigo, texto = r["recomendacion"]
    original = cd.CASOS[r["cid"]]
    variables = [k for k in ("robusto", "determinista") if planes[k].viable and not r["conciliacion"][k]]
    recomendado = FIJO if codigo in ("fija", "no_viable") else codigo
    opciones = [FIJO] + variables
    principal = comparar if comparar in opciones else recomendado        # el plan de las tarjetas
    elegido = principal if principal in variables else (variables[0] if variables else None)   # el del grafico
    fija, t = planes[FIJO], r["tabla"]

    def metrica(plan, escenario, col):
        return float(t[(t["plan"] == plan) & (t["escenario"] == escenario)][col].iloc[0])

    # veredicto y accion principal
    cambiado = caso.cuotas != original.cuotas or caso.desembolso != original.desembolso
    tono, ico, titulo = {"robusto": ("bien", "visto", "Plan variable"), "fija": ("bien", "visto", "Cuota fija"),
                         "determinista": ("medio", "alerta", "Variable con observaciones"),
                         "no_viable": ("mal", "cruz", "No emitir cronograma")}[codigo]
    detalle = pulir(texto)
    if codigo == "no_viable":
        detalle = "Ninguna estructura probada cumple las reglas con esta solicitud."
        cifras = (("Déficit con cuota fija", f"S/ {metrica(FIJO, BASE, 'deficit'):,.0f}"), ("Planes variables", "Ninguno"))
    else:
        cifras = (("Cuota más baja", f"S/ {float(min(planes[recomendado].pagos)):,.0f}"),
                  ("Cuota más alta", f"S/ {float(max(planes[recomendado].pagos)):,.0f}"))
    cajas = "".join(f"<div>{a}<b>{b}</b></div>" for a, b in cifras)
    aviso = (f'<div class="alerta" style="margin-bottom:14px">{icono("alerta", 16)}'
             '<span>Plazo o fecha cambiados: requiere confirmación</span></div>' if cambiado else "")
    accion = (_boton_cambio("Probar la mejor alternativa &rarr;", r["palancas"][0], "boton fuerte")
              if r["palancas"] else "")
    if r.get("pendiente"):
        accion = '<button class="boton fuerte" disabled data-pendiente>Buscando alternativas...</button>'
    portada = (
        f'{aviso}<div class="tarjeta veredicto {tono}"><div>'
        f'<span class="sello">{"ALTO" if codigo == "no_viable" else "RECOMENDADO"}</span>'
        f'<div class="titular">{icono(ico, 22)}<strong>{titulo}</strong></div><div class="detalle">{e(detalle)}</div></div>'
        f'<div class="veredicto-lado"><div class="cifras">{cajas}</div><div id="accion">{accion}</div></div></div>')

    # de que plan son las cifras
    marca = "" if codigo == "no_viable" else " · recomendado"
    botones = "".join(f'<button class="boton{" activa" if k == principal else ""}" data-comparar="{k}">'
                      f'{NOMBRES[k]}{marca if k == recomendado else ""}</button>' for k in opciones)
    nota = '<span class="nota-ref">Solo de referencia: no se recomienda emitirla</span>' if codigo == "no_viable" else ""
    selector = (f'<div class="barra-plan"><span class="etq">Indicadores y cronograma para:</span>'
                f'<div class="comparar">{nota}<div class="grupo-seg">{botones}</div></div></div>')

    # indicadores
    base, adverso = metrica(principal, BASE, "deficit"), metrica(principal, ADVERSO, "deficit")
    costo = metrica(principal, BASE, "costo")
    caida = r["caida_soportada"].get(principal)
    datos = [
        ("billetera", "Déficit de caja<br>escenario base", soles(base), *_comparado(base, metrica(FIJO, BASE, "deficit"))),
        ("alerta", "Déficit de caja<br>choque adverso", soles(adverso),
         *_comparado(adverso, metrica(FIJO, ADVERSO, "deficit"))),
        ("monedas", f"Costo del crédito<br>TCEA {float(planes[principal].tcea):.2%}", soles(costo),
         *_comparado(costo, float(sum(fija.pagos) - prod.monto))),
        ("escudo", "Caída de ventas<br>que aguanta", "Ninguna" if caida is None else f"{caida:.1%}",
         "Ya hay déficit sin caída" if caida is None else "Sin caer en déficit", "mal" if caida is None else "bien"),
    ]
    indicadores = '<div class="indicadores">' + "".join(_kpi(*d, i) for i, d in enumerate(datos)) + "</div>"

    # resumen
    ejes = [f"{i}. {corta(f)}" for i, f in enumerate(r["fechas"], 1)]
    topes = [float(prod.factor_asesor) * max(float(u), 0) for u in r["escenarios"][BASE]]
    g_cuotas = graficos.cuotas("Cuota frente a la capacidad de pago", ejes, [float(x) for x in fija.pagos],
                               [float(x) for x in planes[elegido].pagos] if elegido else None,
                               NOMBRES.get(elegido), topes, f"Tope: {float(prod.factor_asesor):.0%} de la utilidad")
    series = [(NOMBRES[n], c, [metrica(n, s, "deficit") for s in (BASE, ADVERSO, ESTRES)])
              for n, c in [(FIJO, FIJA)] + ([(elegido, VERDE)] if elegido else [])]
    g_deficit = graficos.deficit("Déficit por escenario (menos es mejor)",
                                 ["Base", "Choque adverso", "Estrés (ventas bajas)"], series)
    dentro = sum(float(x) <= tp + 1e-9 for x, tp in zip(planes[principal].pagos, topes))
    g_anillo = graficos.anillo("Cuotas dentro del tope", dentro, len(topes),
                               f"{NOMBRES[principal]}: cuotas que el negocio puede pagar en el escenario base.")
    # los tres planes lado a lado
    filas = []
    for k, p in planes.items():
        nombre = NOMBRES[k] + (marca if k == recomendado else "")
        if not p.viable or r["conciliacion"][k]:
            filas.append([nombre, "No sale", "-", "-", "-", "-", "-"])
            continue
        pagados = [float(x) for x in p.pagos if x > 0]
        rango = (f"{len(pagados)} de S/ {pagados[0]:,.0f}" if k == FIJO
                 else f"{len(pagados)}, de S/ {min(pagados):,.0f} a {max(pagados):,.0f}")
        aguanta = r["caida_soportada"][k]
        filas.append([nombre, rango, soles(sum(p.pagos) - prod.monto)]
                     + [soles(metrica(k, s, "deficit")) for s in (BASE, ADVERSO, ESTRES)]
                     + ["Nada" if aguanta is None else f"{aguanta:.1%}"])
    lado = tabla(["Plan", "Cuotas que se pagan", "Costo", "Falta: base", "Falta: adverso", "Falta: estrés",
                  "Caída de ventas que aguanta"], filas, numericas=(2, 3, 4, 5, 6))
    resumen = f'{lado}<div class="dos"><div>{g_cuotas}</div><div class="pila"><div>{g_deficit}</div><div>{g_anillo}</div></div></div>'

    # como se calcula cada cuota
    cli = caso.cliente
    familia = cli.carga_familiar * d.GASTO_POR_PERSONA
    cuotas = (f'<div class="tarjeta nota"><b>Cómo se calcula:</b> utilidad = ventas estimadas − costos del negocio '
              f'({soles(cli.costos_ref)}) − gasto familiar ({soles(familia)}) − otras deudas ({soles(cli.deudas_mensuales)}). '
              f'Tope = {float(prod.factor_asesor):.0%} de la utilidad. Plan mostrado: <b>{NOMBRES[principal]}</b>.</div>')
    cuotas += tabla(["N.º", "Fecha", "Ventas estimadas", "Utilidad base", "Tope", "Cuota", "Motivo"],
                    [[m.n, corta(date.fromisoformat(m.fecha)), soles(v), soles(m.utilidad), soles(m.tope), soles(m.cuota),
                      pulir(m.motivo)] for m, v in zip(r["motivos"][principal].itertuples(), r["ingresos"].p50)],
                    numericas=(2, 3, 4, 5))
    cuotas += "".join(f'<div class="alerta">{icono("alerta", 16)}<span>{e(pulir(a[7:]))}</span></div>'
                      for a in planes[principal].restricciones_activas if a.startswith("Aviso: "))

    # alternativas
    partes = []
    bloqueos = [(NOMBRES[k], pulir(p.diagnostico)) for k, p in planes.items() if not p.viable]
    if bloqueos:
        partes.append(tabla(["Plan que no salió", "Qué lo bloquea"], bloqueos))
    if r["montos_maximos"]:
        partes.append(tabla(["Bajar el monto, con la misma fecha y plazo", "Máximo posible"],
                            [(NOMBRES[k], soles(v) if v else "Ningún monto") for k, v in r["montos_maximos"].items()],
                            numericas=(1,)))
    for o in r["palancas"][:3]:
        pagos = " · ".join(f"{p:,.0f}" for p in o["pagos"])
        avisos = pulir("; ".join(o["avisos"]) or "sin observaciones")
        partes.append(f'<div class="tarjeta opcion"><div><b>{NOMBRES[o["plan"]]}</b> — desembolso {corta(o["desembolso"])}, '
                      f'{o["cuotas"]} cuotas, costo {soles(o["costo"])}<div class="nota">Cuotas en soles: {pagos}<br>'
                      f'{e(avisos)}</div></div>{_boton_cambio("Probar", o)}</div>')
    if r.get("pendiente"):
        partes.append('<div class="tarjeta nota">Buscando otras fechas, plazos y montos...</div>')
    if not partes:
        partes.append('<div class="tarjeta nota">La solicitud tiene plan: no hace falta buscar alternativas.</div>')

    # ventas y ciclo
    ing = r["ingresos"]
    anual = perfiles.perfil_mensual(caso.perfil)
    ventas = ('<div class="mitades"><div>'
              + graficos.banda("Ventas estimadas durante el crédito", [corta(f) for f in r["fechas"]],
                               [float(x) for x in ing.p10], [float(x) for x in ing.p50], [float(x) for x in ing.p90],
                               "Esperado (P50)")
              + "</div><div>"
              + graficos.banda("Ciclo del sector (1.0 = promedio)", MESES, anual.p10, anual.p50, anual.p90,
                               "Mes típico (P50)", moneda=False)
              + f'</div></div><div class="tarjeta nota">{e(pulir(perfiles.explicar(caso.perfil, r["fechas"][0].month)))}</div>'
              + contexto.ficha(caso.perfil))

    metodo = tabla(["Tema", "Cómo se trata"], [
        ("Ciclo de ingresos", "Se estima con series públicas del sector; no son las ventas de cada negocio."),
        ("Reglas del crédito", "El plan se fija antes del desembolso y lo impago no se capitaliza."),
        ("Escenarios", "Base, choque adverso (cobro atrasado y sobrecosto) y estrés con ventas bajas (P10)."),
        ("Datos", "Clientes sintéticos. No usa datos de clientes de Caja Trujillo ni se conecta a sus sistemas."),
        ("Pendiente", "Calibrar con cartera real en una fase piloto."),
    ])

    vistas = [("resumen", "Resumen", resumen), ("cuotas", "Cuotas", cuotas), ("alternativas", "Alternativas", "".join(partes)),
              ("ventas", "Ventas y ciclo", ventas), ("metodo", "Método", metodo)]
    pestanas = '<div class="pestanas">' + "".join(f'<button data-vista="{k}">{n}</button>' for k, n, _ in vistas) + "</div>"
    cuerpo = "".join(f'<div class="vista" id="v-{k}"><div class="pila">{c}</div></div>' for k, _, c in vistas)
    return portada + selector + indicadores + pestanas + cuerpo


JS = """
const $ = s => document.querySelector(s), principal = $('main'), aviso = $('.aviso-carga');
const campos = ['cid', 'monto', 'cuotas', 'fecha', 'factor'];
let vista = 'resumen', comparar = '', control = null;

function mostrar(v) {
  vista = v;
  document.querySelectorAll('.vista').forEach(x => x.classList.toggle('activa', x.id === 'v-' + v));
  document.querySelectorAll('[data-vista]').forEach(x => x.classList.toggle('activa', x.dataset.vista === v));
}
function fechaEn(valor) {
  const lista = $('#fecha');
  if (![...lista.options].some(o => o.value === valor)) lista.add(new Option(valor, valor));
  lista.value = valor;
}
function iniciar() {
  const c = CASOS[$('#cid').value];
  $('#monto').value = c.monto; $('#cuotas').value = c.cuotas; $('#factor').value = c.factor; fechaEn(c.fecha);
  comparar = '';
}
async function pedir(q, signal) {
  const r = await fetch('/panel?' + q, {signal});
  const texto = await r.text();
  if (!r.ok) throw new Error(texto);
  return texto;
}
// las alternativas tardan mas: llegan despues y solo cambian su parte de la pantalla
async function completar(q, signal) {
  const nuevo = new DOMParser().parseFromString(await pedir(q, signal), 'text/html');
  ['accion', 'v-alternativas'].forEach(id => document.getElementById(id).innerHTML = nuevo.getElementById(id).innerHTML);
}
async function cargar() {
  $('#valor').textContent = Number($('#factor').value).toFixed(2);
  const n = Number($('#cuotas').value);
  $('#plazo').textContent = `${n} cuotas = ${n * 30} días, unos ${n} meses`;
  if (control) control.abort();
  control = new AbortController();
  const q = new URLSearchParams(campos.map(k => [k, $('#' + k).value]));
  q.set('comparar', comparar);
  principal.classList.add('cargando'); aviso.classList.add('ver'); aviso.textContent = 'Calculando...';
  try {
    const texto = await pedir(q + '&rapido=1', control.signal);
    principal.innerHTML = texto; mostrar(vista);
    principal.classList.remove('cargando'); aviso.classList.remove('ver');
    if (principal.querySelector('[data-pendiente]')) await completar(q, control.signal);
  } catch (error) {
    if (error.name === 'AbortError') return;
    principal.classList.remove('cargando');
    aviso.textContent = 'No se pudo calcular. Revisa que la ventana de NexTempo siga abierta.';
  }
}
$('#cid').addEventListener('change', () => { iniciar(); cargar(); });
['monto', 'cuotas', 'fecha', 'factor'].forEach(k => $('#' + k).addEventListener('change', cargar));
$('#factor').addEventListener('input', () => $('#valor').textContent = Number($('#factor').value).toFixed(2));
$('#restablecer').addEventListener('click', () => { iniciar(); cargar(); });
principal.addEventListener('click', ev => {
  const b = ev.target.closest('button');
  if (!b) return;
  if (b.dataset.vista) mostrar(b.dataset.vista);
  else if (b.dataset.comparar) { comparar = b.dataset.comparar; cargar(); }
  else if (b.dataset.cuotas) { $('#cuotas').value = b.dataset.cuotas; fechaEn(b.dataset.fecha); comparar = ''; vista = 'resumen'; cargar(); }
});
iniciar(); cargar();
// las tipografias se piden al final: si internet esta lento, la pagina no se queda cargando
window.addEventListener('load', () => document.head.append(Object.assign(document.createElement('link'), {rel: 'stylesheet',
  href: 'https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Inter:wght@400;500;600;700&family=Mona+Sans:wght@500;600;700;800&family=Urbanist:wght@500;600;700&display=swap'})));
"""


def pagina(casos_json: str) -> str:
    """La pagina completa: menu lateral y el hueco donde se carga cada resultado."""
    opciones = "".join(f'<option value="{k}">{e(CORTOS[k])}</option>' for k in cd.CASOS)
    fechas = sorted({c.desembolso for c in cd.CASOS.values()} | {date(2027, m, 1) for m in range(1, 8)})
    lista = "".join(f'<option value="{f.isoformat()}">{corta(f)}</option>' for f in fechas)
    return (
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1"><title>NexTempo</title>'
        '<link rel="icon" href="data:,">'
        f'<style>{CSS}</style></head><body><div class="aviso-carga"></div><div class="marco"><aside>'
        f'<div class="logo">{logo_caja()}'
        '<div class="marca-sub"><b>NexTempo</b><span>NEXTECH</span></div></div><hr>'
        f'<label for="cid">{icono("maletin", 14)}<span>Caso</span></label><select id="cid">{opciones}</select>'
        f'<label for="monto">{icono("monedas", 14)}<span>Monto del crédito</span></label>'
        '<div class="campo-prefijo"><span class="simbolo">S/</span>'
        '<input id="monto" type="number" min="250" max="20000" step="250"></div>'
        f'<label for="cuotas">{icono("reloj", 14)}<span>Número de cuotas (cada 30 días)</span></label>'
        '<input id="cuotas" type="number" min="3" max="14">'
        '<div class="nota" id="plazo"></div>'
        f'<label for="fecha">{icono("calendario", 14)}<span>Fecha de desembolso</span></label>'
        f'<select id="fecha">{lista}</select>'
        f'<label for="factor">{icono("tope", 14)}<span>Cuota máxima sobre utilidad</span>'
        '<span class="badge-val" id="valor"></span></label>'
        '<input id="factor" type="range" min="0.30" max="0.65" step="0.01">'
        f'<div class="lado-acciones"><button class="boton secundario" id="restablecer">{icono("reiniciar", 15)}Restablecer solicitud</button></div>'
        '<div class="lado-pie"><hr><div class="nota">Clientes sintéticos y series públicas. La decisión la toman el asesor y el Comité.</div></div>'
        '</aside><main></main></div>'
        f"<script>const CASOS = {casos_json};{JS}</script></body></html>")
