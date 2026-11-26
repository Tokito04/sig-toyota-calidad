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
        if activate:
            c.execute("INSERT INTO ewr_active_artifact VALUES(true,%s) ON CONFLICT(singleton) DO UPDATE SET artifact_sha256=excluded.artifact_sha256",(h,))
    return {"artifact_sha256":h,"segments":len(d["segments"]),"snapshots":len(d["snapshots"]),"activated":activate,"reused":exists}
