# Contexto de continuidad — SIG Toyota
**Actualizado:** 2026-11-25 · Uso: permitir a otro integrante o una sesión posterior continuar sin reconstruir el historial.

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

## Estado real en GitHub (comprobado 2026-11-25)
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

## Avance E2 — 2026-11-25 (primera implementación)
Se inició `feat/e2-ingesta-calidad`. El código incorpora:
- `src/extract/nhtsa_api.py`: cliente NHTSA complaints/recalls con límites de espera, reintentos y JSON validado; sin caché raw.
- `src/clean/nhtsa_clean.py`: lista blanca, tipos y fechas, IDs estables, deduplicación; omite narrativas por defecto; cualquier narrativa provisional queda bloqueada para carga Atlas.
- `scripts/run_e2.py`: extracción parametrizable por modelo/año/tipo, exportación CSV/JSONL estructurada al área `data/interim/e2` ignorada por Git y manifiesto.
- `src/load/mongo_loader.py` y `scripts/load_mongo_e2.py`: lectura validada, simulación sin escribir predeterminada, índice único e upsert cuando se habilite Atlas.
- `src/extract/pdf_context.py` / `scripts/inspect_pdf_e2.py`: procesamiento local de PDF autorizado y metadatos/agregados, sin exportar párrafos.
- `tests/test_e2_pipeline.py`: 11 pruebas offline superadas en un entorno temporal el 25/11; `python -m compileall` sin errores.
- `requirements-e2.txt`, `docs/gestion/E2_GUIA_EJECUCION.md` y protección adicional de `.gitignore`.

**Diferenciar implementación de funcionamiento real:** No se probó el acceso a NHTSA, no se extrajeron las 200 quejas reales, no se hizo carga Atlas ni se verificó un PDF oficial. Las pruebas usan datos y respuestas simulados; el siguiente paso requiere ejecutar en un equipo con internet y credenciales seguras. No subir datos raw/PII ni afirmar E2 completado.

**Interfaz con E3:** CSV `complaints_clean.csv` y `recalls_clean.csv` y JSONL de columnas estructuradas; E3 asigna claves sustitutas `vehiculo_sk`, `componente_sk`, `fecha_sk` y atiende diferencia en granularidad de campañas (INT-05).

Guía: `docs/gestion/E2_GUIA_EJECUCION.md`. El código E2 no sustituye la rama previa PR #1 que contiene C1/C2/P4.

## Resultados NHTSA reales y corrección E2 — 2026-11-25
El usuario ejecutó exitosamente `python -m scripts.run_e2 --models Corolla,Camry,RAV4,Prius,bZ4X --years 2023,2024,2025,2026 --limit 200 --max-queries 40` y aportó el manifiesto real: `generated_utc=2026-11-25T19:19:50.975348+00:00`, `queries_attempted=25`, `raw_records_read_in_memory=282`, `clean_records=238`, `narratives_included_provisionally=false`. Registró cinco HTTP 400 de recalls: Corolla 2025, Camry 2025 y 2026, RAV4 2026, bZ4X 2026.

Investigación externa indica que NHTSA en ocasiones devuelve HTTP 400 más `Count=0, Message="Results returned successfully", results=[]` cuando no hay resultados. No se inspeccionaron las cinco respuestas concretas, por lo que no se debe afirmar que todas fueran vacías.

Cambios posteriores en la rama E2 PR #2: el cliente reconoce solo esa forma inequívoca de respuesta vacía; 400 desconocidos siguen siendo errores. El manifest ahora desglosa consultas y registros por tipo, duplicados, descartes sin ID y registros excluidos por límites. Se añadieron tres tests nuevos, **sin ejecución confirmada** después del cambio; repetir pytest. El dato de 238 registros finales no demuestra que se haya logrado la muestra de 200 **quejas**; revisar el nuevo `unique_records_per_kind`.

Siguiente paso: `git pull`, `python -m pytest -q tests/test_e2_pipeline.py`, repetir extracción, inspeccionar nuevo `manifest.json`, hacer `python -m scripts.load_mongo_e2` en modo dry-run y solo después conectar MongoDB con credenciales fuera del repositorio. Actualizar checklist con evidencia. No fusionar PR #2 sin esa validación.

## Evidencia confirmada E2 — 2026-11-25 19:44:54 UTC
El usuario repitió extracción NHTSA después de corrección de HTTP 400. El nuevo manifiesto indica **25 consultas** (5 complaints / 20 recalls), **282 registros recibidos** (244 complaints / 38 recalls) y **238 registros procesados** (**200 complaints + 38 recalls**). Se excluyeron 44 quejas por el límite de 200; **0** duplicados y **0** registros rechazados sin ID; **6** consultas vacías (5 recalls, 1 complaints). El programa no informó errores y `narratives_included_provisionally=false`. El usuario ejecutó `python -m scripts.load_mongo_e2`, con salida `{'mode': 'dry-run', 'valid_records': 238}`: valida estructura local, **no demuestra escritura en MongoDB Atlas**. La muestra de quejas prioriza las primeras combinaciones modelo/año y no es representativa de todo el catálogo. Registro sin datos crudos: `ops/evidencias/E2_EXTRACCION_REAL_2026-11-25.md` en PR #2. Próximo: resultado de pytest actualizado; credenciales Mongo solo en entorno local; `--write` e inspección del conteo en Atlas; PDF oficial. 

## E2 — carga MongoDB Atlas reportada como exitosa (2026-11-25)
La persona que ejecutó E2 **confirma en conversación que `python -m scripts.load_mongo_e2 --write` / la carga a MongoDB funcionó sin problemas**. No se entregó la salida del comando ni los conteos de la colección: registrar como **escritura real reportada por operador**, pendiente de corroborar `submitted`, `matched_by_id`, recuentos por tipo e índice `record_id` en Atlas. El lote previo contenía 238 documentos validados en dry-run (200 quejas, 38 recalls), pero **no asumir 238 persistidos** hasta verificar el resultado de escritura. No registrar URI/credenciales. Estado E2: API real probada; muestra de 200 quejas lograda; Mongo carga reportada exitosa; pendientes prueba pytest actualizada, verificación remota detallada, auditoría PII, tercera fuente PDF y entrega formal a E3.

## E2 — confirmación posterior de documentos persistidos (2026-11-25)
El usuario verificó en MongoDB Atlas: **238 documentos cargados, 38 recalls y 200 quejas por diferencia**. Estos totales coinciden con el manifiesto de extracción anterior y respaldan la carga efectiva declarada. Fuente de verificación: comprobación comunicada por la persona operadora; el asistente no inspeccionó Atlas ni recibió `submitted/matched_by_id`. Estado actualizado: **extracción NHTSA + carga inicial MongoDB confirmadas por operador**. Pendientes: `pytest` después de las 3 pruebas nuevas, índice único de `record_id`, auditoría PII, fuente PDF y entrega estructurada a E3. Documentación detallada en `ops/evidencias/E2_EXTRACCION_REAL_2026-11-25.md`; PR #2 sigue en revisión.

## E2 — tercer formato PDF implementado y pendiente de validación real (2026-11-25)
En rama `feat/e2-ingesta-calidad` se agregaron `src/extract/pdf_recalls.py`, `scripts/run_pdf_e2.py`, `tests/test_pdf_recalls_e2.py`, y `reportlab` para fixtures de test. Fuentes oficiales seleccionadas: NHTSA Part 573 campañas **24V911** (RAV4 2024 / Lexus NX, **70 afectados como total de campaña**) y **25V059** (Camry Hybrid 2025 / Lexus, **40.922 como total de campaña**). Fuentes y derechos documentados en `docs/fuentes/E2_fuentes_pdf_nhtsa.md`. Los campos extraídos son metadatos en lista blanca; no guardar narrativas, contactos ni PDF en Git. El parser no reparte totales por modelo ni modifica C1/C2; E3 debe reconciliar identificadores de campañas entre API/PDF.

**Pruebas:** cinco tests unitarios **offline** aprobados con PDF sintéticos y CLI ejecutada con dos fixtures; `compileall` sin errores. **No se validó la descarga ni la lectura de los PDF oficiales con pypdf**, debido a falta de acceso a internet en el entorno de prueba. E2-03 permanece en progreso. Ver evidencia `ops/evidencias/E2_PDF_PRUEBAS_2026-11-25.md`. Comando pendiente: `python -m scripts.run_pdf_e2 --download --rights-reviewed` (tras revisar condiciones de uso).

**Siguiente paso tras comprobar los PDF oficiales:** revisión general del PR #2, suite E2 completa, política PII, fuentes, contrato con E3; no fusionar antes de validar.

## E2 — procesamiento real del tercer formato PDF (2026-11-25)
El usuario ejecutó `python -m scripts.run_pdf_e2 --download --rights-reviewed` contra NHTSA. **2 PDF procesados con 0 errores**. Campaña 24V911: `provisional_complete`, 2 vehículos referenciados, 4 páginas, fecha 2024-12-05, 70 unidades afectadas como **TOTAL CAMPAÑA**, hash SHA-256 `3520d84e3ce0db53d1e540a854e577c23b48a7ee9a773c080bdc2f74bcc3ed1f`. Campaña 25V059: `provisional_complete`, 7 vehículos referenciados, 7 páginas, fecha 2025-02-06, 40.922 unidades como **TOTAL CAMPAÑA**, hash `11cbfe90a178559f421c1974ad5886efe7bb5a38a95e944f4fe80574bb838851`. Salidas `pdf_campaigns.json` y `pdf_campaigns.csv` reportadas por operador. Está demostrado el procesamiento real de documentos PDF, tercer formato; no se recibió JSON para verificar las listas completas de vehículos, ni se ejecutó revisión manual PII de esos datos. Evidencia: `ops/evidencias/E2_PDF_PRUEBAS_2026-11-25.md`. El usuario acordó revisar **PR #2 después de los PDF**, no fusionarlo automáticamente.

## Revisión inicial del PR #2 después de los PDF (2026-11-25)
Se realizó revisión estática de los módulos de extracción NHTSA, saneamiento, MongoDB, lector Part 573, exportadores y pruebas del PR #2. Detalle en `docs/gestion/E2_REVISION_PR2_2026-11-25.md`.
**Correcciones nuevas:** el cliente ahora captura fallos de red `requests.RequestException` y los convierte en `NHTSAQueryError` para evitar abortar lotes; `scripts/run_e2.py` elimina CSV del tipo ausente cuando se reejecuta parcialmente, evitando resultados obsoletos. Se agregaron 2 tests de regresión. Suite prevista: 16 casos E2 + 5 PDF = 21, **no hay ejecución confirmada tras los últimos cambios**. Se añadió flujo offline de GitHub Actions `.github/workflows/e2-tests.yml`, cuya ejecución tampoco está confirmada.
**Bloqueos antes de fusionar:** auditoría manual de `pdf_campaigns.json` y campos estructurados/PII; definir mecanismo seguro de texto para GenAI de E1 (E2 omite relatos por defecto); reconciliar IDs `odi_number`/`campaign_number` y totales de campaña con E3; confirmar pruebas y posibles conflictos con `main`. **PR #2 se mantiene como borrador, sin fusionar**.

## E2 — 21 pruebas de regresión aprobadas por operador (2026-11-25)

Tras las últimas correcciones del PR #2 (captura de fallos de red y limpieza de CSV obsoletos), la persona que ejecuta E2 compartió salida real de `python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py`: **21 passed in 0.18s** con **Python 3.13.15**. Queda confirmado el resultado local y superado el pendiente previo de pruebas actualizadas. Detalle en `docs/gestion/E2_REVISION_PR2_2026-11-25.md`.

El PR sigue en **draft**, sin merge. Revisión de GitHub: `mergeable=false`, rama adelantada 51 commits y atrasada 7 respecto a `main`; no afirmar la causa exacta de bloqueo sin resolver la divergencia. No se obtuvo una ejecución CI remota para el HEAD consultado. Pendientes: inspección manual del arreglo de vehículos y PII de `pdf_campaigns.json`, reconciliación de identificadores con E3, política de textos para GenAI E1 y sincronización segura de `main`.

## E2 — confirmación manual de privacidad PDF por operador (2026-11-25)
El operador confirma que las salidas del procesamiento PDF no contienen datos personales. Esta **revisión manual declarada** resuelve el pendiente de privacidad específico del PDF, sin representar una auditoría directa por el asistente ni una revisión de toda la colección MongoDB. Se mantiene pendiente verificar contenido exacto de modelos/años (`vehicles`), reconciliación PDF/API/C1 con E3 y textos para GenAI con E1. Revisión documentada en `ops/evidencias/E2_PDF_PRUEBAS_2026-11-25.md` y `docs/gestion/E2_REVISION_PR2_2026-11-25.md`; PR #2 todavía draft.

## E2 — modelos/años de 2 PDF NHTSA cotejados (2026-11-25)
El usuario proporcionó el JSON íntegro exportado por el programa para campañas `24V911` y `25V059`. Se cotejó con PDFs originales oficiales: **9/9 entradas correctas** (24V911: Toyota RAV4 2024, Lexus NX 2025; 25V059: Toyota Camry Hybrid 2025, Lexus NX250/NX350/NX350h 2025, Lexus RX350/RX350h/RX500h 2024–2025). Las cifras de 70 y 40.922 son **totales de campaña**, NO por modelo. El JSON aportado no contiene PII apreciable y el usuario confirmó privacidad. E2-03 se considera **completada como extracción de tercer formato PDF**. Informe de cotejo `ops/evidencias/E2_VALIDACION_VEHICULOS_PDF_2026-11-25.md`. Se mantiene taxonomía de `brakes,steering` sin validar (la pieza `steering knuckle` no es un defecto distinto). Para PR #2 faltan acuerdo de claves y granularidad con E3, política de narrativa con E1 y actualización segura de rama/CI.
