# E1 — Guía de demo reproducible y registro de riesgos

Estado: 2026-11-26, rama `feat/orquestacion-ia`. Cada paso indica qué evidencia existe hoy. **No presentar como hecho un paso marcado "pendiente".** Estado detallado en `ops/02_CHECKLIST_MVP.md` (sección "Estado E1").

## Preparación (una vez)
```bash
python -m venv .venv && .venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-e2.txt -r requirements-e3.txt -r requirements-e1.txt
```
En la consola de Windows, definir antes `$env:PYTHONIOENCODING="utf-8"` (PowerShell). Sin esto, `python -m scripts.run_e2 --help` falla con `UnicodeEncodeError`: la ayuda de E2 contiene "→" y la consola usa cp1252. Incidencia pendiente de comunicar a E2; no afecta la ejecución normal.

Sin secretos en el repositorio: `MONGODB_URI`, `E3_SUPABASE_DSN`/`E3_SUPABASE_PROJECT_REF` y la clave del proveedor GenAI van solo en el entorno local, y solo si se autoriza una escritura o un envío.

## Guion de demo (≈10 min)
| # | Qué mostrar | Comando | Evidencia hoy |
|---|---|---|---|
| 1 | Pruebas E1 offline (sin red ni credenciales) | `python -m pytest -q tests/test_e1_pipeline_semanal.py tests/test_e1_genai.py tests/test_e1_alerts.py` | 47 pruebas E1 aprobadas localmente (247 en la suite offline completa) |
| 2 | Flow Prefect en modo seguro con NHTSA real: tareas, logs y reporte | `python -m flows.pipeline_semanal` y abrir `data/e1_runs/<run>/run_report.json` | Corrida `20261126T234704Z-5a9d41`: 238 limpios, Mongo dry-run, E3 `E3-INPUT-001` (`ops/evidencias/E1_E2E_2026-11-26.md`) |
| 3 | Manejo de fallo por contrato E3 (sin reintento, código y etapa) | El mismo reporte del paso 2: bloque `e3` | Ídem |
| 4 | Flow completo en modo seguro: E2 real → Mongo dry-run → preflight E3 → alertas sobre Gold real | `python -m flows.pipeline_semanal --alerts-release <snapshot Gold>` (requiere las entradas E3 congeladas en las rutas por defecto) | Corrida `20261127T010437Z-232dda` *success*, 26 tickets (`ops/evidencias/E1_E2E_2026-11-26.md`). Carga real E3 (`--e3-execute-writes`) **no ejecutada** |
| 5 | Snapshot Gold de solo lectura desde Supabase y tickets | `python -m scripts.snapshot_gold_supabase_e1 --schema <esquema E3>` → `python -m scripts.run_alerts_e1 --release <snapshot> --out data/e1_alerts/<id>` y abrir `tickets/*.md` | 5176 filas = E3; 26 tickets con reglas 0.2 (`ops/evidencias/E1_ALERTAS_GOLD_REAL_2026-11-26.md`) |
| 6 | Clasificación asistida: baseline, cola de revisión, puerta GenAI | `python -m scripts.run_e2 --include-narratives --out data/interim/e1_narrativas` → `python -m scripts.run_genai_e1 classify --input data/interim/e1_narrativas/nhtsa_clean.jsonl --out data/e1_genai/<id>` | **Pendiente** de ejecución real; probado con narrativas sintéticas (`tests/test_e1_genai.py`) |
| 7 | GenAI real con revisión humana | `sign-review` tras leer el lote → `classify --allow-external --review-manifest ... --provider modulo:fabrica` | **Pendiente**: no hay proveedor elegido |
| 8 | Evaluación contra etiquetas humanas | Completar `categoria_humana` en `review_queue.csv` → `python -m scripts.run_genai_e1 evaluate ...` | **Pendiente**: sin etiquetado humano |

Comprobación de la guía (2026-11-26, equipo E1): el paso 1 dio `47 passed`. `classify` sobre el lote del paso 2 (sin narrativas) leyó 200 quejas, 0 con texto, 0 clasificadas, con `genai_skipped_reason = envio_externo_no_autorizado`. Es el comportamiento esperado: para el paso 6 hace falta la extracción con `--include-narratives`, que no se ejecutó en esta comprobación.

Para capturas: logs de Prefect del paso 2 (estados *Completed*/*Failed* por tarea), `run_report.json`, y cuando existan, `alerts.csv` y un ticket `.md`. No mostrar en pantalla `nhtsa_clean.jsonl`, narrativas ni variables de entorno.

Antes de la demo, borrar o mover fuera del proyecto las carpetas locales con narrativas (`data/interim/e1_narrativas`, `data/e1_genai`) una vez terminada la revisión. Están ignoradas por Git, pero siguen siendo datos sensibles locales.

## Registro de riesgos E1
| ID | Riesgo | Control implementado | Riesgo residual / acción | Responsable |
|---|---|---|---|---|
| R-E1-01 | Narrativas con PII enviadas a un proveedor externo | Puerta triple (bandera, manifiesto de revisión ligado al hash del lote, proveedor); re-redacción E2 y recorte a 2000 caracteres antes del envío; salidas sin narrativa | El saneamiento automático no garantiza anonimización; la revisión humana es obligatoria | E1 / E2 |
| R-E1-02 | Clasificación GenAI errónea tomada como decisión | JSON estricto, `OTRO` con confianza ≤ 0,4, revisión con confianza < 0,6, en casos críticos o si baseline y GenAI discrepan; `validado_humano=false` por defecto | Confianza autodeclarada, no calibrada; sin evaluación real todavía | E1 / P2 |
| R-E1-03 | Categorías GenAI no aprobadas | Archivo versionado `genai-categories-0.1-provisional` y separado de `categoria_taxonomia` C1 | Requiere aprobación P2 antes de usarlas en Gold o Power BI | P2 |
| R-E1-04 | Umbrales de alerta arbitrarios | Reglas versionadas `e1-alert-rules-0.1-provisional`, marcadas como demostración; NULL no evaluado; `OTRO` excluido | Calibrar con P2 (severidad) y P3 (riesgo de decisión) | P2 / P3 |
| R-E1-05 | Alertas sobre datos alterados o mezclados | `verify_run` de E3 (hashes, claves, archivos) antes de evaluar; release explícito, nunca "el último"; ID de ticket ligado al hash del dataset | Los hashes verifican integridad, no autoría | E1 / E3 |
| R-E1-06 | Reintentos que duplican cargas | Reintentos solo en la extracción (idempotente por carpeta nueva); `retries=0` en Mongo, E3 y alertas | Interrupciones E3 pueden dejar esquemas huérfanos (documentado por E3) | E1 / E3 |
| R-E1-07 | Escrituras accidentales en Atlas o Supabase | Modo seguro por defecto; escritura solo con banderas explícitas, nunca leídas de variables de entorno | El operador debe confirmar el destino antes de usar las banderas | E1 |
| R-E1-08 | El lote semanal no llega a E3 | Documentado: E3 usa el paquete v4 congelado (revisión de privacidad humana) | Encadenamiento automático pendiente de acuerdo E1/E2/E3 | E1 / E2 / E3 |
| R-E1-09 | Datos reales subidos a Git | `.gitignore` para `data/e1_runs/`, `data/e1_genai/`, `data/e1_alerts/` y `*.review.json`; revisión del diff en cada checkpoint | Errores manuales al copiar evidencia: registrar solo agregados | E1 |
| R-E1-10 | Programación semanal no persistente | `--serve` solo programa mientras el proceso vive | Para operación continua se necesita un worker/servidor Prefect; fuera del alcance MVP | E1 |

## Avisos para la defensa
Proyecto académico; los datos operativos no representan a Toyota. La relación queja↔recall es un proxy, no causalidad. El denominador de producción es un proxy, no el parque activo. El parque y el COPQ de E3 son sintéticos o estimados. Las quejas NHTSA son reportes públicos no verificados.
