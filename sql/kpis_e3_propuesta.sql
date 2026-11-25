-- Vistas nuevas: no reemplazan C2 congelado.
CREATE OR REPLACE VIEW e3_tiempo_deteccion AS
SELECT r.campaign_number,v.model,v.model_year,c.categoria_taxonomia,
p.fecha_primera_queja,f.fecha AS fecha_recall,
f.fecha-p.fecha_primera_queja AS dias_hasta_recall
FROM fact_recall r JOIN dim_vehiculo v USING(vehiculo_sk)
JOIN dim_componente c USING(componente_sk)
LEFT JOIN dim_fecha f ON f.fecha_sk=r.fecha_reporte_sk
LEFT JOIN LATERAL (
 SELECT min(d.fecha) AS fecha_primera_queja FROM fact_queja q
 JOIN dim_componente qc ON qc.componente_sk=q.componente_sk
 JOIN dim_fecha d ON d.fecha_sk=q.fecha_queja_sk
 WHERE q.vehiculo_sk=r.vehiculo_sk AND qc.categoria_taxonomia=c.categoria_taxonomia
 AND c.categoria_taxonomia<>'OTRO' AND d.fecha<=f.fecha
) p ON true;

CREATE OR REPLACE VIEW e3_quejas_por_10k AS
WITH q AS (
 SELECT vehiculo_sk,d.anio,count(*) AS quejas FROM fact_queja
 JOIN dim_fecha d ON d.fecha_sk=fecha_queja_sk GROUP BY 1,2
)
SELECT v.model,v.model_year,v.powertrain,q.anio,q.quejas,p.unidades_en_circulacion,
round(10000.0*q.quejas/nullif(p.unidades_en_circulacion,0),2) AS quejas_por_10k
FROM q JOIN dim_vehiculo v USING(vehiculo_sk)
LEFT JOIN fact_parque p ON p.vehiculo_sk=q.vehiculo_sk AND p.anio=q.anio;
-- No inferir cero quejas de una muestra limitada.

CREATE OR REPLACE VIEW e3_severidad AS
SELECT v.model,v.model_year,c.categoria_taxonomia,c.es_electrificado,count(*) AS quejas,
sum(CASE WHEN q.fire THEN 5 ELSE 0 END + CASE WHEN q.crash THEN 3 ELSE 0 END
 + 4*coalesce(q.number_of_injuries,0)+10*coalesce(q.number_of_deaths,0)) AS indice_severidad,
count(*) FILTER(WHERE q.fire IS NULL OR q.crash IS NULL OR q.number_of_injuries IS NULL OR q.number_of_deaths IS NULL) AS quejas_incompletas
FROM fact_queja q JOIN dim_vehiculo v USING(vehiculo_sk)
JOIN dim_componente c USING(componente_sk) GROUP BY 1,2,3,4;

CREATE OR REPLACE VIEW e3_copq AS
SELECT v.model,v.model_year,
-- No distribuir totales de campaña entre vehículos sin datos de asignación.
NULL::numeric AS costo_recall,
(SELECT sum(g.costo_claim_usd) FROM fact_garantia g WHERE g.vehiculo_sk=v.vehiculo_sk) AS costo_garantia,
(SELECT sum(t.horas_retrabajo) FROM fact_retrabajo t WHERE t.vehiculo_sk=v.vehiculo_sk) *
(SELECT valor FROM param_costos WHERE clave='costo_hora_planta') AS costo_retrabajo
FROM dim_vehiculo v;
