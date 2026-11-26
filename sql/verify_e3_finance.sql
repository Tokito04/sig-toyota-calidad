-- Read-only verification after activation.
SELECT
 (SELECT count(*) FROM e3_migrations) AS migraciones,
 (SELECT count(*) FROM fact_recall_campana) AS campanas,
 (SELECT count(*) FROM recall_finance_scenario JOIN recall_finance_active USING(reference_sha256)) AS escenarios,
 (SELECT count(*) FROM e3_recall_exposicion_laboral) AS filas,
 (SELECT count(labor_central_usd) FROM e3_recall_exposicion_laboral) AS calculables,
 (SELECT count(*) FROM e3_recall_exposicion_portafolio) AS portafolio,
 (SELECT count(*) FROM e3_recall_exposicion_laboral WHERE actual_copq_usd IS NOT NULL OR actual_recall_cost_usd IS NOT NULL) AS costos_reales,
 (SELECT count(*) FROM e3_recall_exposicion_laboral WHERE labor_low_usd>labor_central_usd OR labor_central_usd>labor_high_usd OR labor_low_usd<0) AS violaciones,
 (SELECT count(*) FROM (SELECT campaign_number,reference_sha256,coverage,hours FROM e3_recall_exposicion_laboral GROUP BY 1,2,3,4 HAVING count(*)<>1) d) AS duplicados,
 (SELECT count(*) FROM fact_queja) AS quejas,
 (SELECT count(*) FROM fact_recall) AS recalls;
SELECT coverage,hours,campaigns,campaigns_calculable,labor_low_usd,labor_central_usd,labor_high_usd,actual_copq_usd FROM e3_recall_exposicion_portafolio ORDER BY coverage,hours;
