"""Integration tests: disposable schemas in an explicitly dedicated local database."""
import csv
import hashlib
import json
import os
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from src.load.pg_loader import load_synthetic
from src.load.e2_pg_loader import load_e2
from src.transform.gold_v3 import export_proposed, SCHEMAS

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.postgres

@pytest.fixture
def db():
    import psycopg
    from psycopg import sql
    from psycopg.conninfo import conninfo_to_dict
    dsn = os.getenv("E3_TEST_POSTGRES_DSN")
    if not dsn:
        pytest.fail("Set E3_TEST_POSTGRES_DSN to a dedicated local test database")
    opts = conninfo_to_dict(dsn)
    if opts.get("host") not in ("localhost", "127.0.0.1", "::1") or opts.get("dbname") != "sig_toyota_test" or opts.get("hostaddr") not in (None, "127.0.0.1", "::1") or opts.get("service"):
        pytest.fail("Use local PostgreSQL and database sig_toyota_test")
    name = "e3_test_" + uuid4().hex
    ident = sql.Identifier(name)
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(ident))
        try:
            conn.execute(sql.SQL("SET search_path TO {}").format(ident))
            with conn.transaction():
                for path in ("src/contracts/schema.sql", "sql/kpis.sql",
                             "sql/migrations/001_e3_propuesta.sql", "sql/kpis_e3_propuesta.sql"):
                    conn.execute((ROOT / path).read_text(encoding="utf-8"))
            yield conn
        finally:
            conn.execute("RESET search_path")
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(ident))

@pytest.fixture
def synthetic(tmp_path):
    folder = tmp_path / "synthetic"
    folder.mkdir()
    datasets = {
        "parque.csv": "model,model_year,powertrain,plataforma,anio,unidades_en_circulacion\nCorolla,2024,ICE,TNGA-C,2024,10000\nCamry,2024,ICE,TNGA-K,2024,20000\n",
        "retrabajo.csv": "fecha_sk,planta,model,model_year,unidades_producidas,unidades_retrabajadas,horas_retrabajo,minutos_parada_linea\n20240101,Takaoka,Corolla,2024,100,5,10,15\n",
        "param_costos.csv": "clave,valor,unidad,fuente,es_supuesto\ncosto_hora_planta,78,USD/hora,fixture,true\ncosto_recall_unidad,310,USD/unidad,fixture,true\n"
    }
    for name, content in datasets.items():
        (folder / name).write_text(content, encoding="utf-8")
    return folder

def record(kind, external_id, model="Corolla", **fields):
    return {"record_id":kind+external_id+model, "record_type":kind,
            "external_id":external_id,"make":"Toyota","model":model,"model_year":2024,
            "component":"ENGINE","source":"NHTSA_API","schema_version":"e2-v1",
            "pii_screened":True, **fields}

def write_e2(tmp_path, records):
    path = tmp_path / "e2.jsonl"
    path.write_text("".join(json.dumps(r)+"\n" for r in records), encoding="utf-8")
    return path

def count(db, table):
    from psycopg import sql
    return db.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table))).fetchone()[0]

def test_schema_and_migration(db):
    assert db.execute("SELECT version FROM e3_migrations").fetchone() == ("001",)
    assert count(db, "fact_retrabajo") == 0
    for name in SCHEMAS:
        db.execute("SELECT * FROM e3_" + name[3:]).fetchall()

def test_synthetic_idempotent(db, synthetic):
    for _ in range(2):
        assert load_synthetic(db, synthetic) == {"parque":2,"retrabajo":1,"param_costos":2}
    assert [count(db,t) for t in ("dim_vehiculo","dim_planta","dim_fecha","fact_parque","fact_retrabajo","param_costos")] == [2,1,1,2,1,2]
    assert db.execute("SELECT costo_retrabajo FROM e3_copq WHERE model='Corolla'").fetchone()[0] == Decimal("780")

def test_synthetic_rollback(db, synthetic):
    path = synthetic / "retrabajo.csv"
    path.write_text(path.read_text().replace(",100,5,",",100,105,"))
    with pytest.raises(ValueError):
        load_synthetic(db, synthetic)
    assert count(db,"dim_vehiculo") == count(db,"fact_parque") == 0

def test_recall_multi_vehicle_and_kpis(db, synthetic, tmp_path):
    load_synthetic(db,synthetic)
    data = [
        record("complaints","Q1",date_complaint_filed="2024-01-01",fire=True,crash=False,number_of_injuries=None,number_of_deaths=0),
        record("complaints","Q2",date_complaint_filed="2024-03-01",fire=False,crash=True,number_of_injuries=2,number_of_deaths=0),
        record("recalls","R1",report_received_date="2024-02-01",units_affected=1000),
        record("recalls","R1","Camry",report_received_date="2024-02-01",units_affected=1000),
    ]
    path = write_e2(tmp_path,data)
    for _ in range(2):
        assert load_e2(db,path,{"ENGINE":"MOTOR"})["recalls"] == 2
    assert count(db,"fact_queja") == count(db,"fact_recall") == 2
    assert db.execute("SELECT model,dias_hasta_recall FROM e3_tiempo_deteccion ORDER BY model").fetchall() == [("Camry",None),("Corolla",31)]
    assert db.execute("SELECT quejas,quejas_por_10k FROM e3_quejas_por_10k").fetchone() == (2,Decimal("2.00"))
    assert db.execute("SELECT indice_severidad,quejas_incompletas FROM e3_severidad").fetchone() == (16,1)
    assert db.execute("SELECT costo_recall,costo_garantia,costo_retrabajo FROM e3_copq WHERE model='Corolla'").fetchone() == (None,None,Decimal("780"))
    run = export_proposed(db,tmp_path/"gold")
    manifest = json.loads((run/"manifest.json").read_text(encoding="utf-8"))
    assert (run.parent/"LATEST").read_text() == run.name
    for name, cols in SCHEMAS.items():
        file = run/(name+".csv")
        with file.open(encoding="utf-8",newline="") as f:
            rows = list(csv.reader(f))
        assert rows[0] == [*cols,"tipo_dato","advertencia"]
        assert manifest["datasets"][name]["rows"] == len(rows)-1
        assert manifest["datasets"][name]["sha256"] == hashlib.sha256(file.read_bytes()).hexdigest()

def test_e2_conflict_rollback(db,tmp_path):
    path=write_e2(tmp_path,[record("complaints","Q1"),record("complaints","Q1","Camry")])
    with pytest.raises(ValueError,match="Duplicado"):
        load_e2(db,path,{"ENGINE":"MOTOR"})
    assert count(db,"fact_queja") == count(db,"dim_vehiculo") == 0

def test_foreign_key_and_unique(db,synthetic):
    import psycopg
    load_synthetic(db,synthetic)
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        db.execute("INSERT INTO fact_parque VALUES (-1,2024,100)")
    with pytest.raises(psycopg.errors.UniqueViolation):
        db.execute("INSERT INTO fact_retrabajo SELECT * FROM fact_retrabajo")

def test_unmapped_and_late_complaint(db,tmp_path):
    path=write_e2(tmp_path,[
        record("complaints","Q1",date_complaint_filed="2024-03-01"),
        record("recalls","R1",report_received_date="2024-02-01"),
        record("complaints","Q2",component="UNKNOWN",date_complaint_filed="2024-01-01"),
        record("recalls","R2",component="UNKNOWN",report_received_date="2024-02-01")])
    assert load_e2(db,path,{"ENGINE":"MOTOR"})["unmapped"] == 2
    assert db.execute("SELECT dias_hasta_recall FROM e3_tiempo_deteccion").fetchall() == [(None,),(None,)]
    assert db.execute("SELECT quejas_por_10k FROM e3_quejas_por_10k").fetchone()[0] is None
