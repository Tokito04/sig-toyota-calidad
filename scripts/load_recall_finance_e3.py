import argparse,json,os
from pathlib import Path
from src.load.recall_finance import registry,load_reference
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--references",type=Path,default=Path("config/recall_finance_references.json"))
    p.add_argument("--audit-only",action="store_true")
    p.add_argument("--approve-finance",action="store_true")
    p.add_argument("--activate",action="store_true")
    a=p.parse_args()
    h,c,rows=registry(a.references)
    if a.audit_only:
        print(json.dumps({"reference_sha256":h,"scenarios":len(rows),"actual_copq":None}));return
    if not a.approve_finance or not os.environ.get("POSTGRES_DSN"):p.error("Explicit approval and analytical POSTGRES_DSN required")
    import psycopg
    from src.load.e3_migrations import apply_migrations
    with psycopg.connect(os.environ["POSTGRES_DSN"],autocommit=True) as conn:
        if conn.info.dbname=="sig_toyota_test":p.error("Not the test database")
        with conn.transaction():
            conn.execute("SELECT pg_advisory_xact_lock(20261125)")
            if conn.execute("SELECT to_regclass('fact_recall_campana')").fetchone()[0] is None:raise ValueError("Campaign migration required")
            if not conn.execute("SELECT count(*) FROM fact_recall_campana").fetchone()[0]:raise ValueError("Load real campaign package first")
            for t in ("fact_parque","fact_retrabajo","fact_garantia","param_costos"):
                if conn.execute("SELECT count(*) FROM "+t).fetchone()[0]:raise ValueError("Unexpected prior data: "+t)
            apply_migrations(conn,include_finance=True)
            result=load_reference(conn,a.references,a.activate)
        print(json.dumps(result))
if __name__=="__main__":main()
