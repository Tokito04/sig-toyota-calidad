import json
import pytest
from test_e3_postgres_local import db,count
from test_e2_package_v4 import cohorts,Client,TAX
from src.transform.e2_consolidate_v4 import prepare
from src.quality.e2_package_v4 import verify_v4
from src.load.e2_package_v4 import load_verified
from src.load.e3_migrations import apply_migrations
from src.transform.component_normalization import plan
from src.load.component_pg import load_components as baseline
from src.load.component_pg_fast import load_components_fast

@pytest.fixture(params=[baseline,load_components_fast])
def load_components(request):
    return request.param
pytestmark=pytest.mark.postgres
@pytest.fixture
def batch(db,cohorts,tmp_path):
    out=tmp_path/"package"
    prepare(cohorts,out,privacy_reviewed=True,session=Client())
    tax=tmp_path/"taxonomy.json";tax.write_text(json.dumps(TAX))
    apply_migrations(db,include_finance=True)
    load_verified(db,verify_v4(out,TAX),TAX)
    assert apply_migrations(db,include_components=True)==["001","002","003","006","007"]
    return plan(out,tax)
def test_replay_and_views(db,batch,load_components):
    h,m,rows=batch
    assert not load_components(db,h,m,rows)["reused"]
    assert count(db,"e3_quejas_multicomponente")==0
    assert load_components(db,h,m,rows,True)["reused"]
    assert count(db,"component_source_record")==3
    assert count(db,"bridge_queja_componente")==1
    assert count(db,"bridge_recall_componente")==2
    assert db.execute("SELECT quejas_asociadas FROM e3_quejas_multicomponente").fetchone()==(1,)
    assert db.execute("SELECT asociaciones_vehiculo,campanas_asociadas FROM e3_recalls_multicomponente").fetchone()==(2,1)
    assert count(db,"fact_queja")==1 and count(db,"fact_recall")==2
    assert db.execute("SELECT campaign_total_units FROM fact_recall_campana").fetchone()==(1000,)
def test_rollback(db,batch,load_components):
    h,m,rows=batch
    bad=[*rows[:-1],{**rows[-1],"external_id":"missing"}]
    with pytest.raises(ValueError,match="Missing or ambiguous"):load_components(db,h,m,bad,True)
    assert count(db,"component_normalization_run")==0
    assert count(db,"component_source_record")==0
def test_replay_corruption(db,batch,load_components):
    h,m,rows=batch
    load_components(db,h,m,rows)
    db.execute("UPDATE component_source_record SET raw_component='changed'")
    with pytest.raises(ValueError,match="Source record mismatch"):load_components(db,h,m,rows,True)
    assert count(db,"component_active_run")==0
