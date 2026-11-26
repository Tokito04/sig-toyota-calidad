import argparse,os,json
from src.transform.gold_extended import read_snapshot,publish,verify
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",default="data/gold_extended")
    p.add_argument("--verify-only",action="store_true")
    a=p.parse_args()
    if a.verify_only:
        print(verify(a.output));return
    if not os.environ.get("POSTGRES_DSN"):p.error("POSTGRES_DSN required")
    import psycopg
    with psycopg.connect(os.environ["POSTGRES_DSN"],autocommit=True) as conn:
        if conn.info.dbname not in ("sig_toyota","sig_toyota_analitica"):p.error("Expected sig_toyota or sig_toyota_analitica")
        data,meta=read_snapshot(conn)
    run=publish(a.output,data,meta)
    print(json.dumps({"release":str(run),"datasets":{k:len(v[2]) for k,v in data.items()},"provenance":meta},indent=2))
if __name__=="__main__":main()
