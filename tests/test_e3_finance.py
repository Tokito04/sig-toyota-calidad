from decimal import Decimal
from pathlib import Path
import pytest
from test_e3_postgres_local import db,synthetic,record,write_e2,count
from src.load.pg_loader import load_synthetic
from src.load.e2_pg_loader import load_e2
from src.synthetic.garantias_e3 import generate,load

@pytest.mark.postgres
def test_campaign_cost(db,synthetic,tmp_path):
    load_synthetic(db,synthetic)
    db.execute((Path(__file__).resolve().parents[1]/"sql/kpis_e3_campana.sql").read_text())
    data=[record("recalls","R1",units_affected=1000),record("recalls","R1","Camry",units_affected=1000),
          record("recalls","R2",units_affected=1000),record("recalls","R2","Camry",units_affected=2000),
          record("recalls","R3",units_affected=None)]
    load_e2(db,write_e2(tmp_path,data),{"ENGINE":"MOTOR"})
    actual=db.execute("SELECT campaign_number,unidades_campana,costo_recall_estimado,estado FROM e3_copq_campana ORDER BY campaign_number").fetchall()
    assert actual==[("R1",1000,Decimal("310000"),"ESTIMACION_CONDICIONAL"),("R2",None,None,"CONFLICTO"),("R3",None,None,"INCOMPLETO")]
    assert db.execute("SELECT count(*) FROM e3_copq WHERE costo_recall IS NOT NULL").fetchone()[0]==0

@pytest.mark.postgres
def test_synthetic_warranty(db,synthetic,tmp_path):
    load_synthetic(db,synthetic)
    path=tmp_path/"warranty.csv"
    assert generate(synthetic,path)==6
    first=path.read_bytes()
    generate(synthetic,path)
    assert path.read_bytes()==first
    for _ in range(2): assert load(db,path)==6
    assert count(db,"fact_garantia")==6
    assert db.execute("SELECT count(*) FROM e3_copq WHERE costo_garantia>0").fetchone()[0]==2
