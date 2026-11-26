import pytest
from psycopg.conninfo import make_conninfo, conninfo_to_dict
from src.orchestration.supabase_target import validate_supabase
from src.orchestration.interface import run_pipeline, PipelineError
from src.orchestration import e3_pipeline

REF="abcdefghijklmnopqrst"

def params(tmp_path):
    ca=tmp_path/"ca.crt"
    ca.write_text("placeholder for configuration-only test")
    return dict(host="db."+REF+".supabase.co",port="5432",dbname="postgres",
                user="postgres",password="test-secret",sslmode="verify-full",sslrootcert=str(ca))

def test_direct(tmp_path):
    result=conninfo_to_dict(validate_supabase(make_conninfo(**params(tmp_path)),REF))
    assert result["host"]=="db."+REF+".supabase.co"
    assert result["sslmode"]=="verify-full"

def test_session(tmp_path):
    p=params(tmp_path)
    p.update(host="aws-0-us-east-1.pooler.supabase.com",user="postgres."+REF)
    assert validate_supabase(make_conninfo(**p),REF)

@pytest.mark.parametrize("change",[
    {"port":"6543"},{"sslmode":"require"},{"dbname":"sig_toyota"},
    {"host":"evil.example"},{"host":"db.zzzzzzzzzzzzzzzzzzzz.supabase.co"},
    {"hostaddr":"127.0.0.1"},{"options":"-c search_path=public"},
    {"service":"other"},{"sslrootcert":"missing.crt"},
    {"host":"aws-0-us-east-1.pooler.supabase.com","user":"postgres.other"},
    {"password":""},
])
def test_reject(tmp_path,change):
    p=params(tmp_path);p.update(change)
    with pytest.raises(ValueError):
        validate_supabase(make_conninfo(**p),REF)

def test_missing_project(tmp_path):
    with pytest.raises(ValueError):
        validate_supabase(make_conninfo(**params(tmp_path)),None)

def test_default_offline(monkeypatch):
    monkeypatch.delenv("E3_SUPABASE_DSN",raising=False)
    monkeypatch.setattr(e3_pipeline,"execute",lambda **kw: {"status":"preflight_ok","target":kw["target"]})
    assert run_pipeline()["target"]=="supabase"

def test_missing_remote_dsn(monkeypatch):
    monkeypatch.delenv("E3_SUPABASE_DSN",raising=False)
    with pytest.raises(PipelineError) as e:
        run_pipeline(execute_writes=True)
    assert e.value.code=="E3-CONFIG-001"
