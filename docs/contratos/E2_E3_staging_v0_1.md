# Contrato de intercambio E2 → E3: NHTSA y PDF a staging (v0.1)

**Estado:** PROPUESTO PARA ACEPTACIÓN DE E3/P2 y P1 cuando corresponda.  
**Fecha:** 2026-11-25. **Responsables:** E2 entrega; E3 recibe y transforma a PostgreSQL; P2 valida componentes y severidad; P1 aprueba cualquier modificación de C1 mediante ADR.  
**Naturaleza:** estudio académico SIG Toyota EE. UU.; NHTSA público no implica defectos confirmados ni relación causal queja–recall. Datos operativos de P4 son **sintéticos**. No declarar esta interfaz aprobada ni tablas cargadas sin evidencia.

## 1. Contratos fuente reales y alcance

- **C1**: `src/contracts/schema.sql` en rama `review/p1-c1-c2-p4-integracion` (PR #1), sin cambios autorizados. Tablas `dim_vehiculo`, `dim_componente`, `dim_fecha`, `fact_queja`, `fact_recall`, etc.
- **C2**: `sql/kpis.sql` en PR #1, con vistas `vw_tiempo_deteccion`, `vw_quejas_por_10k`, `vw_severidad`, `vw_copq`. Sus supuestos y limitaciones siguen vigentes.
- **C3**: `docs/contratos/C3_capa_gold_v0_2.md` (PR #1), interfaz Gold **propuesta**, no objeto SQL nuevo.
- **E2**: `src/clean/nhtsa_clean.py`, `src/load/mongo_loader.py`, `scripts/run_e2.py` en PR #2. La salida estructurada `data/interim/e2/nhtsa_clean.jsonl` contiene `record_type`, `record_id` y campos permitidos, **sin narrativas por defecto**.
- Evidencia del operador 2026-11-25: `200 complaints`, `38 recalls`, `238` documentos cargados en `sig_toyota.nhtsa_clean`; 21 tests locales E2/PDF superados. **La muestra de quejas no es estadísticamente representativa**.
- **PDF Part 573**: `data/interim/e2/pdf_campaigns.json`, campañas 24V911 y 25V059, 9 entradas de vehículos cotejadas; PDF originales permanecen en `data/raw/pdf/` (ignorado por Git). Población afectada del PDF = **total de campaña**, jamás total por modelo.

Este documento define el **intercambio**, no la operación de carga final de PostgreSQL, que corresponde a E3. No modifica C1, C2, C3 ni cambia su aprobación.

## 2. Entregables y ubicación

Ejecutar desde la raíz, con el lote local saneado E2:

```bash
python -m scripts.export_e2_e3 --source data/interim/e2/nhtsa_clean.jsonl --pdf data/interim/e2/pdf_campaigns.json
```

Salida predeterminada local **ignorada por Git**: `data/interim/e2/handoff_e3/`.

| Archivo | Grano | Contenido |
|---|---|---|
| `stg_quejas_nhtsa.csv` | **1 fila por `record_id` de queja** E2 | Identificador ODI, vehículo, componente, fechas y severidad observada |
| `stg_recalls_nhtsa.csv` | **1 fila por `record_id` de recall** E2 | Identificador de campaña, vehículo, componente, fechas y unidades según API |
| `stg_conflictos_c1.csv` | **1 fila por identificador natural repetido** | Choques contra `odi_number UNIQUE` o `campaign_number UNIQUE`; ninguna fila se descarta |
| `stg_pdf_campanas_contexto.csv` | **1 fila por campaña PDF** | Población **total de campaña**, fechas, fabricante, origen y hash |
| `stg_pdf_vehiculos_contexto.csv` | **1 fila por combinación de vehículo listada en PDF** | Asociación campaña ↔ marca/modelo/rango de años; incluye Lexus como **contexto**, no carga automática a Toyota |
| `manifest_e2_e3.json` | **1 manifiesto por entrega** | Huellas SHA-256 de archivos fuente, contadores, diagnósticos de nulos/colisiones y versión del contrato, sin PII |

Los dos `stg_pdf_*` solo se generan si se aporta `--pdf`. Si no se aporta, el paquete cubre únicamente JSONL NHTSA.

**Requisito obligatorio:** archivos de fuente y salida en carpetas de datos ignoradas por Git, never agregar secretos ni narrativas al repositorio. E3 puede obtener el paquete por un canal seguro entre miembros, no mediante `git add` ni un commit de datos reales. `_id` de MongoDB, contraseñas y URI quedan excluidos.

## 3. Diccionario E2 → staging → C1

### 3.1 Dimensiones compartidas (no se generan los SK en E2)

| E2 original | Staging | Destino C1 | Regla |
|---|---|---|---|
| `make` | `make` | `dim_vehiculo.make` | Conservar `Toyota` tal como figura en API; no completar desde PDF |
| `model` | `model` | `dim_vehiculo.model` | Conservar texto original; equivalencias como `Camry Hybrid` ↔ `Camry` requieren tabla aprobada por E3/P2 |
| `model_year` | `model_year` | `dim_vehiculo.model_year` | Año modelo entero, **no año calendario de la queja** |
| `component` | `nhtsa_component_raw` | `dim_componente.nhtsa_component_raw` | No dividir categorías múltiples ni inferir taxonomía automáticamente |
| Fechas ISO | `fecha_queja`, `fecha_incidente`, `fecha_reporte` | `dim_fecha.fecha`, `dim_fecha.fecha_sk` | E3 genera `fecha_sk = YYYYMMDD`, **solo si fecha válida**; nulos permanecen nulos |
| `record_id` | `source_record_id` | Sin columna equivalente directa en C1 | Identificador técnico interno E2 de procedencia/idempotencia; **no** sustituye claves únicas del C1 |
| `schema_version`, `source`, `pii_screened` | Validación previa y manifiesto | No se insertan como columnas de hechos | Requieren valor aceptado `e2-v1`, `NHTSA_API`, `true` |

E3 crea `vehiculo_sk`, `componente_sk` y `fecha_sk` mediante búsquedas contra dimensiones, después de revisar concordancia y nulabilidad. En C1, `dim_componente.categoria_taxonomia` es obligatoria; E3/P2 deben proporcionar la taxonomía validada antes de cargar hechos con componente.

### 3.2 Quejas

| E2 | Staging | Tabla `fact_queja` C1 | Regla |
|---|---|---|---|
| `external_id` | `odi_number` | `odi_number TEXT UNIQUE` | Conservar como **texto**, sin eliminar ceros iniciales |
| `date_complaint_filed` | `fecha_queja` | `fecha_queja_sk` | Fecha ISO o `NULL`; E3 genera SK |
| `date_of_incident` | `fecha_incidente` | `fecha_incidente_sk` | Fecha ISO o `NULL` |
| `crash`, `fire` | mismos nombres | mismas columnas | `true`, `false` o `NULL`; no inferir `false` desde ausencia |
| `number_of_injuries`, `number_of_deaths` | mismos nombres | mismas columnas | Enteros no negativos o `NULL`, **sin convertir `NULL` a cero** |
| Narrativa omitida | No existe en staging | `texto_resumen`, `categoria_genai`, `confianza_genai` | Quedan `NULL` hasta un flujo E1 con texto autorizado; `validado_humano` no se da por verdadero |

**Unicidad y duplicados:** E2 usa `record_id` derivado de tipo + ID externo + vehículo; por tanto, un `odi_number` puede aparecer en más de un vehículo. E3 **no puede cargar duplicados ODI directamente a C1**: el exportador conserva todas las filas y reporta el conflicto. E3 deberá revisar fuente y establecer regla autorizada, sin elegir silenciosamente la primera o última.

### 3.3 Recalls

| E2 | Staging | Tabla `fact_recall` C1 | Regla |
|---|---|---|---|
| `external_id` | `campaign_number` | `campaign_number TEXT UNIQUE` | Mantener literal de API; no truncar ni reescribir a número corto de PDF de forma automática |
| `report_received_date` | `fecha_reporte` | `fecha_reporte_sk` | ISO/NULL; **no equiparar** a `submission_date` del PDF |
| `units_affected` | `units_affected_source` | `unidades_potenciales` | Solo bajo política E3 que confirme grano de la cifra de API. **No sumar por vehículo** |
| `park_it`, `park_outside` | mismos nombres | mismas columnas | Booleanos trivalentes |
| `component` | `nhtsa_component_raw` | dimensión componente | Clasificación validada por P2 |
| `consecuencia`, `remedio` | No se exportan | C1 los permite | `NULL` provisional: no se dispone de texto revisado/autorizado |

**Incompatibilidad del contrato congelado (INT-05):** C1 solo tiene `campaign_number UNIQUE` y un `vehiculo_sk` por recall. La API y los PDF pueden asociar una campaña a múltiples vehículos/modelos. La solución duradera requeriría revisar una tabla puente `campaña_vehículo` o una granularidad alternativa mediante **ADR aprobado por P1**; **este contrato no la implementa ni presume aprobada**. Si E3 opta por conservar C1, debe documentar explícitamente qué vínculo se retiene y qué asociaciones quedan fuera; no duplicar `unidades_potenciales`.

### 3.4 PDFs contextuales

- `campaign_number` de PDF como `24V911` / `25V059` puede no coincidir textualmente con número de campaña de API (p. ej. sufijos `000`). E3 valida reglas de normalización **con ejemplos reales**, sin eliminar sufijos de forma unilateral.
- Los 70 y 40.922 vehículos potencialmente involucrados son valores **de campaña completa**, no por modelo; no agregarlos a `fact_recall` como si fueran eventos nuevos.
- Lexus aparece en los documentos oficiales, pero la muestra de API E2 se solicitó con `make=Toyota`; no integrar Lexus a las métricas de Toyota sin decisión de alcance.
- `component_keyword_clues_unvalidated` no se usa como clasificación P2. Un término como `steering knuckle` no implica un segundo defecto distinto de frenos.
- La fecha de presentación del PDF puede diferir del reporte de la API. E2 no decide cuál debe usar E3 para `fecha_reporte_sk`.

## 4. Nulabilidad, validación y seguridad

- Los registros de staging deben proceder de la **lista blanca E2** (`src/load/mongo_loader.py`) y exigir `source=NHTSA_API`, `schema_version=e2-v1`, `pii_screened=True`; se rechazan columnas extra, narrativas provisionales, IDs vacíos, fechas ISO inválidas, enteros negativos y campos con indicadores de PII.
- El campo `component` se conserva como texto original redaccionado; **la lista blanca y regex no garantizan anonimización completa**. Realizar inspección muestral por E2 antes de entregar datos reales.
- No usar `NULL` de lesiones/fallecimientos como `0`: la vista C2 `vw_severidad` puede producir valores incompletos con nulos. P2 define la regla y el SQL se modifica solo mediante revisión del responsable.
- Quejas NHTSA = **reportes públicos no verificados**. El emparejamiento con recalls por modelo/año/componente en `vw_tiempo_deteccion` es una **proxy**, no causalidad.
- El denominador de `vw_quejas_por_10k` procede del parque **sintético** de P4; no representa flota o ventas reales de Toyota.
- Los datos de `fact_garantia` aún carecen de fuente probada, y `vw_copq` puede presentar un cero **no observado**, que debe etiquetarse como indicador parcial.
- Un archivo puede abrirse en Excel; se rechazan valores textuales con inicios de fórmulas para evitar inyección CSV.
- Cualquier rechazo de validación debe detener el lote de staging sin presentar la salida como válida. CSV vacíos incluyen encabezados.

## 5. Control de calidad y aceptación (E2 → E3)

1. E2 ejecuta `python -m scripts.export_e2_e3 --source data/interim/e2/nhtsa_clean.jsonl --pdf data/interim/e2/pdf_campaigns.json`, obtiene salida local y revisa `manifest_e2_e3.json`.
2. Verificar `counts.complaints=200`, `counts.recalls=38` **si se usa el lote de evidencia del 25/11/2026**; si se reextrajo, comparar con el manifiesto nuevo y explicar diferencias. No imponer cifras fijas a nuevos lotes.
3. Identificar y revisar `stg_conflictos_c1.csv`. Cualquier colisión de clave natural **bloquea carga directa en C1**, aunque puede enviarse a E3 para resolverla.
4. Contar fechas nulas y campos de lesiones/fallecimientos desconocidos. No inventar fecha, severidad ni claves sustitutas.
5. Auditar manualmente muestra no sensible y cotejar `source_record_id` de los datos entregados contra el lote de origen, sin publicar los datos en el repositorio.
6. E3 valida correspondencias en dimensiones, taxonomía P2, granularidad de campaña y compatibilidad de C1/C2; documenta decisiones de carga y eventuales ADR.
7. E3 confirma aceptación del esquema y la recepción del paquete mediante evidencia en el checklist. **Hasta entonces E2-06 permanece pendiente/parcial.**

### Referencias técnicas exactas

- C1: https://github.com/Tokito04/sig-toyota-calidad/blob/review/p1-c1-c2-p4-integracion/src/contracts/schema.sql
- C2: https://github.com/Tokito04/sig-toyota-calidad/blob/review/p1-c1-c2-p4-integracion/sql/kpis.sql
- C3 propuesto: https://github.com/Tokito04/sig-toyota-calidad/blob/review/p1-c1-c2-p4-integracion/docs/contratos/C3_capa_gold_v0_2.md
- E2 extractor: https://github.com/Tokito04/sig-toyota-calidad/blob/feat/e2-ingesta-calidad/src/clean/nhtsa_clean.py

**Decisión que se solicita a E3:** confirmar la interfaz de staging, las reglas de ODI y campañas, el diccionario de componentes y el tratamiento de nulos. No asumir aprobación ni que C1/C2 ya están desplegados.

## 6. Ejecución real del paquete y hallazgos (2026-11-25)

La persona encargada de E2 ejecutó la exportación real desde `nhtsa_clean.jsonl` y `pdf_campaigns.json` y comunicó:
- `counts = {"complaints": 200, "recalls": 38}`
- `conflicting_natural_keys = 8`
- `pdf_campaigns = 2`, `pdf_vehicle_entries = 9`
- `ready_for_direct_c1_load = false` (control por diseño)

Se confirma el funcionamiento operativo del exportador con el lote real. **Las 8 claves naturales en conflicto requieren clasificación; no se ha informado `conflicts_per_type` ni el número total de filas afectadas.** El archivo `stg_conflictos_c1.csv` conserva `record_type`, `record_count`, `distinct_vehicles` y `distinct_components` para análisis. La consulta segura y sin identificadores se encuentra en `ops/evidencias/E2_STAGING_REAL_2026-11-25.md`.

**E2-06 todavía requiere aceptación de E3.** Ni el indicador `ready_for_direct_c1_load=false` ni los ocho conflictos significan un error de extracción; ambos señalan que no corresponde cargar directamente las tablas `fact_queja`/`fact_recall` de C1 sin revisar los IDs naturales. No completar o repartir unidades de recalls sin regla aprobada.

## 7. Resultados reales de la auditoría de claves y nulos (2026-11-25)

El operador analizó `manifest_e2_e3.json` y la salida de `stg_conflictos_c1.csv` de su lote real:

- **Quejas:** 200 filas, **0 conflictos ODI**, 0 nulos reportados en fecha de queja, fecha de incidente, número de lesiones y fallecimientos del staging.
- **Recalls:** 38 filas de asociaciones campaña–vehículo, **8 identificadores de campaña repetidos** que agrupan **30 filas**, con tamaños de grupo `2,2,5,2,3,3,9,4`. Las restantes 8 filas tienen clave de campaña sin repetir. Resultado: **16 identificadores de campaña distintos** en este lote, **38 asociaciones**, **22 filas adicionales** si se redujera erróneamente a una por campaña. Todos los 8 grupos repetidos tienen `distinct_components=1`.
- **Recalls sin fecha de reporte:** 0. **Recalls sin cantidad de unidades:** **38 de 38**, por `units_affected_source=NULL`.

**Clasificación del problema:** la unicidad de `record_id` en MongoDB es correcta, pero el modelo C1 `fact_recall.campaign_number UNIQUE` no representa todas las asociaciones de una campaña con varios vehículos. E3 no debe deduplicar los 22 vínculos adicionales eliminándolos ni convertir el número de asociaciones en un número de campañas.

**Unidades potenciales:** el cliente E2 usa `/recalls/recallsByVehicle`. El ejemplo oficial de ese endpoint no devuelve `PotentialNumberofUnitsAffected`. La respuesta de ejemplo del endpoint NHTSA `/recalls/campaignNumber` sí contiene `PotentialNumberofUnitsAffected` (grafía y capitalización distintas de `potentialNumberOfUnitsAffected`, actualmente buscada en `src/clean/nhtsa_clean.py`). Esta diferencia **explica plausiblemente** los 38 nulos; falta consultar los 16 identificadores reales antes de afirmar disponibilidad de los valores. Las cantidades procedentes de cualquier nuevo endpoint deben permanecer a **nivel campaña**, separadas de relaciones vehículo/campaña.

**E3/P1 debe decidir** cómo mantener una fila por campaña y todas sus asociaciones vehiculares (propuesta: entidad/fact campaña y tabla puente campaña–vehículo mediante ADR, revisando KPI `vw_tiempo_deteccion`/`vw_copq`), y cómo tratar costo de recall sin información completa. No modificar C1 unilateralmente.

Evidencia detallada, derivaciones y fuentes oficiales: `ops/evidencias/E2_ANALISIS_CONFLICTOS_RECALLS_2026-11-25.md`. **Estado E2-06:** staging generado; diagnóstico real completado; aceptación de E3 y enriquecimiento controlado de unidades pendientes.

## 8. Consulta auxiliar por campaña para cantidades faltantes (2026-11-25)

Se añadió el diagnóstico **opcional** `python -m scripts.probe_recall_units_e2` (módulo `src/extract/recall_campaign_units.py`), porque los 38 registros de `recallsByVehicle` carecen de `units_affected_source`. El script:
- Lee `data/interim/e2/handoff_e3/stg_recalls_nhtsa.csv` y consulta el endpoint oficial `/recalls/campaignNumber` **una vez por identificador natural distinto** (16 en el lote comunicado), con ID validado, límite máximo de consultas y reintentos de red.
- Solo extrae `NHTSACampaignNumber` y `PotentialNumberofUnitsAffected` (grafía oficial). Si existen cantidades diferentes dentro de una misma respuesta, marca `inconsistent`; si la campaña no corresponde al ID solicitado, marca `unexpected_campaign`.
- Genera localmente `recall_campaign_units_review.csv` y `recall_campaign_units_summary.json` con totales de campaña y categorías de cobertura. **No exporta textos narrativos, contactos, Summary, Remedy, Notes, ni escribe Mongo/SQL.**
- **No cambia ni rellena `units_affected_source` del staging original**, ni distribuye totales entre vehículos. E3/P1 debe aceptar la procedencia y la unión antes de emplearlos en C1/C2.

Ejecutar:
```bash
python -m scripts.probe_recall_units_e2
```
Compartir únicamente `campaigns_queried` y `status_counts` de la terminal; nunca URI de base, textos crudos ni archivos completos del lote. Salida local ignorada por Git.

**Estado:** auxiliar preparado con pruebas offline; **no se ha ejecutado aún contra las 16 campañas reales del usuario**. La aceptación E3-06 y las decisiones de modelo SQL continúan pendientes.

## 9. Enriquecimiento por campaña realmente verificado (2026-11-25)

El operador ejecutó el auxiliar `python -m scripts.probe_recall_units_e2` contra las campañas del lote real. **Resultado:** `campaigns_queried=16`, `status_counts.present=16`, y `missing=no_record=inconsistent=unexpected_campaign=api_error=0`; `not_loaded_to_c1=true`. Esto confirma cobertura estructural **16/16** en `/recalls/campaignNumber` para las campañas del staging original. La primera exportación permanece inalterada: `units_affected_source` sigue nulo en sus 38 filas.

**Nuevo archivo auxiliar para entrega opcional a E3:** `data/interim/e2/handoff_e3/recall_campaign_units_review.csv`, **grano 1 fila por campaña API**:
| Columna | Tipo/ejemplo lógico | Regla E3 |
|---|---|---|
| `campaign_number` | TEXT, identificador completo de NHTSA | Igualar exactamente al `stg_recalls_nhtsa.campaign_number`; no truncar sin política aprobada |
| `campaign_total_units` | entero no negativo | Total de **campaña**, no de vehículo; no sumar repetido por relaciones vehículo–campaña |
| `status` | `present` | Otras etiquetas indican cobertura no utilizable sin revisión |
| `source_endpoint` | `NHTSA_CAMPAIGN_NUMBER` | Procedencia auditada; no confundir con `recallsByVehicle` o PDF |

El archivo `recall_campaign_units_summary.json` lleva las métricas agregadas, fecha de consulta y `not_loaded_to_c1=true`. **Ambos archivos se mantienen locales y fuera de Git**. El resumen no incluye valores individuales de unidades; el revisor no los ha inspeccionado ni verificado contra los PDF.

**Verificaciones de aceptación de E3:** 16 claves únicas con `status=present`, correspondencia 1:1 con las 16 campañas distintas del staging de recalls, valores no negativos y **sin asociar ni sumar 16 totales a 38 filas de vehículo**. Cualquier diseño de `fact_recall`, tabla puente o vista COPQ requiere decisión de E3/P1 y revisión de P2/P3. **No se ha hecho carga a PostgreSQL ni cambio de C1**.

Evidencia: `ops/evidencias/E2_COBERTURA_UNIDADES_CAMPANAS_2026-11-25.md`. **E2-06: paquete ampliado para revisión; aceptación E3 aún pendiente.**

## 10. Auditoría de los CSV reales E2 recibidos (2026-11-25)

Se inspeccionaron directamente 200 filas de `complaints_clean.csv` y 38 de `recalls_clean.csv` aportados por el operador. **238 record_id únicos/recalculados correctamente**, 200 ODI distintos y 16 identificadores de campañas en 38 relaciones. No hay columnas de narrativas ni coincidencias con patrones EMAIL/PHONE/VIN/ADDRESS del limpiador; **esta comprobación automática no certifica anonimización absoluta**.

**Nuevos puntos a resolver antes de cargar C1:**
- **1 fecha no plausible:** queja Camry 2023 con incidente `1969-12-31`, presentada el `2026-01-27`. ISO válido, pero probable centinela; no usar en KPI hasta verificar fuente y definir `NULL`/exclusión documentada con E3.
- **38/38 recalls sin componente** en CSV. Verificación del JSON oficial demuestra clave `Component` (C mayúscula); E2 buscaba `component`/`components`. Se corrigió el limpiador y añadió prueba de regresión, **pero los CSV/Mongo/staging previos no se modificaron**; E2 debe regenerar y comparar antes de transferir.
- `38/38 units_affected` siguen `NULL` en CSV de vehicle endpoint; **16/16 campañas** tienen su cantidad en `recall_campaign_units_review.csv` independiente, nunca replicar por vehículo.
- Las 200 quejas pertenecen a **Corolla 2023=75, Corolla 2024=66, Corolla 2025=34 y Camry 2023=25**, muestra técnica sesgada; no extrapolar.

**Condición adicional de aceptación E3:** recibir staging corregido/versionado de componentes + plan de fecha centinela, validar taxonomía P2 y aprobar relación de 16 campañas con 38 vehículos y su tabla de totales de campaña. **No se aprueba C1 aún.**

Evidencia completa y hashes de los CSV aportados: `ops/evidencias/E2_AUDITORIA_CSV_ESTRUCTURADOS_2026-11-25.md`.

## Validación real del lote corregido de recalls — 2026-11-25
El operador comunicó el resultado de comparar `recalls_refresh_v2/recalls_clean.csv` con el lote original: **38 recalls, 16 campañas, 0 componentes vacíos, 14 valores distintos de componente, 38 record_id conservados, 0 nuevos y 0 ausentes**. Se valida la recuperación de componentes sin pérdida de identificadores en esta ejecución real. Los 14 valores son textos de origen, no categorías taxonómicas aprobadas; no se ha inspeccionado directamente el nuevo CSV ni corroborado otros campos. El diagnóstico anterior de 38 componentes vacíos queda superado para el lote v2. Próximo paso: reconstruir un JSONL versionado con 200 quejas originales y 38 recalls corregidos, cotejar identidad y campos, ejecutar validación de staging y revisar privacidad de los componentes nuevos antes de cargar únicamente los recalls mediante sus record_id existentes. Conservar los 16 totales de campaña en CSV separado y comprobar sus claves contra el nuevo staging; no distribuir totales entre vehículos. Pendientes: fecha de incidente 1969, aceptación E3/P1 de granularidad y taxonomía, verificación de actualización Atlas y aceptación formal de E3. No se han modificado Atlas, C1/C2 ni PostgreSQL.

## Preparación reproducible del paquete de revisión E3 — 2026-11-25

Se añadió `scripts/prepare_handoff_e3.py` y tres pruebas offline en `tests/test_prepare_handoff_e3.py`, incorporadas a CI. Desde la raíz:

```bash
python -m scripts.prepare_handoff_e3
```

Lee el JSONL original, el de `recalls_refresh_v2/`, los PDF ya procesados y el CSV/resumen de cantidades de `handoff_e3/`. Valida identidad SHA-256 truncada, unicidad de IDs, igualdad exacta de conjuntos de recalls y correspondencia uno a uno de las campañas con el CSV de unidades. Solo reemplaza `component` en los recalls del lote original, conserva los demás atributos y las quejas. Aplica controles de texto del exportador y genera `handoff_e3_review/` (carpeta nueva, no sobreescribe), con JSONL versionados, CSV de staging, cantidades separadas y `handoff_validation.json` (conteos y hashes de entradas/salidas). Marca la fecha de incidente `1969-12-31` como pendiente; no la convierte a NULL sin política aprobada. No escribe MongoDB ni PostgreSQL, no distribuye los totales por vehículo y no modifica C1/C2. La preparación no sustituye la revisión humana de los componentes recién recuperados. Se espera, para el mismo lote, 200 quejas, 38 asociaciones recall, 16 campañas con totales, 14 valores de componente, 8 colisiones naturales de recall y un incidente centinela; verificar resultado real sin inventar datos. 

**Estado:** herramienta implementada; ejecución real del nuevo procedimiento y CI aún por confirmar. El usuario no ha confirmado actualización de Atlas ni regeneración de staging v2. E2-06 sigue pendiente de validación del paquete, recepción y decisión E3/P1. No publicar los archivos de datos.

## Paquete E2→E3 consolidado y validado con datos reales (2026-11-25)
El operador ejecutó `python -m scripts.prepare_handoff_e3` y confirmó: 200 quejas, 38 recalls, 16 campañas, 0 componentes de recall ausentes, 14 valores distintos de componente, 38 IDs de recall preservados, 16 campañas con cantidades, conflictos por tipo 0 quejas/8 recalls, 2 campañas PDF y 9 entradas de vehículos, 1 fecha de incidente 1969-12-31 pendiente. Se generó el paquete local `data/interim/e2/handoff_e3_review/` sin modificar C1 ni Atlas. La correspondencia exacta de las claves del CSV de cantidades y su resumen se validó por el preparador. Se conserva una fila de cantidades por campaña; no atribuirlas a modelos. No se han inspeccionado directamente los nuevos valores individuales. CI run 45714743688 en ba346a551260aff45a973987f8b6b05d87a843bd: **40 passed in 0.76s**, completed/success.
- [x] Preparación y validación automática del paquete real.
- [ ] Revisión humana local de los 14 textos distintos de componente de recall; sin divulgar PII.
- [ ] Actualizar Atlas con los 38 recalls corregidos y verificar coincidencia de componentes por record_id y conteos.
- [ ] Revisar la fecha anómala y acordar tratamiento con E3; aprobar taxonomía y granularidad (C1/C2/ADR).
- [ ] Recepción y aceptación formal por E3. `ready_for_direct_c1_load=false` y `atlas_write_performed=false` son estados del paquete generado, no errores.

## E2 — cierre de revisión de privacidad y política de fecha (2026-11-25)
El operador confirma que realizó la actualización de Atlas tras preparar el paquete corregido de 38 recalls. **Confirmación del operador**, no inspección remota: no se han recibido conteos posteriores ni comprobación de los componentes por record_id. El campo atlas_write_performed=false en el manifiesto documenta la ejecución del preparador, no el estado actual de Atlas.
Se volvieron a inspeccionar los 80 valores distintos de componente en el CSV original de 200 quejas: contienen categorías de componentes y sistemas automotrices o categorías genéricas, sin PII observable. Auditoría automática de los CSV originales y revisión de PDF ya documentadas. Falta revisión visual local de los **14 valores de componente recuperados** en stg_recalls_nhtsa.csv del paquete handoff_e3_review. No afirmar anonimización absoluta.
**DQ-FECHA-01 (propuesta a E3):** el CSV original contiene una queja Camry 2023 presentada 2026-01-27 con date_of_incident=1969-12-31. Consultar el registro por ODI mediante el endpoint oficial https://api.nhtsa.gov/complaints/odinumber?odinumber={odinumber}, sin imprimir narrativa ni datos personales. No se obtuvo respuesta directa en el entorno de revisión. Si la fuente confirma la fecha inválida y no hay valor fiable, conservar evidencia original en E2/Atlas y usar NULL para fecha_incidente_sk en el staging analítico derivado, previa aceptación de E3; si la fuente aporta una fecha válida verificada, documentar y usar esa corrección. No imputar fecha de presentación ni excluir la queja de conteos o severidad. C1 admite NULL en fecha_incidente_sk; C2 vw_tiempo_deteccion emplea fecha_queja_sk, no fecha_incidente_sk, por lo que esta incidencia no invalida directamente esa vista. No modificar C1/C2 ni sobrescribir el paquete validado; una derivación debe tener manifiesto actualizado. Pendientes: confirmación de revisión humana de los 14 valores nuevos, respuesta de la fuente y acuerdo E3, verificación postactualización Atlas y recepción formal de E3.

## Cierre de privacidad y verificación de fecha en origen (2026-11-25)
- [x] Revisión manual de los **14 valores distintos de componente de recalls** aportados por el operador: corresponden a sistemas/subsistemas automotrices (p. ej. frenos, dirección, ruedas, asientos, iluminación, electricidad). Sin datos personales observables. En conjunto con los controles previos de las 200 quejas y los 2 PDF, **E2-04 queda completada para el lote estructurado evaluado**, sin afirmar anonimización absoluta ni auditoría independiente de Atlas.
- [x] El operador verificó por ODI el registro Camry 2023: fecha local `1969-12-31`, fecha NHTSA `12/31/1969`, presentación NHTSA `01/27/2026`. El limpiador conservó correctamente el dato de origen; se desconoce la causa upstream de la fecha incompatible.
- [x] Se implementó la opción explícita `--apply-dq-fecha-01` de `scripts.prepare_handoff_e3` (2 pruebas nuevas). Solo opera si encuentra un caso centinela y coincide con Toyota/Camry/2023/2026-01-27; en el lote evaluado es el registro comprobado. Conserva `nhtsa_clean_v2.jsonl`, produce `nhtsa_analytical_v3.jsonl` y staging con fecha de incidente NULL, `dq_fecha_01_changes.json` y manifiestos con hashes. No altera otros campos ni Atlas ni SQL. Ejecutar `python -m scripts.prepare_handoff_e3 --apply-dq-fecha-01 --out data/interim/e2/handoff_e3_review_v3`. El ajuste se mantiene propuesto y pendiente de aprobación E3; no habilita carga directa C1.
- [ ] Confirmar ejecución real de la derivación (200 quejas, 38 recalls, 16 campañas, 1 NULL analítico de incidente; originales conservados).
- [ ] Verificación postactualización de Atlas (actualización comunicada por operador; conteos/valores remotos no inspeccionados).
- [ ] Aceptación formal E3/P1 de DQ-FECHA-01, taxonomía y granularidad campaña–vehículo. No se modifica C1/C2 ni se fusiona el PR.

## Validación real de v3 y estado vigente de entrega E2 — 2026-11-25

El operador confirmó la ejecución de `python -m scripts.prepare_handoff_e3 --apply-dq-fecha-01 --out data/interim/e2/handoff_e3_review_v3`. Salida: 200 quejas, 38 asociaciones de recall, 16 campañas, 14 componentes distintos sin vacíos, 38 IDs conservados, 16 campañas con unidades, 0 conflictos ODI y 8 de recall, 2 campañas PDF y 9 entradas vehiculares. `incident_dates_1969_12_31_pending_review=0`, `dq_fecha_01_analytical_nulls_applied=1`, `analytical_incident_date_nulls=1`, `dq_fecha_01_approval=PROPOSED_PENDING_E3`. El original queda preservado por el preparador; el CSV analítico tiene un NULL trazable. Evidencia comunicada por operador, no inspección independiente de los archivos v3.

- [x] E2-01 a E2-04: documentación API, extracción, PDF y privacidad del lote evaluado completadas.
- [x] E2-05: actualización Atlas confirmada por operador; verificación posterior de conteos y valores remotos sigue pendiente.
- [x] E2-06: preparación y validación técnica del paquete v3 completadas; revisión manual de los 14 componentes realizada anteriormente; 42 pruebas offline aprobadas (run 45716401278).
- [ ] Entrega y aceptación formal por E3/P1: validar manifiestos/hashes, DQ-FECHA-01, granularidad de campañas y mapeo de componentes con P2. C1/C2 siguen sin modificación; el PR #2 permanece borrador.
- Los booleanos `privacy_manual_review_required=true` y `atlas_write_performed=false` son salvaguardas/estado de la ejecución del preparador; no desmienten las confirmaciones externas. `ready_for_direct_c1_load=false` sigue siendo obligatorio.

**Paquete para revisión:** compartir por canal seguro los CSV de staging, conflictos, contexto PDF, CSV/resumen de cantidades de campaña, manifiestos y registro DQ; conservar JSONL originales/analíticos como evidencia local y facilitarlos solo si E3 los necesita por canal autorizado. Si se transfiere un subconjunto, declarar qué archivos se omiten y verificar los hashes de los recibidos según handoff_validation.json; no afirmar verificación de todos los archivos ausentes. Mantener una fila de cantidad por campaña, nunca por vehículo; los 8 conflictos no son duplicados técnicos. No publicar datos reales en GitHub ni realizar INSERT directo.

## Cierre de entrega e integración de E2 — 2026-11-26
El usuario confirma validación por E3 y autoriza la fusión del PR #2. Esta aceptación es comunicada por el operador; no se ha recibido una aprobación GitHub ni una aprobación formal de todas las modificaciones C1/C2/P1/P2.
El contrato v4, desarrollado en feat/e3-sql-gold, amplía la ingesta por cohortes y conserva original.jsonl y analytical.jsonl. Consultar docs/contratos/E2_E3_v4.md, docs/adr/0012-multicomponent.md y docs/gestion/E3_CIERRE_TECNICO.md en esa rama. E3 reporta la carga de 3197 quejas, 56 asociaciones recall y 25 campañas. No se han inspeccionado los ficheros locales v4 ni sus hashes de manera independiente por E2.
E2 conserva component como texto redaccionado (staging nhtsa_component_raw), no como lista. La API de quejas puede utilizar comas para separar componentes, pero ciertas denominaciones contienen comas internas; en recalls, dos puntos suelen denotar jerarquía. La deduplicación E2 conserva el último registro por record_id: si la fuente repite identidad con componentes distintos, puede perder asociaciones; lote inicial sin descartes reportados por deduplicación, no garantía general. E3 conserva el valor recibido y normaliza con catálogo/cola de revisión, sin sumar subtotales solapados ni multiplicar unidades, lesiones o severidad. No es necesario un nuevo paquete únicamente para la relación muchos a muchos según validación operativa comunicada. Este documento v0.1 y el paquete v3 son evidencia histórica; no sustituyen v4 ni sus reglas de calidad. No habilitar carga directa C1 desde v3; cambios SQL y aceptación metodológica siguen en PR #1/#3.
