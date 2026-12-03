# NexTempo
**Plan de pagos que sigue el ciclo economico del negocio.**
Cajathon 2026 · Desafio NEG-01 (area de Negocios) · Equipo NEXTECH

## El problema
Muchos microempresarios viables pagan la misma cuota todos los meses aunque sus ingresos suben y bajan
(cosechas, campanias, vedas, clima). En los valles la cuota consume su caja y aparece el atraso.

## La propuesta
Antes del desembolso, NexTempo estima el ciclo del negocio, propone un plan de pagos que lo sigue y lo
compara con la cuota fija en escenarios base y adversos. **La decision la toman el asesor y el Comite.**

## Estado al 3 de diciembre de 2026
| Componente | Estado |
|---|---|
| Datos publicos, descarga y limpieza | Hecho |
| Modelo del ciclo y comparacion de algoritmos | Hecho |
| 5 perfiles (zona + sector + actividad) | Hecho, con distinto nivel de evidencia |
| Motor financiero (Decimal, base 360, TCEA, prelacion, conciliacion) | Hecho |
| Cuota fija contra plan variable, caso arroz | Hecho, con datos de cliente sinteticos |
| Optimizador (MILP) | Parcial: aun no permite pendientes en el valle |
| Plan robusto (base y adverso) | **No viable** en el caso de ejemplo |
| Pantalla (Streamlit) | Pendiente |
| API (FastAPI) | Pendiente |

## Como ejecutarlo
Requiere Python 3.10 o superior.

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python -m pytest                    # pruebas
    python -m nextempo.perfiles         # 5 perfiles: modelos, ciclo mensual y explicacion
    python -m nextempo.demo_arroz       # caso arroz contra cuota fija
    python -m nextempo.comparar         # comparacion de modelos en arroz y pesca

Los datos ya estan en `data/processed/`; no se necesita internet para ejecutar lo anterior.

## Caso principal: agricultor de arroz, Jequetepeque
Credito de S/ 3,000, 4 cuotas de 30 dias, TEA 26.82 %, factor Cuota/Utilidad 55 %, desembolso en marzo 2027.

**Supuestos (cliente sintetico):** ventas S/ 2,375 y costos S/ 1,300 al mes; 4 personas a S/ 150;
seguro 0.55 % anual; escenario adverso con cobro atrasado de S/ 300 y sobrecosto de S/ 100.

| Cuota fija de S/ 788.75 | Deficit | Cuotas sobre el tope |
|---|---|---|
| Base | S/ 412.51 | 2 de 4 |
| Adverso | S/ 812.51 | 2 de 4 |
| Estres (P10) | S/ 1,554.08 | 3 de 4 |

| Monto maximo viable en el escenario base | |
|---|---|
| Cuota fija | S/ 750 |
| Plan variable (determinista) | S/ 2,500 |

Ese plan variable **no resiste el escenario adverso**, concentra mas del 40 % del capital en una cuota y
puede costar hasta 15 % mas que la cuota fija. Con S/ 3,000 no se encontro un plan variable viable.

## Perfiles y modelos
| Perfil | Zona y sector | Actividad | Modelo usado | Pinball en prueba (menor es mejor) |
|---|---|---|---|---|
| P1 | Jequetepeque, arroz | Agricultor | Indice estacional | 0.0640 |
| P2 | Chimbote, pesca | Restaurante / cevicheria | Indice estacional | 0.2255 (error alto) |
| P3 | Viru y Chao, agroindustria | Comercio | Indice estacional | 0.0807 (datos hasta 2022) |
| P4 | El Porvenir, calzado | Taller | Random Forest | 0.0226 (ciclo casi plano) |
| P5 | Trujillo, agroindustria | Farmacia | Reutiliza P3 | sin evaluacion propia |

- Se comparan indice estacional simple, LightGBM por cuantiles y Random Forest cuantilico.
- Particion cronologica 80/20; el modelo se elige con una validacion dentro del entrenamiento.
- En arroz, prediciendo cada anio de 2019 a 2025 solo con anios anteriores, el MAPE fue 15.4 % con el
  indice y 18.5 % con LightGBM. La banda P10-P90 cubrio 68 % (objetivo 80 %).
- Detalle en [data/MODELO.md](data/MODELO.md).

## Fuentes
BCRPData (arroz, anchoveta, exportaciones de La Libertad, calzado) y Open-Meteo (clima, CC BY 4.0).
Enlaces, periodos y columnas en [data/FUENTES.md](data/FUENTES.md); perfiles en [data/PERFILES.md](data/PERFILES.md).

## Limites
- No se usan datos de clientes de Caja Trujillo ni hay conexion a sus sistemas.
- Las series muestran el ciclo del sector, no las ventas de cada negocio. El peso del sector en cada
  actividad es un supuesto que ajusta el asesor; **no se midio correlacion**.
- Arroz y calzado son series nacionales.
- La calibracion con cartera real corresponde a una fase piloto.

## Reglas financieras
TEA unica en base 360; orden de pago: pendientes, seguros, interes y capital; lo impago no se
capitaliza; el plan se fija antes del desembolso. Ver [CONTRATO.md](CONTRATO.md).

## Estructura
| Ruta | Contenido |
|---|---|
| `nextempo/forecast.py`, `comparar.py`, `perfiles.py` | Modelo del ciclo |
| `nextempo/finance.py`, `optimizer.py` | Motor financiero y optimizador |
| `nextempo/scenarios.py`, `casos.py`, `demo_arroz.py` | Escenarios y casos |
| `data/` | Descarga, series, modelos y documentacion |
| `tests/` | Pruebas automaticas |
| `app/`, `api/` | Pantalla y API (pendientes) |

## Equipo y responsabilidades
| Integrante | Responsabilidad |
|---|---|
| Jheyson Rodriguez | Modelo del ciclo, datos, perfiles y documentacion |
| Alex Silvestre | Motor financiero y optimizador |
| Jhon Villanueva (coordinador) | Pantalla, presentacion y coordinacion |

Trabajamos con ramas `persona/tarea` y pull request hacia `main`; antes de subir se ejecuta `python -m pytest`.
