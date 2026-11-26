"""Store only independently supported fleet estimates in C1; other scenarios separate."""
import json

def load_calibrated(conn,result):
    with conn.transaction(),conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(20261125)")
        # Refuse legacy/mock data rather than silently deleting or mixing it.
        for table in ("fact_retrabajo","fact_garantia","param_costos"):
            cur.execute("SELECT count(*) FROM "+table)
            if cur.fetchone()[0]: raise ValueError("Use clean analytical database, legacy values present")
        cur.execute("CREATE TABLE IF NOT EXISTS e3_calibrated_run (package_sha256 text PRIMARY KEY, result jsonb NOT NULL)")
        cur.execute("SELECT package_sha256 FROM e3_calibrated_run")
        existing=cur.fetchall()
        if existing and existing!=[(result["package_sha256"],)]: raise ValueError("Use fresh database for different package")
        cur.execute("SELECT count(*) FROM fact_parque")
        if cur.fetchone()[0] and not existing: raise ValueError("Untracked fleet data")
        # Previous estimates from the same package may not remain after assumptions change.
        if existing:
            cur.execute("SELECT result FROM e3_calibrated_run WHERE package_sha256=%s",(result["package_sha256"],))
            previous=cur.fetchone()[0]
            if previous!=result: raise ValueError("Use fresh database for changed scenario assumptions")
        for table,expected in (("fact_queja",sum(r["complaints"] for r in result["cohorts"])),("fact_recall",sum(r["recall_associations"] for r in result["cohorts"])),("fact_recall_campana",len({r["campaign_number"] for r in result["campaign_labor_scenarios"]}))):
            cur.execute("SELECT count(*) FROM "+table)
            if cur.fetchone()[0]!=expected: raise ValueError("Analytical database contains a different population")
        for r in result["fleet"]:
            cur.execute("SELECT vehiculo_sk FROM dim_vehiculo WHERE make='Toyota' AND lower(model)=lower(%s) AND model_year=%s",(r["model"],r["model_year"]))
            matches=cur.fetchall()
            if len(matches)!=1: raise ValueError("Fleet cohort not uniquely loaded")
            cur.execute("INSERT INTO fact_parque VALUES (%s,%s,%s) ON CONFLICT(vehiculo_sk,anio) DO UPDATE SET unidades_en_circulacion=EXCLUDED.unidades_en_circulacion",(matches[0][0],r["year"],r["units"]))
        cur.execute("INSERT INTO e3_calibrated_run VALUES (%s,%s::jsonb) ON CONFLICT DO NOTHING",(result["package_sha256"],json.dumps(result)))
    return {"parque":len(result["fleet"]),"retrabajo":0,"param_costos":0,"scenario_rows":len(result["campaign_labor_scenarios"])+len(result["production"])+len(result["warranty"])}
