import json
from pathlib import Path
import pytest
from decimal import Decimal
from src.synthetic.evidence_scenarios import exposure,labor_interval,build_evidence,generate_evidence
CONFIG=Path(__file__).resolve().parents[1]/"config/e3_external_references.json"
def test_reference():
    lo,mid,hi=labor_interval("59.23","3.7")
    assert mid==Decimal("59.23") and lo<mid<hi
    assert hi-mid==mid-lo
def test_exposure():
    r=exposure(1000,"0.5",2,"50.25","3")
    assert r["central_usd"]=="50250.00"
    assert r["expected_workload_hours"]=="1000.0"
    assert Decimal(r["low_usd"])<Decimal(r["central_usd"])<Decimal(r["high_usd"])
@pytest.mark.parametrize("units,coverage,hours",[(1,"1.1",1),(-1,1,1),(1,1,0),(1.5,1,1)])
def test_invalid(units,coverage,hours):
    with pytest.raises(ValueError): exposure(units,coverage,hours,"50.25","3")
def test_no_fabrication():
    p={"units":{"24V911000":1000,"25V059000":2000},"digest":"fixture"}
    result=build_evidence(p,json.loads(CONFIG.read_text()))
    assert len(result["recall_labor_sensitivity"])==12
    assert len(result["rework_unit_sensitivity"])==9
    assert all(result[k] is None for k in ("fleet_estimate","actual_production","actual_rework","actual_warranty","actual_copq"))
def test_deterministic(tmp_path):
    p={"units":{"24V911000":1000},"digest":"fixture"}
    a=tmp_path/"a.json";b=tmp_path/"b.json"
    generate_evidence(p,CONFIG,a);generate_evidence(p,CONFIG,b)
    assert a.read_bytes()==b.read_bytes()
