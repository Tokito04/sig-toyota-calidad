# E2→E3 — Diagnóstico real de colisiones y cantidades ausentes en recalls

**Fecha:** 2026-11-25  
**Origen de los resultados:** operador E2 ejecutó lectura estadística local de `manifest_e2_e3.json` y `stg_conflictos_c1.csv`. El asistente no inspeccionó los 238 registros ni obtuvo las claves reales de las campañas.

## Datos comunicados

```text
Conflictos por tipo: {'complaints': 0, 'recalls': 8}
Valores nulos:
  complaints: fecha_queja=0, fecha_incidente=0, number_of_injuries=0, number_of_deaths=0
  recalls: fecha_reporte=0, units_affected_source=38
Conflicto | tipo    | filas | vehículos distintos | componentes distintos
1         | recalls | 2     | 2                  | 1
2         | recalls | 2     | 2                  | 1
3         | recalls | 5     | 5                  | 1
4         | recalls | 2     | 2                  | 1
5         | recalls | 3     | 3                  | 1
6         | recalls | 3     | 3                  | 1
7         | recalls | 9     | 9                  | 1
8         | recalls | 4     | 4                  | 1
```

## Diagnóstico calculado sin revelar identificadores

| Métrica | Resultado | Interpretación |
|---|---:|---|
| Quejas de staging | 200 | No hay choques de `odi_number` en el lote |
| Recalls de staging | 38 | 38 asociaciones vehículo–campaña, **no necesariamente 38 campañas distintas** |
| Identificadores naturales de recalls duplicados | **8** | 8 campañas asociadas a más de un vehículo |
| Registros de recalls dentro de los 8 grupos | **30** | `2+2+5+2+3+3+9+4` |
| Registros de recalls en grupos de una sola fila | **8** | `38−30` |
| Campañas naturales distintas en el lote E2 | **16** | 8 identificadores repetidos + 8 identificadores individuales, **según la cadena exacta de la API** |
| Filas excedentes si se exige una sola por campaña | **22** | `38−16`; no son necesariamente errores ni deben eliminarse |
| Grupos duplicados con distinto componente | **0** | En los 8 grupos se observó `distinct_components=1` |
| Recalls sin `fecha_reporte` | **0** | El staging contiene fecha en los 38, falta verificar representación en casos dudosos |
| Recalls sin `units_affected_source` | **38/38** | Es un vacío de cobertura **total** para el KPI COPQ, no indica 0 afectados |
| Quejas sin fechas/lesiones/fallecimientos en staging | **0** | Cero nulos reportados por E2 en estos cuatro campos; no valida semánticamente los valores de origen |

**Importante:** `record_id` es único en E2/Mongo; los conflictos son de la **clave de negocio que impone C1** (`campaign_number TEXT UNIQUE`), no duplicados técnicos de `record_id`. Los 30 registros agrupados representan múltiples relaciones campaña–vehículo; descartar 22 filas sin otra representación perdería asociaciones. Estos conteos dependen de la versión del lote y de la forma literal de la clave API.

## Razón probable de 38 cantidades ausentes — comprobación de documentación oficial

El limpiador E2 `src/clean/nhtsa_clean.py` contiene:

```python
"units_affected": nonnegative_int(source.get("potentialNumberOfUnitsAffected"))
```

El endpoint actual de E2 `/recalls/recallsByVehicle` se consulta por marca/modelo/año. La muestra JSON **oficial** publicada por NHTSA de ese endpoint no tiene campo de unidades afectadas. La muestra del endpoint oficial **`/recalls/campaignNumber`** sí tiene el campo con la grafía **`PotentialNumberofUnitsAffected`** (P mayúscula y `of` minúscula), diferente de la clave que busca E2. Por tanto, hay **dos hipótesis fundamentadas**: diferencia de endpoint y diferencia de capitalización de la clave. Esto **explica plausiblemente** los 38 nulos, pero **todavía no se ha consultado el endpoint de campaña para las 16 campañas del lote Toyota**.

Fuentes oficiales:
- Catálogo de endpoints NHTSA: https://www.nhtsa.gov/nhtsa-datasets-and-apis
- Ejemplo `recallsByVehicle` NHTSA: https://api.nhtsa.gov/recalls/recallsByVehicle?make=acura&model=rdx&modelYear=2012
- Ejemplo `campaignNumber` NHTSA con `PotentialNumberofUnitsAffected`: https://api.nhtsa.gov/recalls/campaignNumber?campaignNumber=12V176000

**Propuesta técnica para E2 (pendiente de implementar y ejecutar):**
1. Examinar sin exponer textos libres los **nombres de campos** del endpoint por campaña para algunas claves API reales; conservar identificadores fuera de repositorio y logs públicos.
2. Si se confirma, realizar enriquecimiento **por campaña distinta (máximo 16 consultas si el lote no cambia)**, solo con identificación validada, cantidad total y procedencia/fecha. Validar un valor único no negativo por campaña; no copiar resúmenes, contactos ni VIN.
3. Conservar cantidad a **nivel de campaña**, en tabla separada; **nunca** copiar una misma cifra a cada una de sus filas de vehículo ni sumarla repetidamente. Verificar coherencia con PDFs únicamente si campaña y alcance coinciden tras mapeo validado; 70 y 40.922 no se interpolan.
4. No sobreescribir el `units_affected_source` nulo ya entregado, sin nueva evidencia/versionado y aprobación de E3/P1.

## Propuesta a E3 / P1

**Opción recomendada para debate de ADR:** entidad de campaña con **una fila por `campaign_number`** y relación o tabla puente de **muchos vehículos por campaña**, con tabla de correspondencia de IDs y fechas controladas. Las 16 campañas distintas pueden respaldar 38 asociaciones vehículo–campaña, preservando componente y año.

El C1 congelado admite una sola `vehiculo_sk` por fila en `fact_recall`, además de `campaign_number UNIQUE`. La opción anterior necesita diseño SQL acordado, eventual ADR y revisión de C2. **No** se aplica en PR #2.

**Cuidado con KPI:** `vw_tiempo_deteccion` depende del vínculo con vehículo y categoría, y `vw_copq` utiliza `unidades_potenciales`. Sin un modelo de asociación y cantidades a grano correcto, podrían desaparecer recalls de comparaciones o multiplicarse costos. No presentar COPQ de recall como observado/0 mientras las cantidades sean `NULL`.

## Pendientes y estado

- [x] Clasificación de 8 conflictos por tipo: **solo recalls**, sin conflictos ODI.
- [x] Cuantificación de campañas naturales: **16**, asociaciones: **38**, grupos multi-vehículo: **8**.
- [x] Identificado bloqueo de campo `units_affected_source` en 38/38 y posible motivo en fuentes oficiales.
- [ ] Confirmación sobre las 16 campañas **reales** del endpoint `campaignNumber` y cobertura de unidades (sin texto libre).
- [ ] Aprobación del modelo lógico campaña↔vehículo y de cómo ajustar C1/C2 (responsabilidad E3/P1).
- [ ] Auditoría muestral de privacidad de campos NHTSA/Mongo.
- [ ] Entrega y aceptación formal de paquete por E3.

**No se ha escrito nada en PostgreSQL ni se ha modificado el contrato C1 congelado.** El PR #2 sigue en borrador.
