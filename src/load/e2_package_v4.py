"""Load v4 with separate audit trail; retain v3 loader unchanged."""
import json
from src.load.e2_pg_loader import load_e2
from src.load.e2_package_v3 import load_verified as legacy
def load_verified(conn,package,taxonomy,loader=load_e2):
    if package.get("version")!="v4": return legacy(conn,package,taxonomy,loader)
    with conn.transaction(),conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(20261125)")
        for key,units in package["units"].items():
            cur.execute("""INSERT INTO fact_recall_campana VALUES (%s,%s,'NHTSA_CAMPAIGN_NUMBER')
              ON CONFLICT(campaign_number) DO UPDATE SET campaign_total_units=EXCLUDED.campaign_total_units,source_endpoint=EXCLUDED.source_endpoint""",(key,units))
        counts=loader(conn,package["path"],taxonomy)
        cur.execute("SELECT count(*) FROM fact_recall WHERE unidades_potenciales IS NOT NULL")
        if cur.fetchone()[0]: raise ValueError("Association units present")
        cur.execute("CREATE TABLE IF NOT EXISTS e3_v4_audit (package_sha256 text PRIMARY KEY, changes jsonb NOT NULL, provenance jsonb NOT NULL)")
        cur.execute("INSERT INTO e3_v4_audit VALUES (%s,%s::jsonb,%s::jsonb) ON CONFLICT DO NOTHING",(package["digest"],json.dumps(package["dq_changes"]),json.dumps(package["provenance"])))
        cur.execute("INSERT INTO e3_pdf_context VALUES (%s,%s::jsonb,%s::jsonb) ON CONFLICT DO NOTHING",(package["digest"],json.dumps(package["pdf"]),json.dumps(package["pdf_vehicles"])))
    return counts
