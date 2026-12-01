# Contrato E1 — pipeline semanal Prefect, versión e1-weekly-1

Estado al 01/12/2026: integrado en main mediante PR #5. Se registró una corrida Prefect completa en modo seguro con NHTSA real, Mongo dry-run, preflight E3 sobre el paquete v4 congelado y alertas sobre Gold real: 26 tickets (14 ALTA, 12 MEDIA). Evidencia: ops/evidencias/E1_E2E_2026-11-26.md y ops/evidencias/E1_ALERTAS_GOLD_REAL_2026-11-26.md. No se realizaron escrituras reales a Atlas/Supabase; el flow no consume automáticamente el lote recién extraído hacia E3; --serve no se ha ejecutado. GenAI no se ha invocado con un proveedor real y los umbrales de alertas siguen provisionales.

## Qué orquesta
| Orden | Tarea Prefect | Interfaz invocada (sin cambios) | Responsable | Reintentos |
|---|---|---|---|---|
| 1 | `e2-extraer-limpiar` | `scripts.run_e2.collect` + `write_outputs` | E2 | 2 (30 s, 120 s); solo si **todas** las consultas fallan |
| 2 | `e2-mongo` | `src.load.mongo_loader.load_mongo` | E2 | 0 |
| 3 | `e3-pipeline` | `src.orchestration.interface.run_pipeline` (contrato e1-e3-1) | E3 | 0 — cada intento crea esquema y release nuevos |
| 4 | `e1-alertas` | `src.automation.alerts` sobre el `release` Gold (ver `E1_ALERTAS.md`) | E1 | 0 |

Las narrativas nunca se solicitan (`include_narratives=False` fijo). Los fallos parciales de NHTSA quedan en `manifest.json` y como advertencia en el log, sin reintentar.

## Límite conocido: E3 no consume el lote de la semana
E3 procesa el **paquete E2 v4 congelado** indicado en su configuración (`config/e3_pipeline.json`, por defecto `data/interim/e2/handoff_v4`). Generarlo exige revisión humana de privacidad (`python -m scripts.prepare_e2_v4 --privacy-reviewed`). El flow **no** salta esa puerta: la etapa E3 valida ese paquete (preflight) o lo carga solo con autorización explícita. Encadenar automáticamente el lote semanal hacia E3 queda pendiente de un acuerdo E1/E2/E3 sobre la revisión de privacidad.

## Ejecución
```bash
python -m pip install -r requirements-e2.txt -r requirements-e3.txt -r requirements-e1.txt
python -m flows.pipeline_semanal                 # una corrida, modo seguro
python -m flows.pipeline_semanal --serve         # programación cron "0 6 * * 1" (lunes 06:00 UTC) mientras el proceso esté activo
python -m flows.pipeline_semanal --alerts-release <release Gold E3>   # alertas sobre un release existente
```
Las alertas usan el `release` nuevo de E3 si la corrida lo publica; si no (modo preflight), el indicado en `--alerts-release`; si no hay ninguno, se registran como `skipped: sin_release_gold`.
Modo seguro (por defecto): MongoDB en dry-run y E3 en preflight sin conexión. Escrituras reales solo con banderas explícitas: `--mongo-write` (requiere `MONGODB_URI`) y `--e3-execute-writes [--e3-target supabase|local]` (requiere `E3_SUPABASE_DSN` + `E3_SUPABASE_PROJECT_REF`, o `E3_REPRO_POSTGRES_DSN`). Las autorizaciones no se leen de variables de entorno.

## Configuración (variables de entorno, sin secretos)
| Variable | Defecto | Uso |
|---|---|---|
| `E1_NHTSA_MODELS` | `Corolla,Camry,RAV4,Prius,bZ4X` | Modelos Toyota consultados |
| `E1_NHTSA_YEARS` | `2023,2024,2025,2026` | Años modelo (1990–2027) |
| `E1_NHTSA_LIMIT` | `200` | Máximo por tipo (1–2000) |
| `E1_NHTSA_MAX_QUERIES` | `30` | Máximo de consultas (1–250) |
| `E1_RUN_ROOT` | `data/e1_runs` | Carpeta local de corridas (ignorada por Git) |
| `E1_E3_CONFIG` | `config/e3_pipeline.json` si existe; si no, defaults E3 | Configuración E3 `e3-pipeline-1` |

Los secretos de MongoDB y E3 siguen los contratos de E2 y E3; E1 no los lee ni los registra.

## Salidas
Cada corrida crea `data/e1_runs/<AAAAMMDDTHHMMSSZ>-<hex>/` (nunca se reutiliza ni se busca "la última"):
- `e2/` — `nhtsa_clean.jsonl`, CSV y `manifest.json` de E2 (datos limpios reales: **no versionar**).
- `alerts/` — tickets de la etapa 4, si hubo release.
- `run_report.json` — `report_version`, `run_id`, horas UTC, autorizaciones, configuración, resumen agregado E2 (conteos), resultado Mongo, resumen E3 (`status`, versiones, calidad de entrada, tiempos y, si hubo carga, `schema`, `release`, `archive`, `datasets`) o el `PipelineError.as_dict()`. Sin registros, DSN ni mensajes de excepción de base de datos.

El reporte se escribe también cuando la corrida falla; el flow termina en estado *Failed* en Prefect.

## Expectativas para E2/E3/E4
- E2/E3: mantener estables las firmas usadas arriba; un cambio de firma rompe `tests/test_e1_pipeline_semanal.py`.
- E4: consume solo `release`/`archive` de un reporte con `e3.status = success`, igual que en el contrato E1/E3.
- Integración: código E1 fusionado en main por PR #5 (merge cc989bc1a0fa017145aa631f7aa744bc532af473). La rama de trabajo quedó detrás de main; continuar desde main o sincronizar antes de nuevos cambios.

## Avisos
Proyecto académico: no representa datos operativos de Toyota; la relación queja↔recall es un proxy, no causalidad; parque y COPQ de E3 son sintéticos/estimados.
