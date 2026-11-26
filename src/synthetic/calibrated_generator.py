"""Deterministic evidence-linked scenarios; never infer internal Toyota facts."""
import json
from decimal import Decimal,ROUND_HALF_UP
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from src.synthetic.profile_nhtsa import profile
from src.quality.e2_package_v3 import digest

def number(v):
    if isinstance(v,bool): raise ValueError("Invalid numeric value")
    n=Decimal(str(v))
    if not n.is_finite() or n<0: raise ValueError("Invalid numeric value")
    return n
def whole(v):
    n=number(v)
    if n!=n.to_integral_value() or n>2147483647: raise ValueError("Invalid count")
    return int(n)
def source(config,key,kind,scope):
    s=config["sources"][key]
    u=urlparse(s["url"])
    if u.scheme!="https" or not u.hostname or not s.get("locator") or not s.get("period") or not s.get("scope") or s.get("kind")!=kind or s.get("metric")!=scope:
        raise ValueError("Evidence metadata incompatible with metric")
    return s
def build(package,taxonomy,config):
    if config.get("market")!="US" or config.get("version")!="1.0": raise ValueError("Unsupported assumptions")
    cohorts=profile(package,taxonomy)
    bykey={(r["model"],r["model_year"]):r for r in cohorts}
    fleet=[]; production=[]; warranty=[]
    seen=set()
    def cohort(r):
        key=(r["model"].strip().casefold(),whole(r["model_year"]))
        if key not in bykey: raise ValueError("Cohort not observed in E2")
        return key,bykey[key]
    def evidence(r,metric):
        s=source(config,r["source"],"reviewed_input",metric)
        if s.get("market")!="US" or s.get("reviewed") is not True or not r.get("justification") or not s.get("reviewed_by") or not s.get("review_date"): raise ValueError("Evidence requires review and justification")
        return s
    def unique(key):
        if key in seen: raise ValueError("Duplicate scenario key")
        seen.add(key)
    for r in config["fleet"]:
        key,p=cohort(r); year=whole(r["year"])
        if year not in p["complaint_years"] or year<key[1]: raise ValueError("Fleet period not supported")
        unique(("fleet",*key,year))
        s=evidence(r,"active_fleet_model_year")
        if (s.get("model","").casefold(),s.get("model_year"),s.get("year"))!=(*key,year): raise ValueError("Fleet evidence grain mismatch")
        units=whole(r["units"])
        if s.get("unit")!="vehicles" or whole(s["value"])!=units: raise ValueError("Fleet value not supported by evidence")
        if units==0: raise ValueError("Zero denominator not usable")
        fleet.append({"model":key[0],"model_year":key[1],"year":year,"units":units,"source":r["source"],"justification":r["justification"],"kind":"external_estimate"})
    for r in config["production"]:
        key,p=cohort(r); dt=date.fromisoformat(r["date"])
        if dt.year!=key[1] or dt.year>max(p["report_years"],default=key[1]): raise ValueError("Production period unsupported")
        unique(("production",*key,r["date"],r["plant"]))
        s=evidence(r,"production_model_year_plant_period")
        if (s.get("model","").casefold(),s.get("model_year"),s.get("date"),s.get("plant"))!=(*key,r["date"],r["plant"]): raise ValueError("Production evidence grain mismatch")
        produced=whole(r["produced"])
        if s.get("unit")!="vehicles" or whole(s["value"])!=produced: raise ValueError("Production value not supported by evidence")
        rate=number(r["scenario_rework_rate"]); hours=number(r["scenario_hours_per_unit"])
        if rate>1 or not r.get("scenario_justification"): raise ValueError("Invalid rework assumption")
        repaired=int((produced*rate).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
        production.append({"model":key[0],"model_year":key[1],"date":r["date"],"plant":r["plant"],"produced":produced,"reworked":repaired,"hours":str((repaired*hours).quantize(Decimal(".01"),rounding=ROUND_HALF_UP)),"source":r["source"],"scenario_justification":r["scenario_justification"],"kind":"hypothetical_not_observed"})
    for r in config["warranty"]:
        key,p=cohort(r)
        if r["category"]=="OTRO" or r["category"] not in p["components"]: raise ValueError("Warranty category not observed")
        unique(("warranty",*key,r["category"]))
        s=evidence(r,"repair_unit_cost")
        if s.get("category")!=r["category"] or s.get("unit")!="USD/repair" or number(s["value"])!=number(r["unit_cost"]): raise ValueError("Repair cost scope mismatch")
        # No claims fabricated; cost sensitivity only, no total without independent claim count.
        warranty.append({"model":key[0],"model_year":key[1],"category":r["category"],"unit_cost":str(number(r["unit_cost"])),"source":r["source"],"claim_count":None,"total_cost":None,"kind":"hypothetical_unit_cost"})
    bls=config["sources"]["bls_2026q2_manufacturing"]
    if bls["url"]!="https://www.bls.gov/news.release/ecec.htm" or bls["period"]!="2026-06" or bls["value"]!="59.23" or bls["unit"]!="USD/hour": raise ValueError("Unexpected reference; review source revision")
    labor=number(bls["value"])
    scenarios=[]
    names=set()
    for scenario in config["campaign_labor_scenarios"]:
        name=scenario["name"]; hours=number(scenario["hours_per_unit"])
        if name in names or hours<=0: raise ValueError("Invalid scenario")
        names.add(name)
        for campaign,units in sorted(package["units"].items()):
            scenarios.append({"campaign_number":campaign,"potential_units":units,"scenario":name,"hours_per_unit":str(hours),"labor_usd_per_hour":str(labor),"labor_exposure_usd":str((units*hours*labor).quantize(Decimal(".01"))),"kind":"hypothetical_full_coverage_labor_only","source":"bls_2026q2_manufacturing"})
    return {"version":"1.0","package_sha256":package["digest"],"cohorts":cohorts,"fleet":fleet,"production":production,"warranty":warranty,"campaign_labor_scenarios":scenarios,"missing":{"fleet_cohort_years":sum(len(p["complaint_years"]) for p in cohorts)-len(fleet),"production_cohorts":len(bykey)-len({(p["model"],p["model_year"]) for p in production}),"warranty_claims":"unknown"},"sources":config["sources"],"warning":"NHTSA sample is not representative; scenarios are not observed Toyota costs or repairs."}

def generate(package,taxonomy,config_path,output):
    config_path=Path(config_path); output=Path(output)
    config=json.loads(config_path.read_text(encoding="utf-8"))
    result=build(package,taxonomy,config)
    result["assumptions_sha256"]=digest(config_path)
    result["taxonomy_sha256"]=__import__("hashlib").sha256(json.dumps(taxonomy,sort_keys=True).encode()).hexdigest()
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    return result
