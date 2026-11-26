# Contexto de continuidad — SIG Toyota
**Actualizado:** 2026-11-25 (contexto consolidado tras E2) · Uso: permitir a otro integrante o una sesión posterior continuar sin reconstruir el historial.

## Estado operativo vigente — 2026-11-25 (posterior a las pruebas E2)

**Objetivo:** estudiar académicamente la priorización temprana de defectos de calidad Toyota en EE. UU.; no es un sistema oficial ni usa datos internos reales. Cuatro personas ejecutoras E1–E4; los seis roles originales de los documentos académicos se mantienen como roles del caso, sin afirmar autorías inexistentes.

**Repositorios y ramas:** `main` conserva la línea base de documentación inicial y seguimiento; **PR #1**, rama `review/p1-c1-c2-p4-integracion`, contiene propuestas C1/C2/P4 pendientes de integración; **PR #2**, rama `feat/e2-ingesta-calidad`, contiene E2 y se mantiene en **draft, no fusionado**. Se han reconciliado los cambios de contexto de `main` dentro de la rama E2 con un commit de integración, sin modificar `main` ni incorporar PR #1.

**Evidencia operativa E2:**
- NHTSA API: 25 consultas; **200 quejas y 38 recalls**, 238 registros estructurados totales; 6 consultas vacías, 44 quejas excluidas por límite, sin errores reportados en la segunda ejecución. **La muestra de 200 está sesgada hacia las primeras combinaciones modelo/año**.
- MongoDB Atlas: `dry-run` validó 238; operador confirmó **238 documentos almacenados, 38 recalls**. Salidas sin narrativas por defecto; el filtrado estructural no acredita anonimización exhaustiva de toda la colección.
- Tercer formato PDF, informes oficiales NHTSA Part 573: **24V911** (RAV4 2024 / Lexus NX 2025; 70 unidades totales de campaña) y **25V059** (Camry Hybrid 2025; Lexus NX250/NX350/NX350h 2025 y RX350/RX350h/RX500h 2024–2025; 40.922 unidades totales de campaña). Se procesaron ambos sin errores, **9/9 entradas de vehículos cotejadas** y JSON de salida sin datos personales visibles; el operador confirmó revisión manual de privacidad de esa salida. **No duplicar las cifras de campaña por modelo**. `brakes,steering` son pistas no validadas, no dos defectos independientes.
- Pruebas: operador ejecutó `python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py` con Python 3.13.15: **21 passed in 0.18s**. Este resultado es **local**; no equivale a corrida GitHub Actions.
- Correcciones últimas: manejo de fallos de red NHTSA y eliminación de CSV de tipos ausentes para evitar archivos obsoletos; tests incluidos en los 21 aprobados.

**Entregables y evidencia de E2:** `docs/gestion/E2_GUIA_EJECUCION.md`, `docs/gestion/E2_REVISION_PR2_2026-11-25.md`, `docs/fuentes/E2_fuentes_pdf_nhtsa.md`, `ops/02_CHECKLIST_MVP.md`, `ops/evidencias/E2_EXTRACCION_REAL_2026-11-25.md`, `ops/evidencias/E2_PDF_PRUEBAS_2026-11-25.md` y `ops/evidencias/E2_VALIDACION_VEHICULOS_PDF_2026-11-25.md`.

**Pendientes de aceptación/integración:**
1. E3: acordar asignación de claves sustitutas y reglas de `odi_number` / `campaign_number`, correspondencia con `dim_vehiculo` y evitar duplicar campañas o cantidades del PDF; C1/C2 pendientes de revisión en PR #1.
2. E1: política segura para texto narrativo de clasificación GenAI, revisión humana y protección PII; E2 **no** envía narrativas a Atlas.
3. Confirmar GitHub Actions/CI, comprobar el índice `record_id` y permisos mínimos Atlas, registrar entrega E2→E3 y revisión de privacidad más amplia donde proceda.
4. Mantener PR #2 como borrador hasta completar la revisión de integración; la sincronización de ramas **no implica aprobación del PR ni fusión a `main`**.

**Historial completo preservado:** `ops/historico/E2_NOTAS_DE_RAMAS_2026-11-25.md` contiene literalmente las notas anexadas a ambas ramas después del ancestro común, para auditoría y continuidad.

---

## Fuentes y restricciones del proyecto
- Asignatura: Sistemas de Información Gerencial, Universidad Tecnológica de Panamá.
- Caso: Toyota Motor Corporation, **estudio académico** de priorización temprana de defectos de calidad en el mercado estadounidense; no es un sistema oficial ni utiliza operaciones internas reales de Toyota.
- Rúbrica: **documento 35 %, tecnología 40 %, presentación 25 %**. Requisitos: 3 tipos/formatos, orquestación de datos, AWS o MongoDB, IA generativa/u otras, automatización y tablero interactivo.
- Propuesta académica original: seis roles P1 (Dirección de Tecnología/líder), P2 (Calidad), P3 (Finanzas), P4 (Planta), P5 (Datos), P6 (BI/IA); documentos del proyecto **no deben alterarse** al replanificar la ejecución. Los cuatro ejecutores reales E1–E4 están documentados por separado en `ops/00_PLAN_OPERATIVO_4_PERSONAS.md`.
- La diferencia entre roles del caso y autoría real debe quedar clara en evidencias; no afirmar que seis personas contribuyeron si no ocurrió.

## Arquitectura prevista
Fuentes públicas NHTSA (complaints/recalls) + opcionales EPA/MLIT; datos sintéticos con semilla fija. Python y Prefect → raw restringido → limpieza/PII → MongoDB Atlas para documentos saneados; PostgreSQL para dimensiones/hechos, SQL KPI y capa Gold → Power BI; clasificación GenAI con revisión humana y alertas.

## Lo que se ha recibido y revisado hasta ahora
1. Documento Word de propuesta, 16 páginas, con matriz maestra de tareas, responsabilidades y estados iniciales. La mayoría de los componentes de código estaban marcados PARCIAL/PENDIENTE, sin prueba.
2. Enunciado PDF con rúbrica 35/40/25; al menos tres tipos de datos en formato y estructura diferentes.
3. `Contrato C1.sql`: 4 dimensiones (`dim_vehiculo`, `dim_componente`, `dim_fecha`, `dim_planta`), 5 hechos (`fact_queja`, `fact_recall`, `fact_retrabajo`, `fact_garantia`, `fact_parque`) y `param_costos`. C1 indica cambio sujeto a ADR aprobado por P1.
4. `Contrato C2.sql`: cuatro vistas `vw_tiempo_deteccion`, `vw_quejas_por_10k`, `vw_severidad`, `vw_copq`.
5. `Tarea de P4 ya implementada.py`: generador de datos sintéticos para `parque.csv`, `retrabajo.csv`, `param_costos.csv`, semilla `20261119`. Prueba local previa: 330 / 4575 / 2 filas. Esto **no** demuestra carga en PostgreSQL.
6. `Tarea de P5 Iniciada.py`: extractor Python de NHTSA, requests con reintentos, caché JSON y muestra de 200; todavía sin prueba documentada de endpoints en este repositorio.
7. `Estructura del repositorio.txt`: propuesta de rutas original; el kit de P1 adoptó algunas rutas distintas.

## Estado inicial en GitHub (fotografía previa a E2, 2026-11-25)
- Repositorio privado: `Tokito04/sig-toyota-calidad`, rama principal `main`.
- `main` contiene **solo el kit inicial de P1** subido el 21/11/2026: README, propuesta licencia, ADR-0001..0004, política de datos, contrato C3 v0.1 **tentativo**, guion, trazabilidad, estructura y marcadores de carpetas. No interpretar estos borradores como tecnología probada.
- Revisión de integración disponible en **PR #1 (draft, no incorporado a `main` al consultar el último commit de `main`)**: https://github.com/Tokito04/sig-toyota-calidad/pull/1 ; rama `review/p1-c1-c2-p4-integracion`.
- En PR #1 se añadieron copias de C1/C2 en `src/contracts/schema.sql` y `sql/kpis.sql`, borrador de cambio del generador P4 en `src/synthetic/generador_planta.py`, test de contrato, contrato C3 v0.2 `docs/contratos/C3_capa_gold_v0_2.md`, revisión de integración `docs/gestion/revision_integracion_p1_2026-11-23.md`, ADR-0005; NO fusionar sin revisión.
- **No se dispone de evidencia en el repositorio principal de que la ingesta NHTSA, PostgreSQL, MongoDB, Prefect, GenAI o Power BI ya funcionen.** Volver a verificar antes de cambiar estados de avance.

## Hallazgos técnicos a atender
- **INT-01 (bloqueante):** `fact_retrabajo` requiere `vehiculo_sk`, pero la versión original del CSV P4 no tenía `model_year`. PR #1 **propone** `model_year = año calendario de producción`, supuesto sintético que requiere conformidad de P4 y validación de P5.
- **INT-02 (bloqueante de seguridad):** P5 genera CSV con narrativas `summary` sin saneamiento PII y en ruta `data/gold`; separar raw/clean, nunca publicar relatos personales sin limpiar.
- **INT-03:** esquema incluye `fact_garantia`, pero P4 no aporta garantía todavía; costo de garantía faltante **no equivale a cero real**.
- **INT-04:** C2 severidad con lesiones/fallecimientos NULL puede producir cálculos incompletos; definir política antes de afirmar precisión.
- **INT-05:** `campaign_number UNIQUE` puede no reflejar múltiples vehículos/modelos por campaña, verificar granularidad con NHTSA.
- **INT-06:** emparejamiento de queja/recall por modelo+año+categoría es **proxy**, nunca causalidad.
- C3 v0.1 definía tablas hipotéticas `gold.kpis_resumen` y `gold.quejas_detalle` que **no existen en C1/C2**. C3 v0.2 usa provisionalmente las cuatro vistas reales de C2; debe aprobarse con responsables del pipeline y BI.
- Licencia del código es `LICENSE.propuesta`, no aprobada. Política de datos y ADR aún propuestos.

## Decisión operativa nueva
Debido a reducción del plazo, el sistema se reparte entre **tres ejecutores reales** (ingesta/calidad, SQL/Gold, integración/Prefect/GenAI/alertas); el **cuarto ejecutor trabaja exclusivamente Power BI**. Mantener sin edición los documentos académicos con los seis roles originales; coordinar y registrar la autoría real. Véase `ops/00_PLAN_OPERATIVO_4_PERSONAS.md`.

## Prioridad inmediata al retomar
1. Revisar PR #1 y decidir sobre `model_year` para integrarlo a `main`. Si urge integrar sin aprobar la lógica, incorporar C1/C2 separadamente y mantener el generador propuesto en revisión.
2. Acordar contrato Gold de mínimo viable y generar mock CSV **sintético saneado** para el encargado Power BI; no esperar a pipeline completo.
3. Probar NHTSA → limpieza PII → MongoDB; probar generador P4 → PostgreSQL C1/C2 → CSV Gold. Después unir con un Prefect flow, GenAI y alertas.
4. Obtener evidencia de ejecución reproducible, log, consulta SQL, documento Mongo, dashboard y alerta. Solo marcar «HECHO» al tener evidencia.
5. Preparar defensa y redacción sin afirmar resultados que no estén demostrados.

## Riesgos y límites que no se deben perder
Los datos operativos son sintéticos; mercado Toyota EE. UU.; no causalidad queja↔recall; denominador del KPI 10K sintético; no usar GenAI para decisiones críticas sin revisión humana; no exponer PII ni secretos; verificar licencias de fuentes antes de reproducir sus contenidos. El enunciado menciona 1–2 participantes de TI mientras el esquema de seis roles lista P1/P5/P6 como TI: aclarar si requiere interpretación.

## Puntos de lectura rápida
- `README.md`, `docs/gestion/seguimiento_p1.md`, `docs/gestion/trazabilidad_rubrica.md`
- `docs/adr/0001..0004`, `docs/gobierno/politica_datos.md`
- PR #1: `src/contracts/schema.sql`, `sql/kpis.sql`, `docs/contratos/C3_capa_gold_v0_2.md`, `docs/gestion/revision_integracion_p1_2026-11-23.md`
- `ops/02_CHECKLIST_MVP.md` para repartir, avanzar y cerrar el MVP.

## Para continuar esta conversación
Se ha pedido preparar la redistribución sin cambiar los documentos académicos de seis roles y conservar en este repositorio el contexto y estado del proyecto. La nueva asignación E1..E4 **es propuesta**, no afirmación de aceptación por los cuatro integrantes.

## E2 — comprobación final de CI y pendientes de cierre (2026-11-25)
Se verificó el workflow `E2 - tests offline` de GitHub Actions asociado al HEAD `896b2405bf7e9b5623130de7e09bc2f9458729d9`: **`completed / success`**. Por tanto, se supera el pendiente de CI del PR #2 en ese HEAD. E2-02 y E2-03 completadas, con 200 quejas + 38 recalls, 238 documentos en Mongo confirmados, dos PDF reales y 9/9 vehículos cotejados; 21 tests locales pasados. Restan **E2-01** documentación técnica de campos/API; **E2-04** auditoría muestral de datos NHTSA/Mongo; **E2-05** registrar índices únicos, permisos y métricas en Atlas (carga ya completa); **E2-06** entrega aceptada a E3 y reglas de IDs/campañas/clave sustituta. Pendiente compartido E1: tratamiento seguro de narrativas para GenAI. PR #2 técnicamente fusionable tras reconciliar main pero permanece borrador y no fusionado, hasta aceptación funcional/seguridad. Detalle en `ops/02_CHECKLIST_MVP.md` y `docs/gestion/E2_REVISION_PR2_2026-11-25.md`.

## E2 — mínimos privilegios y unicidad en Atlas confirmados (2026-11-25)
El operador confirmó que el usuario MongoDB Atlas utilizado tiene **solo permisos necesarios** y que el campo `record_id` **es único**; previamente se había confirmado una colección con 238 documentos (38 recalls, 200 complaints). E2-05 queda **operativamente cerrado según evidencia aportada por operador**. El asistente no ha inspeccionado directamente los roles/índice. Registrar tamaños y fecha de colección puede reforzar la evidencia pero no exige repetir la carga. Pendientes de E2: auditoría de privacidad muestral de NHTSA/Mongo, ficha API, entrega/aceptación con E3 y política narrativa con E1. Ver `ops/02_CHECKLIST_MVP.md`.

## E2→E3 — contrato staging propuesto v0.1 (2026-11-25)
Se leyó el **C1 real** `src/contracts/schema.sql`, el C2 `sql/kpis.sql` y el C3 propuesto de la rama **PR #1**, y se contrastaron con `src/clean/nhtsa_clean.py` y el cargador de E2 en **PR #2**. Riesgo central: `record_id` identifica tipo/ID/vehículo en Mongo; C1 impone `odi_number UNIQUE` y `campaign_number UNIQUE` con una sola FK `vehiculo_sk` por fila, por lo que una campaña puede colisionar entre modelos. No se resuelve automáticamente ni se duplica población del PDF por modelo.

**Nuevos entregables E2→E3 en PR #2:** `docs/contratos/E2_E3_staging_v0_1.md` (PROPUESTO, pendiente aceptación), `src/transform/e2_e3.py`, `scripts/export_e2_e3.py`, `tests/test_e2_e3_contract.py` (7 tests nuevos, ejecución todavía no confirmada), y cambio a workflow `.github/workflows/e2-tests.yml`. El exportador usa el JSONL **ya saneado**, preserva `NULL`, `odi_number`, `campaign_number`, detecta posibles conflictos con `UNIQUE` y exporta PDF en tablas **contextuales** separadas. No modifica C1/C2, no carga PostgreSQL ni cambia datos Mongo.

**Comando para validar en el equipo:** `python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py tests/test_e2_e3_contract.py`; luego `python -m scripts.export_e2_e3 --source data/interim/e2/nhtsa_clean.jsonl --pdf data/interim/e2/pdf_campaigns.json`. Revisar `data/interim/e2/handoff_e3/manifest_e2_e3.json`, conteos y `stg_conflictos_c1.csv` sin enviar secretos. **E2-06 continúa pendiente de ejecución real del paquete y aceptación de E3.** No fusionar PR #2 solo por crear el documento.

## E2→E3 — 28 pruebas offline aprobadas en GitHub Actions (2026-11-25)
GitHub Actions run `45707995477` de `E2 - tests offline`, HEAD `c74a403e446b8c5be518847a421293acd258e367`, terminó `completed/success`; log: **`28 passed in 0.51s`**. Comando: `pytest` sobre las suites de ingesta, PDF y 7 nuevas pruebas de contrato E2→E3. El paquete propuesto se genera con `scripts/export_e2_e3.py`, sin cambios a C1/C2 ni conexión PostgreSQL. **Aún no hay ejecución del exportador con los 238 documentos reales ni aceptación E3.** Documentación `docs/contratos/E2_E3_staging_v0_1.md`; checklist actualizado. Para cerrar E2-06: ejecutar localmente la exportación, inspeccionar `manifest_e2_e3.json` y conflictos de clave natural, revisar privacidad, y formalizar acuerdo con E3.

## E2→E3 — paquete real generado, 8 conflictos de clave natural (2026-11-25)
La persona operadora ejecutó exitosamente `python -m scripts.export_e2_e3 --source data/interim/e2/nhtsa_clean.jsonl --pdf data/interim/e2/pdf_campaigns.json`. Resultado comunicado: 200 complaints + 38 recalls (238 NHTSA), 2 campañas PDF y 9 vehículos contextuales, **8 claves naturales repetidas**. `ready_for_direct_c1_load=false` es el valor seguro por diseño, no error. Todos los registros se mantienen en staging, sin INSERT en C1 ni modificaciones al SQL. **Faltan** desglose de 8 conflictos en quejas/recalls (`conflicts_per_type`), número de filas por conflicto, diagnósticos de nulos, revisión muestral de privacidad y aceptación E3. Evidencia y consulta anónima de conflictos: `ops/evidencias/E2_STAGING_REAL_2026-11-25.md`. PR #2 permanece borrador, sin fusionar.

## E2→E3 — ocho conflictos clasificados y 38 cantidades ausentes (2026-11-25)
El operador comunicó `conflicts_per_type={"complaints":0,"recalls":8}`. Los ocho grupos de `recalls` tienen 2,2,5,2,3,3,9 y 4 filas, con el mismo componente dentro de cada grupo: **30 filas involucradas, 8 recalls simples, 16 campañas naturales distintas en 38 asociaciones**. El staging reporta **38/38 unidades de recalls ausentes**, pero 0 fechas de recall ausentes; quejas sin nulos reportados en fecha/lesiones/fallecimientos. No inferir valor 0. Se identificó diferencia **oficial** entre el endpoint `recallsByVehicle` (sin unidades afectadas en ejemplo) y `campaignNumber` (con `PotentialNumberofUnitsAffected`); E2 busca `potentialNumberOfUnitsAffected`. **Hipótesis** de la ausencia, aún no verificada en 16 campañas Toyota reales. Próximas acciones: consultar bajo control por campaña, definir grano SQL y tabla puente con E3/P1/ADR, evitar duplicar totales y revisar `vw_copq`. Detalle: `ops/evidencias/E2_ANALISIS_CONFLICTOS_RECALLS_2026-11-25.md`; E2-06 pendiente aceptación.

## E2 — herramienta de consulta por campaña preparada (2026-11-25)
Para investigar 38/38 valores nulos de `units_affected_source` se añadió `src/extract/recall_campaign_units.py`, CLI `scripts/probe_recall_units_e2.py` y 6 pruebas offline en `tests/test_recall_campaign_units_e2.py`. La herramienta valida IDs del staging, consulta NHTSA `/recalls/campaignNumber` una vez por campaña (16 campañas naturales del lote), extrae únicamente `PotentialNumberofUnitsAffected` y produce CSV/JSON **locales** de totales de campaña sin narrativas ni contactos. No cambia registros en Mongo/Postgres, `units_affected_source` ni C1. **Pendiente ejecución del operador con datos reales** y confirmación de CI del código nuevo, así como aceptación de E3 para cualquier aprovechamiento de totales. Documentación en `docs/contratos/E2_E3_staging_v0_1.md` y `ops/evidencias/E2_ANALISIS_CONFLICTOS_RECALLS_2026-11-25.md`.

## E2 — 34 pruebas CI superadas para consulta de campañas (2026-11-25)
Run GitHub Actions `45710411808`, commit `f7090786779c82a6e6778b791aa59f75060a6e4d`, terminó `success`; log `34 passed in 0.51s`. Incluye seis tests offline de `scripts/probe_recall_units_e2.py`. Falta ejecución real de `python -m scripts.probe_recall_units_e2` contra las **16 campañas** del staging del operador y usar solamente el resumen agregado. No cambiar `units_affected_source`, MongoDB ni C1, ni convertir `NULL` en 0. Contrato pendiente de aprobación E3.

## E2→E3 — recuperación real de unidades por campaña confirmada (2026-11-25)
El operador ejecutó `python -m scripts.probe_recall_units_e2` y compartió `{"campaigns_queried":16,"status_counts":{"present":16,"missing":0,"no_record":0,"inconsistent":0,"unexpected_campaign":0,"api_error":0},"not_loaded_to_c1":true}`. Por tanto, **16/16 campañas distintas del lote** tienen un total de unidades potencialmente afectadas disponible en NHTSA `campaignNumber`, registrado en archivo local separado `recall_campaign_units_review.csv`. Las **38 asociaciones vehículo–campaña** no se modificaron; sus 38 valores `units_affected_source` de staging siguen nulos. **No se inspeccionaron cantidades individuales**, no se emparejaron de forma automática con los PDF y no se cargaron totales en C1/PostgreSQL. La propuesta de contrato E2→E3 `docs/contratos/E2_E3_staging_v0_1.md` detalla el nuevo archivo auxiliar. Falta revisión muestral de privacidad, verificación por E3 de las 16 correspondencias, definición de tabla puente/granularidad y aprobación/recepción formal. Evidencia `ops/evidencias/E2_COBERTURA_UNIDADES_CAMPANAS_2026-11-25.md`. PR #2 sigue draft.

## E2 — auditoría estructural de CSV aportados y corrección de componente recall (2026-11-25)
El operador facilitó `complaints_clean.csv` (200 registros, hash `b868cd58...`) y `recalls_clean.csv` (38, hash `706d4009...`). Se inspeccionaron directamente: 238 `record_id` únicos y hash esperado, 200 ODI distintos, 16 campañas naturales en 38 relaciones, columnas permitidas y **sin coincidencias de patrones PII** (correo/teléfono/VIN/dirección) ni narrativas; no equivale a anonimización absoluta. Se hallaron **1 fecha sospechosa `date_of_incident=1969-12-31` para Camry 2023**, con queja registrada el 2026-01-27, y **38/38 componentes de recalls vacíos**. Los ejemplos oficiales de NHTSA usan `Component` con C mayúscula; se corrigió `src/clean/nhtsa_clean.py` y agregó test para futuras extracciones. Los CSV/Mongo/staging anteriores **no cambian por ese commit**. En recalls siguen `38/38` unidades vacías por endpoint, pero 16/16 cantidades por campaña están en CSV auxiliar independiente y local. Siguiente: ejecutar CI, reextraer recalls en carpeta separada, validar componentes, no usar fecha 1969 en KPI hasta revisión; E3/P2 aprueban taxonomía y granularidad. Detalle `ops/evidencias/E2_AUDITORIA_CSV_ESTRUCTURADOS_2026-11-25.md`.

## E2 — CI del ajuste `Component` confirmado (2026-11-25)
El commit de corrección del mapeo PascalCase `Component` y prueba de regresión `7a426a9f35f547d80c5cefdfad4dc9991a38062b` pasó GitHub Actions run `45711502736`: **35 passed in 0.79s**, `success`. El problema de 38 componentes vacíos fue hallado en los dos CSV reales aportados y el código ahora contempla el nombre oficial de la columna. **Los datos ya entregados no se han actualizado**; se debe reextraer solo recalls en carpeta paralela, comprobar componentes y conciliar antes de cambiar Mongo/SQL/staging.

## Validación real del lote corregido de recalls — 2026-11-25
El operador comunicó el resultado de comparar `recalls_refresh_v2/recalls_clean.csv` con el lote original: **38 recalls, 16 campañas, 0 componentes vacíos, 14 valores distintos de componente, 38 record_id conservados, 0 nuevos y 0 ausentes**. Se valida la recuperación de componentes sin pérdida de identificadores en esta ejecución real. Los 14 valores son textos de origen, no categorías taxonómicas aprobadas; no se ha inspeccionado directamente el nuevo CSV ni corroborado otros campos. El diagnóstico anterior de 38 componentes vacíos queda superado para el lote v2. Próximo paso: reconstruir un JSONL versionado con 200 quejas originales y 38 recalls corregidos, cotejar identidad y campos, ejecutar validación de staging y revisar privacidad de los componentes nuevos antes de cargar únicamente los recalls mediante sus record_id existentes. Conservar los 16 totales de campaña en CSV separado y comprobar sus claves contra el nuevo staging; no distribuir totales entre vehículos. Pendientes: fecha de incidente 1969, aceptación E3/P1 de granularidad y taxonomía, verificación de actualización Atlas y aceptación formal de E3. No se han modificado Atlas, C1/C2 ni PostgreSQL.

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
