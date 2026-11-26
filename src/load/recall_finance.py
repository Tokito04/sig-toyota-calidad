import hashlib,json
from pathlib import Path
from decimal import Decimal
D=Decimal
def registry(path):
    raw=Path(path).read_bytes(); c=json.loads(raw)
    expected={"0.25":"stress","0.50":"stress","0.52":"historical_group_min","0.61":"historical_group_aggregate","0.69":"historical_group_max","1.00":"full_hypothetical"}
    if c["version"]!="1.0" or c["price_period"]!="2026-06" or c["rate"]!="50.25" or c["rse"]!="3.0" or c["coverage"]!=expected or c["hours"]!=["1","2"] or c["actual_copq"] is not None: raise ValueError("Unreviewed finance parameters")
    return hashlib.sha256(raw).hexdigest(),c,[(D(f),D(h),kind) for f,kind in sorted(expected.items()) for h in c["hours"]]
def load_reference(conn,path,activate=False):
    digest,c,rows=registry(path)
    with conn.transaction(),conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(20261125)")
        cur.execute("INSERT INTO recall_finance_reference VALUES(%s,%s::jsonb,%s,%s) ON CONFLICT DO NOTHING",(digest,json.dumps(c),D(c["rate"]),D(c["rse"])))
        cur.executemany("INSERT INTO recall_finance_scenario VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING",[(digest,*r) for r in rows])
        cur.execute("SELECT registry,rate,rse FROM recall_finance_reference WHERE reference_sha256=%s",(digest,))
        if cur.fetchone()!=(c,D(c["rate"]),D(c["rse"])): raise ValueError("Reference mismatch")
        cur.execute("SELECT coverage,hours,coverage_kind FROM recall_finance_scenario WHERE reference_sha256=%s",(digest,))
        if set(cur.fetchall())!=set(rows): raise ValueError("Scenario mismatch")
        if activate: cur.execute("INSERT INTO recall_finance_active VALUES(true,%s) ON CONFLICT(singleton) DO UPDATE SET reference_sha256=excluded.reference_sha256",(digest,))
    return {"reference_sha256":digest,"scenarios":len(rows),"activated":activate}
