"""Volumen P4 completo + E2 ficticio o real saneado, en esquemas de prueba."""
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import tracemalloc
from decimal import Decimal
from pathlib import Path

import pytest
from test_e3_postgres_local import db, count, record, write_e2
from src.load.pg_loader import load_synthetic
from src.load.e2_pg_loader import load_e2, validate
from src.transform.gold_v3 import export_proposed, SCHEMAS

ROOT = Path(__file__).resolve().parents[1]
pytestmark = [pytest.mark.postgres, pytest.mark.volume]

def measure(metrics, name, fn):
    tracemalloc.start()
    start = time.perf_counter()
    try:
        return fn()
    finally:
        elapsed = time.perf_counter() - start
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        metrics[name] = {"seconds":round(elapsed,6), "python_traced_peak_bytes":peak}

def generate(folder):
    subprocess.run([sys.executable,str(ROOT/"src/synthetic/generador_planta.py")],
                   cwd=folder,check=True,capture_output=True,text=True)
    return folder/"data/synthetic"

def fixture_records(n):
    models = ("Corolla","Camry","RAV4","Prius","bZ4X")
    complaints = [record("complaints",f"MOCK-Q{i:06}",models[i%5],
        date_complaint_filed="2024-01-01", fire=i%3==0, crash=False,
        number_of_injuries=0, number_of_deaths=0) for i in range(n)]
    recalls = [record("recalls",f"MOCK-R{i//5:06}",models[i%5],
        report_received_date="2024-02-01",units_affected=1000) for i in range(n)]
    return complaints+recalls

def read_csv(path):
    with path.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))

def run_volume(db,tmp_path,path,taxonomy,mode,metrics,folder):
    expected={"parque":330,"retrabajo":4575,"param_costos":2}
    assert measure(metrics,"load_p4",lambda:load_synthetic(db,folder))==expected
    assert measure(metrics,"reload_p4",lambda:load_synthetic(db,folder))==expected
    for name,num in (("fact_parque",330),("fact_retrabajo",4575),("param_costos",2)):
        assert count(db,name)==num
    expected_cost=sum(Decimal(row["horas_retrabajo"]) for row in read_csv(folder/"retrabajo.csv"))*Decimal("78")
    assert db.execute("SELECT sum(costo_retrabajo) FROM e3_copq").fetchone()[0]==expected_cost
    inputs=[validate(json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    qids={r["external_id"] for r in inputs if r["record_type"]=="complaints"}
    rids={(r["external_id"],r["model"].strip().casefold(),r["model_year"]) for r in inputs if r["record_type"]=="recalls"}
    assert qids and rids, "Se requieren quejas y recalls"
    measure(metrics,"load_e2",lambda:load_e2(db,path,taxonomy))
    measure(metrics,"reload_e2",lambda:load_e2(db,path,taxonomy))
    assert count(db,"fact_queja")==len(qids)
    assert count(db,"fact_recall")==len(rids)
    assert db.execute("SELECT sum(quejas) FROM e3_severidad").fetchone()[0]==len(qids)
    assert db.execute("SELECT count(*) FROM e3_tiempo_deteccion WHERE dias_hasta_recall<0").fetchone()[0]==0
    assert db.execute("SELECT count(*) FROM e3_copq WHERE costo_garantia IS NOT NULL OR costo_recall IS NOT NULL").fetchone()[0]==0
    if mode=="synthetic":
        assert db.execute("SELECT sum(indice_severidad) FROM e3_severidad").fetchone()[0]==sum(5 for r in inputs if r["record_type"]=="complaints" and r["fire"])
        assert db.execute("SELECT min(dias_hasta_recall),max(dias_hasta_recall) FROM e3_tiempo_deteccion").fetchone()==(31,31)
    run=measure(metrics,"export_gold",lambda:export_proposed(db,tmp_path/"gold"))
    manifest=json.loads((run/"manifest.json").read_text(encoding="utf-8"))
    sizes={}
    for name,cols in SCHEMAS.items():
        file=run/(name+".csv")
        rows=read_csv(file)
        meta=manifest["datasets"][name]
        assert meta["columns"]==[*cols,"tipo_dato","advertencia"]
        assert len(rows)==meta["rows"]
        assert hashlib.sha256(file.read_bytes()).hexdigest()==meta["sha256"]
        sizes[name]={"bytes":file.stat().st_size,"rows":len(rows)}
    metrics["input_counts"]={**expected,"complaints":len(qids),"recalls":len(rids)}
    metrics["gold"]=sizes
    metrics["gold_total_bytes"]=sum(p.stat().st_size for p in run.iterdir() if p.is_file())
    metrics["postgres_version"]=db.execute("SHOW server_version").fetchone()[0]
    metrics["python_version"]=platform.python_version()
    metrics["platform"]=platform.system()+" "+platform.machine()
    metrics["mode"]=mode
    metrics["note"]="Python tracemalloc excludes PostgreSQL, subprocess and native allocations; synthetic fixture exports not for BI."
    out=ROOT/"test-results"/f"e3-volume-{mode}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(metrics,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(metrics,indent=2,ensure_ascii=False))

def test_full_synthetic_volume(db,tmp_path):
    n=int(os.getenv("E3_VOLUME_RECORDS_PER_TYPE","200"))
    assert 5<=n<=20000
    metrics={}
    folder=measure(metrics,"generate_p4",lambda:generate(tmp_path))
    path=write_e2(tmp_path,fixture_records(n))
    run_volume(db,tmp_path,path,{"ENGINE":"MOTOR"},"synthetic",metrics,folder)

def test_full_real_e2_volume(db,tmp_path):
    source=os.getenv("E3_REAL_E2_JSONL")
    tax=os.getenv("E3_REAL_TAXONOMY_JSON")
    if not source or not tax:
        pytest.skip("Optional: set E3_REAL_E2_JSONL and E3_REAL_TAXONOMY_JSON")
    taxonomy=json.loads(Path(tax).read_text(encoding="utf-8"))
    assert isinstance(taxonomy,dict) and taxonomy
    metrics={}
    folder=measure(metrics,"generate_p4",lambda:generate(tmp_path))
    run_volume(db,tmp_path,Path(source),taxonomy,"real_e2",metrics,folder)
