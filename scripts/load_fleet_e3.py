import argparse,json,os
from pathlib import Path
from src.synthetic.fleet_survival import read_registry
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--references",type=Path,default=Path("config/fleet_survival_sources.json"))
    p.add_argument("--audit-only",action="store_true")
    p.add_argument("--approve-fleet",action="store_true")
    p.add_argument("--activate",action="store_true")
    a=p.parse_args()
    h,_,rows=read_registry(a.references)
    if a.audit_only:
        print(json.dumps({"reference_sha256":h,"parameters":len(rows),"active_fleet":None}));return
    if not a.approve_fleet: p.error("Explicit --approve-fleet required")
    if not os.environ.get("POSTGRES_DSN"): p.error("Missing analytical POSTGRES_DSN")
    import psycopg
    from src.load.e3_migrations import apply_migrations
    from src.load.fleet_pg import load_reference
    with psycopg.connect(os.environ["POSTGRES_DSN"],autocommit=True) as conn:
        if conn.info.dbname=="sig_toyota_test": p.error("Use dedicated analytical database, not test database")
        with conn.transaction():
            if conn.execute("SELECT to_regclass('ewr_active_artifact')").fetchone()[0] is None: raise ValueError("EWR migration required")
            if not conn.execute("SELECT count(*) FROM ewr_active_artifact").fetchone()[0]: raise ValueError("Activate real EWR artifact first")
            conn.execute("SELECT pg_advisory_xact_lock(20261125)")
            for table in ("fact_parque","fact_retrabajo","fact_garantia","param_costos"):
                if conn.execute("SELECT count(*) FROM "+table).fetchone()[0]: raise ValueError("Analytical fleet requires clean observed-data environment: "+table)
            apply_migrations(conn,include_fleet=True)
            result=load_reference(conn,a.references,activate=a.activate)
        print(json.dumps(result))
if __name__=="__main__":main()
