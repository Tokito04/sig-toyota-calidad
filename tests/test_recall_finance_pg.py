from decimal import Decimal as D
import pytest
from test_e3_postgres_local import db,count
from test_recall_finance import REG
from src.load.e3_migrations import apply_migrations
from src.load.recall_finance import load_reference
pytestmark=pytest.mark.postgres
def setup(db):
    assert apply_migrations(db,include_finance=True)==["001","002","003","007"]
    db.execute("INSERT INTO fact_recall_campana VALUES ('R1',1000,'NHTSA_CAMPAIGN_NUMBER')")
    db.execute("INSERT INTO dim_vehiculo(make,model,model_year) VALUES ('Toyota','Corolla',2024),('Toyota','Camry',2024)")
    db.execute("INSERT INTO fact_recall(campaign_number,vehiculo_sk) SELECT 'R1',vehiculo_sk FROM dim_vehiculo")
def test_migration_replay(db):
    setup(db)
    assert apply_migrations(db,include_finance=True)==["001","002","003","007"]
    load_reference(db,REG)
    assert count(db,"e3_recall_exposicion_laboral")==0
    for _ in range(2):load_reference(db,REG,True)
    assert count(db,"recall_finance_reference")==1
    assert count(db,"recall_finance_scenario")==12
    assert count(db,"e3_recall_exposicion_laboral")==12
    assert count(db,"param_costos")==0
def test_campaign_grain(db):
    setup(db);load_reference(db,REG,True)
    r=db.execute("SELECT vehicle_associations,conditional_repairs,workload_hours,labor_low_usd,labor_central_usd,labor_high_usd,actual_copq_usd FROM e3_recall_exposicion_laboral WHERE coverage=.61 AND hours=2").fetchone()
    assert r==(2,D("610"),D("1220"),D("57700.27"),D("61305.00"),D("64909.73"),None)
    assert db.execute("SELECT campaigns,labor_central_usd FROM e3_recall_exposicion_portafolio WHERE coverage=.61 AND hours=2").fetchone()==(1,D("61305"))
def test_missing_campaign_units(db):
    setup(db);load_reference(db,REG,True)
    db.execute("INSERT INTO fact_recall_campana VALUES ('R2',NULL,NULL),('R3',100,NULL)")
    assert db.execute("SELECT count(labor_central_usd) FROM e3_recall_exposicion_laboral WHERE campaign_number IN ('R2','R3')").fetchone()[0]==0
    assert db.execute("SELECT campaigns,campaigns_calculable,labor_central_usd FROM e3_recall_exposicion_portafolio WHERE coverage=.61 AND hours=2").fetchone()==(3,1,None)
def test_corrupt_reference(db):
    setup(db);load_reference(db,REG)
    db.execute("UPDATE recall_finance_reference SET rate=1")
    with pytest.raises(ValueError,match="Reference mismatch"):load_reference(db,REG,True)
    assert count(db,"recall_finance_active")==0
