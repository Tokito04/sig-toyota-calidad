"""Opt-in SQL plan diagnostics on disposable PostgreSQL schemas only."""
import json
import os
import time
from pathlib import Path
import pytest
from psycopg import sql, errors
from test_e3_postgres_local import db, write_e2
from test_e3_volume import generate, fixture_records
from test_e3_compare import reset, p4_base, p4_fast, e2_base, e2_fast
from src.transform.gold_v3 import SCHEMAS

pytestmark=[pytest.mark.postgres,pytest.mark.volume]
ROOT=Path(__file__).resolve().parents[1]
TABLES=("fact_queja","fact_recall","fact_retrabajo","fact_parque",
        "fact_garantia","param_costos","dim_vehiculo","dim_componente",
        "dim_fecha","dim_planta")

def statistics(db):
    return [dict(zip(("table","reltuples","relpages","live","dead","mod_since_analyze","last_analyze","last_autoanalyze"),r))
            for r in db.execute("""SELECT c.relname,c.reltuples,c.relpages,s.n_live_tup,s.n_dead_tup,
            s.n_mod_since_analyze,s.last_analyze,s.last_autoanalyze
            FROM pg_class c JOIN pg_stat_user_tables s ON s.relid=c.oid
            WHERE s.schemaname=current_schema() AND c.relname=ANY(%s)
            ORDER BY c.relname""",(list(TABLES),)).fetchall()]

def diagnose(db, timeout):
    result={}
    for name,columns in SCHEMAS.items():
        query=sql.SQL("SELECT {} FROM {}").format(sql.SQL(",").join(map(sql.Identifier,columns)),sql.Identifier("e3_"+name[3:]))
        record={}
        for phase in ("estimate","execute"):
            start=time.perf_counter()
            try:
                with db.transaction():
                    db.execute("SET TRANSACTION READ ONLY")
                    db.execute("SELECT set_config('statement_timeout',%s,true)",(str(timeout*1000),))
                    options="FORMAT JSON, SETTINGS" if phase=="estimate" else "ANALYZE, BUFFERS, SETTINGS, TIMING OFF, FORMAT JSON"
                    plan=db.execute(sql.SQL("EXPLAIN ("+options+") ")+query).fetchone()[0][0]
                    record[phase]={"plan":plan,"wall_seconds":time.perf_counter()-start}
            except errors.QueryCanceled:
                record[phase]={"timeout":True,"wall_seconds":time.perf_counter()-start}
        result[name]=record
    return result

@pytest.mark.parametrize("n",[10000,20000])
def test_sql_plans(db,tmp_path,n):
    if os.getenv("E3_SQL_DIAGNOSTICS")!="1":
        pytest.skip("Opt-in: E3_SQL_DIAGNOSTICS=1")
    assert db.info.dbname=="sig_toyota_test"
    assert db.execute("SELECT current_schema()").fetchone()[0].startswith("e3_test_")
    timeout=int(os.getenv("E3_SQL_PLAN_TIMEOUT","150"))
    repeats=int(os.getenv("E3_SQL_PLAN_REPEATS","1"))
    assert 10<=timeout<=300 and 1<=repeats<=5
    folder=generate(tmp_path)
    path=write_e2(tmp_path,fixture_records(n))
    modes={"baseline":(p4_base,e2_base),"optimized":(p4_fast,e2_fast)}
    report={"records_per_type":n,"repetitions":repeats,"timeout_seconds":timeout,
            "postgres_version":db.execute("SHOW server_version").fetchone()[0],
            "settings":{k:db.execute("SELECT current_setting(%s)",(k,)).fetchone()[0]
                        for k in ("work_mem","jit","enable_memoize","random_page_cost","effective_cache_size","autovacuum")},
            "measurements":[]}
    out=ROOT/"test-results"/f"e3-sql-plans-{n}.json"
    out.parent.mkdir(exist_ok=True)
    for i in range(repeats):
        for mode in (list(modes) if i%2==0 else list(reversed(modes))):
            reset(db)
            p4,e2=modes[mode]
            for _ in range(2):
                assert p4(db,folder)=={"parque":330,"retrabajo":4575,"param_costos":2}
                assert e2(db,path,{"ENGINE":"MOTOR"})=={"complaints":n,"recalls":n,"unmapped":0}
            item={"mode":mode,"iteration":i+1,"before_statistics":statistics(db)}
            item["before"]=diagnose(db,timeout)
            start=time.perf_counter()
            for table in TABLES:
                db.execute(sql.SQL("ANALYZE {}").format(sql.Identifier(table)))
            item["analyze_seconds"]=time.perf_counter()-start
            item["after_statistics"]=statistics(db)
            item["after"]=diagnose(db,timeout)
            report["measurements"].append(item)
            out.write_text(json.dumps(report,indent=2,default=str),encoding="utf-8")
    print("Diagnostic report:",out.name)
    # Timeouts are evidence, not assertion failures; no performance threshold.
