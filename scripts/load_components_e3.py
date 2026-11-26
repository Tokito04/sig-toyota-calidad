import argparse,json,os
from src.transform.component_normalization import plan,summary
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--e2-package",default="data/interim/e2/handoff_v4")
    p.add_argument("--taxonomy",required=True)
    p.add_argument("--catalog",help="JSON list of individually reviewed atomic labels")
    p.add_argument("--audit-only",action="store_true")
    p.add_argument("--approve-components",action="store_true")
    p.add_argument("--activate",action="store_true")
    a=p.parse_args()
    h,metadata,rows=plan(a.e2_package,a.taxonomy,a.catalog)
    if a.audit_only:
        print(json.dumps(summary(rows),ensure_ascii=False,indent=2));return
    if not a.approve_components or not os.environ.get("POSTGRES_DSN"):p.error("Explicit approval and analytical POSTGRES_DSN required")
    import psycopg
    from src.load.e3_migrations import apply_migrations
    from src.load.component_pg import load_components
    with psycopg.connect(os.environ["POSTGRES_DSN"],autocommit=True) as conn:
        if conn.info.dbname=="sig_toyota_test":p.error("Not the test database")
        with conn.transaction():
            apply_migrations(conn,include_components=True)
            result=load_components(conn,h,metadata,rows,a.activate)
        print(json.dumps(result))
if __name__=="__main__":main()
