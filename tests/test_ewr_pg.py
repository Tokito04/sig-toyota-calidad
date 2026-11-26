import pytest
from decimal import Decimal
from test_e3_postgres_local import db, count, record, write_e2
from test_ewr_dimensional import artifact,segment
from src.load.e3_migrations import apply_migrations
from src.load.ewr_pg import load_ewr
from src.load.e2_pg_loader import load_e2
pytestmark=pytest.mark.postgres

def setup(db):
    apply_migrations(db,include_ewr=True)

def test_migration_opt_in(db):
    assert apply_migrations(db)==["001","002"]
    assert apply_migrations(db,include_ewr=True)==["001","002","004"]
    assert apply_migrations(db,include_ewr=True)==["001","002","004"]
    assert apply_migrations(db,include_campaign=True)==["001","002","003","004"]

def test_load_replay(db,tmp_path):
    setup(db); p=artifact(tmp_path)
    assert not load_ewr(db,p)["reused"]
    assert load_ewr(db,p,activate=True)["reused"]
    assert [count(db,t) for t in ("ewr_fuentes","dim_periodo_ewr","dim_configuracion_vehiculo","fact_produccion_ewr","ewr_cohort_snapshot","ewr_active_artifact")]==[1,1,2,2,35,1]
    assert [count(db,t) for t in ("fact_parque","fact_retrabajo","fact_garantia","param_costos")]==[0,0,0,0]

def test_views(db,tmp_path):
    setup(db)
    load_e2(db,write_e2(tmp_path,[record("complaints","Q1",date_complaint_filed="2024-01-01"),record("complaints","Q2",date_complaint_filed="2024-03-01")]),{"ENGINE":"MOTOR"})
    p=artifact(tmp_path,[segment(units=120,quarter=3),segment("SIF",900,quarter=3),segment(),segment("SIF",900)])
    load_ewr(db,p,activate=True)
    assert db.execute("SELECT production_cumulative,status FROM e3_produccion_acumulada WHERE model='COROLLA' AND model_year=2024 ORDER BY report_quarter").fetchall()==[(1020,"controlled_sum"),(1000,"controlled_sum")]
    assert db.execute("SELECT count(*),sum(produccion_acumulada) FROM e3_produccion_configuracion WHERE report_quarter=4").fetchone()==(2,1000)
    assert db.execute("SELECT delta_reportado FROM e3_revisiones_produccion WHERE model='COROLLA' AND model_year=2024 AND report_quarter=4").fetchone()==(-20,)
    assert db.execute("SELECT status,cohortes FROM e3_cobertura_ewr WHERE report_quarter=4 ORDER BY status").fetchall()==[("controlled_sum",1),("missing",34)]
    assert db.execute("SELECT complaints,production_proxy,reports_per_10k_produced_proxy,active_fleet_rate FROM e3_quejas_por_10k_producidos").fetchone()==(2,1000,Decimal("20.00"),None)
    assert db.execute("SELECT quejas_por_10k FROM e3_quejas_por_10k").fetchone()==(None,)

def test_activation(db,tmp_path):
    setup(db); a=artifact(tmp_path); b=artifact(tmp_path,[segment(units=200)],"second.json")
    load_ewr(db,a,activate=True);load_ewr(db,b)
    assert count(db,"e3_produccion_configuracion")==2
    load_ewr(db,b,activate=True)
    assert count(db,"e3_produccion_configuracion")==1
    assert count(db,"fact_produccion_ewr")==3
    load_ewr(db,a,activate=True)
    assert count(db,"e3_produccion_configuracion")==2

def test_rollback(db,tmp_path):
    setup(db)
    db.execute("INSERT INTO dim_vehiculo(make,model,model_year) VALUES ('Toyota','PRIUS',2024),('TOYOTA','Prius',2024)")
    p=artifact(tmp_path,[segment(),segment(model="PRIUS")])
    with pytest.raises(ValueError,match="Ambiguous"): load_ewr(db,p,activate=True)
    assert [count(db,t) for t in ("ewr_fuentes","fact_produccion_ewr","dim_configuracion_vehiculo","ewr_active_artifact")]==[0,0,0,0]
    assert count(db,"dim_vehiculo")==2

def test_replay_detects_corruption(db,tmp_path):
    setup(db);p=artifact(tmp_path);load_ewr(db,p)
    db.execute("UPDATE fact_produccion_ewr SET produccion_acumulada=produccion_acumulada+1")
    with pytest.raises(ValueError,match="Stored segment mismatch"):load_ewr(db,p,activate=True)
    assert count(db,"ewr_active_artifact")==0
