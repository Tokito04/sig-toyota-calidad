"""Local read-only query plans, opt-in ANALYZE executes SELECTs."""
import argparse
import json
import os
from pathlib import Path
import psycopg
from src.transform.gold_v3 import SCHEMAS

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--analyze",action="store_true")
    p.add_argument("--output",type=Path,default=Path("test-results/e3-plans.json"))
    a=p.parse_args()
    dsn=os.environ.get("POSTGRES_DSN")
    if not dsn: p.error("Falta POSTGRES_DSN")
    plans={}
    with psycopg.connect(dsn,autocommit=True) as conn,conn.transaction(),conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute("SET LOCAL statement_timeout='120s'")
        for view in SCHEMAS:
            options="ANALYZE, BUFFERS, FORMAT JSON" if a.analyze else "FORMAT JSON"
            cur.execute("EXPLAIN ("+options+") SELECT * FROM e3_"+view[3:])
            plans[view]=cur.fetchone()[0]
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(plans,indent=2),encoding="utf-8")
if __name__=="__main__": main()
