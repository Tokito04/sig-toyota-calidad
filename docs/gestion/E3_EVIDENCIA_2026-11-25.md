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
