"""Comparación reproducible de cargadores con la misma entrada y BD aislada."""
import json
import os
import time
import statistics
from pathlib import Path
import pytest
from test_e3_postgres_local import db, write_e2, count, synthetic
from test_e3_volume import generate, fixture_records, measure
from src.load.pg_loader import load_synthetic as p4_base
from src.load.e2_pg_loader import load_e2 as e2_base
from src.load.pg_loader_fast import load_synthetic as p4_fast
from src.load.e2_pg_loader_fast import load_e2 as e2_fast
from src.transform.gold_v3 import SCHEMAS, export_proposed

pytestmark=[pytest.mark.postgres,pytest.mark.volume]
ROOT=Path(__file__).resolve().parents[1]

def reset(db):
    # Exclusivamente el esquema temporal creado por fixture db.
    db.execute("TRUNCATE fact_queja,fact_recall,fact_retrabajo,fact_parque,fact_garantia,param_costos,dim_vehiculo,dim_componente,dim_fecha,dim_planta RESTART IDENTITY")

def snapshot(db):
    result={}
    for name,columns in SCHEMAS.items():
        data=db.execute("SELECT "+",".join(columns)+" FROM e3_"+name[3:]).fetchall()
        result[name]=sorted(map(repr,data))
    for table in ("dim_vehiculo","dim_fecha","dim_componente","dim_planta","fact_parque","fact_retrabajo","fact_queja","fact_recall","param_costos"):
        result[table]=sorted(map(repr,db.execute("SELECT * FROM "+table).fetchall()))
    return result

@pytest.mark.parametrize("n",[200,1000,2000,10000,20000])
def test_compare_loaders(db,tmp_path,n):
    folder=generate(tmp_path)
    path=write_e2(tmp_path,fixture_records(n))
    repeats=int(os.getenv("E3_BENCHMARK_REPEATS","3"))
    assert 1<=repeats<=10
    modes={"baseline":(p4_base,e2_base),"optimized":(p4_fast,e2_fast)}
    results={k:[] for k in modes}
    reference=None
    for iteration in range(repeats):
        order=list(modes) if iteration%2==0 else list(reversed(modes))
        for mode in order:
            reset(db)
            p4,e2=modes[mode]
            metrics={}
            start=time.perf_counter()
            for phase in ("load","reload"):
                assert measure(metrics,phase+"_p4",lambda:p4(db,folder))=={"parque":330,"retrabajo":4575,"param_costos":2}
                assert measure(metrics,phase+"_e2",lambda:e2(db,path,{"ENGINE":"MOTOR"}))=={"complaints":n,"recalls":n,"unmapped":0}
            run=measure(metrics,"export_gold",lambda:export_proposed(db,tmp_path/mode))
            metrics["wall_seconds"]=time.perf_counter()-start
            assert count(db,"fact_queja")==count(db,"fact_recall")==n
            assert count(db,"fact_retrabajo")==4575
            current=snapshot(db)
            if reference is None: reference=current
            assert current==reference
            metrics["gold_bytes"]=sum(p.stat().st_size for p in run.iterdir())
            results[mode].append(metrics)
    med={k:statistics.median(x["wall_seconds"] for x in v) for k,v in results.items()}
    report={"records_per_type":n,"repetitions":repeats,"measurements":results,"median_seconds":med,"speedup":med["baseline"]/med["optimized"],"equivalent":True,"postgres_version":db.execute("SHOW server_version").fetchone()[0],"note":"Tiempo de carga/recarga/exportación con tracemalloc; excluye generación y comparación. No comparar directamente con duración histórica pytest."}
    out=ROOT/"test-results"/f"e3-compare-{n}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))

def test_fast_rollback(db,tmp_path,synthetic):
    from test_e3_postgres_local import record
    path=write_e2(tmp_path,[record("complaints","Q1"),record("complaints","Q1","Camry")])
    with pytest.raises(ValueError): e2_fast(db,path,{"ENGINE":"MOTOR"})
    assert count(db,"fact_queja")==count(db,"dim_vehiculo")==0
    file=synthetic/"retrabajo.csv"
    file.write_text(file.read_text().replace(",100,5,",",100,105,"))
    with pytest.raises(ValueError): p4_fast(db,synthetic)
    assert count(db,"fact_parque")==0
