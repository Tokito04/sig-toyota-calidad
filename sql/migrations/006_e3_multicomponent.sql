CREATE TABLE component_normalization_run (
 run_sha256 text PRIMARY KEY, metadata jsonb NOT NULL
);
CREATE TABLE component_source_record (
 run_sha256 text REFERENCES component_normalization_run,
 record_id text, raw_component text NOT NULL,
 status text NOT NULL CHECK(status IN ('resolved','unknown','ambiguous','missing')),
 queja_sk int REFERENCES fact_queja, recall_sk int REFERENCES fact_recall,
 PRIMARY KEY(run_sha256,record_id), CHECK(num_nonnulls(queja_sk,recall_sk)=1),
 UNIQUE(run_sha256,queja_sk), UNIQUE(run_sha256,recall_sk)
);
CREATE TABLE bridge_queja_componente (
 run_sha256 text, queja_sk int, componente_sk int REFERENCES dim_componente,
 PRIMARY KEY(run_sha256,queja_sk,componente_sk),
 FOREIGN KEY(run_sha256,queja_sk) REFERENCES component_source_record(run_sha256,queja_sk)
);
CREATE TABLE bridge_recall_componente (
 run_sha256 text, recall_sk int, componente_sk int REFERENCES dim_componente,
 PRIMARY KEY(run_sha256,recall_sk,componente_sk),
 FOREIGN KEY(run_sha256,recall_sk) REFERENCES component_source_record(run_sha256,recall_sk)
);
CREATE TABLE component_active_run (
 singleton boolean PRIMARY KEY CHECK(singleton), run_sha256 text NOT NULL REFERENCES component_normalization_run
);
CREATE VIEW component_review_queue AS
SELECT s.* FROM component_source_record s JOIN component_active_run a USING(run_sha256) WHERE status<>'resolved';
CREATE VIEW e3_quejas_multicomponente AS
SELECT b.run_sha256,c.componente_sk,c.nhtsa_component_raw,c.categoria_taxonomia,
 count(DISTINCT b.queja_sk) AS quejas_asociadas
FROM bridge_queja_componente b JOIN component_active_run a USING(run_sha256)
JOIN dim_componente c USING(componente_sk) GROUP BY 1,2,3,4;
CREATE VIEW e3_recalls_multicomponente AS
SELECT b.run_sha256,c.componente_sk,c.nhtsa_component_raw,c.categoria_taxonomia,
 count(DISTINCT b.recall_sk) AS asociaciones_vehiculo,
 count(DISTINCT r.campaign_number) AS campanas_asociadas
FROM bridge_recall_componente b JOIN component_active_run a USING(run_sha256)
JOIN dim_componente c USING(componente_sk) JOIN fact_recall r USING(recall_sk) GROUP BY 1,2,3,4;
CREATE VIEW e3_cobertura_componentes AS
SELECT s.run_sha256,CASE WHEN queja_sk IS NOT NULL THEN 'complaints' ELSE 'recalls' END AS kind,status,count(*) AS records
FROM component_source_record s JOIN component_active_run a USING(run_sha256) GROUP BY 1,2,3;
