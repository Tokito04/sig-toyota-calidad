"""CLI for isolated E3 reproduction; offline preflight by default."""
import argparse
import json
import os
import sys
from src.orchestration.e3_pipeline import execute

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--e2-package",default="data/interim/e2/handoff_v4")
    p.add_argument("--taxonomy",default="taxonomy_provisional.json")
    p.add_argument("--ewr",default="data/calibrated/ewr_production.json")
    p.add_argument("--fleet",default="config/fleet_survival_sources.json")
    p.add_argument("--finance",default="config/recall_finance_references.json")
    p.add_argument("--catalog")
    p.add_argument("--output",default="data/e3_runs")
    p.add_argument("--loader",choices=("baseline","optimized"),default="baseline")
    p.add_argument("--execute",action="store_true",help="Authorize writes to local sig_toyota_repro only")
    a=p.parse_args()
    try:
        result=execute(dsn=os.getenv("E3_REPRO_POSTGRES_DSN"),e2_package=a.e2_package,
            taxonomy=a.taxonomy,ewr=a.ewr,fleet=a.fleet,finance=a.finance,catalog=a.catalog,
            output=a.output,loader=a.loader,execute_writes=a.execute)
    except Exception as exc:
        # Do not emit DSN, input records or database exception detail.
        print(json.dumps({"status":"failed","error_type":type(exc).__name__}),file=sys.stderr)
        return 1
    print(json.dumps(result,indent=2,ensure_ascii=False))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
