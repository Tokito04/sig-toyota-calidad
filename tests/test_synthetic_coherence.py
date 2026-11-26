import copy
import json
from pathlib import Path
import pytest
from test_e3_package_v3 import package
from test_e3_postgres_local import db,count
from src.quality.e2_package_v3 import verify_package
from src.synthetic.calibrated_generator import build,generate
from src.load.calibrated_pg import load_calibrated
from src.load.e2_package_v3 import load_verified
from src.load.e3_migrations import apply_migrations

ROOT=Path(__file__).resolve().parents[1]
TAX={"ENGINE":"MOTOR"}
CONFIG=ROOT/"config/synthetic_assumptions.json"
def config(): return json.loads(CONFIG.read_text())
def evidence():
    return {"url":"https://example.org/fixture-only","period":"2026","locator":"fixture","scope":"fixture cohort","kind":"reviewed_input","metric":"active_fleet_model_year","market":"US","reviewed":True,"reviewed_by":"test fixture","review_date":"2026-11-25","model":"Camry","model_year":2023,"year":2026,"unit":"vehicles","value":10000}
def fleet_config():
    c=config()
    c["sources"]["fixture"]=evidence()
    c["fleet"]=[{"model":"Camry","model_year":2023,"year":2026,"units":10000,"source":"fixture","justification":"Test only"}]
    return c

def test_deterministic_and_missing(package,tmp_path):
    p=verify_package(package,TAX)
    a=tmp_path/"a.json"; b=tmp_path/"b.json"
    result=generate(p,TAX,CONFIG,a)
    generate(p,TAX,CONFIG,b)
    assert a.read_bytes()==b.read_bytes()
    assert result["fleet"]==result["production"]==result["warranty"]==[]
    assert result["missing"]["fleet_cohort_years"]==1
    assert len(result["campaign_labor_scenarios"])==2
    assert [x["labor_exposure_usd"] for x in result["campaign_labor_scenarios"]]==["59230.00","118460.00"]

def test_reject_unobserved_cohort(package):
    c=fleet_config(); c["fleet"][0]["model"]="Unobserved"
    with pytest.raises(ValueError,match="Cohort"): build(verify_package(package,TAX),TAX,c)

def test_reject_wrong_grain(package):
    c=fleet_config(); c["sources"]["fixture"]["year"]=2025
    with pytest.raises(ValueError,match="grain"): build(verify_package(package,TAX),TAX,c)

def test_reject_wrong_value(package):
    c=fleet_config(); c["fleet"][0]["units"]=10001
    with pytest.raises(ValueError,match="value"): build(verify_package(package,TAX),TAX,c)

def test_reject_sales_as_fleet(package):
    c=fleet_config(); c["fleet"][0]["source"]="toyota_sales_2025"
    with pytest.raises(ValueError): build(verify_package(package,TAX),TAX,c)

def test_reject_unreviewed(package):
    c=fleet_config(); c["sources"]["fixture"]["reviewed"]=False
    with pytest.raises(ValueError,match="review"): build(verify_package(package,TAX),TAX,c)

@pytest.mark.postgres
def test_calibrated_database(package,db):
    p=verify_package(package,TAX)
    apply_migrations(db,include_campaign=True)
    load_verified(db,p,TAX)
    result=build(p,TAX,fleet_config())
    for _ in range(2): assert load_calibrated(db,result)["parque"]==1
    assert count(db,"fact_parque")==1
    assert count(db,"fact_retrabajo")==count(db,"fact_garantia")==0
    assert db.execute("SELECT quejas_por_10k FROM e3_quejas_por_10k").fetchone()==(1,)
    changed=copy.deepcopy(result);changed["fleet"][0]["units"]=9000
    with pytest.raises(ValueError): load_calibrated(db,changed)
