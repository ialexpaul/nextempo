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

from nextempo import demo_arroz as d, forecast as fc
from nextempo.optimizer import construir_plan, Opciones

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
