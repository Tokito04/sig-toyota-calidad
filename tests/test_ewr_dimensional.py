import json
import pytest
from src.quality.ewr_dimensional import audit,aggregate

def segment(code="HEV",units=100,quarter=4,**kw):
    return dict(make="TOYOTA",model="COROLLA",modelYear=2024,typeCode="PC",platform="CP3",fuelPropulsionSystem=code,fuelSystem="",brakeSystem="",totalProduction=units,reportYear=2024,reportQuarter=quarter)|kw

def artifact(tmp_path,rows=None,name="ewr.json"):
    rows=[segment(),segment("SIF",900)] if rows is None else rows
    periods=sorted({(r["reportYear"],r["reportQuarter"]) for r in rows})
    p=[]
    for i,(y,q) in enumerate(periods):
        n=sum((r["reportYear"],r["reportQuarter"])==(y,q) for r in rows)
        p.append(dict(year=y,quarter=q,report_id=400+i,expected_rows=n,input_rows=n,selected_rows=n,pages=1,page_sha256=["a"*64],sha256="a"*64,catalog_sha256="b"*64,source="https://api.nhtsa.gov/ewr/productions",acquisition="public_api"))
    path=tmp_path/name
    path.write_text(json.dumps(dict(version="1.0",disjoint_breakdown_operator_reviewed=False,exact_duplicates=0,provenance=p,segments=rows)),encoding="utf-8")
    return path

def test_controlled_sum():
    assert aggregate([segment(),segment("SIF",900)])==(1000,"controlled_sum")
def test_single_and_missing():
    assert aggregate([segment()])==(100,"reported")
    assert aggregate([])==(None,"missing")
@pytest.mark.parametrize("other",[segment("SIF",platform="OTHER"),segment("SIF",typeCode="MP"),segment("PHV"),segment("HEV"),segment("SIF",fuelSystem="G"),segment("SIF",quarter=3)])
def test_incompatible(other):
    assert aggregate([segment(),other])==(None,"ambiguous_breakdown")
def test_audit_recomputes(tmp_path):
    p=artifact(tmp_path); d=json.loads(p.read_text());d["snapshots"]=[{"production_cumulative":999999}];p.write_text(json.dumps(d))
    a=audit(p)
    assert len(a["snapshots"])==35
    assert next(r for r in a["snapshots"] if r["model"]=="COROLLA" and r["model_year"]==2024)["production_cumulative"]==1000
@pytest.mark.parametrize("field,value",[("selected_rows",3),("page_sha256",["bad"]),("expected_rows",True),("report_id",0)])
def test_invalid_provenance(tmp_path,field,value):
    p=artifact(tmp_path);d=json.loads(p.read_text());d["provenance"][0][field]=value;p.write_text(json.dumps(d))
    with pytest.raises(ValueError): audit(p)
def test_duplicate(tmp_path):
    with pytest.raises(ValueError,match="Duplicate"): audit(artifact(tmp_path,[segment(),segment()]))
def test_overflow(tmp_path):
    with pytest.raises(ValueError,match="bigint"): audit(artifact(tmp_path,[segment(units=9223372036854775807),segment("SIF",1)]))
def test_periods_not_summed(tmp_path):
    a=audit(artifact(tmp_path,[segment(units=90,quarter=3),segment(units=100)]))
    assert [r["production_cumulative"] for r in a["snapshots"] if r["model"]=="COROLLA" and r["model_year"]==2024]==[90,100]
