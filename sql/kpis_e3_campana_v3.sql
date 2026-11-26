CREATE OR REPLACE VIEW e3_copq_campana AS
SELECT c.campaign_number,count(r.recall_sk) AS registros_vehiculo,
 c.campaign_total_units::integer AS unidades_campana,
 c.campaign_total_units*(SELECT valor FROM param_costos WHERE clave='costo_recall_unidad' AND es_supuesto IS TRUE AND valor>=0) AS costo_recall_estimado,
 CASE WHEN c.campaign_total_units IS NULL THEN 'INCOMPLETO'
 WHEN NOT EXISTS(SELECT 1 FROM param_costos WHERE clave='costo_recall_unidad' AND es_supuesto IS TRUE AND valor>=0) THEN 'SIN_PARAMETRO'
 ELSE 'ESTIMACION_CONDICIONAL' END AS estado
FROM fact_recall_campana c JOIN fact_recall r USING(campaign_number)
GROUP BY c.campaign_number,c.campaign_total_units;
