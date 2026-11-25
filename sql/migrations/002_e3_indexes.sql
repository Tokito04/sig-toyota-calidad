-- Physical indexes only; no changes to C1/C2 columns or KPI semantics.
CREATE INDEX IF NOT EXISTS e3_queja_vehicle_component_date_idx ON fact_queja(vehiculo_sk,componente_sk,fecha_queja_sk);
CREATE INDEX IF NOT EXISTS e3_queja_date_vehicle_idx ON fact_queja(fecha_queja_sk,vehiculo_sk);
CREATE INDEX IF NOT EXISTS e3_rework_vehicle_idx ON fact_retrabajo(vehiculo_sk);
CREATE INDEX IF NOT EXISTS e3_garantia_vehicle_idx ON fact_garantia(vehiculo_sk);
CREATE INDEX IF NOT EXISTS e3_vehicle_lower_idx ON dim_vehiculo(make,lower(model),model_year);
