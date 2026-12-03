# NexTempo
Plan de pagos que sigue el ciclo economico del negocio (Cajathon 2026 · NEG-01).

## Arranque
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    pytest

## Modulos y responsables
| Modulo | Responsable |
|---|---|
| nextempo/finance.py, optimizer.py | Alex |
| nextempo/forecast.py, app/, api/ | Jhon |
| nextempo/synth.py, scenarios.py, tests/, data/ | Jheyson |

Contrato de datos: ver CONTRATO.md. Nadie cambia firmas sin avisar al grupo.
