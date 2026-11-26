import argparse,json
from pathlib import Path
from src.transform.e2_consolidate_v4 import prepare,collect
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--out",type=Path,default=Path("data/interim/e2/handoff_v4"))
    p.add_argument("--pdf",type=Path)
    p.add_argument("--privacy-reviewed",action="store_true")
    p.add_argument("--diagnose",action="store_true")
    a=p.parse_args()
    if a.diagnose:
        original,analytical,changes,provenance,cutoff=collect(a.root)
        from collections import Counter
        print(json.dumps({"rows":len(original),"duplicates":provenance["exact_duplicates"],"date_rules":dict(Counter(c["reason"] for c in changes)),"components":dict(Counter(r.get("component","").strip().upper() for r in analytical))},ensure_ascii=False,indent=2))
    else: print(json.dumps(prepare(a.root,a.out,privacy_reviewed=a.privacy_reviewed,pdf=a.pdf),ensure_ascii=False,indent=2))
if __name__=="__main__": main()
