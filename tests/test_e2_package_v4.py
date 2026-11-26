import json
from pathlib import Path
from datetime import date
import pytest
from test_e3_postgres_local import db,count,record
from test_e3_package_v3 import identify,package
from src.quality.e2_package_v4 import MODELS,YEARS,normalized,verify_package,reconcile,dump,write_records,digest
from src.transform.e2_consolidate_v4 import collect,prepare,query_units
from src.load.e2_package_v4 import load_verified
from src.load.e3_migrations import apply_migrations
from src.synthetic.calibrated_generator import build

TAX={"ENGINE":"MOTOR"}
class Response:
    status_code=200
    def __init__(self,key): self.key=key
    def json(self): return {"results":[{"NHTSACampaignNumber":self.key,"PotentialNumberofUnitsAffected":1000}]}
class Client:
    def __init__(self): self.calls=[]
    def get(self,url,**kwargs):
        key=kwargs["params"]["campaignNumber"]; self.calls.append(key)
        return Response(key)

@pytest.fixture
def cohorts(tmp_path):
    root=tmp_path/"cohorts"
    for model in MODELS:
        for year in YEARS:
            folder=root/model/str(year);folder.mkdir(parents=True)
            rows=[]
            if (model,year)==("Camry",2023):
                rows.append(identify(record("complaints","Q1",model,model_year=year,date_complaint_filed="2026-01-27",date_of_incident="1969-12-31")))
            if (model,year) in (("Camry",2023),("Corolla",2024)):
                rows.append(identify(record("recalls","24V911000",model,model_year=year,units_affected=None)))
            c={k:sum(r["record_type"]==k for r in rows) for k in ("complaints","recalls")}
            dump(folder/"manifest.json",{"api_source":"https://www.nhtsa.gov/nhtsa-datasets-and-apis","generated_utc":"2026-11-26T08:00:00+00:00","errors":[],"narratives_included_provisionally":False,"queries_per_kind":{"complaints":1,"recalls":1},"excluded_by_limit_per_kind":{"complaints":0,"recalls":0},"rejected_missing_id_per_kind":{"complaints":0,"recalls":0},"unique_records_per_kind":c,"clean_records":len(rows)})
            write_records(folder/"nhtsa_clean.jsonl",rows)
    return root

def test_coverage_and_dq(cohorts):
    original,analytical,changes,provenance,cutoff=collect(cohorts)
    assert len(original)==len(analytical)==3
    assert len(provenance["cohorts"])==35
    assert len(changes)==1 and changes[0]["original"]=="1969-12-31"
    assert next(r for r in analytical if r["record_type"]=="complaints")["date_of_incident"] is None

def test_exact_duplicate_and_conflict():
    r=identify(record("complaints","Q1"))
    assert len(reconcile([r,r],date(2026,11,26))[0])==1
    with pytest.raises(ValueError,match="Conflicting"): reconcile([r,{**r,"component":"OTHER"}],date(2026,11,26))
    with pytest.raises(ValueError,match="natural"): reconcile([r,identify(record("complaints","Q1","Camry"))],date(2026,11,26))

@pytest.mark.parametrize("value,reason",[("bad","invalid_iso"),("2027-01-01","after_extraction_date"),("2025-01-01","incident_after_filing")])
def test_date_rules(value,reason):
    r=identify(record("complaints","Q1",date_complaint_filed="2024-01-01",date_of_incident=value))
    clean,changes=normalized(r,date(2026,11,26))
    assert clean["date_of_incident"] is None and changes[0]["reason"]==reason

def test_missing_cohort(cohorts):
    (cohorts/"Camry/2023/manifest.json").unlink()
    with pytest.raises(ValueError,match="cohort"): collect(cohorts)

def test_campaign_once_and_tamper(cohorts,tmp_path):
    client=Client(); out=tmp_path/"package"
    prepare(cohorts,out,privacy_reviewed=True,session=client)
    p=verify_package(out,TAX)
    assert client.calls==["24V911000"] and p["units"]=={"24V911000":1000}
    config=json.loads((Path(__file__).resolve().parents[1]/"config/synthetic_assumptions.json").read_text())
    assert len(build(p,TAX,config)["campaign_labor_scenarios"])==2
    with (out/"analytical.jsonl").open("a") as f: f.write(" ")
    with pytest.raises(ValueError,match="hash"): verify_package(out,TAX)

def test_legacy(package):
    assert verify_package(package,TAX)["counts"]=={"complaints":1,"recalls":2}

@pytest.mark.postgres
@pytest.mark.parametrize("mode",["baseline","optimized"])
def test_v4_load(cohorts,tmp_path,db,mode):
    out=tmp_path/"package"
    prepare(cohorts,out,privacy_reviewed=True,session=Client())
    p=verify_package(out,TAX)
    apply_migrations(db,include_campaign=True)
    from src.load.e2_pg_loader import load_e2 as baseline
    from src.load.e2_pg_loader_fast import load_e2 as optimized
    for _ in range(2): load_verified(db,p,TAX,baseline if mode=="baseline" else optimized)
    assert count(db,"fact_queja")==1 and count(db,"fact_recall")==2
    assert count(db,"fact_recall_campana")==count(db,"e3_v4_audit")==1
    assert db.execute("SELECT fecha_incidente_sk FROM fact_queja").fetchone()==(None,)
    assert db.execute("SELECT campaign_total_units FROM fact_recall_campana").fetchone()==(1000,)
