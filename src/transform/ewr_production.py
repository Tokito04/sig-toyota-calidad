"""Deterministic snapshots. Never sum the same model year across quarters."""
from collections import defaultdict
from decimal import Decimal,ROUND_HALF_UP
from src.extract.ewr_production import MODELS,YEARS,FIELDS
def key(r):
    return tuple(r[k] for k in ("model","modelYear","typeCode","platform","fuelPropulsionSystem","fuelSystem","brakeSystem"))
def process(rows,provenance,*,disjoint_verified=False):
    periods=[(p["year"],p["quarter"]) for p in provenance]
    if len(set(periods))!=len(periods) or not periods: raise ValueError("Duplicate or missing report periods")
    byperiod=defaultdict(dict); duplicates=0
    for r in rows:
        period=(r["reportYear"],r["reportQuarter"])
        if period not in periods: raise ValueError("Untracked period")
        k=key(r)
        if k in byperiod[period]:
            if byperiod[period][k]!=r: raise ValueError("Conflicting production grain")
            duplicates+=1;continue
        byperiod[period][k]=r
    snapshots=[]; prior={}
    for period in sorted(periods):
        grouped=defaultdict(list)
        for k,r in byperiod[period].items(): grouped[k[:2]].append(r)
        for model in MODELS:
            for my in YEARS:
                group=grouped.get((model,my),[])
                # Multiple breakdown rows cannot be summed without confirming disjoint categories.
                total=sum(r["totalProduction"] for r in group) if group and (len(group)==1 or disjoint_verified) else None
                prev=prior.get((model,my))
                status="missing" if not group else "ambiguous_breakdown" if total is None else "reported"
                revised=total is not None and prev is not None and total<prev
                snapshots.append({"model":model,"model_year":my,"report_year":period[0],"report_quarter":period[1],"production_cumulative":total,"segments":len(group),"status":status,"downward_revision":revised,"active_fleet":None})
                if total is not None: prior[(model,my)]=total
    latest=[r for r in snapshots if (r["report_year"],r["report_quarter"])==max(periods)]
    return {"version":"1.0","scope":"EWR production for US market, not active fleet or plant output","snapshots":snapshots,"latest":latest,"segments":[r for p in sorted(byperiod) for _,r in sorted(byperiod[p].items())],"provenance":sorted(provenance,key=lambda p:(p["year"],p["quarter"])),"exact_duplicates":duplicates,"disjoint_breakdown_operator_reviewed":disjoint_verified,"warning":"No forward fill, no summing across quarters, no inference of registrations, plants, rework or warranty. Latest selected report is not necessarily final model-year production."}
def link_complaints(result,package):
    """Historical report counts divided by production proxy, never a fleet rate."""
    from src.quality.e2_package_v4 import parse_lines
    from collections import Counter
    counts=Counter()
    for r in parse_lines(package["path"]):
        if r["record_type"]=="complaints" and r.get("date_complaint_filed"):
            counts[(r["model"].strip().upper(),r["model_year"],int(r["date_complaint_filed"][:4]))]+=1
    # Q4 snapshot is necessary for a calendar-year proxy; no future leakage.
    index={(r["model"],r["model_year"],r["report_year"]):r for r in result["snapshots"] if r["report_quarter"]==4}
    out=[]
    for (model,my,year),n in sorted(counts.items()):
        r=index.get((model,my,year)); total=r["production_cumulative"] if r else None
        value=str((Decimal(n)*10000/total).quantize(Decimal(".01"),rounding=ROUND_HALF_UP)) if total else None
        out.append({"model":model,"model_year":my,"complaint_calendar_year":year,"complaints":n,"production_proxy":total,"reports_per_10k_produced_proxy":value,"active_fleet_rate":None})
    return out
