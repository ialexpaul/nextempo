# Modelo del ciclo economico (NexTempo)

## Que hace
Estima, por perfil (zona + sector + actividad), cuanto sube o baja el ingreso cada mes respecto de su
promedio, con tres niveles: P10 (adverso), P50 (base) y P90. Se combina con el nivel de ingreso del
cliente y entrega **ingresos** por cuota. La utilidad neta resta costos, familia y deudas.

## Perfiles
| Perfil | Zona | Sector | Actividad | Serie (BCRP) | Modelo usado | Peso del sector (supuesto) |
|---|---|---|---|---|---|---|
| P1 | Jequetepeque | Arroz | Agricultor | PN01778AM, nacional, 2015-2025 | Indice estacional simple | 100 % |
| P2 | Chimbote | Pesca | Restaurante / cevicheria | RD12926DM, puerto, 2004-2025 | Indice estacional simple | 40 % |
| P3 | Viru y Chao | Agroindustria | Comercio | RD38347BM, departamento, hasta 2022 | Indice estacional simple | 50 % |
| P4 | El Porvenir | Calzado | Taller | PN02047AM, nacional, 2015-2025 | Random Forest, profundidad 2 | 100 % |
| P5 | Trujillo | Agroindustria | Farmacia | Misma que P3 | Indice estacional simple | 20 % |

## Como se evaluo
- Particion cronologica: 80 % de los anios para entrenar, 20 % para probar.
- Candidatos: indice estacional simple, LightGBM por cuantiles y Random Forest cuantilico (5 profundidades).
- La eleccion se hace con una validacion dentro del entrenamiento; la prueba no se usa para elegir.
- Indicador: pinball medio de P10, P50 y P90 (menor es mejor).

## Resultados en la prueba
| Perfil | Prueba | Indice simple | Elegido en validacion | Cobertura P10-P90 del indice (ideal 80 %) |
|---|---|---|---|---|
| P1 Arroz | 2024-2025 | 0.0640 | Random Forest 6: 0.0654 (empate) | 54 % |
| P2 Pesca | 2022-2025 | 0.2255 | Indice simple | 85 % |
| P3 Agroindustria | 2020-2022 | 0.0807 | Indice simple (Random Forest 4 dio 0.0589 en prueba) | 53 % |
| P4 Calzado | 2024-2025 | 0.0303 | Random Forest 2: 0.0226 | 96 % |

En arroz, con origen movil 2019-2025, el MAPE fue 15.4 % para el indice y 18.5 % para LightGBM.

Decision: se usa el modelo mas simple salvo que otro gane en validacion y en prueba. En P1 el
Random Forest elegido quedo practicamente igual que el indice; en P4 si mejoro.

En calzado el modelo ganador es casi plano (0.96 a 1.01 veces el promedio): la serie nacional no
muestra un ciclo marcado, asi que el plan de ese perfil depende del flujo propio del cliente.

## Explicabilidad
- Cada mes se explica con su fase (cima, valle, recuperacion, descenso), la banda y la fuente
  (`perfiles.explicar`).
- SHAP (`data/processed/shap_arroz.csv`) explica el modelo LightGBM del arroz, que es el comparado,
  no el que genera el plan.

## Limites
- No hay ventas de los negocios: el peso del sector en cada actividad es un supuesto ajustable.
- No se midio correlacion entre el sector y la actividad.
- Series de arroz y calzado nacionales; agroindustria departamental y solo hasta 2022.
- Miden produccion, desembarque o exportaciones, no cobros del cliente.
- En pesca el error es alto: los meses sin desembarque se toman como cero y faltan vedas y temperatura del mar.
- Muestras de prueba cortas (24 a 48 meses). En P1 y P3 las bandas quedan angostas: usar ademas un choque adverso.
- Calibracion con cartera real: fase piloto.

## Uso
```python
from nextempo import perfiles
perfiles.pronosticar("P1", nivel_base=2375, fechas=fechas_de_pago)  # Pronostico(p10, p50, p90)
perfiles.explicar("P1", 6)
```
