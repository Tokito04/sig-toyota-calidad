"""Variable-size E2 handoff. No network or database writes."""
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from src.load.e2_pg_loader import validate
from src.quality.e2_package_v3 import digest

RULE="DQ-FECHA-04"
MODELS=("Corolla","Camry","RAV4","Prius","bZ4X")
YEARS=tuple(range(2020,2027))
CAMPAIGN=re.compile(r"[0-9]{2}[A-Z][0-9]{6}")
def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
def dump(path,value):
    Path(path).write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
def write_records(path,rows):
    Path(path).write_text("".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows),encoding="utf-8")
def identity(r):
    return hashlib.sha256("|".join(str(r[k]) for k in ("record_type","external_id","make","model","model_year")).encode()).hexdigest()[:32]
def normalized(r,cutoff):
    """Only deterministic, conservative rules; original values never overwritten."""
    if not isinstance(r,dict): raise ValueError("Record must be object")
    row=dict(r); changes=[]
    if type(row.get("model_year")) is not int: raise ValueError("Invalid model year")
    if row.get("record_type") not in ("complaints","recalls"): raise ValueError("Unknown record type")
    fields=("date_complaint_filed","date_of_incident") if row["record_type"]=="complaints" else ("report_received_date",)
    def change(k,reason):
        changes.append({"record_id":row["record_id"],"field":k,"original":row[k],"analytical":None,"rule":RULE,"reason":reason})
        row[k]=None
    for k in fields:
        v=row.get(k)
        if v is None: continue
        try:
            d=date.fromisoformat(v)
            if d.isoformat()!=v: raise ValueError()
        except (ValueError,TypeError):
            change(k,"invalid_iso");continue
        if d>cutoff: change(k,"after_extraction_date")
        elif d<date(1900,1,1): change(k,"outside_supported_history")
        elif k=="date_of_incident" and d.year<row["model_year"]-2: change(k,"incident_far_before_model_year")
    if row["record_type"]=="complaints" and row.get("date_of_incident") and row.get("date_complaint_filed") and row["date_of_incident"]>row["date_complaint_filed"]:
        change("date_of_incident","incident_after_filing")
    if row["record_type"]=="recalls" and row.get("units_affected") is not None:
        raise ValueError("Association units require review; never replicate totals")
    validate(row)
    if identity(row)!=row["record_id"]: raise ValueError("Invalid record identity")
    # Conservative screening; not a substitute for human review.
    for k in ("model","component","external_id"):
        v=row.get(k,"")
        if not isinstance(v,str) or len(v)>600 or any(ord(c)<32 for c in v) or v.lstrip().startswith(("=","+","-","@")) or re.search(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b|\b(?:\d[ .()-]*){10,}\b",v):
            raise ValueError("Unsafe structured field")
    return row,changes
def parse_lines(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
def reconcile(original,cutoff):
    unique={}; natural={}; changes=[]; analytical=[]
    for r in original:
        clean,delta=normalized(r,cutoff)
        rid=r["record_id"]
        if rid in unique:
            if unique[rid]!=r: raise ValueError("Conflicting record identity")
            continue
        key=(r["record_type"],r["external_id"]) if r["record_type"]=="complaints" else (r["record_type"],r["external_id"],r["model"].strip().casefold(),r["model_year"])
        if key in natural: raise ValueError("Conflicting natural key")
        natural[key]=rid;unique[rid]=r
        analytical.append(clean);changes.extend(delta)
    return sorted(unique.values(),key=lambda r:r["record_id"]),sorted(analytical,key=lambda r:r["record_id"]),sorted(changes,key=lambda r:(r["record_id"],r["field"]))
def counts(rows):
    c=Counter(r["record_type"] for r in rows)
    return {k:c[k] for k in ("complaints","recalls")}
def verify_v4(folder,taxonomy):
    folder=Path(folder)
    if (folder/"manifest_v4.json").is_symlink(): raise ValueError("Symlink not allowed")
    m=read(folder/"manifest_v4.json")
    if m["version"]!="e2-e3-v4" or m.get("privacy_reviewed") is not True: raise ValueError("Unsupported or unreviewed package")
    required={"original.jsonl","analytical.jsonl","dq_changes.json","campaign_units.json","provenance.json","pdf_context.json"}
    if set(m["files"])!=required: raise ValueError("Missing package files")
    for name,h in m["files"].items():
        if (folder/name).is_symlink() or digest(folder/name)!=h: raise ValueError("Package hash mismatch")
    cutoff=date.fromisoformat(m["cutoff"])
    original=parse_lines(folder/"original.jsonl")
    unique,analytical,changes=reconcile(original,cutoff)
    if unique!=original or analytical!=parse_lines(folder/"analytical.jsonl") or changes!=read(folder/"dq_changes.json"): raise ValueError("Unapproved transformation")
    if m["dq_changes"]!=len(changes): raise ValueError("DQ count mismatch")
    if counts(analytical)!=m["counts"] or not all(m["counts"].values()): raise ValueError("Count mismatch")
    provenance=read(folder/"provenance.json")
    coverage=provenance["cohorts"]
    keys={(r["model"],r["year"]) for r in coverage}
    if keys!={(m,y) for m in MODELS for y in YEARS} or len(coverage)!=35: raise ValueError("Incomplete coverage")
    if sum(sum(r["counts"].values()) for r in coverage)!=len(original)+provenance["exact_duplicates"]: raise ValueError("Provenance counts mismatch")
    if any(set(r["counts"])!={"complaints","recalls"} or any(type(v) is not int or v<0 for v in r["counts"].values()) or not all(re.fullmatch("[a-f0-9]{64}",r[k]) for k in ("manifest_sha256","jsonl_sha256")) for r in coverage): raise ValueError("Invalid provenance")
    if cutoff!=max(__import__("datetime").datetime.fromisoformat(r["generated_utc"]).astimezone(__import__("datetime").timezone.utc).date() for r in coverage): raise ValueError("Cutoff mismatch")
    observed=Counter((r["model"],r["model_year"],r["record_type"]) for r in original)
    if any((m,y) not in keys for m,y,k in observed): raise ValueError("Untracked cohort")
    for item in coverage:
        for k,n in item["counts"].items():
            if observed[(item["model"],item["year"],k)]>n: raise ValueError("Cohort count mismatch")
    campaigns={r["external_id"] for r in analytical if r["record_type"]=="recalls"}
    units=read(folder/"campaign_units.json")
    if m["campaigns"]!=len(units) or m["campaign_source"]!="https://api.nhtsa.gov/recalls/campaignNumber": raise ValueError("Campaign provenance mismatch")
    if set(units)!=campaigns or any(not CAMPAIGN.fullmatch(k) or type(v) is not int or not 0<=v<=2147483647 for k,v in units.items()): raise ValueError("Campaign coverage invalid")
    pdf=read(folder/"pdf_context.json")
    if not isinstance(pdf,dict) or set(pdf)!={"campaigns","vehicles"}: raise ValueError("PDF context invalid")
    if not all(isinstance(pdf[k],list) for k in pdf): raise ValueError("PDF context invalid")
    for p in pdf["campaigns"]:
        if set(p)!={"campaign_number","submission_date","campaign_total_units","source_url","sha256"} or not re.fullmatch(r"\d{2}V\d{3}",p["campaign_number"]) or not p["source_url"].startswith("https://static.nhtsa.gov/") or not re.fullmatch("[a-f0-9]{64}",p["sha256"]) or type(p["campaign_total_units"]) is not int or p["campaign_total_units"]<0: raise ValueError("Invalid PDF campaign")
    for v in pdf["vehicles"]:
        if set(v)!={"campaign_number","make","model_as_reported","model_year_start","model_year_end"} or v["campaign_number"] not in {p["campaign_number"] for p in pdf["campaigns"]} or not 1900<=v["model_year_start"]<=v["model_year_end"]<=2100: raise ValueError("Invalid PDF vehicle")
    unmapped=Counter(r.get("component","").strip().upper() for r in analytical if r.get("component","").strip().upper() not in taxonomy)
    return {"version":"v4","path":folder/"analytical.jsonl","units":units,"dq_changes":changes,"pdf":pdf["campaigns"],"pdf_vehicles":pdf["vehicles"],"digest":digest(folder/"manifest_v4.json"),"counts":m["counts"],"unmapped":dict(unmapped),"provenance":provenance}
def verify_package(folder,taxonomy):
    if (Path(folder)/"manifest_v4.json").exists(): return verify_v4(folder,taxonomy)
    from src.quality.e2_package_v3 import verify_package as legacy
    return legacy(folder,taxonomy)
