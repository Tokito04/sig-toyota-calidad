-- ADR-0007: campaign totals separate from vehicle associations.
CREATE TABLE fact_recall_campana (
 campaign_number text PRIMARY KEY,
 campaign_total_units bigint CHECK(campaign_total_units>=0),
 source_endpoint text CHECK(source_endpoint='NHTSA_CAMPAIGN_NUMBER')
);
INSERT INTO fact_recall_campana(campaign_number) SELECT DISTINCT campaign_number FROM fact_recall;
ALTER TABLE fact_recall ADD CONSTRAINT e3_recall_campaign_fk FOREIGN KEY(campaign_number)
 REFERENCES fact_recall_campana(campaign_number) DEFERRABLE INITIALLY DEFERRED;
CREATE TABLE e3_dq_fecha (
 source_record_id text PRIMARY KEY, odi_number text NOT NULL REFERENCES fact_queja(odi_number),
 original_value date NOT NULL, analytical_value date CHECK(analytical_value IS NULL),
 rule_id text NOT NULL CHECK(rule_id='DQ-FECHA-01'), package_sha256 text NOT NULL
);
CREATE TABLE e3_pdf_context (
 package_sha256 text PRIMARY KEY, campaigns jsonb NOT NULL, vehicles jsonb NOT NULL
);
