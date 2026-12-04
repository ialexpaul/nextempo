# Fuentes de datos (caso agro: arroz, La Libertad)

Fecha de descarga: 2026-12-03. Para repetir: `python data/descargar.py`.

## 1. Produccion de arroz cascara (BCRPData, serie PN01778AM)
- URL: https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN01778AM/json/2015-1/2026-11
- Cobertura: **nacional** (no La Libertad). Mensual, miles de toneladas.
- Periodo obtenido: ene-2015 a sep-2026 (141 meses, sin vacios).
- Columnas usadas: `periods.name` (mes) y `periods.values` -> `arroz_miles_t`.
- Archivo crudo: `data/raw/bcrp_PN01778AM_arroz_nacional.json`.

## 2. Clima (Open-Meteo, archivo historico)
- URL: https://archive-api.open-meteo.com/v1/archive?latitude=-7.25&longitude=-79.47&start_date=2015-01-01&end_date=2026-11-30&daily=precipitation_sum,temperature_2m_mean&timezone=America%2FLima
- Punto: valle Jequetepeque, La Libertad (-7.25, -79.47). Es reanalisis en grilla, no una estacion.
- Periodo: 2015-01-01 a 2026-11-30, diario, agregado a mensual.
- Columnas usadas: `precipitation_sum` (suma mensual, mm) y `temperature_2m_mean` (promedio mensual, C).
- Licencia: CC BY 4.0 (citar Open-Meteo).
- Archivo crudo: `data/raw/openmeteo_jequetepeque_diario.json`.

## 3. No disponibles por ahora
- **Arroz mensual de La Libertad.** No hallamos la serie en el catalogo de BCRPData. Las sintesis
  regionales del BCRP Trujillo (PDF) la publican, pero la descarga automatica devolvio una pagina HTML.
  Manual: https://www.bcrp.gob.pe/docs/Sucursales/Trujillo/2025/sintesis-la-libertad-06-2025.pdf
- **MIDAGRI, El Agro en Cifras.** gob.pe rechazo la lectura automatica (HTTP 418) y SIEA carga los
  archivos con JavaScript. Manual:
  https://siea.midagri.gob.pe/publicaciones/datos-y-estadisticas-agrarias/boletines-mensuales/agro-en-cifras

## 4. Produccion de papa (BCRPData, serie PN01777AM) - segundo caso
- URL: https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN01777AM/json/2015-1/2026-11
- Pagina: https://estadisticas.bcrp.gob.pe/estadisticas/series/mensuales/resultados/PN01777AM/html
- Cobertura: **nacional**. Mensual, miles de toneladas. Periodo: ene-2015 a sep-2026 (141 meses).
- Descargada en navegador el 2026-12-03 y guardada como CSV: `data/raw/bcrp_PN01777AM_papa_nacional.csv`
  (suma de control de ene-2015 a may-2026 verificada contra la API: 65309.71548).

## 5. Fuentes para el contexto de Caja Trujillo y La Libertad (solo lectura, no descargadas)
- BCRP Sucursal Trujillo, presentaciones mensuales (tabla "La Libertad: Produccion de principales
  productos agropecuarios", miles de toneladas): https://www.bcrp.gob.pe/docs/Sucursales/Trujillo/2025/presentacion-la-libertad-12-2025.pdf
- BCRP Sucursal Trujillo, sintesis mensuales: https://www.bcrp.gob.pe/docs/Sucursales/Trujillo/2025/sintesis-la-libertad-12-2025.pdf
- INEI, nota de prensa de arroz (La Libertad 40,0 % de la produccion nacional en mayo de 2024):
  https://www.gob.pe/es/institucion/inei/noticias/993795-paddy-rice-production-grew-7-0-at-national-level-and-three-departments-concentrated-71-7-during-may-of-2024
- Revista Economia, cartera de Caja Trujillo superior a S/ 3,000 millones, 212 mil clientes, 106 tiendas:
  https://www.revistaeconomia.com/?p=124640
- No existen datos publicos de clientes de Caja Trujillo; los clientes del demo son sinteticos.

## 6. Series para los perfiles base (BCRPData) - `python data/descargar_perfiles.py`
Salida en `data/processed/perfiles/`. Descarga pendiente de correr en una PC con internet (la verificacion de
existencia y del formato se hizo el 2026-12-03; el script esta probado solo con datos de ejemplo).
- Pesca, Chimbote: RD12926DM, desembarque de anchoveta en toneladas, abr-2003 a may-2026 (la API omite los meses
  sin dato, 186 de 278). https://estadisticas.bcrp.gob.pe/estadisticas/series/mensuales/resultados/RD12926DM/html
- Pesca, total nacional: RD12950DM, ene-2003 a ago-2026. https://estadisticas.bcrp.gob.pe/estadisticas/series/mensuales/resultados/RD12950DM/html
- Agroindustria, La Libertad (aproximacion): RD38347BM, exportaciones no tradicionales agropecuarias, millones US$ FOB,
  ene-2005 a dic-2022. https://estadisticas.bcrp.gob.pe/estadisticas/series/mensuales/resultados/RD38347BM/html
- La Libertad, total exportaciones: RD38357BM, 2005 a 2022 (referencia).
- Advertencia: los meses de veda aparecen como valores muy bajos o sin dato; no mezclar sin decidir como tratarlos.
- Calzado de El Porvenir: se usa la produccion nacional de calzado (BCRP PN02047AM, 2015-2025, en `series_perfiles.csv`);
  casi no tiene ciclo. No hay serie publica de **ventas** de calzado: las campanas (escolar, Dia de la Madre, Fiestas
  Patrias, Navidad) son un supuesto declarado en la ficha de la pantalla.
- Comercio/servicios de Trujillo: sin serie de ventas. Como referencia (no entra al calculo) se muestra el PBI comercial
  nacional (`pbi_comercio_nacional`, maximo en diciembre, minimo en enero).

## 8. Prueba del clima en el arroz (`python data/prueba_clima.py`)
Salida: `data/processed/prueba_clima.csv`. Se comparo el indice estacional solo contra el indice mas la temperatura
(rezagos de 2 a 4 meses), dejando un anio fuera cada vez. Correlacion maxima 0.14 con temperatura o lluvia; el error
medio (MAE) fue 44.1 solo con el indice y 43.8 a 44.5 con clima. Conclusion: el clima **no mejora** el pronostico y no
entra al modelo (se informa tal cual, como pidio el asesor).

## Indice estacional (`data/processed/indice_estacional.csv`)
Indice = valor del mes / promedio mensual del mismo anio. Anios completos 2015-2025 (11).
Se reporta media, mediana, desviacion y numero de anios.

Advertencias:
- El arroz es el patron **nacional**; usarlo para La Libertad es un supuesto provisional.
- Mide produccion (cosecha), no ingresos ni fechas de cobro del cliente.
- La precipitacion de la costa es muy baja, por lo que su indice es inestable; no usarlo solo.

## Datos de series mensuales
`data/processed/series_mensuales.csv`: anio, mes, arroz_miles_t, precipitacion_mm, temperatura_c.

## 7. Descarga de las series de perfiles (3 de diciembre)
`RD12926DM` (186 meses con dato, abr 2003 a may 2026), `RD12950DM` (284), `RD38347BM` (216, 2005-2022), `RD38357BM` (216, 2005-2022).
Se bajaron desde el navegador porque la terminal no tiene internet; los datos crudos compactos están en `data/raw/perfiles/` (ignorado por git)
y los CSV finales en `data/processed/perfiles/`. Para regenerarlos con internet: `python data/descargar_perfiles.py`.
Definición de perfiles y limitaciones: `data/PERFILES.md`.
