import json
import pytest
from src.extract.ewr_production import prepare_rows,parse_body,read_export
from src.transform.ewr_production import process,link_complaints

def row(n=100,**kw):
    return {"make":"Toyota","model":"Camry","modelYear":"2020","typeCode":"P","platform":"X","fuelPropulsionSystem":"SIF","totalProduction":n,**kw}
def batch(n,y=2020,q=1,**kw): return prepare_rows([row(n,**kw)],y,q)[0]
def period(y,q): return {"year":y,"quarter":q}
def camry(result): return next(r for r in result["latest"] if r["model"]=="CAMRY" and r["model_year"]==2020)
def test_snapshots_not_summed():
    result=process(batch(100)+batch(150,q=2),[period(2020,1),period(2020,2)])
    assert camry(result)["production_cumulative"]==150
    assert len(result["latest"])==35 and camry(result)["active_fleet"] is None
def test_revision():
    result=process(batch(100)+batch(90,q=2),[period(2020,1),period(2020,2)])
    assert camry(result)["downward_revision"] is True
def test_missing_not_forward_filled():
    assert camry(process(batch(100),[period(2020,1),period(2020,2)]))["production_cumulative"] is None
def test_duplicate():
    result=process(batch(100)+batch(100),[period(2020,1)])
    assert result["exact_duplicates"]==1 and camry(result)["production_cumulative"]==100
def test_conflict():
    with pytest.raises(ValueError,match="Conflicting"): process(batch(100)+batch(101),[period(2020,1)])
def test_segments():
    rows=batch(100)+batch(50,fuelPropulsionSystem="HEV")
    assert camry(process(rows,[period(2020,1)]))["status"]=="ambiguous_breakdown"
    assert camry(process(rows,[period(2020,1)],disjoint_verified=True))["production_cumulative"]==150
def test_variants():
    rows,excluded=prepare_rows([row(),row(model="Camry Hybrid"),row(make="Lexus")],2020,1)
    assert len(rows)==1 and excluded=={"CAMRY HYBRID":1}
@pytest.mark.parametrize("n",[-1,True,1.5,""])
def test_invalid_units(n):
    with pytest.raises(ValueError): batch(n)
def test_pagination():
    with pytest.raises(ValueError,match="Paginated"): parse_body({"results":[row()],"meta":{"pagination":{"total":2}}})
def test_csv(tmp_path):
    p=tmp_path/"2020-Q1.csv";p.write_text("Make,Model,Model Year,Type,Total Production\nToyota,Camry,2020,P,100\n")
    rows,h=read_export(p)
    assert len(h)==64 and batch(100)[0]["totalProduction"]==prepare_rows(rows,2020,1)[0][0]["totalProduction"]
def test_proxy(tmp_path):
    p=tmp_path/"e2.jsonl";p.write_text(json.dumps({"record_type":"complaints","model":"Camry","model_year":2020,"date_complaint_filed":"2020-04-01"})+"\n")
    result=process(batch(100,q=4),[period(2020,4)])
    r=link_complaints(result,{"path":p})[0]
    assert r["reports_per_10k_produced_proxy"]=="100.00" and r["active_fleet_rate"] is None

def test_full_response_despite_next_url():
    body={"meta":{"status":200,"messages":[],"pagination":{"total":2,"max":1,"offset":0,"nextUrl":"ignored"}},"results":[row(100),row(200)]}
    assert len(parse_body(body))==2

class FakeResponse:
    status_code=200
    def __init__(self,body): self.content=json.dumps(body).encode()

class FakeClient:
    def __init__(self,paginated=False): self.calls=[];self.paginated=paginated
    def get(self,url,params=None,**kwargs):
        self.calls.append((url,params))
        if url.endswith("/164"):
            return FakeResponse({"meta":{"status":200,"messages":[],"pagination":{"total":1}},"results":[{"id":164,"name":"Toyota Motor Corporation","productions":[{"year":2025,"quarter":4,"reports":[{"categoryCode":"L","reportId":418,"count":2,"reportUrl":"https://api.nhtsa.gov/ewr/productions?manufacturerId=164&reportId=418&category=L"}]}]}]})
        assert params["manufacturerId"]==164 and params["reportId"]==418 and params["category"]=="L"
        offset=params["offset"]
        rows=[{**row(100),"reportCategory":"L"},{**row(200,model="Corolla"),"reportCategory":"L"}]
        next_url="https://api.nhtsa.gov/ewr/productions?manufacturerId=164&reportId=418&category=L&offset=1"
        return FakeResponse({"meta":{"status":200,"messages":[],"pagination":{"total":2,"offset":offset,"nextUrl":next_url if offset==0 else None}},"results":rows[offset:offset+1] if self.paginated else rows})

@pytest.mark.parametrize("paginated",[False,True])
def test_discovery_and_fetch(paginated):
    from src.extract.ewr_production import discover,fetch
    client=FakeClient(paginated); catalog=discover(client); details={}
    rows,h=fetch(2025,4,client,catalog=catalog,details=details)
    assert len(rows)==2 and len(h)==64 and details["report_id"]==418
    assert details["pages"]==(2 if paginated else 1)
    assert len(client.calls)==(3 if paginated else 2)

def test_catalog_missing_period():
    from src.extract.ewr_production import fetch
    with pytest.raises(ValueError,match="not published"): fetch(2026,3,FakeClient(),catalog={})
