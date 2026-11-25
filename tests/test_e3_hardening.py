import json
import pytest
from test_e3_postgres_local import db,record,write_e2,synthetic
from src.quality.e3_quality import inspect_input,inspect_database
from src.observability.e3_run import Run
from src.load.e3_migrations import apply_migrations
from src.load.pg_loader import load_synthetic
from src.load.e2_pg_loader import load_e2

def test_quality_preflight(tmp_path):
    r=record("complaints","Q1")
    path=write_e2(tmp_path,[r,r,{**r,"model":"Camry"},{**r,"summary":"private"}])
    report=inspect_input(path,{"ENGINE":"MOTOR"})
    assert report["input"]==4 and report["duplicates"]==2
    assert report["conflicts"]==1 and report["rejected"]==1 and report["blocked"]
    assert "private" not in json.dumps(report)

def test_run_error_no_secret(tmp_path):
    run=Run(tmp_path,"baseline")
    with pytest.raises(ValueError):
        with run.stage("test"): raise ValueError("private credential")
    data=(run.folder/"events.jsonl").read_text()
    assert "stage_failed" in data and "private credential" not in data

@pytest.mark.postgres
def test_migration_repeat(db):
    assert apply_migrations(db)==["001","002"]
    assert apply_migrations(db)==["001","002"]
    assert db.execute("SELECT to_regclass('e3_rework_vehicle_idx')").fetchone()[0]

@pytest.mark.postgres
def test_database_quality(db,synthetic,tmp_path):
    load_synthetic(db,synthetic)
    load_e2(db,write_e2(tmp_path,[record("complaints","Q1",component="UNKNOWN")]),{"ENGINE":"MOTOR"})
    report=inspect_database(db)
    assert report["counts"]["complaints"]==1
    assert report["percentages"]["complaints_unmapped"]==100
    assert not report["blockers"]
