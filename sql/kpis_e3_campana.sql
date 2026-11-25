-- COPQ estimado a nivel de campaña, sin asignación a vehículos.
-- Solo se usa el total si todas las filas de campaña lo informan y coinciden.
CREATE OR REPLACE VIEW e3_copq_campana AS
WITH campaigns AS (
 SELECT campaign_number, count(*) AS registros_vehiculo,
 count(unidades_potenciales) AS registros_con_unidades,
 min(unidades_potenciales) AS min_units,max(unidades_potenciales) AS max_units
 FROM fact_recall GROUP BY campaign_number
)
SELECT campaign_number,registros_vehiculo,
 CASE WHEN registros_con_unidades=registros_vehiculo AND min_units=max_units AND min_units>=0 THEN min_units END AS unidades_campana,
 CASE WHEN registros_con_unidades=registros_vehiculo AND min_units=max_units AND min_units>=0 THEN min_units*(SELECT valor FROM param_costos WHERE clave='costo_recall_unidad' AND es_supuesto IS TRUE) END AS costo_recall_estimado,
 CASE WHEN registros_con_unidades<>registros_vehiculo THEN 'INCOMPLETO'
 WHEN min_units<>max_units OR min_units<0 THEN 'CONFLICTO'
 WHEN NOT EXISTS(SELECT 1 FROM param_costos WHERE clave='costo_recall_unidad' AND es_supuesto IS TRUE AND valor IS NOT NULL) THEN 'SIN_PARAMETRO'
 ELSE 'ESTIMACION_CONDICIONAL' END AS estado
FROM campaigns;
