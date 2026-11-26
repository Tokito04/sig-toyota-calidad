import argparse,json,os
from pathlib import Path
from collections import Counter
from src.quality.ewr_dimensional import audit
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=Path,default=Path("data/calibrated/ewr_production.json"))
    p.add_argument("--audit-only",action="store_true")
    p.add_argument("--approve-ewr",action="store_true")
    p.add_argument("--activate",action="store_true")
    a=p.parse_args()
    d=audit(a.input)
    if a.audit_only:
        latest=max((r["report_year"],r["report_quarter"]) for r in d["snapshots"])
        print(json.dumps({"segments":len(d["segments"]),"snapshots":len(d["snapshots"]),"latest":dict(Counter(r["status"] for r in d["snapshots"] if (r["report_year"],r["report_quarter"])==latest)),"all":dict(Counter(r["status"] for r in d["snapshots"]))}))
        return
    if not a.approve_ewr: p.error("Explicit --approve-ewr required")
    import psycopg
    from src.load.e3_migrations import apply_migrations
    from src.load.ewr_pg import load_ewr
    with psycopg.connect(os.environ["POSTGRES_DSN"],autocommit=True) as conn:
        with conn.transaction():
            if conn.execute("SELECT to_regclass('e3_migrations')").fetchone()[0] is None:
                raise ValueError("Initialize analytical E3 schema before EWR")
            apply_migrations(conn,include_ewr=True)
            result=load_ewr(conn,a.input,activate=a.activate)
        print(json.dumps(result))
if __name__=="__main__":main()
