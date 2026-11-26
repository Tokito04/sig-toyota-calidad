"""Ejecutar desde raíz: python -m scripts.run_e3 --init (solo BD vacía dedicada)."""
import argparse
import json
import os
from pathlib import Path
import psycopg
from src.load.pg_loader import load_synthetic
from src.transform.export_gold import export_gold

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fixture-mode",action="store_true",required=True,help="Legacy test-only pipeline")
    p.add_argument("--init", action="store_true", help="Crear C1/C2 una sola vez")
    p.add_argument("--synthetic", type=Path, default=Path("data/synthetic"))
    p.add_argument("--gold", type=Path, default=Path("data/mock_gold_legacy"))
    args = p.parse_args()
    dsn = os.environ.get("POSTGRES_DSN")
    if not dsn:
        p.error("Falta POSTGRES_DSN")
    with psycopg.connect(dsn, autocommit=True) as conn:
        if args.init:
            with conn.transaction():
                for path in ("src/contracts/schema.sql","sql/kpis.sql"):
                    conn.execute(Path(path).read_text(encoding="utf-8"))
        counts = load_synthetic(conn,args.synthetic)
        manifest = export_gold(conn,args.gold)
    print(json.dumps({"loaded":counts,"gold":manifest},ensure_ascii=False))

if __name__ == "__main__":
    main()
