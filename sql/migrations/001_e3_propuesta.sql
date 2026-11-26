-- PROPUESTA ADR-0006: aplicar únicamente con aprobación explícita, en BD dedicada.
ALTER TABLE fact_recall DROP CONSTRAINT fact_recall_campaign_number_key;
ALTER TABLE fact_recall ALTER COLUMN campaign_number SET NOT NULL;
ALTER TABLE fact_recall ALTER COLUMN vehiculo_sk SET NOT NULL;
ALTER TABLE fact_recall ADD UNIQUE (campaign_number,vehiculo_sk);
ALTER TABLE fact_retrabajo ADD PRIMARY KEY (fecha_sk,planta_sk,vehiculo_sk);
ALTER TABLE dim_componente ADD UNIQUE(nhtsa_component_raw,categoria_taxonomia);
CREATE TABLE e3_migrations (version text PRIMARY KEY);
INSERT INTO e3_migrations VALUES ('001');
