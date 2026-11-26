# E3: EWR producción — 26/11/2026
## Fuentes y alcance
- https://www.nhtsa.gov/vehicle-manufacturers/early-warning-reporting : requisitos, calendario y sección Data Search.
- https://www.law.cornell.edu/cfr/text/49/579.21 y https://www.govinfo.gov/content/pkg/CFR-2024-title49-vol7/xhtml/CFR-2024-title49-vol7-part579.html : producción acumulada del año-modelo actual o total del año-modelo finalizado. No sumar snapshots trimestrales.
- https://www.nhtsa.gov/early-warning-reporting/ewr-frequently-asked-questions : producción de vehículos ligeros pública trimestralmente.
- https://catalog.data.gov/dataset/nhtsas-office-of-defects-investigation-odi-early-warning-reporting-ewr : catálogo actualizado 03/09/2026; enlace histórico https://www-odi.nhtsa.dot.gov/ewr/qb/index.cfm devolvió 502 en consulta. Catálogo no es un archivo tabular verificado.
- https://data.transportation.gov/d/t36j-z9s8 : ficha DOT. No se confirmó descarga masiva.
- https://apis.io/apis/us-dot/us-dot-ewr-api/ : esquema secundario OpenAPI, GET /ewr/productions con year,quarter,reportCategory=L, wrappers results/meta, make/model/modelYear/typeCode/platform/fuelPropulsionSystem/totalProduction; bases contradictorias entre catálogos. Se intentó https://api.nhtsa.gov/ewr/productions?year=2025&quarter=4&reportCategory=L sin obtener respuesta verificable; adaptador experimental, no API confirmada. No usar credenciales ni evadir acceso. Alternativa: exportación pública desde Data Search, o solicitar al contacto nhtsa-datahub@dot.gov.
- Los fabricantes reportan datos de vehículos para el mercado estadounidense, no necesariamente producidos dentro del país. No se observó un archivo real: formato de exportación debe verificarse. La plantilla de envío de fabricantes no es una descarga de datos públicos.
## Uso
Desde E3 actualizado, probar un solo período:
python -m scripts.run_ewr_e3 --download --start 2025-Q4 --end 2025-Q4
Si falla, obtener exportaciones oficiales de producción de vehículos ligeros, conservar originales localmente, nombrar YYYY-Qn.csv, .txt, .tsv o .json y usar:
python -m scripts.run_ewr_e3 --input data/raw/ewr --start 2025-Q4 --end 2025-Q4
El importador acepta nombres de campos explícitos; no se garantiza que coincidan con la exportación real. No renombrar columnas ambiguas sin revisar origen. Para series completas usar --start 2019-Q1 --end 2026-Q2 (30 períodos). Q3 2026 vence 02/12/2026, Q4 03/03/2027. No confundir plazos con publicación. Puede haber cohortes 2020 reportadas en 2019.
Opcional: --e2-package data/interim/e2/handoff_v4 --taxonomy taxonomy_provisional.json (v3 también admitido). Salida data/calibrated/ewr_production.json, independiente de C1/C2/C3. No carga SQL.
## Granularidad y garantías
Filtro exacto Toyota y cinco nombres, 2020–2026. Variantes (Camry Hybrid, RAV4 Prime etc.) se informan como excluidas para revisión, no se asignan automáticamente. No sumar segmentos de plataforma, tipo o combustible sin comprobar que son disjuntos; --disjoint-reviewed exige revisión humana previa de todas las segmentaciones, fabricantes y posibles subtotales. Duplicados idénticos colapsan dentro de período; conflictos bloquean. Se conservan hashes de bytes, períodos, conteos, nombres excluidos y segmentos. No autentican fuente. Revisiones descendentes señaladas, no sustituidas por máximos. Ausencia NULL, no cero ni arrastre. El último período seleccionado no es necesariamente producción final. Respuestas paginadas rechazadas hasta disponer de exportación completa.
## Parque
P(m,y,t) requiere entradas reales, supervivencia, exportación y otros ajustes. Producción acumulada no es parque activo, ni ventas, ni exposición anual. El proxy opcional cuenta quejas de año calendario / producción acumulada del Q4 de ese año *10000, solo si denominador positivo; no es tasa de parque ni probabilidad de defecto. Sin Q4, NULL. No usar datos posteriores como denominador histórico. No escribir fact_parque, fact_retrabajo ni garantías. Falta revisar equivalencia de nombres y cobertura antes de interpretar proxy; datos E2 pueden ser muestra parcial.
## Pruebas
python -m pytest -v tests/test_ewr_production.py
14 casos offline: snapshots, revisión, ausencias, duplicado, conflicto, segmentación, variantes, cuatro cantidades inválidas, paginación, CSV y proxy. No se ha probado contra datos reales. No fusionar.
