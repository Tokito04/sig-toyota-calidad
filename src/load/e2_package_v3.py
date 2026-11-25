"""Load verified v3 package in the caller's transaction."""
import json
from src.quality.e2_package_v3 import verify_package
from src.load.e2_pg_loader import load_e2

def load_verified(conn,package,taxonomy,loader=load_e2):
    with conn.transaction(),conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(20261125)")
        for key,units in package["units"].items():
            cur.execute("""INSERT INTO fact_recall_campana VALUES (%s,%s,'NHTSA_CAMPAIGN_NUMBER')
            ON CONFLICT(campaign_number) DO UPDATE SET campaign_total_units=EXCLUDED.campaign_total_units,source_endpoint=EXCLUDED.source_endpoint""",(key,units))
        counts=loader(conn,package["path"],taxonomy)
        for key in package["units"]:
            cur.execute("SELECT count(*) FROM fact_recall WHERE campaign_number=%s AND unidades_potenciales IS NOT NULL",(key,))
            if cur.fetchone()[0]: raise ValueError("Association contains units")
        rid,odi=package["dq"]
        cur.execute("SELECT fecha_incidente_sk FROM fact_queja WHERE odi_number=%s",(odi,))
        if cur.fetchone()!=(None,): raise ValueError("DQ date not NULL")
        cur.execute("""INSERT INTO e3_dq_fecha VALUES (%s,%s,'1969-12-31',NULL,'DQ-FECHA-01',%s)
          ON CONFLICT(source_record_id) DO UPDATE SET package_sha256=EXCLUDED.package_sha256""",(rid,odi,package["digest"]))
        cur.execute("INSERT INTO e3_pdf_context VALUES (%s,%s::jsonb,%s::jsonb) ON CONFLICT DO NOTHING",(package["digest"],json.dumps(package["pdf"]),json.dumps(package["pdf_vehicles"])))
    return counts

def load_package(conn,folder,taxonomy,loader=load_e2):
    return load_verified(conn,verify_package(folder,taxonomy),taxonomy,loader)
