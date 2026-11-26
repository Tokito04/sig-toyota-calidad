"""E1-01: pipeline semanal. Offline: sin NHTSA, MongoDB, PostgreSQL ni credenciales.

Los registros son sintéticos (fixtures de prueba), no datos NHTSA reales.
"""
import importlib.util
import json
from datetime import datetime, timezone

import pytest

from flows import steps
from src.extract.nhtsa_api import NHTSAQueryError
from src.orchestration import interface
from src.orchestration.interface import PipelineError

SYNTHETIC_COMPLAINT = {
    "odiNumber": "900001", "components": "ENGINE", "dateComplaintFiled": "06/27/2026",
    "dateOfIncident": "06/21/2026", "crash": False, "fire": False,
    "numberOfInjuries": 0, "numberOfDeaths": 0,
    "summary": "fixture@example.com (212) 555-0100 texto sintético",
}
SYNTHETIC_RECALL = {"NHTSACampaignNumber": "26V900000", "Component": "AIR BAGS",
                    "reportReceivedDate": "27/06/2026"}
ENV = {"E1_NHTSA_MODELS": "Corolla", "E1_NHTSA_YEARS": "2026",
       "E1_NHTSA_LIMIT": "10", "E1_NHTSA_MAX_QUERIES": "4"}


class FakeClient:
    def __init__(self, fail=False):
        self.fail = fail
        self.calls = 0

    def fetch(self, kind, vehicle):
        self.calls += 1
        if self.fail:
            raise NHTSAQueryError("simulado")
        return [SYNTHETIC_COMPLAINT] if kind == "complaints" else [SYNTHETIC_RECALL]


def settings_for(tmp_path, **extra):
    return steps.load_settings({**ENV, "E1_RUN_ROOT": str(tmp_path / "runs"), **extra},
                               root=tmp_path)


def test_settings_defaults_and_paths(tmp_path):
    s = steps.load_settings({}, root=tmp_path)
    assert s.models[0] == "Corolla" and s.limit == 200 and s.max_queries == 30
    assert s.run_root == str(tmp_path / "data" / "e1_runs")
    assert s.e3_config is None  # sin config/e3_pipeline.json local → defaults E3
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "e3_pipeline.json").write_text("{}")
    assert steps.load_settings({}, root=tmp_path).e3_config == steps.DEFAULT_E3_CONFIG


@pytest.mark.parametrize("env", [
    {"E1_NHTSA_YEARS": "1980"}, {"E1_NHTSA_LIMIT": "0"}, {"E1_NHTSA_MAX_QUERIES": "x"},
    {"E1_NHTSA_MODELS": " , "}, {"E1_RUN_ROOT": "s3://bucket/runs"},
])
def test_settings_rejected(tmp_path, env):
    with pytest.raises(steps.SettingsError):
        steps.load_settings(env, root=tmp_path)


def test_run_dirs_are_unique(tmp_path):
    now = datetime(2026, 11, 30, 6, tzinfo=timezone.utc)
    a, b = steps.new_run_dir(tmp_path, now), steps.new_run_dir(tmp_path, now)
    assert a != b and a.name.startswith("20261130T060000Z-")


def test_extract_and_clean_without_narratives(tmp_path, monkeypatch):
    monkeypatch.setattr(steps, "make_client", FakeClient)
    summary = steps.extract_and_clean(tmp_path / "e2", settings_for(tmp_path))
    assert summary["unique_records_per_kind"] == {"complaints": 1, "recalls": 1}
    text = (tmp_path / "e2" / "nhtsa_clean.jsonl").read_text(encoding="utf-8")
    assert "fixture@example.com" not in text and "summary" not in text
    # La salida de E2 pasa la validación de lista blanca del cargador Mongo (dry-run).
    assert steps.load_documents(summary["clean_jsonl"]) == {"mode": "dry-run", "valid_records": 2}


def test_total_extraction_failure_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(steps, "make_client", lambda: FakeClient(fail=True))
    with pytest.raises(steps.ExtractionError):
        steps.extract_and_clean(tmp_path / "e2", settings_for(tmp_path))


def test_mongo_write_requires_boolean(tmp_path):
    with pytest.raises(steps.SettingsError):
        steps.load_documents(tmp_path / "x.jsonl", write="true")


def test_process_e3_defaults_to_preflight(monkeypatch):
    seen = {}

    def fake_execute(**kw):
        seen.update(kw)
        return {"status": "preflight_ok"}

    monkeypatch.setattr(interface.e3_pipeline, "execute", fake_execute)
    monkeypatch.setenv("E3_SUPABASE_DSN", "secret")
    result = steps.process_e3(None)
    assert result["status"] == "preflight_ok" and result["interface_version"] == "e1-e3-1"
    assert seen["dsn"] is None and seen["execute_writes"] is False


def test_process_e3_propagates_contract_error(monkeypatch):
    def fake_execute(**kw):
        raise interface.e3_pipeline.StageError("E3-INPUT-001", "preflight", "missing")

    monkeypatch.setattr(interface.e3_pipeline, "execute", fake_execute)
    with pytest.raises(PipelineError) as err:
        steps.process_e3(None)
    assert err.value.code == "E3-INPUT-001" and err.value.retryable is False


# --- Flow Prefect (requiere requirements-e1.txt) ---------------------------------

needs_prefect = pytest.mark.skipif(importlib.util.find_spec("prefect") is None,
                                   reason="Prefect no instalado (requirements-e1.txt)")


@pytest.fixture(scope="module")
def prefect_harness():
    from prefect.testing.utilities import prefect_test_harness
    with prefect_test_harness():
        yield


@pytest.fixture
def flow_env(tmp_path, monkeypatch):
    for key, value in {**ENV, "E1_RUN_ROOT": str(tmp_path / "runs")}.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("E1_E3_CONFIG", raising=False)
    return tmp_path / "runs"


def only_report(runs):
    [run] = list(runs.iterdir())
    return json.loads((run / "run_report.json").read_text(encoding="utf-8"))


@needs_prefect
def test_flow_safe_mode_success(prefect_harness, flow_env, monkeypatch):
    from flows import pipeline_semanal as module
    monkeypatch.setattr(steps, "make_client", FakeClient)
    monkeypatch.setattr(steps, "process_e3",
                        lambda cfg, **kw: {"status": "preflight_ok", "interface_version": "e1-e3-1",
                                           "input_hashes": {"x": "y"}, **kw})
    report = module.pipeline_semanal()
    saved = only_report(flow_env)
    assert report["status"] == saved["status"] == "success"
    assert saved["e2_mongo"] == {"mode": "dry-run", "valid_records": 2}
    assert saved["e3"] == {"status": "preflight_ok", "interface_version": "e1-e3-1"}
    assert saved["authorizations"] == {"mongo_write": False, "e3_execute_writes": False,
                                       "e3_target": "supabase"}


@needs_prefect
def test_flow_records_e3_failure(prefect_harness, flow_env, monkeypatch):
    from flows import pipeline_semanal as module
    monkeypatch.setattr(steps, "make_client", FakeClient)

    def failing(cfg, **kw):
        raise PipelineError("E3-INPUT-001", "preflight", "Missing or symlinked input file")

    monkeypatch.setattr(steps, "process_e3", failing)
    with pytest.raises(PipelineError):
        module.pipeline_semanal()
    saved = only_report(flow_env)
    assert saved["status"] == "failed" and saved["e3"]["error_code"] == "E3-INPUT-001"
    assert saved["e2_extract"]["clean_records"] == 2  # E2 conserva su resultado


@needs_prefect
def test_flow_retries_extraction(prefect_harness, flow_env, monkeypatch):
    from flows import pipeline_semanal as module
    clients = iter([FakeClient(fail=True), FakeClient()])
    monkeypatch.setattr(steps, "make_client", lambda: next(clients))
    monkeypatch.setattr(steps, "process_e3", lambda cfg, **kw: {"status": "preflight_ok"})
    monkeypatch.setattr(module, "extract_task",
                        module.extract_task.with_options(retry_delay_seconds=0))
    assert module.pipeline_semanal()["status"] == "success"
    assert only_report(flow_env)["e2_extract"]["queries_failed"] == 0
