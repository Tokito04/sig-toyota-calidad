import json
import csv
import os
from pathlib import Path
import uuid
import pytest
from src.load.e2_pg_loader import validate,load_e2
from src.transform.gold_v3 import SCHEMAS,publish,export_proposed

def complaint():
    return {"record_id":"mock1","record_type":"complaints","external_id":"mock-odi","make":"Toyota","model":"Corolla","model_year":2024,"component":"ENGINE","source":"NHTSA_API","schema_version":"e2-v1","pii_screened":True,"date_complaint_filed":"2024-01-01","fire":True}

def test_reject_narrative():
    with pytest.raises(ValueError): validate({**complaint(),"summary":"private"})

def test_mock_contract(tmp_path):
    run=publish(tmp_path,{name:[] for name in SCHEMAS},mock=True)
    assert (tmp_path/"LATEST").read_text()==run.name
    for name,columns in SCHEMAS.items():
        with (run/(name+".csv")).open() as f:
            assert next(csv.reader(f))==[*columns,"tipo_dato","advertencia"]

def test_postgres_integration(tmp_path):
    dsn=os.getenv("E3_TEST_POSTGRES_DSN")
    if not dsn: pytest.skip("Configurar PostgreSQL de pruebas")
    import psycopg
    from psycopg import sql
    schema="e3_test_"+uuid.uuid4().hex
    with psycopg.connect(dsn,autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            conn.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
            for path in ("src/contracts/schema.sql","sql/kpis.sql","sql/migrations/001_e3_propuesta.sql","sql/kpis_e3_propuesta.sql"):
                conn.execute(Path(path).read_text(encoding="utf-8"))
            path=tmp_path/"fixture.jsonl"
            path.write_text(json.dumps(complaint())+"\n")
            for _ in range(2): load_e2(conn,path,{"ENGINE":"MOTOR"})
            assert conn.execute("SELECT count(*) FROM fact_queja").fetchone()[0]==1
            assert conn.execute("SELECT indice_severidad,quejas_incompletas FROM e3_severidad").fetchone()==(5,1)
            assert conn.execute("SELECT costo_garantia FROM e3_copq").fetchone()[0] is None
            assert (export_proposed(conn,tmp_path/"gold")/"manifest.json").exists()
        finally:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
