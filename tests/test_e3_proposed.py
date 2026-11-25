import json
import csv
import pytest
from src.load.e2_pg_loader import validate
from src.transform.gold_v3 import SCHEMAS,publish

def complaint():
    return {"record_id":"mock1","record_type":"complaints","external_id":"mock-odi","make":"Toyota","model":"Corolla","model_year":2024,"component":"ENGINE","source":"NHTSA_API","schema_version":"e2-v1","pii_screened":True,"date_complaint_filed":"2024-01-01","fire":True}

def test_reject_narrative():
    with pytest.raises(ValueError): validate({**complaint(),"summary":"private"})

def test_mock_contract(tmp_path):
    run=publish(tmp_path,{name:[] for name in SCHEMAS},mock=True)
    assert (tmp_path/"LATEST").read_text()==run.name
    for name,columns in SCHEMAS.items():
        with (run/(name+".csv")).open() as f:
            assert next(csv.reader(f))==[*columns,"tipo_dato","advertencia"]

