# Perfiles base de NexTempo (3 de diciembre de 2026)

Definición del asesor de negocios (reunión presencial): un perfil tiene **mínimo tres variables**:
**zona** (hasta distrito) + **sector principal de la zona** + **actividad del negocio**.
Se puede añadir antigüedad, ingresos, número de locales. **Un modelo por perfil.**
Se prueban varios modelos con el **mismo indicador**, 80 % entrenamiento / 20 % prueba, y se elige el más confiable.
Si no hay correlación, se informa tal cual.

| # | Zona | Sector principal de la zona | Actividad del negocio | Serie del sector | Estado |
|---|------|-----------------------------|-----------------------|------------------|--------|
| P1 | Jequetepeque (Pacasmayo-Chepén), La Libertad | Agricultura: arroz | Agricultor de arroz (CP-01) | `PN01778AM` BCRP, arroz cáscara | Modelo hecho (`perfiles.py`) |
| P2 | Chimbote (Santa), Áncash | Pesca de anchoveta | Restaurante / cevichería | `RD12926DM` → `processed/perfiles/pesca_anchoveta_chimbote.csv` | Modelo hecho (`perfiles.py`); datos del sector |
| P3 | Virú y Chao, La Libertad | Agroindustria | Comercio local (bodega, tienda) | `RD38347BM` → `agroindustria_lalibertad_exportaciones.csv` (departamento, hasta 2022) | Modelo hecho (`perfiles.py`); datos del sector |
| P4 | El Porvenir (Trujillo) | Calzado | Taller o fabricante de calzado | Índice nacional de producción `PN02047AM` | Modelo hecho; ciclo casi plano |
| P5 | Trujillo (distrito) | Agroindustria (según el ejemplo del asesor) | Farmacia (ejemplo "Farmatrux") | Misma serie de P3 | Reutiliza el modelo de P3 |

## Limitación que hay que decir en voz alta
No hay serie pública mensual de ventas de farmacias, restaurantes o bodegas por distrito. Con datos públicos se puede
modelar el **ciclo del sector** (pesca, agroindustria, arroz). La **transmisión** del sector a la actividad del negocio
(retraso y proporción) queda como parámetro que sale de la evaluación del asesor sobre el cliente, no de una serie histórica.
El asesor pidió exactamente reportar si no hay correlación.

## Series descargadas el 3 de diciembre (BCRPData)
Se bajaron con el navegador y se verificó que la suma de los valores coincide con la respuesta de la API.
Archivos en `data/processed/perfiles/` (columnas: fecha, valor, observado, unidad, codigo_bcrp).
Los meses sin dato quedan vacíos con observado=0 (en pesca son vedas o meses sin desembarque); no se rellenan con ceros.
