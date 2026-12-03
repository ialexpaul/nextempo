"""Pantalla NexTempo: cuota fija contra plan variable, caso arroz.

Ejecutar desde la raiz del repo:  python -m streamlit run app/app.py
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import streamlit as st
import plotly.graph_objects as go

from nextempo import demo_arroz as d, forecast as fc, perfiles
from nextempo.optimizer import construir_plan, plan_fijo, Opciones
from nextempo.scenarios import evaluar

st.set_page_config(page_title="NexTempo", layout="wide")


@st.cache_data
def cargar_datos():
    return fc.cargar()


def calcular(desembolso: date, factor: float, monto: int):
    r = d.correr(desembolso, cargar_datos())
    prod = replace(r["prod"], factor_asesor=D(str(factor)), monto=D(monto))
    r["prod"] = prod
    base = [float(x) for x in r["escenarios"]["base (P50)"]]
    adverso = [float(x) for x in r["escenarios"]["adverso (choque)"]]
    n = len(base)
    r["planes"]["cuota fija"] = plan_fijo(prod, desembolso, n)
    r["planes"]["determinista"] = construir_plan(prod, desembolso, n, base, op=Opciones("determinista"))
    r["planes"]["robusto"] = construir_plan(prod, desembolso, n, base, adverso, Opciones("robusto"))
    return r


st.title("NexTempo: plan de pagos que sigue el ciclo del negocio")
st.caption("Caso arroz, cliente sintetico. Decision final del asesor y del Comite.")

with st.sidebar:
    st.header("Parametros")
    monto = st.number_input("Monto del credito (S/)", min_value=250, max_value=6000, value=3000, step=250)
    factor = st.slider("Factor Cuota / Utilidad del asesor", min_value=0.30, max_value=0.65,
                       value=0.55, step=0.01, format="%.2f",
                       help="Tope normativo: 65 %. Cuota maxima = factor x utilidad neta disponible.")
    fecha = st.selectbox("Desembolso", list(d.DESEMBOLSOS.keys()))

r = calcular(d.DESEMBOLSOS[fecha], factor, monto)
prod = r["prod"]
ing = r["ingresos"]
fechas = r["fechas"]

st.subheader("1. Ciclo de ingresos por cuota (P10 / P50 / P90)")
fig = go.Figure()
etiquetas = [f.isoformat() for f in fechas]
fig.add_trace(go.Scatter(x=etiquetas, y=[float(x) for x in ing.p90], name="P90",
                         line=dict(color="#7fb3d5", dash="dot")))
fig.add_trace(go.Scatter(x=etiquetas, y=[float(x) for x in ing.p50], name="P50 (base)",
                         line=dict(color="#1f618d", width=3)))
fig.add_trace(go.Scatter(x=etiquetas, y=[float(x) for x in ing.p10], name="P10 (estres)",
                         line=dict(color="#aed6f1", dash="dot"), fill="tonexty",
                         fillcolor="rgba(127,179,213,0.15)"))
fig.update_layout(yaxis_title="Ingresos por periodo (S/)", xaxis_title="Fecha de pago",
                  height=380, margin=dict(t=20))
st.plotly_chart(fig, width="stretch")

st.subheader("2. Comparacion de planes")
st.caption(f"Monto S/ {monto:,} · tope de cuota {float(prod.factor_asesor):.0%} de la utilidad neta "
           f"· TEA {float(prod.tea):.2%}")
st.dataframe(d.tabla_planes(r).rename(columns={"viable": "plan generado"}), width="stretch", hide_index=True)

st.markdown("**Viabilidad por plan**")
base = [float(x) for x in r["escenarios"]["base (P50)"]]
for nombre, plan in r["planes"].items():
    if not plan.viable:
        st.error(f"{nombre}: NO VIABLE. {plan.diagnostico}")
    elif nombre == "cuota fija":
        cuotas_sobre = evaluar(prod, plan, base)["cuotas_sobre_tope"]
        if cuotas_sobre:
            st.error(f"cuota fija: NO VIABLE en base. Supera el tope en {cuotas_sobre:.0f} de {len(plan.pagos)} cuotas.")
        else:
            st.warning("cuota fija: viable solo sobre base; no se verifica el adverso.")
    elif nombre == "robusto":
        st.success(f"robusto: viable en base y adverso. Concentracion maxima {float(plan.concentracion_max):.1%}.")
    else:
        st.warning(f"{nombre}: viable solo sobre base; no se verifica el adverso. "
                   f"Concentracion maxima {float(plan.concentracion_max):.1%}.")

st.subheader("3. Cronogramas")
for nombre, plan in r["planes"].items():
    if plan.viable:
        st.markdown(f"**{nombre}**")
        st.dataframe(d.detalle(r, plan), width="stretch", hide_index=True)

st.subheader("4. Explicacion para el comite")
ciclo = perfiles.perfil_mensual("P1")
st.line_chart(ciclo.set_index("mes")[["p10", "p50", "p90"]])
st.info(perfiles.explicar("P1", 6))
