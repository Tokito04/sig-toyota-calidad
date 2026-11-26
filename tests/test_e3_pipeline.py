import pytest
from src.orchestration import e3_pipeline as pipeline

@pytest.mark.parametrize("dsn",[
    None, "", "host=127.0.0.1 dbname=sig_toyota",
    "host=127.0.0.1 dbname=sig_toyota_test",
    "host=remote dbname=sig_toyota_repro",
    "host=localhost hostaddr=8.8.8.8 dbname=sig_toyota_repro",
    "host=localhost dbname=sig_toyota_repro options='-c search_path=public'",
    "host=localhost dbname=sig_toyota_repro service=other",
])
def test_protected_database(dsn):
    with pytest.raises(ValueError):
        pipeline.validate_dsn(dsn)

def test_repro_dsn():
    dsn="host=127.0.0.1 dbname=sig_toyota_repro user=repro"
    assert pipeline.validate_dsn(dsn)==dsn

def test_offline_preflight(monkeypatch,tmp_path):
    def fail(*a,**k):
        pytest.fail("Preflight must not connect")
    monkeypatch.setattr(pipeline.psycopg,"connect",fail)
    monkeypatch.setattr(pipeline,"prepare_inputs",lambda *a: {
        "hashes":{"e2_manifest":"abc"},"input_quality":{"blocked":False},
        "expected":{"ewr":"def"}})
    result=pipeline.execute(dsn=None,e2_package="x",taxonomy="x",ewr="x",
        fleet="x",finance="x",output=tmp_path/"out")
    assert result["status"]=="preflight_ok"
    assert not (tmp_path/"out").exists()

def test_missing_artifact_blocks_before_db(monkeypatch,tmp_path):
    def fail(*a,**k):
        pytest.fail("Invalid input must not connect")
    monkeypatch.setattr(pipeline.psycopg,"connect",fail)
    with pytest.raises(ValueError,match="Missing"):
        pipeline.execute(dsn="host=localhost dbname=sig_toyota_repro",
            e2_package=tmp_path/"missing",taxonomy="x",ewr="x",fleet="x",
            finance="x",output=tmp_path/"out",execute_writes=True)
    assert not (tmp_path/"out").exists()
