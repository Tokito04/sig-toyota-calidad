import json
import pytest
from test_e3_postgres_local import record,write_e2
from src.quality.e2_handoff import check_handoff
from src.transform.gold_v3 import publish,SCHEMAS
from src.transform.gold_delivery import verify,deliver

def test_e2_manifest(tmp_path):
    path=write_e2(tmp_path,[record("complaints","Q1",data_nature="public_report_unverified"),record("recalls","R1",data_nature="public_recall")])
    manifest=tmp_path/"manifest.json"
    m={"narratives_included_provisionally":False,"errors":[],"clean_records":2,"unique_records_per_kind":{"complaints":1,"recalls":1}}
    manifest.write_text(json.dumps(m))
    assert not check_handoff(path,manifest,{"ENGINE":"MOTOR"})["blocked"]
    m["errors"]=["private source error"]
    manifest.write_text(json.dumps(m))
    result=check_handoff(path,manifest,{"ENGINE":"MOTOR"})
    assert result["blocked"] and "private" not in json.dumps(result)

def test_delivery(tmp_path):
    source=tmp_path/"source"
    run=publish(source,{name:[] for name in SCHEMAS},mock=True)
    with pytest.raises(ValueError): verify(source)
    dest=tmp_path/"dest"
    target=deliver(source,dest,allow_mock=True)
    assert verify(dest,allow_mock=True)==target
    with (run/"vw_copq.csv").open("a") as f: f.write("tampered\n")
    with pytest.raises(ValueError): verify(source,allow_mock=True)
