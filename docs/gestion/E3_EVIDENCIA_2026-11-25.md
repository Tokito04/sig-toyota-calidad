# Evidencia E3 — 25/11/2026
Fuente: salida pytest compartida por el usuario tras ejecución en su PostgreSQL local. No se recibió XML, duración, versión PostgreSQL ni commit exacto ejecutado; no constituye reproducción independiente.
Resultado reportado: 14 PASSED, 0 fallos observados.
| Suite | Casos | Resultado |
|---|---:|---|
| test_e3_validation.py | 5 | PASSED |
| test_e3_proposed.py | 2 | PASSED |
| test_e3_postgres_local.py | 7 | PASSED |

Casos: quantities; invalid_amount[-1, NaN, Infinity] (3 casos); negative_quantity; reject_narrative; mock_contract; schema_and_migration; synthetic_idempotent; synthetic_rollback; recall_multi_vehicle_and_kpis; e2_conflict_rollback; foreign_key_and_unique; unmapped_and_late_complaint.
## Estado
E3-01: supuesto model_year pendiente de aprobación P4.
E3-02: esquema y migración validados con fixtures.
E3-03: carga sintética validada con fixtures; volumen completo pendiente.
E3-04: carga E2 validada con fixtures; datos reales saneados pendientes.
E3-05: cuatro KPI validados con fixtures.
E3-06: tratamiento técnico de NULL validado; aprobación P2/P3 pendiente.
E3-07: exportación y contrato comprobados con fixtures; aceptación E4 pendiente.
No implica aprobación de ADR, pruebas con API real, rendimiento ni funcionamiento Power BI. Mantener PR #3 en borrador.

## Segunda ejecución local — 25/11/2026
Fuente: salida pytest compartida por el usuario a las 16:36 (Panamá). 20 casos PASSED, ningún fallo observado. Se mantienen los 14 casos anteriores y se añaden 6: quality_preflight, run_error_no_secret, migration_repeat, database_quality, e2_manifest, delivery. Suite validation 5/5, proposed 2/2, postgres_local 7/7, hardening 4/4, handoff 2/2. No se recibió XML, duración ni commit exacto. No constituye reproducción independiente. Confirma regresión y nuevos controles en fixtures, no ejecución del pipeline completo, Docker, CI, benchmark optimizado, datos reales E2 ni aprobación de contratos.

## Benchmark comparativo — 25/11/2026
Resultado reportado por el usuario: 6 passed in 2413.37s (0:40:13), incluyendo los cinco escenarios parametrizados de test_e3_compare.py y test_fast_rollback. Equivalencia funcional y rollback comprobados en los escenarios de la suite según la ejecución reportada. No se recibieron JSON comparativos, número efectivo de repeticiones, versión ni commit exacto; no se puede cuantificar speedup ni afirmar mejora de rendimiento. Duración corresponde a la suite completa, no a un cargador individual. Pendientes: analizar e3-compare-{200,1000,2000,10000,20000}.json, validar Docker/CI, pipeline completo, datos reales y aprobaciones.

## Validación financiera — 25/11/2026
El usuario reportó test_campaign_cost PASSED y test_synthetic_warranty PASSED en PostgreSQL local. Se acumulan 28 casos distintos aprobados en las suites reportadas (20 regresión + 6 comparación + 2 finanzas). No se recibió XML, duración ni SHA exacto; no constituye ejecución independiente ni cobertura total. Las estimaciones de campaña siguen condicionadas a semántica de unidades E2 y las garantías son ficticias. Pendientes: pipeline integral, CI/Docker, métricas individuales y aceptación operativa E2/E4.
