import json
from pathlib import Path
from decimal import Decimal as D
import pytest
from src.load.recall_finance import registry
from src.synthetic.evidence_scenarios import exposure
REG=Path(__file__).resolve().parents[1]/"config/recall_finance_references.json"
def test_registry():
    h,c,rows=registry(REG)
    assert len(h)==64 and len(set(rows))==12
    assert c["actual_copq"] is None
    assert registry(REG)==registry(REG)
def test_reference_exposure():
    assert exposure(1000,"0.61",2,"50.25","3")["central_usd"]=="61305.00"
@pytest.mark.parametrize("key,value",[("rate","51"),("rse","4"),("hours",["3"]),("coverage",{}),("actual_copq",0)])
def test_reject_unreviewed(tmp_path,key,value):
    c=json.loads(REG.read_text());c[key]=value
    p=tmp_path/"ref.json";p.write_text(json.dumps(c))
    with pytest.raises(ValueError): registry(p)
