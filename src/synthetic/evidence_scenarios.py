"""Supplemental sensitivity analysis, not Toyota financial facts."""
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
import json
from pathlib import Path
from src.quality.e2_package_v3 import digest

def num(value):
    if isinstance(value,bool): raise ValueError("Boolean is not numeric")
    try: n=Decimal(str(value))
    except (InvalidOperation,ValueError): raise ValueError("Invalid number") from None
    if not n.is_finite() or n<0: raise ValueError("Invalid number")
    return n

def money(n):
    return str(n.quantize(Decimal(".01"),rounding=ROUND_HALF_UP))

def labor_interval(value,rse):
    """Normal approximation, sampling uncertainty only."""
    mean=num(value); relative=num(rse)/100
    if relative>1: raise ValueError("Invalid RSE")
    delta=Decimal("1.96")*mean*relative
    return max(Decimal(0),mean-delta),mean,mean+delta

def exposure(units,coverage,hours,rate,rse):
    n=num(units); f=num(coverage); h=num(hours)
    if n!=n.to_integral_value() or f>1 or h<=0: raise ValueError("Invalid exposure inputs")
    lo,mid,hi=labor_interval(rate,rse)
    workload=n*f*h
    return {"expected_workload_hours":str(workload),"low_usd":money(workload*lo),"central_usd":money(workload*mid),"high_usd":money(workload*hi)}

def build_evidence(package,config):
    if config["version"]!="1.0" or config["period"]!="2026-06": raise ValueError("Unsupported reference")
    if config["labor"]["manufacturing"]["value"]!="59.23" or config["labor"]["manufacturing"]["rse_percent"]!="3.7" or config["labor"]["repair"]["value"]!="50.25" or config["labor"]["repair"]["rse_percent"]!="3.0": raise ValueError("Reference values require review")
    rows=[]
    for campaign,units in sorted(package["units"].items()):
        for coverage in config["scenario_coverage"]:
            for hours in config["scenario_hours"]:
                rate=config["labor"]["repair"]
                rows.append({"campaign_number":campaign,"potential_units":units,"coverage_assumption":coverage,"hours_per_unit_assumption":hours,"rate_usd_per_hour":rate["value"],**exposure(units,coverage,hours,rate["value"],rate["rse_percent"]),"kind":"conditional_labor_only_not_observed","reference":"repair","price_period":config["period"]})
    if len({(r["campaign_number"],r["coverage_assumption"],r["hours_per_unit_assumption"]) for r in rows})!=len(rows): raise ValueError("Duplicate scenario")
    rate=config["labor"]["manufacturing"]
    rework=[{"basis":"per_1000_produced_hypothetical","rework_fraction_assumption":f,"hours_per_rework_assumption":h,**exposure(1000,f,h,rate["value"],rate["rse_percent"])} for f in ("0.005","0.01","0.02") for h in ("0.5","1","2")]
    return {"version":"1.0","package_sha256":package["digest"],"recall_labor_sensitivity":rows,"rework_unit_sensitivity":rework,"fleet_estimate":None,"actual_production":None,"actual_rework":None,"actual_warranty":None,"actual_copq":None,"references":config,"warning":"Coverage, hours and rework fractions are illustrative stress assumptions, not empirical estimates. Bounds reflect BLS sampling error only conditional on assumptions; not Toyota cost intervals. No parts, overhead, reimbursements or unique vehicle totals. Do not sum alternative scenarios."}

def generate_evidence(package,config_path,output):
    config_path=Path(config_path);output=Path(output)
    result=build_evidence(package,json.loads(config_path.read_text(encoding="utf-8")))
    result["reference_sha256"]=digest(config_path)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    return result
