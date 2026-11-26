import json
def load_components(conn,h,metadata,rows,activate=False):
    with conn.transaction(),conn.cursor() as c:
        c.execute("SELECT pg_advisory_xact_lock(20261125)")
        c.execute("SELECT 1 FROM e3_v4_audit WHERE package_sha256=%s",(metadata["package_sha256"],))
        if not c.fetchone():raise ValueError("Package not loaded in analytical database")
        c.execute("SELECT run_sha256 FROM component_normalization_run WHERE run_sha256=%s",(h,))
        exists=c.fetchone() is not None
        if not exists:c.execute("INSERT INTO component_normalization_run VALUES(%s,%s::jsonb)",(h,json.dumps(metadata)))
        for kind,table in (("complaints","fact_queja"),("recalls","fact_recall")):
            c.execute("SELECT count(*) FROM "+table)
            if c.fetchone()[0]!=sum(r["kind"]==kind for r in rows):raise ValueError("Fact coverage mismatch")
        expected=set(); links={"queja":set(),"recall":set()}
        for r in rows:
            q=r["kind"]=="complaints"
            table,key,idcol=("fact_queja","odi_number","queja_sk") if q else ("fact_recall","campaign_number","recall_sk")
            c.execute(f"SELECT f.{idcol} FROM {table} f JOIN dim_vehiculo v USING(vehiculo_sk) WHERE f.{key}=%s AND lower(v.make)='toyota' AND lower(v.model)=lower(%s) AND v.model_year=%s",(r["external_id"],r["model"],r["model_year"]))
            matches=c.fetchall()
            if len(matches)!=1:raise ValueError("Missing or ambiguous fact")
            sk=matches[0][0]; entry=(r["record_id"],r["raw"],r["status"],sk if q else None,None if q else sk)
            expected.add(entry)
            if not exists:c.execute("INSERT INTO component_source_record VALUES(%s,%s,%s,%s,%s,%s)",(h,*entry))
            for raw,cat in r["parts"]:
                c.execute("INSERT INTO dim_componente(nhtsa_component_raw,categoria_taxonomia) VALUES(%s,%s) ON CONFLICT DO NOTHING",(raw,cat))
                c.execute("SELECT componente_sk FROM dim_componente WHERE nhtsa_component_raw=%s AND categoria_taxonomia=%s",(raw,cat))
                cs=c.fetchone()[0]; kind="queja" if q else "recall"
                links[kind].add((sk,cs))
                if not exists:c.execute(f"INSERT INTO bridge_{kind}_componente VALUES(%s,%s,%s)",(h,sk,cs))
        c.execute("SELECT record_id,raw_component,status,queja_sk,recall_sk FROM component_source_record WHERE run_sha256=%s",(h,))
        if set(c.fetchall())!=expected:raise ValueError("Source record mismatch")
        for kind,idcol in (("queja","queja_sk"),("recall","recall_sk")):
            c.execute(f"SELECT {idcol},componente_sk FROM bridge_{kind}_componente WHERE run_sha256=%s",(h,))
            if set(c.fetchall())!=links[kind]:raise ValueError("Bridge mismatch")
        c.execute("SELECT metadata FROM component_normalization_run WHERE run_sha256=%s",(h,))
        if c.fetchone()[0]!=metadata:raise ValueError("Run metadata mismatch")
        if activate:c.execute("INSERT INTO component_active_run VALUES(true,%s) ON CONFLICT(singleton) DO UPDATE SET run_sha256=excluded.run_sha256",(h,))
    return {"run_sha256":h,"records":len(expected),"complaint_links":len(links["queja"]),"recall_links":len(links["recall"]),"reused":exists,"activated":activate}
