"""Transactional immutable EWR batches, explicit active artifact."""
import json
from src.quality.ewr_dimensional import audit
def load_ewr(conn,path,*,activate=False):
    d=audit(path); h=d["sha256"]
    with conn.transaction(),conn.cursor() as c:
        c.execute("SELECT pg_advisory_xact_lock(20261125)")
        c.execute("SELECT 1 FROM ewr_fuentes WHERE artifact_sha256=%s",(h,))
        exists=c.fetchone() is not None
        if not exists:
            c.execute("INSERT INTO ewr_fuentes(artifact_sha256,package_sha256) VALUES(%s,%s)",(h,d["package_sha256"]))
            for p in d["provenance"]:
                c.execute("INSERT INTO dim_periodo_ewr VALUES(%s,%s,%s,%s,%s::jsonb)",(h,p["year"],p["quarter"],p["report_id"],json.dumps(p)))
            for r in d["segments"]:
                c.execute("SELECT vehiculo_sk FROM dim_vehiculo WHERE lower(make)='toyota' AND upper(model)=%s AND model_year=%s",(r["model"],r["modelYear"]))
                matches=c.fetchall()
                if len(matches)>1: raise ValueError("Ambiguous existing vehicle")
                if matches: sk=matches[0][0]
                else:
                    c.execute("INSERT INTO dim_vehiculo(make,model,model_year) VALUES('Toyota',%s,%s) RETURNING vehiculo_sk",(r["model"],r["modelYear"]))
                    sk=c.fetchone()[0]
                args=(sk,r["typeCode"],r["platform"],r["fuelPropulsionSystem"],r["fuelSystem"],r["brakeSystem"])
                c.execute("INSERT INTO dim_configuracion_vehiculo(vehiculo_sk,tipo,plataforma_ewr,propulsion_ewr,combustible,frenos) VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",args)
                c.execute("SELECT configuracion_sk FROM dim_configuracion_vehiculo WHERE (vehiculo_sk,tipo,plataforma_ewr,propulsion_ewr,combustible,frenos)=(%s,%s,%s,%s,%s,%s)",args)
                config=c.fetchone()[0]
                c.execute("INSERT INTO fact_produccion_ewr VALUES(%s,%s,%s,%s,%s)",(h,r["reportYear"],r["reportQuarter"],config,r["totalProduction"]))
            c.executemany("INSERT INTO ewr_cohort_snapshot VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",[(h,r["report_year"],r["report_quarter"],r["model"],r["model_year"],r["production_cumulative"],r["segments"],r["status"]) for r in d["snapshots"]])
        for table,expected in (("fact_produccion_ewr",len(d["segments"])),("ewr_cohort_snapshot",len(d["snapshots"])),("dim_periodo_ewr",len(d["provenance"]))):
            c.execute("SELECT count(*) FROM "+table+" WHERE artifact_sha256=%s",(h,))
            if c.fetchone()[0]!=expected: raise ValueError("Stored artifact count mismatch")
        # Verify values, not only counts, even on replay.
        c.execute("""SELECT upper(v.model),v.model_year,c.tipo,c.plataforma_ewr,c.propulsion_ewr,c.combustible,c.frenos,f.report_year,f.report_quarter,f.produccion_acumulada
        FROM fact_produccion_ewr f JOIN dim_configuracion_vehiculo c USING(configuracion_sk)
        JOIN dim_vehiculo v USING(vehiculo_sk) WHERE f.artifact_sha256=%s""",(h,))
        expected={(r["model"],r["modelYear"],r["typeCode"],r["platform"],r["fuelPropulsionSystem"],r["fuelSystem"],r["brakeSystem"],r["reportYear"],r["reportQuarter"],r["totalProduction"]) for r in d["segments"]}
        if set(c.fetchall())!=expected: raise ValueError("Stored segment mismatch")
        c.execute("SELECT report_year,report_quarter,model,model_year,production_cumulative,segments,status FROM ewr_cohort_snapshot WHERE artifact_sha256=%s",(h,))
        if set(c.fetchall())!={(r["report_year"],r["report_quarter"],r["model"],r["model_year"],r["production_cumulative"],r["segments"],r["status"]) for r in d["snapshots"]}: raise ValueError("Stored snapshot mismatch")
        c.execute("SELECT report_year,report_quarter,report_id,provenance FROM dim_periodo_ewr WHERE artifact_sha256=%s",(h,))
        actual=c.fetchall()
        if sorted(actual,key=lambda r:r[:2])!=[(p["year"],p["quarter"],p["report_id"],p) for p in d["provenance"]]: raise ValueError("Stored provenance mismatch")
        if activate:
            c.execute("INSERT INTO ewr_active_artifact VALUES(true,%s) ON CONFLICT(singleton) DO UPDATE SET artifact_sha256=excluded.artifact_sha256",(h,))
    return {"artifact_sha256":h,"segments":len(d["segments"]),"snapshots":len(d["snapshots"]),"activated":activate,"reused":exists}
