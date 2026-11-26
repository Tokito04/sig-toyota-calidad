-- Independent campaign-grain exposure; 006 reserved for multicomponent.
CREATE TABLE recall_finance_reference (
 reference_sha256 text PRIMARY KEY CHECK(reference_sha256 ~ '^[0-9a-f]{64}$'),
 registry jsonb NOT NULL,
 rate numeric NOT NULL CHECK(rate>0),
 rse numeric NOT NULL CHECK(rse BETWEEN 0 AND 100)
);
CREATE TABLE recall_finance_scenario (
 reference_sha256 text REFERENCES recall_finance_reference,
 coverage numeric CHECK(coverage BETWEEN 0 AND 1),
 hours numeric CHECK(hours>0),
 coverage_kind text NOT NULL,
 PRIMARY KEY(reference_sha256,coverage,hours)
);
CREATE TABLE recall_finance_active (
 singleton boolean PRIMARY KEY CHECK(singleton),
 reference_sha256 text NOT NULL REFERENCES recall_finance_reference
);
CREATE VIEW e3_recall_exposicion_laboral AS
SELECT c.campaign_number,c.campaign_total_units AS potential_units,
 (SELECT count(*) FROM fact_recall r WHERE r.campaign_number=c.campaign_number) AS vehicle_associations,
 a.reference_sha256,s.coverage,s.hours,s.coverage_kind,
 f.rate AS rate_usd_hour,
 CASE WHEN c.source_endpoint='NHTSA_CAMPAIGN_NUMBER' THEN c.campaign_total_units*s.coverage END AS conditional_repairs,
 CASE WHEN c.source_endpoint='NHTSA_CAMPAIGN_NUMBER' THEN c.campaign_total_units*s.coverage*s.hours END AS workload_hours,
 CASE WHEN c.source_endpoint='NHTSA_CAMPAIGN_NUMBER' THEN round(c.campaign_total_units*s.coverage*s.hours*f.rate*greatest(0,1-1.96*f.rse/100),2) END AS labor_low_usd,
 CASE WHEN c.source_endpoint='NHTSA_CAMPAIGN_NUMBER' THEN round(c.campaign_total_units*s.coverage*s.hours*f.rate,2) END AS labor_central_usd,
 CASE WHEN c.source_endpoint='NHTSA_CAMPAIGN_NUMBER' THEN round(c.campaign_total_units*s.coverage*s.hours*f.rate*(1+1.96*f.rse/100),2) END AS labor_high_usd,
 NULL::numeric AS actual_recall_cost_usd,NULL::numeric AS actual_copq_usd,
 'USD June 2026 reference; hypothetical hours and coverage; not historical expenditure; campaign-wide population'::text AS warning
FROM fact_recall_campana c CROSS JOIN recall_finance_active a
JOIN recall_finance_reference f USING(reference_sha256)
JOIN recall_finance_scenario s USING(reference_sha256);
CREATE VIEW e3_recall_exposicion_portafolio AS
SELECT reference_sha256,coverage,hours,coverage_kind,count(*) AS campaigns,
 count(labor_central_usd) AS campaigns_calculable,
 CASE WHEN count(*)=count(labor_central_usd) THEN sum(labor_low_usd) END AS labor_low_usd,
 CASE WHEN count(*)=count(labor_central_usd) THEN sum(labor_central_usd) END AS labor_central_usd,
 CASE WHEN count(*)=count(labor_central_usd) THEN sum(labor_high_usd) END AS labor_high_usd,
 NULL::numeric AS actual_copq_usd,
 'One alternative per row; campaign interventions may overlap vehicles; never sum alternative rows'::text AS warning
FROM e3_recall_exposicion_laboral GROUP BY 1,2,3,4;
