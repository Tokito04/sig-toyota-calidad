"""Revalidate audited EWR artifact; derive conservative exact-name aggregates."""
import hashlib,json,re
from collections import Counter,defaultdict
from pathlib import Path
from src.extract.ewr_production import MODELS,YEARS,normalize,FIELDS
from src.transform.ewr_production import key
CODES={"SIF":"ICE","HEV":"HEV","EBP":"BEV","PHV":"PHEV"}
RULE="EWR-HEV-SIF-v1"
def aggregate(group):
    if not group: return None,"missing"
    if any(r["fuelPropulsionSystem"] not in CODES or not r["platform"] or not r["typeCode"] or r["fuelSystem"] or r["brakeSystem"] for r in group): return None,"ambiguous_breakdown"
    if len(group)==1: return group[0]["totalProduction"],"reported"
    if len(group)==2 and {r["fuelPropulsionSystem"] for r in group}=={"HEV","SIF"} and len({(r["make"],r["model"],r["modelYear"],r["reportYear"],r["reportQuarter"],r["platform"],r["typeCode"]) for r in group})==1:
        return sum(r["totalProduction"] for r in group),"controlled_sum"
    return None,"ambiguous_breakdown"
def digest_ok(x): return isinstance(x,str) and re.fullmatch("[0-9a-f]{64}",x) is not None
def audit(path):
    raw=Path(path).read_bytes(); d=json.loads(raw)
    if d.get("version")!="1.0" or d.get("disjoint_breakdown_operator_reviewed") is not False or d.get("exact_duplicates")!=0: raise ValueError("Unsupported EWR artifact")
    if d.get("package_sha256") is not None and not digest_ok(d["package_sha256"]): raise ValueError("Invalid E2 package digest")
    provenance={};groups=defaultdict(list);seen=set();counts=Counter()
    for p in d["provenance"]:
        period=(p["year"],p["quarter"])
        if type(period[0]) is not int or not 2019<=period[0]<=2026 or type(period[1]) is not int or not 1<=period[1]<=4 or period in provenance: raise ValueError("Invalid period")
        if p["acquisition"]!="public_api" or p["source"]!="https://api.nhtsa.gov/ewr/productions" or not digest_ok(p["sha256"]) or not digest_ok(p["catalog_sha256"]) or p["expected_rows"]!=p["input_rows"] or type(p["report_id"]) is not int or p["report_id"]<=0: raise ValueError("Invalid provenance")
        if any(type(p[k]) is not int or p[k]<0 for k in ("expected_rows","input_rows","pages")): raise ValueError("Invalid metadata counts")
        hashes=p["page_sha256"]
        if not hashes or p["pages"]!=len(hashes) or not all(map(digest_ok,hashes)): raise ValueError("Invalid page hashes")
        expected=hashes[0] if len(hashes)==1 else hashlib.sha256(json.dumps(hashes,separators=(",",":")).encode()).hexdigest()
        if expected!=p["sha256"] or type(p["selected_rows"]) is not int or not 0<=p["selected_rows"]<=p["input_rows"]: raise ValueError("Invalid provenance counts or hash")
        provenance[period]=p
    if not provenance or len({p["report_id"] for p in provenance.values()})!=len(provenance) or len({p["catalog_sha256"] for p in provenance.values()})!=1: raise ValueError("Inconsistent catalog")
    for r in d["segments"]:
        period=(r["reportYear"],r["reportQuarter"])
        if period not in provenance or normalize(r,*period)!=r or type(r["totalProduction"]) is not int or r["totalProduction"]>9223372036854775807: raise ValueError("Invalid segment")
        k=period+key(r)
        if k in seen: raise ValueError("Duplicate segment")
        seen.add(k);counts[period]+=1;groups[period+(r["model"],r["modelYear"])].append(r)
    if any(counts[k]!=p["selected_rows"] for k,p in provenance.items()): raise ValueError("Segment count mismatch")
    snapshots=[]
    for period in sorted(provenance):
        for model in MODELS:
            for year in YEARS:
                g=groups[period+(model,year)]
                n,status=aggregate(g)
                if n is not None and n>9223372036854775807: raise ValueError("Aggregate exceeds bigint")
                snapshots.append({"report_year":period[0],"report_quarter":period[1],"model":model,"model_year":year,"production_cumulative":n,"status":status,"segments":len(g)})
    # Legacy snapshots are derived; do not trust their totals or complaint proxy.
    return {"sha256":hashlib.sha256(raw).hexdigest(),"provenance":[provenance[k] for k in sorted(provenance)],"segments":sorted(d["segments"],key=lambda r:(r["reportYear"],r["reportQuarter"],key(r))),"snapshots":snapshots,"package_sha256":d.get("package_sha256")}
