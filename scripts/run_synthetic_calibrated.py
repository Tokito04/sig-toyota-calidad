import argparse,json
from pathlib import Path
from src.quality.e2_package_v3 import verify_package
from src.synthetic.calibrated_generator import generate

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--e2-package",type=Path,required=True)
    p.add_argument("--taxonomy",type=Path,required=True)
    p.add_argument("--assumptions",type=Path,default=Path("config/synthetic_assumptions.json"))
    p.add_argument("--output",type=Path,default=Path("data/calibrated/scenarios.json"))
    a=p.parse_args()
    taxonomy=json.loads(a.taxonomy.read_text(encoding="utf-8"))
    result=generate(verify_package(a.e2_package,taxonomy),taxonomy,a.assumptions,a.output)
    print(json.dumps({"cohorts":len(result["cohorts"]),"campaign_scenarios":len(result["campaign_labor_scenarios"]),"missing":result["missing"]},ensure_ascii=False))
if __name__=="__main__": main()
