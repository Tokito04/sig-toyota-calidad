"""Ejecutar solo en BD dedicada con aprobación de ADR-0006."""
import argparse
import json
import os
from pathlib import Path
import psycopg
from src.quality.e3_quality import inspect_input, inspect_database
from src.quality.e2_handoff import check_handoff
from src.quality.e2_package_v4 import verify_package
from src.load.e2_package_v4 import load_verified
from src.observability.e3_run import Run
from src.load.e3_migrations import apply_migrations
from src.load.pg_loader import load_synthetic
from src.load.e2_pg_loader import load_e2
from src.transform.gold_v3 import export_proposed

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--approve-proposal",action="store_true",help="Legacy flag; ADR accepted as reported")
    p.add_argument("--fixture-mode",action="store_true",help="Legacy synthetic test data only; exports marked mock")
    p.add_argument("--assumptions",type=Path,default=Path("config/synthetic_assumptions.json"))
    p.add_argument("--warranty",type=Path,help="Optional synthetic warranty CSV")
    p.add_argument("--loader",choices=("baseline","optimized"),default="baseline")
    p.add_argument("--init",action="store_true")
    p.add_argument("--migrate",action="store_true")
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument("--e2",type=Path)
    source.add_argument("--e2-package",type=Path,help="Verified E2 v3/v4 handoff directory")
    p.add_argument("--e2-manifest",type=Path,help="Validate official E2 handoff manifest when available")
    p.add_argument("--taxonomy",type=Path,required=True)
    p.add_argument("--synthetic",type=Path,default=Path("data/synthetic"))
    p.add_argument("--gold",type=Path,default=None)
    p.add_argument("--reports",type=Path,default=Path("data/e3_runs"))
    a=p.parse_args()
    if a.gold is None: a.gold=Path("data/mock_gold" if a.fixture_mode else "data/gold_v3")
    if a.fixture_mode and a.e2_package: p.error("Do not mix verified E2 package with fixture generators")
    if not a.fixture_mode and not a.e2_package: p.error("Analytical runs require --e2-package; legacy inputs require --fixture-mode")
    if not a.fixture_mode and a.warranty: p.error("Legacy warranty generator is fixture only")
    dsn=os.environ.get("POSTGRES_DSN")
    if not dsn: p.error("Falta POSTGRES_DSN")
    taxonomy=json.loads(a.taxonomy.read_text(encoding="utf-8"))
    if not isinstance(taxonomy,dict) or not taxonomy or any(not isinstance(k,str) or not isinstance(v,str) or not v.strip() for k,v in taxonomy.items()):
        p.error("Taxonomía debe ser objeto no vacío de componente a categoría aprobado por P2")
    p4_loader, e2_loader = load_synthetic, load_e2
    if a.loader == 'optimized':
        from src.load.pg_loader_fast import load_synthetic as p4_loader
        from src.load.e2_pg_loader_fast import load_e2 as e2_loader
    run=Run(a.reports,a.loader)
    try:
        with run.stage("preflight"):
            package=verify_package(a.e2_package,taxonomy) if a.e2_package else None
            if package:
                a.e2=package["path"]
                run.report("package_quality",{"counts":package["counts"],"campaigns":len(package["units"]),"unmapped_rows":sum(package["unmapped"].values()),"dq_changes":len(package["dq_changes"]) if package.get("version")=="v4" else 1,"pdf_campaigns":len(package["pdf"]),"package_sha256":package["digest"]})
            if package:
                from src.synthetic.calibrated_generator import generate
                calibrated=generate(package,taxonomy,a.assumptions,run.folder/"scenarios.json")
            report=inspect_input(a.e2,taxonomy)
            run.report("input_quality",report)
            if report["blocked"]: raise ValueError("E2 quality gate failed")
            if a.e2_manifest:
                handoff=check_handoff(a.e2,a.e2_manifest,taxonomy)
                run.report("handoff",handoff)
                if handoff["blocked"]: raise ValueError("E2 handoff quality gate failed")
            elif not package:
                run.event("handoff_manifest_missing")
        with psycopg.connect(dsn,autocommit=True) as conn:
            with run.stage("schema"):
                with conn.transaction():
                    if a.init:
                        for path in ("src/contracts/schema.sql","sql/kpis.sql"):
                            conn.execute(Path(path).read_text(encoding="utf-8"))
                    if a.init or a.migrate:
                        apply_migrations(conn,include_campaign=bool(package))
                    conn.execute(Path("sql/kpis_e3_propuesta.sql").read_text(encoding="utf-8"))
                    has_campaign=conn.execute("SELECT to_regclass('fact_recall_campana')").fetchone()[0]
                    if package and not has_campaign: raise ValueError("Run with --migrate for v3")
                    if has_campaign and not package: raise ValueError("Use v3/v4 package in migrated database")
                    conn.execute(Path("sql/kpis_e3_campana_v3.sql" if has_campaign else "sql/kpis_e3_campana.sql").read_text(encoding="utf-8"))
            with conn.transaction():
                if not package:
                    with run.stage("load_p4"):
                        synthetic=p4_loader(conn,a.synthetic)
                with run.stage("load_e2"):
                    e2=load_verified(conn,package,taxonomy,e2_loader) if package else e2_loader(conn,a.e2,taxonomy)
                if package:
                    from src.load.calibrated_pg import load_calibrated
                    with run.stage("load_calibrated"):
                        synthetic=load_calibrated(conn,calibrated)
                if a.warranty:
                    from src.synthetic.garantias_e3 import load as load_warranty
                    with run.stage("load_warranty"):
                        run.report("warranty",{"rows":load_warranty(conn,a.warranty),"nature":"synthetic"})
                with run.stage("quality"):
                    quality=inspect_database(conn)
                    run.report("database_quality",quality)
                    if quality["blockers"]: raise ValueError("Database quality gate failed")
            with run.stage("gold"):
                gold=export_proposed(conn,a.gold,mock=a.fixture_mode,calibrated=bool(package))
        result={"run_id":run.id,"synthetic":synthetic,"e2":e2,"gold":str(gold)}
        run.report("summary",result)
        run.event("run_finished")
        print(json.dumps(result,ensure_ascii=False))
    except Exception as e:
        run.event("run_failed",error_type=type(e).__name__)
        raise SystemExit("E3 failed; see aggregate run reports: "+run.id) from None
if __name__=="__main__":
    main()
