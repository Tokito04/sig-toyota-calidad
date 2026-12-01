# Checklist de ejecución rápida — Sistema + Power BI
**Actualizado:** 2026-12-01. Esta sección es el estado vigente; los registros fechados más abajo se conservan como historial y pueden contener estados superados.

## Estado general de integración
- [x] P1 — PR #1 fusionado en main; C1/C2 preservados y P4 identificado como sintético.
- [x] E2 — PR #2 fusionado; E2-01 a E2-06 cerrados para el MVP. Atlas confirmado por operador, no auditado independientemente desde esta sesión.
- [x] E3 — PR #3 fusionado; desarrollo funcional congelado; CI y reproducción Supabase documentados por E3.
- [x] E1 — PR #5 fusionado; flow Prefect, clasificador/baseline y alertas integrados.
- [ ] E4 — Power BI: PBIX, tres páginas, medidas, refresh, capturas y aceptación del Gold pendientes de evidencia.
- [ ] Aceptación integral — demostración reproducible y aceptación P1/P2/P3/E4 pendiente.

## E1 — Integración, Prefect, IA y automatización
- [x] E1-01 Implementar flow Prefect con etapas E2→Mongo→E3→alertas, logs y manejo de fallos. **Limitación:** programación persistente --serve no demostrada.
- [ ] E1-02 Ejecutar proveedor/modelo GenAI real sobre lote revisado. Implementación y pruebas con proveedor falso completadas; no hay invocación real.
- [ ] E1-03 Etiquetar muestra humana y evaluar baseline/GenAI. La evaluación prevista de 150 quejas no se realizó.
- [x] E1-04 Generar alertas sobre Gold real: 26 tickets (14 ALTA, 12 MEDIA). **Pendiente:** calibrar umbrales con P2/P3; no hay notificaciones externas.
- [x] E1-05 Ejecutar flow completo en modo seguro: E2 real → Mongo dry-run → preflight E3 → alertas. **No equivale a escrituras reales ni a operación programada.**
- [x] E1-06 Documentar contratos, evidencia y limitaciones. Actualización vigente: docs/gestion/ESTADO_INTEGRACION_2026-12-01.md.

Evidencia: ops/evidencias/E1_E2E_2026-11-26.md, ops/evidencias/E1_ALERTAS_GOLD_REAL_2026-11-26.md; PR #5 y CI runs 45921507115 / 45921507058.

## E2 — Ingesta y privacidad
- [x] E2-01 API NHTSA y ficha técnica documentadas.
- [x] E2-02 Lote MVP: 200 quejas y 38 asociaciones recall; muestra no representativa.
- [x] E2-03 Dos PDF Part 573 oficiales, nueve entradas cotejadas.
- [x] E2-04 Saneamiento y revisión de privacidad del lote evaluado, incluidos 14 componentes de recall; no afirmar anonimización absoluta.
- [x] E2-05 Carga/actualización MongoDB Atlas confirmada por operador; conteo/valores posteriores no auditados independientemente.
- [x] E2-06 Paquete v3 validado y aceptación operativa de E3 comunicada por usuario; E3 v4 conserva originales y normaliza con catálogo/cola de revisión.
- [ ] Seguimiento opcional: evidencia independiente posterior de conteos y componentes Atlas, sin exponer URI ni documentos personales.

## E3 — PostgreSQL, sintéticos y Gold
- [x] E3-01 C1/C2 y propuesta P4 integrados mediante PR #1.
- [x] E3-02 Migraciones y modelo PostgreSQL/Supabase implementados; reproducción reportada por operador.
- [x] E3-03 Datos sintéticos/externos y supuestos documentados; no equivalen a datos internos observados.
- [x] E3-04 Paquete E2 v4 procesado: 3.197 quejas, 56 asociaciones recall y 25 campañas según evidencia E3.
- [x] E3-05 Vistas y Gold extendido generados; 16 CSV y manifiestos.
- [x] E3-06 Tratamiento de NULL/ausencias y limitaciones documentadas. No existen garantías, COPQ ni parque activo observados.
- [x] E3-07 Exportación Gold y contrato E3→E4 documentados.
- [ ] Pendiente metodológico: ocho casos multicomponente, quejas OTRO, detecciones sin pareja y denominadores legacy requieren decisión/explicación, no imputación automática.
- [ ] E4 debe aceptar el consumo del Gold y demostrar el dashboard.

## E4 — Power BI
- [ ] E4-01 Acordar y validar el release Gold de entrada; respetar manifest, hashes y advertencias.
- [ ] E4-02 Página 1: visión ejecutiva con KPI disponibles.
- [ ] E4-03 Página 2: quejas, severidad, modelo/componente y segmentadores.
- [ ] E4-04 Página 3: COPQ/retrabajo/priorización, sin presentar escenarios condicionales como costos reales.
- [ ] E4-05 Medidas DAX, relaciones, BLANK/NULL, filtros, drill-through si aplica y refresh con Gold real.
- [ ] E4-06 Entregar PBIX, instrucciones, capturas y aceptación del consumidor.
- [ ] No se encontró rama/PR E4 ni PBIX versionado en la revisión del 01/12/2026; confirmar si el artefacto se mantiene fuera de Git.

## Criterios de listo conjuntos
- [x] Tres estructuras/formatos procesados en E2: API/JSON, CSV y PDF.
- [x] MongoDB Atlas cargado según confirmación del operador; falta demo independiente actualizada.
- [x] PostgreSQL/Supabase y Gold implementados; reproducción reportada por E3.
- [x] Flow Prefect y logs ejecutados en modo seguro.
- [ ] GenAI real ejecutado y salida evaluada por humanos, o limitación formalmente aceptada.
- [x] Alertas evaluadas sobre Gold real; umbrales aún provisionales.
- [ ] Power BI con tres páginas, KPI, filtros, refresh y evidencia.
- [ ] Demostración integral, documento académico final y aceptación del equipo.

## Registro de avance
| Fecha | ID | Ejecutor real | Evidencia (commit / captura / log) | Resultado |
|---|---|---|---|---|
| — | — | — | — | Pendiente |

> No incluir secretos, rutas privadas, datos personales ni narrativas sin saneamiento en este registro. Los seis roles del proyecto permanecen en los documentos académicos originales; este seguimiento refleja trabajo operativo real.

## Registro de avance E2 — 2026-11-25
| Fecha | ID | Ejecutor real | Evidencia | Resultado |
|---|---|---|---|---|
| 2026-11-25 | E2-01 | E2 (desarrollo asistido) | `src/extract/nhtsa_api.py`, `tests/test_e2_pipeline.py` | Cliente API programado, respuestas simuladas probadas; **API real pendiente** |
| 2026-11-25 | E2-02 | E2 (desarrollo asistido) | `scripts/run_e2.py` | Exportación y límites preparados; **200 quejas reales pendientes** |
| 2026-11-25 | E2-03 | E2 (desarrollo asistido) | `src/extract/pdf_context.py` | Inspección PDF probada con PDF de prueba; **fuente oficial pendiente** |
| 2026-11-25 | E2-04 | E2 (desarrollo asistido) | `src/clean/nhtsa_clean.py`, 11 pruebas offline | Lista blanca/deduplicación funcional en pruebas; **auditoría de PII real pendiente** |
| 2026-11-25 | E2-05 | E2 (desarrollo asistido) | `src/load/mongo_loader.py` | Validación y modo dry-run probados; **Atlas real pendiente** |
| 2026-11-25 | E2-06 | E2 (desarrollo asistido) | `docs/gestion/E2_GUIA_EJECUCION.md` | Contrato de salida documentado; **E3 debe aceptar con datos reales** |

**Nota histórica (estado inicial del 25/11):** en ese momento las casillas E2-01...E2-06 requerían validación externa adicional. No confundir un test unitario exitoso con extracción, conexión o integración real.

## Evidencia E2 adicional — 2026-11-25 (extracción real)
| Fecha | ID | Ejecutor real | Evidencia | Resultado |
|---|---|---|---|---|
| 2026-11-25 | E2-01 | E2 (ejecución local por usuario) | Manifiesto copiado en conversación; comando de NHTSA con 25 consultas | **Conexión real comprobada**, pero 5 HTTP 400 de recalls requieren clasificación; se implementó corrección pendiente de reejecución |
| 2026-11-25 | E2-02 | E2 (ejecución local por usuario) | `raw_records_read_in_memory=282`, `clean_records=238` | Lote real generado; **todavía desconocido el desglose de las quejas y recalls**; no afirmar que hay 200 quejas |
| 2026-11-25 | E2-04 | E2 (desarrollo asistido) | `src/extract/nhtsa_api.py`, `scripts/run_e2.py`, `tests/test_e2_pipeline.py` | Respuestas 400 vacías reconocidas y diagnóstico añadido; **3 pruebas nuevas pendientes de ejecutar** |

No subir CSV reales a GitHub. Tras repetir prueba con rama actualizada, registrar `unique_records_per_kind`, `empty_queries_count`, `errors` y resultado del dry-run sin exponer narrativas.

## Confirmación de salida real E2 — 2026-11-25 19:44:54 UTC
| Fecha | ID | Evidencia verificada | Estado actualizado |
|---|---|---|---|
| 2026-11-25 | E2-01 | 25 consultas reales; 6 respuestas vacías clasificadas, sin aviso de errores | **Consulta NHTSA real comprobada**; quedan revisión de campos y pruebas de regresión |
| 2026-11-25 | E2-02 | 200 quejas reales procesadas y 38 recalls; 44 quejas excluidas por límite | **Meta numérica alcanzada**; advertir sesgo del orden de muestreo |
| 2026-11-25 | E2-04 | 0 duplicados, 0 descartes por ID; narrativas excluidas por defecto | **Limpieza estructural en producción de archivos comprobada**; falta auditoría PII manual |
| 2026-11-25 | E2-05 | `python -m scripts.load_mongo_e2` → `{'mode': 'dry-run', 'valid_records': 238}` | **Prevalidación comprobada**; carga y consulta real en Atlas pendientes |

Registro de evidencia detallado: `ops/evidencias/E2_EXTRACCION_REAL_2026-11-25.md`. El resultado de pytest después de los tres tests nuevos **no fue proporcionado**, por lo que no declararlo superado.

## Confirmación operativa Mongo — 2026-11-25
| Fecha | ID | Evidencia | Estado |
|---|---|---|---|
| 2026-11-25 | E2-05 | Usuario comunica que carga real a MongoDB Atlas terminó sin problemas; lote anterior dry-run 238 | **Carga reportada exitosa**, aún sin salida `submitted/matched_by_id` ni conteo verificado en Atlas |

Antes de cerrar E2-05, obtener evidencia no sensible del resultado `mode=write`, `submitted`, `matched_by_id`; verificar en MongoDB Atlas la colección `sig_toyota.nhtsa_clean`, conteos por `record_type` y el índice único `record_id`. No copiar cadena de conexión ni documentos enteros.

## E2-05 — Hito de persistencia confirmado (2026-11-25)
- **[x]** Carga inicial de documentos estructurados a MongoDB Atlas: **238 documentos** en total, **38 recalls y 200 quejas** (quejas inferidas por diferencia), confirmado por quien operó el clúster.
- **[ ]** Verificar documentalmente existencia y unicidad del índice `record_id`, y compartir salida no sensible de `submitted/matched_by_id` si se conserva.
- **[ ]** Auditoría de campos personales, pytest actualizado, tercera fuente PDF y aceptación del esquema por E3.

La comprobación de los conteos es evidencia aportada por el operador, no una consulta a Atlas desde esta sesión. **E2-05: carga completada; controles de cierre pendientes.**

## E2-03 — avance procesamiento de documentos PDF (2026-11-25)

- [x] Identificadas y documentadas dos fuentes PDF oficiales Part 573 (24V911 y 25V059) relevantes para el estudio Toyota; ver `docs/fuentes/E2_fuentes_pdf_nhtsa.md`.
- [x] Implementado extractor de metadatos PDF Part 573, descargador limitado a NHTSA y exportación segura JSON/CSV.
- [x] Cinco pruebas locales `tests/test_pdf_recalls_e2.py` exitosas con PDF **sintéticos**; ejecución de CLI sobre ambos fixtures exitosa. Ver `ops/evidencias/E2_PDF_PRUEBAS_2026-11-25.md`.
- [ ] Descargar y procesar los dos PDF **oficiales** con `python -m scripts.run_pdf_e2 --download --rights-reviewed`, guardar salida no sensible.
- [ ] Revisar exactitud de campañas, fechas, modelos, población **a nivel de campaña** e integridad del saneamiento; registrar hashes.
- [ ] Validar junto a E3 unión opcional con los registros API, sin contar una campaña dos veces.

**E2-03 sigue PARCIAL**: construir un parser con tests sintéticos no prueba el tercer formato real. El usuario solicitó iniciar por PDF y **después revisar PR #2**.

## E2-03 — validación real PDF confirmada por operador (2026-11-25)
- [x] Ejecutado `python -m scripts.run_pdf_e2 --download --rights-reviewed`: 2 informes NHTSA Part 573 procesados con `failures=[]` (24V911 y 25V059).
- [x] Verificados mediante CSV compartido: fechas, fabricante, 70 y 40.922 como **población total por campaña**, 2 y 7 entradas de vehículos, 4 y 7 páginas y hashes SHA-256 de origen.
- [ ] Revisar manualmente `pdf_campaigns.json` para aprobar el significado de cada modelo/año y confirmar ausencia de campos personales; no subir su texto completo ni los PDF.
- [ ] Conciliar campañas PDF ↔ API con E3 para impedir doble conteo.
**E2-03: procesamiento del tercer formato REAL demostrado; validación analítica/PII y unión con E3 pendientes.** Documentar en `ops/evidencias/E2_PDF_PRUEBAS_2026-11-25.md`.

## Revisión de PR #2 — 2026-11-25
- [x] Revisión estática realizada; informe `docs/gestion/E2_REVISION_PR2_2026-11-25.md`.
- [x] Corregido el manejo de desconexión/timeouts NHTSA y stale CSV en nuevas ejecuciones parciales (código en rama).
- [x] Añadidos dos tests nuevos y flujo de CI para ejecutar pruebas offline sin secretos.
- [ ] Confirmar ejecución de **21 tests actuales** (`16 E2 + 5 PDF`) y estado CI.
- [ ] Comprobar salida `vehicles` real de `pdf_campaigns.json` y seguridad de campos.
- [ ] Coordinar narrativas y privacidad con E1, y compatibilidad de IDs/totales con E3.
- [ ] Resolver posible divergencia/conflicto de archivos `ops/` con `main` antes de fusionar.
**PR #2 en draft; la revisión no implica aprobación de fusión.**

## Evidencia 21/21 tests E2 — 2026-11-25

- [x] **Regresión local completa:** `python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py` en Python 3.13.15, salida proporcionada por operador: `21 passed in 0.18s`.
- [x] Tests de manejo de errores HTTP/timeout y CSV obsoletos incluidos en las pruebas ejecutadas.
- [ ] Confirmación de corrida remota GitHub Actions para ese commit (no encontrada al consultar HEAD).
- [ ] Reconciliar rama E2 divergente de `main` y el conflicto de documentación operativa antes de fusionar.
- [ ] Auditoría manual de `vehicles`/PII de PDF e interfaz con E1/E3.

La verificación anterior que registraba las 21 pruebas como «pendientes» queda **superada por esta evidencia**. No confundir las pruebas locales completadas con aprobaciones del contrato de datos o CI.

## Confirmación adicional de privacidad PDF — 2026-11-25
- [x] **Salida PDF sin datos personales según revisión manual declarada por el operador**; se registra en `ops/evidencias/E2_PDF_PRUEBAS_2026-11-25.md`.
- [ ] **Todavía pendiente** revisar la exactitud de los modelos y años en el arreglo `vehicles` de `pdf_campaigns.json`; ausencia de PII no demuestra exactitud de la extracción.
- [ ] Validar la unión y alcance de campañas contra C1/C2 con E3 y la política de texto libre con E1.
**Alcance:** esta confirmación es del archivo de salida PDF mencionado en la conversación, no una auditoría global de todos los documentos de MongoDB o de otras fuentes.

## E2-03 — cotejo PDF oficial terminado (2026-11-25)
- [x] **9/9 vehículos** en el JSON cotejados con PDFs oficiales: 24V911 2/2, 25V059 7/7, sin discrepancias de modelo ni año/rango.
- [x] Fechas, fabricante, 4/7 páginas y cifras totales de campaña contrastadas.
- [x] Privacidad del JSON: sin datos personales observados en el JSON aportado y revisión manual confirmada por operador.
- [ ] Integración conceptual con E3: campaña, reglas de deduplicación, modelos fuera del alcance Toyota, clasificación de componentes y C1/C2.
- [ ] Política de acceso a narrativas para GenAI de E1, sin incorporar textos personales a Mongo.
**E2-03 — COMPLETADA** como fuente PDF no estructurada, con extracción real, cotejo de sus 9 entradas y evidencia. Ver `ops/evidencias/E2_VALIDACION_VEHICULOS_PDF_2026-11-25.md`. No implica cierre de todo E2 ni fusión de PR #2.

## Sincronización de ramas main → E2 — 2026-11-25
- [x] Revisadas las diferencias desde el ancestro común: solo `ops/01_CONTEXTO_CONTINUIDAD.md` se modificó en ambas ramas (cambios de notas históricas agregadas).
- [x] Se preservaron los anexos históricos íntegros de ambas ramas en `ops/historico/E2_NOTAS_DE_RAMAS_2026-11-25.md` y se consolidó `ops/01_CONTEXTO_CONTINUIDAD.md` con el estado operativo vigente.
- [x] Se incorporó `main` **a la rama E2**, con commit de integración `fcd0268a13aced5ee60e87d5f945528e4be8cad3`, sin modificar `main`.
- [x] GitHub informó `mergeable=true` y `behind=0` al comprobar la sincronización; PR #2 sigue `draft`.
- [ ] Revisión funcional de integración con E1 (texto para GenAI) y E3 (identificadores y granularidad de campañas).
- [ ] Comprobación de CI GitHub Actions y revisión final de permisos/índice de Atlas.

**La sincronización resuelve conflictos Git, pero no es aprobación para fusionar.** PR #2 se mantiene sin fusionar.

## Estado consolidado de E2 y CI — 2026-11-25
**Esta sección prevalece sobre marcadores históricos anteriores del checklist cuando difieren.**

| ID / requisito | Estado verificado | Siguiente acción |
|---|---|---|
| E2-01 | **PARCIAL**: API NHTSA real probada; respuestas vacías y límites documentados | Completar ficha del contrato de campos y límites de API, versión o fecha de consulta |
| E2-02 | **COMPLETADO**: 200 complaints + 38 recalls; manifiesto real | Documentar sesgo de las 200 primeras quejas; no presentarlas como muestra representativa |
| E2-03 | **COMPLETADO**: 2 PDF oficiales Part 573, 9/9 vehículos cotejados y privacidad del JSON revisada | No duplicar unidades de una campaña por vehículo; integración analítica pertenece a E3 |
| E2-04 | **PARCIAL**: lista blanca, limpieza y pruebas aprobadas | Auditoría manual por muestreo de campos autorizados de API/Mongo, sin publicar datos personales |
| E2-05 | **CARGA E ÍNDICE/PERMISOS CONFIRMADOS POR OPERADOR**: 238 documentos Atlas, 38 recalls; `record_id` único y usuario de mínimos privilegios | Solo documentar tamaño/fecha de la colección como evidencia de cierre; no se recibieron detalles técnicos de roles ni índice para auditoría independiente |
| E2-06 | **PENDIENTE**: contrato de columnas E2 descrito | Entregar y hacer aceptar por E3 datasets seguros, reglas `record_id` vs `odi_number`/`campaign_number`, claves sustitutas y granularidad |
| Interfaz E1 | **PENDIENTE COMPARTIDO** | Definir tratamiento de narrativa para GenAI con revisión humana. No cargar a Atlas texto provisional sin autorización y saneamiento |
| Pruebas/CI | **COMPLETADO** | Operador: `21 passed in 0.18s` con Python 3.13.15. GitHub Actions `E2 - tests offline` **completed/success** para HEAD consultado del PR #2 |
| PR #2 | **DRAFT; TÉCNICAMENTE FUSIONABLE, NO FUSIONADO** | Revisión de privacidad, contrato de E1/E3 y aceptación; resolver cualquier cambio posterior antes del merge |

**Nota:** la validación de ausencia de PII del JSON PDF aportado no equivale a auditoría completa de los registros NHTSA/MongoDB. El éxito de las pruebas no elimina los acuerdos de claves con E3. No mover el PR a ready ni fusionar solo por CI verde.

## Confirmación de controles Atlas por operador — 2026-11-25
- [x] **Permisos:** el operador declara que la cuenta usada para MongoDB dispone únicamente de los permisos necesarios.
- [x] **Unicidad:** el operador confirma que `record_id` es único en la colección. El cargador crea además el índice con `create_index("record_id", unique=True)`.
- [x] **Carga y conteos:** 238 documentos persistidos, 38 recalls (200 complaints por diferencia), ver evidencia previa.
- [ ] **Opcional para completar la documentación:** guardar solo `size`/`storageSize`, fecha y definición del índice o roles, sin publicar URI ni usuarios/secretos.
**Alcance de la evidencia:** constatación del usuario, no comprobación directa mediante acceso del asistente al clúster. E2-05 está operativamente completo; su ficha de evidencias puede ampliarse.

## E2-06 — contrato de entrega y exportador staging v0.1 (2026-11-25)
- [x] Contrato **propuesto** `docs/contratos/E2_E3_staging_v0_1.md`, contrastado con C1/C2 en PR #1 y salidas E2 en PR #2. No modifica el C1 congelado.
- [x] Exportador `python -m scripts.export_e2_e3 --source data/interim/e2/nhtsa_clean.jsonl --pdf data/interim/e2/pdf_campaigns.json` implementado. Genera staging de quejas/recalls, conflictos de claves C1, PDF de contexto y manifiesto con hashes, dentro de `data/interim/e2/handoff_e3/` ignorada por Git.
- [x] Se agregaron **7 tests offline nuevos** `tests/test_e2_e3_contract.py` y se amplió workflow de GitHub Actions para incluirlos.
- [ ] Ejecutar suite nueva y exportación sobre el lote **real** de 238 documentos, verificar conteos/colisiones/NULL del manifiesto; no afirmar prueba real del staging antes de realizarla.
- [ ] Revisar muestra de salida por privacidad E2-04; **no subir CSV reales ni narrativas a GitHub**.
- [ ] E3 acepta formalmente el mapeo, la unicidad por ODI/campaña y reglas de taxonomía/dimensión/fechas/NULL; cambios de C1 requieren ADR de P1.
**E2-06 permanece PENDIENTE DE ENTREGA Y ACEPTACIÓN**, aunque el contrato y el exportador ya están disponibles. El staging no se considera apto para INSERT directo en C1.

## CI E2→E3 confirmado después de incorporar el contrato — 2026-11-25
- [x] GitHub Actions workflow `E2 - tests offline` (run `45707995477`), **completed/success** sobre HEAD `c74a403e446b8c5be518847a421293acd258e367`.
- [x] Comando ejecutado en CI: `python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py tests/test_e2_e3_contract.py`.
- [x] Evidencia de log GitHub Actions: **`28 passed in 0.51s`**. Las 7 pruebas nuevas del contrato están incluidas.
- [ ] El exportador E2→E3 **todavía no se ha ejecutado sobre el lote real** de 238 documentos del usuario; verificar `manifest_e2_e3.json` y posibles colisiones de ODI/campaña.
- [ ] Recepción/aceptación formal de E3. Los 28 tests no prueban el mapeo a C1 ni la carga real a PostgreSQL.

## E2-06 — ejecución real de staging confirmada (2026-11-25)
- [x] El usuario ejecutó `scripts.export_e2_e3` con `nhtsa_clean.jsonl` y `pdf_campaigns.json` reales; salida creada en `data/interim/e2/handoff_e3/`.
- [x] **238 registros NHTSA exportados**: 200 quejas y 38 recalls; contexto de **2 campañas PDF y 9 vehículos**.
- [x] El exportador detectó **8 claves naturales en conflicto**, conservó registros y avisó que debe revisarse `stg_conflictos_c1.csv` antes de cargar a C1. `ready_for_direct_c1_load=false` es la salvaguarda por diseño.
- [ ] Registrar `conflicts_per_type`, `null_counts` y resumen anónimo por grupo (sin `natural_key`); revisar conteos y privacidad del staging.
- [ ] E3 revisa y acepta el paquete/propuesta de contrato, decide sobre claves naturales y granularidad; C1 sin modificación.
**E2-06: paquete staging generado y probado con datos reales; pendiente evaluación de 8 conflictos y aceptación formal E3.** Evidencia: `ops/evidencias/E2_STAGING_REAL_2026-11-25.md`.

## E2-06 — diagnóstico de 8 conflictos concluido (2026-11-25)
- [x] Clasificados los 8 conflictos: **0 de complaints y 8 de recalls**.
- [x] Las 8 campañas repetidas agrupan **30 filas** (`2+2+5+2+3+3+9+4`), todas con un único componente por grupo; 8 filas con identificador sin repetir. **16 IDs naturales únicos de campaña, 38 asociaciones con vehículos**.
- [x] Diagnóstico de valores faltantes: `0` nulos en fechas/lesiones/fallecimientos de quejas según staging; `0` en fecha de recall; **38/38 `units_affected_source=NULL`**.
- [x] Diferencia de endpoint/campo documentada: `recallsByVehicle` no publica unidades en ejemplo oficial, `campaignNumber` incluye `PotentialNumberofUnitsAffected` con grafía distinta. **Hipótesis pendiente de verificar en Toyota real**.
- [ ] Consultar de forma controlada las 16 campañas reales al endpoint `campaignNumber` (sin persistir narrativas), confirmar coberturas de cantidades y conservarlas a nivel campaña.
- [ ] E3/P1 decide representación de campaña con varios vehículos y eventual ADR; sin deduplicación destructiva ni carga C1 directa.
- [ ] E3 revisa/acepta entrega, tras auditoría muestral de PII.
**Evidencia:** `ops/evidencias/E2_ANALISIS_CONFLICTOS_RECALLS_2026-11-25.md`. **E2-06 aún no está aceptado**, pese a que ya se ejecutó staging real y se conocen los conflictos.

## E2 — verificación de cantidades por campaña NHTSA (2026-11-25)
- [x] Se implementó el auxiliar `scripts/probe_recall_units_e2.py` que consulta `campaignNumber` una vez por ID, extrae únicamente cantidades de campaña y exporta reporte local sin narrativas ni datos de contacto.
- [x] Se añadieron 6 pruebas offline `tests/test_recall_campaign_units_e2.py` y se incorporaron al workflow CI; ejecución actualizada pendiente de confirmación.
- [ ] Ejecutar `python -m scripts.probe_recall_units_e2` sobre el staging real e informar `campaigns_queried` y `status_counts` de modo agregado, sin identificadores.
- [ ] E3 revisa procedencia, consistencia, `NULL` y grano de las unidades de campaña, decide si puede emplearse en COPQ bajo ADR/contrato.
**No se han modificado C1, C2, los 38 valores nulos previos ni Atlas.**

## Verificación CI del diagnóstico de campañas (2026-11-25)
- [x] GitHub Actions run `45710411808` en commit `f7090786779c82a6e6778b791aa59f75060a6e4d`: `completed/success`.
- [x] Ejecución de las 4 suites (`test_e2_pipeline`, `test_pdf_recalls_e2`, `test_e2_e3_contract`, `test_recall_campaign_units_e2`): **`34 passed in 0.51s`**.
- [ ] **Pendiente** `python -m scripts.probe_recall_units_e2` en el equipo del operador, para comprobar cantidad de campañas reales con unidades verificadas. La suite offline no consulta la API en directo.

## E2-06 — cobertura de unidades por campaña verificada en API real (2026-11-25)
- [x] El operador ejecutó `python -m scripts.probe_recall_units_e2` contra las **16 campañas distintas** del staging.
- [x] Resultado: `present=16`; `missing=0`, `no_record=0`, `inconsistent=0`, `unexpected_campaign=0`, `api_error=0`; `not_loaded_to_c1=true`.
- [x] Se identificó cobertura completa **a grano de campaña**, con salida local `recall_campaign_units_review.csv` para E3. Los 38 `units_affected_source` nulos originales no fueron sobreescritos.
- [ ] E3 verifica los 16 valores individuales, rango/correspondencia y adopta la relación campaña–vehículo sin duplicar unidades. No hay aprobación de modelo PostgreSQL/C1 ni de un ADR todavía.
- [ ] E2 realiza inspección muestral de privacidad de staging/Atlas y registra recepción/aceptación formal del paquete por E3.
**Evidencia:** `ops/evidencias/E2_COBERTURA_UNIDADES_CAMPANAS_2026-11-25.md`. Las secciones anteriores de este checklist que describen la consulta real como pendiente son notas históricas y quedan reemplazadas por esta validación.

## E2-04/E2-06 — auditoría de CSV reales aportados (2026-11-25)
- [x] Se analizaron directamente `complaints_clean.csv` (200 filas) y `recalls_clean.csv` (38 filas) proporcionados por operador; encabezados conformes, **238/238 record_id únicos y hashes consistentes**; 200 ODI y 16 campañas naturales.
- [x] Inspección programática de las **238 filas**: sin coincidencias de regex EMAIL, PHONE, VIN o ADDRESS, sin columnas de narrativa, marcadores E2 y tipos esperados; **privacidad sintáctica del lote verificada**, no anonimización absoluta.
- [!] Calidad **fecha centinela**: 1 queja Camry 2023 con `date_of_incident=1969-12-31` y presentación `2026-01-27`; verificar en NHTSA antes de usar en KPI de tiempos o decidir `NULL` documentado.
- [!] Calidad **componentes recall**: `38/38` vacíos; la API oficial usa `Component` PascalCase; el limpiador E2 ahora acepta esa clave y se añadió test de regresión. Requiere **nueva extracción de recalls** para corregir datos ya exportados.
- [!] `units_affected` vacío en `38/38` filas de recall, con totales por campaña disponibles en CSV auxiliar local, **no** por vehículo.
- [ ] Regenerar recalls en carpeta separada, comprobar `component` y comparar `record_id`/campañas antes de actualizar Mongo/staging; no sobrescribir lote histórico sin evidencias.
- [ ] Completar aceptación de E3/P2 de componente y fecha centinela, más política campaña↔vehículos.
**Evidencia:** `ops/evidencias/E2_AUDITORIA_CSV_ESTRUCTURADOS_2026-11-25.md`. CSV originales no versionados.

## CI de corrección `Component` verificado (2026-11-25)
- [x] GitHub Actions run `45711502736`, commit `7a426a9f35f547d80c5cefdfad4dc9991a38062b` (código y prueba de regresión), **`completed/success`**.
- [x] Pruebas offline: **`35 passed in 0.79s`**, incluida `test_official_nhtsa_component_pascalcase`.
- [ ] Validar una **nueva extracción real** de los 38 recalls y comparar conteos/componentes antes de reemplazar el lote; CI aprobado no cambia datos existentes.

## Reextracción de recalls aún sin componente — evidencia nueva (2026-11-25)
- [x] El usuario volvió a ejecutar el extractor de recalls en `data/interim/e2/recalls_refresh/`: **38 recalls, 16 campañas, 38 campos `component` vacíos**. La corrección anterior de `Component` no se refleja en esa salida; **no marcar reparación como completada**.
- [x] Verificado en ejemplo real y oficial `/recalls/recallsByVehicle` de NHTSA que el campo `Component` existe y puede contener datos. No puede atribuirse todavía el fallo de Toyota a un cambio de la API.
- [x] Añadido diagnóstico seguro `python -m scripts.diagnose_recall_component_e2`, que consulta una sola combinación RAV4/2024, imprime **solo** módulo importado, presencia del parche, nombres de claves y recuentos de componentes poblados en origen/limpieza. Pruebas offline añadidas y flujo CI extendido.
- [ ] Ejecutar diagnóstico con rama actualizada, comprobar si se importó el código correcto o si la respuesta real viene vacía. No repetir extracción completa hasta identificar la causa.
- [ ] Regenerar recalls con componentes y comparar 38 asociaciones/16 campañas con el lote original antes de entregar a E3; preservar archivos anteriores y no alterar MongoDB.
**Estado E2-04/E2-06:** bloqueado en asignación de componente recall, pendiente de diagnóstico real. No cargar a C1 ni inventar componentes. Fuente del campo: ejemplo oficial NHTSA `https://api.nhtsa.gov/recalls/recallsByVehicle?make=acura&model=rdx&modelYear=2012`.

## Diagnóstico real de componente satisfactorio (2026-11-25)
- [x] Operador ejecutó `python -m scripts.diagnose_recall_component_e2`: RAV4 2024, `local_code_recognizes_Component=true`, `raw_count=3`, `component_field_names_in_raw=["Component"]`, `raw_nonempty_recognized_component=3`, `clean_nonempty_component=3`. Se confirma el mapeo en esa combinación real; no se registra ruta privada del equipo.
- [ ] Repetir extracción de recalls en **carpeta nueva** y comparar identificadores y valores poblados de JSONL/CSV con el lote original. La causa del CSV previo con 38 vacíos sigue sin determinarse; una salida anterior al parche es una hipótesis, no hecho comprobado.
- [ ] No actualizar MongoDB, staging definitivo ni C1 hasta verificar la nueva salida y preservar los 38 vínculos originales o documentar cambios de fuente.

## Validación real del lote corregido de recalls — 2026-11-25
El operador comunicó el resultado de comparar `recalls_refresh_v2/recalls_clean.csv` con el lote original: **38 recalls, 16 campañas, 0 componentes vacíos, 14 valores distintos de componente, 38 record_id conservados, 0 nuevos y 0 ausentes**. Se valida la recuperación de componentes sin pérdida de identificadores en esta ejecución real. Los 14 valores son textos de origen, no categorías taxonómicas aprobadas; no se ha inspeccionado directamente el nuevo CSV ni corroborado otros campos. El diagnóstico anterior de 38 componentes vacíos queda superado para el lote v2. Próximo paso: reconstruir un JSONL versionado con 200 quejas originales y 38 recalls corregidos, cotejar identidad y campos, ejecutar validación de staging y revisar privacidad de los componentes nuevos antes de cargar únicamente los recalls mediante sus record_id existentes. Conservar los 16 totales de campaña en CSV separado y comprobar sus claves contra el nuevo staging; no distribuir totales entre vehículos. Pendientes: fecha de incidente 1969, aceptación E3/P1 de granularidad y taxonomía, verificación de actualización Atlas y aceptación formal de E3. No se han modificado Atlas, C1/C2 ni PostgreSQL.

## E2-06 — preparación unificada del paquete para revisión (2026-11-25)
- [x] Se implementó `python -m scripts.prepare_handoff_e3`, con tres pruebas offline nuevas incorporadas al CI. Consolida el lote original y componentes corregidos, valida la correspondencia exacta de los totales por campaña y genera staging y manifiesto con hashes en carpeta nueva `data/interim/e2/handoff_e3_review/`.
- [ ] Ejecutar localmente el preparador, confirmar conteos y revisar los componentes recuperados. No modifica archivos originales, fecha centinela, MongoDB ni SQL. CI del nuevo preparador pendiente de confirmación (run 45714743688 en commit ba346a55).
- [ ] Confirmar actualización de los 38 recalls en Atlas solo tras revisar el lote, verificar coincidencias/ausencia de duplicados.
- [ ] Aceptación formal por E3/P1 de la interfaz, granularidad y tratamiento de la fecha sospechosa.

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

## E2-01 — ficha técnica de API completada (2026-11-25)
- [x] `docs/fuentes/E2_fuente_api_nhtsa.md`: cuatro endpoints y parámetros, mapeo de campos, versión local, límites propios, errores/vacíos, trazabilidad, privacidad y reservas de cobertura. Contrastada con código, documentación oficial y evidencia del operador. E2-01 queda completa en su alcance MVP.
- [x] CI del ajuste DQ-FECHA-01 (run 45716187989) detectó `ModuleNotFoundError: No module named 'dotenv'` al importar el cargador Mongo. Se declaró `python-dotenv>=1,<2` en requirements-e2.txt (commit 555064bc); no se modificó el comportamiento del cargador ni se publicaron secretos.
- [ ] Confirmar CI tras corregir dependencia y ejecución real de la derivación v3 con el operador.
- [ ] Aceptación E3/P1 del paquete y del modelo; verificación de conteos/valores Atlas posterior a actualización.

## CI posterior a declarar python-dotenv (2026-11-25)
- [x] Run 45716401278, commit 555064bcb4db1c7652834d8fba7cfb37c0e13987: completed/success, **42 passed in 0.73s**. Las dos pruebas de DQ-FECHA-01 quedan incluidas. La ejecución local real de v3 sigue pendiente de confirmación; CI no demuestra ejecución del lote ni aprobación E3.

## Validación real de v3 y estado vigente de entrega E2 — 2026-11-25

El operador confirmó la ejecución de `python -m scripts.prepare_handoff_e3 --apply-dq-fecha-01 --out data/interim/e2/handoff_e3_review_v3`. Salida: 200 quejas, 38 asociaciones de recall, 16 campañas, 14 componentes distintos sin vacíos, 38 IDs conservados, 16 campañas con unidades, 0 conflictos ODI y 8 de recall, 2 campañas PDF y 9 entradas vehiculares. `incident_dates_1969_12_31_pending_review=0`, `dq_fecha_01_analytical_nulls_applied=1`, `analytical_incident_date_nulls=1`, `dq_fecha_01_approval=PROPOSED_PENDING_E3`. El original queda preservado por el preparador; el CSV analítico tiene un NULL trazable. Evidencia comunicada por operador, no inspección independiente de los archivos v3.

- [x] E2-01 a E2-04: documentación API, extracción, PDF y privacidad del lote evaluado completadas.
- [x] E2-05: actualización Atlas confirmada por operador; verificación posterior de conteos y valores remotos sigue pendiente.
- [x] E2-06: preparación y validación técnica del paquete v3 completadas; revisión manual de los 14 componentes realizada anteriormente; 42 pruebas offline aprobadas (run 45716401278).
- [ ] Entrega y aceptación formal por E3/P1: validar manifiestos/hashes, DQ-FECHA-01, granularidad de campañas y mapeo de componentes con P2. C1/C2 siguen sin modificación; el PR #2 permanece borrador.
- Los booleanos `privacy_manual_review_required=true` y `atlas_write_performed=false` son salvaguardas/estado de la ejecución del preparador; no desmienten las confirmaciones externas. `ready_for_direct_c1_load=false` sigue siendo obligatorio.

**Paquete para revisión:** compartir por canal seguro los CSV de staging, conflictos, contexto PDF, CSV/resumen de cantidades de campaña, manifiestos y registro DQ; conservar JSONL originales/analíticos como evidencia local y facilitarlos solo si E3 los necesita por canal autorizado. Si se transfiere un subconjunto, declarar qué archivos se omiten y verificar los hashes de los recibidos según handoff_validation.json; no afirmar verificación de todos los archivos ausentes. Mantener una fila de cantidad por campaña, nunca por vehículo; los 8 conflictos no son duplicados técnicos. No publicar datos reales en GitHub ni realizar INSERT directo.

## Cierre E2 y revisión previa a fusión — 2026-11-26
El usuario comunica que E3 ya validó la entrega y solicita integrar PR #2. Se registra la aceptación operativa por esa confirmación; no consta un review formal de GitHub. Estado vigente: seis actividades E2 cerradas en su alcance MVP, con reservas de auditoría Atlas posterior y controles de integración conjunta. La evidencia histórica anterior permanece como registro, no como pendientes vigentes.
- PR #2 revisado en b32f7dab915b60a968102bffcfebb2f33b3ba6b8: 154 commits por delante y 0 por detrás de main, mergeable=true. CI run 45716715359: 42 passed in 0.95s, success. Sin archivos de datos ni secretos detectados entre los paths del diff; no es auditoría exhaustiva del historial.
- E3 tiene su propio contrato v4 y ADR 0012 en feat/e3-sql-gold. El cierre técnico E3 y PR #3 reportan 3197 quejas, 56 asociaciones de recall, 25 campañas, 4456 enlaces de queja, 56 de recall y 8 cadenas pendientes de clasificación. Son resultados reportados por E3/operador; no se inspeccionó el paquete local v4. No es necesario regenerar exclusivamente para multicomponente.
- E2 conserva cadenas de componente sin separar; los nombres pueden contener comas internas y jerarquías con dos puntos. Deduplicación last-wins puede perder componentes si se repite identidad con valores diferentes; el lote inicial reportó cero descartes por deduplicación, no se garantiza ausencia de pérdidas en nuevos lotes. E3 valida segmentación por catálogo y conserva originales recibidos. No replicar indicadores al cruzar tablas puente.
- La fusión de E2 solo integra código/documentación. No autoriza carga directa C1, narrativas a GenAI, migraciones E3, ni certifica el cierre integral de E1/E3/E4. Mantener PR #1 y #3 sin fusionar, y dejar sus aprobaciones a los responsables.

## Integración P1/E3 autorizada — 2026-11-26
- PR #1 aprobado según usuario y fusionado a main (feb118bea95ae244997b547923d7fdf825febeff); C1/C2 preservados. El generador P4 queda etiquetado como fixture en E3.
- PR #3 aprobado para fusión por usuario, condicionado a revisión y CI conjunto E2/P4/E3. E3 reporta reproducción Supabase, 3197 quejas, 56 asociaciones recall, 25 campañas, siete migraciones, 16 CSV Gold; CI previo 194 pruebas aprobadas. Ver docs/gestion/E3_ACTA_CIERRE.md y PR #3 para estado final. No se confirma aún aceptación E1/E4 ni despliegue integral. Los pendientes de esquema estable, Prefect, GenAI, dashboard, taxonomía y limitaciones de métricas no son sustituidos por la integración de código.

## Estado E1 — 2026-11-26 (rama `feat/orquestacion-ia`)
**Esta sección prevalece sobre las casillas E1 iniciales.** Las casillas siguen sin marcar porque ningún criterio E1 tiene aún evidencia completa.

| ID | Estado verificado | Evidencia | Falta para cerrar |
|---|---|---|---|
| E1-01 | **PARCIAL**: flow Prefect `pipeline-semanal` con tareas E2→Mongo→E3→alertas, logs, reintentos en la extracción y `retries=0` en E3 por contrato. Ejecutado con NHTSA real: corrida 1 *failed* por contrato (sin entradas E3) y corrida 2 *success* completa en modo seguro | `b8a9fa0`; `docs/contratos/E1_PIPELINE_SEMANAL.md`; `ops/evidencias/E1_E2E_2026-11-26.md` (238 limpios, Mongo dry-run, E3 `E3-INPUT-001`) | Corrida con entradas E3 disponibles; carga real autorizada; reintento ante fallo real; `--serve` |
| E1-02 | **IMPLEMENTADO, NO EJECUTADO CON MODELO REAL**: JSON estricto, `OTRO`/abstención, revisión humana, puerta de envío externo con manifiesto de revisión | `b46c6e2`; `docs/contratos/E1_GENAI_CLASIFICADOR.md`; 22 pruebas con proveedor falso (antes 20; el «21» registrado era un error de conteo). Categorías alineadas con la taxonomía E3/P2 (15, `MULTISISTEMA`→`OTRO`), verificado con `check-taxonomy` sobre el Gold real | Elegir proveedor y adaptador; ejecución real sobre lote revisado; revisión P2 de descripciones y palabras clave |
| E1-03 | **IMPLEMENTADO, SIN EVALUACIÓN REAL**: baseline por palabras clave y `evaluate` (exactitud, abstención, matriz de confusión) | `b46c6e2` | Etiquetado humano de una muestra; la validación de 150 quejas de la ADR-0003 **no se realizó** |
| E1-04 | **EJECUTADO SOBRE GOLD REAL; UMBRALES SIN CALIBRAR**: snapshot de solo lectura del esquema Supabase validado (5176 filas, 3197/56/25 coinciden con E3) → reglas 0.2 (MULTISISTEMA como OTRO, decisión P2): 26 tickets (14 ALTA, 12 MEDIA), IDs deterministas | `ops/evidencias/E1_ALERTAS_GOLD_REAL_2026-11-26.md`; `scripts/snapshot_gold_supabase_e1.py` | Calibrar umbrales con P2/P3; asignar responsables de tickets |
| E1-05 | **EJECUTADO EN MODO SEGURO**: corrida única `20261127T010437Z-232dda` *success* con E2 real → Mongo dry-run → preflight E3 sobre entradas congeladas verificadas (digest y 4 huellas = E3) → 26 alertas sobre Gold real | `ops/evidencias/E1_E2E_2026-11-26.md` (segunda ejecución); `ops/evidencias/E1_ALERTAS_GOLD_REAL_2026-11-26.md` | Capturas para la demo; escrituras reales solo si se autorizan; `--serve` |
| E1-06 | **PARCIAL**: contratos E1, evidencia y este estado registrados tras las pruebas | Este registro; README | Actualizar ADR-0001/0003 a "aceptado" solo con evidencia completa |

CI: el workflow `.github/workflows/e1-ci.yml` (pruebas E1 offline con Prefect) se añadió en `1e23f0c`. Su ejecución en GitHub Actions no está confirmada en este registro. Localmente: 247 pruebas offline aprobadas (`-m "not postgres and not volume"`).
