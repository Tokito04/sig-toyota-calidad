import argparse
import json
import sys
from pathlib import Path
from src.quality.gold_comparison import compare

def main():
    p=argparse.ArgumentParser(description="Compare two verified Gold ZIP releases offline")
    p.add_argument("--reference",required=True)
    p.add_argument("--candidate",required=True)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    try:
        report=compare(a.reference,a.candidate)
        if a.output:
            with a.output.open("x",encoding="utf-8") as f:
                json.dump(report,f,indent=2)
                f.write("\n")
    except Exception as exc:
        print(json.dumps({"status":"invalid","error_type":type(exc).__name__}),file=sys.stderr)
        return 2
    print(json.dumps(report,indent=2))
    return 0 if report["status"]=="equivalent" else 1

if __name__=="__main__":
    raise SystemExit(main())
