# Revisión técnica del Pull Request #2 — E2

**Fecha:** 2026-11-25. **Autoría de revisión:** asistencia técnica; validaciones de infraestructura y extracciones oficiales ejecutadas por el operador del proyecto.

**PR:** https://github.com/Tokito04/sig-toyota-calidad/pull/2  
**Rama:** `feat/e2-ingesta-calidad`  
**Estado recomendado:** mantener **borrador**, no fusionar todavía.

## Evidencia operativa recibida

| Subsistema | Evidencia | Conclusión |
|---|---|---|
| API NHTSA | 25 consultas, 200 complaints + 38 recalls estructurados, 6 consultas vacías, `errors=[]` | Extracción de lote real **comprobada por operador** |
| MongoDB Atlas | `dry-run=238`, operador confirma 238 documentos almacenados, 38 recalls y 200 complaints por diferencia | **Carga inicial comprobada por operador**, no inspeccionada directamente por el revisor |
| PDF Part 573 | 24V911, 25V059, `processed=2`, `failures=[]`; 2 y 7 entradas de vehículos; 4 y 7 páginas; hashes en evidencia | Tercer formato **procesado con PDFs reales** |
| Pruebas automatizadas | 11 pruebas iniciales de E2 y 5 pruebas PDF ejecutadas previamente en entorno local; tres tests HTTP 400 añadidos y dos tests adicionales de robustez | Ejecutar suite **actualizada** antes de aprobar; no confundir tests anteriores con el estado actual |
| CI | `.github/workflows/e2-tests.yml` programado para pytest Python 3.13 sin servicios | **Configurado, ejecución no confirmada** |

## Problemas técnicos identificados y correcciones incorporadas en este PR

### R-01 — Alta (corregido, falta regresión): interrupción ante fallos de red
**Antes:** `NHTSAClient.fetch()` llamaba `requests.Session.get()` fuera del bloque de manejo de excepciones, por lo que un `Timeout` o `ConnectionError` tras reintentos abortaba la extracción completa en vez de registrar la consulta fallida.

**Cambio:** envolver llamada GET en `try/except requests.RequestException` y elevar `NHTSAQueryError` con tipo de fallo, para que `scripts/run_e2.py` anote el error sin colapsar todo el lote. Nueva prueba `test_network_timeout_does_not_crash_collect`. **No reejecutada aún en la rama**.

### R-02 — Media (corregido, falta regresión): archivos CSV obsoletos
**Antes:** al ejecutar `run_e2.py --kind complaints` en la misma carpeta, podía permanecer un `recalls_clean.csv` de la corrida anterior. Esto podía engañar a E3 sobre el lote actual.

**Cambio:** eliminar **solo** el CSV de nombre controlado del tipo ausente al escribir una nueva salida. Nueva prueba `test_rerun_removes_old_csv_not_in_current_lot`. **No reejecutada aún en la rama**.

### R-03 — Alta (pendiente): revisión de datos y modelos en PDF
El parser indica `provisional_complete`, no verificación de cada modelo. Solo recibimos resumen por campaña, no el `vehicles` detallado de `pdf_campaigns.json`. Es necesario verificar manualmente qué vehículos se reconocen en los 2 y 7 bloques; `model_as_reported` puede no coincidir con la taxonomía de C1. La cifra de población es **TOTAL DE CAMPAÑA** y no se asigna a cada vehículo.

### R-04 — Alta (pendiente, integración E1): ausencia de narrativas validadas para GenAI
Por seguridad E2 **omite narrativas** en el flujo normal y MongoDB rechaza `summary_sanitized_provisional`. La IA de E1 requiere texto de entrada, pero no puede asumirse que una simple regex garantiza anonimización. Antes de unirse con E1 debe definirse una muestra de textos con revisión humana, tratamiento conforme a la política PII y acceso controlado. **No habilitar la carga de narrativas provisionales a Atlas**.

### R-05 — Media (pendiente, integración E3): claves y deduplicación
`record_id` está identificado por tipo + ID público + vehículo, útil para upsert en MongoDB; en cambio C1 tiene `fact_queja.odi_number UNIQUE` y `fact_recall.campaign_number UNIQUE`. E3 debe acordar reglas de agregación/selección por ID, enlazar dimensiones y evitar duplicar unidades de PDF al añadir recalls de API. No cambiar contrato congelado sin ADR.

### R-06 — Media (pendiente): muestra sesgada
Las 200 quejas se alcanzaron tras cinco consultas por el orden de modelos/años. La muestra de 200 **no representa de forma equilibrada** los cinco modelos ni los años 2023-2026. Se puede usar como demostración técnica, no para inferencias comparativas generales, salvo reconfiguración/muestreo documentado.

### R-07 — Alta (pendiente): seguridad, confidencialidad y pruebas
- Confirmar que la lista blanca de `component`, `external_id` y `model_as_reported` contiene solo datos apropiados, mediante inspección humana de una muestra; los filtros regex no certifican anonimato.
- El resultado de `pytest` después de las correcciones es **desconocido**. Se añadieron dos tests, de modo que la suite E2 actual tiene **16** funciones de prueba; la suite PDF tiene **5**, total previsto **21**, sujeto a confirmación mediante ejecución.
- Revisar índice único `record_id` en Atlas y permisos de usuario de base de datos; nunca publicar `.env`, cadenas de conexión, raw PDFs o textos personales.
- El flujo CI en GitHub Actions está definido sin secretos, pero **no se han observado ejecuciones asociadas a la última modificación**.
- Al fusionar, revisar divergencia entre los documentos operativos modificados tanto en `main` como en la rama E2. El estado de merge en GitHub puede exigir resolver conflictos; no forzar escritura en `main`.

## Criterios de aceptación del PR

1. [ ] `python -m pip install -r requirements-e2.txt` y `python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py` ejecutan con todos los tests aprobados.
2. [x] Evidencia real de 200 quejas + 38 recalls desde NHTSA.
3. [x] Confirmación del operador de 238 documentos en Atlas, incluidos 38 recalls.
4. [x] Dos PDF oficiales procesados con `failures=[]`, hashes, fechas y total de campaña.
5. [ ] Verificación humana de la lista `vehicles` del JSON de PDF y controles PII sobre salidas estructuradas.
6. [ ] Decisión E1/E2 para narrativas permitidas a GenAI sin divulgar datos personales.
7. [ ] Criterios E3 de `odi_number`, `campaign_number` y reconciliación de C1/C2.
8. [ ] Resolver cualquier conflicto con `main` y comprobar CI antes de pasar de draft a ready.

**Conclusión de revisión:** la prueba de concepto E2 **funciona con fuentes reales y persistencia**. Los bloqueos restantes son principalmente validación de datos, integración/seguridad y regresiones; el PR debe permanecer en borrador. No equivale a afirmar que toda E2 esté concluida.

## Actualización de regresión informada por operador — 2026-11-25

El operador ejecutó en rama `feat/e2-ingesta-calidad`, con Python **3.13.15**:

```bash
python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py
```

Salida exacta proporcionada:

```text
..................... [100%]
21 passed in 0.18s
```

**El criterio de aceptación #1 se considera satisfecho para la ejecución local comunicada**: se ejecutaron satisfactoriamente los 21 tests, incluidos manejo de timeouts y borrado de CSV obsoletos. Se trata de evidencia de terminal proporcionada por el operador; el revisor no ejecutó esos tests sobre la máquina del operador, ni tiene todavía el SHA local exacto de la ejecución.

**Estado comprobado del PR en GitHub:** sigue `draft` y sin fusionar. La rama difiere de `main` (51 commits adelantada, 7 detrás, según comparación del repositorio); GitHub expone `mergeable=false`. El mero estado de divergencia no identifica por sí solo cuáles líneas entran en conflicto. No realizar merge hasta reconciliar especialmente `ops/01_CONTEXTO_CONTINUIDAD.md` (modificado en ambas ramas).

**CI remoto:** la consulta de ejecuciones asociadas al HEAD del PR no devolvió corridas confirmadas; la validación de GitHub Actions sigue separada de los 21 tests locales ya comprobados.

**Bloqueos restantes de fusión:** lectura manual del arreglo `vehicles` extraído de PDF y auditoría de PII, acuerdo con E1 sobre texto de GenAI, conciliación de identificadores/campañas con E3, CI y sincronización de rama. No cambiar el estado de `draft` ni fusionar sin resolver estos puntos.

## Seguimiento de privacidad — 2026-11-25
El operador confirma explícitamente que los datos extraídos de los PDF oficiales **no poseen datos personales**. Se considera atendido el control de privacidad de esta salida **con evidencia declarada por operador**, no con inspección directa del asistente. El criterio #5 de aceptación queda **parcialmente resuelto**: aún se requiere validar el contenido y la correspondencia modelo/año del arreglo `vehicles` (2 entradas en 24V911, 7 en 25V059), además de las integraciones E1/E3. La privacidad de la colección NHTSA de MongoDB no se declara auditada a partir de esta confirmación. El PR permanece borrador.

## Cierre de la comprobación de vehículos PDF — 2026-11-25
El usuario facilitó las entradas `vehicles` de ambos PDF y se compararon con los informes oficiales, página a página. Coincidencia **9/9** en marca/modelo/años, con 2/2 para `24V911` (RAV4 2024, Lexus NX 2025) y 7/7 para `25V059` (Camry Hybrid 2025, Lexus NX250/NX350/NX350h 2025 y Lexus RX350/RX350h/RX500h 2024–2025). No aparecen datos personales en el JSON aportado; el operador ya corroboró privacidad. Se satisfacen la verificación de modelo/año y el control de privacidad del criterio de aceptación #5 **para estos dos PDF**.

**Detalle de evidencia:** `ops/evidencias/E2_VALIDACION_VEHICULOS_PDF_2026-11-25.md`. Las palabras clave `brakes,steering` para 24V911 no indican dos defectos independientes: `steering knuckle` es parte de la descripción mecánica de esta campaña. La clasificación gerencial debe validarse con P2/E3.

**Pendientes que no se resuelven por el cotejo:** compatibilidad de IDs de campañas con C1/API, política de narrativas para E1 y GenAI, sincronización y resolución de conflictos con `main`, estado CI. PR #2 continúa draft sin fusionar.

## Confirmación de CI remoto (actualización)
Consulta del HEAD `896b2405bf7e9b5623130de7e09bc2f9458729d9` mediante GitHub Actions: workflow `E2 - tests offline` con **`status=completed`, `conclusion=success`**. Esto cierra el pendiente de ejecución remota de pruebas para ese HEAD, además de la evidencia de 21 pruebas locales exitosas. Para commits posteriores, el estado debe volver a verificarse.

**Pendientes reales de aprobación E2:** auditoría muestral de campos NHTSA/Mongo, evidencia de índice y permisos Atlas, entrega formal del contrato/mapeo a E3, decisión compartida E1 sobre narrativas de GenAI y aceptación del PR. Sin cambios funcionales adicionales requeridos por el resultado CI.

## Controles de MongoDB Atlas confirmados por operador — 2026-11-25
El operador confirma que **el usuario de base de datos tiene únicamente los permisos necesarios** y que `record_id` **es único**. Ya había confirmado 238 registros persistidos (38 recalls). Estos dos controles técnicos se consideran satisfechos **según verificación del operador**; no se recibieron la definición completa de índice, nombres de roles ni los resultados de comandos administrativos, por lo cual no afirmar auditoría independiente de Atlas. Nunca registrar cadena de conexión ni secretos.

**Pendientes del PR actualizados:** auditar muestra estructurada NHTSA/Mongo en privacidad; completar ficha técnica de API si se considera criterio de E2-01; entregar a E3 esquema y política de IDs/granularidad; acordar con E1 política para narrativas GenAI. La carga y controles básicos Atlas ya no deben figurar como bloqueantes en resúmenes vigentes.

## Preparación de interfaz E2→E3 — 2026-11-25
Se redactó `docs/contratos/E2_E3_staging_v0_1.md` a partir de C1/C2 reales y salida E2, con controles explícitos de ODI/campaña `UNIQUE`, granularidad por vehículo, fechas nulas, taxonomía pendiente y campos de texto excluidos. El exportador `scripts/export_e2_e3.py` produce CSV de staging y un reporte de conflictos de claves naturales; acepta metadatos PDF opcionales en salida contextual. Se agregaron 7 pruebas y configuración CI.
**Estado:** diseño/implementación propuestos, no hay constancia aún de ejecución sobre el JSONL real de 238 registros ni aceptación E3. Antes de aprobar PR #2: ejecutar pruebas nuevas, validar conteos y conflictos del manifiesto, auditoría muestral PII y acordar mapeo C1/ADR con E3. No cargar directamente las filas de staging en SQL C1.

## Validación CI del contrato E2→E3 — 2026-11-25
GitHub Actions `E2 - tests offline` run `45707995477`, commit `c74a403e446b8c5be518847a421293acd258e367`: estado `completed` y conclusión `success`; log del paso `Run offline tests`: **`28 passed in 0.51s`**. Incluye 7 pruebas nuevas para el contrato de staging. No se han ejecutado los datos **reales** de 238 registros contra `scripts.export_e2_e3`; E2-06 no está aceptado aún. No equiparar éxito de CI a un `INSERT` SQL o aprobación de P1/E3.

## E2→E3 — exportador ejecutado con datos reales (2026-11-25)
El usuario confirmó ejecución del staging: **200 quejas + 38 recalls**, **2 campañas y 9 vehículos PDF**, con **8 claves naturales en conflicto**. La herramienta reportó `ready_for_direct_c1_load=false`, **intencional por contrato**; no falló la exportación. Evidencia `ops/evidencias/E2_STAGING_REAL_2026-11-25.md`.
Para concluir E2-06 deben inspeccionarse `conflicts_per_type`, `null_counts` y los 8 grupos sin publicar los IDs, definir solución C1 junto a E3 y obtener aceptación del paquete. No alterar C1 ni fusionar PR #2 automáticamente.

## Hallazgo posterior: conflictos reales multivehículo y campo de unidades (2026-11-25)
La ejecución de staging real determinó **8 identificadores de recalls repetidos (30/38 filas), 0 ODI repetidos**, y **38/38 cantidades de unidades afectadas nulas**. Los ocho grupos tienen un único componente en cada grupo; las filas representan asociaciones a distintos vehículos. Se confirmó en los ejemplos oficiales que `recallsByVehicle` puede omitir el campo de unidades mientras `campaignNumber` lo ofrece como `PotentialNumberofUnitsAffected`, grafía diferente de la que usa E2. No se ha comprobado aún contra las 16 campañas Toyota del lote.

**Riesgos abiertos:** incompatible `campaign_number UNIQUE` + un `vehiculo_sk` de C1 para múltiples modelos; ausencia de unidades invalidaría costo de recall en C2 si se interpreta como cero. Recomendación: consulta por campaña distinta, tabla puente propuesta con aprobación de ADR P1, salida de unidades solo a grano campaña y no realizar INSERT directo ni completar PDF automáticamente. Evidencia y fuentes oficiales `ops/evidencias/E2_ANALISIS_CONFLICTOS_RECALLS_2026-11-25.md`.

## CI de diagnóstico por campaña — 2026-11-25
GitHub Actions run `45710411808`, commit `f7090786779c82a6e6778b791aa59f75060a6e4d`: **`34 passed in 0.51s`**, `completed/success`. Se agregaron seis pruebas de lectura controlada `campaignNumber`, sin guardar narrativas ni texto libre. **Todavía no se ha probado el endpoint con las 16 campañas Toyota del usuario** ni se han recuperado cifras reales de unidades; el resto de reglas de integración y ADR sigue pendiente.

## Resolución de cobertura en campañas reales (2026-11-25)
La ejecución real de `scripts.probe_recall_units_e2` comunicada por el operador dio **`16/16 present`**, con **cero** missing/no_record/inconsistent/unexpected_campaign/api_error y `not_loaded_to_c1=true`. Se confirma la disponibilidad del campo `PotentialNumberofUnitsAffected` a grano de campaña en el endpoint adicional, eliminando la **incertidumbre de disponibilidad de fuente**, pero **no** corrigiendo de manera automática los 38 nulos del staging `recallsByVehicle`. El CSV auxiliar `recall_campaign_units_review.csv` conserva 16 filas independientes de las 38 asociaciones vehículo–campaña. Sin valores individuales aportados, no se afirma que fueron cotejados manualmente contra PDF ni que todos sean positivos (solo no negativos según validador).

**Bloqueos restantes:** E3/P1 debe aceptar la granularidad y reglas de 1 campaña:N vehículos y evaluar cambio de C1/C2 mediante ADR; E2 debe revisar privacidad muestral y entregar archivos por canal seguro, sin commit de CSV reales. Ver `ops/evidencias/E2_COBERTURA_UNIDADES_CAMPANAS_2026-11-25.md`.

## Nuevos hallazgos de auditoría directa de 238 CSV (2026-11-25)
Se revisaron directamente los CSV aportados por operador: 200 quejas, 38 recalls, 238/238 `record_id` válidos/únicos, 200 ODI, 16 campañas. Sin coincidencias de patrones EMAIL/PHONE/VIN/ADDRESS ni narrativas; **no se afirma auditoría total de la colección MongoDB**. Anomalías:
- **38/38 recalls sin `component`** por diferencia de mayúsculas: API devuelve `Component`, limpiador anterior solo aceptaba `component`/`components`. Cambio de código y test agregados. **Se necesita nueva extracción y conciliación**, no basta con fusionar el PR.
- **1 fecha `1969-12-31` de incidente** en Camry 2023 (fecha de presentación `2026-01-27`), potencial centinela; pendiente corroboración del origen y política `NULL`.
- **38/38 unidades vacías en el CSV original** aunque el script de campañas encontró cantidades para 16/16 campañas; los totales deben mantenerse separados por campaña.
- Sesgo: 175/200 quejas Corolla 2023–2025, 25/200 Camry 2023; no generalizar por todos los modelos.
Evidencia: `ops/evidencias/E2_AUDITORIA_CSV_ESTRUCTURADOS_2026-11-25.md`.
**Pendiente:** completar validación CI del parche, regenerar recalls en salida paralela, revisar corrección de fecha y aprobar contrato/relación con E3/P1.
