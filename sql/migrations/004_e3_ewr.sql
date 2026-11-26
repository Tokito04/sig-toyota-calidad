-- Additive EWR extension; isolated from C1/C2/C3 and fixture facts.
CREATE TABLE ewr_fuentes (
  artifact_sha256 text PRIMARY KEY CHECK (artifact_sha256 ~ '^[0-9a-f]{64}$'),
  package_sha256 text,
  loaded_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE dim_periodo_ewr (
  artifact_sha256 text REFERENCES ewr_fuentes,
  report_year int CHECK(report_year BETWEEN 2019 AND 2026),
  report_quarter int CHECK(report_quarter BETWEEN 1 AND 4),
  report_id int NOT NULL CHECK(report_id>0),
  provenance jsonb NOT NULL,
  PRIMARY KEY(artifact_sha256,report_year,report_quarter),
  UNIQUE(artifact_sha256,report_id)
);
CREATE TABLE dim_configuracion_vehiculo (
  configuracion_sk bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  vehiculo_sk int NOT NULL REFERENCES dim_vehiculo,
  tipo text NOT NULL, plataforma_ewr text NOT NULL, propulsion_ewr text NOT NULL,
  combustible text NOT NULL, frenos text NOT NULL,
  UNIQUE(vehiculo_sk,tipo,plataforma_ewr,propulsion_ewr,combustible,frenos)
);
CREATE TABLE fact_produccion_ewr (
  artifact_sha256 text NOT NULL, report_year int NOT NULL, report_quarter int NOT NULL,
  configuracion_sk bigint REFERENCES dim_configuracion_vehiculo,
  produccion_acumulada bigint NOT NULL CHECK(produccion_acumulada>=0),
  PRIMARY KEY(artifact_sha256,report_year,report_quarter,configuracion_sk),
  FOREIGN KEY(artifact_sha256,report_year,report_quarter) REFERENCES dim_periodo_ewr
);
CREATE TABLE ewr_reglas_agregacion (
  rule_id text PRIMARY KEY, description text NOT NULL, source_url text NOT NULL
);
INSERT INTO ewr_reglas_agregacion VALUES ('EWR-HEV-SIF-v1','Exact model, same platform/type, distinct HEV and SIF, no additional breakdown; single known segment accepted; no cross-period sum','https://www.law.cornell.edu/cfr/text/49/579.21');
CREATE TABLE ewr_equivalencia_modelos (
  source_model text NOT NULL, target_model text NOT NULL, model_year int NOT NULL,
  status text NOT NULL, source_url text NOT NULL, PRIMARY KEY(source_model,target_model,model_year),
  CHECK(status IN ('commercial_only','pending_population_review'))
);
INSERT INTO ewr_equivalencia_modelos VALUES ('BZ','BZ4X',2026,'commercial_only','https://pressroom.toyota.com/vehicle/2026-toyota-bz/');
CREATE TABLE ewr_cohort_snapshot (
  artifact_sha256 text NOT NULL, report_year int NOT NULL, report_quarter int NOT NULL,
  model text NOT NULL, model_year int NOT NULL, production_cumulative bigint CHECK(production_cumulative>=0),
  segments int NOT NULL CHECK(segments>=0), status text NOT NULL,
  PRIMARY KEY(artifact_sha256,report_year,report_quarter,model,model_year),
  FOREIGN KEY(artifact_sha256,report_year,report_quarter) REFERENCES dim_periodo_ewr,
  CHECK((status IN ('reported','controlled_sum') AND production_cumulative IS NOT NULL AND segments>0) OR
        (status='missing' AND production_cumulative IS NULL AND segments=0) OR
        (status='ambiguous_breakdown' AND production_cumulative IS NULL AND segments>0))
);
CREATE TABLE ewr_active_artifact (
  singleton boolean PRIMARY KEY CHECK(singleton),
  artifact_sha256 text NOT NULL REFERENCES ewr_fuentes
);
CREATE VIEW e3_produccion_acumulada AS
SELECT s.* FROM ewr_cohort_snapshot s JOIN ewr_active_artifact a USING(artifact_sha256);
CREATE VIEW e3_produccion_configuracion AS
SELECT f.artifact_sha256,f.report_year,f.report_quarter,v.make,v.model,v.model_year,
c.tipo,c.plataforma_ewr,c.propulsion_ewr,c.combustible,c.frenos,f.produccion_acumulada
FROM fact_produccion_ewr f JOIN ewr_active_artifact a USING(artifact_sha256)
JOIN dim_configuracion_vehiculo c USING(configuracion_sk) JOIN dim_vehiculo v USING(vehiculo_sk);
CREATE VIEW e3_revisiones_produccion AS
SELECT *,production_cumulative-prev AS delta_reportado
FROM (SELECT *,lag(production_cumulative) OVER(PARTITION BY model,model_year ORDER BY report_year,report_quarter) AS prev
FROM e3_produccion_acumulada) s;
CREATE VIEW e3_cobertura_ewr AS
SELECT artifact_sha256,report_year,report_quarter,status,count(*) AS cohortes
FROM e3_produccion_acumulada GROUP BY 1,2,3,4;
CREATE VIEW e3_quejas_por_10k_producidos AS
WITH q AS (
 SELECT upper(v.model) model,v.model_year,d.anio AS complaint_calendar_year,count(*) AS complaints
 FROM fact_queja f JOIN dim_vehiculo v USING(vehiculo_sk) JOIN dim_fecha d ON d.fecha_sk=f.fecha_queja_sk
 WHERE lower(v.make)='toyota' AND upper(v.model) IN ('COROLLA','CAMRY','RAV4','PRIUS','BZ4X') AND v.model_year BETWEEN 2020 AND 2026
 GROUP BY 1,2,3
)
SELECT q.*,s.production_cumulative AS production_proxy,
 round(q.complaints::numeric*10000/nullif(s.production_cumulative,0),2) AS reports_per_10k_produced_proxy,
 NULL::numeric AS active_fleet_rate,
 'Exact-name production proxy; population equivalence unverified; not active fleet'::text AS warning
FROM q LEFT JOIN e3_produccion_acumulada s ON s.model=q.model AND s.model_year=q.model_year AND s.report_year=q.complaint_calendar_year AND s.report_quarter=4;
