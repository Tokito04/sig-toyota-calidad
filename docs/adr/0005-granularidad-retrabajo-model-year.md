# ADR-0005 — Granularidad de retrabajo sintético

- **Estado:** Aceptado según confirmación del usuario del 25/11/2026; no acta individual adjunta.
- **Motivo:** `fact_retrabajo` en C1 referencia `vehiculo_sk`; la unicidad en `dim_vehiculo` depende de `(make,model,model_year)`. El CSV original de P4 contenía `model` pero no `model_year`.
- **Decisión propuesta:** conservar intacto C1 e incorporar `model_year` a `retrabajo.csv`; provisionalmente asignar `model_year = año calendario de la semana` para efectos de simulación académica. P5 resuelve `vehiculo_sk` contra `dim_vehiculo` por make = Toyota, model y model_year.
- **Alternativas:** generar una asignación probabilística de años-modelo documentada; cambiar grano de `fact_retrabajo` mediante modificación explícita del contrato C1 (requiere ADR aprobado).
- **Consecuencia:** los valores simulados no reflejan la producción real de Toyota ni su calendario de años-modelo; Power BI no deberá mostrarlos como hechos observados.
- **Evidencia:** ejecución local del generador propuesto produjo 4575 filas de retrabajo, sin pares `(model,model_year)` ajenos a `parque.csv`. No prueba carga en PostgreSQL.
- **Cierre:** autorización Pn reportada; carga validada con fixtures y benchmark comparativo según evidencia local. El supuesto permanece sintético.
