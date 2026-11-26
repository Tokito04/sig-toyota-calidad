# Operación de supervivencia condicional E3
Consultar ADR 0010 y config/fleet_survival_sources.json. No publicar como parque observado.
1. Actualizar feat/e3-sql-gold.
2. Configurar E3_TEST_POSTGRES_DSN de la base desechable y ejecutar python -m pytest -v tests/test_fleet_survival.py tests/test_fleet_pg.py. Repetir regresión previa.
3. python -m scripts.load_fleet_e3 --audit-only : 56 parámetros, active_fleet=null.
4. Confirmar POSTGRES_DSN de sig_toyota_analitica, respaldo y lote EWR activo. Verificar 3197 quejas, 56 recalls, 25 campañas, 827 segmentos y 1050 snapshots; fact_parque, fact_retrabajo, fact_garantia y param_costos vacías.
5. python -m scripts.load_fleet_e3 --approve-fleet (sin activar). Verificar 56 parámetros por reference_sha256.
6. Repetir con --activate; revisar las consultas siguientes. No usar --init ni mezclar fixtures.
```sql
SELECT version FROM e3_migrations ORDER BY version;
SELECT a.reference_sha256, count(*) FROM fleet_active_reference a JOIN fleet_survival_parameter p USING(reference_sha256) GROUP BY 1;
SELECT count(*) total, count(conditional_central) conditional_available, count(active_fleet_estimate) actual_available FROM e3_parque_estimado;
SELECT count(*) total, count(conditional_rate_central) rates, sum(complaints) complaints, count(active_fleet_rate) active_rates FROM e3_quejas_supervivencia_condicional;
SELECT count(*) violations FROM e3_parque_estimado WHERE conditional_low>conditional_central OR conditional_central>conditional_high OR conditional_high>production_cumulative;
SELECT count(*) FROM fact_parque;
```
Esperados: cinco migraciones, 56 parámetros activos, 1050 snapshots, 123 combinaciones de quejas, 3197 quejas, cero tasas de parque, cero violaciones y fact_parque vacía. Cobertura condicional real por determinar. No sumar los snapshots a través del tiempo. Las tasas son sensibles al proxy de producción, no exposición real.
