import hashlib
import json
import csv
from pathlib import Path
import pytest
from test_e3_postgres_local import db,record,synthetic,count
from src.quality.e2_package_v3 import verify_package,digest
from src.load.e2_package_v3 import load_package
from src.load.e3_migrations import apply_migrations
from src.load.pg_loader import load_synthetic

def put(folder,name,data):
    (folder/name).write_text(json.dumps(data),encoding="utf-8")
def jsonl(folder,name,rows):
    (folder/name).write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
def csvfile(folder,name,rows):
    with (folder/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def rehash(folder):
    report=json.loads((folder/"handoff_validation.json").read_text())
    report["file_sha256"]={p.name:digest(p) for p in folder.iterdir() if p.name!="handoff_validation.json"}
    put(folder,"handoff_validation.json",report)
def identify(r):
    r["record_id"]=hashlib.sha256("|".join(str(r[k]) for k in ("record_type","external_id","make","model","model_year")).encode()).hexdigest()[:32]
    return r

@pytest.fixture
def package(tmp_path):
    folder=tmp_path/"handoff"
    folder.mkdir()
    q=identify(record("complaints","Q1","Camry",model_year=2023,date_complaint_filed="2026-01-27",date_of_incident="1969-12-31"))
    recalls=[identify(record("recalls","24V911000",m,units_affected=None)) for m in ("Camry","Corolla")]
    jsonl(folder,"nhtsa_clean_v2.jsonl",[q,*recalls])
    jsonl(folder,"nhtsa_analytical_v3.jsonl",[{**q,"date_of_incident":None},*recalls])
    jsonl(folder,"recalls_clean_v2.jsonl",recalls)
    put(folder,"dq_fecha_01_changes.json",[{"rule_id":"DQ-FECHA-01","field":"date_of_incident","source_record_id":q["record_id"],"original_value":"1969-12-31","analytical_value":None}])
    counts={"complaints":1,"recalls":2}
    put(folder,"manifest_e2_e3.json",{"contract_version":"e2-e3-v0.1","analytical_source_file":"nhtsa_analytical_v3.jsonl","quality_rule":"DQ-FECHA-01","source_sha256":digest(folder/"nhtsa_analytical_v3.jsonl"),"original_source_sha256":digest(folder/"nhtsa_clean_v2.jsonl"),"counts":counts,"pdf_campaigns":1,"pdf_vehicle_entries":1})
    csvfile(folder,"recall_campaign_units_review.csv",[{"campaign_number":"24V911000","campaign_total_units":1000,"status":"present","source_endpoint":"NHTSA_CAMPAIGN_NUMBER"}])
    put(folder,"recall_campaign_units_summary.json",{"campaigns_queried":1,"source":"NHTSA_CAMPAIGN_NUMBER","status_counts":{"present":1},"not_loaded_to_c1":True})
    csvfile(folder,"stg_pdf_campanas_contexto.csv",[{"campaign_number":"24V911","affected_count_scope":"CAMPAIGN_TOTAL_NOT_PER_MODEL","potentially_affected_campaign_total":1000,"source_url":"https://static.nhtsa.gov/example.pdf"}])
    csvfile(folder,"stg_pdf_vehiculos_contexto.csv",[{"campaign_number":"24V911","make":"Lexus"}])
    for name in ("stg_quejas_nhtsa.csv","stg_recalls_nhtsa.csv","stg_conflictos_c1.csv"):
        (folder/name).write_text("fixture\n")
    put(folder,"handoff_validation.json",{"counts":counts})
    rehash(folder)
    return folder

def test_v3_verify(package):
    p=verify_package(package,{"ENGINE":"MOTOR"})
    assert p["counts"]=={"complaints":1,"recalls":2}
    assert p["units"]=={"24V911000":1000}
    assert not p["unmapped"]

def test_v3_hash_tamper(package):
    with (package/"nhtsa_analytical_v3.jsonl").open("a") as f: f.write(" ")
    with pytest.raises(ValueError,match="hash"): verify_package(package,{})

def test_v3_wrong_units(package):
    p=package/"recall_campaign_units_review.csv"
    p.write_text(p.read_text().replace("24V911000","25V000000"))
    rehash(package)
    with pytest.raises(ValueError,match="coverage"): verify_package(package,{})

@pytest.mark.postgres
@pytest.mark.parametrize("mode",["baseline","optimized"])
def test_v3_database(db,synthetic,package,mode):
    assert apply_migrations(db,include_campaign=True)==["001","002","003"]
    assert apply_migrations(db,include_campaign=True)==["001","002","003"]
    load_synthetic(db,synthetic)
    db.execute((Path(__file__).resolve().parents[1]/"sql/kpis_e3_campana_v3.sql").read_text())
    from src.load.e2_pg_loader import load_e2 as baseline
    from src.load.e2_pg_loader_fast import load_e2 as optimized
    for _ in range(2):
        assert load_package(db,package,{"ENGINE":"MOTOR"},baseline if mode=="baseline" else optimized)["recalls"]==2
    assert count(db,"fact_recall")==2 and count(db,"fact_recall_campana")==1
    assert count(db,"e3_dq_fecha")==count(db,"e3_pdf_context")==1
    assert db.execute("SELECT unidades_campana,costo_recall_estimado FROM e3_copq_campana").fetchone()==(1000,310000)
    assert db.execute("SELECT count(*) FROM fact_recall WHERE unidades_potenciales IS NOT NULL").fetchone()[0]==0
    assert db.execute("SELECT fecha_incidente_sk FROM fact_queja").fetchone()==(None,)
