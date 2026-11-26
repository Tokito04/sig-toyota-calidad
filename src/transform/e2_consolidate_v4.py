"""Consolidate 35 E2 cohorts, retaining local source fingerprints."""
from datetime import date,datetime,timezone
from pathlib import Path
from collections import Counter
import tempfile
from src.quality.e2_package_v3 import digest
from src.quality.e2_package_v4 import MODELS,YEARS,CAMPAIGN,read,dump,parse_lines,reconcile,write_records,counts,verify_v4

def collect(root):
    root=Path(root); rows=[]; coverage=[]; dates=[]
    if {p.relative_to(root).as_posix() for p in root.glob("*/*/manifest.json")}!={f"{m}/{y}/manifest.json" for m in MODELS for y in YEARS}: raise ValueError("Unexpected or missing cohort manifests")
    for model in MODELS:
        for year in YEARS:
            folder=root/model/str(year)
            mp=folder/"manifest.json"; rp=folder/"nhtsa_clean.jsonl"
            if mp.is_symlink() or rp.is_symlink(): raise ValueError("Symlink not allowed")
            m=read(mp); batch=parse_lines(rp)
            if m.get("api_source")!="https://www.nhtsa.gov/nhtsa-datasets-and-apis" or m.get("errors")!=[] or m.get("narratives_included_provisionally") is not False or m.get("queries_per_kind")!={"complaints":1,"recalls":1} or any(m["excluded_by_limit_per_kind"].values()) or any(m["rejected_missing_id_per_kind"].values()): raise ValueError("Incomplete or rejected cohort")
            c=counts(batch)
            if c!=m["unique_records_per_kind"] or len(batch)!=m["clean_records"] or any((r["model"],r["model_year"],r["make"])!=(model,year,"Toyota") for r in batch): raise ValueError("Cohort mismatch")
            dt=datetime.fromisoformat(m["generated_utc"])
            if dt.tzinfo is None: raise ValueError("Missing UTC offset")
            dates.append(dt.astimezone(timezone.utc).date())
            coverage.append({"model":model,"year":year,"counts":c,"generated_utc":m["generated_utc"],"manifest_sha256":digest(mp),"jsonl_sha256":digest(rp)})
            rows.extend(batch)
    cutoff=max(dates)
    original,analytical,changes=reconcile(rows,cutoff)
    return original,analytical,changes,{"cohorts":coverage,"exact_duplicates":len(rows)-len(original)},cutoff

def query_units(campaigns,session=None):
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    import time
    own=session is None
    client=session or requests.Session()
    if own:
        client.mount("https://",HTTPAdapter(max_retries=Retry(total=3,backoff_factor=.5,status_forcelist=[429,500,502,503,504],allowed_methods=["GET"])))
    result={}
    try:
        for key in sorted(campaigns):
            if not CAMPAIGN.fullmatch(key): raise ValueError("Invalid campaign ID")
            response=client.get("https://api.nhtsa.gov/recalls/campaignNumber",params={"campaignNumber":key},timeout=(8,30),allow_redirects=False)
            if response.status_code!=200: raise ValueError("Campaign endpoint failed")
            records=response.json()["results"]
            if not records or any(r.get("NHTSACampaignNumber")!=key for r in records): raise ValueError("Unexpected campaign response")
            values=set()
            for r in records:
                v=r.get("PotentialNumberofUnitsAffected")
                if type(v) is int and 0<=v<=2147483647: values.add(v)
                elif isinstance(v,str) and v.isascii() and v.isdecimal() and int(v)<=2147483647: values.add(int(v))
                elif v is not None: raise ValueError("Invalid campaign total")
            if len(values)!=1: raise ValueError("Missing or inconsistent campaign total")
            result[key]=values.pop()
            if own: time.sleep(.3)
    finally:
        if own: client.close()
    return result

def pdf_context(path):
    if path is None: return {"campaigns":[],"vehicles":[]}
    result={"campaigns":[],"vehicles":[]}
    for p in read(path):
        if p["source_agency"]!="NHTSA" or p["affected_count_scope"]!="CAMPAIGN_TOTAL_NOT_PER_MODEL": raise ValueError("Invalid PDF scope")
        result["campaigns"].append({"campaign_number":p["campaign_number"],"submission_date":p["submission_date"],"campaign_total_units":p["potentially_affected_campaign_total"],"source_url":p["source_url"],"sha256":p["sha256"]})
        for v in p["vehicles"]:
            result["vehicles"].append({"campaign_number":p["campaign_number"],**{k:v[k] for k in ("make","model_as_reported","model_year_start","model_year_end")}})
    return result

def prepare(root,output,*,privacy_reviewed=False,pdf=None,session=None):
    if not privacy_reviewed: raise ValueError("Manual privacy review required")
    output=Path(output)
    if output.exists(): raise ValueError("Output exists; preserve previous package")
    original,analytical,changes,provenance,cutoff=collect(root)
    campaigns={r["external_id"] for r in analytical if r["record_type"]=="recalls"}
    units=query_units(campaigns,session)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        folder=Path(temp)/"package";folder.mkdir()
        write_records(folder/"original.jsonl",original);write_records(folder/"analytical.jsonl",analytical)
        for name,value in (("dq_changes.json",changes),("campaign_units.json",units),("provenance.json",provenance),("pdf_context.json",pdf_context(pdf))): dump(folder/name,value)
        manifest={"version":"e2-e3-v4","cutoff":cutoff.isoformat(),"privacy_reviewed":True,"counts":counts(analytical),"campaigns":len(units),"campaign_source":"https://api.nhtsa.gov/recalls/campaignNumber","campaign_checked_utc":datetime.now(timezone.utc).isoformat(),"dq_changes":len(changes),"files":{p.name:digest(p) for p in folder.iterdir()}}
        dump(folder/"manifest_v4.json",manifest)
        verify_v4(folder,{})
        folder.rename(output)
    return {k:v for k,v in manifest.items() if k!="files"}
