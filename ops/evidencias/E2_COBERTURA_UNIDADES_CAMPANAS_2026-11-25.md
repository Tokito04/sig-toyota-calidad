# E2→E3 — Cobertura real de unidades potencialmente afectadas por campaña

**Fecha:** 2026-11-25  
**Fuente:** salida de ejecución local comunicada por el operador de E2.  
**Método:** `python -m scripts.probe_recall_units_e2` sobre `data/interim/e2/handoff_e3/stg_recalls_nhtsa.csv`, consultando API NHTSA `/recalls/campaignNumber`.

## Resultado recibido

```json
{
  "campaigns_queried": 16,
  "status_counts": {
    "present": 16,
    "missing": 0,
    "no_record": 0,
    "inconsistent": 0,
    "unexpected_campaign": 0,
    "api_error": 0
  },
  "not_loaded_to_c1": true
}
```

**Resultado:** 16 de 16 identificadores de campaña existentes en el lote obtuvieron un valor numérico no negativo, con valor coherente entre las entradas devueltas para cada identificador y sin errores de la consulta. Se identificó la **cobertura completa de la columna de cantidad a nivel campaña** en el endpoint adicional. No se recibieron los **valores individuales de cantidad**, por lo que no se han cotejado manualmente, agregado ni contrastado contra totales PDF.

## Interpretación del alcance

- El lote previo consta de **38 asociaciones vehículo–campaña**, distribuidas en **16 campañas distintas**: 8 campañas se repiten entre 30 asociaciones y otras 8 aparecen una sola vez. Ninguna de las 200 quejas presenta conflicto ODI.
- El staging original de E2 tenía `units_affected_source=NULL` en **38/38 filas** procedentes de `recallsByVehicle`. **Esto no ha cambiado**: la consulta nueva produce un CSV separado de totales de campaña en `data/interim/e2/handoff_e3/recall_campaign_units_review.csv`.
- El CSV contiene: `campaign_number` (identificador API literal), `campaign_total_units` (valor a nivel de campaña), `status` (se espera `present`) y `source_endpoint` (`NHTSA_CAMPAIGN_NUMBER`). El archivo `recall_campaign_units_summary.json` contiene métricas agregadas, hora de consulta, procedencia y `not_loaded_to_c1=true`.
- `present` significa que el valor fue extraído y validado estructuralmente como **entero no negativo** por el script; **no demuestra exactitud factual de cada cantidad** ni que sean cantidades exclusivas de Toyota, porque campañas oficiales pueden cubrir Toyota y Lexus u otros modelos.
- Los PDF NHTSA 24V911 y 25V059 contienen totales de **70** y **40.922** unidades por campaña completa. **No usar esos valores para rellenar o contrastar automáticamente** sin conciliación aprobada del identificador de campaña (el PDF usa, por ejemplo, forma abreviada), fecha y alcance.
- **No** sumar el mismo `campaign_total_units` una vez por cada vehículo ni replicarlo en las 38 filas. Tampoco usarlo como cifra real de COPQ sin decisión de costos y granularidad de E3/P3.

## Condiciones de entrega a E3

1. Conservar archivo de unidades de campaña **separado**, con una fila por `campaign_number` y solo `status=present` apto para revisión.
2. E3 debe validar correspondencia exacta de las **16 claves** con `stg_recalls_nhtsa.csv`, ausencia de campañas faltantes, duplicadas y valores negativos; preservar relación de 38 asociaciones en estructura normalizada o tabla puente propuesta.
3. E3/P1 decide mediante contrato/ADR cómo modelar una campaña con múltiples vehículos y si corresponde modificar C1. Actualmente `fact_recall.campaign_number UNIQUE` + una FK `vehiculo_sk` **no permite conservar todas las relaciones sin cambio de diseño**.
4. E3/P2/P3 valida componentes, exclusiones Lexus y uso de cantidades de campaña en KPI, particularmente COPQ; evitar multiplicación por vehículos y por denominadores sintéticos.
5. E2 completa revisión muestral de campos estructurados y entrega archivos por canal acordado, sin subir CSV reales, textos narrativos o credenciales a GitHub. Registrar aceptación explícita de E3 antes de cerrar E2-06.

**Estado E2-06:** cobertura de unidades a nivel campaña **comprobada operacionalmente por el operador**; la salida auxiliar está generada localmente, pero **E3 no la ha aceptado aún**, PostgreSQL no se ha modificado y PR #2 continúa en borrador.

## Evidencias relacionadas

- `ops/evidencias/E2_STAGING_REAL_2026-11-25.md`
- `ops/evidencias/E2_ANALISIS_CONFLICTOS_RECALLS_2026-11-25.md`
- `docs/contratos/E2_E3_staging_v0_1.md`
