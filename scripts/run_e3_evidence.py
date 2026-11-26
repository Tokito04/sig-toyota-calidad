"""Independent supplementary analysis for v3/v4; no database writes."""
import argparse,json
from pathlib import Path
from src.quality.e2_package_v4 import verify_package
from src.synthetic.evidence_scenarios import generate_evidence
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--e2-package",type=Path,required=True)
    p.add_argument("--taxonomy",type=Path,required=True)
    p.add_argument("--references",type=Path,default=Path("config/e3_external_references.json"))
    p.add_argument("--output",type=Path,default=Path("data/calibrated/evidence_scenarios.json"))
    a=p.parse_args()
    taxonomy=json.loads(a.taxonomy.read_text(encoding="utf-8"))
    result=generate_evidence(verify_package(a.e2_package,taxonomy),a.references,a.output)
    print(json.dumps({"recall_scenarios":len(result["recall_labor_sensitivity"]),"rework_unit_scenarios":len(result["rework_unit_sensitivity"]),"actual_copq":result["actual_copq"]}))
if __name__=="__main__": main()
