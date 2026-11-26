-- KPI 1 · Tiempo de detección (REAL)
-- LIMITACIÓN DECLARADA: el vínculo queja↔recall se aproxima por
-- modelo+año+categoría. No es causalidad; es una proxy declarada.
CREATE OR REPLACE VIEW vw_tiempo_deteccion AS
WITH primera_queja AS (
    SELECT v.make, v.model, v.model_year, c.categoria_taxonomia,
           MIN(f.fecha) AS fecha_primera_queja
    FROM fact_queja q
    JOIN dim_vehiculo v   ON v.vehiculo_sk = q.vehiculo_sk
    JOIN dim_componente c ON c.componente_sk = q.componente_sk
    JOIN dim_fecha f      ON f.fecha_sk = q.fecha_queja_sk
    GROUP BY 1,2,3,4
)
SELECT r.campaign_number, v.model, v.model_year, c.categoria_taxonomia,
       p.fecha_primera_queja, fr.fecha AS fecha_recall,
       (fr.fecha - p.fecha_primera_queja) AS dias_hasta_recall
FROM fact_recall r
JOIN dim_vehiculo v   ON v.vehiculo_sk = r.vehiculo_sk
JOIN dim_componente c ON c.componente_sk = r.componente_sk
JOIN dim_fecha fr     ON fr.fecha_sk = r.fecha_reporte_sk
LEFT JOIN primera_queja p
       ON p.make = v.make AND p.model = v.model
      AND p.model_year = v.model_year
      AND p.categoria_taxonomia = c.categoria_taxonomia;

-- KPI 2 · Quejas por 10.000 unidades (HÍBRIDO: numerador real, denominador sintético)
CREATE OR REPLACE VIEW vw_quejas_por_10k AS
SELECT v.model, v.model_year, v.powertrain, f.anio,
       COUNT(*) AS quejas, pq.unidades_en_circulacion,
       ROUND(10000.0 * COUNT(*) / NULLIF(pq.unidades_en_circulacion,0), 2)
           AS quejas_por_10k
FROM fact_queja q
JOIN dim_vehiculo v ON v.vehiculo_sk = q.vehiculo_sk
JOIN dim_fecha f    ON f.fecha_sk = q.fecha_queja_sk
LEFT JOIN fact_parque pq ON pq.vehiculo_sk = v.vehiculo_sk AND pq.anio = f.anio
GROUP BY 1,2,3,4,6;

-- KPI 3 · Índice de severidad (REAL · ponderación declarada por P2)
CREATE OR REPLACE VIEW vw_severidad AS
SELECT v.model, v.model_year, c.categoria_taxonomia, c.es_electrificado,
       COUNT(*) AS quejas,
       SUM(CASE WHEN q.fire  THEN 5 ELSE 0 END
         + CASE WHEN q.crash THEN 3 ELSE 0 END
         + q.number_of_injuries * 4
         + q.number_of_deaths   * 10) AS indice_severidad
FROM fact_queja q
JOIN dim_vehiculo v   ON v.vehiculo_sk = q.vehiculo_sk
JOIN dim_componente c ON c.componente_sk = q.componente_sk
GROUP BY 1,2,3,4;

-- KPI 4 · Costo de mala calidad (HÍBRIDO)
CREATE OR REPLACE VIEW vw_copq AS
SELECT v.model, v.model_year,
       COALESCE(SUM(r.unidades_potenciales),0)
         * (SELECT valor FROM param_costos WHERE clave='costo_recall_unidad') AS costo_recall,
       COALESCE((SELECT SUM(g.costo_claim_usd) FROM fact_garantia g
                 WHERE g.vehiculo_sk = v.vehiculo_sk),0)                      AS costo_garantia,
       COALESCE((SELECT SUM(rt.horas_retrabajo)
                 * (SELECT valor FROM param_costos WHERE clave='costo_hora_planta')
                 FROM fact_retrabajo rt WHERE rt.vehiculo_sk = v.vehiculo_sk),0) AS costo_retrabajo
FROM dim_vehiculo v
LEFT JOIN fact_recall r ON r.vehiculo_sk = v.vehiculo_sk
GROUP BY v.vehiculo_sk, v.model, v.model_year;
