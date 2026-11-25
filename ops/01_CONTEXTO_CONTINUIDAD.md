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
