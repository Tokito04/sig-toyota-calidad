# ADR 0010 — Supervivencia vehicular condicional
Fecha: 2026-11-26.
Estado: metodología aceptada por E3; conformidad de P1 comunicada por E3 mediante correo, no inspeccionado independientemente. Despliegue analítico pendiente.

## Decisión
Usar EPA-420-R-20-023, apéndice C tabla C-1 p.171, como referencia central genérica. Producto de tasas anuales desde edad 0 hasta edad nominal a. Fuente: https://www.epa.gov/sites/default/files/2020-11/documents/420r20023.pdf .
Usar DOE Vehicle Technologies Office Analysis Program 2021 Annual Progress Report, p.8 tablas I.1.1–I.1.2, como sensibilidad logística 1/(1+exp(beta*(a-t0))). Fuente: https://www.energy.gov/sites/default/files/2022-10/VTO_2021_APR_ANALYSIS_REPORT_FINAL_compliant.pdf .
Los 14 coeficientes EPA y cinco pares DOE se contrastaron con texto de las publicaciones el 26/11/2026. No se obtuvo verificación visual del PDF DOE. Los hashes del registro identifican la versión local, no autentican publicaciones externas.
Central EPA; inferior/superior mínimo/máximo de EPA y alternativas DOE de clase y, si existe, propulsión. No son intervalos probabilísticos ni límites garantizados. PC aproxima automóvil, MP aproxima light truck/SUV (clasificaciones diferentes; ver https://static.nhtsa.gov/odi/ewr/Documents/EWRVehicleCompendium.pdf). EPA usa registros 1977–2002; DOE tiene confusión por composición y menor historial de electrificados. No interpretar como efectos causales de propulsión.

## Restricciones
Edad nominal = año calendario del reporte menos año-modelo; no edad desde matriculación. Rango 0–6; no extrapolar. Escenarios combinados desde 2022-Q4 por disponibilidad de ambas fuentes. Reportes históricos retrospectivos pueden contener revisiones; no se garantiza backtesting point-in-time. Trimestres parciales usan aproximación anual nominal, no exposición trimestral; tasas de quejas usan solo Q4. Producción acumulada no es matriculación. Factor de entrada a circulación y equivalencia E2/EWR desconocidos: active_fleet_estimate y tasa de parque activo NULL. No sumar entre trimestres. No modificar fact_parque ni C1/C2/C3, v3/v4 o 004. No atribuir quejas a propulsiones.
## Implementación
005 opt-in; registro SHA-256 y 56 parámetros; carga transaccional, replay, activación explícita. Vistas complementarias; sin Gold definitivo. El CLI bloquea la BD de pruebas y, temporalmente, cualquier dato en las cuatro tablas de hechos/parámetros no observados; revisar esta última política antes de incorporar datos legítimos.
## Evidencia y aprobación
E3 reportó 8 pruebas nuevas aprobadas (106 acumuladas históricas) y aprobó la metodología. E3 comunicó conformidad de P1 el 26/11/2026. No se dispone del correo, XML de pruebas ni SHA exacto ejecutado. La aprobación no demuestra validez empírica del parque. CI/Compose actualizados; ejecución del código revisado pendiente. Sin fusión.
