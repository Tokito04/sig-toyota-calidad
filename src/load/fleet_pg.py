import json
from src.synthetic.fleet_survival import read_registry

def load_reference(conn,path,*,activate=False):
    h,config,rows=read_registry(path)
    with conn.transaction(),conn.cursor() as c:
        c.execute("SELECT pg_advisory_xact_lock(20261125)")
        c.execute("INSERT INTO fleet_reference_set VALUES(%s,%s::jsonb) ON CONFLICT DO NOTHING",(h,json.dumps(config)))
        c.executemany("INSERT INTO fleet_survival_parameter VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",[(h,*r) for r in rows])
        c.execute("SELECT tipo,propulsion,age,low,central,high FROM fleet_survival_parameter WHERE reference_sha256=%s",(h,))
        if set(c.fetchall())!=set(rows): raise ValueError("Stored survival parameter mismatch")
        c.execute("SELECT registry FROM fleet_reference_set WHERE reference_sha256=%s",(h,))
        if c.fetchone()[0]!=config: raise ValueError("Stored source registry mismatch")
        if activate: c.execute("INSERT INTO fleet_active_reference VALUES(true,%s) ON CONFLICT(singleton) DO UPDATE SET reference_sha256=excluded.reference_sha256",(h,))
    return {"reference_sha256":h,"parameters":len(rows),"activated":activate}
