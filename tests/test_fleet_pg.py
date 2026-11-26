import pytest
from test_e3_postgres_local import db,count
from test_ewr_dimensional import artifact,segment
from test_fleet_survival import REG
from src.load.e3_migrations import apply_migrations
from src.load.ewr_pg import load_ewr
from src.load.fleet_pg import load_reference
pytestmark=pytest.mark.postgres
def test_fleet_migration_and_replay(db):
    assert apply_migrations(db,include_fleet=True)==["001","002","004","005"]
    assert apply_migrations(db,include_fleet=True)==["001","002","004","005"]
    for _ in range(2):assert load_reference(db,REG,activate=True)["parameters"]==56
    assert count(db,"fleet_survival_parameter")==56
    assert count(db,"fact_parque")==0
def test_fleet_views(db,tmp_path):
    apply_migrations(db,include_fleet=True)
    load_ewr(db,artifact(tmp_path),activate=True)
    load_reference(db,REG,activate=True)
    r=db.execute("SELECT conditional_low,conditional_central,conditional_high,active_fleet_estimate FROM e3_parque_estimado WHERE model='COROLLA' AND model_year=2024").fetchone()
    assert 0<=r[0]<=r[1]==997<=r[2]<=1000 and r[3] is None
    assert count(db,"e3_supervivencia_configuracion")==2
    assert count(db,"fact_parque")==0
    assert db.execute("SELECT count(*) FROM e3_parque_estimado WHERE conditional_central IS NULL").fetchone()[0]==34
def test_fleet_no_future_curve(db,tmp_path):
    apply_migrations(db,include_fleet=True)
    load_ewr(db,artifact(tmp_path,[segment(reportYear=2021,modelYear=2020)]),activate=True)
    load_reference(db,REG,activate=True)
    assert db.execute("SELECT count(conditional_central) FROM e3_parque_estimado").fetchone()[0]==0
