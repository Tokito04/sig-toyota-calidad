# Archivo histórico de notas de continuidad E2 — 2026-11-25

**Motivo:** `main` y `feat/e2-ingesta-calidad` añadieron registros de avance al final del mismo documento `ops/01_CONTEXTO_CONTINUIDAD.md`. Durante la reconciliación se archivaron **íntegramente las adiciones de ambas ramas**, dejando un estado operativo consolidado en el archivo principal. Las notas históricas pueden describir pendientes ya resueltos; prevalece el estado actual.

**Ancestro compartido (commit):** `49f726fc62ff51341cfd3a90f0bc919abbbf3923`  
**Main integrado (commit):** `3267b5ade91452dc14de9e2271d8154437b41464`  
**Rama E2 previa a integración (commit):** `e0a9696453eeb8e68b130aa916a29f62552c3002`

---

# Notas anexadas a main (versión anterior)

## Nueva sesión E2 — 2026-11-25
**Estado:** implementación inicial creada en **PR #2 (borrador)**: https://github.com/Tokito04/sig-toyota-calidad/pull/2
Rama: `feat/e2-ingesta-calidad`. No está fusionada a `main`; esta entrada en el contexto principal enlaza a la rama con el código, los tests, el checklist actualizado y la guía de ejecución.

Se incluyen extractor requests de complaints/recalls, listas blancas y deduplicación, exportaciones CSV/JSONL intermedias (ignoradas por Git), simulación y cargador explícito MongoDB Atlas, inspección de PDF oficial aún por elegir y guía `docs/gestion/E2_GUIA_EJECUCION.md`.
**Pruebas realizadas:** 11 tests offline superados y compilación Python local sin errores; no se ha comprobado NHTSA real, las 200 quejas, MongoDB Atlas ni un PDF oficial/licencia.
**Continuación:** revisar PR #2; probar API real y Mongo en entorno con credenciales; documentar evidencia sin PII; entregar a E3 los CSV saneados y reconciliar claves C1. El PR #1 C1/C2/P4 sigue siendo otra línea de revisión.

## Extracción real E2 comprobada por el usuario — 2026-11-25
Comando real del usuario (rama E2 PR #2): `python -m scripts.run_e2 --models Corolla,Camry,RAV4,Prius,bZ4X --years 2023,2024,2025,2026 --limit 200 --max-queries 40`.
Resultado UTC 19:19:50: 25 consultas, 282 registros leídos en memoria, 238 procesados, narrativas opcionales desactivadas. Hubo cinco respuestas HTTP 400 de recalls Corolla/2025, Camry/2025, Camry/2026, RAV4/2026 y bZ4X/2026. **No es posible inferir de ese manifiesto cuántas de las 238 filas fueron quejas.**
Se corrigió el extractor **en la rama E2** para aceptar solamente HTTP 400 con JSON de resultados vacíos y mensaje de éxito; otro 400 sigue siendo error. También se agregaron métricas por tipo, deduplicación/recorte, y tres pruebas nuevas aún no ejecutadas después del cambio. La causa probable de los cinco 400 requiere confirmación por el nuevo manifiesto. Ver `feat/e2-ingesta-calidad/docs/gestion/E2_GUIA_EJECUCION.md` y PR #2 https://github.com/Tokito04/sig-toyota-calidad/pull/2. Repetir pytest y extracción; luego dry-run de MongoDB.

## E2 — segunda extracción real y dry-run confirmados (2026-11-25)
El usuario repitió `python -m scripts.run_e2 --models Corolla,Camry,RAV4,Prius,bZ4X --years 2023,2024,2025,2026 --limit 200 --max-queries 40`. Manifiesto UTC 19:44:54: 25 consultas (5 complaints, 20 recalls); 282 registros recibidos (244 complaints, 38 recalls); 238 limpios (200 complaints y 38 recalls). Sin errores reportados; 6 consultas vacías; 0 duplicados, 0 rechazos por falta de ID; 44 quejas descartadas por límite. Narrativas opcionales desactivadas. El usuario ejecutó también `python -m scripts.load_mongo_e2` y obtuvo `{'mode': 'dry-run', 'valid_records': 238}`: **no es una conexión ni carga real a Atlas**. La muestra de 200 quejas favorece las primeras combinaciones modelo/año, no es representativa de todos los modelos. Evidencia sin registros privados en `feat/e2-ingesta-calidad/ops/evidencias/E2_EXTRACCION_REAL_2026-11-25.md` (PR #2). Pendiente: pytest actualizado, revisión PII y `--write` MongoDB con verificación de conteos; tercera fuente PDF oficial y entrega a E3.

## E2 — MongoDB Atlas: escritura reportada exitosa (2026-11-25)
El usuario comunicó que la carga real de E2 a MongoDB **funcionó sin problemas**. Esto sucede después de la extracción NHTSA verificada (200 quejas + 38 recalls) y del dry-run `valid_records=238`. La salida `mode=write/submitted/matched_by_id` **no fue compartida**; por tanto, la cantidad efectivamente persistida y los conteos en Atlas siguen pendientes de corroboración, aunque el usuario confirma éxito operativo. El detalle de ejecución, pendientes y checklist se mantiene en la rama PR #2 `feat/e2-ingesta-calidad` (no se fusiona todavía). Siguientes verificaciones: conteos por tipo e índice único `record_id` de `sig_toyota.nhtsa_clean` sin exponer credenciales, resultado de pytest actualizado, revisión de PII y entrega E2→E3.

## E2 — conteo en MongoDB Atlas confirmado por operador (2026-11-25)
**Nueva evidencia posterior:** el usuario consultó la colección en Atlas y confirmó **238 documentos almacenados, de los cuales 38 son recalls**; por diferencia hay **200 quejas**, coherentes con `unique_records_per_kind` del último manifiesto. Sustituye el pendiente de recuento de la anotación previa: **carga y conteo total/tipo confirmados por el operador** (no inspeccionados directamente por el asistente; no se comunicó salida `submitted/matched_by_id`). El resultado documental completo se añade en `ops/evidencias/E2_EXTRACCION_REAL_2026-11-25.md` dentro de `feat/e2-ingesta-calidad`, PR #2. Pendientes de E2: suite pytest posterior a tres nuevos tests, comprobación formal de índice único `record_id`, auditoría de privacidad, tercera fuente PDF y transferencia a E3. No comprometer datos reales ni secretos en Git.

## E2 — PDF Part 573 (tercer formato) creado en PR #2, 2026-11-25
Se implementó en `feat/e2-ingesta-calidad` un nuevo extractor de PDF: `src/extract/pdf_recalls.py` y `scripts/run_pdf_e2.py` con exportación limitada a metadatos de campaña, sin texto libre ni contactos, y `tests/test_pdf_recalls_e2.py`. Se seleccionaron informes NHTSA **24V911** (Toyota RAV4 2024 / Lexus NX, población total de campaña 70) y **25V059** (Toyota Camry Hybrid 2025 / Lexus, población total de campaña 40.922). No atribuir cantidades de toda una campaña a un modelo individual. Se incluyeron procedimientos y fuente/derechos en `docs/fuentes/E2_fuentes_pdf_nhtsa.md`.

**Evidencia técnica:** 5 pruebas offline con PDF de prueba y ejecución CLI local exitosa, **sin probar los PDF oficiales** (no se pudieron descargar en el entorno del asistente). E2-03 continúa PARCIAL hasta que el usuario ejecute `python -m scripts.run_pdf_e2 --download --rights-reviewed`, inspeccione la salida y comunique el resultado. El código, guías, pruebas y checklist actualizados están en PR #2: https://github.com/Tokito04/sig-toyota-calidad/pull/2. **Revisar el PR #2 después de validar los PDF reales**, según solicitud. El PR no se ha fusionado automáticamente.

## PDF oficiales E2 y revisión PR #2 — 2026-11-25
El usuario ejecutó con éxito `python -m scripts.run_pdf_e2 --download --rights-reviewed`, procesando NHTSA Part 573 campañas **24V911** (`provisional_complete`, 2 entradas de vehículos, 4 páginas, fecha 2024-12-05, 70 unidades del total de la campaña, SHA-256 `3520d84e3ce0db53d1e540a854e577c23b48a7ee9a773c080bdc2f74bcc3ed1f`) y **25V059** (`provisional_complete`, 7 entradas, 7 páginas, fecha 2025-02-06, 40922 unidades del total de campaña, SHA-256 `11cbfe90a178559f421c1974ad5886efe7bb5a38a95e944f4fe80574bb838851`). Resultado `processed=2, failures=[]`; se obtuvieron `pdf_campaigns.json` y `pdf_campaigns.csv`. **No se recibió el arreglo detallado de vehículos** para aprobación humana ni se auditó exhaustivamente PII.
**Tras los PDF se revisó PR #2**, se corrigió captura de errores de red NHTSA y CSV obsoletos entre ejecuciones parciales, se añadieron dos tests y flujo de pruebas offline GitHub Actions. Resultado de pruebas actualizado/CI aún no comprobado (suite prevista 21 tests). Informe `feat/e2-ingesta-calidad/docs/gestion/E2_REVISION_PR2_2026-11-25.md`; evidencia PDF `feat/e2-ingesta-calidad/ops/evidencias/E2_PDF_PRUEBAS_2026-11-25.md`. PR #2 continúa **borrador y sin fusionar**. Pendientes: confirmar pytest/CI, revisión de modelos y campos PII, definir entrada segura para GenAI E1, acordar claves/campañas con E3 y resolver divergencia de documentos operativos con main.

## E2 — regresión completa confirmada en rama del PR #2 (2026-11-25)
El usuario ejecutó en Python 3.13.15: `python -m pytest -q tests/test_e2_pipeline.py tests/test_pdf_recalls_e2.py` y compartió `21 passed in 0.18s`. Esto **resuelve el pendiente de ejecución local de las 21 pruebas** tras las correcciones. Se registró en `feat/e2-ingesta-calidad/docs/gestion/E2_REVISION_PR2_2026-11-25.md` y en el checklist de esa rama. El PR #2 sigue `draft` y sin fusionar; al consultar, `mergeable=false`, `main` y rama divergían (E2 +51/-7 commits), y no se confirmó corrida CI remota asociada al HEAD inspeccionado. Pendientes antes de merge: cotejo de `vehicles`/PII del PDF, decisión E1 sobre narrativa a GenAI, claves/campañas con E3, CI y reconciliación segura de documentación operativa de `main`.

## E2 — revisión manual de privacidad del PDF comunicada (2026-11-25)
La persona que ejecutó los PDF oficiales NHTSA afirma que el resultado extraído **no posee datos personales**. Se registra como validación manual del operador, no como auditoría independiente del asistente ni de los 238 documentos MongoDB. El seguimiento detallado se actualizó en la rama `feat/e2-ingesta-calidad` (PR #2): `ops/evidencias/E2_PDF_PRUEBAS_2026-11-25.md`, `ops/02_CHECKLIST_MVP.md` y `docs/gestion/E2_REVISION_PR2_2026-11-25.md`. Siguen pendientes la correspondencia de vehículos/modelos/años y las integraciones E1/E3; PR sin fusionar.

## E2 — verificación definitiva de 9 entradas PDF contra fuente original (2026-11-25)
Se recibió `pdf_campaigns.json` con ambos registros PDF. **Se cotejaron visualmente las páginas oficiales NHTSA y todas las nueve entradas coinciden:** campaña 24V911 (Toyota RAV4 2024; Lexus NX 2025); campaña 25V059 (Toyota Camry Hybrid 2025; Lexus NX250, NX350, NX350h de 2025; Lexus RX350, RX350h, RX500h de 2024–2025). Fechas/volúmenes/páginas consistentes; las poblaciones `70` y `40922` corresponden a **totales de campaña**, nunca a cada modelo. No se observaron datos personales en los campos exportados, coherente con confirmación del usuario. Se concluye **E2-03 (extracción de tercer formato PDF) completada**; la documentación y matriz de fuentes están en `feat/e2-ingesta-calidad/ops/evidencias/E2_VALIDACION_VEHICULOS_PDF_2026-11-25.md`, PR #2. **Precaución:** `steering` en 24V911 es un término dentro de `steering knuckle`; no representar como defecto adicional de dirección. Quedan por conciliar claves/identificadores y duplicados con E3, uso de narrativas segura con E1, CI y divergencia de ramas antes de fusionar PR #2.


---

# Notas anexadas a feat/e2-ingesta-calidad (versión anterior)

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

