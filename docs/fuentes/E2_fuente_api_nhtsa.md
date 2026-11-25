# E2-01 — Ficha técnica de la API pública de NHTSA

**Proyecto:** SIG Toyota — alertas tempranas de calidad (académico).  
**Responsable operativo:** E2.  
**Consulta documental y corte de evidencia:** 25/11/2026.  
**Estado:** extracción, diagnóstico y mapeo probados con el lote del operador; interfaz de staging propuesta a E3.

## 1. Identificación y alcance

- Proveedor: National Highway Traffic Safety Administration (NHTSA), Departamento de Transporte de EE. UU.; Office of Defects Investigation (ODI).
- Base HTTPS: `https://api.nhtsa.gov`. API HTTP GET con respuesta JSON. Los cuatro endpoints utilizados no llevan versión explícita en la ruta; no se presume estabilidad de esquema ni SLA. Se registra fecha de consulta y versión del esquema local `e2-v1`, que **no** es versión de NHTSA.
- Acceso: las consultas utilizadas por E2 no requieren clave API; no se consultan VIN ni datos internos de Toyota.
- Alcance del lote: `make=Toyota`; Corolla, Camry, RAV4, Prius, bZ4X; años-modelo 2023–2026. El lote no representa todas las quejas, recalls ni vehículos de Toyota; los informes PDF pueden incluir Lexus.
- Naturaleza: quejas públicas comunicadas a ODI, no prueba de defecto o causalidad; recalls publicados por campaña. Las cantidades potenciales de campaña no equivalen a reparaciones efectuadas ni vehículos exclusivos de Toyota.

## 2. Endpoints utilizados y parámetros

| Método y ruta | Parámetros exactos | Uso comprobado |
|---|---|---|
| GET /complaints/complaintsByVehicle | make, model, modelYear | Ingesta base de quejas, combinación marca/modelo/año |
| GET /recalls/recallsByVehicle | make, model, modelYear | Ingesta base de asociaciones campaña–vehículo |
| GET /recalls/campaignNumber | campaignNumber | Recuperar cantidades de campaña; 16/16 disponibles en lote |
| GET /complaints/odinumber | odinumber | Consulta puntual de fecha anómala por operador; no parte de la ingesta base |

Ejemplos de URL sin identificadores de quejas reales del lote:

```text
https://api.nhtsa.gov/complaints/complaintsByVehicle?make=Toyota&model=Corolla&modelYear=2023
https://api.nhtsa.gov/recalls/recallsByVehicle?make=Toyota&model=RAV4&modelYear=2024
https://api.nhtsa.gov/recalls/campaignNumber?campaignNumber=12V176000
https://api.nhtsa.gov/complaints/odinumber?odinumber=11184030
```

Los dos últimos identificadores son ejemplos de la documentación pública, no se presentan como datos del lote. Nombres de métodos y parámetros distinguen mayúsculas/minúsculas. Los catálogos de marca/modelo/año que NHTSA ofrece no se consultan automáticamente en el MVP.

## 3. Diccionario de campos y comportamiento observado

| Origen / atributo JSON | Campo E2 | Regla |
|---|---|---|
| Parámetros make, model, modelYear | make, model, model_year | Contexto de la consulta; no se infieren vehículos individuales |
| Queja: odiNumber | external_id | Texto no vacío; clave natural ODI |
| Queja: components | component | Texto estructurado filtrado; sin taxonomía inferida |
| Queja: dateComplaintFiled | date_complaint_filed | Fecha ISO; origen MM/DD/YYYY |
| Queja: dateOfIncident | date_of_incident | Fecha ISO; conservar evidencia, distinguir valor inválido |
| Queja: crash, fire | crash, fire | Booleano o NULL si desconocido |
| Queja: numberOfInjuries, numberOfDeaths | number_of_injuries, number_of_deaths | Conversión a entero no negativo o NULL; no imputar cero |
| Recall: NHTSACampaignNumber / campaignNumber | external_id | Texto literal de campaña; no truncar automáticamente |
| Recall: Component (también component/components admitidos) | component | Texto filtrado; capitalización corregida y validada |
| Recall: ReportReceivedDate / reportReceivedDate | report_received_date | Fecha ISO; origen DD/MM/YYYY en ejemplos comprobados |
| Recall: potentialNumberOfUnitsAffected | units_affected | Clave buscada por limpiador base; 38/38 sin valor en lote por vehículo |
| Recall: parkIt, parkOutside / parkOutSide | park_it, park_outside | Booleano o NULL; aliases implementados, sin afirmar cobertura completa |
| Campaña: PotentialNumberofUnitsAffected | campaign_total_units | Endpoint adicional, entero no negativo, una fila por campaña |
| Campaña: NHTSACampaignNumber | campaign_number | Coincidencia exacta con ID consultado |

La salida base añade `record_type`, `source=NHTSA_API`, `schema_version=e2-v1`, `data_nature`, `pii_screened=true` y `record_id`. El último es SHA-256 truncado a 32 hex de tipo, identificador externo, marca, modelo y año separados por |. No identifica a una persona. El deduplicador conserva el último registro para un mismo record_id; no elimina relaciones por campaña repetida.

Las fechas ISO válidas sintácticamente no garantizan validez semántica: en Camry 2023 se verificó directamente con ODI la fecha de incidente 12/31/1969, queja 01/27/2026. DQ-FECHA-01 conserva el original y propone NULL analítico para ese caso concreto. La ejecución real de la derivación v3 y aprobación E3 están pendientes al redactar esta ficha.

## 4. Parámetros, límites y respuestas

**Límites propios de E2, no cuotas declaradas por NHTSA:**
- `--limit`: 200 por tipo por defecto, permitido 1–2000; límite aplicado antes de deduplicar. No se pagina ni se garantiza descarga exhaustiva.
- `--max-queries`: 30 por defecto, permitido 1–250; presupuesto global de consultas lógicas (no cuenta reintentos HTTP). En el lote inicial se fijó 40.
- Cliente base: pausa 0,5 s en respuestas válidas no vacías o listas válidas por HTTP 200; HTTP 400 vacío reconocido retorna antes de la pausa. Timeout conexión 8 s / lectura 30 s; Retry(total=3), backoff_factor=1, GET ante 429, 500, 502, 503 y 504.
- Consulta por campaña: máximo 50 campañas por defecto (configurable 1–100), pausa 0,3 s, timeout 8/30 s, tres reintentos configurados y backoff 0,5; sin redirecciones. Se valida ID, coincidencia y cantidad; no se persisten respuestas completas.
- No se encontró una cuota numérica general aplicable a estos cuatro endpoints en las páginas oficiales consultadas. No confundir las restricciones locales con una cuota del proveedor. La política oficial advierte contra consultas masivas de VIN; el proyecto no las efectúa.

**Respuestas:** para éxito base se exige JSON objeto con `results` lista; se conservan elementos objeto. En HTTP 400 únicamente se reconoce como vacío el patrón comprobado Count/count=0, results/Results=[], Message/message de éxito (comparación normalizada). Otros HTTP 400, errores HTTP, fallos de red y JSON inválido se registran como NHTSAQueryError; no se interpretan como ausencia de defectos. El auxiliar de campaña clasifica present, missing, no_record, inconsistent, unexpected_campaign y api_error. `present` significa una cantidad no negativa encontrada y no contradictoria entre valores válidos del mismo ID; no implica verificación factual independiente.

## 5. Evidencia de operación y reproducibilidad

```bash
python -m pip install -r requirements-e2.txt
python -m scripts.run_e2 --models Corolla,Camry,RAV4,Prius,bZ4X --years 2023,2024,2025,2026 --limit 200 --max-queries 40
```

Usar carpeta de salida distinta mediante --out para nuevas corridas y evitar sobrescribir el lote histórico. No reejecutar como requisito para cerrar la documentación.

| Control | Evidencia comunicada por operador |
|---|---:|
| Consultas iniciales | 25 (5 quejas, 20 recalls) |
| Registros leídos en memoria | 282 (244 quejas, 38 recalls) |
| Excluidos por límite | 44 quejas |
| Registros finales | 238 (200 quejas, 38 asociaciones recall) |
| Consultas vacías | 6 |
| Errores en segunda corrida | 0 |
| Identificadores de campaña distintos | 16 |
| Campañas con más de un vehículo | 8 |
| Componentes recuperados | 38/38; 14 valores distintos |
| Cantidades disponibles por campaña | 16/16 |

Consultas vacías registradas: recall Corolla/2025, Camry/2025, Camry/2026, RAV4/2026, bZ4X/2026; queja Corolla/2026. No prueban ausencia de defectos. Las 200 quejas se distribuyeron Corolla 2023=75, 2024=66, 2025=34, Camry 2023=25; sesgo por orden y límite. No extrapolar al conjunto de modelos.

Evidencia: `ops/evidencias/E2_EXTRACCION_REAL_2026-11-25.md`, `E2_AUDITORIA_CSV_ESTRUCTURADOS_2026-11-25.md`, `E2_COBERTURA_UNIDADES_CAMPANAS_2026-11-25.md`, contrato `docs/contratos/E2_E3_staging_v0_1.md` y checklist vigente. Los resultados operativos son del operador, no nueva extracción del asistente.

## 6. Privacidad, derechos y entrega

Lista blanca estructurada, filtros de correo/teléfono/VIN/dirección y revisión de valores de componentes. No se persisten respuestas JSON crudas ni narrativas por defecto. La opción --include-narratives solo produce texto provisional local, no apto para Mongo ni GenAI sin revisión adicional; el cargador rechaza campos adicionales. `pii_screened=true` acredita un filtro automático, no anonimización absoluta. No publicar CSV reales, .env, URI ni datos de contacto. Aplicar permisos mínimos y canal acordado para E3.

Se consultaron las condiciones públicas de NHTSA; su contenido tiene advertencias de exactitud y posibles derechos de terceros. El acceso público no equivale a garantía legal de reutilización irrestricta. Para PDF aplicar las condiciones y controles específicos de `docs/fuentes/E2_fuentes_pdf_nhtsa.md`.

C1/C2 no se modifican: 16 totales se conservan a nivel campaña separados de 38 asociaciones; los 2 PDF son contexto documental separado. E3/P1 aprueban el modelo, taxonomía y DQ-FECHA-01; no multiplicar unidades por vehículo ni imputar cero a ausencias.

## Fuentes oficiales consultadas el 25/11/2026

- Catálogo y sintaxis de API: https://www.nhtsa.gov/nhtsa-datasets-and-apis
- Política de uso de API (actualización indicada enero 2023): https://api.nhtsa.gov/
- Condiciones de uso: https://www.nhtsa.gov/about-nhtsa/terms-use

**Cierre E2-01:** ficha técnica y comportamiento de la fuente documentados a partir del código real, documentación oficial y evidencia operativa existente. No equivale a certificar exhaustividad de la API ni aprobación de E3.
