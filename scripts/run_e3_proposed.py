"""Ejecutar solo en BD dedicada con aprobación de ADR-0006."""
import argparse
import json
import os
from pathlib import Path
import psycopg
from src.load.pg_loader import load_synthetic
from src.load.e2_pg_loader import load_e2
from src.transform.gold_v3 import export_proposed

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--approve-proposal",action="store_true",required=True)
    p.add_argument("--loader",choices=("baseline","optimized"),default="baseline")
    p.add_argument("--init",action="store_true")
    p.add_argument("--migrate",action="store_true")
    p.add_argument("--e2",type=Path,required=True)
    p.add_argument("--taxonomy",type=Path,required=True)
    p.add_argument("--synthetic",type=Path,default=Path("data/synthetic"))
    p.add_argument("--gold",type=Path,default=Path("data/gold_v3"))
    a=p.parse_args()
    dsn=os.environ.get("POSTGRES_DSN")
    if not dsn: p.error("Falta POSTGRES_DSN")
    taxonomy=json.loads(a.taxonomy.read_text(encoding="utf-8"))
    if not isinstance(taxonomy,dict) or not taxonomy or any(not isinstance(k,str) or not isinstance(v,str) or not v.strip() for k,v in taxonomy.items()):
        p.error("Taxonomía debe ser objeto no vacío de componente a categoría aprobado por P2")
    p4_loader, e2_loader = load_synthetic, load_e2
    if a.loader == 'optimized':
        from src.load.pg_loader_fast import load_synthetic as p4_loader
        from src.load.e2_pg_loader_fast import load_e2 as e2_loader
    with psycopg.connect(dsn,autocommit=True) as conn:
        with conn.transaction():
            if a.init:
                for path in ("src/contracts/schema.sql","sql/kpis.sql"):
                    conn.execute(Path(path).read_text(encoding="utf-8"))
            if a.init or a.migrate:
                conn.execute(Path("sql/migrations/001_e3_propuesta.sql").read_text(encoding="utf-8"))
            conn.execute(Path("sql/kpis_e3_propuesta.sql").read_text(encoding="utf-8"))
        synthetic=p4_loader(conn,a.synthetic)
        e2=e2_loader(conn,a.e2,taxonomy)
        gold=export_proposed(conn,a.gold)
    print(json.dumps({"synthetic":synthetic,"e2":e2,"gold":str(gold)},ensure_ascii=False))
if __name__=="__main__":
    main()
