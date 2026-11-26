import json
import pytest
from src.orchestration.configuration import load_config, ConfigurationError, VERSION
from src.orchestration.interface import run_pipeline, PipelineError
from src.orchestration import e3_pipeline

def config_file(tmp_path, obj):
    p=tmp_path/"config.json"
    p.write_text(json.dumps(obj),encoding="utf-8")
    return p

def test_defaults(tmp_path):
    c=load_config(root=tmp_path)
    assert c.loader=="baseline"
    assert c.taxonomy==str(tmp_path/"taxonomy_provisional.json")

def test_precedence(tmp_path):
    p=config_file(tmp_path,{"version":VERSION,"loader":"optimized","output":"custom"})
    c=load_config(p,root=tmp_path,overrides={"loader":"baseline"})
    assert c.loader=="baseline"
    assert c.output==str(tmp_path/"custom")

@pytest.mark.parametrize("obj",[
    [], {}, {"version":"wrong"}, {"version":VERSION,"dsn":"secret"},
    {"version":VERSION,"execute_writes":True}, {"version":VERSION,"loader":"bad"},
    {"version":VERSION,"taxonomy":None}, {"version":VERSION,"ewr":"https://example.org/a"},
    {"version":VERSION,"output":""}
])
def test_invalid_config(tmp_path,obj):
    with pytest.raises(ConfigurationError):
        load_config(config_file(tmp_path,obj))

def test_duplicate_keys(tmp_path):
    p=tmp_path/"config.json"
    p.write_text('{"version":"e3-pipeline-1","loader":"baseline","loader":"optimized"}')
    with pytest.raises(ConfigurationError):
        load_config(p)

def test_missing_dsn(monkeypatch):
    monkeypatch.delenv("E3_REPRO_POSTGRES_DSN",raising=False)
    with pytest.raises(PipelineError) as e:
        run_pipeline(execute_writes=True,target="local")
    assert e.value.code=="E3-CONFIG-001"

def test_protected_dsn(monkeypatch):
    monkeypatch.setenv("E3_REPRO_POSTGRES_DSN","host=localhost dbname=sig_toyota password=secret")
    with pytest.raises(PipelineError) as e:
        run_pipeline(execute_writes=True,target="local")
    assert e.value.code=="E3-CONFIG-002"
    assert "secret" not in json.dumps(e.value.as_dict())

def test_interface_preflight(monkeypatch):
    monkeypatch.setenv("E3_REPRO_POSTGRES_DSN","secret")
    def fake(**kw):
        assert kw["dsn"] is None and kw["execute_writes"] is False
        return {"status":"preflight_ok"}
    monkeypatch.setattr(e3_pipeline,"execute",fake)
    assert run_pipeline()["interface_version"]=="e1-e3-1"

def test_stage_error(monkeypatch):
    def fake(**kw):
        raise e3_pipeline.StageError("E3-GOLD-001","gold","Stage failed")
    monkeypatch.setattr(e3_pipeline,"execute",fake)
    with pytest.raises(PipelineError) as e:
        run_pipeline()
    assert e.value.as_dict()["stage"]=="gold"
    assert not e.value.retryable

def test_unexpected_exception_redacted(monkeypatch):
    def fake(**kw):
        raise RuntimeError("secret")
    monkeypatch.setattr(e3_pipeline,"execute",fake)
    with pytest.raises(PipelineError) as e:
        run_pipeline()
    assert e.value.code=="E3-RUN-001"
    assert "secret" not in json.dumps(e.value.as_dict())

def test_explicit_consent(monkeypatch):
    with pytest.raises(PipelineError):
        run_pipeline(execute_writes="true")
