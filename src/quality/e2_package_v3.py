"""Verify E2 v3 local handoff, without changing source files."""
import csv
import hashlib
import json
import re
from pathlib import Path
from collections import Counter
from src.load.e2_pg_loader import validate

REQUIRED={"nhtsa_clean_v2.jsonl","nhtsa_analytical_v3.jsonl","recalls_clean_v2.jsonl","dq_fecha_01_changes.json","manifest_e2_e3.json","recall_campaign_units_review.csv","recall_campaign_units_summary.json","stg_quejas_nhtsa.csv","stg_recalls_nhtsa.csv","stg_conflictos_c1.csv","stg_pdf_campanas_contexto.csv","stg_pdf_vehiculos_contexto.csv"}
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read_json(path): return json.loads(path.read_text(encoding="utf-8"))
def csv_rows(path):
    with path.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))
def records(path):
    result={}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        r=validate(json.loads(line))
        key=hashlib.sha256("|".join(str(r[k]) for k in ("record_type","external_id","make","model","model_year")).encode()).hexdigest()[:32]
        if r["record_id"]!=key or key in result: raise ValueError("Invalid record identity")
        result[key]=r
    return result

def verify_package(folder,taxonomy):
    folder=Path(folder)
    if (folder/"handoff_validation.json").is_symlink(): raise ValueError("Symlink not allowed")
    report=read_json(folder/"handoff_validation.json")
    hashes=report["file_sha256"]
    if not REQUIRED<=set(hashes): raise ValueError("Incomplete v3 package")
    for name,h in hashes.items():
        if Path(name).name!=name or (folder/name).is_symlink() or not re.fullmatch("[a-f0-9]{64}",h) or digest(folder/name)!=h:
            raise ValueError("Package hash mismatch")
    manifest=read_json(folder/"manifest_e2_e3.json")
    if manifest.get("contract_version")!="e2-e3-v0.1" or manifest.get("analytical_source_file")!="nhtsa_analytical_v3.jsonl" or manifest.get("quality_rule")!="DQ-FECHA-01": raise ValueError("Unsupported manifest")
    if manifest["source_sha256"]!=hashes["nhtsa_analytical_v3.jsonl"] or manifest["original_source_sha256"]!=hashes["nhtsa_clean_v2.jsonl"]: raise ValueError("Manifest hash mismatch")
    original=records(folder/"nhtsa_clean_v2.jsonl")
    analytical=records(folder/"nhtsa_analytical_v3.jsonl")
    if original.keys()!=analytical.keys(): raise ValueError("Record identities changed")
    changes=read_json(folder/"dq_fecha_01_changes.json")
    if len(changes)!=1: raise ValueError("Expected one reviewed DQ change")
    change=changes[0]
    rid=change["source_record_id"]
    r=original[rid]
    if (change["rule_id"],change["field"],change["original_value"],change["analytical_value"])!=("DQ-FECHA-01","date_of_incident","1969-12-31",None) or (r["record_type"],r["make"],r["model"],r["model_year"],r["date_complaint_filed"],r["date_of_incident"])!=("complaints","Toyota","Camry",2023,"2026-01-27","1969-12-31"):
        raise ValueError("Unexpected DQ change")
    for key,row in original.items():
        expected={**row,"date_of_incident":None} if key==rid else row
        if analytical[key]!=expected: raise ValueError("Unapproved analytical change")
    counts=Counter(r["record_type"] for r in analytical.values())
    if dict(counts)!=manifest["counts"] or dict(counts)!=report["counts"]: raise ValueError("Count mismatch")
    complaints=[r for r in analytical.values() if r["record_type"]=="complaints"]
    recalls=[r for r in analytical.values() if r["record_type"]=="recalls"]
    if len({r["external_id"] for r in complaints})!=len(complaints): raise ValueError("ODI conflict")
    if any(r.get("units_affected") is not None or not r.get("component") for r in recalls): raise ValueError("Unexpected association units or missing component")
    if len({(r["external_id"],r["model"].strip().casefold(),r["model_year"]) for r in recalls})!=len(recalls): raise ValueError("Duplicate association")
    campaigns={r["external_id"] for r in recalls}
    units={}
    for row in csv_rows(folder/"recall_campaign_units_review.csv"):
        key=row["campaign_number"]
        if key in units or row["status"]!="present" or row["source_endpoint"]!="NHTSA_CAMPAIGN_NUMBER" or not re.fullmatch("[0-9]+",row["campaign_total_units"]): raise ValueError("Invalid campaign units")
        units[key]=int(row["campaign_total_units"])
        if units[key]>2147483647: raise ValueError("Campaign total outside supported range")
    summary=read_json(folder/"recall_campaign_units_summary.json")
    if summary.get("not_loaded_to_c1") is not True or units.keys()!=campaigns or summary.get("campaigns_queried")!=len(units) or summary.get("source")!="NHTSA_CAMPAIGN_NUMBER" or summary.get("status_counts",{}).get("present")!=len(units) or any(v for k,v in summary["status_counts"].items() if k!="present"):
        raise ValueError("Campaign coverage mismatch")
    pdf=csv_rows(folder/"stg_pdf_campanas_contexto.csv")
    vehicles=csv_rows(folder/"stg_pdf_vehiculos_contexto.csv")
    if len(pdf)!=manifest["pdf_campaigns"] or len(vehicles)!=manifest["pdf_vehicle_entries"]: raise ValueError("PDF count mismatch")
    for p in pdf:
        if p["affected_count_scope"]!="CAMPAIGN_TOTAL_NOT_PER_MODEL" or not re.fullmatch("[0-9]+",p["potentially_affected_campaign_total"]) or not p["source_url"].startswith("https://static.nhtsa.gov/"): raise ValueError("PDF context invalid")
    if any(v["campaign_number"] not in {p["campaign_number"] for p in pdf} for v in vehicles): raise ValueError("PDF association invalid")
    if records(folder/"recalls_clean_v2.jsonl")!={r["record_id"]:r for r in recalls}: raise ValueError("Corrected recalls mismatch")
    components=Counter(r.get("component","").strip().upper() for r in analytical.values())
    return {"path":folder/"nhtsa_analytical_v3.jsonl","units":units,"dq":(rid,r["external_id"]),"pdf":pdf,"pdf_vehicles":vehicles,"digest":digest(folder/"handoff_validation.json"),"counts":dict(counts),"unmapped":{k:v for k,v in components.items() if k not in taxonomy}}
