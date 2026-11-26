-- Conditional survival scenarios, distinct from observed fleet and C3.
CREATE TABLE fleet_reference_set (
  reference_sha256 text PRIMARY KEY CHECK(reference_sha256 ~ '^[0-9a-f]{64}$'),
  registry jsonb NOT NULL
);
CREATE TABLE fleet_survival_parameter (
  reference_sha256 text REFERENCES fleet_reference_set,
  tipo text NOT NULL, propulsion text NOT NULL, age int CHECK(age BETWEEN 0 AND 6),
  low numeric NOT NULL, central numeric NOT NULL, high numeric NOT NULL,
  PRIMARY KEY(reference_sha256,tipo,propulsion,age),
  CHECK(0<=low AND low<=central AND central<=high AND high<=1)
);
CREATE TABLE fleet_active_reference (
  singleton boolean PRIMARY KEY CHECK(singleton),
  reference_sha256 text NOT NULL REFERENCES fleet_reference_set
);
CREATE VIEW e3_supervivencia_configuracion AS
SELECT f.artifact_sha256,a.reference_sha256,f.report_year,f.report_quarter,upper(f.model) AS model,f.model_year,
 f.tipo,f.plataforma_ewr,f.propulsion_ewr,f.produccion_acumulada,
 f.report_year-f.model_year AS age,
 p.low,p.central,p.high,
 f.produccion_acumulada*p.low AS conditional_low,
 f.produccion_acumulada*p.central AS conditional_central,
 f.produccion_acumulada*p.high AS conditional_high
FROM e3_produccion_configuracion f
LEFT JOIN fleet_active_reference a ON true
LEFT JOIN fleet_survival_parameter p ON p.reference_sha256=a.reference_sha256
 AND p.tipo=f.tipo AND p.propulsion=f.propulsion_ewr AND p.age=f.report_year-f.model_year
 AND (f.report_year>2022 OR (f.report_year=2022 AND f.report_quarter=4));
CREATE VIEW e3_parque_estimado AS
WITH g AS (
 SELECT artifact_sha256,report_year,report_quarter,model,model_year,
 count(*) n,count(conditional_central) eligible,
 sum(conditional_low) lo,sum(conditional_central) mid,sum(conditional_high) hi
 FROM e3_supervivencia_configuracion GROUP BY 1,2,3,4,5
)
SELECT s.*,a.reference_sha256,
 CASE WHEN s.production_cumulative IS NOT NULL AND g.n=s.segments AND g.n=g.eligible THEN floor(g.lo)::bigint END AS conditional_low,
 CASE WHEN s.production_cumulative IS NOT NULL AND g.n=s.segments AND g.n=g.eligible THEN round(g.mid)::bigint END AS conditional_central,
 CASE WHEN s.production_cumulative IS NOT NULL AND g.n=s.segments AND g.n=g.eligible THEN ceil(g.hi)::bigint END AS conditional_high,
 NULL::bigint AS active_fleet_estimate,
 'Conditional on production entering service; national curves; not confidence interval or observed fleet'::text AS warning
FROM e3_produccion_acumulada s LEFT JOIN fleet_active_reference a ON true
LEFT JOIN g USING(artifact_sha256,report_year,report_quarter,model,model_year);
CREATE VIEW e3_quejas_supervivencia_condicional AS
SELECT q.*,p.reference_sha256,p.conditional_low,p.conditional_central,p.conditional_high,
 round(q.complaints::numeric*10000/nullif(p.conditional_high,0),2) AS conditional_rate_low,
 round(q.complaints::numeric*10000/nullif(p.conditional_central,0),2) AS conditional_rate_central,
 round(q.complaints::numeric*10000/nullif(p.conditional_low,0),2) AS conditional_rate_high
FROM e3_quejas_por_10k_producidos q LEFT JOIN e3_parque_estimado p
 ON p.model=q.model AND p.model_year=q.model_year AND p.report_year=q.complaint_calendar_year AND p.report_quarter=4;
